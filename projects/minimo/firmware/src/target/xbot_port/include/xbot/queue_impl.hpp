#pragma once
#include "FreeRTOS.h"
#include "queue.h"

namespace xbot::service::queue {
struct Queue {
  StaticQueue_t storage;
  QueueHandle_t handle;
};
}  // namespace xbot::service::queue
#define XBOT_QUEUE_TYPEDEF xbot::service::queue::Queue
