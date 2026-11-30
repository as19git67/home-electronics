"""
minimo – Hauptplatine (SKiDL)
=============================

Ersetzt die Originalplatine (Kontur siehe kontur.py) und trägt alles, was der
Mäher mit OpenMower braucht. Nur der ZED-F9P sitzt auf der eigenen
Nav-Platine (Kabel Micro-Fit 2x2), der Raspberry Pi steckt kopfüber auf der
40-poligen Buchse. Konzept und Begründungen: docs/hauptplatine.md.

Blöcke:
- Akku 5S (15-21 V): Sicherung, Verpolschutz, TVS, Messung von Spannung,
  NTC und Kennwiderstand (wie Testplatine)
- Ladekontakte (Station 28,4 V): TVS, Verpolschutz, Spannungsmessung
- Lader TI BQ25756 (Buck-Boost, 4,2-70 V Eingang, externe FETs): ohne
  Firmware lauffähig (Ladeschluss per FB-Teiler 20,66 V, Ladestrom per
  ICHG-Widerstand 1,5 A, Eingangsstrom per ILIM 2 A), per I2C einstellbar
  und auslesbar (ADC für Eingangs-/Akkustrom und -spannung)
- 3,3 V dauernd (AP63203WU) für Mikrocontroller und Sensoren
- 5,1 V / 4 A (LMR33640) für Pi und Nav-Platine, standardmäßig an,
  der Mikrocontroller kann sie abschalten (Pi nach dem Herunterfahren)
- STM32G474VET6 (LQFP-100): FOC für drei Motoren, Sicherheit, Lader, IMU
- 3x DRV8316CT: Motorkanäle unverändert von der Testplatine
- IMU LSM6DS3TR-C an SPI4 (wie OpenMower v2), nahe der Radachse platzieren
- Hall-Schalter: Stopptaste (hart auf DRVOFF) und vier Säulen (Anheben/Stoß)
- Regensensor-Eingang, Summer, USB-C (Entwicklung am Desktop), SWD
- 40-polige Buchse für Raspberry Pi 4/5 (kopfüber): UART0 zur Nav-Platine,
  UART zum STM32, SWD und Reset des STM32, Shutdown-Signale

Pinbelegung STM32G474VET6 (LQFP-100), Motorpins wie Testplatine:
    M1 Mähmotor     TIM1  PA8  PA9  PA10   TIM2 PA15 PB3  PB10   PC0  PC1  PB1
    M2 Rad links    TIM8  PB6  PC7  PB9    TIM3 PB4  PB5  PB0    PC3  PA7  PB13
    M3 Rad rechts   TIM20 PB2  PC2  PC8    TIM5 PA0  PA1  PA2    PA3  PA6  PB12
    (MP2759-Variante: Pinsätze und Phasen getauscht, siehe docs/pinbelegung-mp2759.md)
    Akku: Spannung PB14, NTC PB15, Kennung PB11; Ladekontakte PD13 (ADC3_IN10)
    Treiber: EN PB7, nSLEEP PC10, DRVOFF setzen PC11, lesen PD0,
             nFAULT PC12/PD2/PC13
    Lader: I2C2 SCL PC4 / SDA PF0, INT PD1, PG PD3, STAT1 PD4, STAT2 PD7, CE PD10
    IMU: SPI4 SCK PE12, MISO PE13, MOSI PE14, CS PE11, INT1 PE7, INT2 PE9
    Pi: USART1 TX PE0 / RX PE1, 5V-Abschaltung PD14, 5V-PG PE15,
        Shutdown-Anforderung PD15, Pi läuft PD9
    Hall: Stopp PE2, Säulen PE3..PE6; Regen PE10 (ADC3_IN14); Summer PD12 (TIM4_CH1)
    USB PA11/PA12, VBUS-Erkennung PE8; SWD PA13/PA14; BOOT0 PB8; LED PF1
    Frei (Erweiterung): PA4 PA5 PC5 PC6 PC9 PD5 PD6 PD11

Unterschiede zur Testplatine (außer den neuen Blöcken): LQFP-100 statt -64,
UART zum Pi auf USART1 (PE0/PE1), weil PC4/PF0 jetzt den I2C des Laders
tragen; DRVOFF wird auf PD0 zurückgelesen.

Aufruf:
    uv run hauptplatine.py   -> ERC, Netzliste, kicad/hauptplatine.kicad_sch
    uv run hauptplatine.py --mp2759   -> Testvariante mit Lader MP2759A statt
        BQ25756, kicad/hauptplatine_mp2759.kicad_sch (docs/lader-mp2759.md)
Noch kein Layout.
"""

import builtins
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import testplatine as tp  # noqa: E402  (setzt Pfade und KiCad-Symbolverzeichnis)
from skidl import ERC, POWER, SKIDL, TEMPLATE, Net, Part, Pin, generate_netlist  # noqa: E402

NC = builtins.NC
res, cap, g = tp.res, tp.cap, tp.g
FP_C1210, FP_ELKO = tp.FP_C1210, tp.FP_ELKO
FP_R2512 = "Resistor_SMD:R_2512_6332Metric"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
FP_L_7028 = "Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm"
# Footprints, die es in KiCad nicht gibt: kommen mit dem Layout in
# lib/kicad/esp-hardware.pretty (siehe docs/hauptplatine.md, offene Punkte)
FP_BQ = "esp-hardware:Texas_RRV0036A_VQFN-36-1EP_5x6mm_P0.5mm"
FP_LADEKONTAKT = "esp-hardware:Minimo_Ladekontakt_Langloch_1.4x4mm"
FP_MP2759 = "esp-hardware:MPS_FCQFN-19_3x3mm_P0.4mm"
FP_SHUNT_2512 = "Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm"
FP_SHUNT_1206 = "Resistor_SMD:R_Shunt_Ohmite_LVK12"

# Variante: Standard BQ25756 (kicad/hauptplatine.*); mit --mp2759 der Lader
# MP2759A (nur Buck) als Testvariante in kicad/hauptplatine_mp2759.*
MP2759 = "--mp2759" in sys.argv or os.environ.get("MINIMO_LADER") == "mp2759"
NAME = "hauptplatine_mp2759" if MP2759 else "hauptplatine"

# Testvariante: alle Passiven (bisher 0805) und die LED in 0603, damit an den
# IC-Pins mehr Platz zum Routen bleibt
FP_LED = "LED_SMD:LED_0603_1608Metric" if MP2759 else "LED_SMD:LED_0805_2012Metric"
if MP2759:
    _FP_R603, _FP_C603 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
    tp.R.footprint = _FP_R603
    _cap0805 = tp.cap

    def _cap0603(tag, value, footprint=tp.FP_C):
        return _cap0805(tag, value, _FP_C603 if footprint == tp.FP_C else footprint)

    tp.cap = _cap0603
    res, cap = tp.res, tp.cap


# ---------------------------------------------------------------------------
# TI BQ25756 (RRV, VQFN-36) – kein KiCad-Symbol. Pins laut Datenblatt SLUSEN5,
# Tabelle 4-1. Pad 37 = Thermal-Pad (PGND).
# ---------------------------------------------------------------------------
_BQ_PINS = [
    ("1", "SCL", "INPUT"), ("2", "SDA", "BIDIR"), ("3", "~{INT}", "OPENCOLL"),
    ("4", "STAT1", "OPENCOLL"), ("5", "STAT2", "OPENCOLL"), ("6", "~{PG}", "OPENCOLL"),
    ("7", "~{CE}", "INPUT"), ("8", "TS", "INPUT"), ("9", "ICHG", "PASSIVE"),
    ("10", "ILIM_HIZ", "PASSIVE"), ("11", "FBG", "PASSIVE"), ("12", "FB", "INPUT"),
    ("13", "SRN", "INPUT"), ("14", "SRP", "INPUT"), ("15", "NC", "NOCONNECT"),
    ("16", "NC", "NOCONNECT"), ("17", "PGND", "PWRIN"), ("18", "SW2", "PASSIVE"),
    ("19", "HIDRV2", "OUTPUT"), ("20", "BTST2", "PASSIVE"), ("21", "LODRV2", "OUTPUT"),
    ("22", "PGND", "PWRIN"), ("23", "DRV_SUP", "PWRIN"), ("24", "REGN", "PWROUT"),
    ("25", "LODRV1", "OUTPUT"), ("26", "BTST1", "PASSIVE"), ("27", "HIDRV1", "OUTPUT"),
    ("28", "SW1", "PASSIVE"), ("29", "ACN", "INPUT"), ("30", "ACP", "INPUT"),
    ("31", "NC", "NOCONNECT"), ("32", "VAC", "PWRIN"), ("33", "VAC", "PWRIN"),
    ("34", "ACUV", "INPUT"), ("35", "ACOV", "INPUT"), ("36", "FSW_SYNC", "PASSIVE"),
    ("37", "EP", "PWRIN"),
]
BQ25756 = Part(
    name="BQ25756", tool=SKIDL, dest=TEMPLATE, ref_prefix="U", footprint=FP_BQ,
    pins=[Pin(num=n, name=nm, func=getattr(Pin.types, f)) for n, nm, f in _BQ_PINS],
)
BQ25756.sym_sides = {
    "left": ["32", "33", "30", "29", "34", "35", "1", "2", "3", "4", "5", "6", "7",
             "8", "9", "10", "36", "15", "16", "31"],
    "right": ["27", "26", "28", "25", "21", "18", "20", "19", "14", "13", "12", "11",
              "24", "23"],
    "bottom": ["17", "22", "37"],
}


