#include "enocean.h"

#include <cinttypes>
#include <cstdio>

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome {
namespace enocean {

static const char *const TAG = "enocean";

void EnOceanComponent::setup() {
  // Firmware-Version und Basis-ID abfragen: zeigt im Log, dass der TCM antwortet.
  this->send_command_(CO_RD_VERSION);
}

void EnOceanComponent::send_command_(uint8_t command) {
  auto frame = esp3_encode(PACKET_COMMON_COMMAND, {command});
  this->write_array(frame.data(), frame.size());
  this->pending_command_ = command;
}

void EnOceanComponent::loop() {
  uint8_t byte;
  // Pro Durchlauf höchstens einen UART-FIFO leeren, damit loop() kurz bleibt
  for (int i = 0; i < 256 && this->available() > 0; i++) {
    if (!this->read_byte(&byte))
      break;
    if (this->parser_.feed(byte))
      this->handle_packet_(this->parser_.packet());
  }
}

void EnOceanComponent::handle_response_(const Esp3Packet &packet) {
  uint8_t command = this->pending_command_;
  this->pending_command_ = 0;
  if (packet.data.empty())
    return;
  if (packet.data[0] != 0x00) {
    ESP_LOGW(TAG, "TCM antwortet auf Befehl 0x%02X mit Fehler 0x%02X", command, packet.data[0]);
    return;
  }
  if (command == CO_RD_VERSION && packet.data.size() >= 33) {
    const uint8_t *d = packet.data.data();
    snprintf(this->app_version_, sizeof(this->app_version_), "%u.%u.%u.%u", d[1], d[2], d[3], d[4]);
    ESP_LOGI(TAG, "TCM: App %s, API %u.%u.%u.%u, Chip-ID %02X%02X%02X%02X, %.16s", this->app_version_, d[5], d[6],
             d[7], d[8], d[9], d[10], d[11], d[12], reinterpret_cast<const char *>(d + 17));
    this->send_command_(CO_RD_IDBASE);
  } else if (command == CO_RD_IDBASE && packet.data.size() >= 5) {
    const uint8_t *d = packet.data.data();
    this->base_id_ = (uint32_t(d[1]) << 24) | (uint32_t(d[2]) << 16) | (uint32_t(d[3]) << 8) | d[4];
    ESP_LOGI(TAG, "TCM: Basis-ID %08" PRIX32, this->base_id_);
  }
}

void EnOceanComponent::handle_packet_(const Esp3Packet &packet) {
  if (packet.type == PACKET_RESPONSE) {
    this->handle_response_(packet);
    return;
  }
  if (packet.type == PACKET_EVENT) {
    ESP_LOGD(TAG, "Event-Paket 0x%02X", packet.data.empty() ? 0 : packet.data[0]);
    return;
  }
  Telegram t;
  if (!decode_erp1(packet, t)) {
    ESP_LOGV(TAG, "Paket Typ 0x%02X ignoriert", packet.type);
    return;
  }
  this->telegrams_++;

  bool known = false;
  for (auto *listener : this->listeners_) {
    if (listener->get_sender_id() == t.sender_id) {
      known = true;
      listener->on_telegram(t);
    }
  }
  char hex[3 * sizeof(t.payload) + 1];
  format_hex_pretty_to(hex, t.payload, t.payload_len, ' ');
  // Unbekannte Sender auf INFO, damit man neue Geräte im Log findet
  if (known) {
    ESP_LOGD(TAG, "Sender %08" PRIX32 " RORG %02X Daten %s Status %02X %d dBm", t.sender_id, t.rorg, hex, t.status,
             t.dbm);
  } else {
    ESP_LOGI(TAG, "Unbekannter Sender %08" PRIX32 ": RORG %02X Daten %s Status %02X %d dBm", t.sender_id, t.rorg, hex,
             t.status, t.dbm);
  }
}

void EnOceanComponent::dump_config() {
  ESP_LOGCONFIG(TAG, "EnOcean (ESP3):");
  if (this->app_version_[0] != 0) {
    ESP_LOGCONFIG(TAG, "  TCM-Firmware: %s", this->app_version_);
  } else {
    ESP_LOGCONFIG(TAG, "  TCM antwortet nicht (Verkabelung, Reset, Baudrate prüfen)");
  }
  if (this->base_id_ != 0)
    ESP_LOGCONFIG(TAG, "  Basis-ID: %08" PRIX32, this->base_id_);
  ESP_LOGCONFIG(TAG, "  Geräte: %u", static_cast<unsigned>(this->listeners_.size()));
  this->check_uart_settings(57600);
}

}  // namespace enocean
}  // namespace esphome
