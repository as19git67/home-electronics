#pragma once

#include "esphome/core/defines.h"
// Nur bauen, wenn die Plattform in der YAML genutzt wird
#ifdef USE_EVENT

#include "esphome/components/event/event.h"
#include "esphome/core/component.h"
#include "enocean.h"

namespace esphome {
namespace enocean {

// Wippschalter F6-02-xx als Event-Entität: press_a0 ... press_b1, release
class EnOceanRockerEvent : public event::Event, public Component, public EnOceanListener {
 public:
  void set_sender_id(uint32_t id) { this->sender_id_ = id; }

  uint32_t get_sender_id() const override { return this->sender_id_; }
  void on_telegram(const Telegram &telegram) override;
  void dump_config() override;

 protected:
  uint32_t sender_id_{0};
};

}  // namespace enocean
}  // namespace esphome

#endif  // USE_EVENT
