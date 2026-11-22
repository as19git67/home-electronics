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

# Molex Mini-Fit Jr. auf der Rückseite: (x, y, Reihen, Bezeichnung)
# y aus Messung (11 mm vom Rand), x aus dem Scan (±1 mm)
CONNECTORS = [
    (W - 18.4, 11.0, 4, "Rad"),
    (W - 43.4, 11.0, 2, "Akku"),
    (W - 18.4, H - 11.0, 4, "Rad"),
    (W - 49.6, H - 11.0, 5, "Mähmotor"),
]

STOP_SENSOR = (W - 87.5, H - 3.5)   # 6-poliger Hall-Sensor der Stopptaste
MINIFIT_PITCH = 4.2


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
        for x, y, rows, label in CONNECTORS:
            ln, b = rows * MINIFIT_PITCH + 1.4, 2 * MINIFIT_PITCH + 1.4
            cx, cy = P(X(x), y)
            c.rect(cx - ln / 2 * mm, cy - b / 2 * mm, ln * mm, b * mm)
            for i in range(rows):
                for j in (-1, 1):
                    px = X(x) - (rows - 1) * MINIFIT_PITCH / 2 + i * MINIFIT_PITCH
                    c.circle(*P(px, y + j * MINIFIT_PITCH / 2), 0.7 * mm)
            ty = cy + (b / 2 + 1.5) * mm if y < H / 2 else cy - (b / 2 + 4) * mm
            c.drawCentredString(cx, ty, label)
        sx, sy = P(X(STOP_SENSOR[0]), STOP_SENSOR[1])
        c.rect(sx - 1.5 * mm, sy - 1.5 * mm, 3 * mm, 3 * mm)
        c.drawString(sx + 3 * mm, sy - 5 * mm, "Stopp-Sensor")
        c.setStrokeGray(0)
        c.setFillGray(0)
        c.showPage()

    page(mirror=False)
    page(mirror=True)
    c.save()


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "docs" / "kontur_1zu1.pdf"
    pdf(out)
    print(out)
