// PowerService (Dienst-ID 5) nach definitions-open-mower
#pragma once

#include <PowerServiceBase.hpp>

class PowerService : public PowerServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  PowerService(uint16_t id, void* stack, size_t stack_size) : PowerServiceBase(id, stack, stack_size) {}
#else
  explicit PowerService(uint16_t id) : PowerServiceBase(id) {}
#endif

 protected:
  bool OnStart() override;
  void OnChargingAllowedChanged(const uint8_t& new_value) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;
};
