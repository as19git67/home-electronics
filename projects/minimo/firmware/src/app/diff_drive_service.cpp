#include "diff_drive_service.hpp"

#include <xbot-service/portable/system.hpp>

#include "motors.hpp"
#include "sensors.hpp"

namespace {
constexpr uint32_t kCmdTimeoutUs = 1'000'000;  // ohne Fahrbefehl anhalten (wie fw-openmower-v2)
constexpr uint32_t kPublishUs = 50'000;        // 20 Hz Zustand an ROS
}  // namespace

bool DiffDriveService::OnStart() {
  // Ohne diese Register (kommen von ROS) lässt sich nichts umrechnen
  if (WheelTicksPerMeter.value <= 0 || WheelDistance.value <= 0) return false;
  Stop();
  have_ticks_ = false;
  return true;
}

void DiffDriveService::OnStop() { Stop(); }

void DiffDriveService::Stop() {
  motors::set_target(motors::kLeft, 0);
  motors::set_target(motors::kRight, 0);
  have_cmd_ = false;
}

void DiffDriveService::OnControlTwistChanged(const double* new_value, uint32_t length) {
  if (length != 6) return;
  const double linear = new_value[0];
  const double angular = new_value[5];
  const double left = linear - 0.5 * WheelDistance.value * angular;   // m/s
  const double right = linear + 0.5 * WheelDistance.value * angular;  // m/s
  const double tpm = WheelTicksPerMeter.value;
  motors::set_target(motors::kLeft, static_cast<float>(left * tpm) * motors::kLeftForward);
  motors::set_target(motors::kRight, static_cast<float>(right * tpm) * motors::kRightForward);
  last_cmd_us_ = xbot::service::system::getTimeMicros();
  have_cmd_ = true;
}

uint32_t DiffDriveService::OnLoop(uint32_t now_micros, uint32_t) {
  if (!IsRunning()) return kPublishUs;  // erst nach der Konfiguration durch ROS senden
  if (have_cmd_ && now_micros - last_cmd_us_ > kCmdTimeoutUs) Stop();

  const motors::State l = motors::state(motors::kLeft);
  const motors::State r = motors::state(motors::kRight);
  // Vorwärts gezählt; rechts wie bei OpenMower gespiegelt (Rad rechts zählt rückwärts)
  const int32_t left_fwd = static_cast<int32_t>(l.ticks * motors::kLeftForward);
  const int32_t right_fwd = static_cast<int32_t>(r.ticks * motors::kRightForward);

  StartTransaction();
  SendLeftESCStatus(static_cast<uint8_t>(l.status));
  SendRightESCStatus(static_cast<uint8_t>(r.status));
  SendLeftESCTemperature(0.0f);   // kein Temperaturfühler an den Treibern
  SendRightESCTemperature(0.0f);
  SendLeftESCCurrent(sensors::motor_current(motors::kLeft));
  SendRightESCCurrent(sensors::motor_current(motors::kRight));
  if (have_ticks_) {
    const float dt = static_cast<float>(now_micros - last_ticks_us_) * 1e-6f;
    const double tpm = WheelTicksPerMeter.value;
    if (dt > 0 && tpm > 0) {
      const double vl = (left_fwd - last_left_) / (dt * tpm);
      const double vr = (right_fwd - last_right_) / (dt * tpm);
      double twist[6]{};
      twist[0] = 0.5 * (vl + vr);
      twist[5] = (vr - vl) / WheelDistance.value;
      SendActualTwist(twist, 6);
    }
  }
  const uint32_t ticks[2] = {static_cast<uint32_t>(left_fwd), static_cast<uint32_t>(-right_fwd)};
  SendWheelTicks(ticks, 2);
  CommitTransaction();

  have_ticks_ = true;
  last_left_ = left_fwd;
  last_right_ = right_fwd;
  last_ticks_us_ = now_micros;
  return kPublishUs;
}
