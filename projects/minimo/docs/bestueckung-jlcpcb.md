# Hauptplatine: Bestückung bei JLCPCB

Die LCSC-Nummern stehen in `hauptplatine.py` (Tabelle `LCSC`, Schlüssel Wert +
Footprint) und landen über den Schaltplan im Feld `LCSC` jedes Bauteils. Die CI
erzeugt daraus die JLCPCB-Stückliste und die Bestückdaten. Gesucht am
14.12.2026 über lcsc.com und jlcpcb.com. Lagerbestand und Basic/Extended
ändern sich laufend: vor der Bestellung in der JLCPCB-Vorschau prüfen.

Stand Hauptplatine: 255 von 272 Teilen mit LCSC-Nummer (F1, C1, C12 seit 19.12.2026 von Hand) (L1, U1, U4, L3 geändert;
R28 und U8 am 18.12.2026, siehe unten). Alle Teile mit LCSC-Nummer sind
auch für die Economic-Bestückung zugelassen.

## Ohne LCSC-Nummer (selbst besorgen und von Hand löten)

| Ref | Teil | Grund |
| --- | --- | --- |
| J1, J6, J7, J8 | Molex Mini-Fit Jr. 39-28-1043 (J1), 39-28-1103 (J6), 39-28-1083 (J7, J8) | bei LCSC nicht gefunden, siehe [docs/steckverbinder-molex.md](../../../docs/steckverbinder-molex.md) |
| J2 | Molex 52807-1610 (Folientastatur) | bei LCSC nicht geführt (DigiKey) |
| J3, J4 | Ladekontakte (Langloch) | kein Bauteil, nur Kupfer |
| J5, J13, J14 | Stiftleisten 1x02, 1x05, 1x07 | bei Bedarf bestücken |
| JP1–JP3 | Lötbrücken Hall 5 V/3,3 V | kein Bauteil |
| J9 | Pi-Buchse 2x20 | von Hand gelötet |
| J10, J11, J15 | Nav-Buchse (Molex 43045-0612, 2×3), JST-Stecker | von Hand gelötet |
| F2 | Polyfuse Bourns MF-NSMF050-2, 1206 | von Hand gelötet (DigiKey MF-NSMF050-2CT-ND) |
| F1 | Sicherungshalter Keystone 3568 (THT) | von Hand gelötet, spart die Extended-Gebühr (DigiKey 36-3568-ND) |
| C1, C12 | Elko 470 µF 35 V, 10 mm, RM 5 (THT) | von Hand gelötet, spart die Extended-Gebühr (Rubycon 35PX470MEFC10X12.5, DigiKey 1189-1280-ND) |
| BZ1 | Magnetsummer 3,6 V, 12 × 9,5 mm, RM 7,6 | kein passender 3,6-V-Typ gefunden (nur 3 V/5 V) |

Seit 29.12.2026 stehen diese Teile weder in der JLCPCB-Stückliste noch in den
Bestückdaten (`HANDLOETEN` in `hauptplatine.py`). Die CI listet sie in
`hauptplatine_mp2759-handloeten.csv`.

DigiKey-Bestellnummern für alle selbst bestückten Teile: [bestellung-digikey.md](bestellung-digikey.md).

## Änderungen vom 18.12.2026 (Economic-Bestückung)

- R28 (Akkushunt 5 mΩ): Yageo **PA2512FKE7T0R005E** (C728298, 3 W, 1 %,
  50 ppm/K, Economic) statt Vishay WSK25125L000FEA (Kelvin, 4 Anschlüsse,
  bei JLCPCB und DigiKey nicht lieferbar). Eigener Footprint
  `R_Shunt_2512_Kelvin_2Pol`: Kraftpads nach Yageo (Land 7,40 mm außen, Lücke
  3,18 mm, 1,96 × 3,3 mm), daran je ein reines Kupfer-Messpad (Net-Tie, nur
  Kupfer, ohne Maske und Paste). Das Messpad ragt 1 mm aus dem Kraftpad heraus,
  sonst erreicht der Autorouter es nicht (Abstandszone des Kraftpads). Die
  Kappe (1,19 mm) liegt auf Kraft- und Messpad derselben Seite (Pseudo-Kelvin),
  für die Akkustrommessung genau genug. Verlust bei 10 A: 0,5 W (3 W zulässig).
