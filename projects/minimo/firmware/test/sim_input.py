"""Integrationstest: InputService (Folientastatur) und LEDs in der Simulation.

Schickt die Eingangsliste wie mower_comms_v2 (JSON ohne Namen und Aktionen,
heatshrink-komprimiert, Fenster 9, Vorschau 5), drückt Tasten über stdin
("key<k> 0|1") und prüft die Ereignisse sowie die LEDs ("leds <Maske>").

    python3 test/sim_input.py build-sim/minimo-sim path/to/definitions
Braucht xbot_service_interface und heatshrink2.
"""
import json
import os
import sys
import threading
import time

import heatshrink2
from xbot_service_interface import ServiceInterface, XbotServiceIo

from sim_emergency import BIND, HIGH_LEVEL, Sim, wait_for

POWER, START, OK, CAL, HOME = range(5)  # keypad::Key
ACTIVE, INACTIVE, SHORT, LONG = range(4)
AUTONOMOUS = 2

# Wie inputs.yaml in pi/setup (Schlüssel sortiert wie nlohmann::json)
CONFIG = {
    "gpio": [{"line": "GPIO10", "active": "low"}],
    "minimo": [{"id": "start", "type": "button"}, {"id": "ok"}, {"id": "calendar"}, {"id": "home"}],
}


def leds(sim):
    v = [int(l.split()[1]) for l in sim.lines if l.startswith("leds")]
    return v[-1] if v else None


def main(exe, defs):
    sim = Sim(exe)
    io = XbotServiceIo(bind_ip=BIND)
    em = ServiceInterface(service_id=1, schema=os.path.join(defs, "emergency_service.json"))
    inp = ServiceInterface(service_id=7, schema=os.path.join(defs, "input_service.json"))
    hl = ServiceInterface(service_id=8, schema=os.path.join(defs, "high_level_service.json"))
    raw = json.dumps(CONFIG, sort_keys=True, indent=2).encode()
    inp.registers["Input Configs"] = heatshrink2.compress(raw, window_sz2=9, lookahead_sz2=5)
    inp.registers["Long Press Time"] = 500
    events, st = [], {}
    inp.on_input_event_changed = lambda v, ts=None: events.append(tuple(v))
    inp.on_active_inputs_changed = lambda v, ts=None: st.__setitem__("active", v)
    for s in (em, inp, hl):
        io.register(s)

    def beat():
        while True:
            if em.connected:
                em.send_high_level_emergency([0, HIGH_LEVEL])
            time.sleep(0.25)

    try:
        # Lampentest, danach ohne ROS nur Power
        wait_for(lambda: leds(sim) == 0x1F, "Lampentest", 3)
        wait_for(lambda: leds(sim) == 1 << POWER, f"nur Power-LED ({leds(sim)})", 3)
        print("LEDs: Lampentest, ohne ROS nur Power")

        io.start()
        wait_for(lambda: em.connected and inp.connected and hl.connected, "Verbindung", 15)
        threading.Thread(target=beat, daemon=True).start()
        wait_for(lambda: leds(sim) == (1 << POWER) | (1 << OK), f"OK-LED mit ROS ({leds(sim)})", 5)
        print("LEDs: ROS verbunden -> OK")

        # Start kurz: idx 1 (gpio belegt idx 0)
        time.sleep(0.3)
        events.clear()
        sim.send("key1 1")
        wait_for(lambda: st.get("active") == 0b10, "Start aktiv", 2)
        time.sleep(0.15)
        sim.send("key1 0")
        wait_for(lambda: events[-1:] == [(1, SHORT)], f"Start kurz ({events})", 2)
        assert events == [(1, ACTIVE), (1, INACTIVE), (1, SHORT)], events
        print("Start kurz:", events)

        # Home lang: idx 4
        events.clear()
        sim.send("key4 1")
        time.sleep(0.8)
        sim.send("key4 0")
        wait_for(lambda: events[-1:] == [(4, LONG)], f"Home lang ({events})", 2)
        print("Home lang:", events)

        # Power ist nicht konfiguriert: kein Ereignis
        events.clear()
        sim.send("key0 1")
        time.sleep(0.2)
        sim.send("key0 0")
        time.sleep(0.3)
        assert not events, events
        print("Power ohne Eintrag: kein Ereignis")

        # Simuliert von ROS (idx 2 = OK)
        inp.send_simulated_inputs(0b100)
        wait_for(lambda: st.get("active") == 0b100, "simulierte Eingabe", 2)
        inp.send_simulated_inputs(0)
        wait_for(lambda: st.get("active") == 0, "simulierte Eingabe aus", 2)
        print("Simulierte Eingabe")

        # Mähen -> Start-LED, Station -> Home-LED
        hl.send_state_id(AUTONOMOUS)
        wait_for(lambda: (leds(sim) or 0) & (1 << START), f"Start-LED ({leds(sim)})", 3)
        sim.send("dock 1")
        wait_for(lambda: any(int(l.split()[1]) & (1 << HOME) for l in sim.lines if l.startswith("leds")),
                 "Home-LED", 5)
        print("LEDs: Mähen, Station")
        print("OK")
    finally:
        sim.stop()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
