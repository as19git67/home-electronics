// Minimo-Firmware, STM32G474VET6 auf hauptplatine_mp2759.
//
// Aufgaben (FreeRTOS):
//  - power (höchste Priorität, 1 ms): Selbsthaltung, Taster, Herunterfahren
//    des Pi, Status-LED, Power-LED der Folie
//  - Regeltakt der Motoren: TIM6-Interrupt mit 10 kHz (außerhalb FreeRTOS)
//  - sensors (10 ms): ADC, IMU, Ladesteuerung, Kipperkennung
//  - Watchdog (IWDG, 1 s): nur nachgetriggert, solange Regeltakt und
//    Sensor-Aufgabe laufen; sonst Reset und damit Strom aus (Selbsthaltung)
//  - start: lwIP mit SLIP zum Pi, danach die OpenMower-Dienste (xbot)
//  - tcpip und slip (lwIP), xbot-io und je Dienst eine Aufgabe
#include <cstdint>
// clang-format off
#include <service_ids.h>
// clang-format on

#include <iterator>
#include <xbot-service/Io.hpp>
#include <xbot-service/portable/system.hpp>

#include "FreeRTOS.h"
#include "board.hpp"
#include "clock.hpp"
#include "diff_drive_service.hpp"
#include "emergency_service.hpp"
#include "gpio.hpp"
#include "hal_target.hpp"
#include "high_level_service.hpp"
#include "imu_service.hpp"
#include "input_service.hpp"
#include "keypad_logic.hpp"
#include "analog_hw.hpp"
#include "motor_hw.hpp"
#include "mower_service.hpp"
#include "net.hpp"
#include "net_config.hpp"
#include "power_logic.hpp"
#include "power_service.hpp"
#include "sensors.hpp"
#include "sound_service.hpp"
#include "task.h"

// Nicht initialisierter CCM-SRAM (32 KB, kein DMA nötig) für die Stacks der Dienste
#define CCM __attribute__((section(".ccmbss")))

namespace {

// Alles in einen sicheren Zustand, bevor irgendetwas anderes passiert.
// Die Selbsthaltung kommt zuerst: der Einschaltdruck dauert nur kurz.
void safe_outputs() {
  gpio::output(board::kPowerHold, true);
  gpio::output(board::kDrvOffSet, true);   // Endstufen aus
  gpio::output(board::kDrvEnable, false);
  gpio::output(board::kDrvNSleep, false);  // Treiber schlafen
  for (const board::Motor* m : board::kMotors) {
    for (board::Pin p : m->pwm) gpio::output(p, false);
    gpio::input(m->nfault, gpio::Pull::kUp);
  }
  gpio::output(board::kChgOff, false);     // Laden ohne Firmware freigegeben, bleibt so
  gpio::output(board::kPi5vOff, false);    // Pi und Nav-Platine an
  gpio::open_drain(board::kPiShutdownReq, true);
  gpio::output(board::kBuzzer, false);
  gpio::output(board::kLed, false);
  gpio::output(board::kImuCs, true);

  gpio::input(board::kPowerButton, gpio::Pull::kNone);  // externer Teiler 220k/47k
  // Folientastatur: Tasten mit Teiler 100k/22k (22k nach GND), LEDs aus
  for (board::Pin p : {board::kKeyStart, board::kKeyOk, board::kKeyCalendar, board::kKeyHome}) {
    gpio::input(p, gpio::Pull::kNone);
  }
  for (board::Pin p : {board::kLedPower, board::kLedStart, board::kLedOk, board::kLedCalendar, board::kLedHome}) {
    gpio::output(p, false);
  }
  gpio::input(board::kPiAlive, gpio::Pull::kDown);      // ohne Pi: "läuft noch"
  gpio::input(board::kChgNAcok, gpio::Pull::kUp);
  gpio::input(board::kChgStat, gpio::Pull::kUp);
  gpio::input(board::kDrvOffRead, gpio::Pull::kNone);
  gpio::input(board::kHallStop, gpio::Pull::kNone);  // 100k Pull-up auf der Platine
  for (board::Pin p : board::kHallLift) gpio::input(p, gpio::Pull::kNone);
}

bool led_pattern(power::State s, uint32_t now) {
  switch (s) {
    case power::State::kWaitRelease:
    case power::State::kOn:
      return (now % 1000) < 50;  // kurzes Blitzen: läuft
    case power::State::kPiShutdown:
    case power::State::kPiSettle:
      return (now % 200) < 100;  // schnell: fährt herunter
    default:
      return true;
  }
}

// Power-LED der Folie: an, solange der Mäher läuft, schnell blinkend beim
// Herunterfahren (wie keypad::leds())
bool power_led(power::State s, uint32_t now) {
  const keypad::LedInputs in{now, s != power::State::kWaitRelease && s != power::State::kOn, false, false, 0,
                             false, false};
  return keypad::leds(in) & (1u << keypad::kPower);
}

volatile uint32_t g_sensor_runs = 0;

void sensor_task(void*) {
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(sensors::kPeriodUs / 1000));
    sensors::update(xbot::service::system::getTimeMicros());
    g_sensor_runs = g_sensor_runs + 1;
  }
}

