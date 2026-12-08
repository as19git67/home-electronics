// Serielle Schicht für lwIP-SLIP (sio_*) auf USART1: PE0 TX, PE1 RX (AF7)
// zum Pi (GPIO4/5, UART3). Empfang und Senden über Interrupt und
// FreeRTOS-Stream-Puffer; der SLIP-Empfangsthread blockiert in sio_read().
#include "net_config.hpp"

extern "C" {
#include "lwip/sio.h"
}

#include "FreeRTOS.h"
#include "board.hpp"
#include "gpio.hpp"
#include "stm32g4xx.h"
#include "stream_buffer.h"
#include "task.h"

namespace {

constexpr size_t kRxSize = 2048;
constexpr size_t kTxSize = 2048;
uint8_t rx_storage[kRxSize + 1];
uint8_t tx_storage[kTxSize + 1];
StaticStreamBuffer_t rx_ctrl;
StaticStreamBuffer_t tx_ctrl;
StreamBufferHandle_t rx_buf = nullptr;
StreamBufferHandle_t tx_buf = nullptr;

void pin_af7(board::Pin p) {
  gpio::clock_on(p);
  GPIO_TypeDef* g = gpio::port(p);
  const uint32_t shift = (p.n % 8) * 4;
  volatile uint32_t& afr = g->AFR[p.n / 8];
  afr = (afr & ~(0xFu << shift)) | (7u << shift);
  g->OSPEEDR |= 2u << (2 * p.n);
  gpio::set_mode(p, 2);
}

}  // namespace

extern "C" void USART1_IRQHandler() {
  BaseType_t woken = pdFALSE;
  const uint32_t isr = USART1->ISR;
  if (isr & (USART_ISR_ORE | USART_ISR_FE | USART_ISR_NE)) {
    USART1->ICR = USART_ICR_ORECF | USART_ICR_FECF | USART_ICR_NECF;
  }
  if (isr & USART_ISR_RXNE_RXFNE) {
    const uint8_t c = static_cast<uint8_t>(USART1->RDR);
    xStreamBufferSendFromISR(rx_buf, &c, 1, &woken);  // voll: Byte verwerfen, SLIP verwirft das Paket
  }
  if ((USART1->CR1 & USART_CR1_TXEIE_TXFNFIE) && (isr & USART_ISR_TXE_TXFNF)) {
    uint8_t c;
    if (xStreamBufferReceiveFromISR(tx_buf, &c, 1, &woken) == 1) {
      USART1->TDR = c;
    } else {
      USART1->CR1 &= ~USART_CR1_TXEIE_TXFNFIE;
    }
  }
  portYIELD_FROM_ISR(woken);
}

extern "C" sio_fd_t sio_open(u8_t devnum) {
  (void)devnum;
  rx_buf = xStreamBufferCreateStatic(kRxSize, 1, rx_storage, &rx_ctrl);
  tx_buf = xStreamBufferCreateStatic(kTxSize, 1, tx_storage, &tx_ctrl);

  RCC->APB2ENR |= RCC_APB2ENR_USART1EN;
  (void)RCC->APB2ENR;
  pin_af7(board::kPiUartTx);
  pin_af7(board::kPiUartRx);
  gpio::set_pull(board::kPiUartRx, gpio::Pull::kUp);  // Pi aus: Leitung nicht schweben lassen

  USART1->CR1 = 0;
  USART1->BRR = (SystemCoreClock + net::kBaudrate / 2) / net::kBaudrate;  // PCLK2 = SYSCLK
  USART1->CR3 = USART_CR3_OVRDIS;
  USART1->CR1 = USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE_RXFNEIE | USART_CR1_UE;
  NVIC_SetPriority(USART1_IRQn, 6);  // unter configMAX_SYSCALL_INTERRUPT_PRIORITY (5)
  NVIC_EnableIRQ(USART1_IRQn);
  return reinterpret_cast<sio_fd_t>(USART1);
}

extern "C" void sio_send(u8_t c, sio_fd_t fd) {
  (void)fd;
  xStreamBufferSend(tx_buf, &c, 1, portMAX_DELAY);
  taskENTER_CRITICAL();
  USART1->CR1 |= USART_CR1_TXEIE_TXFNFIE;
  taskEXIT_CRITICAL();
}

extern "C" u32_t sio_read(sio_fd_t fd, u8_t* data, u32_t len) {
  (void)fd;
  return xStreamBufferReceive(rx_buf, data, len, portMAX_DELAY);
}

extern "C" u32_t sio_tryread(sio_fd_t fd, u8_t* data, u32_t len) {
  (void)fd;
  return xStreamBufferReceive(rx_buf, data, len, 0);
}
