#pragma once

namespace clock_init {
// Systemtakt 170 MHz; den SysTick richtet danach FreeRTOS ein.
void init();
}  // namespace clock_init
