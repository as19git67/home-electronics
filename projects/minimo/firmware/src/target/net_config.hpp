// Punkt-zu-Punkt-Netz zwischen Pi und STM32 über SLIP.
// Auf dem Pi (siehe README):  slattach / ldattach mit kBaudrate auf
// /dev/ttyAMA3 (UART3, GPIO4/5), sl0 = kPiIp, Gegenstelle kMcuIp.
#pragma once

#include <cstdint>

namespace net {
constexpr uint32_t kBaudrate = 921600;
constexpr const char* kMcuIp = "10.66.0.2";
constexpr const char* kPiIp = "10.66.0.1";
constexpr const char* kNetmask = "255.255.255.252";
}  // namespace net
