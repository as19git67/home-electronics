// Hardware der drei Motorkanäle (DRV8316CT im 3x-PWM-Modus).
//
// INHA/B/C kommen von je einem Advanced-Timer (TIM8 Mähmotor, TIM20 Rad
// links, TIM1 Rad rechts), mittenzentriert mit 20 kHz. Die INLx aller
// Treiber hängen gemeinsam an DRV_EN; EN tief schaltet alle Phasen
// hochohmig. Die Hall-Sensoren werden im Regeltakt als GPIO gelesen.
// Der Regeltakt läuft in TIM6 mit 10 kHz über der FreeRTOS-Grenze
// (Priorität 2) und ruft nur motors::tick_all auf, keine RTOS-Funktionen.
#include "motor_hw.hpp"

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

void set_af(board::Pin p, uint8_t af) {
  GPIO_TypeDef* g = gpio::port(p);
  const uint32_t idx = p.n >> 3, sh = (p.n & 7u) * 4;
  g->AFR[idx] = (g->AFR[idx] & ~(0xFu << sh)) | (uint32_t{af} << sh);
  g->OSPEEDR |= 2u << (2 * p.n);  // schnell
  gpio::set_mode(p, 2);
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
  t->BDTR = TIM_BDTR_MOE;
  t->EGR = TIM_EGR_UG;
  t->CR1 = TIM_CR1_CMS_0 | TIM_CR1_ARPE | TIM_CR1_CEN;
}

uint8_t read_hall(const board::Motor& m) {
  return static_cast<uint8_t>(gpio::read(m.hall[0]) | (gpio::read(m.hall[1]) << 1) | (gpio::read(m.hall[2]) << 2));
}

uint32_t g_now_us = 0;

}  // namespace

void motor_hw::init() {
  RCC->APB2ENR |= RCC_APB2ENR_TIM1EN | RCC_APB2ENR_TIM8EN | RCC_APB2ENR_TIM20EN;
  RCC->APB1ENR1 |= RCC_APB1ENR1_TIM6EN;
  (void)RCC->APB2ENR;

  for (int i = 0; i < motors::kCount; ++i) {
    const board::Motor& m = *kBoard[i];
    for (board::Pin p : m.hall) gpio::input(p, gpio::Pull::kUp);  // Hall-Ausgänge Open-Drain (ANNAHME)
    pwm_init(kCh[i]);
    for (int ph = 0; ph < 3; ++ph) set_af(m.pwm[ph], kCh[i].af[ph]);
  }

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

extern "C" void TIM6_DAC_IRQHandler() {
  TIM6->SR = ~TIM_SR_UIF;
  g_now_us += kTickUs;
  uint8_t hall[motors::kCount];
  bool fault[motors::kCount];
  float duty[motors::kCount][3];
  for (int i = 0; i < motors::kCount; ++i) {
    hall[i] = read_hall(*kBoard[i]);
    fault[i] = !gpio::read(kBoard[i]->nfault);  // nFAULT aktiv tief
  }
  motors::tick_all(g_now_us, hall, fault, duty);
  for (int i = 0; i < motors::kCount; ++i) {
    for (int ph = 0; ph < 3; ++ph) {
      float d = duty[i][ph];
      d = d < 0.0f ? 0.0f : (d > 1.0f ? 1.0f : d);
      *ccr(kCh[i].tim, kCh[i].ch[ph]) = static_cast<uint32_t>(d * kArr + 0.5f);
    }
  }
}
