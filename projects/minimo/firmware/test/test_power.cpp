// Tests der Ein/Aus-Logik auf dem PC: g++ -std=c++17 -I../include test_power.cpp
#include <cstdio>
#include <cstdlib>

#include "power_logic.hpp"

using power::Logic;
using power::State;

static int failures = 0;

#define CHECK(cond)                                                \
  do {                                                             \
    if (!(cond)) {                                                 \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #cond); \
      ++failures;                                                  \
    }                                                              \
  } while (0)

// Simuliert t_ms Millisekunden mit festen Eingängen.
static uint32_t run(Logic& l, uint32_t now, uint32_t t_ms, bool button, bool pi_off = false) {
  for (uint32_t i = 0; i < t_ms; ++i) l.update({now++, button, pi_off});
  return now;
}

static void einschalten_haelt_und_wartet_auf_loslassen() {
  Logic l;
  uint32_t t = run(l, 0, 5000, true);  // Einschaltdruck lange gehalten
  CHECK(l.state() == State::kWaitRelease);
  CHECK(l.outputs().hold);
  t = run(l, t, 50, false);
  CHECK(l.state() == State::kOn);
  CHECK(l.outputs().hold && !l.outputs().rail_5v_off && !l.outputs().pi_shutdown_req);
}

static void kurzer_druck_schaltet_nicht_aus() {
  Logic l;
  uint32_t t = run(l, 0, 100, false);
  t = run(l, t, 1500, true);
  t = run(l, t, 100, false);
  CHECK(l.state() == State::kOn);
}

static void prellen_wird_ignoriert() {
  Logic l;
  uint32_t t = run(l, 0, 100, false);
  for (int i = 0; i < 200; ++i) t = run(l, t, 10, i % 2 == 0);  // 2 s Prellen
  CHECK(l.state() == State::kOn);
}

static void langer_druck_faehrt_pi_herunter_und_schaltet_ab() {
  Logic l;
  uint32_t t = run(l, 0, 100, false);
  t = run(l, t, 2100, true);
  CHECK(l.state() == State::kPiShutdown);
  CHECK(l.outputs().pi_shutdown_req && l.outputs().hold && !l.outputs().rail_5v_off);
  t = run(l, t, 3000, false);  // Pi fährt herunter
  CHECK(l.state() == State::kPiShutdown);
  t = run(l, t, 10, false, true);  // gpio-poweroff kommt
  CHECK(l.state() == State::kPiSettle);
  t = run(l, t, power::kPiSettleMs + 10, false, true);
  CHECK(l.state() == State::kRailOff);
  CHECK(l.outputs().rail_5v_off && l.outputs().hold);
  t = run(l, t, power::kRailOffMs + 10, false, true);
  CHECK(l.state() == State::kOff);
  CHECK(!l.outputs().hold && l.outputs().rail_5v_off);
}

static void ohne_pi_nach_zeitlimit_aus() {
  Logic l;
  uint32_t t = run(l, 0, 100, false);
  l.request_shutdown();
  t = run(l, t, 1, false);
  CHECK(l.state() == State::kPiShutdown);
  t = run(l, t, power::kPiTimeoutMs + 10, false);
  CHECK(l.state() == State::kRailOff);
  t = run(l, t, power::kRailOffMs + 10, false);
  CHECK(!l.outputs().hold);
}

int main() {
  einschalten_haelt_und_wartet_auf_loslassen();
  kurzer_druck_schaltet_nicht_aus();
  prellen_wird_ignoriert();
  langer_druck_faehrt_pi_herunter_und_schaltet_ab();
  ohne_pi_nach_zeitlimit_aus();
  if (failures) {
    std::printf("%d Fehler\n", failures);
    return EXIT_FAILURE;
  }
  std::printf("alle Tests bestanden\n");
  return EXIT_SUCCESS;
}
