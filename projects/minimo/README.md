# minimo – Mähroboter-Umbau auf OpenMower

Umbau eines Gardena SILENO minimo 250 auf [OpenMower](https://github.com/ClemensElflein/OpenMower):
Navigation mit RTK-GNSS statt Begrenzungsdraht, eigene Elektronik statt der
Originalplatine. Mechanik, Motoren und Akku bleiben.

Stand: Reverse Engineering der Originalhardware weitgehend abgeschlossen.
Schaltpläne der Testplatine (Motoransteuerung, Strommessung, Akku) und der
Hauptplatine (alles, was der Mäher mit OpenMower braucht) liegen als Code vor,
von der Hauptplatine gibt es außerdem ein erstes Layout (Platzierung und Routing,
von Hand fertigzustellen, siehe [`docs/hauptplatine.md`](docs/hauptplatine.md)).

## Dokumentation

- [`docs/erkenntnisse.md`](docs/erkenntnisse.md) – alles, was über den Mäher
  bekannt ist: Steckerbelegungen der Motoren und des Akkus, Messwerte,
  Bauteile der Originalplatine, Architekturentscheidungen, offene Punkte
- [`docs/testplatine.md`](docs/testplatine.md) – Konzept der Testplatine:
  Entscheidungen, Beschaltung, Pinbelegung, offene Punkte
- [`docs/hauptplatine.md`](docs/hauptplatine.md) – Konzept der Hauptplatine:
  Lader, Versorgung, Pi-Anbindung, IMU, Sensoren, Pinbelegung, offene Punkte
- [`docs/navplatine.md`](docs/navplatine.md) – Nav-Platine mit ZED-F9P:
  Stecker, Antenne, Versorgung, Layout, offene Punkte

## Geplante Platinen

| Platine | Zweck | Stand |
|---|---|---|
| `testplatine` | Tischaufbau: STM32G474, 3× DRV8316CT (FOC, Strommessung integriert), Hall-Eingänge, Akkueingang mit NTC/Kennung, Not-Aus, UART und SWD; ohne Lader | Schaltung als Code ([`testplatine.py`](testplatine.py)), Stecker und Layout offen |
| `hauptplatine` | Kontur der Originalplatine: Motorkanäle wie Testplatine, Lader BQ25756 für die Station (28,4 V), 5 V/4 A für den Pi, IMU LSM6DS3TR-C, Hall-Schalter (Stopp, Säulen), Regen, Summer, USB-C, 40-polige Buchse für den Pi 4 (kopfüber), Stecker zur Nav-Platine | Schaltplan als Code ([`hauptplatine.py`](hauptplatine.py), Konzept [`docs/hauptplatine.md`](docs/hauptplatine.md)), erstes Layout auf der Originalkontur (4 Lagen), 47 Verbindungen von Hand offen |
| `navplatine` | ZED-F9P (UART1 zum Host), 3,3-V-LDO, SMA-Buchse mit Bias-T, Pufferzelle, USB-C zur Konfiguration, Kabel Micro-Fit 2×2 (+5 V, TX, GND, RX) an J10; passt auch an J9 der Wetterstation (RTK-Basis) | Schaltplan als Code ([`navplatine.py`](navplatine.py), Konzept [`docs/navplatine.md`](docs/navplatine.md)), Layout 52 × 40 mm, 4 Lagen, vollautomatisch geroutet |

Die Platinen entstehen wie die anderen Projekte im Repo aus SKiDL-Code
(siehe [README im Wurzelverzeichnis](../../README.md)).

## Kurzüberblick Hardware

- Akku 5S Li-Ion mit BMS, 18 V nominal (15–21 V); Stecker rot (+), gelb
  (Kennwiderstand 3,9 kΩ), gelb (NTC ≈ 10 kΩ), schwarz (−)
- drei BLDC-Motoren mit Hall-Sensoren (5 V, Open-Collector), Phasen
  gelb/weiß/blau; Mähmotor 2,5 Ω, Radmotoren 4,2 Ω (Phase–Phase)
- Ladung über zwei Kontakte vorne, Ladeelektronik im Mäher
