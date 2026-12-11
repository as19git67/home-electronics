// ADC der Hauptplatine: reguläre Gruppe für Akku, Lader und Ladekontakte
// (hal::read_analog), injizierte Gruppe für die Motorströme, ausgelöst von
// TIM1 in der PWM-Mitte.
#pragma once

namespace analog_hw {
// Wandler kalibrieren und einschalten; vor motor_hw::init() aufrufen
void init();
// Letzte Messung der Strommessausgänge in Volt, [Motor (motors::Id)][Phase A/B/C]
void read_phases(float v[3][3]);
}  // namespace analog_hw
