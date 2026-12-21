// Simulation der Firmware auf dem PC: dieselben Dienste mit dem Linux-Port
// des xbot_framework. Sensoren kommen zeilenweise über stdin:
//   stop 0|1      Stopptaste
//   lift <n>      Zahl der Hall-Schalter mit Anheben (Haube: 0/1)
//   dock 0|1      auf der Ladestation
//   bat <V>       Akkuspannung setzen
//   temp <°C>     Akkutemperatur
//   tilt <Grad>   Neigung (IMU)
//   load<m> <x>   Gegenmoment am Motor m (0 Mähmotor, 1 links, 2 rechts), rad/s²
//   lock<m> 0|1   Motor m blockiert
//   key<k> 0|1    Taste k der Folie gedrückt (0 Power, 1 Start, 2 OK, 3 Kalender, 4 Home)
// Auf stdout steht jede Änderung der Motorfreigabe ("motors 0|1") und der
// Tiefentladeschutz ("poweroff"), jeder Summerton ("buzzer <Hz>") und die
// LEDs der Folie ("leds <Bitmaske>", Bit wie keypad::Key).
// Die drei Motoren sind durch motor::Model nachgebildet; ein eigener Thread
// ruft den Regeltakt wie der Timer-Interrupt auf dem STM32 mit 10 kHz auf.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <thread>
#include <xbot-service/Io.hpp>
#include <xbot-service/portable/system.hpp>

#include "diff_drive_service.hpp"
#include "emergency_service.hpp"
#include "high_level_service.hpp"
#include "imu_service.hpp"
#include "input_service.hpp"
#include "power_service.hpp"
#include "sensors.hpp"
#include "sound_service.hpp"
#include "hal_sim.hpp"
#include "motor_model.hpp"
#include "motors.hpp"
#include "mower_service.hpp"

namespace {

// Regeltakt: je Millisekunde Echtzeit zehn Schritte zu 100 µs
void motor_loop() {
  // Versätze und Vertauschungen absichtlich verschieden, damit die
  // Kalibrierung etwas zu tun hat
  static motor::Model model[motors::kCount]{motor::Model(20.0f, false, 0), motor::Model(37.0f, false, 2),
                                            motor::Model(-50.0f, true, 4)};
  // Wicklung: Mähmotor 2,5 Ω, Räder 4,2 Ω Phase-Phase; Messverstärker wie auf der Platine
  static const float kGain[motors::kCount] = {motor::kMowerParams.csa_gain, motor::kWheelParams.csa_gain,
                                              motor::kWheelParams.csa_gain};
  model[0].set_electrical(18.0f, 1.25f);
  model[1].set_electrical(18.0f, 2.1f);
  model[2].set_electrical(18.0f, 2.1f);
  uint32_t now_us = 0;
  auto next = std::chrono::steady_clock::now();
  float duty[motors::kCount][3]{};
  for (;;) {
    for (int k = 0; k < 10; ++k) {
      uint8_t hall[motors::kCount];
      bool fault[motors::kCount]{};
      float csa[motors::kCount][3];
      for (int i = 0; i < motors::kCount; ++i) {
        hall[i] = model[i].hall();
        model[i].csa(kGain[i], csa[i]);
        model[i].set_load(sim::motor_load(i));
        model[i].set_locked(sim::motor_locked(i));
      }
      now_us += 100;
      motors::tick_all(now_us, hall, fault, csa, duty);
      for (int i = 0; i < motors::kCount; ++i) model[i].step(100e-6f, duty[i], sim::motors_allowed());
    }
    next += std::chrono::milliseconds(1);
    std::this_thread::sleep_until(next);
  }
}

void sensor_loop() {
  uint32_t now_us = 0;
  auto next = std::chrono::steady_clock::now();
  for (;;) {
    now_us += sensors::kPeriodUs;
    sensors::update(now_us);
    next += std::chrono::microseconds(sensors::kPeriodUs);
    std::this_thread::sleep_until(next);
  }
}

}  // namespace

int main(int argc, char** argv) {
  const char* bind_ip = argc > 1 ? argv[1] : "127.0.0.1";
  xbot::service::system::initSystem(0x4d4d);  // feste Kennung "MM"

  static EmergencyService emergency{1};
  static DiffDriveService diff_drive{2};
  static MowerService mower{3};
  static ImuService imu{4};
  static PowerService power{5};
  static SoundService sound_svc{13};
  static InputService input_svc{7};
  static HighLevelService high_level{8};
  emergency.start();
  diff_drive.start();
  mower.start();
  imu.start();
  power.start();
  sound_svc.start();
  input_svc.start();
  high_level.start();
  std::thread(sensor_loop).detach();
  std::thread(motor_loop).detach();
  if (!xbot::service::Io::start(bind_ip)) {
    std::fprintf(stderr, "Io::start(%s) fehlgeschlagen\n", bind_ip);
    return 1;
  }
  std::printf("bereit\n");
  std::fflush(stdout);

  std::string cmd;
  float value = 0;
  while (std::cin >> cmd >> value) {
    if (cmd == "stop") sim::set_stop(value != 0);
    if (cmd == "lift") sim::set_lifted(static_cast<uint8_t>(value));
    if (cmd == "dock") sim::set_docked(value != 0);
    if (cmd == "bat") sim::set_battery_voltage(value);
    if (cmd == "temp") sim::set_battery_temp(value);
    if (cmd == "tilt") sim::set_tilt_deg(value);
    for (int m = 0; m < motors::kCount; ++m) {
      if (cmd == "load" + std::to_string(m)) sim::set_motor_load(m, value);
      if (cmd == "lock" + std::to_string(m)) sim::set_motor_locked(m, value != 0);
    }
    for (int k = 0; k < 5; ++k) {
      if (cmd == "key" + std::to_string(k)) sim::set_key(k, value != 0);
    }
  }
  // Ohne Aufräumen beenden: die Dienst-Threads laufen noch.
  std::fflush(stdout);
  std::_Exit(0);
}
