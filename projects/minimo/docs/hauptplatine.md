# Hauptplatine – Konzept

Ersetzt die Originalplatine (Kontur, Bohrungen und Steckerlagen siehe
[`../kontur.py`](../kontur.py)) und trägt alles, was der Mäher mit OpenMower
braucht. Nur der ZED-F9P sitzt auf der eigenen Nav-Platine (teuer, wird nur
einmal gekauft), der Raspberry Pi steckt kopfüber auf einer 40-poligen
Buchse.

> **Stand 04.12.2026:** Lader ist der **MP2759A** (Entscheidung 28.11.2026),
> die Platine mit BQ25756 ist entfernt. Gültig für Lader, Layout und
> Pinbelegung des Laders ist [lader-mp2759.md](lader-mp2759.md), für die
> Motorpins [pinbelegung-mp2759.md](pinbelegung-mp2759.md). Abschnitte zum
> BQ25756 unten sind nur noch die Begründung von damals.

Schaltung als Code: [`../hauptplatine.py`](../hauptplatine.py)
(`uv run hauptplatine.py` → ERC, Netzliste und `kicad/hauptplatine_mp2759.kicad_sch`).
Die Motorkanäle, der Akkueingang und die 3,3-V-Versorgung kommen aus
[`../bausteine.py`](../bausteine.py). Layout: vollautomatisch mit
`tools/route_board.sh` (0 offen, keine DRC-Fehler).

## Entscheidungen

| Thema | Entscheidung | Grund |
|---|---|---|
| Rechner | **Raspberry Pi 4** (ab 4 GB) auf 40-poliger Buchse, kopfüber; Pi 5 passt elektrisch auch | Entscheidung 22.11.2026. OpenMower v1 läuft auf dem Pi 4, Rechner bleibt austauschbar, kein Hochgeschwindigkeits-Layout (CM4/CM5 bräuchte eMMC, Ethernet, PCIe). Pi 3 fällt weg: nur ein brauchbarer UART, F9P und STM32 brauchen zwei. |
| Lader | **TI BQ25756** (Buck-Boost, 4,2–70 V, 1–14 Zellen, externe FETs) | Station liefert 28,4 V, Akku 15–21 V; BQ2573x scheidet aus (max. 26 V Eingang). OpenMower v2 (xCore, Sabo, YardForce) nutzt dieselbe Familie (BQ2576/BQ2579), die Firmware dort ist eine Vorlage. |
| IMU | **LSM6DS3TR-C** auf der Hauptplatine, nahe der Radachse | Wie OpenMower v2 (Treiber vorhanden). Auf der Hauptplatine statt auf der Nav-Platine: Kipp- und Anhebeerkennung funktioniert auch ohne Nav-Platine, die Hauptplatine ist fest verschraubt (weniger Schwingung als ein Steckmodul), die Nav-Platine bleibt identisch mit der RTK-Basis an der Wetterstation. Kein Magnetometer (Motoren, Akku und Ströme stören; OpenMower nutzt GNSS-Bewegung und Gyro). Ersetzt den bisher geplanten BMI088. |
| Mikrocontroller | STM32G474**VET6** (LQFP-100) statt RET6 | Die 64 Pins der Testplatine reichen nicht für Lader, IMU, Pi, USB, Sensoren. Gleiche Familie, gleiche Firmware, Motorpins unverändert. |
| Ein/Aus | Power-Taster der Original-Folientastatur, Selbsthaltung per Schaltung (PD5 halten, PD6 lesen) | Original schaltet so; Details im Abschnitt „Ein/Aus“. |
| Folientastatur | Start, OK, Kalender, Home an GPIO (Teiler), fünf LEDs an GPIO | Belegung im Abschnitt „Folientastatur“. |
| Hall-Versorgung | Lötbrücke je Kanal: 5 V oder 3,3 V | Sensortyp der Originalmotoren nicht ermittelbar (Stand 26.11.2026). |
| Ladeschaltung | bleibt auf der Hauptplatine, nicht auf der USB-Zusatzplatine | siehe „USB-Zusatzplatine“. |
| Bauteilzahl | 250 → 240 (Lader-Statuswiderstände, Treiber-C, Pi-Links entfallen; Hall-Pull-ups bleiben) | Pull-ups der Lader-Status intern per Firmware; SWD/NRST/BOOT0 direkt zum Pi. |
| Platinenaufteilung | Hauptplatine mit allem + Nav-Platine (nur F9P) + Pi | wie [erkenntnisse.md](erkenntnisse.md) Abschnitt 3, unverändert |

