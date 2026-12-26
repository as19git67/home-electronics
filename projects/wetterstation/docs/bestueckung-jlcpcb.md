# Bestückung bei JLCPCB (Wetterstation und Gartenbewässerung)

Die LCSC-Nummern stehen in `wetterstation.py` (Tabelle `LCSC`, Schlüssel Wert +
Footprint) und landen über den Schaltplan im Feld `LCSC` jedes Bauteils. Teile,
die nur in der Variante „Bewaesserung“ einen anderen Wert haben (D1 SMBJ28CA),
tragen ihre Nummer in `VARIANTS`. Die CI erzeugt daraus je Variante
`bom.csv` und `positions.csv` mit den Drehkorrekturen des Fabrication Toolkits
(`varianten/<Variante>/fabrication-toolkit/`).
Gesucht am 14.12.2026 über lcsc.com. Lagerbestand und Basic/Extended ändern sich
laufend: vor der Bestellung in der JLCPCB-Vorschau prüfen.

Stand 22.12.2026 (JLCPCB-Katalog).

## Bestellen: eine Bestellung mit „Kombi“

Für je eine Platine Wetterstation und Bewässerung reicht **eine** Bestellung:
BOM und Positionsdatei aus `varianten/Kombi/fabrication-toolkit/`, 2 Stück
bestückt, PCBA-Typ **Standard** (U3 ESP32-WROOM-32UE-N4 und U5 BMP388 sind bei
JLCPCB „Standard Only“, geprüft am 23.12.2026).

„Kombi“ bestückt alles außer dem, was auf der jeweils anderen Platine stören
würde. Entlötet wird nichts. Nach der Lieferung von Hand:

| Platine | Zusätzlich löten |
| --- | --- |
| Wetterstation | R1 (0 Ω, 1206), D1 (SMBJ5.0CA), R16 und R17 (2,2 kΩ, 0603) |
| Bewässerung | U1 (LMR16006YQ5DDCRQ1), D1 (SMBJ28CA), R27 und R28 (330 Ω, 0603), R32 und R33 (680 Ω, 0603) |

Dazu auf beiden die Handlötteile unten (F1 auf der Wetterstation 1 A, auf der
Bewässerung 3 A). Platinen gleich beschriften.

- R27, R28, R32, R33 gehören **nicht** auf die Wetterstation: Sie hängen am
  I²C-Bus B zum Windkopf.
- R16, R17 gehören **nicht** auf die Bewässerung: Ihre Pull-ups können Ventil 3
  und 4 beim Booten ansteuern.

Die Listen der Varianten „Wetterstation“ und „Bewaesserung“ bleiben für
Einzelbestellungen.

## Durchsteckteile: immer selbst löten

Molex-Buchsen, Stiftleisten, Klemmen und Befestigungslöcher haben keine
LCSC-Nummer und sind als „nicht in Stückliste“ und „nicht in Positionsdateien“
markiert (`HANDLOETEN` in `wetterstation.py`). Sie fehlen damit in `bom.csv` und
`positions.csv`. Die CI legt je Platine bzw. Variante eine Liste
`…-handloeten.csv` dazu. Bestellnummern:
[docs/durchsteckteile-digikey.md](../../../docs/durchsteckteile-digikey.md),
Kabelseite [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).

## SMD-Teile zum Selberlöten (Hauptplatine)

Extended-Teile, die je Platine nur einmal vorkommen und sich gut von Hand löten
lassen, bestückt JLCPCB nicht (`HAND_SMD` in `wetterstation.py`). Sie werden wie
die Durchsteckteile behandelt und stehen in `…-handloeten.csv`.

| Ref | Teil | Bauform | Herstellernummer | Wetterstation | Bewässerung |
| --- | --- | --- | --- | --- | --- |
| F1 | Sicherung 1 A bzw. 3 A | 1206 | Littelfuse 0466001.NRHF bzw. 0466003.NRHF | 1 A | 3 A |
| F4 | PTC 200 mA | 1206 | Littelfuse 1206L020YR | ja | ja |
| F5 | PTC 50 mA | 1206 | Littelfuse 1206L005/60WR | – | ja |
| F7 | Sicherung 2 A träge | 1206 | Littelfuse 0437002.WR | – | ja |
| R22 | 120 Ω 0,1 % | 1206 | Yageo RT1206BRD07120RL | ja | ja |
| U2 | LDO 3,3 V | SOT-223 | Diodes AP7361C-33E-13 | ja | ja |

