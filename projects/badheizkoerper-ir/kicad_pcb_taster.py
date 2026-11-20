"""
Erzeugt das fertig geroutete Layout der Tasterplatine (kicad/tasterplatine.kicad_pcb).

Die Platine ist so klein und einfach, dass sie vollständig aus Code entsteht:
Umriss mit Zungen, EITS, Zungen-Pads und Leiterbahnen auf beiden Seiten.
Wie beim Schaltplan gilt: hier ändern und neu erzeugen, nicht in KiCad.

Koordinaten (mm, KiCad: +y nach unten): Ursprung = Mitte der Auflagekante.
"Oben" (-y) zeigt im Gehäuse zum Deckel, die Zungen (+y) stecken in der
Hauptplatine. Sichtseite = Vorderseite (F.Cu) mit dem EITS.

Höhen im Gehäuse BOPLA SE 420 EU (aus dem Hersteller-DXF, Schnitt; SE 430: 27,9 mm):
  Oberseite Hauptplatine -> Innenseite Deckel   27,4 mm
  Deckelstärke                                     3,0 mm
EITS (Datenblatt, ab Footprint-Ursprung Richtung Taste):
  Gehäusefront 5,84 | Kragen Ø 7,5 von 7,19 bis 9,39 | Tastenspitze 13,64
Kragen 0,3 mm unter dem Deckel -> Taste steht ca. 0,95 mm über dem Deckel
(Hub 0,25 mm).
"""
from pathlib import Path

import sexpdata
from sexpdata import Symbol

from kicad_schematic import _uid

LID_INNER = 27.4          # Oberseite Hauptplatine -> Innenseite Deckel (SE 420 EU)
LID_GAP = 0.3             # Luft zwischen EITS-Kragen und Deckel
COLLAR_TOP = 9.39         # Footprint-Ursprung -> Oberkante Kragen (Richtung Taste)
EDGE_IN_FP = 6.5          # Platinenkante im Footprint (zwischen 5,84 und 7,19)

EITS_Y = -(LID_INNER - LID_GAP - COLLAR_TOP)      # Lage des Footprint-Ursprungs
TOP_Y = EITS_Y - EDGE_IN_FP                       # Oberkante der Platine

TAB_X = [-5.25, -1.75, 1.75, 5.25]
TAB_W, TAB_L = 2.0, 2.0
RELIEF = 1.0              # Freistich: Fräserradius (bis 1 mm) bleibt über der Hauptplatine
HALF_W = 8.75             # Platinenbreite 17,5 mm; Auflage nur außen (je 1,0 mm)
TRACK = 0.4

ORIGIN = (100.0, 100.0)   # Lage auf dem Blatt
FP_DIR = Path(__file__).resolve().parents[2] / "lib" / "kicad" / "esp-hardware.pretty"


def outline():
    """Umriss im Uhrzeigersinn: oben, rechts, Zungen von rechts nach links, links."""
    pts = [(-HALF_W, TOP_Y), (HALF_W, TOP_Y), (HALF_W, 0), (6.25 + 1.5, 0), (6.25 + 1.5, -RELIEF)]
    for x in reversed(TAB_X):
        r, l = x + TAB_W / 2, x - TAB_W / 2
        pts += [(r, -RELIEF), (r, TAB_L), (l, TAB_L), (l, -RELIEF)]
    pts += [(-6.25 - 1.5, -RELIEF), (-6.25 - 1.5, 0), (-HALF_W, 0)]
    # doppelte Punkte (z. B. Freistich zwischen den Zungen) entfernen
    out = []
    for p in pts:
        if not out or p != out[-1]:
            out.append(p)
    return out


def routes():
    """Leiterbahnen je Netz als Polylinie, gleich auf F.Cu und B.Cu (EITS ist THT)."""
    p = {n: _eits_pad(n) for n in ("1", "2", "3", "4", "5", "6")}
    return [
        ("LED_A", [(-5.25, -1.5), (-5.25, -17.0), p["6"]]),
        ("GND",   [(-1.75, -1.5), (-1.75, p["4"][1] + 1.2), p["4"]]),
        ("BTN",   [(1.75, -1.5), (1.75, p["2"][1] + 1.2), p["2"]]),
        ("LED_K", [(5.25, -1.5), (5.25, -17.0), p["5"]]),
        # 1+2 und 3+4 sind im EITS verbunden; KiCad will trotzdem eine Bahn sehen
        ("BTN",   [p["2"], (1.0, p["2"][1] - 1.25), (1.0, p["1"][1] + 1.25), p["1"]]),
        ("GND",   [p["4"], (-1.0, p["4"][1] - 1.25), (-1.0, p["3"][1] + 1.25), p["3"]]),
    ]


EITS_ROT = 270     # Taste (Footprint -X) zeigt nach oben (-y)


def _rot(x, y, ang):
    """Wie KiCad: Drehung gegen den Uhrzeigersinn bei +y nach unten."""
    import math
    a = math.radians(ang)
    return (round(x * math.cos(a) + y * math.sin(a), 4),
            round(-x * math.sin(a) + y * math.cos(a), 4))


