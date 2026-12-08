#pragma once
#include "FreeRTOS.h"
#include "semphr.h"

namespace xbot::service::mutex {
struct Mutex {
  StaticSemaphore_t storage;
  SemaphoreHandle_t handle;
};
}  // namespace xbot::service::mutex
#define XBOT_MUTEX_TYPEDEF xbot::service::mutex::Mutex
