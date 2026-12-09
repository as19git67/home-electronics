// Töne für den Magnetsummer (PD12, TIM4_CH1, Rechteck). Reine Logik.
//
// - parse_sequence(): Notenfolge "freq:dauer[:...] ..." wie die RPC
//   PlaySequence von OpenMower v2 (Felder nach der Dauer werden ignoriert,
//   der Summer kann weder LFO noch Wellenform).
// - Player: spielt eine Notenfolge ab, optional wiederholt; tick() liefert
//   Frequenz und Tastgrad für den Timer.
// - pattern(): eingebaute Tonfolgen je SoundId (die Definitionen von ROS,
//   ein komprimiertes JSON mit MP3s und Synthesizer-Daten, nutzt der Summer
//   nicht).
// - Announcer: erzeugt aus Zustandswechseln (Notaus, ROS, Laden, Akku) die
//   SoundId, die gespielt werden soll.
#pragma once

#include <cstddef>
#include <cstdint>

namespace sound {

struct Note {
  uint16_t freq;  // Hz, 0 = Pause
  uint16_t ms;
};

constexpr uint8_t kMaxNotes = 16;

inline uint8_t parse_sequence(const char* text, size_t len, Note* notes, uint8_t max) {
  uint8_t n = 0;
  size_t i = 0;
  auto sep = [](char c) { return c == ' ' || c == ',' || c == ';' || c == '\t'; };
  auto digit = [](char c) { return c >= '0' && c <= '9'; };
  while (i < len) {
    while (i < len && sep(text[i])) ++i;
    if (i >= len || text[i] == '\0') break;
    uint32_t field[2] = {0, 0};
    int fields = 0;
    for (;;) {
      if (i >= len || !digit(text[i])) return 0;  // Zahl erwartet
      uint32_t v = 0;
      while (i < len && digit(text[i])) {
        v = v * 10 + static_cast<uint32_t>(text[i] - '0');
        if (v > 0xFFFF) v = 0xFFFF;
        ++i;
      }
      if (fields < 2) field[fields] = v;
      ++fields;
      if (i < len && text[i] == ':') {
        ++i;
        continue;
      }
      break;
    }
    if (fields < 2) return 0;
    if (i < len && !sep(text[i]) && text[i] != '\0') return 0;
    if (n < max) notes[n++] = {static_cast<uint16_t>(field[0]), static_cast<uint16_t>(field[1])};
  }
  return n;
}

struct Output {
  uint16_t freq;  // 0 = still
  float duty;     // 0 ... 0,5
};

class Player {
 public:
  void set_master_volume(uint8_t v) { master_ = v > 100 ? 100 : v; }
  uint8_t master_volume() const { return master_; }

  // false, wenn gerade etwas spielt und preempt nicht gesetzt ist
  bool play(uint32_t now_ms, const Note* notes, uint8_t count, uint8_t volume, bool preempt, uint16_t repeat_ms = 0) {
    if (count == 0) return false;
    if (playing() && !preempt) return false;
    if (count > kMaxNotes) count = kMaxNotes;
    for (uint8_t i = 0; i < count; ++i) notes_[i] = notes[i];
    count_ = count;
    volume_ = volume > 100 ? 100 : volume;
    repeat_ms_ = repeat_ms;
    start(now_ms);
    return true;
  }

  void stop() {
    count_ = 0;
    repeat_ms_ = 0;
  }
  bool playing() const { return count_ > 0; }

  Output tick(uint32_t now_ms) {
    while (count_ > 0) {
      if (idx_ < count_) {
        if (now_ms - note_start_ < notes_[idx_].ms) {
          const Note& n = notes_[idx_];
          const float duty = 0.5f * (master_ / 100.0f) * (volume_ / 100.0f);
          return n.freq == 0 || duty <= 0.0f ? Output{0, 0} : Output{n.freq, duty};
        }
        note_start_ += notes_[idx_].ms;
        ++idx_;
        continue;
      }
      // Ende der Folge: Pause bis zur Wiederholung oder fertig
      if (repeat_ms_ == 0) {
        count_ = 0;
        break;
      }
      if (now_ms - note_start_ < repeat_ms_) return {0, 0};
      start(note_start_ + repeat_ms_);
    }
    return {0, 0};
  }

 private:
  void start(uint32_t t) {
    idx_ = 0;
    note_start_ = t;
  }

