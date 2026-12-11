#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_BINARY_SENSOR

#include "enocean_binary_sensor.h"

#include <cinttypes>

#include "esphome/core/log.h"

namespace esphome {
namespace enocean {

static const char *const TAG = "enocean.binary_sensor";
static const char *const BUTTON_NAMES[] = {"A1", "A0", "B1", "B0"};

void EnOceanBinarySensor::on_telegram(const Telegram &telegram) {
  if (this->type_ == TYPE_CONTACT) {
    ContactState contact;
    if (!decode_contact(telegram, contact)) {
      ESP_LOGW(TAG, "'%s': kein 1BS-Telegramm (RORG %02X)", LOG_STR_ARG(this->get_log_name()), telegram.rorg);
      return;
    }
    if (contact.teach_in) {
      ESP_LOGI(TAG, "'%s': Lerntelegramm, Zustand %s", LOG_STR_ARG(this->get_log_name()),
               contact.closed ? "geschlossen" : "offen");
    }
    // Auch das Lerntelegramm trägt den aktuellen Kontaktzustand
    this->publish_state(!contact.closed);
    return;
  }

  if (this->type_ == TYPE_WINDOW_HANDLE) {
    WindowHandle handle;
    if (!decode_window_handle(telegram, handle)) {
      ESP_LOGW(TAG, "'%s': kein Fenstergriff-Telegramm (RORG %02X)", LOG_STR_ARG(this->get_log_name()),
               telegram.rorg);
      return;
    }
    this->publish_state(handle != HANDLE_CLOSED);
    return;
  }

  RockerAction action;
  if (!decode_rocker(telegram, action)) {
    ESP_LOGW(TAG, "'%s': kein RPS-Telegramm (RORG %02X)", LOG_STR_ARG(this->get_log_name()), telegram.rorg);
    return;
  }
  if (!action.pressed) {
    this->publish_state(false);
  } else if (action.buttons & (1u << this->button_)) {
    this->publish_state(true);
  }
}

void EnOceanBinarySensor::dump_config() {
  LOG_BINARY_SENSOR("", "EnOcean", this);
  ESP_LOGCONFIG(TAG, "  Sender-ID: %08" PRIX32, this->sender_id_);
  if (this->type_ == TYPE_CONTACT) {
    ESP_LOGCONFIG(TAG, "  Typ: Kontakt (D5-00-01)");
  } else if (this->type_ == TYPE_WINDOW_HANDLE) {
    ESP_LOGCONFIG(TAG, "  Typ: Fenstergriff (F6-10-00)");
  } else {
    ESP_LOGCONFIG(TAG, "  Typ: Wippschalter (F6-02), Taste %s", BUTTON_NAMES[this->button_ & 3]);
  }
}

}  // namespace enocean
}  // namespace esphome

#endif  // USE_BINARY_SENSOR
