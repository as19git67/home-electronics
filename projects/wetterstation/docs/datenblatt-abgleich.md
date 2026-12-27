# Hauptplatine und Sensorkopf: Abgleich mit den Datenblättern

Stand 05.12.2026, geprüft an der damaligen gemeinsamen Platine. Seit dem
26.12.2026 sitzen LMR16006, ULN2003A, CPC1019N, DMN6075S, 74AHCT1G125 und der
4–20-mA-Eingang auf der Bewässerungsplatine (`kicad/ventilerweiterung.*`), mit
unveränderter Beschaltung; neu ist dort der TCA9539. Geprüft wurden Beschaltung, Bauteilwerte, Footprints und
Layoutregeln der Hauptplatine (`kicad/wetterstation.*`, beide
Bestückungsvarianten Wetterstation und Gartenbewässerung) und des Sensorkopfs
(`kicad/sensorkopf.*`) gegen die Herstellerunterlagen. Der Windkopf wird nicht
gebaut (der VEML7700 sitzt schon im Windrad) und hat weiterhin kein Layout.
Die Datenblätter liegen nicht im Repo, nur die Links:

| Baustein | Unterlage |
|---|---|
| ESP32-WROOM-32UE | [Espressif Datenblatt v2.1](https://documentation.espressif.com/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf), [Hardware Design Guidelines, PCB-Layout](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/pcb-layout-design.html) |
| AP7361C (3,3 V) | [Diodes DS37274 Rev. 4-2](https://www.diodes.com/assets/Datasheets/AP7361C.pdf) |
| LMR16006YQ5 (24 V → 5 V, Bewässerung) | [TI SNVSAC1 (LMR16006Y-Q1)](https://www.ti.com/lit/ds/symlink/lmr16006y-q1.pdf) |
| ADS1115 | [TI SBAS444E](https://www.ti.com/lit/ds/symlink/ads1115.pdf) |
| BMP390 | [Bosch BST-BMP390-DS002](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp390-ds002.pdf) |
| SHT45-AD1F | [Sensirion SHT4x V7.3](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf) |
| VEML7700 (Windkopf) | [Vishay 84286 Rev. 1.8](https://www.vishay.com/docs/84286/veml7700.pdf) |
| 74LVC2G17 | [Nexperia Rev. 12](https://assets.nexperia.com/documents/data-sheet/74LVC2G17.pdf) |
| PRTR5V0U2X | [Nexperia v.4](https://assets.nexperia.com/documents/data-sheet/PRTR5V0U2X.pdf) |
| 74AHCT1G125 | [TI SCLS378P](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf) |
| TCA9539 | [TI SCPS202](https://www.ti.com/lit/ds/symlink/tca9539.pdf) |
| ULN2003A | [TI SLRS027T](https://www.ti.com/lit/ds/symlink/uln2003a.pdf) |
| CPC1019N | [Littelfuse/IXYS R07](https://www.mouser.com/datasheet/3/100/1/CPC1019N.pdf) |
| DMN6075S | [Diodes](https://www.diodes.com/assets/Datasheets/DMN6075S.pdf) |
| SMT50 | [TRUEBNER Anleitung](https://www.truebner.de/assets/download/Anleitung_SMT50.pdf) |
| Micro-Fit 3.0 43045 | [Molex 430450201](https://www.molex.com/pdm_docs/sd/430450201_sd.pdf) |

## Geändert

| Stelle | vorher | jetzt | Grund (Datenblatt) |
|---|---|---|---|
| ESP32 3V3, Bulk-C | 10 µF | 22 µF (+ 100 nF) | Peripherieschaltung im Moduldatenblatt: 22 µF + 0,1 µF (S. 39) |
| +3V3 zum ESP32 | 0,25 mm | Kupferfläche vom Regler zum Modul (`KUEHLFLAECHEN`), Abzweige 0,25 mm | Espressif Design Guidelines: Versorgungsleitungen des Moduls mind. 20 mil |
| Versorgung BMP390, ADS1115, 74LVC2G17 | direkt an +3V3 | eigenes Netz +3V3_S über Ferritperle (heute GZ1608D601TF, 600 Ω) + 1 µF | Pads mit 0,5/0,65 mm Raster vertragen keine 0,5-mm-Leitung; ruhigere Versorgung für Barometer und ADC |
| LMR16006 SHDN | direkt an VIN | 100 kΩ an VIN | „SHDN pin may be tied to VIN via 100 kΩ resistor“ (S. 9) |
| LMR16006 Spule | 22 µH / 1,5 A | 6,8 µH, Isat ≥ 1,6 A | Startwert laut Datenblatt (S. 11); 1,5 A lag unter der typischen Strombegrenzung von 1,7 A (S. 5) |
| LMR16006 Kommentare/Doku | 4–60 V, 0,7 MHz | 4–40 V (Spitzen 65 V), 2,1 MHz, MPN LMR16006YQ5DDCRQ1 | Feste 5-V-Variante gibt es nur als Y-Q1 (S. 1, Bestellanhang) |
| Schraubdome | 2 Löcher (H1/H2) | 4 Löcher (H3/H4 gespiegelt) | Gehäusezeichnung fehlt, Lesart der Maße offen; Stecker J8 dafür 1,7 mm nach rechts |

## Geprüft und in Ordnung

- **ESP32-WROOM-32UE:** Pinbelegung des eigenen Symbols (GND 1/15/38, EPAD 39,
  NC 17–22 und 32), EN 10 kΩ / 1 µF (S. 39), Versorgung über AP7361C (Modul
  braucht mind. 0,5 A, S. 28). Strapping: IO2, IO5, IO12 und IO15 sind frei,
  IO0 mit 10 kΩ Pull-up. **Keepout:** Der 32UE hat
  laut Datenblatt keine Sperrzone (S. 10), Kupfer unter dem Modul ist erlaubt;
  die Antenne kommt extern über die U.FL-Buchse (max. 2,33 dBi Gewinn für die
  Zulassung, S. 42). Wärmevias im EPAD vorhanden.
- **AP7361C-33E:** SOT-223 Typ E: 1 IN, 2 GND (Lasche), 3 OUT (S. 2) – passt zum
  Symbol. VIN 2,2–6,0 V, Eingang ≥ 1 µF (10 µF), Ausgang ≥ 2,2 µF (22 µF).
- **LMR16006YQ5:** Pins SOT-23-6 1 CB, 2 GND, 3 FB, 4 SHDN, 5 VIN, 6 SW (S. 3);
  Cin 2,2 µF 50 V, CBOOT 100 nF, Diode B360 (60 V ≥ 1,25 × 40 V), FB direkt am
  Ausgang (Festspannung).
  **Layout** nach Abschnitt 11.1 und Abb. 15 (`tools/buck_block.py`): Cin direkt
  an VIN, Diode an SW, Spule und Cout direkt daneben, alles über Kupferflächen
  verbunden. Diode, Cin und Cout teilen sich eine kompakte GND-Fläche, die nur
  über sechs Vias am GND-Pad von Cout an der GND-Fläche der Platine hängt
  (Punkt 5). Der GND-Pin hat eigene Vias, die FB-Leitung läuft auf der von der
  Spule abgewandten Seite zum Ausgang. Unter dem Wandler liegt auf der Unterseite
  durchgehend GND.
- **ADS1115:** Pinbelegung VSSOP-10 (S. 3), Adresse 0x48 mit ADDR an GND
  (S. 20; auf der Bewässerungsplatine 0x49, ADDR an VDD), ALERT/RDY offen erlaubt (S. 29), 100 nF an VDD. Eingänge bleiben
  zwischen GND und VDD (SMT50 0–3 V, 5 V/2, 4–20 mA max. 2,4 V). Filter 1 kΩ
  (Datenblatt: unter 1 kΩ halten, S. 34) – Grenzwert, der Fehler durch 11 kΩ
  Quellwiderstand an 6 MΩ Eingangswiderstand liegt bei etwa 0,2 %.
  Footprint `TSSOP-10_3x3mm_P0.5mm` aus KiCad verweist auf das Land Pattern im
  ADS1115-Datenblatt.
- **BMP390:** Pinbelegung (Tab. 52, S. 46) stimmt mit dem Symbol überein,
  je 100 nF an VDD und VDDIO (Abb. 24/25), I²C mit CSB an VDDIO, Adresse 0x76.
  **Footprint** `esp-hardware:Bosch_BMP390_LGA-10_2x2mm` gegen Abb. 26 (S. 49,
  Bosch empfiehlt die Unterseite als Landing Pattern): Seitenpads 0,275 × 0,25 mm
  (6×), Pads oben/unten 0,25 × 0,275 mm (4×), Raster 0,5 mm, Abstand der
  Seitenreihen 1,525 mm, Pads 0,1 mm vom Gehäuserand – stimmt. Pin 1 (VDDIO) in
  der Draufsicht oben rechts, Zählrichtung wie Abb. 25 (S. 48) – stimmt.
- **VEML7700 (Windkopf, nicht gebaut, und Sensorkopf „Licht“ mit 100 nF + 10 µF):** Pins 1 SCL, 2 VDD, 3 GND, 4 SDA (S. 1).
  **Footprint** `esp-hardware:Vishay_VEML7700-TT` gegen die „Proposed pad layout,
  Top View“ (S. 10): 4 Pads 0,7 × 1,6 mm, Raster 1,27 mm, symmetrisch zur Mitte –
  stimmt. Die Seitenansicht-Montage hätte 1,4 mm lange Pads. Das
  Anwendungsbild (S. 6) zeigt 10 µF + 100 nF, der Windkopf-Schaltplan hat
  1 µF + 100 nF; bei einem Nachbau auf 10 µF gehen.
- **74LVC2G17:** SOT-363: 1 1A, 2 GND, 3 2A, 4 2Y, 5 VCC, 6 1Y (S. 3).
- **PRTR5V0U2X:** 1 GND, 2/3 I/O, 4 VCC, VRWM 5,5 V (S. 2/3); VCC an +3,3 V.
- **74AHCT1G125:** 1 /OE, 2 A, 3 GND, 4 Y, 5 VCC (S. 3); /OE an GND = immer
  aktiv, VIH 2 V (3,3-V-Signal reicht), 100 nF.
- **ULN2003A:** COM an +24 V für induktive Lasten (S. 15), 2,4 V Eingang für
  200 mA (S. 5), 50 V Ausgang; freie Eingänge an GND.
- **CPC1019N:** 60 V, 750 mA DC / 1 A AC Spitze, 3 A für 10 ms; LED mit 330 Ω
  ≈ 6 mA (Datenblatt: max. 2 mA zum Einschalten, über 60 °C mind. 4 mA
  empfohlen, abs. max. 50 mA). Footprint `SOP-4_3.8x4.1mm_P2.54mm` (Raster
  2,54 mm wie im Land Pattern, S. 5).
- **DMN6075S:** 60 V, 120 mΩ bei 4,5 V; Pinbelegung SOT-23 aus dem KiCad-Symbol
  (Datenblatt bei Diodes aus der Cloud nicht abrufbar).
- **SHT45-AD1F:** Pins 1 SDA, 2 SCL, 3 VDD, 4 VSS (S. 17), Adresse 0x44,
  Footprint ohne Mittelpad (Datenblatt rät vom Verlöten des Die-Pads ab, sonst
  arbeitet die Heizung nicht richtig, S. 16), kein Kupfer unter dem Sensor
  außer den Pads – auf dem Sensorkopf eingehalten. Pull-ups 4,7 kΩ ≥ 390 Ω,
  Heizung in ESPHome mit 1 % Tastgrad (max. 10 %).
- **SMT50:** braun +V, weiß GND, grün Temperatur, gelb Feuchte; 3,3–30 V,
  2,7 mA, 10 kΩ Ausgangswiderstand, 300 ms; Formeln wie in der YAML.
- **Micro-Fit 3.0:** Footprints 43045-0x00 gelten laut KiCad-Bibliothek auch
  für die Ausführungen 43045-0x0x (nur andere Oberfläche).

## Offen / zu beachten

- **SHT4x-Pads:** Footprint aus der KiCad-Bibliothek (0,5 × 0,3 mm, Raster
  0,8 mm); die Maße der Landing-Pattern-Zeichnung (S. 16) sind nicht als Text
  lesbar.
- **TVS SMBJ5.0CA:** klemmt Spitzen erst bei gut 9 V, der AP7361C verträgt am
  Eingang höchstens 6,5 V. Gilt nur für Störspitzen vom kurzen Kabel im
  Verteiler; eine TVS mit niedrigerer Klemmspannung gibt es in dieser Klasse
  nicht.
- **AP7361C Ausgangs-ESR:** Das Datenblatt nennt 10–300 mΩ (S. 10); reine
  Keramik-C liegen eher darunter. Läuft so beim Badheizkörper ohne Probleme.
- **LMR16006 Ausgang:** Datenblatt rechnet mit 10 µF, hier liegen 22 µF und
  10 µF, über das Kabel zusätzlich 47 µF und 10 µF auf der Hauptplatine. Bei der
  Inbetriebnahme die 5 V bei Lastsprüngen (WLAN) einmal mit dem Oszilloskop ansehen.
- **TCA9539** (SCPS202C): Pinbelegung TSSOP-24, Adressen 0x74–0x77 über A1/A0
  und `/RESET` mit Pull-up stimmen; nach dem Reset sind alle Pins Eingänge
  (hochohmig, ohne Pull-ups). Eingänge vertragen unabhängig von VCC bis 5,5 V
  (Endlagen höchstens 4,4 V) und gelten ab 0,7 × VCC = 2,3 V als high. Je Ausgang
  sind bis 85 °C Sperrschicht 18 mA nach GND erlaubt, gebraucht werden ca. 6 mA. SCL und
  SDA höchstens VCC: Die Pull-ups liegen an 3,3 V.
- **Schraubdome:** Welche Diagonale passt, am Gehäuse prüfen; die beiden
  anderen Löcher bleiben frei.
