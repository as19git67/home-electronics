# Ventilerweiterung (Gartenbewässerung, Ventil AC 5–8 und Motorkugelhahn)

Vier weitere Ventile 24 V AC und ein Motorkugelhahn 24 V DC auf einer eigenen Platine im Hutschienengehäuse
**Camdenboss CNMB/2** (2 TE) neben der Hauptplatine. Die Hauptplatine bleibt
bei ihren vier AC-Kanälen (J14 unverändert); in der Variante „Bewaesserung“
ist nur J9 jetzt bestückt und dient als Erweiterungsanschluss.

Dateien: Schaltung `build_ventilerweiterung()` in [`../wetterstation.py`](../wetterstation.py),
Schaltplan/Platine `kicad/ventilerweiterung.*`, Layout
[`../tools/make_erweiterung.py`](../tools/make_erweiterung.py), Routing
[`../tools/route_erweiterung.sh`](../tools/route_erweiterung.sh), ESPHome-Paket
[`../../gartenbewaesserung/erweiterung.yaml`](../../gartenbewaesserung/erweiterung.yaml),
für den Kugelhahn [`../../gartenbewaesserung/kugelhahn.yaml`](../../gartenbewaesserung/kugelhahn.yaml).

## Verbindung zur Hauptplatine

Kabel Micro-Fit 2×3 (Gehäuse 43025-0600, Kontakte 43030), so kurz wie
möglich (die beiden Gehäuse sitzen nebeneinander auf der Schiene). Pin 1, 2, 4
und 5 gehen 1:1 an J9, Pin 3 und 6 an der Erweiterung direkt an das
24-V-Netzteil G1 (nur für den Kugelhahn, ohne ihn weglassen).

| J1 Erweiterung | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 |
|---|---|---|---|---|---|---|
| Signal | +5 V (PTC 200 mA auf der Hauptplatine) | SDA (GPIO17) | +24 V | GND | SCL (GPIO16) | GND |
| geht an | J9 Pin 1 | J9 Pin 2 | Netzteil + | J9 Pin 4 | J9 Pin 5 | Netzteil − |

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
  auf 3,3 V). **Mit angeschlossenen 24 V an J1 Pin 3/6** verbindet das
  Erweiterungskabel in J10 dagegen +24 V mit GND: Dann löst F1 (3 A) der
  Hauptplatine aus; ein Schaden am ULN2003A ist nicht ausgeschlossen. Kabel
  deshalb unbedingt beschriften.
  J9 sitzt oben (Sensorseite), J10 unten.

## Schaltung

- **3,3-V-Regler AP7361C** aus den 5 V von J9: J9 führt keine 3,3 V. Der
  Expander erkennt High erst ab 0,7 × VCC, an 5 V wären das 3,5 V, mehr als
  der ESP32 liefert. Ein Kurzschluss im Kabel trifft so auch nicht die
  3,3-V-Schiene des ESP32.
- **Portexpander TCA9554PWR** (TSSOP-16, I²C 0x20, A0–A2 an GND,
  registergleich mit PCA9554, ESPHome-Komponente `pca9554`). P0–P3 schalten
  Ventil 5–8, P4–P6 gehören zum Kugelhahn, P7 ist frei. Pull-ups 4,7k und ESD PRTR5V0U2X am Stecker.
- **Kanäle wie auf der Hauptplatine:** Photorelais CPC1019N, Sicherung 0,5 A
  flink je Ventil, TVS SMAJ40CA über dem Photorelais, gemeinsame Sicherung
  2 A träge am Trafo-Eingang.
- **Ansteuerung low-aktiv:** LED des Photorelais (330 Ω) und Zustands-LED
  (680 Ω) hängen an +3,3 V, der Expander schaltet nach GND (zusammen ca.
  7 mA je Pin, der TCA9554 senkt bis 25 mA). Nach dem Einschalten sind alle
  Pins Eingänge mit Pull-up: Ventile aus, auch ohne I²C oder ohne Kabel.
- **1k in Reihe zu SDA/SCL** direkt am Stecker (Schutz bei Verwechslung, s. o.).
  Bei 100 kHz und 4,7k Pull-up bleibt der Low-Pegel unter 0,6 V.

## Motorkugelhahn 24 V DC

