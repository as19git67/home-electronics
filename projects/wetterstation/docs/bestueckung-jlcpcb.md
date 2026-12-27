# Bestückung bei JLCPCB (Wetterstation und Gartenbewässerung)

Die LCSC-Nummern stehen in `wetterstation.py` (Tabelle `LCSC`, Schlüssel Wert +
Footprint) und landen über den Schaltplan im Feld `LCSC` jedes Bauteils. Die CI
erzeugt daraus je Platine `bom.csv` und `positions.csv` mit den Drehkorrekturen
des Fabrication Toolkits (`<Platine>/fabrication-toolkit/`).
Gesucht am 14.12.2026 über lcsc.com. Lagerbestand und Basic/Extended ändern sich
laufend: vor der Bestellung in der JLCPCB-Vorschau prüfen.

Stand 22.12.2026 (JLCPCB-Katalog), neue Teile der Bewässerungsplatine 26.12.2026.

## Bestellen: zwei Platinen, keine Varianten

| Platine | für | PCBA-Typ |
| --- | --- | --- |
| `wetterstation` (Hauptplatine) | Wetterstation und Bewässerung, gleich bestückt: für je ein Gerät 2 Stück | **Standard** (U2 ESP32-WROOM-32UE-N4 und U4 BMP388 sind „Standard Only“, geprüft am 23.12.2026) |
| `ventilerweiterung` (Bewässerungsplatine) | nur Bewässerung | in der Vorschau prüfen |

Unterschied beim Löten von Hand: Bei der Bewässerung **J1 der Hauptplatine
weglassen** ([Grund](verwechslungsschutz.md)), J4 bis J7 nur nach Bedarf.

## Durchsteckteile: immer selbst löten

Molex-Buchsen, Stiftleisten, Klemmen und Befestigungslöcher haben keine
LCSC-Nummer und sind als „nicht in Stückliste“ und „nicht in Positionsdateien“
markiert (`HANDLOETEN` in `wetterstation.py`). Sie fehlen damit in `bom.csv` und
`positions.csv`. Die CI legt je Platine eine Liste
`…-handloeten.csv` dazu. Bestellnummern:
[docs/durchsteckteile-digikey.md](../../../docs/durchsteckteile-digikey.md),
Kabelseite [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).

## SMD-Teile zum Selberlöten

Extended-Teile, die je Platine nur einmal vorkommen und sich gut von Hand löten
lassen, bestückt JLCPCB nicht (`HAND_SMD` und `HAND_SMD_ERW` in
`wetterstation.py`). Sie werden wie die Durchsteckteile behandelt und stehen in
`…-handloeten.csv`.

| Platine | Ref | Teil | Bauform | Herstellernummer |
| --- | --- | --- | --- | --- |
| Hauptplatine | F1 | Sicherung 1 A | 1206 | Littelfuse 0466001.NRHF |
| Hauptplatine | F4 | PTC 200 mA | 1206 | Littelfuse 1206L020YR |
| Hauptplatine | U1 | LDO 3,3 V | SOT-223 | Diodes AP7361C-33E-13 |
| Bewässerung | F1 | Sicherung 3 A | 1206 | Littelfuse 0466003.NRHF |
| Bewässerung | F12 | Sicherung 1 A | 1206 | Littelfuse 0466001.NRHF |
| Bewässerung | F14 | PTC 50 mA | 1206 | Littelfuse 1206L005/60WR |
| Bewässerung | R42 | 120 Ω 0,1 % | 1206 | Yageo RT1206BRD07120RL |
| Bewässerung | U2 | LDO 3,3 V | SOT-223 | Diodes AP7361C-33E-13 |

## SMD ohne LCSC-Nummer

| Platine | Ref | Teil | Grund |
| --- | --- | --- | --- |
| Sensorkopf | U1 | SHT45-AD1F | bei LCSC nicht geführt (Sensirion-Distributor) |

## Sensorkopf: Klima, Licht und Komplett

Standard ist „Klima“ (U1, C1), die Variante „Licht“ bestückt stattdessen U2
VEML7700 (C1850416), C2 100 nF (C14663) und C3 10 µF (C15850), „Komplett“ bestückt
alle fünf Teile. Den SHT45 kann JLCPCB nicht aus dem LCSC-Lager bestücken, er bleibt
auch dort zum Selbstlöten. Die CI legt alle Listen unter `sensorkopf/varianten/` ab. Für eine einzelne Lichtplatine lohnt keine
eigene Bestellung: eine unbestückt gelieferte Platine nehmen und U2, C2, C3 von
Hand löten (alle Pads liegen offen). Punkt neben U2 = Pin 1 (SCL). Vorher
an der aufgedruckten Linie kürzen (docs/lamellengehaeuse.md).

## Basic/Preferred und Ersatzteile

Ohne Zusatzgebühr (Basic bzw. Preferred Extended): 10 µF 50 V C13585 und 47 µF
10 V C96123 (beide Bauform 1206 auf den 1210-Pads), TVS SMBJ5.0CA C19077559 und
SMBJ28CA C19077583, LEDs 0805 KT-0805G C2297, Ferrit GZ1608D601TF C1002 (600 Ω),
TVS H5VHD3BC C20615804 (PESD5V0S1BA war nicht lieferbar), AO3400A C20917.

Wegen fehlenden Lagerbestands ersetzt: BMP390 durch den pingleichen BMP388
C779278 (ESPHome `bmp3xx_i2c` kann beide), Shunt R42 (Bewässerungsplatine) 120 Ω 0,1 % 2512 durch
1206 Yageo RT1206BRD07120RL C870389 (250 mW; bei 22 mA sind es 58 mW). Ein
dauerhafter Kurzschluss der Schleife belastet ihn mit bis zu 4,8 W, bis die
PTC F14 auslöst, das kann ihn beschädigen.

Extended bleiben mangels Basic-/Preferred-Teil: die übrigen Sicherungen und PTCs,
74LVC2G17, PRTR5V0U2X sowie die ICs, die Spule und die meisten Dioden der
Bewässerung.

## Hinweise zu einzelnen Nummern

- CPC1019N: C1854946 ist die Rollenausführung CPC1019NTR.
- LMR16006: C962072 ist LMR16006YQ5DDCRQ1 (fest 5 V).
- Sicherungen 1206 von Littelfuse: 1 A 0466001.NRHF (63 V), 3 A 0466003.NRHF
  (32 V, reicht für 24 V DC). PTCs: 50 mA 1206L005/60WR und 100 mA
  1206L010/60WR (60 V), 200 mA 1206L020YR (24 V, liegt an 5 V).

- TCA9539PWR: C131972 (Extended, 13 234 Stück am 26.12.2026). Nicht durch
  TCA9535/TCA9555 ersetzen: denen fehlt der RESET-Eingang.
- BAT54S: C47546 (Reihenschaltung, nicht BAT54A oder BAT54C).

## Platine aktualisieren ohne neues Routing

Nach einer Änderung der Tabelle:

    uv run --frozen wetterstation.py
    kicad-cli sch upgrade --force kicad/wetterstation.kicad_sch
    kicad-cli sch export netlist -o /tmp/w.net kicad/wetterstation.kicad_sch
    python3 tools/sync_fields.py /tmp/w.net kicad/wetterstation.kicad_pcb

`sync_fields.py` (KiCad-Python) ändert nur die LCSC-Felder der Footprints,
auch die der Bestückungsvarianten (Sensorkopf). `make_board.py` übernimmt sie bei einem
Neuaufbau ohnehin.
