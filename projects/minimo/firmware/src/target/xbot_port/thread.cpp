#include <xbot-service/portable/thread.hpp>

using namespace xbot::service::thread;

// Dienste und IO laufen mit gleicher Priorität über der Leerlaufaufgabe und
// unter tcpip (lwIP) und der Ein/Aus-Aufgabe.
static constexpr UBaseType_t kPriority = tskIDLE_PRIORITY + 2;

bool xbot::service::thread::initialize(ThreadPtr thread, void (*threadfunc)(void*), void* arg, void* stackbuf,
                                       size_t buflen, const char* name) {
  if (stackbuf == nullptr || buflen < configMINIMAL_STACK_SIZE * sizeof(StackType_t)) return false;
  thread->handle = xTaskCreateStatic(threadfunc, name, buflen / sizeof(StackType_t), arg, kPriority,
                                     static_cast<StackType_t*>(stackbuf), &thread->tcb);
  return thread->handle != nullptr;
}

void xbot::service::thread::deinitialize(ThreadPtr thread) { vTaskDelete(thread->handle); }
