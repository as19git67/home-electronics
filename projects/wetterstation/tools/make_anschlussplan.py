"""
Erzeugt den Anschlussplan des RK-Verteilers der Wetterstation:
docs/anschlussplan.svg und (falls cairosvg installiert ist) docs/anschlussplan.pdf.

    pip install cairosvg   # nur für das PDF
    python3 tools/make_anschlussplan.py

Die Zeichnung ist nicht maßstäblich: Sie zeigt Geräte, Stecker, Durchführungen
und Leitungen, nicht die genaue Lage der Stecker auf der Platine. Belegung aus
README.md (Abschnitt „Stecker“) und docs/aussensteckverbinder.md, Annahmen in
docs/anschlussplan.md. Stil wie projects/gartenbewaesserung/tools/make_anschlussplan.py.
Blattformat A3 quer, Einheiten in mm.
"""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 420, 297
F = 'font-family="DejaVu Sans, Arial, sans-serif"'

# Leiterfarben
C = {
    "L": "#8b4513", "N": "#1f5fbf", "PE": "#2e9d3a",
    "P5": "#d62728", "P33": "#e67e00", "GND": "#000000",
    "I2C": "#138d75", "SIG": "#c2185b", "UART": "#7b3fbf", "HF": "#7f7f7f",
}
SW = 0.4  # Strichstärke Leitungen

o = []


def text(x, y, s, size=2.2, anchor="start", weight="normal", color="black", rot=None, italic=False):
    tr = f' transform="rotate({rot} {x:g} {y:g})"' if rot is not None else ""
    st = ' font-style="italic"' if italic else ""
    o.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" text-anchor="{anchor}" '
             f'font-weight="{weight}" fill="{color}"{st}{tr} {F}>{escape(s, quote=False)}</text>')


def lines(x, y, rows, size=2.1, dy=None, **kw):
    dy = dy or size * 1.3
    for i, s in enumerate(rows):
        text(x, y + i * dy, s, size, **kw)


def rect(x, y, w, h, fill="white", stroke="black", sw=0.3, dash=None, rx=0.8):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{fill}" '
             f'stroke="{stroke}" stroke-width="{sw:g}"{d}/>')


def wire(pts, kind, dash=None, sw=SW):
    d = "M" + " L".join(f"{x:g} {y:g}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<path d="{d}" fill="none" stroke="{C[kind]}" stroke-width="{sw:g}" '
             f'stroke-linejoin="round"{da}/>')
    if kind == "PE":  # grün-gelb
        o.append(f'<path d="{d}" fill="none" stroke="#f1c40f" stroke-width="{sw:g}" '
                 'stroke-dasharray="1.2 1.2" stroke-linejoin="round"/>')


def dot(x, y, kind):
    o.append(f'<circle cx="{x:g}" cy="{y:g}" r="0.75" fill="{C[kind]}"/>')


def term(x, y, label="", below=False, size=1.7):
    o.append(f'<circle cx="{x:g}" cy="{y:g}" r="0.9" fill="white" stroke="black" stroke-width="0.2"/>')
    if label:
        text(x, y + (3.2 if below else -1.8), label, size, "middle")


def bracket(x0, x1, y, rows, size=1.9):
    o.append(f'<path d="M{x0:g} {y - 1.2:g}V{y:g}H{x1:g}V{y - 1.2:g}" fill="none" stroke="black" '
             'stroke-width="0.25"/>')
    lines(x0, y + 3.2, rows, size)


# ---------------------------------------------------------------- Rahmen, Titel
o.append(f'<rect x="5" y="5" width="{W - 10}" height="{H - 10}" fill="none" stroke="black" stroke-width="0.5"/>')
text(12, 15, "Wetterstation – Anschlussplan RK-Verteiler (Hutschiene)", 4.2, weight="bold")
text(12, 20.5, "Nicht maßstäblich. Lage der Stecker schematisch, Pinfolge siehe Beschriftung. "
     "(A1)…(A14) = Annahmen und offene Punkte, siehe unten.", 2.3)

