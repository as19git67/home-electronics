#include "esp3.h"

namespace esphome {
namespace enocean {

uint8_t crc8(const uint8_t *data, size_t len, uint8_t crc) {
  for (size_t i = 0; i < len; i++) {
    crc ^= data[i];
    for (int b = 0; b < 8; b++)
      crc = (crc & 0x80) ? static_cast<uint8_t>((crc << 1) ^ 0x07) : static_cast<uint8_t>(crc << 1);
  }
  return crc;
}

std::vector<uint8_t> esp3_encode(uint8_t type, const std::vector<uint8_t> &data,
                                 const std::vector<uint8_t> &optional) {
  std::vector<uint8_t> out;
  out.reserve(7 + data.size() + optional.size());
  out.push_back(ESP3_SYNC);
  out.push_back(static_cast<uint8_t>(data.size() >> 8));
  out.push_back(static_cast<uint8_t>(data.size() & 0xFF));
  out.push_back(static_cast<uint8_t>(optional.size()));
  out.push_back(type);
  out.push_back(crc8(&out[1], ESP3_HEADER_LEN));
  out.insert(out.end(), data.begin(), data.end());
  out.insert(out.end(), optional.begin(), optional.end());
  out.push_back(crc8(&out[6], data.size() + optional.size()));
  return out;
}

bool Esp3Parser::feed(uint8_t byte) {
  // Außerhalb eines Pakets nur auf das Sync-Byte warten
  if (this->buf_.empty() && byte != ESP3_SYNC)
    return false;
  this->buf_.push_back(byte);
  return this->try_parse_();
}

bool Esp3Parser::try_parse_() {
  while (!this->buf_.empty()) {
    if (this->buf_[0] != ESP3_SYNC) {
      this->buf_.erase(this->buf_.begin());
      continue;
    }
    if (this->buf_.size() < 1 + ESP3_HEADER_LEN + 1)
      return false;
    const uint8_t *b = this->buf_.data();
    uint16_t data_len = (static_cast<uint16_t>(b[1]) << 8) | b[2];
    uint8_t opt_len = b[3];
    if (crc8(b + 1, ESP3_HEADER_LEN) != b[5] || data_len + opt_len > ESP3_MAX_PAYLOAD) {
      // Kein gültiger Header: ab dem nächsten Sync-Byte neu versuchen
      this->crc_errors_++;
      this->buf_.erase(this->buf_.begin());
      continue;
    }
    size_t total = 6u + data_len + opt_len + 1u;
    if (this->buf_.size() < total)
      return false;
    if (crc8(b + 6, data_len + opt_len) != b[total - 1]) {
      this->crc_errors_++;
      this->buf_.erase(this->buf_.begin());
      continue;
    }
    this->packet_.type = b[4];
    this->packet_.data.assign(b + 6, b + 6 + data_len);
    this->packet_.optional.assign(b + 6 + data_len, b + 6 + data_len + opt_len);
    this->buf_.erase(this->buf_.begin(), this->buf_.begin() + total);
    return true;
  }
  return false;
}

static uint32_t be32(const uint8_t *p) {
  return (static_cast<uint32_t>(p[0]) << 24) | (static_cast<uint32_t>(p[1]) << 16) |
         (static_cast<uint32_t>(p[2]) << 8) | p[3];
}

bool decode_erp1(const Esp3Packet &packet, Telegram &out) {
  // RORG + mind. 1 Nutzbyte + Sender-ID (4) + Status
  if (packet.type != PACKET_RADIO_ERP1 || packet.data.size() < 7)
    return false;
  size_t payload_len = packet.data.size() - 6;
  if (payload_len > sizeof(out.payload))
    return false;
  const uint8_t *d = packet.data.data();
  out = Telegram{};
  out.rorg = d[0];
  out.payload_len = static_cast<uint8_t>(payload_len);
  for (size_t i = 0; i < payload_len; i++)
    out.payload[i] = d[1 + i];
  out.sender_id = be32(d + 1 + payload_len);
  out.status = d[5 + payload_len];
  // Optionale Daten: SubTelNum, Destination ID (4), dBm, Security Level
  if (packet.optional.size() >= 6) {
    const uint8_t *o = packet.optional.data();
    out.subtelegrams = o[0];
    out.destination_id = be32(o + 1);
    out.dbm = static_cast<int8_t>(-static_cast<int>(o[5]));
  }
  return true;
}

bool decode_rocker(const Telegram &t, RockerAction &out) {
  if (t.rorg != RORG_RPS || t.payload_len != 1)
    return false;
  uint8_t data = t.payload[0];
  bool nu = (t.status & 0x10) != 0;  // N-Message (1) oder U-Message (0)
  bool eb = (data & 0x10) != 0;      // Energy Bow: 1 = gedrückt
  out = RockerAction{};
  out.pressed = eb;
  if (nu) {
    out.buttons = static_cast<uint8_t>(1u << (data >> 5));
    if (data & 0x01)  // zweite Aktion gültig
      out.buttons |= static_cast<uint8_t>(1u << ((data >> 1) & 0x07));
    out.buttons &= 0x0F;
  }
  // U-Message: gedrückt = "3 oder 4 Tasten" (welche, ist unbekannt),
  // nicht gedrückt = alle Tasten losgelassen. buttons bleibt 0.
  return true;
}

bool decode_contact(const Telegram &t, ContactState &out) {
  if (t.rorg != RORG_1BS || t.payload_len != 1)
    return false;
  uint8_t data = t.payload[0];
  out.teach_in = (data & 0x08) == 0;  // LRN-Bit: 0 = Lerntelegramm
  out.closed = (data & 0x01) != 0;    // CO: 1 = geschlossen
  return true;
}

bool decode_window_handle(const Telegram &t, WindowHandle &out) {
  if (t.rorg != RORG_RPS || t.payload_len != 1)
    return false;
  // DB0.7..4: 0b11X0 = waagrecht (offen), 0b1111 = unten (zu), 0b1101 = oben (gekippt)
  uint8_t value = t.payload[0] & 0xF0;
  if (value == 0xC0 || value == 0xE0) {
    out = HANDLE_OPEN;
  } else if (value == 0xF0) {
    out = HANDLE_CLOSED;
  } else if (value == 0xD0) {
    out = HANDLE_TILTED;
  } else {
    return false;
  }
  return true;
}

bool decode_temperature(const Telegram &t, uint8_t eep_type, TemperatureReading &out) {
  if (t.rorg != RORG_4BS || t.payload_len != 4 || eep_type < 0x01 || eep_type > 0x0B)
    return false;
  // Nutzdaten DB3 DB2 DB1 DB0; LRN-Bit in DB0.3 (0 = Lerntelegramm)
  out = TemperatureReading{};
  out.teach_in = (t.payload[3] & 0x08) == 0;
  // A5-02-01: -40..0 °C, jeder weitere Typ 10 K höher; DB1 255..0 = min..max
  float min = -40.0f + 10.0f * static_cast<float>(eep_type - 1);
  out.celsius = min + static_cast<float>(255 - t.payload[2]) * 40.0f / 255.0f;
  return true;
}

}  // namespace enocean
}  // namespace esphome
