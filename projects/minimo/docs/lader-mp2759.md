# Lader MP2759A (Hauptplatine)

Stand 30.11.2026: vollständig geroutet, ohne Handarbeit (feste Layout-Bausteine, Pin-Tausch am STM32, Fan-out); Verbinder an der zugänglichen Schmalseite. Ziel war zu prüfen, ob sich die Hauptplatine mit dem
kleineren Lader MP2759A (nur Buck, FETs integriert) besser routen lässt.
Entschieden am 28.11.2026: MP2759A. Die BQ25756-Platine ist am 04.12.2026
entfernt worden (in der Git-Historie bis Commit fff7f2d). Vergleich beim Entwurf:

| | BQ25756 (entfernt) | MP2759A |
|---|---|---|
| Dateien | (entfernt) | `kicad/hauptplatine_mp2759.*` |
| Erzeugen | (entfernt) | `uv run hauptplatine.py` |
| Layout | (entfernt) | `sh tools/route_board.sh` |
| Bauteile Ladeschaltung | 47 | 27 (21 Lader + 6 Akkustrommessung) |
| Bauteile gesamt | 248 | 228 |
| Fläche der Ladeschaltung (Courtyards) | 651 mm² | 399 mm² |
| Offene Verbindungen nach Freerouting + Restrouter | 47 | **0** (Durchläufe davor: 33, 26, 18, 12, 11) |
| Randabstandsfehler | 8 | 0 |
| davon an der Ladeschaltung | ca. 12 | 0 |

Sechster Durchlauf (30.11.2026), Nav-Buchse:

- **J10 stehend** (Micro-Fit 3.0 2×2, Molex 43045-0412 statt liegend
  43045-0400): Die liegende Buchse zeigte zur Längsseite und war im
  eingebauten Zustand nicht steckbar. Jetzt wird das Kabel von oben gesteckt.
  J10 sitzt rechts neben dem Stoppsensor U9, damit ist auch die
  Courtyard-Überlappung U9/J10 weg.
- Fan-out jetzt auch für BOOT0 am STM32, Freerouting mit 40 statt 25
  Durchgängen (sonst 1 bis 3 offen am STM32).
- `rest_cleanup.py thermal`: Pads, deren Wärmefallen-Stege nur in eine von
  Vias abgeschnittene Flächeninsel führen (DRC starved_thermal, hier ein
  GND-Pin des Pi-Steckers), werden voll an die Fläche angebunden.
- Ergebnis: **0 offen, keine DRC-Fehler**. Warnungen: Silk, 3 JP-Attribute,
  6 lose Enden an Stichen.

Fünfter Durchlauf (30.11.2026), Einbau im Gehäuse:

- **Verbinder an die freie Schmalseite:** Im Mäher sind beide Längsseiten
  und die Lasche nicht zugänglich. Der Verbinder der Folientastatur (J2,
  Molex 200528-0160, FFC 16-polig, 1,0 mm, liegend, Kabel von außen) und die
  USB-C-Buchse (J12, HRO TYPE-C-31-M-12, liegend) sitzen jetzt an der
  Schmalseite gegenüber der Lasche, beide mit der Öffnung zum Rand. TVS und
  ESD-Schutz liegen direkt daneben.
- **Sperrzone um die Pi-Bohrungen:** Der Abstandshalter (M2,5, Sechskant
  5 mm, über Eck 5,8 mm) braucht rund 3 mm Radius. Bauteile halten 3,3 mm,
  Kupfer 3,1 mm Abstand zur Bohrungsmitte. `make_board.py` bricht ab, wenn
  ein Courtyard in eine Sperrzone ragt (`check_hole_clearance`). Davon
  betroffen waren L6 und C61 am Lader sowie U6/C49 (Treiber M2), die
  Treiber-Bausteine M2 und M3 sind deshalb verschoben.
- **Fan-out an der IMU** wie am STM32, sonst waren CS, MISO und INT2 von den
  Motorleitungen eingeschlossen.
