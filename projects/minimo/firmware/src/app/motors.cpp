#include "motors.hpp"

#include <atomic>

namespace {

motor::Channel g_ch[motors::kCount]{motor::Channel(motor::kMowerParams), motor::Channel(motor::kWheelParams),
                                    motor::Channel(motor::kWheelParams)};
std::atomic<bool> g_enabled{false};
std::atomic<float> g_target[motors::kCount]{};
std::atomic<int32_t> g_ticks[motors::kCount]{};
std::atomic<float> g_speed[motors::kCount]{};
std::atomic<uint8_t> g_status[motors::kCount]{};
std::atomic<bool> g_cal[motors::kCount]{};
std::atomic<float> g_current[motors::kCount]{};
std::atomic<bool> g_limiting[motors::kCount]{};

static_assert(std::atomic<float>::is_always_lock_free, "Regeltakt im Interrupt braucht sperrfreie Atomics");

}  // namespace

void motors::set_enabled(bool enabled) { g_enabled = enabled; }

void motors::set_target(Id id, float target) { g_target[id] = target; }

motors::State motors::state(Id id) {
  return {g_ticks[id].load(), g_speed[id].load(), static_cast<motor::Status>(g_status[id].load()), g_cal[id].load(),
          g_current[id].load(), g_limiting[id].load()};
}

void motors::tick_all(uint32_t now_us, const uint8_t hall[kCount], const bool fault[kCount], const float (*csa)[3],
                      float duty[kCount][3]) {
  const bool en = g_enabled;
  for (int i = 0; i < kCount; ++i) {
    motor::Channel& c = g_ch[i];
    c.set_enabled(en);
    c.set_target(g_target[i]);
    c.tick(now_us, hall[i], fault[i], duty[i], csa ? csa[i] : nullptr);
    g_ticks[i] = c.ticks();
    g_speed[i] = c.speed();
    g_status[i] = static_cast<uint8_t>(c.status());
    g_cal[i] = c.calibrating();
    g_current[i] = c.current() * 0.70710678f;  // Scheitel -> Effektivwert
    g_limiting[i] = c.limiting();
  }
}
