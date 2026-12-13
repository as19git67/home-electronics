// Folientastatur des minimo: fünf Tasten (Power, Start, OK, Kalender, Home)
// und fünf LEDs. Reine Logik ohne Hardwarezugriff, wie power_logic.hpp:
// läuft auf dem STM32 (InputService) und im Test auf dem PC (test/).
//
// Tasten an OpenMower (InputService, Dienst 7): ROS schickt die Liste der
// Eingänge als JSON (Register "Input Configs", heatshrink-komprimiert),
// Treiber -> Liste von Eingängen, z. B.
//   {"gpio": [...], "minimo": [{"id": "start"}, {"id": "home", "invert": false}]}
// Die Nummer (idx) eines Eingangs ist seine Stelle in dieser Liste über alle
// Treiber hinweg, in der Reihenfolge des JSON (ROS zählt genauso). Eingänge
// des Treibers "minimo" sind die Tasten der Folie; Eingänge anderer Treiber
// gibt es hier nicht, sie belegen nur ihre Nummer. Gemeldet wird wie bei
// fw-openmower-v2: Drücken ACTIVE, Loslassen INACTIVE und danach SHORT
// (ab Entprellzeit) oder LONG (ab "Long Press Time").
//
// LEDs: siehe leds().
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace keypad {

enum Key : uint8_t { kPower = 0, kStart, kOk, kCalendar, kHome, kKeyCount };

// Namen der Tasten im JSON ("id"); "kalender" geht auch
constexpr const char* kKeyIds[kKeyCount] = {"power", "start", "ok", "calendar", "home"};
constexpr const char* kDriver = "minimo";

inline int key_from_id(const char* s, size_t n) {
  for (int k = 0; k < kKeyCount; ++k) {
    if (std::strlen(kKeyIds[k]) == n && std::memcmp(kKeyIds[k], s, n) == 0) return k;
  }
  if (n == 8 && std::memcmp("kalender", s, n) == 0) return kCalendar;
  return -1;
}

// Wie InputEventType in input_service.json
enum EventType : uint8_t { kActive = 0, kInactive = 1, kShort = 2, kLong = 3 };

struct Event {
  uint8_t idx;
  uint8_t type;
};

constexpr uint8_t kMaxInputs = 64;  // Bitmaske "Active Inputs" ist 64 Bit breit

struct InputCfg {
  int8_t key = -1;  // -1: Eingang eines anderen Treibers (hier nie aktiv)
  bool invert = false;
};

class Inputs {
 public:
  void clear() { count_ = 0; }

  bool add(const InputCfg& c) {
    if (count_ >= kMaxInputs) return false;
    cfg_[count_] = c;
    active_[count_] = false;
    since_[count_] = 0;
    ++count_;
    return true;
  }

  uint8_t count() const { return count_; }
  const InputCfg& cfg(uint8_t idx) const { return cfg_[idx]; }

  void set_times(uint32_t debounce_ms, uint32_t long_ms) {
    debounce_ms_ = debounce_ms;
    long_ms_ = long_ms;
  }

  // pressed: Rohzustand je Taste (true = gedrückt), sim: Bitmaske
  // "Simulated Inputs" von ROS (je idx). emit(Event) für jedes Ereignis.
  template <typename Emit>
  void update(uint32_t now_ms, const bool pressed[kKeyCount], uint64_t sim, Emit&& emit) {
    for (int k = 0; k < kKeyCount; ++k) {
      Debounce& d = keys_[k];
      if (pressed[k] != d.raw) {
        d.raw = pressed[k];
        d.raw_since = now_ms;
      }
      if (d.raw != d.state && now_ms - d.raw_since >= debounce_ms_) d.state = d.raw;
    }
    for (uint8_t i = 0; i < count_; ++i) {
      bool a = cfg_[i].key >= 0 && (keys_[cfg_[i].key].state != cfg_[i].invert);
      a = a || ((sim >> i) & 1u);
      if (a == active_[i]) continue;
      active_[i] = a;
      if (a) {
        since_[i] = now_ms;
        emit(Event{i, kActive});
      } else {
        const uint32_t dur = now_ms - since_[i];
        emit(Event{i, kInactive});
        if (dur >= long_ms_) {
          emit(Event{i, kLong});
        } else if (dur >= debounce_ms_) {
          emit(Event{i, kShort});
        }
      }
    }
  }

  uint64_t active() const {
    uint64_t m = 0;
    for (uint8_t i = 0; i < count_; ++i) {
      if (active_[i]) m |= uint64_t(1) << i;
    }
    return m;
  }

  bool key_down(Key k) const { return keys_[k].state; }

 private:
  struct Debounce {
    bool raw = false, state = false;
    uint32_t raw_since = 0;
  };
  Debounce keys_[kKeyCount];
  InputCfg cfg_[kMaxInputs];
  bool active_[kMaxInputs]{};
  uint32_t since_[kMaxInputs]{};
  uint8_t count_ = 0;
  uint32_t debounce_ms_ = 10, long_ms_ = 500;  // Vorgaben aus input_service.json
};

// ---------------------------------------------------------------------------
// Konfiguration aus dem JSON von ROS lesen. Kleiner Parser nur für diese
// Struktur: Objekt (Treiber) -> Liste -> Objekte; in den Eingängen zählen
// "id" (Text) und "invert" (true/false), alles andere (z. B. "type",
// "emergency") wird übersprungen.
// ---------------------------------------------------------------------------
class ConfigParser {
 public:
  ConfigParser(const char* s, size_t n) : s_(s), n_(n) {}

  bool parse(Inputs& out) {
    out.clear();
    ws();
    if (!eat('{')) return false;
    ws();
    if (eat('}')) return end();
    for (;;) {
      const char* drv;
      size_t drv_n;
      if (!string(drv, drv_n)) return false;
      ws();
      if (!eat(':')) return false;
      ws();
      const bool ours = drv_n == std::strlen(kDriver) && std::memcmp(drv, kDriver, drv_n) == 0;
      if (!input_list(out, ours)) return false;
      ws();
      if (eat(',')) {
        ws();
        continue;
      }
      if (!eat('}')) return false;
      return end();
    }
  }

 private:
  bool end() {
    ws();
    return p_ == n_;
  }

  bool input_list(Inputs& out, bool ours) {
    if (!eat('[')) return false;
    ws();
    if (eat(']')) return true;
    for (;;) {
      InputCfg c;
      if (!input(c, ours)) return false;
      if (!out.add(c)) return false;
      ws();
      if (eat(',')) {
        ws();
        continue;
      }
      return eat(']');
    }
  }

  bool input(InputCfg& c, bool ours) {
    if (!eat('{')) return false;
    ws();
    bool have_id = false;
    if (eat('}')) return !ours;
    for (;;) {
      const char* k;
      size_t kn;
      if (!string(k, kn)) return false;
      ws();
      if (!eat(':')) return false;
      ws();
      if (ours && kn == 2 && std::memcmp(k, "id", 2) == 0) {
        const char* v;
        size_t vn;
        if (!string(v, vn)) return false;
        const int key = key_from_id(v, vn);
        if (key < 0) return false;  // unbekannte Taste: Konfiguration ablehnen
        c.key = static_cast<int8_t>(key);
        have_id = true;
      } else if (ours && kn == 6 && std::memcmp(k, "invert", 6) == 0) {
        if (!boolean(c.invert)) return false;
      } else if (!skip_value()) {
        return false;
      }
      ws();
      if (eat(',')) {
        ws();
        continue;
      }
      if (!eat('}')) return false;
      return !ours || have_id;
    }
  }

  bool skip_value(int depth = 0) {
    if (depth > 8 || p_ >= n_) return false;
    const char c = s_[p_];
    if (c == '"') {
      const char* v;
      size_t vn;
      return string(v, vn);
    }
    if (c == '{' || c == '[') {
      const char close = c == '{' ? '}' : ']';
      ++p_;
      ws();
      if (eat(close)) return true;
      for (;;) {
        if (c == '{') {
          const char* k;
          size_t kn;
          if (!string(k, kn)) return false;
          ws();
          if (!eat(':')) return false;
          ws();
        }
        if (!skip_value(depth + 1)) return false;
        ws();
        if (eat(',')) {
          ws();
          continue;
        }
        return eat(close);
      }
    }
    // Zahl, true, false, null
    const size_t start = p_;
    while (p_ < n_ && (std::strchr("+-.0123456789eEtruefalsn", s_[p_]) != nullptr) && s_[p_] != '\0') ++p_;
    return p_ > start;
  }

  bool boolean(bool& v) {
    if (n_ - p_ >= 4 && std::memcmp(s_ + p_, "true", 4) == 0) {
      p_ += 4;
      v = true;
      return true;
    }
    if (n_ - p_ >= 5 && std::memcmp(s_ + p_, "false", 5) == 0) {
      p_ += 5;
      v = false;
      return true;
    }
    return false;
  }

  // Text ohne Escape-Auflösung (Namen der Tasten brauchen keine)
  bool string(const char*& v, size_t& vn) {
    if (!eat('"')) return false;
    v = s_ + p_;
    while (p_ < n_ && s_[p_] != '"') {
      if (s_[p_] == '\\') ++p_;
      ++p_;
    }
    if (p_ >= n_) return false;
    vn = static_cast<size_t>(s_ + p_ - v);
    ++p_;
    return true;
  }

  bool eat(char c) {
    if (p_ < n_ && s_[p_] == c) {
      ++p_;
      return true;
    }
    return false;
  }

  void ws() {
    while (p_ < n_ && (s_[p_] == ' ' || s_[p_] == '\n' || s_[p_] == '\r' || s_[p_] == '\t')) ++p_;
  }

  const char* s_;
  size_t n_;
  size_t p_ = 0;
};

// ---------------------------------------------------------------------------
// LEDs der Folie (Vorschlag, am Gerät anpassen):
//  Power    an, solange der Mäher läuft; blinkt schnell beim Herunterfahren
//           (auf dem STM32 direkt in der Power-Aufgabe)
//  OK       an: ROS verbunden, kein Notaus; blinkt schnell: Notaus aktiv
//           (Stopptaste, Anheben, Sperre); aus: kein ROS
//  Start    an: Mähen (High-Level AUTONOMOUS)
//  Kalender an: Kartieren (High-Level RECORDING)
//  Home     an: auf der Ladestation; blinkt langsam: lädt
// Nach dem Einschalten 1 s alle an (Lampentest).
// ---------------------------------------------------------------------------
constexpr uint32_t kLampTestMs = 1000;

// High-Level-Zustand wie HighLevelStatus in high_level_service.json
// (untere 6 Bit Zustand, obere 2 Bit Unterzustand)
enum HighLevel : uint8_t { kHlUnknown = 0, kHlIdle = 1, kHlAutonomous = 2, kHlRecording = 3 };
constexpr uint8_t kHlStateMask = 0x3F;

struct LedInputs {
  uint32_t now_ms;
  bool shutting_down;
  bool ros_alive;
  bool emergency;
  uint8_t high_level;  // HighLevelStatus roh
  bool docked, charging;
};

inline uint8_t leds(const LedInputs& in) {
  if (in.now_ms < kLampTestMs) return (1u << kKeyCount) - 1;
  const bool fast = (in.now_ms % 200) < 100;
  const bool slow = (in.now_ms % 1000) < 500;
  uint8_t m = 0;
  auto set = [&m](Key k, bool on) {
    if (on) m |= static_cast<uint8_t>(1u << k);
  };
  set(kPower, in.shutting_down ? fast : true);
  set(kOk, in.ros_alive && (in.emergency ? fast : true));
  const uint8_t hl = in.ros_alive ? (in.high_level & kHlStateMask) : kHlUnknown;
  set(kStart, hl == kHlAutonomous);
  set(kCalendar, hl == kHlRecording);
  set(kHome, in.docked && (in.charging ? slow : true));
  return m;
}

}  // namespace keypad
