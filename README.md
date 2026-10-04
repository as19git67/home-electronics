# badheizkörper-ir (atopile)

ESP32 D1 mini (WROOM-32) als Steckmodul, 2 IR-LEDs (in Reihe), DS18B20-Anschluss,
grüne LED, Taster, 230 V -> 5 V per Hi-Link, USB-A + USB-C zum Laden.

Stand: Schaltung kompiliert und das Constraint-Solving läuft durch
(getestet mit atopile 0.15.9 bis einschließlich Bauteil-Suche).
Layout und Gehäusekontur fehlen noch.

## Einrichten

    uv tool install --python 3.14 atopile
    ato auth login            # Bauteilsuche braucht seit 0.15.8 ein Konto
    ato sync                  # Pakete laden
    ato build

## Noch offen, bevor der erste Build komplett durchläuft

1. Platzhalter in `custom_parts.ato` durch echte Teile ersetzen
   (`ato create part`), Pinbelegung gegen Datenblatt prüfen:
   - HLK-10M05 (oder HLK-20M05 für mehr Ladeleistung)
   - Anschluss der Eurostecker-Stifte
   - Varistor 275 V AC
   - USB-A-Buchse
   - 2x IR-LED 5 mm bedrahtet (z. B. TSAL6200)

2. Für diese Bauteile hat atopile keinen automatischen Picker,
   konkretes Teil per `ato create part` wählen und im Modul einsetzen:
   - `ir.fet`            Logic-Level-N-MOSFET SMD (SOT-23), z. B. AO3400A
   - `backfeed_diode`    Schottky SMD (SMA), z. B. SS34 / SS14
   - `psu.fuse`          Feinsicherung träge 500 mA, z. B. TR5-Bauform
   - `psu.bulk_cap`      Elko 220 µF / 16 V
   - `charging.ptc_a/c`  PTC SMD (1206/1812), Haltestrom ca. 1,5 A

3. GPIO-Belegung in `main.ato` gegen den Aufdruck deines D1 mini prüfen.

## Layout-Regeln (Netzseite!)

- Eurostecker = Schutzklasse II -> verstärkte Isolierung.
- Kriechstrecke primär <-> sekundär mindestens 6 mm, besser 8 mm,
  plus Frässchlitz unter dem Modul.
- Netzseite in einer Ecke, nichts von der 5-V-Seite in diese Zone.
- Flashen/Debuggen nie bei eingestecktem Netzstecker.
- DS18B20 am Kabel aus dem Gehäuse führen, nicht neben das Netzteil.

## Bauformen

- SMD: alle Widerstände (0402/0603/1206), Kondensatoren, Status-LED (0603),
  MOSFET (SOT-23), Schottky-Diode, PTCs -> von JLCPCB bestückbar.
- Bedrahtet (THT): IR-LEDs, Buchsenleisten, USB-A, HLK-Modul,
  Netzanschluss.
- Taster: aus dem atopile-Paket `buttons` (Alps SKTDLDE010, seitlich betätigt).
