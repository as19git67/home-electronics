// ADC der Hauptplatine.
//
// Reguläre Gruppe: ADC1, ADC2 und ADC3 per Software gestartet und abgefragt
// (aus der Sensor-Aufgabe, 100 Hz). Je Aufruf werden kScans Durchläufe
// gemittelt.
//   ADC1: PB14 IN5 Akku, PB11 IN14 Kennung
//   ADC2: PC4 IN5 Akkustrom, PB15 IN15 NTC
//   ADC3: PD13 IN10 Ladekontakte
//
// Injizierte Gruppe: Motorströme (Messausgänge SOA/SOB/SOC der DRV8316).
// Der DRV8316 misst am Low-Side-FET; der leitet in der Mitte der
// mittenzentrierten PWM (Zähler oben). TIM1 gibt dort über TRGO (OC4REF,
// CCR4 = ARR - 1) den Startschuss für alle drei Wandler; TIM8 und TIM20
// laufen synchron zu TIM1 (motor_hw.cpp). Jeder Wandler setzt höchstens
// vier Kanäle um (je 19 Takte bei 42,5 MHz, zusammen 1,8 µs), das passt in
// das Low-Side-Fenster bis Tastgrad 0,85 (motor_logic.hpp, CurrentSense).
//   ADC1: PB12 IN11 M2-IA, PA3 IN4 M2-IC, PC3 IN9 M1-IC
//   ADC2: PA7 IN4 M1-IA, PA6 IN3 M2-IB, PC0 IN6 M3-IB, PC1 IN7 M3-IC
//   ADC3: PB13 IN5 M1-IB, PB1 IN1 M3-IA
// Kanalnummern laut Datenblatt (STM32_open_pin_data): PC0/PC1/PC3 liegen an
// ADC1 und ADC2, PB1 an ADC1 (IN12) und ADC3 (IN1).
#include "analog_hw.hpp"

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
};
const Conv kAdc2[] = {
    {board::kChgCurrent, 5, SLOT(a.ibat)},
    {board::kBatNtc, 15, SLOT(a.ntc)},
};
const Conv kAdc3[] = {
    {board::kDockVoltage, 10, SLOT(a.vdock)},
};
#undef SLOT

constexpr int kScans = 8;
constexpr uint32_t kSampleTime = 4;  // 47,5 Takte (Teiler bis 110 kΩ mit 100 nF)

// Injizierte Kanäle: Motor (motors::Id) und Phase (0 = A)
struct Inj {
  board::Pin pin;
  uint8_t channel;
  uint8_t motor;
  uint8_t phase;
};
const Inj kInj1[] = {
    {board::kWheelLeft.current[0], 11, 1, 0},
    {board::kWheelLeft.current[2], 4, 1, 2},
    {board::kMower.current[2], 9, 0, 2},
};
const Inj kInj2[] = {
    {board::kMower.current[0], 4, 0, 0},
    {board::kWheelLeft.current[1], 3, 1, 1},
    {board::kWheelRight.current[1], 6, 2, 1},
    {board::kWheelRight.current[2], 7, 2, 2},
};
const Inj kInj3[] = {
    {board::kMower.current[1], 5, 0, 1},
    {board::kWheelRight.current[0], 1, 2, 0},
};
static_assert(std::size(kInj1) + std::size(kInj2) + std::size(kInj3) == 9);
// 6,5 Takte: Messverstärker mit 330 Ω / 22 pF niederohmig genug
constexpr uint32_t kInjSampleTime = 1;
// JEXTSEL 0 = TIM1_TRGO für ADC1..5 (RM0440, LL_ADC_INJ_TRIG_EXT_TIM1_TRGO)
constexpr uint32_t kInjTrigger = 0;

void set_sample_time(ADC_TypeDef* adc, uint32_t ch, uint32_t code) {
  if (ch < 10) {
    adc->SMPR1 = (adc->SMPR1 & ~(7u << (3 * ch))) | (code << (3 * ch));
  } else {
    adc->SMPR2 = (adc->SMPR2 & ~(7u << (3 * (ch - 10)))) | (code << (3 * (ch - 10)));
  }
}

