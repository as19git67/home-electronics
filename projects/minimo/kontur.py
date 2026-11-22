"""
Kontur der Hauptplatine (Maße der Gardena-Originalplatine) – eine Quelle
für die Vergleichs-PDF und später für Edge.Cuts und Bohrungen in KiCad.

Koordinaten in mm. Blick auf die Bauteilseite, Lasche links,
Ursprung unten links, x nach rechts, y nach oben.

    python3 kontur.py      -> docs/kontur_1zu1.pdf (Maßstab 1:1 zum Ausdrucken)

Benötigt reportlab (pip install reportlab); nicht Teil der uv-Umgebung,
weil nur für diese PDF gebraucht.
"""

from pathlib import Path

W, H = 199.0, 102.2               # Gesamtlänge mit Lasche, Breite
TAB_LEN, TAB_W = 34.0, 52.0        # Lasche vorne (Ladekontakte)
TAB_Y0 = (H - TAB_W) / 2           # mittig angenommen (gemessen 25,3 + 52 + 25,3)

OUTLINE = [
    (0, TAB_Y0), (TAB_LEN, TAB_Y0), (TAB_LEN, 0), (W, 0),
    (W, H), (TAB_LEN, H), (TAB_LEN, TAB_Y0 + TAB_W), (0, TAB_Y0 + TAB_W),
]

# (x, y, Durchmesser, Bezeichnung)
HOLES = [
    (7.0, 39.0, 5.8, "Säule Schale"),
    (37.0, 63.0, 5.8, "Säule Schale"),
    (48.0, 51.0, 14.0, ""),
    (W - 3.95, 4.15, 2.9, ""),
    (W - 86.95, 4.15, 2.9, ""),
    (W - 111.65, H - 4.85, 2.9, ""),
]

# Langlöcher für die Ladekontakt-Laschen: (x, y, Länge in x, Breite in y)
# Mittenabstand 38,5 mm angenommen (Messung: Rand 21,5 mm vom Laschenende)
SLOTS = [(23.5, H / 2 - 19.25, 4.0, 1.4), (23.5, H / 2 + 19.25, 4.0, 1.4)]

# Molex Mini-Fit Jr. (KiCad-Footprint 5566-xxA, senkrecht) auf der Rückseite.
# (x, y, Spalten, Bezeichnung, Belegung Pin -> (Farbe, Signal))
# y aus Messung (11 mm vom Rand), x aus dem Scan (±1 mm).
# Footprint: Reihe 1 = Pins 1..n, Reihe 2 = Pins n+1..2n, Rastnase an Reihe 2.
# Rastnase zeigt zum Platinenrand. Belegung aus der Kabelansicht (Rastnase oben)
# umgerechnet: obere Reihe links->rechts = Pins 2n..n+1, untere = n..1.
WHEEL = {1: ("grau", "Hall H1"), 2: ("lila", "Hall H3"), 3: ("grün", "Hall H2"),
         4: ("rot", "+5 V Hall"), 5: ("gelb", "Phase U"), 6: ("weiß", "Phase V"),
         7: ("blau", "Phase W"), 8: ("schwarz", "GND Hall")}
MOWER = {1: ("schwarz", "GND Hall"), 2: ("blau", "Phase W"), 3: ("weiß", "Phase V"),
         4: ("gelb", "Phase U"), 5: ("rot", "+5 V Hall"), 6: ("lila", "Hall H3"),
         7: ("grün", "Hall H2"), 8: ("grau", "Hall H1"), 9: ("leer", ""), 10: ("leer", "")}
BATTERY = {1: ("gelb", "Kennung 3,9k"), 2: ("rot", "Plus"), 3: ("gelb", "NTC 10k"), 4: ("schwarz", "Minus")}
CONNECTORS = [
    (W - 18.4, 11.0, 4, "Rad", WHEEL),
    (W - 43.4, 11.0, 2, "Akku", BATTERY),
    (W - 18.4, H - 11.0, 4, "Rad", WHEEL),
    (W - 49.6, H - 11.0, 5, "Mähmotor", MOWER),
]
SHORT = {"grau": "gr", "lila": "li", "grün": "gn", "rot": "rt", "gelb": "ge",
         "weiß": "ws", "blau": "bl", "schwarz": "sw", "leer": "–", "?": "?"}

