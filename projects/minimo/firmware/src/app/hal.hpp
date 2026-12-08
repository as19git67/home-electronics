// Schnittstelle der Dienste zur Hardware. Umgesetzt für den STM32
// (src/target/hal_target.cpp) und für die Simulation auf dem PC
// (src/sim/hal_sim.cpp).
#pragma once

#include <cstdint>

namespace hal {

struct EmergencyInputs {
  bool stop_pressed;     // Hall der Stopptaste meldet Magnet
  bool drvoff_external;  // DRVOFF ist hoch, ohne dass die Firmware es verlangt (Not-Aus-Stecker)
  uint8_t lifted;        // Zahl der Säulen-Sensoren, die Anheben melden
};

EmergencyInputs read_emergency_inputs();

// Endstufen freigeben (false = DRVOFF hoch). Die Stopptaste schaltet
// zusätzlich in Hardware ab, unabhängig von diesem Aufruf.
void set_motors_allowed(bool allowed);

}  // namespace hal
