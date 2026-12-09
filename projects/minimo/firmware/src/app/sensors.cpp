#include "sensors.hpp"

#include <atomic>
#include <cmath>

#include "analog.hpp"
#include "hal.hpp"
#include "motors.hpp"
#include "sensor_logic.hpp"

namespace {

charge::Logic g_charge;  // nur in update()
sensors::Tilt g_tilt;

// Übergabe an update() aus den Diensten
std::atomic<bool> g_allowed{true};
std::atomic<bool> g_params_new{false};
charge::Params g_params_in;  // geschrieben vor g_params_new = true
std::atomic<int8_t> g_remap[3]{1, 2, 3};  // ANNAHME: IMU oben auf der Platine, z nach oben

// Ergebnisse
std::atomic<float> g_vbat{0}, g_vdock{0}, g_ibat{0}, g_temp{NAN}, g_percent{0};
std::atomic<bool> g_present{false}, g_chg_en{true}, g_tilted{false}, g_imu_ok{false};
std::atomic<uint8_t> g_state{0};
std::atomic<const char*> g_status{"Not Charging"};
std::atomic<float> g_axes[6]{};
std::atomic<float> g_motor_i[motors::kCount]{};

constexpr float kCurrentFilter = 0.1f;  // je 10 ms

void remap(const float in[3], float out[3]) {
  for (int i = 0; i < 3; ++i) {
    const int8_t r = g_remap[i];
    const int idx = (r > 0 ? r : -r) - 1;
    out[i] = r > 0 ? in[idx] : -in[idx];
  }
}

}  // namespace

void sensors::update(uint32_t now_us) {
  if (g_params_new.exchange(false)) g_charge.set_params(g_params_in);

  const hal::Analog a = hal::read_analog();
  if (a.valid) {
    const float vbat = analog::vbat(a.vbat);
    const float vdock = analog::vdock(a.vdock);
    const float ibat = analog::ibat(a.ibat);
    const float temp = analog::ntc_celsius(a.ntc);
    const bool present = analog::battery_present(a.bat_id);
    g_charge.update({now_us, vbat, ibat, vdock, present, temp, g_allowed});
    g_vbat = vbat;
    g_vdock = vdock;
    g_ibat = ibat;
    g_temp = temp;
    g_present = present;
    g_percent = g_charge.percent(vbat);
    g_status = g_charge.status_text(vbat);
    constexpr float kGain[motors::kCount] = {analog::kCsaGainMower, analog::kCsaGainWheel, analog::kCsaGainWheel};
    for (int m = 0; m < motors::kCount; ++m) {
      const float rms = analog::phase_rms(analog::phase_current(a.phase[m][0], kGain[m]),
                                          analog::phase_current(a.phase[m][1], kGain[m]),
                                          analog::phase_current(a.phase[m][2], kGain[m]));
      g_motor_i[m] = g_motor_i[m] + kCurrentFilter * (rms - g_motor_i[m]);
    }
  }
  g_state = static_cast<uint8_t>(g_charge.state());
  g_chg_en = g_charge.charger_enabled();
  hal::set_charger_enabled(g_charge.charger_enabled());
  if (g_charge.shutdown_request()) hal::request_power_off();

  const hal::Imu imu = hal::read_imu();
  float acc[3] = {0, 0, 0}, gyro[3] = {0, 0, 0};
  if (imu.ok) {
    remap(imu.acc, acc);
    remap(imu.gyro, gyro);
    for (int i = 0; i < 3; ++i) {
      g_axes[i] = acc[i];
      g_axes[3 + i] = gyro[i];
    }
  }
  g_imu_ok = imu.ok;
  g_tilted = g_tilt.update(now_us, imu.ok, acc);
}

sensors::Power sensors::power() {
  Power p{};
  p.vbat = g_vbat;
  p.vdock = g_vdock;
  p.ibat = g_ibat;
  p.temp_c = g_temp;
  p.percent = g_percent;
  p.battery_present = g_present;
  p.charger_enabled = g_chg_en;
  p.state = static_cast<charge::State>(g_state.load());
  p.status = g_status;
  return p;
}

sensors::Imu sensors::imu() {
  Imu r{};
  r.ok = g_imu_ok;
  for (int i = 0; i < 6; ++i) r.axes[i] = g_axes[i];
  return r;
}

bool sensors::tilted() { return g_tilted; }

float sensors::motor_current(uint8_t id) { return id < motors::kCount ? g_motor_i[id].load() : 0.0f; }

void sensors::set_charge_params(const charge::Params& p) {
  g_params_in = p;
  g_params_new = true;
}

void sensors::set_charging_allowed(bool allowed) { g_allowed = allowed; }

bool sensors::set_axis_remap(const int8_t r[3]) {
  bool used[3] = {false, false, false};
  for (int i = 0; i < 3; ++i) {
    const int a = r[i] > 0 ? r[i] : -r[i];
    if (a < 1 || a > 3 || used[a - 1]) return false;
    used[a - 1] = true;
  }
  for (int i = 0; i < 3; ++i) g_remap[i] = r[i];
  return true;
}
