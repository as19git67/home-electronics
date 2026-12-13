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
// Motoren: Gegenmoment (rad/s²) und Blockade je Motor (motors::Id)
void set_motor_load(int m, float load);
float motor_load(int m);
void set_motor_locked(int m, bool locked);
bool motor_locked(int m);
// Folientastatur: Taste k (keypad::Key) gedrückt
void set_key(int k, bool pressed);
}  // namespace sim
