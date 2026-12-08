// Systemtakt 170 MHz aus HSI16 über die PLL (kein Quarz auf der Platine).
// Ablauf nach RM0440 Abschnitt 6.1.5 (Range 1 Boost) und 7.2.7 (AHB-Vorteiler
// /2 beim Umschalten auf über 80 MHz).
#include "clock.hpp"

#include "stm32g4xx.h"

void clock_init::init() {
  RCC->APB1ENR1 |= RCC_APB1ENR1_PWREN;
  RCC->APB2ENR |= RCC_APB2ENR_SYSCFGEN;
  (void)RCC->APB1ENR1;

  // Range 1 Boost für mehr als 150 MHz
  PWR->CR5 &= ~PWR_CR5_R1MODE;
  FLASH->ACR = (FLASH->ACR & ~FLASH_ACR_LATENCY) | FLASH_ACR_LATENCY_4WS | FLASH_ACR_PRFTEN |
               FLASH_ACR_ICEN | FLASH_ACR_DCEN;
  while ((FLASH->ACR & FLASH_ACR_LATENCY) != FLASH_ACR_LATENCY_4WS) {
  }

  // PLL: HSI16 / M4 = 4 MHz, * N85 = 340 MHz, / R2 = 170 MHz
  RCC->CR |= RCC_CR_HSION;
  while (!(RCC->CR & RCC_CR_HSIRDY)) {
  }
  // Nach einem Kern-Reset (VECTRESET beim Flashen vom Pi, siehe
  // tools/flash/) läuft der Takt noch über die PLL: erst auf HSI16 zurück,
  // sonst lässt sich die PLL nicht abschalten.
  if ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_HSI) {
    RCC->CFGR = (RCC->CFGR & ~(RCC_CFGR_SW | RCC_CFGR_HPRE)) | RCC_CFGR_SW_HSI;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_HSI) {
    }
  }
  RCC->CR &= ~RCC_CR_PLLON;
  while (RCC->CR & RCC_CR_PLLRDY) {
  }
  RCC->PLLCFGR = RCC_PLLCFGR_PLLSRC_HSI | (3u << RCC_PLLCFGR_PLLM_Pos) |
                 (85u << RCC_PLLCFGR_PLLN_Pos) | (0u << RCC_PLLCFGR_PLLR_Pos) | RCC_PLLCFGR_PLLREN;
  RCC->CR |= RCC_CR_PLLON;
  while (!(RCC->CR & RCC_CR_PLLRDY)) {
  }

  // Erst mit AHB /2 umschalten, nach mindestens 1 µs auf /1
  RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_HPRE) | RCC_CFGR_HPRE_DIV2;
  RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW) | RCC_CFGR_SW_PLL;
  while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_PLL) {
  }
  for (int i = 0; i < 200; ++i) __NOP();
  RCC->CFGR &= ~RCC_CFGR_HPRE;

  SystemCoreClockUpdate();
}