- U8 (IMU): **LSM6DSVETR** (C41785564, Economic) statt LSM6DS3TR-C
  (C967633, bei JLCPCB „Standard only“, wie alle anderen LGA-IMUs dort).
  Gleiche Pinbelegung wie LSM6DSV (Datenblatt DS13476, Tabelle 2): SDx/SCx
  an GND, OCS_Aux und SDO_Aux offen. Die Firmware erkennt LSM6DS3TR-C
  (WHO_AM_I 6Ah) und LSM6DSV (70h). Zur E-Variante gibt es kein eigenes
  Datenblatt: beim ersten Start WHO_AM_I im Log prüfen. Mit Standard-PCBA
  passt weiter der LSM6DS3TR-C ohne Layoutänderung.

## Lage- und Drehungskorrekturen (Fabrication Toolkit)

JLCPCB dreht und verschiebt manche Gehäuse anders als KiCad. Die Korrektur steht
in `tools/make_board.py` (`FT_KORREKTUR`) und wird als unsichtbares Feld
„FT Rotation Offset“ / „FT Position Offset“ am Footprint abgelegt:

| Ref | Teil | Korrektur |
| --- | --- | --- |
| Q1, Q3 | TO-252-2 (AOD4185, SQD50P06-15L) | 180° und 1,8 mm zu den Pins (der JLCPCB-Footprint hat kein Mittelpad) |
| J12 | USB-C HRO TYPE-C-31-M-12 | 1,57 mm Versatz |
| R18 | LVK12 (4 Pads) | 90° |
| U9 | AH1806-W (SC-59) | 180° (Pin 2 = GND einzeln) |
| C15, C31 | Elkos CP_Elec | 180° (hebt die 180° der Toolkit-Tabelle auf) |

Von Hand gelötet (keine LCSC-Nummer): alle Molex- und JST-Buchsen, J9, J10, J11,
J15 (Pfostenleisten) und die Polyfuse F2 (Bourns MF-NSMF050-2, DigiKey
MF-NSMF050-2CT-ND).

Diodenrichtung: Pad 1 ist die Kathode. In der JLCPCB-Vorschau ist das Rechteck
auf der Seite von Pad 1 geschlossen. Das Siebdruckrechteck der Footprints
(SOD-123, SMA, SMB) ist ebenfalls auf der Kathodenseite geschlossen.

## Extended-Gebühr gesenkt (18.12.2026)

Bei Economic kostet jedes Extended-Teil rund 3 $ (je Sorte). „Preferred
Extended“ ist gebührenfrei. Umgestellt auf Basic oder Preferred:

| Teil | vorher | jetzt |
| --- | --- | --- |
| B240A (D9) | C92506 | SS34 C8678 (Basic, 3 A 40 V) |
| 220 kΩ | C2907013 | C22961 (Basic) |
| BZT52C12 / C8V2 | C353560 / C353506 | C19077410 / C19077406 (Preferred) |
| BAT54 | C152458 | BAT54W C7502705 (Preferred, SOD-123) |
| SMBJ28CA | C133664 | C19077583 (Preferred) |
| BC857 | C59205 | MMBT3906 C7420354 (Preferred) |
| 24-V-TVS SOD-323 | C69324 | H24VND3BA C20615815 (Preferred, 30 pF) |
| 10 µF 50 V 1210 | C138687 | C13585 (1206-Teil, X5R, Basic, auf 1210-Pads) |
| 22 µF an +3V3 | C86295 (10 V) | C59461 (6,3 V, Basic; bei 3,3 V ca. 50 % Kapazität) |
| 220 nF C24 | C64705 (0603) | C5378 (0805, X7R 50 V, Basic) |
| 47 nF C_FLY | C43254 (100 V) | C1622 (50 V, Basic; Datenblatt verlangt 50 V) |
| LED D12 grün | C12624 (0603) | C2297 KT-0805G (0805, Basic) |
| Sicherung F2 | C2692000 | Polyfuse von Hand gelötet |

