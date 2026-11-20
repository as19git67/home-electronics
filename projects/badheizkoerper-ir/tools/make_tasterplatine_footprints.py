"""
Erzeugt die beiden Footprints für die gesteckte und verlötete Tasterplatine:

  Tasterplatine_Sockel  – Hauptplatine: 4 durchkontaktierte Langlöcher
  Tasterplatine_Kante   – Tasterplatine: 4 Zungen-Pads, beidseitig (F.Cu + B.Cu)

Die Tasterplatine (1,6 mm) steht senkrecht auf der Hauptplatine. Ihre vier
Zungen (2,0 x 2,0 mm) stecken in den Langlöchern, die Unterkante liegt auf der
Oberseite der Hauptplatine auf. Gelötet wird von unten (wie THT) und oben in
der Kehle. Jede Zunge trägt ein Signal.

Koordinaten:
  Sockel: Ursprung = Mitte der Tasterplatine (Dicke und Breite), +Y = Seite,
          auf der der EITS sitzt (Bestückseite der Tasterplatine).
  Kante:  Ursprung = Mitte der Auflagekante, +Y = Richtung Hauptplatine
          (die Zungen ragen nach +Y).

Aufruf: python tools/make_tasterplatine_footprints.py
"""
from pathlib import Path

PITCH = 3.5                     # Zungenabstand
TAB_X = [(-1.5 + i) * PITCH for i in range(4)]   # -5.25 -1.75 1.75 5.25
TAB_W, TAB_L = 2.0, 2.0         # Zunge: Breite, Länge unterhalb der Auflagekante
T = 1.6                         # Platinendicke (beide)
BOARD_W = 17.5                  # Breite der Tasterplatine (Auflage nur an den Enden)
SLOT = (2.4, 1.9)               # Langloch (x, y): Zunge 2,0 x 1,6 + Spiel
SLOT_PAD = (2.9, 3.4)
LABELS = ["A", "G", "B", "K"]   # LED_A, GND, BTN, LED_K

OUT = Path(__file__).resolve().parents[3] / "lib" / "kicad" / "esp-hardware.pretty"


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def text(kind, txt, x, y, layer, size=0.8, th=0.12, hide=False):
    return (f'  (fp_text {kind} "{txt}" (at {f(x)} {f(y)}) (layer "{layer}"){" hide" if hide else ""}\n'
            f'    (effects (font (size {size} {size}) (thickness {th}))))\n')


def line(x0, y0, x1, y1, layer, w=0.12):
    return (f'  (fp_line (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')


def rect(x0, y0, x1, y1, layer, w=0.1):
    return (f'  (fp_rect (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
            f'(stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))\n')


