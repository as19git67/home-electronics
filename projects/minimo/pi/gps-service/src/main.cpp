// minimo-gps-service: GpsService für den ZED-F9P am Raspberry Pi.
//
//   minimo-gps-service [--port /dev/ttyAMA0 | --port replay:datei.ubx]
//                      [--bind 10.66.0.1] [--baud 921600]
//
// --bind muss die Adresse sein, auf der auch mower_comms_v2 lauscht
// (bind_ip, beim Minimo die SLIP-Schnittstelle sl0 mit 10.66.0.1).
#include <unistd.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <xbot-service/Io.hpp>
#include <xbot-service/portable/system.hpp>

#include "gps_service.hpp"

namespace {

constexpr uint16_t kGpsServiceId = 6;  // xbot::service_ids::GPS

void usage(const char* argv0) {
  std::fprintf(stderr, "Aufruf: %s [--port GERÄT|replay:DATEI] [--bind IP] [--baud N]\n", argv0);
}

}  // namespace

int main(int argc, char** argv) {
  std::string port_spec = "/dev/ttyAMA0";
  std::string bind_ip = "10.66.0.1";
  uint32_t baud = 921600;
  for (int i = 1; i < argc; i++) {
    const bool has_value = i + 1 < argc;
    if (!std::strcmp(argv[i], "--port") && has_value) {
      port_spec = argv[++i];
    } else if (!std::strcmp(argv[i], "--bind") && has_value) {
      bind_ip = argv[++i];
    } else if (!std::strcmp(argv[i], "--baud") && has_value) {
      baud = static_cast<uint32_t>(std::strtoul(argv[++i], nullptr, 10));
    } else {
      usage(argv[0]);
      return 2;
    }
  }

  // Feste Knotenkennung "GP", unabhängig von der MAC-Adresse des Pi
  xbot::service::system::initSystem(0x4750);

  auto port = make_port(port_spec);
  static GpsService gps{kGpsServiceId, *port};
  if (!gps.StartReader(baud)) {
    std::fprintf(stderr, "%s lässt sich nicht öffnen\n", port_spec.c_str());
    return 1;
  }
  gps.start();
  if (!xbot::service::Io::start(bind_ip.c_str())) {
    std::fprintf(stderr, "Io::start(%s) fehlgeschlagen\n", bind_ip.c_str());
    return 1;
  }
  std::printf("bereit\n");
  std::fflush(stdout);

  for (;;) pause();
}