# ---------------------------------------------------------------- RK-Gehäuse und Hutschiene
RX0, RX1, RY0, RY1 = 15, 318, 28, 194    # Innenraum RK-Verteiler, Unterseite bei RY1
rect(RX0, RY0, RX1 - RX0, RY1 - RY0, fill="#fbfbf6", sw=0.7, rx=3)
text(RX0 + 3, RY0 + 5, "RK-Verteiler (ELS/Spelsberg, Kunststoff), Größe offen (A1)", 2.4, weight="bold")
text(RX0 + 3, RY0 + 8.5, "Alle Durchführungen an der Unterseite (Wasser läuft ab)", 1.9, color="#555555")
o.append(f'<rect x="{RX0 + 3}" y="94" width="{RX1 - RX0 - 6}" height="7.5" fill="#dddddd" stroke="none"/>')
text(RX1 - 4, 99.3, "Hutschiene", 1.8, "end", color="#555555")

DY0, DY1 = 58, 140   # Ober-/Unterkante der Hutschienengehäuse

# ---------------------------------------------------------------- A2 Nav-Platine (links)
NX0, NX1 = 38, 88
rect(NX0, DY0, NX1 - NX0, DY1 - DY0, fill="#fff4e6", sw=0.35)
text((NX0 + NX1) / 2, 74, "A2  Nav-Platine", 2.6, "middle", "bold")
lines((NX0 + NX1) / 2, 78.5, ["u-blox ZED-F9P (RTK-Basis)", "Camdenboss CNMB/3 (3 TE)",
                              "Platine 74 × 38,5 mm", "aus projects/minimo", "Antenne über U.FL (A7)"],
      1.9, anchor="middle")
# Antennenbuchse U.FL auf der Platine, Kabel nach oben heraus
SMA_X = 45
rect(SMA_X - 3, DY0, 6, 5, fill="white", sw=0.25, rx=0.4)
text(SMA_X, DY0 + 8, "U.FL", 1.7, "middle", "bold")
# USB-C unten (ohne Leitung)
rect(80, DY1 - 5, 7, 5, fill="white", sw=0.25, rx=0.4)
text(83.5, DY1 - 6.5, "USB-C", 1.6, "middle", "bold")
text(83.5, DY1 + 3, "u-center", 1.5, "middle", color="#555555")


def conn_bottom(name, pins, note=None, x_name=None):
    """Stecker an der Unterkante (y = DY1); pins: Liste (x, Pinnummer, Signal)."""
    xs = [p[0] for p in pins]
    x0, x1 = min(xs) - 3, max(xs) + 3
    rect(x0, DY1 - 13, x1 - x0, 13, fill="white", sw=0.25, rx=0.4)
    xn = x_name if x_name is not None else (x0 + x1) / 2
    text(xn, DY1 - 16.5, name, 2.2, "middle", "bold")
    if note:
        text(xn, DY1 - 19.5, note, 1.6, "middle", color="#555555")
    for x, n, sig in pins:
        term(x, DY1)
        text(x, DY1 - 1.6, str(n), 1.7, "middle", "bold")
        text(x + 0.6, DY1 - 3.6, sig, 1.5, "start", rot=-90)


def conn_top(name, pins, note=None):
    xs = [p[0] for p in pins]
    x0, x1 = min(xs) - 3, max(xs) + 3
    rect(x0, DY0, x1 - x0, 13, fill="white", sw=0.25, rx=0.4)
    text((x0 + x1) / 2, DY0 + 16.5, name, 2.2, "middle", "bold")
    if note:
        text((x0 + x1) / 2, DY0 + 19.5, note, 1.6, "middle", color="#555555")
    for x, n, sig in pins:
        term(x, DY0)
        text(x, DY0 + 3.4, str(n), 1.7, "middle", "bold")
        text(x + 0.6, DY0 + 5, sig, 1.5, "start", rot=90)


NAV = {4: 60, 3: 65, 2: 70, 1: 75}   # Nav J1, Ader -> x (Pin 1 rechts, verschachtelt zu J9)
conn_bottom("J1", [(NAV[4], 5, "TXD1"), (NAV[3], 4, "GND"), (NAV[2], 2, "RXD1"), (NAV[1], 1, "+5 V")],
            "2×3, Pin 3/6 frei")