## Blöcke

```
Akku 5S ─ Sicherung ─ P-FET ─ BAT_PROT ─ 5 mΩ (Akkustrom) ─ VBAT (Systemschiene)
                                                              ├─ 3× DRV8316CT ─ Motoren
Ladekontakte ─ TVS ─ P-FET ─ DOCK_IN ─ 5 mΩ ─ BQ25756 ─────────┤
                                                              ├─ AP63203 ─ +3V3 (dauernd)
                                                              └─ LMR33640 ─ +5V ─ Pi, Nav-Platine
```

### Ladekontakte und Lader

> Umgesetzt ist der Lader MP2759A: siehe [lader-mp2759.md](lader-mp2759.md).
> Die folgenden Punkte zum BQ25756 sind überholt.

- Ladekontakte: die ausgelötete Kontaktplatte des Originals in Langlöchern
  1,4 × 4 mm. TVS SMBJ33A, Verpolschutz mit P-FET (−60 V), Spannung der
  Station über 100k/10k an PD13 (bis 36 V messbar).
- BQ25756 mit vier N-FETs CSD18563Q5A (60 V), 10 µH, 400 kHz.
- **Akkushunt zwischen Systemschiene und Akku:** Der Lader speist VBAT,
  der 5-mΩ-Shunt (SRP/SRN) liegt zwischen VBAT und dem Akku. So regelt der
  Lader den echten Akkustrom, auch wenn Pi und Mikrocontroller während des
  Ladens laufen (sonst würde die Ladeabschaltung nie greifen). Beim Fahren
  fließt der Motorstrom durch den Shunt (bei 10 A 0,5 W, 2512 mit 3 W).
- Ohne Firmware lauffähig (leerer Akku, Mikrocontroller aus):
  | Größe | Beschaltung | Wert |
  |---|---|---|
  | Ladeschluss | FB 249k / 20k | 20,66 V (4,13 V/Zelle), per I2C 20,2–21,05 V |
  | Ladestrom | ICHG 1,8k + 31,6k | 1,5 A (Vorladen 0,3 A, Abschaltung 0,15 A) |
  | Eingangsstrom | ILIM_HIZ 1,8k + 8,2k (5 mΩ) | 2,0 A |
  | Eingangsfenster | ACUV/ACOV 261k / 10,7k / 10k | 15,0 … 33,8 V |
  | Schaltfrequenz | FSW 66,5k | 400 kHz |
- TS fest auf 50 % REGN: Die Temperatur des Akkus (NTC) misst der
  Mikrocontroller und sperrt bei Über-/Untertemperatur über ~CE. Der NTC
  lässt sich nicht gleichzeitig vom Lader (Teiler an REGN, nur bei
  angedocktem Mäher versorgt) und vom Mikrocontroller auswerten.
- ~CE über 10k auf GND: Laden ist ohne Firmware freigegeben, der
  Mikrocontroller sperrt mit High.
- I2C2 (PC4/PF0) mit 4,7k, ~INT, ~PG, STAT1, STAT2 an den Mikrocontroller. Die vier
  Open-Drain-Leitungen haben keine externen Pull-ups mehr (spart 4 Widerstände): die
  Firmware schaltet an PD3/PD4/PD7 und der INT-Leitung den internen Pull-up des STM32 ein.
  REGN und DRV_SUP teilen sich einen 10-µF-Kondensator.
  Der BQ25756 wird nur aus VAC versorgt; per I2C erreichbar ist er nur,
  solange der Mäher in der Station steht.

### Versorgung