Ausgelegt für den FSA **BM-1-24LM5FS-2W** (1", 2 W, 7 s, M12×1 5-polig
A-kodiert; Hersteller <https://www.fsa-valve.com>). Der Antrieb liegt dauernd
an +24 V und GND, dreht selbst in die Endlage und schaltet dort ab. Kein
externes Relais, keine Umpolung.

| J4 Pin | Signal | M12 Pin (Ader) |
|---|---|---|
| 1 | Rückmeldung zu (24 V in der Endlage) | 4 (schwarz) |
| 2 | Rückmeldung auf (24 V in der Endlage) | 5 (grau) |
| 3 | +24 V (über F6, D11) | 1 (braun) |
| 4 | GND | 3 (blau) |
| 5 | Steuersignal, +24 V = auf | 2 (weiß) |
| 6 | frei | – |

- **24 V** direkt vom Netzteil an J1 Pin 3/6: Sicherung F6 1 A flink, TVS
  SMBJ28CA, SS34 gegen Verpolung, 10 µF. Der Antrieb braucht laut Datenblatt
  2 W (ca. 0,1 A), das belastet F1 der Hauptplatine nicht.
- **Steuersignal:** Expander P4 (low-aktiv) schaltet +24 V über ein CPC1019N
  wie bei den AC-Ventilen, davor 0,5 A flink (F7), 10 kΩ nach GND. Der Pegel
  24 V ist bestätigt, der Strom des Eingangs steht nicht im Datenblatt;
  angenommen ist höchstens der Nennstrom des Antriebs (0,1 A).
- **Rückmeldungen:** Teiler 10 kΩ/1,8 kΩ (24 V → 3,7 V, 28,8 V → 4,4 V; der
  TCA9554 verträgt 5,5 V), 100 nF und H5VHD3BC. High ab etwa 15 V am Kabel.
  P5 = zu, P6 = auf; Kabel ab = beide low.
- **LEDs** „Auf“ (D16) und „Zu“ (D14) hängen direkt an den Rückmeldungen und
  zeigen die echte Endlage, auch ohne ESP.
- **Ruhestellung:** Den Antrieb so aufsetzen, dass der Hahn ohne Steuersignal
  **geschlossen** ist (Montageanleitung des Herstellers).
- **Ausfall:** Nach einem Neustart des ESP oder ohne 5 V von J9 ist das
  Steuersignal aus, der Hahn schließt. Reißt nur SDA/SCL ab, hält der Expander
  den letzten Zustand. Fallen die 24 V aus, bleibt der Hahn stehen, auch offen
  (dafür gäbe es Antriebe mit Fail-Safe).
- **J1 und J4 vertauscht** (beide 2×3, nebeneinander): Das Kabel von J1 legt in
  J4 5 V bzw. SDA auf die hochohmigen Meldeeingänge und 24 V auf die ohnehin
  mit 24 V versorgte Leitung. Der Antrieb an J1 bekommt keine 24 V, weil D11
  den Rückweg sperrt. Nichts geht kaputt, es funktioniert nur nicht.
- **Nicht** an J4/J5 der Hauptplatine anschließen: Das sind 3,3-V-Eingänge.
- ESPHome (`kugelhahn.yaml`): Entity „Kugelhahn“ (auf/zu nach Endlagen),
  „Kugelhahn Störung“, wenn die Endlage nach 15 s nicht stimmt, automatisch zu
  nach `valve_max_minutes`.

## Stecker

| Stecker | Leiste | Belegung |
|---|---|---|
| J1 Erweiterung (links unten) | 43045-0602 (2×3) | siehe oben |
| J4 Motorkugelhahn (links oben) | 43045-0602 (2×3) | siehe oben |
| J3 Trafo 24 V AC (rechts unten) | 43650-0302 (1×3) | 1 Phase, 2 frei, 3 Rückleiter (wie J15) |
| J2 Ventile (rechts oben) | 43045-0802 (2×4) | Pin 1–4 Ventil 5–8, Pin 5–8 Rückleiter (wie J14) |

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
- Zustands-LEDs (0805 grün) in einer Reihe im Raster 4,5 mm: Auf, Zu, AC5–AC8 bei
  x = −20 / −15,5 / −11 / −6,5 / −2 / 2,5 mm, y = −13,5 mm ab Platinenmitte (Bestückungsseite
  von oben, J1 links), für 3-mm-Lichtleiter durch den Deckel.
- Vollautomatisch geroutet (Freerouting 1.9, Statistik aus, siehe
  `route_erweiterung.sh`), danach GND-Flächen auf beiden Lagen.

Neu erzeugen (KiCad 10 mit Python, Java, Freerouting 1.9):

    uv run wetterstation.py
    FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_erweiterung.sh

## Vor der Fertigung prüfen

1. Am echten CNMB/2: Fensterbreite an den Schmalseiten. Rechts liegen J2 (2×4)
   und J3 (1×3) nebeneinander, zusammen ca. 31 mm, links J1 und J4 (je 2×3),
   zusammen ca. 28 mm.
2. Innenwand der Klemmenkammer (Annahme wie CNMB/6: ±31 mm ab Mitte).
3. LCSC-Nummer für 43650-0302 (J3) fehlt noch (wie J15 der Hauptplatine).
4. Trafo-Leistung gegen die Zahl gleichzeitig offener Ventile.
