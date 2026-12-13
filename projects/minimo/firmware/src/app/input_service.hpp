// InputService (Dienst-ID 7) nach definitions-open-mower: Tasten der
// Folientastatur an ROS (Ereignisse kurz/lang, aktive Eingänge), dazu die
// LEDs der Folie. Logik in include/keypad_logic.hpp.
#pragma once

#include <InputServiceBase.hpp>

#include "keypad_logic.hpp"

class InputService : public InputServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  InputService(uint16_t id, void* stack, size_t stack_size) : InputServiceBase(id, stack, stack_size) {}
#else
  explicit InputService(uint16_t id) : InputServiceBase(id) {}
#endif

  // Größe des entpackten JSON (ohne Namen und Aktionen, die entfernt ROS)
  static constexpr size_t kMaxConfig = 2048;

 protected:
  bool OnStart() override;
  void OnSimulatedInputsChanged(const uint64_t& new_value) override;
  bool OnRegisterInputConfigsChanged(const void* data, size_t length) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;

  keypad::Inputs inputs_;
  char json_[kMaxConfig];
  uint64_t sim_ = 0;
  uint64_t sent_active_ = ~uint64_t(0);
  uint32_t now_ms_ = 0;
  uint32_t last_us_ = 0;
  bool have_time_ = false;
};
