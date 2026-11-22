# Testplatine – Konzept

Tischaufbau neben dem geöffneten Mäher, verbunden über die Originalstecker
von Akku und Motoren. Ziel: FOC-Ansteuerung der drei BLDC-Motoren mit
Hall-Sensoren erproben und die tatsächlichen Motorströme messen. Die
Schaltung der Motorstufen soll später unverändert auf die Hauptplatine.

Schaltung als Code: [`../testplatine.py`](../testplatine.py)
(`uv run testplatine.py` → ERC und Netzliste). Schaltplan und Layout folgen,
sobald die Steckertypen feststehen.

## Entscheidungen

| Thema | Entscheidung | Grund |
|---|---|---|
| Motorstufe | TI DRV8316CT, 3× | Endstufe mit integrierten FETs (40 V abs. max., 8 A Spitze, 95 mΩ), drei Strommessverstärker eingebaut, kaum Außenbeschaltung |
| Ansteuerung | FOC im Mikrocontroller, 3x-PWM-Modus | leiser und runder als Trapez, Drehmoment (Iq) direkt bekannt → Schlupferkennung möglich |
| Mikrocontroller | STM32G474RET6 (LQFP-64) | 3 Advanced-Timer (TIM1/8/20) für PWM, 4 weitere Timer mit Hall-Interface, 5 ADCs, CORDIC |
| Lader | keiner | Laden extern; Station liefert 28,4 V, Lader erst auf der Hauptplatine |
| Fertigung | Leiterplatte JLCPCB, Bestückung selbst im Reflow-Ofen (Schablone) | QFN braucht ohnehin den Ofen; Passive in 0805, Stecker/Taster/Elko bedrahtet |
| Kommunikation | UART (FT232-Reihenfolge) + SWD | kein USB, um feine Buchsen zu vermeiden |

Verworfen: MCT8316Z (Kommutierung im Chip, nur Trapez, kein Stromausgang),
diskrete Endstufen (über 40 Teile pro Motor), fertige B-G431B-ESC1 (3× ca. 40 €).

## Blöcke

```
Akku 5S ─ Sicherung 10 A ─ P-FET (Verpolschutz) ─┬─ TVS SMBJ22A, Elko 470 µF
                                                 ├─ AP63203WU ─ +3V3 ─ STM32G474
                                                 └─ VM ─ 3× DRV8316CT ─ Motor M1/M2/M3
                                                          └─ Buck 5,0 V ─ Hall-Sensoren
Not-Aus (Taster + Stecker) ─ DRVOFF aller Treiber
```

## Motorstufe (je Motor)

DRV8316CT, Beschaltung nach Datenblatt (SLVSF16):

| Pin | Beschaltung | Wirkung |
|---|---|---|
| VM | 10 µF/50 V (1210) + 100 nF | Motorspannung |
| CP, CPH/CPL | 1 µF CP–VM, 47 nF CPH–CPL | Ladungspumpe |
| AVDD | 1 µF | interne 3,3 V |
| SW_BK, FB_BK | 47 µH, 1 µF | Buck 5,0 V für die Hall-Sensoren |
| MODE | 47 kΩ nach AVDD | Modus 3: 3x PWM, Strommessung aktiv |
| SLEW | offen | 50 V/µs |
| OCP | AGND | 16 A, aktive Entmagnetisierung aus |
| GAIN | M1 an AGND, M2/M3 offen | 0,15 V/A (±11 A) bzw. 0,30 V/A (±5,5 A) |
| VSEL_BK | offen | Buck 5,0 V |
| VREF | +3V3 + 100 nF | Strommessung bidirektional um 1,65 V |
| SOA/B/C | 330 Ω + 22 pF am Mikrocontroller | Tiefpass laut Datenblatt |
| INHx | PWM vom Timer | |
| INLx | gemeinsam DRV_EN | Phasen freigeben |
| nSLEEP, DRVOFF | gemeinsam | Schlaf / Not-Aus |
| nFAULT | 5,1 kΩ nach eigenem AVDD, eigener MCU-Pin | Fehler je Treiber |