MOSFET DMN6075S (Q1, Q2, C155242) und Gate-Treiber 74AHCT1G125 (U8, U13, C12494)
kommen seit dem zweiten 24-V-Ausgang zweimal je Platine vor und werden deshalb
von JLCPCB bestückt (geprüft am 25.12.2026: beide Extended, 35 186 bzw. 1 663 Stück
auf Lager).

## SMD ohne LCSC-Nummer

| Platine | Ref | Teil | Grund |
| --- | --- | --- | --- |
| Sensorkopf | U1 | SHT45-AD1F | bei LCSC nicht geführt (Sensirion-Distributor) |

## Sensorkopf: Klima und Licht

Standard ist „Klima“ (U1, C1), die Variante „Licht“ bestückt stattdessen U2
VEML7700 (C1850416), C2 100 nF (C14663) und C3 10 µF (C15850). Die CI legt beide
Listen unter `sensorkopf/varianten/` ab. Für eine einzelne Lichtplatine lohnt keine
eigene Bestellung: eine unbestückt gelieferte Platine nehmen und U2, C2, C3 von
Hand löten (alle Pads liegen offen). Punkt neben U2 = Pin 1 (SCL). Vorher
an der aufgedruckten Linie kürzen (docs/lamellengehaeuse.md).

## Basic/Preferred und Ersatzteile

Ohne Zusatzgebühr (Basic bzw. Preferred Extended): 0 Ω 1206 C17888, 10 µF 50 V
C13585 und 47 µF 10 V C96123 (beide Bauform 1206 auf den 1210-Pads), TVS
SMBJ5.0CA C19077559 und SMBJ28CA C19077583, Status-LED D4 als 0805 KT-0805G
C2297, Ferrit GZ1608D601TF C1002 (600 Ω), TVS H5VHD3BC C20615804 am
4–20-mA-Eingang (PESD5V0S1BA war nicht lieferbar).

Wegen fehlenden Lagerbestands ersetzt: BMP390 durch den pingleichen BMP388
C779278 (ESPHome `bmp3xx_i2c` kann beide), Shunt R22 120 Ω 0,1 % 2512 durch
1206 Yageo RT1206BRD07120RL C870389 (250 mW; bei 22 mA sind es 58 mW). Ein
dauerhafter Kurzschluss der Schleife belastet ihn mit bis zu 4,8 W, bis die
PTC F5 auslöst, das kann ihn beschädigen.

Extended bleiben mangels Basic-/Preferred-Teil: die übrigen Sicherungen und PTCs,
74LVC2G17, PRTR5V0U2X sowie die ICs, die Spule und die meisten Dioden der
Bewässerung.

## Hinweise zu einzelnen Nummern

- CPC1019N: C1854946 ist die Rollenausführung CPC1019NTR.
- LMR16006: C962072 ist LMR16006YQ5DDCRQ1 (fest 5 V).
- Sicherungen 1206 von Littelfuse: 1 A 0466001.NRHF (63 V), 3 A 0466003.NRHF
  (32 V, reicht für 24 V DC). PTCs: 50 mA 1206L005/60WR und 100 mA
  1206L010/60WR (60 V), 200 mA 1206L020YR (24 V, liegt an 5 V).

## Ventilerweiterung

Gleiche Tabelle `LCSC` wie die Hauptplatine; neu dazu: TCA9554PWR C477924
(Extended), 1k C21190, LEDs „grün AC5–AC8“, „grün Auf“, „grün Zu“ C2297.
Für den Motorkugelhahn: 1k8 C4177 (Basic), SMBJ28CA C19077583, SS34 C8678,
1 A flink C151135, H5VHD3BC C20615804. Die Platine wird getrennt bestellt
(eigene Gerber und JLCPCB-Listen im CI-Artefakt unter `ventilerweiterung/`).

## Platine aktualisieren ohne neues Routing

Nach einer Änderung der Tabelle:

    uv run --frozen wetterstation.py
    kicad-cli sch upgrade --force kicad/wetterstation.kicad_sch
    kicad-cli sch export netlist -o /tmp/w.net kicad/wetterstation.kicad_sch
    python3 tools/sync_fields.py /tmp/w.net kicad/wetterstation.kicad_pcb

`sync_fields.py` (KiCad-Python) ändert nur die LCSC-Felder der Footprints,
auch die der Bestückungsvarianten. `make_board.py` übernimmt sie bei einem
Neuaufbau ohnehin.
