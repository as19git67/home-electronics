#include "input_service.hpp"

#include <xbot-service/DataSource.hpp>

#include "emergency_logic.hpp"
#include "emergency_service.hpp"
#include "hal.hpp"
#include "high_level_service.hpp"
#include "sensors.hpp"

namespace {
constexpr uint32_t kTickUs = 10'000;
}  // namespace

bool InputService::OnStart() {
  inputs_.set_times(DebounceTime.valid ? DebounceTime.value : 10, LongPressTime.valid ? LongPressTime.value : 500);
  sent_active_ = ~uint64_t(0);
  return true;
}

void InputService::OnSimulatedInputsChanged(const uint64_t& new_value) { sim_ = new_value; }

bool InputService::OnRegisterInputConfigsChanged(const void* data, size_t length) {
  xbot::service::HeatshrinkDataSource src{static_cast<const uint8_t*>(data), length};
  src.Rewind();
  size_t n = 0;
  while (src.HasNext()) {
    if (n >= sizeof(json_)) {
      inputs_.clear();
      return false;
    }
    json_[n++] = static_cast<char>(src.Next());
  }
  keypad::ConfigParser parser{json_, n};
  if (!parser.parse(inputs_)) {
    inputs_.clear();
    return false;
  }
  return true;
}

uint32_t InputService::OnLoop(uint32_t now_micros, uint32_t) {
  // Läuft auch ohne Start durch ROS (LEDs); Ereignisse nur, wenn gestartet.
  if (!have_time_) {
    have_time_ = true;
    last_us_ = now_micros;
  }
  now_ms_ += (now_micros - last_us_) / 1000;
  last_us_ = now_micros - (now_micros - last_us_) % 1000;

  bool pressed[keypad::kKeyCount];
  hal::read_keys(pressed);
  const bool running = IsRunning();
  bool open = false;
  inputs_.update(now_ms_, pressed, running ? sim_ : 0, [&](const keypad::Event& e) {
    if (!running) return;
    if (!open) open = StartTransaction();
    const uint8_t ev[2] = {e.idx, e.type};
    SendInputEvent(ev, sizeof(ev));
  });
  const uint64_t active = inputs_.active();
  if (running && active != sent_active_) {
    if (!open) open = StartTransaction();
    SendActiveInputs(active);
    sent_active_ = active;
  }
  if (open) CommitTransaction();

  const uint16_t r = emergency_reasons();
  const sensors::Power p = sensors::power();
  keypad::LedInputs li{};
  li.now_ms = now_ms_;
  li.shutting_down = false;  // Power-LED auf dem STM32: Power-Aufgabe
  li.ros_alive = !(r & emergency::kTimeoutHighLevel);
  li.emergency = r & (emergency::kStop | emergency::kLift | emergency::kLiftMultiple | emergency::kLatch);
  li.high_level = high_level_state();
  li.docked = p.vdock > charge::kDockedAbove;
  li.charging = p.state == charge::State::kCharging;
  hal::set_keypad_leds(keypad::leds(li));
  return kTickUs;
}
