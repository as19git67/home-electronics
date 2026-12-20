"""
Feste Layout-Bausteine: DRV8316 (RGF, VQFN-40) und Lader MP2759A, je samt
Beschaltung.

Der Autorouter kommt an die 0,5-mm-Pins des DRV8316 schlecht heran: CP,
CPH/CPL, SW_BK und die INL-Pins bleiben sonst offen. Hier ist die Umgebung
eines Treibers einmal von Hand festgelegt (Lage der Kondensatoren und der
Spule, Pin-Ausgänge, Vias) und wird bei jedem Lauf für alle drei Treiber
gesetzt und gesperrt. Freerouting verbindet danach nur noch die Enden.

Koordinaten in mm im Footprint-System des DRV8316 bei Drehung 0 (y nach
unten, Pins 1-12 links von oben nach unten, 13-20 unten, 21-32 rechts von
unten nach oben, 33-40 oben von rechts nach links). Netze werden über Pads
angegeben: ("U", "8") ist Pin 8 des Treibers, ("c_cp", "2") Pad 2 von
m<n>_c_cp. Damit hängt der Baustein nicht an Netznamen.
"""
import math

import pcbnew

mm, tomm = pcbnew.FromMM, pcbnew.ToMM

# Bauteile: Name -> (Pad 1, Pad 2) in Baustein-Koordinaten. Drehung und
# Mittelpunkt ergeben sich daraus.
PARTS = {
    "c_fly": ((-4.6, 0.775), (-4.6, -0.775)),     # 1 CPH, 2 CPL
    "c_cp": ((-4.6, 2.325), (-4.6, 3.875)),       # 1 CP, 2 VBAT
    "c_vm_hf": ((-6.4, 2.325), (-6.4, 3.875)),    # 1 VBAT, 2 GND
    "c_vm": ((-7.075, 6.6), (-4.125, 6.6)),       # 1210: 1 VBAT, 2 GND
    "l_bk": ((-7.0, -3.9), (-4.2, -3.9)),         # 1 SW_BK, 2 5V_HALL
    "c_bk": ((-2.5, -6.375), (-2.5, -4.825)),     # 1 5V_HALL, 2 GND
    "c_vref": ((0.5, -4.775), (0.5, -6.325)),     # 1 3V3, 2 GND
    "c_avdd": ((4.4, 0.825), (4.4, 2.375)),       # 1 AVDD, 2 GND
}

