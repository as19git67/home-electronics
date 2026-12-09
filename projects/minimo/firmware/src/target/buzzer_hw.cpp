// Magnetsummer über 2N7002 an PD12 (TIM4_CH1, AF2), Rechteck aus TIM4.
// TIM4 zählt mit 1 MHz (170 MHz / 170), ARR legt die Frequenz fest.
#include "board.hpp"
#include "gpio.hpp"
#include "hal.hpp"
#include "stm32g4xx.h"

namespace {
bool g_init = false;

void init() {
  RCC->APB1ENR1 |= RCC_APB1ENR1_TIM4EN;
  (void)RCC->APB1ENR1;
  TIM4->CR1 = 0;
  TIM4->PSC = 169;
  TIM4->ARR = 999;
  TIM4->CCR1 = 0;
  TIM4->CCMR1 = TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2 | TIM_CCMR1_OC1PE;  // PWM 1
  TIM4->CCER = TIM_CCER_CC1E;
  TIM4->EGR = TIM_EGR_UG;
  TIM4->CR1 = TIM_CR1_ARPE | TIM_CR1_CEN;
  gpio::alternate(board::kBuzzer, 2);
  g_init = true;
}
}  // namespace

void hal::set_buzzer(uint16_t freq_hz, float duty) {
  if (!g_init) init();
  if (freq_hz < 20 || duty <= 0.0f) {
    TIM4->CCR1 = 0;  // Ausgang dauerhaft tief: Summer stromlos
    return;
  }
  if (duty > 0.5f) duty = 0.5f;
  const uint32_t period = 1000000u / freq_hz;
  TIM4->ARR = period - 1;
  TIM4->CCR1 = static_cast<uint32_t>(period * duty);
}
