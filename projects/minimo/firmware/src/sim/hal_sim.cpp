#include "hal_sim.hpp"

#include <atomic>
#include <chrono>
#include <cmath>
#include <mutex>
#include <cstdio>

#include "hal.hpp"

namespace {
std::atomic<bool> g_stop{false};
std::atomic<uint8_t> g_lifted{0};
std::atomic<int> g_motors{-1};

// Akku- und Stationsmodell: Der Lader (CC 1,19 A / CV 20,75 V) lädt, wenn
// angedockt und freigegeben; die Spannung folgt dem Strom (stark verkürzt).
std::mutex g_bat_mtx;
float g_vbat = 18.0f;
float g_ibat = 0.0f;
bool g_docked = false;
bool g_chg_en = true;
float g_temp = 25.0f;
std::chrono::steady_clock::time_point g_last = std::chrono::steady_clock::now();
std::atomic<float> g_tilt{0.0f};
std::atomic<bool> g_poweroff{false};
std::atomic<float> g_load[3]{};
std::atomic<bool> g_locked[3]{};

constexpr float kCv = 20.75f, kCc = 1.19f, kRi = 0.3f, kVoltsPerAs = 0.1f;

float ntc_volts(float c) {
  const float r = 10000.0f * std::exp(3950.0f * (1.0f / (c + 273.15f) - 1.0f / 298.15f));
  return 3.3f * r / (r + 10000.0f);
}
}  // namespace

void sim::set_docked(bool d) {
  std::lock_guard<std::mutex> lk(g_bat_mtx);
  g_docked = d;
}
void sim::set_battery_voltage(float v) {
  std::lock_guard<std::mutex> lk(g_bat_mtx);
  g_vbat = v;
}
void sim::set_battery_temp(float c) {
  std::lock_guard<std::mutex> lk(g_bat_mtx);
  g_temp = c;
}
void sim::set_tilt_deg(float deg) { g_tilt = deg; }

hal::Analog hal::read_analog() {
  std::lock_guard<std::mutex> lk(g_bat_mtx);
  const auto now = std::chrono::steady_clock::now();
  const float dt = std::chrono::duration<float>(now - g_last).count();
  g_last = now;
  if (g_docked && g_chg_en) {
    g_ibat = std::fmin(kCc, std::fmax(0.0f, (kCv - g_vbat) / kRi));
    g_vbat += g_ibat * kVoltsPerAs * dt;
  } else {
    g_ibat = -0.6f;  // Pi und Elektronik
    g_vbat -= 0.001f * dt;
  }
  Analog a{};
  a.valid = true;
  a.vbat = g_vbat * 12.0f / 112.0f;
  a.vdock = (g_docked ? 28.4f : 0.0f) * 10.0f / 110.0f;
  a.ibat = 1.65f + 0.5f * g_ibat;
  a.ntc = ntc_volts(g_temp);
  a.bat_id = 0.93f;
  return a;
}

void hal::set_charger_enabled(bool enabled) {
  std::lock_guard<std::mutex> lk(g_bat_mtx);
  g_chg_en = enabled;
}

hal::Imu hal::read_imu() {
  const float a = g_tilt.load() * 3.14159265f / 180.0f;
  return {true, {9.80665f * std::sin(a), 0.0f, 9.80665f * std::cos(a)}, {0.0f, 0.0f, 0.0f}};
}

void hal::request_power_off() {
  if (!g_poweroff.exchange(true)) {
    std::printf("poweroff\n");
    std::fflush(stdout);
  }
}

void sim::set_stop(bool pressed) { g_stop = pressed; }
void sim::set_lifted(uint8_t n) { g_lifted = n; }
bool sim::motors_allowed() { return g_motors.load() == 1; }

hal::EmergencyInputs hal::read_emergency_inputs() { return {g_stop.load(), false, g_lifted.load()}; }

void hal::set_motors_allowed(bool allowed) {
  if (g_motors.exchange(allowed ? 1 : 0) != (allowed ? 1 : 0)) {
    std::printf("motors %d\n", allowed ? 1 : 0);
    std::fflush(stdout);
  }
}

void hal::set_buzzer(uint16_t freq_hz, float duty) {
  std::printf("buzzer %u\n", duty > 0.0f ? freq_hz : 0u);
  std::fflush(stdout);
}

void sim::set_motor_load(int m, float load) { g_load[m] = load; }
float sim::motor_load(int m) { return g_load[m]; }
void sim::set_motor_locked(int m, bool locked) { g_locked[m] = locked; }
bool sim::motor_locked(int m) { return g_locked[m]; }

namespace {
std::atomic<bool> g_keys[5]{};
std::atomic<int> g_leds{-1};
}  // namespace

void sim::set_key(int k, bool pressed) {
  if (k >= 0 && k < 5) g_keys[k] = pressed;
}

void hal::read_keys(bool pressed[5]) {
  for (int i = 0; i < 5; ++i) pressed[i] = g_keys[i];
}

void hal::set_keypad_leds(uint8_t mask) {
  if (g_leds.exchange(mask) != mask) {
    std::printf("leds %u\n", mask);
    std::fflush(stdout);
  }
}