U = "U"
# Leitungen auf F.Cu: (Netz-Pad, Breite, Punkte)
TRACKS = [
    # Ladungspumpe
    ((U, "6"), 0.2, [(-2.4, -0.25), (-3.5, -0.25), (-4.3, -0.6)]),             # CPL
    ((U, "7"), 0.2, [(-2.4, 0.25), (-3.5, 0.25), (-4.3, 0.6)]),                # CPH
    ((U, "8"), 0.2, [(-2.4, 0.75), (-3.1, 0.75), (-3.4, 1.05), (-3.4, 1.9), (-4.4, 2.4)]),  # CP
    # VM: Pins 9-11 zusammen, Via zur VBAT-Fläche, C_CP
    ((U, "9"), 0.25, [(-2.4, 1.25), (-2.75, 1.25)]),
    ((U, "10"), 0.25, [(-2.4, 1.75), (-2.75, 1.75)]),
    ((U, "11"), 0.25, [(-2.4, 2.25), (-2.75, 2.25)]),
    ((U, "9"), 0.3, [(-2.75, 1.25), (-2.75, 2.25), (-3.0, 2.25), (-3.25, 2.95)]),
    (("c_cp", "2"), 0.3, [(-4.3, 3.75), (-3.25, 2.95)]),
    # Buck: SW zur Spule zwischen C_FLY und Spule hindurch, FB an die Spule
    ((U, "5"), 0.25, [(-2.4, -0.75), (-3.1, -0.75)]),
    ((U, "5"), 0.4, [(-3.1, -0.75), (-3.95, -1.6), (-6.7, -1.6), (-7.0, -2.3)]),
    ((U, "3"), 0.25, [(-2.4, -1.75), (-3.4, -1.75), (-3.8, -2.15)]),
    (("c_bk", "1"), 0.4, [(-2.7, -6.4), (-3.9, -5.5)]),
    (("c_bk", "2"), 0.3, [(-2.6, -4.6), (-3.1, -3.3)]),
    # Abblockkondensatoren VM: Pads auf Vias
    (("c_vm_hf", "1"), 0.3, [(-6.4, 2.325), (-6.4, 1.2)]),
    (("c_vm_hf", "2"), 0.3, [(-6.4, 3.875), (-7.45, 3.9)]),
    (("c_vm", "1"), 0.4, [(-7.075, 5.9), (-8.25, 5.9)]),
    (("c_vm", "1"), 0.4, [(-7.075, 7.3), (-8.25, 7.3)]),
    (("c_vm", "2"), 0.4, [(-4.125, 5.9), (-2.95, 5.9)]),
    (("c_vm", "2"), 0.4, [(-4.125, 7.3), (-2.95, 7.3)]),
    # Strommessung und VREF nach oben heraus
    ((U, "40"), 0.2, [(-1.75, -3.4), (-1.75, -7.6)]),                          # SOA
    ((U, "39"), 0.2, [(-1.25, -3.4), (-1.25, -7.6)]),                          # SOB
    ((U, "38"), 0.2, [(-0.75, -3.4), (-0.75, -7.6)]),                          # SOC
    ((U, "37"), 0.2, [(-0.25, -3.4), (-0.25, -4.1), (0.3, -4.65)]),            # VREF
    (("c_vref", "1"), 0.25, [(0.5, -4.775), (1.5, -5.0)]),
    (("c_vref", "2"), 0.3, [(0.5, -6.325), (0.5, -7.35)]),
    ((U, "33"), 0.2, [(1.75, -3.4), (1.75, -3.9), (2.55, -4.55)]),             # MODE
    # Steuereingänge: INHx auf Vias (weiter auf B.Cu), INLx als Kamm auf F.Cu
    ((U, "27"), 0.2, [(2.4, -0.25), (3.3, -0.25)]),
    ((U, "29"), 0.2, [(2.4, -1.25), (3.3, -1.25)]),
    ((U, "31"), 0.2, [(2.4, -2.25), (3.3, -2.25)]),
    ((U, "28"), 0.15, [(2.4, -0.75), (4.0, -0.75)]),
    ((U, "30"), 0.15, [(2.4, -1.75), (4.0, -1.75)]),
    ((U, "32"), 0.15, [(2.4, -2.75), (4.0, -2.75)]),
    ((U, "28"), 0.2, [(4.0, -0.75), (4.0, -2.75), (4.0, -3.5)]),
    # AVDD, nSLEEP, nFAULT, DRVOFF
    ((U, "25"), 0.25, [(2.4, 0.75), (4.4, 0.75)]),
    (("c_avdd", "1"), 0.25, [(4.4, 0.8), (5.45, 0.8)]),
    (("c_avdd", "2"), 0.3, [(4.4, 2.375), (5.45, 2.4)]),
    # je auf ein Via, damit keine der drei Leitungen eingeschlossen wird
    ((U, "23"), 0.2, [(2.4, 1.75), (3.65, 1.75), (3.65, 3.3), (4.35, 4.0)]),
    ((U, "22"), 0.2, [(2.4, 2.25), (3.2, 2.25), (3.2, 5.1)]),
    ((U, "21"), 0.2, [(2.4, 2.75), (2.6, 2.95), (2.6, 4.55), (2.5, 4.8)]),
    # Phasen: je zwei Pins zusammen, dann nach unten
    ((U, "13"), 0.25, [(-1.75, 3.4), (-1.75, 3.95), (-1.5, 4.2)]),
    ((U, "14"), 0.25, [(-1.25, 3.4), (-1.25, 3.95), (-1.5, 4.2)]),
    ((U, "13"), 0.6, [(-1.5, 4.2), (-1.5, 5.0)]),
    ((U, "16"), 0.25, [(-0.25, 3.4), (-0.25, 3.95), (0.0, 4.2)]),
    ((U, "17"), 0.25, [(0.25, 3.4), (0.25, 3.95), (0.0, 4.2)]),
    ((U, "16"), 0.6, [(0.0, 4.2), (0.0, 5.0)]),
    ((U, "19"), 0.25, [(1.25, 3.4), (1.25, 3.95), (1.5, 4.2)]),
    ((U, "20"), 0.25, [(1.75, 3.4), (1.75, 3.95), (1.5, 4.2)]),
    ((U, "19"), 0.6, [(1.5, 4.2), (1.5, 5.0)]),
]

# Vias: (Netz-Pad, x, y, Durchmesser, Bohrung)
VIAS = [
    ((U, "9"), -3.25, 2.95, 0.6, 0.3),           # VBAT
    (("c_bk", "2"), -3.1, -3.3, 0.6, 0.3),       # GND
    (("c_vm_hf", "1"), -6.4, 1.2, 0.6, 0.3),
    (("c_vm_hf", "2"), -7.45, 3.9, 0.6, 0.3),
    (("c_vm", "1"), -8.25, 5.9, 0.6, 0.3),
    (("c_vm", "1"), -8.25, 7.3, 0.6, 0.3),
    (("c_vm", "2"), -2.95, 5.9, 0.6, 0.3),
    (("c_vm", "2"), -2.95, 7.3, 0.6, 0.3),
    (("c_vref", "1"), 1.5, -5.0, 0.6, 0.3),      # 3V3
    (("c_vref", "2"), 0.5, -7.35, 0.6, 0.3),     # GND
    ((U, "33"), 2.55, -4.55, 0.6, 0.3),          # MODE
    ((U, "27"), 3.3, -0.25, 0.5, 0.3),           # INHA
    ((U, "29"), 3.3, -1.25, 0.5, 0.3),           # INHB
    ((U, "31"), 3.3, -2.25, 0.5, 0.3),           # INHC
    ((U, "28"), 4.0, -3.5, 0.6, 0.3),            # DRV_EN
    (("c_avdd", "1"), 5.45, 0.8, 0.6, 0.3),      # AVDD
    (("c_avdd", "2"), 5.45, 2.4, 0.6, 0.3),      # GND
    ((U, "23"), 4.35, 4.0, 0.5, 0.3),            # nSLEEP
    ((U, "22"), 3.2, 5.1, 0.5, 0.3),             # nFAULT
    ((U, "21"), 2.5, 4.8, 0.5, 0.3),             # DRVOFF
]

