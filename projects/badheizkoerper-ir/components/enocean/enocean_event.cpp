#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_EVENT

#include "enocean_event.h"

#include <cinttypes>

#include "esphome/core/log.h"

namespace esphome {
namespace enocean {

static const char *const TAG = "enocean.event";
// Reihenfolge wie RockerButton
static const char *const PRESS_EVENTS[] = {"press_a1", "press_a0", "press_b1", "press_b0"};

void EnOceanRockerEvent::on_telegram(const Telegram &telegram) {
  RockerAction action;
  if (!decode_rocker(telegram, action)) {
    ESP_LOGW(TAG, "'%s': kein RPS-Telegramm (RORG %02X)", LOG_STR_ARG(this->get_log_name()), telegram.rorg);
    return;
  }
  if (!action.pressed) {
    this->trigger("release");
    return;
  }
  for (uint8_t b = 0; b < 4; b++) {
    if (action.buttons & (1u << b))
      this->trigger(PRESS_EVENTS[b]);
  }
}

void EnOceanRockerEvent::dump_config() {
  LOG_EVENT("", "EnOcean Wippschalter", this);
  ESP_LOGCONFIG(TAG, "  Sender-ID: %08" PRIX32, this->sender_id_);
}

}  // namespace enocean
}  // namespace esphome

#endif  // USE_EVENT
