"""
Erzeugt das fertig geroutete Layout des Sensorkopfs (kicad/sensorkopf.kicad_pcb).

Schmaler Streifen 12 × 49,5 mm ohne Kupferflächen für drei Bestückungen:
- Klima (Standard): SHT45 an der Spitze, 100 nF daneben
- Licht: VEML7700 hinter den Schlitzen, 100 nF und 10 µF daneben
- Komplett: beides
Hinter dem SHT45 zwei Längsschlitze (wenig FR4 zwischen Kabelende und Sensor, die
vier Leitungen laufen auf dem Mittelsteg), am Ende zwei parallele Reihen mit
vier Lötaugen (1 +3,3 V, 2 SDA, 3 GND, 4 SCL – 1:1 wie J6 der Hauptplatine; eine
Reihe fürs ankommende, eine fürs weiterführende Kabel) und zwei Löcher für
einen Kabelbinder als Zugentlastung.

Die Platine ist klein genug, um sie komplett im Code zu legen: hier ändern
und neu erzeugen, nicht in KiCad.

Läuft mit dem Python von KiCad 10 (Modul pcbnew):
    kicad-cli sch export netlist -o kicad/sensorkopf.net kicad/sensorkopf.kicad_sch
    python3 tools/make_sensorkopf.py kicad/sensorkopf.net

Koordinaten: mm, Ursprung = Mitte der Spitze, +y Richtung Kabel (KiCad).
"""
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_board import load_fp, parse_netlist, set_hand  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "kicad"
PROJECT = "sensorkopf"
OX, OY = 100.0, 60.0

W, L, R = 12.0, 49.5, 1.0            # Breite, Länge, Eckradius
SLOT_X, SLOT_W, SLOT_Y0, SLOT_Y1 = 3.0, 1.2, 9.0, 27.0   # Schlitze bei ±SLOT_X
TIE_HOLES = [(-3.5, 47.0), (3.5, 47.0)]                    # Kabelbinder, Ø 2,2 mm
TIE_D = 2.2
TRACK = 0.25

# tag -> (x, y, Drehung)
PLACE = {
    "sht":     (0.0, 2.5, 180),      # links VDD/VSS, rechts SCL/SDA
    "c_sht":   (-2.6, 2.5, 270),     # Pin 1 (+3V3) oben
    "veml":    (0.0, 31.5, 180),     # Pads zur Spitze: SDA, GND, VDD, SCL
    "c_veml":  (1.6, 34.3, 0),       # Pin 1 (+3V3) links
    "c_veml2": (-1.9, 34.3, 0),
    "j_kabel":  (-3.81, 38.0, 90),   # Pin 1 links, Pins nach rechts
    "j_weiter": (-3.81, 42.5, 90),
}