- **Baustein USB-C:** die doppelten D+/D−-Pads sind fest verbunden (D−
  unter dem Gehäuse, D+ auf der Innenseite), sonst blieb ein D+-Pad offen.
- Ergebnis: wieder **0 offene Verbindungen, keine DRC-Fehler**. Warnungen wie
  im vierten Durchlauf (Silk, Courtyard U9/J10, 2 PTH im Courtyard,
  3 JP-Attribute) und 6 lose Enden an Stichen.

Vierter Durchlauf (30.11.2026), Ziel: 100 % automatisch, damit Änderungen an
der Schaltung keine Handarbeit im Layout nach sich ziehen:

- **Feste Layout-Bausteine** (`tools/drv_block.py`): Für den DRV8316 ist die
  Beschaltung einmal festgelegt (C_FLY, C_CP, C_VM, Buck-Spule und C_BK,
  C_VREF, C_AVDD) samt Pin-Ausgängen und Vias: INHx auf Vias, INLx als Kamm
  auf F.Cu mit Via für DRV_EN, SOx nach oben, OUTx paarweise zusammen,
  nSLEEP/nFAULT/DRVOFF je auf ein Via, GND-Pins ins Thermal-Pad.
  `make_board.py` setzt den Baustein für alle drei Treiber und sperrt ihn.
  Ebenso für den MP2759A: C_IN, Schottky, C_PMID, C_BST, Spule und Shunt
  fest, IN/PMID/SW/BST/PGND kurz am IC, Kelvin-Leitungen CSP/BATT über B.Cu.
  Dazu VDD/VDDIO der IMU unter dem Gehäuse verbunden.
- **Pin-Tausch am STM32** (`tools/pin_swap.py`): wählt an einer platzierten
  Platine, welcher der drei Pinsätze (PWM-Timer, Hall-Timer, ADC) zu welchem
  Motor gehört, die Reihenfolge der Phasen und die nFAULT-Pins, so dass die
  Luftlinien kurz sind und sich wenig kreuzen (194 → 140 Kreuzungen).
  Ergebnis in `kicad/pin_swap_mp2759.json`, `hauptplatine.py` liest es.
  Tabelle für die Firmware: [pinbelegung-mp2759.md](pinbelegung-mp2759.md).
- **Fan-out am STM32:** jeder Signalpin bekommt einen kurzen Steg auf ein
  Via, abwechselnd in zwei Reihen. Vorher blieb von Lauf zu Lauf genau ein
  eingeschlossener Pin offen (M3_IB, +3V3). Ungenutzte Vias entfernt
  `tools/rest_cleanup.py dangling` am Ende wieder.
- **Sperrflächen um die Bohrungen:** Freerouting kennt die Kreise auf
  Edge.Cuts nicht und legte Bahnen zu dicht daran; deren Entfernen hatte
  zuvor neue offene Stellen erzeugt.
- **Restrunden:** nach jeder Runde des Rasterrouters werden nur noch dessen
  eigene neue Bahnen mit DRC-Fehler entfernt (`rest_cleanup.py rmnew`).
- U9 sitzt jetzt direkt 0,3 mm weiter rechts (statt `move_fp.py` danach).
- Verlauf: 11 → 4 (Treiber-Baustein) → 5/3 (Lader-Baustein, Sperrflächen)
  → 1 → **0** (Fan-out am STM32). Freerouting 2.1 lokal getestet: nach 2 h
  und 150 Durchgängen noch rund 90 offen, daher weiter 1.9.
- DRC: keine Fehler. Warnungen wie bisher (Silk, Courtyard U9/J10,
  2 PTH im Courtyard, 3 JP-Attribute) und 9 lose Enden an Stichen, an die
  der Router mitten auf der Bahn angeschlossen hat.

Dritter Durchlauf (28.11.2026):

