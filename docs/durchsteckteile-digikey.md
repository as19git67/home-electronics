# Durchsteckteile Wetterstation, Gartenbewässerung und Nav-Platine (DigiKey)

Alle THT-Teile dieser Platinen, zum Selbstlöten, mit DigiKey-Bestellnummer.
Grundlage sind die Schaltpläne `wetterstation.kicad_sch` (Hauptplatine) und
`ventilerweiterung.kicad_sch` (Bewässerungsplatine) in `projects/wetterstation/kicad/`
und `projects/minimo/kicad/navplatine.kicad_sch`. Neu gerechnet am 26.12.2026 nach
der Aufteilung auf Haupt- und Bewässerungsplatine.
Nummern am 19.12.2026 auf den DigiKey-Produktseiten geprüft; sie gelten in allen
DigiKey-Ländershops, also auch auf digikey.de. Bestand und Preise ändern sich.

Stückzahlen: **4 Hauptplatinen (2 Wetterstation, 2 Bewässerung), 2
Bewässerungsplatinen, 3 Nav-Platinen.** Menge = je Platine × Anzahl plus
kleine Reserve.

Die Minimo-Hauptplatine steht in
[projects/minimo/docs/bestellung-digikey.md](../projects/minimo/docs/bestellung-digikey.md),
dort auch BT1 (MS621FE) der Nav-Platine.
[steckverbinder-molex.md](steckverbinder-molex.md) rechnet mit je einem Gerät.

## Printbuchsen (Micro-Fit 3.0, Raster 3 mm, liegend)

| Molex-Nr. | Typ | Hauptplatine Wetterstation (×2) | Hauptplatine Bewässerung (×2) | Bewässerungsplatine (×2) | Nav (×3) | Bedarf | Menge | DigiKey-Nr. |
|---|---|---|---|---|---|---|---|---|
| 0436500202 | 1×2, Gold | J1 | – | J5 | – | 4 | 5 | WM3264-ND |
| 0436500302 | 1×3, Gold | – | – | J3 | – | 2 | 3 | WM14585-ND |
| 0436500402 | 1×4, Gold | J7 | J7 | J8 | – | 6 | 7 | WM11252-ND |
| 0430450202 | 2×1, Gold | J4, J5 | J5 | J9, J10, J11 | – | 12 | 14 | WM1819-ND |
| 0430450402 | 2×2, Gold | J6, J8 | J6, J8 | – | – | 8 | 10 | WM1820-ND |
| 0430450602 | 2×3, Gold | J9 | J9 | J1, J4, J6 | – | 10 | 12 | WM1821-ND |
| 0430450802 | 2×4, Gold | – | – | J2, J7 | – | 4 | 5 | WM1822-ND |
| 0430450612 | 2×3 stehend, Zinn | – | – | – | J1 | 3 | 4 | WM1791-ND |

- WM1822-ND (2×4) hatte am 19.12.2026 nur 39 Stück auf Lager.
- Hauptplatine der Bewässerung: J1 **nicht** bestücken (Verwechslung mit 24 V), J4
  entfällt; J5 bis J7 nur für die optionalen Sensoren.
- J6 der Bewässerungsplatine nur für eine weitere Platine.
- Nav J1 kann alternativ JLCPCB bestücken (LCSC C234188).

## Stiftleisten (Programmierung, bei Bedarf)

| Ref | Teil | Hersteller-Nr. | DigiKey-Nr. | je Platine | Menge |
|---|---|---|---|---|---|
| J2, J3 (Hauptplatine) | Stiftleiste 1×40, 2,54 mm, zum Abbrechen (1×6 + 1×4) | Sullins PRPC040SAAN-RC | S1011EC-40-ND | 10 Pins | 2 Leisten |

Nav J4 (UART2) bleibt unbestückt.

## Kabelgehäuse

| Molex-Nr. | passt auf | Bedarf | Menge | DigiKey-Nr. |
|---|---|---|---|---|
| 0436450200 | 1×2 | 4 | 5 | WM1845-ND |
| 0436450300 | 1×3 | 2 | 3 | WM1846-ND |
| 0436450400 | 1×4 | 6 | 7 | WM1847-ND |
| 0430250200 | 2×1 | 12 | 14 | WM1783-ND |
| 0430250400 | 2×2 | 8 | 10 | WM1784-ND |
| 0430250600 | 2×3 (8 Gold ohne J6 der Bewässerungsplatine, 3 Nav-Ende) | 11 | 13 | WM1785-ND |
| 0430250800 | 2×4 | 4 | 5 | WM1786-ND |

## Crimpkontakte (20–24 AWG)

| Molex-Nr. | Oberfläche | Bedarf | Menge | DigiKey-Nr. |
|---|---|---|---|---|
| 0430300008 | Gold | ca. 170 | 200 | WM2773-ND |
| 0430300007 | Zinn (Nav-Ende) | 12 | 25 | WM1837-ND |

Gold auf Gold, Zinn auf Zinn: Das Kabel Wetterstation J9 → Nav J1 bekommt am
J9-Ende Gold-, am Nav-Ende Zinnkontakte.

## Keine Durchsteckteile

- Nav J2 (USB-C HRO TYPE-C-31-M-12) hat THT-Haltestifte, wird aber von JLCPCB
  bestückt (C165948). Die U.FL-Buchse der Antenne ist SMD,
  ebenfalls JLCPCB.
- Sicherungen, Elkos und Klemmen gibt es auf diesen Platinen nicht als THT
  (alles 1206/SMD, Anschlüsse über Micro-Fit).
