// Ladesteuerung für den MP2759A und Akkuüberwachung. Reine Logik.
//
// Der MP2759A lädt selbst mit Konstantstrom/Konstantspannung (1,19 A,
// 20,75 V). Weil er Akku- und Systemstrom zusammen misst, greift seine eigene
// Ladeabschaltung nicht sicher; die Firmware misst den Akkustrom am
// 5-mΩ-Shunt und schaltet über VLIM (PD10 High) ab (docs/lader-mp2759.md).
//
// Abläufe:
//  - Nicht angedockt: nichts zu tun, Lader bleibt freigegeben.
//  - Angedockt: laden, bis die Spannung nahe der Ladeschlussspannung ist und
//    der Strom kHoldUs lang unter dem Abschaltstrom liegt -> fertig, Lader aus.
//    Unter der Nachladeschwelle wieder laden.
//  - Kein Akku, Temperatur außerhalb 0...45 °C, Überspannung oder zu lange
//    Ladezeit -> Lader aus ("Fault"), bis zum nächsten Andocken bzw. bis die
//    Ursache weg ist (Temperatur).
//  - ROS kann das Laden sperren (Eingang "Charging Allowed").
//  - Tiefentladeschutz: Nicht angedockt und länger als kCriticalUs unter der
//    kritischen Spannung -> shutdown_request (Pi herunterfahren, Strom aus).
#pragma once

#include <cmath>
#include <cstdint>

namespace charge {

enum class State : uint8_t { kNotDocked, kCharging, kDone, kDisabled, kNoBattery, kTemperature, kOvervoltage, kTimeout };

struct Params {
  float charge_voltage = 20.75f;     // MP2759A, VB 64,9k (5 x 4,15 V)
  float termination_current = 0.10f; // A
  float recharge_fraction = 0.952f;  // von charge_voltage
  float critical_high = 21.25f;      // 4,25 V/Zelle
  float critical_low = 15.0f;        // 3,0 V/Zelle
  float empty_voltage = 16.0f;       // 0 %
  float full_voltage = 20.5f;        // 100 %
};

struct Inputs {
  uint32_t now_us;
  float vbat;     // V
  float ibat;     // A, positiv = Laden
  float vdock;    // V an den Ladekontakten
  bool battery_present;
  float temp_c;   // Akku-NTC, NaN = unbekannt
  bool allowed;   // von ROS
};

constexpr float kDockedAbove = 18.0f;       // Station 28,4 V Leerlauf
constexpr float kCvMargin = 0.25f;          // "nahe Ladeschluss"
constexpr uint32_t kHoldUs = 10'000'000;    // Strom so lange unter dem Abschaltstrom
constexpr uint32_t kMaxChargeUs = 6u * 3600u * 1'000'000u;  // Sicherheitszeit
constexpr uint32_t kCriticalUs = 10'000'000;
constexpr float kTempMin = 0.0f, kTempMax = 45.0f, kTempHyst = 3.0f;

class Logic {
 public:
  void set_params(const Params& p) { p_ = p; }
  const Params& params() const { return p_; }

  void update(const Inputs& in) {
    const bool docked = in.vdock > kDockedAbove;
    update_critical(in, docked);
    if (!docked) {
      state_ = State::kNotDocked;
      timed_out_ = false;
      overvolt_ = false;
      return;
    }
    if (state_ == State::kNotDocked) {
      charge_start_us_ = in.now_us;
      state_ = State::kCharging;
      low_current_ = false;
    }
    // Sperren mit Vorrang
    if (!in.battery_present) {
      state_ = State::kNoBattery;
      return;
    }
    if (in.vbat > p_.critical_high) overvolt_ = true;
    if (overvolt_) {
      state_ = State::kOvervoltage;
      return;
    }
    if (temp_blocked(in.temp_c)) {
      state_ = State::kTemperature;
      return;
    }
    if (timed_out_) {
      state_ = State::kTimeout;
      return;
    }
    if (!in.allowed) {
      state_ = State::kDisabled;
      return;
    }
    if (state_ != State::kCharging && state_ != State::kDone) {
      // Sperre aufgehoben: neu beginnen
      state_ = State::kCharging;
      charge_start_us_ = in.now_us;
      low_current_ = false;
    }

    if (state_ == State::kCharging) {
      if (in.now_us - charge_start_us_ >= kMaxChargeUs) {
        timed_out_ = true;
        state_ = State::kTimeout;
        return;
      }
      const bool near_cv = in.vbat >= p_.charge_voltage - kCvMargin;
      if (near_cv && in.ibat < p_.termination_current) {
        if (!low_current_) {
          low_current_ = true;
          low_since_us_ = in.now_us;
        } else if (in.now_us - low_since_us_ >= kHoldUs) {
          state_ = State::kDone;
        }
      } else {
        low_current_ = false;
      }
    } else if (state_ == State::kDone) {
      if (in.vbat < p_.charge_voltage * p_.recharge_fraction) {
        state_ = State::kCharging;
        charge_start_us_ = in.now_us;
        low_current_ = false;
      }
    }
  }

  State state() const { return state_; }
  // Lader freigeben (PD10 tief). Nicht angedockt bleibt er frei, damit ohne
  // Firmware-Eingriff sofort geladen wird (wie die Hardware ohne Firmware).
  bool charger_enabled() const { return state_ == State::kNotDocked || state_ == State::kCharging; }
  bool shutdown_request() const { return shutdown_; }

  float percent(float vbat) const {
    const float span = p_.full_voltage - p_.empty_voltage;
    if (!(span > 0.1f)) return 0.0f;
    const float f = (vbat - p_.empty_voltage) / span;
    return f < 0.0f ? 0.0f : (f > 1.0f ? 1.0f : f);
  }

  // Wortlaut wie fw-openmower-v2 (charger.hpp), höchstens 24 Zeichen
  const char* status_text(float vbat) const {
    switch (state_) {
      case State::kNotDocked:
      case State::kDisabled:
        return "Not Charging";
      case State::kCharging:
        return vbat >= p_.charge_voltage - kCvMargin ? "Taper Charge (CV)" : "Fast Charge (CC)";
      case State::kDone:
        return "Done";
      case State::kNoBattery:
        return "No Battery";
      default:
        return "Fault";
    }
  }

 private:
  bool temp_blocked(float t) {
    if (std::isnan(t)) {
      temp_bad_ = true;  // NTC offen oder kurzgeschlossen: nicht laden
    } else if (temp_bad_) {
      temp_bad_ = !(t > kTempMin + kTempHyst && t < kTempMax - kTempHyst);
    } else {
      temp_bad_ = t < kTempMin || t > kTempMax;
    }
    return temp_bad_;
  }

  void update_critical(const Inputs& in, bool docked) {
    if (docked || !in.battery_present || !(in.vbat < p_.critical_low) || in.vbat < 1.0f) {
      critical_ = false;  // < 1 V: Messung kaputt, nicht abschalten
      return;
    }
    if (!critical_) {
      critical_ = true;
      critical_since_us_ = in.now_us;
    } else if (in.now_us - critical_since_us_ >= kCriticalUs) {
      shutdown_ = true;
    }
  }

  Params p_;
  State state_ = State::kNotDocked;
  uint32_t charge_start_us_ = 0;
  bool low_current_ = false;
  uint32_t low_since_us_ = 0;
  bool temp_bad_ = false;
  bool overvolt_ = false;
  bool timed_out_ = false;
  bool critical_ = false;
  uint32_t critical_since_us_ = 0;
  bool shutdown_ = false;
};

}  // namespace charge