# ---------------------------------------------------------------- A1 Hauptplatine (Mitte)
AX0, AX1 = 95, 260
rect(AX0, DY0, AX1 - AX0, DY1 - DY0, fill="#eef5ff", sw=0.35)
text(170, 84, "A1  Wetterstation – Hauptplatine (Variante „Wetterstation“)", 2.6, "middle", "bold")
lines(170, 88.5, ["im Hutschienengehäuse Camdenboss CNMB/6/2 (6 TE)",
                  "um 180° gedreht eingebaut: Sensorstecker zeigen nach unten (A4)",
                  "Stecker Molex Micro-Fit 3.0 liegend, Terminal Covers ausgeklinkt (A5)"],
      1.9, anchor="middle")
text(170, 104, "ESP32-WROOM-32UE (U.FL), BMP388 misst den Luftdruck im Verteiler (A11)", 1.8,
     "middle", color="#555555")

# Unterkante, von links nach rechts (Reihenfolge nach der 180°-Drehung: J9 J7 J6 J5 J4 J8)
J9 = {1: 103, 2: 108, 3: 113, 4: 118}
J7 = {1: 128, 2: 133, 3: 138, 4: 143}
J6 = {1: 166, 2: 171, 3: 176, 4: 181}
J5 = {1: 194, 2: 199}
J4 = {1: 212, 2: 217}
J8 = {3: 225, 1: 230, 2: 235, 4: 240}
conn_bottom("J9", [(J9[1], 1, "+5 V PTC"), (J9[2], 2, "TX→F9P"), (J9[3], 4, "GND"), (J9[4], 5, "RX←F9P")],
            "GNSS (2×3, Pin 3/6 frei)")
conn_bottom("J7", [(J7[1], 1, "+5 V PTC"), (J7[2], 2, "Feuchte"), (J7[3], 3, "GND"),
                   (J7[4], 4, "Temp.")], "SMT50 (1×4)")
conn_bottom("J6", [(J6[1], 1, "+3,3 V"), (J6[2], 2, "SDA A"), (J6[3], 3, "GND"), (J6[4], 4, "SCL A")],
            "Sensorkopf")
conn_bottom("J5", [(J5[1], 1, "Reed"), (J5[2], 2, "GND")], "Regen")
conn_bottom("J4", [(J4[1], 1, "Reed"), (J4[2], 2, "GND")], "Wind")
conn_bottom("J8", [(J8[3], 3, "GND"), (J8[1], 1, "+3,3 V PTC"), (J8[2], 2, "SDA B"), (J8[4], 4, "SCL B")],
            "Windkopf")
# Oberkante: J1 Versorgung (nach der Drehung oben rechts)
J1 = {2: 240, 1: 247}
conn_top("J1", [(J1[2], 2, "GND"), (J1[1], 1, "+5 V")], "5 V DC")

# WLAN-Antenne (U.FL am Modul, innen)
ANT = (200, 42)
o.append(f'<path d="M{ANT[0]:g} {ANT[1] + 6:g}V{ANT[1]:g}M{ANT[0] - 3:g} {ANT[1] - 3:g}L{ANT[0]:g} {ANT[1]:g}'
         f'L{ANT[0] + 3:g} {ANT[1] - 3:g}" fill="none" stroke="black" stroke-width="0.35"/>')
wire([(ANT[0], ANT[1] + 6), (ANT[0], 76), (210, 76)], "HF", dash="1 0.8")
o.append('<circle cx="210" cy="76" r="0.9" fill="white" stroke="black" stroke-width="0.2"/>')
text(211.5, 76.6, "U.FL", 1.6)
lines(ANT[0] + 4, ANT[1] - 1, ["WLAN-Klebeantenne Molex 146153-0100 (U.FL, 100 mm)",
                                "innen an die Verteilerwand, weg von Platine und GNSS (A10)"], 1.8)

