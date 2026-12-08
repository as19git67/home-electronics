// Tests der Ladesteuerung, der Umrechnungen und der Kipperkennung.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string_view>

#include "analog.hpp"
#include "charge_logic.hpp"
#include "sensor_logic.hpp"

#define CHECK(c)                                                    \
  do {                                                              \
    if (!(c)) {                                                     \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #c);    \
      std::exit(1);                                                 \
    }                                                               \
  } while (0)

static bool near(float a, float b, float tol) { return std::fabs(a - b) <= tol; }

using charge::State;

static charge::Inputs docked(uint32_t t, float v, float i) { return {t, v, i, 28.4f, true, 25.0f, true}; }
static constexpr uint32_t kS = 1'000'000;

static void test_analog() {
  CHECK(near(analog::vbat(2.25f), 21.0f, 0.01f));
  CHECK(near(analog::vdock(2.582f), 28.4f, 0.01f));
  CHECK(near(analog::ibat(1.65f), 0.0f, 1e-4f));
  CHECK(near(analog::ibat(2.25f), 1.2f, 1e-3f));
  CHECK(near(analog::phase_current(1.95f, analog::kCsaGainWheel), 1.0f, 1e-3f));
  CHECK(near(analog::ntc_celsius(1.65f), 25.0f, 0.1f));
  CHECK(analog::ntc_celsius(1.0f) > 40.0f);  // heiß = kleiner Widerstand
  CHECK(std::isnan(analog::ntc_celsius(3.3f)));
  CHECK(analog::battery_present(0.93f) && !analog::battery_present(3.3f));
  CHECK(near(analog::phase_rms(1.0f, -0.5f, -0.5f), 0.7071f, 1e-3f));
}

static void test_full_cycle() {
  charge::Logic c;
  c.update({0, 18.0f, 0, 0, true, 25.0f, true});
  CHECK(c.state() == State::kNotDocked && c.charger_enabled());
  CHECK(std::string_view(c.status_text(18.0f)) == "Not Charging");
  uint32_t t = kS;
  c.update(docked(t, 18.0f, 1.19f));
  CHECK(c.state() == State::kCharging && c.charger_enabled());
  CHECK(std::string_view(c.status_text(18.0f)) == "Fast Charge (CC)");
  // nahe Ladeschluss, Strom fällt unter Abschaltstrom: erst nach kHoldUs fertig
  c.update(docked(t += kS, 20.7f, 0.08f));
  CHECK(std::string_view(c.status_text(20.7f)) == "Taper Charge (CV)");
  c.update(docked(t += 5 * kS, 20.7f, 0.08f));
  CHECK(c.state() == State::kCharging);
  c.update(docked(t += 6 * kS, 20.7f, 0.08f));
  CHECK(c.state() == State::kDone && !c.charger_enabled());
  // Spannung sinkt unter Nachladeschwelle (95,2 % von 20,75 = 19,75 V)
  c.update(docked(t += kS, 19.9f, 0.0f));
  CHECK(c.state() == State::kDone);
  c.update(docked(t += kS, 19.7f, 0.0f));
  CHECK(c.state() == State::kCharging && c.charger_enabled());
  // Abdocken
  c.update({t += kS, 19.7f, -0.5f, 0.5f, true, 25.0f, true});
  CHECK(c.state() == State::kNotDocked);
}

static void test_low_current_far_from_cv() {
  // Kleiner Strom bei niedriger Spannung (z. B. Station schwach) ist kein Ladeende
  charge::Logic c;
  uint32_t t = 0;
  for (int i = 0; i < 30; ++i) c.update(docked(t += kS, 18.5f, 0.02f));
  CHECK(c.state() == State::kCharging);
}

