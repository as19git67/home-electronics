#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_SENSOR

#include "enocean_sensor.h"

#include <cinttypes>

#include "esphome/core/log.h"

namespace esphome {
namespace enocean {

static const char *const TAG = "enocean.sensor";

void EnOceanTemperatureSensor::on_telegram(const Telegram &telegram) {
  TemperatureReading reading;
  if (!decode_temperature(telegram, this->eep_type_, reading)) {
    ESP_LOGW(TAG, "'%s': kein 4BS-Telegramm (RORG %02X)", LOG_STR_ARG(this->get_log_name()), telegram.rorg);
    return;
  }
  if (reading.teach_in) {
    // Lerntelegramm (LRN-Taste am Fühler) trägt keinen Messwert
    ESP_LOGI(TAG, "'%s': Lerntelegramm", LOG_STR_ARG(this->get_log_name()));
    return;
  }
  this->publish_state(reading.celsius);
}

void EnOceanTemperatureSensor::dump_config() {
  LOG_SENSOR("", "EnOcean Temperatur", this);
  ESP_LOGCONFIG(TAG, "  Sender-ID: %08" PRIX32, this->sender_id_);
  ESP_LOGCONFIG(TAG, "  EEP: A5-02-%02X", this->eep_type_);
}

}  // namespace enocean
}  // namespace esphome

#endif  // USE_SENSOR
