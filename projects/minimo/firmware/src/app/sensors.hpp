// Langsame Sensoren (100 Hz): Akku, Lader, IMU, Kippen. Motorströme kommen
// aus dem Regeltakt (motors::state).
// update() ruft auf dem STM32 eine eigene Aufgabe auf, in der Simulation
// ein Thread. Die Dienste lesen nur die Ergebnisse.
#pragma once

#include <cstdint>

#include "charge_logic.hpp"

namespace sensors {

constexpr uint32_t kPeriodUs = 10'000;

void update(uint32_t now_us);

struct Power {
  float vbat, vdock, ibat, temp_c, percent;
  bool battery_present, charger_enabled;
  charge::State state;
  const char* status;
};
Power power();

// Achsen wie ImuService: ax ay az (m/s²) gx gy gz (rad/s), umsortiert
struct Imu {
  bool ok;
  double axes[6];
};
Imu imu();
bool tilted();

float motor_current(uint8_t motor_id);  // Effektivwert in A (aus motors::state)

// Von den Diensten gesetzt
void set_charge_params(const charge::Params& p);
void set_charging_allowed(bool allowed);
// Wie Register AxisRemap: +-1..3 je Fahrzeugachse; ungültig -> unverändert
bool set_axis_remap(const int8_t remap[3]);

}  // namespace sensors