# Leitungen: (Netz, Lage, Punkte); Vias: (Netz, x, y)
TRACKS = [
    # +3V3: Sensor -> C (Pin 1) -> außen herum -> Mittelsteg links -> Pin 1
    ("+3V3", "F", [(-0.7, 2.1), (-1.8, 2.1), (-2.2, 1.72), (-2.6, 1.72)]),
    ("+3V3", "F", [(-2.6, 1.72), (-3.6, 1.72), (-3.6, 5.0), (-1.5, 7.1), (-1.5, 27.6),
                   (-3.81, 29.91), (-3.81, 42.5)]),
    # +3V3 zum VEML7700 (Pin 2) und seinen Kondensatoren
    ("+3V3", "F", [(-3.81, 34.3), (-2.85, 34.3)]),
    ("+3V3", "F", [(-3.81, 36.0), (0.825, 36.0), (0.825, 34.3), (0.635, 34.11), (0.635, 30.4)]),
    # GND: Sensor -> C (Pin 2) -> Mittelsteg -> VEML Pin 3 -> Via, unten zu Pin 3
    ("GND", "F", [(-0.7, 2.9), (-1.9, 2.9), (-2.2, 3.28), (-2.6, 3.28)]),
    ("GND", "F", [(-2.6, 3.28), (-2.6, 4.2), (-0.5, 6.3), (-0.5, 29.8), (-0.635, 29.935),
                  (-0.635, 32.2), (-0.95, 32.515), (-0.95, 34.3)]),
    ("GND", "B", [(-0.635, 32.2), (1.27, 34.105), (1.27, 42.5)]),
    ("GND", "F", [(2.375, 34.3), (2.375, 35.4)]),
    ("GND", "B", [(2.375, 35.4), (1.27, 35.4)]),
    # SDA: Sensor Pin 1 -> Mittelsteg -> Via, unten am VEML vorbei -> Pin 2
    ("/SDA", "F", [(0.7, 2.9), (1.5, 2.9), (1.5, 4.0), (0.5, 5.0), (0.5, 28.0)]),
    ("/SDA", "B", [(0.5, 28.0), (-1.905, 30.405), (-1.905, 32.2), (-1.27, 32.835), (-1.27, 42.5)]),
    ("/SDA", "F", [(-1.905, 32.2), (-1.905, 30.4)]),
    # SCL: Sensor Pin 2 -> außen -> Mittelsteg rechts -> Pin 4, Abzweig zum VEML
    ("/SCL", "F", [(0.7, 2.1), (2.5, 2.1), (2.5, 5.0), (1.5, 6.0), (1.5, 27.6),
                   (3.81, 29.91), (3.81, 42.5)]),
    ("/SCL", "F", [(3.81, 30.4), (1.905, 30.4)]),
]
VIAS = [("GND", -0.635, 32.2), ("GND", 2.375, 35.4), ("/SDA", 0.5, 28.0), ("/SDA", -1.905, 32.2)]

# Trennlinie: Für „Licht“ darf die Platine hier abgesägt werden (Rest 24,5 mm).
# Sie liegt in den Schlitzen, zu trennen sind nur drei schmale Stege.
CUT_Y = 25.0
CUT_LINES = [(-5.4, -4.0), (-2.0, 2.0), (4.0, 5.4)]

TEXTS = [  # (Text, x, y, Lage, Größe, Drehung)
    ("3V3", -3.81, 40.25, "F.SilkS", 0.8, 0),
    ("SDA", -1.27, 40.25, "F.SilkS", 0.8, 0),
    ("GND", 1.27, 40.25, "F.SilkS", 0.8, 0),
    ("SCL", 3.81, 40.25, "F.SilkS", 0.8, 0),
    ("10u", -1.9, 35.85, "F.SilkS", 0.8, 0),
    ("100n", 1.6, 35.85, "F.SilkS", 0.8, 0),
    ("Licht: hier trennen", 0.0, 16.5, "F.SilkS", 0.8, 90),
    ("Wetterstation Sensorkopf", 0.0, 18.0, "B.SilkS", 0.8, 90),
]


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def edge(board, shape, **kw):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(shape if shape != "arc3" else pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    if shape == pcbnew.SHAPE_T_SEGMENT:
        s.SetStart(pt(*kw["a"]))
        s.SetEnd(pt(*kw["b"]))
    elif shape == pcbnew.SHAPE_T_ARC:
        s.SetCenter(pt(*kw["c"]))
        s.SetStart(pt(*kw["s"]))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(kw["ang"], pcbnew.DEGREES_T))
    elif shape == "arc3":                    # Bogen über Anfang, Mitte, Ende
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(pt(*kw["s"]), pt(*kw["m"]), pt(*kw["e"]))
    elif shape == pcbnew.SHAPE_T_CIRCLE:
        s.SetCenter(pt(*kw["c"]))
        s.SetEnd(pt(kw["c"][0] + kw["r"], kw["c"][1]))
    board.Add(s)


