"""
Erzeugt kicad/hauptplatine_mp2759.kicad_pcb: Kontur der Originalplatine (kontur.py),
Bohrungen, 4 Lagen, alle Bauteile platziert. Danach routet Freerouting (siehe
route_board.sh) und finish_board.py legt Flächen an und verbreitert die
Leistungsleitungen.

Läuft mit dem Python von KiCad 10 (Modul pcbnew):
    python3 tools/make_board.py kicad/hauptplatine_mp2759.net out/tags.json [--force]

Koordinaten hier wie in kontur.py: mm, Blick auf die Bauteilseite (F.Cu),
Lasche links, Ursprung unten links, y nach oben. pt() rechnet in KiCad um.

Lagen: F.Cu Signale und Bauteile, In1.Cu GND-Fläche, In2.Cu VBAT-Fläche
(Systemschiene, Motoren), B.Cu Signale. Die Molex-Buchsen der Motoren und
des Akkus sitzen wie beim Original auf der Rückseite (B), der Pi steckt
kopfüber auf der Bauteilseite.
"""
import json
import math
import os
import sys
import uuid
from pathlib import Path

import pcbnew
import sexpdata

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import kontur  # noqa: E402

KICAD = ROOT / "kicad"
LIB = ROOT.parent.parent / "lib" / "kicad"
# Treiber: Beschaltung als fester Baustein (tools/drv_block.py); mit
# MINIMO_DRV_BLOCK=0 wie bisher frei an den Treiber gesetzt
DRV_BLOCK = os.environ.get("MINIMO_DRV_BLOCK", "1") != "0"
PROJECT = "hauptplatine_mp2759"
FP_SYS = Path(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
OX, OY = 20.0, 20.0
W, H = kontur.W, kontur.H

# --------------------------------------------------------------------------
# Raspberry Pi 4 kopfüber: um die Längsachse des Headers gewendet. Die USB-/
# Ethernet-Buchsen zeigen zur Heckkante, die Leiste liegt dadurch unten.
# fit_pads() prüft, dass Pi-Pin n geometrisch auf Pad n der Buchse fällt
# (der Footprint PinSocket ist schon für das Gegenstück gespiegelt).
# --------------------------------------------------------------------------
PI_X0, PI_Y0 = kontur.PI[0], kontur.PI[1]
PI_HOLES = [(PI_X0 + hx, PI_Y0 + (56.0 - hy)) for hx, hy in kontur.PI_HOLES]


def pi_pin_xy(n):
    """Lage von Pi-Pin n auf der Hauptplatine (Pi gewendet)."""
    k = (n - 1) // 2
    x = 32.5 - 24.13 + 2.54 * k
    y = 52.5 - 1.27 if n % 2 else 52.5 + 1.27     # Draufsicht auf den Pi
    return PI_X0 + x, PI_Y0 + (56.0 - y)          # gewendet


# --------------------------------------------------------------------------
# Feste Teile, deren Pads auf bestimmte Stellen fallen müssen:
# tag -> (Seite, {Pad: (x, y)}). Lage und Drehung sucht fit_pads().
# --------------------------------------------------------------------------
def minifit_targets(x, y, cols):
    return {str(num): p for p, num in kontur.pin_positions(x, y, cols, mirror=False)}


CONN = {c[3] + str(i): c for i, c in enumerate(kontur.CONNECTORS)}
_wheel_bottom, _bat, _wheel_top, _mower = kontur.CONNECTORS
FIXED_PADS = {
    "m2_j": ("B", minifit_targets(_wheel_bottom[0], _wheel_bottom[1], 4)),   # Rad links (unten)
    "j_bat": ("B", minifit_targets(_bat[0], _bat[1], 2)),
    "m3_j": ("B", minifit_targets(_wheel_top[0], _wheel_top[1], 4)),         # Rad rechts (oben)
    "m1_j": ("B", minifit_targets(_mower[0], _mower[1], 5)),                 # Mähmotor
    "j_pi": ("F", {str(n): pi_pin_xy(n) for n in (1, 2, 39, 40)}),
}

# Feste Lage ohne Pad-Vorgabe: tag -> (x, y, Drehung, Seite)
# Plus der Station am Kontakt oben (y = 70,35) angenommen, siehe docs.
PLACE = {
    "j_dock_p": (kontur.SLOTS[1][0], kontur.SLOTS[1][1], 0, "F"),
    "j_dock_n": (kontur.SLOTS[0][0], kontur.SLOTS[0][1], 0, "F"),
    "u_hall_stop": (kontur.STOP_SENSOR[0], kontur.STOP_SENSOR[1] - 1.0, 0, "F"),
    # Säulen der Schale: Lage vorläufig neben den Ø5,8-Bohrungen und an den
    # hinteren Ecken (Sensorpositionen des Originals noch nicht vermessen)
    "u_hall_s1": (7.0, 46.0, 0, "F"),
    "u_hall_s2": (37.0, 70.0, 0, "F"),
    "u_hall_s3": (105.0, 4.0, 0, "F"),
    "u_hall_s4": (100.0, 98.0, 0, "F"),
    "j_usb": (70.0, 3.6, 0, "F"),          # Buchse an der unteren Kante
    "j_nav": (112.0, 95.4, 180, "F"),      # Micro-Fit rechtwinklig, Steckseite zur oberen Kante
    "mcu": (72.0, 42.0, 45, "F"),
    "u_chg": (62.0, 84.0, 0, "F"),
    "u_imu": (150.0, 51.0, 0, "F"),        # nahe der Radachse, mittig zwischen den Rädern
    "fuse": (133.0, 12.0, 0, "F"),
    "c_bulk": (100.0, 46.0, 0, "F"),
    "c_bulk_sys": (100.0, 32.0, 0, "F"),
    "m1_drv": (142.0, 70.0, 0, "F"),
    "m3_drv": (178.0, 70.0, 0, "F"),
    "m2_drv": (178.0, 33.0, 180, "F"),
}

# Bereiche (x0, y0, x1, y1) in kontur-Koordinaten, der Reihe nach gepackt
def ch(n):
    p = f"m{n}"
    return [f"{p}_{t}" for t in (
        "c_vm", "c_vm_hf", "c_cp", "c_fly", "c_avdd", "l_bk", "c_bk", "r_mode", "r_nfault",
        "c_vref", "r_soa", "r_sob", "r_soc", "c_soa", "c_sob", "c_soc",
        "r_h1_pu", "r_h2_pu", "r_h3_pu", "r_h1", "r_h2", "r_h3", "c_h1", "c_h2", "c_h3",
        "jp_hall")]


GROUPS = [
    (["tvs_dock", "q_dock", "z_dock", "r_dock_gate", "r_dock_hi", "r_dock_lo", "c_dock_sense"],
     [(9.0, 43.0, 33.0, 66.0)]),
    (["chg_q1", "chg_q2", "chg_l", "chg_q3", "chg_q4", "chg_r_ac", "chg_c_in1", "chg_c_in2",
      "chg_c_in_hf", "chg_c_out1", "chg_c_out2", "chg_c_out_hf", "chg_c_vac"],
     [(68.0, 66.0, 86.0, 100.5), (40.0, 90.0, 68.0, 100.5)]),
    (["chg_c_bt1", "chg_c_bt2", "chg_d_bt1", "chg_d_bt2", "chg_c_regn",
      "chg_r_acp", "chg_r_acn", "chg_c_acp", "chg_c_acn", "chg_c_acd",
      "chg_r_uv1", "chg_r_uv2", "chg_r_uv3", "chg_r_srp", "chg_r_srn", "chg_c_srp", "chg_c_srn",
      "chg_c_srd", "chg_r_fb1", "chg_r_fb2", "chg_r_ichg_f", "chg_r_ichg", "chg_c_ichg",
      "chg_r_ilim_f", "chg_r_ilim", "chg_c_ilim", "chg_r_fsw", "chg_r_ts1", "chg_r_ts2",
      "chg_r_ce", "chg_r_scl", "chg_r_sda"],
     [(41.0, 67.0, 68.0, 90.0)]),
    (["c_vdd1", "c_vdd2", "c_vdd3", "c_vdd4", "c_vdd5", "c_vdd_bulk", "c_vdda", "c_vdda_hf",
      "c_nrst", "r_boot0", "r_en_pd", "r_nsleep_pd", "r_drvoff_pd", "d_drvoff", "q_stop",
      "led", "r_led"],
     [(58.0, 25.0, 90.0, 60.0)]),
    (["u_3v3", "l_3v3", "c_3v3_in", "c_3v3_in_hf", "c_3v3_bst", "c_3v3_out1", "c_3v3_out2",
     "r_3v3_fb1", "r_3v3_fb2", "c_3v3_ff"],
     [(36.0, 8.0, 60.0, 22.0)]),
    (["j_ext"], [(34.6, 0.8, 65.0, 7.5)]),
    (["j_pwr"], [(1.0, 1.0, 34.0, 12.0), (96.0, 1.0, 140.0, 12.0), (115.0, 96.0, 160.0, 101.0),
                 (36.0, 22.0, 56.0, 43.0), (60.0, 8.0, 92.0, 22.0)]),
    (["d_pwr_tvs", "c_pwr_f", "r_pwr_f"], [(60.0, 8.0, 92.0, 22.0)]),   # am Folienstecker
    (["q_pwr", "r_pwr_pu", "r_pwr_be", "r_pwr_b", "z_pwr", "r_pwr_en_pd", "d_pwr_btn",
      "d_pwr_hold", "r_pwr_s1", "r_pwr_s2"],
     [(60.0, 8.0, 92.0, 22.0), (12.0, 76.0, 33.0, 86.0),
                                              (92.0, 24.0, 125.0, 54.0), (125.0, 38.0, 165.0, 57.0)]),
    # Folientastatur: Tastenteiler und LED-Widerstände (nach dem Ein/Aus-Teil)
    ([f"r_key_{k}_{t}" for k in ("start", "ok", "kalender", "home") for t in ("s", "pd")]
     + [f"r_led_{k}" for k in ("power", "start", "ok", "kalender", "home")],
     # nicht zwischen die Bausteine M2/M3 (dort laufen deren Hall- und PWM-Leitungen)
     [(125.0, 38.0, 165.0, 57.0), (92.0, 24.0, 125.0, 54.0), (176.0, 74.0, 194.0, 90.0)]),
    (["j_swd", "j_stop", "j_rain", "r_rain_pu", "c_rain"], [(36.0, 22.0, 56.0, 43.0),
                                                                     (12.0, 66.0, 33.0, 76.0)]),
    (["u_usb_esd", "r_usb_cc1", "r_usb_cc2", "r_usb_vbus_hi", "r_usb_vbus_lo"],
     [(78.0, 2.0, 92.0, 22.0)]),
    (["u_5v", "l_5v", "c_5v_in1", "c_5v_in2", "c_5v_in_hf", "c_5v_bst", "c_5v_vcc",
      "r_5v_fb1", "r_5v_fb2", "c_5v_out1", "c_5v_out2", "c_5v_out3", "c_5v_bulk",
      "r_5v_pg", "r_5v_en_hi", "r_5v_en_lo", "q_5v_off", "r_5v_off_pd"],
     [(92.0, 2.0, 125.0, 24.0), (92.0, 54.0, 111.0, 66.0)]),
    (["q_rev", "z_rev", "r_rev_gate", "tvs", "chg_r_bat", "r_vbat_hi", "r_vbat_lo", "c_vbat",
      "r_ntc_pu", "c_ntc", "r_id_pu", "c_id"],
     [(140.0, 1.0, 172.0, 22.0), (125.0, 18.0, 140.0, 23.0)]),
    ([f"r_pi_{n}" for n in (7, 8, 10, 29, 31, 37, 12, 35, 40)] + ["f_nav", "c_nav"],
     [(115.0, 30.0, 165.0, 37.0)]),
    (["c_imu_vdd", "c_imu_vddio", "c_imu_bulk"], [(140.0, 44.0, 160.0, 56.0)]),
    (ch(1), [(124.0, 57.0, 162.0, 79.0)]),
    (ch(3), [(162.0, 57.0, 197.0, 79.0)]),
    (ch(2), [(162.0, 23.0, 197.0, 45.0)]),
    (["bz", "q_bz", "d_bz", "r_bz_pd"], [(88.0, 66.0, 112.0, 92.0)]),
    (["r_hall_stop", "c_hall_stop"], [(100.0, 88.0, 125.0, 101.0)]),
    (["r_hall_s1", "c_hall_s1"], [(2.0, 44.0, 9.0, 60.0)]),
    (["r_hall_s2", "c_hall_s2"], [(41.0, 61.0, 56.0, 67.0)]),
    (["r_hall_s3", "c_hall_s3"], [(108.0, 1.0, 125.0, 8.0)]),
    (["r_hall_s4", "c_hall_s4"], [(88.0, 92.0, 98.0, 101.0)]),
]

PACK_GAP = 1.2   # Abstand beim Packen der Gruppen (mm)
NEAR_GAP = 0.6
NEAR = []   # (tag, Anker[, Abstand]): Teil so nah wie möglich an das Pad des Ankers mit gemeinsamem Netz
# Lader MP2759A, dazu Platzierung nach den Layoutvorgaben der
# Datenblätter: Leistungsbauteile (Lader, 5 V, 3,3 V, DRV8316) und die
# Abblockkondensatoren des STM32 sitzen direkt an den Pins ihres ICs.
# 0603 und aufgelockert: übrige Teile mit mehr Abstand, an den ICs bleibt
# die Anordnung nach Datenblatt, aber mit etwas Luft für die Pin-Ausgänge
PACK_GAP, NEAR_GAP = 1.8, 0.8
PLACE["u_chg"] = (55.0, 82.0, 0, "F")
PLACE["u_5v"] = (97.0, 15.0, 0, "F")
PLACE["u_3v3"] = (44.0, 15.0, 0, "F")
PLACE["mcu"] = (72.0, 42.0, 0, "F")          # gerade statt 45° (Ausgänge, Abblockung)
# Stoppsensor 0,3 mm nach rechts: sonst zu dicht an der Nav-Buchse
PLACE["u_hall_stop"] = (PLACE["u_hall_stop"][0] + 0.3, *PLACE["u_hall_stop"][1:])
# Nav-Buchse stehend (Kabel von oben): rechts neben den Stoppsensor
PLACE["j_nav"] = (121.5, 94.8, 180, "F")
if DRV_BLOCK:
    # Bausteine M2/M3 aus der Sperrzone der Pi-Bohrungen
    PLACE["m3_drv"] = (178.0, 65.0, 0, "F")
    PLACE["m2_drv"] = (178.0, 35.0, 180, "F")
# Folienstecker und USB-C an die Schmalseite gegenüber der Lasche: nur dort
# sind sie im eingebauten Zustand erreichbar (Steckseite zum Rand)
# Folienbuchse Molex 52807-1610: Ursprung = Pin 1 (vordere Reihe), Steckseite
# 4,53 mm davor, 0,1 mm hinter der Kante; Pin 1 unten (von der Kante aus links)
PLACE["j_pwr"] = (W - 4.65, 40.5, 90, "F")
PLACE["j_usb"] = (W - 3.6, 26.0, 90, "F")
NEAR += [(t, "u_chg") for t in (
    "chg_c_pmid", "chg_d_pmid", "chg_c_in", "chg_c_bst", "chg_l", "chg_c_vcc",
    "chg_r_iset", "chg_r_ilim", "chg_r_cell", "chg_r_vb", "chg_r_vlim2", "chg_r_ntc2")]
NEAR += [("chg_r_sns", "chg_l"), ("chg_c_batt", "chg_r_sns"), ("chg_c_in_bulk", "chg_c_in"),
         ("chg_r_vlim1", "chg_r_vlim2"), ("chg_q_off", "chg_r_vlim2"),
         ("chg_r_off_pd", "chg_q_off"), ("chg_r_ntc1", "chg_r_ntc2")]
NEAR += [(t, "u_5v") for t in (
    "c_5v_in_hf", "c_5v_in1", "c_5v_in2", "c_5v_bst", "l_5v", "c_5v_vcc", "r_5v_fb2",
    "r_5v_pg", "r_5v_en_lo")]
NEAR += [("c_5v_out1", "l_5v"), ("c_5v_out2", "l_5v"), ("c_5v_out3", "l_5v"), ("c_5v_out4", "l_5v"),
         ("c_5v_bulk", "l_5v"), ("r_5v_fb1", "r_5v_fb2"), ("r_5v_en_hi", "r_5v_en_lo"),
         ("q_5v_off", "r_5v_en_lo"), ("r_5v_off_pd", "q_5v_off")]
# AP63200: Teiler und Kondensator an FB zuerst, direkt an den Pin (Datenblatt:
# "Place the feedback components as close to FB as possible")
NEAR += [(t, "u_3v3") for t in ("r_3v3_fb2", "r_3v3_fb1", "c_3v3_ff", "c_3v3_in_hf", "c_3v3_in",
                                "c_3v3_bst", "l_3v3")]
NEAR += [("c_3v3_out1", "l_3v3"), ("c_3v3_out2", "l_3v3")]
# Layout um U1 nach Datenblatt AP63200 (Abb. 25), Wunsch Anton 2026-12-18; Lage
# relativ zum IC in Platinenkoordinaten (x nach rechts, y nach unten), Drehung wie
# in KiCad: FF-Kondensator neben dem oberen Teilerwiderstand, BST-Kondensator
# oben rechts, Eingangskondensatoren direkt unter VIN/GND, Ausgangskondensatoren
# daneben
REL_U3V3 = {
    "r_3v3_fb1": (-3.35, 0.21, 90),
    "r_3v3_fb2": (-1.37, -2.94, 180),
    "c_3v3_ff": (-4.95, 0.21, 90),
    "c_3v3_bst": (2.31, -2.97, 90),
    "c_3v3_in": (-1.37, 2.94, 0),
    "c_3v3_in_hf": (-1.37, 5.2, 0),
    "c_3v3_out1": (2.3, 3.4, 90),
    "c_3v3_out2": (3.7, 3.4, 90),
}
for _t, (_dx, _dy, _r) in REL_U3V3.items():
    PLACE[_t] = (PLACE["u_3v3"][0] + _dx, PLACE["u_3v3"][1] - _dy, _r, "F")
NEAR = [n for n in NEAR if n[0] not in REL_U3V3]
NEAR += [(t, "mcu") for t in ("c_vdd1", "c_vdd2", "c_vdd3", "c_vdd4", "c_vdd5", "c_vdda_hf",
                              "c_vdda", "c_vdd_bulk", "c_nrst", "r_boot0", "fb_vdda",
                              "c_mcu_vbat")]
# Datenblatt DRV8316: je VM-Pin 100 nF; die zwei zusätzlichen sitzen neben dem Baustein
for _n in (1, 2, 3):
    NEAR += [(f"m{_n}_c_vm_hf{i}", f"m{_n}_drv", 1.0) for i in (2, 3)]
# Nach dem Packen der Gruppen: Abblockkondensatoren an ihre IC, deren Lage erst
# die Gruppe festlegt (INA181, USBLC6)
NEAR_LATE = [("c_ibat", "u_ibat"), ("r_ibat_f", "u_ibat"), ("c_ibat_f", "r_ibat_f"),
             ("c_usb_vbus", "u_usb_esd")]
if not DRV_BLOCK:
    for _n in (1, 2, 3):
        NEAR += [(f"m{_n}_{t}", f"m{_n}_drv", 1.0) for t in (
            "c_vm_hf", "c_vm", "c_cp", "c_fly", "c_avdd", "l_bk", "c_bk", "c_vref")]
_near_tags = {n[0] for n in NEAR + NEAR_LATE}
if DRV_BLOCK:
    _block_tags = {f"m{_n}_{t}" for _n in (1, 2, 3) for t in (
        "c_vm_hf", "c_vm", "c_cp", "c_fly", "c_avdd", "l_bk", "c_bk", "c_vref")}
    _block_tags |= {f"chg_{t}" for t in ("c_in", "d_pmid", "c_pmid", "c_bst", "l", "r_sns")}
    NEAR = [n for n in NEAR if n[0] not in _block_tags]
    _near_tags |= _block_tags
_MP_GROUPS = [
    (["u_ibat", "c_ibat", "r_ibat_ref1", "r_ibat_ref2", "r_ibat_f", "c_ibat_f"],
     [(125.0, 1.0, 140.0, 23.0), (140.0, 1.0, 172.0, 22.0), (92.0, 24.0, 125.0, 54.0)]),
]
GROUPS = [gr for gr in GROUPS if not gr[0][0].startswith("chg_")] + _MP_GROUPS
# Schutz/Filter an Folienstecker und USB-C jetzt an der Schmalseite
_near_edge = {"u_usb_esd": [(186.5, 12.0, 194.5, 40.0), (176.0, 8.0, 194.5, 24.0)],
              "d_pwr_tvs": [(186.5, 36.0, 193.5, 62.0), (176.0, 74.0, 194.0, 90.0)]}
GROUPS = [(tags_, _near_edge.get(tags_[0], regions)) for tags_, regions in GROUPS]
GROUPS = [([t for t in tags_ if t not in _near_tags and t not in PLACE], regions)
          for tags_, regions in GROUPS]
# chg_r_bat bleibt in der Akkugruppe

# Sprachausgabe: Verstärker und Lautsprecherstecker links neben dem Pi (nicht
# darunter, damit der Stecker bei montiertem Pi erreichbar bleibt); kurze
# Lautsprecherleitungen, I2S kommt von der Pi-Leiste
PLACE["u_amp"] = (100.0, 62.0, 0, "F")
PLACE["j_spk"] = (106.5, 60.25, 90, "F")   # Pin 1/2 gegenüber OUTP/OUTN
NEAR += [("c_amp_hf", "u_amp"), ("c_amp_vdd", "u_amp"), ("r_amp_gain", "u_amp"),
         ("r_amp_sd", "u_amp")]

# Bohrungen: Original (kontur.HOLES) und M2,5-Abstandshalter für den Pi
HOLES = [(x, y, d) for x, y, d, _ in kontur.HOLES] + [(x, y, 2.7) for x, y in PI_HOLES]
# Pi-Abstandshalter M2,5 (Sechskant 5 mm, über Eck 5,8 mm) und Schraubenkopf:
# um diese Bohrungen keine Bauteile (Radius 3,3 mm) und kein Kupfer (3,1 mm)
PI_KEEPOUT_PARTS, PI_KEEPOUT_CU = 3.3, 3.1


def hole_radius(x, y, d, parts=True):
    if (x, y) in PI_HOLES:
        return PI_KEEPOUT_PARTS if parts else PI_KEEPOUT_CU
    return d / 2 + (0.8 if parts else 0.45)

# Netzklassen: Breite für Freerouting; finish_board.py verbreitert danach
# die Leistungsnetze dort, wo Platz ist.
CLASSES = {
    # Name: (Breite, Via-Durchmesser, Bohrung, Muster)
    # 1,5 mm: Akku (Summe aller Motoren) und 5 V / 4 A für Pi und Nav-Platine
    "Leistung": (1.5, 1.0, 0.5, ["BAT_RAW", "BAT_FUSED", "BAT_PROT", "DOCK_RAW", "DOCK_IN",
                                 "CHG_VIN", "CHG_SW1", "CHG_SW2", "BUCK5V_SW", "+5V",
                                 "CHG_PMID", "CHG_SW", "CHG_CSP"]),
    # Motorphasen 0,8 mm (vorher 0,4 mm, etwa 1,5 A): 0,8 mm auf 35 µm Außenlage
    # trägt etwa 2,5 A bei 20 K Erwärmung (IPC-2152); Spitzen bis zur OCP sind kurz
    "Motor": (0.8, 1.0, 0.5, ["M?_OUT?"]),
    "Mittel": (0.4, 0.8, 0.4, ["VBAT", "+5V_NAV", "M?_SW_BK", "M?_5V_HALL",
                               "BUCK3V3_SW", "+3V3", "USB_VBUS", "CHG_REGN", "SPK_P", "SPK_N"]),
}
# Leistungsnetze des Laders 0,5 mm: passen ohne Verjüngung an die
# 0,25-mm-Pads des MP2759A (1,2 A Ladestrom, 1 A Eingang)
CLASSES["Lader"] = (0.5, 0.8, 0.4, ["DOCK_IN", "CHG_PMID", "CHG_SW", "CHG_LOUT"])
CLASSES["Leistung"] = (CLASSES["Leistung"][0], CLASSES["Leistung"][1], CLASSES["Leistung"][2],
                       [n for n in CLASSES["Leistung"][3] if n not in CLASSES["Lader"][3]])
LAGEN = 6 if os.environ.get("MINIMO_LAGEN") == "6" else 4
PLANES = (pcbnew.In1_Cu, pcbnew.In4_Cu) if LAGEN == 6 else (pcbnew.In1_Cu, pcbnew.In2_Cu)
SIGNAL = (0.2, 0.6, 0.3)
CLEARANCE = 0.15
ZONE_INSET = 0.4


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + H - y))


