// MowerService (Dienst-ID 3) nach definitions-open-mower
#pragma once

#include <MowerServiceBase.hpp>

class MowerService : public MowerServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  MowerService(uint16_t id, void* stack, size_t stack_size) : MowerServiceBase(id, stack, stack_size) {}
#else
  explicit MowerService(uint16_t id) : MowerServiceBase(id) {}
#endif

 protected:
  bool OnStart() override;
  void OnStop() override;
  void OnMowerSpeedChanged(const float& new_value) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;

  uint32_t last_cmd_us_ = 0;
  bool have_cmd_ = false;
};
