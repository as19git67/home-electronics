# minimo – Mähroboter-Umbau auf OpenMower

Umbau eines Gardena SILENO minimo 250 auf [OpenMower](https://github.com/ClemensElflein/OpenMower):
Navigation mit RTK-GNSS statt Begrenzungsdraht, eigene Elektronik statt der
Originalplatine. Mechanik, Motoren und Akku bleiben.

> **Hinweis:** Privates Bastelprojekt, weder von Gardena noch von OpenMower
> freigegeben oder unterstützt. „Gardena“ und „SILENO“ sind Marken ihrer
> Inhaber und werden nur zur Beschreibung des umgebauten Geräts genannt. Das
> Repository enthält keine Original-Firmware und keine Unterlagen des
> Herstellers, nur eigene Messungen und eigene Entwürfe. Ein Umbau lässt
> die Garantie erlöschen und kann die Sicherheit des Geräts verändern (5S-Li-Ion-Akku,
> Motoren, Messer). Nachbau und Betrieb auf eigene Gefahr; die Unterlagen
> werden ohne Gewähr bereitgestellt.

Stand: Reverse Engineering der Originalhardware weitgehend abgeschlossen.
Hauptplatine (alles, was der Mäher mit OpenMower braucht, Lader MP2759A) und
Nav-Platine liegen als Code vor und sind vollautomatisch geroutet
(siehe [`docs/lader-mp2759.md`](docs/lader-mp2759.md) und [`docs/navplatine.md`](docs/navplatine.md)).
Die frühere Testplatine und die Hauptplatine mit Lader BQ25756 sind entfernt
(in der Git-Historie bis Commit fff7f2d); ihre gemeinsamen Schaltungsteile
stehen in [`bausteine.py`](bausteine.py).

## Dokumentation

- [`docs/erkenntnisse.md`](docs/erkenntnisse.md) – alles, was über den Mäher
  bekannt ist: Steckerbelegungen der Motoren und des Akkus, Messwerte,
  Bauteile der Originalplatine, Architekturentscheidungen, offene Punkte
- [`docs/hauptplatine.md`](docs/hauptplatine.md) – Konzept der Hauptplatine:
  Lader, Versorgung, Pi-Anbindung, IMU, Sensoren, Pinbelegung, offene Punkte
- [`docs/lader-mp2759.md`](docs/lader-mp2759.md) – Lader MP2759A und der Weg
  zum vollautomatischen Layout der Hauptplatine
- [`docs/pinbelegung-mp2759.md`](docs/pinbelegung-mp2759.md) – Motorpins am
  STM32 (für die Firmware)
- [`docs/bestueckung-jlcpcb.md`](docs/bestueckung-jlcpcb.md) – LCSC-Nummern der
  Hauptplatine, Teile ohne LCSC-Nummer
- [`docs/navplatine.md`](docs/navplatine.md) – Nav-Platine mit ZED-F9P:
  Stecker, Antenne, Versorgung, Layout, offene Punkte
- [`docs/software-openmower-vs-eigen.md`](docs/software-openmower-vs-eigen.md) –
  Software auf dem Pi: genutzte ROS-/OpenMower-Teile, Projektaktivität,
  Vergleich mit einer Eigenentwicklung, Empfehlung
- [`pi/setup/README.md`](pi/setup/README.md) – Einrichtung des Pi: OpenMowerOS
  v2 auf v1.5.0 gepinnt, config.txt, SLIP, Parameter
- [`pi/gps-service/README.md`](pi/gps-service/README.md) – GPS-Dienst auf dem
  Pi: ZED-F9P als xbot-`GpsService` für `mower_comms_v2`
- [`firmware/README.md`](firmware/README.md) – Firmware für den STM32G474:
  Bewertung der OpenMower-Firmware, Aufbau, Fahrplan, Build

## Platinen

| Platine | Zweck | Stand |
|---|---|---|
| `hauptplatine_mp2759` | Kontur der Originalplatine: 3× DRV8316CT, Lader MP2759A für die Station (28 V / 1 A), 5 V/4 A für den Pi, IMU LSM6DSVETR, Hall-Schalter Stopp, Haube über J10 hart auf DRVOFF, Regen, Summer, I2S-Verstärker MAX98357A für die Sprachausgabe des Pi ([docs/sprachausgabe.md](docs/sprachausgabe.md)), USB-C, 40-polige Buchse für den Pi 4 (kopfüber), Stecker zur Nav-Platine | Schaltplan als Code ([`hauptplatine.py`](hauptplatine.py)), Layout auf der Originalkontur (4 Lagen), vollautomatisch geroutet ([`tools/route_board.sh`](tools/route_board.sh)) |
| `navplatine` | ZED-F9P (UART1 zum Host), 3,3-V-LDO, U.FL-Buchse mit Bias-T, Pufferzelle, USB-C zur Konfiguration, Hall-Schalter für den Magneten der Haube (Anheben/Stoß), Kabel Micro-Fit 2×3 (+5 V, TX, Haube, GND, RX) 1:1 an J10; passt auch an J9 der Wetterstation (RTK-Basis) | Schaltplan als Code ([`navplatine.py`](navplatine.py), Konzept [`docs/navplatine.md`](docs/navplatine.md)), Layout 74 × 38,5 mm mit Nase im Umriss der Service-Platine des Mähers (Führung), 4 Lagen, vollautomatisch geroutet |

Die Platinen entstehen wie die anderen Projekte im Repo aus SKiDL-Code
(siehe [README im Wurzelverzeichnis](../../README.md)).

## Kurzüberblick Hardware

- Akku 5S Li-Ion mit BMS, 18 V nominal (15–21 V); Stecker rot (+), gelb
  (Kennwiderstand 3,9 kΩ), gelb (NTC ≈ 10 kΩ), schwarz (−)
- drei BLDC-Motoren mit Hall-Sensoren (5 V, Open-Collector), Phasen
  gelb/weiß/blau; Mähmotor 2,5 Ω, Radmotoren 4,2 Ω (Phase–Phase)
- Ladung über zwei Kontakte vorne, Ladeelektronik im Mäher
