"""Integrationstest: GPS-Dienst mit aufgezeichneten UBX-Daten gegen den xbot-Python-Client.

Erzeugt eine UBX-Datei mit NAV-PVT-Rahmen (RTK-Fix), startet den Dienst mit
--port replay:DATEI, verbindet sich wie mower_comms_v2 (Dienstsuche per
Multicast, Konfiguration der Register) und prüft Position, Genauigkeit,
RTK-Status und die Weitergabe von RTCM an den Empfänger.

    python3 test/sim_gps.py build/minimo-gps-service path/to/gps_service.json
Braucht das Paket xbot_service_interface (xbot_framework/xbot_service_interface_py).
"""
import os
import struct
import subprocess
import sys
import tempfile
import threading
import time

from xbot_service_interface import ServiceInterface, XbotServiceIo

BIND = "127.0.0.1"
LAT, LON, HMSL = 48.1234567, 11.3456789, 512.345


def ubx_frame(cls, mid, payload):
    body = bytes([cls, mid]) + struct.pack("<H", len(payload)) + payload
    a = b = 0
    for x in body:
        a = (a + x) & 0xFF
        b = (b + a) & 0xFF
    return b"\xb5\x62" + body + bytes([a, b])


def nav_pvt(itow):
    p = bytearray(92)
    struct.pack_into("<I", p, 0, itow)
    p[20] = 3
    p[21] = 0x01 | 0x02 | 0x80  # gnssFixOK, diffSoln, carrSoln = Fix
    p[23] = 25
    struct.pack_into("<iiii", p, 24, round(LON * 1e7), round(LAT * 1e7), 0, round(HMSL * 1e3))
    struct.pack_into("<II", p, 40, 14, 21)
    struct.pack_into("<iii", p, 48, 250, -125, 10)
    return ubx_frame(0x01, 0x07, bytes(p))


def wait_for(cond, what, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return
        time.sleep(0.02)
    raise AssertionError(f"Zeitüberschreitung: {what}")


def main(exe, schema):
    tmp = tempfile.NamedTemporaryFile(suffix=".ubx", delete=False)
    # Zwischen den Rahmen Fremddaten, wie NMEA-Reste im echten Datenstrom
    for i in range(20):
        tmp.write(nav_pvt(1000 * i) + b"$GNGGA,xyz*00\r\n")
    tmp.close()

    proc = subprocess.Popen([exe, "--port", f"replay:{tmp.name}", "--bind", BIND, "--baud", "921600"],
                            stdout=subprocess.PIPE, text=True)
    state = {"rtcm": 0, "ready": False}

    def read_stdout():
        for line in proc.stdout:
            line = line.strip()
            if line == "bereit":
                state["ready"] = True
            elif line.startswith("rtcm "):
                state["rtcm"] = int(line.split()[1])

    threading.Thread(target=read_stdout, daemon=True).start()
    wait_for(lambda: state["ready"], "Start des Dienstes")

    io = XbotServiceIo(bind_ip=BIND)
    gps = ServiceInterface(service_id=6, schema=schema)
    gps.registers["Baudrate"] = 921600
    gps.registers["Protocol"] = 0  # UBX
    io.register(gps)
    seen = {}
    gps.on_position_changed = lambda v, ts=None: seen.__setitem__("pos", v)
    gps.on_position_horizontal_accuracy_changed = lambda v, ts=None: seen.__setitem__("hacc", v)
    gps.on_fix_type_changed = lambda v, ts=None: seen.__setitem__("fix", v)
    gps.on_motion_vector_enu_changed = lambda v, ts=None: seen.__setitem__("vel", v)
    try:
        io.start()
        wait_for(lambda: gps.connected, "Dienstsuche und Verbindung", 15)
        print("verbunden")
        wait_for(lambda: "pos" in seen and "fix" in seen and "vel" in seen, "Positionsdaten")
        lat, lon, h = seen["pos"]
        assert abs(lat - LAT) < 1e-7 and abs(lon - LON) < 1e-7 and abs(h - HMSL) < 1e-3, seen["pos"]
        assert abs(seen["hacc"] - 0.014) < 1e-9, seen["hacc"]
        fix = seen["fix"]
        fix = fix.decode() if isinstance(fix, (bytes, bytearray)) else fix
        assert fix.rstrip("\x00") == "FIX", fix
        e, n, u = seen["vel"]
        assert abs(e + 0.125) < 1e-9 and abs(n - 0.25) < 1e-9 and abs(u + 0.01) < 1e-9, seen["vel"]
        print(f"Position {lat:.7f} {lon:.7f} {h:.3f}, {fix}, v_enu {e} {n} {u}")

        gps.send_rtcm(bytes(range(100)))
        wait_for(lambda: state["rtcm"] == 100, "RTCM zum Empfänger")
        print("RTCM weitergegeben")
    finally:
        io.stop()
        proc.terminate()
        proc.wait(timeout=5)
        os.unlink(tmp.name)
    print("Integrationstest bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
