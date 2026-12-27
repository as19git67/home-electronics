# Bewässerungsplatine (`kicad/ventilerweiterung.*`)

Alles, was die Gartenbewässerung mit 24 V braucht, sitzt auf dieser Platine im
Hutschienengehäuse **Camdenboss CNMB/6** (6 TE). Die Hauptplatine mit dem ESP32
(CNMB/3, 3 TE) ist dieselbe wie bei der Wetterstation und steht daneben; ein
einziges 6-poliges Kabel verbindet beide und versorgt die Hauptplatine mit 5 V.

- 8 Ventile 24 V AC (Photorelais), Trafo über ein Koppelrelais
- Motorkugelhahn 24 V DC mit Steuereingang und Endlagenmeldung
- 3 Relaisausgänge für 24-V-Koppelrelais
- 2 Ausgänge 24 V DC für Magnetventile
- Füllstand 4–20 mA mit eigenem ADS1115
- Wandler 24 V → 5 V, 3,3-V-Regler, Watchdog

Dateien: Schaltung `build_ventilerweiterung()` in [`../wetterstation.py`](../wetterstation.py),
Layout [`../tools/make_erweiterung.py`](../tools/make_erweiterung.py), Routing
[`../tools/route_board.sh`](../tools/route_board.sh), ESPHome
[`../../gartenbewaesserung/`](../../gartenbewaesserung/) (`platine.yaml`,
`ventil_ac.yaml`, `ventil_dc.yaml`, `kugelhahn.yaml`).

## Verbindung zur Hauptplatine

Kabel Micro-Fit 2×3 (Gehäuse 43025-0600 an beiden Enden, Kontakte 43030), 1:1
von J1 an J9 der Hauptplatine, so kurz wie möglich.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| J1 (an J9) | +5 V von der Hauptplatine (PTC 200 mA) | SDA (GPIO17) | Watchdog-Takt (GPIO25 über 4,7 kΩ) | GND | SCL (GPIO16) | +5 V zur Hauptplatine |
| J6 (weiter) | wie J1 | wie J1 | wie J1 | wie J1 | wie J1 | frei |

- **J1 der Hauptplatine nicht bestücken.** Pin 6 liegt dort am selben Netz wie
  J1. Diese Buchse ist baugleich mit J5 hier; ein 24-V-Kabel an der falschen
  Buchse käme über Pin 6 ungeschützt auf die 5-V-Seite dieser Platine.
- I²C auf einem eigenen Bus (ESPHome `bus_erw`, 100 kHz).
- **Weitere Platine an J6:** Pin 1 führt dort nur die 5 V der Hauptplatine
  (alle zusammen höchstens 200 mA), Pin 6 ist frei, damit nie zwei Wandler
  parallel arbeiten. Adressen des Portexpanders:

  | Adresse | JP1 (A0) | JP2 (A1) |
  |---|---|---|
  | 0x74 | 1–2 (Auslieferung) | 1–2 (Auslieferung) |
  | 0x75 | 2–3 | 1–2 |
  | 0x76 | 1–2 | 2–3 |
  | 0x77 | 2–3 | 2–3 |

  Umstellen heißt: Verbindung 1–2 auftrennen, 2–3 mit Lötzinn schließen. Der
  ADS1115 hat fest 0x49. Die ESPHome-Pakete kennen nur eine Platine an 0x74.
- **J1, J6 und J4** sind alle 2×3. Das Buskabel in J4 legt +24 V (Pin 3) auf den
  Watchdog-Takt; die 4,7 kΩ auf der Hauptplatine begrenzen den Strom auf ca.
  4 mA. Das Buskabel in J6 lässt die Hauptplatine ohne Strom. Das Kabel des
  Kugelhahns in J1 oder J6 bekommt keine 24 V. Nichts davon funktioniert, es
  sollte aber auch nichts kaputtgehen. Kabel trotzdem beschriften.

## Versorgung

J5 (24 V DC) → F1 3 A → TVS SMBJ28CA → SS34 (Verpolung) → +24 V → Buck
LMR16006YQ5 → +5 V → AP7361C → +3,3 V für Expander, ADC und die LEDs der
Photorelais. Der Wandler liefert 0,6 A; geschätzt sind Spitzen von rund 0,5 A
(ESP32 mit WLAN, acht Photorelais mit LEDs, Sensoren). An der Hauptplatine
deshalb keine großen 5-V-Verbraucher anschließen, auch keine GNSS-Basis (deren
Stecker ist ohnehin belegt).

