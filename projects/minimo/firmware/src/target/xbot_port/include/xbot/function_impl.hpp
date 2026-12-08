// Portierung xbot_framework -> FreeRTOS/lwIP (Minimo-Firmware)
#pragma once
#include <functional>
#define XBOT_FUNCTION_TYPEDEF std::function
#define XBOT_FUNCTION_FOR_METHOD(class, method, instance) std::bind(method, instance)
