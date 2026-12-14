# Bohrschablone Zustands-LEDs (Variante Bewässerung)

Sechs grüne LEDs (0805) zeigen den Soll-Zustand der Ausgänge, direkt am
jeweiligen Steuer-GPIO (680 Ω nach GND). Sie sitzen in einer Reihe, damit
Lichtleiter mit 3 mm Durchmesser durch Bohrungen im Gehäusedeckel auf die LEDs
zeigen. Die Länge der Lichtleiter hängt vom Abstand Platine–Deckel ab und wird
beim Einbau gekürzt (Ende 0,5–1 mm über der LED).

| LED | Bauteil | Signal | Abstand von links | Abstand von oben |
|---|---|---|---|---|
| DC-Ventil (J11) | zled1 | GPIO25 | 19,5 mm | 25,0 mm |
| AC-Ventil 1 | zled2 | GPIO2 | 24,0 mm | 25,0 mm |
| AC-Ventil 2 | zled3 | GPIO12 | 28,5 mm | 25,0 mm |
| AC-Ventil 3 | zled4 | GPIO32 | 33,0 mm | 25,0 mm |
| AC-Ventil 4 | zled5 | GPIO33 | 37,5 mm | 25,0 mm |
| Trafo (Relais 2, J10) | zled6 | GPIO18 | 42,0 mm | 25,0 mm |

Maße zur LED-Mitte, bezogen auf die Platinenkontur (98 × 81 mm) in der
Draufsicht auf die Bestückungsseite: „oben“ ist die Kante mit den
Sensor-Steckern, „links“ die Seite mit J1. Raster 4,5 mm. Zur Innenwand des
Gehäuses (99 × 82 mm) kommen je 0,5 mm dazu.

Schablone zum Ausdrucken im Maßstab 1:1: [bohrschablone-leds.svg](bohrschablone-leds.svg),
erzeugt mit `python3 tools/make_bohrschablone.py` aus den Positionen in `tools/make_board.py`
(beim Drucken „Tatsächliche Größe“ wählen, den 50-mm-Balken nachmessen).
Die Bohrungen erst mit 2 mm vorbohren und die Lage an der bestückten Platine
prüfen, dann auf den Durchmesser der Lichtleiter aufbohren.
