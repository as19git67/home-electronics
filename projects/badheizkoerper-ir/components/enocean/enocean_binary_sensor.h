#pragma once

#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_BINARY_SENSOR

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/core/component.h"
#include "enocean.h"

namespace esphome {
namespace enocean {

enum BinarySensorType : uint8_t {
  TYPE_CONTACT,  // D5-00-01: ein = offen
  TYPE_ROCKER,   // F6-02-xx: ein = Taste gedrückt
  TYPE_WINDOW_HANDLE,  // F6-10-00: ein = Griff nicht unten (offen oder gekippt)
};

class EnOceanBinarySensor : public binary_sensor::BinarySensor, public Component, public EnOceanListener {
 public:
  void set_sender_id(uint32_t id) { this->sender_id_ = id; }
  void set_type(BinarySensorType type) { this->type_ = type; }
  void set_button(uint8_t button) { this->button_ = button; }

  uint32_t get_sender_id() const override { return this->sender_id_; }
  void on_telegram(const Telegram &telegram) override;
  void dump_config() override;

 protected:
  uint32_t sender_id_{0};
  BinarySensorType type_{TYPE_CONTACT};
  uint8_t button_{0};
};

}  // namespace enocean
}  // namespace esphome

#endif  // USE_BINARY_SENSOR