Übrig bleiben Teile ohne Basic-Gegenstück (ICs, E96-Widerstände, Induktivitäten,
Elkos, Dioden mit besonderer Spannung). Das sind rund 34 Extended-Posten statt 51 (Stand vor den Handlötteilen).

## Weitere Umstellung auf Basic/Preferred (19.12.2026)

Abgleich aller LCSC-Nummern mit der JLCPCB-Teilesuche (Felder `componentLibraryType`
und `preferredComponentFlag`). Vorher 35 gebührenpflichtige Extended-Sorten, jetzt 25 (Preferred Extended ist bei Economic gebührenfrei).
Dazu sind Sicherungshalter F1 und die Elkos C1/C12 (Durchsteckteile) seit 19.12.2026
Handlötteile (DigiKey), damit bleiben **23** Extended-Sorten.

| Teil | vorher | jetzt | Auswirkung |
| --- | --- | --- | --- |
| 3,3-V-Teiler (R1/R2) | 196k C22930 / 62k | 160k C22813 (Preferred) / 51k C23196 (Basic) | 3,31 V statt 3,33 V |
| 5-V-Teiler LMR33640 | 100k / 24,3k C23348 | 91k C23265 (Preferred) / 22k C31850 (Basic) | 5,14 V statt 5,12 V |
| MP2759A ISET | 80,6k C228066 | 82k C23254 (Basic) | Ladestrom 1,17 A statt 1,19 A |
| MP2759A ILIM | 88,7k C23258 | 91k C23265 (Preferred) | Eingangsstrom 0,88 A statt 0,90 A |
| MP2759A VLIM | 187k C165762 / 10k | 68k C23231 / 3,6k C22980 (Basic) | 23,9 V statt 23,6 V (Grenze 23,15 V), Teiler zieht 0,4 mA aus der Station |
| SD_MODE MAX98357A | 634k C2090654 | 680k C25822 (Preferred) | 0,42 V statt 0,45 V, Fenster (L+R)/2 0,16–0,77 V |
| Pull-up Power-Taster | 3,3k 1206 C26032 | 4,7k 1206 C17936 (Basic) | Ruhe 0,96·VBAT, gedrückt 0,06·VBAT, nur noch 94 mW beim Drücken |
| TVS am Akku | SMBJ22A C224015 | SMBJ22CA C19077577 (Preferred) | bidirektional, gleiche Spannungen; sitzt hinter dem Verpolschutz |
| Ferrit VDDA | BLM18PG221SN1 C80165 | BLM18PG121SN1D C14709 (Basic) | 120 Ω statt 220 Ω bei 100 MHz, 2 A |
| USB-ESD U14 | USBLC6-2SC6 C7519 | SRV05-4 C7420376 (Preferred) | gleiche Pinlage (Pin 1/6 D+, 3/4 D−, 2 GND, 5 VBUS), 1 pF |

**Drehung U14 und U16:** SRV05-4 (U14) und MAX98357A (U16) standen in der
JLCPCB-Vorschau um 90° verdreht. Eingetragen ist je „FT Rotation Offset“ 90
(gegen den Uhrzeigersinn); in der Positionsdatei stehen U14 damit bei 270° und
U16 bei 90°. Vor der Bestellung in der Vorschau kontrollieren.

### Bleiben Extended (kein gleichwertiges Basic/Preferred-Teil)