# GND-Pins mit kurzem Steg nach innen in das Thermal-Pad (dort Vias zur Fläche)
EP_STUB = 0.7

DRV = {"parts": PARTS, "tracks": TRACKS, "vias": VIAS, "ep": True}

# ---------------------------------------------------------------------------
# Lader MP2759A (FCQFN-19, 3x3): Leistungsteil nach Datenblatt dicht am IC.
# Links IN (1), PMID (2), SW (3) mit 1,7 mm langen Pads im 0,55-mm-Raster:
# IN nach oben zu C_IN und zur Schottky-Diode, PMID gerade nach links zu
# C_PMID, SW nach unten über C_BST zur Spule. PGND (5-7) auf zwei Vias.
# Übrige Pins (Einstellwiderstände, CSP/BATT) verbindet der Router.
# ---------------------------------------------------------------------------
CHG_PARTS = {
    "c_in": ((-2.3, -3.0), (-2.3, -5.95)),        # 1206: 1 DOCK_IN, 2 GND
    "d_pmid": ((-5.4, -2.75), (-5.4, -6.75)),     # SMA: 1 K (PMID), 2 A (DOCK_IN)
    "c_pmid": ((-3.825, 0.0), (-6.775, 0.0)),     # 1206: 1 PMID, 2 GND
    "c_bst": ((-1.0, 2.9), (-2.55, 2.9)),         # 0603: 1 BST, 2 SW
    "l": ((-6.9, 2.975), (-6.9, 8.425)),          # SRP7028A: 1 SW, 2 LOUT
    "r_sns": ((-2.4, 7.025), (-1.0, 7.025)),      # LVK12: 1 LOUT, 2 CSP, 3 BATT, 4 VBAT
}
CHG_TRACKS = [
    ((U, "1"), 0.25, [(-1.35, -0.55), (-1.8, -0.55), (-2.3, -1.05)]),         # IN
    ((U, "1"), 0.5, [(-2.3, -1.05), (-2.3, -2.5)]),
    (("c_in", "1"), 0.5, [(-3.0, -3.0), (-3.9, -3.9), (-3.9, -6.0), (-4.6, -6.7)]),
    ((U, "2"), 0.25, [(-1.35, 0.0), (-1.8, 0.0)]),                            # PMID
    ((U, "2"), 0.4, [(-1.8, 0.0), (-3.5, 0.0)]),
    (("c_pmid", "1"), 0.5, [(-4.0, -0.5), (-4.9, -1.6)]),
    ((U, "3"), 0.25, [(-1.35, 0.55), (-1.8, 0.55)]),                          # SW
    ((U, "3"), 0.3, [(-1.8, 0.55), (-2.6, 1.35)]),
    ((U, "3"), 0.5, [(-2.6, 1.35), (-2.6, 2.9), (-5.4, 2.9)]),
    ((U, "4"), 0.2, [(-1.1, 1.4), (-1.1, 2.6)]),                              # BST
    ((U, "5"), 0.2, [(-0.6, 1.4), (-0.6, 1.95)]),                             # PGND
    ((U, "6"), 0.2, [(-0.2, 1.4), (-0.2, 1.95)]),
    ((U, "7"), 0.2, [(0.2, 1.4), (0.2, 1.95)]),
    ((U, "5"), 0.25, [(-0.6, 1.95), (0.2, 1.95)]),
    ((U, "5"), 0.3, [(0.0, 1.95), (0.0, 3.4)]),
    (("c_in", "2"), 0.4, [(-2.3, -5.95), (-2.3, -7.1), (-2.95, -7.6)]),
    (("c_pmid", "2"), 0.4, [(-6.775, 0.0), (-7.95, 0.4)]),
    (("c_pmid", "2"), 0.4, [(-6.775, 0.0), (-7.95, -0.5)]),
    # Spule -> Shunt, Kelvin-Messleitungen CSP/BATT über B.Cu zum IC
    (("l", "2"), 0.5, [(-6.0, 7.6), (-2.4, 7.025)]),
    (("r_sns", "2"), 0.2, [(-1.0, 7.025), (0.4, 7.025)]),
    (("r_sns", "2"), 0.2, [(0.4, 7.025), (0.95, 6.4), (0.95, -2.5), (1.05, -2.6)], "B"),
    (("r_sns", "2"), 0.2, [(1.05, -2.6), (0.95, -2.25), (0.6, -1.9), (0.6, -1.4)]),
    ((U, "16"), 0.2, [(0.1, -1.4), (0.25, -2.6)]),                           # GND
    (("r_sns", "3"), 0.2, [(-1.0, 9.775), (0.4, 9.775)]),
    (("r_sns", "3"), 0.2, [(0.4, 9.775), (1.75, 8.4), (1.75, -1.05), (2.4, -1.7)], "B"),
    (("r_sns", "3"), 0.2, [(2.4, -1.7), (1.55, -1.1)]),
]
CHG_VIAS = [
    ((U, "5"), 0.0, 2.6, 0.6, 0.3),
    ((U, "5"), 0.0, 3.4, 0.6, 0.3),
    (("c_in", "2"), -2.3, -7.1, 0.6, 0.3),
    (("c_in", "2"), -2.95, -7.6, 0.6, 0.3),
    (("c_pmid", "2"), -7.95, 0.4, 0.6, 0.3),
    (("c_pmid", "2"), -7.95, -0.5, 0.6, 0.3),
    (("r_sns", "2"), 0.4, 7.025, 0.6, 0.3),       # CSP
    (("r_sns", "2"), 1.05, -2.6, 0.6, 0.3),
    ((U, "16"), 0.25, -2.6, 0.6, 0.3),
    (("r_sns", "3"), 0.4, 9.775, 0.6, 0.3),       # BATT
    (("r_sns", "3"), 2.4, -1.7, 0.6, 0.3),
]
CHG = {"parts": CHG_PARTS, "tracks": CHG_TRACKS, "vias": CHG_VIAS, "ep": False,
       "fit_pads": ("1", "5", "10", "15")}


