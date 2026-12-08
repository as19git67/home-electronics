// DiffDriveService (Dienst-ID 2) nach definitions-open-mower
#pragma once

#include <DiffDriveServiceBase.hpp>

class DiffDriveService : public DiffDriveServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  DiffDriveService(uint16_t id, void* stack, size_t stack_size) : DiffDriveServiceBase(id, stack, stack_size) {}
#else
  explicit DiffDriveService(uint16_t id) : DiffDriveServiceBase(id) {}
#endif

 protected:
  bool OnStart() override;
  void OnStop() override;
  void OnControlTwistChanged(const double* new_value, uint32_t length) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;
  void Stop();

  uint32_t last_cmd_us_ = 0;
  bool have_cmd_ = false;
  bool have_ticks_ = false;
  int32_t last_left_ = 0, last_right_ = 0;
  uint32_t last_ticks_us_ = 0;
};
