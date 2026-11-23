"""
minimo – Testplatine für die Motoransteuerung (SKiDL)
=====================================================

Tischaufbau, liegt neben dem geöffneten Mäher und wird mit den Original-
steckern von Akku und Motoren verbunden. Ziel: FOC-Ansteuerung der drei
BLDC-Motoren mit Hall-Sensoren erproben und die echten Motorströme messen.
Kein Lader (kommt mit der Hauptplatine, wenn die Stationsspannung bekannt ist).

- Akku 5S (15-21 V): Sicherung, Verpolschutz (P-FET), TVS, Pufferelko,
  Spannungsteiler, NTC- und Kennwiderstand-Eingang
- 3,3 V für den Mikrocontroller: AP63203WU (Buck, Festspannung)
- STM32G474RET6 (LQFP-64): FOC für alle drei Motoren
- 3x TI DRV8316CT (VQFN-40): Endstufe mit integrierten FETs, 3x-PWM-Modus,
  drei integrierte Strommessverstärker; der eingebaute Buck (5,0 V) versorgt
  die Hall-Sensoren des jeweiligen Motors
- Not-Aus: Taster (und Stecker für einen externen Taster) zieht DRVOFF aller
  drei Treiber auf High, unabhängig von der Firmware
- SWD (1x5) und UART (1x6, Reihenfolge wie das FT232-Modul) zum Desktop/Pi

Pinbelegung STM32G474RET6 (LQFP-64):
                    PWM (INHA/B/C)         Hall H1/H2/H3 (Hall-Interface)  Strom SOA/SOB/SOC
    M1 Mähmotor     TIM1  PA8  PA9  PA10   TIM2 PA15 PB3  PB10             PC0  PC1  PB1   (ADC1/2/3)
    M2 Rad links    TIM8  PB6  PC7  PB9    TIM3 PB4  PB5  PB0              PC3  PA7  PB13  (ADC1/2/3)
    M3 Rad rechts   TIM20 PB2  PC2  PC8    TIM5 PA0  PA1  PA2              PA3  PA6  PB12  (ADC1/2/4)

    Akku: Spannung PB14 (ADC1_IN5), NTC PB15 (ADC2_IN15), Kennwiderstand PB11 (ADC1_IN14)
    Treiber: EN (alle INLx) PB7, nSLEEP PC10, DRVOFF (über Diode) PC11,
             DRVOFF lesen PF0, nFAULT M1/M2/M3 PC12/PD2/PC13
    UART zum Pi/Desktop: USART1 TX PC4, RX PC5
    SWD PA13/PA14, NRST, BOOT0 (PB8) über 10k auf GND, LED PF1
    Frei (Stiftleiste J_EXT): PA4 PA5 PA11 PA12 PC6 PC9 – später IMU (SPI1) o. Ä.

DRV8316CT-Konfiguration (Pins, laut Datenblatt SLVSF16):
    MODE   47k nach AVDD  -> Modus 3: 3x PWM, Strommessverstärker aktiv
    SLEW   offen          -> 50 V/µs
    OCP    an AGND        -> 16 A, aktive Entmagnetisierung aus
    GAIN   M1 an AGND     -> 0,15 V/A (±11 A um VREF/2)
           M2/M3 offen    -> 0,30 V/A (±5,5 A um VREF/2)
    VSEL   offen          -> Buck 5,0 V (Hall-Versorgung, max. 200 mA mit 47 µH)
    VREF   = 3,3 V        -> Strommessung bidirektional um 1,65 V

Motorstecker (Pins wie KiCad-Footprint Mini-Fit Jr. 5566-xxA, aus der Farbfolge
der Originalstecker abgeleitet, siehe kontur.py / docs/kontur_1zu1.pdf):
    Rad:      1 grau H1, 2 lila H3, 3 grün H2, 4 rot +5V, 5 gelb U, 6 weiß V,
              7 blau W, 8 schwarz GND
    Mähmotor: 1 schwarz GND, 2 blau W, 3 weiß V, 4 gelb U, 5 rot +5V,
              6 lila H3, 7 grün H2, 8 grau H1, 9/10 frei
Akkustecker (Mini-Fit Jr. 5566-04A): 1 gelb A Kennung 3,9 kΩ, 2 rot +, 3 gelb B NTC, 4 schwarz -

Motor- und Akkustecker: Molex Mini-Fit Jr. (4,2 mm), bestätigt.

Aufruf:
    uv run testplatine.py      -> ERC, Netzliste (out/testplatine.net) und
                                  Schaltplan kicad/testplatine.kicad_sch

Noch kein Layout.
"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

_MAC_KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
if "KICAD_SYMBOL_DIR" not in os.environ and (_MAC_KICAD / "symbols").exists():
    os.environ["KICAD_SYMBOL_DIR"] = str(_MAC_KICAD / "symbols")
for _v in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD8_SYMBOL_DIR",
           "KICAD7_SYMBOL_DIR", "KICAD6_SYMBOL_DIR"):
    if "KICAD_SYMBOL_DIR" in os.environ:
        os.environ.setdefault(_v, os.environ["KICAD_SYMBOL_DIR"])

import builtins  # noqa: E402

from skidl import (  # noqa: E402
    ERC, POWER, SKIDL, TEMPLATE, Net, Part, Pin, generate_netlist,
)

NC = builtins.NC  # von SKiDL beim Import angelegt (No-Connect)

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Footprints: 0805 für alles Passive (von Hand gut lötbar), wo nötig größer
# ---------------------------------------------------------------------------
FP_R = "Resistor_SMD:R_0805_2012Metric"
FP_C = "Capacitor_SMD:C_0805_2012Metric"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric"
FP_ELKO = "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm"
FP_L_4040 = "Inductor_SMD:L_Taiyo-Yuden_NR-40xx"
FP_DRV = "esp-hardware:Texas_RGF0040E_VQFN-40-1EP_5x7mm_P0.5mm_EP3.52x5.52mm"
# Molex Mini-Fit Jr. (4,2 mm), am Original bestätigt (Motoren und Akku).
FP_MOTOR_8 = "Connector_Molex:Molex_Mini-Fit_Jr_5566-08A_2x04_P4.20mm_Vertical"
FP_MOTOR_10 = "Connector_Molex:Molex_Mini-Fit_Jr_5566-10A_2x05_P4.20mm_Vertical"
FP_BAT_4 = "Connector_Molex:Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical"

R = Part("Device", "R", dest=TEMPLATE, footprint=FP_R)
C = Part("Device", "C", dest=TEMPLATE, footprint=FP_C)


def res(tag, value):
    return R(value=value, tag=tag)


def cap(tag, value, footprint=FP_C):
    return C(value=value, tag=tag, footprint=footprint)


# ---------------------------------------------------------------------------
# TI DRV8316CT – kein KiCad-Symbol, eigenes Bauteil. Pins laut Datenblatt
# SLVSF16, Gehäuse RGF (VQFN-40), Variante T (Konfiguration über Pins).
# Pad 41 = Thermal-Pad (an AGND).
# ---------------------------------------------------------------------------
_DRV_PINS = [
    ("1", "NC", "NOCONNECT"), ("2", "AGND", "PWRIN"), ("3", "FB_BK", "PWRIN"),
    ("4", "GND_BK", "PWRIN"), ("5", "SW_BK", "PWROUT"), ("6", "CPL", "PASSIVE"),
    ("7", "CPH", "PASSIVE"), ("8", "CP", "PASSIVE"),
    ("9", "VM", "PWRIN"), ("10", "VM", "PWRIN"), ("11", "VM", "PWRIN"),
    ("12", "PGND", "PWRIN"), ("13", "OUTA", "PASSIVE"), ("14", "OUTA", "PASSIVE"),
    ("15", "PGND", "PWRIN"), ("16", "OUTB", "PASSIVE"), ("17", "OUTB", "PASSIVE"),
    ("18", "PGND", "PWRIN"), ("19", "OUTC", "PASSIVE"), ("20", "OUTC", "PASSIVE"),
    ("21", "DRVOFF", "INPUT"), ("22", "nFAULT", "PASSIVE"), ("23", "nSLEEP", "INPUT"),
    ("24", "VSEL_BK", "INPUT"), ("25", "AVDD", "PWROUT"), ("26", "AGND", "PWRIN"),
    ("27", "INHA", "INPUT"), ("28", "INLA", "INPUT"), ("29", "INHB", "INPUT"),
    ("30", "INLB", "INPUT"), ("31", "INHC", "INPUT"), ("32", "INLC", "INPUT"),
    ("33", "MODE", "INPUT"), ("34", "SLEW", "INPUT"), ("35", "OCP", "INPUT"),
    ("36", "GAIN", "INPUT"), ("37", "VREF", "PWRIN"),
    ("38", "SOC", "OUTPUT"), ("39", "SOB", "OUTPUT"), ("40", "SOA", "OUTPUT"),
    ("41", "EP", "PWRIN"),
]
DRV8316 = Part(
    name="DRV8316CT", tool=SKIDL, dest=TEMPLATE, ref_prefix="U", footprint=FP_DRV,
    pins=[Pin(num=n, name=nm, func=getattr(Pin.types, f)) for n, nm, f in _DRV_PINS],
)
# Anordnung im Schaltplansymbol: Steuerung und Konfiguration links,
# Versorgung, Phasen und Strommessung rechts, Masse unten
DRV8316.sym_sides = {
    "left": ["27", "28", "29", "30", "31", "32", "23", "21", "22",
             "33", "34", "35", "36", "24", "37", "1"],
    "right": ["9", "10", "11", "8", "7", "6", "25", "5", "3",
              "13", "14", "16", "17", "19", "20", "40", "39", "38"],
    "bottom": ["2", "26", "4", "12", "15", "18", "41"],
}


# ---------------------------------------------------------------------------
# Versorgung
# ---------------------------------------------------------------------------
def power_input(vbat, gnd, bat_id, bat_ntc):
    """Akkustecker -> Sicherung -> Verpolschutz -> VBAT (geschützt)."""
    j = Part("Connector_Generic", "Conn_02x02_Odd_Even", tag="j_bat",
             value="Akku", footprint=FP_BAT_4)
    bat_raw, bat_fused = Net("BAT_RAW"), Net("BAT_FUSED")
    bat_raw.drive = POWER
    # Kabelansicht, Rastnase oben: oben schwarz | gelb B, unten rot | gelb A
    j[1] += bat_id       # gelb A, 3,9 kΩ gegen Minus
    j[2] += bat_raw      # rot  +
    j[3] += bat_ntc      # gelb B, NTC ~10 kΩ gegen Minus
    j[4] += gnd          # schwarz -

    fuse = Part("Device", "Fuse", tag="fuse", value="10A Mini-Flachsicherung",
                footprint="Fuse:Fuseholder_Blade_Mini_Keystone_3568")
    fuse[1, 2] += bat_raw, bat_fused

    # Verpolschutz: P-FET in der Plusleitung, Drain zur Batterie. Bei richtiger
    # Polung leitet erst die Bodydiode, dann schaltet das Gate (über 10k an GND)
    # den FET durch. Zenerdiode begrenzt Ugs auf -12 V (Akku bis 21 V).
    q = Part("Transistor_FET", "Q_PMOS_GDS", tag="q_rev", value="AOD4185 (-40 V)",
             footprint="Package_TO_SOT_SMD:TO-252-2")
    gate = Net("REV_GATE")
    q["D"] += bat_fused
    q["S"] += vbat
    q["G"] += gate
    z = Part("Device", "D_Zener", tag="z_rev", value="BZT52C12",
             footprint="Diode_SMD:D_SOD-123")
    z["K"] += vbat
    z["A"] += gate
    r_g = res("r_rev_gate", "10k")
    r_g[1, 2] += gate, gnd

    # TVS: Sperrspannung 22 V (> 21 V Ladeschluss), Klemmung < 40 V (DRV8316 abs. max.)
    tvs = Part("Device", "D_TVS", tag="tvs", value="SMBJ22A",
               footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += vbat, gnd
    elko = Part("Device", "C_Polarized", tag="c_bulk", value="470uF 35V",
                footprint=FP_ELKO)
    elko[1, 2] += vbat, gnd


def logic_supply(vbat, v3v3, gnd, en=None):
    """AP63203WU: 3,8-32 V Eingang, 3,3 V fest, bis 2 A (gebraucht < 100 mA)."""
    u = Part("Regulator_Switching", "AP63203WU", tag="u_3v3", value="AP63203WU",
             footprint="Package_TO_SOT_SMD:TSOT-23-6")
    sw, bst = Net("BUCK3V3_SW"), Net("BUCK3V3_BST")
    u["IN"] += vbat
    u["EN"] += vbat if en is None else en
    u["GND"] += gnd
    u["SW"] += sw
    u["BST"] += bst
    u["FB"] += v3v3
    cap("c_3v3_in", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap("c_3v3_in_hf", "100nF 50V")[1, 2] += vbat, gnd
    cap("c_3v3_bst", "100nF")[1, 2] += bst, sw
    lbuck = Part("Device", "L", tag="l_3v3", value="6.8uH", footprint=FP_L_4040)
    lbuck[1, 2] += sw, v3v3
    cap("c_3v3_out1", "22uF 10V")[1, 2] += v3v3, gnd
    cap("c_3v3_out2", "22uF 10V")[1, 2] += v3v3, gnd


def battery_sense(vbat, v3v3, gnd, sense, bat_id, bat_ntc):
    """Akkuspannung 1:9,33 (21 V -> 2,25 V), NTC und Kennwiderstand mit Pull-up."""
    r1, r2 = res("r_vbat_hi", "100k"), res("r_vbat_lo", "12k")
    r1[1, 2] += vbat, sense
    r2[1, 2] += sense, gnd
    cap("c_vbat", "100nF")[1, 2] += sense, gnd
    for tag, net in (("ntc", bat_ntc), ("id", bat_id)):
        res(f"r_{tag}_pu", "10k")[1, 2] += v3v3, net
        cap(f"c_{tag}", "100nF")[1, 2] += net, gnd


# ---------------------------------------------------------------------------
# Motorkanal: DRV8316CT + Hall-Anschluss + Stecker
# ---------------------------------------------------------------------------
def motor_channel(n, label, vbat, v3v3, gnd, pwm, hall, cs, en, nsleep, drvoff,
                  nfault, gain_low, pins10=False, hall_jumper=False):
    """Ein Motor: Treiber, Beschaltung laut Datenblatt, Hall-Pull-ups, Stecker."""
    p = f"m{n}"
    u = DRV8316(tag=f"{p}_drv", value="DRV8316CTRGFR")
    for pin in u["VM"]:
        pin += vbat
    for nm in ("AGND", "PGND", "GND_BK", "EP"):
        for pin in u[nm]:
            pin += gnd
    u["NC"] += NC

    # Ladungspumpe, AVDD, VM-Kondensatoren (Werte laut Datenblatt)
    cp, cph, cpl = Net(f"M{n}_CP"), Net(f"M{n}_CPH"), Net(f"M{n}_CPL")
    avdd = Net(f"M{n}_AVDD")
    avdd.drive = POWER
    u["CP"] += cp
    u["CPH"] += cph
    u["CPL"] += cpl
    u["AVDD"] += avdd
    cap(f"{p}_c_cp", "1uF 16V")[1, 2] += cp, vbat
    cap(f"{p}_c_fly", "47nF 50V")[1, 2] += cph, cpl
    cap(f"{p}_c_avdd", "1uF")[1, 2] += avdd, gnd
    cap(f"{p}_c_vm", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap(f"{p}_c_vm_hf", "100nF 50V")[1, 2] += vbat, gnd

    # Eingebauter Buck, 5,0 V (VSEL offen): versorgt die Hall-Sensoren
    v5_hall, sw_bk = Net(f"M{n}_5V_HALL"), Net(f"M{n}_SW_BK")
    v5_hall.drive = POWER
    u["SW_BK"] += sw_bk
    u["FB_BK"] += v5_hall
    u["VSEL_BK"] += NC
    l_bk = Part("Device", "L", tag=f"{p}_l_bk", value="47uH", footprint=FP_L_4040)
    l_bk[1, 2] += sw_bk, v5_hall
    cap(f"{p}_c_bk", "1uF 16V")[1, 2] += v5_hall, gnd

    # Konfiguration
    mode = Net(f"M{n}_MODE")
    u["MODE"] += mode
    res(f"{p}_r_mode", "47k")[1, 2] += avdd, mode        # Modus 3: 3x PWM + CSA
    u["SLEW"] += NC                                       # 50 V/µs
    u["OCP"] += gnd                                       # 16 A, ohne Active Demag
    if gain_low:
        u["GAIN"] += gnd                                  # 0,15 V/A
    else:
        u["GAIN"] += NC                                   # 0,30 V/A
    u["VREF"] += v3v3
    cap(f"{p}_c_vref", "100nF")[1, 2] += v3v3, gnd

    # Steuerung
    u["INHA"] += pwm[0]
    u["INHB"] += pwm[1]
    u["INHC"] += pwm[2]
    for nm in ("INLA", "INLB", "INLC"):
        u[nm] += en
    u["nSLEEP"] += nsleep
    u["DRVOFF"] += drvoff
    u["nFAULT"] += nfault
    res(f"{p}_r_nfault", "5.1k")[1, 2] += avdd, nfault

    # Strommessung: RC 330 Ω / 22 pF nahe am Mikrocontroller (Datenblatt)
    for so, net in zip(("SOA", "SOB", "SOC"), cs):
        raw = Net(f"M{n}_{so}_RAW")
        u[so] += raw
        res(f"{p}_r_{so.lower()}", "330")[1, 2] += raw, net
        cap(f"{p}_c_{so.lower()}", "22pF")[1, 2] += net, gnd

    # Phasen und Stecker
    out = [Net(f"M{n}_OUT{x}") for x in "ABC"]
    u["OUTA"] += out[0]
    u["OUTB"] += out[1]
    u["OUTC"] += out[2]
    if pins10:
        j = Part("Connector_Generic", "Conn_02x05_Odd_Even", tag=f"{p}_j",
                 value=f"{label}", footprint=FP_MOTOR_10)
        j[9] += NC
        j[10] += NC
    else:
        j = Part("Connector_Generic", "Conn_02x04_Odd_Even", tag=f"{p}_j",
                 value=f"{label}", footprint=FP_MOTOR_8)
    hall_raw = [Net(f"M{n}_H{i}_RAW") for i in (1, 2, 3)]
    # Pinbelegung wie Original (aus der Kabelansicht umgerechnet, siehe kontur.py):
    # Signal -> Pin im KiCad-Footprint Mini-Fit Jr. 5566-xxA
    pinmap = (
        # U gelb, V weiß, W blau, +5V rot, GND schwarz, H1 grau, H2 grün, H3 lila
        dict(U=4, V=3, W=2, P5=5, GND=1, H1=8, H2=7, H3=6) if pins10 else
        dict(U=5, V=6, W=7, P5=4, GND=8, H1=1, H2=3, H3=2)
    )
    j[pinmap["U"]] += out[0]
    j[pinmap["V"]] += out[1]
    j[pinmap["W"]] += out[2]
    if hall_jumper:
        # Hall-Versorgung wählbar (Sensortyp des Motors unbekannt): Lötbrücke ab Werk
        # 1-2 = 5 V, Brücke auftrennen und 2-3 schließen = 3,3 V
        jp = Part("Jumper", "SolderJumper_3_Bridged12", tag=f"{p}_jp_hall",
                  value="Hall 5V / 3V3",
                  footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm")
        hall_vcc = Net(f"M{n}_HALL_VCC")
        jp[1] += v5_hall
        jp[2] += hall_vcc
        jp[3] += v3v3
        j[pinmap["P5"]] += hall_vcc
    else:
        j[pinmap["P5"]] += v5_hall
    j[pinmap["GND"]] += gnd
    j[pinmap["H1"]] += hall_raw[0]
    j[pinmap["H2"]] += hall_raw[1]
    j[pinmap["H3"]] += hall_raw[2]

    # Hall: Open-Collector -> Pull-up auf 3,3 V, 1k/1nF gegen Störungen der Phasen
    for i in range(3):
        res(f"{p}_r_h{i+1}_pu", "4.7k")[1, 2] += v3v3, hall_raw[i]
        res(f"{p}_r_h{i+1}", "1k")[1, 2] += hall_raw[i], hall[i]
        cap(f"{p}_c_h{i+1}", "1nF")[1, 2] += hall[i], gnd


# ---------------------------------------------------------------------------
# Mikrocontroller
# ---------------------------------------------------------------------------
def mcu(v3v3, gnd, sig):
    u = Part("MCU_ST_STM32G4", "STM32G474RETx", tag="mcu", value="STM32G474RET6",
             footprint="Package_QFP:LQFP-64_10x10mm_P0.5mm")
    for pin in u["VDD"]:
        pin += v3v3
    for pin in u["VSS"]:
        pin += gnd
    u["VBAT"] += v3v3
    u["VDDA"] += v3v3
    u["VREF+"] += v3v3
    u["VSSA"] += gnd
    for i in range(4):
        cap(f"c_vdd{i+1}", "100nF")[1, 2] += v3v3, gnd
    cap("c_vdd_bulk", "4.7uF")[1, 2] += v3v3, gnd
    cap("c_vdda", "1uF")[1, 2] += v3v3, gnd
    cap("c_vdda_hf", "100nF")[1, 2] += v3v3, gnd

    nrst, boot0 = Net("NRST"), Net("BOOT0")
    u["PG10"] += nrst
    cap("c_nrst", "100nF")[1, 2] += nrst, gnd
    u["PB8"] += boot0
    res("r_boot0", "10k")[1, 2] += boot0, gnd

    for pin_name, net in sig.items():
        u[pin_name] += net
    used = set(sig) | {"VDD", "VSS", "VBAT", "VDDA", "VREF+", "VSSA", "PG10", "PB8"}
    for pin in u.pins:
        if pin.name not in used:
            pin += NC
    return u, nrst


def build():
    gnd, vbat, v3v3 = Net("GND"), Net("VBAT"), Net("+3V3")
    for n in (gnd, vbat, v3v3):
        n.drive = POWER
    bat_id, bat_ntc, vbat_sense = Net("BAT_ID"), Net("BAT_NTC"), Net("VBAT_SENSE")

    power_input(vbat, gnd, bat_id, bat_ntc)
    logic_supply(vbat, v3v3, gnd)
    battery_sense(vbat, v3v3, gnd, vbat_sense, bat_id, bat_ntc)

    # Gemeinsame Treibersignale
    en, nsleep, drvoff = Net("DRV_EN"), Net("DRV_nSLEEP"), Net("DRVOFF")
    drvoff_mcu, nfault = Net("DRVOFF_MCU"), [Net(f"M{i}_nFAULT") for i in (1, 2, 3)]
    res("r_en_pd", "100k")[1, 2] += en, gnd            # nach Reset: Phasen aus
    res("r_nsleep_pd", "100k")[1, 2] += nsleep, gnd    # nach Reset: Treiber schlafen
    res("r_drvoff_pd", "10k")[1, 2] += drvoff, gnd

    # Not-Aus: Taster auf der Platine und Stecker für externen Taster (Schließer)
    # ziehen DRVOFF direkt auf 3,3 V. Der Mikrocontroller kann zusätzlich über
    # eine Schottky-Diode abschalten, aber nicht gegen den Taster einschalten.
    sw = Part("Switch", "SW_Push", tag="sw_stop", value="NOT-AUS",
              footprint="Button_Switch_THT:SW_PUSH_6mm")
    sw[1, 2] += v3v3, drvoff
    j_stop = Part("Connector_Generic", "Conn_01x02", tag="j_stop", value="Not-Aus extern",
                  footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
    j_stop[1, 2] += v3v3, drvoff
    d = Part("Device", "D_Schottky", tag="d_drvoff", value="BAT54 / SOD-123",
             footprint="Diode_SMD:D_SOD-123")
    d["A"] += drvoff_mcu
    d["K"] += drvoff

    pwm = {
        1: [Net(f"M1_PWM_{x}") for x in "ABC"],
        2: [Net(f"M2_PWM_{x}") for x in "ABC"],
        3: [Net(f"M3_PWM_{x}") for x in "ABC"],
    }
    hall = {i: [Net(f"M{i}_H{k}") for k in (1, 2, 3)] for i in (1, 2, 3)}
    cs = {i: [Net(f"M{i}_I{x}") for x in "ABC"] for i in (1, 2, 3)}

    motor_channel(1, "Mähmotor", vbat, v3v3, gnd, pwm[1], hall[1], cs[1], en, nsleep,
                  drvoff, nfault[0], gain_low=True, pins10=True)
    motor_channel(2, "Rad links", vbat, v3v3, gnd, pwm[2], hall[2], cs[2], en, nsleep,
                  drvoff, nfault[1], gain_low=False)
    motor_channel(3, "Rad rechts", vbat, v3v3, gnd, pwm[3], hall[3], cs[3], en, nsleep,
                  drvoff, nfault[2], gain_low=False)

    uart_tx, uart_rx, led = Net("UART_TX"), Net("UART_RX"), Net("LED")
    swdio, swclk = Net("SWDIO"), Net("SWCLK")
    ext = {name: Net(f"EXT_{name}") for name in ("PA4", "PA5", "PA11", "PA12", "PC6", "PC9")}
    sig = {
        # M1 Mähmotor
        "PA8": pwm[1][0], "PA9": pwm[1][1], "PA10": pwm[1][2],
        "PA15": hall[1][0], "PB3": hall[1][1], "PB10": hall[1][2],
        "PC0": cs[1][0], "PC1": cs[1][1], "PB1": cs[1][2],
        # M2 Rad links
        "PB6": pwm[2][0], "PC7": pwm[2][1], "PB9": pwm[2][2],
        "PB4": hall[2][0], "PB5": hall[2][1], "PB0": hall[2][2],
        "PC3": cs[2][0], "PA7": cs[2][1], "PB13": cs[2][2],
        # M3 Rad rechts
        "PB2": pwm[3][0], "PC2": pwm[3][1], "PC8": pwm[3][2],
        "PA0": hall[3][0], "PA1": hall[3][1], "PA2": hall[3][2],
        "PA3": cs[3][0], "PA6": cs[3][1], "PB12": cs[3][2],
        # Akku
        "PB14": vbat_sense, "PB15": bat_ntc, "PB11": bat_id,
        # Treiber
        "PB7": en, "PC10": nsleep, "PC11": drvoff_mcu, "PF0": drvoff,
        "PC12": nfault[0], "PD2": nfault[1], "PC13": nfault[2],
        # Kommunikation, Debug, LED
        "PC4": uart_tx, "PC5": uart_rx, "PA13": swdio, "PA14": swclk, "PF1": led,
        **ext,
    }
    _, nrst = mcu(v3v3, gnd, sig)

    # Status-LED gegen 3,3 V, Pin zieht auf GND
    led_part = Part("Device", "LED", tag="led", value="grün", footprint="LED_SMD:LED_0805_2012Metric")
    r_led = res("r_led", "1k")
    led_a = Net("LED_A")
    r_led[1, 2] += v3v3, led_a
    led_part["A"] += led_a
    led_part["K"] += led

    # SWD 1x5: 3V3, SWDIO, SWCLK, NRST, GND (passt zu ST-LINK-V2-Klonen)
    swd = Part("Connector_Generic", "Conn_01x05", tag="j_swd", value="SWD",
               footprint="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical")
    swd[1, 2, 3, 4, 5] += v3v3, swdio, swclk, nrst, gnd

    # UART 1x6 in der Reihenfolge des FT232-Moduls (VCCIO, GND, TXD, RXD, RTS#, CTS#)
    # -> Kabel 1:1. Modul-TXD -> UART_RX, Modul-RXD -> UART_TX. VCCIO/RTS/CTS frei.
    uart = Part("Connector_Generic", "Conn_01x06", tag="j_uart", value="FT232 1:1",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    uart[1] += NC
    uart[2, 3, 4] += gnd, uart_rx, uart_tx
    uart[5] += NC
    uart[6] += NC

    # Erweiterung: freie Pins + 3V3/GND (später IMU an SPI1: PA5 SCK, PA4 NSS ...)
    jx = Part("Connector_Generic", "Conn_01x08", tag="j_ext", value="Erweiterung",
              footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
    jx[1] += v3v3
    jx[2, 3, 4, 5, 6, 7] += [ext[k] for k in ("PA4", "PA5", "PA11", "PA12", "PC6", "PC9")]
    jx[8] += gnd


# ---------------------------------------------------------------------------
# Schaltplan-Anordnung: tag -> (x, y, Drehung[, gespiegelt][, Beschriftung])
# Zweipolige Teile: Drehung 0 = Pin 1 oben (R/C/L), 90 = Pin 1 links;
# Dioden: 0 = Pin 1 (Kathode) links, 270 = Pin 1 oben.
# ---------------------------------------------------------------------------
KICAD_DIR = HERE / "kicad"
G = 2.54


def g(x, y, *rest):
    """Position im 2,54-mm-Raster (Angabe in Rastern)."""
    return (round(x * G, 2), round(y * G, 2), *rest)


def channel_layout(n, ox, oy, hall_jumper=False):
    """Motorkanal n als Block ab (ox, oy): Treiber, waagerechte Teile,
    zwei Reihen senkrechter Teile, Stecker rechts."""
    p = f"m{n}"
    lay = {f"{p}_drv": g(ox + 12, oy + 18, 0, "A")}
    waagerecht = ["c_cp", "c_fly", "l_bk", "r_mode", "r_nfault",
                  "r_soa", "r_sob", "r_soc", "r_h1", "r_h2", "r_h3"]
    for i, t in enumerate(waagerecht):
        lay[f"{p}_{t}"] = g(ox + 34, oy + 3 + 4 * i, 90)
    reihe1 = ["c_vm", "c_vm_hf", "c_avdd", "c_bk", "c_vref", "c_soa", "c_sob"]
    reihe2 = ["c_soc", "r_h1_pu", "r_h2_pu", "r_h3_pu", "c_h1", "c_h2", "c_h3"]
    for i, t in enumerate(reihe1):
        lay[f"{p}_{t}"] = g(ox + 48 + 7 * i, oy + 12, 0)
    for i, t in enumerate(reihe2):
        lay[f"{p}_{t}"] = g(ox + 48 + 7 * i, oy + 32, 0)
    lay[f"{p}_j"] = g(ox + 106, oy + 18, 0, "A")
    if hall_jumper:
        lay[f"{p}_jp_hall"] = g(ox + 98, oy + 40, 0)
    return lay


CHANNELS = [(1, "M1 Mähmotor (Stecker 2x5)"), (2, "M2 Rad links (Stecker 2x4)"),
            (3, "M3 Rad rechts (Stecker 2x4)")]
CH_Y = {1: 8, 2: 57, 3: 106}

LAYOUT = {
    # Akku, Sicherung, Verpolschutz, TVS, Pufferelko (oben rechts)
    "j_bat":       g(126, 16, 0, "A"),
    "fuse":        g(142, 16, 90),
    "q_rev":       g(156, 16, 0),
    "z_rev":       g(170, 16, 0),
    "r_rev_gate":  g(182, 16, 0),
    "tvs":         g(190, 16, 270),
    "c_bulk":      g(197, 16, 0),
    # 3,3 V
    "c_3v3_in":    g(124, 34, 0),
    "c_3v3_in_hf": g(130, 34, 0),
    "u_3v3":       g(144, 34, 0, "A"),
    "c_3v3_bst":   g(164, 33, 90),
    "l_3v3":       g(182, 35, 90),
    "c_3v3_out1":  g(192, 36, 0),
    "c_3v3_out2":  g(198, 36, 0),
    # Akku-Messung
    "r_vbat_hi":   g(124, 52, 0),
    "r_vbat_lo":   g(131, 52, 0),
    "c_vbat":      g(137, 52, 0),
    "r_ntc_pu":    g(146, 52, 0),
    "c_ntc":       g(152, 52, 0),
    "r_id_pu":     g(161, 52, 0),
    "c_id":        g(167, 52, 0),
    # Mikrocontroller
    "mcu":         g(176, 90, 0, "LT"),
    "c_vdd1":      g(150, 126, 0),
    "c_vdd2":      g(156, 126, 0),
    "c_vdd3":      g(162, 126, 0),
    "c_vdd4":      g(168, 126, 0),
    "c_vdd_bulk":  g(174, 126, 0),
    "c_vdda":      g(180, 126, 0),
    "c_vdda_hf":   g(186, 126, 0),
    "c_nrst":      g(194, 126, 0),
    "r_boot0":     g(202, 126, 0),
    # Anschlüsse und LED (rechts vom Mikrocontroller)
    "j_swd":       g(218, 74, 0),
    "j_uart":      g(218, 88, 0),
    "j_ext":       g(218, 104, 0),
    "r_led":       g(204, 116, 90),
    "led":         g(212, 116, 180),
    # Treibersignale und Not-Aus (unten)
    "r_en_pd":     g(150, 146, 0),
    "r_nsleep_pd": g(158, 146, 0),
    "r_drvoff_pd": g(166, 146, 0),
    "sw_stop":     g(182, 141, 0),
    "j_stop":      g(198, 141, 0),
    "d_drvoff":    g(214, 141, 0),
}
for _n, _ in CHANNELS:
    LAYOUT.update(channel_layout(_n, 4, CH_Y[_n]))


def _note(x, y, text, size=2):
    return (*g(x, y), text, size)


NOTES = [
    *(_note(5, CH_Y[n] - 1, f"Motorkanal {t}: DRV8316CT") for n, t in CHANNELS),
    _note(120, 6, "Akku 5S (15-21 V): Sicherung, Verpolschutz, TVS"),
    _note(120, 25, "3,3 V für den Mikrocontroller (AP63203WU)"),
    _note(120, 43, "Akku: Spannung, NTC, Kennwiderstand"),
    _note(146, 63, "STM32G474RET6 (FOC für alle drei Motoren)"),
    _note(146, 116, "Abblockkondensatoren, Reset, BOOT0"),
    _note(146, 136, "Treiber-Freigabe und Not-Aus"),
    _note(146, 156, "Not-Aus zieht DRVOFF aller Treiber auf 3,3 V, unabhängig von der Firmware.\n"
                    "Der Mikrocontroller kann über D3 zusätzlich abschalten, aber nicht einschalten.", 1.27),
    _note(205, 63, "SWD, UART, Erweiterung"),
]


if __name__ == "__main__":
    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    build()
    ERC()
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    generate_netlist(file_=str(out / "testplatine.net"))
    print(f"Netzliste: {out / 'testplatine.net'}")

    KICAD_DIR.mkdir(exist_ok=True)
    write_lib_tables(KICAD_DIR)
    if write_project_file(KICAD_DIR, "testplatine"):
        print("KiCad-Projekt angelegt: kicad/testplatine.kicad_pro")
    sch = KICAD_DIR / "testplatine.kicad_sch"
    write_schematic(builtins.default_circuit, LAYOUT, NOTES, sch, "testplatine",
                    title="minimo – Testplatine Motoransteuerung", paper="A2",
                    source="testplatine.py")
    print("Schaltplan: kicad/testplatine.kicad_sch")
    result = verify_with_kicad(builtins.default_circuit, sch)
    if result is None:
        print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden)")
    elif result:
        print("Gegenprobe mit KiCad: testplatine stimmt")
    else:
        raise SystemExit("FEHLER: testplatine – Schaltplan weicht von der Schaltung ab!")
