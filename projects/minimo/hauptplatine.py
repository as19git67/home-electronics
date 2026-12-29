"""
minimo – Hauptplatine (SKiDL)
=============================

Ersetzt die Originalplatine (Kontur siehe kontur.py) und trägt alles, was der
Mäher mit OpenMower braucht. Nur der ZED-F9P sitzt auf der eigenen
Nav-Platine (Kabel Micro-Fit 2x2), der Raspberry Pi steckt kopfüber auf der
40-poligen Buchse. Konzept und Begründungen: docs/hauptplatine.md.

Blöcke:
- Akku 5S (15-21 V): Sicherung, Verpolschutz, TVS, Messung von Spannung,
  NTC und Kennwiderstand (bausteine.py)
- Ladekontakte (Station 28,4 V): TVS, Verpolschutz, Spannungsmessung
- Lader MPS MP2759A (nur Buck, FETs integriert): 5S, Ladeschluss 20,75 V,
  1,2 A, Eingangsstrom 0,9 A; Ladeende per Firmware über den Akkustrom
  (INA181 am 5-mOhm-Shunt), Abschalten über VLIM (docs/lader-mp2759.md)
- 3,3 V dauernd (AP63200WU) für Mikrocontroller und Sensoren
- 5,1 V / 4 A (LMR33640) für Pi und Nav-Platine, standardmäßig an,
  der Mikrocontroller kann sie abschalten (Pi nach dem Herunterfahren)
- STM32G474VET6 (LQFP-100): FOC für drei Motoren, Sicherheit, Lader, IMU
- 3x DRV8316CT: Motorkanäle aus bausteine.py
- IMU LSM6DSVETR an SPI4 (pinkompatibel zum LSM6DS3TR-C von OpenMower v2,
  JLCPCB Economic), nahe der Radachse platzieren
- Hall-Schalter: Stopptaste (hart auf DRVOFF); Haube (Anheben/Stoß) über die
  Nav-Platine an J10 Pin 3, ebenfalls hart auf DRVOFF
- Sprachausgabe des Pi: I2S-Verstärker MAX98357A (5 V, bis 3 W) und
  Stecker für einen wasserdichten Lautsprecher (docs/sprachausgabe.md)
- Regensensor-Eingang, Summer, USB-C (Entwicklung am Desktop), SWD
- 40-polige Buchse für Raspberry Pi 4/5 (kopfüber): UART0 zur Nav-Platine,
  UART zum STM32, SWD und Reset des STM32, Shutdown-Signale, I2S

Pinbelegung STM32G474VET6 (LQFP-100), Motorpins vor dem Tausch:
    M1 Mähmotor     TIM1  PA8  PA9  PA10   TIM2 PA15 PB3  PB10   PC0  PC1  PB1
    M2 Rad links    TIM8  PB6  PC7  PB9    TIM3 PB4  PB5  PB0    PC3  PA7  PB13
    M3 Rad rechts   TIM20 PB2  PC2  PC8    TIM5 PA0  PA1  PA2    PA3  PA6  PB12
    (Pinsätze und Phasen getauscht, gültig ist docs/pinbelegung-mp2759.md)
    Akku: Spannung PB14, NTC PB15, Kennung PB11; Ladekontakte PD13 (ADC3_IN10)
    Treiber: EN PB7, nSLEEP PC10, DRVOFF setzen PC11, lesen PD0,
             nFAULT PC12/PD2/PC13
    Lader: nACOK PD3, STAT PD4, Abschalten PD10, Akkustrom PC4 (ADC2_IN5)
    IMU: SPI4 SCK PE12, MISO PE13, MOSI PE14, CS PE11, INT1 PE7, INT2 PE9
    Pi: USART1 TX PE0 / RX PE1, 5V-Abschaltung PD14, 5V-PG PE15,
        Shutdown-Anforderung PD15, Pi läuft PD9
    Hall: Stopp PE2, Haube PE3 (J10 Pin 3), PE4..PE6 frei; Regen PE10 (ADC3_IN14); Summer PD12 (TIM4_CH1)
    USB PA11/PA12, VBUS-Erkennung PE8; SWD PA13/PA14; BOOT0 PB8; LED PF1
    Ein/Aus: Selbsthaltung PD5, Taster PD6
    Folientastatur: Tasten Start PD1, OK PF0, Kalender PC14, Home PC15 (hoch = gedrückt);
        LEDs Power PD7, Start PD8, OK PD11, Kalender PF9, Home PF10 (hoch = an)
    Frei (Erweiterung): PA4 PA5 PC5 PC6 PC9

Aufruf:
    uv run hauptplatine.py   -> ERC, Netzliste, kicad/hauptplatine_mp2759.kicad_sch
Layout: tools/route_board.sh (vollautomatisch).
"""

import builtins
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bausteine as tp  # noqa: E402  (setzt Pfade und KiCad-Symbolverzeichnis)
from skidl import ERC, POWER, SKIDL, TEMPLATE, Net, Part, Pin, generate_netlist  # noqa: E402

NC = builtins.NC
res, cap, g = tp.res, tp.cap, tp.g
FP_C1210, FP_ELKO = tp.FP_C1210, tp.FP_ELKO
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
FP_L_7028 = "Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm"
# Footprints, die es in KiCad nicht gibt: kommen mit dem Layout in
# lib/kicad/esp-hardware.pretty (siehe docs/hauptplatine.md, offene Punkte)
FP_LADEKONTAKT = "esp-hardware:Minimo_Ladekontakt_Langloch_1.4x4mm"
FP_MP2759 = "esp-hardware:MPS_FCQFN-19_3x3mm_P0.4mm"
FP_SHUNT_2512 = "esp-hardware:R_Shunt_2512_Kelvin_2Pol"  # PA2512, Kelvin per Net-Tie
FP_SHUNT_1206 = "Resistor_SMD:R_Shunt_Ohmite_LVK12"

# Dateiname aus der Zeit, als es noch die Variante mit BQ25756 gab; bleibt,
# weil die Kennungen im Schaltplan (und damit im Layout) davon abhängen
NAME = "hauptplatine_mp2759"

