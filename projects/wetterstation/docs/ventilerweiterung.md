# Ventilerweiterung (Gartenbewässerung, Ventil AC 5–8 und Motorkugelhahn)

Vier weitere Ventile 24 V AC und ein Motorkugelhahn 24 V DC auf einer eigenen Platine im Hutschienengehäuse
**Camdenboss CNMB/3** (3 TE) neben der Hauptplatine. Die Hauptplatine bleibt
bei ihren vier AC-Kanälen (J14 unverändert); in der Variante „Bewaesserung“
ist nur J9 jetzt bestückt und dient als Erweiterungsanschluss.

Dateien: Schaltung `build_ventilerweiterung()` in [`../wetterstation.py`](../wetterstation.py),
Schaltplan/Platine `kicad/ventilerweiterung.*`, Layout
[`../tools/make_erweiterung.py`](../tools/make_erweiterung.py), Routing
[`../tools/route_erweiterung.sh`](../tools/route_erweiterung.sh), ESPHome-Paket
[`../../gartenbewaesserung/erweiterung.yaml`](../../gartenbewaesserung/erweiterung.yaml),
für den Kugelhahn [`../../gartenbewaesserung/kugelhahn.yaml`](../../gartenbewaesserung/kugelhahn.yaml).

## Verbindung zur Hauptplatine

Kabel Micro-Fit 2×3 (Gehäuse 43025-0600 an beiden Enden, Kontakte 43030), 1:1
von J9 der Hauptplatine an J1, so kurz wie möglich (die beiden Gehäuse sitzen
nebeneinander auf der Schiene). Die 24 V DC für den Kugelhahn kommen getrennt
vom Netzteil an J5, eine Buchse 1×2 wie J1 der Hauptplatine.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| J1 (von J9) und J6 (weiter) | +5 V (PTC 200 mA auf der Hauptplatine) | SDA (GPIO17) | frei | GND | SCL (GPIO16) | frei |

- I²C auf einem eigenen Bus (ESPHome `bus_erw`, 100 kHz). Bei der
  Wetterstation führt J9 an denselben Pins die UART zur GNSS-Basis; die
  Bauteile dafür (J9, PTC F4, ESD D9, 10k R18) sind jetzt in beiden Varianten
  bestückt. Der 10k an GPIO16 wirkt als zusätzlicher Pull-up an SCL.
- **Weitere Platine an J6:** J6 ist direkt mit J1 verbunden. An einer zweiten
  Erweiterung die I²C-Adresse mit den Lötbrücken umstellen (JP1 = A0,
  JP2 = A1; Auslieferung beide auf GND):

  | Adresse | JP1 (A0) | JP2 (A1) |
  |---|---|---|
  | 0x20 | 1–2 (Auslieferung) | 1–2 (Auslieferung) |
  | 0x21 | 2–3 | 1–2 |
  | 0x22 | 1–2 | 2–3 |
  | 0x23 | 2–3 | 2–3 |

  Umstellen heißt: Verbindung 1–2 auftrennen, 2–3 mit Lötzinn schließen. Alle
  Platinen zusammen hängen am PTC 200 mA von J9. Die ESPHome-Pakete kennen
  bisher nur eine Erweiterung an 0x20.
- **Verwechslung mit J10:** 2×3 gibt es an der Hauptplatine der Bewässerung sonst nur an J10
  (Relais, Pin 1 und 4 +24 V). Steckt das Erweiterungskabel dort, während J5
  angeschlossen ist, verbindet es +24 V mit GND: F1 (3 A) der Hauptplatine
  löst aus, ein Schaden am ULN2003A ist nicht ausgeschlossen. Kabel deshalb
  unbedingt beschriften. J9 sitzt oben (Sensorseite), J10 unten. Steckt
  umgekehrt das Relaiskabel in J9, bekommen die Relaisspulen 5 V über den PTC,
  die GPIOs sehen über die Spulen höchstens 5 V (ESD-Diode auf 3,3 V).
- **J1, J6 und J4** sind alle 2×3. J1 und J6 sind gleichwertig. Das Buskabel in
  J4 legt 5 V bzw. SDA auf die hochohmigen Meldeeingänge; das Kabel des
  Kugelhahns in J1 oder J6 bekommt keine 24 V. Beides funktioniert nicht, macht
  aber nichts kaputt.

## Schaltung

- **3,3-V-Regler AP7361C** aus den 5 V von J9: J9 führt keine 3,3 V. Der
  Expander erkennt High erst ab 0,7 × VCC, an 5 V wären das 3,5 V, mehr als
  der ESP32 liefert. Ein Kurzschluss im Kabel trifft so auch nicht die
  3,3-V-Schiene des ESP32.
- **Portexpander TCA9554PWR** (TSSOP-16, I²C 0x20 bis 0x23 über JP1/JP2,
  registergleich mit PCA9554, ESPHome-Komponente `pca9554`). P0–P3 schalten
  Ventil 5–8, P4–P6 gehören zum Kugelhahn, P7 ist frei. Pull-ups 4,7k und ESD PRTR5V0U2X am Stecker.
