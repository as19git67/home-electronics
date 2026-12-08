// Ein/Aus-Logik mit Selbsthaltung (PD5) und Power-Taster (PD6).
//
// Reine Logik ohne Hardwarezugriff: update() bekommt die Eingänge und die
// Zeit, die Ausgänge stehen danach in outputs(). So läuft dieselbe Logik
// auf dem STM32 (src/power.cpp) und im Test auf dem PC (test/).
//
// Ablauf:
//  1. Der Tastendruck schaltet über den PNP den 3,3-V-Wandler ein, der
//     STM32 startet und setzt sofort die Selbsthaltung (hold = true).
//  2. Erst nach dem Loslassen zählt ein neuer langer Druck (sonst würde der
//     Einschaltdruck gleich wieder ausschalten).
//  3. Langer Druck (oder request_shutdown() vom Pi/ROS): Herunterfahren des
//     Pi anfordern (gpio-shutdown auf GPIO6), auf gpio-poweroff (GPIO26)
//     warten, höchstens kPiTimeoutMs.
//  4. 5-V-Wandler aus, kurz warten, Selbsthaltung lösen. Hält der Benutzer
//     den Taster noch, bleibt der Strom bis zum Loslassen an (Hardware).
#pragma once

#include <cstdint>

namespace power {

constexpr uint32_t kDebounceMs = 30;
constexpr uint32_t kLongPressMs = 2000;
constexpr uint32_t kPiTimeoutMs = 60000;
constexpr uint32_t kPiSettleMs = 1000;   // nach gpio-poweroff noch warten
constexpr uint32_t kRailOffMs = 200;     // 5 V aus, dann Selbsthaltung lösen

enum class State : uint8_t { kWaitRelease, kOn, kPiShutdown, kPiSettle, kRailOff, kOff };

struct Inputs {
  uint32_t now_ms;
  bool button;  // PD6 high = gedrückt (roh, entprellt wird hier)
  bool pi_off;  // PD9 high = Pi heruntergefahren (gpio-poweroff)
};

struct Outputs {
  bool hold = true;               // PD5
  bool pi_shutdown_req = false;   // PD15 (Open-Drain, aktiv = Low ziehen)
  bool rail_5v_off = false;       // PD14
};

class Logic {
 public:
  void update(const Inputs& in) {
    debounce(in);
    switch (state_) {
      case State::kWaitRelease:
        if (!pressed_) enter(State::kOn, in.now_ms);
        break;
      case State::kOn:
        if (shutdown_requested_ || (pressed_ && in.now_ms - pressed_since_ >= kLongPressMs)) {
          enter(State::kPiShutdown, in.now_ms);
        }
        break;
      case State::kPiShutdown:
        if (in.pi_off) {
          enter(State::kPiSettle, in.now_ms);
        } else if (in.now_ms - since_ >= kPiTimeoutMs) {
          enter(State::kRailOff, in.now_ms);
        }
        break;
      case State::kPiSettle:
        if (in.now_ms - since_ >= kPiSettleMs) enter(State::kRailOff, in.now_ms);
        break;
      case State::kRailOff:
        if (in.now_ms - since_ >= kRailOffMs) enter(State::kOff, in.now_ms);
        break;
      case State::kOff:
        break;
    }
  }

  // Herunterfahren ohne Tastendruck anfordern (z. B. vom High-Level).
  void request_shutdown() { shutdown_requested_ = true; }

  State state() const { return state_; }
  bool pressed() const { return pressed_; }

  Outputs outputs() const {
    Outputs o;
    o.pi_shutdown_req = state_ == State::kPiShutdown;
    o.rail_5v_off = state_ == State::kRailOff || state_ == State::kOff;
    o.hold = state_ != State::kOff;
    return o;
  }

 private:
  void enter(State s, uint32_t now) {
    state_ = s;
    since_ = now;
  }

  void debounce(const Inputs& in) {
    if (in.button != raw_) {
      raw_ = in.button;
      raw_since_ = in.now_ms;
    }
    if (raw_ != pressed_ && in.now_ms - raw_since_ >= kDebounceMs) {
      pressed_ = raw_;
      if (pressed_) pressed_since_ = in.now_ms;
    }
  }

  State state_ = State::kWaitRelease;
  uint32_t since_ = 0;
  bool raw_ = true;  // beim Start ist der Taster in der Regel noch gedrückt
  bool pressed_ = true;
  uint32_t raw_since_ = 0;
  uint32_t pressed_since_ = 0;
  bool shutdown_requested_ = false;
};

}  // namespace power
