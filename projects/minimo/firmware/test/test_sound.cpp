// Tests der Summer-Logik
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "sound_logic.hpp"

#define CHECK(c)                                                 \
  do {                                                           \
    if (!(c)) {                                                  \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                              \
    }                                                            \
  } while (0)

using namespace sound;

static void parse() {
  Note n[kMaxNotes];
  const char* s = "250:60 0:40, 375:80:30:5";
  CHECK(parse_sequence(s, std::strlen(s), n, kMaxNotes) == 3);
  CHECK(n[0].freq == 250 && n[0].ms == 60 && n[1].freq == 0 && n[2].freq == 375 && n[2].ms == 80);
  char padded[16] = "100:10";  // mit NUL aufgefüllt
  CHECK(parse_sequence(padded, sizeof(padded), n, kMaxNotes) == 1);
  CHECK(parse_sequence("100", 3, n, kMaxNotes) == 0);
  CHECK(parse_sequence("100:x", 5, n, kMaxNotes) == 0);
  CHECK(parse_sequence("", 0, n, kMaxNotes) == 0);
  CHECK(parse_sequence("1:1 2:2 3:3", 11, n, 2) == 2);  // Rest verworfen
  CHECK(parse_sequence("99999:5", 7, n, kMaxNotes) == 1 && n[0].freq == 0xFFFF);
}

static void player() {
  Player p;
  p.set_master_volume(100);
  const Note seq[] = {{1000, 100}, {0, 50}, {2000, 100}};
  CHECK(!p.playing() && p.tick(0).freq == 0);
  CHECK(p.play(0, seq, 3, 100, false));
  CHECK(p.tick(10).freq == 1000 && p.tick(10).duty == 0.5f);
  CHECK(p.tick(120).freq == 0 && p.playing());
  CHECK(p.tick(160).freq == 2000);
  CHECK(!p.play(170, seq, 1, 100, false));  // belegt, kein Vorrang
  CHECK(p.tick(260).freq == 0 && !p.playing());
  // Vorrang und Lautstärke
  CHECK(p.play(300, seq, 3, 50, false));
  p.set_master_volume(40);
  CHECK(p.tick(310).duty == 0.5f * 0.4f * 0.5f);
  CHECK(p.play(320, seq + 2, 1, 100, true));
  CHECK(p.tick(330).freq == 2000);
  p.stop();
  CHECK(p.tick(340).freq == 0 && !p.playing());
  // Wiederholung
  CHECK(p.play(1000, seq, 1, 100, false, 500));
  CHECK(p.tick(1050).freq == 1000);
  CHECK(p.tick(1200).freq == 0 && p.playing());
  CHECK(p.tick(1650).freq == 1000);
  // Lautstärke 0 = still
  p.set_master_volume(0);
  CHECK(p.tick(1660).freq == 0);
}

static void patterns() {
  for (int id = 0; id < 32; ++id) {
    const Pattern pt = pattern(static_cast<uint8_t>(id));
    CHECK(pt.count > 0 && pt.count <= kMaxNotes);
    uint32_t total = 0;
    for (int i = 0; i < pt.count; ++i) total += pt.notes[i].ms;
    CHECK(total > 0 && total < 2000);
  }
}

static void announcer() {
  Announcer a;
  Announcer::Inputs in{false, false, false, false, false, false, false, 0.5f};
  CHECK(a.update(in) == kBootComplete);
  CHECK(a.update(in) == -1);
  in.ros_alive = true;
  CHECK(a.update(in) == kRosConnected);
  in.stop = in.latched = true;
  CHECK(a.update(in) == kStopButton);
  CHECK(a.update(in) == -1);
  in.stop = false;
  CHECK(a.update(in) == -1);  // Sperre noch da
  in.latched = false;
  CHECK(a.update(in) == kEmergencyCleared);
  in.lift = in.latched = true;
  CHECK(a.update(in) == kLiftTriggered);
  in.lift = in.latched = false;
  CHECK(a.update(in) == kEmergencyCleared);
  in.docked = in.charging = true;
  CHECK(a.update(in) == kChargingStart);
  in.charging = false;
  in.charge_done = true;
  CHECK(a.update(in) == kChargingDone);
  in.docked = in.charge_done = false;
  in.battery = 0.1f;
  CHECK(a.update(in) == kLowBattery);
  CHECK(a.update(in) == -1);  // nur einmal
  in.battery = 0.3f;
  CHECK(a.update(in) == -1);
  in.battery = 0.1f;
  CHECK(a.update(in) == kLowBattery);  // nach Erholung wieder
  in.ros_alive = false;
  CHECK(a.update(in) == kRosDisconnected);
}

int main() {
  parse();
  player();
  patterns();
  announcer();
  std::printf("alle Tests bestanden\n");
  return 0;
}
