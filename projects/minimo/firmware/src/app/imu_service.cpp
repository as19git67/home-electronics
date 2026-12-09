#include "imu_service.hpp"

#include "sensors.hpp"

namespace {
constexpr uint32_t kPublishUs = 10'000;  // 100 Hz wie fw-openmower-v2
}

bool ImuService::OnStart() {
  // AxisRemap: je Fahrzeugachse X/Y/Z die Sensorachse 1..3 mit Vorzeichen.
  // Ohne gültigen Wert bleibt die Vorgabe (Sensorachsen = Fahrzeugachsen).
  if (AxisRemap.valid && AxisRemap.length >= 3) return sensors::set_axis_remap(AxisRemap.value);
  return true;
}

uint32_t ImuService::OnLoop(uint32_t, uint32_t) {
  if (!IsRunning()) return kPublishUs;  // erst nach der Konfiguration durch ROS senden
  const sensors::Imu imu = sensors::imu();
  if (imu.ok) {
    double axes[9] = {imu.axes[0], imu.axes[1], imu.axes[2], imu.axes[3], imu.axes[4], imu.axes[5], 0, 0, 0};
    SendAxes(axes, 9);
  }
  return kPublishUs;
}
