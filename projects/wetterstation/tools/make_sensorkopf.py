"""
Erzeugt das fertig geroutete Layout des Sensorkopfs (kicad/sensorkopf.kicad_pcb).

Schmaler Streifen 12 × 42 mm ohne Kupferflächen: SHT45 an der Spitze, 100 nF
daneben, dahinter zwei Längsschlitze (wenig FR4 zwischen Kabelende und Sensor,
die vier Leitungen laufen auf dem Mittelsteg), am Ende vier Lötaugen
(1 +3,3 V, 2 SDA, 3 GND, 4 SCL – 1:1 wie J6 der Hauptplatine) und zwei
Löcher für einen Kabelbinder als Zugentlastung.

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
from make_board import load_fp, parse_netlist  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "kicad"
PROJECT = "sensorkopf"
OX, OY = 100.0, 60.0

W, L, R = 12.0, 42.0, 1.0            # Breite, Länge, Eckradius
SLOT_X, SLOT_W, SLOT_Y0, SLOT_Y1 = 3.0, 1.2, 9.0, 27.0   # Schlitze bei ±SLOT_X
TIE_HOLES = [(-3.5, 39.5), (3.5, 39.5)]                    # Kabelbinder, Ø 2,2 mm
TIE_D = 2.2
TRACK = 0.25

# tag -> (x, y, Drehung)
PLACE = {
    "sht":     (0.0, 2.5, 180),      # links VDD/VSS, rechts SCL/SDA
    "c_sht":   (-2.6, 2.5, 270),     # Pin 1 (+3V3) oben
    "j_kabel": (-3.81, 34.0, 90),    # Pin 1 links, Pins nach rechts
}

# Leitungen: (Netz, Lage, Punkte); Vias: (Netz, x, y)
TRACKS = [
    # +3V3: Sensor -> C (Pin 1) -> außen herum -> Mittelsteg links -> Pin 1
    ("+3V3", "F", [(-0.7, 2.1), (-1.8, 2.1), (-2.2, 1.72), (-2.6, 1.72)]),
    ("+3V3", "F", [(-2.6, 1.72), (-3.6, 1.72), (-3.6, 5.0), (-1.5, 7.1), (-1.5, 29.0),
                   (-3.81, 31.31), (-3.81, 34.0)]),
    # GND: Sensor -> C (Pin 2) -> Mittelsteg -> Via, unten zu Pin 3
    ("GND", "F", [(-0.7, 2.9), (-1.9, 2.9), (-2.2, 3.28), (-2.6, 3.28)]),
    ("GND", "F", [(-2.6, 3.28), (-2.6, 4.2), (-0.5, 6.3), (-0.5, 28.5)]),
    ("GND", "B", [(-0.5, 28.5), (1.27, 30.27), (1.27, 34.0)]),
    # SDA: Sensor Pin 1 -> Mittelsteg -> Pin 2 (kreuzt GND, das unten läuft)
    ("/SDA", "F", [(0.7, 2.9), (1.5, 2.9), (1.5, 4.0), (0.5, 5.0), (0.5, 30.0),
                   (-1.27, 31.77), (-1.27, 34.0)]),
    # SCL: Sensor Pin 2 -> außen -> Mittelsteg rechts -> Pin 4
    ("/SCL", "F", [(0.7, 2.1), (2.5, 2.1), (2.5, 5.0), (1.5, 6.0), (1.5, 29.0),
                   (3.81, 31.31), (3.81, 34.0)]),
]
VIAS = [("GND", -0.5, 28.5)]

TEXTS = [  # (Text, x, y, Lage, Größe, Drehung)
    ("+3V3", -3.81, 36.3, "F.SilkS", 0.8, 0),
    ("SDA", -1.27, 37.5, "F.SilkS", 0.8, 0),
    ("GND", 1.27, 36.3, "F.SilkS", 0.8, 0),
    ("SCL", 3.81, 37.5, "F.SilkS", 0.8, 0),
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
