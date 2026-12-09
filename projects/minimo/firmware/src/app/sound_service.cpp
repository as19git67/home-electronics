#include "sound_service.hpp"

#include "emergency_logic.hpp"
#include "emergency_service.hpp"
#include "hal.hpp"
#include "sensors.hpp"

namespace {
constexpr uint32_t kTickUs = 10'000;
}  // namespace

bool SoundService::OnStart() {
  SendVolume(player_.master_volume());
  return true;
}

void SoundService::OnVolumeChanged(const int8_t& new_value) {
  // Negativ: Wert der Firmware behalten (wie v2). Gespeichert wird nicht,
  // nach dem Einschalten gilt wieder die Vorgabe (80 %).
  if (new_value < 0) return;
  player_.set_master_volume(static_cast<uint8_t>(new_value));
  SendVolume(player_.master_volume());
}

bool SoundService::OnRegisterSoundDefinitionsChanged(const void*, size_t) {
  // Die Definitionen (MP3, Synthesizer) kann der Summer nicht nutzen; sie
  // werden angenommen, damit der Dienst startet und die RPCs gehen.
  return true;
}

bool SoundService::PlayId(uint8_t id, bool preempt) {
  const sound::Pattern p = sound::pattern(id);
  return player_.play(now_ms_, p.notes, p.count, 100, preempt);
}

void SoundService::Reply(uint16_t call_id, bool ok) {
  const uint8_t r = ok ? 1 : 0;
  SendRpcResponse(call_id, xbot::datatypes::RpcStatus::SUCCESS, &r, sizeof(r));
}

void SoundService::RPCPlaySound(uint16_t call_id, SoundId Sound) {
  Reply(call_id, PlayId(static_cast<uint8_t>(Sound), true));
}

void SoundService::RPCPlayTone(uint16_t call_id, uint16_t Freq, uint16_t DurationMs, uint8_t Volume,
                               uint8_t Preempt) {
  const sound::Note n{Freq, DurationMs};
  Reply(call_id, player_.play(now_ms_, &n, 1, Volume, Preempt != 0));
}

void SoundService::RPCPlaySequence(uint16_t call_id, const uint8_t* Sequence, uint32_t SequenceLen, Waveform,
                                   uint8_t Volume, uint8_t, uint16_t, uint8_t, uint8_t, uint8_t Preempt,
                                   uint16_t RepeatMs) {
  sound::Note notes[sound::kMaxNotes];
  const uint8_t n =
      sound::parse_sequence(reinterpret_cast<const char*>(Sequence), SequenceLen, notes, sound::kMaxNotes);
  Reply(call_id, n > 0 && player_.play(now_ms_, notes, n, Volume, Preempt != 0, RepeatMs));
}

void SoundService::RPCPlayMp3(uint16_t call_id, const char*, uint32_t, uint8_t) {
  Reply(call_id, false);  // kein MP3 mit einem Summer
}

void SoundService::RPCStop(uint16_t call_id) {
  player_.stop();
  Reply(call_id, true);
}

uint32_t SoundService::OnLoop(uint32_t now_micros, uint32_t) {
  // Läuft auch ohne Start durch ROS: Ansagen gehen immer.
  if (!have_time_) {
    have_time_ = true;
    last_us_ = now_micros;
  }
  now_ms_ += (now_micros - last_us_) / 1000;
  last_us_ = now_micros - (now_micros - last_us_) % 1000;

  const uint16_t r = emergency_reasons();
  const sensors::Power p = sensors::power();
  sound::Announcer::Inputs in{};
  in.ros_alive = !(r & emergency::kTimeoutHighLevel);
  in.stop = r & emergency::kStop;
  in.lift = r & (emergency::kLift | emergency::kLiftMultiple);
  in.latched = r & emergency::kLatch;
  in.charging = p.state == charge::State::kCharging;
  in.charge_done = p.state == charge::State::kDone;
  in.docked = p.vdock > charge::kDockedAbove;
  in.battery = p.percent;
  const int id = announcer_.update(in);
  if (id >= 0) {
    // Alarme haben Vorrang; andere Ansagen warten, bis der Summer frei ist
    // (eine Ansage, die neueste gewinnt)
    const bool alarm = id == sound::kStopButton || id == sound::kLiftTriggered;
    if (!PlayId(static_cast<uint8_t>(id), alarm)) pending_ = id;
  } else if (pending_ >= 0 && !player_.playing()) {
    PlayId(static_cast<uint8_t>(pending_), false);
    pending_ = -1;
  }

  const sound::Output o = player_.tick(now_ms_);
  if (o.freq != out_freq_ || o.duty != out_duty_) {
    out_freq_ = o.freq;
    out_duty_ = o.duty;
    hal::set_buzzer(o.freq, o.duty);
  }
  return kTickUs;
}