- **Kanäle wie auf der Hauptplatine:** Photorelais CPC1019N, Sicherung 0,5 A
  flink je Ventil, TVS SMAJ40CA über dem Photorelais, gemeinsame Sicherung
  2 A träge am Trafo-Eingang.
- **Ansteuerung low-aktiv:** LED des Photorelais (330 Ω) und Zustands-LED
  (680 Ω) hängen an +3,3 V, der Expander schaltet nach GND (zusammen ca.
  7 mA je Pin, der TCA9554 senkt bis 25 mA). Nach dem Einschalten sind alle
  Pins Eingänge mit Pull-up: Ventile aus, auch ohne I²C oder ohne Kabel.
- **330 Ω in Reihe zu SDA/SCL** zwischen Bus und Expander (Schutz des Expanders).
  Mit den Pull-ups von vier Platinen am Bus bleibt der Low-Pegel der Quittung
  bei rund 0,6 V (ESP32: Low bis 0,8 V).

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

- **24 V** direkt vom Netzteil an J5: Sicherung F6 1 A flink, TVS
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
- **Nicht** an J4/J5 der Hauptplatine anschließen: Das sind 3,3-V-Eingänge.
- ESPHome (`kugelhahn.yaml`): Entity „Kugelhahn“ (auf/zu nach Endlagen),
  „Kugelhahn Störung“, wenn die Endlage nach 15 s nicht stimmt, automatisch zu
  nach `valve_max_minutes`.

## Stecker

| Stecker | Leiste | Belegung |
|---|---|---|
| J1 Bus von J9 (links Mitte) | 43045-0602 (2×3) | siehe oben, 1:1 zu J9 |
| J6 Bus weiter (links unten) | 43045-0602 (2×3) | wie J1, für eine weitere Platine, sonst frei |
| J5 24 V DC (rechts unten) | 43650-0202 (1×2) | 1 +24 V, 2 GND (wie J1 der Hauptplatine) |
| J4 Motorkugelhahn (links oben) | 43045-0602 (2×3) | siehe oben |
| J3 Trafo 24 V AC (rechts Mitte) | 43650-0302 (1×3) | 1 Phase, 2 frei, 3 Rückleiter (wie J15) |
| J2 Ventile (rechts oben) | 43045-0802 (2×4) | Pin 1–4 Ventil 5–8, Pin 5–8 Rückleiter (wie J14) |

Der Trafo wird parallel zu J15 der Hauptplatine angeschlossen (eigene
Sicherung auf jeder Platine). Den Trafo schaltet weiter Relais 2 der
Hauptplatine; ESPHome schaltet ihn auch für Ventil 5–8 ein.

**Trafo-Leistung:** Mehr Ventile gleichzeitig brauchen mehr VA (je Ventil
ca. 5–7 VA Halten, beim Einschalten mehr). Entweder gestaffelt schalten oder
den Trafo entsprechend größer wählen.

## Platine

- 86,5 × 50 mm, 2 Lagen, Platine A im CNMB/3 (Zeichnung
  [CNMB-3-2](https://www.farnell.com/cad/2341020.pdf)). Vier Bohrungen Ø 3,7 mm
  bei (±25 / ±16,2) mm ab Mitte: Das Gehäuse hat zwei Dome auf einer Diagonale,
  die beiden anderen Löcher bleiben frei.
- Links Bus und Kugelhahn, rechts Ventile, Trafo und 24-V-Eingang. Die Micro-Fit-Buchsen stehen
  wie auf der Hauptplatine 1,3 mm über die Schmalseiten (Steckseite in die
  Klemmenkammern), die Terminal Covers werden an den Steckerstellen ausgeklinkt.
- Zustands-LEDs (0805 grün) in einer Reihe im Raster 4,5 mm: Auf, Zu, AC5–AC8 bei
  x = −20 / −15,5 / −11 / −6,5 / −2 / 2,5 mm, y = −21,8 mm ab Platinenmitte (Bestückungsseite
  von oben, J1 links), für 3-mm-Lichtleiter durch den Deckel.
- Vollautomatisch geroutet (Freerouting 1.9, Statistik aus, siehe
  `route_erweiterung.sh`), danach GND-Flächen auf beiden Lagen.

Neu erzeugen (KiCad 10 mit Python, Java, Freerouting 1.9):

    uv run wetterstation.py
    FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_erweiterung.sh

## Vor der Fertigung prüfen

1. Am echten CNMB/3: Fensterbreite an den Schmalseiten, angenommen ca. 42,7 mm
   wie ein Fenster des CNMB/6. Links belegen J4, J1 und J6 ca. 41,5 mm, rechts
   J2, J3 und J5 ca. 39 mm.
2. Innenwand der Klemmenkammer (Annahme wie CNMB/6: ±31 mm ab Mitte).
3. LCSC-Nummer für 43650-0302 (J3) fehlt noch (wie J15 der Hauptplatine).
4. Trafo-Leistung gegen die Zahl gleichzeitig offener Ventile.
