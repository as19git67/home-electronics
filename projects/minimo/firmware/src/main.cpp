// Minimo-Firmware, STM32G474VET6 auf hauptplatine_mp2759.
//
// Stand: Grundgerüst. Sicherer Startzustand aller Ausgänge, Selbsthaltung
// und Ein/Aus mit Herunterfahren des Pi, Status-LED. Motorregelung,
// IMU, Lader und die OpenMower-Dienste folgen (siehe README.md).
#include "board.hpp"
#include "gpio.hpp"
#include "power_logic.hpp"
#include "systime.hpp"

namespace {

// Alles in einen sicheren Zustand, bevor irgendetwas anderes passiert.
// Die Selbsthaltung kommt zuerst: der Einschaltdruck dauert nur kurz.
void safe_outputs() {
  gpio::output(board::kPowerHold, true);
  gpio::output(board::kDrvOffSet, true);   // Endstufen aus
  gpio::output(board::kDrvEnable, false);
  gpio::output(board::kDrvNSleep, false);  // Treiber schlafen
  for (const board::Motor* m : board::kMotors) {
    for (board::Pin p : m->pwm) gpio::output(p, false);
    gpio::input(m->nfault, gpio::Pull::kUp);
  }
  gpio::output(board::kChgOff, false);     // Laden ohne Firmware freigegeben, bleibt so
  gpio::output(board::kPi5vOff, false);    // Pi und Nav-Platine an
  gpio::open_drain(board::kPiShutdownReq, true);
  gpio::output(board::kBuzzer, false);
  gpio::output(board::kLed, false);
  gpio::output(board::kImuCs, true);

  gpio::input(board::kPowerButton, gpio::Pull::kNone);  // externer Teiler 220k/47k
  gpio::input(board::kPiAlive, gpio::Pull::kDown);      // ohne Pi: "läuft noch"
  gpio::input(board::kChgNAcok, gpio::Pull::kUp);
  gpio::input(board::kChgStat, gpio::Pull::kUp);
  gpio::input(board::kDrvOffRead, gpio::Pull::kNone);
}

void apply(const power::Outputs& o) {
  gpio::write(board::kPiShutdownReq, !o.pi_shutdown_req);  // aktiv = Low ziehen
  gpio::write(board::kPi5vOff, o.rail_5v_off);
  gpio::write(board::kPowerHold, o.hold);
}

bool led_pattern(power::State s, uint32_t now) {
  switch (s) {
    case power::State::kWaitRelease:
    case power::State::kOn:
      return (now % 1000) < 50;  // kurzes Blitzen: läuft
    case power::State::kPiShutdown:
    case power::State::kPiSettle:
      return (now % 200) < 100;  // schnell: fährt herunter
    default:
      return true;
  }
}

}  // namespace

int main() {
  safe_outputs();
  systime::init();

  power::Logic pwr;
  uint32_t last = systime::millis();
  for (;;) {
    const uint32_t now = systime::millis();
    if (now == last) {
      __WFI();
      continue;
    }
    last = now;
    pwr.update({now, gpio::read(board::kPowerButton), gpio::read(board::kPiAlive)});
    apply(pwr.outputs());
    gpio::write(board::kLed, led_pattern(pwr.state(), now));
  }
}
