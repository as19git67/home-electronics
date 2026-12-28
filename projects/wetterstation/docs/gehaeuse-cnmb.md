# Gehäuse Camdenboss CNMB (Hauptplatine und Bewässerungsplatine)

| Platine | Gehäuse | Platinenmaß | Bohrungen Ø 3,7 mm ab Mitte |
|---|---|---|---|
| Hauptplatine `wetterstation` | CNMB/3 (3 TE) | 86,5 × 50 mm | ±25 / ±16,2 mm |
| Bewässerungsplatine `ventilerweiterung` | CNMB/6/2 (6 TE) | 98 × 86 mm | ±42,5 / ±25 mm |

Schmaler als 3 TE geht die Hauptplatine nicht: Sieben Micro-Fit-Buchsen belegen
an beiden Schmalseiten 39 bzw. 42 mm, in ein CNMB/2 passen nur 33 mm. Dafür
müssten Buchsen entfallen.

Quellen (nicht im Repo, nur verlinkt):

- Maßzeichnung CNMB-6-2: <https://www.farnell.com/cad/2341023.pdf>
- Maßzeichnung CNMB-3-2: <https://www.farnell.com/cad/2341020.pdf>
- Katalog „DIN Rail modular enclosures CNMB“ (Camdenboss, Seiten 393–397,
  Terminal Guards CNMB/x/TGS)
- Maßzeichnung CNMB-2-2 (gleicher Querschnitt, Schnitt B-B mit eingelegter
  Platine): <https://www.farnell.com/cad/2341019.pdf>
- Buchsengehäuse Molex 43025 (Gegenstück zu 43045):
  <https://www.farnell.com/cad/2673247.pdf>

## Auflage der Platine und Schrauben (alle Größen)

Querschnitt quer zur Hutschiene. Bemaßt sind 90, 86,5 und 10 mm, der Rest ist
aus dem Schnitt der CNMB-2-2 abgegriffen (Maßstab 1:1). Die lichte Weite der
Wanne ist am CNMB/6 nachgemessen.

| Was | Maß |
|---|---|
| Wanne des Unterteils, licht / außen | 83,5 / 86,5 mm, Rand also 1,5 mm dick |
| Oberkante des Rands | 10 mm über dem Boden |
| Oberkante der Dome | **3,8 mm tiefer als der Rand** (am CNMB/6 gemessen), also ca. 6,2 mm über dem Boden. Die Dome sind 5 mm hoch und stehen in den tieferen Ecktaschen |
| Freiraum unter der Platine | ca. 3,4 mm |
| Haube, Innenseite / Außenseite der Wand | ca. ±43,66 / ±45 mm |
| Unterkante des Fensters in der Haube | ca. 11,6 mm über dem Boden |

- Die Platine **soll auf dem Rand der Wanne aufliegen**. Sie liegt nicht in der
  Wanne. Bei 1,6 mm Dicke ist ihre Oberseite etwa bündig mit der Unterkante des
  Fensters, die Buchsen sitzen also frei im Fenster.
- Die Haube kommt von oben. Unter dem Fenster läuft ihre Wand außen am
  Platinenrand vorbei, mit nur ca. 0,4 mm Luft. Deshalb darf **keine Buchse über
  die Platinenkante stehen**, sonst lässt sich die Haube nicht aufsetzen.
- Die Innenwand bei ±31 mm endet bei der Standardhaube 26,4 mm über dem Boden.
  Nur die Ausführung „W“ (extended walls) reicht bis zur Platine und passt
  deshalb nicht.
- Zwischen Dom und Platine bleiben 3,8 mm Luft. Dort gehört je Schraube
  ein **Abstandsring** hin, der über den Dom (Ø 4,7 mm, 5 mm hoch, gemessen)
  gesteckt wird: Druckteil `gehaeuse/stl/cnmb_abstandsring.stl`, Ø 8,8 mm,
  8,3 mm hoch, davon 3,8 mm über dem Dom. Ohne Ring biegt die Schraube die
  Platine durch.
- Der Ring erfüllt die Mindestgröße von JLC3DP für Resin und Nylon
  (5 × 5 × 5 mm). Resin ist mit ±0,2 mm genauer als Nylon mit ±0,3 mm. Steht der
  Ring über den Wannenrand, die Auflage nachschleifen.
- Schrauben mit Ring: Blechschraube **3,5 × 9,5 mm** (DIN 7981 / ISO 7049), zwei
  Stück je Platine. Davon stecken ca. 4,1 mm in der 5 mm tiefen Bohrung (gemessen). Der Katalog nennt
  No.6 × 1/4" (6,4 mm); die griffe bei einer Platine auf dem Rand nur 1 mm.
