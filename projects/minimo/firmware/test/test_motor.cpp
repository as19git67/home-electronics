// Tests der Motorregelung gegen das Modell (include/motor_model.hpp)
#include <cmath>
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
  float gain;
  uint32_t t = 0;
  bool measure = true;   // Strommessung an den Kanal geben
  float peak = 0;        // größter Modellstrom seit reset_peak()
  double sum = 0;        // Mittel des Modellstroms seit reset_peak()
  uint32_t n = 0;
  Rig(const Params& p, Model model) : ch(p), m(model), gain(p.csa_gain) {
    // Wicklung: Rad 4,2 Ω, Mähmotor 2,5 Ω Phase-Phase
    m.set_electrical(18.0f, p.speed_control ? 2.1f : 1.25f);
  }
  void run(uint32_t us, bool fault = false) {
    for (uint32_t i = 0; i < us / kTickUs; ++i) {
      float d[3], v[3];
      m.csa(gain, v);
      ch.tick(t, m.hall(), fault, d, measure ? v : nullptr);
      m.step(kTickUs * 1e-6f, d, true);
      peak = std::fmax(peak, m.current_amplitude());
      sum += m.current_amplitude();
      ++n;
      t += kTickUs;
    }
  }
  void reset_peak() {
    peak = 0;
    sum = 0;
    n = 0;
  }
  float mean() const { return n ? static_cast<float>(sum / n) : 0.0f; }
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