# ---------------------------------------------------------------------------
# 3,3-V-Wandler AP63200WU (TSOT-23-6, gleiche Pins wie AP63203) nach
# Datenblatt DS41326, Abb. 25 „Recommended Layout“: Pins 1 FB, 2 EN, 3 VIN
# links von oben nach unten, 4 GND, 5 SW, 6 BST rechts von unten nach oben.
# - VIN-Kondensatoren direkt unter VIN/GND (100 nF zuerst, dann 10 µF),
#   VIN als Kupferfläche bis zu beiden Kondensatoren, Vias zur VBAT-Lage
# - GND-Fläche unter dem IC (zwischen den Pinreihen bis über das Gehäuse),
#   an GND-Pin, Eingangs- und Ausgangskondensatoren, viele Vias zur GND-Lage
#   und zur GND-Fläche auf B.Cu („bottom layer under the device as GND“)
# - SW als kompakte Fläche von Pin 5 zur Spule und zum Boot-Kondensator
# - VOUT-Fläche von der Spule zu den Ausgangskondensatoren
# - Teiler und FF-Kondensator links/oben direkt am FB-Pin, BST kurz
# Leistung ist hier gering (< 100 mA), die Flächen folgen trotzdem der Vorgabe.
# ---------------------------------------------------------------------------
BUCK_PARTS = {
    "c_3v3_in_hf": ((-1.675, 2.55), (-0.125, 2.55)),   # 0603: 1 VBAT, 2 GND
    "c_3v3_in": ((-3.075, 5.0), (-0.125, 5.0)),        # 1210: 1 VBAT, 2 GND
    "c_3v3_out1": ((3.175, 2.6), (1.625, 2.6)),        # 0603: 1 +3V3, 2 GND
    "c_3v3_out2": ((3.175, 4.2), (1.625, 4.2)),
    "l_3v3": ((3.6, -1.2), (7.2, -1.2)),               # NR-50xx: 1 SW, 2 +3V3
    "c_3v3_bst": ((1.7, -2.525), (1.7, -4.075)),       # 0603: 1 BST, 2 SW
    "r_3v3_fb2": ((-1.475, -2.6), (0.175, -2.6)),      # 0603: 1 FB, 2 GND
    "r_3v3_fb1": ((-3.0, -0.775), (-3.0, -2.425)),     # 0603: 1 +3V3, 2 FB
    "c_3v3_ff": ((-4.6, -0.825), (-4.6, -2.375)),      # 0603: 1 +3V3, 2 FB
}
BUCK_TRACKS = [
    ((U, "1"), 0.25, [(-1.475, -0.95), (-1.475, -2.6)]),                        # FB
    (("r_3v3_fb2", "1"), 0.25, [(-1.475, -2.6), (-2.2, -2.6), (-2.4, -2.425), (-3.0, -2.425)]),
    (("c_3v3_ff", "2"), 0.25, [(-3.0, -2.425), (-4.6, -2.375)]),
    (("c_3v3_ff", "1"), 0.3, [(-4.6, -0.825), (-3.0, -0.775)]),                 # +3V3 am Teiler
    ((U, "6"), 0.3, [(1.4, -0.95), (1.7, -1.35), (1.7, -2.525)]),               # BST
    # VOUT-Abgriff für den Teiler: über dem Baustein vorbei in die VOUT-Fläche
    # (sonst blieb diese Verbindung beim Routen gelegentlich offen)
    (("c_3v3_ff", "1"), 0.3, [(-4.6, -0.825), (-5.4, -1.6), (-5.4, -5.2), (5.3, -5.2),
                              (5.3, -4.3)]),
]
BUCK_VIAS = [
    # GND: über dem IC, am GND-Pin, zwischen Eingangs- und Ausgangskondensatoren
    ((U, "4"), 0.0, -1.75, 0.6, 0.3),
    ((U, "4"), 1.55, 1.65, 0.6, 0.3),
    ((U, "4"), 0.75, 2.65, 0.6, 0.3),
    ((U, "4"), 0.75, 3.75, 0.6, 0.3),
    ((U, "4"), 0.75, 4.85, 0.6, 0.3),
    ((U, "4"), 0.75, 5.95, 0.6, 0.3),
    ((U, "4"), 1.65, 5.55, 0.6, 0.3),
    ((U, "4"), 1.65, 6.55, 0.6, 0.3),
    # VIN zur VBAT-Lage
    ((U, "3"), -2.8, 1.2, 0.6, 0.3),
    ((U, "3"), -3.9, 1.2, 0.6, 0.3),
    ((U, "3"), -1.6, 4.2, 0.6, 0.3),
    ((U, "3"), -1.6, 5.9, 0.6, 0.3),
    ((U, "3"), -4.05, 3.3, 0.6, 0.3),
    ((U, "3"), -1.4, 1.6, 0.6, 0.3),         # direkt am VIN-Pin
]
# Flächen: (Netz-Pad, Lage, Punkte); auf F.Cu ohne Wärmefallen (voll angebunden)
BUCK_ZONES = [
    ((U, "3"), "F", [(-4.6, 0.55), (-0.45, 0.55), (-0.45, 1.5), (-0.95, 1.5),
                     (-0.95, 6.85), (-4.6, 6.85)]),                                  # VIN
    ((U, "4"), "F", [(-0.3, -3.35), (0.85, -3.35), (0.85, -1.55), (0.3, -1.55),
                     (0.3, 0.6), (2.2, 0.6), (2.2, 7.0), (-0.7, 7.0),
                     (-0.7, 1.45), (-0.3, 1.45)]),                                    # GND
    ((U, "5"), "F", [(0.4, -0.35), (2.3, -0.35), (2.3, -3.45), (1.15, -3.45),
                     (1.15, -4.6), (4.6, -4.6), (4.6, 1.0), (2.3, 1.0), (2.3, 0.35),
                     (0.4, 0.35)]),                                                   # SW
    (("l_3v3", "2"), "F", [(4.95, -4.6), (8.6, -4.6), (8.6, 5.3), (2.45, 5.3),
                           (2.45, 1.45), (4.95, 1.45)]),                              # VOUT
    ((U, "4"), "B", [(-6.0, -5.4), (9.4, -5.4), (9.4, 7.3), (-6.0, 7.3)]),           # GND unten
]


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------------------
# 5-V-Wandler LMR33640DDDA (U4, HSOIC-8 DDA mit Thermal-Pad) nach TI SNVSAX3,
# Abb. 10-2 „Example Layout for HSOIC (DDA) Package“: Pins 1 GND, 2 VIN,
# 3 EN, 4 PG links von oben nach unten, 5 FB, 6 VCC, 7 BOOT, 8 SW rechts von
# unten nach oben, 9 Thermal-Pad (GND, Vias im Footprint).
# - CHF (220 nF) direkt an VIN/GND, daneben die zwei CIN (10 µF), VIN-Fläche
#   mit Vias zur VBAT-Lage
# - Spule über dem IC: SW-Fläche kurz von Pin 8 zur Spule, CBOOT daneben
# - VOUT-Fläche von der Spule zu den vier COUT, deren GND-Seite zur
#   GND-Fläche zwischen COUT und CIN („GND heatsink“) mit Via-Reihe
# - GND-Fläche um das Thermal-Pad, unter dem IC weiter nach unten und
#   zwischen den Spulenpads; CVCC an Pin 6 mit eigenen GND-Vias
# - Rückkopplung RFBB/RFBT direkt unter FB, VOUT-Abgriff legt der Router
# - GND-Fläche auf B.Cu unter dem ganzen Wandler
# ---------------------------------------------------------------------------
BUCK5_PARTS = {
    "c_5v_in_hf": ((-4.85, -0.5), (-4.85, -2.4)),       # 0805: 1 VBAT, 2 GND
    "c_5v_in1": ((-7.55, 0.2), (-7.55, -2.75)),         # 1210: 1 VBAT, 2 GND
    "c_5v_in2": ((-10.9, 0.2), (-10.9, -2.75)),
    "l_5v": ((4.225, -6.5), (-1.225, -6.5)),            # SRP7028A: 1 SW, 2 +5V
    "c_5v_out1": ((-4.3, -7.675), (-4.3, -4.725)),      # 1206: 1 +5V, 2 GND
    "c_5v_out2": ((-6.8, -7.675), (-6.8, -4.725)),
    "c_5v_out3": ((-9.3, -7.675), (-9.3, -4.725)),
    "c_5v_out4": ((-11.8, -7.675), (-11.8, -4.725)),
    "c_5v_bst": ((4.6, -0.3), (4.6, -1.85)),            # 0603: 1 BOOT, 2 SW
    "c_5v_vcc": ((4.575, 1.3), (6.125, 1.3)),           # 0603: 1 VCC, 2 GND
    "r_5v_fb2": ((2.7, 3.5), (2.7, 5.15)),              # 0603: 1 FB, 2 GND (RFBB)
    "r_5v_fb1": ((4.3, 5.15), (4.3, 3.5)),              # 0603: 1 +5V, 2 FB (RFBT)
}
BUCK5_TRACKS = [
    ((U, "7"), 0.4, [(3.2, -0.635), (4.0, -0.635), (4.6, -0.3)]),             # BOOT
    ((U, "6"), 0.4, [(3.2, 0.635), (3.9, 0.635), (4.575, 1.3)]),              # VCC
    ((U, "5"), 0.25, [(2.7, 1.905), (2.7, 3.5)]),                              # FB
    ((U, "5"), 0.25, [(2.7, 3.5), (4.3, 3.5)]),
]
BUCK5_VIAS = (
    # GND: Reihe zwischen COUT und CIN, am GND-Pin, unter dem IC, zwischen den
    # Spulenpads, an CVCC
    [((U, "1"), x, -3.75, 0.6, 0.3) for x in (-12.2, -10.9, -9.6, -8.3, -7.0, -5.7, -4.4)]
    + [((U, "1"), x, y, 0.6, 0.3) for x, y in (
        (-3.6, -2.9), (-1.0, 3.3), (0.3, 3.3), (-1.0, 4.6), (-1.0, 5.9), (0.5, 5.9), (1.9, 6.1),
        (1.15, -5.2), (1.15, -6.5), (1.15, -7.8), (7.0, 0.9), (7.0, 1.9))]
    # VIN zur VBAT-Lage
    + [((U, "2"), x, 1.3, 0.6, 0.3) for x in (-12.2, -10.9, -9.6, -8.3, -7.0)]
    # auch am Pin/CHF, damit beide Teile der VIN-Fläche sicher an der VBAT-Lage hängen
    + [((U, "2"), -3.8, -0.45, 0.6, 0.3)]
)
BUCK5_ZONES = [
    ((U, "1"), "F", _rect(-12.9, -6.35, -3.25, -1.35)),     # GND zwischen COUT und CIN
    ((U, "1"), "F", _rect(-3.25, -4.25, -1.6, -1.35)),      # GND am Pin 1
    ((U, "1"), "F", _rect(-1.6, -4.25, 1.6, 6.6)),          # GND um/unter dem Thermal-Pad
    ((U, "1"), "F", _rect(-1.6, 4.45, 3.3, 6.6)),           # GND an RFBB
    ((U, "1"), "F", _rect(0.75, -8.6, 1.6, -4.25)),         # GND zwischen den Spulenpads
    ((U, "1"), "F", _rect(5.6, 0.5, 7.4, 2.3)),             # GND an CVCC
    ((U, "2"), "F", _rect(-12.9, -1.05, -6.2, 1.7)),        # VIN an CIN
    ((U, "2"), "F", _rect(-6.2, -1.05, -1.85, 0.05)),       # VIN an CHF und Pin 2
    ((U, "8"), "F", _rect(1.95, -8.5, 5.95, -1.25)),        # SW
    (("l_5v", "2"), "F", _rect(-12.9, -8.7, 0.55, -6.65)),  # VOUT an COUT
    (("l_5v", "2"), "F", _rect(-2.95, -8.7, 0.55, -4.55)),  # VOUT an der Spule
    ((U, "1"), "B", _rect(-13.5, -10.5, 7.8, 7.0)),         # GND unten
]
BUCK5 = {"parts": BUCK5_PARTS, "tracks": BUCK5_TRACKS, "vias": BUCK5_VIAS, "zones": BUCK5_ZONES,
         "sperre": [(U, "1"), (U, "8"), (U, "2")], "sperre_b": _rect(-5.9, -5.4, 7.4, 6.8), "ep": False, "fit_pads": ("1", "4", "5", "8")}