static void test_blocks() {
  charge::Logic c;
  uint32_t t = 0;
  c.update({t += kS, 18.0f, 0, 28.4f, false, 25.0f, true});
  CHECK(c.state() == State::kNoBattery && !c.charger_enabled());
  c.update({t += kS, 18.0f, 0, 28.4f, true, 50.0f, true});
  CHECK(c.state() == State::kTemperature && !c.charger_enabled());
  c.update({t += kS, 18.0f, 0, 28.4f, true, 43.0f, true});  // Hysterese
  CHECK(c.state() == State::kTemperature);
  c.update({t += kS, 18.0f, 0, 28.4f, true, 40.0f, true});
  CHECK(c.state() == State::kCharging);
  c.update({t += kS, 18.0f, 0, 28.4f, true, NAN, true});
  CHECK(c.state() == State::kTemperature);
  c.update({t += kS, 18.0f, 0, 28.4f, true, 25.0f, false});
  CHECK(c.state() == State::kDisabled && !c.charger_enabled());
  c.update({t += kS, 18.0f, 0, 28.4f, true, 25.0f, true});
  CHECK(c.state() == State::kCharging);
  c.update({t += kS, 21.4f, 0, 28.4f, true, 25.0f, true});
  CHECK(c.state() == State::kOvervoltage && !c.charger_enabled());
  c.update({t += kS, 20.0f, 0, 28.4f, true, 25.0f, true});
  CHECK(c.state() == State::kOvervoltage);  // bleibt bis zum Abdocken
  c.update({t += kS, 20.0f, 0, 0.0f, true, 25.0f, true});
  c.update({t += kS, 20.0f, 0, 28.4f, true, 25.0f, true});
  CHECK(c.state() == State::kCharging);
}

static void test_timeout() {
  charge::Logic c;
  uint32_t t = 0;
  c.update(docked(t, 18.0f, 1.0f));
  for (int i = 0; i < 6 * 60; ++i) c.update(docked(t += 60 * kS, 18.0f, 1.0f));
  c.update(docked(t += kS, 18.0f, 1.0f));
  CHECK(c.state() == State::kTimeout && !c.charger_enabled());
  CHECK(std::string_view(c.status_text(18.0f)) == "Fault");
}

static void test_critical_low() {
  charge::Logic c;
  uint32_t t = 0;
  c.update({t, 14.8f, -1.0f, 0, true, 25.0f, true});
  c.update({t += 9 * kS, 14.8f, -1.0f, 0, true, 25.0f, true});
  CHECK(!c.shutdown_request());
  c.update({t += 2 * kS, 14.8f, -1.0f, 0, true, 25.0f, true});
  CHECK(c.shutdown_request());
  // angedockt nie
  charge::Logic d;
  t = 0;
  for (int i = 0; i < 20; ++i) d.update({t += kS, 14.8f, 1.0f, 28.4f, true, 25.0f, true});
  CHECK(!d.shutdown_request());
}

static void test_percent() {
  charge::Logic c;
  CHECK(near(c.percent(16.0f), 0.0f, 1e-4f));
  CHECK(near(c.percent(18.25f), 0.5f, 1e-4f));
  CHECK(near(c.percent(22.0f), 1.0f, 1e-4f));
}

static void test_tilt() {
  sensors::Tilt tilt;
  const float flat[3] = {0, 0, 9.81f};
  const float t40[3] = {9.81f * std::sin(0.698f), 0, 9.81f * std::cos(0.698f)};
  const float t32[3] = {9.81f * std::sin(0.558f), 0, 9.81f * std::cos(0.558f)};
  const float t28[3] = {9.81f * std::sin(0.489f), 0, 9.81f * std::cos(0.489f)};
  const float upside[3] = {0, 0, -9.81f};
  CHECK(near(sensors::Tilt::angle_deg(t40), 40.0f, 0.1f));
  uint32_t t = 0;
  CHECK(!tilt.update(t, true, flat));
  CHECK(!tilt.update(t += 100000, true, t40));
  CHECK(!tilt.update(t += 400000, true, t40));
  CHECK(tilt.update(t += 100000, true, t40));
  CHECK(tilt.update(t += 100000, true, t32));   // Hysterese
  CHECK(!tilt.update(t += 100000, true, t28));
  CHECK(!tilt.update(t += 100000, false, upside));  // ungültig: nichts Neues
  tilt.update(t += 100000, true, upside);
  CHECK(tilt.update(t += 600000, true, upside));
}

int main() {
  test_analog();
  test_full_cycle();
  test_low_current_far_from_cv();
  test_blocks();
  test_timeout();
  test_critical_low();
  test_percent();
  test_tilt();
  std::printf("alle Tests bestanden\n");
  return 0;
}