# ---------------------------------------------------------------- G1 Netzteil (rechts)
GX0, GX1 = 268, 300
rect(GX0, DY0, GX1 - GX0, DY1 - DY0, fill="#f4f4f4", sw=0.35)
text((GX0 + GX1) / 2, 80, "G1", 2.6, "middle", "bold")
lines((GX0 + GX1) / 2, 84.5, ["Netzteil", "5 V DC, 1 TE", "z. B. Mean Well", "HDR-15-5", "(A2)"],
      1.9, anchor="middle")
G_P, G_M = 278, 290
term(G_P, DY0, "+V")
term(G_M, DY0, "−V")
G_L, G_N = 278, 290
term(G_L, DY1, "L", below=False)
term(G_N, DY1, "N", below=False)
text(G_L, DY1 - 3.5, "230 V AC", 1.6, "start", color="#555555")

# ---------------------------------------------------------------- Durchführungen an der Unterseite
WY = RY1 - 6   # Oberkante der Einbaubuchsen (innen), Lötkelche


def socket(name, pins, sub, x0=None, x1=None, kind_fill="#ffffff"):
    """Einbaubuchse in der Unterseite; pins: Liste (x, Pinnummer)."""
    xs = [p[0] for p in pins]
    a = x0 if x0 is not None else min(xs) - 4
    b = x1 if x1 is not None else max(xs) + 4
    rect(a, WY, b - a, 12, fill=kind_fill, sw=0.3, rx=1.5)
    for x, n in pins:
        term(x, WY)
        text(x, WY + 3.6, str(n), 1.6, "middle", "bold")
    text((a + b) / 2, WY + 8.5, name, 2.0, "middle", "bold")
    if sub:
        text((a + b) / 2, WY + 15.5, sub, 1.6, "middle")
    return a, b


# Gehäuse-Unterseite als dicke Linie (die Buchsen liegen darüber)
o.append(f'<line x1="{RX0}" y1="{RY1}" x2="{RX1}" y2="{RY1}" stroke="black" stroke-width="0.7" '
         'stroke-dasharray="4 1"/>')
text(RX1 - 2, RY1 - 1.2, "Unterseite", 1.7, "end", color="#555555")
B2 = {1: J7[1], 2: J7[2], 3: J7[3], 4: J7[4], 5: 148, 6: 153}
B4 = {1: J6[1], 2: J6[2], 3: J6[3], 4: J6[4]}
B3 = {1: J5[1], 2: J5[2]}
B1 = {5: J4[1], 3: J8[3], 1: J8[1], 2: J8[2], 4: J8[4]}
B5_X = 28
s5 = socket("B5", [], "", 21, 35, "#eeeeee")
o.append(f'<circle cx="{B5_X}" cy="{WY + 4:g}" r="1.4" fill="white" stroke="black" stroke-width="0.3"/>')
s2 = socket("B2", [(x, n) for n, x in B2.items()], "")
s4 = socket("B4", [(x, n) for n, x in B4.items()], "")
s3 = socket("B3", [(x, n) for n, x in B3.items()], "")
s1 = socket("B1", [(x, n) for n, x in B1.items()], "")
# Druckausgleich und Kabelverschraubung
rect(249, WY, 12, 12, fill="#eeeeee", sw=0.3, rx=6)
text(255, WY + 7, "DA", 1.9, "middle", "bold")
text(255, WY + 15.5, "LAPP 51730200", 1.6, "middle")
s6 = socket("KV", [(G_L, ""), (284, ""), (G_N, "")], "", 272, 296, "#eeeeee")
text(G_L, WY + 3.6, "L", 1.6, "middle", "bold")
text(284, WY + 3.6, "PE", 1.6, "middle", "bold")
text(G_N, WY + 3.6, "N", 1.6, "middle", "bold")

# ---------------------------------------------------------------- Verdrahtung innen
# Netz: Kabelverschraubung -> G1
wire([(G_L, WY), (G_L, DY1)], "L")
wire([(G_N, WY), (G_N, DY1)], "N")
# PE der Zuleitung auf PE-Klemme X1 (Netzteil Schutzklasse II)
wire([(284, WY), (284, 170), (306, 170), (306, 160)], "PE")
rect(302, 152, 8, 8, fill="#d8f0d0", sw=0.25, rx=0.3)
text(306, 157.3, "X1", 1.8, "middle", "bold")
text(306, 150.5, "PE (A3)", 1.5, "middle")