- **Alle Widerstände, Kondensatoren und LEDs in 0603** (nur in der Variante,
  Elkos, Shunts und Leistungsteile unverändert).
- **Aufgelockert:** Packabstand 1,8 statt 1,2 mm, Abstand an den IC-Pads
  0,8 mm, an den DRV8316 1,0 mm. Die Vorgaben an den ICs (NEAR-Reihenfolge,
  Kelvin, kurze Schleifen) bleiben.
- **Restrouter** kann jetzt alle Signallagen und fädelt zuletzt mit
  Mindestmaßen (0,15 mm Bahn/Abstand) aus. Bahnen mit Randfehlern an den
  Montagelöchern werden entfernt und neu geroutet.
- **6 Lagen getestet** (`MINIMO_LAGEN=6`, In1 GND, In4 VBAT, In2/In3 Signal):
  25 offen, also kaum besser als 4 Lagen mit der alten Platzierung. Nicht
  übernommen.
- **Weitere Versuche ohne Gewinn:** kurze Verbindungen an den ICs vorab
  routen und für Freerouting sperren (30 offen), Neulauf mit verschobener
  Nav-Buchse (26 offen, Freerouting streut von Lauf zu Lauf). Freerouting 2.x
  lief hier nicht. Übernommen bleibt der Stand mit 18 offen.
- **Nacharbeit 29.11.2026 (18 → 12 offen):**
  - `tools/gnd_ep.py`: Die GND-Pins der DRV8316 (U5–U7) und des MP2759A (U2)
    gehen mit einem kurzen Stich nach innen ins Thermal-Pad, statt mit einem
    eigenen Via nach außen. Das spart 25 Vias direkt an den Pinreihen, dort
    passen jetzt die Ausgänge der Nachbarpins (u. a. alle 5V_HALL).
  - `rest_route.py`: feineres Raster (`REST_RES=0.05`), Suche nur im Fenster
    um die Endpunkte (`REST_WIN`), Pads ohne Aufrundung um eine Zelle. Mit
    `REST_RIPUP=1` darf der Router fremde Bahnen gegen Aufpreis kreuzen und
    räumt sie weg (höchstens `REST_RIP_MAX`); `rest_apply.py` entfernt sie,
    die nächste Runde verbindet neu. Brachte hier nach Rücknahme schlechter
    Runden keinen weiteren Gewinn.
  - `tools/move_fp.py`: U9 (Hall der Stopptaste) 0,3 mm von J10 weg, die
    Bahnen an den Pads ziehen mit. Abstandsfehler behoben, die Courtyards
    überlappen weiter (Gehäuse der liegenden Micro-Fit-Buchse über dem SOT).
- **Gezielte Nacharbeit (`tools/local_rip.py`, 29.11.2026):** je offene
  Stelle die fremden Bahnen im Umkreis 0,8–1,8 mm wegräumen, die Stelle zuerst
  und dann die weggeräumten Netze neu routen (Raster 0,025 mm, Via 0,5 mm),
  nur übernehmen, wenn weniger offen und keine neuen DRC-Fehler. Ergebnis:
  DRV_EN an U5 teilweise gelöst, 12 → 11. Sehr langsam (rund 2 h für eine
  Runde über alle Stellen).
- **Rest: 11 offen.** An den DRV8316: DRV_EN zwischen den INLx-Pins von U5
  (1), Ladungspumpe CP/CPH (3), Buck SW_BK zur Spule (3),
  SOB_RAW (1). Lader: PMID (1). Lange Leitungen STM32 → Motor 2/3: M2_IA,
  M3_PWM_B (2).
