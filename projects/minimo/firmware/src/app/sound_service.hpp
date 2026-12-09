// SoundService (Dienst-ID 13) nach definitions-open-mower, für den
// Magnetsummer. Ansagen (Notaus, ROS, Laden, Akku) spielt die Firmware
// selbst, auch ohne ROS; ROS kann über die RPCs Töne abspielen.
#pragma once

#include <SoundServiceBase.hpp>

#include "sound_logic.hpp"

class SoundService : public SoundServiceBase {
 public:
#ifdef XBOT_ENABLE_STATIC_STACK
  SoundService(uint16_t id, void* stack, size_t stack_size) : SoundServiceBase(id, stack, stack_size) {}
#else
  explicit SoundService(uint16_t id) : SoundServiceBase(id) {}
#endif

 protected:
  bool OnStart() override;
  void OnVolumeChanged(const int8_t& new_value) override;
  bool OnRegisterSoundDefinitionsChanged(const void* data, size_t length) override;
  void RPCPlaySound(uint16_t call_id, SoundId Sound) override;
  void RPCPlayTone(uint16_t call_id, uint16_t Freq, uint16_t DurationMs, uint8_t Volume, uint8_t Preempt) override;
  void RPCPlaySequence(uint16_t call_id, const uint8_t* Sequence, uint32_t SequenceLen, Waveform Wave, uint8_t Volume,
                       uint8_t Unison, uint16_t DetuneHz, uint8_t AttackMs, uint8_t DecayMs, uint8_t Preempt,
                       uint16_t RepeatMs) override;
  void RPCPlayMp3(uint16_t call_id, const char* Path, uint32_t PathLen, uint8_t Preempt) override;
  void RPCStop(uint16_t call_id) override;

 private:
  uint32_t OnLoop(uint32_t now_micros, uint32_t last_tick_micros) override;
  bool PlayId(uint8_t id, bool preempt);
  void Reply(uint16_t call_id, bool ok);

  sound::Player player_;
  sound::Announcer announcer_;
  uint32_t now_ms_ = 0;
  uint32_t last_us_ = 0;
  bool have_time_ = false;
  int pending_ = -1;
  uint16_t out_freq_ = 0;
  float out_duty_ = 0;
};