def _eits_pad(num):
    fp = sexpdata.loads((FP_DIR / "CK_EITS_THT_RightAngle.kicad_mod").read_text())
    for node in fp:
        if isinstance(node, list) and node[0] == Symbol("pad") and node[1] == num:
            at = next(c for c in node if isinstance(c, list) and c[0] == Symbol("at"))
            dx, dy = _rot(at[1], at[2], EITS_ROT)
            return (dx, round(EITS_Y + dy, 4))
    raise KeyError(num)


def _fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _abs(x, y):
    return f"{_fmt(ORIGIN[0] + x)} {_fmt(ORIGIN[1] + y)}"


def _footprint(lib_name, ref, value, x, y, rot, pad_nets, path_uuid):
    name = lib_name.split(":")[1]
    fp = sexpdata.loads((FP_DIR / f"{name}.kicad_mod").read_text())
    out = [Symbol("footprint"), lib_name]
    for node in fp[2:]:
        if not isinstance(node, list):
            continue
        tag = node[0].value()
        if tag in ("version", "generator"):
            continue
        if tag == "layer":
            out.append(node)
            out.append([Symbol("at"), ORIGIN[0] + x, ORIGIN[1] + y, rot])
            out.append([Symbol("path"), f"/{path_uuid}"])
            continue
        if tag == "fp_text":
            if node[1] == Symbol("reference"):
                node[2] = ref
                if Symbol("hide") not in node:      # kein Platz: Beschriftung über A G B K
                    node.insert(5, Symbol("hide"))
            elif node[1] == Symbol("value"):
                node[2] = value
            for c in node:
                if isinstance(c, list) and c[0] == Symbol("at"):
                    del c[3:]
                    c.append(rot)
        if tag == "pad":
            for c in node:
                if isinstance(c, list) and c[0] == Symbol("at"):
                    del c[3:]
                    c.append(rot)
            net = pad_nets.get(node[1])
            if net:
                node.append([Symbol("net"), net[0], net[1]])
            node.append([Symbol("tstamp"), _uid("pad", ref, node[1], len(out))])
        out.append(node)
    out.insert(3, [Symbol("tstamp"), _uid("fp", ref)])
    return "  " + sexpdata.dumps(out)


LAYERS = """  (layers
    (0 "F.Cu" signal) (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1") (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user) (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user) (49 "F.Fab" user)
  )"""


def write_tasterplatine_pcb(circuit, out_path: Path, project: str = "tasterplatine"):
    parts = {p.tag: p for p in circuit.parts}
    net_names = sorted({pin.net.name for p in circuit.parts for pin in p.pins if pin.net})
    net_id = {n: i for i, n in enumerate(net_names, 1)}

    def pad_nets(part):
        return {str(pin.num): (net_id[pin.net.name], pin.net.name) for pin in part.pins if pin.net}

    sw, j = parts["button"], parts["j_kante"]
    items = []
    items.append(_footprint("esp-hardware:CK_EITS_THT_RightAngle", sw.ref, sw.value,
                            0, EITS_Y, EITS_ROT, pad_nets(sw), _uid("sym", project, "button")))
    items.append(_footprint("esp-hardware:Tasterplatine_Kante", j.ref, j.value,
                            0, 0, 0, pad_nets(j), _uid("sym", project, "j_kante")))

    pts = outline()
    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        items.append(f'  (gr_line (start {_abs(*a)}) (end {_abs(*b)}) (layer "Edge.Cuts")'
                     f' (stroke (width 0.1) (type default)) (tstamp {_uid("edge", i)}))')

    for layer in ("F.Cu", "B.Cu"):
        for r, (net, poly) in enumerate(routes()):
            for k, (a, b) in enumerate(zip(poly, poly[1:])):
                items.append(f'  (segment (start {_abs(*a)}) (end {_abs(*b)}) (width {TRACK})'
                             f' (layer "{layer}") (net {net_id[net]}) (tstamp {_uid("seg", layer, r, k)}))')

    texts = [("badheizkörper-ir", 0, -8.5, "B.SilkS", True),
             ("Tasterplatine", 0, -7.0, "B.SilkS", True)]
    for i, (t, x, y, layer, mirror) in enumerate(texts):
        just = " (justify mirror)" if mirror else ""
        items.append(f'  (gr_text "{t}" (at {_abs(x, y)}) (layer "{layer}") (tstamp {_uid("txt", i)})'
                     f' (effects (font (size 0.8 0.8) (thickness 0.12)){just}))')

    nets = "\n".join(['  (net 0 "")'] + [f'  (net {i} "{n}")' for n, i in net_id.items()])
    out_path.write_text(
        '(kicad_pcb (version 20221018) (generator pcbnew)\n'
        '  (general (thickness 1.6))\n'
        '  (paper "A4")\n'
        '  (title_block (title "badheizkörper-ir – Tasterplatine")'
        ' (comment 1 "Erzeugt aus kicad_pcb_taster.py - Änderungen im Code machen, nicht hier"))\n'
        f'{LAYERS}\n'
        '  (setup (pad_to_mask_clearance 0))\n'
        f'{nets}\n' + "\n".join(items) + "\n)\n")
