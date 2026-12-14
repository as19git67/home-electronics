// Test der ESP3-/EEP-Dekodierung auf dem PC (ohne ESPHome):
//   g++ -std=c++17 -Wall -Werror -I components/enocean tests/test_esp3.cpp components/enocean/esp3.cpp
#include <cstdio>
#include <cstdlib>
#include <vector>

#include "esp3.h"

using namespace esphome::enocean;

static int failures = 0;
#define CHECK(cond)                                                    \
  do {                                                                 \
    if (!(cond)) {                                                     \
      std::printf("%s:%d: FEHLER: %s\n", __FILE__, __LINE__, #cond);   \
      failures++;                                                      \
    }                                                                  \
  } while (0)

static std::vector<uint8_t> radio(uint8_t rorg, uint8_t data, uint32_t id, uint8_t status, uint8_t dbm) {
  std::vector<uint8_t> d = {rorg, data, uint8_t(id >> 24), uint8_t(id >> 16), uint8_t(id >> 8), uint8_t(id), status};
  std::vector<uint8_t> o = {0x01, 0xFF, 0xFF, 0xFF, 0xFF, dbm, 0x00};
  return esp3_encode(PACKET_RADIO_ERP1, d, o);
}

// 4BS-Telegramm mit Nutzdaten DB3..DB0
static std::vector<uint8_t> radio4(const uint8_t db[4], uint32_t id) {
  std::vector<uint8_t> d = {RORG_4BS, db[0], db[1], db[2], db[3],
                            uint8_t(id >> 24), uint8_t(id >> 16), uint8_t(id >> 8), uint8_t(id), 0x00};
  std::vector<uint8_t> o = {0x01, 0xFF, 0xFF, 0xFF, 0xFF, 0x50, 0x00};
  return esp3_encode(PACKET_RADIO_ERP1, d, o);
}

static bool near(float a, float b) { return a - b < 0.01f && b - a < 0.01f; }

static bool parse(Esp3Parser &p, const std::vector<uint8_t> &bytes, Telegram &t) {
  bool got = false;
  for (uint8_t b : bytes) {
    if (p.feed(b)) {
      got = decode_erp1(p.packet(), t);
    }
  }
  return got;
}

int main() {
  // Bekanntes Paket aus der ESP3-Spezifikation: CO_RD_VERSION = 55 00 01 00 05 70 03 09
  auto version = esp3_encode(PACKET_COMMON_COMMAND, {CO_RD_VERSION});
  const std::vector<uint8_t> expected = {0x55, 0x00, 0x01, 0x00, 0x05, 0x70, 0x03, 0x09};
  CHECK(version == expected);

  Esp3Parser p;
  Telegram t;

  // Wippschalter: A0 gedrückt (R1=1, EB=1), N-Message (T21+NU)
  CHECK(parse(p, radio(RORG_RPS, 0x30, 0xFEF12345, 0x30, 0x48), t));
  CHECK(t.sender_id == 0xFEF12345);
  CHECK(t.dbm == -72);
  RockerAction r;
  CHECK(decode_rocker(t, r));
  CHECK(r.pressed && r.buttons == (1u << ROCKER_A0));

  // B1 gedrückt (R1=2)
  CHECK(parse(p, radio(RORG_RPS, 0x50, 0xFEF12345, 0x30, 0x48), t));
  CHECK(decode_rocker(t, r) && r.pressed && r.buttons == (1u << ROCKER_B1));

  // Zwei Tasten: A1 + B0 (R1=0, EB=1, R2=3, SA=1) = 0x17
  CHECK(parse(p, radio(RORG_RPS, 0x17, 0xFEF12345, 0x30, 0x48), t));
  CHECK(decode_rocker(t, r) && r.pressed && r.buttons == ((1u << ROCKER_A1) | (1u << ROCKER_B0)));

  // Loslassen: Daten 00, U-Message (nur T21)
  CHECK(parse(p, radio(RORG_RPS, 0x00, 0xFEF12345, 0x20, 0x48), t));
  CHECK(decode_rocker(t, r) && !r.pressed && r.buttons == 0);

  // Fensterkontakt D5-00-01: offen (LRN=1, CO=0) = 0x08, geschlossen = 0x09, Lerntelegramm = 0x00
  ContactState c;
  CHECK(parse(p, radio(RORG_1BS, 0x08, 0x01823456, 0x00, 0x50), t));
  CHECK(decode_contact(t, c) && !c.teach_in && !c.closed);
  CHECK(parse(p, radio(RORG_1BS, 0x09, 0x01823456, 0x00, 0x50), t));
  CHECK(decode_contact(t, c) && !c.teach_in && c.closed);
  CHECK(parse(p, radio(RORG_1BS, 0x00, 0x01823456, 0x00, 0x50), t));
  CHECK(decode_contact(t, c) && c.teach_in);
  CHECK(!decode_rocker(t, r));

  // Fenstergriff F6-10-00: 0xF0 = zu, 0xC0/0xE0 = offen, 0xD0 = gekippt (T21=1, NU=0)
  WindowHandle h;
  CHECK(parse(p, radio(RORG_RPS, 0xF0, 0x0021332D, 0x20, 0x50), t));
  CHECK(decode_window_handle(t, h) && h == HANDLE_CLOSED);
  CHECK(parse(p, radio(RORG_RPS, 0xC0, 0x0021332D, 0x20, 0x50), t));
  CHECK(decode_window_handle(t, h) && h == HANDLE_OPEN);
  CHECK(parse(p, radio(RORG_RPS, 0xE0, 0x0021332D, 0x20, 0x50), t));
  CHECK(decode_window_handle(t, h) && h == HANDLE_OPEN);
  CHECK(parse(p, radio(RORG_RPS, 0xD0, 0x0021332D, 0x20, 0x50), t));
  CHECK(decode_window_handle(t, h) && h == HANDLE_TILTED);
  CHECK(parse(p, radio(RORG_RPS, 0x30, 0x0021332D, 0x30, 0x50), t));
  CHECK(!decode_window_handle(t, h));
  CHECK(parse(p, radio(RORG_1BS, 0x09, 0x0021332D, 0x00, 0x50), t));
  CHECK(!decode_window_handle(t, h));

  // Temperaturfühler A5-02-05 (0..40 °C, DB1 255..0), LRN=1 in DB0
  TemperatureReading tr;
  const uint8_t cold[4] = {0x00, 0x00, 0xFF, 0x08};
  CHECK(parse(p, radio4(cold, 0x01812044), t));
  CHECK(t.sender_id == 0x01812044 && t.payload_len == 4);
  CHECK(decode_temperature(t, 0x05, tr) && !tr.teach_in && near(tr.celsius, 0.0f));
  const uint8_t warm[4] = {0x00, 0x00, 0x00, 0x08};
  CHECK(parse(p, radio4(warm, 0x01812044), t));
  CHECK(decode_temperature(t, 0x05, tr) && near(tr.celsius, 40.0f));
  // 0x6A = 106: 40 - 106 * 40 / 255 = 23,37 °C
  const uint8_t room[4] = {0x00, 0x00, 0x6A, 0x08};
  CHECK(parse(p, radio4(room, 0x01812044), t));
  CHECK(decode_temperature(t, 0x05, tr) && near(tr.celsius, 23.37f));
  // Andere Typen: A5-02-01 = -40..0 °C, A5-02-0B = 60..100 °C
  CHECK(decode_temperature(t, 0x01, tr) && near(tr.celsius, -16.63f));
  CHECK(decode_temperature(t, 0x0B, tr) && near(tr.celsius, 83.37f));
  CHECK(!decode_temperature(t, 0x00, tr) && !decode_temperature(t, 0x0C, tr));
  // Lerntelegramm (LRN=0): Kennung FUNC 02, TYPE 05 in DB3/DB2
  const uint8_t teach[4] = {0x08, 0x28, 0x0B, 0x80};
  CHECK(parse(p, radio4(teach, 0x01812044), t));
  CHECK(decode_temperature(t, 0x05, tr) && tr.teach_in);
  CHECK(!decode_rocker(t, r) && !decode_contact(t, c));
  // Kein 4BS
  CHECK(parse(p, radio(RORG_1BS, 0x09, 0x01812044, 0x00, 0x50), t));
  CHECK(!decode_temperature(t, 0x05, tr));

  // Störbytes, ein falsches Sync-Byte und ein abgeschnittenes Paket davor
  auto good = radio(RORG_RPS, 0x30, 0x0000ABCD, 0x30, 0x40);
  std::vector<uint8_t> noisy = {0x00, 0x55, 0x12, 0xFF};
  noisy.insert(noisy.end(), good.begin(), good.begin() + 9);
  noisy.insert(noisy.end(), good.begin(), good.end());
  Esp3Parser p2;
  int packets = 0;
  for (uint8_t b : noisy) {
    if (p2.feed(b)) {
      packets++;
      CHECK(decode_erp1(p2.packet(), t) && t.sender_id == 0x0000ABCD);
    }
  }
  CHECK(packets == 1);

  // Daten-CRC falsch: kein Paket
  auto bad = good;
  bad.back() ^= 0xFF;
  Esp3Parser p3;
  bool any = false;
  for (uint8_t b : bad)
    any |= p3.feed(b);
  CHECK(!any);

  if (failures == 0)
    std::printf("Alle ESP3-Tests bestanden\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
