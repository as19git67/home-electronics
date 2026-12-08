// Einfaches Modell eines BLDC-Motors mit Hall-Sensoren für Tests und die
// Simulation auf dem PC. Kein Anspruch auf Genauigkeit: Es soll nur prüfen,
// dass Kalibrierung, Kommutierung, Tacho und Regler zusammenpassen.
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

  void set_locked(bool l) { locked_ = l; }
  void set_load(float l) { load_ = l; }  // Gegenmoment in rad/s²

  // dt in Sekunden, Tastgrade 0..1, enabled = Endstufen an
  void step(float dt, const float duty[3], bool enabled) {
    if (locked_) {
      omega_ = 0;
      return;
    }
    float acc = 0;
    if (enabled) {
      // Raumzeiger aus den Tastgraden (Clarke)
      const float a = duty[0], b = duty[1], c = duty[2];
      const float va = (2.0f / 3.0f) * (a - 0.5f * (b + c));
      const float vb = (2.0f / 3.0f) * (std::sqrt(3.0f) / 2.0f) * (b - c);
      const float mag = std::sqrt(va * va + vb * vb) * std::sqrt(3.0f);
      const float phi = std::atan2(vb, va);
      // Moment ~ Betrag * sin(Zeiger - Rotor); Haltemoment bei kleinem Winkel
      acc = accel_ * mag * std::sin(phi - theta_);
      // Gegen-EMK und Reibung
      acc -= friction_ * omega_;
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
};

}  // namespace motor