# Alle Passiven (in bausteine.py 0805) in 0603 (Ausnahmen: C24 und die LED in 0805, wegen Basic-Teilen), damit an den
# IC-Pins mehr Platz zum Routen bleibt
FP_LED = "LED_SMD:LED_0805_2012Metric"
_FP_R603, _FP_C603 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
tp.R.footprint = _FP_R603
_cap0805 = tp.cap

def _cap0603(tag, value, footprint=tp.FP_C):
    return _cap0805(tag, value, _FP_C603 if footprint == tp.FP_C else footprint)

tp.cap = _cap0603
res, cap = tp.res, tp.cap


def dock_input(gnd, dock_in, dock_sense):
    """Zwei Ladekontakte (Kontaktplatte des Originals) -> TVS -> Verpolschutz."""
    raw = Net("DOCK_RAW")
    raw.drive = POWER
    for tag, net, label in (("j_dock_p", raw, "Ladekontakt +"), ("j_dock_n", gnd, "Ladekontakt -")):
        j = Part("Connector_Generic", "Conn_01x01", tag=tag, value=label, footprint=FP_LADEKONTAKT)
        j[1] += net
    # Station: 28,4 V Leerlauf. TVS bidirektional (Station verpolt angedockt
    # wäre sonst ein Kurzschluss). MP2759A verträgt 45 V abs. max.: SMBJ28CA, Sperrspannung
    # 28 V, Durchbruch ab 31,1 V, Klemmung 45,4 V erst beim vollen Pulsstrom
    # (Station: kurzes Kabel, kleine Energie; Lader schaltet ab 36 V ab)
    Part("Device", "D_TVS", tag="tvs_dock",
         value="SMBJ28CA (bidirektional)",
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


# ---------------------------------------------------------------------------
# Lader: MPS MP2759A (QFN-19 3x3, nur Buck, FETs integriert) – kein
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
    Eingangsspannung gehalten ab 23,9 V. Weil der Lader Akku- und Systemstrom
    zusammen misst, beendet die Firmware das Laden über den Akkustrom
    (INA181 am 5-mΩ-Shunt zwischen VBAT und BAT_PROT) und zieht dazu VLIM
    über einen N-FET nach GND (High = aus).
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
    # Standard), ISET 82k -> 96k/82k = 1,17 A, ILIM 91k -> 80k/91k = 0,88 A
    # (82k Basic, 91k Preferred bei JLCPCB; CELL 165k bleibt, das Fenster für 5S
    # ist 160-170k, ein 160k läge mit 1 % schon außerhalb).
    # Das Netzteil der Station liefert nur 28 V / 1 A (28 VA): der Eingangsstrom
    # begrenzt, am Akku kommen bei 20 V rund 1,2 A an (minus Systemlast).
    for nm, tag, val in (("CELL", "cell", "165k"), ("VB", "vb", "64.9k"),
                         ("ISET", "iset", "82k"), ("ILIM", "ilim", "91k")):
        n = Net(f"CHG_{nm}")
        u[nm] += n
        res(f"chg_r_{tag}", val)[1, 2] += n, gnd
    # VLIM: 1,2 V x (1 + 68k/3,6k) = 23,9 V (23,5-24,3 V über die Referenz),
    # beide Werte Basic bei JLCPCB (früher 187k/10k = 23,6 V, 187k Extended),
    # Datenblatt: über V_BATT + V_HDRM (20,75 V + 2,4 V max.); darunter wird der Ladestrom
    # zurückgenommen; der FET zieht VLIM < 0,8 V -> Laden aus
    vlim = Net("CHG_VLIM")
    u["VLIM"] += vlim
    res("chg_r_vlim1", "68k")[1, 2] += dock_in, vlim
    res("chg_r_vlim2", "3.6k")[1, 2] += vlim, gnd
    q = Part("Transistor_FET", "Q_NMOS_GSD", tag="chg_q_off", value="2N7002",
             footprint=FP_SOT23)
    q["D"] += vlim
    q["S"] += gnd
    q["G"] += ctl["off"]
    res("chg_r_off_pd", "100k")[1, 2] += ctl["off"], gnd
    # NTC fest auf 13/23 = 57 % VCC, mittig im Normalbereich (VWARM 48 %,
    # VCOOL 66 %); der Akku-NTC geht an den
    # Mikrocontroller, der bei Über-/Untertemperatur abschaltet
    ntc = Net("CHG_NTC")
    u["NTC"] += ntc
    res("chg_r_ntc1", "10k")[1, 2] += vcc, ntc
    res("chg_r_ntc2", "13k")[1, 2] += ntc, gnd
    # STAT, ~ACOK: Open-Drain, Pull-ups im Mikrocontroller
    u["STAT"] += ctl["stat"]
    u["~{ACOK}"] += ctl["acok"]

    # Akkustrom (beide Richtungen) am 5-mΩ-Shunt VBAT -> BAT_PROT: INA181A3
    # (Verstärkung 100, Gleichtakt bis 26 V), REF = 1,65 V -> 0 A = 1,65 V,
    # 10 mV/A x 100 ... ±3,3 A Messbereich
    # Kelvin-Footprint (4 Pads, Maße WSK2512): Messleitungen getrennt. Bestückt
    # wird ein 2512-Shunt mit 2 Anschlüssen (PA2512), jede Kappe deckt Kraft-
    # und Messpad ab.
    r_bat = Part("Device", "R_Shunt", tag="chg_r_bat", value="5m 3W (PA2512)",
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
    """LMR33640DDDA, 1 MHz, 4 A (ADDA mit 400 kHz war nicht lieferbar; gleiche
    Pinbelegung, nur L 3,3 statt 6,8 µH, Datenblatt Tabelle 9-2). EN über Teiler an VBAT (an), der
    Mikrocontroller schaltet über einen N-FET ab (High = aus)."""
    u = Part("Regulator_Switching", "LMR33640ADDA", tag="u_5v", value="LMR33640DDDA")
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
    _cap0805("c_5v_in_hf", "220nF 50V")[1, 2] += vbat, gnd
    cap("c_5v_bst", "100nF")[1, 2] += bst, sw
    cap("c_5v_vcc", "1uF")[1, 2] += vcc, gnd
    Part("Device", "L", tag="l_5v", value="3.3uH Isat>=6A", footprint=FP_L_7028)[1, 2] += sw, v5
    # FB: 1,0 V x (1 + 91k/22k) = 5,14 V (Reserve für Kabel und Steckverbinder;
    # 91k Preferred, 22k Basic bei JLCPCB statt 100k/24,3k)
    res("r_5v_fb1", "91k")[1, 2] += v5, fb
    res("r_5v_fb2", "22k")[1, 2] += fb, gnd
    # Datenblatt Tabelle 9-2 (5 V, 1 MHz): 3 x 22 µF (mind. 2), mind. 16 V; wir haben 4
    for i in range(1, 5):
        cap(f"c_5v_out{i}", "22uF 16V", "Capacitor_SMD:C_1206_3216Metric")[1, 2] += v5, gnd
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
        # I2S zum Verstärker (dtoverlay=max98357a,sdmode-pin=16), 33 Ohm dämpfen die Flanken
        # (Serienwiderstände 33 Ohm sitzen in speaker_amp())
        12: ("PI_GPIO18", s["pi_bclk"], None),       # PCM_CLK
        35: ("PI_GPIO19", s["pi_lrclk"], None),      # PCM_FS
        40: ("PI_GPIO21", s["pi_din"], None),        # PCM_DOUT
        36: ("PI_GPIO16", s["amp_sd"], None),        # Verstärker ein (Treiber schaltet)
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


def nav_connector(v5, gnd, nav_tx, nav_rx, haube):
    """Kabel zur Nav-Platine (Micro-Fit 2x3, Belegung wie J9 der Wetterstation):
    1 +5 V, 2 TX, 3 Haube (Hall-Schalter der Nav-Platine, Open Drain), 4 GND,
    5 RX, 6 frei."""
    # stehend, damit das Kabel im eingebauten Zustand von oben steckbar ist
    fp = "Connector_Molex:Molex_Micro-Fit_3.0_43045-0612_2x03_P3.00mm_Vertical"
    j = Part("Connector_Generic", "Conn_02x03_Odd_Even", tag="j_nav", value="Nav-Platine",
             footprint=fp)
    v5_nav = Net("+5V_NAV")
    v5_nav.drive = POWER
    Part("Device", "Polyfuse", tag="f_nav", value="0.5A",
         footprint="Fuse:Fuse_1206_3216Metric")[1, 2] += v5, v5_nav
    j[1] += v5_nav
    j[2] += nav_tx
    j[3] += haube
    j[4] += gnd
    j[5] += nav_rx
    j[6] += NC
    cap("c_nav", "10uF 10V")[1, 2] += v5_nav, gnd


# ---------------------------------------------------------------------------
# Sensoren, Summer, USB
# ---------------------------------------------------------------------------
def imu(v3v3, gnd, s):
    """LSM6DSVETR, SPI 4-Draht. Gleiche Pinbelegung wie LSM6DS3TR-C (OpenMower
    v2) und KiCad-Symbol LSM6DS3; der LSM6DS3TR-C ist bei JLCPCB nur
    „Standard only“, der LSM6DSVETR auch Economic. Die Firmware erkennt beide. Nahe der Radachse platzieren, Lage auf der Platine
    in der Firmware als Achsenzuordnung hinterlegen."""
    u = Part("Sensor_Motion", "LSM6DS3", tag="u_imu", value="LSM6DSVETR")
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


def hall_switches(v3v3, gnd, outs, entfallen=()):
    """AH1806 (omnipolar, 3,3 V, wenige µA). Ausgang Low, solange ein Magnet
    in der Nähe ist. Positionen wie die Sensoren der Originalplatine.
    `entfallen`: Sensoren, die es nicht mehr gibt. Ihre Teile werden angelegt
    und gleich wieder entfernt, damit die Referenzen aller übrigen Teile
    gleich bleiben (Stücklisten, Bestückungsdoku)."""
    weg = []
    for key in list(outs) + list(entfallen):
        net = outs.get(key) or Net(f"HALL_{key.upper()}")
        u = Part("Sensor_Magnetic", "AH1806-W", tag=f"u_hall_{key}", value="AH1806-W")
        u["VDD"] += v3v3
        u["GND"] += gnd
        u["OUTPUT"] += net
        r = res(f"r_hall_{key}", "100k")
        r[1, 2] += v3v3, net
        c = cap(f"c_hall_{key}", "100nF")
        c[1, 2] += v3v3, gnd
        if key in entfallen:
            weg += [u, r, c]
    for part in weg:
        for pin in part.pins:
            pin.disconnect()
        builtins.default_circuit.rmv_parts(part)


def haube_to_drvoff(v3v3, gnd, haube, drvoff):
    """Haube hart auf DRVOFF: Der Hall-Schalter der Nav-Platine zieht HAUBE
    auf Low, solange der Magnet der Haube über ihm steht. Haube angehoben oder
    verschoben, Kabel ab oder Nav-Platine fehlt: 1k zieht HAUBE hoch, über
    die Schottky-Diode wird DRVOFF High (ca. 2,8 V mit 10k nach GND) -> alle
    Endstufen aus, ohne Firmware. Für Tests ohne Nav-Platine J10 Pin 3 und 4
    brücken."""
    res("r_haube_pu", "1k")[1, 2] += v3v3, haube
    cap("c_haube", "1nF")[1, 2] += haube, gnd
    d = Part("Device", "D_Schottky", tag="d_haube", value="BAT54 / SOD-123",
             footprint="Diode_SMD:D_SOD-123")
    d["A"] += haube
    d["K"] += drvoff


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


def speaker_amp(v5, gnd, s):
    """Sprachausgabe des Pi: MAX98357A (I2S-DAC mit Class-D-Verstärker,
    filterlos, 3,2 W an 4 Ohm bei 5 V) aus der 5-V-Schiene des Pi, dazu
    Stecker für einen wasserdichten Lautsprecher (4-8 Ohm). Der Summer bleibt
    für Meldungen des Mikrocontrollers (Pi aus oder abgestürzt).
    SD_MODE: Pi-GPIO16 über 680k gegen die internen 100k -> 0,42 V = Ausgabe
    (L+R)/2, GPIO Low (auch Pi aus) = Abschaltung (Datenblatt Tabelle 5/6,
    R_LARGE = 222,2 x 3,3 V - 100 = 634k; 680k ist der nächste Preferred-Wert
    bei JLCPCB, das Fenster für (L+R)/2 reicht von 0,16 bis 0,77 V). GAIN_SLOT über 0 Ohm an GND =
    12 dB; offen 9 dB, 100k gegen GND 15 dB."""
    u = Part("Audio", "MAX98357A", tag="u_amp", value="MAX98357AETE+",
             footprint="Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm")
    for pin in u["VDD"]:
        pin += v5
    for pin in u["GND"]:
        pin += gnd
    u["PAD"] += gnd
    for pin in u["NC"]:
        pin += NC
    # 33 Ohm am Pi dämpfen die Flanken (Tags r_pi_<Pi-Pin> wie die übrigen)
    for n, k in ((12, "bclk"), (35, "lrclk"), (40, "din")):
        i2s = Net(f"I2S_{k.upper()}")
        res(f"r_pi_{n}", "33")[1, 2] += s[f"pi_{k}"], i2s
        u[k.upper()] += i2s
    sd = Net("AMP_SD_MODE")
    u["~{SD_MODE}"] += sd
    res("r_amp_sd", "680k 1%")[1, 2] += s["amp_sd"], sd
    gain = Net("AMP_GAIN")
    u["GAIN_SLOT"] += gain
    res("r_amp_gain", "0R (12 dB)")[1, 2] += gain, gnd
    cap("c_amp_vdd", "10uF 10V")[1, 2] += v5, gnd
    cap("c_amp_hf", "100nF")[1, 2] += v5, gnd
    spk_p, spk_n = Net("SPK_P"), Net("SPK_N")
    u["OUTP"] += spk_p
    u["OUTN"] += spk_n
    j = Part("Connector_Generic", "Conn_01x02", tag="j_spk", value="Lautsprecher 4-8 Ohm",
             footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical")
    j[1, 2] += spk_p, spk_n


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
    # SRV05-4 (Preferred bei JLCPCB) statt USBLC6-2SC6: gleiche Pinlage, die vier
    # Kanäle sind einzeln herausgeführt, je zwei liegen wie beim USBLC6 parallel
    esd = Part("Power_Protection", "SRV05-4", tag="u_usb_esd", value="SRV05-4",
               footprint="Package_TO_SOT_SMD:SOT-23-6")
    esd["IO1"] += dp       # Pin 1
    esd["IO4"] += dp       # Pin 6
    esd["IO2"] += dm       # Pin 3
    esd["IO3"] += dm       # Pin 4
    esd["VN"] += gnd
    esd["VP"] += vbus
    cap("c_usb_vbus", "100nF")[1, 2] += vbus, gnd     # VBUS (VP) abblocken
    # 5 V -> 3,3 V
    res("r_usb_vbus_hi", "10k")[1, 2] += vbus, vbus_sense
    res("r_usb_vbus_lo", "20k")[1, 2] += vbus_sense, gnd


# ---------------------------------------------------------------------------
# Ein/Aus: Taster der Folientastatur, Selbsthaltung über den Mikrocontroller
# ---------------------------------------------------------------------------
def power_switch(vbat, v3v3, gnd, en, pwr_hold, pwr_sense):
    """Power-Taster der Folientastatur schaltet über einen PNP den EN-Eingang des
    3,3-V-Wandlers ein. Belegung der Folie (Messung am abgezogenen Kabel, Pin 1 ganz links):
    Pin 1/3 gemeinsame Kathode der LEDs, Pin 2/4 gemeinsamer Außenring aller fünf Tasten.
    Der Innenkontakt des Power-Tasters ist nicht herausgeführt; 1 gegen 2 misst gedrückt ca.
    280 Ohm (Ruhe ca. 100k), er liegt also auf Pin 1/3. Pin 1/3 ist hier Masse, Pin 2/4 hängt
    über 4,7k an VBAT: Ruhe ca. 0,96 VBAT, Power gedrückt ca. 0,06 VBAT; die 8,2-V-Zenerdiode
    im Basispfad schaltet erst ab etwa 9 V Differenz, also nur beim Drücken von Power (die
    übrigen Tasten belasten Pin 2 nur mit ihrem 122k-Teiler, siehe keypad()). Sobald der
    Mikrocontroller läuft, hält er EN über PWR_HOLD (Diode) und liest den Taster über einen
    Teiler am Kollektor (hoch = gedrückt). Lässt er PWR_HOLD los und ist der Taster nicht
    gedrückt, zieht der 100k EN auf Low: der Wandler und alles dahinter sind aus."""
    # Folie: 16 Kontakte (15/16 unbelegt), Raster 1,0 mm, 0,3 mm dick, Leiterbahnen oben,
    # nur eingesteckt -> Molex 52807-1610 (liegend, THT, Non-ZIF, Kontakte oben) wie das Original
    j = Part("Connector_Generic", "Conn_01x16", tag="j_pwr", value="Molex 52807-1610 Folientastatur",
             footprint="esp-hardware:Molex_52807-1610_1x16_P1.00mm_Horizontal")
    btn = Net("PWR_BTN")
    for n in range(1, 17):
        j[n] += NC
    j[1] += gnd                 # LED-Kathoden, Innenkontakt Power
    j[3] += gnd                 # doppelt geführt
    raw = Net("PWR_RAW")
    j[2] += raw                 # Außenring aller Tasten (Pin 2 und 4 parallel)
    j[4] += raw
    # Entstörung des Folienkabels (Antenne): TVS 24 V und 10 nF direkt am Stecker, dahinter 100R
    Part("Device", "D_TVS", tag="d_pwr_tvs", value="24V TVS bidirektional SOD-323",
         footprint="Diode_SMD:D_SOD-323")[1, 2] += raw, gnd
    cap("c_pwr_f", "10nF 50V")[1, 2] += raw, gnd
    res("r_pwr_f", "100")[1, 2] += raw, btn
    Part("Device", "R", tag="r_pwr_pu", value="4.7k 1/4W",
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
    return j


# Folientastatur: Tasten Start, OK, Kalender, Home und fünf LEDs
KEYPAD_KEYS = {"start": 7, "ok": 9, "kalender": 11, "home": 13}      # Innenkontakt
KEYPAD_LEDS = {"power": 5, "start": 8, "ok": 10, "kalender": 12, "home": 14}   # Anode
KEYPAD_LED_POWER_K = 6     # Kathode der Power-LED (eigene Leitung)


def keypad(j, gnd, keys, leds):
    """Die vier übrigen Tasten verbinden beim Drücken ihren Innenkontakt mit dem Außenring
    (Pin 2/4, über 4,7k + 100R an VBAT, also 15-21 V). Je Taste ein Teiler 100k/22k an
    einen 5-V-toleranten STM32-Pin: 21 V -> 3,8 V, 15 V -> 2,7 V, 13 V -> 2,3 V; sonst
    0 V über die 22k (hoch = gedrückt). Der Teiler belastet Pin 2 nur mit 122k: Pin 2 bleibt
    bei ca. 0,97 VBAT, der Ein-Schalter reagiert nicht. Die LEDs haben eine gemeinsame
    Kathode an Pin 1/3 (Masse), die Power-LED eine eigene an Pin 6 (hier ebenfalls Masse);
    Anoden über 47R an je einen GPIO. Gemessen: ca. 11 mA bei 3,3 V direkt, also bleibt der
    GPIO-Strom sicher darunter (ob auf der Folie ein Vorwiderstand sitzt, ist offen)."""
    j[KEYPAD_LED_POWER_K] += gnd
    for name, pin in KEYPAD_KEYS.items():
        raw = Net(f"KEY_{name.upper()}_RAW")
        j[pin] += raw
        res(f"r_key_{name}_s", "100k")[1, 2] += raw, keys[name]
        res(f"r_key_{name}_pd", "22k")[1, 2] += keys[name], gnd
    for name, pin in KEYPAD_LEDS.items():
        a = Net(f"LED_{name.upper()}_A")
        j[pin] += a
        res(f"r_led_{name}", "47")[1, 2] += leds[name], a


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
    """Pin-Tausch der Motoren (Datei von tools/pin_swap.py)."""
    if PIN_SWAP_FILE.exists() and os.environ.get("MINIMO_PIN_SWAP", "1") != "0":
        return json.loads(PIN_SWAP_FILE.read_text())
    return {"sets": [0, 1, 2], "perm": {}, "nfault": [0, 1, 2]}


def mcu(v3v3, gnd, sig):
    u = Part("MCU_ST_STM32G4", "STM32G474VETx", tag="mcu", value="STM32G474VET3",
             footprint="Package_QFP:LQFP-100_14x14mm_P0.5mm")
    for pin in u["VDD"]:
        pin += v3v3
    for pin in u["VSS"]:
        pin += gnd
    # VBAT ohne Batterie an VDD mit 100 nF (AN5093); VDDA/VREF+ über eine
    # Ferritperle getrennt, weil die ADCs die Motorströme messen
    u["VBAT"] += v3v3
    v3v3a = Net("+3V3A")
    v3v3a.drive = POWER
    u["VDDA"] += v3v3a
    u["VREF+"] += v3v3a
    Part("Device", "FerriteBead_Small", tag="fb_vdda", value="BLM18PG121SN1 (120R, 2 A)",
         footprint="Inductor_SMD:L_0603_1608Metric")[1, 2] += v3v3, v3v3a
    cap("c_mcu_vbat", "100nF")[1, 2] += v3v3, gnd
    u["VSSA"] += gnd
    for i in range(5):
        cap(f"c_vdd{i+1}", "100nF")[1, 2] += v3v3, gnd
    cap("c_vdd_bulk", "4.7uF")[1, 2] += v3v3, gnd
    cap("c_vdda", "1uF")[1, 2] += v3v3a, gnd
    cap("c_vdda_hf", "100nF")[1, 2] += v3v3a, gnd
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
    j_pwr = power_switch(vbat, v3v3, gnd, en_3v3, pwr_hold, pwr_btn)
    tp.battery_sense(bat_prot, v3v3, gnd, vbat_sense, bat_id, bat_ntc)
    Part("Device", "C_Polarized", tag="c_bulk_sys", value="470uF 35V",
         footprint=FP_ELKO)[1, 2] += vbat, gnd

    dock_sense = Net("DOCK_SENSE")
    dock_input(gnd, dock_in, dock_sense)
    ctl = {"stat": Net("CHG_STAT"), "acok": Net("CHG_nACOK"), "off": Net("CHG_OFF"),
           "ibat": Net("IBAT_SENSE")}
    charger_mp2759(gnd, v3v3, dock_in, vbat, bat_prot, ctl)
    chg_pins = {"PD3": ctl["acok"], "PD4": ctl["stat"], "PD10": ctl["off"],
                "PC4": ctl["ibat"]}     # PC4 = ADC2_IN5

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
        "pi_bclk": "PI_GPIO18", "pi_lrclk": "PI_GPIO19", "pi_din": "PI_GPIO21",
        "amp_sd": "AMP_EN",
    }.items()}
    raspberry_pi(v5, gnd, s)
    haube = Net("HAUBE")
    nav_connector(v5, gnd, s["nav_tx"], s["nav_rx"], haube)
    imu(v3v3, gnd, s)

    # Die vier Säulen-Sensoren entfallen: Anheben und Stoß meldet der
    # Hall-Schalter der Nav-Platine unter dem Magneten der Haube (J10 Pin 3)
    halls = {"stop": Net("HALL_STOP")}
    hall_switches(v3v3, gnd, halls, entfallen=("s1", "s2", "s3", "s4"))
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
    # nFAULT. tools/pin_swap.py legt fest, welcher Satz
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

    ext_pins = ("PA4", "PA5", "PC5", "PC6", "PC9")
    ext = {p: Net(f"EXT_{p}") for p in ext_pins}
    jx = Part("Connector_Generic", "Conn_01x07", tag="j_ext", value="Erweiterung",
              footprint="Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical")
    jx[1] += v3v3
    for i, p in enumerate(ext_pins):
        jx[i + 2] += ext[p]
    jx[7] += gnd

    # Folientastatur: Tasten (hoch = gedrückt) und LEDs (hoch = an)
    keys = {k: Net(f"KEY_{k.upper()}") for k in KEYPAD_KEYS}
    leds = {k: Net(f"LED_{k.upper()}") for k in KEYPAD_LEDS}

    sig = {
        # Motoren (Pinsätze getauscht, siehe unten)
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
        # Folientastatur
        "PD1": keys["start"], "PF0": keys["ok"], "PC14": keys["kalender"],
        "PC15": keys["home"],
        "PD7": leds["power"], "PD8": leds["start"], "PD11": leds["ok"],
        "PF9": leds["kalender"], "PF10": leds["home"],
        # Sensoren, Summer
        "PE2": halls["stop"], "PE3": haube, "PE10": rain, "PD12": buzzer,
        # USB, Debug, LED
        "PA11": usb_dm, "PA12": usb_dp, "PE8": vbus_sense,
        "PA13": s["swdio"], "PA14": s["swclk"], "PF1": led,
        "NRST": s["nrst"], "BOOT0": s["boot0"],
        **ext,
    }
    mcu(v3v3, gnd, sig)
    # zuletzt angelegt, damit die Referenzen der übrigen Teile bleiben
    speaker_amp(v5, gnd, s)
    keypad(j_pwr, gnd, keys, leds)
    haube_to_drvoff(v3v3, gnd, haube, drvoff)


# ---------------------------------------------------------------------------
# LCSC-Teilenummern (JLCPCB-Bestückung), gesucht 2026-12-14 über lcsc.com/jlcpcb.com.
# Schlüssel: (Wert, Footprint). Ohne Eintrag (bei JLCPCB nicht geführt oder
# nicht eindeutig): Mini-Fit-Buchsen, Folienbuchse 52807-1610, Stiftleisten,
# Summer, SRP7028A-6R8M, 3,9-uH-Drossel – siehe
# docs/bestueckung-jlcpcb.md.
# ---------------------------------------------------------------------------
_R = "Resistor_SMD:R_0603_1608Metric"
_C = "Capacitor_SMD:C_0603_1608Metric"
_C1206 = "Capacitor_SMD:C_1206_3216Metric"
_SOT23 = "Package_TO_SOT_SMD:SOT-23"
_SOD123 = "Diode_SMD:D_SOD-123"
LCSC = {
    # Widerstände 0603
    ("160k", _R): "C22813", ("51k", _R): "C23196",   # Preferred / Basic
    ("3.6k", _R): "C22980", ("68k", _R): "C23231", ("82k", _R): "C23254",
    ("91k", _R): "C23265", ("680k 1%", _R): "C25822",
    ("33", _R): "C23140", ("47", _R): "C23182", ("100", _R): "C22775",
    ("330", _R): "C23138", ("1k", _R): "C21190", ("4.7k", _R): "C23162",
    ("5.1k", _R): "C23186", ("10k", _R): "C25804", ("12k", _R): "C22790",
    ("13k", _R): "C22797", ("20k", _R): "C4184", ("22k", _R): "C31850",
    ("33k", _R): "C4216", ("47k", _R): "C25819",
    ("64.9k", _R): "C514919",
    ("100k", _R): "C25803", ("165k", _R): "C227609",
    ("220k", _R): "C22961", ("0R (12 dB)", _R): "C21189",
    ("4.7k 1/4W", "Resistor_SMD:R_1206_3216Metric"): "C17936",   # Basic
    ("20m 1% (LVK12)", FP_SHUNT_1206): "C3954451",          # LVK12R020CER (0,25 %)
    # Akkushunt: Yageo PA2512FKE7T0R005E (2 Anschlüsse, 3 W, 50 ppm) statt des
    # nicht lieferbaren Vishay WSK2512 (4 Anschlüsse). Jede Kappe liegt auf
    # Kraft- und Messpad des Kelvin-Footprints, siehe docs/bestueckung-jlcpcb.md.
    ("5m 3W (PA2512)", FP_SHUNT_2512): "C728298",
    # Kondensatoren
    ("22pF", _C): "C1653", ("100pF", _C): "C14858", ("1nF", _C): "C1588", ("10nF 50V", _C): "C57112",
    ("47nF 50V X7R", _C): "C1622", ("100nF", _C): "C14663",
    ("100nF 50V", _C): "C14663",
    ("220nF 50V", "Capacitor_SMD:C_0805_2012Metric"): "C5378",  # X7R, Basic (0603: C64705 Extended)
    ("1uF", _C): "C15849", ("1uF 10V X7R", _C): "C15849", ("1uF 16V", _C): "C15849",   # Basic, 50 V X5R
    ("4.7uF", _C): "C19666", ("10uF 10V", _C): "C19702",
    ("22uF 6.3V", _C): "C59461",                              # 3,3-V-Ausgang, Basic
    ("22uF 10V X5R", _C): "C86295",
    ("1uF 50V", _C1206): "C1848", ("2.2uF 50V", _C1206): "C50254",
    ("10uF 50V", _C1206): "C13585", ("22uF 16V", _C1206): "C12891",
    ("10uF 50V", "Capacitor_SMD:C_1210_3225Metric"): "C13585",  # 1206-Teil (X5R, Basic) auf 1210-Pads
    ("47uF 50V", "Capacitor_SMD:CP_Elec_6.3x7.7"): "C182280",
    ("220uF 10V", "Capacitor_SMD:CP_Elec_6.3x7.7"): "C3342",
    # Halbleiter
    ("STM32G474VET3", "Package_QFP:LQFP-100_14x14mm_P0.5mm"): "C2970837",
    ("DRV8316CTRGFR", "esp-hardware:Texas_RGF0040E_VQFN-40-1EP_5x7mm_P0.5mm_EP3.52x5.52mm"): "C6602057",
    ("MP2759AGQ", FP_MP2759): "C3682898",                    # MP2759AGQ-0000-Z
    ("LMR33640DDDA", "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias"): "C1852154",
    ("AP63200WU", "Package_TO_SOT_SMD:TSOT-23-6"): "C2071868",
    ("LSM6DSVETR", "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y"): "C41785564",
    ("MAX98357AETE+", "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm"): "C910544",
    ("INA181A3", "Package_TO_SOT_SMD:SOT-23-6"): "C2652255",
    ("SRV05-4", "Package_TO_SOT_SMD:SOT-23-6"): "C7420376",   # Preferred
    ("AH1806-W", "Package_TO_SOT_SMD:SC-59"): "C126663",
    ("BC857", _SOT23): "C7420354", ("2N7002", _SOT23): "C8545", ("AO3401A", _SOT23): "C15127",
    ("SQD50P06-15L (-60 V)", "Package_TO_SOT_SMD:TO-252-2"): "C3281500",
    ("AOD4185 (-40 V)", "Package_TO_SOT_SMD:TO-252-2"): "C400894",
    ("B240A (2 A, 40 V)", "Diode_SMD:D_SMA"): "C8678",  # SS34 (3 A, 40 V, Basic) statt B240A
    ("SMBJ28CA (bidirektional)", "Diode_SMD:D_SMB"): "C19077583",
    ("SMBJ22CA", "Diode_SMD:D_SMB"): "C19077577",   # Preferred, bidirektional
    ("BAT54 / SOD-123", _SOD123): "C7502705",                 # BAT54W (Preferred)
    ("BZT52C8V2", _SOD123): "C19077406", ("BZT52C12", _SOD123): "C19077410",
    ("24V TVS bidirektional SOD-323", "Diode_SMD:D_SOD-323"): "C20615815",  # H24VND3BA (Preferred)
    ("grün", "LED_SMD:LED_0805_2012Metric"): "C2297",   # KT-0805G (Basic)
    # Induktivitäten, Sicherungen
    ("BLM18PG121SN1 (120R, 2 A)", "Inductor_SMD:L_0603_1608Metric"): "C14709",   # Basic
    ("47uH", "Inductor_SMD:L_Taiyo-Yuden_NR-40xx"): "C222886",  # NRS4018T470MDGJ
    ("10uH Isat>5A", FP_L_7028): "C2687402",                  # SRP7028A-100M
    ("3.3uH Isat>=6A", FP_L_7028): "C913186",                 # SRP7028A-3R3M
    ("6.8uH Isat>=2.7A", "Inductor_SMD:L_Taiyo-Yuden_NR-50xx"): "C7427137",  # ANR5040T6R8M 5x5
    # Steckverbinder
    ("USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"): "C165948",
    # Steckverbinder mit Durchsteckpins (Molex, JST, Stift- und Buchsenleisten,
    # J9-J11, J15), die übrigen Durchsteckteile (Sicherungshalter F1 Keystone 3568,
    # Elkos 470 uF C1/C12, siehe docs/bestellung-digikey.md) und die Sicherung F2 (Polyfuse 0,5 A, Bourns MF-NSMF050-2,
    # DigiKey MF-NSMF050-2CT-ND) werden von Hand gelötet: keine LCSC-Nummer
}


# Bestückt JLCPCB nicht: Durchsteckteile, Sicherung F2, Ladekontakte und Lötbrücken.
# Im Schaltplan „nicht in Stückliste“, auf der Platine auch „nicht in
# Positionsdateien“ (make_board.py, sync_fields.py).
HANDLOETEN = ("Connector_Molex:", "Connector_JST:", "Connector_PinHeader", "Connector_PinSocket",
              "esp-hardware:Molex_52807", "esp-hardware:Minimo_Ladekontakt", "Buzzer_Beeper:",
              "Capacitor_THT:", "Fuse:", "Jumper:")


def assign_lcsc():
    for part in builtins.default_circuit.parts:
        if str(part.footprint).startswith(HANDLOETEN):
            part.handloeten = True
        nr = LCSC.get((part.value, part.footprint))
        if nr:
            part.fields["LCSC"] = nr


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
          "c_3v3_out2", "r_3v3_fb1", "r_3v3_fb2", "c_3v3_ff", "r_vbat_hi", "r_vbat_lo", "c_vbat", "r_ntc_pu", "c_ntc",
          "r_id_pu", "c_id"):
    LAYOUT[t] = tp.LAYOUT[t]
LAYOUT["c_bulk_sys"] = g(204, 16, 0)
note(120, 6, "Akku 5S (15-21 V): Sicherung, Verpolschutz, TVS -> BAT_PROT")
note(120, 25, "3,3 V dauernd (AP63200WU)")
note(120, 43, "Akku: Spannung, NTC, Kennwiderstand")

# Mikrocontroller (Mitte)
LAYOUT["mcu"] = g(176, 112, 0, "LT")
row([f"c_vdd{i}" for i in range(1, 6)] + ["c_vdd_bulk", "c_vdda", "c_vdda_hf", "c_nrst",
                                           "r_boot0", "fb_vdda", "c_mcu_vbat"], 140, 166)
note(150, 66, "STM32G474VET3 (LQFP-100)")
note(138, 160, "Abblockkondensatoren, Reset, BOOT0")
LAYOUT["j_swd"] = g(226, 76, 0)
LAYOUT["j_ext"] = g(226, 92, 0)
row(["r_pwr_pu", "r_pwr_be", "r_pwr_b", "z_pwr", "r_pwr_en_pd", "d_pwr_btn", "d_pwr_hold",
     "r_pwr_s1", "r_pwr_s2", "r_pwr_f", "c_pwr_f", "d_pwr_tvs"], 340, 46, dx=10)
LAYOUT["q_pwr"] = g(440, 46, 0)
LAYOUT["j_pwr"] = g(340, 66, 0)
note(340, 34, "Ein/Aus: Power-Taster der Folie (Ring Pin 2+4 gegen Pin 1/3) mit Selbsthaltung über PD5, Taster lesen PD6 (hoch = gedrückt)")
row([f"r_key_{k}_{t}" for k in KEYPAD_KEYS for t in ("s", "pd")], 364, 72, dx=8)
row([f"r_led_{k}" for k in KEYPAD_LEDS], 364, 94, dx=8)
note(362, 62, "Tasten Start/OK/Kalender/Home: Teiler 100k/22k -> PD1 PF0 PC14 PC15 (hoch = gedrückt)")
note(362, 86, "LEDs Power/Start/OK/Kalender/Home: 47R von PD7 PD8 PD11 PF9 PF10, Kathoden Pin 1/3/6 = GND")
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
note(234, 28, "Lader MP2759A (Buck, 5S, 1,2 A, Eingang 1 A, Ladeschluss 20,75 V, Eingang ab 23,9 V gehalten)")
note(286, 76, "Akkustrom: INA181A3 am 5-mOhm-Shunt -> PC4")

# 5 V für Pi und Nav-Platine
LAYOUT["u_5v"] = g(256, 128, 0)
row(["c_5v_in1", "c_5v_in2", "c_5v_in_hf", "r_5v_en_hi", "r_5v_en_lo", "r_5v_off_pd"], 236, 146)
LAYOUT["q_5v_off"] = g(276, 146, 0)
LAYOUT["c_5v_bst"] = g(278, 122, 90)
LAYOUT["c_5v_vcc"] = g(284, 132, 0)
LAYOUT["l_5v"] = g(294, 126, 90)
row(["r_5v_fb1", "r_5v_fb2", "c_5v_out1", "c_5v_out2", "c_5v_out3", "c_5v_out4",
     "c_5v_bulk", "r_5v_pg"], 284, 146, dx=5)
note(234, 116, "5,1 V / 4 A für Pi und Nav-Platine (LMR33640), Mikrocontroller kann abschalten")

# Pi und Nav-Platine (unten rechts)
LAYOUT["j_pi"] = g(300, 190, 0, "A")
for i, n in enumerate((7, 8, 10, 29, 31, 37)):
    LAYOUT[f"r_pi_{n}"] = g(262, 168 + 4 * i, 90)
LAYOUT["u_amp"] = g(240, 202, 0)
row(["r_amp_sd", "r_amp_gain", "c_amp_vdd", "c_amp_hf"], 206, 212)
LAYOUT["j_spk"] = g(262, 202, 0, "R")
for i, n in enumerate((12, 35, 40)):
    LAYOUT[f"r_pi_{n}"] = g(214, 196 + 4 * i, 90)
note(202, 186, "Sprachausgabe: I2S-Verstärker MAX98357A am Pi (GPIO18/19/21, ein über GPIO16)")
note(202, 190, "Lautsprecher IP67 dicht ins Gehäuse geklebt, Summer bleibt für den Mikrocontroller")
note(256, 160, "Raspberry Pi 4/5, kopfüber auf der Buchse (Pi-Pin n = Pad n)")
LAYOUT["j_nav"] = g(232, 172, 0, "A")
LAYOUT["f_nav"] = g(244, 168, 90)
LAYOUT["c_nav"] = g(250, 176, 0)
note(226, 160, "Nav-Platine (wie J9 Wetterstation)")

# IMU, Hall-Schalter, Regen, Summer, USB (unten links)
LAYOUT["u_imu"] = g(30, 172, 0)
row(["c_imu_vdd", "c_imu_vddio", "c_imu_bulk"], 10, 168)
note(4, 158, "IMU LSM6DSVETR (SPI4), nahe der Radachse")
LAYOUT["u_hall_stop"] = g(64, 172, 0)
LAYOUT["r_hall_stop"] = g(60, 184, 0)
LAYOUT["c_hall_stop"] = g(66, 184, 0)
note(58, 158, "Hall-Schalter Stopptaste")
# Haube: Hall-Schalter auf der Nav-Platine (J10 Pin 3), hart auf DRVOFF
LAYOUT.update({"r_haube_pu": g(84, 180, 0), "c_haube": g(90, 186, 0),
               "d_haube": g(98, 176, 0)})
note(80, 166, "Haube (J10 Pin 3): Low = Magnet da,\nHigh = angehoben/Stoß -> DRVOFF", 1.27)
LAYOUT.update({"j_rain": g(138, 204, 0, "L"), "r_rain_pu": g(146, 204, 0),
               "c_rain": g(152, 204, 0)})
note(132, 196, "Regensensor")
LAYOUT.update({"bz": g(170, 204, 0), "d_bz": g(180, 204, 270), "q_bz": g(190, 210, 0),
               "r_bz_pd": g(184, 216, 0)})
note(164, 196, "Summer")
LAYOUT.update({"j_usb": g(20, 210, 0), "u_usb_esd": g(54, 210, 0),
               "r_usb_cc1": g(70, 206, 0), "r_usb_cc2": g(76, 206, 0),
               "r_usb_vbus_hi": g(84, 206, 0), "r_usb_vbus_lo": g(90, 206, 0),
               "c_usb_vbus": g(96, 206, 0)})
note(4, 196, "USB-C (Entwicklung am Desktop, STM32 USB FS)")


if __name__ == "__main__":
    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    build()
    assign_lcsc()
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
    title = "minimo – Hauptplatine"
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