BUCK = {"parts": BUCK_PARTS, "tracks": BUCK_TRACKS, "vias": BUCK_VIAS, "zones": BUCK_ZONES,
        "sperre": [(U, "4"), (U, "5"), (U, "3")], "ep": False, "fit_pads": ("1", "3", "4", "6")}


def _fit(fp, numbers=("1", "13", "21", "33")):
    """Abbildung Baustein -> Platine (nm) aus den Pads des Footprints."""
    pads = [p for p in fp.Pads() if p.GetNumber() in numbers]
    c = fp.GetPosition()
    best = None
    for k in range(4):
        a = math.radians(90 * k)
        ca, sa = round(math.cos(a)), round(math.sin(a))
        err = 0
        for p in pads:
            lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
            x = tomm(c.x) + ca * lx - sa * ly
            y = tomm(c.y) + sa * lx + ca * ly
            err += abs(x - tomm(p.GetPosition().x)) + abs(y - tomm(p.GetPosition().y))
        if best is None or err < best[0]:
            best = (err, ca, sa)
    err, ca, sa = best
    if err > 0.01:
        raise SystemExit(f"{fp.GetReference()}: Lage des Footprints nicht bestimmbar")
    cx, cy = tomm(c.x), tomm(c.y)
    return lambda x, y: pcbnew.VECTOR2I(mm(cx + ca * x - sa * y), mm(cy + sa * x + ca * y))


