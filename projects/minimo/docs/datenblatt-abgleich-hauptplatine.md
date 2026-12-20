# Hauptplatine: Abgleich mit den Datenblättern

Stand 04.12.2026. Geprüft wurden Beschaltung, Bauteilwerte und Layoutregeln der
Hauptplatine (`kicad/hauptplatine_mp2759.*`) gegen die Herstellerunterlagen.
Die Datenblätter liegen nicht im Repo, nur die Links:

| Baustein | Unterlage |
|---|---|
| MP2759A (Lader) | [MPS Datenblatt Rev. 1.0](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MP2759AGQ/document_id/9670/) |
| LMR33640 (5 V) | [TI SNVSB99C](https://www.ti.com/lit/ds/symlink/lmr33640.pdf) |
| DRV8316 (Motoren) | [TI SLVSF16B](https://www.ti.com/lit/ds/symlink/drv8316.pdf) |
| STM32G474 | [ST AN5093](https://www.st.com/resource/en/application_note/an5093-getting-started-with-stm32g4-series-hardware-development-boards-stmicroelectronics.pdf), [DS12288](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf) |
| INA181, USBLC6-2, LSM6DS3TR-C | Herstellerdatenblätter (TI, ST) |
| AP63203 (3,3 V) | [Diodes DS41326 Rev. 3-2](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf) |
| MAX98357A (Sprachausgabe, ergänzt 09.12.2026) | [Analog Devices MAX98357A/B](https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf), Auslegung in [sprachausgabe.md](sprachausgabe.md) |

## Geändert

| Stelle | vorher | jetzt | Grund (Datenblatt) |
|---|---|---|---|
| MP2759A VLIM | 182k/10k = 23,0 V | 68k/3,6k = 23,9 V (bis 18.12.: 187k/10k = 23,6 V) | VIN_MIN muss über V_BATT + V_HDRM liegen, 20,75 V + 2,4 V (max.) = 23,15 V (S. 7, 19) |
| MP2759A NTC-Ersatzteiler | 10k/10k = 50 % | 10k/13k = 57 % | 50 % liegt nur 2 % über VWARM (48 %); 57 % mittig zwischen VWARM und VCOOL (66 %) (S. 8) |
| LMR33640 Spule | Isat > 6 A | Isat ≥ 7 A | Isat mindestens Strombegrenzung High-Side, max. 6,2 A (S. 6, 20) |
| LMR33640 Ausgang | 3 × 22 µF 10 V | 4 × 22 µF 16 V | Tabelle 9-2: 5 V / 400 kHz 4 × 22 µF, mind. 16 V (S. 19, 21) |
| LMR33640 Eingang HF | 100 nF | 220 nF | Tabelle 9-2 (S. 19) |
| DRV8316 VREF | an +3V3 | an AVDD des Treibers | VREF 2,8 V … AVDD; AVDD kann 3,1 V sein (Tab. 7.3, 7.5) |
| DRV8316 C_BK | 1 µF | 22 µF 10 V | alle Buck-Kennwerte gelten mit C_BK = 22 µF (Tab. 7.5) |
| DRV8316 C_FLY | 47 nF 50 V | 47 nF 100 V | Nennspannung ≥ 2 × Pinspannung, CPH bis etwa VM + 5 V (Tab. 8-1) |
| DRV8316 VM | 1 × 100 nF | 3 × 100 nF | je VM-Pin 100 nF (Tab. 6-1) |
| DRV8316 AVDD | 1 µF | 1 µF 10 V X7R | ≥ 6,3 V, X5R/X7R (Tab. 8-1) |
| STM32 VBAT | ohne eigenen C | 100 nF | AN5093 S. 8 |
| STM32 VDDA/VREF+ | direkt an +3V3 | Ferritperle, eigenes Netz +3V3A | ADCs messen die Motorströme; AN5093 S. 28, 31 |
| USBLC6 VBUS | ohne C | 100 nF | Datenblatt USBLC6 |
| INA181 Abblock-C | 36 mm vom IC | direkt am IC | Abblockung am Pin |
| 3,3-V-Wandler Spule | 6,8 µH | 6,8 µH, Isat ≥ 2,7 A | seit 14.12.2026 AP63200WU (500 kHz) mit Teiler 196k/62k und 100 pF statt AP63203 (nicht lieferbar); Tabelle 1: 6,8 µH |
| Motorphasen | 0,4 mm | 0,8 mm (Netzklasse Motor) | 0,4 mm auf 35 µm trägt etwa 1,5 A |
| Akku, 5 V (Netzklasse Leistung) | 1,0 mm | 1,5 mm | Summenstrom Motoren, 5 V / 4 A |

## Geprüft und in Ordnung

- **MP2759A:** CELL 165k (5S), ISET 82k (1,17 A), ILIM 91k (0,88 A), VCC 1 µF,
  BST 100 nF, PMID 2,2 µF 50 V (kein weiterer C an PMID), IN 1 µF + 47 µF Elko,
  B240A von IN nach PMID, Spule 10 µH / Isat > 5 A wie Referenz, RSNS mit Kelvin.
  BATT: für 5S verlangt das Datenblatt TVS oder ≥ 47 µF – vorhanden sind der
  470-µF-Elko an VBAT und die TVS am Akku. Dock-TVS SMBJ28CA klemmt unter 45 V
  (abs. max.), die vom Datenblatt genannte SMAJ33A würde höher klemmen.
- **LMR33640:** FB 91k/22k = 5,14 V, BOOT 100 nF, VCC 1 µF, EN-Teiler,
  Eingang 2 × 10 µF 50 V, 8 Vias im Thermal-Pad.
- **DRV8316:** CP 1 µF 16 V, VM 10 µF 50 V, MODE 47k an AVDD (3x PWM),
  OCP an GND (16 A), GAIN, SLEW offen (50 V/µs), VSEL_BK offen (5,0 V), 47 µH,
  nFAULT 5,1k an AVDD, SOx 330 Ω + 22 pF (nur kapazitive Last erlaubt).
- **AP63200 (3,3 V):** VIN 3,8–32 V (Akku bis 21 V), EN bis 35 V, Eingang 10 µF 50 V + 100 nF,
  Ausgang 2 × 22 µF, BST 100 nF, Teiler 160k/51k = 3,31 V, 100 pF parallel zu 160k (Tabelle 1).
- **STM32G474:** 5 × 100 nF an VDD, 4,7 µF Bulk (AN5093 Tabelle 9), VDDA 1 µF +
  100 nF, NRST 100 nF, BOOT0 10k nach GND.

## Offen / zu beachten

- **MP2759A Ladeschluss:** 4,15 V oder 4,1 V je Zelle hängt an der OTP-Variante –
  beim Bestellen mit MPS klären.
- **MP2759A Spulenrippel:** 10 µH ergibt 64–83 % Rippel statt 30–40 %; die
  Referenzschaltung des Datenblatts hat denselben Wert, daher beibehalten.
- **DRV8316 Thermik:** R_thJA 25,7 K/W, Abschätzung etwa 4 A Dauerstrom je Phase
  ohne Schaltverluste. Die Layoutkapitel des Datenblatts (S. 83–85) waren
  nicht lesbar.
- **Leiterbreiten:** Bei Motorströmen über 2–3 A Dauer 70 µm Außenkupfer bestellen
  (empfiehlt auch das AP63203-Datenblatt für die Wärmeabfuhr, S. 15).
- **INA181 REF** hängt an einem 10k/10k-Teiler; der Nullpunkt wird in der
  Firmware abgeglichen.

## Layoutvorgaben der Hersteller (Stand 20.12.2026)

`tools/layout_check.py kicad/hauptplatine_mp2759.kicad_pcb` misst sie an der fertigen
Platine (Pad-zu-Pad). Quellen: TI LMR33640 Kap. 11.1, Diodes DS41326 S. 15 (AP63200),
MPS MP2759A „PCB Layout Guidelines“.

| Vorgabe | Umsetzung | Messung |
| --- | --- | --- |
| LMR33640: Eingangs-C so nah wie möglich an VIN/GND | fester Baustein (Abb. 10-2), CHF direkt an Pin 2, VIN-Fläche | 2,2 mm (C24) / 4,9 mm (C22) |
| LMR33640: CBOOT nah, kurze breite Bahnen zu BOOT und SW | fester Baustein, 0,4-mm-Bahn zu BOOT, SW-Fläche | 1,9 mm |
| LMR33640: FB-Teiler nah am Pin, VOUT-Zweig weg vom SW-Knoten | fester Baustein, RFBB/RFBT unter FB (SW liegt oben) | 1,6 / 2,3 mm |
| LMR33640: SW kurz und breit, kleine Fläche | SW-Fläche Pin 8 → L3/CBOOT | ohne Via |
| LMR33640: GND-Heatsink, viele GND-Vias, Thermal-Pad | GND-Flächen F.Cu + 19 Vias + GND-Fläche B.Cu | siehe `bestueckung-jlcpcb.md` |
| AP63200: VIN-Kondensatoren nah am Pin | fester Baustein (Abb. 25), VIN-Fläche | 1,7 mm (C4) / 4,5 mm (C3) |
| AP63200: Rückkopplungsteile nah an FB | fester Baustein, R3 über, R2/C2 links neben FB | 1,7 / 2,4 / 3,7 mm |
| AP63200: SW nur Oberseite | SW-Fläche Pin 5 → L1/C5 | ohne Via |
| AP63200: GND-Vias an C_IN/C_OUT, GND unter dem IC auf der Unterseite | GND-Fläche F.Cu + 8 Vias + GND-Fläche B.Cu | siehe `bestueckung-jlcpcb.md` |
| MP2759A: PMID-Kondensator nah an PMID/PGND, Bahn der Spulen-Eingangsseite klein | `NEAR` (frühere Durchläufe) | nicht neu geprüft |
| GND-Lage | In1 durchgehend | nicht geprüft |

## DRV8316 Layout (TI SLVSF16B, [Kap. 11, S. 83–84](https://www.ti.com/lit/ds/symlink/drv8316.pdf))

Seiten am 15.12.2026 bereitgestellt. Messung je Treiber (U5, U6, U7 gleich):

| Vorgabe TI | Platine | Bewertung |
| --- | --- | --- |
| Bulk-C so nah wie möglich, Bahnen so breit wie möglich, viele Vias | 10 µF 6,4 mm vom VM-Pad, 100 nF 4,0 / 4,8 / 6,2 mm; Bahnen am Pin 0,25–0,3 mm, ein Via je VM-Pin (VBAT-Fläche liegt auf In2) | zu weit und zu schmal, Abweichung |
| CP-, AVDD-, VREF-C keramisch, dicht am Pin | CP 2,7 mm, C_FLY 2,3 mm, AVDD 2,0 mm, 100 nF AVDD 1,6 mm | erfüllt |
| Ausgänge breit | 0,6–0,8 mm (nur am Pad 0,25 mm) | erfüllt |
| PGND/AGND trennen, Thermal-Pad an AGND, Verbindung über Net-Tie oder breiten Widerstand | eine gemeinsame GND-Fläche, Thermal-Pad und alle GND-Pins daran | nicht umgesetzt |
| Thermal-Pad oben an GND-Fläche, mehrere Vias zur unteren GND-Fläche | Pad an GND, aber nur etwa 1 Via im Padbereich | Abweichung (Thermik) |
| SW_BUCK und FB_BUCK durch GND trennen, FB_BUCK so breit wie möglich | Ausgangsnetz +5V_HALL 0,25–0,4 mm; kleinster Abstand der Bahnen 0,6 mm, GND dazwischen nicht geprüft | Abweichung |

Folgerung: Bei den Motorströmen (etwa 1–3 A je Kanal) ist das voraussichtlich tragbar, die
Thermik am Thermal-Pad und die Zuleitung VM sind die Punkte, die man beim ersten Aufbau
messen sollte. Verbesserung wäre ein Via-Feld im Thermal-Pad (Via-in-Pad: bei JLCPCB
verfüllen lassen, sonst Lot-Abfluss) und breitere VM-Bahnen mit mehr Vias.

Nicht umgesetzt oder nicht nachprüfbar:

- **DRV8316:** siehe eigener Abschnitt oben, vom Layoutbeispiel (S. 84) sind nur die Textregeln ausgewertet.
- **Thermik:** 4 × 4 Thermal-Vias unter dem LMR33640-Pad (TI) und 2-oz-Kupfer außen
  wurden nicht geprüft. 70 µm Kupfer ist als offener Punkt vermerkt.
- Der Boot-Kondensator C25 hängt mit 2 Vias über die Unterseite an SW: der
  Router fand an der Oberseite keinen Weg.