Strombudget an J5 mit zwei DC-Ventilen zu je 1 A: 2,0 A Ventile, 0,1 A
Kugelhahn, 0,12 A Relais, ca. 0,13 A Elektronik, 0,02 A Füllstand, zusammen etwa
**2,4 A**. Netzteil mindestens 2,5 A; dauerhaft nicht mehr, F1 hat 3 A.

## Portexpander und Watchdog

**TCA9539PWR** (TSSOP-24, 16 Bit, registergleich mit TCA9555, dazu ein
RESET-Eingang; [TI-Datenblatt](https://www.ti.com/lit/ds/symlink/tca9539.pdf)):

| Pin | Funktion | aktiv |
|---|---|---|
| P00–P07 | Ventil AC 1–8 | low |
| P10 | Kugelhahn Steuersignal | low = auf |
| P11 / P12 | Endlage zu / auf | Eingang, high |
| P13 / P14 / P15 | Relais 1 / 2 (Trafo) / 3 | high |
| P16 / P17 | Ausgang 24 V DC 1 / 2 | high |

Nach dem Einschalten und nach RESET sind alle Pins Eingänge: Photorelais ohne
LED-Strom, Relaistreiber und DC-Ausgänge über Pull-downs aus.

**Watchdog:** An einem Portexpander bleibt sonst der letzte Zustand stehen, wenn
der ESP32 abstürzt oder das Kabel abgeht, Ventile blieben offen. Deshalb taktet
der ESP32 GPIO25 mit 10 Hz. Eine Ladungspumpe (C8, D5) hält C9 geladen, Q1
leitet, Q2 sperrt, RESET ist high. Ohne Flanken, egal ob der Pin high oder low
hängt, entlädt R6 den Kondensator und nach etwa **5 bis 14 s** (gerechnet, vor
allem wegen der Streuung der Gate-Schwelle) zieht Q2 RESET auf low: Alles geht
aus. ESPHome taktet schon vor dem Start des I²C-Busses; stellt es einen Reset
im Betrieb fest, startet der ESP32 neu.

Ein OTA-Update hält die Programmschleife an und löst den Watchdog in der Regel
ebenfalls aus. Vor dem Update laufende Ventile gehen dann zu.

## Ventile, Relais, Ausgänge, Füllstand

Beschreibung und Bemessung im
[README der Gartenbewässerung](../../gartenbewaesserung/README.md). Je vier
AC-Ventile teilen sich eine Sicherung 2 A träge (F2, F7), davor liegt der
gemeinsame Trafo-Eingang J3.

## Motorkugelhahn 24 V DC

Ausgelegt für den FSA **BM-1-24LM5FS-2W** (1", 2 W, 7 s, M12×1 5-polig
A-kodiert; Hersteller <https://www.fsa-valve.com>). Der Antrieb liegt dauernd
an +24 V und GND, dreht selbst in die Endlage und schaltet dort ab. Kein
externes Relais, keine Umpolung.

| J4 Pin | Signal | M12 Pin (Ader) |
|---|---|---|
| 1 | Rückmeldung zu (24 V in der Endlage) | 4 (schwarz) |
| 2 | Rückmeldung auf (24 V in der Endlage) | 5 (grau) |
| 3 | +24 V (über F12) | 1 (braun) |
| 4 | GND | 3 (blau) |
| 5 | Steuersignal, +24 V = auf | 2 (weiß) |
| 6 | frei | – |

- **24 V** über F12 1 A flink. Der Antrieb braucht laut Datenblatt 2 W (ca. 0,1 A).
- **Steuersignal:** Expander P10 (low-aktiv) schaltet +24 V über ein CPC1019N
  wie bei den AC-Ventilen, davor 0,5 A flink (F13), 10 kΩ nach GND. Der Strom
  des Eingangs steht nicht im Datenblatt; angenommen ist höchstens der
  Nennstrom des Antriebs (0,1 A).
- **Rückmeldungen:** Teiler 10 kΩ/1,8 kΩ (24 V → 3,7 V, 28,8 V → 4,4 V; der
  TCA9539 verträgt 5,5 V), 100 nF und H5VHD3BC. High ab etwa 15 V am Kabel.
  Kabel ab = beide low.
- **LEDs** „Auf“ (D26) und „Zu“ (D24) hängen direkt an den Rückmeldungen und
  zeigen die echte Endlage, auch ohne ESP.
- **Ruhestellung:** Den Antrieb so aufsetzen, dass der Hahn ohne Steuersignal
  **geschlossen** ist (Montageanleitung des Herstellers).
- **Ausfall:** Bei einem Neustart des ESP und nach dem Watchdog ist das
  Steuersignal aus, der Hahn fährt zu. Läuft der ESP wieder, stellt ESPHome die letzte
  Stellung wieder her. Fallen die 24 V aus, bleibt er stehen,
  auch offen (dafür gäbe es Antriebe mit Fail-Safe).
- **Nicht** an J4/J5 der Hauptplatine anschließen: Das sind 3,3-V-Eingänge.
- ESPHome (`kugelhahn.yaml`): Entity „Kugelhahn“ (auf/zu nach Endlagen),
  „Kugelhahn Störung“, wenn die Endlage nach 15 s nicht stimmt. Der Hahn
  bleibt die Saison über offen, ohne Höchstzeit, und fährt am 1. jedes Monats um
  12 Uhr einmal zu und auf, damit die Kugel nicht festsitzt (nur wenn er offen ist
  und kein AC-Ventil läuft).
- **Winter:** Der Antrieb ist laut Datenblatt nur bis −10 °C zugelassen, und in der
  Kugel kann Wasser stehen bleiben und gefrieren. Frostfrei einbauen oder
  ausbauen.

## Stecker

Lage in der Draufsicht auf die Bestückungsseite, von links nach rechts.

| Stecker | Lage | Leiste | Belegung |
|---|---|---|---|
| J2 Ventile AC 1–4 | oben | 43045-0802 (2×4) | Pin 1–4 Ventil, Pin 5–8 Rückleiter |
| J7 Ventile AC 5–8 | oben | 43045-0802 (2×4) | wie J2 |
| J3 Trafo 24 V AC | oben | 43650-0302 (1×3) | 1 Phase, 2 frei, 3 Rückleiter |
| J8 Relais | oben | 43650-0402 (1×4) | 1 +24 V, 2 Relais 1, 3 Relais 2 (Trafo), 4 Relais 3 |
| J5 24 V DC | unten | 43650-0202 (1×2) | 1 +24 V, 2 GND |
| J1 Bus zur Hauptplatine | unten | 43045-0602 (2×3) | siehe oben |
| J6 Bus weiter | unten | 43045-0602 (2×3) | siehe oben |
| J4 Motorkugelhahn | unten | 43045-0602 (2×3) | siehe oben |
| J9 Ausgang 1 24 V DC | unten | 43045-0202 (2×1) | 1 +24 V, 2 Ausgang (−) |
| J10 Ausgang 2 24 V DC | unten | 43045-0202 (2×1) | 1 +24 V, 2 Ausgang (−) |
| J11 4–20 mA | unten | 43045-0202 (2×1) | 1 Schleife + (24 V), 2 Schleife − (Signal) |

**Trafo-Leistung:** Mehr Ventile gleichzeitig brauchen mehr VA (je Ventil
ca. 5–7 VA Halten, beim Einschalten mehr). Entweder gestaffelt schalten oder
den Trafo entsprechend größer wählen.

## Platine

- 98 × 86 mm, 2 Lagen, Gehäuse und Bohrungen in [`gehaeuse-cnmb.md`](gehaeuse-cnmb.md).
- 13 Zustands-LEDs in einer Reihe für Lichtleiter:
  [`bohrschablone-leds.md`](bohrschablone-leds.md).
- Vollautomatisch geroutet (Freerouting 1.9 lokal, Statistik aus), danach
  GND-Flächen auf beiden Lagen. DRC: keine offenen Verbindungen, nur Hinweise
  (Siebdruck am Rand, drei Vias des Wandler-Bausteins, die nur auf einer Lage
  gebraucht werden).

Neu erzeugen (KiCad 10 mit Python, Java, Freerouting 1.9):

    uv run wetterstation.py
    FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh ventilerweiterung

## Vor der Fertigung prüfen

1. Maße am echten Gehäuse, siehe [`gehaeuse-cnmb.md`](gehaeuse-cnmb.md).
2. LCSC-Nummer für 43650-0302 (J3) fehlt (wird ohnehin von Hand gelötet).
3. Nach dem Aufbau: Watchdog messen (Kabel J1 abziehen, Zeit bis zum
   Abschalten), 5 V bei WLAN-Spitzen mit allen acht Ventilen ansehen.
