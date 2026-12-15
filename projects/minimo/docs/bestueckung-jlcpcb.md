# Hauptplatine: Bestückung bei JLCPCB

Die LCSC-Nummern stehen in `hauptplatine.py` (Tabelle `LCSC`, Schlüssel Wert +
Footprint) und landen über den Schaltplan im Feld `LCSC` jedes Bauteils. Die CI
erzeugt daraus die JLCPCB-Stückliste und die Bestückdaten. Gesucht am
14.12.2026 über lcsc.com und jlcpcb.com. Lagerbestand und Basic/Extended
ändern sich laufend: vor der Bestellung in der JLCPCB-Vorschau prüfen.

Stand Hauptplatine: 257 von 272 Teilen mit LCSC-Nummer (L1, U1, U4, L3 geändert, siehe unten).

## Ohne LCSC-Nummer (selbst besorgen und von Hand löten)

| Ref | Teil | Grund |
| --- | --- | --- |
| J1, J6, J7, J8 | Molex Mini-Fit Jr. 39-28-1043 (J1), 39-28-1103 (J6), 39-28-1083 (J7, J8) | bei LCSC nicht gefunden, siehe [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md) |
| J2 | Molex 52807-1610 (Folientastatur) | bei LCSC nicht geführt (DigiKey) |
| J3, J4 | Ladekontakte (Langloch) | kein Bauteil, nur Kupfer |
| J5, J13, J14 | Stiftleisten 1x02, 1x05, 1x07 | bei Bedarf bestücken |
| JP1–JP3 | Lötbrücken Hall 5 V/3,3 V | kein Bauteil |
| BZ1 | Magnetsummer 3,6 V, 12 × 9,5 mm, RM 7,6 | kein passender 3,6-V-Typ gefunden (nur 3 V/5 V) |
| R26 | Shunt 5 mΩ 1 W, Vishay WSK25125L000FEA (Kelvin, 4 Pads) | bei JLCPCB als C1517444 geführt (Bestand prüfen) |

DigiKey-Bestellnummern für alle selbst bestückten Teile: [bestellung-digikey.md](bestellung-digikey.md).

## Änderungen vom 14.12.2026 (Teile nicht lieferbar)

- U1: AP63200WU-7 (C2071868) statt AP63203WU-7. Gleiche Pinbelegung, aber einstellbar:
  R1 196k (C22930), R2 62k (C23221), C 100 pF (C14858), Drossel L1 6,8 µH
  ANR5040T6R8M (C7427137, 5 × 5 mm, größer als das frühere NR-40xx).
- U4: LMR33640DDDA (C1852154, 1 MHz) statt LMR33640ADDA. L3 jetzt 3,3 µH
  (Bourns SRP7028A-3R3M, C913186) statt 6,8 µH, Tabelle 9-2 im TI-Datenblatt.
- Frequenz des 5-V-Wandlers 1 MHz: Erwärmung und Störungen am Prototyp prüfen.
- Platine neu geroutet (0 offen).

## Abweichungen vom Schaltplanwert

- R16 (20 mΩ LVK12): LVK12R020**C**ER, 0,25 % statt 1 %.
- 1 µF 16 V (C31, C46, C61) und 1 µF 10 V X7R (C33, C48, C63): CL10A105KB8NNNC (C15849, 50 V X5R, Basic) statt CL10B105KO8NNNC (Extended).
- 22 µF 16 V 1206 (C26–C29): CL31A226KAHNNNE (C12891, 25 V X5R, Basic).
- 220 µF Elko C30: RVT1C221M0607 (C3342, 16 V statt 10 V, 6,3 × 7,7 mm), weil C59929 nicht lieferbar war.
- 470 µF 35 V (C1, C11): JIERR ERG35V470M10X13, 10 × 13 mm. Höhe unter der
  Schale prüfen.
- Pi-Buchse J9: 2x20-Buchsenleiste 2,54 mm, BOOMELE 2.54-2*20P (C5124634, 8,5 mm hoch; C50982 war nicht lieferbar).
- U2 MP2759A: C3682898 ist **MP2759AGQ-0000-Z**, die gewünschte OTP-Variante
  (4,15 V/Zelle).

## Platine aktualisieren ohne neues Routing

Nach einer Änderung der Tabelle:

    uv run --frozen hauptplatine.py
    kicad-cli sch upgrade --force kicad/hauptplatine_mp2759.kicad_sch
    python3 tools/sync_fields.py out/hauptplatine_mp2759.net kicad/hauptplatine_mp2759.kicad_pcb

`sync_fields.py` (KiCad-Python) ändert nur die LCSC-Felder der Footprints.
`make_board.py` übernimmt sie bei einem Neuaufbau ohnehin.

## Nav-Platine

Tabelle `LCSC` in `navplatine.py`, ergänzt am 14.12.2026: alle Teile außer

| Ref | Teil | Grund |
| --- | --- | --- |
| BT1 | Pufferzelle Seiko MS621FE (mit Lötfahnen) | bei LCSC nicht gefunden |
| J4 | Lötpunkte UART2 | nur Pads |
| H1, H2 | Bohrungen Ø 3,7 mm (Gehäusedome CNMB/2) | kein Bauteil |

U1 ZED-F9P steht mit C5120257 (ZED-F9P-04B) in der Stückliste. Wer ein eigenes Modul
einlötet, wählt U1 in der JLCPCB-Vorschau ab.

Die übrigen 30 Teile haben eine Nummer, darunter die SMA-Kantenbuchse Amphenol 132289 (C3172723) und die Drossel LQG15HS47NJ02D (C97998).
