#pragma once

#include <cstdint>

namespace systime {

void init();
uint32_t millis();
void delay_ms(uint32_t ms);

}  // namespace systime