| Teil | Grund |
| --- | --- |
| STM32G474VET3 (C2970837; wie VET6, nur bis 125 °C, VET6 nicht lieferbar), DRV8316CT, MP2759A, LMR33640, AP63200, LSM6DSV, MAX98357A, INA181A3 | ICs, im Pool gibt es keine Alternative mit gleicher Funktion |
| AH1806-W (U9) | kein Hall-Schalter im Basic/Preferred-Pool |
| AOD4185, SQD50P06-15L | keine P-FETs in TO-252 im Pool (nur SOT-23 bis 5 A) |
| CELL 165k, VB 64,9k | Fenster 160–170k bzw. 60–70k: E24-Werte (160k, 68k) lägen am Rand; VB wie beschlossen |
| LVK12 20 mΩ, PA2512 5 mΩ | Messwiderstände, kein Basic-Shunt |
| 22 µF 10 V 0603 (Hall-Buck der DRV8316) | Basic gibt es nur mit 6,3 V (bei 5 V zu wenig Kapazität) oder in 0805/1206 (anderer Footprint, Neuroute) |
| Elkos 47 µF, 220 µF (SMD) | keine Elkos im Pool |
| Drosseln 47 µH, 10 µH, 6,8 µH, 3,3 µH | keine Leistungsdrosseln im Pool |
| USB-C | keine Steckverbinder im Pool |

## Layout um U1 (AP63200) und U4 (LMR33640)

Layout um U1 nach Datenblatt DS41326 Abb. 25 „Recommended Layout“ als fester
Baustein (`BUCK` in `tools/drv_block.py`, gesetzt von `make_board.py`):

- C4 (100 nF) und C3 (10 µF) direkt unter VIN/GND, VIN als Kupferfläche auf F.Cu
  bis zu beiden Kondensatoren, 6 Vias zur VBAT-Lage (In2).
- GND-Fläche auf F.Cu zwischen den Pinreihen unter dem IC, am GND-Pin und an den
  GND-Seiten von C3, C4, C6, C7; 8 Vias zur GND-Lage (In1) und zu einer
  GND-Fläche auf B.Cu unter dem ganzen Wandler (ca. 15 × 13 mm, Wärmeabfuhr).
- SW als kompakte Fläche von Pin 5 zur Spule L1 und zu C5 (BST), BST-Leitung kurz.
- VOUT-Fläche von L1 zu C6/C7; Teiler R2/R3 und C2 (100 pF) direkt am FB-Pin.

Der Autorouter verbindet nur noch EN und +3V3 nach außen; die VOUT-Leitung zum
Teiler (R2/C2) ist fest gelegt. Die früheren
5 Courtyard-Hinweise um U1 sind weg.

U4 (LMR33640DDDA, 5,1 V / 4 A) nach TI SNVSAX3 Abb. 10-2 „Example Layout for
HSOIC (DDA) Package“ (`BUCK5` in `tools/drv_block.py`):

- C24 (CHF, 220 nF) direkt an VIN/GND, daneben C22/C23 (CIN); VIN-Fläche mit
  6 Vias zur VBAT-Lage.
- L3 über dem IC, SW als kurze Fläche von Pin 8 zu L3 und C25 (CBOOT).
- VOUT-Fläche von L3 zu den vier COUT (C27–C30); deren GND-Seite liegt in der
  GND-Fläche („GND heatsink“) zwischen COUT und CIN mit einer Via-Reihe.
- GND-Fläche um das Thermal-Pad (8 Vias im Footprint), unter dem IC weiter und
  zwischen den Pads von L3, zusammen 19 zusätzliche GND-Vias; C26 (CVCC) an Pin 6
  mit eigenen GND-Vias; R37/R36 (RFBB/RFBT) direkt unter FB.
- GND-Fläche auf B.Cu unter dem ganzen Wandler (ca. 21 × 17 mm).

