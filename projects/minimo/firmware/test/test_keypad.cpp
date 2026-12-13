// Tests der Folientastatur-Logik (Tasten, Konfiguration von ROS, LEDs)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "keypad_logic.hpp"

#define CHECK(c)                                                 \
  do {                                                           \
    if (!(c)) {                                                  \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                              \
    }                                                            \
  } while (0)

using namespace keypad;

static bool parse(const char* s, Inputs& in) {
  ConfigParser p{s, std::strlen(s)};
  return p.parse(in);
}

static void config() {
  Inputs in;
  // So schickt ROS die Liste: Schlüssel sortiert, Namen und Aktionen entfernt
  const char* cfg = R"({
  "gpio": [ { "line": "GPIO10", "active": "low", "emergency": { "reason": "lift", "delay": 2500 } } ],
  "minimo": [
    { "id": "start", "type": "button" },
    { "id": "ok" },
    { "id": "kalender", "invert": false },
    { "id": "home", "invert": true },
    { "id": "power" }
  ]
})";
  CHECK(parse(cfg, in));
  CHECK(in.count() == 6);
  CHECK(in.cfg(0).key == -1);
  CHECK(in.cfg(1).key == kStart && in.cfg(2).key == kOk && in.cfg(3).key == kCalendar);
  CHECK(in.cfg(4).key == kHome && in.cfg(4).invert);
  CHECK(in.cfg(5).key == kPower);

  CHECK(parse("{}", in) && in.count() == 0);
  CHECK(parse(R"({"minimo": []})", in) && in.count() == 0);
  CHECK(!parse(R"({"minimo": [{"id": "play"}]})", in));      // unbekannte Taste
  CHECK(!parse(R"({"minimo": [{"type": "button"}]})", in));  // ohne id
  CHECK(!parse(R"({"minimo": [{"id": "ok"})", in));          // abgeschnitten
  CHECK(!parse(R"({"minimo": [{"id": "ok"}]} x)", in));
  CHECK(parse(R"({"sabo":[{"id":"play","type":"button"}],"minimo":[{"id":"ok"}]})", in));
  CHECK(in.count() == 2 && in.cfg(0).key == -1 && in.cfg(1).key == kOk);
}

static void events() {
  Inputs in;
  CHECK(parse(R"({"minimo": [{"id": "start"}, {"id": "home", "invert": true}]})", in));
  in.set_times(10, 500);
  std::vector<Event> ev;
  auto emit = [&ev](const Event& e) { ev.push_back(e); };
  bool k[kKeyCount]{};
  uint32_t t = 0;
  auto run = [&](uint32_t until) {
    for (; t <= until; t += 10) in.update(t, k, 0, emit);
  };
  run(100);
  // Home ist invertiert: nicht gedrückt = aktiv
  CHECK(ev.size() == 1 && ev[0].idx == 1 && ev[0].type == kActive);
  CHECK(in.active() == 0b10);
  ev.clear();

  // Prellen kürzer als die Entprellzeit: nichts
  k[kStart] = true;
  in.update(t, k, 0, emit);
  k[kStart] = false;
  t += 5;
  in.update(t, k, 0, emit);
  run(t + 50);
  CHECK(ev.empty());

  // kurzer Druck
  k[kStart] = true;
  run(t + 200);
  k[kStart] = false;
  run(t + 50);
  CHECK(ev.size() == 3);
  CHECK(ev[0].idx == 0 && ev[0].type == kActive);
  CHECK(ev[1].type == kInactive && ev[2].type == kShort);
  ev.clear();

  // langer Druck
  k[kStart] = true;
  run(t + 800);
  CHECK(in.active() == 0b11);
  k[kStart] = false;
  run(t + 50);
  CHECK(ev.size() == 3 && ev[2].type == kLong);
  ev.clear();

  // Simuliert von ROS (je idx)
  in.update(t, k, 0b01, emit);
  CHECK(ev.size() == 1 && ev[0].idx == 0 && ev[0].type == kActive);
}

static void leds_() {
  LedInputs li{};
  li.now_ms = 500;
  CHECK(leds(li) == 0x1F);  // Lampentest
  li.now_ms = 5000;
  CHECK(leds(li) == (1 << kPower));  // ohne ROS nur Power
  li.ros_alive = true;
  CHECK(leds(li) == ((1 << kPower) | (1 << kOk)));
  li.emergency = true;
  li.now_ms = 5150;  // schnelles Blinken aus
  CHECK(!(leds(li) & (1 << kOk)));
  li.emergency = false;
  li.high_level = kHlAutonomous | (1 << 6);  // mit Unterzustand
  CHECK(leds(li) & (1 << kStart));
  li.high_level = kHlRecording;
  CHECK((leds(li) & (1 << kCalendar)) && !(leds(li) & (1 << kStart)));
  li.ros_alive = false;
  CHECK(!(leds(li) & (1 << kCalendar)));  // ohne ROS kein alter Zustand
  li.docked = true;
  CHECK(leds(li) & (1 << kHome));
  li.charging = true;
  li.now_ms = 5600;  // langsames Blinken aus
  CHECK(!(leds(li) & (1 << kHome)));
  li.shutting_down = true;
  li.now_ms = 5150;
  CHECK(!(leds(li) & (1 << kPower)));
}

int main() {
  config();
  events();
  leds_();
  std::printf("keypad: ok\n");
  return 0;
}
