#include "hal_sim.hpp"

#include <atomic>
#include <cstdio>

#include "hal.hpp"

namespace {
std::atomic<bool> g_stop{false};
std::atomic<uint8_t> g_lifted{0};
std::atomic<int> g_motors{-1};
}  // namespace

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
