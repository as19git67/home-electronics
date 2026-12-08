#pragma once
#include "FreeRTOS.h"
#include "task.h"

namespace xbot::service::thread {
struct Thread {
  StaticTask_t tcb;
  TaskHandle_t handle;
};
}  // namespace xbot::service::thread
#define XBOT_THREAD_TYPEDEF xbot::service::thread::Thread