def from_pt(p):
    return pcbnew.ToMM(p.x) - OX, H - (pcbnew.ToMM(p.y) - OY)


def sym_uuid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(["sym", PROJECT, tag])))


def parse_netlist(path):
    data = sexpdata.loads(Path(path).read_text())
    S = lambda x: x.value() if isinstance(x, sexpdata.Symbol) else x  # noqa: E731
    kid = lambda n, name: next((c for c in n if isinstance(c, list) and S(c[0]) == name), None)  # noqa: E731
    comps, nets = {}, {}
    for c in kid(data, "components")[1:]:
        ref = kid(c, "ref")[1]
        comps[ref] = {
            "value": kid(c, "value")[1],
            "footprint": kid(c, "footprint")[1] if kid(c, "footprint") else "",
            "tstamp": kid(c, "tstamps")[1] if kid(c, "tstamps") else kid(c, "tstamp")[1],
            "fields": {S(f[1][1]): f[2] for f in (kid(c, "fields") or [])[1:]
                       if isinstance(f, list) and S(f[0]) == "field" and len(f) > 2
                       and S(f[1][1]) == "LCSC"},
        }
    for n in kid(data, "nets")[1:]:
        name = kid(n, "name")[1]
        for node in n:
            if isinstance(node, list) and S(node[0]) == "node":
                nets[(kid(node, "ref")[1], kid(node, "pin")[1])] = name
    return comps, nets


