#pragma once

#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_SENSOR

#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"
#include "enocean.h"

namespace esphome {
namespace enocean {

// Temperaturfühler A5-02-01..0B (z. B. STM 330 = A5-02-05)
class EnOceanTemperatureSensor : public sensor::Sensor, public Component, public EnOceanListener {
 public:
  void set_sender_id(uint32_t id) { this->sender_id_ = id; }
  void set_eep_type(uint8_t type) { this->eep_type_ = type; }

  uint32_t get_sender_id() const override { return this->sender_id_; }
  void on_telegram(const Telegram &telegram) override;
  void dump_config() override;

 protected:
  uint32_t sender_id_{0};
  uint8_t eep_type_{0x05};
};

}  // namespace enocean
}  // namespace esphome

#endif  // USE_SENSOR
