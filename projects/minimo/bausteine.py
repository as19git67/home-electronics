"""
minimo – gemeinsame Schaltungsbausteine (SKiDL)
===============================================

Bausteine, die hauptplatine.py und navplatine.py verwenden. Entstanden aus
der Testplatine (Tischaufbau), die durch die Hauptplatine überholt ist.

- Akku 5S (15-21 V): Sicherung, Verpolschutz (P-FET), TVS, Pufferelko,
  Spannungsteiler, NTC- und Kennwiderstand-Eingang (power_input, battery_sense)
- 3,3 V: AP63200WU (Buck, Teiler auf 3,3 V) (logic_supply)
- Motorkanal: TI DRV8316CT (VQFN-40), 3x-PWM-Modus, drei integrierte
  Strommessverstärker; der eingebaute Buck (5,0 V) versorgt die Hall-Sensoren
  des jeweiligen Motors (motor_channel)
- Schaltplan-Raster g(), Anordnung der Motorkanäle und des Akkuteils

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
    POWER, SKIDL, TEMPLATE, Net, Part, Pin,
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
FP_L_5050 = "Inductor_SMD:L_Taiyo-Yuden_NR-50xx"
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

    # TVS: Sperrspannung 22 V (> 21 V Ladeschluss), Klemmung < 40 V (DRV8316 abs. max.).
    # Bidirektional (SMBJ22CA, Preferred bei JLCPCB): sitzt hinter dem Verpolschutz,
    # VBAT wird nie negativ, die Kennwerte in Sperrrichtung sind gleich wie beim SMBJ22A.
    tvs = Part("Device", "D_TVS", tag="tvs", value="SMBJ22CA",
               footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += vbat, gnd
    elko = Part("Device", "C_Polarized", tag="c_bulk", value="470uF 35V",
                footprint=FP_ELKO)
    elko[1, 2] += vbat, gnd


def logic_supply(vbat, v3v3, gnd, en=None):
    """AP63200WU: 3,8-32 V Eingang, 3,3 V über Teiler, bis 2 A (gebraucht < 100 mA).
    Gleiche Pinbelegung wie der AP63203WU (der nicht lieferbar war)."""
    u = Part("Regulator_Switching", "AP63200WU", tag="u_3v3", value="AP63200WU",
             footprint="Package_TO_SOT_SMD:TSOT-23-6")
    sw, bst = Net("BUCK3V3_SW"), Net("BUCK3V3_BST")
    u["IN"] += vbat
    u["EN"] += vbat if en is None else en
    u["GND"] += gnd
    u["SW"] += sw
    u["BST"] += bst
    fb = Net("BUCK3V3_FB")
    u["FB"] += fb
    # Datenblatt DS41326 (AP63200, 500 kHz): Vout = 0,8 V x (1 + R1/R2) = 3,31 V
    # (160k Preferred, 51k Basic bei JLCPCB; früher 196k/62k)
    res("r_3v3_fb1", "160k")[1, 2] += v3v3, fb
    res("r_3v3_fb2", "51k")[1, 2] += fb, gnd
    cap("c_3v3_ff", "100pF")[1, 2] += v3v3, fb         # C4 laut Datenblatt-Beispiel
    cap("c_3v3_in", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap("c_3v3_in_hf", "100nF 50V")[1, 2] += vbat, gnd
    cap("c_3v3_bst", "100nF")[1, 2] += bst, sw
    # Datenblatt DS41326 Tabelle 1: AP63200 bei 3,3 V: L 6,8 µH, C1 10 µF,
    # C2 2 x 22 µF, C3 100 nF, C4 100 pF (AP63203 mit 1,1 MHz: 3,9 µH)
    lbuck = Part("Device", "L", tag="l_3v3", value="6.8uH Isat>=2.7A", footprint=FP_L_5050)
    lbuck[1, 2] += sw, v3v3
    cap("c_3v3_out1", "22uF 6.3V")[1, 2] += v3v3, gnd
    cap("c_3v3_out2", "22uF 6.3V")[1, 2] += v3v3, gnd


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
    # C_FLY: Nennspannung mind. 2x Pinspannung (CPH bis etwa VM + 5 V) -> 100 V
    cap(f"{p}_c_fly", "47nF 50V X7R")[1, 2] += cph, cpl
    cap(f"{p}_c_avdd", "1uF 10V X7R")[1, 2] += avdd, gnd
    cap(f"{p}_c_vm", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    # Datenblatt Tabelle 6-1: je VM-Pin 100 nF (drei VM-Pins) plus Elko/Bulk
    for i in ("", "2", "3"):
        cap(f"{p}_c_vm_hf{i}", "100nF 50V")[1, 2] += vbat, gnd

    # Eingebauter Buck, 5,0 V (VSEL offen): versorgt die Hall-Sensoren
    v5_hall, sw_bk = Net(f"M{n}_5V_HALL"), Net(f"M{n}_SW_BK")
    v5_hall.drive = POWER
    u["SW_BK"] += sw_bk
    u["FB_BK"] += v5_hall
    u["VSEL_BK"] += NC
    l_bk = Part("Device", "L", tag=f"{p}_l_bk", value="47uH", footprint=FP_L_4040)
    l_bk[1, 2] += sw_bk, v5_hall
    # Datenblatt: alle Buck-Kennwerte gelten mit C_BK = 22 µF
    cap(f"{p}_c_bk", "22uF 10V X5R")[1, 2] += v5_hall, gnd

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
    # VREF darf nicht über AVDD liegen (AVDD 3,1-3,465 V): VREF an AVDD
    u["VREF"] += avdd
    cap(f"{p}_c_vref", "100nF")[1, 2] += avdd, gnd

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
    for i, t in enumerate(["c_vm_hf2", "c_vm_hf3"]):
        lay[f"{p}_{t}"] = g(ox + 48 + 7 * i, oy + 42, 0)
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
    "r_3v3_fb1":   g(186, 43, 0),
    "r_3v3_fb2":   g(192, 43, 0),
    "c_3v3_ff":    g(198, 43, 0),
    # Akku-Messung
    "r_vbat_hi":   g(124, 52, 0),
    "r_vbat_lo":   g(131, 52, 0),
    "c_vbat":      g(137, 52, 0),
    "r_ntc_pu":    g(146, 52, 0),
    "c_ntc":       g(152, 52, 0),
    "r_id_pu":     g(161, 52, 0),
    "c_id":        g(167, 52, 0),
}
