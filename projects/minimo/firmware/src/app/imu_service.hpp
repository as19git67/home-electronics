// ImuService (Dienst-ID 4) nach definitions-open-mower
#pragma once

#include <ImuServiceBase.hpp>

class ImuService : public ImuServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  ImuService(uint16_t id, void* stack, size_t stack_size) : ImuServiceBase(id, stack, stack_size) {}
#else
  explicit ImuService(uint16_t id) : ImuServiceBase(id) {}
#endif

 protected:
  bool OnStart() override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;
};
