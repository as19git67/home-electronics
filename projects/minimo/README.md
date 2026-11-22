# minimo – Mähroboter-Umbau auf OpenMower

Umbau eines Gardena SILENO minimo 250 auf [OpenMower](https://github.com/ClemensElflein/OpenMower):
Navigation mit RTK-GNSS statt Begrenzungsdraht, eigene Elektronik statt der
Originalplatine. Mechanik, Motoren und Akku bleiben.

Stand: Reverse Engineering der Originalhardware weitgehend abgeschlossen,
als Nächstes eine Testplatine für Motoransteuerung, Hall-Auswertung,
Strommessung und Akku-Anbindung.

## Dokumentation

- [`docs/erkenntnisse.md`](docs/erkenntnisse.md) – alles, was über den Mäher
  bekannt ist: Steckerbelegungen der Motoren und des Akkus, Messwerte,
  Bauteile der Originalplatine, Architekturentscheidungen, offene Punkte
- [`docs/testplatine.md`](docs/testplatine.md) – Konzept der Testplatine:
  Entscheidungen, Beschaltung, Pinbelegung, offene Punkte

## Geplante Platinen

| Platine | Zweck | Stand |
|---|---|---|
| `testplatine` | Tischaufbau: STM32G474, 3× DRV8316CT (FOC, Strommessung integriert), Hall-Eingänge, Akkueingang mit NTC/Kennung, Not-Aus, UART und SWD; ohne Lader | Schaltung als Code ([`testplatine.py`](testplatine.py)), Stecker und Layout offen |
| `hauptplatine` | Kontur der Originalplatine: zusätzlich 5S-Lader, IMU, Pi-Header, Sensoren an den Originalpositionen | später |
| `nav` | ZED-F9P mit 3,3-V-LDO, Kabel Micro-Fit 2×2 (+5 V, TX, GND, RX); passt auch an J9 der Wetterstation (RTK-Basis) | später |

Die Platinen entstehen wie die anderen Projekte im Repo aus SKiDL-Code
(siehe [README im Wurzelverzeichnis](../../README.md)).

## Kurzüberblick Hardware

- Akku 5S Li-Ion mit BMS, 18 V nominal (15–21 V); Stecker rot (+), gelb
  (Kennwiderstand 3,9 kΩ), gelb (NTC ≈ 10 kΩ), schwarz (−)
- drei BLDC-Motoren mit Hall-Sensoren (5 V, Open-Collector), Phasen
  gelb/weiß/blau; Mähmotor 2,5 Ω, Radmotoren 4,2 Ω (Phase–Phase)
- Ladung über zwei Kontakte vorne, Ladeelektronik im Mäher