Hall-Eingänge: Pull-up 4,7 kΩ auf 3,3 V (Open-Collector), dann 1 kΩ + 1 nF.

## Pinbelegung STM32G474RET6

Gegen die ST-Pindatenbank geprüft (alle Timer- und ADC-Funktionen vorhanden).

| Motor | PWM | Hall (Hall-Interface) | Strom SOA/SOB/SOC |
|---|---|---|---|
| M1 Mähmotor | TIM1: PA8, PA9, PA10 | TIM2: PA15, PB3, PB10 | PC0 (ADC1), PC1 (ADC2), PB1 (ADC3) |
| M2 Rad links | TIM8: PB6, PC7, PB9 | TIM3: PB4, PB5, PB0 | PC3 (ADC1), PA7 (ADC2), PB13 (ADC3) |
| M3 Rad rechts | TIM20: PB2, PC2, PC8 | TIM5: PA0, PA1, PA2 | PA3 (ADC1), PA6 (ADC2), PB12 (ADC4) |

| Funktion | Pin |
|---|---|
| Akkuspannung (100k/12k) | PB14 (ADC1_IN5) |
| Akku-NTC (10k Pull-up) | PB15 (ADC2_IN15) |
| Akku-Kennwiderstand (10k Pull-up) | PB11 (ADC1_IN14) |
| DRV_EN / DRV_nSLEEP | PB7 / PC10 (je 100k nach GND) |
| DRVOFF setzen / lesen | PC11 (über Schottky) / PF0 |
| nFAULT M1/M2/M3 | PC12 / PD2 / PC13 |
| UART zum Pi/Desktop | PC4 (TX), PC5 (RX) |
| SWD | PA13, PA14, NRST |
| BOOT0 | PB8, 10k nach GND |
| LED | PF1 |
| frei (Stiftleiste) | PA4, PA5, PA11, PA12, PC6, PC9 |

Nach einem Reset sind alle Treiber sicher aus: nSLEEP und DRV_EN werden
über 100k auf Low gezogen, solange die Firmware sie nicht setzt.

## Stecker

Motor- und Akkustecker: **Molex Mini-Fit Jr. (4,2 mm)**, am Original
bestätigt (Gegenstecker passt). Die Pins entsprechen dem KiCad-Footprint
5566-xxA; umgerechnet aus der Kabelansicht (Rastnase oben), siehe
[`../kontur.py`](../kontur.py) und [`kontur_1zu1.pdf`](kontur_1zu1.pdf).

| Stecker | Pins |
|---|---|
| Rad (8-polig) | 1 grau H1, 2 lila H3, 3 grün H2, 4 rot +5 V, 5 gelb U, 6 weiß V, 7 blau W, 8 schwarz GND |
| Mähmotor (10-polig) | 1 schwarz GND, 2 blau W, 3 weiß V, 4 gelb U, 5 rot +5 V, 6 lila H3, 7 grün H2, 8 grau H1, 9/10 frei |
| Akku (4-polig) | 1 gelb A Kennung 3,9 kΩ, 2 rot +, 3 gelb B NTC, 4 schwarz − |

Welche Hall-Spur zu welcher Phase gehört, kalibriert die Firmware beim
ersten Lauf.

## Umfang

123 Bauteile, davon 56 Kondensatoren und 43 Widerstände (0805), 3× VQFN-40,
1× LQFP-64, 1× TSOT-23-6, sonst SOD-123, SMB, DPAK und bedrahtete Teile.

## Offene Punkte vor dem Layout

- [x] Motorstecker: Mini-Fit Jr. bestätigt
- [x] Akkustecker: Mini-Fit Jr. 2×2, Belegung erfasst (Gegenprobe der beiden Gelben offen)
- [ ] Footprint `Texas_RGF0040E_VQFN-40…` gegen die TI-Gehäusezeichnung prüfen (Landmuster, Thermal-Pad)
- [ ] LCSC-Nummern ergänzen
- [ ] Lagenzahl festlegen (4 Lagen empfohlen: durchgehende Massefläche unter den Treibern)
- [ ] Schaltplan-Platzierung für `tools/kicad_schematic.py`, dann `ci.conf`