def _place_part(fp, p1, p2):
    """Teil so drehen und schieben, dass Pad 1 auf p1 und Pad 2 auf p2 liegt."""
    def pad(n):
        return next(p for p in fp.Pads() if p.GetNumber() == n).GetPosition()
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        o1, o2 = pad("1"), pad("2")
        if abs((o2.x - o1.x) - (p2.x - p1.x)) < mm(0.01) and abs((o2.y - o1.y) - (p2.y - p1.y)) < mm(0.01):
            fp.SetPosition(pcbnew.VECTOR2I(p1.x - o1.x, p1.y - o1.y))
            return
    raise SystemExit(f"{fp.GetReference()}: Pads passen nicht auf den Baustein")


def apply(board, drv, parts, spec=DRV, lock=True):
    """Baustein um den Footprint drv setzen. parts: Name -> Footprint.
    Gibt die neuen Leitungen und Vias zurück (für Sperrflächen beim Platzieren)."""
    T = _fit(drv, spec.get("fit_pads", ("1", "13", "21", "33")))
    for name, (a, b) in spec["parts"].items():
        _place_part(parts[name], T(*a), T(*b))

    def net(ref):
        fp = drv if ref[0] == U else parts[ref[0]]
        return next(p for p in fp.Pads() if p.GetNumber() == ref[1]).GetNet()

    items = []
    for ref, w, pts, *lay in spec["tracks"]:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(T(*a))
            t.SetEnd(T(*b))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.B_Cu if lay == ["B"] else pcbnew.F_Cu)
            t.SetNet(net(ref))
            t.SetLocked(lock)
            board.Add(t)
            items.append(t)
    for ref, x, y, d, drill in spec["vias"]:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(T(x, y))
        v.SetWidth(mm(d))
        v.SetDrill(mm(drill))
        v.SetNet(net(ref))
        v.SetLocked(lock)
        board.Add(v)
        items.append(v)
    # Flächen: Teilstücke gleichen Netzes und gleicher Lage zu einer Fläche
    # vereinigen (überlappende Flächen gleichen Netzes meldet die DRC sonst)
    merged = {}
    sperre = {net(r).GetNetname() for r in spec.get("sperre", [])}
    for ref, lay, pts in spec.get("zones", []):
        key = (net(ref).GetNetname(), lay)
        if key not in merged:
            merged[key] = (net(ref), pcbnew.SHAPE_POLY_SET())
        poly = pcbnew.SHAPE_POLY_SET()
        poly.NewOutline()
        for x, y in pts:
            q = T(x, y)
            poly.Append(q.x, q.y)
        merged[key][1].BooleanAdd(poly)
    for prio, ((name, lay), (nt, poly)) in enumerate(merged.items(), 1):
        poly.Simplify()
        z = pcbnew.ZONE(board)
        z.SetLayer(pcbnew.B_Cu if lay == "B" else pcbnew.F_Cu)
        z.SetNet(nt)
        z.SetZoneName(f"{name} {drv.GetReference()} {lay}")
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetLocked(lock)
        z.Outline().Append(poly)
        board.Add(z)
        if lay != "B":       # B.Cu-Fläche sperrt keine Bauteilplätze oben
            items.append(z)
        # Sperrfläche für fremde Leitungen (Vias bleiben erlaubt): Freerouting
        # routet sonst quer über die Flächen und zerschneidet sie. Gilt für die
        # GND-Fläche unten und für GND/SW/VIN oben; VOUT bleibt frei, weil der
        # Router dort die Netze nach außen führt. VIN ist auch gesperrt: eine
        # fremde Bahn trennte sonst den Teil am Pin von den Vias ab.
        if lay == "B" or name in sperre:
            k = pcbnew.ZONE(board)
            k.SetIsRuleArea(True)
            k.SetDoNotAllowTracks(True)
            k.SetDoNotAllowVias(False)
            k.SetDoNotAllowPads(False)
            k.SetDoNotAllowFootprints(False)
            k.SetDoNotAllowZoneFills(False)
            k.SetLayer(z.GetLayer())
            k.SetZoneName(f"Sperre {name} {drv.GetReference()} {lay}")
            k.SetLocked(lock)
            if lay == "B" and "sperre_b" in spec:
                # nur der Kern: die große Sperrfläche verengte die Wege der
                # übrigen Netze (offene Verbindungen beim Routen)
                kp = pcbnew.SHAPE_POLY_SET()
                kp.NewOutline()
                for x, y in spec["sperre_b"]:
                    q = T(x, y)
                    kp.Append(q.x, q.y)
                k.Outline().Append(kp)
            else:
                k.Outline().Append(poly)
            board.Add(k)
    if not spec["ep"]:
        return items
    # GND-Stege ins Thermal-Pad
    ep = next(p for p in drv.Pads() if p.GetNumber() == "41" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)
    for p in drv.Pads():
        if p.GetNetname() != ep.GetNetname() or p.GetNumber() == "41":
            continue
        lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
        if abs(lx) > 2.0:
            e = (lx - math.copysign(EP_STUB, lx), ly)
        else:
            e = (lx, ly - math.copysign(EP_STUB, ly))
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(T(lx, ly))
        t.SetEnd(T(*e))
        t.SetWidth(mm(0.2))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(p.GetNet())
        t.SetLocked(lock)
        board.Add(t)
        items.append(t)
    return items