def sockel():
    s = ('(footprint "Tasterplatine_Sockel" (version 20221018) (generator pcbnew)\n'
         '  (layer "F.Cu")\n'
         '  (descr "Aufnahme fuer die senkrecht stehende Tasterplatine (1,6 mm): 4 durchkontaktierte '
         'Langloecher 2,4 x 1,9 mm im Raster 3,5 mm. Zungen von unten und in der Kehle oben verloeten. '
         '+Y = Seite mit dem EITS. Der EITS sitzt 15-24 mm ueber der Platine.")\n'
         '  (tags "Tochterplatine Zunge Schlitz senkrecht")\n'
         '  (attr through_hole)\n')
    s += text("reference", "REF**", 0, -3.0, "F.SilkS", 0.8)
    s += text("value", "Tasterplatine", 0, 9.2, "F.Fab", 0.8)
    s += text("user", "${REFERENCE}", 0, 4.5, "F.Fab", 0.8)
    s += text("user", "EITS-Seite", 0, 3.1, "F.SilkS", 0.7, 0.1)
    for x, lab in zip(TAB_X, LABELS):
        s += text("user", lab, x, -2.7, "F.SilkS", 0.7, 0.1)
    # Umriss der Tasterplatine und Projektion des EITS (Fab)
    s += rect(-BOARD_W / 2, -T / 2, BOARD_W / 2, T / 2, "F.Fab")
    s += rect(-3.75, T / 2, 3.75, T / 2 + 7.25, "F.Fab")
    s += text("user", "EITS (15-24 mm hoch)", 0, T / 2 + 6.3, "F.Fab", 0.5, 0.08)
    # Bestückungsdruck: Lage der Platine, Seite des EITS
    sx = BOARD_W / 2 + 0.3
    s += line(-sx, -2.0, sx, -2.0, "F.SilkS")
    s += line(-sx, -2.0, -sx, 2.0, "F.SilkS")
    s += line(sx, -2.0, sx, 2.0, "F.SilkS")
    s += line(-sx, 2.0, sx, 2.0, "F.SilkS")
    s += line(-1.0, 2.25, 0, 2.55, "F.SilkS")
    s += line(0, 2.55, 1.0, 2.25, "F.SilkS")
    # Courtyard nur um die Langlöcher; der EITS hängt 15-24 mm hoch über flachen Teilen (F.Fab)
    s += rect(-BOARD_W / 2 - 0.25, -SLOT_PAD[1] / 2 - 0.25, BOARD_W / 2 + 0.25, SLOT_PAD[1] / 2 + 0.25, "F.CrtYd", 0.05)
    for i, x in enumerate(TAB_X, 1):
        s += (f'  (pad "{i}" thru_hole roundrect (at {f(x)} 0) (size {f(SLOT_PAD[0])} {f(SLOT_PAD[1])}) '
              f'(drill oval {f(SLOT[0])} {f(SLOT[1])}) (layers "*.Cu" "*.Mask") (roundrect_rratio 0.15))\n')
    return s + ")\n"


def kante():
    s = ('(footprint "Tasterplatine_Kante" (version 20221018) (generator pcbnew)\n'
         '  (layer "F.Cu")\n'
         '  (descr "Loetzungen der Tasterplatine: 4 Zungen 2,0 x 2,0 mm (Raster 3,5 mm), Pads beidseitig. '
         'Ursprung = Mitte der Auflagekante, Zungen zeigen nach +Y. Gegenstueck: Tasterplatine_Sockel.")\n'
         '  (tags "Tochterplatine Zunge Schlitz senkrecht")\n'
         '  (attr smd)\n')
    s += text("reference", "REF**", 0, -4.2, "F.Fab", 0.8)
    s += text("value", "Zungen", 0, -5.4, "F.Fab", 0.8)
    for x, lab in zip(TAB_X, LABELS):
        s += text("user", lab, x, -2.6, "F.SilkS", 0.8, 0.12)
        s += rect(x - TAB_W / 2, 0, x + TAB_W / 2, TAB_L, "F.Fab")
    s += line(-BOARD_W / 2, 0, BOARD_W / 2, 0, "F.Fab")
    s += text("user", "Auflage", BOARD_W / 2 - 1.2, -0.6, "F.Fab", 0.5, 0.08)
    s += rect(-BOARD_W / 2, -2.8, BOARD_W / 2, TAB_L + 0.25, "F.CrtYd", 0.05)
    # Pad: von 1,5 mm über der Auflagekante bis 0,5 mm vor Zungenende, 0,5 mm Randabstand
    pw, y0, y1 = TAB_W - 1.0, -1.5, TAB_L - 0.5
    for i, x in enumerate(TAB_X, 1):
        for layers in ('"F.Cu" "F.Mask"', '"B.Cu" "B.Mask"'):
            s += (f'  (pad "{i}" smd rect (at {f(x)} {f((y0 + y1) / 2)}) (size {f(pw)} {f(y1 - y0)}) '
                  f'(layers {layers}))\n')
    return s + ")\n"


if __name__ == "__main__":
    (OUT / "Tasterplatine_Sockel.kicad_mod").write_text(sockel())
    (OUT / "Tasterplatine_Kante.kicad_mod").write_text(kante())
    print("Footprints geschrieben:", OUT)
