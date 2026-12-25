# Bohrschablone Zustands-LEDs (Variante Bewässerung)

Sieben grüne LEDs (0805) zeigen den Soll-Zustand der Ausgänge, direkt am
jeweiligen Steuer-GPIO (680 Ω nach GND). Sie sitzen in einer Reihe, damit
Lichtleiter mit 3 mm Durchmesser durch Bohrungen im Gehäusedeckel auf die LEDs
zeigen. Die Länge der Lichtleiter hängt vom Abstand Platine–Deckel ab und wird
beim Einbau gekürzt (Ende 0,5–1 mm über der LED).

| LED | Bauteil | Signal | links der Mitte | über der Mitte | von links | von oben |
|---|---|---|---|---|---|---|
| DC-Ventil 1 (J11) | zled1 | GPIO25 | 29,5 mm | 15,5 mm | 19,5 mm | 27,5 mm |
| AC-Ventil 1 | zled2 | GPIO2 | 25,0 mm | 15,5 mm | 24,0 mm | 27,5 mm |
| AC-Ventil 2 | zled3 | GPIO12 | 20,5 mm | 15,5 mm | 28,5 mm | 27,5 mm |
| AC-Ventil 3 | zled4 | GPIO32 | 16,0 mm | 15,5 mm | 33,0 mm | 27,5 mm |
| AC-Ventil 4 | zled5 | GPIO33 | 11,5 mm | 15,5 mm | 37,5 mm | 27,5 mm |
| Trafo (Relais 2, J10) | zled6 | GPIO18 | 7,0 mm | 15,5 mm | 42,0 mm | 27,5 mm |
| DC-Ventil 2 (J16) | zled7 | GPIO26 | 2,5 mm | 15,5 mm | 46,5 mm | 27,5 mm |

Maße zur LED-Mitte in der Draufsicht auf die Bestückungsseite: „oben“ ist die
Kante mit den Sensor-Steckern, „links“ die Seite mit J1. Raster 4,5 mm.
Für den Deckel des CNMB/6 zählen die Maße ab der Gehäusemitte (Platine und
Gehäuse sind über die Dome zentriert, siehe [gehaeuse-cnmb6.md](gehaeuse-cnmb6.md)):
Die Reihe liegt 15,5 mm neben der Mittellinie und damit im 45 mm breiten
Deckelbereich. „von links“/„von oben“ beziehen sich auf die Platinenkontur
98 × 86 mm.

Schablone zum Ausdrucken im Maßstab 1:1: [bohrschablone-leds.svg](bohrschablone-leds.svg),
erzeugt mit `python3 tools/make_bohrschablone.py` aus den Positionen in `tools/make_board.py`
(beim Drucken „Tatsächliche Größe“ wählen, den 50-mm-Balken nachmessen).
Die Bohrungen erst mit 2 mm vorbohren und die Lage an der bestückten Platine
prüfen, dann auf den Durchmesser der Lichtleiter aufbohren.
