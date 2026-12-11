#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_TEXT_SENSOR

#include "enocean_text_sensor.h"

#include <cinttypes>

#include "esphome/core/log.h"

namespace esphome {
namespace enocean {

static const char *const TAG = "enocean.text_sensor";

void EnOceanWindowHandleSensor::on_telegram(const Telegram &telegram) {
  WindowHandle handle;
  if (!decode_window_handle(telegram, handle)) {
    ESP_LOGW(TAG, "'%s': kein Fenstergriff-Telegramm (RORG %02X, Daten %02X)", LOG_STR_ARG(this->get_log_name()),
             telegram.rorg, telegram.payload[0]);
    return;
  }
  switch (handle) {
    case HANDLE_OPEN:
      this->publish_state("offen");
      break;
    case HANDLE_TILTED:
      this->publish_state("gekippt");
      break;
    default:
      this->publish_state("geschlossen");
      break;
  }
}

void EnOceanWindowHandleSensor::dump_config() {
  LOG_TEXT_SENSOR("", "EnOcean Fenstergriff", this);
  ESP_LOGCONFIG(TAG, "  Sender-ID: %08" PRIX32 ", EEP F6-10-00", this->sender_id_);
}

}  // namespace enocean
}  // namespace esphome

#endif  // USE_TEXT_SENSOR