Damit Freerouting die Flächen nicht mit fremden Bahnen zerschneidet, liegen über
den GND-, SW- und VIN-Flächen oben und über der GND-Fläche unten Sperrflächen
für Leitungen (Vias erlaubt). Unter U4 ist die Sperrfläche auf B.Cu auf den Kern
(IC und Kondensatoren, ca. 13 × 12 mm) begrenzt, sonst blieben beim Routen
Verbindungen offen; außerhalb davon darf eine fremde Bahn die GND-Fläche anschneiden.
`tools/layout_check.py` misst alle Vorgaben als erfüllt.

Das AP63200-Datenblatt empfiehlt 2 oz (70 µm) Kupfer außen, weil der Wandler bis 2 A
liefern kann. Hier zieht die 3,3-V-Schiene unter 100 mA (STM32, IMU, Sensoren);
35 µm reichen dafür. Bei U4 (bis 4 A für Pi und Nav-Platine) helfen die Flächen
und Vias deutlich mehr als bisher; 70 µm wäre dort zusätzliche Reserve. 70 µm bleibt als offener Punkt wegen der Motorströme
(siehe `datenblatt-abgleich-hauptplatine.md`).

`tools/swap_footprint.py` tauscht Footprints auf einer fertig gerouteten
Platine (Position, Netze und Felder bleiben), z. B. für C24 auf 0805.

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
- 470 µF 35 V (C1, C12): seit 19.12.2026 von Hand gelötet, Rubycon
  35PX470MEFC10X12.5 (10 × 12,5 mm, max. 14 mm über Platine). Höhe unter der
  Schale prüfen.
- Pi-Buchse J9: 2x20-Buchsenleiste 2,54 mm, BOOMELE 2.54-2*20P (C5124634, 8,5 mm hoch; C50982 war nicht lieferbar).
- U2 MP2759A: C3682898 ist **MP2759AGQ-0000-Z**, die gewünschte OTP-Variante
  (4,15 V/Zelle).

## Platine aktualisieren ohne neues Routing

Nach einer Änderung der Tabelle:

    uv run --frozen hauptplatine.py
    kicad-cli sch upgrade --force kicad/hauptplatine_mp2759.kicad_sch
    python3 tools/sync_fields.py out/hauptplatine_mp2759.net kicad/hauptplatine_mp2759.kicad_pcb

`sync_fields.py` (KiCad-Python) ändert nur Werte, LCSC-Felder und die Attribute „nicht in
Stückliste“/„nicht in Positionsdateien“ der Footprints.
`make_board.py` übernimmt sie bei einem Neuaufbau ohnehin.

## Nav-Platine

Tabelle `LCSC` in `navplatine.py`, ergänzt am 14.12.2026: alle Teile außer

| Ref | Teil | Grund |
| --- | --- | --- |
| J1 | Host-Buchse Molex 43045-0612 (2×3) | von Hand gelötet, DigiKey WM1791-ND |
| BT1 | Pufferzelle Seiko MS621FE (mit Lötfahnen) | bei LCSC nicht gefunden, optional, von Hand |
| J4 | Lötpunkte UART2 | nur Pads |
| H1, H2 | Bohrungen 3,7 mm | kein Bauteil |

Seit 29.12.2026 stehen diese Teile weder in der JLCPCB-Stückliste noch in den
Bestückdaten (`HANDLOETEN` in `navplatine.py`, J4 über DNP). J1 und BT1 listet die CI in
`navplatine-handloeten.csv`. Gebohrt werden H1 und H2 trotzdem.

U1 ZED-F9P bleibt mit C5120257 (ZED-F9P-04B) in der Stückliste. Wer ein eigenes Modul
einlötet, wählt U1 in der JLCPCB-Vorschau ab.

Die übrigen Teile haben eine Nummer, darunter die U.FL-Buchse Hirose U.FL-R-SMT-1 (C88374), der Hall-Schalter DRV5033FAQDBZR (C2869057, Extended), die USB-C-Buchse J2 (C165948) und die Drossel LQG15HS47NJ02D (C97998).
