// Regelung eines BLDC-Motors mit Hall-Sensoren am DRV8316CT (3x-PWM-Modus).
//
// Reine Logik ohne Hardware: Channel::tick() bekommt Zeit, Hall-Zustand und
// nFAULT und liefert die drei Tastgrade (0..1) für INHA/INHB/INHC.
//
// Warum Sinus/SVPWM statt Blockkommutierung: Auf der Hauptplatine hängen die
// INLx aller drei Treiber gemeinsam an DRV_EN. Eine Phase kann deshalb nicht
// einzeln hochohmig geschaltet werden; alle drei Phasen werden immer getaktet
// und der Spannungszeiger über Raumzeigermodulation gestellt.
//
// Ablauf je Motor:
//  1. Hall-Kalibrierung beim ersten Fahrbefehl nach dem Start: Der Zeiger
//     dreht mit kleiner Spannung zwei elektrische Umdrehungen, der Rotor folgt;
//     daraus ergibt sich, welcher Hall-Zustand zu welchem Winkel gehört
//     (Reihenfolge, Drehsinn und Versatz der Sensoren müssen nicht bekannt sein).
//  2. Betrieb: Zeiger 90° vor der Mitte des aktuellen Hall-Sektors, Betrag aus
//     dem Drehzahlregler (Vorsteuerung + PI) oder direkt (Mähmotor).
//  3. Tacho: jeder Hall-Wechsel zählt ±1, daraus Drehzahl in Schritten/s.
//  4. Blockiert: hoher Betrag ohne Bewegung -> Pause, Status STALLED.
#pragma once

#include <cmath>
#include <cstdint>

namespace motor {

// Statuswerte wie ESCStatus in OpenMower (mower_msgs/ESCStatus)
enum class Status : uint8_t { kDisconnected = 99, kError = 100, kStalled = 150, kOk = 200, kRunning = 201 };

constexpr float kPi = 3.14159265358979f;

inline float wrap_deg(float a) {
  a = std::fmod(a, 360.0f);
  return a < 0 ? a + 360.0f : a;
}

// Differenz b - a im Bereich -180..180
inline float diff_deg(float a, float b) {
  float d = wrap_deg(b - a);
  return d > 180.0f ? d - 360.0f : d;
}

// Raumzeigermodulation: Betrag m (0..1, 1 = größte lineare Außenleiterspannung
// = Akkuspannung) unter Winkel angle_deg -> Tastgrade 0..1, Mittelwert 0,5.
inline void svpwm(float m, float angle_deg, float duty[3]) {
  if (m < 0) m = 0;
  if (m > 1) m = 1;
  const float th = angle_deg * kPi / 180.0f;
  const float k = m / std::sqrt(3.0f);
  const float v[3] = {k * std::cos(th), k * std::cos(th - 2 * kPi / 3), k * std::cos(th + 2 * kPi / 3)};
  const float hi = std::fmax(v[0], std::fmax(v[1], v[2]));
  const float lo = std::fmin(v[0], std::fmin(v[1], v[2]));
  const float off = -(hi + lo) / 2;
  for (int i = 0; i < 3; ++i) duty[i] = 0.5f + v[i] + off;
}

// Zuordnung Hall-Zustand (0..7) -> Mittelwinkel des Sektors (elektrisch, Grad)
struct HallTable {
  float center[8];
  bool valid = false;
  bool known(uint8_t h) const { return valid && h >= 1 && h <= 6 && center[h] >= 0; }
};

// Kalibrierung: Zeiger in 15°-Schritten über zwei elektrische Umdrehungen
class Calibrator {
 public:
  static constexpr float kMagnitude = 0.12f;      // ca. 2,5 V bei 21 V
  static constexpr uint32_t kAlignUs = 400'000;   // erste Lage halten
  static constexpr uint32_t kStepUs = 60'000;
  static constexpr int kStepsPerTurn = 24;
  static constexpr int kSteps = 2 * kStepsPerTurn;

  void start(uint32_t now_us) {
    active_ = true;
    failed_ = false;
    step_ = -1;
    since_ = now_us;
    for (auto& s : sx_) s = 0;
    for (auto& s : sy_) s = 0;
    for (auto& n : n_) n = 0;
  }

  bool active() const { return active_; }
  bool failed() const { return failed_; }

