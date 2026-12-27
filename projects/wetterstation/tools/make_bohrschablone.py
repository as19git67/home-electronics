"""
Erzeugt docs/bohrschablone-leds.svg (Maßstab 1:1) aus den LED-Positionen in
tools/make_erweiterung.py (AC_X0, PITCH, LED_Y, BOARD_W, BOARD_H).
    python3 tools/make_bohrschablone.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "tools" / "make_erweiterung.py").read_text()
x0, pitch = map(float, re.search(r"AC_X0, PITCH = ([-\d.]+), ([-\d.]+)", src).groups())
y = float(re.search(r"R_Y, LED_Y = .*?([-\d.]+)$", src, re.M).group(1))
W, H = map(float, re.search(r"BOARD_W, BOARD_H, CORNER_R = ([\d.]+), ([\d.]+)", src).groups())
NAMES = [*(f"AC{i}" for i in range(1, 9)), "Trafo", "DC1", "DC2", "Zu", "Auf"]
F = 'font-family="sans-serif"'

o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 20:g}mm" height="{H + 30:g}mm" '
     f'viewBox="-10 -20 {W + 20:g} {H + 30:g}">',
     "<title>Bohrschablone Zustands-LEDs, Maßstab 1:1 (Draufsicht, Bestückungsseite)</title>",
     f'<text x="0" y="-12" font-size="3.5" {F}>Bohrschablone Zustands-LEDs (Bewässerung) – 1:1 drucken, '
     "Lichtleiter 3 mm</text>",
     f'<text x="0" y="-7" font-size="2.5" {F}>Rahmen = Platinenkontur {W:g} × {H:g} mm, Strichpunkt = '
     "Gehäusemitte (CNMB/6), gestrichelt = Deckelbereich 45 mm. Oben = Ventilstecker. "
     "Prüfmaß: Balken unten = 50 mm.</text>",
     f'<rect x="0" y="0" width="{W:g}" height="{H:g}" rx="2" fill="none" stroke="black" stroke-width="0.2"/>',
     f'<path d="M{W / 2:g} -3V{H + 3:g}M-3 {H / 2:g}H{W + 3:g}" stroke="gray" stroke-width="0.15" '
     'stroke-dasharray="4 1 1 1"/>',
     f'<path d="M0 {H / 2 - 22.5:g}H{W:g}M0 {H / 2 + 22.5:g}H{W:g}" stroke="gray" stroke-width="0.1" '
     'stroke-dasharray="1 1"/>']
cy = y + H / 2
for i, name in enumerate(NAMES):
    cx = x0 + pitch * i + W / 2
    o.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="1.5" fill="none" stroke="black" stroke-width="0.15"/>')
    o.append(f'<path d="M{cx - 2.5:g} {cy:g}H{cx + 2.5:g}M{cx:g} {cy - 2.5:g}V{cy + 2.5:g}" '
             'stroke="black" stroke-width="0.1"/>')
    o.append(f'<text x="{cx:g}" y="{cy + 5:g}" font-size="2" text-anchor="middle" {F}>{name}</text>')
    o.append(f'<text x="{cx:g}" y="{cy + 7.5:g}" font-size="1.6" text-anchor="middle" {F}>{cx:.1f}</text>')
o.append(f'<text x="2" y="{cy - 4:g}" font-size="2" {F}>Mitten {cy:.1f} mm von oben '
         f'({H / 2 - cy:.1f} mm über der Gehäusemitte), Abstand {pitch:g} mm (Zahlen: mm von links)</text>')
o.append(f'<path d="M0 {H + 5:g}h50" stroke="black" stroke-width="0.4"/>'
         f'<text x="52" y="{H + 6:g}" font-size="2.5" {F}>50 mm</text>')
o.append("</svg>")
(ROOT / "docs" / "bohrschablone-leds.svg").write_text("\n".join(o) + "\n")
print("docs/bohrschablone-leds.svg geschrieben")