def add_outline(board):
    h = W / 2
    for a, b in (((-h + R, 0), (h - R, 0)), ((h, R), (h, L - R)),
                 ((h - R, L), (-h + R, L)), ((-h, L - R), (-h, R))):
        edge(board, pcbnew.SHAPE_T_SEGMENT, a=a, b=b)
    for c, s in (((h - R, R), (h - R, 0)), ((h - R, L - R), (h, L - R)),
                 ((-h + R, L - R), (-h + R, L)), ((-h + R, R), (-h, R))):
        edge(board, pcbnew.SHAPE_T_ARC, c=c, s=s, ang=90)
    # Schlitze mit runden Enden (fräsbar)
    r = SLOT_W / 2
    for sx in (-SLOT_X, SLOT_X):
        y0, y1 = SLOT_Y0 + r, SLOT_Y1 - r
        edge(board, pcbnew.SHAPE_T_SEGMENT, a=(sx - r, y0), b=(sx - r, y1))
        edge(board, pcbnew.SHAPE_T_SEGMENT, a=(sx + r, y0), b=(sx + r, y1))
        edge(board, "arc3", s=(sx - r, y0), m=(sx, y0 - r), e=(sx + r, y0))
        edge(board, "arc3", s=(sx - r, y1), m=(sx, y1 + r), e=(sx + r, y1))
    for c in TIE_HOLES:
        edge(board, pcbnew.SHAPE_T_CIRCLE, c=c, r=TIE_D / 2)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    comps, pin_net = parse_netlist(args[0] if args else KICAD / f"{PROJECT}.net")
    out = Path(args[1]) if len(args) > 1 else KICAD / f"{PROJECT}.kicad_pcb"

    import re
    import uuid
    src = (ROOT / "wetterstation.py").read_text()
    block = src[src.index("SENSORKOPF_LAYOUT = {"):src.index("SENSORKOPF_NOTES")]
    tags = re.findall(r'^\s*"(\w+)":\s*g\(', block, re.M)
    tag_of = {str(uuid.uuid5(uuid.NAMESPACE_URL, f"sym/{PROJECT}/{t}")): t for t in tags}

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    for ref, c in sorted(comps.items()):
        tag = tag_of[c["tstamp"].strip("/")]
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)
            fp.GetField(fname).SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        set_hand(fp, c["hand"])
        # Bestückungsvarianten (KiCad 10): Standard = Klima, dazu „Licht“ und „Komplett“
        fp.SetDNP(c["dnp"])
        for vname, diff in sorted(c["variants"].items()):
            if not board.HasVariant(vname):
                board.AddVariant(vname)
            v = fp.AddVariant(vname)
            v.SetExcludedFromBOM(c["hand"])
            v.SetExcludedFromPosFiles(c["hand"])
            if "dnp" in diff:
                v.SetDNP(diff["dnp"])
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        x, y, rot = PLACE[tag]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        fp.Reference().SetVisible(False)     # kein Platz für Referenzen
        fp.Value().SetVisible(False)

    add_outline(board)

    for name, layer, poly in TRACKS:
        for a, b in zip(poly, poly[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(TRACK))
            t.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
            t.SetNet(nets[name])
            t.SetLocked(True)
            board.Add(t)
    for name, x, y in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(nets[name])
        v.SetLocked(True)
        board.Add(v)

    for x0, x1 in CUT_LINES:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(mm(0.15))
        s.SetStart(pt(x0, CUT_Y))
        s.SetEnd(pt(x1, CUT_Y))
        board.Add(s)

    for text, x, y, layer, size, rot in TEXTS:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetLayer(pcbnew.F_SilkS if layer == "F.SilkS" else pcbnew.B_SilkS)
        t.SetPosition(pt(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * 0.15))
        t.SetTextAngleDegrees(rot)
        if layer.startswith("B."):
            t.SetMirrored(True)
        board.Add(t)

    board.Save(str(out))
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
