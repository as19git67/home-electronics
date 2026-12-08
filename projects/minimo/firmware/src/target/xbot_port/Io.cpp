// Empfangsaufgabe für alle Dienste (wie der Linux-Port, mit festem Stack)
#include <ulog.h>

#include <xbot-service/Io.hpp>
#include <xbot-service/Lock.hpp>
#include <xbot-service/portable/socket.hpp>
#include <xbot-service/portable/thread.hpp>
#include <xbot/datatypes/XbotHeader.hpp>

namespace xbot::service {

static ServiceIo* first_service_ = nullptr;
static XBOT_SOCKET_TYPEDEF udp_socket_{-1};
static XBOT_THREAD_TYPEDEF io_thread_{};
alignas(8) static uint8_t io_stack_[2048];

static void runIo(void*) {
  for (;;) {
    packet::PacketPtr packet = nullptr;
    if (!sock::receivePacket(&udp_socket_, &packet)) continue;
    void* buffer = nullptr;
    size_t used = 0;
    if (!packet::packetGetData(packet, &buffer, &used) || used < sizeof(datatypes::XbotHeader)) {
      packet::freePacket(packet);
      continue;
    }
    const auto* header = static_cast<datatypes::XbotHeader*>(buffer);
    if (used - sizeof(datatypes::XbotHeader) != header->payload_size) {
      packet::freePacket(packet);
      continue;
    }
    bool delivered = false;
    for (ServiceIo* s = first_service_; s != nullptr; s = s->next_service_) {
      if (s->service_id_ != header->service_id) continue;
      Lock lk(&s->state_mutex_);
      if (!s->stopped) {
        s->ioInput(packet);
        delivered = true;
      }
      break;
    }
    if (!delivered) packet::freePacket(packet);
  }
}

bool Io::registerServiceIo(ServiceIo* service) {
  ServiceIo** last = &first_service_;
  while (*last != nullptr) last = &(*last)->next_service_;
  *last = service;
  return true;
}

bool Io::transmitPacket(packet::PacketPtr packet, uint32_t ip, uint16_t port) {
  return sock::transmitPacket(&udp_socket_, packet, ip, port);
}

bool Io::transmitPacket(packet::PacketPtr packet, const char* ip, uint16_t port) {
  return sock::transmitPacket(&udp_socket_, packet, ip, port);
}

bool Io::getEndpoint(char* ip, size_t ip_len, uint16_t* port) {
  return sock::getEndpoint(&udp_socket_, ip, ip_len, port);
}

bool Io::start(const char* bind_ip) {
  if (!sock::initialize(&udp_socket_, false, bind_ip)) return false;
  return thread::initialize(&io_thread_, runIo, nullptr, io_stack_, sizeof(io_stack_), "xbot-io");
}

}  // namespace xbot::service
