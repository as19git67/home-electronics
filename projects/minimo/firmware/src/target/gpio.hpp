// Kleine GPIO-Hilfen über board::Pin (nur Ziel, nicht im PC-Test).
#pragma once

#include "board.hpp"
#include "stm32g4xx.h"

namespace gpio {

inline GPIO_TypeDef* port(board::Pin p) {
  return reinterpret_cast<GPIO_TypeDef*>(GPIOA_BASE + (p.port - 'A') * (GPIOB_BASE - GPIOA_BASE));
}

inline void clock_on(board::Pin p) { RCC->AHB2ENR |= 1u << (p.port - 'A'); }

enum class Pull : uint8_t { kNone = 0, kUp = 1, kDown = 2 };

inline void set_mode(board::Pin p, uint32_t mode) {
  GPIO_TypeDef* g = port(p);
  g->MODER = (g->MODER & ~(3u << (2 * p.n))) | (mode << (2 * p.n));
}

inline void set_pull(board::Pin p, Pull pull) {
  GPIO_TypeDef* g = port(p);
  g->PUPDR = (g->PUPDR & ~(3u << (2 * p.n))) | (static_cast<uint32_t>(pull) << (2 * p.n));
}

inline void write(board::Pin p, bool high) {
  port(p)->BSRR = high ? (1u << p.n) : (1u << (p.n + 16));
}

inline bool read(board::Pin p) { return (port(p)->IDR >> p.n) & 1u; }

// Ausgang Push-Pull; Pegel vor dem Umschalten setzen, damit kein Glitch entsteht.
inline void output(board::Pin p, bool initial) {
  clock_on(p);
  write(p, initial);
  port(p)->OTYPER &= ~(1u << p.n);
  set_mode(p, 1);
}

// Ausgang Open-Drain (true = loslassen/hochohmig, false = Low ziehen).
inline void open_drain(board::Pin p, bool released) {
  clock_on(p);
  write(p, released);
  port(p)->OTYPER |= 1u << p.n;
  set_mode(p, 1);
}

inline void input(board::Pin p, Pull pull) {
  clock_on(p);
  set_pull(p, pull);
  set_mode(p, 0);
}

// Alternativfunktion (schnelle Flanken), z. B. Timer- oder SPI-Pins
inline void alternate(board::Pin p, uint8_t af) {
  clock_on(p);
  GPIO_TypeDef* g = port(p);
  const uint32_t idx = p.n >> 3, sh = (p.n & 7u) * 4;
  g->AFR[idx] = (g->AFR[idx] & ~(0xFu << sh)) | (uint32_t{af} << sh);
  g->OSPEEDR |= 2u << (2 * p.n);
  set_mode(p, 2);
}

// Analogeingang (ADC)
inline void analog(board::Pin p) {
  clock_on(p);
  set_pull(p, Pull::kNone);
  set_mode(p, 3);
}

}  // namespace gpio
