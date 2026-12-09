"""Integrationstest: Simulation der Firmware gegen den Python-Client des xbot_framework.

Startet build-sim/minimo-sim, verbindet sich wie mower_comms_v2 über UDP
(Dienstsuche per Multicast) mit dem EmergencyService und prüft Heartbeat,
Timeout, Stopptaste, Sperre (LATCH) und Anheben.

    python3 test/sim_emergency.py build-sim/minimo-sim path/to/emergency_service.json
Braucht das Paket xbot_service_interface (xbot_framework/xbot_service_interface_py).
"""
import subprocess
import sys
import threading
import time

from xbot_service_interface import ServiceInterface, XbotServiceIo

LATCH, STOP, LIFT, TIMEOUT_HL, HIGH_LEVEL = 1 << 0, 1 << 2, 1 << 3, 1 << 6, 1 << 7
BIND = "127.0.0.1"


class Sim:
    def __init__(self, exe):
        self.lines = []
        self.p = subprocess.Popen([exe, BIND], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.motors = None
        # Der Dienst kann schon vor "bereit" die erste Motorfreigabe melden.
        for line in self.p.stdout:
            self.lines.append(line.strip())
            if line.startswith("motors"):
                self.motors = int(line.split()[1])
            if line.strip() == "bereit":
                break
        else:
            raise AssertionError(f"Simulation ohne 'bereit' beendet (Rückgabe {self.p.wait()})")
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            self.lines.append(line.strip())
            if line.startswith("motors"):
                self.motors = int(line.split()[1])

    def send(self, cmd):
        self.p.stdin.write(cmd + "\n")
        self.p.stdin.flush()

    def stop(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)


def wait_for(cond, what, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return
        time.sleep(0.02)
    raise AssertionError(f"Zeitüberschreitung: {what}")


def main(exe, schema):
    sim = Sim(exe)
    io = XbotServiceIo(bind_ip=BIND)
    em = ServiceInterface(service_id=1, schema=schema)
    io.register(em)
    state = {"reason": None}
    em.on_emergency_reason_changed = lambda v, ts=None: state.__setitem__("reason", v)
    heartbeat = {"on": True, "add": 0, "clear": HIGH_LEVEL}

    def beat():
        while True:
            if heartbeat["on"] and em.connected:
                em.send_high_level_emergency([heartbeat["add"], heartbeat["clear"]])
                heartbeat["add"], heartbeat["clear"] = 0, HIGH_LEVEL
            time.sleep(0.25)

    try:
        io.start()
        wait_for(lambda: em.connected, "Dienstsuche und Verbindung", 15)
        print("verbunden")
        threading.Thread(target=beat, daemon=True).start()

        wait_for(lambda: state["reason"] == 0 and sim.motors == 1, "Freigabe mit Heartbeat")
        print("Heartbeat: frei, Motoren an")

        sim.send("stop 1")
        wait_for(lambda: state["reason"] == STOP | LATCH and sim.motors == 0, "Stopptaste")
        sim.send("stop 0")
        wait_for(lambda: state["reason"] == LATCH, "Sperre bleibt nach Loslassen")
        heartbeat["clear"] = HIGH_LEVEL | LATCH
        wait_for(lambda: state["reason"] == 0 and sim.motors == 1, "Sperre von ROS gelöscht")
        print("Stopptaste: Sperre und Freigabe")

        sim.send("lift 1")
        wait_for(lambda: state["reason"] == LIFT | LATCH and sim.motors == 0, "Anheben")
        sim.send("lift 0")
        heartbeat["clear"] = HIGH_LEVEL | LATCH
        wait_for(lambda: state["reason"] == 0, "Anheben gelöscht")
        print("Anheben: Sperre und Freigabe")

        heartbeat["on"] = False
        wait_for(lambda: state["reason"] & TIMEOUT_HL and sim.motors == 0, "Timeout ohne ROS")
        print("Timeout ohne Heartbeat: Motoren aus")
    finally:
        io.stop()
        sim.stop()
    print("Integrationstest bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
