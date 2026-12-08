#pragma once
#include <cstddef>
#include <cstdint>
#include <xbot/config.hpp>

namespace xbot::service::packet {
struct Packet {
  Packet* next_free;
  size_t used_data;
  uint8_t buffer[xbot::config::max_packet_size];
};
}  // namespace xbot::service::packet
#define XBOT_PACKET_TYPEDEF xbot::service::packet::Packet
