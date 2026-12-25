# Molex-Steckverbinder: Einkaufsliste für alle Platinen

Zusammenstellung aller Molex-Steckverbinder auf den Platinen im Repo, mit
Gegenstücken fürs Kabel und Crimpkontakten. Grundlage sind die Schaltpläne
unter `projects/*/kicad/` und die Stücklisten der beiden Bestückungsvarianten
der Wetterstation-Hauptplatine. Verfügbarkeit geprüft im Dezember 2026 bei
DigiKey (alle Teile aktiv, Tray bzw. Beutel); Bestand und Preise ändern sich.

Annahmen für die Stückzahlen:

- je eine Platine Wetterstation und Gartenbewässerung (Variante „Bewaesserung“
  derselben Hauptplatine),
- eine Minimo-Hauptplatine,
- zwei Nav-Platinen (ZED-F9P): eine im Mäher an J10 der Minimo-Hauptplatine,
  eine als RTK-Basis an J9 der Wetterstation.

Für 2 Wetterstationen, 2 Bewässerungen mit Ventilerweiterung und 3 Nav-Platinen
siehe [durchsteckteile-digikey.md](durchsteckteile-digikey.md) (mit DigiKey-Nummern).

Keine Molex-Stecker haben die Badheizkörper-Platine und der Sensorkopf
(Lötaugen im Raster 2,54 mm).

## 1. Printbuchsen Micro-Fit 3.0 (Raster 3 mm, THT)

| Molex-Nr. | Typ | Wetterstation | Bewässerung | Minimo + 2× Nav | Summe |
|---|---|---|---|---|---|
| 43650-0202 | 1×2 liegend, Gold | J1 | J1 | – | 2 |
| 43650-0302 | 1×3 liegend, Gold | – | J15 | – | 1 |
| 43650-0402 | 1×4 liegend, Gold | J7 | J7 | – | 2 |
| 43045-0202 | 2×1 liegend, Gold | J4, J5 | J5, J11, J12, J16 | – | 6 |
| 43045-0402 | 2×2 liegend, Gold | J6, J8 | J6, J13 | – | 4 |
| 43045-0602 | 2×3 liegend, Gold | J9 | J10 | – | 2 |
| 43045-0802 | 2×4 liegend, Gold | – | J14 | – | 1 |
| 43045-0612 | 2×3 stehend, Zinn | – | – | Hauptplatine J10, Nav J1 (2×) | 3 |

J1 der Wetterstation: Früher stand hier 43650-0272. Die gibt es nur auf
Rolle, DigiKey führt sie nicht. 43650-0202 ist dieselbe liegende 1×2-Buchse
mit Goldkontakten (0,76 µm) im Tray und passt auf den Footprint
`Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal`.

Geändert am 18.12.2026 (Verwechslungsschutz, siehe
[projects/wetterstation/docs/verwechslungsschutz.md](../projects/wetterstation/docs/verwechslungsschutz.md)):
J7 (SMT50) ist jetzt einreihig 1×4, J9 (GNSS) 2×3 und J15 (Trafo) einreihig
1×3. Am 21.12.2026 wurden Nav J1 und Minimo J10 ebenfalls 2×3 (43045-0612,
Pin 3 = Hall-Schalter der Haube); das Nav-Kabel ist jetzt an beiden Enden 2×3. Wer nach dem alten Stand schon bestellt hat, braucht zusätzlich
43650-0302 (1×), 43650-0402 (2×), 43645-0300 (1×), 43645-0400 (2×) und
43025-0600 (1×); übrig bleiben 43045-0202 (1×) und 43045-0402 (3×) sowie
die entsprechenden Kabelgehäuse.

## 2. Kabelgehäuse (Gegenstücke)

| Molex-Nr. | passt auf | Bedarf | mit Reserve |
|---|---|---|---|
| 43645-0200 | 43650 (1×2) | 2 | 3 |
| 43645-0300 | 43650 (1×3) | 1 | 2 |
| 43645-0400 | 43650 (1×4) | 2 | 3 |
| 43025-0200 | 2×1 | 6 | 8 |
| 43025-0400 | 2×2 (Platinenseite) | 4 | 6 |
| 43025-0600 | 2×3 (Bewässerung J10, Nav-Kabel Mäher beide Enden, Nav-Kabel Wetterstation beide Enden) | 5 | 7 |
| 43025-0800 | 2×4 | 1 | 2 |

## 3. Crimpkontakte (Buchsenkontakte 43030)

| Molex-Nr. | Oberfläche | Draht | für | Bedarf | bestellen |
|---|---|---|---|---|---|
| 43030-0008 | Gold, Beutel | 20–24 AWG | alle liegenden Buchsen (43045-xx02, 43650-0202) | 60 | 100 |
| 43030-0007 | Zinn, Beutel | 20–24 AWG | Zinn-Buchsen 43045-0612 (Nav-Kabel: Mäher 2 × 5, Wetterstation Nav-Ende 4) | 14 | 25 |

- Kontaktoberflächen nicht mischen: Gold auf Gold, Zinn auf Zinn. Das
  Nav-Kabel der Wetterstation bekommt am J9-Ende Gold-, am Nav-Ende
  Zinnkontakte.
- 20–24 AWG entspricht etwa 0,2–0,5 mm², Isolierung höchstens 1,85 mm.
  Die Litzen der Einbaubuchsen für die Außenstecker (0,25 mm², etwa 24 AWG)
  passen. 24-V-Leitungen der Bewässerung (J1, J10, J11, J14, J15, J16) mit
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
