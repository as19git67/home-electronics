// Hardwarezugriff der Dienste auf der Hauptplatine
#include "board.hpp"
#include "gpio.hpp"
#include "hal.hpp"
#include "hal_target.hpp"

namespace {
// ANNAHME (offen, siehe docs/hauptplatine.md): In Ruhe sitzt der Magnet der
// Schale vor dem Säulen-Hall (Ausgang Low); beim Anheben entfernt er sich
// (Ausgang High). Ist es umgekehrt, hier auf false setzen.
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
