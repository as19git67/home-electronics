// Hardwarezugriff der Dienste auf der Hauptplatine
#include "board.hpp"
#include "gpio.hpp"
#include "hal.hpp"
#include "hal_target.hpp"

namespace {
// Haube: In Ruhe steht der Magnet der Haube über dem Hall-Schalter der
// Nav-Platine (Ausgang Low). Anheben oder seitliches Verschieben (Stoß) und
// ein abgezogenes Kabel ergeben High (wie beim Original, HAL1503 unipolar).
constexpr bool kLiftedWhenHigh = true;

bool g_drvoff_commanded = true;
}  // namespace

hal::EmergencyInputs hal::read_emergency_inputs() {
  EmergencyInputs in{};
  in.stop_pressed = !gpio::read(board::kHallStop);  // Low = Magnet = gedrückt
  in.drvoff_external = gpio::read(board::kDrvOffRead) && !g_drvoff_commanded;
  for (board::Pin p : board::kHallLift) {
    if (gpio::read(p) == kLiftedWhenHigh) ++in.lifted;
  }
  return in;
}

void hal::set_motors_allowed(bool allowed) {
  g_drvoff_commanded = !allowed;
  // Abschalten: zuerst DRVOFF, dann EN (alle INLx tief = hochohmig).
  // Einschalten umgekehrt.
  if (allowed) {
    gpio::write(board::kDrvEnable, true);
    gpio::write(board::kDrvOffSet, false);
  } else {
    gpio::write(board::kDrvOffSet, true);
    gpio::write(board::kDrvEnable, false);
  }
}

namespace {
volatile bool g_power_off = false;
}

void hal::set_charger_enabled(bool enabled) { gpio::write(board::kChgOff, !enabled); }

void hal::request_power_off() { g_power_off = true; }

bool hal_target::power_off_requested() { return g_power_off; }

namespace {
constexpr board::Pin kKeys[5] = {board::kPowerButton, board::kKeyStart, board::kKeyOk, board::kKeyCalendar,
                                 board::kKeyHome};
constexpr board::Pin kLeds[5] = {board::kLedPower, board::kLedStart, board::kLedOk, board::kLedCalendar,
                                 board::kLedHome};
}  // namespace

void hal::read_keys(bool pressed[5]) {
  for (int i = 0; i < 5; ++i) pressed[i] = gpio::read(kKeys[i]);
}

void hal::set_keypad_leds(uint8_t mask) {
  for (int i = 1; i < 5; ++i) gpio::write(kLeds[i], (mask >> i) & 1u);  // Power-LED: Power-Aufgabe
}
