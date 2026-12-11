// Die drei Motorkanäle (Mähmotor, Rad links, Rad rechts) zwischen Diensten
// und Regeltakt. Die Dienste setzen Sollwerte und lesen Zustände; der
// Regeltakt (STM32: Timer-Interrupt 10 kHz, Simulation: eigener Thread)
// ruft tick_all() auf. Austausch nur über atomare Werte.
#pragma once

#include <cstdint>

#include "motor_logic.hpp"

namespace motors {

enum Id : uint8_t { kMower = 0, kLeft = 1, kRight = 2, kCount = 3 };

// ANNAHME (an der Hardware prüfen): Vorzeichen, mit dem eine positive
// Drehrichtung nach der Hall-Kalibrierung das Rad vorwärts bewegt. Die
// Kalibrierung legt "positiv" als die Richtung fest, in die sich der Zeiger
// beim Kalibrieren dreht; das hängt von der Phasenfolge im Stecker ab.
constexpr float kLeftForward = 1.0f;
constexpr float kRightForward = -1.0f;
// ANNAHME: Polpaare des Mähmotors (nur für die Anzeige in U/min)
constexpr float kMowerPolePairs = 4.0f;

void set_enabled(bool enabled);
void set_target(Id id, float target);

struct State {
  int32_t ticks;
  float speed;  // Hall-Schritte je Sekunde
  motor::Status status;
  bool calibrating;
  float current;  // Effektivwert des Phasenstroms in A (geglättet)
  bool limiting;  // Stromgrenze greift
};
State state(Id id);

// Regeltakt: Hall-Zustände, nFAULT und die Messausgänge SOA/SOB/SOC (Volt,
// in der PWM-Mitte abgetastet; nullptr = keine Messung) aller Motoren
// hinein, Tastgrade heraus
void tick_all(uint32_t now_us, const uint8_t hall[kCount], const bool fault[kCount], const float (*csa)[3],
              float duty[kCount][3]);

}  // namespace motors
