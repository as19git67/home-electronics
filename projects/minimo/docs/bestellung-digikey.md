# Minimo: Teile zum Selbstbestücken (DigiKey)

Alles, was bei der JLCPCB-Bestellung nicht bestückt wird (siehe
[bestueckung-jlcpcb.md](bestueckung-jlcpcb.md)), mit DigiKey-Bestellnummer.
Mengen für **2 Hauptplatinen und 2 Nav-Platinen**, mit kleiner Reserve.
Nummern geprüft am 14.12.2026 auf den DigiKey-Produktseiten (die Nummern sind
in allen DigiKey-Ländershops gleich, also auch auf digikey.de). Bestand und
Preise ändern sich: vor der Bestellung im Warenkorb prüfen.

## Hauptplatine

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | Menge |
| --- | --- | --- | --- | --- |
| J1 | Mini-Fit Jr. 2x2 stehend (Akku) | Molex 0039281043 | WM3801-ND | 3 |
| J7, J8 | Mini-Fit Jr. 2x4 stehend (Räder) | Molex 0039281083 | WM3803-ND | 5 |
| J6 | Mini-Fit Jr. 2x5 stehend (Mähmotor) | Molex 0039281103 | WM3804-ND | 3 |
| J2 | Folienbuchse 16-pol. 1,0 mm, liegend THT | Molex 0528071610 | WM11039-ND | 3 |
| F1 | Sicherungshalter Mini-Flachsicherung (ATM) | Keystone 3568 | 36-3568-ND | 3 |
| (F1) | Mini-Flachsicherung 10 A, 32 V | Littelfuse 0297010.WXNV | F991-ND | 5 |
| J5, J13, J14 | Stiftleiste 1x40, 2,54 mm, zum Abbrechen (1x2 + 1x5 + 1x7 je Platine) | Sullins PRPC040SAAN-RC | S1011EC-40-ND | 2 |
| BZ1 | Magnetsummer 12 mm, 3,5 V (3–5 V), fremderregt | Same Sky CEM-1203(42) | 102-1153-ND | 3 |
| L3 | 6,8 µH, 4,5 A, SRP7028A | Bourns SRP7028A-6R8M | SRP7028A-6R8MCT-ND | 3 |
| L1 | 3,9 µH, I_sat ≥ 2,7 A, 4 × 4 mm | – | **offen** | 2 |
| R26 | Shunt 5 mΩ 1 W, Kelvin (4 Pads) | Vishay WSK25125L000FEA | 541-WSK25125L000FEACT-ND, **nicht lieferbar** | 2 |

Die Mini-Fit-Buchsen haben kein Gegenstück: Darauf kommen die Originalkabel
des Mähers. J3/J4 (Ladekontakte) und JP1–JP3 sind nur Kupfer.

## Nav-Platine

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | Menge |
| --- | --- | --- | --- | --- |
| BT1 | Pufferzelle 3 V, 5,5 mAh, aufladbar, Lötfahnen | Seiko MS621FE-FL11E | 728-1057-ND | 3 |
| U1 | GNSS-Modul RTK (nur wenn nicht über JLCPCB) | u-blox ZED-F9P-04B | 672-ZED-F9P-04BCT-ND | 2 |

J1 der Nav-Platine und J10 der Hauptplatine bestückt JLCPCB. Gehäuse und
Crimpkontakte fürs Verbindungskabel stehen in
[docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md).

## Offene Punkte

- **L1:** Die bisher genannte NRS4018T3R9MDGJ gibt es nicht. Die NRS4018-Reihe
  springt von 3,3 µH (I_sat 2,3 A) auf 4,7 µH (2,0 A); keine Spule dieser
  Bauform erreicht 2,7 A. Entweder die Anforderung lockern (3,3-V-Last ist
  klein) oder eine größere Spule mit anderem Footprint wählen.
- **R26:** Die richtige Vishay-Nummer für 5 mΩ ist WSK25125L000FEA
  (nicht WSK2512R0050FEA). Bei DigiKey 0 Stück, 53 Wochen Lieferzeit.
  JLCPCB führt sie als C1517444 (Extended, Bestand dort prüfen); dann könnte
  JLCPCB R26 mitbestücken.
- **BZ1:** Rastermaß der Pins (Footprint RM 7,6 mm) und Polung im Datenblatt
  der CEM-1203(42) vor dem Bestellen prüfen. Höhe 9,0 mm statt 9,5 mm ist
  unkritisch.
- **ZED-F9P:** Bestand bei DigiKey war beim Prüfen nicht sichtbar, Herstellerlieferzeit
  20 Wochen.
- **F1** und **U1/U4** (AP63203, LMR33640) waren bei JLCPCB nicht auf Lager.
  F1 steht deshalb oben; U1/U4 bleiben als Vorbestellung bei JLCPCB.
