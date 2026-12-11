// ESP3-Protokoll (EnOcean Serial Protocol 3) und Dekodierung der EEPs
// F6-02-xx (RPS, Wippschalter) und D5-00-01 (1BS, Fensterkontakt).
//
// Diese Datei hängt nicht von ESPHome ab, damit sie auch auf dem PC getestet
// werden kann (tests/test_esp3.cpp).
//
// Quellen:
//   ESP3:  https://enocean.com/esp
//   EEP:   https://www.enocean-alliance.org/wp-content/uploads/2020/07/EnOcean-Equipment-Profiles-3-1.pdf

#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace esphome {
namespace enocean {

static const uint8_t ESP3_SYNC = 0x55;
static const uint8_t ESP3_HEADER_LEN = 4;
// Größer werden die Pakete des TCM 310 nicht; schützt vor Müll auf der Leitung.
static const uint16_t ESP3_MAX_PAYLOAD = 512;

// Pakettypen
static const uint8_t PACKET_RADIO_ERP1 = 0x01;
static const uint8_t PACKET_RESPONSE = 0x02;
static const uint8_t PACKET_EVENT = 0x04;
static const uint8_t PACKET_COMMON_COMMAND = 0x05;

// Common Commands
static const uint8_t CO_RD_VERSION = 0x03;
static const uint8_t CO_RD_IDBASE = 0x08;

// Telegrammtypen (RORG)
static const uint8_t RORG_RPS = 0xF6;
static const uint8_t RORG_1BS = 0xD5;
static const uint8_t RORG_4BS = 0xA5;
static const uint8_t RORG_VLD = 0xD2;

// CRC8 nach ESP3 (Polynom x^8 + x^2 + x + 1, Startwert 0)
uint8_t crc8(const uint8_t *data, size_t len, uint8_t crc = 0);

struct Esp3Packet {
  uint8_t type{0};
  std::vector<uint8_t> data;
  std::vector<uint8_t> optional;
};

// Baut ein vollständiges ESP3-Paket (Sync, Header, CRCs) zum Senden.
std::vector<uint8_t> esp3_encode(uint8_t type, const std::vector<uint8_t> &data,
                                 const std::vector<uint8_t> &optional = {});

// Byteweiser Empfänger. Synchronisiert sich nach Störungen über Sync-Byte und
// Header-CRC neu.
class Esp3Parser {
 public:
  // Gibt true zurück, wenn mit diesem Byte ein gültiges Paket fertig ist.
  bool feed(uint8_t byte);
  const Esp3Packet &packet() const { return this->packet_; }
  uint32_t crc_errors() const { return this->crc_errors_; }

 protected:
  bool try_parse_();
  std::vector<uint8_t> buf_;
  Esp3Packet packet_;
  uint32_t crc_errors_{0};
};

// Funktelegramm aus einem RADIO_ERP1-Paket
struct Telegram {
  uint8_t rorg{0};
  uint8_t payload[14]{};
  uint8_t payload_len{0};
  uint32_t sender_id{0};
  uint8_t status{0};
  uint32_t destination_id{0xFFFFFFFF};
  int8_t dbm{0};  // 0 = unbekannt
  uint8_t subtelegrams{0};
};

bool decode_erp1(const Esp3Packet &packet, Telegram &out);

// Tasten eines Wippschalters nach EEP F6-02-01/02: Bitmaske über die Tasten
enum RockerButton : uint8_t {
  ROCKER_A1 = 0,  // "AI", Wippe A oben
  ROCKER_A0 = 1,  // Wippe A unten
  ROCKER_B1 = 2,  // "BI", Wippe B oben
  ROCKER_B0 = 3,  // Wippe B unten
};

struct RockerAction {
  bool pressed{false};   // false = losgelassen (betrifft alle Tasten)
  uint8_t buttons{0};    // Bitmaske 1 << RockerButton; 0 bei "3 oder 4 Tasten"
};

// RPS-Telegramm F6-02-xx dekodieren; false, wenn es kein RPS-Telegramm ist.
bool decode_rocker(const Telegram &t, RockerAction &out);

struct ContactState {
  bool teach_in{false};  // Lerntelegramm (LRN-Taste am Sender)
  bool closed{false};
};

// 1BS-Telegramm D5-00-01 dekodieren; false, wenn es kein 1BS-Telegramm ist.
bool decode_contact(const Telegram &t, ContactState &out);

}  // namespace enocean
}  // namespace esphome
