// Umrechnung der ADC-Messwerte der Hauptplatine in physikalische Größen.
// Werte aus projects/minimo/hauptplatine.py und bausteine.py; reine
// Funktionen, damit sie auf dem PC getestet werden können.
#pragma once

#include <cmath>
#include <cstdint>

namespace analog {

constexpr float kVref = 3.3f;     // ADC-Referenz = 3,3-V-Schiene (ANNAHME: ohne VREFINT-Korrektur)
constexpr float kFullScale = 4095.0f;

inline float volts(uint16_t raw) { return raw * kVref / kFullScale; }

// Akkuspannung: Teiler 100k / 12k
constexpr float kVbatDivider = (100.0f + 12.0f) / 12.0f;
// Ladekontakte: Teiler 100k / 10k
constexpr float kDockDivider = (100.0f + 10.0f) / 10.0f;
// Akkustrom: INA181A3 (100 V/V) am 5-mΩ-Shunt, REF 1,65 V -> 0,5 V/A.
// ANNAHME: positiv = Strom in den Akku (Laden), Shunt VBAT -> BAT_PROT.
constexpr float kIbatVoltsPerAmp = 100.0f * 0.005f;
constexpr float kIbatRef = 1.65f;
// Motorströme: DRV8316 VREF = AVDD (~3,3 V), Ausgang um VREF/2. Dieselben
// Werte stehen als csa_gain in kMowerParams/kWheelParams (motor_logic.hpp).
constexpr float kCsaMid = 1.65f;
constexpr float kCsaGainMower = 0.15f;  // V/A, GAIN an AGND
constexpr float kCsaGainWheel = 0.30f;  // V/A, GAIN offen

inline float vbat(float v_adc) { return v_adc * kVbatDivider; }
inline float vdock(float v_adc) { return v_adc * kDockDivider; }
inline float ibat(float v_adc) { return (v_adc - kIbatRef) / kIbatVoltsPerAmp; }
inline float phase_current(float v_adc, float gain) { return (v_adc - kCsaMid) / gain; }

// Effektivwert aus drei Phasenströmen (Augenblickswerte, Summe ~0)
inline float phase_rms(float ia, float ib, float ic) { return std::sqrt((ia * ia + ib * ib + ic * ic) / 3.0f); }

// Akku-NTC mit 10k Pull-up an 3,3 V.
// ANNAHME: NTC 10 kΩ bei 25 °C, B = 3950 (Typ unbekannt, Akku ausmessen).
constexpr float kNtcR25 = 10000.0f;
constexpr float kNtcBeta = 3950.0f;
constexpr float kNtcPullup = 10000.0f;
inline float ntc_celsius(float v_adc) {
  if (v_adc <= 0.01f || v_adc >= kVref - 0.01f) return NAN;  // kurzgeschlossen oder offen
  const float r = kNtcPullup * v_adc / (kVref - v_adc);
  const float inv_t = 1.0f / 298.15f + std::log(r / kNtcR25) / kNtcBeta;
  return 1.0f / inv_t - 273.15f;
}

// Kennwiderstand 3,9 kΩ mit 10k Pull-up: 0,93 V; ohne Akku 3,3 V
inline bool battery_present(float v_id) { return v_id < 2.0f; }

}  // namespace analog