- 3,3 V dauernd (AP63203WU) wie auf der Testplatine.
- 5,1 V / 4 A (LMR33640DDDA, 1 MHz; Drossel 3,3 µH) für Pi 4 (bis 3 A) und Nav-Platine.
  EN über 100k/33k an VBAT, also **standardmäßig an** (damit der Pi den
  STM32 auch mit leerem Flash programmieren kann). Der Mikrocontroller
  schaltet über einen 2N7002 ab (PD14 High = aus), z. B. nachdem der Pi
  heruntergefahren ist. PG an PE15.
- Der Pi wird über die GPIO-5-V-Pins versorgt; er hat dort keinen
  Rückspeiseschutz. **Den Pi im Mäher nicht zusätzlich über USB-C
  versorgen.**

### Raspberry Pi (kopfüber)

Der Pi liegt um die Längsachse des Headers gewendet auf der Hauptplatine
(USB/Ethernet zur Heckkante, Leiste dadurch an der unteren Seite des Pi).
Pi-Pin *n* landet auf Pad *n* der Buchse: Der KiCad-Footprint
`PinSocket_2x20` ist bereits für ein Gegenstück gezeichnet, das von oben
gesteckt wird. Das Layout-Skript prüft die Lage geometrisch. (Bis
22.11.2026 stand hier fälschlich Pad *n*±1.)

| Pi-Pin | GPIO | Funktion | Gegenstelle |
|---|---|---|---|
| 2, 4 | – | +5 V | 5-V-Schiene |
| 6, 9, 14, 20, 25, 30, 34, 39 | – | GND | |
| 8 / 10 | GPIO14 / 15 | UART0 (PL011) TX / RX, Bluetooth per Overlay aus | Nav-Platine (F9P), 33 Ω |
| 7 / 29 | GPIO4 / 5 | UART3 (Pi 4) bzw. UART2 (Pi 5) TX / RX | STM32 USART1 PE1 / PE0, 1k |
| 18 / 22 | GPIO24 / 25 | SWCLK / SWDIO (OpenOCD bcm2835gpio) | STM32, direkt |
| 16 | GPIO23 | NRST | STM32, direkt |
| 15 | GPIO22 | BOOT0 (UART-Bootloader) | STM32, direkt |
| 31 | GPIO6 | `gpio-shutdown`: STM32 fordert Herunterfahren an | PD15, 1k |
| 37 | GPIO26 | `gpio-poweroff`: Pi ist heruntergefahren | PD9, 1k |
| 12 / 35 / 40 | GPIO18 / 19 / 21 | I2S BCLK / LRCLK / DOUT | MAX98357A, 33 Ω |
| 36 | GPIO16 | Verstärker ein (`sdmode-pin=16`) | SD_MODE über 680k |

Die 3,3 V des Pi (Pins 1, 17) bleiben offen. Die 1k-Serienwiderstände
begrenzen den Strom, wenn eine Seite ohne Versorgung ist. SWD, NRST und BOOT0 (Pi treibt
nur Eingänge des STM32) sind ohne Widerstand direkt verbunden. Der Pi muss diese Pins
vor dem Start auf Eingang ohne Pull setzen (`gpio=22-25=ip,np` in config.txt), sonst hält
der Standard-Pull-down NRST und BOOT0 schwach auf Low.

### Nav-Platine

Micro-Fit 3.0 2×2 wie J9 der Wetterstation (in der MP2759-Variante stehend, Kabel
von oben steckbar): 1 +5 V über PTC 0,5 A,
2 TX (Pi → F9P), 3 GND, 4 RX (F9P → Pi).

### Folientastatur: Belegung

Die Original-Folientastatur (fünf Tasten, fünf LEDs) hängt mit einem 16-poligen
Folienende (1,0 mm Raster, Pin 1 bis 16 Mitte–Mitte 15 mm) an der Platine. Gemessen
am abgezogenen Kabel (13.12.2026, Pin 1 = von vorne oben gesehen links):

