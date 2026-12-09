#include "emergency_service.hpp"

#include <atomic>

#include <xbot-service/portable/system.hpp>

#include "hal.hpp"
#include "motors.hpp"
#include "sensors.hpp"

// Die Bitwerte der reinen Logik müssen zu den erzeugten passen.
static_assert(uint16_t{emergency::kLatch} == uint16_t{EmergencyReason::LATCH});
static_assert(uint16_t{emergency::kStop} == uint16_t{EmergencyReason::STOP});
static_assert(uint16_t{emergency::kLift} == uint16_t{EmergencyReason::LIFT});
static_assert(uint16_t{emergency::kLiftMultiple} == uint16_t{EmergencyReason::LIFT_MULTIPLE});
static_assert(uint16_t{emergency::kTimeoutHighLevel} == uint16_t{EmergencyReason::TIMEOUT_HIGH_LEVEL});
static_assert(uint16_t{emergency::kHighLevel} == uint16_t{EmergencyReason::HIGH_LEVEL});
static_assert(uint16_t{emergency::kServiceNotReady} == uint16_t{EmergencyReason::SERVICE_NOT_READY});

namespace {
std::atomic<uint16_t> g_reasons{emergency::kTimeoutHighLevel};
constexpr uint32_t kLoopUs = 10'000;        // Sensoren alle 10 ms
constexpr uint32_t kRepublishUs = 500'000;  // Zustand auch ohne Änderung wiederholen
}  // namespace

bool EmergencyService::OnStart() {
  sent_ = 0xFFFF;
  return true;
}

void EmergencyService::OnStop() {
  // Ohne Verbindung zu ROS keine Motoren
  hal::set_motors_allowed(false);
  motors::set_enabled(false);
}

void EmergencyService::OnHighLevelEmergencyChanged(const uint16_t* new_value, uint32_t length) {
  if (length < 2) return;
  logic_.high_level(xbot::service::system::getTimeMicros(), new_value[0], new_value[1]);
}

uint32_t EmergencyService::OnLoop(uint32_t now_micros, uint32_t) {
  const hal::EmergencyInputs in = hal::read_emergency_inputs();
  logic_.update(now_micros, {in.stop_pressed || in.drvoff_external, in.lifted, sensors::tilted()});
  g_reasons = logic_.reasons();
  hal::set_motors_allowed(logic_.motors_allowed());
  motors::set_enabled(logic_.motors_allowed());
  if (logic_.reasons() != sent_ || now_micros - last_sent_us_ >= kRepublishUs) {
    last_sent_us_ = now_micros;
    Publish();
  }
  return kLoopUs;
}

void EmergencyService::Publish() {
  sent_ = logic_.reasons();
  StartTransaction();
  SendEmergencyReason(sent_);
  CommitTransaction();
}

uint16_t emergency_reasons() { return g_reasons; }
