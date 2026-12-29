# Nav-Platine (ZED-F9P)

RTK-GNSS-Empfänger u-blox **ZED-F9P** auf einer eigenen kleinen Platine. Im
Mäher hängt sie per Kabel an **J10** der Hauptplatine, an der Wetterstation
an **J9** (RTK-Basis). Keine IMU, kein Mikrocontroller (siehe
[erkenntnisse.md](erkenntnisse.md), Abschnitt Platinenaufteilung).

- Schaltung: [`navplatine.py`](../navplatine.py) → `kicad/navplatine.kicad_sch`
- Layout: [`tools/make_nav_board.py`](../tools/make_nav_board.py) (Platzierung),
  [`tools/route_nav.sh`](../tools/route_nav.sh) (Freerouting 2.x, vollautomatisch),
  [`tools/finish_nav_board.py`](../tools/finish_nav_board.py) (Flächen, Masseinseln)
  → `kicad/navplatine.kicad_pcb`

Datenblätter (nur Links, nicht im Repo):
[ZED-F9P Datenblatt](https://content.u-blox.com/sites/default/files/ZED-F9P-04B_DataSheet_UBX-21044850.pdf),
[ZED-F9P Integration Manual](https://content.u-blox.com/sites/default/files/ZED-F9P_IntegrationManual_UBX-18010802.pdf).

## Stecker J1 zum Host

Molex Micro-Fit 3.0 2×3, **stehend** (43045-0612, Zinn, von Hand gelötet, DigiKey
WM1791-ND): Im Mäher steckt die Platine in einer Führung, das Kabel kommt von
der Bauteilseite. Belegung wie J10 der Hauptplatine und J9 der Wetterstation,
das Kabel ist an beiden Enden gleich (Gehäuse 43025-0600, 1:1).

| Pin | Signal | auf der Nav-Platine |
|---|---|---|
| 1 | +5 V | über Schottky B5819W auf den LDO |
| 2 | TX Host → F9P | 1 kΩ → **UART1 RXD** (Pad 43) |
| 3 | Haube | Hall-Schalter (Open Drain) über 100 Ω, 1 nF |
| 4 | GND | |
| 5 | RX Host ← F9P | 100 Ω ← **UART1 TXD** (Pad 42) |
| 6 | frei | |

ESD-Schutz USBLC6-2SC6 direkt am Stecker (beide Datenleitungen und +5 V).

**UART1 statt UART2:** UART1 kann alle Protokolle (UBX, NMEA, RTCM3, SPARTN
ein und aus). UART2 kann UBX erst ab Firmware HPG 1.30 und laut u-blox nicht
alle UBX-Funktionen (Firmware-Update, Safeboot); u-blox rät davon ab, UART2 als
einzige Schnittstelle zum Host zu nutzen. Der Pi bekommt also Positionen (UBX)
und schickt RTCM auf derselben Leitung; an der Wetterstation gibt UART1 die
RTCM-Daten aus. UART2 liegt nur auf Lötpunkten. Standard nach dem Einschalten:
38400 Baud (in u-center umstellen, z. B. 115200 oder 460800, und im Flash
speichern).

## Hall-Schalter der Haube

Im Mäher sitzt die Nav-Platine an der Stelle der Service-Platine mit der
USB-Buchse („Loop Sensor Board“, Empfänger für den Begrenzungsdraht, mit RTK
nicht mehr nötig). Über ihr sitzt ein Magnet in der Haube. Das Original hat
dort einen Hall-Schalter TDK HAL1503 (Aufdruck „1503“, unipolar, Open Drain,
typ. 5,5 mT ein / 3,7 mT aus): Wird die Haube angehoben **oder seitlich
verschoben** (Stoß), wird das Feld schwächer und der Schalter fällt ab
(gemessen 21.12.2026). Damit ersetzt dieser eine Sensor die vier vorläufig
geplanten Säulen-Sensoren der Hauptplatine.

- **DRV5033FAQDBZR** (TI, omnipolar, Open Drain, typ. 3,5 mT ein / 2 mT aus,
  2,7 mA, LCSC C2869057): Der HAL1503 ist bei JLCPCB nicht lieferbar.
  Omnipolar, damit die Polung des Magneten egal ist. Er schaltet etwas
  empfindlicher als das Original, also bei einer etwas größeren Bewegung ab.
  Wer genau das Originalverhalten will, lötet den HAL1503 von der alten Platine
  um (gleiches Gehäuse SOT-23; Pinbelegung vorher im Datenblatt prüfen).
- Lage wie das Original: Mitte 4,5 mm von der Schmalseite mit der Nase und
  5,5 mm von der Längsseite gegenüber der Nase, auf der Bauteilseite.
- Ausgang Low, solange der Magnet darüber steht. Auf der Hauptplatine zieht 1 kΩ
  die Leitung hoch und eine Schottky-Diode legt sie auf DRVOFF: Haube angehoben,
  verschoben, Kabel ab oder Nav-Platine fehlt → alle Endstufen aus, ohne
  Firmware. Die Firmware liest die Leitung an PE3 und meldet LIFT.
- An der Wetterstation ist Pin 3 von J9 frei, der Schalter stört dort nicht.

## Versorgung

- +5 V vom Stecker **oder** vom USB-C, je über eine Schottky-Diode (B5819W,
  ca. 0,3 V) auf `VIN`; beide gleichzeitig schaden nicht.
- **AP2112K-3.3** (600 mA, LDO): F9P braucht im Mittel unter 100 mA, die aktive
  Antenne 5–20 mA. Abblockung 10 µF + 1 µF direkt an VCC (Pads 33/34; u-blox: 1 µF direkt am Pin), keine
  Spule/Ferrit zwischen LDO und VCC (u-blox).
- Belastung am Host: unter 150 mA. Die Hauptplatine sichert J10 mit 0,5 A ab,
  die Wetterstation J9 mit 200 mA.

## USB-C (Konfiguration)

Direkt am USB des F9P, für u-center am PC (Firmware-Update, Konfiguration,
Survey-in der Basis), ohne die Platine auszubauen. CC1/CC2 mit 5,1 kΩ (Gerät),
ESD USBLC6-2SC6. Der USB-Teil des F9P (**V_USB**) bekommt 3,3 V aus einem
eigenen kleinen LDO (XC6206P332MR) nur bei gestecktem Kabel; ohne USB hält ein
100-kΩ-Widerstand V_USB auf GND (u-blox: V_USB ohne USB an GND). Über USB
versorgt läuft die ganze Platine samt Antenne.

## Antenne

- **U.FL-Buchse** (Hirose U.FL-R-SMT-1, LCSC C88374) links neben dem F9P, auf
  einer Linie mit RF_IN (Pad 2). Eine SMA-Kantenbuchse ragt über die Kante und
  passt nicht in die Führung im Mäher. Das Antennenkabel steckt direkt (z. B.
  Taoglas AGPSF.36G) oder über ein kurzes U.FL-auf-SMA-Kabel (ANN-MB, an der
  Wetterstation zur SMA-Durchführung). Das U.FL-Kabel mit einem Tropfen Kleber
  oder einer Schelle gegen Vibration sichern.
- **Bias-T** aus VCC_RF (= 3,3 V) wie in der u-blox-Referenz (Integration Manual
  R16, Bild 45 / Tabelle 42): 10 Ω Strombegrenzung, Drossel **47 nH Murata
  LQG15HS47NJ02** direkt am Knoten RF_IN/Antenne, 100 nF; die Antenne bekommt
  3,3 V. Kein Koppelkondensator vor RF_IN (die Referenz hat keinen). ESD-Diode
  PESD0402-140 (0,25 pF) an der Buchse. Drossel und ESD-Diode sind 0402: u-blox
  verlangt für die Drossel ≥ 300 mA und > 500 Ω bei 1–1,8 GHz, das erfüllt
  das genannte Teil (0402); eine 0603-Spule mit diesen Werten ist nicht belegt.
  Alle anderen Passiven sind 0603.
- Keine Antennenüberwachung: ANT_DETECT, ANT_OFF, ANT_SHORT_N bleiben offen
  (offenes ANT_DETECT meldet „Antenne angeschlossen“).
- HF-Leitung: koplanar mit Masse auf In1, Breite 0,35 mm (50 Ω bei JLCPCB
  4 Lagen, 0,21 mm Prepreg, er ≈ 4,4; Annahme Aufbau JLC04161H-7628), Abstand zur
  Massefläche 0,3 mm, Masse-Vias beidseits (je 12, an RF_IN direkt neben den GND-Pads 1 und 3).
  Die HF-Bahn legt `make_nav_board.py` vorab als gerade, gesperrte Bahn von der
  Buchse zu RF_IN, mit kurzen Stichen zu ESD-Diode und Drossel, und setzt den Via-Zaun. **Bei der Bestellung Lagenaufbau JLC04161H-7628 wählen**, sonst stimmt die Impedanz nicht. Die Strecke Buchse–RF_IN ist ca. 6 mm lang.

## Pufferzelle

**MS621FE** (Seiko, aufladbar, 3 V) an V_BCKP, geladen aus 3,3 V über BAT54WS
und 1 kΩ (ca. 3,0 V Ladeschluss), dazu 2,2 µF an V_BCKP (u-blox: mindestens
2 µF). Hält Uhrzeit, Almanach und Bahndaten, wenn
der Mäher aus ist (die 5-V-Schiene ist dann abgeschaltet): der F9P startet warm
und hat schneller wieder einen RTK-Fix. Ohne Zelle (nicht bestückt) läuft er
ebenfalls, startet dann aber kalt. Die kleine Zelle überbrückt nur einige Tage
(grobe Schätzung, Pufferstrom laut Datenblatt prüfen).

## Anzeigen und Lötpunkte

- LED grün: 3,3 V vorhanden
- LED orange an RTK_STAT: **an = RTK fixed**, blinkt = float, aus = kein RTK
- LED blau an TIMEPULSE: blinkt im Sekundentakt, sobald eine Position da ist
- J4 (nicht bestückt, 1×8, 2,54 mm): GND, 3V3, UART2 TXD, UART2 RXD,
  TIMEPULSE, EXTINT, RESET_N, SAFEBOOT_N. RESET_N und SAFEBOOT_N nur zur
  Wiederherstellung (SAFEBOOT_N beim Einschalten auf GND = Safeboot).
- D_SEL offen = UART/I2C (kein SPI); I2C und TX_READY sind nicht beschaltet.

## Layout

- **74 × 38,5 mm mit Nase**, Umriss wie die Service-Platine im Mäher (am Original
  gemessen): Sie steckt dort in einer Führung, beide Längsseiten **3,5 mm** tief
  in der Nut (ca. 1 mm Spiel). In diesen Streifen sitzen keine Bauteile, Bahnen
  und Vias sind dort gesperrt, nur die Masseflächen laufen durch.
- Nase: Schlitz in der Schmalseite, 8 mm tief, Mitte 6,2 mm von der
  Längsseite, 3,2 mm breit (Breite aus dem Foto geschätzt, am Original prüfen).
- 4 Lagen (F.Cu Signale + GND, In1 durchgehend GND als HF-Bezug ohne
  Leiterbahnen, In2 Signale + GND, B.Cu Signale + GND), 1,6 mm. Alle Bauteile
  auf der Bauteilseite.
- Bauteilseite, Nase links unten: links oben der Hall-Schalter, links die
  U.FL-Buchse, dann der F9P; oben Mitte J1 (stehend), rechts oben die
  Pufferzelle; rechts an der Schmalseite die **USB-C-Buchse** an der Stelle der
  alten USB-Buchse (Mitte 13,5 mm von der Längsseite mit der Nase, erreichbar
  durch den Gummipfropfen im Boden). Sie ragt 1 mm über die Kante (das Original
  2 mm; weiter geht nicht, die Schirmbeine brauchen Randabstand).
- Zwei Bohrungen **Ø3,7** (H1, H2) im Domraster des **CNMB/3**: 50 mm in
  Längsrichtung, 32,4 mm quer, diagonal (Zeichnung CNMB-3-KIT, Domen Ø3 für
  selbstschneidende Schrauben 3,5 mm, Pfeilerhöhe 5 mm). Die Platine ist zu
  schmal für den Rand der Gehäusewanne (innen 83,5 mm). Die Domen enden auf Höhe
  des Wannenbodens, deshalb **zwei Abstandsringe** (3,8 mm über dem Dom)
  aufstecken (Druckteil `projects/wetterstation/gehaeuse/stl/cnmb_abstandsring.stl`),
  sonst drücken die Lötstellen von J1 und der USB-Buchse auf den Boden; dazu
  Blechschrauben 3,5 × 9,5 mm. Die Bohrungen liegen auf ±16,2 mm im
  Randstreifen der Führung (dort keine Bauteile) und stören im Mäher nicht, die
  Führung hält die Platine. Die Platine (74 × 38,5 mm) liegt im erlaubten
  Bereich 86,5 × 50 mm des CNMB/3 ([Datenblatt](https://static.rapidonline.com/pdf/cnmb_series_v1.pdf)).
  Welche Diagonale die Domen im Gehäuse haben, ist aus der Unteransicht gelesen
  (oben rechts / unten links); bitte beim ersten Einbau prüfen.
- Die Platine passt nicht mehr ins CNMB/2 und nicht mehr gestapelt über den
  Pi (beides bis Dezember 2026, PR #50 und #70).
- Massefeld unter dem F9P: alle 48 inneren GND-Pads sind über die Fläche
  verbunden, 24 Vias dazwischen zu den inneren Lagen.
- Jedes GND-Pad außerhalb des F9P bekommt vor dem Routing per Skript einen
  kurzen Stich mit Via zu den Masselagen (`fanout_gnd`), Freerouting verlegt
  GND also nicht. Die Massefläche auf F.Cu, In2 und B.Cu entsteht erst nach dem
  Routing; Masseinseln ohne Via bekommen eins (`finish_nav_board.py`).
- Unter dem F9P liegen auf F.Cu keine Leiterbahnen (Sperrfläche), nur das Massefeld.
  Die vier Ecken des Moduls (dort sitzt die Pin-1-Markierung, eine Masseöffnung)
  sind auf F.Cu auch für Vias gesperrt (u-blox: kein Signal unter der Markierung).
  Auf In2 dürfen Signale unter dem Modul laufen: u-blox verlangt darunter nur eine
  Massefläche, und die liefert In1 durchgehend.
- Netzklassen: HF 0,35 mm (Netz `/ANT`), Versorgung 0,4 mm, Rest 0,2 mm. Die
  Muster brauchen den vollen Netznamen mit `/` (bis PR #23 griffen sie nicht,
  alle Bahnen waren 0,2 mm).
- Footprint `RF_GPS:ublox_ZED` gegen das Handbuch geprüft: Lage der Pads stimmt
  (Spalte 7,5 statt 7,45 mm, innerhalb der Toleranz).
- Ergebnis: 0 offene Verbindungen, keine DRC-Fehler; Warnungen nur für den
  Bestückungsdruck (überlappende Referenzen, Druck über Kupfer/Kante).
- Kleinteile werden per Skript in feste Bereiche gepackt; alles reproduzierbar mit
  `FREEROUTING=~/freerouting-2.1.0.jar KPY=<python mit pcbnew> sh tools/route_nav.sh`
  (Freerouting 2.1 ohne GUI und mit abgeschalteter Nutzungsstatistik, Dauer 1–7 min;
  Freerouting fragt beim Start nur die neueste Version bei GitHub ab).

## Antenne im Mäher

Die Antenne sitzt innen unter dem Kunststoffdeckel (eine Antenne außen bleibt an
Büschen hängen): eine flache L1/L2-Patch-Antenne, Oberseite nach oben, auf einem
Blech als Massefläche (ca. 10 cm), am Chassis befestigt (der Deckel ist beweglich,
er ist der Stoßfänger), möglichst über der Hinterradachse und weit weg vom Pi 4.
Kandidaten: u-blox ANN-MB-00 (82 × 60 × 22,5 mm, 5 m Kabel) oder Taoglas
AGPSF.36G.07.0100C (35 × 35 × 11 mm, U.FL, passt direkt an die U.FL-Buchse).
Die ANN-MB hat SMA und braucht ein Übergangskabel SMA-Buchse auf U.FL.
Den Versatz der Antenne zur Achsmitte in OpenMower eintragen. Reine L1-Antennen
passen nicht (RTK-Fix mit L1/L2 deutlich schneller und stabiler).

## Offene Punkte

- [ ] Umriss am Original prüfen (1:1-Ausdruck): Breite der Nase, Lage der
      USB-Buchse, freie Höhe über der Bauteilseite in der Führung (Original:
      Spule und USB-B ca. 11 mm hoch; J1 mit gestecktem Kabel ist höher)
- [ ] Erster Test: Mäher stoppt beim Anheben und bei seitlichem Druck auf die
      Haube (DRV5033 schaltet etwas empfindlicher als der HAL1503)
- [ ] CNMB/3 für die RTK-Basis: Domlage am Gehäuse prüfen (Diagonale), Höhe mit U.FL-Buchse und J1 gesteckt prüfen
- [ ] Antennentyp bestätigen (aktiv, L1/L2, 3,3 V; Kandidaten siehe „Antenne im Mäher“)
- [ ] LCSC-Nummern für ZED-F9P, MS621FE, PESD0402-140, LQG15HS47NJ02,
      BAT54WS, LEDs ergänzen (bisher nur sichere Basisteile)
- [ ] Wetterstation: F9P an J9 auf UART1 konfigurieren (nicht UART2)
