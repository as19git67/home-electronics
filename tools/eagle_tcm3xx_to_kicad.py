"""
Wandelt den EnOcean-Footprint (STM300/TCM300-Familie, gilt auch für TCM 310)
aus der binären Eagle-Bibliothek (Format vor Eagle 6) in einen KiCad-Footprint.

Quelle: STM300_TCM300_Eagle_Footprint.lbr von der EnOcean-TCM-310-Produktseite.

Binärformat (24-Byte-Datensätze, Koordinaten int32 in 0,1 µm, y nach oben):
  0x1E Package (u16 @2 = Anzahl Unterelemente)
  0x2B SMD-Pad: u8 @3 Layer, i32 @4 x, i32 @8 y, u16 @12 halbe Breite,
       u16 @14 halbe Höhe, u16 @16 Drehung (0x400 = 90°), Name inline ab @19
  0x22 Linie:  u8 @3 Layer, i32 @4..@16 x1 y1 x2 y2
  0x25 Kreis:  u8 @3 Layer, i32 @4 x, i32 @8 y, i32 @12 Radius
Übernommen: Pads (Top), Keepout-Rahmen (Layer 39) -> Courtyard,
Restrict-Kreis (Layer 41) -> Sperrzone auf F.Cu ("GND restricted 0...0,3mm below").
"""

import math
import struct
import sys
from pathlib import Path

U = 1e-4                       # 0,1 µm -> mm
BODY = (0.0, 0.0, 22.0, 18.95)  # Modulumriss aus tPlace (Eagle-Koordinaten)
CX, CY = 11.0, 9.475            # Ursprung = Modulmitte


def k(x, y):
    """Eagle (y oben) -> KiCad (y unten), Ursprung Modulmitte."""
    return round(x - CX, 4), round(CY - y, 4)


def read(lbr: Path):
    d = lbr.read_bytes()
    recs = [d[i:i + 24] for i in range(0, len(d) - 23, 24)]
    pk = next(i for i, r in enumerate(recs) if r[0] == 0x1E)
    n = struct.unpack_from("<H", recs[pk], 2)[0]
    pads, keepout, restrict = [], [], []
    for r in recs[pk + 1: pk + 1 + n]:
        if r[0] == 0x2B:
            x, y = struct.unpack_from("<ii", r, 4)
            hw, hh = struct.unpack_from("<HH", r, 12)
            rot = struct.unpack_from("<H", r, 16)[0] * 360 / 4096
            name = r[19:24].split(b"\0")[0].decode()
            w, h = 2 * hw * U, 2 * hh * U
            if round(rot) % 180 == 90:
                w, h = h, w
            pads.append((name, x * U, y * U, w, h))
        elif r[0] == 0x22 and r[3] == 39:
            x1, y1, x2, y2 = struct.unpack_from("<iiii", r, 4)
            keepout += [(x1 * U, y1 * U), (x2 * U, y2 * U)]
        elif r[0] == 0x25 and r[3] == 41:
            x, y, rad = struct.unpack_from("<iii", r, 4)
            restrict.append((x * U, y * U, rad * U))
    return pads, keepout, restrict


def zone(pts, what):
    p = " ".join(f"(xy {x} {y})" for x, y in pts)
    return (f'  (zone (net 0) (net_name "") (layers "F.Cu") (hatch edge 0.5)\n'
            f'    (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)\n'
            f'    (keepout {what})\n'
            f'    (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))\n'
            f'    (polygon (pts {p})))\n')


