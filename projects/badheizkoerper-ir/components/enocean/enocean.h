#pragma once

#include <vector>

#include "esphome/components/uart/uart.h"
#include "esphome/core/component.h"
#include "esp3.h"

namespace esphome {
namespace enocean {

class EnOceanListener {
 public:
  virtual uint32_t get_sender_id() const = 0;
  virtual void on_telegram(const Telegram &telegram) = 0;
};

// Liest ESP3-Pakete vom TCM 310 und verteilt Funktelegramme nach Sender-ID.
class EnOceanComponent : public Component, public uart::UARTDevice {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

  void register_listener(EnOceanListener *listener) { this->listeners_.push_back(listener); }

 protected:
  void send_command_(uint8_t command);
  void handle_packet_(const Esp3Packet &packet);
  void handle_response_(const Esp3Packet &packet);

  Esp3Parser parser_;
  std::vector<EnOceanListener *> listeners_;
  uint8_t pending_command_{0};
  uint32_t base_id_{0};
  char app_version_[16]{};
  uint32_t telegrams_{0};
};

}  // namespace enocean
}  // namespace esphome