template <size_t N>
void configure_injected(ADC_TypeDef* adc, const Inj (&c)[N]) {
  static_assert(N >= 1 && N <= 4);
  constexpr uint32_t kPos[4] = {ADC_JSQR_JSQ1_Pos, ADC_JSQR_JSQ2_Pos, ADC_JSQR_JSQ3_Pos, ADC_JSQR_JSQ4_Pos};
  uint32_t jsqr = ((N - 1) << ADC_JSQR_JL_Pos) | (kInjTrigger << ADC_JSQR_JEXTSEL_Pos) |
                  (1u << ADC_JSQR_JEXTEN_Pos);  // steigende Flanke
  for (size_t i = 0; i < N; ++i) {
    gpio::analog(c[i].pin);
    set_sample_time(adc, c[i].channel, kInjSampleTime);
    jsqr |= uint32_t{c[i].channel} << kPos[i];
  }
  adc->JSQR = jsqr;
  adc->CR |= ADC_CR_JADSTART;  // wartet ab jetzt auf den Timer
}

template <size_t N>
void read_injected(ADC_TypeDef* adc, const Inj (&c)[N], float v[3][3]) {
  const volatile uint32_t* jdr[4] = {&adc->JDR1, &adc->JDR2, &adc->JDR3, &adc->JDR4};
  for (size_t i = 0; i < N; ++i) v[c[i].motor][c[i].phase] = *jdr[i] * (3.3f / 4095.0f);
}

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
  // 12 Bit, rechtsbündig, regulär Einzelstart per Software; JSQR ohne
  // Warteschlange (nur bei JADSTART = 0 beschreibbar, bleibt dann stehen)
  adc->CFGR = ADC_CFGR_OVRMOD | ADC_CFGR_JQDIS;
  uint32_t sqr[4] = {(N - 1) << ADC_SQR1_L_Pos, 0, 0, 0};
  for (size_t i = 0; i < N; ++i) {
    const uint32_t pos = i + 1;  // SQ1 ... SQ16
    sqr[pos / 5] |= uint32_t{c[i].channel} << (6 * (pos % 5));
    set_sample_time(adc, c[i].channel, kSampleTime);
  }
  adc->SQR1 = sqr[0];
  adc->SQR2 = sqr[1];
  adc->SQR3 = sqr[2];
  adc->SQR4 = sqr[3];
}

bool g_ready = false;

}  // namespace

void analog_hw::init() {
  if (g_ready) return;
  RCC->AHB2ENR |= RCC_AHB2ENR_ADC12EN | RCC_AHB2ENR_ADC345EN;
  (void)RCC->AHB2ENR;
  // Synchroner Takt HCLK/4 = 42,5 MHz (höchstens 60 MHz)
  ADC12_COMMON->CCR = (ADC12_COMMON->CCR & ~ADC_CCR_CKMODE) | (3u << ADC_CCR_CKMODE_Pos);
  ADC345_COMMON->CCR = (ADC345_COMMON->CCR & ~ADC_CCR_CKMODE) | (3u << ADC_CCR_CKMODE_Pos);
  configure(ADC1, kAdc1);
  configure(ADC2, kAdc2);
  configure(ADC3, kAdc3);
  configure_injected(ADC1, kInj1);
  configure_injected(ADC2, kInj2);
  configure_injected(ADC3, kInj3);
  g_ready = true;
}

void analog_hw::read_phases(float v[3][3]) {
  read_injected(ADC1, kInj1, v);
  read_injected(ADC2, kInj2, v);
  read_injected(ADC3, kInj3, v);
}

namespace {

template <size_t N>
struct Run {
  ADC_TypeDef* adc;
  const Conv (&c)[N];
  size_t next = 0;
  uint32_t sum[N] = {};
};

}  // namespace

hal::Analog hal::read_analog() {
  analog_hw::init();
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
