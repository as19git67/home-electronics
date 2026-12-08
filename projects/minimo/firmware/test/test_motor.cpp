// Tests der Motorregelung gegen das Modell (include/motor_model.hpp)
#include <cstdio>
#include <cstdlib>
#include <initializer_list>

#include "motor_logic.hpp"
#include "motor_model.hpp"

using namespace motor;

static int failures = 0;

#define CHECK(cond)                                                 \
  do {                                                              \
    if (!(cond)) {                                                  \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #cond); \
      ++failures;                                                   \
    }                                                               \
  } while (0)

constexpr uint32_t kTickUs = 100;  // 10 kHz wie auf dem STM32

struct Rig {
  Channel ch;
  Model m;
  uint32_t t = 0;
  Rig(const Params& p, Model model) : ch(p), m(model) {}
  void run(uint32_t us, bool fault = false) {
    for (uint32_t i = 0; i < us / kTickUs; ++i) {
      float d[3];
      ch.tick(t, m.hall(), fault, d);
      m.step(kTickUs * 1e-6f, d, true);
      t += kTickUs;
    }
  }
};

static void svpwm_grenzen() {
  float d[3];
  for (int a = 0; a < 360; a += 7) {
    svpwm(1.0f, static_cast<float>(a), d);
    for (float x : d) CHECK(x >= -1e-4f && x <= 1.0001f);
  }
  svpwm(0, 123, d);
  for (float x : d) CHECK(std::fabs(x - 0.5f) < 1e-6f);
}

static void kalibrierung_alle_varianten() {
  for (int perm = 0; perm < 6; ++perm) {
    for (int rev = 0; rev < 2; ++rev) {
      for (float off : {0.0f, 17.0f, 130.0f, 299.0f}) {
        Rig r(kWheelParams, Model(off, rev != 0, perm));
        r.ch.set_enabled(true);
        r.ch.set_target(300);
        r.run(5'000'000);
        if (!r.ch.calibrated()) {
          std::printf("  Kalibrierung fehlgeschlagen: perm %d rev %d off %.0f\n", perm, rev, off);
        }
        CHECK(r.ch.calibrated());
        // Drehzahl erreicht (±15 %)
        CHECK(std::fabs(r.ch.speed() - 300) < 45);
        CHECK(r.ch.status() == Status::kRunning);
      }
    }
  }
}

static void rueckwaerts_und_tacho() {
  Rig r(kWheelParams, Model(42, false, 3));
  r.ch.set_enabled(true);
  r.ch.set_target(-400);
  r.run(4'000'000);
  CHECK(r.ch.speed() < -340 && r.ch.speed() > -460);
  const int32_t t0 = r.ch.ticks();
  r.run(1'000'000);
  const int32_t d = r.ch.ticks() - t0;
  CHECK(d < -340 && d > -460);  // Tacho passt zur Drehzahl
}

static void stillstand_bei_sollwert_null() {
  Rig r(kWheelParams, Model(0, true, 1));
  r.ch.set_enabled(true);
  r.ch.set_target(300);
  r.run(4'000'000);
  r.ch.set_target(0);
  r.run(2'000'000);
  CHECK(r.ch.speed() == 0);
  CHECK(r.ch.output() == 0);
  CHECK(r.ch.status() == Status::kOk);
}

static void blockiert_erkannt() {
  Rig r(kWheelParams, Model(80, false, 0));
  r.ch.set_enabled(true);
  r.ch.set_target(300);
  r.run(4'000'000);
  r.m.set_locked(true);
  r.run(1'500'000);
  CHECK(r.ch.status() == Status::kStalled);
  CHECK(r.ch.output() == 0);
  r.m.set_locked(false);
  r.run(4'000'000);
  CHECK(r.ch.status() == Status::kRunning);
}

static void notaus_sofort_aus() {
  Rig r(kWheelParams, Model(10, false, 0));
  r.ch.set_enabled(true);
  r.ch.set_target(300);
  r.run(4'000'000);
  r.ch.set_enabled(false);
  r.run(kTickUs);
  CHECK(r.ch.output() == 0);
}

static void ohne_freigabe_keine_kalibrierung() {
  Rig r(kWheelParams, Model(10, false, 0));
  r.ch.set_target(300);
  r.run(3'000'000);
  CHECK(!r.ch.calibrated());
  CHECK(r.ch.speed() == 0);
}

static void maehmotor_direkt_mit_rampe() {
  Rig r(kMowerParams, Model(200, true, 4));
  r.ch.set_enabled(true);
  r.ch.set_target(1.0f);
  r.run(3'000'000);  // Kalibrierung ca. 3,3 s
  r.run(3'000'000);
  CHECK(r.ch.calibrated());
  CHECK(r.ch.output() > 0.99f);
  CHECK(r.ch.speed() > 100);
  r.ch.set_target(0);
  r.run(1'000'000);
  CHECK(r.ch.output() > 0.4f && r.ch.output() < 0.6f);  // bremst langsam (0,5/s)
}

static void hall_fehler() {
  Rig r(kWheelParams, Model(0, false, 0));
  r.ch.set_enabled(true);
  r.ch.set_target(300);
  r.run(4'000'000);
  r.run(kTickUs, true);  // nFAULT
  CHECK(r.ch.status() == Status::kError);
}

int main() {
  svpwm_grenzen();
  kalibrierung_alle_varianten();
  rueckwaerts_und_tacho();
  stillstand_bei_sollwert_null();
  blockiert_erkannt();
  notaus_sofort_aus();
  ohne_freigabe_keine_kalibrierung();
  maehmotor_direkt_mit_rampe();
  hall_fehler();
  if (failures) {
    std::printf("%d Fehler\n", failures);
    return EXIT_FAILURE;
  }
  std::printf("alle Tests bestanden\n");
  return EXIT_SUCCESS;
}