  // Liefert den Winkel des Zeigers; nach dem letzten Schritt active() == false
  float tick(uint32_t now_us, uint8_t hall) {
    const uint32_t hold = step_ < 0 ? kAlignUs : kStepUs;
    if (now_us - since_ >= hold) {
      if (step_ >= 0) record(angle(), hall);  // Rotor hat sich auf den Zeiger gestellt
      ++step_;
      since_ = now_us;
      if (step_ >= kSteps) finish();
    }
    return angle();
  }

  const HallTable& table() const { return table_; }

 private:
  float angle() const { return step_ < 0 ? 0.0f : wrap_deg(step_ * 360.0f / kStepsPerTurn); }

  void record(float a, uint8_t h) {
    if (h > 7) return;
    sx_[h] += std::cos(a * kPi / 180);
    sy_[h] += std::sin(a * kPi / 180);
    ++n_[h];
  }

  void finish() {
    active_ = false;
    HallTable t{};
    for (int h = 0; h < 8; ++h) t.center[h] = -1;
    int states = 0;
    for (int h = 1; h <= 6; ++h) {
      if (n_[h] < 2) continue;
      t.center[h] = wrap_deg(std::atan2(sy_[h], sx_[h]) * 180 / kPi);
      ++states;
    }
    // Plausibel: alle sechs Zustände, ungültige (0, 7) nie, Nachbarn ca. 60° auseinander
    bool ok = states == 6 && n_[0] == 0 && n_[7] == 0;
    for (int h = 1; ok && h <= 6; ++h) {
      float nearest = 360;
      for (int g = 1; g <= 6; ++g) {
        if (g != h) nearest = std::fmin(nearest, std::fabs(diff_deg(t.center[h], t.center[g])));
      }
      ok = nearest > 40 && nearest < 80;
    }
    t.valid = ok;
    failed_ = !ok;
    table_ = t;
  }

  bool active_ = false;
  bool failed_ = false;
  int step_ = 0;
  uint32_t since_ = 0;
  float sx_[8]{}, sy_[8]{};
  int n_[8]{};
  HallTable table_{};
};

// Tacho und Drehzahl aus den Hall-Wechseln
class Tacho {
 public:
  static constexpr uint32_t kStopUs = 300'000;  // ohne Wechsel: Stillstand

  void update(uint32_t now_us, const HallTable& t, uint8_t hall) {
    if (!t.known(hall)) return;
    if (!have_last_) {
      last_ = hall;
      have_last_ = true;
      last_edge_us_ = now_us;
      return;
    }
    if (hall != last_) {
      const int steps = static_cast<int>(std::lround(diff_deg(t.center[last_], t.center[hall]) / 60.0f));
      ticks_ += steps;
      const uint32_t dt = now_us - last_edge_us_;
      if (dt > 0 && steps != 0 && dt < kStopUs) {
        speed_ = steps * 1e6f / static_cast<float>(dt);
      } else {
        speed_ = 0;  // erste Flanke nach Stillstand: noch keine Drehzahl
      }
      last_edge_us_ = now_us;
      last_ = hall;
    } else {
      const uint32_t since = now_us - last_edge_us_;
      if (since >= kStopUs) {
        speed_ = 0;
      } else if (speed_ != 0 && since > 0) {
        // Ohne neue Flanke höchstens so schnell, wie die Zeit seit der letzten zulässt
        const float bound = 1e6f / static_cast<float>(since);
        if (std::fabs(speed_) > bound) speed_ = speed_ > 0 ? bound : -bound;
      }
    }
  }

  int32_t ticks() const { return ticks_; }
  float speed() const { return speed_; }  // Hall-Schritte je Sekunde, mit Vorzeichen

 private:
  bool have_last_ = false;
  uint8_t last_ = 0;
  uint32_t last_edge_us_ = 0;
  int32_t ticks_ = 0;
  float speed_ = 0;
};

struct Params {
  bool speed_control;          // true: Sollwert in Schritten/s mit Regler; false: Betrag direkt
  float max_speed;             // Schritte/s bei Betrag 1 (Vorsteuerung)
  float kp, ki;                // je Schritt/s Abweichung
  float slew_per_s;            // größte Änderung des Betrags je Sekunde
  float stall_magnitude;       // ab diesem Betrag ohne Bewegung blockiert
  uint32_t stall_us;
  uint32_t stall_pause_us;
};

constexpr Params kWheelParams{true, 1500.0f, 0.0004f, 0.004f, 3.0f, 0.25f, 1'000'000, 2'000'000};
constexpr Params kMowerParams{false, 0, 0, 0, 0.5f, 0.3f, 1'500'000, 3'000'000};

class Channel {
 public:
  explicit Channel(const Params& p) : p_(p) {}

