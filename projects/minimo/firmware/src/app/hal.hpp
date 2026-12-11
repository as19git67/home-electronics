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

// Analogwerte als Spannung am ADC-Pin (gefiltert). Umrechnung in
// include/analog.hpp.
struct Analog {
  bool valid;
  float vbat;          // PB14
  float vdock;         // PD13
  float ibat;          // PC4 (INA181)
  float ntc;           // PB15
  float bat_id;        // PB11
};
// Motorströme laufen nicht hier durch, sondern PWM-synchron im Regeltakt
// (motors::tick_all).
Analog read_analog();

// Lader MP2759A freigeben (false = PD10 hoch, VLIM tief)
void set_charger_enabled(bool enabled);

// IMU im Sensor-Koordinatensystem: m/s² und rad/s
struct Imu {
  bool ok;
  float acc[3];
  float gyro[3];
};
Imu read_imu();

// Summer: Rechteck mit freq_hz und Tastgrad duty (0 ... 0,5); freq 0 = aus
void set_buzzer(uint16_t freq_hz, float duty);

// Tiefentladeschutz: Pi herunterfahren und Strom aus
void request_power_off();

}  // namespace hal