# IMU LSM6DS3TR-C (LGA-14): VDD (8) und VDDIO (5) unter dem Gehäuse vorbei
# verbinden; der Router kommt sonst nicht zwischen die 0,5-mm-Pads
IMU = {"parts": {}, "ep": False, "fit_pads": ("1", "5", "8", "12"), "vias": [],
       "tracks": [((U, "5"), 0.2, [(-0.5, 0.912), (-0.5, 1.55), (1.45, 1.55), (1.45, 0.75)])]}

# USB-C (HRO TYPE-C-31-M-12): die doppelten D+/D- Pads sind verschränkt
# (B7 A6 A7 B6). D- unter dem Gehäuse (Mundseite) verbinden, D+ auf der
# Innenseite; damit bleibt A7 eingeschlossen und der Router nimmt B7.
# Ohne den Baustein blieb ein D+-Pad offen.
USB = {"parts": {}, "ep": False, "fit_pads": ("A5", "B5", "A8", "B8"), "vias": [],
       "tracks": [((U, "A7"), 0.2, [(0.25, -3.6), (0.25, -2.85), (-0.75, -2.85), (-0.75, -3.6)]),
                  ((U, "A6"), 0.2, [(-0.25, -4.5), (-0.25, -5.3), (0.75, -5.3), (0.75, -4.5)])]}


