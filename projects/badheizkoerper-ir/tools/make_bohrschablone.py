"""
Erzeugt die Bohrschablone für das Gehäuse BOPLA SE 420 EU im Maßstab 1:1 (A4):
docs/bohrschablone-gehaeuse.svg und, falls Chromium vorhanden ist, auch als .pdf.

    python3 tools/make_bohrschablone.py [Pfad zu chromium]

IR-LEDs, Tastersockel und Sensorzunge kommen aus kicad/badheizkoerper-ir.kicad_pcb,
die Gehäusemaße aus der BOPLA-Zeichnung (datasheets/bopla/).
Koordinaten: mm, Ursprung = Gehäusemitte, +y nach unten, Netzstecker oben.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "bohrschablone-gehaeuse.svg"
OX = OY = 100.0            # Gehäusemitte auf dem KiCad-Blatt (make_main_board.py)

# Gehäuse (BOPLA-Zeichnung 1K 0420.011.01 und DXF)
CASE_W, CASE_H, CASE_D, CASE_R = 50.0, 100.0, 40.0, 2.9
WALL = 3.0
BASE_MID = 21.0            # Höhe des Unterteils an der Stirnwand, Mitte (Lasche)
BASE_SIDE = 12.0           # ... und außen neben der Lasche
PCB_BOTTOM = 8.0           # Außenseite Boden -> Auflage der Platine (Dome)

# Bohrungen
D_IR = 5.2                 # LED Ø 5,0
D_KEY = 5.2                # Taste Ø 4,6
NOTCH_GAP = 0.5            # Luft links und rechts der Zunge
# Tasterplatine 1,6 mm mittig im Sockel, Tastenachse 3,5 mm über der Bestückungsseite
KEY_DY = 1.6 / 2 + 3.5

pcb = (ROOT / "kicad" / "badheizkoerper-ir.kicad_pcb").read_text()


def footprint(ref):
    """(x, y, Drehung, Pads) eines Footprints relativ zur Gehäusemitte."""
    for block in pcb.split("\n\t(footprint ")[1:]:
        if f'"Reference" "{ref}"' in block:
            at = [float(v) for v in re.search(r"\n\t\t\(at ([^)]*)\)", block)[1].split()]
            pads = [tuple(float(v) for v in p.split()[:2])
                    for p in re.findall(r'\n\t\t\(pad "[^\n]*\n\t\t\t\(at ([^)]*)\)', block)]
            return at[0] - OX, at[1] - OY, at[2] if len(at) > 2 else 0.0, pads
    raise SystemExit(f"{ref} fehlt in der Platine")


def centre(ref):
    x, y, rot, pads = footprint(ref)
    if rot or not pads:
        raise SystemExit(f"{ref}: Drehung {rot} nicht vorgesehen")
    return (round(x + sum(p[0] for p in pads) / len(pads), 3),
            round(y + sum(p[1] for p in pads) / len(pads), 3))


def tongue():
    """x-Bereich der Sensorzunge: Kontur unterhalb der Gehäusewand."""
    xs = []
    for seg in re.findall(r"\n\t\(gr_line\n(.*?)\n\t\)", pcb, re.S):
        if '"Edge.Cuts"' in seg:
            pts = [tuple(map(float, m)) for m in re.findall(r"\((?:start|end) ([-\d.]+) ([-\d.]+)\)", seg)]
            xs += [x - OX for x, y in pts if y - OY > CASE_H / 2]
    return min(xs), max(xs)


ir1, ir2, sock = centre("D1"), centre("D2"), centre("J2")
key = (sock[0], round(sock[1] + KEY_DY, 3))
t0, t1 = tongue()
n0, n1 = t0 - NOTCH_GAP, t1 + NOTCH_GAP


def de(v, digits=1):
    return f"{v:.{digits}f}".replace(".", ",")


o = []


def line(x1, y1, x2, y2, w=0.1, dash="", col="black"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{col}" stroke-width="{w}" fill="none"{d}/>')


def text(x, y, s, size=2.8, anchor="start", extra="", col="black"):
    o.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" text-anchor="{anchor}" fill="{col}" '
             f'stroke="white" stroke-width="0.8" paint-order="stroke" {extra}>{s}</text>')


def dim_h(x1, x2, y, s):
    line(x1, y, x2, y)
    for x in (x1, x2):
        line(x - 0.7, y + 0.7, x + 0.7, y - 0.7, 0.2)
    text((x1 + x2) / 2, y - 0.8, s, 2.4, "middle")


def dim_v(x, y1, y2, s):
    line(x, y1, x, y2)
    for y in (y1, y2):
        line(x - 0.7, y + 0.7, x + 0.7, y - 0.7, 0.2)
    ym = (y1 + y2) / 2
    text(x - 0.8, ym, s, 2.4, "middle", f'transform="rotate(-90 {x - 0.8:g} {ym:g})"')


def hole(cx, cy, d):
    o.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{d / 2:g}" fill="none" stroke="black" stroke-width="0.15"/>')
    line(cx - 4.5, cy, cx + 4.5, cy)
    line(cx, cy - 4.5, cx, cy + 4.5)


GREY = "#777"
text(15, 17, "Bohrschablone Badheizkörper IR – Gehäuse BOPLA SE 420 EU", 5, extra='font-weight="bold"')
text(15, 23, "Maßstab 1:1. Mit „Tatsächliche Größe“ (100 %) drucken und beide Prüfbalken nachmessen. "
             "Alle Maße in mm.", 2.8)

# ---- A: Deckel von außen -------------------------------------------------
AX, AY = 58.0, 100.0       # Gehäusemitte auf dem Blatt
L, R, T, B = AX - CASE_W / 2, AX + CASE_W / 2, AY - CASE_H / 2, AY + CASE_H / 2
text(L, 34, "A  Deckel, von außen gesehen", 3.6, extra='font-weight="bold"')
o.append(f'<rect x="{L:g}" y="{T:g}" width="{CASE_W:g}" height="{CASE_H:g}" rx="{CASE_R}" '
         'fill="none" stroke="black" stroke-width="0.25"/>')
o.append(f'<rect x="{L + CASE_R:g}" y="{T + CASE_R:g}" width="{CASE_W - 2 * CASE_R:g}" '
         f'height="{CASE_H - 2 * CASE_R:g}" fill="none" stroke="{GREY}" stroke-width="0.1" stroke-dasharray="1 1"/>')
line(AX, T - 3, AX, B + 3, 0.1, "4 1 1 1", GREY)
line(L - 3, AY, R + 3, AY, 0.1, "4 1 1 1", GREY)
text(AX, T + 8, "OBEN", 4, "middle", 'font-weight="bold"')
text(AX, T + 12, "(Seite mit dem Netzstecker)", 2.4, "middle")
text(AX, B - 6, "UNTEN (Fühler)", 3, "middle")
for (x, y), d, name in ((ir1, D_IR, "IR"), (key, D_KEY, "Taster"), (ir2, D_IR, "IR")):
    hole(AX + x, AY + y, d)
    text(AX + x, AY + y + 8, name, 2.6, "middle")
    text(AX + x, AY + y + 11, f"Ø {de(d)}", 2.4, "middle")
dim_h(L, AX + ir1[0], AY + ir1[1] - 8, de(ir1[0] + CASE_W / 2))
dim_h(AX + ir1[0], AX + key[0], AY + ir1[1] - 8, de(key[0] - ir1[0]))
dim_h(AX + key[0], AX + ir2[0], AY + ir1[1] - 8, de(ir2[0] - key[0]))
for x, y in (ir1, key, ir2):
    line(AX + x, AY + y - 4.5, AX + x, AY + ir1[1] - 9, 0.1)
line(L - 9, AY + ir1[1], AX + ir1[0] - 4.5, AY + ir1[1], 0.1)
line(L - 9, T, L, T, 0.1)
dim_v(L - 8, T, AY + ir1[1], de(ir1[1] + CASE_H / 2))

# ---- B: untere Stirnwand des Unterteils, von außen, Trennkante oben -------
BX, BY = 58.0, 212.0       # Mitte / Außenseite Boden
text(L, 172, "B  Unterteil, untere Stirnwand von außen gesehen, offene Seite oben", 3.6, extra='font-weight="bold"')
hw = CASE_W / 2
o.append(f'<path d="M{BX - hw:g} {BY - BASE_SIDE:g}H{BX - 21.5:g}'
         f'A1.5 1.5 0 0 0 {BX - 20:g} {BY - BASE_SIDE - 1.5:g}V{BY - BASE_MID + 2.5:g}'
         f'A2.5 2.5 0 0 1 {BX - 17.5:g} {BY - BASE_MID:g}H{BX + 17.5:g}'
         f'A2.5 2.5 0 0 1 {BX + 20:g} {BY - BASE_MID + 2.5:g}V{BY - BASE_SIDE - 1.5:g}'
         f'A1.5 1.5 0 0 0 {BX + 21.5:g} {BY - BASE_SIDE:g}H{BX + hw:g}V{BY - CASE_R:g}'
         f'A{CASE_R} {CASE_R} 0 0 1 {BX + hw - CASE_R:g} {BY:g}H{BX - hw + CASE_R:g}'
         f'A{CASE_R} {CASE_R} 0 0 1 {BX - hw:g} {BY - CASE_R:g}Z" '
         'fill="none" stroke="black" stroke-width="0.25"/>')
line(BX, BY - BASE_MID - 3, BX, BY + 3, 0.1, "4 1 1 1", GREY)
o.append(f'<rect x="{BX + n0:g}" y="{BY - BASE_MID:g}" width="{n1 - n0:g}" height="{BASE_MID - PCB_BOTTOM:g}" '
         'fill="#ddd" stroke="black" stroke-width="0.15"/>')
text(BX - 4, BY - 14, "Kerbe", 2.6, "middle")
line(BX, BY - 14.8, BX + n0 + 1, BY - 14.8)
text(BX - 9, BY - 3, "Boden (Steckerseite)", 2.6, "middle")
dim_h(BX, BX + n0, BY - BASE_MID - 6, de(n0))
dim_h(BX + n0, BX + n1, BY - BASE_MID - 6, de(n1 - n0))
for x in (0, n0, n1):
    line(BX + x, BY - BASE_MID, BX + x, BY - BASE_MID - 7, 0.1)
line(BX + n1, BY - BASE_MID, BX + hw + 9, BY - BASE_MID)
line(BX + n1, BY - PCB_BOTTOM, BX + hw + 9, BY - PCB_BOTTOM)
line(BX + hw, BY, BX + hw + 9, BY)
dim_v(BX + hw + 8, BY - BASE_MID, BY - PCB_BOTTOM, de(BASE_MID - PCB_BOTTOM))
dim_v(BX + hw + 8, BY - PCB_BOTTOM, BY, de(PCB_BOTTOM))

# ---- Texte rechts ----------------------------------------------------------
X = 100
notes = [
    ("Deckel (A)", True),
    ("1. Schablone an der durchgezogenen Linie", False),
    ("ausschneiden, mittig auf den Deckel kleben.", False),
    ("Die Kanten sind gerundet (gestrichelt = eben).", False),
    ("2. Mitten ankörnen, mit 2 mm vorbohren.", False),
    ("3. Nach Teil B: Platine einbauen, Deckel aufsetzen", False),
    ("und prüfen, ob LEDs und Taste mittig stehen.", False),
    (f"4. Auf Ø {de(D_IR)} aufbohren, innen entgraten.", False),
    ("", False),
    (f"IR-LEDs: {de(-ir1[0])} links und {de(ir2[0])} rechts der Mitte,", False),
    (f"{de(-ir1[1])} über der Mitte.", False),
    (f"Taster: auf der Mittellinie, {de(-key[1])} über der Mitte,", False),
    (f"also {de(ir1[1] - key[1])} höher als die LEDs.", False),
]
y = 62
for s, bold in notes:
    text(X, y, s, 3 if bold else 2.8, extra='font-weight="bold"' if bold else "")
    y += 4.6
y = 180
for s, bold in [
    ("Unterteil (B)", True),
    ("1. Obere Kontur bündig an die Trennkante des", False),
    ("Unterteils kleben (Deckel abgenommen).", False),
    ("2. Graue Fläche aussägen und feilen, von der", False),
    ("Trennkante bis zur Unterseite der Platine.", False),
    ("3. Platine mit der Fühlerzunge von oben einlegen.", False),
    ("4. Spalt über der Zunge mit Silikon schließen.", False),
    (f"Zunge {de(t1 - t0)} breit, Kerbe {de(n1 - n0)}.", False),
]:
    text(X, y, s, 3 if bold else 2.8, extra='font-weight="bold"' if bold else "")
    y += 4.6

text(15, 232, "Nur am ausgesteckten, leeren Gehäuse bohren und sägen (Platine herausnehmen).", 2.8,
     extra='font-weight="bold"')

# ---- Prüfbalken ------------------------------------------------------------
line(33, 250, 133, 250, 0.4)
for i in range(11):
    line(33 + 10 * i, 247.5 if i % 5 == 0 else 248.5, 33 + 10 * i, 250, 0.2)
text(83, 255, "Prüfbalken waagerecht: 100 mm", 2.8, "middle")
line(185, 50, 185, 150, 0.4)
for i in range(11):
    line(182.5 if i % 5 == 0 else 183.5, 50 + 10 * i, 185, 50 + 10 * i, 0.2)
text(190, 100, "Prüfbalken senkrecht: 100 mm", 2.8, "middle", 'transform="rotate(-90 190 100)"')

svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
       'font-family="Liberation Sans, Arial, sans-serif">\n'
       "<title>Bohrschablone Badheizkörper IR, BOPLA SE 420 EU, Maßstab 1:1</title>\n"
       '<rect width="210" height="297" fill="white"/>\n' + "\n".join(o) + "\n</svg>\n")
OUT.write_text(svg)
print(f"{OUT.name}: IR {ir1} {ir2}, Taster {key}, Kerbe x = {n0:g}…{n1:g}")

chrome = sys.argv[1] if len(sys.argv) > 1 else shutil.which("chromium") or shutil.which("google-chrome")
if chrome:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "seite.html"
        page.write_text('<meta charset="utf-8"><style>@page{size:A4;margin:0}body{margin:0}svg{display:block}'
                        "</style>" + svg.replace('height="297mm"', 'height="296.9mm"', 1)
                        .replace('viewBox="0 0 210 297"', 'viewBox="0 0 210 296.9"', 1))
        subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer",
                        f"--print-to-pdf={OUT.with_suffix('.pdf')}", page.as_uri()],
                       check=True, capture_output=True)
    print(OUT.with_suffix(".pdf").name)
