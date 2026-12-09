// ADC der Hauptplatine: ADC1, ADC2 und ADC3 per Software gestartet und
// abgefragt (aus der Sensor-Aufgabe, 100 Hz). Je Aufruf werden kScans
// Durchläufe gemittelt.
//
// Kanalzuordnung laut Datenblatt (STM32_open_pin_data):
//   ADC1: PB14 IN5 Akku, PB11 IN14 Kennung, PB12 IN11 M2-IA, PA3 IN4 M2-IC,
//         PB1 IN12 M3-IA, PC0 IN6 M3-IB, PC1 IN7 M3-IC, PC3 IN9 M1-IC
//   ADC2: PC4 IN5 Akkustrom, PB15 IN15 NTC, PA7 IN4 M1-IA, PA6 IN3 M2-IB
//   ADC3: PD13 IN10 Ladekontakte, PB13 IN5 M1-IB
//
// Motorströme: Der DRV8316 misst am Low-Side-FET. Ohne Synchronisierung
// auf die PWM trifft die Messung nur einen Teil der Zeit das leitende FET;
// die Werte sind daher nur grob (OFFEN: Abtastung in der PWM-Mitte bei der
// Inbetriebnahme).
#include <cstdint>
#include <iterator>

#include "board.hpp"
#include "gpio.hpp"
#include "hal.hpp"
#include "stm32g4xx.h"

namespace {

struct Conv {
  board::Pin pin;
  uint8_t channel;
  float* (*slot)(hal::Analog&);
};

// Ziele im Ergebnis
#define SLOT(expr) [](hal::Analog& a) -> float* { return &(expr); }

const Conv kAdc1[] = {
    {board::kBatVoltage, 5, SLOT(a.vbat)},
    {board::kBatId, 14, SLOT(a.bat_id)},
    {board::kWheelLeft.current[0], 11, SLOT(a.phase[1][0])},
    {board::kWheelLeft.current[2], 4, SLOT(a.phase[1][2])},
    {board::kWheelRight.current[0], 12, SLOT(a.phase[2][0])},
    {board::kWheelRight.current[1], 6, SLOT(a.phase[2][1])},
    {board::kWheelRight.current[2], 7, SLOT(a.phase[2][2])},
    {board::kMower.current[2], 9, SLOT(a.phase[0][2])},
};
const Conv kAdc2[] = {
    {board::kChgCurrent, 5, SLOT(a.ibat)},
    {board::kBatNtc, 15, SLOT(a.ntc)},
    {board::kMower.current[0], 4, SLOT(a.phase[0][0])},
    {board::kWheelLeft.current[1], 3, SLOT(a.phase[1][1])},
};
const Conv kAdc3[] = {
    {board::kDockVoltage, 10, SLOT(a.vdock)},
    {board::kMower.current[1], 5, SLOT(a.phase[0][1])},
};
#undef SLOT

constexpr int kScans = 8;
constexpr uint32_t kSampleTime = 4;  // 47,5 Takte (Teiler bis 110 kΩ mit 100 nF)

template <size_t N>
void configure(ADC_TypeDef* adc, const Conv (&c)[N]) {
  static_assert(N <= 16);
  for (const Conv& x : c) gpio::analog(x.pin);
  adc->CR &= ~ADC_CR_DEEPPWD;
  adc->CR |= ADC_CR_ADVREGEN;
  for (int i = 0; i < 4000; ++i) {  // >= 20 µs Anlaufzeit des Reglers
    __NOP();
  }
  adc->CR &= ~ADC_CR_ADCALDIF;
  adc->CR |= ADC_CR_ADCAL;
  while (adc->CR & ADC_CR_ADCAL) {
  }
  adc->ISR = ADC_ISR_ADRDY;
  adc->CR |= ADC_CR_ADEN;
  while (!(adc->ISR & ADC_ISR_ADRDY)) {
  }
  adc->CFGR = ADC_CFGR_OVRMOD;  // 12 Bit, rechtsbündig, Einzelstart per Software
  uint32_t sqr[4] = {(N - 1) << ADC_SQR1_L_Pos, 0, 0, 0};
  for (size_t i = 0; i < N; ++i) {
    const uint32_t pos = i + 1;  // SQ1 ... SQ16
    sqr[pos / 5] |= uint32_t{c[i].channel} << (6 * (pos % 5));
    const uint32_t ch = c[i].channel;
    if (ch < 10) {
      adc->SMPR1 |= kSampleTime << (3 * ch);
    } else {
      adc->SMPR2 |= kSampleTime << (3 * (ch - 10));
    }
  }
  adc->SQR1 = sqr[0];
  adc->SQR2 = sqr[1];
  adc->SQR3 = sqr[2];
  adc->SQR4 = sqr[3];
}

bool g_ready = false;

void init() {
  RCC->AHB2ENR |= RCC_AHB2ENR_ADC12EN | RCC_AHB2ENR_ADC345EN;
  (void)RCC->AHB2ENR;
  // Synchroner Takt HCLK/4 = 42,5 MHz (höchstens 60 MHz)
  ADC12_COMMON->CCR = (ADC12_COMMON->CCR & ~ADC_CCR_CKMODE) | (3u << ADC_CCR_CKMODE_Pos);
  ADC345_COMMON->CCR = (ADC345_COMMON->CCR & ~ADC_CCR_CKMODE) | (3u << ADC_CCR_CKMODE_Pos);
  configure(ADC1, kAdc1);
  configure(ADC2, kAdc2);
  configure(ADC3, kAdc3);
  g_ready = true;
}

template <size_t N>
struct Run {
  ADC_TypeDef* adc;
  const Conv (&c)[N];
  size_t next = 0;
  uint32_t sum[N] = {};
};

}  // namespace

hal::Analog hal::read_analog() {
  if (!g_ready) init();
  Run<std::size(kAdc1)> r1{ADC1, kAdc1};
  Run<std::size(kAdc2)> r2{ADC2, kAdc2};
  Run<std::size(kAdc3)> r3{ADC3, kAdc3};
  for (int s = 0; s < kScans; ++s) {
    r1.next = r2.next = r3.next = 0;
    ADC1->CR |= ADC_CR_ADSTART;
    ADC2->CR |= ADC_CR_ADSTART;
    ADC3->CR |= ADC_CR_ADSTART;
    // Alle drei Wandler parallel abholen
    auto poll = [](auto& r) {
      if (r.next < std::size(r.c) && (r.adc->ISR & ADC_ISR_EOC)) r.sum[r.next++] += r.adc->DR;
      return r.next >= std::size(r.c);
    };
    for (uint32_t guard = 0; guard < 100000; ++guard) {
      const bool d1 = poll(r1), d2 = poll(r2), d3 = poll(r3);
      if (d1 && d2 && d3) break;
    }
  }
  Analog a{};
  a.valid = r1.next == std::size(kAdc1) && r2.next == std::size(kAdc2) && r3.next == std::size(kAdc3);
  auto store = [&a](const auto& r) {
    for (size_t i = 0; i < std::size(r.c); ++i) *r.c[i].slot(a) = r.sum[i] * (3.3f / 4095.0f / kScans);
  };
  store(r1);
  store(r2);
  store(r3);
  return a;
}