def qfp_fanout(board, fp, want, lock=True, row_a=0.55, row_b=1.4, via_d=0.5, drill=0.3):
    """Fan-out eines QFP: ausgewählte Signalpins (want(netname) -> bool)
    bekommen einen kurzen Steg nach außen auf ein Via, abwechselnd in zwei
    Reihen (gerade/ungerade Pinnummer), damit kein Pin zwischen den
    Ausgängen der Nachbarn eingeschlossen wird."""
    items = []
    c = fp.GetPosition()
    for p in fp.Pads():
        if not p.GetNetname() or not want(p.GetNetname()):
            continue
        lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
        sx, sy = tomm(p.GetSize().x), tomm(p.GetSize().y)
        if abs(lx) > abs(ly):
            n, half = (math.copysign(1, lx), 0.0), sx / 2
        else:
            n, half = (0.0, math.copysign(1, ly)), sy / 2
        d = half + (row_a if int(p.GetNumber()) % 2 == 0 else row_b)
        q = p.GetPosition()
        v = pcbnew.VECTOR2I(q.x + mm(n[0] * d), q.y + mm(n[1] * d))
        # Drehung des Footprints (nur 0° vorgesehen)
        if fp.GetOrientationDegrees() % 360:
            raise SystemExit("qfp_fanout: nur ungedrehte Footprints")
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(q)
        t.SetEnd(v)
        t.SetWidth(mm(0.15))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(p.GetNet())
        t.SetLocked(lock)
        board.Add(t)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(v)
        via.SetWidth(mm(via_d))
        via.SetDrill(mm(drill))
        via.SetNet(p.GetNet())
        via.SetLocked(lock)
        board.Add(via)
        items += [t, via]
    return items