# Korrekturen für die JLCPCB-Bestückung, ausgewertet vom Fabrication Toolkit
# (Felder „FT Rotation Offset“ in Grad, gegen den Uhrzeigersinn, und „FT Position
# Offset“ „x,y“ in mm im Footprint-System, y nach oben), zusätzlich zu dessen
# eigener Tabelle (SOT-23: 180°). Ermittelt am 18.12.2026 aus dem Vergleich der
# KiCad-Pads mit den JLCPCB-Footprints (EasyEDA-Bibliothek, Ursprung = Bestückpunkt)
# und Antons Prüfung in der JLCPCB-Vorschau, siehe docs/bestueckung-jlcpcb.md.
FT_KORREKTUR = {
    "q_rev": (180, "-1.8,0"),       # TO-252-2 (AOD4185): Anker an der Lasche
    "q_dock": (180, "-1.8,0"),      # TO-252-2 (SQD50P06-15L)
    "j_usb": (None, "0,1.57"),      # USB-C HRO TYPE-C-31-M-12
    "u_usb_esd": (90, None),        # USBLC6-2SC6, SOT-23-6
    "chg_r_sns": (90, None),        # LVK12 (4 Pads)
    "u_hall_*": (180, None),        # AH1806-W, SC-59 (Pin 2 = GND einzeln)
    # Elkos CP_Elec (C182280, C3342): heben die 180° der FT-Tabelle für CP_Elec auf
    "chg_c_in_bulk": (180, None),
    "c_5v_bulk": (180, None),
}