- Bei der Hauptplatine halten zusätzlich die Rippen der Haube (bei ±31 mm an den
  Fensterenden) die Platine von oben, laut Zeichnung in einem Spalt von 1,9 mm.
  Die Bewässerungsplatine ist mit 98 mm dafür zu kurz und braucht die Schrauben.

## CNMB/6: Maße aus der Zeichnung

Draufsicht auf die Bestückungsseite, x entlang der Hutschiene, Ursprung in
der Gehäusemitte. Werte mit „ca.“ sind aus der Zeichnung abgegriffen, nicht
bemaßt.

| Was | Maß |
|---|---|
| Gehäuse außen | 106,2 × 90 × 58 mm |
| Platinenebene A (unten) | 103 × 86,5 mm, Unterseite 10 mm über dem Boden, liegt auf dem Wannenrand |
| Schraubdome | 2 Stück diagonal, 5 mm hoch, Ø 3 mm, 85 × 50 mm auseinander → (±42,5 / ±25) |
| Schraube | selbstschneidend 3,5 mm (No.6), Länge und Abstandsring siehe oben |
| Klemmenkammer | 26,4 mm hoch (ab Boden), Innenwand bei ±31 mm (62 mm breit, endet auf dieser Höhe), Außenwand ca. ±43,66…45 mm |
| Seitenfenster | je Seite zwei, ca. 3,8 … 46,5 mm von der Mitte |
| Mittelsteg zwischen den Fenstern | ca. ±3,8 mm (dort rasten die Terminal Covers) |
| Terminal Cover CNMB/3/TGS | A 52,8 / D 45,5 / E 13,8 mm, Außenschürze 20 mm hoch, geschlossen |
| Buchse 43025 | 14,0 mm lang in Steckrichtung; Breite 2×1: 3,9 mm, 2×2: 6,9 mm, 2×3: 9,9 mm, 2×4: 12,9 mm |

## CNMB/6: Umsetzung auf der Bewässerungsplatine

- Platine 98 × 86 mm, mittig über den Domen, Löcher H1–H4 für die No.6-Schraube.
  Beide Diagonalen sind gebohrt, welche die Dome trifft, zeigt das Gehäuse.
- Die Vorderkante der Micro-Fit-Winkelbuchsen ist bündig mit der Platinenkante
  (±43 mm), damit die Haube daran vorbeigeht.
- Keine Buchse liegt vor dem Mittelsteg. Oben links J2 und J7, oben rechts J3
  und J8, unten links J5, J1 und J6, unten rechts J4, J9, J10 und J11.
- Die Terminal Covers CNMB/3/TGS (geschlossen, je Seite zwei) werden an den
  Steckerstellen ausgeklinkt oder weggelassen. Das ist vertretbar, weil das
  Gehäuse im geschlossenen Verteiler sitzt und nur Kleinspannung führt.
- Die Zustands-LEDs liegen 7,1 mm über der Mittellinie und damit unter dem
  45 mm breiten Deckelbereich.

## CNMB/3: Hauptplatine

- Platine A auf dem Rand der Wanne, 86,5 mm quer zur Schiene, 50 mm entlang der
  Schiene. Zwei Dome auf einer Diagonale (50 × 32,4 mm); gebohrt sind beide
  Diagonalen.
- Links J8, J4, J5 und J6 (zusammen 39 mm), rechts J7, J9 und J1 (41,8 mm),
  Vorderkante bündig mit der Platinenkante (±43,25 mm). Das Fenster ist nicht
  bemaßt. Beim CNMB/2 ist es in der Zeichnung 0,3 mm breiter als die Schürze D
  des Terminal Covers (29,9 mm); beim CNMB/3 (D = 45,5 mm) ergibt das rund
  45,8 mm, also je Seite etwa 2 mm Reserve.
- U.FL-Buchse des ESP32 zur Längskante, Programmierleisten J2 und J3 an der
  gegenüberliegenden Kante; zum Flashen den Deckel abnehmen.

## Beim ersten Einbau prüfen

1. CNMB/3: Breite des Fensters an den Schmalseiten (erwartet ca. 45,8 mm,
   gebraucht 41,8 mm).
2. CNMB/6: Lage und Breite des Mittelstegs und der Fensterenden (J3, J4 und J7
   sitzen am dichtesten daran).
3. Haube geht ohne Druck an den Buchsen vorbei.
4. Welche Dom-Diagonale benutzt wird.
5. CNMB/3: Höhenunterschied zwischen Rand und Domen (3,8 mm) und Bohrtiefe
   (5 mm) wie beim CNMB/6 erwartet, aber nur dort gemessen.