# 5 V: G1 -> J1 (Micro-Fit 43645-0200)
wire([(J1[1], DY0), (J1[1], 52), (G_P, 52), (G_P, DY0)], "P5")
wire([(J1[2], DY0), (J1[2], 49), (G_M, 49), (G_M, DY0)], "GND")
text(262, 47.5, "0,5 mm², Micro-Fit 43645-0200", 1.6, "middle", color="#555555")

# Nav J1 <-> J9, 4 Adern 1:1 (Pin 1/2/4/5), verschachtelt ohne Kreuzung
kinds = {1: "P5", 2: "UART", 3: "GND", 4: "UART"}
for k, y in ((1, 146), (2, 149), (3, 152), (4, 155)):
    wire([(NAV[k], DY1), (NAV[k], y), (J9[k], y), (J9[k], DY1)], kinds[k])
text(89, 159, "4 × 0,25–0,5 mm², 1:1, beide Enden 43025-0600 (A6)", 1.6, "middle", color="#555555")

# Antennenkabel: Nav oben -> Durchführung B5 unten
wire([(SMA_X, DY0), (SMA_X, 48), (B5_X, 48), (B5_X, WY + 4)], "HF", sw=0.9)
text(B5_X + 2.8, 120, "U.FL auf SMA-Einbaubuchse, Delock 88418 (A7)", 1.6, rot=-90, anchor="middle")

# Sensoren: Einbaubuchse (Litzen 0,25 mm², ca. 15 cm) -> Micro-Fit
sig_kind = {
    "B2": {1: "P5", 2: "SIG", 3: "GND", 4: "SIG"},
    "B4": {1: "P33", 2: "I2C", 3: "GND", 4: "I2C"},
    "B3": {1: "SIG", 2: "GND"},
}
for n, x in B2.items():
    if n <= 4:
        wire([(x, DY1), (x, WY)], sig_kind["B2"][n])
text(150.5, WY - 2, "5, 6 frei", 1.5, "middle", color="#555555")
for n, x in B4.items():
    wire([(x, DY1), (x, WY)], sig_kind["B4"][n])
for n, x in B3.items():
    wire([(x, DY1), (x, WY)], sig_kind["B3"][n])
# Windrad: B1.5 Reed -> J4.1, B1.3 GND -> J8.3 und J4.2, B1.1/2/4 -> J8.1/2/4
wire([(J4[1], DY1), (J4[1], WY)], "SIG")
wire([(J8[3], DY1), (J8[3], WY)], "GND")
wire([(J4[2], DY1), (J4[2], 166), (J8[3], 166)], "GND")
dot(J8[3], 166, "GND")
wire([(J8[1], DY1), (J8[1], WY)], "P33")
wire([(J8[2], DY1), (J8[2], WY)], "I2C")
wire([(J8[4], DY1), (J8[4], WY)], "I2C")
lines(36, 166, ["innen: Litzen 0,25 mm², ca. 15 cm, an die Lötkelche",
                "der Einbaubuchsen, Micro-Fit 43025 + Kontakte 43030 (A8)"], 1.6, color="#555555")

# ---------------------------------------------------------------- Außenseite
FY = WY + 12


def stub(x, kind, y1, sw=SW):
    wire([(x, FY), (x, y1)], kind, sw=sw)


stub(B5_X, "HF", 212, sw=0.9)
bracket(20, 37, 212, ["SMA-Einbaubuchse", "GNSS-Antenne", "(z. B. u-blox", "ANN-MB-00)", "aktiv, 3,3 V"], 1.7)
for x in (J7[1], J7[2], J7[3], J7[4]):
    stub(x, "SIG", 212)
bracket(124, 157, 212, ["Bodenfeuchte SMT50, Stecker SP1310/P6", "weiß = GND! (A9)"], 1.7)
for x in B4.values():
    stub(x, "I2C", 220)
