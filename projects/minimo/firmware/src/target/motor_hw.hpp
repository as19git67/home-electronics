#pragma once

#include <cstdint>

namespace motor_hw {
// PWM-Timer, Hall-Eingänge und den Regeltakt (TIM6, 10 kHz) starten.
// Weckt die DRV8316 (nSLEEP), die Endstufen bleiben über DRVOFF/EN aus,
// bis hal::set_motors_allowed(true) kommt.
void init();
// Zahl der Regeltakte seit dem Start (Lebenszeichen für den Watchdog)
uint32_t tick_count();
}  // namespace motor_hw
