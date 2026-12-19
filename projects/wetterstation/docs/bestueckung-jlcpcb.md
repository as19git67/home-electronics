# Bestückung bei JLCPCB (Wetterstation und Gartenbewässerung)

Die LCSC-Nummern stehen in `wetterstation.py` (Tabelle `LCSC`, Schlüssel Wert +
Footprint) und landen über den Schaltplan im Feld `LCSC` jedes Bauteils. Teile,
die nur in der Variante „Bewaesserung“ einen anderen Wert haben (F1 3 A, D1
SMBJ28CA), tragen ihre Nummer in `VARIANTS`. Die CI erzeugt daraus je Variante
die JLCPCB-Stückliste und die Bestückdaten (`varianten/<Variante>/`).
Gesucht am 14.12.2026 über lcsc.com. Lagerbestand und Basic/Extended ändern sich
laufend: vor der Bestellung in der JLCPCB-Vorschau prüfen.

Stand Hauptplatine: alle Teile außer den unten genannten, in beiden Varianten
(Wetterstation 59 von 65 Bauteilen, Bewässerung 87 von 93).

## Ohne LCSC-Nummer (selbst besorgen und von Hand löten)

| Platine | Ref | Teil | Grund |
| --- | --- | --- | --- |
| Hauptplatine | J2, J3 | Stiftleisten 1x06, 1x04 (Programmierung) | bei Bedarf bestücken |
| Hauptplatine | R22 | Shunt 120 Ω 0,1 % 2512 (4–20 mA) | bei LCSC nur ohne Lagerbestand (Vishay M55342/Y4027) |
| Hauptplatine | H1–H4 | Bohrungen M3 | kein Bauteil |
| Sensorkopf | U1 | SHT45-AD1F | bei LCSC nicht geführt (Sensirion-Distributor) |
| Sensorkopf | J1 | Lötpunkte zum Kabel | nur Pads |
| Windkopf | J1 | Phoenix PT 1,5/4-3,5-H | nicht gesucht: Windkopf wird nicht gefertigt (VEML7700 sitzt schon im Windrad) |

## Hinweise zu einzelnen Nummern

- Micro-Fit-Buchsen (THT, liegend, Gold) haben LCSC-Nummern: 43650-0202
  C17257630 (J1), 43045-0202 C587558, 43045-0402 C587568, 43045-0602 C587577,
  43045-0802 C505074 (auch J9). Ohne LCSC-Nummer (lcsc.com ist aus der
  Cloud gesperrt, noch nicht gesucht): 43650-0302 (J15, 1×3) und
  43650-0402 (J7, 1×4). Bestand bei LCSC teils klein (43650-0202 und 43045-0202
  unter 100 Stück). Bestückung bei JLCPCB nur als THT-Lötung; wer sie selbst
  lötet, wählt sie in der Vorschau ab. Kabelseite siehe
  [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).
- BMP390 (C5124834) gibt es bei LCSC nur über Fremdlieferanten, ca. 18–20 $
  je Stück und mit Lieferzeit. Ggf. selbst einlöten (LGA, Heißluft).
- CPC1019N: C1854946 ist die Rollenausführung CPC1019NTR.
- LMR16006: C962072 ist LMR16006YQ5DDCRQ1 (fest 5 V).
- Sicherungen 1206 von Littelfuse: 1 A 0466001.NRHF (63 V), 3 A 0466003.NRHF
  (32 V, reicht für 24 V DC). PTCs: 50 mA 1206L005/60WR und 100 mA
  1206L010/60WR (60 V), 200 mA 1206L020YR (24 V, liegt an 5 V).
- Für die Zustands-LEDs und AC-Sicherungen aus PR #43 stehen die Nummern schon
  in der Tabelle (680 Ω C23228, LED grün 0805 KT-0805G C2297, 2 A träge
  0437002.WR C99538, 0,5 A flink 0466.500NRHF C151133). Sie greifen, sobald
  PR #43 gemergt und der Schaltplan neu erzeugt ist.

## Ventilerweiterung

Gleiche Tabelle `LCSC` wie die Hauptplatine; neu dazu: TCA9554PWR C477924
(Extended), 1k C21190, LEDs „grün AC5–AC8“ C2297. Ohne Nummer: J2
43650-0302 (wie J15), H1/H2 (Bohrungen). Die Platine wird getrennt bestellt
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
