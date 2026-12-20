#!/usr/bin/env python3
"""
Kopie einer .kicad_pcb mit einem 100-mm-Messlineal auf Dwgs.User anlegen.

Die Platinen-PDFs der CI werden im Maßstab 1:1 geplottet. Das Lineal liegt
unter (oder, wenn dort kein Platz ist, über) der Platinenkontur und zeigt nach
dem Ausdruck sofort, ob Drucker oder PDF-Betrachter skaliert haben: Es muss
genau 100 mm lang sein.

    pdf_messlineal.py EINGABE.kicad_pcb AUSGABE.kicad_pcb

Die Eingabe bleibt unverändert; die Ausgabe ist nur für den PDF-Export gedacht.
"""

import re
import sys
import uuid

LAENGE = 100.0      # mm
ABSTAND = 8.0       # mm zwischen Platinenkante und Lineal
STRICH = 0.2        # Linienbreite
SEITE_Y_FREI = 165.0  # A4 quer: darunter beginnt das Schriftfeld


def kontur(s):
    xs, ys = [], []
    for m in re.finditer(r'\((gr_\w+)((?:(?!\(gr_).)*?)\(layer "Edge\.Cuts"\)', s, re.S):
        for x, y in re.findall(r'\((?:start|end|xy|mid|center) ([-\d.]+) ([-\d.]+)\)', m.group(2)):
            xs.append(float(x))
            ys.append(float(y))
    if not xs:
        sys.exit("pdf_messlineal: keine Platinenkontur (Edge.Cuts) gefunden")
    return min(xs), max(xs), min(ys), max(ys)


def linie(x1, y1, x2, y2):
    return (f'\t(gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {STRICH}) (type solid)) (layer "Dwgs.User") (uuid "{uuid.uuid4()}"))\n')


def text(t, x, y):
    return (f'\t(gr_text "{t}" (at {x:.3f} {y:.3f} 0) (layer "Dwgs.User") (uuid "{uuid.uuid4()}")\n'
            f'\t\t(effects (font (size 1.8 1.8) (thickness 0.25)) (justify left bottom)))\n')


def lineal(x0, y0, oben):
    """Lineal ab (x0, y0); Striche zeigen zur Platine hin weg (Text darunter bzw. darüber)."""
    r = 1 if not oben else -1
    teile = [linie(x0, y0, x0 + LAENGE, y0)]
    for i in range(0, int(LAENGE) + 1):
        lang = 3.0 if i % 10 == 0 else (2.0 if i % 5 == 0 else 1.0)
        teile.append(linie(x0 + i, y0, x0 + i, y0 + r * lang))
    ty = y0 + r * 6.0 if not oben else y0 - 4.0
    teile.append(text("100 mm  -  Maßstab 1:1: mit 100 % / Tatsächliche Größe drucken, "
                      "nicht „An Seite anpassen“", x0, ty))
    return "".join(teile)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    s = open(sys.argv[1], encoding="utf-8").read()
    xmin, _, ymin, ymax = kontur(s)
    if ymax + ABSTAND + 8 <= SEITE_Y_FREI:
        zusatz = lineal(xmin, ymax + ABSTAND, oben=False)
    else:
        zusatz = lineal(xmin, ymin - ABSTAND, oben=True)
    ende = s.rstrip().rfind(")")
    open(sys.argv[2], "w", encoding="utf-8").write(s[:ende] + zusatz + ")\n")


if __name__ == "__main__":
    main()
