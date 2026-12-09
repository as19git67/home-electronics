// Simulation der Firmware auf dem PC: dieselben Dienste mit dem Linux-Port
// des xbot_framework. Sensoren kommen zeilenweise über stdin:
//   stop 0|1      Stopptaste
//   lift <n>      Zahl der angehobenen Säulen
//   dock 0|1      auf der Ladestation
//   bat <V>       Akkuspannung setzen
//   temp <°C>     Akkutemperatur
//   tilt <Grad>   Neigung (IMU)
// Auf stdout steht jede Änderung der Motorfreigabe ("motors 0|1") und der
// Tiefentladeschutz ("poweroff") und jeder Summerton ("buzzer <Hz>").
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
#include "imu_service.hpp"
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
  uint32_t now_us = 0;
  auto next = std::chrono::steady_clock::now();
  float duty[motors::kCount][3]{};
  for (;;) {
    for (int k = 0; k < 10; ++k) {
      uint8_t hall[motors::kCount];
      bool fault[motors::kCount]{};
      for (int i = 0; i < motors::kCount; ++i) hall[i] = model[i].hall();
      now_us += 100;
      motors::tick_all(now_us, hall, fault, duty);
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
  emergency.start();
  diff_drive.start();
  mower.start();
  imu.start();
  power.start();
  sound_svc.start();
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
  }
  // Ohne Aufräumen beenden: die Dienst-Threads laufen noch.
  std::fflush(stdout);
  std::_Exit(0);
}
