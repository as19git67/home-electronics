#pragma once

#include <cstdint>

namespace sim {
void set_stop(bool pressed);
void set_lifted(uint8_t n);
bool motors_allowed();
void set_docked(bool docked);
void set_battery_voltage(float v);
void set_battery_temp(float c);
void set_tilt_deg(float deg);  // Endstufen frei (DRVOFF tief)
}  // namespace sim
