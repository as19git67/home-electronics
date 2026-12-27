# Hardware

Hardwareprojekte, bei denen die Schaltung Code ist
([SKiDL](https://github.com/devbisme/skidl)). Daraus entstehen KiCad-Schaltpläne
und zum Teil auch Layouts. Die Bandbreite reicht von kleinen ESP32-Geräten fürs
Smart Home bis zu Steuer- und Leistungselektronik mit anderen Mikrocontrollern
(zum Beispiel STM32 mit Motortreibern und Akkuladung). Werkzeuge, Bibliotheken
und Gehäusezeichnungen liegen einmal im Repo und werden von allen Projekten
genutzt.

Ein Projekt kann mehrere Platinen haben (zum Beispiel Hauptplatine plus
Steckplatine). Lagenzahl, Fertigungsdaten und Prüfungen stellt jedes Projekt
in seiner `ci.conf` selbst ein.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `projects/<name>/` | ein Projekt: Schaltungscode, `kicad/`, Doku, Fertigungsdaten, `ci.conf` |
| `lib/kicad/esp-hardware.pretty/` | gemeinsame Footprints (Bibliothek `esp-hardware`; der Name ist historisch und gilt für alle Projekte) |
| `lib/kicad/esp-hardware.kicad_sym` | gemeinsame selbst gezeichnete Symbole (von den Projektskripten erzeugt/ergänzt) |
| `lib/vendor/` | Herstellerdaten, aus denen Footprints konvertiert wurden |
| `tools/` | gemeinsame Werkzeuge: Schaltplan-Generator `kicad_schematic.py`, Bauteilvorlagen `esp_parts.py` (ESP32-Modul, 3,3-V-Regler), Freerouting-Import, Footprint-Konverter, JLCPCB-Export, Referenzen im Bestückungsdruck setzen (`place_refs.py`), CI-Skript |
| `docs/` | projektübergreifende Doku, z. B. [Molex-Einkaufsliste](docs/steckverbinder-molex.md) |
| `datasheets/` | Gehäusezeichnungen u. Ä.; Datenblätter von Bauteilen nur als Link (Urheberrecht) |
| `pyproject.toml`, `uv.lock` | eine Python-Umgebung für alle Projekte |

Projekte:

- [`projects/badheizkoerper-ir/`](projects/badheizkoerper-ir/README.md) – IR-Steuerung für den Badheizkörper (ESP32, SHT41, EnOcean TCM 310, BOPLA SE 420 EU)
- [`projects/wetterstation/`](projects/wetterstation/README.md) – Wetterstation mit ESPHome (Wind, Regen, Helligkeit, Bodenfeuchte SMT50, Temperatur/Feuchte im Strahlungsschutz, Luftdruck)
- [`projects/gartenbewaesserung/`](projects/gartenbewaesserung/README.md) – Gartenbewässerung (24 V, Relais, Ventile, Füllstand 4–20 mA, DS18B20); Hauptplatine der Wetterstation plus eigene 24-V-Platine
- [`projects/minimo/`](projects/minimo/README.md) – Umbau eines Mähroboters Gardena SILENO minimo 250 auf OpenMower mit RTK-GNSS (STM32, drei BLDC-Motoren, 5S-Akku, Raspberry Pi); in Arbeit, zunächst Erkenntnisse und Testplatine
- [`projects/e-paper-anzeige/`](projects/e-paper-anzeige/README.md) – E-Paper-Anzeige mit ESPHome (Uhrzeit, Wetter-Icon, Niederschlagsdiagramm); Bewertung Akkubetrieb mit XIAO nRF52840
- [`projects/led-kerzen/`](projects/led-kerzen/README.md) – smarte LED-Kerzen in Teelichtgröße mit Akku; Recherche zu Funk (Zigbee/Thread/BLE/WLAN) und Laufzeit, noch ohne Schaltung

## Voraussetzungen

- [uv](https://docs.astral.sh/uv/)
- KiCad 10 (liefert die Symbol- und Footprint-Bibliotheken und `kicad-cli`)

`uv run` funktioniert aus jedem Unterordner, die Umgebung kommt aus dem
`pyproject.toml` im Wurzelverzeichnis.

## Neues Projekt anlegen

1. Ordner `projects/<name>/` mit dem Schaltungsskript anlegen. Für den
   gemeinsamen Generator oben im Skript:

       REPO = Path(__file__).resolve().parents[2]
       sys.path.insert(0, str(REPO / "tools"))

2. Eigene Footprints nach `lib/kicad/esp-hardware.pretty/`, im Code als
   `esp-hardware:<Name>`. Eigene Symbole landen beim Erzeugen automatisch in
   `lib/kicad/esp-hardware.kicad_sym` (vorhandene Symbole anderer Projekte bleiben).
3. `write_lib_tables()` legt im Ordner `kicad/` des Projekts die
   Bibliothekstabellen mit relativem Pfad auf `lib/kicad/` an.
4. `projects/<name>/ci.conf` anlegen (Vorlage: `projects/badheizkoerper-ir/ci.conf`).
   Ohne `ci.conf` exportiert die CI alle `kicad/*.kicad_pro` ohne Erzeugen.
   Ein Projekt ohne KiCad-Dateien (nur Doku, noch keine Platine) wird
   übersprungen.
5. Platinen mit mehr als zwei Lagen: in `ci.conf` `GERBER_LAYERS` setzen,
   zum Beispiel für vier Lagen
   `GERBER_LAYERS="F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"`.

## CI (GitHub Actions)

Der Workflow `.github/workflows/kicad.yml` läuft bei jedem Push auf `main`,
bei Pull Requests und von Hand (Actions → KiCad → Run workflow). Er baut jedes
Projekt unter `projects/` in einem eigenen Job im Container `kicad/kicad:10.0`
mit `tools/ci_build.sh`:

1. KiCad-Dateien aus dem Code erzeugen (`GENERATE` in `ci.conf`) und mit dem
   eingecheckten Stand vergleichen. Weichen sie ab, schlägt der Job fehl und
   `abweichungen.diff` zeigt, was fehlt: dann lokal neu erzeugen und einchecken.
2. Je Platine exportieren: Schaltplan-PDF (`<board>-schaltplan.pdf`), ERC- und DRC-Bericht, Gerber und
   Bohrdaten (`<board>-gerber.zip`), Platinen-PDFs (`<board>-platine-uebersicht.pdf`
   mit allen Lagen übereinander, `<board>-platine-lagen.pdf` mit einer Seite je
   Lage: Kupfer, Bestückungsdruck, Fab; beide im Maßstab 1:1 auf A4 mit
   100-mm-Messlineal, `tools/pdf_messlineal.py`; mit 100 % bzw. „Tatsächliche
   Größe“ drucken, nicht „An Seite anpassen“), Vorschaubilder oben/unten,
   Stückliste und Bestückdaten im JLCPCB-Format (`tools/export_jlcpcb.py`).
   Hat der Schaltplan Bestückungsvarianten (KiCad 10, Design Variants), kommt je
   Variante ein Ordner `<board>/varianten/<variante>/` dazu: Schaltplan-PDF mit
   durchgestrichenen, nicht bestückten Bauteilen, Stückliste
   (`…-stueckliste.csv`) und die JLCPCB-Fertigungsdaten der Variante aus dem
   Fabrication Toolkit (`fabrication-toolkit/`, siehe Schritt 4). Der Standard-Stand
   heißt dort wie `STANDARD_VARIANT` in `ci.conf` (sonst „Standard“).
3. Je Platine Schaltplan und Board mit dem KiCad aus dem Container öffnen und
   im aktuellen Format speichern (`<board>/kicad-aktuell/`). Ändert sich dabei
   das Dateiformat (neue KiCad-Version), gibt es eine Warnung; dann die Dateien
   lokal mit dem neuen KiCad öffnen und speichern.
4. Plugin **Fabrication Toolkit** über seine Kommandozeile laufen lassen, mit
   den Optionen aus `kicad/fabrication-toolkit-options.json` (wie in KiCad
   eingestellt). Ergebnis wie im Plugin unter `<board>/fabrication-toolkit/`:
   Gerber-zip, `bom.csv`, `positions.csv` (mit den Drehkorrekturen des Plugins),
   `designators.csv`, `netlist.ipc`. Version fest in `.github/workflows/kicad.yml`
   (`FT_VERSION`). Das Plugin kennt keine Bestückungsvarianten; für jede
   Variante läuft es deshalb auf einer Kopie der Platine, in der
   `tools/apply_variant.py` die Variante als Standard setzt. Ergebnis:
   `<board>/varianten/<variante>/fabrication-toolkit/`.
5. Eingecheckte Stückliste (`BOM_CHECK`) mit der erzeugten vergleichen
   (nur Warnung, `bom-abweichungen.diff`).

Für die Bestellung bei JLCPCB die Dateien aus `fabrication-toolkit/` nehmen
(bei Varianten aus `varianten/<variante>/fabrication-toolkit/`);
`<board>-bom-jlcpcb.csv`/`-cpl-jlcpcb.csv` sind eine einfache Gegenprobe ohne
Drehkorrekturen.

Das Image `kicad/kicad:10.0` bringt immer die neueste 10.0.x-Version mit. Für
KiCad 11 dort die Versionsnummer ändern.

Die Ergebnisse liegen als Artefakt (Name = Projekt) 30 Tage am Workflow-Lauf,
eine Kurzfassung von ERC/DRC steht in der Zusammenfassung des Laufs.
Ins Repo wird nichts zurückgeschrieben.

Lokal geht dasselbe mit

    sh tools/ci_build.sh projects/badheizkoerper-ir

(Ausgabe nach `out/badheizkoerper-ir/`, nicht eingecheckt). Achtung: das
Skript speichert die erzeugten Dateien einmal mit `kicad-cli` neu.

Lokal läuft das Fabrication Toolkit mit, wenn `FT_DIR` auf einen Checkout des
Plugins zeigt. Drehungen vor der Bestellung in der Bestückungsvorschau von
JLCPCB prüfen.
