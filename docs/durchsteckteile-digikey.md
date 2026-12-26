# Durchsteckteile Wetterstation, Gartenbewässerung, Ventilerweiterung und Nav-Platine (DigiKey)

Alle THT-Teile dieser Platinen, zum Selbstlöten, mit DigiKey-Bestellnummer.
Grundlage sind die Schaltpläne `projects/wetterstation/kicad/wetterstation.kicad_sch`
(Varianten „Wetterstation“ und „Bewaesserung“), `ventilerweiterung.kicad_sch`
und `projects/minimo/kicad/navplatine.kicad_sch` (Stand nach PR #64, ergänzt um J16, 25.12.2026, und J4 der Ventilerweiterung für den Kugelhahn, 26.12.2026).
Nummern am 19.12.2026 auf den DigiKey-Produktseiten geprüft; sie gelten in allen
DigiKey-Ländershops, also auch auf digikey.de. Bestand und Preise ändern sich.

Stückzahlen: **2 Wetterstation, 2 Gartenbewässerung, 2 Ventilerweiterungen
(eine je Bewässerung), 3 Nav-Platinen.** Menge = je Platine × Anzahl plus
kleine Reserve.

Die Minimo-Hauptplatine steht in
[projects/minimo/docs/bestellung-digikey.md](../projects/minimo/docs/bestellung-digikey.md),
dort auch BT1 (MS621FE) der Nav-Platine. Die Annahmen der älteren
[steckverbinder-molex.md](steckverbinder-molex.md) (je 1 Platine, keine
Ventilerweiterung) gelten für diese Liste nicht; die Spalte „+ zur Molex-Liste“
nennt, was zusätzlich nötig ist, wenn dort schon bestellt wurde.

## Printbuchsen (Micro-Fit 3.0, Raster 3 mm, liegend)

| Molex-Nr. | Typ | Wetterstation (×2) | Bewässerung (×2) | Ventilerw. (×2) | Nav (×3) | Bedarf | Menge | DigiKey-Nr. | + zur Molex-Liste |
|---|---|---|---|---|---|---|---|---|---|
| 0436500202 | 1×2, Gold | J1 | J1 | – | – | 4 | 5 | WM3264-ND | +3 |
| 0436500302 | 1×3, Gold | – | J15 | J3 | – | 4 | 5 | WM14585-ND | +4 |
| 0436500402 | 1×4, Gold | J7 | J7 | – | – | 4 | 5 | WM11252-ND | +3 |
| 0430450202 | 2×1, Gold | J4, J5 | J5, J11, J12, J16 | – | – | 12 | 14 | WM1819-ND | +9 |
| 0430450402 | 2×2, Gold | J6, J8 | J6, J13 | – | – | 8 | 10 | WM1820-ND | +6 |
| 0430450602 | 2×3, Gold | J9 | J9, J10 | J1, J4 | – | 10 | 12 | WM1821-ND | +10 |
| 0430450802 | 2×4, Gold | – | J14 | J2 | – | 4 | 5 | WM1822-ND | +4 |
| 0430450400 | 2×2, Zinn | – | – | – | J1 | 3 | 4 | WM1814-ND | +2 |

- WM1822-ND (2×4) hatte am 19.12.2026 nur 39 Stück auf Lager.
- Bewässerung: J4 und J8 bleiben unbestückt; J9 ist der Anschluss der
  Ventilerweiterung.
- Nav J1 kann alternativ JLCPCB bestücken (LCSC C122413).

## Stiftleisten (Programmierung, bei Bedarf)

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | je Platine | Menge |
|---|---|---|---|---|---|
| J2, J3 (Hauptplatine) | Stiftleiste 1×40, 2,54 mm, zum Abbrechen (1×6 + 1×4) | Sullins PRPC040SAAN-RC | S1011EC-40-ND | 10 Pins | 2 Leisten |

Nav J4 (UART2) bleibt unbestückt.

## Kabelgehäuse

| Molex-Nr. | passt auf | Bedarf | Menge | DigiKey-Nr. | + zur Molex-Liste |
|---|---|---|---|---|---|
| 0436450200 | 1×2 | 4 | 5 | WM1845-ND | +2 |
| 0436450300 | 1×3 | 4 | 5 | WM1846-ND | +3 |
| 0436450400 | 1×4 | 4 | 5 | WM1847-ND | +2 |
| 0430250200 | 2×1 | 12 | 14 | WM1783-ND | +7 |
| 0430250400 | 2×2 (8 Gold + 3 Nav-Ende) | 11 | 13 | WM1784-ND | +4 |
| 0430250600 | 2×3 | 10 | 12 | WM1785-ND | +9 |
| 0430250800 | 2×4 | 4 | 5 | WM1786-ND | +3 |

## Crimpkontakte (20–24 AWG)

| Molex-Nr. | Oberfläche | Bedarf | Menge | DigiKey-Nr. | + zur Molex-Liste |
|---|---|---|---|---|---|
| 0430300008 | Gold | 186 | 200 | WM2773-ND | +100 |
| 0430300007 | Zinn (Nav-Ende) | 12 | 25 | WM1837-ND | 0 (25 reichen auch mit Minimo J10) |

Gold auf Gold, Zinn auf Zinn: Das Kabel Wetterstation J9 → Nav J1 bekommt am
J9-Ende Gold-, am Nav-Ende Zinnkontakte.

## Keine Durchsteckteile

- Nav J2 (USB-C HRO TYPE-C-31-M-12) hat THT-Haltestifte, wird aber von JLCPCB
  bestückt (C165948). J3 (SMA Amphenol 132289) ist eine Kantenbuchse ohne
  Bohrungen, ebenfalls JLCPCB.
- Sicherungen, Elkos und Klemmen gibt es auf diesen Platinen nicht als THT
  (alles 1206/SMD, Anschlüsse über Micro-Fit).
