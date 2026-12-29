# Minimo: Teile zum Selbstbestücken (DigiKey)

Alles, was bei der JLCPCB-Bestellung nicht bestückt wird (siehe
[bestueckung-jlcpcb.md](bestueckung-jlcpcb.md)), mit DigiKey-Bestellnummer.
Mengen für **3 Hauptplatinen und 3 Nav-Platinen**, mit kleiner Reserve
(Spalte „je Platine“ × 3, plus Reserve).
Nummern geprüft am 14.12.2026 auf den DigiKey-Produktseiten (die Nummern sind
in allen DigiKey-Ländershops gleich, also auch auf digikey.de). Bestand und
Preise ändern sich: vor der Bestellung im Warenkorb prüfen.

## Hauptplatine

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | je Platine | Menge |
| --- | --- | --- | --- | --- | --- |
| J1 | Mini-Fit Jr. 2x2 stehend (Akku) | Molex 0039281043 | WM3801-ND | 1 | 4 |
| J7, J8 | Mini-Fit Jr. 2x4 stehend (Räder) | Molex 0039281083 | WM3803-ND | 2 | 7 |
| J6 | Mini-Fit Jr. 2x5 stehend (Mähmotor) | Molex 0039281103 | WM3804-ND | 1 | 4 |
| J2 | Folienbuchse 16-pol. 1,0 mm, liegend THT | Molex 0528071610 | WM11039-ND | 1 | 4 |
| F1 | Sicherungshalter Mini-Flachsicherung (ATM) | Keystone 3568 | 36-3568-ND | 1 | 4 |
| C1, C12 | Elko 470 µF 35 V, 10 × 12,5 mm, RM 5 mm, 105 °C/2000 h | Rubycon 35PX470MEFC10X12.5 | 1189-1280-ND | 2 | 7 |
| (F1) | Mini-Flachsicherung 10 A, 32 V | Littelfuse 0297010.WXNV | F991-ND | 1 | 6 |
| J5, J13, J14 | Stiftleiste 1x40, 2,54 mm, zum Abbrechen (1x2 + 1x5 + 1x7 je Platine) | Sullins PRPC040SAAN-RC | S1011EC-40-ND | 14 Pins | 2 |
| BZ1 | Magnetsummer 12 mm, 3,5 V (3–5 V), fremderregt | Same Sky CEM-1203(42) | 102-1153-ND | 1 | 4 |
| J9 | Buchsenleiste 2x20, 2,54 mm, 8,5 mm hoch (Pi) | Sullins PPPC202LFBN-RC | S7123-ND | 1 | 4 |
| J10 | Micro-Fit 3.0 2x3 stehend, Zinn (Nav-Kabel) | Molex 0430450612 | WM1791-ND | 1 | 4 |
| J15 | JST PH 1x2 stehend (Lautsprecher) | JST B2B-PH-K-S(LF)(SN) | 455-1704-ND | 1 | 4 |
| F2 | Polyfuse 0,5 A, 1206 (Nav-Versorgung) | Bourns MF-NSMF050-2 | MF-NSMF050-2CT-ND | 1 | 5 |
| (J15) | Kabelgehäuse JST PH 1x2 (Lautsprecherkabel) | JST PHR-2 | 455-1165-ND | 1 | 4 |
| (J15) | Crimpkontakte JST PH, 24–30 AWG | JST SPH-002T-P0.5S | 455-1127-1-ND | 2 | 10 |

J11 (Regensensor) bleibt unbestückt, der minimo hat keinen Regensensor. Wer ihn
doch nutzt: wie J15 (455-1704-ND).
Das Kabel J10 → Nav-Platine (an beiden Enden Gehäuse 43025-0600, Zinnkontakte 43030-0007, 1:1)
steht in [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).

Die Mini-Fit-Buchsen haben kein Gegenstück: Darauf kommen die Originalkabel
des Mähers. J3/J4 (Ladekontakte) und JP1–JP3 sind nur Kupfer.

## Nav-Platine

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | je Platine | Menge |
| --- | --- | --- | --- | --- | --- |
| J1 | Micro-Fit 3.0 2x3 stehend, Zinn (Host-Kabel) | Molex 0430450612 | WM1791-ND | 1 | 4 |
| BT1 | Pufferzelle 3 V, 5,5 mAh, aufladbar, Lötfahnen | Seiko MS621FE-FL11E | 728-1057-ND | 1 | 4 |

U1 (ZED-F9P-04B) bestückt JLCPCB (C5120257, am 14.12.2026 783 Stück auf Lager);
nur falls nicht: DigiKey 672-ZED-F9P-04BCT-ND. J1 wird
seit 29.12.2026 wie J10 der Hauptplatine von Hand gelötet. Gehäuse und
Crimpkontakte fürs Verbindungskabel stehen in
[docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).

## Offene Punkte

- Ergänzt am 19.12.2026 und auf den DigiKey-Produktseiten belegt: S7123-ND (J9,
  Buchse 8,51 mm), WM1791-ND (J10, seit 21.12.2026 2x3; vorher WM1790-ND 2x2), 455-1704-ND (J15), MF-NSMF050-2CT-ND (F2),
  455-1127-1-ND (SPH-002T-P0.5S; DigiKey zeigt darunter auch SPH-002T-P0.5L und
  SPH-004T-P0.5S an, P0.5S wählen).
- **BT1:** 728-1057-ND ist laut DigiKey die MS621FE-FL11E (Lötfahnen, Tray),
  für Deutschland aber nicht lieferbar (Stand 19.12.2026; Mouser
  628-MS621FE-FL11E ebenfalls 0 Stück). Nicht verwechseln mit 728-1134-ND
  (MS621FE ohne Fahnen, passt nicht auf den Footprint). Ausweichen: Farnell
  4628014 (am 19.12.2026 7 Stück auf Lager; Preisangabe „Packung à 1000“ im
  Warenkorb prüfen). BT1 ist optional: ohne Zelle lädt der BAT54WS V_BCKP im
  Betrieb weiter auf ca. 3 V, der F9P macht dann nach jedem Ausschalten einen
  Kaltstart (erster Fix nach ca. 25–30 s statt wenigen Sekunden).

- **R28** (Akkushunt, früher hier als R26 geführt): bestückt JLCPCB seit
  18.12.2026 als Yageo PA2512FKE7T0R005E, siehe bestueckung-jlcpcb.md.
- **BZ1:** Rastermaß der Pins (Footprint RM 7,6 mm) und Polung im Datenblatt
  der CEM-1203(42) vor dem Bestellen prüfen. Höhe 9,0 mm statt 9,5 mm ist
  unkritisch.
- **F1** (Keystone 3568) und **C1, C12** (470 µF) sind Durchsteckteile und werden
  seit 19.12.2026 von Hand gelötet, damit fällt bei JLCPCB die Extended-Gebühr weg.
  C1/C12: Höhe max. 14 mm über der Platine (vorher JIERR 10 × 13 mm), unter der
  Schale prüfen. Rippelstrom 630 mA bei 10 kHz; die Keramik an den Treibern
  nimmt den hochfrequenten Anteil.
  L1 und L3 bestückt JLCPCB seit der Umstellung von U1/U4 auf lieferbare
  Teile (siehe bestueckung-jlcpcb.md).