def nfet(tag, d, g_, s, value="CSD18563Q5A"):
    """N-FET 60 V, 5,7 mΩ (SON 5x6) für die Leistungsstufe des Laders."""
    q = Part("Transistor_FET", "CSD18563Q5A", tag=tag, value=value,
             footprint="Package_TO_SOT_SMD:TDSON-8-1")
    q["G"] += g_
    for pin in q["S"]:
        pin += s
    for pin in q["D"]:
        pin += d
    return q


# ---------------------------------------------------------------------------
# Ladekontakte und Lader
# ---------------------------------------------------------------------------
def dock_input(gnd, dock_in, dock_sense):
    """Zwei Ladekontakte (Kontaktplatte des Originals) -> TVS -> Verpolschutz."""
    raw = Net("DOCK_RAW")
    raw.drive = POWER
    for tag, net, label in (("j_dock_p", raw, "Ladekontakt +"), ("j_dock_n", gnd, "Ladekontakt -")):
        j = Part("Connector_Generic", "Conn_01x01", tag=tag, value=label, footprint=FP_LADEKONTAKT)
        j[1] += net
    # Station: 28,4 V Leerlauf. SMBJ33CA (bidirektional, Station verpolt
    # angedockt wäre sonst ein Kurzschluss): Sperrspannung 33 V, Klemmung 53 V
    # (BQ25756 abs. max. 85 V)
    # MP2759A (Variante) verträgt nur 45 V abs. max.: SMBJ28CA, Sperrspannung
    # 28 V, Durchbruch ab 31,1 V, Klemmung 45,4 V erst beim vollen Pulsstrom
    # (Station: kurzes Kabel, kleine Energie; Lader schaltet ab 36 V ab)
    Part("Device", "D_TVS", tag="tvs_dock",
         value="SMBJ28CA (bidirektional)" if MP2759 else "SMBJ33CA (bidirektional)",
         footprint="Diode_SMD:D_SMB")[1, 2] += raw, gnd
    # Verpolschutz: P-FET -60 V, Gate über 47k an GND, Zener begrenzt Ugs
    q = Part("Transistor_FET", "Q_PMOS_GDS", tag="q_dock", value="SQD50P06-15L (-60 V)",
             footprint="Package_TO_SOT_SMD:TO-252-2")
    gate = Net("DOCK_GATE")
    q["D"] += raw
    q["S"] += dock_in
    q["G"] += gate
    z = Part("Device", "D_Zener", tag="z_dock", value="BZT52C12",
             footprint="Diode_SMD:D_SOD-123")
    z["K"] += dock_in
    z["A"] += gate
    res("r_dock_gate", "47k")[1, 2] += gate, gnd
    # Spannung der Station: 100k/10k -> 28,4 V = 2,58 V, Messbereich bis 36 V
    res("r_dock_hi", "100k")[1, 2] += dock_in, dock_sense
    res("r_dock_lo", "10k")[1, 2] += dock_sense, gnd
    cap("c_dock_sense", "100nF")[1, 2] += dock_sense, gnd


