// Auswertung langsamer Sensoren (Kippen). Reine Logik.
// Der Minimo hat keinen Regensensor; an OpenMower geht immer "kein Regen".
#pragma once

#include <cmath>
#include <cstdint>

namespace sensors {

// Kippen aus der Beschleunigung (IMU im Fahrzeugsystem, z nach oben).
// Meldet, wenn die Hochachse länger als kHoldUs um mehr als kMaxDeg von der
// Senkrechten abweicht, und erst wieder frei unter kMaxDeg - 5°.
// ANNAHME: 35° (der Mäher fährt bis etwa 25° Hangneigung).
class Tilt {
 public:
  static constexpr float kMaxDeg = 35.0f;
  static constexpr float kHystDeg = 5.0f;
  static constexpr uint32_t kHoldUs = 500'000;

  static float angle_deg(const float acc[3]) {
    const float n = std::sqrt(acc[0] * acc[0] + acc[1] * acc[1] + acc[2] * acc[2]);
    if (n < 1.0f) return 0.0f;  // freier Fall oder keine Daten: nichts melden
    float c = acc[2] / n;
    c = c > 1.0f ? 1.0f : (c < -1.0f ? -1.0f : c);
    return std::acos(c) * 57.29578f;
  }

  bool update(uint32_t now_us, bool valid, const float acc[3]) {
    if (!valid) {
      pending_ = false;
      return tilted_;
    }
    const float a = angle_deg(acc);
    const bool want = tilted_ ? a > kMaxDeg - kHystDeg : a > kMaxDeg;
    if (want == tilted_) {
      pending_ = false;
    } else if (!want) {
      tilted_ = false;  // Freigabe sofort, der Notaus hält ohnehin LATCH
      pending_ = false;
    } else if (!pending_) {
      pending_ = true;
      since_us_ = now_us;
    } else if (now_us - since_us_ >= kHoldUs) {
      tilted_ = true;
      pending_ = false;
    }
    return tilted_;
  }
  bool tilted() const { return tilted_; }

 private:
  bool tilted_ = false;
  bool pending_ = false;
  uint32_t since_us_ = 0;
};

}  // namespace sensors