| Pin | Folie | Platine |
|---|---|---|
| 1, 3 | gemeinsame Kathode der LEDs Kalender, OK, Home, Start; Innenkontakt Power (siehe unten) | GND |
| 2, 4 | gemeinsamer Außenring aller Tasten (Kalender, Power, Home, Start, OK) | `PWR_RAW` (4,7k an VBAT) |
| 5 | LED Power Anode | 47 Ω → PD7 |
| 6 | LED Power Kathode | GND |
| 7 | Taster Start innen | 100k/22k → PD1 |
| 8 | LED Start Anode | 47 Ω → PD8 |
| 9 | Taster OK innen | 100k/22k → PF0 |
| 10 | LED OK Anode | 47 Ω → PD11 |
| 11 | Taster Kalender innen | 100k/22k → PC14 |
| 12 | LED Kalender Anode | 47 Ω → PF9 |
| 13 | Taster Home innen | 100k/22k → PC15 |
| 14 | LED Home Anode | 47 Ω → PF10 |
| 15, 16 | unbelegt | offen |

**Power-Taster:** Sein Innenkontakt liegt auf Pin 1/3 (bestätigt). Zwischen Pin 1 und 2
misst man gedrückt ca. 280 Ω (Ruhe ca. 100 kΩ), Power verbindet also den Außenring mit
Pin 1/3. Die 280 Ω sind der Widerstand der Karbon- und Silberbahnen; die früher an der
Originalplatine gemessenen 11 kΩ (Ruhe) saßen auf der Originalplatine. Pin 1/3 ist hier
deshalb Masse; das passt auch zu den LED-Kathoden dort.

**Diodentest:** Pin 1 (+) gegen die Anoden 8/10/12/14 zeigt je ca. 0,75 V, also in
Sperrrichtung der LEDs leitend. Das spricht für SMD-LEDs mit eingebauter Schutzdiode
antiparallel (typisch für weiße/blaue LEDs); die Belegung oben stimmt damit. Ob auf der
Folie Vorwiderstände sitzen, ist offen: bei 3,3 V direkt fließen ca. 11 mA. Mit 47 Ω am GPIO
(3,3 V) bleibt der Strom darunter, die LEDs werden etwas dunkler; zu dunkel: 47 Ω durch
0 Ω ersetzen (der GPIO liefert dann höchstens die gemessenen ca. 11 mA).