def build(lbr: Path) -> str:
    pads, keepout, restrict = read(lbr)
    assert len(pads) == 34, f"{len(pads)} Pads gefunden, erwartet 34"
    out = ['(footprint "EnOcean_TCM3xx" (version 20221018) (generator pcbnew)\n',
           '  (layer "F.Cu")\n',
           '  (descr "EnOcean TCM 300/310, STM 300 (22 x 19 mm, Pads unter dem Modul, Raster 1,8 mm); '
           'konvertiert aus STM300_TCM300_Eagle_Footprint.lbr")\n',
           '  (tags "EnOcean TCM310 TCM300 STM300 868MHz")\n',
           '  (attr smd)\n']
    x0, y0, x1, y1 = BODY
    a, b = k(x0, y1), k(x1, y0)
    out.append(f'  (fp_text reference "REF**" (at 0 {b[1] + 2.2}) (layer "F.SilkS")\n'
               f'    (effects (font (size 1 1) (thickness 0.15))))\n')
    out.append(f'  (fp_text value "EnOcean_TCM3xx" (at 0 {a[1] - 2.2}) (layer "F.Fab")\n'
               f'    (effects (font (size 1 1) (thickness 0.15))))\n')
    out.append('  (fp_text user "${REFERENCE}" (at 0 0) (layer "F.Fab")\n'
               '    (effects (font (size 1 1) (thickness 0.15))))\n')
    # Modulumriss (Fab), Pin-1-Fase
    fab = [k(x0, y0), k(x1, y0), k(x1, y1), k(x0, y1)]
    for p, q in zip(fab, fab[1:] + fab[:1]):
        out.append(f'  (fp_line (start {p[0]} {p[1]}) (end {q[0]} {q[1]}) '
                   f'(stroke (width 0.1) (type solid)) (layer "F.Fab"))\n')
    # Courtyard aus dem Eagle-Keepout-Rahmen
    xs = [p[0] for p in keepout]; ys = [p[1] for p in keepout]
    c1, c2 = k(min(xs), max(ys)), k(max(xs), min(ys))
    out.append(f'  (fp_rect (start {c1[0]} {c1[1]}) (end {c2[0]} {c2[1]}) '
               f'(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))\n')
    # Pin-1-Markierung im Bestückungsdruck (rechts neben Pad 1)
    p1 = next(p for p in pads if p[0] == "1")
    m = k(p1[1] + p1[3] / 2 + 0.6, p1[2])
    out.append(f'  (fp_circle (center {m[0]} {m[1]}) (end {m[0] + 0.25} {m[1]}) '
               f'(stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))\n')
    # RF-Sperrkreis sichtbar im Bestückungsdruck + als Regelbereich
    for (cx, cy, r) in restrict:
        c = k(cx, cy)
        out.append(f'  (fp_circle (center {c[0]} {c[1]}) (end {c[0] + r} {c[1]}) '
                   f'(stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))\n')
    # Pads
    for name, x, y, w, h in sorted(pads, key=lambda p: int(p[0])):
        px, py = k(x, y)
        out.append(f'  (pad "{name}" smd rect (at {px} {py}) (size {round(w, 3)} {round(h, 3)}) '
                   f'(layers "F.Cu" "F.Paste" "F.Mask") (solder_paste_margin -0.05))\n')
    # Regelbereiche: RF-Kreis komplett frei, unter dem Modul keine Leiterbahnen/Vias/Flächen
    for (cx, cy, r) in restrict:
        pts = [k(cx + r * math.cos(2 * math.pi * i / 32), cy + r * math.sin(2 * math.pi * i / 32))
               for i in range(32)]
        out.append(zone(pts, "(tracks not_allowed) (vias not_allowed) (pads not_allowed) "
                             "(copperpour not_allowed) (footprints allowed)"))
    inner = [pad_edge for pad_edge in ()]
    lx = max(p[1] + p[3] / 2 for p in pads if p[1] < 5)       # rechte Kante linke Padreihe
    rx = min(p[1] - p[3] / 2 for p in pads if p[1] > 17)      # linke Kante rechte Padreihe
    by = max(p[2] + p[4] / 2 for p in pads if p[2] < 2)       # Oberkante untere Padreihe
    ty = min(p[2] - p[4] / 2 for p in pads if p[2] > 17)      # Unterkante obere Padreihe
    g = 0.3
    out.append(zone([k(lx + g, by + g), k(rx - g, by + g), k(rx - g, ty - g), k(lx + g, ty - g)],
                    "(tracks not_allowed) (vias not_allowed) (pads allowed) "
                    "(copperpour not_allowed) (footprints allowed)"))
    out.append(")\n")
    return "".join(out)


if __name__ == "__main__":
    lbr = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(build(lbr))
    print(f"Footprint geschrieben: {dst}")