bracket(162, 185, 220, ["Lamellengehäuse: SHT45", "und VEML7700 (A13)", "Stecker SP1310/P4"], 1.7)
for x in B3.values():
    stub(x, "SIG", 212)
bracket(190, 203, 212, ["Regenwippe", "SP1310/P2"], 1.7)
for x in B1.values():
    stub(x, "I2C", 220)
bracket(208, 244, 220, ["Windrad: Reed + VEML7700", "Stecker SP1310/P5, ≤ 2–3 m (A12)"], 1.7)
for x, k in ((G_L, "L"), (284, "PE"), (G_N, "N")):
    stub(x, k, 212)
bracket(249, 298, 212, ["Druckausgleich (Pflicht, A11) ·", "Netzzuleitung 230 V, 3 Adern", "(L, N, PE), Absicherung im Haus (A3)"], 1.7)

# ---------------------------------------------------------------- Legende und Schriftfeld (rechts)
LX, LY = 325, 28
rect(LX, LY, 85, 66, fill="white", sw=0.25)
text(LX + 3, LY + 5, "Legende", 2.6, weight="bold")
leg = [("L", "L 230 V AC"), ("N", "N"), ("PE", "PE"), ("P5", "+5 V DC"), ("P33", "+3,3 V (von der Platine)"),
       ("GND", "GND / 0 V"), ("I2C", "I²C (SDA/SCL)"), ("SIG", "Reed / Analog (SMT50)"),
       ("UART", "UART Hauptplatine ↔ F9P"), ("HF", "HF-Kabel (GNSS, WLAN)")]
for i, (k, s) in enumerate(leg):
    cy = LY + 10 + i * 5.3
    wire([(LX + 3, cy), (LX + 12, cy)], k, sw=0.9 if k == "HF" else SW)
    text(LX + 14, cy + 0.8, s, 2.1)

rect(LX, 100, 85, 58, fill="white", sw=0.25)
text(LX + 3, 105, "Belegung der Einbaubuchsen (Weipu SP13)", 2.2, weight="bold")
lines(LX + 3, 110, [
    "B1 Windrad 5-pol.: 1 +3,3 V→J8.1, 2 SDA B→J8.2,",
    "     3 GND→J8.3+J4.2, 4 SCL B→J8.4, 5 Reed→J4.1",
    "B2 SMT50 6-pol.: 1 +5 V braun→J7.1, 2 Feuchte",
    "     gelb→J7.2, 3 GND weiß→J7.3, 4 Temp. grün→J7.4,",
    "     5/6 frei",
    "B3 Regen 2-pol.: 1 Reed→J5.1, 2 GND→J5.2",
    "B4 Sensorkopf 4-pol.: 1:1 auf J6",
    "     (1 +3,3 V, 2 SDA A, 3 GND, 4 SCL A)",
    "B5 SMA-Einbaubuchse → U.FL der Nav-Platine",
    "Einbaubuchsen SP1312/Sn-C, Kabelstecker SP1310/Pn",
    "Verwechslungsschutz über die Polzahl.",
    "Details: docs/aussensteckverbinder.md",
], 1.85, dy=3.6)

rect(LX, 162, 85, 26, fill="white", sw=0.3, rx=0)
text(LX + 3, 168, "Wetterstation – Anschlussplan", 2.6, weight="bold")
lines(LX + 3, 172.5, ["Repo: projects/wetterstation/docs/anschlussplan.svg",
                      "erzeugt mit tools/make_anschlussplan.py",
                      "Nav-Platine: projects/minimo (navplatine)",
                      "Blatt A3 quer, nicht maßstäblich"], 1.8, dy=3.5)