  Note notes_[kMaxNotes]{};
  uint8_t count_ = 0, idx_ = 0;
  uint8_t volume_ = 100, master_ = 80;
  uint16_t repeat_ms_ = 0;
  uint32_t note_start_ = 0;
};

// SoundId-Werte wie definitions-open-mower (sound_service.json)
enum Id : uint8_t {
  kBootPing = 0,
  kBootComplete = 1,
  kSuccess = 2,
  kWarning = 3,
  kError = 4,
  kEmergency = 5,
  kEmergencyCleared = 6,
  kRosConnected = 7,
  kRosDisconnected = 8,
  kLowBattery = 14,
  kChargingStart = 15,
  kChargingDone = 16,
  kShutdownSafe = 17,
  kLiftTriggered = 26,
  kStopButton = 27,
};

// ANNAHME: Resonanz des Magnetsummers (12 x 9,5 mm) um 2,7 kHz
constexpr uint16_t kHi = 2700, kMid = 2300, kLo = 1800;

struct Pattern {
  const Note* notes;
  uint8_t count;
};

inline Pattern pattern(uint8_t id) {
  static constexpr Note kShort[] = {{kHi, 80}};
  static constexpr Note kBoot[] = {{kLo, 80}, {0, 40}, {kMid, 80}, {0, 40}, {kHi, 120}};
  static constexpr Note kOk[] = {{kMid, 80}, {0, 40}, {kHi, 80}};
  static constexpr Note kWarn[] = {{kMid, 200}, {0, 100}, {kMid, 200}};
  static constexpr Note kErr[] = {{kLo, 400}};
  static constexpr Note kAlarm[] = {{kHi, 100}, {0, 60}, {kHi, 100}, {0, 60}, {kHi, 100}};
  static constexpr Note kCleared[] = {{kHi, 80}, {0, 40}, {kLo, 120}};
  static constexpr Note kDown[] = {{kHi, 80}, {0, 40}, {kMid, 80}, {0, 40}, {kLo, 150}};
  static constexpr Note kBattery[] = {{kLo, 150}, {0, 150}, {kLo, 150}, {0, 150}, {kLo, 150}};
  static constexpr Note kCharge[] = {{kLo, 60}, {0, 30}, {kMid, 60}, {0, 30}, {kHi, 60}};
  static constexpr Note kDone[] = {{kHi, 300}};
  switch (id) {
    case kBootComplete:
      return {kBoot, 5};
    case kSuccess:
    case kRosConnected:
      return {kOk, 3};
    case kWarning:
      return {kWarn, 3};
    case kError:
      return {kErr, 1};
    case kEmergency:
    case kLiftTriggered:
    case kStopButton:
      return {kAlarm, 5};
    case kEmergencyCleared:
      return {kCleared, 3};
    case kRosDisconnected:
    case kShutdownSafe:
      return {kDown, 5};
    case kLowBattery:
      return {kBattery, 5};
    case kChargingStart:
      return {kCharge, 5};
    case kChargingDone:
      return {kDone, 1};
    default:
      return {kShort, 1};
  }
}

// Ansagen aus Zustandswechseln. update() liefert die SoundId oder -1.
class Announcer {
 public:
  struct Inputs {
    bool ros_alive;   // Notaus ohne TIMEOUT_HIGH_LEVEL
    bool stop;        // Notaus-Grund STOP
    bool lift;        // LIFT oder LIFT_MULTIPLE
    bool latched;     // LATCH
    bool charging;
    bool charge_done;
    bool docked;
    float battery;    // 0 ... 1
  };

  int update(const Inputs& in) {
    if (first_) {
      first_ = false;
      last_ = in;
      low_ = in.battery < kLowOn && !in.docked;
      return kBootComplete;
    }
    int id = -1;
    const bool was_alarm = last_.stop || last_.lift;
    const bool alarm = in.stop || in.lift;
    if (alarm && !was_alarm) {
      id = in.stop ? kStopButton : kLiftTriggered;
    } else if (!in.latched && last_.latched && !alarm) {
      id = kEmergencyCleared;
    } else if (in.ros_alive != last_.ros_alive) {
      id = in.ros_alive ? kRosConnected : kRosDisconnected;
    } else if (in.charging && !last_.charging) {
      id = kChargingStart;
    } else if (in.charge_done && !last_.charge_done) {
      id = kChargingDone;
    } else if (!low_ && !in.docked && in.battery < kLowOn) {
      low_ = true;
      id = kLowBattery;
    }
    if (low_ && (in.docked || in.battery > kLowOff)) low_ = false;
    last_ = in;
    return id;
  }

  static constexpr float kLowOn = 0.15f, kLowOff = 0.25f;

 private:
  bool first_ = true;
  bool low_ = false;
  Inputs last_{};
};

}  // namespace sound
