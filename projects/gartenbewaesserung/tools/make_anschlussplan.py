"""
Erzeugt den Anschlussplan des Verteilergehäuses im Garten:
docs/anschlussplan.svg und (falls cairosvg installiert ist) docs/anschlussplan.pdf.

    pip install cairosvg   # nur für das PDF
    python3 tools/make_anschlussplan.py

Die Zeichnung ist nicht maßstäblich: Sie zeigt Geräte, Klemmen und Leitungen,
nicht die genaue Lage der Stecker auf der Platine. Steckerbelegung aus
README.md (Abschnitt „Stecker“), Annahmen in docs/anschlussplan.md.
Blattformat A2 quer, Einheiten in mm.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 594, 420
F = 'font-family="DejaVu Sans, Arial, sans-serif"'

# Leiterfarben
C = {
    "L1": "#8b4513", "L2": "#000000", "L3": "#7f7f7f", "N": "#1f5fbf", "PE": "#2e9d3a",
    "P24": "#d62728", "M24": "#3b3b98", "AC": "#e67e00", "AC2": "#9b59b6",
    "CTL": "#c2185b", "P5": "#ff7f9f", "SIG": "#138d75",
}
SW = 0.4  # Strichstärke Leitungen

o = []


def text(x, y, s, size=2.2, anchor="start", weight="normal", color="black", rot=None, italic=False):
    tr = f' transform="rotate({rot} {x:g} {y:g})"' if rot is not None else ""
    st = ' font-style="italic"' if italic else ""
    o.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" text-anchor="{anchor}" '
             f'font-weight="{weight}" fill="{color}"{st}{tr} {F}>{s}</text>')


def lines(x, y, rows, size=2.1, dy=None, **kw):
    dy = dy or size * 1.3
    for i, s in enumerate(rows):
        text(x, y + i * dy, s, size, **kw)


def rect(x, y, w, h, fill="white", stroke="black", sw=0.3, dash=None, rx=0.8):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{fill}" '
             f'stroke="{stroke}" stroke-width="{sw:g}"{d}/>')


def wire(pts, kind, dash=None):
    d = "M" + " L".join(f"{x:g} {y:g}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<path d="{d}" fill="none" stroke="{C[kind]}" stroke-width="{SW}" '
             f'stroke-linejoin="round"{da}/>')
    if kind == "PE":  # grün-gelb
        o.append(f'<path d="{d}" fill="none" stroke="#f1c40f" stroke-width="{SW}" '
                 'stroke-dasharray="1.2 1.2" stroke-linejoin="round"/>')


def dot(x, y, kind):
    o.append(f'<circle cx="{x:g}" cy="{y:g}" r="0.75" fill="{C[kind]}"/>')


def term(x, y, label, below=False, size=1.7):
    o.append(f'<circle cx="{x:g}" cy="{y:g}" r="0.9" fill="white" stroke="black" stroke-width="0.2"/>')
    text(x, y + (3.2 if below else -1.8), label, size, "middle")


def device(x, y, w, h, name, sub, terms, ty):
    """terms: Liste (x, Bezeichnung); Klemmen an der Unterkante (y + h)."""
    rect(x, y, w, h, fill="#f4f4f4")
    text(x + w / 2, y + 4.5, name, 2.6, "middle", "bold")
    lines(x + w / 2, y + 8, sub, 1.9, anchor="middle")
    for tx, lab in terms:
        term(tx, y + h, lab)


def hline(y, x0, x1, kind):
    wire([(x0, y), (x1, y)], kind)


# ---------------------------------------------------------------- Rahmen, Titel
o.append(f'<rect x="5" y="5" width="{W - 10}" height="{H - 10}" fill="none" stroke="black" stroke-width="0.5"/>')
text(12, 15, "Gartenbewässerung – Anschlussplan Verteilergehäuse (zweireihig, Hutschiene)", 4.2, weight="bold")
text(12, 20.5, "Nicht maßstäblich. Lage der Stecker auf der Platine schematisch, Pinfolge siehe Beschriftung. "
     "(A1)…(A17) = Annahmen und offene Punkte, siehe rechts.", 2.3)

# ---------------------------------------------------------------- Reihe 1
R1Y, R1H = 27, 43           # Gerätekästen, Klemmen bei y = 70
TY = R1Y + R1H
text(12, R1Y + 2, "Reihe 1", 2.4, weight="bold", rot=-90, anchor="end")
o.append(f'<rect x="14" y="{R1Y + 18}" width="232" height="7.5" fill="#dddddd" stroke="none"/>')

device(18, R1Y, 62, R1H, "G1  Netzteil 24 V DC", ["Hutschienen-Netzteil", "(LOGO!Power o. ä.)"],
       [(24, "L"), (31, "N"), (38, "PE"), (60, "+"), (68, "−")], TY)
text(64, TY - 5, "24 V DC", 1.8, "middle")
device(86, R1Y, 30, R1H, "K1", ["Koppelrelais", "1 TE, Spule 24 V DC", "Kontakt 230 V AC", "(A5)"],
       [(90, "A1"), (96, "A2"), (104, "11"), (110, "14")], TY)
device(122, R1Y, 50, R1H, "T1  Trafo", ["230 V / 24 V AC", "für die Ventile", "Primärsicherung? (A5)"],
       [(127, "L"), (134, "N"), (141, "PE"), (156, "24~"), (163, "24~")], TY)
device(178, R1Y, 22, R1H, "Q1", ["Schalter", "1 TE", "schaltet L2", "(A10)"],
       [(183, "2"), (191, "1")], TY)
device(206, R1Y, 36, R1H, "X0", ["Schuko-Steckdose", "für Hutschiene", "an L3", "Lage (A7)"],
       [(213, "L"), (223, "N"), (233, "PE")], TY)

# ---------------------------------------------------------------- Legende
LX, LY = 256, R1Y
rect(LX, LY, 150, 43, fill="white", sw=0.25)
text(LX + 3, LY + 5, "Legende", 2.6, weight="bold")
leg = [("L1", "L1 230 V (im Haus per KNX geschaltet)"), ("L2", "L2 230 V (L2' = nach Q1)"),
       ("L3", "L3 230 V"), ("N", "N"), ("PE", "PE"),
       ("P24", "+24 V DC"), ("M24", "0 V (GND) 24 V DC"), ("CTL", "Steuerleitung, geschaltet (24 V DC)"),
       ("AC", "24 V AC Ventil (geschaltet)"), ("AC2", "24 V AC Rückleiter"), ("SIG", "Signale (1-Wire, 4–20 mA, I²C, Takt, Endlagen)"),
       ("P5", "+5 V DC (J1–J9)")]
for i, (k, s) in enumerate(leg):
    cx = LX + 3 + (i // 6) * 73
    cy = LY + 10 + (i % 6) * 5.4
    wire([(cx, cy), (cx + 9, cy)], k)
    text(cx + 11, cy + 0.8, s, 2.1)

# ---------------------------------------------------------------- Reihe 2: Bewässerungsplatine A2
R2Y, R2B = 150, 225         # Ober- und Unterkante der Platine A2
text(12, R2Y + 2, "Reihe 2", 2.4, weight="bold", rot=-90, anchor="end")
rect(18, R2Y, 204, R2B - R2Y, fill="#eef5ff", sw=0.35)
text(120, R2Y + 30, "A2  Bewässerungsplatine", 2.8, "middle", "bold")
lines(120, R2Y + 35, ["im Hutschienengehäuse Camdenboss CNMB/6 (6 TE), neben A1",
                      "macht aus 24 V auch die 5 V für A1 (über J1 Pin 6)",
                      "Stecker Molex Micro-Fit 3.0, Kabel 0,5 mm² (20 AWG) mit Crimpkontakten 43030"],
      2.0, dy=4.2, anchor="middle")


def conn(name, pins, note=None, y=R2Y, below=False):
    """pins: Liste (x, Pinnummer, Signal). Stecker an der Oberkante y des
    Geräts, mit below=True an der Unterkante y."""
    xs = [p[0] for p in pins]
    x0, x1 = min(xs) - 3, max(xs) + 3
    rect(x0, y - 13 if below else y, x1 - x0, 13, fill="white", sw=0.25, rx=0.4)
    text((x0 + x1) / 2, y - 14.5 if below else y + 16.5, name, 2.2, "middle", "bold")
    if note:
        text((x0 + x1) / 2, y - 17.5 if below else y + 19.5, note, 1.7, "middle", color="#555555")
    for x, n, sig in pins:
        term(x, y, "")
        text(x, y - 2.2 if below else y + 3.4, str(n), 1.7, "middle", "bold")
        text(x + 0.6, y - 12.2 if below else y + 5, sig, 1.5, "start", rot=90)


conn("J5", [(24, 1, "+24 V"), (30, 2, "GND")], "24 V DC von G1")
conn("J8", [(42, 1, "+24 V"), (48, 2, "Rel. 1"), (54, 3, "Rel. 2"), (60, 4, "Rel. 3")], "Relais 24 V DC, 1 und 3 frei (A8)")
conn("J3", [(84, 1, "Phase"), (87, 2, "frei"), (90, 3, "Rückl.")], "Trafo 24 V AC")
conn("J9", [(105, 1, "+24 V"), (110, 2, "Ausg. 1")], "Entwässerung")
conn("J10", [(125, 1, "+24 V"), (130, 2, "Ausg. 2")], "24 V DC, frei (A9)")
J2X = [210 - 6 * k for k in range(8)]           # Pin 1 rechts
J2S = ["V1", "V2", "V3", "V4", "R1", "R2", "R3", "R4"]
conn("J2", [(J2X[k], k + 1, J2S[k]) for k in range(8)], "Ventile 24 V AC")
# Unterkante: Bus zur Hauptplatine, Füllstand, Kugelhahn, Ventile 5–8
J9X = [39, 45, 51, 57, 63, 69]
BUS = ["+5 V", "SDA", "Takt", "GND", "SCL", "+5 V"]
conn("J1", [(x, i + 1, BUS[i]) for i, x in enumerate(J9X)], "1:1 zu A1 J9", y=R2B, below=True)
conn("J6", [(81 + 5 * i, i + 1, (BUS[:5] + ["frei"])[i]) for i in range(6)], "Bus weiter, frei (A16)", y=R2B, below=True)
J11X = [117, 123]
conn("J11", [(117, 1, "Schl. +"), (123, 2, "Schl. −")], "4–20 mA", y=R2B, below=True)
J4X = [134, 139, 144, 149, 154]                 # zu X5.1 … X5.5
conn("J4", [(134, 3, "+24 V"), (139, 5, "Steuer"), (144, 4, "GND"), (149, 1, "zu"), (154, 2, "auf"),
            (159, 6, "frei")], "Motorkugelhahn", y=R2B, below=True)
J7X = [168 + 6 * k for k in range(8)]
conn("J7", [(J7X[k], k + 1, f"V{k + 5}" if k < 4 else f"R{k + 1}") for k in range(8)], "Ventile 24 V AC",
     y=R2B, below=True)

# ---------------------------------------------------------------- Reihe 2: Klemmen
XT, XB = 160, 196  # Klemmen oben (innen) / unten (außen)


def strip(name, x0, labels, colors, title, XT=XT, XB=XB):
    xs = []
    for i, lab in enumerate(labels):
        x = x0 + 6 * i
        fill = colors[i] if colors else "#f0f0f0"
        rect(x, XT, 6, XB - XT, fill=fill, sw=0.25, rx=0.3)
        o.append(f'<circle cx="{x + 3:g}" cy="{XT + 3:g}" r="1.1" fill="white" stroke="black" stroke-width="0.2"/>')
        o.append(f'<circle cx="{x + 3:g}" cy="{XB - 3:g}" r="1.1" fill="white" stroke="black" stroke-width="0.2"/>')
        text(x + 3, XT + 9, str(i + 1), 1.8, "middle", "bold")
        text(x + 3.7, XT + 11.5, lab, 1.8, "start", rot=90)
        xs.append(x + 3)
    text(x0 + 3 * len(labels), XB + 13.5, f"{name}", 2.4, "middle", "bold")
    text(x0 + 3 * len(labels), XB + 16.5, title, 1.7, "middle")
    o.append(f'<rect x="{x0 - 0.8:g}" y="{XT:g}" width="0.8" height="{XB - XT:g}" fill="#888"/>')
    o.append(f'<rect x="{x0 + 6 * len(labels):g}" y="{XT:g}" width="0.8" height="{XB - XT:g}" fill="#888"/>')
    return xs


GY = "#d8f0d0"
X3 = strip("X3", 236, ["Ventil 1", "Ventil 2", "Ventil 3", "Ventil 4", "Rückl. 1", "Rückl. 2",
                       "Rückl. 3", "Rückl. 4"], None, "Ventile 24 V AC")
X7 = strip("X7", 298, ["− (geschaltet)", "+24 V"], None, "Entwässerung 24 V DC")
X1 = strip("X1", 332, ["L1", "L2", "L3", "N", "PE"], ["#f0f0f0"] * 3 + ["#cfe0ff", GY],
           "Netz (Erdkabel)")
X2 = strip("X2", 368, ["L1", "N", "PE"], ["#f0f0f0", "#cfe0ff", GY], "Pumpe")
XT0 = XT + 3   # Klemmstelle innen
XB0 = XB - 3   # Klemmstelle außen

# ---------------------------------------------------------------- 230-V-Verdrahtung
Q1_OUT, Q1_IN = 183, 191
# L2 vom Erdkabel zum Schalter
wire([(X1[1], XT0), (X1[1], 84), (Q1_IN, 84), (Q1_IN, TY)], "L2")
# L2' nach dem Schalter: Netzteil und Koppelrelais-Kontakt 11
wire([(Q1_OUT, TY), (Q1_OUT, 80), (24, 80), (24, TY)], "L2")
wire([(104, 80), (104, TY)], "L2")
dot(104, 80, "L2")
text(150, 79.2, "L2'", 2.0, "middle")
# K1 14 -> Trafo L
wire([(110, TY), (110, 76), (127, 76), (127, TY)], "L2")
text(118.5, 75.2, "L2' geschaltet", 1.7, "middle")
# N
wire([(X1[3], XT0), (X1[3], 88), (31, 88), (31, TY)], "N")
for x in (134, 223):
    wire([(x, 88), (x, TY)], "N")
    dot(x, 88, "N")
# PE
wire([(X1[4], XT0), (X1[4], 92), (38, 92), (38, TY)], "PE")
for x in (141, 233):
    wire([(x, 92), (x, TY)], "PE")
    dot(x, 92, "PE")
# L3 zur Steckdose
wire([(X1[2], XT0), (X1[2], 96), (213, 96), (213, TY)], "L3")
# Brücken X1 -> X2 (Pumpe)
wire([(X1[0], XT0), (X1[0], 156), (X2[0], 156), (X2[0], XT0)], "L1")
wire([(X1[3], 152), (X2[1], 152), (X2[1], XT0)], "N")
dot(X1[3], 152, "N")
wire([(X1[4], 149), (X2[2], 149), (X2[2], XT0)], "PE")
dot(X1[4], 149, "PE")

# ---------------------------------------------------------------- 24-V-Verdrahtung
wire([(60, TY), (60, 102), (24, 102), (24, R2Y)], "P24")
wire([(68, TY), (68, 105), (30, 105), (30, R2Y)], "M24")
wire([(90, TY), (90, 108), (42, 108), (42, R2Y)], "P24")      # K1 A1 an J8.1 (+24 V)
wire([(96, TY), (96, 111), (54, 111), (54, R2Y)], "CTL")      # K1 A2 an J8.3 (Relais 2)
wire([(156, TY), (156, 114), (84, 114), (84, R2Y)], "AC")     # Trafo -> J3.1
wire([(163, TY), (163, 117), (90, 117), (90, R2Y)], "AC2")    # Trafo -> J3.3

# J9 (Ausgang 1) -> X7, Entwässerungsventil
wire([(110, R2Y), (110, 129), (X7[0], 129), (X7[0], XT0)], "CTL")
wire([(105, R2Y), (105, 126), (X7[1], 126), (X7[1], XT0)], "P24")

# J2 Pin k -> X3.k (verschachtelt, ohne Kreuzung)
for k in range(8):
    y = 146 - 2 * k
    wire([(J2X[k], R2Y), (J2X[k], y), (X3[k], y), (X3[k], XT0)], "AC" if k < 4 else "AC2")

# ---------------------------------------------------------------- Außenseite (Feldkabel)
FY = XB0


def stubs(xs, kind, length=7, y=FY):
    for x in xs:
        wire([(x, y), (x, y + length)], kind)


def bracket(x0, x1, y, rows, size=1.9):
    o.append(f'<path d="M{x0:g} {y - 1.2:g}V{y:g}H{x1:g}V{y - 1.2:g}" fill="none" stroke="black" '
             'stroke-width="0.25"/>')
    lines(x0, y + 3.2, rows, size)


stubs(X3[:4], "AC")
stubs(X3[4:], "AC2")
bracket(X3[0] - 1, X3[7] + 1, FY + 23, ["Ventilkabel zu den Magnetventilen 1–4 (24 V AC),",
                                         "je Ventil Hin- und Rückleiter (X3.k und X3.k+4) (A11)"])
stubs([X7[0]], "CTL")
stubs([X7[1]], "P24")
bracket(X7[0] - 1, X7[1] + 1, FY + 23, ["Kabel zum Entwässerungs-", "ventil FSA M-1_2-24-C,", "stromlos zu (A17)"])
stubs([X1[0]], "L1")
stubs([X1[1]], "L2")
stubs([X1[2]], "L3")
stubs([X1[3]], "N")
stubs([X1[4]], "PE")
bracket(X1[0] - 1, X1[4] + 1, FY + 23, ["Erdkabel vom Haus, 5 Adern (A4)",
                                         "L1 im Haus über KNX-Schaltaktor,",
                                         "Absicherung/FI im Haus (A1, A2)"])
stubs([X2[0]], "L1")
stubs([X2[1]], "N")
stubs([X2[2]], "PE")
bracket(X2[0] - 1, X2[2] + 1, FY + 47, ["230-V-Leitung zur Pumpe", "im Brunnenschacht (3 Adern)"])

# ---------------------------------------------------------------- Reihe 2: Hauptplatine A1
R3Y = 290                   # Oberkante der Platine A1
text(12, R3Y + 2, "Reihe 2 (weiter)", 2.4, weight="bold", rot=-90, anchor="end")
rect(18, R3Y, 182, 50, fill="#eef5ff", sw=0.35)
text(109, R3Y + 28, "A1  Hauptplatine (ESP32), gleich wie bei der Wetterstation", 2.8, "middle", "bold")
lines(109, R3Y + 33, ["im Hutschienengehäuse Camdenboss CNMB/3 (3 TE)",
                      "WLAN-Antenne extern über U.FL-Pigtail",
                      "J4 bis J7 frei (Wind, Regen, Sensorkopf, SMT50)"], 2.0, dy=4, anchor="middle")
text(109, R3Y + 46, "J1 (5 V) nicht bestücken: gleiche Bauform wie J5 von A2 mit 24 V (A13)", 2.0, "middle",
     color=C["P24"], weight="bold")
conn("J9", [(x, i + 1, BUS[i]) for i, x in enumerate(J9X)], "1:1 zu A2 J1", y=R3Y)
J8X = [162, 156, 150]                           # zu X4.1 … X4.3
conn("J8", [(162, 1, "+3,3 V"), (156, 2, "DQ"), (150, 3, "GND"), (144, 4, "frei")], "1-Wire", y=R3Y)

X4 = strip("X4", 236, ["+3,3 V", "DQ", "GND", "4–20 +", "4–20 −"], None, "Sensoren", XT=R3Y + 10, XB=R3Y + 46)
X5 = strip("X5", 278, ["+24 V", "Steuer", "GND", "zu", "auf"], None, "Motorkugelhahn",
           XT=R3Y + 10, XB=R3Y + 46)
X6 = strip("X6", 332, ["Ventil 5", "Ventil 6", "Ventil 7", "Ventil 8", "Rückl. 5", "Rückl. 6",
                       "Rückl. 7", "Rückl. 8"], None, "Ventile 24 V AC", XT=R3Y + 10, XB=R3Y + 46)
YT = R3Y + 13
# Bus A2 J1 -> A1 J9, 1:1
for x, k in zip(J9X, ("P5", "SIG", "SIG", "M24", "SIG", "P5")):
    wire([(x, R2B), (x, R3Y)], k)
text(72, 258, "Kabel 2×3 1:1, 43025-0600 an beiden Enden", 1.8, color="#555555")
# A1 J8 -> X4.1–3, A2 J11 -> X4.4/5, J4 -> X5, J7 -> X6 (verschachtelt, ohne Kreuzung)
for k in range(3):
    y = 286 - 2 * k
    wire([(J8X[k], R3Y), (J8X[k], y), (X4[k], y), (X4[k], YT)], "SIG")
for k in range(2):
    y = 279 - 2 * k
    wire([(J11X[k], R2B), (J11X[k], y), (X4[3 + k], y), (X4[3 + k], YT)], "SIG")
for k, kind in enumerate(("P24", "CTL", "M24", "SIG", "SIG")):
    y = 273 - 2 * k
    wire([(J4X[k], R2B), (J4X[k], y), (X5[k], y), (X5[k], YT)], kind)
for k in range(8):
    y = 261 - 2 * k
    wire([(J7X[k], R2B), (J7X[k], y), (X6[k], y), (X6[k], YT)], "AC" if k < 4 else "AC2")
FY2 = R3Y + 43
# zwei 1-Wire-Kabel auf X4.1–3
for x in X4[:3]:
    wire([(x, FY2), (x - 1.3, FY2 + 7)], "SIG")
    wire([(x, FY2), (x + 1.3, FY2 + 7)], "SIG")
stubs(X4[3:], "SIG", y=FY2)
bracket(X4[0] - 2, X4[2] + 2, FY2 + 23, ["2 Kabel (je 3 Adern)", "zu 2 × DS18B20,",
                                          "Brunnenschacht; je", "Klemme 2 Leiter (A7)"])
bracket(X4[3] - 1, X4[4] + 1, FY2 + 39, ["Kabel zum hydrostatischen Sensor (4–20 mA, 2 Adern),",
                                          "Brunnenschacht; Schirm? (A12)"])
for x, k in zip(X5, ("P24", "CTL", "M24", "SIG", "SIG")):
    stubs([x], k, y=FY2)
bracket(X5[0] - 1, X5[4] + 1, FY2 + 23,
        ["Kabel mit M12-Buchse (5-polig,", "A-kodiert) zum Kugelhahn", "FSA BM-1-24LM5FS-2W,",
         "X5.k = M12 Pin k (A14, A15)"])
stubs(X6[:4], "AC", y=FY2)
stubs(X6[4:], "AC2", y=FY2)
bracket(X6[0] - 1, X6[7] + 1, FY2 + 23, ["Ventilkabel zu den Magnetventilen 5–8 (24 V AC),",
                                          "je Ventil X6.k und X6.k+4 (A11)"])

# ---------------------------------------------------------------- Annahmen
NX, NY = 424, 32
text(NX, NY, "Annahmen und offene Punkte (nicht festgelegt, vor dem Aufbau klären)", 2.6, weight="bold")
notes = [
    "A1  Absicherung im Haus: L1, L2, L3 je eigener Leitungsschutzschalter, Werte offen. Steckdose X0 und Pumpe",
    "      im Außenbereich: Fehlerstromschutz 30 mA vorgesehen (im Haus). L1 schaltet ein KNX-Aktor im Haus.",
    "A2  Ein gemeinsamer N für L1–L3 setzt einen gemeinsamen (4-poligen) FI voraus; getrennte FI je Phase lösen sonst aus.",
    "A3  PE: Erdkabel-PE auf X1.5, von dort zu G1, T1 (falls Schutzklasse I), X0 und zur Pumpe (X2.3). Verteiler aus Kunststoff.",
    "A4  Querschnitte offen: Erdkabel nach Länge und Absicherung im Haus; 230 V im Verteiler z. B. 1,5 mm² mit Aderendhülsen.",
    "A5  Trafo-Leistung und Primärsicherung laut Trafo-Datenblatt offen. Kontakt K1 für den Einschaltstrom (Ringkern) bemessen.",
    "A6  0 V des Netzteils und die 24-V-AC-Seite sind nicht mit PE verbunden (SELV).",
    "A7  Beide 1-Wire-Kabel parallel auf X4.1–3 (Klemmen mit 2 Klemmstellen außen), A1 J8 Pin 4 frei. Lage von X0 in Reihe 1 angenommen.",
    "A8  Relais 1 bleibt frei: Der KNX-Aktor schaltet die Pumpe, sie hat einen eigenen Trockenlaufschutz.",
    "A9  J10 von A2 (24-V-DC-Ausgang 2, mit J9 zusammen höchstens 2 A) und Relais 1, 3 an J8 bleiben frei;",
    "      +24 V für weitere Koppelrelais an J8 Pin 1. Kugelhahn nicht an J9/J10 und nicht an J4/J5 von A1.",
    "A10 Q1 trennt nur L2 (einpolig). Zum Arbeiten im Verteiler L1–L3 im Haus abschalten; nur durch eine Elektrofachkraft.",
    "A11 Ventilkabel und Lage der Ventile offen. Die Platine führt je Ventil einen eigenen Rückleiter.",
    "A12 Kabelschirm des 4–20-mA-Sensors (falls vorhanden): Anschluss offen, z. B. einseitig im Verteiler.",
    "A13 J1 der Hauptplatine A1 weglassen: Ein 24-V-Kabel von G1 würde dort über J9 Pin 6 die 5-V-Seite beider",
    "      Platinen zerstören. Trafo-Leistung (A5) für alle gleichzeitig offenen Ventile bemessen.",
    "A14 Kugelhahn so montieren, dass er ohne Steuersignal geschlossen ist. Fallen die 24 V aus, bleibt er stehen.",
    "      Strom des Steuereingangs nicht im Datenblatt, angenommen höchstens 0,1 A.",
    "A15 Kabel und Lage des Kugelhahns offen. Antrieb IP44: vor Strahlwasser und Überflutung schützen.",
    "A16 J6 von A2 schleift I²C, Takt und +5 V (aus A1) für eine weitere Platine durch (Kabel 2×3 1:1 an deren J1).",
    "      Dort die Adresse mit JP1/JP2 umstellen. Alle zusammen höchstens 200 mA aus J9 Pin 1 von A1.",
    "A17 Entwässerungsventil FSA M-1_2-24-C: 24 V DC, 20 W (0,83 A), stromlos zu, Polung egal. Stecker Typ A: Pin 1 = −, 2 = +,",
    "      Mitte (Masse) frei lassen, 24 V ist nicht geerdet (A6). Dichtet nur in Pfeilrichtung; Magnetkopf bis ca. 80 °C.",
]
lines(NX, NY + 5, notes, 1.95, dy=3.1)

# Schriftfeld
rect(476, 382, 106, 26, fill="white", sw=0.3, rx=0)
text(479, 388, "Gartenbewässerung – Anschlussplan", 2.6, weight="bold")
text(479, 392.5, "Repo: projects/gartenbewaesserung/docs/anschlussplan.svg", 1.8)
text(479, 396, "erzeugt mit tools/make_anschlussplan.py", 1.8)
text(479, 399.5, "Platinen: projects/wetterstation (wetterstation, ventilerweiterung)", 1.8)
text(479, 403, "Blatt A2 quer (auf A3: 71 %), nicht maßstäblich", 1.8)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">\n'
       "<title>Gartenbewässerung – Anschlussplan Verteilergehäuse</title>\n"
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
