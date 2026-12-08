#include "mower_service.hpp"

#include <cmath>
#include <xbot-service/portable/system.hpp>

#include "motors.hpp"
#include "sensors.hpp"

namespace {
constexpr uint32_t kCmdTimeoutUs = 10'000'000;  // wie fw-openmower-v2
constexpr uint32_t kPublishUs = 250'000;
}  // namespace

bool MowerService::OnStart() {
  motors::set_target(motors::kMower, 0);
  have_cmd_ = false;
  return true;
}

void MowerService::OnStop() { motors::set_target(motors::kMower, 0); }

void MowerService::OnMowerSpeedChanged(const float& new_value) {
  float v = new_value;
  if (!(v >= -1.0f)) v = -1.0f;  // auch NaN
  if (v > 1.0f) v = 1.0f;
  motors::set_target(motors::kMower, v);  // Rampe im Motorkanal (0,5/s)
  last_cmd_us_ = xbot::service::system::getTimeMicros();
  have_cmd_ = true;
}

uint32_t MowerService::OnLoop(uint32_t now_micros, uint32_t) {
  if (!IsRunning()) return kPublishUs;  // erst nach der Konfiguration durch ROS senden
  if (have_cmd_ && now_micros - last_cmd_us_ > kCmdTimeoutUs) {
    motors::set_target(motors::kMower, 0);
    have_cmd_ = false;
  }
  const motors::State m = motors::state(motors::kMower);
  const float rpm = std::fabs(m.speed) * 60.0f / (6.0f * motors::kMowerPolePairs);
  StartTransaction();
  SendMowerStatus(static_cast<uint8_t>(m.status));
  SendRainDetected(0);  // Der Minimo hat keinen Regensensor
  SendMowerRunning(m.status == motor::Status::kRunning ? 1 : 0);
  SendMowerESCTemperature(0.0f);
  SendMowerMotorTemperature(0.0f);
  SendMowerMotorCurrent(sensors::motor_current(motors::kMower));
  SendMowerMotorRPM(rpm);
  CommitTransaction();
  return kPublishUs;
}
