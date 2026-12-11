// Hardware der drei Motorkanäle (DRV8316CT im 3x-PWM-Modus).
//
// INHA/B/C kommen von je einem Advanced-Timer (TIM8 Mähmotor, TIM20 Rad
// links, TIM1 Rad rechts), mittenzentriert mit 20 kHz. Die drei Timer
// starten gemeinsam und laufen damit im Gleichtakt (gleicher Takt, gleiches
// ARR; Versatz wenige Takte). TIM1 löst über TRGO (OC4REF, CCR4 = ARR - 1)
// in der PWM-Mitte die Strommessung aller Motoren aus (analog_hw.cpp); dort
// leiten die Low-Side-FETs (PWM-Modus 1: INHx hoch, solange CNT < CCR). Der
// Regeltakt liest den jeweils letzten Messwert. Die INLx aller
// Treiber hängen gemeinsam an DRV_EN; EN tief schaltet alle Phasen
// hochohmig. Die Hall-Sensoren werden im Regeltakt als GPIO gelesen.
// Der Regeltakt läuft in TIM6 mit 10 kHz über der FreeRTOS-Grenze
// (Priorität 2) und ruft nur motors::tick_all auf, keine RTOS-Funktionen.
#include "motor_hw.hpp"

#include "analog_hw.hpp"
#include "board.hpp"
#include "gpio.hpp"
#include "motors.hpp"
#include "stm32g4xx.h"

namespace {

constexpr uint32_t kTimerHz = 170000000;
constexpr uint32_t kPwmHz = 20000;
constexpr uint32_t kArr = kTimerHz / (2 * kPwmHz);  // mittenzentriert: Periode 2*ARR
constexpr uint32_t kTickHz = 10000;
constexpr uint32_t kTickUs = 1000000 / kTickHz;

struct Channel {
  TIM_TypeDef* tim;
  uint8_t ch[3];  // Timer-Kanal (1..3) je Phase A/B/C
  uint8_t af[3];  // Alternativfunktion je Phase
};

// Kanäle und AF laut Datenblatt STM32G474 (Tabelle Alternate functions),
// geprüft mit STM32_open_pin_data; Reihenfolge wie motors::Id
const Channel kCh[motors::kCount] = {
    {TIM8, {2, 1, 3}, {4, 5, 10}},   // PC7 TIM8_CH2, PB6 TIM8_CH1, PB9 TIM8_CH3
    {TIM20, {3, 2, 1}, {6, 6, 3}},   // PC8 TIM20_CH3, PC2 TIM20_CH2, PB2 TIM20_CH1
    {TIM1, {1, 2, 3}, {6, 6, 6}},    // PA8 TIM1_CH1, PA9 TIM1_CH2, PA10 TIM1_CH3
};
static_assert(motors::kMower == 0 && motors::kLeft == 1 && motors::kRight == 2);
constexpr const board::Motor* kBoard[motors::kCount] = {&board::kMower, &board::kWheelLeft, &board::kWheelRight};

volatile uint32_t* ccr(TIM_TypeDef* t, uint8_t ch) {
  switch (ch) {
    case 1:
      return &t->CCR1;
    case 2:
      return &t->CCR2;
    default:
      return &t->CCR3;
  }
}

void pwm_init(const Channel& c) {
  TIM_TypeDef* t = c.tim;
  t->CR1 = 0;
  t->PSC = 0;
  t->ARR = kArr;
  // PWM-Modus 1 mit Vorladen auf CH1..CH3, aktiv hoch
  constexpr uint32_t pwm1 = TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2;
  t->CCMR1 = pwm1 | TIM_CCMR1_OC1PE | (pwm1 << 8) | TIM_CCMR1_OC2PE;
  t->CCMR2 = pwm1 | TIM_CCMR2_OC3PE;
  t->CCR1 = kArr / 2;
  t->CCR2 = kArr / 2;
  t->CCR3 = kArr / 2;
  t->CCER = TIM_CCER_CC1E | TIM_CCER_CC2E | TIM_CCER_CC3E;
  if (t == TIM1) {
    // Kanal 4 ohne Pin (PA11 ist USB): PWM-Modus 2, OC4REF steigt bei
    // CNT = ARR - 1 im Aufwärtszählen -> TRGO für den ADC
    constexpr uint32_t pwm2 = TIM_CCMR2_OC4M_0 | TIM_CCMR2_OC4M_1 | TIM_CCMR2_OC4M_2;
    t->CCMR2 |= pwm2 | TIM_CCMR2_OC4PE;
    t->CCR4 = kArr - 1;
    t->CR2 = (t->CR2 & ~TIM_CR2_MMS) | TIM_CR2_MMS_0 | TIM_CR2_MMS_1 | TIM_CR2_MMS_2;  // TRGO = OC4REF
  }
  t->BDTR = TIM_BDTR_MOE;
  t->EGR = TIM_EGR_UG;
  t->CNT = 0;
  t->CR1 = TIM_CR1_CMS_0 | TIM_CR1_ARPE;  // noch nicht gestartet
}

uint8_t read_hall(const board::Motor& m) {
  return static_cast<uint8_t>(gpio::read(m.hall[0]) | (gpio::read(m.hall[1]) << 1) | (gpio::read(m.hall[2]) << 2));
}

uint32_t g_now_us = 0;
volatile uint32_t g_ticks = 0;

}  // namespace

