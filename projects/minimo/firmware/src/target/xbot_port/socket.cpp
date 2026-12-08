// UDP über lwIP-Sockets (Netz: SLIP auf USART1, siehe net.cpp)
#include <cstdio>
#include <cstring>
#include <xbot-service/portable/socket.hpp>
#include <xbot/config.hpp>

#include "FreeRTOS.h"
#include "lwip/inet.h"
#include "lwip/netif.h"
#include "lwip/sockets.h"
#include "task.h"

using namespace xbot::service::sock;
using namespace xbot::service::packet;

bool xbot::service::sock::initialize(SocketPtr socket_ptr, bool bind_multicast, const char* bind_ip) {
  *socket_ptr = -1;
  const int fd = lwip_socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
  if (fd < 0) return false;

  timeval tv{};
  tv.tv_sec = 1;
  if (lwip_setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv)) < 0) {
    lwip_close(fd);
    return false;
  }

  sockaddr_in saddr{};
  saddr.sin_family = AF_INET;
  saddr.sin_addr.s_addr = inet_addr(bind_ip);
  if (bind_multicast) {
    int opt = 1;
    lwip_setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    saddr.sin_port = lwip_htons(xbot::config::multicast_port);
  }
  if (lwip_bind(fd, reinterpret_cast<sockaddr*>(&saddr), sizeof(saddr)) < 0) {
    lwip_close(fd);
    return false;
  }
  *socket_ptr = fd;
  return true;
}

void xbot::service::sock::deinitialize(SocketPtr socket) {
  if (socket != nullptr && *socket >= 0) lwip_close(*socket);
}

bool xbot::service::sock::subscribeMulticast(SocketPtr socket, const char* ip) {
  // Die Firmware empfängt nur Unicast; Multicast-Empfang (IGMP) ist im lwIP aus.
  (void)socket;
  (void)ip;
  return false;
}

bool xbot::service::sock::receivePacket(SocketPtr socket, PacketPtr* packet) {
  const PacketPtr pkt = allocatePacket();
  if (pkt == nullptr) {
    vTaskDelay(1);  // keine freien Puffer: kurz warten statt Dauerschleife
    return false;
  }
  sockaddr_in from{};
  socklen_t from_len = sizeof(from);
  const int len = lwip_recvfrom(*socket, pkt->buffer, xbot::config::max_packet_size, 0,
                                reinterpret_cast<sockaddr*>(&from), &from_len);
  if (len < 0) {
    freePacket(pkt);
    return false;
  }
  pkt->used_data = static_cast<size_t>(len);
  *packet = pkt;
  return true;
}

bool xbot::service::sock::transmitPacket(SocketPtr socket, PacketPtr packet, uint32_t ip, uint16_t port) {
  sockaddr_in addr{};
  addr.sin_family = AF_INET;
  addr.sin_port = lwip_htons(port);
  addr.sin_addr.s_addr = lwip_htonl(ip);
  const int r = lwip_sendto(*socket, packet->buffer, packet->used_data, 0, reinterpret_cast<const sockaddr*>(&addr),
                            sizeof(addr));
  freePacket(packet);
  return r >= 0;
}

bool xbot::service::sock::transmitPacket(SocketPtr socket, PacketPtr packet, const char* ip, uint16_t port) {
  return transmitPacket(socket, packet, lwip_ntohl(inet_addr(ip)), port);
}

bool xbot::service::sock::getEndpoint(SocketPtr socket, char* ip, size_t ip_len, uint16_t* port) {
  if (socket == nullptr || ip == nullptr || port == nullptr) return false;
  sockaddr_in addr{};
  socklen_t len = sizeof(addr);
  if (lwip_getsockname(*socket, reinterpret_cast<sockaddr*>(&addr), &len) < 0) return false;
  ip4_addr_t a;
  a.addr = addr.sin_addr.s_addr;
  if (a.addr == 0 && netif_default != nullptr) a = *netif_ip4_addr(netif_default);
  char buf[IP4ADDR_STRLEN_MAX];
  if (ip4addr_ntoa_r(&a, buf, sizeof(buf)) == nullptr || strlen(buf) >= ip_len) return false;
  strcpy(ip, buf);
  *port = lwip_ntohs(addr.sin_port);
  return true;
}

bool xbot::service::sock::closeSocket(SocketPtr socket) {
  if (socket == nullptr) return true;
  return lwip_close(*socket) == 0;
}
