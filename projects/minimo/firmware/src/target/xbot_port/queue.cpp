#include <xbot-service/portable/queue.hpp>

using namespace xbot::service::queue;

namespace {
TickType_t to_ticks(uint32_t micros) {
  if (micros == UINT32_MAX) return portMAX_DELAY;
  // aufrunden, damit eine kurze Wartezeit nicht zu 0 wird
  const uint64_t ticks = (static_cast<uint64_t>(micros) * configTICK_RATE_HZ + 999'999) / 1'000'000;
  return ticks >= portMAX_DELAY ? portMAX_DELAY - 1 : static_cast<TickType_t>(ticks);
}
}  // namespace

bool xbot::service::queue::initialize(QueuePtr queue, size_t queue_length, void* buf, size_t buflen) {
  if (buf == nullptr || buflen < queue_length * sizeof(void*)) return false;
  queue->handle = xQueueCreateStatic(queue_length, sizeof(void*), static_cast<uint8_t*>(buf), &queue->storage);
  return queue->handle != nullptr;
}

bool xbot::service::queue::queuePopItem(QueuePtr queue, void** result, uint32_t timeout_micros) {
  return xQueueReceive(queue->handle, result, to_ticks(timeout_micros)) == pdTRUE;
}

bool xbot::service::queue::queuePushItem(QueuePtr queue, void* item) {
  return xQueueSend(queue->handle, &item, 0) == pdTRUE;
}

void xbot::service::queue::deinitialize(QueuePtr queue) { vQueueDelete(queue->handle); }
