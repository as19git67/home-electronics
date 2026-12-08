#include <ulog.h>

#include <cstring>
#include <xbot-service/portable/mutex.hpp>
#include <xbot-service/portable/system.hpp>

#include "FreeRTOS.h"
#include "stm32g4xx.h"
#include "task.h"

namespace xbot::service::system {

XBOT_MUTEX_TYPEDEF ulog_mutex_;
uint8_t node_id_[16]{};

void initSystem(uint32_t node_id) {
  xbot::service::mutex::initialize(&ulog_mutex_);
  // Kennung aus der 96-Bit-Seriennummer des STM32 (oder fest vorgegeben)
  memset(node_id_, 0, sizeof(node_id_));
  if (node_id != 0) {
    node_id_[0] = node_id >> 8;
    node_id_[1] = node_id & 0xFF;
  } else {
    memcpy(node_id_, reinterpret_cast<const void*>(UID_BASE), 12);
  }
  ULOG_INIT();
}

// Mikrosekunden aus FreeRTOS-Tick (1 kHz) und dem SysTick-Zähler; läuft wie
// beim Linux-Port nach 2^32 µs über.
uint32_t getTimeMicros() {
  const uint32_t load = SysTick->LOAD + 1;
  TickType_t ticks;
  uint32_t val;
  do {
    ticks = xTaskGetTickCount();
    val = SysTick->VAL;
  } while (ticks != xTaskGetTickCount());
  // Ein noch nicht bearbeiteter Überlauf: COUNTFLAG gesetzt und Wert frisch geladen
  if ((SCB->ICSR & SCB_ICSR_PENDSTSET_Msk) && val > load / 2) ++ticks;
  const uint32_t sub = (load - 1 - val) / (load / 1000u);
  return static_cast<uint32_t>(ticks) * (1'000'000u / configTICK_RATE_HZ) + sub;
}

bool getNodeId(uint8_t* id, size_t id_len) {
  if (id_len != sizeof(node_id_)) return false;
  memcpy(id, node_id_, id_len);
  return true;
}

}  // namespace xbot::service::system

void ulog_lock_mutex() { xbot::service::mutex::lockMutex(&xbot::service::system::ulog_mutex_); }

void ulog_unlock_mutex() { xbot::service::mutex::unlockMutex(&xbot::service::system::ulog_mutex_); }
