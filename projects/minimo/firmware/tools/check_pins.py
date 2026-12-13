"""Pinbelegung der Firmware gegen die Hardware prüfen.

Vergleicht include/board.hpp mit
- docs/pinbelegung-mp2759.md (Motoren: PWM, Hall, Strom, nFAULT, Timer),
- hauptplatine.py (Zuordnung STM32-Pin -> Netz für alle übrigen Signale).

    python3 tools/check_pins.py
Rückgabewert 1 bei Abweichungen.
"""
import re
import sys
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
PROJ = FW.parent
BOARD = FW / "include" / "board.hpp"
DOC = PROJ / "docs" / "pinbelegung-mp2759.md"
SCH = PROJ / "hauptplatine.py"

# board.hpp-Konstante -> Ausdruck rechts vom Pin in hauptplatine.py
SIGNALS = {
    "kDrvEnable": "en", "kDrvNSleep": "nsleep", "kDrvOffSet": "drvoff_mcu",
    "kDrvOffRead": "drvoff",
    "kBatVoltage": "vbat_sense", "kBatNtc": "bat_ntc", "kBatId": "bat_id",
    "kDockVoltage": "dock_sense",
    "kChgNAcok": 'ctl["acok"]', "kChgStat": 'ctl["stat"]', "kChgOff": 'ctl["off"]',
    "kChgCurrent": 'ctl["ibat"]',
    "kImuSck": 's["imu_sck"]', "kImuMiso": 's["imu_miso"]', "kImuMosi": 's["imu_mosi"]',
    "kImuCs": 's["imu_cs"]', "kImuInt1": 's["imu_int1"]', "kImuInt2": 's["imu_int2"]',
    "kPiUartTx": 's["mcu_tx"]', "kPiUartRx": 's["mcu_rx"]', "kPi5vOff": "pi_pwr_off",
    "kPi5vGood": "pg_5v", "kPiShutdownReq": 's["shutdown_req"]', "kPiAlive": 's["pi_alive"]',
    "kPowerHold": "pwr_hold", "kPowerButton": "pwr_btn",
    "kKeyStart": 'keys["start"]', "kKeyOk": 'keys["ok"]', "kKeyCalendar": 'keys["kalender"]',
    "kKeyHome": 'keys["home"]', "kLedPower": 'leds["power"]', "kLedStart": 'leds["start"]',
    "kLedOk": 'leds["ok"]', "kLedCalendar": 'leds["kalender"]', "kLedHome": 'leds["home"]',
    "kHallStop": 'halls["stop"]', "kHallLift[0]": 'halls["s1"]', "kHallLift[1]": 'halls["s2"]',
    "kHallLift[2]": 'halls["s3"]', "kHallLift[3]": 'halls["s4"]',
    "kRain": "rain", "kBuzzer": "buzzer",
    "kUsbDm": "usb_dm", "kUsbDp": "usb_dp", "kUsbVbus": "vbus_sense", "kLed": "led",
}
MOTORS = {"M1": "kMower", "M2": "kWheelLeft", "M3": "kWheelRight"}
PIN = r"\{'([A-G])',\s*(\d+)\}"


def pins(text):
    return [f"P{p}{n}" for p, n in re.findall(PIN, text)]


def firmware():
    src = BOARD.read_text()
    single = {m[0]: f"P{m[1]}{m[2]}"
              for m in re.findall(r"constexpr Pin (\w+)\{'([A-G])',\s*(\d+)\}", src)}
    lift = re.search(r"constexpr Pin kHallLift\[4\]\{(.*?)\};", src).group(1)
    for i, p in enumerate(pins(lift)):
        single[f"kHallLift[{i}]"] = p
    motors = {}
    for name, body in re.findall(r"constexpr Motor (\w+)\{(.*?)\};", src, re.S):
        timers = re.findall(r'"(TIM\d+)"', body)
        ps = pins(body)
        motors[name] = {"pwm_timer": timers[0], "hall_timer": timers[1], "pwm": ps[0:3],
                        "hall": ps[3:6], "cs": ps[6:9], "nfault": ps[9]}
    return single, motors


def doc_motors():
    out = {}
    for line in DOC.read_text().splitlines():
        m = re.match(r"\|\s*(M\d)[^|]*\|\s*(TIM\d+):([^|]*)\|\s*(TIM\d+):([^|]*)\|([^|]*)\|([^|]*)\|", line)
        if m:
            out[m[1]] = {"pwm_timer": m[2], "pwm": m[3].split(), "hall_timer": m[4],
                         "hall": m[5].split(), "cs": m[6].split(), "nfault": m[7].strip()}
    return out


def schematic():
    return {expr.strip(): pin for pin, expr in
            re.findall(r'"(P[A-G]\d+)":\s*([A-Za-z_][\w\[\]"]*)', SCH.read_text())}


def main():
    single, motors = firmware()
    errors = []
    doc = doc_motors()
    if set(doc) != set(MOTORS):
        errors.append(f"Motortabelle in {DOC.name} nicht lesbar: {sorted(doc)}")
    for m, const in MOTORS.items():
        if m not in doc:
            continue
        for key, want in doc[m].items():
            got = motors.get(const, {}).get(key)
            if got != want:
                errors.append(f"{const}.{key}: Firmware {got}, {DOC.name} {want}")
    sch = schematic()
    for const, expr in SIGNALS.items():
        want = sch.get(expr)
        got = single.get(const)
        if want is None:
            errors.append(f"{const}: Netz {expr} nicht in {SCH.name} gefunden")
        elif got != want:
            errors.append(f"{const}: Firmware {got}, {SCH.name} {want}")
    unknown = set(single) - set(SIGNALS)
    if unknown:
        errors.append(f"Ungeprüfte Konstanten in board.hpp: {sorted(unknown)}")
    for e in errors:
        print("FEHLER", e)
    n = len(SIGNALS) + 10 * len(MOTORS)
    print(f"{n} Zuordnungen geprüft, {len(errors)} Abweichungen")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