def ft_korrektur(tag):
    k = FT_KORREKTUR.get(tag)
    if k is None:
        k = next((v for t, v in FT_KORREKTUR.items()
                  if t.endswith("*") and tag.startswith(t[:-1])), None)
    if k is None:
        return {}
    rot, pos = k
    out = {}
    if rot is not None:
        out["FT Rotation Offset"] = str(rot)
    if pos is not None:
        out["FT Position Offset"] = pos
    return out


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    libdir = LIB / f"{lib}.pretty" if lib == "esp-hardware" else FP_SYS / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(libdir), name)
    if fp is None:
        raise SystemExit(f"Footprint nicht gefunden: {fpid} ({libdir})")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def set_side(fp, side):
    if (side == "B") != (fp.GetLayer() == pcbnew.B_Cu):
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)


def fit_pads(fp, side, targets):
    """Drehung und Lage so wählen, dass die genannten Pads auf den Zielen
    liegen (Molex-Belegung und Pi-Buchse sind dadurch festgelegt)."""
    set_side(fp, side)
    best = None
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pt(0, 0))
        pads = {p.GetNumber(): from_pt(p.GetPosition()) for p in fp.Pads()}
        names = list(targets)
        ax, ay = pads[names[0]]
        tx, ty = targets[names[0]]
        dx, dy = tx - ax, ty - ay
        err = sum(math.hypot(pads[n][0] + dx - targets[n][0], pads[n][1] + dy - targets[n][1])
                  for n in names)
        if best is None or err < best[0]:
            best = (err, rot, dx, dy)
    err, rot, dx, dy = best
    if err > 0.05:
        raise SystemExit(f"{fp.GetReference()}: Pads passen nicht auf die Vorgabe (Fehler {err:.2f} mm)")
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pt(dx, dy))