// IWDG: LSI 32 kHz / 64 = 500 Hz, 500 Takte = 1 s
void watchdog_start() {
  IWDG->KR = 0xCCCC;
  IWDG->KR = 0x5555;
  IWDG->PR = 4;  // /64
  IWDG->RLR = 500;
  while (IWDG->SR) {
  }
  IWDG->KR = 0xAAAA;
}

// Nachtriggern nur, wenn Regeltakt und Sensor-Aufgabe in den letzten
// 200 ms gelaufen sind
void watchdog_check(uint32_t now_ms) {
  static uint32_t last_check = 0, last_motor = 0, last_sensor = 0;
  if (now_ms - last_check < 200) return;
  last_check = now_ms;
  const uint32_t m = motor_hw::tick_count(), s = g_sensor_runs;
  if (m != last_motor && s != last_sensor) IWDG->KR = 0xAAAA;
  last_motor = m;
  last_sensor = s;
}

void power_task(void*) {
  power::Logic pwr;
  watchdog_start();
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(1));
    const uint32_t now = xTaskGetTickCount();
    watchdog_check(now);
    if (hal_target::power_off_requested()) pwr.request_shutdown();
    pwr.update({now, gpio::read(board::kPowerButton), gpio::read(board::kPiAlive)});
    const power::Outputs o = pwr.outputs();
    if (!o.hold) gpio::write(board::kDrvOffSet, true);  // vor dem Abschalten Endstufen aus
    gpio::write(board::kPiShutdownReq, !o.pi_shutdown_req);  // aktiv = Low ziehen
    gpio::write(board::kPi5vOff, o.rail_5v_off);
    gpio::write(board::kPowerHold, o.hold);
    gpio::write(board::kLed, led_pattern(pwr.state(), now));
    gpio::write(board::kLedPower, power_led(pwr.state(), now));
  }
}

void start_task(void*) {
  net::init();
  xbot::service::system::initSystem();

  alignas(8) CCM static uint8_t emergency_stack[3072];
  static EmergencyService emergency{xbot::service_ids::EMERGENCY, emergency_stack, sizeof(emergency_stack)};
  alignas(8) CCM static uint8_t diff_drive_stack[3072];
  static DiffDriveService diff_drive{xbot::service_ids::DIFF_DRIVE, diff_drive_stack, sizeof(diff_drive_stack)};
  alignas(8) CCM static uint8_t mower_stack[2048];
  static MowerService mower{xbot::service_ids::MOWER, mower_stack, sizeof(mower_stack)};
  alignas(8) CCM static uint8_t imu_stack[2048];
  static ImuService imu{xbot::service_ids::IMU, imu_stack, sizeof(imu_stack)};
  alignas(8) CCM static uint8_t power_svc_stack[2048];
  static PowerService power_svc{xbot::service_ids::POWER, power_svc_stack, sizeof(power_svc_stack)};
  emergency.start();
  diff_drive.start();
  mower.start();
  alignas(8) CCM static uint8_t sound_stack[2048];
  static SoundService sound_svc{xbot::service_ids::SOUND, sound_stack, sizeof(sound_stack)};
  alignas(8) CCM static uint8_t input_stack[2048];
  static InputService input_svc{xbot::service_ids::INPUT, input_stack, sizeof(input_stack)};
  alignas(8) CCM static uint8_t high_level_stack[1536];
  static HighLevelService high_level{xbot::service_ids::HIGH_LEVEL, high_level_stack, sizeof(high_level_stack)};
  imu.start();
  sound_svc.start();
  power_svc.start();
  input_svc.start();
  high_level.start();

  xbot::service::Io::start(net::kMcuIp);
  vTaskDelete(nullptr);
}

StaticTask_t power_tcb, start_tcb, sensor_tcb;
StackType_t power_stack[256], start_stack[512], sensor_stack[512];

}  // namespace

extern "C" void vApplicationStackOverflowHook(TaskHandle_t, char*) {
  gpio::write(board::kDrvOffSet, true);
  configASSERT(0);
}

extern "C" void vApplicationMallocFailedHook() {
  gpio::write(board::kDrvOffSet, true);
  configASSERT(0);
}

int main() {
  safe_outputs();
  clock_init::init();
  analog_hw::init();  // vor den Motortimern: TIM1 löst die Strommessung aus
  motor_hw::init();

  xTaskCreateStatic(power_task, "power", std::size(power_stack), nullptr, configMAX_PRIORITIES - 1, power_stack,
                    &power_tcb);
  xTaskCreateStatic(sensor_task, "sensors", std::size(sensor_stack), nullptr, tskIDLE_PRIORITY + 2, sensor_stack,
                    &sensor_tcb);
  xTaskCreateStatic(start_task, "start", std::size(start_stack), nullptr, tskIDLE_PRIORITY + 3, start_stack,
                    &start_tcb);
  vTaskStartScheduler();
  for (;;) {
  }
}
