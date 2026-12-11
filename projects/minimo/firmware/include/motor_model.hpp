// Einfaches Modell eines BLDC-Motors mit Hall-Sensoren für Tests und die
// Simulation auf dem PC. Kein Anspruch auf Genauigkeit: Es soll nur prüfen,
// dass Kalibrierung, Kommutierung, Tacho und Regler zusammenpassen.
//
// Strom: Spannungszeiger minus Gegen-EMK durch den Wicklungswiderstand
// (Induktivität vernachlässigt). Moment proportional zum Querstrom. Die
// Konstanten sind so gewählt, dass die Mechanik wie früher reagiert:
// accel = Beschleunigung bei Betrag 1 im Stand, friction = Dämpfung, davon
// 90 % Gegen-EMK und 10 % Reibung. Im Leerlauf fließt dann etwa 10 % des
// Stroms im Stand.
#pragma once

#include <cmath>
#include <cstdint>

#include "motor_logic.hpp"

namespace motor {

class Model {
 public:
  // offset_deg: Versatz der Hall-Sensoren, reversed: umgekehrte Reihenfolge,
  // perm: Vertauschung der Hall-Leitungen (0..5)
  Model(float offset_deg, bool reversed, int perm, float accel = 4000.0f, float friction = 6.0f)
      : offset_(offset_deg), reversed_(reversed), perm_(perm), accel_(accel), friction_(friction) {}

  // Akkuspannung und Wicklungswiderstand je Phase (halber Wert Phase-Phase)
  void set_electrical(float vbat, float r_phase) {
    vbat_ = vbat;
    r_ = r_phase;
  }

  void set_locked(bool l) { locked_ = l; }
  void set_load(float l) { load_ = l; }  // Gegenmoment in rad/s²

  // dt in Sekunden, Tastgrade 0..1, enabled = Endstufen an
  void step(float dt, const float duty[3], bool enabled) {
    // Spannungszeiger aus den Tastgraden (Clarke), Phasenamplitude in V
    const float a = duty[0], b = duty[1], c = duty[2];
    const float va = (2.0f / 3.0f) * (a - 0.5f * (b + c)) * vbat_;
    const float vb = (2.0f / 3.0f) * (std::sqrt(3.0f) / 2.0f) * (b - c) * vbat_;
    // kt: Beschleunigung je A Querstrom; ke: Gegen-EMK je rad/s (V)
    const float kt = accel_ * std::sqrt(3.0f) * r_ / vbat_;
    const float ke = 0.9f * friction_ * r_ / kt;
    if (enabled) {
      const float ea = -ke * omega_ * std::sin(theta_), eb = ke * omega_ * std::cos(theta_);
      ia_ = (va - ea) / r_;
      ib_ = (vb - eb) / r_;
    } else {
      ia_ = ib_ = 0;  // Phasen hochohmig
    }
    if (locked_) {
      omega_ = 0;
      return;
    }
    float acc = 0;
    if (enabled) {
      const float iq = -ia_ * std::sin(theta_) + ib_ * std::cos(theta_);
      acc = kt * iq - 0.1f * friction_ * omega_;
    } else {
      acc -= 0.5f * friction_ * omega_;
    }
    if (omega_ > 0) {
      acc -= load_;
    } else if (omega_ < 0) {
      acc += load_;
    }
    omega_ += acc * dt;
    theta_ += omega_ * dt;
    theta_ = std::fmod(theta_, 2 * kPi);
    if (theta_ < 0) theta_ += 2 * kPi;
  }

  // Phasenströme in A (Augenblickswerte, ia + ib + ic = 0)
  float phase_current(int k) const {
    const float c = std::cos(k * 2 * kPi / 3), s = std::sin(k * 2 * kPi / 3);
    return ia_ * c + ib_ * s;
  }
  float current_amplitude() const { return std::sqrt(ia_ * ia_ + ib_ * ib_); }

  // Messausgänge SOA/SOB/SOC des DRV8316 in Volt (Nullpunkt mid, gain V/A)
  void csa(float gain, float out[3], float mid = 1.65f) const {
    for (int k = 0; k < 3; ++k) out[k] = mid + gain * phase_current(k);
  }

  uint8_t hall() const {
    static constexpr uint8_t kSeq[6] = {1, 3, 2, 6, 4, 5};
    float deg = theta_ * 180.0f / kPi;
    if (reversed_) deg = -deg;
    deg = wrap_deg(deg + offset_);
    const uint8_t code = kSeq[static_cast<int>(deg / 60.0f) % 6];
    // Leitungen vertauschen
    static constexpr uint8_t kPerm[6][3] = {{0, 1, 2}, {0, 2, 1}, {1, 0, 2}, {1, 2, 0}, {2, 0, 1}, {2, 1, 0}};
    uint8_t out = 0;
    for (int i = 0; i < 3; ++i) {
      if (code & (1u << i)) out |= static_cast<uint8_t>(1u << kPerm[perm_][i]);
    }
    return out;
  }

  float omega() const { return omega_; }  // elektrisch, rad/s

 private:
  float offset_;
  bool reversed_;
  int perm_;
  float accel_;
  float friction_;
  float theta_ = 0.7f;
  float omega_ = 0;
  float load_ = 0;
  bool locked_ = false;
  float vbat_ = 18.0f;
  float r_ = 1.25f;
  float ia_ = 0, ib_ = 0;  // Stromzeiger (alpha/beta), A
};

}  // namespace motor