  // Sollwert: Rad in Schritten/s, Mähmotor als Betrag -1..1
  void set_target(float t) { target_ = t; }
  float target() const { return target_; }

  // Freigabe aller Endstufen (Not-Aus frei). Ohne Freigabe kein Strom, Regler zurück.
  void set_enabled(bool en) { enabled_ = en; }

  // Aufruf mit fester Rate (Ziel 10 kHz). Liefert die Tastgrade.
  void tick(uint32_t now_us, uint8_t hall, bool fault, float duty[3]) {
    const float dt = have_time_ ? static_cast<float>(now_us - last_us_) * 1e-6f : 0.0f;
    last_us_ = now_us;
    have_time_ = true;

    if (cal_.active()) {
      const float a = cal_.tick(now_us, hall);
      if (!cal_.active()) {
        table_ = cal_.table();
        if (cal_.failed()) cal_failed_ = true;
      }
      if (!enabled_) cal_.start(now_us);  // abgebrochen: beim nächsten Befehl neu
      svpwm(enabled_ && cal_.active() ? Calibrator::kMagnitude : 0, a, duty);
      fault_ = fault;
      return;
    }

    tacho_.update(now_us, table_, hall);
    fault_ = fault || (table_.valid && !table_.known(hall));

    float want = 0;
    if (enabled_ && !fault_ && !cal_failed_) {
      if (target_ != 0 && !table_.valid) {
        cal_.start(now_us);
        svpwm(0, 0, duty);
        out_ = 0;
        return;
      }
      want = control(dt);
    } else {
      integ_ = 0;
    }

    // Anstieg begrenzen (auch beim Abbremsen, z. B. Mähmesser)
    const float step = p_.slew_per_s * dt;
    if (want > out_ + step) {
      out_ += step;
    } else if (want < out_ - step) {
      out_ -= step;
    } else {
      out_ = want;
    }
    if (!enabled_) out_ = 0;  // Not-Aus: sofort, Endstufen sind ohnehin aus

    stall_check(now_us);
    if (stalled_) out_ = 0;

    if (table_.valid && table_.known(hall) && out_ != 0) {
      const float a = table_.center[hall] + (out_ > 0 ? 90.0f : -90.0f);
      svpwm(std::fabs(out_), a, duty);
    } else {
      svpwm(0, 0, duty);  // alle Phasen 50 %: keine Spannung, Motor gebremst
    }
  }

  Status status() const {
    if (fault_ || cal_failed_) return Status::kError;
    if (stalled_) return Status::kStalled;
    return tacho_.speed() != 0 ? Status::kRunning : Status::kOk;
  }

  bool calibrating() const { return cal_.active(); }
  bool calibrated() const { return table_.valid; }
  int32_t ticks() const { return tacho_.ticks(); }
  float speed() const { return tacho_.speed(); }
  float output() const { return out_; }

 private:
  float control(float dt) {
    if (!p_.speed_control) return clamp(target_);
    if (target_ == 0) {
      integ_ = 0;
      return 0;
    }
    const float err = target_ - tacho_.speed();
    integ_ += p_.ki * err * dt;
    integ_ = clamp(integ_);
    return clamp(target_ / p_.max_speed + p_.kp * err + integ_);
  }

  void stall_check(uint32_t now_us) {
    if (stalled_) {
      if (now_us - stall_since_ >= p_.stall_pause_us) {
        stalled_ = false;
        moving_since_ = now_us;
        integ_ = 0;
      }
      return;
    }
    if (std::fabs(out_) < p_.stall_magnitude || tacho_.speed() != 0) {
      moving_since_ = now_us;
    } else if (now_us - moving_since_ >= p_.stall_us) {
      stalled_ = true;
      stall_since_ = now_us;
      out_ = 0;
      integ_ = 0;
    }
  }

  static float clamp(float v) { return v > 1 ? 1 : (v < -1 ? -1 : v); }

  Params p_;
  Calibrator cal_;
  HallTable table_{};
  Tacho tacho_;
  bool enabled_ = false;
  bool fault_ = false;
  bool cal_failed_ = false;
  bool stalled_ = false;
  bool have_time_ = false;
  uint32_t last_us_ = 0;
  uint32_t moving_since_ = 0;
  uint32_t stall_since_ = 0;
  float target_ = 0;
  float out_ = 0;
  float integ_ = 0;
};

}  // namespace motor
