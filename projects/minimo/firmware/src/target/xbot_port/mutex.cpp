#include <xbot-service/portable/mutex.hpp>

using namespace xbot::service::mutex;

// Rekursiv wie im Linux-Port (std::recursive_mutex)
bool xbot::service::mutex::initialize(MutexPtr mutex) {
  mutex->handle = xSemaphoreCreateRecursiveMutexStatic(&mutex->storage);
  return mutex->handle != nullptr;
}

void xbot::service::mutex::deinitialize(MutexPtr mutex) { vSemaphoreDelete(mutex->handle); }

void xbot::service::mutex::lockMutex(MutexPtr mutex) { xSemaphoreTakeRecursive(mutex->handle, portMAX_DELAY); }

void xbot::service::mutex::unlockMutex(MutexPtr mutex) { xSemaphoreGiveRecursive(mutex->handle); }