static void strom_gemessen() {
  Rig r(kMowerParams, Model(15, false, 2));
  r.ch.set_enabled(true);
  r.ch.set_target(0.6f);
  r.run(6'000'000);
  r.m.set_load(800);  // Gegenmoment: deutlich mehr Strom als im Leerlauf
  r.run(500'000);
  r.reset_peak();
  r.run(200'000);
  std::printf("  Mähmotor Last: Modell %.2f A, gemessen %.2f A\n", r.mean(), r.ch.current());
  CHECK(r.mean() > 1.0f);
  CHECK(std::fabs(r.ch.current() - r.mean()) < 0.1f * r.mean() + 0.05f);
  // Volle Aussteuerung: nicht jede Lage messbar, Mittel trotzdem passend
  r.ch.set_target(1.0f);
  r.run(2'000'000);
  r.reset_peak();
  r.run(200'000);
  std::printf("  Mähmotor voll: Modell %.2f A, gemessen %.2f A\n", r.mean(), r.ch.current());
  CHECK(std::fabs(r.ch.current() - r.mean()) < 0.2f * r.mean() + 0.05f);
}

static void nullpunkt_gelernt() {
  Rig r(kWheelParams, Model(0, false, 0));
  // Messverstärker mit Versatz: Endstufen aus -> Nullpunkt lernen
  float d[3];
  const float v[3] = {1.70f, 1.60f, 1.66f};
  for (int i = 0; i < 5000; ++i) r.ch.tick(i * kTickUs, r.m.hall(), false, d, v);
  CHECK(std::fabs(r.ch.sense().offset(0) - 1.70f) < 0.002f);
  CHECK(std::fabs(r.ch.sense().offset(1) - 1.60f) < 0.002f);
  CHECK(r.ch.current() < 0.01f);
}

static void stromgrenze_haelt() {
  Rig r(kMowerParams, Model(15, false, 2));
  r.ch.set_enabled(true);
  r.ch.set_target(1.0f);
  r.run(7'000'000);
  r.m.set_load(3000);  // mehr Gegenmoment, als 5 A schaffen: ohne Grenze ca. 8 A
  r.reset_peak();
  r.run(1'000'000);
  std::printf("  Stromgrenze: %.2f A (Grenze %.1f A), Spitze %.2f A, Betrag %.2f\n", r.ch.current(),
              kMowerParams.i_limit, r.peak, r.ch.output());
  CHECK(r.ch.limiting());
  CHECK(r.ch.current() < kMowerParams.i_limit * 1.1f);
  CHECK(r.peak < kMowerParams.i_trip);
  CHECK(r.ch.output() < 0.9f);
  // Messer steht unter der Grenze: nach stall_us blockiert, nicht Überstrom
  r.run(2'000'000);
  CHECK(r.ch.status() == Status::kStalled);
  CHECK(!r.ch.overcurrent());
  r.m.set_load(0);
  r.run(kMowerParams.stall_pause_us + 3'000'000);
  CHECK(r.ch.status() == Status::kRunning);
  CHECK(!r.ch.limiting());
  CHECK(r.ch.output() > 0.99f);
}

static void ohne_messung_keine_grenze() {
  Rig r(kMowerParams, Model(15, false, 2));
  r.measure = false;
  r.ch.set_enabled(true);
  r.ch.set_target(1.0f);
  r.run(7'000'000);
  r.m.set_load(3000);
  r.run(1'000'000);
  CHECK(!r.ch.limiting());
  CHECK(r.ch.output() > 0.99f);
}

static void blockade_unter_stromgrenze() {
  // Niedrige Grenze: der Betrag bleibt unter stall_magnitude, die
  // Blockade wird trotzdem über die Stromgrenze erkannt
  Params p = kMowerParams;
  p.i_limit = 1.5f;
  Rig r(p, Model(15, false, 2));
  r.ch.set_enabled(true);
  r.ch.set_target(0.25f);
  r.run(7'000'000);
  CHECK(r.ch.status() == Status::kRunning);
  r.m.set_locked(true);
  r.run(1'200'000);
  CHECK(r.ch.limiting());
  CHECK(std::fabs(r.ch.output()) < p.stall_magnitude);
  r.run(600'000);
  CHECK(r.ch.status() == Status::kStalled);
  CHECK(r.ch.output() == 0);
  CHECK(!r.ch.overcurrent());
}

static void ueberstrom_abschaltung() {
  // Mähmotor voll, Messer schlagartig blockiert: Strom springt auf ca. 8 A
  for (float off : {0.0f, 11.0f, 22.0f, 33.0f, 44.0f, 55.0f}) {
    Rig r(kMowerParams, Model(off, false, 0));
    r.ch.set_enabled(true);
    r.ch.set_target(1.0f);
    r.run(7'000'000);
    r.m.set_locked(true);
    r.reset_peak();
    r.run(20'000);
    std::printf("  Blockade bei voll (Versatz %.0f): Spitze %.2f A, Status %d\n", off, r.peak,
                static_cast<int>(r.ch.status()));
    CHECK(r.ch.status() == Status::kStalled);
    CHECK(r.ch.overcurrent());
    CHECK(r.ch.output() == 0);
    // Nach der Pause neuer Versuch mit Rampe: Stromgrenze, dann blockiert
    r.run(kMowerParams.stall_pause_us + 2'500'000);
    CHECK(r.ch.status() == Status::kStalled);
    CHECK(r.peak < 9.0f);
  }
}

static void rad_stromgrenze_regler() {
  // Rad am Hang: Drehzahlregler will mehr, als die Grenze erlaubt; kein
  // Aufintegrieren, nach Wegfall der Last sofort wieder Drehzahl
  Rig r(kWheelParams, Model(37, false, 2));
  r.ch.set_enabled(true);
  r.ch.set_target(400);
  r.run(5'000'000);
  r.m.set_load(2300);
  r.run(2'000'000);
  std::printf("  Rad mit Last: %.2f A, Drehzahl %.0f\n", r.ch.current(), r.ch.speed());
  CHECK(r.ch.current() < kWheelParams.i_limit * 1.1f);
  r.m.set_load(0);
  r.run(1'000'000);
  CHECK(std::fabs(r.ch.speed() - 400) < 60);
  CHECK(!r.ch.limiting());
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
  strom_gemessen();
  nullpunkt_gelernt();
  stromgrenze_haelt();
  ohne_messung_keine_grenze();
  blockade_unter_stromgrenze();
  ueberstrom_abschaltung();
  rad_stromgrenze_regler();
  if (failures) {
    std::printf("%d Fehler\n", failures);
    return EXIT_FAILURE;
  }
  std::printf("alle Tests bestanden\n");
  return EXIT_SUCCESS;
}
