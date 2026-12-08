#pragma once

#include <cstdint>

namespace sim {
void set_stop(bool pressed);
void set_lifted(uint8_t n);
bool motors_allowed();  // Endstufen frei (DRVOFF tief)
}  // namespace sim
