"""Integrationstest: SoundService (Summer) in der Simulation.

Prüft die Ansagen der Firmware (Start, ROS verbunden, Stopptaste) und die
RPCs, mit denen ROS Töne abspielt. Die Simulation schreibt jeden Ton als
"buzzer <Hz>" (0 = still) auf stdout.

    python3 test/sim_sound.py build-sim/minimo-sim path/to/definitions
"""
import os
import sys
import threading
import time

from xbot_service_interface import ServiceInterface, XbotServiceIo

from sim_emergency import BIND, HIGH_LEVEL, LATCH, Sim, wait_for

HI, MID, LO = 2700, 2300, 1800  # sound_logic.hpp


def tones(sim, start=0):
    return [int(l.split()[1]) for l in sim.lines[start:] if l.startswith("buzzer")]


def main(exe, defs):
    sim = Sim(exe)
    io = XbotServiceIo(bind_ip=BIND)
    em = ServiceInterface(service_id=1, schema=os.path.join(defs, "emergency_service.json"))
    snd = ServiceInterface(service_id=13, schema=os.path.join(defs, "sound_service.json"))
    snd.registers["Sound Definitions"] = b"\x00"  # Inhalt egal, der Summer nutzt ihn nicht
    st = {}
    snd.on_volume_changed = lambda v, ts=None: st.__setitem__("volume", v)
    for s in (em, snd):
        io.register(s)
    hb = {"on": True, "clear": HIGH_LEVEL}

    def beat():
        while True:
            if hb["on"] and em.connected:
                em.send_high_level_emergency([0, hb["clear"]])
                hb["clear"] = HIGH_LEVEL
            time.sleep(0.25)

    try:
        # Startmelodie: tief, mittel, hoch
        wait_for(lambda: [t for t in tones(sim) if t][:3] == [LO, MID, HI], f"Startton (zuletzt {tones(sim)})", 3)
        print("Startton")

        io.start()
        wait_for(lambda: em.connected and snd.connected, "Verbindung", 15)
        wait_for(lambda: st.get("volume") == 80, "Lautstärke 80 gemeldet", 5)
        mark = len(sim.lines)
        threading.Thread(target=beat, daemon=True).start()
        wait_for(lambda: [t for t in tones(sim, mark) if t][:2] == [MID, HI], "Ton: ROS verbunden", 5)
        print("ROS verbunden: Ton")

        time.sleep(0.5)
        mark = len(sim.lines)
        sim.send("stop 1")
        wait_for(lambda: [t for t in tones(sim, mark) if t][:3] == [HI, HI, HI], "Alarm Stopptaste", 3)
        sim.send("stop 0")
        hb["clear"] = HIGH_LEVEL | LATCH
        wait_for(lambda: LO in tones(sim, mark), f"Ton: Notaus aufgehoben ({tones(sim, mark)})", 3)
        print("Stopptaste: Alarm und Entwarnung")

        time.sleep(0.5)
        mark = len(sim.lines)
        assert snd.call_play_tone(1000, 100, 100, 1) == 1
        wait_for(lambda: 1000 in tones(sim, mark), "RPC PlayTone", 2)
        mark = len(sim.lines)
        assert snd.call_play_sequence(b"1500:50 0:30 1600:50", 1, 100, 0, 0, 0, 0, 1, 0) == 1
        wait_for(lambda: [t for t in tones(sim, mark) if t][:2] == [1500, 1600], "RPC PlaySequence", 2)
        assert snd.call_play_mp3("x.mp3", 1) == 0
        assert snd.call_play_sequence(b"kaputt", 1, 100, 0, 0, 0, 0, 1, 0) == 0
        print("RPCs: Ton, Folge, MP3 abgelehnt")

        snd.send_volume(0)
        wait_for(lambda: st.get("volume") == 0, "Lautstärke 0", 3)
        time.sleep(0.3)
        mark = len(sim.lines)
        assert snd.call_play_tone(1000, 100, 100, 1) == 1
        time.sleep(0.3)
        assert not any(tones(sim, mark)), tones(sim, mark)
        print("Lautstärke 0: still")
    finally:
        io.stop()
        sim.stop()
    print("Integrationstest Summer bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
