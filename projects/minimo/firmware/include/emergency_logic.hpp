// Not-Aus-Logik des EmergencyService (OpenMower v2, emergency_service.json).
//
// Reine Logik ohne Hardware und ohne xbot: Der Dienst (src/app) ruft
// update() zyklisch mit den Sensoren auf und high_level() bei jeder
// Nachricht von ROS. reasons() ist das Bitfeld, das der Dienst als
// "Emergency Reason" sendet; solange es nicht 0 ist, bleiben die Motoren aus.
//
// Verhalten wie es mower_comms_v2 erwartet:
// - ROS sendet etwa alle 0,5 s [add, clear]; bleibt das 1 s aus (oder kam
//   noch nie), gilt TIMEOUT_HIGH_LEVEL.
// - Physische Gründe (STOP, LIFT, LIFT_MULTIPLE) setzen zusätzlich LATCH.
// - Kippen (IMU, sensors::Tilt) meldet LIFT: v2 kennt keinen eigenen Grund
//   dafür, und für ROS ist beides "Mäher nicht auf dem Boden".
//   Der Grund selbst verschwindet, wenn der Sensor wieder frei ist, LATCH
//   bleibt, bis ROS ihn löscht (clear enthält LATCH).
// - SERVICE_NOT_READY kann ROS nicht löschen.
#pragma once

#include <cstdint>

namespace emergency {

// Bitwerte wie EmergencyReason in definitions-open-mower (Bitnummer = Wert in der JSON)
enum Reason : uint16_t {
  kLatch = 1u << 0,
  kTimeoutInputs = 1u << 1,
  kStop = 1u << 2,
  kLift = 1u << 3,
  kLiftMultiple = 1u << 4,
  kCollision = 1u << 5,
  kTimeoutHighLevel = 1u << 6,
  kHighLevel = 1u << 7,
  kServiceNotReady = 1u << 8,
  kCollisionMultiple = 1u << 9,
};

constexpr uint32_t kHighLevelTimeoutUs = 1'000'000;
// Anheben erst nach dieser Dauer melden (Stöße beim Fahren über Unebenheiten)
constexpr uint32_t kLiftDelayUs = 100'000;

struct Sensors {
  bool stop;            // Stopptaste (Hall PE2) oder DRVOFF von außen (Not-Aus-Stecker)
  uint8_t lifted;       // Zahl der Hall-Schalter, die Anheben/Stoß melden (Haube)
  bool tilted = false;  // IMU: zu stark gekippt (bereits entprellt)
};

class Logic {
 public:
  void high_level(uint32_t now_us, uint16_t add, uint16_t clear) {
    seen_ = true;
    last_hl_us_ = now_us;
    apply(add, clear & ~kServiceNotReady);
  }

  void update(uint32_t now_us, const Sensors& s) {
    // Anheben entprellen
    if (s.lifted == 0) {
      lift_since_valid_ = false;
    } else if (!lift_since_valid_) {
      lift_since_valid_ = true;
      lift_since_us_ = now_us;
    }
    const bool lift_confirmed = lift_since_valid_ && now_us - lift_since_us_ >= kLiftDelayUs;

    uint16_t physical = 0;
    if (s.stop) physical |= kStop;
    if (lift_confirmed) physical |= s.lifted >= 2 ? (kLift | kLiftMultiple) : kLift;
    if (s.tilted) physical |= kLift;
    constexpr uint16_t kPhysical = kStop | kLift | kLiftMultiple;
    apply(physical ? static_cast<uint16_t>(physical | kLatch) : 0,
          static_cast<uint16_t>(kPhysical & ~physical));

    const bool timeout = !seen_ || now_us - last_hl_us_ >= kHighLevelTimeoutUs;
    apply(timeout ? kTimeoutHighLevel : 0, timeout ? 0 : kTimeoutHighLevel);
  }

  void set_service_not_ready(bool not_ready) {
    apply(not_ready ? kServiceNotReady : 0, not_ready ? 0 : kServiceNotReady);
  }

  uint16_t reasons() const { return reasons_; }
  bool motors_allowed() const { return reasons_ == 0; }

 private:
  void apply(uint16_t add, uint16_t clear) {
    reasons_ = static_cast<uint16_t>((reasons_ & ~clear) | add);
  }

  uint16_t reasons_ = kTimeoutHighLevel;  // ohne ROS keine Motoren
  bool seen_ = false;
  uint32_t last_hl_us_ = 0;
  bool lift_since_valid_ = false;
  uint32_t lift_since_us_ = 0;
};

}  // namespace emergency
