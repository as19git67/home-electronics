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

Molex Micro-Fit 3.0 2×2, **liegend** (43045-0400, Zinn, LCSC C122413), Öffnung
zur rechten Schmalseite, damit das Kabel durch die Gehäusewand kommt. Belegung
und Kabelstecker (43025-0400) 1:1 wie an J10 der Hauptplatine. J9 der
Wetterstation ist seit dem 18.12.2026 2×3 (Verwechslungsschutz): Kabel
J9 Pin 1/2/4/5 → J1 Pin 1/2/3/4, am J9-Ende Gehäuse 43025-0600.

| Pin | Signal | auf der Nav-Platine |
|---|---|---|
| 1 | +5 V | über Schottky B5819W auf den LDO |
| 2 | TX Host → F9P | 1 kΩ → **UART1 RXD** (Pad 43) |
| 3 | GND | |
| 4 | RX Host ← F9P | 100 Ω ← **UART1 TXD** (Pad 42) |

ESD-Schutz USBLC6-2SC6 direkt am Stecker (beide Datenleitungen und +5 V).

**UART1 statt UART2:** UART1 kann alle Protokolle (UBX, NMEA, RTCM3, SPARTN
ein und aus). UART2 kann UBX erst ab Firmware HPG 1.30 und laut u-blox nicht
alle UBX-Funktionen (Firmware-Update, Safeboot); u-blox rät davon ab, UART2 als
einzige Schnittstelle zum Host zu nutzen. Der Pi bekommt also Positionen (UBX)
und schickt RTCM auf derselben Leitung; an der Wetterstation gibt UART1 die
RTCM-Daten aus. UART2 liegt nur auf Lötpunkten. Standard nach dem Einschalten:
38400 Baud (in u-center umstellen, z. B. 115200 oder 460800, und im Flash
speichern).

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

- **SMA-Buchse** (Amphenol 132289, Kantenmontage) an der linken Schmalseite,
  auf einer Linie mit RF_IN (Pad 2). SMA passt ohne Adapter an übliche L1/L2-Antennen
  (z. B. u-blox ANN-MB). Annahme: Antennenkabel mit SMA-Stecker vom Gehäusedeckel
  bzw. Dach. U.FL wäre kleiner, ist aber mechanisch empfindlich und hält im
  vibrierenden Mäher schlechter.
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
  Buchse zu RF_IN, mit kurzen Stichen zu ESD-Diode und Drossel. **Bei der Bestellung Lagenaufbau JLC04161H-7628 wählen**, sonst stimmt die Impedanz nicht. Die Strecke Buchse–RF_IN ist ca.
  20 mm lang (der linke Schraubdom liegt dazwischen, der F9P sitzt daneben);
  bei 50 Ω ist der Verlust darauf vernachlässigbar (unter 0,1 dB).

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

- **86,5 × 33 mm**, 4 Lagen (F.Cu Signale + GND, In1 durchgehend GND als
  HF-Bezug ohne Leiterbahnen, In2 Signale + GND, B.Cu Signale + GND), 1,6 mm.
