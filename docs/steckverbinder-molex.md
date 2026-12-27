# Molex-Steckverbinder: Einkaufsliste für alle Platinen

Zusammenstellung aller Molex-Steckverbinder auf den Platinen im Repo, mit
Gegenstücken fürs Kabel und Crimpkontakten. Grundlage sind die Schaltpläne
unter `projects/*/kicad/`. Verfügbarkeit geprüft im Dezember 2026 bei
DigiKey (alle Teile aktiv, Tray bzw. Beutel); Bestand und Preise ändern sich.

Annahmen für die Stückzahlen:

- eine Wetterstation (Hauptplatine) und eine Gartenbewässerung (gleiche
  Hauptplatine plus Bewässerungsplatine, unten „H“ und „B“),
- eine Minimo-Hauptplatine,
- zwei Nav-Platinen (ZED-F9P): eine im Mäher an J10 der Minimo-Hauptplatine,
  eine als RTK-Basis an J9 der Wetterstation.

Für 2 Wetterstationen, 2 Bewässerungen und 3 Nav-Platinen
siehe [durchsteckteile-digikey.md](durchsteckteile-digikey.md) (mit DigiKey-Nummern).

Keine Molex-Stecker haben die Badheizkörper-Platine und der Sensorkopf
(Lötaugen im Raster 2,54 mm).

## 1. Printbuchsen Micro-Fit 3.0 (Raster 3 mm, THT)

| Molex-Nr. | Typ | Wetterstation | Bewässerung | Minimo + 2× Nav | Summe |
|---|---|---|---|---|---|
| 43650-0202 | 1×2 liegend, Gold | J1 | B J5 | – | 2 |
| 43650-0302 | 1×3 liegend, Gold | – | B J3 | – | 1 |
| 43650-0402 | 1×4 liegend, Gold | J7 | H J7, B J8 | – | 3 |
| 43045-0202 | 2×1 liegend, Gold | J4, J5 | H J5, B J9, J10, J11 | – | 6 |
| 43045-0402 | 2×2 liegend, Gold | J6, J8 | H J6, J8 | – | 4 |
| 43045-0602 | 2×3 liegend, Gold | J9 | H J9, B J1, J4, J6 | – | 5 |
| 43045-0802 | 2×4 liegend, Gold | – | B J2, J7 | – | 2 |
| 43045-0612 | 2×3 stehend, Zinn | – | – | Hauptplatine J10, Nav J1 (2×) | 3 |

J1 der Wetterstation: Früher stand hier 43650-0272. Die gibt es nur auf
Rolle, DigiKey führt sie nicht. 43650-0202 ist dieselbe liegende 1×2-Buchse
mit Goldkontakten (0,76 µm) im Tray und passt auf den Footprint
`Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal`.

Geändert am 26.12.2026: Die 24-V-Teile der Bewässerung sitzen auf einer eigenen
Platine. J1 der Hauptplatine bleibt bei der Bewässerung unbestückt, siehe
[projects/wetterstation/docs/verwechslungsschutz.md](../projects/wetterstation/docs/verwechslungsschutz.md).
Nav J1 und Minimo J10 sind 2×3 (43045-0612, Pin 3 = Hall-Schalter der Haube).

## 2. Kabelgehäuse (Gegenstücke)

| Molex-Nr. | passt auf | Bedarf | mit Reserve |
|---|---|---|---|
| 43645-0200 | 43650 (1×2) | 2 | 3 |
| 43645-0300 | 43650 (1×3) | 1 | 2 |
| 43645-0400 | 43650 (1×4) | 3 | 4 |
| 43025-0200 | 2×1 | 6 | 8 |
| 43025-0400 | 2×2 (Platinenseite) | 4 | 6 |
| 43025-0600 | 2×3 (Bewässerung H J9, B J1 und J4, Nav-Kabel Mäher und Wetterstation je beide Enden) | 7 | 9 |
| 43025-0800 | 2×4 | 2 | 3 |

## 3. Crimpkontakte (Buchsenkontakte 43030)

| Molex-Nr. | Oberfläche | Draht | für | Bedarf | bestellen |
|---|---|---|---|---|---|
| 43030-0008 | Gold, Beutel | 20–24 AWG | alle liegenden Buchsen (43045-xx02, 43650-0202) | ca. 85 | 100 |
| 43030-0007 | Zinn, Beutel | 20–24 AWG | Zinn-Buchsen 43045-0612 (Nav-Kabel: Mäher 2 × 5, Wetterstation Nav-Ende 4) | 14 | 25 |

- Kontaktoberflächen nicht mischen: Gold auf Gold, Zinn auf Zinn. Das
  Nav-Kabel der Wetterstation bekommt am J9-Ende Gold-, am Nav-Ende
  Zinnkontakte.
- 20–24 AWG entspricht etwa 0,2–0,5 mm², Isolierung höchstens 1,85 mm.
  Die Litzen der Einbaubuchsen für die Außenstecker (0,25 mm², etwa 24 AWG)
  passen. 24-V-Leitungen der Bewässerung (alle Stecker der Bewässerungsplatine außer J1, J6) mit
  0,5 mm² (20 AWG) ausführen.
- Die Reserve deckt Crimpfehler und Probecrimps ab.

## 4. Minimo: Mini-Fit Jr. (Raster 4,2 mm, nur Printbuchsen)

| Molex-Nr. | entspricht | Ref. | Anzahl |
|---|---|---|---|
| 39-28-1043 | 5566-04A | J1 Akku | 1 |
| 39-28-1083 | 5566-08A | J7, J8 Räder | 2 |
| 39-28-1103 | 5566-10A | J6 Mähmotor | 1 |

Kein Gegenstück nötig: Darauf kommen die Originalkabel des Mähers.

Folientastatur: J2 Molex 52807-1610 (Easy-On, 1,0 mm, 16-polig, liegend,
THT, Non-ZIF, Kontakte oben), 1 Stück; die Folie wird direkt eingesteckt.
Bei Molex „Not Recommended For New Design“, bei DigiKey noch lieferbar.
Maßzeichnung mit empfohlenem Lochbild:
[SD-52807-xx10](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/528/52807/528071610_sd.pdf).

## Werkzeug

- Crimpzange: Die Originalzange von Molex (63819-0000) lohnt sich für
  einige Dutzend Kontakte nicht. Eine Engineer PA-09 oder eine
  Ratschenzange für Micro-Fit/Mini-Fit reicht; vorher einige Probecrimps.
- Auszieher Micro-Fit: Molex 11-03-0044, um falsch eingerastete Kontakte
  wieder aus dem Gehäuse zu holen.

## Bestellen bei DigiKey

In der Suche die Molex-Nummer ohne Bindestrich mit führender 0 eingeben,
z. B. `0430250400` für 43025-0400. Bei den Kontakten lohnt die Staffel ab
100 Stück.
