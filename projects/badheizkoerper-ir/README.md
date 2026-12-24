# badheizkörper-ir

IR-Steuerung für den Badheizkörper: Platine mit direkt aufgelötetem
ESP32-WROOM-32E, zwei IR-Sendedioden, Feuchte-/Temperatursensor SHT41,
beleuchtetem Taster, EnOcean TCM 310 und 230-V-Netzteil (RECOM RAC05-05SK),
für ein BOPLA-Steckergehäuse **SE 420 EU** (100 × 50 × 40 mm), Netzstecker oben.

Die Schaltung ist Code (`badheizkoerper_ir.py`, [SKiDL](https://github.com/devbisme/skidl)),
daraus wird ein KiCad-Schaltplan erzeugt; das Layout entsteht in KiCad. Alles läuft lokal, ohne Konto oder Cloud-Dienst.

Alle Pfade unten sind relativ zu diesem Ordner (`projects/badheizkoerper-ir/`).
Gemeinsam genutzt (siehe [README im Wurzelverzeichnis](../../README.md)):
Footprints und eigene Symbole in `../../lib/kicad/` (Bibliothek `esp-hardware`),
Python-Werkzeuge in `../../tools/`, Gehäusezeichnungen in `../../datasheets/`.

## Voraussetzungen

- [uv](https://docs.astral.sh/uv/)
- KiCad 9 oder 10 (liefert die Symbol- und Footprint-Bibliotheken)

Das Skript findet die KiCad-Symbole einer Standardinstallation unter macOS
automatisch. Sonst `KICAD_SYMBOL_DIR` auf den `symbols`-Ordner von KiCad setzen.

## Workflow

Das KiCad-Projekt liegt in `kicad/`.

1. Schaltplan aus dem Code erzeugen:

       uv run badheizkoerper_ir.py

   Legt beim ersten Lauf `kicad/badheizkoerper-ir.kicad_pro` sowie die
   Bibliothekstabellen `fp-lib-table`/`sym-lib-table` an (vorhandene Dateien
   werden nie überschrieben), ergänzt die gemeinsame Symbolbibliothek
   `../../lib/kicad/esp-hardware.kicad_sym` und schreibt den
   einblättrigen Schaltplan `kicad/badheizkoerper-ir.kicad_sch` (A3).
   Geprüft wird doppelt: SKiDL-ERC auf die Schaltung und eine Gegenprobe
   mit `kicad-cli`, die bestätigt, dass KiCad aus dem Schaltplan exakt
   dieselben Verbindungen liest.

2. `kicad/badheizkoerper-ir.kicad_pro` in KiCad öffnen, PCB-Editor starten.
   Die Hauptplatine `kicad/badheizkoerper-ir.kicad_pcb` liegt fertig vor:
   Kontur, Löcher, alle Bauteile platziert, Netzleitungen von Hand gelegt,
   Kleinspannung mit Freerouting geroutet, GND-Flächen auf beiden Lagen.
   **Ab hier wird das Board in KiCad weiterbearbeitet** (siehe „Platine“).

3. Nach Schaltungsänderungen: Schritt 1, dann im PCB-Editor
   **Werkzeuge → Leiterplatte aus Schaltplan aktualisieren** (F8). Die
   Symbol-IDs sind stabil (aus den festen Tags abgeleitet), Platzierung und
   Leiterbahnen bleiben erhalten; neue Bauteile von Hand platzieren.

Derselbe Lauf erzeugt auch das zweite, kleine Projekt **Tasterplatine**
(`kicad/tasterplatine.kicad_pro`, `.kicad_sch` und fertig geroutete
`.kicad_pcb`, liegt auch fertig im Repo). Sie ist eine eigene Platine und
wird separat bestellt (oder beim Fertiger als zweites Design im selben
Auftrag). Auf der Hauptplatine sitzt nur ihr Sockel J2 mit den vier
Langlöchern. Das Layout entsteht dort komplett aus dem Code
(`kicad_pcb_taster.py`) – Änderungen im Code machen, nicht in KiCad.
Beide Projekte teilen sich `../../lib/kicad/esp-hardware.pretty` und die Bibliothekstabellen.

## Platine (Hauptplatine)

Die erste Fassung der Hauptplatine wurde aus Code erzeugt und automatisch
geroutet; sie ist ein **Startpunkt zum Prüfen und Nacharbeiten**, kein
fertiges Fertigungsdatum.

- `tools/make_main_board.py` – Kontur SE 420 EU mit Sensorzunge, Löcher,
  Platzierung wie in der Platzstudie, Netzleitungen und Sensorzunge von Hand
  (gesperrt). Läuft mit dem Python von KiCad (pcbnew) und überschreibt ein
  vorhandenes Board nur mit `--force`.
- Routing der Kleinspannung: Freerouting (Specctra DSN/SES), Übernahme mit
  `../../tools/import_ses.py`, danach `tools/finish_main_board.py` (GND-Flächen).
- `kicad/badheizkoerper-ir.kicad_dru`: eigene DRC-Regeln – **8 mm** zwischen
  Netz (`/AC*`) und allem mit Kleinspannung, 1,5 mm zwischen L und N.
  KiCad lädt die Datei automatisch mit dem Projekt.

- `tools/route_main_board.sh` – alles in einem Rutsch neu erzeugen und routen
  (überschreibt das Board, braucht Freerouting 1.9 und das Python von KiCad).

Stand: **alle Verbindungen geroutet** (DRC: 0 offene Verbindungen). An den
engsten Stellen sind Leitungen im Skript vorverlegt und gesperrt
(`LV_TRACKS` in `make_main_board.py`), sonst bleibt Freerouting hängen:
- ESP_EN und +3V3 von den Modul-Pins 3 und 2 am rechten Rand: innen per Via
  auf die Unterseite und links an der Antennen-Sperrfläche vorbei nach unten.
- TCM 310: Das Modul sitzt 0,5 mm weiter innen, so entsteht ein Kanal zur
  Gehäusewand. Darin laufen IO26 (Reset, Pad 27) und GND (Pads 28, 31 → Pad 1).
- +5V zu C10 (Eingang des ESP-Spannungsreglers) und zwischen den beiden
  +5V-Pins des TCM-Reglers U2.
Das Ergebnis von Freerouting hängt auch von der Reihenfolge der Bauteile in
der Datei ab; ein Neu-Routing mit dem Skript kann also anders ausfallen.
Danach immer den DRC prüfen.

Kupfer zur Platinenkante: 0,2 mm (Regel in der `.kicad_dru`), die ESP-Pads
liegen bewusst 0,3 mm vom Rand.

Vor der Bestellung im PCB-Editor:
1. DRC laufen lassen (Prüfen → Designregelprüfung). Übrig bleiben nur
   Hinweise zum Bestückungsdruck (Beschriftung im Footprint der Klemme J2),
   zwei Courtyard-Überschneidungen
   Netzteil ↔ obere Befestigungslöcher (gewollt: Schraubenköpfe 0,8 mm neben
   dem Modul) und eine Wärmefalle an C13 mit nur einem Steg (unkritisch, das
   Pad hat zusätzlich eine eigene GND-Leitung).
2. Leitungsführung ansehen und glätten (Autorouter-Spuren sind eckig).
3. Bestückungsdruck: Referenzen setzt `tools/place_refs.py` (läuft am Ende
   von `tools/route_main_board.sh`) überlappungsfrei neben die Bauteile.
4. Gerber/Bohrdaten und Bestückdaten erzeugen (z. B. Plugin „Fabrication
   Toolkit“ für JLCPCB).

## Bestückung bei JLCPCB

Alle SMD-Teile tragen im Schaltplan ein Feld **LCSC** (Liste in
`badheizkoerper_ir.py`, `LCSC = {...}`); das Plugin „Fabrication Toolkit“
übernimmt es in die Stückliste. Module: ESP32-WROOM-32E-N4 (C701341)
und TCM310 868 MHz (C7067046, Pre-order – vorher bestellen, bis es unter
„My Parts“ liegt; nicht TCM310U = 902 MHz).
Der SHT41-AD1F-R2 (U1) hat C7461862 (Extended); „R2“ ist nur die Rollengröße.

Ohne LCSC-Nummer, also von Hand:
- bedrahtet: Netzteil PS1, IR-LEDs D1/D2, Stiftleisten J3/J4, Tasterplatine J2,
  Litzen J1, Antennendraht AE1

## Schaltplan

Der Schaltplan wird aus dem Code erzeugt (`kicad_schematic.py`) und ist
**Dokumentation und Grundlage für das Board**. Änderungen immer im
Python-Code machen und neu erzeugen – Handänderungen im Schaltplan würden
beim nächsten Lauf überschrieben.

- Position und Drehung jedes Bauteils stehen in `LAYOUT` in
  `badheizkoerper_ir.py`, Blocküberschriften und Hinweise in `NOTES`.
  Neue Bauteile brauchen dort einen Eintrag.
- Fluchtende Pins werden direkt verbunden (inkl. Abzweigen mit
  Verbindungspunkt), sonst über Netz-Labels bzw. Versorgungssymbole.
- Die Ausgabe ist deterministisch: gleicher Code ergibt eine byte-identische
  Datei, Git-Diffs zeigen also nur echte Änderungen.

## GPIO-Belegung

GPIO-Nummern wie beim bisherigen D1 mini; neu ist I²C für den SHT41 statt
1-Wire für den DS18B20.

| Funktion  | GPIO |
|-----------|------|
| IR-LEDs   | 22   |
| I²C SDA (SHT41) | 21 |
| I²C SCL (SHT41) | 23 |
| LED gelb/grün (H-Brücke) | 18 + 27 |
| Taster    | 19   |
| TCM 310 SER_TX → ESP RX2 | 16 |
| ESP TX2 → TCM 310 SER_RX | 17 |
| TCM 310 RESET | 26 |
| Flashen: TXD0 / RXD0 / IO0 / EN | 1 / 3 / 0 / – |

## ESP32-Modul und Flashen

ESP32-WROOM-32E-N4 direkt aufgelötet (statt aufgestecktem D1 mini): derselbe
Chip, aber 18 × 25,5 × 3,1 mm statt ca. 31 × 39 × 13 mm, keine
Buchsenleisten, die im Bad korrodieren oder sich lockern können.

- Eigener LDO AP7361C-33E (1 A) für die WLAN-Stromspitzen, 10 µF / 22 µF /
  100 nF; EN mit 10 kΩ + 1 µF (Einschalt-Reset), IO0 mit 10 kΩ Pull-up.
- Strapping-Pins IO2, IO5, IO12, IO15 bleiben frei.
- Modul rechts unter dem Taster (x = 3,5…21,5, y = 0…25,5 mm), mit der
  Längsseite bündig an der rechten Platinenkante, Antenne unten. Unter und
  neben der Antenne kein Kupfer (beide Lagen).
- **Programmierleiste J3 (1×6, 2,54 mm)** in der Reihenfolge des
  Waveshare-FT232-Moduls, also mit einem 6-poligen Kabel 1:1 steckbar:

  | J3 | FT232-Modul | ESP32 |
  |---|---|---|
  | 1 | VCCIO | – (frei) |
  | 2 | GND | GND |
  | 3 | TXD | RXD0 |
  | 4 | RXD | TXD0 |
  | 5 | RTS# | EN (Reset) |
  | 6 | CTS# | – (frei) |

- **Zusatzanschluss J4 (1×4)** direkt darunter: 1 = 5 V, 2 = frei,
  3 = GND, 4 = IO0. Pin 2 bleibt frei, damit ein Jumper nie 5 V auf GND
  kurzschließen kann.
  - Versorgung zum Flashen: **5 V an J4-1 / J4-3** (z. B. USB-Netzteil über
    ein USB-Breakout); der Regler auf der Platine macht daraus 3,3 V.
  - Flash-Modus: IO0 mit einem Draht an **DTR#** des Moduls (Lötauge auf der
    Rückseite) – dann schaltet esptool/ESPHome selbst um. Oder **Jumper auf
    J4-3/J4-4** (IO0 auf GND), neu starten, flashen, Jumper ab, neu starten.
- Jumper am FT232-Modul auf **3,3 V**. VCCIO versorgt die Platine nicht
  (zu wenig Strom).
- **Erstes Flashen nur ohne Netzspannung**, Versorgung über J4
  (5 V an J4-1/J4-3, mindestens ~500 mA). Danach Updates per
  ESPHome-OTA bei geschlossenem Gehäuse.

ESPHome-Konfiguration: siehe [`badheizkoerper-ir.yaml`](badheizkoerper-ir.yaml).

## Bauteile

SMD (von JLCPCB bestückbar): Widerstände, Kondensatoren, MOSFET AO3400A (SOT-23), LDOs AP2112K (SOT-23-5) und AP7361C-33E (SOT-223), Ferrit (0603),
ESP32-WROOM-32E-N4, Sensirion SHT41-AD1F (DFN 1,5 × 1,5 mm, nur maschinell),
Netzsicherung Littelfuse 0443001.DR (T 1 A 250 VAC).

Bedrahtet: IR-LEDs TSAL6200 (5 mm, stehend, mit langen Beinen
bzw. LED-Abstandshaltern ~20 mm bis unter den Deckel), Taster mit LED gelb/grün C&K EITS-YG (auf der Tasterplatine),
Programmierleiste 1×6 (J3) und 1×4 (J4), RAC05-05SK, Netzanschluss.

Für die JLCPCB-Bestückung später die LCSC-Nummern ergänzen
(z. B. mit dem KiCad-Plugin „Fabrication Toolkit“ oder „JLCPCB Tools“).

## Feuchte und Temperatur (SHT41)

Sensirion **SHT41-AD1F**: Feuchte ±1,8 % rF, Temperatur ±0,2 °C (typ.),
I²C-Adresse 0x44, PTFE-Filtermembran gegen Staub. Das eingebaute Heizelement
verdampft Kondenswasser nach dem Duschen und verhindert Drift bei dauerhaft
hoher Feuchte; ESPHome steuert es periodisch an.

- Der Sensor sitzt auf einer **Zunge der Hauptplatine** (3,5 mm breit), die
  unten rechts durch die untere Gehäusewand nach außen ragt: x = 8,5…12 mm,
  bis y = 54 mm (Ursprung Gehäusemitte). Er misst so Raumluft statt der
  warmen Gehäuseluft, und Tropfen von oben laufen am Gehäuse vorbei.
- Unterteil: Kerbe 4,5 mm breit in der unteren Wand (x = 8…12,5 mm), von der
  Trennkante 13 mm tief bis zur Platinenunterseite (8 mm über der Außenseite
  des Bodens), siehe [Bohrschablone](docs/bohrschablone-gehaeuse.pdf); die Platine wird mit der Zunge von oben eingelegt. Den Spalt
  über der Zunge mit Silikon schließen, sonst strömt warme Innenluft am
  Sensor vorbei.
- Unter dem Sensor kein Kupfer außer den vier Pads (Datenblatt), das
  Mittelpad nicht löten. Auf der Zunge keine Kupferfläche, nur vier dünne
  Leitungen (0,2 mm) – so kommt kaum Wärme von der Platine zum Sensor.
- 4,7-kΩ-Pull-ups an SDA/SCL und 100 nF am Sensor.
- Einen kleinen Restversatz (Gerätewärme) einmal gegen ein Referenzthermometer
  abgleichen (`filters: offset` in ESPHome).

## Tasterplatine (C&K EITS durch den Deckel)

Beleuchteter Taster **C&K EITSYGM11WWB3** (LED gelb/grün, 160 gf, THT, Kappe schwarz mit
Ein/Aus-Symbol, das von der LED hinterleuchtet wird; bei DigiKey erhältlich).
Alle EITS-Varianten mit THT-Anschluss „…11WW…“ haben dasselbe Bohrbild – die
geplante Variante rot/grün (EITSRGM11WW1) war im Handel nicht zu finden. Den EITS gibt es nur rechtwinklig. Deshalb sitzt er auf einer
eigenen kleinen Platine (17,5 × 24,2 mm), die senkrecht auf der Hauptplatine
steht; die Taste zeigt so nach vorne durch den Deckel. Kein Steckverbinder:

- Vier Zungen (2,0 × 2,0 mm, Raster 3,5 mm) stecken in vier durchkontaktierten
  Langlöchern 2,4 × 1,9 mm (`esp-hardware:Tasterplatine_Sockel`), die
  Platine liegt außen mit 1,0 mm breiten Schultern auf der Oberseite auf.
- Jede Zunge trägt ein Signal, beidseitig mit Pad: **A** (LED_A),
  **G** (GND), **B** (Taster/IO19), **K** (LED_K) – auf beiden Platinen
  bedruckt. Verdreht einsetzen geht nicht: der EITS-Körper stieße an die
  Gehäusewand.
- Freistiche (1 mm hoch) an den Zungenwurzeln: der Fräserradius der
  Innenecken bleibt über der Hauptplatine, die Platine sitzt satt auf.
  Beim Bestellen prüfen, dass der Fertiger die 1,5 mm breiten Lücken
  fräsen kann (Fräser ≤ 1,2 mm).
- Der LED-Vorwiderstand sitzt auf der Hauptplatine.

Lage (Hauptplatine, Ursprung Gehäusemitte, Netzstecker oben): Tasterplatine
**direkt unter dem Netzteil, mittig**: Sockel bei x = 0, y = −8,5 mm,
Rückseite zum Netzteil, EITS-Seite nach unten. Die Tastenachse liegt bei
x = 0, y = −4,2 mm, also knapp über der Gehäusemitte. Der EITS hängt in
14–24 mm Höhe frei über den flachen Bauteilen darunter.

Höhen (aus den BOPLA-Zeichnungen `../../datasheets/bopla/43420209_SE-420-EU---9016.dxf` / `-G.dxf`
und dem EITS-Datenblatt):
- Oberseite Hauptplatine → Innenseite Deckel 27,4 mm (SE 420 EU; beim
  SE 430 wären es 27,9 mm), Deckel 3 mm
- Kragen (Ø 7,5) endet 0,3 mm unter dem Deckel, Taste (Ø 4,6) steht ca.
  0,95 mm vor; Hub 0,25 mm. Bohrung im Deckel Ø 5,0–5,2 mm.
- Maße am echten Gehäuse nachmessen; die Höhe stellt `LID_INNER` /
  `LID_GAP` in `kicad_pcb_taster.py` ein.

Elektrisch: Taster zwischen IO19 und GND (Pins 1+2 / 3+4), interner Pull-up.
LED: zwei LEDs antiparallel zwischen Pin 6 und Pin 5 (Datenblatt: grün
leuchtet bei Pin 6 = +, rot bei Pin 5 = +; Vf je ca. 2,0 V). Die beiden
Pins hängen direkt an GPIO18 (über 100 Ω) und GPIO27, der ESP32 polt um:
- GPIO18 high, GPIO27 low → grün
- GPIO27 high, GPIO18 low → rot
- beide gleich → aus; schnell abwechselnd → Mischfarbe gelb/orange
Strom ca. 10 mA, per PWM dimmbar. ESPHome: Licht-Plattform `hbridge`
(siehe [`badheizkoerper-ir.yaml`](badheizkoerper-ir.yaml)).

Montage: EITS auf die Tasterplatine löten, Tasterplatine senkrecht in die
Langlöcher stecken (Winkel prüfen), von unten verlöten, oben eine Kehle
ziehen.

## IR-Sender (Ausrichtung)

Gehäuse mit dem Netzstecker oben; die beiden TSAL6200 stehen links und
rechts neben dem Taster (x = ±12,5 mm, y = −4 mm, Ursprung Gehäusemitte),
also in einer Reihe IR – Taster – IR, und strahlen senkrecht zur Platine
durch den Deckel nach vorne in den Raum.

- Das Gehäuse (RAL 9016, opak) lässt kein IR durch: zwei Bohrungen Ø 5,2 mm im Deckel
  (LED-Körper Ø 5, Kragen Ø 5,8 bleibt innen anliegen).
- Zwischen Platine und Deckel sind ca. 27,4 mm Platz. Die LEDs auf
  Abstandshaltern (~19 mm) montieren, damit die Linse in der Bohrung sitzt bzw.
  1–2 mm darunter. Stehen die LEDs tiefer, schneidet die Bohrung den Strahl
  (±17°) ab.
- [Bohrschablone 1:1](docs/bohrschablone-gehaeuse.pdf) (A4) für Deckel und
  Fühlerkerbe, erzeugt mit `python3 tools/make_bohrschablone.py` aus der Platine
  und der BOPLA-Zeichnung. Mit 2 mm vorbohren, Lage an der bestückten Platine
  prüfen (LED-Spitzen mit Farbe markieren), dann aufbohren.

## EnOcean-Empfang (TCM 310)

Das TCM 310 hängt an UART2 (GPIO16/17, 57600 Baud, ESP3-Protokoll), Reset an
GPIO26. ESPHome hat dafür keine fertige Komponente; die eigene liegt in
[`components/enocean`](components/enocean) und wird in
[`badheizkoerper-ir.yaml`](badheizkoerper-ir.yaml) als `external_components`
eingebunden.

Unterstützt werden:

| Gerät | EEP | ESPHome |
|---|---|---|
| Fenster-/Türkontakt | D5-00-01 (1BS) | `binary_sensor`, `type: contact`, ein = offen |
| Wippschalter (z. B. PTM 210) | F6-02-01/02 (RPS) | `binary_sensor`, `type: rocker`, `button: A0/A1/B0/B1`, ein solange gedrückt |
| Wippschalter | F6-02-01/02 (RPS) | `event` mit `press_a0`, `press_a1`, `press_b0`, `press_b1`, `release` |
| Fenstergriff (z. B. Hoppe SecuSignal) | F6-10-00 (RPS) | `text_sensor` mit „offen“, „gekippt“, „geschlossen“; oder `binary_sensor`, `type: window_handle`, ein = offen oder gekippt |
| Temperaturfühler (z. B. STM 330) | A5-02-01 bis A5-02-0B (4BS) | `sensor`, `eep: A5-02-05` (Vorgabe, 0 bis 40 °C) |

Jedes Gerät wird über seine Sender-ID eingetragen (`sender_id: "01:82:34:56"`
oder `0x01823456`; siebenstellige Adressen wie `0x1940c01` mit führender Null
als `"01:94:0C:01"` schreiben). Die ID steht meist auf dem Gerät; sonst Gerät betätigen
und im Log nach `Unbekannter Sender ...` suchen. Beim Start fragt die
Komponente Firmware-Version und Basis-ID des TCM ab und schreibt sie ins Log;
fehlt diese Zeile, antwortet das Modul nicht.

Tasten nach EEP: A1 = linke Wippe oben („AI“), A0 = unten, B1/B0 die rechte
Wippe. Welche Seite bei einem Schalter oben ist, hängt vom Einbau ab; im Log
nachsehen. Das Loslassen meldet der Schalter ohne Tastennummer, deshalb gehen
alle Tasten eines Senders dann aus.

Lerntelegramme des Temperaturfühlers (LRN-Taste) enthalten keinen Messwert und
werden nur geloggt. Der Fühler sendet ohne Änderung nur etwa alle 15 bis 30
Minuten; nach einem Neustart dauert der erste Wert entsprechend.

Die Dekodierung (`esp3.cpp`) hängt nicht von ESPHome ab und wird in der CI auf
dem PC getestet (`tests/test_esp3.cpp`). Die CI baut außerdem die
Beispielgeräte aus der YAML mit (Block zwischen `## Beispiel Anfang/Ende`).
Quellen: [ESP3-Spezifikation](https://enocean.com/esp),
[EnOcean Equipment Profiles 3.1](https://www.enocean-alliance.org/wp-content/uploads/2020/07/EnOcean-Equipment-Profiles-3-1.pdf).

## Netzteil

RECOM **RAC05-05SK** (Serie RAC05-K): 5 V / 1 A, 85–264 VAC,
25,4 × 25,4 × 16,5 mm, Schutzklasse II, verstärkte Isolierung (3 kVAC),
zugelassen nach IEC/EN 62368-1 (nicht nach IEC 60335 wie der RAC20-K),
EMV-Klasse B ohne externe Bauteile (Surge L–N 1 kV), interne Sicherung
T 1 A, Leerlauf max. 75 mW, volle Last bis +50 °C.

Leistungsbilanz: ESP32 mit WLAN-Spitzen, TCM, IR und LED zusammen unter
ca. 0,7 A, im Mittel etwa 1 W.

Extern sitzt nur F1, eine SMD-Netzsicherung T 1 A 250 VAC (Littelfuse 443,
10 × 3 mm) im schmalen Streifen ganz oben; sie schützt die Leiterbahnen vor
dem Modul. Ein Varistor ist nicht nötig.

Einbau: Die Eurostecker-Stifte des SE 420 EU enden **bündig mit dem
Gehäuseboden** und sind hohl. Sie werden über zwei kurze Litzen
(Silikonlitze 0,5 mm², ca. 5–6 cm) mit der Platine verbunden (J1,
Footprint `Netz_Litze_Zugentlastung`). Das Modul liegt ganz oben
(y = −37…−11,5 mm, mittig), Eingangspins (L, N; 3,9 mm Abstand) oben,
5-V-Pins unten. L und N kommen in den beiden oberen Ecken links und rechts
neben F1 an; je Litze gibt es ein Zugentlastungsloch (2,2 mm, ohne Kupfer)
und darunter ein Lötauge (1,3 mm).

Montage der Litzen:

1. Litze von unten durch das obere Zugentlastungsloch nach oben, oben 4 mm
   hinüber und durch das Lötauge wieder nach unten; auf der Unterseite
   verlöten (vor dem Einbau, solange die Unterseite frei ist). Links = L
   (über F1), rechts = N – bei Wechselstrom ist die Zuordnung zum Stift egal.
2. Abisoliertes Ende (ca. 5 mm, verzinnt) in den hohlen Steckerstift stecken
   und zügig verlöten – das Gehäuse ist aus PC und wird bei langem Erhitzen
   weich. Kräftige Spitze, gut vorverzinnen.
3. Platine einlegen, die Litzen liegen dabei unter der Platine im Netzbereich
   (oberhalb von y ≈ −20 mm, weit weg von jeder Kleinspannung), dann
   verschrauben. Seitlich sitzt das Modul 0,8 mm neben den Köpfen der oberen
   Platinenschrauben – erst schrauben, dann löten bzw. Schraubendreher
   schmal wählen.

Alternative für später: Federkontakte auf der Platinenunterseite, die beim
Zuschrauben auf die Stiftköpfe drücken. Dafür müssen Stiftlage und Abstand
Boden ↔ Platine am Gehäuse genau vermessen werden.

## Layout-Regeln (Netzseite!)

- Eurostecker = Schutzklasse II → verstärkte Isolierung.
- Kriechstrecke Primär ↔ Sekundär mindestens 6 mm, besser 8 mm,
  plus Frässchlitz unter dem Netzteilmodul.
- Netzseite oben: F1 ganz oben, Litzenanschlüsse L/N in den oberen Ecken,
  Eingangspins am oberen Ende des Netzteils. Keine 5-V-Leiterbahnen oder -Flächen in dieser
  Zone; alles andere liegt unterhalb des Netzteils (≥ 8 mm Abstand, in der
  Platzstudie mindestens 14 mm).
- Flashen/Debuggen nie bei eingestecktem Netzstecker (nur über die
  Programmierleiste J3/J4 mit 5 V an J4).
- Platinenkontur: 43 × 93 mm mit Eckausschnitten 9,5 × 9,5 mm für die
  Deckeldome und der Sensorzunge unten rechts (siehe Platzstudie).

## Weitere Unterlagen

- `docs/` – Platzstudien, Layout-Bilder, Footprint-Vorschauen, Links zu Datenblättern
- `fertigung/` – Stückliste für JLCPCB
- `ci.conf` – Einstellungen für den CI-Workflow (siehe README im Wurzelverzeichnis)
