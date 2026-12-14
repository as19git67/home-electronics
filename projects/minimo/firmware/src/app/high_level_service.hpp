// HighLevelService (Dienst-ID 8) nach definitions-open-mower: ROS meldet
// seinen Zustand (Leerlauf, Mähen, Kartieren). Die Firmware zeigt ihn mit
// den LEDs der Folientastatur an (keypad_logic.hpp).
#pragma once

#include <HighLevelServiceBase.hpp>

// Letzter Zustand von ROS (HighLevelStatus roh, 0 = unbekannt)
uint8_t high_level_state();

class HighLevelService : public HighLevelServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  HighLevelService(uint16_t id, void* stack, size_t stack_size) : HighLevelServiceBase(id, stack, stack_size) {}
#else
  explicit HighLevelService(uint16_t id) : HighLevelServiceBase(id) {}
#endif

 protected:
  void OnStop() override;
  void OnStateIDChanged(const HighLevelStatus& new_value) override;
};
