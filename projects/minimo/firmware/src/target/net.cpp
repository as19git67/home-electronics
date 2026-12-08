#include "net.hpp"

#include "FreeRTOS.h"
#include "lwip/inet.h"
#include "lwip/netif.h"
#include "lwip/tcpip.h"
#include "net_config.hpp"
#include "netif/slipif.h"
#include "semphr.h"

namespace {
netif slip_netif;
StaticSemaphore_t ready_storage;
SemaphoreHandle_t ready;
}  // namespace

void net::init() {
  ready = xSemaphoreCreateBinaryStatic(&ready_storage);
  tcpip_init([](void*) { xSemaphoreGive(ready); }, nullptr);
  xSemaphoreTake(ready, portMAX_DELAY);

  ip4_addr_t ip, mask, gw;
  ip4addr_aton(kMcuIp, &ip);
  ip4addr_aton(kNetmask, &mask);
  ip4addr_aton(kPiIp, &gw);
  LOCK_TCPIP_CORE();
  // state = Nummer der seriellen Schnittstelle für sio_open (nur eine)
  netif_add(&slip_netif, &ip, &mask, &gw, nullptr, slipif_init, tcpip_input);
  netif_set_default(&slip_netif);
  netif_set_up(&slip_netif);
  netif_set_link_up(&slip_netif);
  UNLOCK_TCPIP_CORE();
}
