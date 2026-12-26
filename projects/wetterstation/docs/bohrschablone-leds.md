# Bohrschablone Zustands-LEDs (Bewässerungsplatine)

13 grüne LEDs (0805) sitzen in einer Reihe, damit Lichtleiter mit 3 mm
Durchmesser durch Bohrungen im Deckel des CNMB/6 auf die LEDs zeigen. Ventile,
Trafo und DC-Ausgänge zeigen den Soll-Zustand am Portexpander, „zu“ und „auf“
die echte Endlage des Kugelhahns. Die Länge der Lichtleiter wird beim Einbau
gekürzt (Ende 0,5–1 mm über der LED).

Alle LEDs liegen **8,4 mm über der Mitte** (34,6 mm von oben), Raster 5,2 mm:

| LED | Bauteil | Signal | ab Mitte | von links |
|---|---|---|---|---|
| Ventil AC 1 | D7 | P00 (low = an) | −35,9 mm | 13,1 mm |
| Ventil AC 2 | D9 | P01 (low = an) | −30,7 mm | 18,3 mm |
| Ventil AC 3 | D11 | P02 (low = an) | −25,5 mm | 23,5 mm |
| Ventil AC 4 | D13 | P03 (low = an) | −20,3 mm | 28,7 mm |
| Ventil AC 5 | D15 | P04 (low = an) | −15,1 mm | 33,9 mm |
| Ventil AC 6 | D17 | P05 (low = an) | −9,9 mm | 39,1 mm |
| Ventil AC 7 | D19 | P06 (low = an) | −4,7 mm | 44,3 mm |
| Ventil AC 8 | D21 | P07 (low = an) | 0,5 mm | 49,5 mm |
| Trafo (Relais 2) | D29 | P14 | 5,7 mm | 54,7 mm |
| Ausgang DC 1 (J9) | D30 | P16 | 10,9 mm | 59,9 mm |
| Ausgang DC 2 (J10) | D31 | P17 | 16,1 mm | 65,1 mm |
| Kugelhahn zu | D24 | Endlage, 24 V | 21,3 mm | 70,3 mm |
| Kugelhahn auf | D26 | Endlage, 24 V | 26,5 mm | 75,5 mm |

Maße zur LED-Mitte in der Draufsicht auf die Bestückungsseite: „oben“ ist die
Kante mit den Ventilsteckern J2 und J7. Für den Deckel zählen die Maße ab der
Gehäusemitte (Platine und Gehäuse sind über die Dome zentriert, siehe
[gehaeuse-cnmb.md](gehaeuse-cnmb.md)), „von links“ und „von oben“ beziehen sich
auf die Platinenkontur 98 × 86 mm.

Schablone zum Ausdrucken im Maßstab 1:1: [bohrschablone-leds.svg](bohrschablone-leds.svg),
erzeugt mit `python3 tools/make_bohrschablone.py` aus `tools/make_erweiterung.py`
(beim Drucken „Tatsächliche Größe“ wählen, den 50-mm-Balken nachmessen).
Die Bohrungen erst mit 2 mm vorbohren und die Lage an der bestückten Platine
prüfen, dann auf den Durchmesser der Lichtleiter aufbohren.