**Stecker:** Original ist eine liegende THT-Buchse ohne Verriegelung (Folie nur
eingesteckt), Lötpads in zwei versetzten Reihen. Auf der Platine sitzt jetzt `J2`
**Molex 52807-1610** (Easy-On, 1,0 mm, 16 Pole, liegend, Non-ZIF, Kontakte oben, für
0,3 mm dicke Folienenden; Folie: Leiterbahnen oben, 0,3 mm, beides bestätigt), Teil:
<https://www.molex.com/en-us/products/part-detail/528071610>, lieferbar z. B. bei
[DigiKey](https://www.digikey.co.uk/en/products/detail/molex/0528071610/3263010)
(Molex-Status „Not Recommended For New Design“). Footprint
`esp-hardware:Molex_52807-1610_1x16_P1.00mm_Horizontal`: Pin- und Gehäuselage aus dem
Molex-3D-Modell (STEP) abgeleitet: zwei Reihen mit je 2,0 mm Raster, 2,0 mm Reihenabstand,
um 1,0 mm versetzt; Pin 1 in der vorderen Reihe; Gehäuse 19,0 × 6,7 mm, Steckseite 4,53 mm
vor Pin 1. Bohrung 0,7 mm, Pad 1,25 mm. Lochbild, 1,0 mm Versatz und 2,0 mm Reihenabstand
stimmen mit der Molex-Zeichnung überein
([SD-52807-xx10](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/528/52807/528071610_sd.pdf),
„Recommended P.C. Board Hole Dimension“: Ø0,7 ± 0,05 mm bei 1,6 mm Platinendicke). Die Buchse sitzt an der Schmalseite gegenüber
der Lasche, Steckseite 0,1 mm hinter der Kante; von der Kante aus gesehen liegt Pin 1 links.

### Ein/Aus (Power-Taster mit Selbsthaltung)

Schaltung: 4,7k (1206) von VBAT auf den Außenring (`PWR_BTN`, über 100 Ω von `PWR_RAW`):
Ruhe ca. 0,96·VBAT (Folie ca. 100 kΩ), Power gedrückt ca. 0,06·VBAT. Der PNP (BC857, Emitter
an VBAT) bekommt seinen Basisstrom über 10k und eine 8,2-V-Zenerdiode; er schaltet erst bei
etwa 9 V Differenz zwischen VBAT und dem Außenring, also nur bei Power. Über eine BAT54 liegt
dann EN des 3,3-V-Wandlers (AP63203) auf VBAT. Sobald der STM32 läuft, hält er EN über PD5
(`PWR_HOLD`, BAT54) und liest den Taster an PD6 über einen Teiler 220k/47k am Kollektor (hoch =
gedrückt, bis 3,9 V bei 21 V, Pin ist 5-V-tolerant). Beim Ausschalten (Power 2 s halten) lässt
die Firmware PD5 los (und schaltet vorher den Pi über `gpio-shutdown` und PD14 ab); ist der
Taster nicht gedrückt, zieht ein 100k EN auf Low, der Mäher ist stromlos bis auf Leckströme
(ca. 0,2 mA über die 100 kΩ der Folie). Beim Einschalten muss die Firmware PD5 innerhalb der
Tasterdauer setzen.

Entstörung (die Folie wirkt als Antenne): TVS 24 V (bidirektional, SOD-323) und 10 nF gegen
Masse direkt am Stecker auf `PWR_RAW`; die Entstörteile gehören unmittelbar an den Stecker
(Placer: Gruppe `j_pwr`).

### Folientastatur: übrige Tasten und LEDs

Start, OK, Kalender und Home verbinden beim Drücken ihren Innenkontakt mit dem Außenring,
der über 4,7k an VBAT liegt (15–21 V). Je Taste ein Teiler 100k/22k an einen
5-V-toleranten STM32-Pin (PD1, PF0, PC14, PC15): 21 V → 3,8 V, 15 V → 2,7 V, 13 V → 2,3 V;
ungedrückt 0 V über die 22k (hoch = gedrückt). Der Teiler belastet den Außenring nur mit
122k, der Ein-Schalter reagiert nicht auf diese Tasten. PC14/PC15 (Backup-Domäne) dienen nur
als Eingänge. Die LEDs (gemeinsame Kathode an Masse) schalten PD7, PD8, PD11, PF9 und PF10
über je 47 Ω. Dafür ist PD11 von der Erweiterungsleiste weggefallen (jetzt 7-polig:
3,3 V, PA4, PA5, PC5, PC6, PC9, GND).

Firmware: Tasten als OpenMower-InputService, LEDs siehe `firmware/README.md` und
`firmware/include/keypad_logic.hpp`; Belegung der Tasten in ROS:
`pi/setup/inputs.yaml`.

Zur Erkundung (Fotos, 23.11.2026): Auf der Originalplatine ist neben einem FFC-Stecker (ca. 14
Kontakte) ein Lötpad-Feld 2 × 8 mit quadratischem Pin 1 und einer Reihe SOT-Bauteile (ESD-Schutz)
zu sehen; das 2 × 8-Feld entspricht dem Kabelstecker der Tastatur.

### Sensoren und Sonstiges

- **IMU** LSM6DSVETR (pinkompatibel zum LSM6DS3TR-C, bei JLCPCB Economic) an
  SPI4 (PE12 SCK, PE13 MISO, PE14 MOSI, PE11 CS), INT1 PE7, INT2 PE9.
  Hilfs-I2C (SDx/SCx) an GND. Die Firmware erkennt beide Chips.
- **Hall-Schalter** AH1806 (omnipolar, 3,3 V) der Stopptaste (Magnet fährt beim
  Drücken heran, Position wie das Original: 87,5 mm von der Seite ohne
  Lasche). Ausgang Low bei Magnet, 100k Pull-up, an PE2 (EXTI).
- **Stopptaste hart verdrahtet:** Hall-Ausgang Low → P-FET AO3401A leitet
  → DRVOFF High → alle drei Endstufen aus, ohne Firmware. Der Stecker
  für einen externen Not-Aus bleibt.
- **Haube (Anheben und Stoß):** Der Magnet in der Haube steht über der
  Service-Platine hinten im Mäher; an ihrer Stelle sitzt jetzt die
  Nav-Platine mit einem Hall-Schalter (siehe [navplatine.md](navplatine.md)).
  Anheben und seitliches Verschieben lösen beim Original aus (gemessen
  am Original 21.12.2026). Die Leitung kommt über J10 Pin 3: 1 kΩ Pull-up auf 3,3 V,
  1 nF, PE3 liest sie, eine Schottky-Diode (BAT54) legt sie auf DRVOFF.
  Magnet da → Low, Diode sperrt. Haube angehoben/verschoben, Kabel ab oder
  Nav-Platine fehlt → High → DRVOFF ca. 2,8 V (10k nach GND) → alle
  Endstufen aus, ohne Firmware. **Ohne Nav-Platine (Tests auf dem Tisch)
  J10 Pin 3 und Pin 4 (GND) brücken.** Die vier vorher geplanten
  Säulen-Sensoren (U10–U13) entfallen, ihre Referenznummern bleiben frei.
- **Regensensor** (OpenMower pausiert bei Regen): JST PH 2-polig, 100k
  Pull-up, ADC an PE10.
- **Summer** (Magnetsummer 3,6 V) über 2N7002 an PD12 (TIM4_CH1).
- **Sprachausgabe** des Pi: I2S-Verstärker MAX98357A (5 V, filterlos, bis
  3,2 W an 4 Ω) und JST-PH-Stecker für einen wasserdichten Lautsprecher,
  links neben dem Pi. Der Summer bleibt für Meldungen ohne laufenden Pi.
  Auslegung, Pi-Einrichtung (Overlay, Piper) und Hinweise zum Gehäuse:
  [sprachausgabe.md](sprachausgabe.md).
- **USB-C** nur für die Entwicklung am Desktop (STM32 USB FS, Takt aus
  HSI48 mit CRS, kein Quarz). VBUS versorgt nichts, wird nur über 10k/20k
  an PE8 erkannt. ESD SRV05-4 (pinkompatibel zum USBLC6-2SC6). In der MP2759-Variante an der Schmalseite
  gegenüber der Lasche, damit sie im eingebauten Zustand erreichbar ist.
- SWD-Stiftleiste, Erweiterungsleiste mit PA4 PA5 PC5 PC6 PC9,
  Status-LED an PF1.

## Abschaltbare Komponenten

- **Pi und Nav-Platine:** 5-V-Wandler LMR33640, EN über PD14 (2N7002).
- **Verstärker MAX98357A:** SD_MODE über Pi-GPIO16, nur während der Wiedergabe an.
- **Lader BQ25756:** ~CE = PD10.
- **DRV8316 (3x):** EN PB7, nSLEEP PC10, DRVOFF PC11/PD0; der Stopp-Hall geht hart auf DRVOFF.
- **Dauernd an:** STM32, AP63203 (3,3 V, über die Selbsthaltung geschaltet), IMU, Hall-Schalter, Regen/Summer.

## Firmware-Hinweise

- Interne Pull-ups für Lader STAT und ~ACOK (PD4, PD3).
- PD5 = PWR_HOLD: nach dem Boot während des Tastendrucks setzen. PD6 = Taster lesen (high = gedrückt, bis 3,9 V bei 21 V, FT-Pin).
- Pi: GPIO22–25 ohne Pull als Eingang (`gpio=22-25=ip,np` in config.txt), weil SWD/NRST/BOOT0 direkt am STM32 hängen. `gpio-shutdown` auf GPIO6 (PD15), `gpio-poweroff` auf GPIO26 (PD9).
- Ladeende bei Umstieg auf MP2759A siehe PR #16 (Eingangsstrom auf ca. 0,9 A, Netzteil der Station 28 V/1 A).

## USB-Zusatzplatine (38,6 x 72,1 mm)

Bewertung (26.11.2026): Die Ladeschaltung (rund 640 mm² Bauteile, mit Routing 1300–1500 mm²) würde auf die Fläche (2780 mm² je Seite) passen, bringt aber Leistungsverbindungen (Ladestrom, Akku) über einen Steckverbinder. Entscheidung: Lader bleibt auf der Hauptplatine, USB nur als Servicezugang. Der BQ25756 lädt nicht aus 5 V USB.

## Pinbelegung STM32G474VET6

Motorpins: siehe [pinbelegung-mp2759.md](pinbelegung-mp2759.md) (getauscht für das Routing).

| Funktion | Pin |
|---|---|
| Akku: Spannung / NTC / Kennung | PB14 / PB15 / PB11 |
| Ladekontakte (Spannung) | PD13 (ADC3_IN10) |
| Treiber: EN / nSLEEP / DRVOFF setzen / lesen | PB7 / PC10 / PC11 / **PD0** |
| nFAULT M1/M2/M3 | PC12 / PD2 / PC13 |
| Lader ~ACOK / STAT / Abschalten / Akkustrom | PD3 / PD4 / PD10 / PC4 (ADC2_IN5) |
| Folie: Tasten Start / OK / Kalender / Home | PD1 / PF0 / PC14 / PC15 |
| Folie: LEDs Power / Start / OK / Kalender / Home | PD7 / PD8 / PD11 / PF9 / PF10 |
| Ein/Aus: Selbsthaltung / Power-Taster | PD5 / PD6 |
| IMU SPI4 SCK / MISO / MOSI / CS | PE12 / PE13 / PE14 / PE11 |
| IMU INT1 / INT2 | PE7 / PE9 |
| Pi UART (USART1) TX / RX | **PE0 / PE1** |
| 5 V aus / 5 V PG | PD14 / PE15 |
| Pi herunterfahren / Pi ist unten | PD15 / PD9 |
| Hall Stopp / Haube (J10 Pin 3) | PE2 / PE3 (PE4–PE6 frei) |
| Regen / Summer | PE10 / PD12 |
| USB DM / DP / VBUS | PA11 / PA12 / PE8 |
| SWD, BOOT0, NRST, LED | PA13/PA14, PB8, PG10, PF1 |

Fett: anders als auf der Testplatine (UART zum Pi und DRVOFF-Rücklesen
mussten dem I2C des Laders weichen).

## Annahmen im Layout

- **Hall-Sensoren der Motoren (Typ unbekannt):** Die Eingänge sind für Open-Collector
  und Push-Pull ausgelegt (Pull-up 4,7k auf 3,3 V, 1k in Reihe, 1 nF, STM32-Pins
  5-V-tolerant). Die Versorgung ist pro Kanal über eine Lötbrücke (`JP_HALL`, SolderJumper-3)
  wählbar: ab Werk 5 V (Pad 1-2), für 3,3-V-Sensoren Brücke auftrennen und Pad 2-3 schließen.
  Ohne Messung am Original ist 5 V die Annahme (rote Ader der Motorstecker, OpenMower-Motoren
  laufen ebenfalls mit 5 V).
- **Station unter Last:** nicht gemessen. Angenommen wird, dass die Station
  mit angedocktem Mäher mindestens 2 A bei 28,4 V (Leerlauf) liefert und
  die Spannung nicht unter 20 V einbricht. Der Lader begrenzt den
  Eingangsstrom auf 2 A (ILIM_HIZ-Widerstand), das Eingangsfenster ist
  15,0–33,8 V (ACUV/ACOV). Die Leiterbahnen für den Ladepfad sind auf 3 A
  ausgelegt. Wenn die Messung etwas anderes ergibt, ändern sich nur zwei
  Widerstände (R für ILIM_HIZ, Teiler ACUV/ACOV).
- **Polarität der Ladekontakte:** Plus am oberen Kontakt (y = 70,35 mm,
  Blick auf die Bauteilseite, Lasche links), das heißt links in
  Einfahrrichtung. Wegen der bidirektionalen TVS und des P-FET ist ein
  vertauschter Anschluss unkritisch.
- **Stopp-Sensor** am vermessenen Ort (87,5 mm von der Seite ohne
  Lasche, 3,5 mm vom Rand).
- **IMU:** 150 mm / 51 mm, mittig zwischen den Radmotor-Buchsen und damit
  nahe der Radachse.
- **Lagen:** 4 Lagen. F.Cu und B.Cu Signale und Bauteile, In1 GND, In2 VBAT.
  Molex-Buchsen der Motoren und des Akkus auf der Rückseite wie beim
  Original, alles andere auf der Bauteilseite.

## Layout erzeugen

```sh
FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
```

`tools/route_board.sh` fährt die ganze Kette: `tools/make_board.py` platziert
(Platzierung als Code, Kontur und Bohrungen aus `kontur.py`, `Placer.pack` mit
1,2 mm Abstand), Freerouting routet (rund eine Stunde; immer von einem
unverdrahteten Board starten, auf einem schon gerouteten Board hängt es),
`finish_board.py` füllt die Flächen, `fanout_planes.py` bindet GND/VBAT über
Vias an die Innenlagen, `remove_shorts.py` entfernt Kurzschlüsse, dann
schließen `rest_dump.py` / `rest_route.py` / `rest_apply.py` (eigener
Rasterrouter, 0,1 mm, A*) Reste, `rest_filter.py` entfernt davon Bahnen, die
DRC-Fehler (Abstand, Bohrung, Kurzschluss) erzeugen. Danach in KiCad von Hand
weiter; das Skript überschreibt ein vorhandenes Board im Ganzen.

Hinweise: Nach jeder Schaltplan-Erzeugung `kicad-cli sch upgrade --force`
ausführen, sonst vergleicht die CI gegen das alte Format. Der Schaltplan-Code
braucht freie LAYOUT-Flächen, sonst scheitert die Gegenprobe.

**Stand des Layouts (23.11.2026, nach Neuplatzierung mit 1,2 mm Bauteilabstand): Startpunkt, nicht fertig.** Platzierung
und Kontur stehen, rund 90 % der Verbindungen sind geroutet. Der DRC meldet
**47 offene Verbindungen** (vor allem die VDD-/VSS-Pins des STM32 im QFP,
einige Kondensatoren im Lader und im Bereich Motor 3, einzelne +3V3- und
VBAT-Stücke) und nur kosmetische Silkscreen-Warnungen. Diese Reste müssen in
KiCad von Hand fertig gelegt werden, bevor Fertigungsdaten bestellt werden.
`tools/rest_dump.py`, `rest_route.py` und `rest_apply.py` (Rasterrouter für die Reste)
haben Reste geschlossen (75 → 47 offen). 8 Bahnen halten nur 0,15 statt 0,2 mm Abstand zu den Bohrungen am Rand (copper_edge_clearance), von Hand nachziehen. Die übrigen liegen in Taschen, die von
Kupfer anderer Netze umschlossen sind (Lader und Motor 3, STM32-Pins): dort hilft nur
mehr Platz, also Bauteile umsetzen oder von Hand in KiCad nachziehen.
Außerdem ist die Leistungsführung (Ladepfad 3 A, Motorströme) noch nicht von
Hand geprüft und nachgezogen.

## Offene Punkte nach dem ersten Layout

- [x] Footprint `Minimo_Ladekontakt_Langloch_1.4x4mm` angelegt (der
      BQ25756-Footprint ist mit der BQ-Platine entfernt).
- [ ] Ladestation unter Last messen (Spannungseinbruch, Strombegrenzung):
      ILIM 2 A und ACUV 15 V gegebenenfalls anpassen
- [x] Anheben/Stoß: ein Hall-Schalter unter dem Magneten der Haube auf der
      Nav-Platine, hart auf DRVOFF (21.12.2026), statt vier Säulen-Sensoren
- [ ] Typ des 6-poligen Stopp-Sensors auf der Originalplatine ablesen
      (Hall-Schalter als Ersatz vorgesehen)
- [ ] Lage der IMU nahe der Radachse in `kontur.py` eintragen (im Layout bei 150 / 51 mm)
- [ ] Freie Höhe für den Pi 4 kopfüber unter der Schale prüfen (siehe
      erkenntnisse.md, „Lage des Pi“); Pi 4 braucht Kühlung
- [x] LCSC-Nummern (252 von 269 Teilen, Rest siehe
      [bestueckung-jlcpcb.md](bestueckung-jlcpcb.md)), 4 Lagen
- [ ] Schaltplan auf mehrere Blätter aufteilen, falls A1 unübersichtlich wird
- [ ] ERC: 7× `power_pin_not_driven` (fehlende PWR_FLAGs, wie in allen
      Projekten im Repo)
