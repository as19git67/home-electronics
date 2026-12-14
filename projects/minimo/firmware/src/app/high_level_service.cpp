#include "high_level_service.hpp"

#include <atomic>

namespace {
std::atomic<uint8_t> g_state{0};
}  // namespace

uint8_t high_level_state() { return g_state; }

void HighLevelService::OnStop() { g_state = 0; }

void HighLevelService::OnStateIDChanged(const HighLevelStatus& new_value) {
  g_state = static_cast<uint8_t>(new_value);
}
