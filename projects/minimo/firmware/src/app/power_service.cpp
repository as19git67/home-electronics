#include "power_service.hpp"

#include <cstring>

#include "sensors.hpp"

namespace {
constexpr uint32_t kPublishUs = 1'000'000;  // wie fw-openmower-v2 (1 Hz)
constexpr float kRecharge[4] = {0.930f, 0.943f, 0.952f, 0.976f};  // ReChargeVoltages
}  // namespace

bool PowerService::OnStart() {
  // Register von ROS in die Ladesteuerung übernehmen; fehlende oder
  // unplausible Werte lassen die Vorgabe der Hardware stehen.
  charge::Params p;
  auto take = [](auto& reg, float lo, float hi, float& dst) {
    if (reg.valid && reg.value >= lo && reg.value <= hi) dst = reg.value;
  };
  take(BatteryEmptyVoltage, 10.0f, 21.0f, p.empty_voltage);
  take(BatteryFullVoltage, 10.0f, 21.5f, p.full_voltage);
  take(CriticalBatteryLowVoltage, 12.0f, 18.0f, p.critical_low);
  take(CriticalBatteryHighVoltage, 20.0f, 21.5f, p.critical_high);
  // Die Ladeschlussspannung legt der MP2759A fest (VB 64,9k); der Wert von
  // ROS zählt nur für "nahe Ladeschluss" und das Nachladen.
  take(ChargeVoltage, 18.0f, 21.0f, p.charge_voltage);
  take(TerminationCurrent, 0.02f, 0.5f, p.termination_current);
  if (ReChargeVoltage.valid && static_cast<uint8_t>(ReChargeVoltage.value) < 4) {
    p.recharge_fraction = kRecharge[static_cast<uint8_t>(ReChargeVoltage.value)];
  }
  sensors::set_charge_params(p);
  return true;
}

void PowerService::OnChargingAllowedChanged(const uint8_t& new_value) {
  sensors::set_charging_allowed(new_value != 0);
}

uint32_t PowerService::OnLoop(uint32_t, uint32_t) {
  if (!IsRunning()) return kPublishUs;  // erst nach der Konfiguration durch ROS senden
  const sensors::Power p = sensors::power();
  // Ladestrom: nur der Anteil in den Akku
  const float charge_current = p.ibat > 0 ? p.ibat : 0.0f;
  StartTransaction();
  SendChargingStatus(p.status, static_cast<uint32_t>(std::strlen(p.status)));
  SendBatteryVoltage(p.vbat);
  SendChargeVoltage(p.vdock);
  SendChargeCurrent(charge_current);
  SendChargerEnabled(p.charger_enabled ? 1 : 0);
  SendBatteryPercentage(p.percent);
  SendBatteryVoltageADC(p.vbat);  // eigene Messung, kein Lader-ADC
  SendChargeVoltageADC(p.vdock);
  CommitTransaction();
  return kPublishUs;
}