def bbox_mm(fp, margin=0.0):
    """Belegte Fläche (Courtyard beider Seiten) in kontur-Koordinaten."""
    box = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        cy = fp.GetCourtyard(layer)
        if cy.OutlineCount():
            b = cy.BBox()
            box = b if box is None else box.Merge(b) or box
    if box is None:
        box = fp.GetBoundingBox(False)
    x0, y1 = from_pt(pcbnew.VECTOR2I(box.GetLeft(), box.GetTop()))
    x1, y0 = from_pt(pcbnew.VECTOR2I(box.GetRight(), box.GetBottom()))
    return (x0 - margin, y0 - margin, x1 + margin, y1 + margin)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside_board(b):
    x0, y0, x1, y1 = b
    if x0 < 0.6 or y0 < 0.6 or x1 > W - 0.6 or y1 > H - 0.6:
        return False
    if x0 < kontur.TAB_LEN:   # Lasche vorne ist schmaler
        return y0 > kontur.TAB_Y0 + 0.6 and y1 < kontur.TAB_Y0 + kontur.TAB_W - 0.6
    return True


class Placer:
    def __init__(self):
        self.taken = []
        for x, y, d in HOLES:
            r = hole_radius(x, y, d)
            self.taken.append((x - r, y - r, x + r, y + r))

    def add(self, fp):
        self.taken.append(bbox_mm(fp))

    def free(self, b):
        return inside_board(b) and not any(overlaps(b, t) for t in self.taken)

    def near(self, fp, anchor, claimed, gap=0.6, rmax=12.0):
        """fp so nah wie möglich an das Pad von anchor setzen, das ein Netz mit
        fp teilt (GND nur, wenn es nichts anderes gibt). Pads, an denen schon
        ein Teil sitzt, kommen zuletzt dran (Abblockkondensatoren verteilen)."""
        nets = {p.GetNetname() for p in fp.Pads() if p.GetNetname()}
        apads = [p for p in anchor.Pads() if p.GetNetname() in nets - {"GND"}]
        apads = apads or [p for p in anchor.Pads() if p.GetNetname() in nets]
        if not apads:
            raise SystemExit(f"{fp.GetReference()}: kein gemeinsames Netz mit {anchor.GetReference()}")
        free_pads = [p for p in apads if (anchor.GetReference(), p.GetNumber()) not in claimed]
        tp = (free_pads or apads)[0]
        claimed.add((anchor.GetReference(), tp.GetNumber()))
        tnet = tp.GetNetname()
        tx, ty = from_pt(tp.GetPosition())
        set_side(fp, "B" if anchor.GetLayer() == pcbnew.B_Cu else "F")
        forms = []
        for rot in (0, 90, 180, 270):
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(pt(0, 0))
            bx = bbox_mm(fp)
            pads = [from_pt(p.GetPosition()) for p in fp.Pads() if p.GetNetname() == tnet]
            forms.append((rot, bx, pads))
        r = 0.0
        while r <= rmax:
            n = max(8, int(2 * math.pi * r / 0.3))
            cands = []
            for k in range(n):
                a = 2 * math.pi * k / n
                cx, cy = tx + r * math.cos(a), ty + r * math.sin(a)
                for rot, (x0, y0, x1, y1), pads in forms:
                    box = (cx + x0 - gap / 2, cy + y0 - gap / 2, cx + x1 + gap / 2, cy + y1 + gap / 2)
                    if not self.free(box):
                        continue
                    d = min((math.hypot(cx + px - tx, cy + py - ty) for px, py in pads), default=r)
                    cands.append((d, rot, cx, cy))
            if cands:
                d, rot, cx, cy = min(cands)
                fp.SetOrientationDegrees(rot)
                fp.SetPosition(pt(cx, cy))
                self.add(fp)
                return
            r += 0.25
        raise SystemExit(f"Kein Platz in der Nähe für {fp.GetReference()}")

    def pack(self, fps, regions, gap=1.2):
        """Regal-Packen mit Hindernisprüfung: Reihen von oben nach unten."""
        rest = list(fps)
        for (x0, y0, x1, y1) in regions:
            left = []
            for fp in rest:
                fp.SetOrientationDegrees(0)
                done = False
                for rot in (0, 90):
                    fp.SetOrientationDegrees(rot)
                    fp.SetPosition(pt(0, 0))
                    bx0, by0, bx1, by1 = bbox_mm(fp)
                    w, h = bx1 - bx0, by1 - by0
                    y = y1 - h
                    while y >= y0 - 1e-6 and not done:
                        x = x0
                        while x + w <= x1 + 1e-6:
                            cand = (x, y, x + w, y + h)
                            if self.free((x - gap / 2, y - gap / 2, x + w + gap / 2, y + h + gap / 2)):
                                fp.SetPosition(pt(x - bx0, y - by0))
                                self.add(fp)
                                done = True
                                break
                            x += 0.5
                        y -= 0.5
                    if done:
                        break
                if not done:
                    left.append(fp)
            rest = left
            if not rest:
                break
        return rest


