// IMU an SPI4 (PE12 SCK, PE13 MISO, PE14 MOSI, PE11 CS): LSM6DS3TR-C/LSM6DSO
// (WHO_AM_I 6Ah/6Ch) oder LSM6DSV/LSM6DSVETR (70h), gleiche Pinbelegung.
// Einstellung wie fw-openmower-v2: 833 Hz (LSM6DSV: 960 Hz), ±2 g, ±2000 °/s, BDU.
// Beide Familien: CTRL3 12h, STATUS 1Eh, Gyro ab 22h, Beschleunigung ab 28h,
// ±2 g = 0,061 mg/LSB, ±2000 °/s = 70 mdps/LSB (Datenblatt LSM6DSV, DS13476).
// Abfrage aus der Sensor-Aufgabe (100 Hz), SPI per Register ohne DMA.
#include <cmath>

#include "board.hpp"
#include "gpio.hpp"
#include "hal.hpp"
#include "stm32g4xx.h"

namespace {

constexpr uint8_t kWhoAmI = 0x0F, kCtrl1Xl = 0x10, kCtrl2G = 0x11, kCtrl3C = 0x12, kStatus = 0x1E,
                  kOutGyro = 0x22;
// nur LSM6DSV: Messbereiche in eigenen Registern
constexpr uint8_t kDsvCtrl6 = 0x15, kDsvCtrl8 = 0x17;
constexpr uint8_t kIdDs3trc = 0x6A, kIdDso = 0x6C, kIdDsv = 0x70;
constexpr float kAccScale = 0.061e-3f * 9.80665f;          // ±2 g: 0,061 mg/LSB
constexpr float kGyroScale = 70e-3f * 3.14159265f / 180.f;  // ±2000 °/s: 70 mdps/LSB

enum class State : uint8_t { kInit, kReady, kMissing };
State g_state = State::kInit;
uint32_t g_tries = 0;

uint8_t xfer(uint8_t b) {
  while (!(SPI4->SR & SPI_SR_TXE)) {
  }
  *reinterpret_cast<volatile uint8_t*>(&SPI4->DR) = b;
  while (!(SPI4->SR & SPI_SR_RXNE)) {
  }
  return *reinterpret_cast<volatile uint8_t*>(&SPI4->DR);
}

void read(uint8_t reg, uint8_t* buf, int n) {
  gpio::write(board::kImuCs, false);
  xfer(reg | 0x80);
  for (int i = 0; i < n; ++i) buf[i] = xfer(0);
  while (SPI4->SR & SPI_SR_BSY) {
  }
  gpio::write(board::kImuCs, true);
}

void write(uint8_t reg, uint8_t v) {
  gpio::write(board::kImuCs, false);
  xfer(reg & 0x7F);
  xfer(v);
  while (SPI4->SR & SPI_SR_BSY) {
  }
  gpio::write(board::kImuCs, true);
}

void spi_init() {
  RCC->APB2ENR |= RCC_APB2ENR_SPI4EN;
  (void)RCC->APB2ENR;
  gpio::output(board::kImuCs, true);
  gpio::alternate(board::kImuSck, 5);
  gpio::alternate(board::kImuMiso, 5);
  gpio::alternate(board::kImuMosi, 5);
  // Modus 3, Master, 170 MHz / 32 = 5,3 MHz (höchstens 10 MHz), CS per GPIO
  SPI4->CR1 = SPI_CR1_MSTR | (4u << SPI_CR1_BR_Pos) | SPI_CR1_CPOL | SPI_CR1_CPHA | SPI_CR1_SSM | SPI_CR1_SSI;
  SPI4->CR2 = (7u << SPI_CR2_DS_Pos) | SPI_CR2_FRXTH;  // 8 Bit
  SPI4->CR1 |= SPI_CR1_SPE;
}

bool chip_init() {
  uint8_t id = 0;
  read(kWhoAmI, &id, 1);
  if (id != kIdDs3trc && id != kIdDso && id != kIdDsv) return false;
  write(kCtrl3C, 0x01);  // SW_RESET
  for (int i = 0; i < 1000; ++i) {
    uint8_t c3 = 0;
    read(kCtrl3C, &c3, 1);
    if (!(c3 & 0x01)) break;
  }
  write(kCtrl3C, 0x44);  // BDU, IF_INC
  if (id == kIdDsv) {
    write(kDsvCtrl6, 0x04);  // FS_G ±2000 °/s
    write(kDsvCtrl8, 0x00);  // FS_XL ±2 g
    write(kCtrl1Xl, 0x09);   // High-Performance, 960 Hz
    write(kCtrl2G, 0x09);    // High-Performance, 960 Hz
  } else {
    write(kCtrl1Xl, 0x70);  // 833 Hz, ±2 g
    write(kCtrl2G, 0x7C);   // 833 Hz, ±2000 °/s
  }
  return true;
}

hal::Imu g_last{};

}  // namespace

hal::Imu hal::read_imu() {
  if (g_state == State::kInit) {
    if (g_tries == 0) spi_init();
    if (chip_init()) {
      g_state = State::kReady;
    } else if (++g_tries >= 100) {
      g_state = State::kMissing;  // nicht gefunden: ImuService sendet nichts, kein Kippschutz
    }
    return {false, {}, {}};
  }
  if (g_state != State::kReady) return {false, {}, {}};
  uint8_t st = 0;
  read(kStatus, &st, 1);
  if ((st & 0x03) != 0x03) return g_last;  // noch keine neuen Daten
  uint8_t b[12];
  read(kOutGyro, b, 12);
  auto v = [&b](int i) { return static_cast<int16_t>(b[2 * i] | (b[2 * i + 1] << 8)); };
  hal::Imu r{true, {}, {}};
  for (int i = 0; i < 3; ++i) {
    r.gyro[i] = v(i) * kGyroScale;
    r.acc[i] = v(3 + i) * kAccScale;
  }
  g_last = r;
  return r;
}
