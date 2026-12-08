// Tests der Not-Aus-Logik auf dem PC
#include <cstdio>
#include <cstdlib>

#include "emergency_logic.hpp"

using namespace emergency;

static int failures = 0;

#define CHECK(cond)                                                 \
  do {                                                              \
    if (!(cond)) {                                                  \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #cond); \
      ++failures;                                                   \
    }                                                               \
  } while (0)

static constexpr Sensors kFree{false, 0};

static void ohne_ros_keine_motoren() {
  Logic l;
  CHECK(!l.motors_allowed());
  l.update(0, kFree);
  CHECK(l.reasons() == kTimeoutHighLevel);
  l.update(5'000'000, kFree);
  CHECK(l.reasons() == kTimeoutHighLevel);
}

static void heartbeat_gibt_frei_und_timeout_sperrt() {
  Logic l;
  l.high_level(100, 0, kHighLevel);
  l.update(200, kFree);
  CHECK(l.motors_allowed());
  l.high_level(500'000, 0, kHighLevel);
  l.update(1'400'000, kFree);
  CHECK(l.motors_allowed());
  l.update(1'500'001, kFree);
  CHECK(l.reasons() == kTimeoutHighLevel);
  l.high_level(1'600'000, 0, kHighLevel);
  l.update(1'600'001, kFree);
  CHECK(l.motors_allowed());
}

static void stopp_rastet_ein_bis_ros_loescht() {
  Logic l;
  uint32_t t = 0;
  l.high_level(t, 0, 0);
  l.update(t, {true, 0});
  CHECK(l.reasons() == (kStop | kLatch));
  t += 100'000;
  l.high_level(t, 0, 0);
  l.update(t, kFree);
  CHECK(l.reasons() == kLatch);  // Taste los, Sperre bleibt
  l.high_level(t, 0, kLatch | kHighLevel);
  l.update(t, kFree);
  CHECK(l.motors_allowed());
}

static void ros_kann_aktiven_stopp_nicht_loeschen() {
  Logic l;
  l.high_level(0, 0, 0);
  l.update(0, {true, 0});
  l.high_level(1000, 0, kLatch | kStop);
  l.update(2000, {true, 0});
  CHECK(l.reasons() & kStop);
  CHECK(l.reasons() & kLatch);
}

static void anheben_entprellt() {
  Logic l;
  l.high_level(0, 0, 0);
  l.update(0, {false, 1});
  l.update(50'000, {false, 1});
  CHECK(l.motors_allowed());
  l.update(60'000, kFree);  // kurzer Stoß
  l.update(200'000, {false, 1});
  l.update(250'000, {false, 1});
  CHECK(l.motors_allowed());
  l.update(300'001, {false, 1});
  CHECK(l.reasons() == (kLift | kLatch));
  l.update(300'002, {false, 3});
  CHECK(l.reasons() == (kLift | kLiftMultiple | kLatch));
}

static void ros_meldet_eigenen_notaus() {
  Logic l;
  l.high_level(0, kHighLevel | kLatch, 0);
  l.update(0, kFree);
  CHECK(l.reasons() == (kHighLevel | kLatch));
  l.high_level(10, 0, kHighLevel | kLatch);
  l.update(10, kFree);
  CHECK(l.motors_allowed());
}

static void service_not_ready_nicht_von_ros_loeschbar() {
  Logic l;
  l.set_service_not_ready(true);
  l.high_level(0, 0, 0xFFFF);
  l.update(0, kFree);
  CHECK(l.reasons() == kServiceNotReady);
  l.set_service_not_ready(false);
  CHECK(l.motors_allowed());
}

static void kippen_meldet_lift_mit_sperre() {
  Logic l;
  l.high_level(0, 0, kHighLevel);
  l.update(10, kFree);
  CHECK(l.motors_allowed());
  l.update(20, {false, 0, true});
  CHECK(l.reasons() == (kLift | kLatch));
  l.update(30, kFree);
  CHECK(l.reasons() == kLatch);
  l.high_level(40, 0, kLatch);
  l.update(50, kFree);
  CHECK(l.motors_allowed());
}

int main() {
  ohne_ros_keine_motoren();
  heartbeat_gibt_frei_und_timeout_sperrt();
  stopp_rastet_ein_bis_ros_loescht();
  ros_kann_aktiven_stopp_nicht_loeschen();
  anheben_entprellt();
  ros_meldet_eigenen_notaus();
  service_not_ready_nicht_von_ros_loeschbar();
  kippen_meldet_lift_mit_sperre();
  if (failures) {
    std::printf("%d Fehler\n", failures);
    return EXIT_FAILURE;
  }
  std::printf("alle Tests bestanden\n");
  return EXIT_SUCCESS;
}