def add_outline(board):
    pts = kontur.OUTLINE + [kontur.OUTLINE[0]]
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)
    for x, y, d in HOLES:
        c = pcbnew.PCB_SHAPE(board)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE)
        c.SetCenter(pt(x, y))
        c.SetEnd(pt(x + d / 2, y))
        c.SetLayer(pcbnew.Edge_Cuts)
        c.SetWidth(mm(0.1))
        board.Add(c)


def check_hole_clearance(by_tag):
    """Kein Courtyard in der Sperrzone einer Bohrung (auch feste Bausteine)."""
    bad = []
    for tag, fp in by_tag.items():
        x0, y0, x1, y1 = bbox_mm(fp)
        for x, y, d in HOLES:
            r = hole_radius(x, y, d)
            cx, cy = min(max(x, x0), x1), min(max(y, y0), y1)
            if math.hypot(cx - x, cy - y) < r and not tag.startswith(("j_", "m1_j", "m2_j", "m3_j")):
                bad.append(f"{fp.GetReference()} ({tag}) an Bohrung ({x:.1f}, {y:.1f})")
    if bad:
        raise SystemExit("Bauteile in der Sperrzone: " + "; ".join(bad))


def add_hole_keepouts(board):
    """Sperrflächen um die Bohrungen: Freerouting kennt die Kreise auf
    Edge.Cuts nicht und legt sonst Bahnen zu dicht daran."""
    for x, y, d in HOLES:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetLayerSet(pcbnew.LSET.AllCuMask(LAGEN))
        ol = z.Outline()
        ol.NewOutline()
        r = hole_radius(x, y, d, parts=False)
        for k in range(16):
            a = 2 * math.pi * k / 16
            # Polygon außen um den Kreis (Sehnen nicht nach innen)
            rr = r / math.cos(math.pi / 16)
            px, py = pt(x + rr * math.cos(a), y + rr * math.sin(a)).x, pt(x + rr * math.cos(a), y + rr * math.sin(a)).y
            ol.Append(px, py)
        board.Add(z)


