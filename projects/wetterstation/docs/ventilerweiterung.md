# Ventilerweiterung (Gartenbewässerung, Ventil AC 5–8)

Vier weitere Ventile 24 V AC auf einer eigenen Platine im Hutschienengehäuse
**Camdenboss CNMB/2** (2 TE) neben der Hauptplatine. Die Hauptplatine bleibt
bei ihren vier AC-Kanälen (J14 unverändert); in der Variante „Bewaesserung“
ist nur J9 jetzt bestückt und dient als Erweiterungsanschluss.

Dateien: Schaltung `build_ventilerweiterung()` in [`../wetterstation.py`](../wetterstation.py),
Schaltplan/Platine `kicad/ventilerweiterung.*`, Layout
[`../tools/make_erweiterung.py`](../tools/make_erweiterung.py), Routing
[`../tools/route_erweiterung.sh`](../tools/route_erweiterung.sh), ESPHome-Paket
[`../../gartenbewaesserung/erweiterung.yaml`](../../gartenbewaesserung/erweiterung.yaml).

## Verbindung zur Hauptplatine

Kabel Micro-Fit 2×3 1:1 (Gehäuse 43025-0600, Kontakte 43030), so kurz wie
möglich (die beiden Gehäuse sitzen nebeneinander auf der Schiene).

| J9 Hauptplatine / J1 Erweiterung | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 |
|---|---|---|---|---|---|---|
| Signal | +5 V (PTC 200 mA auf der Hauptplatine) | SDA (GPIO17) | frei | GND | SCL (GPIO16) | frei |

- I²C auf einem eigenen Bus (ESPHome `bus_erw`, 100 kHz). Bei der
  Wetterstation führt J9 an denselben Pins die UART zur GNSS-Basis; die
  Bauteile dafür (J9, PTC F4, ESD D9, 10k R18) sind jetzt in beiden Varianten
  bestückt. Der 10k an GPIO16 wirkt als zusätzlicher Pull-up an SCL.
- **Verwechslung mit J10:** 2×3 gibt es bei der Bewässerung sonst nur an J10
  (Relais, Pin 1 und 4 +24 V). Steckt das Erweiterungskabel dort, liegen +5 V
  und GND der Erweiterung beide auf +24 V (keine Spannung dazwischen), SDA/SCL
  hängen an Relaisausgängen. Schaltet dann ein Relais, begrenzen die 1k in
  Reihe zu SDA/SCL (R1, R2 direkt an J1) den Strom durch die Schutzdioden auf
  gut 20 mA. Steckt umgekehrt das Relaiskabel in J9, bekommen die Relaisspulen
  5 V über den PTC, die GPIOs sehen über die Spulen höchstens 5 V (ESD-Diode
  auf 3,3 V). Beides sollte nichts zerstören; Kabel trotzdem beschriften.
  J9 sitzt oben (Sensorseite), J10 unten.

## Schaltung

- **3,3-V-Regler AP7361C** aus den 5 V von J9: J9 führt keine 3,3 V. Der
  Expander erkennt High erst ab 0,7 × VCC, an 5 V wären das 3,5 V, mehr als
  der ESP32 liefert. Ein Kurzschluss im Kabel trifft so auch nicht die
  3,3-V-Schiene des ESP32.
- **Portexpander TCA9554PWR** (TSSOP-16, I²C 0x20, A0–A2 an GND,
  registergleich mit PCA9554, ESPHome-Komponente `pca9554`). P0–P3 schalten
  Ventil 5–8, P4–P7 frei. Pull-ups 4,7k und ESD PRTR5V0U2X am Stecker.
- **Kanäle wie auf der Hauptplatine:** Photorelais CPC1019N, Sicherung 0,5 A
  flink je Ventil, TVS SMAJ40CA über dem Photorelais, gemeinsame Sicherung
  2 A träge am Trafo-Eingang.
- **Ansteuerung low-aktiv:** LED des Photorelais (330 Ω) und Zustands-LED
  (680 Ω) hängen an +3,3 V, der Expander schaltet nach GND (zusammen ca.
  7 mA je Pin, der TCA9554 senkt bis 25 mA). Nach dem Einschalten sind alle
  Pins Eingänge mit Pull-up: Ventile aus, auch ohne I²C oder ohne Kabel.
- **1k in Reihe zu SDA/SCL** direkt am Stecker (Schutz bei Verwechslung, s. o.).
  Bei 100 kHz und 4,7k Pull-up bleibt der Low-Pegel unter 0,6 V.

## Stecker

| Stecker | Leiste | Belegung |
|---|---|---|
| J1 Erweiterung (links) | 43045-0602 (2×3) | wie J9, siehe oben |
| J2 Trafo 24 V AC (rechts unten) | 43650-0302 (1×3) | 1 Phase, 2 frei, 3 Rückleiter (wie J15) |
| J3 Ventile (rechts oben) | 43045-0802 (2×4) | Pin 1–4 Ventil 5–8, Pin 5–8 Rückleiter (wie J14) |

Der Trafo wird parallel zu J15 der Hauptplatine angeschlossen (eigene
Sicherung auf jeder Platine). Den Trafo schaltet weiter Relais 2 der
Hauptplatine; ESPHome schaltet ihn auch für Ventil 5–8 ein.

**Trafo-Leistung:** Mehr Ventile gleichzeitig brauchen mehr VA (je Ventil
ca. 5–7 VA Halten, beim Einschalten mehr). Entweder gestaffelt schalten oder
den Trafo entsprechend größer wählen.

## Platine

- 86,5 × 33 mm, 2 Lagen, Platine A im CNMB/2 (wie die Nav-Platine des
  Mähroboters, Zeichnung [CNMB-2-2](https://www.farnell.com/cad/2341019.pdf)).
  Bohrungen Ø 3,7 mm bei (−25 / −10,5) und (+25 / +10,5) mm ab Mitte.
- Gleichspannung links, Wechselspannung rechts. Die Micro-Fit-Buchsen stehen
  wie auf der Hauptplatine 1,3 mm über die Schmalseiten (Steckseite in die
  Klemmenkammern), die Terminal Covers werden an den Steckerstellen ausgeklinkt.
- Zustands-LEDs AC5–AC8 (0805 grün) in einer Reihe im Raster 4,5 mm bei
  x = −13,5 / −9 / −4,5 / 0 mm, y = −13,5 mm ab Platinenmitte (Bestückungsseite
  von oben, J1 links), für 3-mm-Lichtleiter durch den Deckel.
- Vollautomatisch geroutet (Freerouting 1.9, Statistik aus, siehe
  `route_erweiterung.sh`), danach GND-Flächen auf beiden Lagen.

Neu erzeugen (KiCad 10 mit Python, Java, Freerouting 1.9):

    uv run wetterstation.py
    FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_erweiterung.sh

## Vor der Fertigung prüfen

1. Am echten CNMB/2: Fensterbreite an den Schmalseiten. Rechts liegen J3 (2×4)
   und J2 (1×3) nebeneinander, zusammen ca. 31 mm.
2. Innenwand der Klemmenkammer (Annahme wie CNMB/6: ±31 mm ab Mitte).
3. LCSC-Nummer für 43650-0302 (J2) fehlt noch (wie J15 der Hauptplatine).
4. Trafo-Leistung gegen die Zahl gleichzeitig offener Ventile.