def charger(gnd, v3v3, dock_in, vbat, bat_prot, ctl):
    """
    BQ25756, Buck-Boost mit vier externen N-FETs. Lädt den Akku über den
    5-mΩ-Shunt zwischen Systemschiene (VBAT, SRP) und Akku (BAT_PROT, SRN):
    Der Lader regelt so den echten Akkustrom, auch wenn Pi und Mikrocontroller
    gleichzeitig aus der Systemschiene versorgt werden.
    """
    u = BQ25756(tag="u_chg", value="BQ25756RRVR")
    for nm in ("PGND", "EP"):
        for pin in u[nm]:
            pin += gnd
    for pin in u["NC"]:
        pin += NC

    # Eingang: VAC vor dem Eingangsshunt, ACP/ACN mit RC-Filter (Checkliste)
    vin = Net("CHG_VIN")
    for pin in u["VAC"]:
        pin += dock_in
    cap("chg_c_vac", "1uF 100V")[1, 2] += dock_in, gnd
    r_ac = Part("Device", "R", tag="chg_r_ac", value="5m 1W", footprint=FP_R2512)
    r_ac[1, 2] += dock_in, vin
    acp, acn = Net("CHG_ACP"), Net("CHG_ACN")
    res("chg_r_acp", "10")[1, 2] += dock_in, acp
    res("chg_r_acn", "10")[1, 2] += vin, acn
    cap("chg_c_acp", "100nF 100V")[1, 2] += acp, gnd
    cap("chg_c_acn", "100nF 100V")[1, 2] += acn, gnd
    cap("chg_c_acd", "470nF 100V")[1, 2] += acp, acn
    u["ACP"] += acp
    u["ACN"] += acn

    # ACUV/ACOV: 261k / 10,7k / 10k -> Unterspannung 15,0 V, Überspannung 33,8 V
    acuv, acov = Net("CHG_ACUV"), Net("CHG_ACOV")
    res("chg_r_uv1", "261k")[1, 2] += dock_in, acuv
    res("chg_r_uv2", "10.7k")[1, 2] += acuv, acov
    res("chg_r_uv3", "10k")[1, 2] += acov, gnd
    u["ACUV"] += acuv
    u["ACOV"] += acov

    # Leistungsstufe: Q1/Q2 Buck-Halbbrücke am Eingang, Q3/Q4 Boost-Halbbrücke
    sw1, sw2 = Net("CHG_SW1"), Net("CHG_SW2")
    hd1, ld1, hd2, ld2 = (Net(f"CHG_{n}") for n in ("HIDRV1", "LODRV1", "HIDRV2", "LODRV2"))
    bt1, bt2 = Net("CHG_BTST1"), Net("CHG_BTST2")
    u["SW1"] += sw1
    u["SW2"] += sw2
    u["HIDRV1"] += hd1
    u["LODRV1"] += ld1
    u["HIDRV2"] += hd2
    u["LODRV2"] += ld2
    u["BTST1"] += bt1
    u["BTST2"] += bt2
    nfet("chg_q1", vin, hd1, sw1)
    nfet("chg_q2", sw1, ld1, gnd)
    nfet("chg_q3", sw2, ld2, gnd)
    nfet("chg_q4", vbat, hd2, sw2)
    Part("Device", "L", tag="chg_l", value="10uH Isat>5A",
         footprint=FP_L_7028)[1, 2] += sw1, sw2
    cap("chg_c_bt1", "100nF 25V")[1, 2] += bt1, sw1
    cap("chg_c_bt2", "100nF 25V")[1, 2] += bt2, sw2
    regn = Net("CHG_REGN")
    regn.drive = POWER
    u["REGN"] += regn
    u["DRV_SUP"] += regn
    for i, b in ((1, bt1), (2, bt2)):
        d = Part("Device", "D_Schottky", tag=f"chg_d_bt{i}", value="BAT54 / SOD-123",
                 footprint="Diode_SMD:D_SOD-123")
        d["A"] += regn
        d["K"] += b
    # REGN und DRV_SUP liegen am selben Netz: ein 10-µF-Kondensator statt 2x 4,7 µF
    cap("chg_c_regn", "10uF 16V")[1, 2] += regn, gnd
    for i in (1, 2):
        cap(f"chg_c_in{i}", "10uF 50V", FP_C1210)[1, 2] += vin, gnd
        cap(f"chg_c_out{i}", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap("chg_c_in_hf", "100nF 100V")[1, 2] += vin, gnd
    cap("chg_c_out_hf", "100nF 50V")[1, 2] += vbat, gnd

    # Akkustrom: 5 mΩ (fest laut Datenblatt) zwischen Systemschiene und Akku
    r_bat = Part("Device", "R", tag="chg_r_bat", value="5m 1W", footprint=FP_R2512)
    r_bat[1, 2] += vbat, bat_prot
    srp, srn = Net("CHG_SRP"), Net("CHG_SRN")
    res("chg_r_srp", "10")[1, 2] += vbat, srp
    res("chg_r_srn", "10")[1, 2] += bat_prot, srn
    cap("chg_c_srp", "100nF 50V")[1, 2] += srp, gnd
    cap("chg_c_srn", "100nF 50V")[1, 2] += srn, gnd
    cap("chg_c_srd", "470nF 50V")[1, 2] += srp, srn
    u["SRP"] += srp
    u["SRN"] += srn

    # Ladeschluss: 249k / 20k an FB/FBG -> 1,536 V x 13,45 = 20,66 V (4,13 V/Zelle);
    # per I2C (VFB_REG 1,504-1,566 V) zwischen 20,2 und 21,05 V einstellbar
    fb, fbg = Net("CHG_FB"), Net("CHG_FBG")
    res("chg_r_fb1", "249k")[1, 2] += bat_prot, fb
    res("chg_r_fb2", "20k")[1, 2] += fb, fbg
    u["FB"] += fb
    u["FBG"] += fbg

    # Ladestrom: K = 50 A·kΩ -> 1,8k + 31,6k = 33,4k -> 1,50 A (Vorladen 0,3 A,
    # Abschaltung 0,15 A). Eingangsstrom: K = 20 A·kΩ bei 5 mΩ -> 1,8k + 8,2k
    # = 10k -> 2,0 A. RC-Filter laut Checkliste (R > 5k).
    for nm, r_set, tag in (("ICHG", "31.6k", "ichg"), ("ILIM_HIZ", "8.2k", "ilim")):
        pin_net, node = Net(f"CHG_{tag.upper()}"), Net(f"CHG_{tag.upper()}_SET")
        u[nm] += pin_net
        res(f"chg_r_{tag}_f", "1.8k")[1, 2] += pin_net, node
        res(f"chg_r_{tag}", r_set)[1, 2] += node, gnd
        cap(f"chg_c_{tag}", "100nF")[1, 2] += node, gnd
    # Schaltfrequenz 400 kHz (Tabelle 6-2: 66,67k)
    fsw = Net("CHG_FSW")
    u["FSW_SYNC"] += fsw
    res("chg_r_fsw", "66.5k")[1, 2] += fsw, gnd

    # TS fest auf 50 % REGN (normaler Temperaturbereich). Der Akku-NTC geht an
    # den Mikrocontroller, der bei Über-/Untertemperatur per CE abschaltet.
    ts = Net("CHG_TS")
    u["TS"] += ts
    res("chg_r_ts1", "10k")[1, 2] += regn, ts
    res("chg_r_ts2", "10k")[1, 2] += ts, gnd

    # Steuerung: CE über 10k auf GND -> lädt auch ohne Firmware (leerer Akku,
    # Mikrocontroller aus); der Mikrocontroller sperrt mit High.
    u["~{CE}"] += ctl["ce"]
    res("chg_r_ce", "10k")[1, 2] += ctl["ce"], gnd
    u["SCL"] += ctl["scl"]
    u["SDA"] += ctl["sda"]
    res("chg_r_scl", "4.7k")[1, 2] += v3v3, ctl["scl"]
    res("chg_r_sda", "4.7k")[1, 2] += v3v3, ctl["sda"]
    # Open-Drain-Ausgänge ~INT, ~PG, STAT1/2: Pull-ups übernimmt der Mikrocontroller
    # (interner Pull-up der Eingänge, siehe docs/hauptplatine.md)
    for nm, key in (("~{INT}", "int"), ("~{PG}", "pg"), ("STAT1", "stat1"), ("STAT2", "stat2")):
        u[nm] += ctl[key]


# ---------------------------------------------------------------------------
# Testvariante: MPS MP2759A (QFN-19 3x3, nur Buck, FETs integriert) – kein
# KiCad-Symbol. Pins laut Datenblatt MP2759A Rev. 1.0 (Pin-Tabelle).
# ---------------------------------------------------------------------------
_MP_PINS = [
    ("1", "IN", "PWRIN"), ("2", "PMID", "PASSIVE"), ("3", "SW", "PASSIVE"),
    ("4", "BST", "PASSIVE"), ("5", "PGND", "PWRIN"), ("6", "PGND", "PWRIN"),
    ("7", "PGND", "PWRIN"), ("8", "STAT", "OPENCOLL"), ("9", "~{ACOK}", "OPENCOLL"),
    ("10", "CELL", "PASSIVE"), ("11", "VB", "PASSIVE"), ("12", "NTC", "INPUT"),
    ("13", "ILIM", "PASSIVE"), ("14", "BATT", "INPUT"), ("15", "CSP", "INPUT"),
    ("16", "AGND", "PWRIN"), ("17", "VCC", "PWROUT"), ("18", "ISET", "PASSIVE"),
    ("19", "VLIM", "INPUT"),
]
MP2759A = Part(
    name="MP2759A", tool=SKIDL, dest=TEMPLATE, ref_prefix="U", footprint=FP_MP2759,
    pins=[Pin(num=n, name=nm, func=getattr(Pin.types, f)) for n, nm, f in _MP_PINS],
)
MP2759A.sym_sides = {
    "left": ["1", "19", "9", "8", "10", "11", "13", "18", "12"],
    "right": ["2", "4", "3", "15", "14", "17"],
    "bottom": ["5", "6", "7", "16"],
}


def charger_mp2759(gnd, v3v3, dock_in, vbat, bat_prot, ctl):
    """
    MP2759A (Buck) lädt aus den Ladekontakten über RSNS 20 mΩ in die
    Systemschiene VBAT. Das System bleibt am Akku (kein Power-Path des
    Datenblatts). Werte: 5S, 4,15 V/Zelle (20,75 V), 1,2 A, Eingang 1 A (Netzteil
    der Station 28 V / 1 A),
    Eingangsspannung gehalten ab 23 V. Weil der Lader Akku- und Systemstrom
    zusammen misst, beendet die Firmware das Laden über den Akkustrom
    (INA181 am 5-mΩ-Shunt zwischen VBAT und BAT_PROT) und zieht dazu VLIM
    über einen N-FET nach GND (wie ~CE beim BQ25756: High = aus).
    """
    u = MP2759A(tag="u_chg", value="MP2759AGQ")
    for pin in u["PGND"]:
        pin += gnd
    u["AGND"] += gnd
    u["IN"] += dock_in
    # Eingang: 1 µF keramisch + Elko >= 47 µF (Datenblatt: ab 20 V Pflicht,
    # dämpft das Einstecken), Schottky 2 A/40 V von IN nach PMID
    cap("chg_c_in", "1uF 50V", "Capacitor_SMD:C_1206_3216Metric")[1, 2] += dock_in, gnd
    Part("Device", "C_Polarized", tag="chg_c_in_bulk", value="47uF 50V",
         footprint="Capacitor_SMD:CP_Elec_6.3x7.7")[1, 2] += dock_in, gnd
    pmid, sw, bst, csp, vcc = (Net(f"CHG_{n}") for n in ("PMID", "SW", "BST", "CSP", "VCC"))
    lout, batt_s = Net("CHG_LOUT"), Net("CHG_BATT")
    vcc.drive = POWER
    u["PMID"] += pmid
    u["SW"] += sw
    u["BST"] += bst
    u["CSP"] += csp
    u["BATT"] += batt_s
    u["VCC"] += vcc
    d = Part("Device", "D_Schottky", tag="chg_d_pmid", value="B240A (2 A, 40 V)",
             footprint="Diode_SMD:D_SMA")
    d["A"] += dock_in
    d["K"] += pmid
    cap("chg_c_pmid", "2.2uF 50V", "Capacitor_SMD:C_1206_3216Metric")[1, 2] += pmid, gnd
    cap("chg_c_bst", "100nF 50V")[1, 2] += bst, sw
    Part("Device", "L", tag="chg_l", value="10uH Isat>5A", footprint=FP_L_7028)[1, 2] += sw, lout
    # RSNS mit Kelvin-Anschluss (4 Pads): Strom über 1/4, CSP/BATT messen an 2/3
    r_sns = Part("Device", "R_Shunt", tag="chg_r_sns", value="20m 1% (LVK12)",
                 footprint=FP_SHUNT_1206)
    r_sns[1, 2, 3, 4] += lout, csp, batt_s, vbat
    cap("chg_c_batt", "10uF 50V", "Capacitor_SMD:C_1206_3216Metric")[1, 2] += vbat, gnd
    cap("chg_c_vcc", "1uF")[1, 2] += vcc, gnd

    # Einstellung per Widerstand: CELL 165k = 5S, VB 64,9k = 4,15 V/Zelle (OTP
    # Standard), ISET 80,6k -> 96k/80,6k = 1,19 A, ILIM 88,7k -> 80k/88,7k = 0,90 A.
    # Das Netzteil der Station liefert nur 28 V / 1 A (28 VA): der Eingangsstrom
    # begrenzt, am Akku kommen bei 20 V rund 1,2 A an (minus Systemlast).
    for nm, tag, val in (("CELL", "cell", "165k"), ("VB", "vb", "64.9k"),
                         ("ISET", "iset", "80.6k"), ("ILIM", "ilim", "88.7k")):
        n = Net(f"CHG_{nm}")
        u[nm] += n
        res(f"chg_r_{tag}", val)[1, 2] += n, gnd
    # VLIM: 1,2 V x (1 + 182k/10k) = 23,0 V, darunter wird der Ladestrom
    # zurückgenommen; der FET zieht VLIM < 0,8 V -> Laden aus
    vlim = Net("CHG_VLIM")
    u["VLIM"] += vlim
    res("chg_r_vlim1", "182k")[1, 2] += dock_in, vlim
    res("chg_r_vlim2", "10k")[1, 2] += vlim, gnd
    q = Part("Transistor_FET", "Q_NMOS_GSD", tag="chg_q_off", value="2N7002",
             footprint=FP_SOT23)
    q["D"] += vlim
    q["S"] += gnd
    q["G"] += ctl["off"]
    res("chg_r_off_pd", "100k")[1, 2] += ctl["off"], gnd
    # NTC fest auf 50 % VCC (normaler Bereich); der Akku-NTC geht an den
    # Mikrocontroller, der bei Über-/Untertemperatur abschaltet
    ntc = Net("CHG_NTC")
    u["NTC"] += ntc
    res("chg_r_ntc1", "10k")[1, 2] += vcc, ntc
    res("chg_r_ntc2", "10k")[1, 2] += ntc, gnd
    # STAT, ~ACOK: Open-Drain, Pull-ups im Mikrocontroller
    u["STAT"] += ctl["stat"]
    u["~{ACOK}"] += ctl["acok"]

    # Akkustrom (beide Richtungen) am 5-mΩ-Shunt VBAT -> BAT_PROT: INA181A3
    # (Verstärkung 100, Gleichtakt bis 26 V), REF = 1,65 V -> 0 A = 1,65 V,
    # 10 mV/A x 100 ... ±3,3 A Messbereich
    # Shunt mit Kelvin-Anschluss (WSK2512, 4 Pads): Messleitungen getrennt
    r_bat = Part("Device", "R_Shunt", tag="chg_r_bat", value="5m 1W (WSK2512)",
                 footprint=FP_SHUNT_2512)
    sp, sn = Net("IBAT_SP"), Net("IBAT_SN")
    r_bat[1, 2, 3, 4] += vbat, sp, sn, bat_prot
    a = Part("Amplifier_Current", "INA181", tag="u_ibat", value="INA181A3",
             footprint="Package_TO_SOT_SMD:SOT-23-6")
    ref, out = Net("IBAT_REF"), Net("IBAT_OUT")
    a[3] += sp          # IN+
    a[4] += sn          # IN-
    a[6] += v3v3        # V+
    a[2] += gnd
    a[5] += ref
    a[1] += out
    cap("c_ibat", "100nF")[1, 2] += v3v3, gnd
    res("r_ibat_ref1", "10k")[1, 2] += v3v3, ref
    res("r_ibat_ref2", "10k")[1, 2] += ref, gnd
    res("r_ibat_f", "1k")[1, 2] += out, ctl["ibat"]
    cap("c_ibat_f", "100nF")[1, 2] += ctl["ibat"], gnd


# ---------------------------------------------------------------------------
# 5 V für Pi und Nav-Platine
# ---------------------------------------------------------------------------
def supply_5v(vbat, v5, v3v3, gnd, pwr_off, pg):
    """LMR33640ADDA, 400 kHz, 4 A. EN über Teiler an VBAT (an), der
    Mikrocontroller schaltet über einen N-FET ab (High = aus)."""
    u = Part("Regulator_Switching", "LMR33640ADDA", tag="u_5v", value="LMR33640ADDA")
    sw, bst, fb, en, vcc = (Net(f"BUCK5V_{n}") for n in ("SW", "BST", "FB", "EN", "VCC"))
    vcc.drive = POWER
    for pin in u["GND"]:
        pin += gnd
    u["VIN"] += vbat
    u["EN"] += en
    u["SW"] += sw
    u["BOOT"] += bst
    u["FB"] += fb
    u["VCC"] += vcc
    u["PG"] += pg
    res("r_5v_pg", "10k")[1, 2] += v3v3, pg
    res("r_5v_en_hi", "100k")[1, 2] += vbat, en      # 15 V -> 3,7 V, 21 V -> 5,2 V
    res("r_5v_en_lo", "33k")[1, 2] += en, gnd
    q = Part("Transistor_FET", "Q_NMOS_GSD", tag="q_5v_off", value="2N7002",
             footprint=FP_SOT23)
    q["D"] += en
    q["S"] += gnd
    q["G"] += pwr_off
    res("r_5v_off_pd", "100k")[1, 2] += pwr_off, gnd
    cap("c_5v_in1", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap("c_5v_in2", "10uF 50V", FP_C1210)[1, 2] += vbat, gnd
    cap("c_5v_in_hf", "100nF 50V")[1, 2] += vbat, gnd
    cap("c_5v_bst", "100nF")[1, 2] += bst, sw
    cap("c_5v_vcc", "1uF")[1, 2] += vcc, gnd
    Part("Device", "L", tag="l_5v", value="6.8uH Isat>6A", footprint=FP_L_7028)[1, 2] += sw, v5
    # FB: 1,0 V x (1 + 100k/24,3k) = 5,12 V (Reserve für Kabel und Steckverbinder)
    res("r_5v_fb1", "100k")[1, 2] += v5, fb
    res("r_5v_fb2", "24.3k")[1, 2] += fb, gnd
    for i in range(1, 4):
        cap(f"c_5v_out{i}", "22uF 10V", "Capacitor_SMD:C_1206_3216Metric")[1, 2] += v5, gnd
    Part("Device", "C_Polarized", tag="c_5v_bulk", value="220uF 10V",
         footprint="Capacitor_SMD:CP_Elec_6.3x7.7")[1, 2] += v5, gnd


# ---------------------------------------------------------------------------
# Raspberry Pi (kopfüber) und Nav-Platine
# ---------------------------------------------------------------------------
def pi_pad(n):
    """Pi-Pin -> Pad der Buchse. Der Pi steckt kopfüber (Bauteilseite nach
    unten) in der Buchse; der KiCad-Footprint PinSocket ist bereits für das
    Gegenstück von oben gezeichnet, Pi-Pin n liegt daher auf Pad n
    (geometrisch geprüft in tools/make_board.py)."""
    return n


def raspberry_pi(v5, gnd, s):
    j = Part("Connector_Generic", "Conn_02x20_Odd_Even", tag="j_pi",
             value="Raspberry Pi 4/5 (kopfüber)",
             footprint="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical")
    used = {}
    used[2] = used[4] = v5
    for n in (6, 9, 14, 20, 25, 30, 34, 39):
        used[n] = gnd
    # Pi-Pin -> (Netz am Pi, Netz auf der Platine, Serienwiderstand)
    links = {
        8: ("PI_GPIO14", s["nav_tx"], "33"),      # TXD0 -> F9P
        10: ("PI_GPIO15", s["nav_rx"], "33"),     # RXD0 <- F9P
        7: ("PI_GPIO4", s["mcu_rx"], "1k"),       # UART3 (Pi 4) / UART2 (Pi 5) TX -> STM32
        29: ("PI_GPIO5", s["mcu_tx"], "1k"),      # RX <- STM32
        # SWD, NRST, BOOT0: Pi treibt nur Eingänge des Mikrocontrollers, direkt verbunden
        # (Pi-Pins vor dem Start per config.txt auf Eingang ohne Pull: gpio=22-25=ip,np)
        18: ("PI_GPIO24", s["swclk"], None),      # SWD per OpenOCD (bcm2835gpio)
        22: ("PI_GPIO25", s["swdio"], None),
        16: ("PI_GPIO23", s["nrst"], None),
        15: ("PI_GPIO22", s["boot0"], None),
        31: ("PI_GPIO6", s["shutdown_req"], "1k"),   # gpio-shutdown: STM32 fordert an
        37: ("PI_GPIO26", s["pi_alive"], "1k"),      # gpio-poweroff: Pi ist unten
    }
    for n, (pin_name, net, r_val) in links.items():
        if r_val is None:
            used[n] = net
            continue
        pn = Net(pin_name)
        used[n] = pn
        res(f"r_pi_{n}", r_val)[1, 2] += pn, net
    for n in range(1, 41):
        j[pi_pad(n)] += used.get(n, NC)


def nav_connector(v5, gnd, nav_tx, nav_rx):
    """Kabel zur Nav-Platine, Belegung wie J9 der Wetterstation."""
    # MP2759-Variante: stehend, damit das Kabel im eingebauten Zustand von
    # oben steckbar ist (liegend zeigte die Öffnung zur Längsseite)
    fp = ("Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical" if MP2759
          else "Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal")
    j = Part("Connector_Generic", "Conn_02x02_Odd_Even", tag="j_nav", value="Nav-Platine",
             footprint=fp)
    v5_nav = Net("+5V_NAV")
    v5_nav.drive = POWER
    Part("Device", "Polyfuse", tag="f_nav", value="0.5A",
         footprint="Fuse:Fuse_1206_3216Metric")[1, 2] += v5, v5_nav
    j[1] += v5_nav
    j[2] += nav_tx
    j[3] += gnd
    j[4] += nav_rx
    cap("c_nav", "10uF 10V")[1, 2] += v5_nav, gnd


# ---------------------------------------------------------------------------
# Sensoren, Summer, USB
# ---------------------------------------------------------------------------
def imu(v3v3, gnd, s):
    """LSM6DS3TR-C (wie OpenMower v2), SPI 4-Draht. Pin-kompatibel zum
    KiCad-Symbol LSM6DS3. Nahe der Radachse platzieren, Lage auf der Platine
    in der Firmware als Achsenzuordnung hinterlegen."""
    u = Part("Sensor_Motion", "LSM6DS3", tag="u_imu", value="LSM6DS3TR-C")
    u["VDD"] += v3v3
    u["VDDIO"] += v3v3
    for pin in u["GND"]:
        pin += gnd
    u["CS"] += s["imu_cs"]
    u["SCL"] += s["imu_sck"]
    u["SDA"] += s["imu_mosi"]
    u["SDO/SA0"] += s["imu_miso"]
    u["INT1"] += s["imu_int1"]
    u["INT2"] += s["imu_int2"]
    u["SDX"] += gnd       # Hilfs-I2C unbenutzt: laut Datenblatt an GND
    u["SCX"] += gnd
    for pin in u["NC"]:
        pin += NC
    cap("c_imu_vdd", "100nF")[1, 2] += v3v3, gnd
    cap("c_imu_vddio", "100nF")[1, 2] += v3v3, gnd
    cap("c_imu_bulk", "1uF")[1, 2] += v3v3, gnd


def hall_switches(v3v3, gnd, outs):
    """AH1806 (omnipolar, 3,3 V, wenige µA). Ausgang Low, solange ein Magnet
    in der Nähe ist. Positionen wie die Sensoren der Originalplatine."""
    for key, net in outs.items():
        u = Part("Sensor_Magnetic", "AH1806-W", tag=f"u_hall_{key}", value="AH1806-W")
        u["VDD"] += v3v3
        u["GND"] += gnd
        u["OUTPUT"] += net
        res(f"r_hall_{key}", "100k")[1, 2] += v3v3, net
        cap(f"c_hall_{key}", "100nF")[1, 2] += v3v3, gnd


def stop_to_drvoff(v3v3, hall_stop, drvoff):
    """Stopptaste hart auf DRVOFF: Hall-Ausgang Low -> P-FET leitet ->
    DRVOFF High -> alle Endstufen aus, unabhängig von der Firmware."""
    q = Part("Transistor_FET", "Q_PMOS_GSD", tag="q_stop", value="AO3401A",
             footprint=FP_SOT23)
    q["S"] += v3v3
    q["G"] += hall_stop
    q["D"] += drvoff


def rain_buzzer(v3v3, gnd, rain, buzzer):
    j = Part("Connector_Generic", "Conn_01x02", tag="j_rain", value="Regensensor",
             footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical")
    j[1, 2] += rain, gnd
    res("r_rain_pu", "100k")[1, 2] += v3v3, rain
    cap("c_rain", "100nF")[1, 2] += rain, gnd
    bz_k = Net("BUZZER_K")
    bz = Part("Device", "Buzzer", tag="bz", value="Magnetsummer 3,6 V",
              footprint="Buzzer_Beeper:Buzzer_12x9.5RM7.6")
    bz[1] += v3v3   # Pin 1 = +
    bz[2] += bz_k
    d = Part("Device", "D_Schottky", tag="d_bz", value="BAT54 / SOD-123",
             footprint="Diode_SMD:D_SOD-123")
    d["K"] += v3v3
    d["A"] += bz_k
    q = Part("Transistor_FET", "Q_NMOS_GSD", tag="q_bz", value="2N7002", footprint=FP_SOT23)
    q["D"] += bz_k
    q["S"] += gnd
    q["G"] += buzzer
    res("r_bz_pd", "100k")[1, 2] += buzzer, gnd


def usb(gnd, dm, dp, vbus_sense):
    """USB-C nur als Device für die Entwicklung am Desktop (STM32 USB FS,
    HSI48 mit CRS). VBUS versorgt nichts, nur Erkennung."""
    j = Part("Connector", "USB_C_Receptacle_USB2.0_16P", tag="j_usb", value="USB-C",
             footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12")
    vbus = Net("USB_VBUS")
    vbus.drive = POWER
    for pin in j["VBUS"]:
        pin += vbus
    for pin in j["GND"]:
        pin += gnd
    j["SHIELD"] += gnd
    for pin in j["D+"]:
        pin += dp
    for pin in j["D-"]:
        pin += dm
    cc1, cc2 = Net("USB_CC1"), Net("USB_CC2")
    j["CC1"] += cc1
    j["CC2"] += cc2
    res("r_usb_cc1", "5.1k")[1, 2] += cc1, gnd
    res("r_usb_cc2", "5.1k")[1, 2] += cc2, gnd
    j["SBU1"] += NC
    j["SBU2"] += NC
    esd = Part("Power_Protection", "USBLC6-2SC6", tag="u_usb_esd", value="USBLC6-2SC6",
               footprint="Package_TO_SOT_SMD:SOT-23-6")
    for pin in esd["I/O1"]:
        pin += dp
    for pin in esd["I/O2"]:
        pin += dm
    esd["GND"] += gnd
    esd["VBUS"] += vbus
    # 5 V -> 3,3 V
    res("r_usb_vbus_hi", "10k")[1, 2] += vbus, vbus_sense
    res("r_usb_vbus_lo", "20k")[1, 2] += vbus_sense, gnd


# ---------------------------------------------------------------------------
# Ein/Aus: Taster der Folientastatur, Selbsthaltung über den Mikrocontroller
# ---------------------------------------------------------------------------
def power_switch(vbat, v3v3, gnd, en, pwr_hold, pwr_sense):
    """Power-Taster der Folientastatur (Pin 2 und 4 gegen Masse Pin 1: im Ruhezustand ca.
    11k, gedrückt ca. 0,5k, an der Originalplatine gemessen) schaltet über einen PNP den
    EN-Eingang des 3,3-V-Wandlers ein. 3,3k von VBAT auf die Taste: Ruhe 0,77 VBAT, gedrückt
    0,13 VBAT; die 8,2-V-Zenerdiode im Basispfad schaltet erst ab etwa 9 V Differenz, also
    nur beim Drücken. Sobald der Mikrocontroller läuft, hält er EN über PWR_HOLD (Diode) und
    liest den Taster über einen Teiler am Kollektor (hoch = gedrückt). Lässt er PWR_HOLD los
    und ist der Taster nicht gedrückt, zieht der 100k EN auf Low: der Wandler und alles
    dahinter sind aus."""
    # Folie: 17 mm breit, 16 Kontakte (2 außen unbelegt), Raster ca. 1,0 mm -> FFC 16-polig
    # (Platzhalter, Raster und Pinnummern noch zu bestätigen)
    j = Part("Connector_Generic", "Conn_01x16", tag="j_pwr", value="Folientastatur (FFC 16, 1,0 mm)",
             footprint="Connector_FFC-FPC:Molex_200528-0160_1x16-1MP_P1.00mm_Horizontal")
    btn = Net("PWR_BTN")
    for n in range(1, 17):
        j[n] += NC
    j[1] += gnd                 # quadratisches Pad = Masse
    raw = Net("PWR_RAW")
    j[2] += raw                 # Power-Taster (Pin 2 und 4 parallel)
    j[4] += raw
    # Entstörung des Folienkabels (Antenne): TVS 24 V und 10 nF direkt am Stecker, dahinter 100R
    Part("Device", "D_TVS", tag="d_pwr_tvs", value="24V TVS bidirektional SOD-323",
         footprint="Diode_SMD:D_SOD-323")[1, 2] += raw, gnd
    cap("c_pwr_f", "10nF 50V")[1, 2] += raw, gnd
    res("r_pwr_f", "100")[1, 2] += raw, btn
    Part("Device", "R", tag="r_pwr_pu", value="3.3k 1/4W",
         footprint="Resistor_SMD:R_1206_3216Metric")[1, 2] += vbat, btn
    q = Part("Transistor_BJT", "BC857", tag="q_pwr", value="BC857", footprint=FP_SOT23)
    q["E"] += vbat
    base, zn = Net("PWR_BASE"), Net("PWR_Z")
    q["B"] += base
    res("r_pwr_be", "100k")[1, 2] += vbat, base
    res("r_pwr_b", "10k")[1, 2] += base, zn
    z = Part("Device", "D_Zener", tag="z_pwr", value="BZT52C8V2",
             footprint="Diode_SMD:D_SOD-123")
    z["K"] += zn
    z["A"] += btn
    col_n = Net("PWR_COLL")
    q["C"] += col_n
    def schottky(tag, a, k):
        d = Part("Device", "D_Schottky", tag=tag, value="BAT54 / SOD-123",
                 footprint="Diode_SMD:D_SOD-123")
        d["A"] += a
        d["K"] += k
    schottky("d_pwr_btn", col_n, en)       # Taster -> EN
    schottky("d_pwr_hold", pwr_hold, en)   # Mikrocontroller hält EN
    # Taster lesen: Kollektor 21 V gedrückt -> 3,9 V (FT-Pin), 15 V -> 2,6 V; sonst 0 V
    res("r_pwr_s1", "220k")[1, 2] += col_n, pwr_sense
    res("r_pwr_s2", "47k")[1, 2] += pwr_sense, gnd
    res("r_pwr_en_pd", "100k")[1, 2] += en, gnd


# ---------------------------------------------------------------------------
# Mikrocontroller (LQFP-100)
# ---------------------------------------------------------------------------
MOTOR_PIN_SETS = [
    {"pwm": ("PA8", "PA9", "PA10"), "hall": ("PA15", "PB3", "PB10"), "cs": ("PC0", "PC1", "PB1")},
    {"pwm": ("PB6", "PC7", "PB9"), "hall": ("PB4", "PB5", "PB0"), "cs": ("PC3", "PA7", "PB13")},
    {"pwm": ("PB2", "PC2", "PC8"), "hall": ("PA0", "PA1", "PA2"), "cs": ("PA3", "PA6", "PB12")},
]
NFAULT_PINS = ("PC12", "PD2", "PC13")
PIN_SWAP_FILE = Path(__file__).parent / "kicad" / "pin_swap_mp2759.json"


def motor_pin_swap():
    """Pin-Tausch der Motoren (nur MP2759-Variante, Datei von tools/pin_swap.py)."""
    if MP2759 and PIN_SWAP_FILE.exists() and os.environ.get("MINIMO_PIN_SWAP", "1") != "0":
        return json.loads(PIN_SWAP_FILE.read_text())
    return {"sets": [0, 1, 2], "perm": {}, "nfault": [0, 1, 2]}


def mcu(v3v3, gnd, sig):
    u = Part("MCU_ST_STM32G4", "STM32G474VETx", tag="mcu", value="STM32G474VET6",
             footprint="Package_QFP:LQFP-100_14x14mm_P0.5mm")
    for pin in u["VDD"]:
        pin += v3v3
    for pin in u["VSS"]:
        pin += gnd
    u["VBAT"] += v3v3
    u["VDDA"] += v3v3
    u["VREF+"] += v3v3
    u["VSSA"] += gnd
    for i in range(5):
        cap(f"c_vdd{i+1}", "100nF")[1, 2] += v3v3, gnd
    cap("c_vdd_bulk", "4.7uF")[1, 2] += v3v3, gnd
    cap("c_vdda", "1uF")[1, 2] += v3v3, gnd
    cap("c_vdda_hf", "100nF")[1, 2] += v3v3, gnd
    nrst, boot0 = sig.pop("NRST"), sig.pop("BOOT0")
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


def build():
    gnd, vbat, v3v3, v5 = Net("GND"), Net("VBAT"), Net("+3V3"), Net("+5V")
    bat_prot, dock_in = Net("BAT_PROT"), Net("DOCK_IN")
    for n in (gnd, vbat, v3v3, v5, bat_prot, dock_in):
        n.drive = POWER
    bat_id, bat_ntc, vbat_sense = Net("BAT_ID"), Net("BAT_NTC"), Net("VBAT_SENSE")

    # Akku (Testplatine): Sicherung, Verpolschutz, TVS, Elko an BAT_PROT;
    # dahinter der Akkushunt des Laders zur Systemschiene VBAT
    tp.power_input(bat_prot, gnd, bat_id, bat_ntc)
    en_3v3, pwr_hold, pwr_btn = Net("EN_3V3"), Net("PWR_HOLD"), Net("PWR_BTN_SENSE")
    tp.logic_supply(vbat, v3v3, gnd, en=en_3v3)
    power_switch(vbat, v3v3, gnd, en_3v3, pwr_hold, pwr_btn)
    tp.battery_sense(bat_prot, v3v3, gnd, vbat_sense, bat_id, bat_ntc)
    Part("Device", "C_Polarized", tag="c_bulk_sys", value="470uF 35V",
         footprint=FP_ELKO)[1, 2] += vbat, gnd

    dock_sense = Net("DOCK_SENSE")
    dock_input(gnd, dock_in, dock_sense)
    if MP2759:
        ctl = {"stat": Net("CHG_STAT"), "acok": Net("CHG_nACOK"), "off": Net("CHG_OFF"),
               "ibat": Net("IBAT_SENSE")}
        charger_mp2759(gnd, v3v3, dock_in, vbat, bat_prot, ctl)
        chg_pins = {"PD3": ctl["acok"], "PD4": ctl["stat"], "PD10": ctl["off"],
                    "PC4": ctl["ibat"]}     # PC4 = ADC2_IN5
    else:
        ctl = {k: Net(f"CHG_{k.upper()}") for k in ("scl", "sda", "int", "pg", "stat1", "stat2")}
        ctl["ce"] = Net("CHG_nCE")
        charger(gnd, v3v3, dock_in, vbat, bat_prot, ctl)
        chg_pins = {"PC4": ctl["scl"], "PF0": ctl["sda"], "PD1": ctl["int"], "PD3": ctl["pg"],
                    "PD4": ctl["stat1"], "PD7": ctl["stat2"], "PD10": ctl["ce"]}

    pi_pwr_off, pg_5v = Net("PI_PWR_OFF"), Net("5V_PG")
    supply_5v(vbat, v5, v3v3, gnd, pi_pwr_off, pg_5v)

    # Treibersignale wie Testplatine
    en, nsleep, drvoff = Net("DRV_EN"), Net("DRV_nSLEEP"), Net("DRVOFF")
    drvoff_mcu, nfault = Net("DRVOFF_MCU"), [Net(f"M{i}_nFAULT") for i in (1, 2, 3)]
    res("r_en_pd", "100k")[1, 2] += en, gnd
    res("r_nsleep_pd", "100k")[1, 2] += nsleep, gnd
    res("r_drvoff_pd", "10k")[1, 2] += drvoff, gnd
    j_stop = Part("Connector_Generic", "Conn_01x02", tag="j_stop", value="Not-Aus extern",
                  footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
    j_stop[1, 2] += v3v3, drvoff
    d = Part("Device", "D_Schottky", tag="d_drvoff", value="BAT54 / SOD-123",
             footprint="Diode_SMD:D_SOD-123")
    d["A"] += drvoff_mcu
    d["K"] += drvoff

    pwm = {i: [Net(f"M{i}_PWM_{x}") for x in "ABC"] for i in (1, 2, 3)}
    hall = {i: [Net(f"M{i}_H{k}") for k in (1, 2, 3)] for i in (1, 2, 3)}
    cs = {i: [Net(f"M{i}_I{x}") for x in "ABC"] for i in (1, 2, 3)}
    tp.motor_channel(1, "Mähmotor", vbat, v3v3, gnd, pwm[1], hall[1], cs[1], en, nsleep,
                     drvoff, nfault[0], gain_low=True, pins10=True, hall_jumper=True)
    tp.motor_channel(2, "Rad links", vbat, v3v3, gnd, pwm[2], hall[2], cs[2], en, nsleep,
                     drvoff, nfault[1], gain_low=False, hall_jumper=True)
    tp.motor_channel(3, "Rad rechts", vbat, v3v3, gnd, pwm[3], hall[3], cs[3], en, nsleep,
                     drvoff, nfault[2], gain_low=False, hall_jumper=True)

    s = {k: Net(n) for k, n in {
        "nav_tx": "NAV_TX", "nav_rx": "NAV_RX", "mcu_tx": "PI_UART_TX", "mcu_rx": "PI_UART_RX",
        "swclk": "SWCLK", "swdio": "SWDIO", "nrst": "NRST", "boot0": "BOOT0",
        "shutdown_req": "PI_SHUTDOWN_REQ", "pi_alive": "PI_ALIVE",
        "imu_cs": "IMU_CS", "imu_sck": "IMU_SCK", "imu_mosi": "IMU_MOSI",
        "imu_miso": "IMU_MISO", "imu_int1": "IMU_INT1", "imu_int2": "IMU_INT2",
    }.items()}
    raspberry_pi(v5, gnd, s)
    nav_connector(v5, gnd, s["nav_tx"], s["nav_rx"])
    imu(v3v3, gnd, s)

    halls = {k: Net(f"HALL_{k.upper()}") for k in ("stop", "s1", "s2", "s3", "s4")}
    hall_switches(v3v3, gnd, halls)
    stop_to_drvoff(v3v3, halls["stop"], drvoff)

    rain, buzzer = Net("RAIN"), Net("BUZZER")
    rain_buzzer(v3v3, gnd, rain, buzzer)
    usb_dm, usb_dp, vbus_sense = Net("USB_DM"), Net("USB_DP"), Net("USB_VBUS_SENSE")
    usb(gnd, usb_dm, usb_dp, vbus_sense)

    led = Net("LED")
    led_part = Part("Device", "LED", tag="led", value="grün",
                    footprint=FP_LED)
    led_a = Net("LED_A")
    res("r_led", "1k")[1, 2] += v3v3, led_a
    led_part["A"] += led_a
    led_part["K"] += led

    swd = Part("Connector_Generic", "Conn_01x05", tag="j_swd", value="SWD",
               footprint="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical")
    swd[1, 2, 3, 4, 5] += v3v3, s["swdio"], s["swclk"], s["nrst"], gnd

    # STM32-Pins der Motoren: drei Pinsätze (Timer PWM, Timer Hall, ADC) und
    # nFAULT. Bei der MP2759-Variante legt tools/pin_swap.py fest, welcher Satz
    # zu welchem Motor gehört und in welcher Reihenfolge die Phasen liegen
    # (kürzere, weniger gekreuzte Leitungen). Tabelle für die Firmware:
    # docs/pinbelegung-mp2759.md
    swap = motor_pin_swap()
    sigs = {"pwm": pwm, "hall": hall, "cs": cs}
    motor_sig = {}
    for i in (1, 2, 3):
        pset = MOTOR_PIN_SETS[swap["sets"][i - 1]]
        for t, nets in sigs.items():
            perm = swap["perm"].get(f"m{i}_{t}", [0, 1, 2])
            for k, pin in enumerate(pset[t]):
                motor_sig[pin] = nets[i][perm[k]]
        motor_sig[NFAULT_PINS[swap["nfault"][i - 1]]] = nfault[i - 1]

    ext_pins = ("PA4", "PA5", "PC5", "PC6", "PC9", "PD11")
    ext = {p: Net(f"EXT_{p}") for p in ext_pins}
    jx = Part("Connector_Generic", "Conn_01x08", tag="j_ext", value="Erweiterung",
              footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
    jx[1] += v3v3
    for i, p in enumerate(ext_pins):
        jx[i + 2] += ext[p]
    jx[8] += gnd

    sig = {
        # Motoren (wie Testplatine, bei der MP2759-Variante getauscht, siehe unten)
        **motor_sig,
        # Akku und Ladekontakte
        "PB14": vbat_sense, "PB15": bat_ntc, "PB11": bat_id, "PD13": dock_sense,
        # Treiber
        "PB7": en, "PC10": nsleep, "PC11": drvoff_mcu, "PD0": drvoff,
        # Lader
        **chg_pins,
        # IMU
        "PE12": s["imu_sck"], "PE13": s["imu_miso"], "PE14": s["imu_mosi"],
        "PE11": s["imu_cs"], "PE7": s["imu_int1"], "PE9": s["imu_int2"],
        # Pi
        "PE0": s["mcu_tx"], "PE1": s["mcu_rx"], "PD14": pi_pwr_off, "PE15": pg_5v,
        "PD15": s["shutdown_req"], "PD9": s["pi_alive"],
        # Ein/Aus (Selbsthaltung, Taster)
        "PD5": pwr_hold, "PD6": pwr_btn,
        # Sensoren, Summer
        "PE2": halls["stop"], "PE3": halls["s1"], "PE4": halls["s2"],
        "PE5": halls["s3"], "PE6": halls["s4"], "PE10": rain, "PD12": buzzer,
        # USB, Debug, LED
        "PA11": usb_dm, "PA12": usb_dp, "PE8": vbus_sense,
        "PA13": s["swdio"], "PA14": s["swclk"], "PF1": led,
        "NRST": s["nrst"], "BOOT0": s["boot0"],
        **ext,
    }
    mcu(v3v3, gnd, sig)


# ---------------------------------------------------------------------------
# Schaltplan-Anordnung (A1): tag -> (x, y, Drehung[, gespiegelt][, Beschriftung])
# ---------------------------------------------------------------------------
KICAD_DIR = HERE / "kicad"
LAYOUT = {}
NOTES = []


def note(x, y, text, size=2):
    NOTES.append((*g(x, y), text, size))


def row(tags, x, y, dx=6, rot=0):
    """Zweipolige Teile nebeneinander (senkrecht, Pin 1 oben)."""
    for i, t in enumerate(tags):
        LAYOUT[t] = g(x + dx * i, y, rot)


def col(tags, x, y, dy=4, rot=90):
    """Zweipolige Teile untereinander (waagerecht, Pin 1 links)."""
    for i, t in enumerate(tags):
        LAYOUT[t] = g(x, y + dy * i, rot)


# Motorkanäle links (wie Testplatine)
for _n, _t in tp.CHANNELS:
    LAYOUT.update(tp.channel_layout(_n, 4, tp.CH_Y[_n], hall_jumper=True))
    note(5, tp.CH_Y[_n] - 1, f"Motorkanal {_t}: DRV8316CT")

# Akku, 3,3 V, Akkumessung (oben Mitte, wie Testplatine)
for t in ("j_bat", "fuse", "q_rev", "z_rev", "r_rev_gate", "tvs", "c_bulk",
          "c_3v3_in", "c_3v3_in_hf", "u_3v3", "c_3v3_bst", "l_3v3", "c_3v3_out1",
          "c_3v3_out2", "r_vbat_hi", "r_vbat_lo", "c_vbat", "r_ntc_pu", "c_ntc",
          "r_id_pu", "c_id"):
    LAYOUT[t] = tp.LAYOUT[t]
LAYOUT["c_bulk_sys"] = g(204, 16, 0)
note(120, 6, "Akku 5S (15-21 V): Sicherung, Verpolschutz, TVS -> BAT_PROT")
note(120, 25, "3,3 V dauernd (AP63203WU)")
note(120, 43, "Akku: Spannung, NTC, Kennwiderstand")

# Mikrocontroller (Mitte)
LAYOUT["mcu"] = g(176, 112, 0, "LT")
row([f"c_vdd{i}" for i in range(1, 6)] + ["c_vdd_bulk", "c_vdda", "c_vdda_hf", "c_nrst",
                                           "r_boot0"], 140, 166)
note(150, 66, "STM32G474VET6 (LQFP-100)")
note(138, 160, "Abblockkondensatoren, Reset, BOOT0")
LAYOUT["j_swd"] = g(226, 76, 0)
LAYOUT["j_ext"] = g(226, 92, 0)
row(["r_pwr_pu", "r_pwr_be", "r_pwr_b", "z_pwr", "r_pwr_en_pd", "d_pwr_btn", "d_pwr_hold",
     "r_pwr_s1", "r_pwr_s2", "r_pwr_f", "c_pwr_f", "d_pwr_tvs"], 340, 46, dx=10)
LAYOUT["q_pwr"] = g(440, 46, 0)
LAYOUT["j_pwr"] = g(340, 66, 0)
note(340, 34, "Ein/Aus: Taster der Folie (Pin 2+4) mit Selbsthaltung über PD5, Taster lesen PD6 (hoch = gedrückt)")
LAYOUT["r_led"] = g(220, 110, 90)
LAYOUT["led"] = g(228, 110, 180)
note(220, 68, "SWD, Erweiterung, LED")

# Treiberfreigabe und Not-Aus (unter dem Mikrocontroller)
row(["r_en_pd", "r_nsleep_pd", "r_drvoff_pd"], 140, 184)
LAYOUT["j_stop"] = g(164, 184, 0)
LAYOUT["d_drvoff"] = g(176, 184, 0)
LAYOUT["q_stop"] = g(190, 184, 0)
note(138, 176, "Treiberfreigabe, Not-Aus: Stopptaste (Hall) und Stecker ziehen DRVOFF hart auf 3,3 V")

# Ladekontakte und Lader (oben rechts)
LAYOUT.update({
    "j_dock_p": g(244, 12, 0, "L"), "j_dock_n": g(244, 18, 0, "L"),
    "tvs_dock": g(252, 16, 270), "q_dock": g(262, 16, 0), "z_dock": g(274, 16, 0),
    "r_dock_gate": g(284, 16, 0),
})
row(["r_dock_hi", "r_dock_lo", "c_dock_sense"], 292, 16)
note(240, 6, "Ladekontakte (Station 28,4 V): TVS, Verpolschutz, Messung")
if MP2759:
    LAYOUT["u_chg"] = g(270, 66, 0, "A")
    row(["chg_c_in", "chg_c_in_bulk", "chg_r_vlim1", "chg_r_vlim2"], 236, 40)
    LAYOUT["chg_q_off"] = g(262, 40, 0)
    LAYOUT["chg_r_off_pd"] = g(272, 40, 0)
    LAYOUT["chg_d_pmid"] = g(286, 40, 0)
    row(["chg_c_pmid", "chg_c_bst", "chg_c_vcc", "chg_c_batt"], 298, 40)
    LAYOUT["chg_l"] = g(304, 54, 90)
    LAYOUT["chg_r_sns"] = g(322, 64, 0, True)
    row(["chg_r_cell", "chg_r_vb", "chg_r_iset", "chg_r_ilim", "chg_r_ntc1", "chg_r_ntc2"],
        236, 96)
    LAYOUT["chg_r_bat"] = g(296, 90, 0, True)
    LAYOUT["u_ibat"] = g(306, 100, 0)
    row(["c_ibat", "r_ibat_ref1", "r_ibat_ref2"], 290, 112)
    LAYOUT["r_ibat_f"] = g(322, 98, 90)
    LAYOUT["c_ibat_f"] = g(330, 104, 0)
    note(234, 28, "Lader MP2759A (Testvariante: Buck, 5S, 1,2 A, Eingang 1 A, Ladeschluss 20,75 V, Eingang ab 23 V gehalten)")
    note(286, 76, "Akkustrom: INA181A3 am 5-mOhm-Shunt -> PC4")
else:
    LAYOUT["u_chg"] = g(266, 64, 0, "A")
    col(["chg_r_ac", "chg_r_acp", "chg_r_acn", "chg_r_uv1", "chg_r_uv2", "chg_r_uv3"], 244, 34)
    row(["chg_c_vac", "chg_c_acp", "chg_c_acn", "chg_c_acd"], 232, 62, dx=5)
    row(["chg_r_ichg_f", "chg_r_ichg", "chg_c_ichg", "chg_r_ilim_f", "chg_r_ilim",
         "chg_c_ilim", "chg_r_fsw", "chg_r_ts1", "chg_r_ts2", "chg_r_ce"], 236, 96)
    row(["chg_r_scl", "chg_r_sda"],
        236, 108)
    row(["chg_q1", "chg_q2", "chg_q3", "chg_q4"], 280, 38, dx=12)
    LAYOUT["chg_l"] = g(300, 30, 90)
    row(["chg_c_bt1", "chg_c_bt2", "chg_c_regn"], 284, 50)
    LAYOUT["chg_d_bt1"] = g(312, 48, 0)
    LAYOUT["chg_d_bt2"] = g(312, 54, 0)
    row(["chg_c_in1", "chg_c_in2", "chg_c_in_hf", "chg_c_out1", "chg_c_out2", "chg_c_out_hf"],
        284, 62)
    col(["chg_r_bat", "chg_r_srp", "chg_r_srn", "chg_r_fb1", "chg_r_fb2"], 300, 72)
    row(["chg_c_srp", "chg_c_srn", "chg_c_srd"], 310, 76)
    note(234, 28, "Lader BQ25756 (Buck-Boost, 5S, 1,5 A, Ladeschluss 20,66 V, ohne Firmware lauffähig)")

# 5 V für Pi und Nav-Platine
LAYOUT["u_5v"] = g(256, 128, 0)
row(["c_5v_in1", "c_5v_in2", "c_5v_in_hf", "r_5v_en_hi", "r_5v_en_lo", "r_5v_off_pd"], 236, 146)
LAYOUT["q_5v_off"] = g(276, 146, 0)
LAYOUT["c_5v_bst"] = g(278, 122, 90)
LAYOUT["c_5v_vcc"] = g(284, 132, 0)
LAYOUT["l_5v"] = g(294, 126, 90)
row(["r_5v_fb1", "r_5v_fb2", "c_5v_out1", "c_5v_out2", "c_5v_out3",
     "c_5v_bulk", "r_5v_pg"], 284, 146, dx=5)
note(234, 116, "5,1 V / 4 A für Pi und Nav-Platine (LMR33640), Mikrocontroller kann abschalten")

# Pi und Nav-Platine (unten rechts)
LAYOUT["j_pi"] = g(300, 190, 0, "A")
for i, n in enumerate((7, 8, 10, 29, 31, 37)):
    LAYOUT[f"r_pi_{n}"] = g(262, 168 + 4 * i, 90)
note(256, 160, "Raspberry Pi 4/5, kopfüber auf der Buchse (Pi-Pin n = Pad n)")
LAYOUT["j_nav"] = g(232, 172, 0, "A")
LAYOUT["f_nav"] = g(244, 168, 90)
LAYOUT["c_nav"] = g(250, 176, 0)
note(226, 160, "Nav-Platine (wie J9 Wetterstation)")

# IMU, Hall-Schalter, Regen, Summer, USB (unten links)
LAYOUT["u_imu"] = g(30, 172, 0)
row(["c_imu_vdd", "c_imu_vddio", "c_imu_bulk"], 10, 168)
note(4, 158, "IMU LSM6DS3TR-C (SPI4), nahe der Radachse")
for i, k in enumerate(("stop", "s1", "s2", "s3", "s4")):
    LAYOUT[f"u_hall_{k}"] = g(64 + 14 * i, 172, 0)
    LAYOUT[f"r_hall_{k}"] = g(60 + 14 * i, 184, 0)
    LAYOUT[f"c_hall_{k}"] = g(66 + 14 * i, 184, 0)
note(58, 158, "Hall-Schalter: Stopptaste, vier Säulen (Anheben/Stoß)")
LAYOUT.update({"j_rain": g(138, 204, 0, "L"), "r_rain_pu": g(146, 204, 0),
               "c_rain": g(152, 204, 0)})
note(132, 196, "Regensensor")
LAYOUT.update({"bz": g(170, 204, 0), "d_bz": g(180, 204, 270), "q_bz": g(190, 210, 0),
               "r_bz_pd": g(184, 216, 0)})
note(164, 196, "Summer")
LAYOUT.update({"j_usb": g(20, 210, 0), "u_usb_esd": g(54, 210, 0),
               "r_usb_cc1": g(70, 206, 0), "r_usb_cc2": g(76, 206, 0),
               "r_usb_vbus_hi": g(84, 206, 0), "r_usb_vbus_lo": g(90, 206, 0)})
note(4, 196, "USB-C (Entwicklung am Desktop, STM32 USB FS)")


if __name__ == "__main__":
    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    build()
    ERC()
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    generate_netlist(file_=str(out / f"{NAME}.net"))
    print(f"Netzliste: {out / NAME}.net")

    KICAD_DIR.mkdir(exist_ok=True)
    write_lib_tables(KICAD_DIR)
    if write_project_file(KICAD_DIR, NAME):
        print(f"KiCad-Projekt angelegt: kicad/{NAME}.kicad_pro")
    sch = KICAD_DIR / f"{NAME}.kicad_sch"
    title = "minimo – Hauptplatine" + (" (Testvariante Lader MP2759A)" if MP2759 else "")
    write_schematic(builtins.default_circuit, LAYOUT, NOTES, sch, NAME,
                    title=title, paper="A1", source="hauptplatine.py")
    print(f"Schaltplan: kicad/{NAME}.kicad_sch")
    result = verify_with_kicad(builtins.default_circuit, sch)
    if result is None:
        print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden)")
    elif result:
        print(f"Gegenprobe mit KiCad: {NAME} stimmt")
    else:
        raise SystemExit(f"FEHLER: {NAME} – Schaltplan weicht von der Schaltung ab!")