def outline_points(inset):
    """Kontur als Polygon, um inset nach innen versetzt (für Flächen)."""
    i = inset
    t0, t1 = kontur.TAB_Y0, kontur.TAB_Y0 + kontur.TAB_W
    L = kontur.TAB_LEN
    return [(i, t0 + i), (L + i, t0 + i), (L + i, i), (W - i, i), (W - i, H - i),
            (L + i, H - i), (L + i, t1 - i), (i, t1 - i)]


def write_netclasses():
    pro = KICAD / f"{PROJECT}.kicad_pro"
    data = json.loads(pro.read_text())

    def cls(name, width, via, drill, prio):
        return {"name": name, "clearance": CLEARANCE, "track_width": width,
                "via_diameter": via, "via_drill": drill,
                "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "priority": prio}
    classes = [cls("Default", *SIGNAL, 2147483647)]
    patterns = []
    for i, (name, (wd, via, drill, nets)) in enumerate(CLASSES.items()):
        classes.append(cls(name, wd, via, drill, i))
        patterns += [{"netclass": name, "pattern": n if n.startswith("+") else "/" + n}
                     for n in nets]
    data["net_settings"] = {"classes": classes, "meta": {"version": 4},
                            "netclass_patterns": patterns}
    data.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(
        {"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5,
         "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.2})
    pro.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[2]) if len(args) > 2 else KICAD / f"{PROJECT}.kicad_pcb"
    if out.exists() and "--force" not in sys.argv:
        raise SystemExit(f"{out} existiert schon – wird nicht überschrieben (--force).")
    comps, pin_net = parse_netlist(args[0])
    tags = json.loads(Path(args[1]).read_text())
    tag_of = {sym_uuid(t): t for t in tags}

    board = pcbnew.BOARD()
    # Lagen: 4 (F, In1 GND, In2 VBAT, B) oder mit MINIMO_LAGEN=6
    # (F, In1 GND, In2/In3 Signale, In4 VBAT, B)
    board.SetCopperLayerCount(LAGEN)
    for layer in PLANES:
        board.SetLayerType(layer, pcbnew.LT_POWER)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    by_tag = {}
    for ref, c in sorted(comps.items()):
        tag = tag_of.get(c["tstamp"].strip("/"))
        if not tag:
            raise SystemExit(f"Kein Tag für {ref} ({c['tstamp']})")
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)          # LCSC für die JLCPCB-Stückliste
            fp.GetField(fname).SetVisible(False)
        for fname, fval in ft_korrektur(tag).items():
            fp.SetField(fname, fval)          # Drehung/Versatz für JLCPCB (Fabrication Toolkit)
            fp.GetField(fname).SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        by_tag[tag] = fp

    placer = Placer()
    for tag, (side, targets) in FIXED_PADS.items():
        fit_pads(by_tag[tag], side, targets)
        placer.add(by_tag[tag])
    for tag, (x, y, rot, side) in PLACE.items():
        fp = by_tag[tag]
        set_side(fp, side)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pt(x, y))
        placer.add(fp)
    placed = set(FIXED_PADS) | set(PLACE)
    if DRV_BLOCK:
        import drv_block
        blocks = [(f"m{n}_drv", f"m{n}_", drv_block.DRV) for n in (1, 2, 3)]
        blocks.append(("u_chg", "chg_", drv_block.CHG))
        blocks.append(("u_imu", "imu_", drv_block.IMU))
        blocks.append(("j_usb", "usb_", drv_block.USB))
        for anchor, prefix, spec in blocks:
            parts = {k: by_tag[prefix + k] for k in spec["parts"]}
            items = drv_block.apply(board, by_tag[anchor], parts, spec)
            for fp in parts.values():
                placer.add(fp)
            for it in items:
                b = it.GetBoundingBox()
                (x0, y0), (x1, y1) = from_pt(b.GetOrigin()), from_pt(b.GetEnd())
                placer.taken.append((min(x0, x1) - 0.2, min(y0, y1) - 0.2,
                                     max(x0, x1) + 0.2, max(y0, y1) + 0.2))
            placed |= {prefix + k for k in parts}
        # Fan-out am STM32: alle Signalpins direkt am Pin auf ein Via (sonst
        # schließen die Nachbarn einzelne Pins ein); MINIMO_MCU_FANOUT=motor|0
        fan = os.environ.get("MINIMO_MCU_FANOUT", "all")
        if fan != "0":
            import re as _re
            # +3V3 ist keine Fläche: VDD-Pins ebenfalls mit Via
            skip = {"GND", "/NRST"}
            pat = _re.compile(r"^/?(M\d_|\+3V3$)") if fan == "motor" else _re.compile(".")
            items = drv_block.qfp_fanout(board, by_tag["mcu"],
                                         lambda n: n not in skip and bool(pat.match(n)))
            # IMU ebenso: ihre Pins liegen zwischen den Motorleitungen und
            # wurden sonst eingeschlossen (CS, MISO, INT2 offen)
            items += drv_block.qfp_fanout(board, by_tag["u_imu"],
                                          lambda n: n.lstrip("/").startswith("IMU_"))
            for it in items:
                b = it.GetBoundingBox()
                (x0, y0), (x1, y1) = from_pt(b.GetOrigin()), from_pt(b.GetEnd())
                placer.taken.append((min(x0, x1) - 0.2, min(y0, y1) - 0.2,
                                     max(x0, x1) + 0.2, max(y0, y1) + 0.2))
    claimed = set()
    for tag, anchor, *gap in NEAR:
        placer.near(by_tag[tag], by_tag[anchor], claimed, *(gap or [NEAR_GAP]))
        placed.add(tag)
    for tags_, regions in GROUPS:
        if not tags_:
            continue
        left = placer.pack([by_tag[t] for t in tags_], regions, gap=PACK_GAP)
        if left and PACK_GAP > 1.2:      # enge Bereiche: mit dem alten Abstand
            left = placer.pack(left, regions, gap=1.2)
        placed |= set(tags_)
        if left:
            raise SystemExit("Kein Platz für: " + ", ".join(f.GetReference() for f in left))
    for tag, anchor, *gap in NEAR_LATE:
        placer.near(by_tag[tag], by_tag[anchor], claimed, *(gap or [NEAR_GAP]))
        placed.add(tag)
    check_hole_clearance(by_tag)
    missing = set(by_tag) - placed
    if missing:
        raise SystemExit(f"Ohne Position: {sorted(missing)}")

    add_outline(board)
    add_hole_keepouts(board)

    # Flächen auf den Innenlagen: In1 GND, In2 VBAT
    for layer, net in zip(PLANES, ("GND", "/VBAT")):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets[net])
        z.SetZoneName(f"{net} {board.GetLayerName(layer)}")
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in outline_points(ZONE_INSET):
            ol.Append(mm(OX + x), mm(OY + H - y))
        board.Add(z)

    txt = pcbnew.PCB_TEXT(board)
    txt.SetText("minimo Hauptplatine")
    txt.SetLayer(pcbnew.B_SilkS)
    txt.SetMirrored(True)
    txt.SetPosition(pt(70.0, 64.0))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(2.0), mm(2.0)))
    board.Add(txt)

    board.Save(str(out))
    write_netclasses()
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
