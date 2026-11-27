# Testvariante: Lader MP2759A statt BQ25756

Stand 27.11.2026. Ziel war zu prüfen, ob sich die Hauptplatine mit dem
kleineren Lader MP2759A (nur Buck, FETs integriert) besser routen lässt. Die
Variante liegt neben der BQ25756-Platine und ersetzt sie nicht:

| | BQ25756 (Standard) | MP2759A (Testvariante) |
|---|---|---|
| Dateien | `kicad/hauptplatine.*` | `kicad/hauptplatine_mp2759.*` |
| Erzeugen | `uv run hauptplatine.py` | `uv run hauptplatine.py --mp2759` |
| Layout | `sh tools/route_board.sh` | `MINIMO_LADER=mp2759 sh tools/route_board.sh` |
| Bauteile Ladeschaltung | 47 | 27 (21 Lader + 6 Akkustrommessung) |
| Bauteile gesamt | 248 | 228 |
| Fläche der Ladeschaltung (Courtyards) | 651 mm² | 390 mm² |
| Offene Verbindungen nach Freerouting + Restrouter | 47 | **33** |
| davon an der Ladeschaltung | ca. 12 | 4 (alle direkt am QFN) |

Beide Stände sind gleich erzeugt (make_board.py, Freerouting 1.9, finish_board,
fanout_planes, rest_dump/rest_route/rest_apply). Die übrigen offenen Stellen
sind dieselben wie bei der BQ-Platine (GND/VDD am STM32-QFP, Kondensatoren an
den Motortreibern, ein USB-Paar). Die Ladeschaltung sitzt jetzt im Bereich
x 41–68 mm oben links, der Streifen x 68–86 mm (bisher Leistungsstufe des
BQ25756) ist frei. Weitere DRC-Meldungen wie bei der BQ-Platine: 10
Randabstände (BQ: 8), J10/U9 zu nah, Silkscreen.

**Ergebnis:** Alles ist routbar, die Ladeschaltung selbst bis auf die vier
Anschlüsse direkt am QFN (IN, SW, AGND, BST-Kondensator). Das sind
Leistungsnetze mit 1 mm Klasse, die am 0,25-mm-Pad nicht verjüngt werden
können; sie werden in KiCad von Hand als kurze Flächen/Bahnen gelegt.

## Schaltung

- **MP2759A** an DOCK_IN (nach Verpolschutz). Eingang 1 µF + Elko 47 µF/50 V
  (Datenblatt: ab 20 V Pflicht), Schottky B240A von IN nach PMID, PMID 2,2 µF,
  BST 100 nF, 10 µH (Isat > 5 A, wie Datenblatt), RSNS 20 mΩ zwischen
  CSP und BATT, BATT 10 µF (zusätzlich der 470-µF-Elko an VBAT, für 5S
  verlangt das Datenblatt ≥ 47 µF oder TVS), VCC 1 µF.
- **Werte** (Stationsnetzteil laut Typenschild 28 V / 1 A / 28 VA, Minimo
  lädt laut Handbuch mit 1–1,5 A):
  | Größe | Beschaltung | Wert |
  |---|---|---|
  | Zellen | CELL 165k | 5S |
  | Ladeschluss | VB 64,9k (OTP Standard 4,15 V) | 20,75 V |
  | Ladestrom | ISET 80,6k, RSNS 20 mΩ | 1,19 A |
  | Eingangsstrom | ILIM 80,6k | 0,99 A |
  | Eingangsspannung halten | VLIM 182k / 10k | 23,0 V |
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
- **NTC** des Laders fest 10k/10k an VCC (normaler Bereich); den Akku-NTC
  wertet weiter der STM32 aus.
- **STAT → PD4, ~ACOK → PD3** (interne Pull-ups). PF0, PD1, PD7 werden frei.
- TVS an den Ladekontakten bleibt SMBJ33CA. Das Datenblatt nennt für 28 V
  Eingang selbst eine 33-V-TVS (1SMA33A), die Klemmspannung bei vollem
  Pulsstrom liegt aber über den 45 V abs. max. des MP2759A. Für ein
  Netzteil mit kurzem Kabel vermutlich unkritisch, aber offen.

## Offene Punkte

- [ ] **Footprint ist ein Platzhalter** (`MPS_FCQFN-19_3x3mm_Platzhalter`):
      Pinfolge und Pads sind angenommen, weil das Landmuster im Datenblatt
      (S. 22) nur als Bild vorliegt. Vor einer Bestellung ersetzen, danach
      neu routen.
- [ ] Station unter Last messen: Bei vollem Akku braucht der Lader 22,3–23,4 V
      an den Kontakten (VLIM hält 23 V).
- [ ] Ausgabe mit 4,15 V/Zelle hängt an der OTP-Variante (Standard 4,15 V,
      sonst 4,1 V) – beim Bestellen die Endung prüfen.
- [ ] Entscheidung BQ25756 oder MP2759A; danach die andere Variante löschen.