- Gehäuse: Hutschienengehäuse **Camdenboss CNMB/2** (2 TE, 36 mm breit). Die
  Platine ist dort die liegende Platine A auf dem Boden (86,5 × 33 mm laut
  Katalog). Maßzeichnung „CNMB-2-2“ (nur Link, nicht im Repo):
  [Farnell 2341019.pdf](https://www.farnell.com/cad/2341019.pdf).
- Zwei Bohrungen **Ø 3,7 mm** (nicht durchkontaktiert) diagonal auf den beiden
  Schraubdomen im Gehäuseboden: laut Zeichnung (Ansicht BASE) mittig, **50 mm
  längs und 21 mm quer** auseinander, also bei (−25 / −10,5) und (+25 / +10,5) mm
  von der Platinenmitte (links oben und rechts unten, Bestückungsseite von oben).
  Befestigung mit Blechschrauben Nr. 6 × 1/4" (Ø 3,5 mm, Camdenboss CNMB/S); die
  Dome haben ein Ø-3-mm-Kernloch. Rundum 4 mm um die Bohrung ist frei.
- Zwei weitere Bohrungen **Ø 2,7 mm (M2,5)** für den Einbau im Mäher, gestapelt
  über dem Raspberry Pi (H3, H4): **58 mm** auseinander wie die Pi-Bohrungen, auf
  einer Linie 3,5 mm vom unteren Rand, bei (−26 / +13) und (+32 / +13) mm von der
  Platinenmitte (um 3 mm nach rechts versetzt, damit zu H2 genug Abstand bleibt).
  Die Platine sitzt dort mit der flachen Unterseite nach unten (alle Bauteile
  oben) auf Abstandsbolzen M2,5, die statt der Pi-Schrauben in die beiden
  Pi-Bolzen einer Längsseite geschraubt werden (Pi kopfüber, siehe
  [hauptplatine.md](hauptplatine.md)). Bolzenhöhe mindestens 8 mm, damit die
  Lötstifte von J1/J2 und die Unterseite des Pi (microSD) frei bleiben. Die
  Platine reicht dann über die Schmalseite des Pi ohne USB-Buchsen hinaus.
  Die Bohrungen stören im Hutschienengehäuse nicht.
- Kanten: links (Schmalseite) die SMA-Buchse, rechts der liegende Host-Stecker
  J1 (oben) und die USB-C-Buchse (Mitte), beide bündig mit der Kante. Die
  Schmalseiten liegen unter den Klemmenbereichen des Gehäuses; die Löcher in den
  Gehäusewänden für SMA, Stecker und USB-C werden von Hand gebohrt bzw. gefeilt.
  Zwischen Platinenkante und Gehäuse-Außenmaß (90 mm) sind je ca. 1,75 mm.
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
- `kicad/navplatine.kicad_dru`: Die SMA-Buchse (Kantenmontage) darf bis an die Kante reichen, sonst gilt 0,3 mm.

## Antenne im Mäher

Die Antenne sitzt innen unter dem Kunststoffdeckel (eine Antenne außen bleibt an
Büschen hängen): eine flache L1/L2-Patch-Antenne, Oberseite nach oben, auf einem
Blech als Massefläche (ca. 10 cm), am Chassis befestigt (der Deckel ist beweglich,
er ist der Stoßfänger), möglichst über der Hinterradachse und weit weg vom Pi 4.
Kandidaten: u-blox ANN-MB-00 (82 × 60 × 22,5 mm, 5 m Kabel) oder Taoglas
AGPSF.36G.07.0100C (35 × 35 × 11 mm, U.FL, braucht ein Übergangskabel auf SMA).
Den Versatz der Antenne zur Achsmitte in OpenMower eintragen. Reine L1-Antennen
passen nicht (RTK-Fix mit L1/L2 deutlich schneller und stabiler).

## Offene Punkte

- [ ] Wandausschnitte im CNMB/2 für SMA, J1 und USB-C am Muster anzeichnen
      (Lage aus dem Layout; Höhe der Platine laut Zeichnung 10,5 mm über dem Boden)
- [ ] Antennentyp bestätigen (aktiv, L1/L2, 3,3 V; Kandidaten siehe „Antenne im Mäher“)
- [ ] Mäher: freie Höhe unter dem geschlossenen Deckel über dem Pi messen (Stapel
      Hauptplatine + Pi kopfüber + Bolzen + Nav-Platine grob 35–40 mm) und Platz
      für die Patch-Antenne (ca. 25 mm bei der ANN-MB)
- [ ] LCSC-Nummern für ZED-F9P, SMA-Buchse, MS621FE, PESD0402-140, LQG15HS47NJ02,
      BAT54WS, LEDs ergänzen (bisher nur sichere Basisteile)
- [ ] Wetterstation: F9P an J9 auf UART1 konfigurieren (nicht UART2)