void motor_hw::init() {
  RCC->APB2ENR |= RCC_APB2ENR_TIM1EN | RCC_APB2ENR_TIM8EN | RCC_APB2ENR_TIM20EN;
  RCC->APB1ENR1 |= RCC_APB1ENR1_TIM6EN;
  (void)RCC->APB2ENR;

  for (int i = 0; i < motors::kCount; ++i) {
    const board::Motor& m = *kBoard[i];
    for (board::Pin p : m.hall) gpio::input(p, gpio::Pull::kNone);  // 4,7k Pull-ups auf der Platine
    pwm_init(kCh[i]);
    for (int ph = 0; ph < 3; ++ph) gpio::alternate(m.pwm[ph], kCh[i].af[ph]);
  }
  // Gemeinsamer Start: alle Zähler stehen auf 0, dann direkt nacheinander an
  __disable_irq();
  for (const Channel& c : kCh) c.tim->CR1 |= TIM_CR1_CEN;
  __enable_irq();

  // Treiber wecken: der Abwärtswandler im DRV8316 versorgt die Hall-Sensoren.
  // Endstufen bleiben aus (EN tief, DRVOFF hoch) bis zur Freigabe.
  gpio::write(board::kDrvNSleep, true);

  TIM6->PSC = 0;
  TIM6->ARR = kTimerHz / kTickHz - 1;
  TIM6->DIER = TIM_DIER_UIE;
  TIM6->EGR = TIM_EGR_UG;
  TIM6->SR = 0;
  NVIC_SetPriority(TIM6_DAC_IRQn, 2);  // über configMAX_SYSCALL_INTERRUPT_PRIORITY: keine RTOS-Aufrufe
  NVIC_EnableIRQ(TIM6_DAC_IRQn);
  TIM6->CR1 = TIM_CR1_CEN;
}

uint32_t motor_hw::tick_count() { return g_ticks; }

extern "C" void TIM6_DAC_IRQHandler() {
  TIM6->SR = ~TIM_SR_UIF;
  g_now_us += kTickUs;
  g_ticks = g_ticks + 1;
  uint8_t hall[motors::kCount];
  bool fault[motors::kCount];
  float duty[motors::kCount][3];
  float csa[motors::kCount][3];
  for (int i = 0; i < motors::kCount; ++i) {
    hall[i] = read_hall(*kBoard[i]);
    fault[i] = !gpio::read(kBoard[i]->nfault);  // nFAULT aktiv tief
  }
  // Letzte Messung aus der PWM-Mitte (höchstens 50 µs alt). Der Regeltakt
  // läuft nicht synchron zur PWM; selten mischt ein Wandler zwei Perioden.
  analog_hw::read_phases(csa);
  motors::tick_all(g_now_us, hall, fault, csa, duty);
  for (int i = 0; i < motors::kCount; ++i) {
    for (int ph = 0; ph < 3; ++ph) {
      float d = duty[i][ph];
      d = d < 0.0f ? 0.0f : (d > 1.0f ? 1.0f : d);
      *ccr(kCh[i].tim, kCh[i].ch[ph]) = static_cast<uint32_t>(d * kArr + 0.5f);
    }
  }
}
