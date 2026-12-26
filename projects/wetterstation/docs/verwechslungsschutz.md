# Verwechslungsschutz der Micro-Fit-Buchsen

Die Micro-Fit-3.0-Buchsen sind nur gegen Verdrehen kodiert. Gleiche
Bauformen (gleiche Reihen- und Polzahl) lassen sich untereinander
vertauschen. Die Tabelle nennt je Bauform alle Buchsen und was passiert, wenn
ein Kabel in der falschen steckt.

## Stand seit der Aufteilung (26.12.2026)

Hauptplatine = H, Bewässerungsplatine = B (steht nur bei der Bewässerung daneben).

| Bauform | Buchsen | vertauscht |
|---|---|---|
| 1×2 | H J1 (5 V), B J5 (24 V) | **gefährlich**, siehe unten |
| 1×3 | B J3 (Trafo 24 V AC) | einzige |
| 1×4 | H J7 (SMT50), B J8 (Relais) | harmlos: SMT50 verträgt 24 V an Pin 1; Relaisspulen an J7 bekommen 5 V über den PTC |
| 2×1 | H J4, J5 (Reed), B J9, J10 (24 V DC), B J11 (4–20 mA) | Ventil oder 4–20-mA-Sensor an J4/J5: harmlos. Reed an J9/J10: bei eingeschaltetem Ausgang Kurzschluss, F1 löst aus. Reed an J11: PTC begrenzt |
| 2×2 | H J6 (Sensorkopf), J8 (Windkopf bzw. 1-Wire) | harmlos, alle 3,3 V mit gleicher Lage von Versorgung und GND |
| 2×3 | H J9, B J1, J6 (Bus), B J4 (Kugelhahn) | harmlos, siehe [`ventilerweiterung.md`](ventilerweiterung.md) |
| 2×4 | B J2, J7 (Ventile) | nur falsche Ventilnummern |

**1×2, 24 V an J1 der Hauptplatine:** Bei der Wetterstation begrenzen F1 (1 A)
und die TVS den Schaden, dort gibt es aber keine 24 V. Bei der Bewässerung liegt
J1 über J9 Pin 6 an der 5-V-Schiene der Bewässerungsplatine, 24 V zerstören dort
Portexpander, ADC und Regler. Deshalb **J1 der Hauptplatine bei der Bewässerung
nicht bestücken**; die Buchse wird ohnehin von Hand gelötet.

Die folgenden Abschnitte halten fest, wie es zu den Bauformen kam. Die
Bezeichnungen J10 bis J16 meinen die frühere gemeinsame Platine.

## Ergebnis vor der Änderung (18.12.2026)

| Kabel | falsche Buchse | Folge |
|---|---|---|
| Trafo 24 V AC (J15, 2×1) | J5 Regen | 34 V Spitze ohne Vorwiderstand an PRTR5V0U2X und Reed-Eingang, Sicherung F7 umgangen: Schutzdiode und 3,3-V-Zweig gefährdet |
| Trafo 24 V AC (J15, 2×1) | J11 Ausgang | Freilaufdiode B360 schließt den Trafo jede Halbwelle kurz: B360/MOSFET gefährdet |
| Trafo 24 V AC (J15, 2×1) | J12 4–20 mA | PTC löst aus, vorher Stromstoß durch H5VHD3BC |
| Windkopf (VEML7700, 2×2) | J7 SMT50, J9 GNSS (5 V) | VEML7700 max. 4 V laut Datenblatt: zerstört |
| Sensorkopf (SHT45, 2×2) | J7 SMT50, J9 GNSS (5 V) | SHT45 nur bis 3,6 V spezifiziert: wahrscheinlich beschädigt |
| alle übrigen | – | harmlos: Pin 1 ist bei allen 2×2 Versorgung, Pin 3 GND, Signale hochohmig bzw. über PTC begrenzt; schlimmstenfalls hängt ein I²C-Bus |

Nebenbefund: Auch ein normaler Kurzschluss im 4–20-mA-Kabel trieb bis zum
Auslösen des PTC (Kaltwiderstand ca. 3,6 Ω) mehrere Ampere durch die
H5VHD3BC direkt an der Schleife (Abschätzung, nicht gemessen).

## Änderungen

| Buchse | vorher | jetzt | Grund |
|---|---|---|---|
| J7 SMT50 (5 V) | 2×2 43045-0402 | 1×4 einreihig 43650-0402, Belegung 1 +5 V, 2 Feuchte, 3 GND, 4 Temperatur | kein 2×2-Kabel eines 3,3-V-Sensors passt |
| J9 GNSS (5 V, nur Wetterstation) | 2×2 43045-0402 | 2×3 43045-0602, Pin 1 +5 V, 2 TX, 4 GND, 5 RX, 3/6 frei | wie J7; J10 (2×3) ist nur bei der Bewässerung bestückt |
| J15 Trafo 24 V AC (nur Bewässerung) | 2×1 43045-0202 | 1×3 einreihig 43650-0302, Pin 1 Phase, 2 frei, 3 Rückleiter | einzige Bauform mit Wechselspannung; ein 1×2-Stecker (J1) erreicht nie beide Kontakte |
| 4–20-mA-Eingang | H5VHD3BC an der Schleife, 1k zum ADC | H5VHD3BC am ADC-Eingang hinter 4,7k | Kurzschluss/Fehlstecken belastet nur noch Shunt und PTC; Strom in den ADS1115 < 5 mA |

Das Kabel zur Nav-Platine geht 1:1 von J9 zu J1, seit die Nav-Platine
(21.12.2026) ebenfalls 2×3 hat.

## Offen (am echten Teil prüfen)

Nicht geprüft ist, ob ein kleinerer Kabelstecker versetzt in eine größere
Buchse derselben Reihe geschoben werden kann (z. B. 2×2 in 2×3 oder 1×2 in
1×4), wie es bei Mini-Fit Jr. (ATX 20 in 24) möglich ist. Sobald die Teile da
sind, mit einem leeren Kabelgehäuse probieren. Geht es, die Kabel zusätzlich
farbig markieren.

Quellen: [VEML7700 Datenblatt](https://www.vishay.com/docs/84286/veml7700.pdf),
[SHT4x Datenblatt](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf).