# ---------------------------------------------------------------- Annahmen
NX, NY = 12, 233
text(NX, NY, "Annahmen und offene Punkte (nicht festgelegt, vor dem Aufbau klären)", 2.6, weight="bold")
notes = [
    "A1  RK-Verteiler (ELS/Spelsberg, Kunststoff): Größe offen. Hutschiene mindestens 10 TE (3 + 6 + 1), dazu Platz für Kabelbögen "
    "unter den Steckern; Tiefe für CNMB (58 mm) + Hutschiene.",
    "A2  Netzteil 5 V, 1 TE, Typ offen, z. B. Mean Well HDR-15-5 (5 V / 2,4 A, Schutzklasse II, kein PE). Bedarf unter 1 A "
    "(ESP32, F9P < 150 mA, Sensoren). Klemmenlage je nach Typ.",
    "A3  Netzzuleitung 230 V über Kabelverschraubung (Größe nach Kabel), abgesichert im Haus (LS + FI 30 mA, Außenbereich). "
    "PE der Zuleitung auf PE-Klemme X1. Arbeiten an 230 V nur durch eine Elektrofachkraft.",
    "A4  Reihenfolge auf der Schiene: Nav – Hauptplatine – Netzteil. CNMB/6 um 180° gedreht (Sensorstecker unten zu den Buchsen, "
    "J1 oben zum Netzteil). Lage der Nav-Platine im CNMB/3 frei wählbar.",
    "A5  Terminal Covers des CNMB/6 an den Steckerstellen ausklinken (docs/gehaeuse-cnmb6.md); im CNMB/3 Öffnungen für Antennenkabel, "
    "J1-Kabel und USB-C bohren/feilen.",
    "A6  Nav ↔ Hauptplatine: Kabel 2×3 1:1 J9 ↔ J1 (+5 V über PTC 200 mA, UART1 des F9P an UART2 des ESP32). J9-Ende Gold-, Nav-Ende "
    "Zinnkontakte. Was der ESP mit den RTK-Daten macht (Weiterleitung an den Mäher), ist offen.",
    "A7  Antennenkabel Delock 88418 (U.FL auf SMA-Einbaubuchse, 50 cm): Länge und Biegeradius vor dem Kauf prüfen. "
    "Spritzwasserschutz der Buchse ist nicht angegeben: mit Dichtring abdichten.",
    "A8  Einbaubuchsen: Litzen 0,25 mm² an die Lötkelche, Schrumpfschlauch, Micro-Fit 43025-0200/-0400 mit Kontakten 43030-0008 (Gold).",
    "A9  SMT50-Aderfarben weichen von der Norm ab (weiß = GND): nach Pinnummer löten, nicht nach Farbe.",
    "A10 WLAN-Antenne innen (Verteiler aus Kunststoff), nicht hinter Metall und nicht neben der GNSS-Antenne; bei schlechtem Empfang "
    "Antenne außen nachrüsten.",
    "A11 Druckausgleichselement ist Pflicht (Kondenswasser, Luftdruckmessung des BMP388 im Verteiler).",
    "A12 Kabel zum Windrad höchstens 2–3 m (I²C direkt, Bus B mit 50 kHz). Lage der Buchsen an der Unterseite frei wählbar, "
    "ca. 25–30 mm Abstand für die Überwurfmuttern.",
    "A13 Lamellengehäuse: Klimaplatine (SHT45) und Lichtplatine (VEML7700) hintereinander an J6, 1:1, Kabel zusammen bis ca. 2 m "
    "(Bus A). Der VEML7700 im Windrad hat dieselbe Adresse, hängt aber an Bus B.",
    "A14 J1 nur 5 V: Der gleiche 1×2-Stecker führt bei der Gartenbewässerung 24 V. Hauptplatine aus der Bestellung „Kombi“: vorher R1, D1, "
    "R16, R17 und F1 nachlöten (docs/bestueckung-jlcpcb.md).",
]
lines(NX, NY + 4.5, notes, 1.85, dy=3.9)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">\n'
       "<title>Wetterstation – Anschlussplan RK-Verteiler</title>\n"
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="white"/>\n' + "\n".join(o) + "\n</svg>\n")
out = ROOT / "docs" / "anschlussplan.svg"
out.write_text(svg)
print(f"{out.relative_to(ROOT)} geschrieben")
try:
    import cairosvg
except ImportError:
    print("cairosvg fehlt, kein PDF (pip install cairosvg)")
else:
    cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(ROOT / "docs" / "anschlussplan.pdf"))
    print("docs/anschlussplan.pdf geschrieben")
