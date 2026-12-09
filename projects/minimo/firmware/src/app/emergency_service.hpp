// EmergencyService (Dienst-ID 1) nach definitions-open-mower.
#pragma once

#include <EmergencyServiceBase.hpp>

#include "emergency_logic.hpp"

// Aktuelle Notaus-Gründe für andere Teile der Firmware (Summer)
uint16_t emergency_reasons();

class EmergencyService : public EmergencyServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  EmergencyService(uint16_t id, void* stack, size_t stack_size) : EmergencyServiceBase(id, stack, stack_size) {}
#else
  explicit EmergencyService(uint16_t id) : EmergencyServiceBase(id) {}
#endif

  uint16_t reasons() const { return logic_.reasons(); }

 protected:
  bool OnStart() override;
  void OnStop() override;
  void OnHighLevelEmergencyChanged(const uint16_t* new_value, uint32_t length) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;
  void Publish();

  emergency::Logic logic_;
  uint16_t sent_ = 0xFFFF;
  uint32_t last_sent_us_ = 0;
};
