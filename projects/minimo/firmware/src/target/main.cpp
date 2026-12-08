// Minimo-Firmware, STM32G474VET6 auf hauptplatine_mp2759.
//
// Aufgaben (FreeRTOS):
//  - power (höchste Priorität, 1 ms): Selbsthaltung, Taster, Herunterfahren
//    des Pi, Status-LED
//  - Regeltakt der Motoren: TIM6-Interrupt mit 10 kHz (außerhalb FreeRTOS)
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
#include "motor_hw.hpp"
#include "mower_service.hpp"
#include "net.hpp"
#include "net_config.hpp"
#include "power_logic.hpp"
#include "task.h"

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

void power_task(void*) {
  power::Logic pwr;
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(1));
    const uint32_t now = xTaskGetTickCount();
    pwr.update({now, gpio::read(board::kPowerButton), gpio::read(board::kPiAlive)});
    const power::Outputs o = pwr.outputs();
    if (!o.hold) gpio::write(board::kDrvOffSet, true);  // vor dem Abschalten Endstufen aus
    gpio::write(board::kPiShutdownReq, !o.pi_shutdown_req);  // aktiv = Low ziehen
    gpio::write(board::kPi5vOff, o.rail_5v_off);
    gpio::write(board::kPowerHold, o.hold);
    gpio::write(board::kLed, led_pattern(pwr.state(), now));
  }
}

void start_task(void*) {
  net::init();
  xbot::service::system::initSystem();

  alignas(8) static uint8_t emergency_stack[3072];
  static EmergencyService emergency{xbot::service_ids::EMERGENCY, emergency_stack, sizeof(emergency_stack)};
  alignas(8) static uint8_t diff_drive_stack[3072];
  static DiffDriveService diff_drive{xbot::service_ids::DIFF_DRIVE, diff_drive_stack, sizeof(diff_drive_stack)};
  alignas(8) static uint8_t mower_stack[2048];
  static MowerService mower{xbot::service_ids::MOWER, mower_stack, sizeof(mower_stack)};
  emergency.start();
  diff_drive.start();
  mower.start();

  xbot::service::Io::start(net::kMcuIp);
  vTaskDelete(nullptr);
}

StaticTask_t power_tcb, start_tcb;
StackType_t power_stack[256], start_stack[512];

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
  motor_hw::init();

  xTaskCreateStatic(power_task, "power", std::size(power_stack), nullptr, configMAX_PRIORITIES - 1, power_stack,
                    &power_tcb);
  xTaskCreateStatic(start_task, "start", std::size(start_stack), nullptr, tskIDLE_PRIORITY + 3, start_stack,
                    &start_tcb);
  vTaskStartScheduler();
  for (;;) {
  }
}
