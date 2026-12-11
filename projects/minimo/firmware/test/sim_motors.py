"""Integrationstest: Fahr- und Mähmotor in der Simulation über DiffDriveService und MowerService.

Die Simulation bildet die drei Motoren mit motor::Model nach. Geprüft wird
wie mower_comms_v2: Register setzen, Notaus-Heartbeat senden, Twist und
Mähgeschwindigkeit vorgeben, Radticks, Ist-Twist und Mähmotor lesen.

    python3 test/sim_motors.py build-sim/minimo-sim path/to/definitions
"""
import os
import sys
import threading
import time

from xbot_service_interface import ServiceInterface, XbotServiceIo

from sim_emergency import BIND, HIGH_LEVEL, Sim, wait_for

ESC_STALLED, ESC_OK, ESC_RUNNING = 150, 200, 201
TPM = 1000.0  # Radticks je Meter (Simulation)


def main(exe, defs):
    sim = Sim(exe)
    io = XbotServiceIo(bind_ip=BIND)
    em = ServiceInterface(service_id=1, schema=os.path.join(defs, "emergency_service.json"))
    dd = ServiceInterface(service_id=2, schema=os.path.join(defs, "diff_drive_service.json"))
    mw = ServiceInterface(service_id=3, schema=os.path.join(defs, "mower_service.json"))
    dd.registers["Wheel Ticks Per Meter"] = TPM
    dd.registers["Wheel Distance"] = 0.2
    for s in (em, dd, mw):
        io.register(s)

    st = {"ticks": None, "twist": None, "lstat": None, "rstat": None, "mstat": None, "running": None, "rpm": None,
          "mcur": None, "lcur": None}
    dd.on_wheel_ticks_changed = lambda v, ts=None: st.__setitem__("ticks", list(v))
    dd.on_actual_twist_changed = lambda v, ts=None: st.__setitem__("twist", list(v))
    dd.on_left_esc_status_changed = lambda v, ts=None: st.__setitem__("lstat", v)
    dd.on_right_esc_status_changed = lambda v, ts=None: st.__setitem__("rstat", v)
    mw.on_mower_status_changed = lambda v, ts=None: st.__setitem__("mstat", v)
    mw.on_mower_running_changed = lambda v, ts=None: st.__setitem__("running", v)
    mw.on_mower_motor_rpm_changed = lambda v, ts=None: st.__setitem__("rpm", v)
    mw.on_mower_motor_current_changed = lambda v, ts=None: st.__setitem__("mcur", v)
    dd.on_left_esc_current_changed = lambda v, ts=None: st.__setitem__("lcur", v)
    cmd = {"twist": [0.0] * 6, "mow": 0.0, "on": True}

    def loop():
        while True:
            if cmd["on"]:
                if em.connected:
                    em.send_high_level_emergency([0, HIGH_LEVEL])
                if dd.connected:
                    dd.send_control_twist(cmd["twist"])
                if mw.connected:
                    mw.send_mower_speed(cmd["mow"])
            time.sleep(0.1)

    try:
        io.start()
        wait_for(lambda: em.connected and dd.connected and mw.connected, "Verbindung zu allen Diensten", 15)
        print("verbunden")
        threading.Thread(target=loop, daemon=True).start()
        wait_for(lambda: sim.motors == 1 and st["ticks"] is not None, "Freigabe und erste Radticks", 5)
        wait_for(lambda: st["lstat"] == ESC_OK and st["rstat"] == ESC_OK, "Räder bereit", 5)
        print("Räder im Stand bereit")

        # Vorwärts: erster Befehl kalibriert die Hall-Sensoren (gut 3 s)
        start = list(st["ticks"])
        cmd["twist"] = [0.2, 0, 0, 0, 0, 0]
        wait_for(lambda: st["lstat"] == ESC_RUNNING and st["rstat"] == ESC_RUNNING, "Räder laufen", 10)
        wait_for(lambda: st["twist"] and abs(st["twist"][0] - 0.2) < 0.03 and abs(st["twist"][5]) < 0.1,
                 f"Ist-Twist 0,2 m/s (zuletzt {st['twist']})", 10)
        t = st["ticks"]
        dl = (t[0] - start[0]) & 0xFFFFFFFF
        dr = (start[1] - t[1]) & 0xFFFFFFFF
        assert 0 < dl < 0x80000000 and 0 < dr < 0x80000000, f"Radticks falsch: {start} -> {t}"
        print(f"Vorwärts: Ist-Twist {st['twist'][0]:.3f} m/s, Ticks {start} -> {t}")

        # Drehen auf der Stelle
        cmd["twist"] = [0, 0, 0, 0, 0, 1.0]
        wait_for(lambda: st["twist"] and abs(st["twist"][0]) < 0.03 and abs(st["twist"][5] - 1.0) < 0.15,
                 f"Ist-Twist 1 rad/s (zuletzt {st['twist']})", 10)
        print(f"Drehen: {st['twist'][5]:.2f} rad/s")

        cmd["twist"] = [0.0] * 6
        wait_for(lambda: st["lstat"] == ESC_OK and st["rstat"] == ESC_OK, "Räder stehen", 5)
        print("Stillstand")

        cmd["mow"] = 1.0
        wait_for(lambda: st["running"] == 1 and st["mstat"] == ESC_RUNNING and (st["rpm"] or 0) > 100,
                 f"Mähmotor läuft (U/min {st['rpm']})", 15)
        print(f"Mähmotor: {st['rpm']:.0f} U/min, {st['mcur']:.2f} A")
        assert 0.05 < st["mcur"] < 2.0, f"Leerlaufstrom Mähmotor unplausibel: {st['mcur']}"

        # Schweres Gras: Strom steigt, Stromgrenze (5 A Scheitel = 3,5 A eff.) hält
        sim.send("load0 2000")
        wait_for(lambda: (st["mcur"] or 0) > 1.5, f"Strom unter Last (zuletzt {st['mcur']})", 5)
        time.sleep(1.0)
        assert st["mcur"] < 3.9, f"Stromgrenze überschritten: {st['mcur']}"
        print(f"Mähmotor unter Last: {st['mcur']:.2f} A, {st['rpm']:.0f} U/min")
        sim.send("load0 0")

        # Messer blockiert: Abschaltung (Überstrom oder Blockade), Status STALLED
        sim.send("lock0 1")
        wait_for(lambda: st["mstat"] == ESC_STALLED, f"Mähmotor blockiert (Status {st['mstat']})", 5)
        print("Mähmotor blockiert erkannt")
        sim.send("lock0 0")
        wait_for(lambda: st["mstat"] == ESC_RUNNING and (st["rpm"] or 0) > 100,
                 f"Mähmotor läuft wieder (Status {st['mstat']})", 15)
        print("Mähmotor läuft nach der Pause wieder")

        # Ohne ROS-Heartbeat sperrt der Notaus, alles steht
        cmd["on"] = False
        wait_for(lambda: sim.motors == 0, "Notaus ohne Heartbeat", 3)
        wait_for(lambda: st["running"] == 0, "Mähmotor aus", 15)
        print("Timeout: Motoren aus")
    finally:
        io.stop()
        sim.stop()
    print("Integrationstest Motoren bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
