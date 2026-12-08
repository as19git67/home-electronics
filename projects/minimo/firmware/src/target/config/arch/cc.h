/* Compiler-/Plattformanpassung für lwIP (arm-none-eabi-gcc, newlib) */
#ifndef LWIP_ARCH_CC_H
#define LWIP_ARCH_CC_H

#include <stdlib.h>
#include <sys/time.h>  /* struct timeval für LWIP_TIMEVAL_PRIVATE 0 */

#define LWIP_PLATFORM_DIAG(x) do { } while (0)
#define LWIP_PLATFORM_ASSERT(x) do { __asm volatile("cpsid i"); for (;;) { } } while (0)
#define LWIP_RAND() ((u32_t)rand())

#endif
