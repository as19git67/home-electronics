# Gehäuse Camdenboss CNMB/6/2 (Hauptplatine Wetterstation / Bewässerung)

Die Hauptplatine sitzt in einem Hutschienengehäuse **Camdenboss CNMB/6/2**
(6 TE, Klemmenkammern an beiden Längsseiten) mit vier Terminal Covers
**CNMB/3/TGS** (geschlossen, je Seite zwei).

Quellen (nicht im Repo, nur verlinkt):

- Maßzeichnung CNMB-6-2: <https://www.farnell.com/cad/2341023.pdf>
- Katalog „DIN Rail modular enclosures CNMB“ (Camdenboss, Seiten 393–397,
  Terminal Guards CNMB/x/TGS)
- Buchsengehäuse Molex 43025 (Gegenstück zu 43045):
  <https://www.farnell.com/cad/2673247.pdf>

## Maße aus der Zeichnung

Draufsicht auf die Bestückungsseite, x entlang der Hutschiene, Ursprung in
der Gehäusemitte. Werte mit „ca.“ sind aus der Zeichnung abgegriffen, nicht
bemaßt.

| Was | Maß |
|---|---|
| Gehäuse außen | 106,2 × 90 × 58 mm |
| Platinenebene A (unten) | 103 × 86,5 mm, Unterseite 10 mm über dem Boden |
| Schraubdome | 2 Stück diagonal, 5 mm hoch, Ø 3 mm, 85 × 50 mm auseinander → (±42,5 / ±25) |
| Schraube | No.6 × 1/4" selbstschneidend (ca. 3,5 mm) |
| Klemmenkammer | 26,4 mm hoch (ab Boden), Innenwand bei ±31 mm (62 mm breit), Außenwand ±43,5…45 mm |
| Seitenfenster | je Seite zwei, ca. 3,8 … 46,5 mm von der Mitte |
| Mittelsteg zwischen den Fenstern | ca. ±3,8 mm (dort rasten die Terminal Covers) |
| Terminal Cover CNMB/3/TGS | A 52,8 / D 45,5 / E 13,8 mm, Außenschürze 20 mm hoch, geschlossen |
| Buchse 43025 | 14,0 mm lang in Steckrichtung; Breite 2×1: 3,9 mm, 2×2: 6,9 mm, 2×3: 9,9 mm, 2×4: 12,9 mm |

## Umsetzung auf der Platine

- Platine 98 × 86 mm, mittig auf den Domen. Löcher H1–H4 bei (±42,5 / ±25),
  Ø 3,7 mm für die No.6-Schraube. Beide Diagonalen sind gebohrt, welche die
  Dome trifft, zeigt das Gehäuse (laut Zeichnung oben links / unten rechts in
  der Bodenansicht).
- Die Micro-Fit-Winkelbuchsen sind mit hinterer Pinreihe rund 13 mm tief, die
  Klemmenkammer nur gut 12 mm. Die Buchsen stehen deshalb 1,3 mm über die
  Platinenkante (Vorderkante bei ±44,3 mm, in der Ebene der Außenwand). Die
  hintere Pinreihe (Padrand bei ±31,6 mm) bleibt so knapp 0,6 mm vor der
  Innenwand.
- Keine Buchse liegt mit ihrem Gegenstück vor dem Mittelsteg: J6 (Sensorkopf)
  sitzt jetzt links, J11 (24-V-Ausgang) rechts davon; J5, J15 und J14 sind
  dafür nachgerückt.
- Seit dem Verwechslungsschutz (18.12.2026, `docs/verwechslungsschutz.md`)
  sind J7 einreihig 1×4, J9 2×3 und J15 einreihig 1×3. Oben liegen J12, J7
  und J9 dichter (Kabelstecker J12 ab ca. 6,5 mm von der Mitte), unten sind
  J15 und J14 nach rechts gerückt, J3 steht senkrecht am rechten Rand. Die
  Breite der einreihigen Kabelgehäuse 43645 steht nicht in der Tabelle oben:
  am echten Teil prüfen, ob sie durch die Fenster passen.
- J16 (zweiter 24-V-Ausgang, 25.12.2026) sitzt bei x = −6,65 links vom
  Mittelsteg; sein Kabelstecker beginnt ca. 4,7 mm von der Mitte, knapp 1 mm neben
  dem Steg. J13 und J10 sind dafür um 1,0 bzw. 2,5 mm nach links gerückt, J1 bleibt.
- Die gesteckten Buchsen ragen durch die Seitenfenster nach außen. Die
  geschlossenen Terminal Covers werden an diesen Stellen ausgeklinkt (oder
  weggelassen). Das ist vertretbar, weil das Gehäuse im geschlossenen
  RK-Verteiler sitzt und nur Kleinspannung führt.
- Die Zustands-LEDs bleiben bei (−29,5 … −2,5 / −15,5) und liegen damit unter
  dem 45 mm breiten Deckelbereich.

## Vor der Fertigung am echten Gehäuse prüfen

1. Abstand Innenwand der Klemmenkammer zur Gehäusemitte (Annahme ±31 mm) und
   ob die Wand bis auf die Platine reicht.
2. Lage und Breite des Mittelstegs und der Fensterenden (J16 und J11 sitzen am
   dichtesten daran).
3. Unterkante der Seitenfenster (Annahme: auf Höhe der Platinenoberseite,
   ca. 11,6 mm über dem Boden), damit die überstehenden Buchsen aufliegen.
4. Welche Dom-Diagonale benutzt wird.
