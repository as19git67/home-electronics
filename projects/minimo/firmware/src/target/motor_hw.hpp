#pragma once

namespace motor_hw {
// PWM-Timer, Hall-Eingänge und den Regeltakt (TIM6, 10 kHz) starten.
// Weckt die DRV8316 (nSLEEP), die Endstufen bleiben über DRVOFF/EN aus,
// bis hal::set_motors_allowed(true) kommt.
void init();
}  // namespace motor_hw
