// Simulation der Firmware auf dem PC: dieselben Dienste mit dem Linux-Port
// des xbot_framework. Sensoren kommen zeilenweise über stdin:
//   stop 0|1      Stopptaste
//   lift <n>      Zahl der angehobenen Säulen
// Auf stdout steht jede Änderung der Motorfreigabe ("motors 0|1").
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <xbot-service/Io.hpp>
#include <xbot-service/portable/system.hpp>

#include "emergency_service.hpp"
#include "hal_sim.hpp"

int main(int argc, char** argv) {
  const char* bind_ip = argc > 1 ? argv[1] : "127.0.0.1";
  xbot::service::system::initSystem(0x4d4d);  // feste Kennung "MM"

  static EmergencyService emergency{1};
  emergency.start();
  if (!xbot::service::Io::start(bind_ip)) {
    std::fprintf(stderr, "Io::start(%s) fehlgeschlagen\n", bind_ip);
    return 1;
  }
  std::printf("bereit\n");
  std::fflush(stdout);

  std::string cmd;
  int value = 0;
  while (std::cin >> cmd >> value) {
    if (cmd == "stop") sim::set_stop(value != 0);
    if (cmd == "lift") sim::set_lifted(static_cast<uint8_t>(value));
  }
  // Ohne Aufräumen beenden: die Dienst-Threads laufen noch.
  std::fflush(stdout);
  std::_Exit(0);
}
