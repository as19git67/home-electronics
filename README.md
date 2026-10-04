# badheizkörper-ir

IR-Steuerung für den Badheizkörper: Trägerplatine für einen ESP32 D1 mini
(WROOM-32) mit zwei IR-Sendedioden, DS18B20-Anschluss, Status-LED, Taster,
230-V-Netzteil (Hi-Link HLK-10M05) und USB-A/USB-C-Ladeausgängen, für eine
Strapubox mit Eurostecker.

Die Schaltung ist Code (`badheizkoerper_ir.py`, [SKiDL](https://github.com/devbisme/skidl)),
das Layout entsteht in KiCad. Alles läuft lokal, ohne Konto oder Cloud-Dienst.

## Voraussetzungen

- [uv](https://docs.astral.sh/uv/)
- KiCad 9 oder 10 (liefert die Symbol- und Footprint-Bibliotheken)

Das Skript findet die KiCad-Symbole einer Standardinstallation unter macOS
automatisch. Sonst `KICAD_SYMBOL_DIR` auf den `symbols`-Ordner von KiCad setzen.

## Workflow

1. Netzliste erzeugen (inkl. Electrical Rules Check):

       uv run badheizkoerper_ir.py

   Ergebnis: `badheizkoerper_ir.net`, ERC-Bericht in `badheizkoerper_ir.erc`.

2. Einmalig in KiCad ein Projekt im Ordner `kicad/` anlegen
   (Name: `badheizkoerper-ir`), den PCB-Editor öffnen.

3. **Datei → Importieren → Netzliste…** → `badheizkoerper_ir.net` wählen
   → „Leiterplatte aktualisieren“. Alle Bauteile erscheinen mit Footprint
   und Verbindungen (Ratsnest).

4. Platinenkontur zeichnen, Bauteile platzieren, routen.

5. Nach Schaltungsänderungen: Schritt 1 und 3 wiederholen. Da jedes Bauteil
   einen festen `tag` hat, bleiben Platzierung und Leiterbahnen erhalten.

## GPIO-Belegung

| Funktion  | GPIO | D1-mini-Pin |
|-----------|------|-------------|
| IR-LEDs   | 22   | D1          |
| 1-Wire    | 21   | D2          |
| LED grün  | 18   | D5          |
| Taster    | 19   | D6          |

ESPHome-Konfiguration: siehe `esphome-snippet.yaml`.

## Bauteile

SMD (von JLCPCB bestückbar): alle Widerstände, Kondensatoren, Status-LED,
MOSFET AO3400A (SOT-23), Schottky SS34 (SMA), PTCs (1812), Taster (TL3342).

Bedrahtet: IR-LEDs TSAL6200 (5 mm, liegend), Buchsenleisten für den D1 mini,
USB-A, USB-C, HLK-10M05, Sicherungshalter TR5, Varistor, Netzklemme.

Für die JLCPCB-Bestückung später die LCSC-Nummern ergänzen
(z. B. mit dem KiCad-Plugin „Fabrication Toolkit“ oder „JLCPCB Tools“).

## Layout-Regeln (Netzseite!)

- Eurostecker = Schutzklasse II → verstärkte Isolierung.
- Kriechstrecke Primär ↔ Sekundär mindestens 6 mm, besser 8 mm,
  plus Frässchlitz unter dem HLK-Modul.
- Netzseite (J1, F1, RV1, PS1-Eingang) in einer Ecke, keine
  5-V-Leiterbahnen oder -Flächen in dieser Zone.
- Flashen/Debuggen nie bei eingestecktem Netzstecker.
- DS18B20 am Kabel aus dem Gehäuse führen, nicht neben das Netzteil.
