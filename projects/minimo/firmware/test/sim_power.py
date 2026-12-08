"""Integrationstest: PowerService, ImuService und Kipperkennung in der Simulation.

Die Simulation bildet Akku, Station und Lader nach (stark verkürzte Zeiten).
Geprüft wird wie mower_comms_v2: Register setzen, Akku- und Ladewerte
lesen, Ladezyklus bis "Done", Laden von ROS sperren, IMU-Achsen,
Kippen als Notaus-Grund LIFT und Tiefentladeschutz.

    python3 test/sim_power.py build-sim/minimo-sim path/to/definitions
"""
import os
import sys
import threading
import time

from xbot_service_interface import ServiceInterface, XbotServiceIo

from sim_emergency import BIND, HIGH_LEVEL, LATCH, LIFT, Sim, wait_for


def main(exe, defs):
    sim = Sim(exe)
    io = XbotServiceIo(bind_ip=BIND)
    em = ServiceInterface(service_id=1, schema=os.path.join(defs, "emergency_service.json"))
    imu = ServiceInterface(service_id=4, schema=os.path.join(defs, "imu_service.json"))
    pw = ServiceInterface(service_id=5, schema=os.path.join(defs, "power_service.json"))
    pw.registers["Battery Empty Voltage"] = 16.0
    pw.registers["Battery Full Voltage"] = 20.5
    pw.registers["Critical Battery Low Voltage"] = 15.0
    pw.registers["Critical Battery High Voltage"] = 21.25
    imu.registers["AxisRemap"] = [1, 2, 3]
    for s in (em, imu, pw):
        io.register(s)

    st = {}
    for name in ("battery_voltage", "charge_voltage", "charge_current", "charging_status",
                 "charger_enabled", "battery_percentage"):
        setattr(pw, f"on_{name}_changed", lambda v, ts=None, n=name: st.__setitem__(n, v))
    em.on_emergency_reason_changed = lambda v, ts=None: st.__setitem__("reason", v)
    imu.on_axes_changed = lambda v, ts=None: st.__setitem__("axes", list(v))
    hb = {"clear": HIGH_LEVEL}

    def beat():
        while True:
            if em.connected:
                em.send_high_level_emergency([0, hb["clear"]])
                hb["clear"] = HIGH_LEVEL
            time.sleep(0.25)

    def status():
        s = st.get("charging_status")
        return s.decode() if isinstance(s, (bytes, bytearray)) else s

    try:
        io.start()
        wait_for(lambda: em.connected and imu.connected and pw.connected, "Verbindung zu allen Diensten", 15)
        print("verbunden")
        threading.Thread(target=beat, daemon=True).start()

        wait_for(lambda: abs(st.get("battery_voltage", 0) - 18.0) < 0.2 and status() == "Not Charging",
                 f"Akkuwerte (zuletzt {st})", 5)
        assert abs(st["battery_percentage"] - (18.0 - 16.0) / 4.5) < 0.05, st
        print(f"Akku {st['battery_voltage']:.2f} V, {st['battery_percentage'] * 100:.0f} %")

        sim.send("dock 1")
        wait_for(lambda: status() == "Fast Charge (CC)" and st["charge_voltage"] > 27 and st["charge_current"] > 1.0,
                 f"Laden CC (zuletzt {st})", 5)
        print(f"Laden: {status()}, {st['charge_current']:.2f} A")

        # Ladesperre von ROS
        pw.send_charging_allowed(0)
        wait_for(lambda: status() == "Not Charging" and st["charger_enabled"] == 0, f"Laden gesperrt (zuletzt {st})", 5)
        pw.send_charging_allowed(1)
        wait_for(lambda: st["charger_enabled"] == 1 and st["charge_current"] > 1.0, "Laden wieder frei", 5)
        print("Ladesperre von ROS: ok")

        sim.send("bat 20.6")
        wait_for(lambda: status() == "Taper Charge (CV)", "Taper Charge", 5)
        wait_for(lambda: status() == "Done" and st["charger_enabled"] == 0, f"Ladeende (zuletzt {st})", 40)
        print(f"Ladeende bei {st['battery_voltage']:.2f} V")

        sim.send("temp 50")
        sim.send("dock 0")
        sim.send("dock 1")
        wait_for(lambda: status() == "Fault", "Übertemperatur", 5)
        sim.send("temp 25")
        sim.send("dock 0")
        wait_for(lambda: status() == "Not Charging", "Abgedockt", 5)
        print("Übertemperatur: Fault")

        wait_for(lambda: "axes" in st and abs(st["axes"][2] - 9.81) < 0.1, "IMU-Achsen", 5)
        wait_for(lambda: st.get("reason") == 0, "Notaus frei", 5)
        sim.send("tilt 50")
        wait_for(lambda: st.get("reason", 0) & LIFT and sim.motors == 0, "Kippen -> LIFT", 3)
        sim.send("tilt 0")
        wait_for(lambda: st.get("reason") == LATCH, "Kippen weg, Sperre bleibt", 3)
        hb["clear"] = HIGH_LEVEL | LATCH
        wait_for(lambda: st.get("reason") == 0, "Sperre gelöscht", 3)
        print("Kippen: LIFT mit Sperre")

        # Tiefentladeschutz: nicht angedockt, 10 s unter der kritischen Spannung
        sim.send("bat 14.5")
        wait_for(lambda: "poweroff" in sim.lines, "Tiefentladeschutz", 15)
        print("Tiefentladeschutz: Abschaltung angefordert")
    finally:
        io.stop()
        sim.stop()
    print("Integrationstest Power/IMU bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