STOP_SENSOR = (W - 87.5, H - 3.5)   # 6-poliger Hall-Sensor der Stopptaste
# Vorschlag Raspberry Pi 3/4 (85 x 56 mm), kopfüber auf einem 2x20-Pfostenstecker,
# zwischen den Molex-Buchsen am hinteren Ende. (x0, y0) = linke untere Ecke
# auf der Bauteilseite; Pi-Bohrungen 58 x 49 mm, 3,5 mm vom Rand; 40-polige
# Leiste mittig über den Bohrungen an der Längskante (hier oben, kopfüber
# gespiegelt). USB-/Ethernet-Buchsen an der Schmalseite x0 + 85 (Heckkante).
PI = (112.0, H / 2 - 28.0, 85.0, 56.0)
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
PI_HEADER = (32.5, 52.5, 50.8, 5.1)    # Mitte x, Mitte y, Länge, Breite (Pi-Koordinaten)

MINIFIT_PITCH = 4.2
MINIFIT_ROW = 5.5    # Reihenabstand laut Footprint



def pin_positions(x, y, cols, mirror):
    """Pin-Mitten in Seitenkoordinaten. Rastnase (Reihe 2) zum nächsten Rand.
    Blick von der Steckerseite (mirror=True) bzw. durch die Platine (False)."""
    at_bottom = y < H / 2
    out = []
    for r in (1, 2):
        for i in range(cols):
            num = (r - 1) * cols + i + 1
            # Footprint (Draufsicht, Rastnase unten): Spalte i von links, Reihe 2 unten
            fx = -(cols - 1) * MINIFIT_PITCH / 2 + i * MINIFIT_PITCH
            fy = MINIFIT_ROW / 2 if r == 1 else -MINIFIT_ROW / 2
            if not at_bottom:          # Rastnase oben: 180° gedreht
                fx, fy = -fx, -fy
            if not mirror:             # Blick von der anderen Seite: gespiegelt
                fx = -fx
            out.append(((x + fx, y + fy), num))
    return out


