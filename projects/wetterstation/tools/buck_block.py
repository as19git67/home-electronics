"""
Fester Layout-Baustein: Abwärtswandler U1 LMR16006Y-Q1 (24 V -> 5 V,
Bestückungsvariante Bewässerung) nach TI SNVSAC1, Abschnitt 11.1 und Abb. 15.
make_board.py setzt ihn, Freerouting verbindet nur noch VIN und +5V nach außen.

Koordinaten in mm im Footprint-System (SOT-23-6, Drehung 0, y nach unten):
Pins 1 CB, 2 GND, 3 FB links von oben nach unten, 4 SHDN, 5 VIN, 6 SW rechts von
unten nach oben. Abb. 15 des Datenblatts ist dazu um 90° gedreht: rechts in der
Abbildung = oben hier, unten in der Abbildung = rechts hier.

- Cin direkt an VIN (Pin 5), Diode direkt an SW (Pin 6), Spule gleich darüber
- Cout am Übergang Spule/Diode; Diode, Cin und Cout teilen sich eine kompakte
  GND-Fläche. Sie hängt nur an einer Stelle an der GND-Fläche der Platine: über
  die Via-Gruppe am GND-Pad von Cout (Punkt 5 der Vorgaben)
- GND-Pin des IC mit eigener kleiner Fläche und Vias (wie das Via in Abb. 15)
- CBOOT zwischen CB und SW-Fläche
- FB (feste 5-V-Ausführung, kein Teiler): Abgriff an der VOUT-Fläche hinter der
  Spule, außen herum an der spulenabgewandten Seite zum Pin
Alles liegt in Flächen. Leitungen gibt es nur vorübergehend (HILFE): Freerouting
versteht Flächen als fertige Lage und führte sonst alle GND-Leitungen der Platine
hierher. export_dsn.py lässt die Flächen deshalb weg, die Hilfsleitungen zeigen
dem Router die Verbindungen, finish_board.py entfernt sie wieder.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from layout_block import U  # noqa: E402


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


PARTS = {
    "c_buck_in": ((2.975, 1.1), (5.925, 1.1)),       # 1206: 1 VIN, 2 GND
    "d_buck": ((3.65, -2.1), (7.65, -2.1)),          # SMA: 1 Kathode SW, 2 GND
    "l_buck": ((2.6, -4.95), (2.6, -8.65)),          # 5040: 1 SW, 2 +5V
    "c_buck_out": ((6.6, -7.9), (6.6, -6.0)),        # 0805: 1 +5V, 2 GND
    "c_buck_cb": ((-1.14, -2.6), (-1.14, -4.15)),    # 0603: 1 CB, 2 SW
    "r_buck_shdn": ((2.35, 3.15), (0.7, 3.15)),      # 0603: 1 VIN, 2 SHDN
}
GND_VIAS = [
    # GND-Pin des IC
    (-2.35, 0.0), (-2.35, -0.9), (-2.35, -1.8),
    # einzige Anbindung der Leistungs-GND-Fläche, am GND-Pad von Cout
    (7.8, -6.3), (8.6, -6.3), (7.8, -5.5), (8.6, -5.5), (7.8, -4.7), (8.6, -4.7),
]
OUT = ("c_buck_out", "1")
# Übergabepunkte für den Router am Rand des Bausteins (auf beiden Lagen erreichbar)
VIN_VIAS = [(2.9, 4.8)]
OUT_VIAS = [(1.4, -10.5), (3.0, -10.5), (4.6, -10.5)]
ZONES = [
    # VIN: Pin 5 -> Cin, unten offen für die Zuleitung
    ((U, "5"), "F", _rect(0.5, -0.3, 2.4, 0.3)),
    ((U, "5"), "F", _rect(2.05, -0.3, 3.75, 5.4)),
    # SW: Pin 6 -> Diode, Spule, CBOOT
    ((U, "6"), "F", [(0.5, -0.65), (0.5, -3.55), (-1.65, -3.55), (-1.65, -4.75), (0.2, -4.75),
                     (0.2, -5.75), (4.95, -5.75), (4.95, -1.15), (1.85, -1.15), (1.85, -0.65)]),
    # Leistungs-GND: Cin, Diode, Cout
    ((U, "2"), "F", _rect(5.25, -3.4, 9.0, 2.1)),
    ((U, "2"), "F", _rect(5.6, -6.8, 9.0, -3.4)),
    # GND-Pin des IC
    ((U, "2"), "F", _rect(-2.7, -0.3, -0.45, 0.3)),
    ((U, "2"), "F", _rect(-2.7, -2.2, -2.0, 0.3)),
    # VOUT: Spule -> Cout, oben offen für die Ableitung
    (OUT, "F", _rect(0.3, -11.0, 9.0, -7.9)),
    (OUT, "F", _rect(5.5, -8.0, 9.0, -7.1)),
    # FB-Abgriff außen herum zu Pin 3
    (OUT, "F", _rect(-3.3, -11.0, 0.4, -10.6)),
    (OUT, "F", _rect(-3.3, -11.0, -2.95, 1.15)),
    (OUT, "F", _rect(-3.3, 0.75, -0.5, 1.15)),
    # CB und SHDN
    ((U, "1"), "F", _rect(-1.55, -3.0, -0.6, -0.7)),
    ((U, "4"), "F", _rect(0.5, 0.65, 1.1, 3.5)),
]
HILFE = [
    ((U, "5"), 0.4, [(1.14, 0.0), (2.975, 0.0), (2.975, 1.1), (2.35, 3.15), (2.9, 4.8)]),
    ((U, "6"), 0.4, [(1.14, -0.95), (1.6, -2.1), (3.65, -2.1), (2.6, -4.95), (-1.14, -4.15)]),
    ((U, "1"), 0.4, [(-1.14, -0.95), (-1.14, -2.6)]),
    ((U, "4"), 0.4, [(1.14, 0.95), (0.7, 3.15)]),
    (OUT, 0.4, [(6.6, -7.9), (6.6, -8.65), (2.6, -8.65), (3.0, -10.5)]),
    (OUT, 0.4, [(4.6, -10.5), (1.4, -10.5)]),
    (OUT, 0.25, [(1.4, -10.5), (0.9, -10.8), (-3.12, -10.8), (-3.12, 0.95), (-1.14, 0.95)]),
    ((U, "2"), 0.4, [(-1.14, 0.0), (-2.35, 0.0), (-2.35, -1.8)]),
    ((U, "2"), 0.4, [(5.925, 1.1), (7.65, -2.1), (7.8, -4.7), (7.8, -6.3), (6.6, -6.0)]),
    ((U, "2"), 0.4, [(7.8, -4.7), (8.6, -4.7), (8.6, -5.5), (7.8, -5.5)]),
    ((U, "2"), 0.4, [(7.8, -6.3), (8.6, -6.3)]),
    # unten: beide Via-Gruppen verbinden und aus der Sperrfläche herausführen
    ((U, "2"), 0.4, [(7.8, -4.7), (-2.35, -1.8), (-4.4, -1.8)], "B"),
]
SPEC = {
    "parts": PARTS, "tracks": HILFE, "zones": ZONES, "ep": False, "getrennt": True,
    "vias": [((U, "2"), x, y, 0.6, 0.3) for x, y in GND_VIAS]
    + [((U, "5"), x, y, 0.8, 0.4) for x, y in VIN_VIAS]
    + [(OUT, x, y, 0.8, 0.4) for x, y in OUT_VIAS],
    "fit_pads": ("1", "3", "4", "6"),
    # keine fremden Leitungen durch den Baustein und (untere Lage) darunter
    # auch die FB-Leitung liegt darin: der Laststrom geht nur an der VOUT-Fläche ab
    "sperre_f": [(-3.8, -11.4), (0.2, -11.4), (0.2, -10.0), (9.1, -10.0), (9.1, 4.2), (-3.8, 4.2)],
    "sperre_unten": _rect(-3.5, -10.0, 9.1, 4.2),
}
# Freerouting lässt Leitungen schon am Rand einer Fläche enden. finish_board.py
# verlängert VIN- und VOUT-Fläche deshalb nach außen über diese Enden hinweg.
RAND = [
    ((U, "5"), _rect(1.5, 5.0, 4.3, 6.0)),
    (OUT, _rect(0.3, -11.6, 9.0, -10.8)),
]
# Bereich, den finish_board.py aus der GND-Fläche der Oberseite ausspart: sonst
# hinge die Leistungs-GND-Fläche ringsum an der Platinen-GND statt nur an Cout
NOTCH = _rect(-3.6, -11.9, 12.0, 6.3)