- **Hall-Versorgung aus +5V statt aus dem DRV8316-Buck (29.11.2026 getestet,
  nicht übernommen):** Der Buck lässt sich in der Hardware-Variante
  (DRV8316CT) nicht abschalten. Laut TI muss er auch ungenutzt bestückt sein,
  mit 22 Ω statt Spule und 22 µF, sonst meldet er BUCK_UV und nFAULT geht auf
  Low ([TI-E2E-FAQ](https://e2e.ti.com/support/motor-drivers-group/motor-drivers/f/motor-drivers-forum/1100639/faq-integrated-buck-regulators-in-the-8316-family)).
  So umgesetzt (22 Ω 0603, Hall-Lötbrücken an +5V) und neu geroutet: 22 offen
  statt 12, weil die neue +5V-Verteilung zu den drei Motoren dazukommt und
  Freerouting von Lauf zu Lauf stark streut. Daher bleibt die Spule.
- **Weitere Idee:** PWM/ADC-Pins am STM32 tauschen, umgesetzt im vierten
  Durchlauf.

Zweiter Durchlauf (nur Variante, `MINIMO_LADER=mp2759` in `tools/make_board.py`):

- **Footprint** `MPS_FCQFN-19_3x3mm_P0.4mm` nach dem Land Pattern im Datenblatt
  (S. 21), Pinfolge aus der Unteransicht gespiegelt und gegengeprüft. Link zum
  Datenblatt: `datasheets/mps/MP2759A.md`.
- **Platzierung nach Datenblatt-Vorgaben:** Lader, 5 V (LMR33640), 3,3 V
  (AP63203), die drei DRV8316 und die Abblockkondensatoren des STM32 werden
  nicht mehr in Regionen gepackt, sondern je Teil direkt an das IC-Pad mit
  dem gemeinsamen Netz gesetzt (`NEAR` in make_board.py, Reihenfolge =
  Wichtigkeit: PMID-Kondensator, Eingang, BST, Spule, ...). Der STM32 steht
  gerade statt um 45° gedreht.
- **Kelvin-Shunts:** 5 mΩ als WSK2512 und RSNS 20 mΩ als Ohmite LVK12 mit
  4 Pads, die Messleitungen (IBAT_SP/SN, CHG_CSP/CHG_BATT) sind eigene Netze.
- **GND-/VBAT-Vias vor dem Routing:** `fanout_planes.py --vorab` setzt 167
  gesperrte Vias direkt an die Pads, Freerouting routet drumherum.
- **Ladernetze 0,5 mm** (DOCK_IN, PMID, SW, LOUT) statt 1 mm, passen an die
  0,25-mm-Pads ohne Verjüngung.

Ergebnis: Die GND/VBAT-Anbindungen sind bis auf eine gelöst. Die 26 offenen
Stellen liegen jetzt vor allem direkt an den DRV8316 (Ladungspumpe CP/CPH,
Buck SW_BK, Strommessausgänge, 9 Stück), bei langen PWM-Leitungen vom STM32 zu
Motor 3 (5) und am Lader (3). Vermutete Ursache an den Treibern: Die
vorab gesetzten Vias und die eng gesetzten Kondensatoren versperren die
Pin-Ausgänge. Nächster Schritt wäre, die Vias vom IC weg zu richten und an den
Treibern mehr Abstand zu lassen; die PWM-Leitungen von Motor 3 auf Timer-Pins
näher am Treiber legen.

## Schaltung

- **MP2759A** an DOCK_IN (nach Verpolschutz). Eingang 1 µF + Elko 47 µF/50 V
  (Datenblatt: ab 20 V Pflicht), Schottky B240A von IN nach PMID, PMID 2,2 µF,
  BST 100 nF, 10 µH (Isat > 5 A, wie Datenblatt), RSNS 20 mΩ (Kelvin,
  LVK12) zwischen Spule und VBAT, gemessen an CSP und BATT, BATT 10 µF (zusätzlich der 470-µF-Elko an VBAT, für 5S
  verlangt das Datenblatt ≥ 47 µF oder TVS), VCC 1 µF.
- **Werte** (Stationsnetzteil laut Typenschild 28 V / 1 A / 28 VA, Minimo
  lädt laut Handbuch mit 1–1,5 A):
  | Größe | Beschaltung | Wert |
  |---|---|---|
  | Zellen | CELL 165k | 5S |
  | Ladeschluss | VB 64,9k (OTP Standard 4,15 V) | 20,75 V |
  | Ladestrom | ISET 82k, RSNS 20 mΩ | 1,17 A |
  | Eingangsstrom | ILIM 91k | 0,88 A (Netzteil 28 V / 1 A) |
  | Eingangsspannung halten | VLIM 68k / 3,6k | 23,9 V (über 20,75 V + 2,4 V Reserve) |
  Der Eingangsstrom begrenzt: bei 28 V × 1 A kommen am Akku (20 V) rund
  1,2 A an, abzüglich der Systemlast (Pi, STM32).
- **System bleibt am Akku.** Der Lader speist VBAT; sein RSNS misst Akku- und
  Systemstrom zusammen, die eigene Ladeabschaltung greift deshalb nicht
  sicher. Die Firmware misst den Akkustrom am vorhandenen 5-mΩ-Shunt
  (VBAT → BAT_PROT) mit einem **INA181A3** (Verstärkung 100, REF 1,65 V,
  ±3,3 A, RC 1k/100 nF) an **PC4** (ADC2_IN5) und beendet das Laden.
  (Der STM32-Opamp scheidet aus: der Shunt liegt auf 15–21 V.)
- **Laden aus:** 2N7002 zieht VLIM unter 0,8 V, Gate an **PD10** (High = aus,
  100k Pull-down, wie ~CE beim BQ: ohne Firmware wird geladen).
- **NTC** des Laders fest 10k/13k an VCC (57 %, mittig zwischen VWARM 48 % und
  VCOOL 66 %); den Akku-NTC
  wertet weiter der STM32 aus.
- **STAT → PD4, ~ACOK → PD3** (interne Pull-ups). PF0, PD1, PD7 werden frei (jetzt Folientastatur).
- **TVS an den Ladekontakten SMBJ28CA** (in der BQ-Platine weiter SMBJ33CA).
  Die SMBJ33CA klemmt bei vollem Pulsstrom bis 53 V, der MP2759A verträgt
  45 V abs. max. Die SMBJ28CA sperrt bis 28 V, bricht ab 31,1 V durch und
  klemmt bei vollem Pulsstrom bei 45,4 V; bei den kleinen Energien vom
  Stationsnetzteil bleibt sie deutlich darunter. Die 28,4 V Leerlauf der
  Station liegen knapp über der Sperrspannung, aber unter dem Durchbruch
  (nur µA Leckstrom). Gleicher Footprint (SMB).

## Offene Punkte

- [x] Footprint nach Datenblatt (S. 21) statt Platzhalter
- [x] Alle Verbindungen automatisch geroutet (30.11.2026)
- [x] Courtyard U9/J10: erledigt, J10 ist jetzt stehend und sitzt neben U9
- [ ] Firmware: Pinbelegung nach [pinbelegung-mp2759.md](pinbelegung-mp2759.md)
- [ ] Station unter Last messen: Bei vollem Akku braucht der Lader 23,3–24,0 V
      an den Kontakten (VLIM hält 23,9 V).
- [ ] Ausgabe mit 4,15 V/Zelle hängt an der OTP-Variante (Standard 4,15 V,
      sonst 4,1 V) – beim Bestellen die Endung prüfen.
- [x] Entscheidung BQ25756 oder MP2759A: MP2759A, BQ25756-Platine gelöscht.

Stoppsensor (19.12.2026): U9 sitzt wieder genau an der am Original gemessenen
Stelle (`kontur.STOP_SENSOR`, ohne die früheren Versätze 1,0 mm nach innen und
0,3 mm nach rechts; die stammten noch aus der Zeit der liegenden Nav-Buchse).
J10 (stehend) bleibt, wo sie ist: zwischen den Courtyards von U9 und J10 liegen
0,9 mm.
