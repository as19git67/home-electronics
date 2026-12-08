// Feste Zahl von Paketpuffern statt malloc (wie der Linux-Port sie anlegt)
#include <cstring>
#include <xbot-service/portable/packet.hpp>

#include "FreeRTOS.h"
#include "task.h"

using namespace xbot::service::packet;

#ifndef XBOT_PACKET_COUNT
#define XBOT_PACKET_COUNT 6
#endif

namespace {
Packet g_pool[XBOT_PACKET_COUNT];
Packet* g_free = nullptr;
bool g_init = false;

void init_pool() {
  for (auto& p : g_pool) {
    p.next_free = g_free;
    g_free = &p;
  }
  g_init = true;
}
}  // namespace

PacketPtr xbot::service::packet::allocatePacket() {
  taskENTER_CRITICAL();
  if (!g_init) init_pool();
  Packet* p = g_free;
  if (p != nullptr) g_free = p->next_free;
  taskEXIT_CRITICAL();
  if (p != nullptr) {
    p->next_free = nullptr;
    p->used_data = 0;
  }
  return p;
}

void xbot::service::packet::freePacket(PacketPtr packet_ptr) {
  if (packet_ptr == nullptr) return;
  taskENTER_CRITICAL();
  packet_ptr->next_free = g_free;
  g_free = packet_ptr;
  taskEXIT_CRITICAL();
}

bool xbot::service::packet::packetAppendData(PacketPtr packet, const void* buffer, size_t size) {
  if (packet == nullptr) return false;
  if (packet->used_data > xbot::config::max_packet_size || size > xbot::config::max_packet_size - packet->used_data)
    return false;
  memcpy(packet->buffer + packet->used_data, buffer, size);
  packet->used_data += size;
  return true;
}

bool xbot::service::packet::packetGetData(PacketPtr packet, void** buffer, size_t* size) {
  if (packet == nullptr) return false;
  *buffer = packet->buffer;
  *size = packet->used_data;
  return true;
}