def pdf(path):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    pw, ph = landscape(A4)
    ox, oy = (pw / mm - W) / 2, (ph / mm - H) / 2 + 8   # Platine mittig
    c = canvas.Canvas(str(path), pagesize=(pw, ph))
    P = lambda x, y: ((ox + x) * mm, (oy + y) * mm)  # noqa: E731

    def page(mirror):
        X = (lambda x: W - x) if mirror else (lambda x: x)
        c.setFont("Helvetica-Bold", 11)
        title = ("Rückseite (Steckerseite) – Lasche rechts" if mirror
                 else "Bauteilseite – Lasche links")
        c.drawString(15 * mm, ph - 15 * mm, f"minimo Hauptplatine, Kontur 1:1 – {title}")
        c.setFont("Helvetica", 8)
        c.drawString(15 * mm, ph - 20 * mm,
                     "Ohne Skalierung drucken (100 %, \"Tatsächliche Größe\"). Prüfmaß unten: 100 mm. "
                     "Grau = aus Scan/Annahme, bitte prüfen. Molex-Buchsen sitzen auf der Rückseite.")
        # Prüfmaß
        c.setLineWidth(0.6)
        c.line(15 * mm, 12 * mm, 115 * mm, 12 * mm)
        for t in range(0, 101, 10):
            c.line((15 + t) * mm, 12 * mm, (15 + t) * mm, (13.5 if t % 50 else 15) * mm)
        c.drawString(15 * mm, 7 * mm, "0")
        c.drawString(111 * mm, 7 * mm, "100 mm")
        # Kontur
        c.setLineWidth(0.3)
        pts = [P(X(x), y) for x, y in OUTLINE]
        path_ = c.beginPath()
        path_.moveTo(*pts[0])
        for p in pts[1:]:
            path_.lineTo(*p)
        path_.close()
        c.drawPath(path_, stroke=1, fill=0)
        # Löcher mit Fadenkreuz
        for x, y, d, label in HOLES:
            cx, cy = P(X(x), y)
            c.circle(cx, cy, d / 2 * mm)
            c.line(cx - 1 * mm, cy, cx + 1 * mm, cy)
            c.line(cx, cy - 1 * mm, cx, cy + 1 * mm)
            c.drawString(cx + (d / 2 + 1) * mm, cy - 1 * mm, f"Ø{d:g}".replace(".", ",") + (f" {label}" if label else ""))
        c.setStrokeGray(0.45)
        c.setFillGray(0.45)
        for x, y, ln, b in SLOTS:
            cx, cy = P(X(x), y)
            c.roundRect(cx - ln / 2 * mm, cy - b / 2 * mm, ln * mm, b * mm, b / 2 * mm)
        cx, cy = P(X(SLOTS[0][0]), SLOTS[0][1])
        c.drawString(cx + 3 * mm, cy - 4 * mm, "Langlöcher Ladekontakte")
        for x, y, cols, label, pins in CONNECTORS:
            ln, b = (cols - 1) * MINIFIT_PITCH + 5.6, MINIFIT_ROW + 4.6
            cx, cy = P(X(x), y)
            c.rect(cx - ln / 2 * mm, cy - b / 2 * mm, ln * mm, b * mm)
            for (px, py), num in pin_positions(X(x), y, cols, mirror):
                c.circle(*P(px, py), 0.7 * mm)
                if mirror:   # Steckerseite: Nummer und Farbe dazuschreiben
                    c.setFont("Helvetica", 4.5)
                    c.drawCentredString(*P(px, py + 1.1), str(num))
                    c.drawCentredString(*P(px, py - 2.2), SHORT[pins[num][0]])
                    c.setFont("Helvetica", 8)
            # Rastnase zum Rand
            ny = y - b / 2 - 0.8 if y < H / 2 else y + b / 2 + 0.8
            c.rect(*P(X(x) - 1.5, ny - 0.4), 3 * mm, 0.8 * mm)
            ty = cy + (b / 2 + 1.5) * mm if y < H / 2 else cy - (b / 2 + 4) * mm
            c.drawCentredString(cx, ty, label)
        # Raspberry Pi (Vorschlag), gestrichelt
        px0, py0, pw_, ph_ = PI
        c.setDash(2, 1.5)
        x_l = X(px0 + pw_) if mirror else X(px0)
        c.rect(*P(x_l, py0), pw_ * mm, ph_ * mm)
        hx, hy, hl, hb = PI_HEADER
        c.rect(*P(X(px0 + hx) - hl / 2, py0 + hy - hb / 2), hl * mm, hb * mm)
        c.setDash()
        for hx_, hy_ in PI_HOLES:
            c.circle(*P(X(px0 + hx_), py0 + hy_), 1.35 * mm)
        c.drawCentredString(*P(X(px0 + pw_ / 2), py0 + ph_ / 2 + 2),
                            "Raspberry Pi 85 × 56 (Vorschlag, kopfüber)")
        c.drawCentredString(*P(X(px0 + pw_ / 2), py0 + ph_ / 2 - 3),
                            "40-pol. Leiste oben, USB/Ethernet zur Heckkante")
        sx, sy = P(X(STOP_SENSOR[0]), STOP_SENSOR[1])
        c.rect(sx - 1.5 * mm, sy - 1.5 * mm, 3 * mm, 3 * mm)
        c.drawString(sx + 3 * mm, sy - 5 * mm, "Stopp-Sensor")
        c.setStrokeGray(0)
        c.setFillGray(0)
        c.showPage()

    page(mirror=False)
    page(mirror=True)
    # Seite 3: Belegung als Tabelle
    c.setFont("Helvetica-Bold", 11)
    c.drawString(15 * mm, ph - 15 * mm, "Belegung der Molex-Buchsen (Pin-Nummern wie KiCad-Footprint 5566-xxA)")
    c.setFont("Helvetica", 8)
    c.drawString(15 * mm, ph - 20 * mm, "Abgeleitet aus der Farbfolge in der Kabelansicht (Rastnase oben). "
                 "Bitte auf Seite 2 mit dem Original vergleichen.")
    tx = 15
    for title, pins in (("Radmotor (beide)", WHEEL), ("Mähmotor", MOWER), ("Akku", BATTERY)):
        ty = ph / mm - 32
        c.setFont("Helvetica-Bold", 9)
        c.drawString(tx * mm, ty * mm, title)
        c.setFont("Helvetica", 8)
        for num in sorted(pins):
            ty -= 5
            col, sig = pins[num]
            c.drawString(tx * mm, ty * mm, f"Pin {num:>2}:  {col:<8} {sig}")
        tx += 80
    c.showPage()
    c.save()


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "docs" / "kontur_1zu1.pdf"
    pdf(out)
    print(out)
