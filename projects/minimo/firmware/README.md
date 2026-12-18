# Minimo-Firmware (STM32G474VET6)

Firmware für den Mikrocontroller der Hauptplatine `hauptplatine_mp2759`.
Gegenüber dem Raspberry Pi verhält sie sich wie ein OpenMower-v2-Mainboard,
damit die OpenMower-Software ([open_mower_ros](https://github.com/ClemensElflein/open_mower_ros),
App, Kartierung) unverändert läuft.

## Stand

- Takt 170 MHz aus HSI16, sicherer Startzustand aller Ausgänge (Endstufen
  aus, Treiber schlafen), FreeRTOS.
- Ein/Aus mit Selbsthaltung und geordnetem Herunterfahren des Pi
  ([`include/power_logic.hpp`](include/power_logic.hpp)).
- Netz zum Pi: lwIP mit SLIP auf USART1 (921600 Baud), UDP-Sockets.
- xbot_framework (Version wie in open_mower_ros v1.5.0) mit eigener Portierung für
  FreeRTOS/lwIP ([`src/target/xbot_port`](src/target/xbot_port)).
- **EmergencyService** (Dienst 1): Stopptaste, Not-Aus-Stecker, Anheben,
  Heartbeat von ROS, Sperre (LATCH) wie in `mower_comms_v2`; ohne ROS bleiben
  die Endstufen aus ([`include/emergency_logic.hpp`](include/emergency_logic.hpp)).
- **Motoren** (drei DRV8316CT): Sinus-Kommutierung (SVPWM) nach den Hall-
  Sensoren mit automatischer Hall-Kalibrierung beim ersten Fahrbefehl nach
  dem Einschalten, Drehzahlregelung (PI) der Räder, Rampe für den Mähmotor,
  Strommessung, Stromgrenze und Blockiererkennung, Regeltakt 10 kHz im
  TIM6-Interrupt
  ([`include/motor_logic.hpp`](include/motor_logic.hpp),
  [`src/target/motor_hw.cpp`](src/target/motor_hw.cpp)).
- **DiffDriveService** (Dienst 2): Twist von ROS auf die Räder, Radticks,
  Ist-Twist und ESC-Status wie in `mower_comms_v2`; Register
  `Wheel Ticks Per Meter` und `Wheel Distance` kommen von ROS. Ohne Befehl
  für 1 s bleiben die Räder stehen.
- **MowerService** (Dienst 3): Mähgeschwindigkeit −1…1, Status, Laufmeldung,
  U/min; ohne Befehl für 10 s aus.
- **PowerService** (Dienst 5): Akkuspannung, Ladekontakte, Akkustrom,
  Ladezustand mit den Texten von fw-openmower-v2, Prozent aus den Registern
  von ROS. Die Ladesteuerung ([`include/charge_logic.hpp`](include/charge_logic.hpp))
  beendet das Laden über den Akkustrom (nahe 20,75 V und unter dem
  Abschaltstrom für 10 s), lädt unter der Nachladeschwelle nach und sperrt
  bei fehlendem Akku, Temperatur außerhalb 0…45 °C, Überspannung und nach
  6 h. ROS kann das Laden sperren („Charging Allowed“).
  Tiefentladeschutz: nicht angedockt und 10 s unter der kritischen Spannung
  (Vorgabe 15 V) fährt der Mäher den Pi herunter und schaltet sich aus.
- **ImuService** (Dienst 4): LSM6DSVETR oder LSM6DS3TR-C an SPI4, erkannt
  über WHO_AM_I (833 bzw. 960 Hz, ±2 g, ±2000 °/s wie v2), 100 Hz an ROS,
  Achsen über das Register `AxisRemap`.
- **Kipperkennung:** Neigung über 35° für 0,5 s meldet der Notaus als LIFT
  (mit Sperre), frei unter 30° ([`include/sensor_logic.hpp`](include/sensor_logic.hpp)).
- **Watchdog** (IWDG, 1 s): wird nur nachgetriggert, solange Regeltakt und
  Sensor-Aufgabe laufen. Hängt die Firmware, gibt es einen Reset, die
  Selbsthaltung fällt ab und der Mäher ist aus (sicherer Zustand).
- **Motorströme, Stromgrenze, Blockade:** Der DRV8316 misst am
  Low-Side-FET. TIM1 löst in der PWM-Mitte (dort leiten die Low-Side-FETs)
  die injizierten Wandlungen aller neun Messausgänge aus; TIM8 und TIM20
  laufen im Gleichtakt ([`src/target/analog_hw.cpp`](src/target/analog_hw.cpp)).
  Phasen mit Tastgrad über 0,85 zählen nicht (Fenster zu kurz), sie folgen
  aus ia + ib + ic = 0. Der Nullpunkt wird gelernt, solange die Endstufen aus
  sind. Je Motor gibt es eine Stromgrenze (Betrag des Spannungszeigers wird
  zurückgenommen), eine Abschaltung bei Überstrom und eine
  Blockade-Erkennung, die auch bei greifender Stromgrenze anspricht
  (`CurrentSense` und `Channel` in [`include/motor_logic.hpp`](include/motor_logic.hpp)).
  Grenzwerte (Scheitelwert Phasenstrom, **Annahme bis zur Messung**): Räder
  3 A / Abschaltung 5 A, Mähmotor 5 A / 7,5 A. Effektivwerte gehen an
  DiffDrive und Mower. Temperaturen melden 0.
- **SoundService** (Dienst 13) für den Magnetsummer (PD12, TIM4,
  Rechteck): Die Firmware sagt selbst an, auch ohne ROS: Start,
  ROS verbunden/getrennt, Stopptaste und Anheben (Alarm), Notaus
  aufgehoben, Laden beginnt/fertig, Akku schwach (unter 15 %). ROS kann über
  die RPCs `PlayTone`, `PlaySequence` (Syntax `Hz:ms ...`) und `PlaySound`
  Töne spielen; MP3 lehnt der Summer ab. Lautstärke (Tastgrad) über den
  Eingang `Volume`, nicht gespeichert (nach dem Einschalten 80 %). Die
  Klangdefinitionen von ROS (`soundctl`) werden angenommen, aber nicht
  genutzt ([`include/sound_logic.hpp`](include/sound_logic.hpp)).
  **Annahme:** Resonanz des Summers um 2,7 kHz.
- **Folientastatur** ([`include/keypad_logic.hpp`](include/keypad_logic.hpp)):
  **InputService** (Dienst 7) meldet die Tasten Start, OK, Kalender, Home
  (und Power, falls eingetragen) wie fw-openmower-v2: Drücken `ACTIVE`,
  Loslassen `INACTIVE` und `SHORT` oder `LONG` (Register „Long Press
  Time“), dazu die Bitmaske „Active Inputs“ und „Simulated Inputs“ von ROS.
  Die Liste der Eingänge schickt ROS als heatshrink-komprimiertes JSON;
  Treiber `minimo`, `id` = `power`, `start`, `ok`, `calendar`, `home`. Die
  Nummer eines Eingangs ist seine Stelle in dieser Liste über alle Treiber
  (so zählt auch `mower_comms_v2`); Eingänge anderer Treiber belegen nur
  ihre Nummer. Was die Tasten in ROS auslösen, steht in
  [`../pi/setup/inputs.yaml`](../pi/setup/inputs.yaml). Power schaltet
  weiter in der Firmware aus (2 s halten).
  **HighLevelService** (Dienst 8) nimmt den Zustand von ROS an (Leerlauf,
  Mähen, Kartieren) für die LEDs. **LEDs** (Vorschlag): Power an, solange der
  Mäher läuft, blinkt beim Herunterfahren; OK an mit ROS, blinkt bei Notaus;
  Start an beim Mähen; Kalender an beim Kartieren; Home an auf der Station,
  blinkt beim Laden; nach dem Einschalten 1 s alle an.
- **Kein Regensensor:** Der Minimo hat keinen; an OpenMower geht immer
  „kein Regen“. Der Steckplatz (PE10) bleibt als Reserve.
- Die Pinbelegung steht in [`include/board.hpp`](include/board.hpp) und wird
  in der CI gegen [`../hauptplatine.py`](../hauptplatine.py) und
  [`../docs/pinbelegung-mp2759.md`](../docs/pinbelegung-mp2759.md) geprüft.

Speicher (STM32): rund 78 KB Flash, 80 KB von 96 KB RAM (davon 16 KB
FreeRTOS-Heap für lwIP, 9 KB Paketpuffer xbot, 9 KB Pbuf-Pool lwIP),
18 KB der 32 KB CCM-SRAM für die Stacks der Dienste.

```sh
# Build STM32 (arm-none-eabi-gcc, CMake >= 3.22, Python 3 mit venv)
cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
cmake --build build -j
# Simulation auf dem PC: dieselben Dienste mit dem Linux-Port des xbot_framework
cmake -S . -B build-sim && cmake --build build-sim -j
# Integrationstest: Simulation gegen den Python-Client des xbot_framework
python3 -m venv /tmp/venv && /tmp/venv/bin/pip install ./build-sim/_deps/xbot_framework-src/xbot_service_interface_py
/tmp/venv/bin/python test/sim_emergency.py build-sim/minimo-sim build-sim/_deps/om_definitions-src/emergency_service.json
/tmp/venv/bin/python test/sim_motors.py build-sim/minimo-sim build-sim/_deps/om_definitions-src
/tmp/venv/bin/python test/sim_power.py build-sim/minimo-sim build-sim/_deps/om_definitions-src
/tmp/venv/bin/python test/sim_sound.py build-sim/minimo-sim build-sim/_deps/om_definitions-src
/tmp/venv/bin/pip install heatshrink2
/tmp/venv/bin/python test/sim_input.py build-sim/minimo-sim build-sim/_deps/om_definitions-src
# Logiktests und Pinprüfung
cmake -S test -B build-test && cmake --build build-test && ctest --test-dir build-test
python3 tools/check_pins.py
```

## Flashen vom Pi

Der Pi hängt mit SWD direkt am STM32 (GPIO24 SWCLK, GPIO25 SWDIO, GPIO23
NRST, siehe [`../docs/hauptplatine.md`](../docs/hauptplatine.md)). Die
CI legt `minimo-firmware.elf` als Artefakt ab.

```sh
sudo apt install openocd
# Normalfall, Mäher läuft:
sudo tools/flash/flash.sh minimo-firmware.elf
# Erstes Mal (leerer Chip) oder Firmware hängt: Power-Taster gedrückt
# halten, bis "Firmware geschrieben" kommt
sudo tools/flash/flash.sh --srst minimo-firmware.elf
```

Warum zwei Wege: Jeder Reset über NRST setzt die Pins des STM32 zurück,
die Selbsthaltung (PD5) fällt ab und der Mäher geht aus. Im Normalfall hält
[`tools/flash/minimo-swd.cfg`](tools/flash/minimo-swd.cfg) deshalb nur den
Kern an, schaltet die Endstufen ab, schreibt und startet mit einem
Kern-Reset (VECTRESET), bei dem die Pins ihren Zustand behalten. Ein leerer
Chip hält die Spannung nicht selbst, dann hält der gedrückte Taster sie.
**Annahme (am Gerät prüfen):** VECTRESET startet die Firmware sauber neu.

## Warum keine fertige OpenMower-Firmware (Bewertung 08.12.2026)

| Kandidat | Ergebnis |
|---|---|
| [fw-openmower-v2](https://github.com/xtech/fw-openmower-v2) (GPL-2.0, sehr aktiv) | ChibiOS auf STM32H723 (xCore), Pi per **Ethernet**, Motoren über externe xESC/VESC per UART, also **keine eigene Motorregelung**. 10 Robotervarianten in einem Binary, LVGL, Ethernet-Bootloader. Für 896 KB Flash / ca. 560 KB RAM gebaut, der G474 hat 512 KB / 128 KB. Ein Port wäre ein dauerhafter Fork. |
| OpenMower v1 (RP2040) | Firmware nicht mehr im OpenMower-Repo. `mower_comms_v1` braucht je einen seriellen Port für das Low-Level-Board und jeden Motorregler; hier gibt es nur einen UART zum STM32. |
| [xesc_firmware](https://github.com/ClemensElflein/xesc_firmware) | VESC-Ableger, ein Motor je Controller, nicht für drei DRV8316 an einem G474. |
| [open_mower_ros](https://github.com/ClemensElflein/open_mower_ros) (GPL-3.0, sehr aktiv) | **Wird genutzt.** Spricht mit v2-Hardware über das [xbot_framework](https://github.com/ClemensElflein/xbot_framework) (MIT): Dienste mit binären Daten per UDP, Dienstsuche per Multicast. Dienstdefinitionen in [definitions-open-mower](https://github.com/xtech/definitions-open-mower) (MIT). |

## Aufbau (Ziel)

```
Pi 4 (open_mower_ros, HARDWARE_PLATFORM=2, mower_comms_v2)
 ├─ UART0 ── ZED-F9P (Nav-Platine)  ── GPS-Dienst als Linux-Prozess auf dem Pi
 └─ UART3 ══ SLIP (UDP/IP) ══ USART1 PE0/PE1 ── STM32G474
                                                 ├─ Dienste: Emergency, Power, DiffDrive,
                                                 │  Mower, IMU, Input, HighLevel, Sound
                                                 ├─ 3× DRV8316CT: Hall-Block-Kommutierung
                                                 ├─ Lader MP2759A, Akku, Ladekontakte
                                                 └─ Ein/Aus, Hall-Schalter, Summer
```

- **Transport:** xbot_framework spricht UDP. Auf dem einen UART läuft SLIP;
  der Pi bekommt mit `slattach` eine Netzwerkschnittstelle, auf dem STM32
  läuft lwIP mit `slipif`. Zu prüfen als erstes: Dienstsuche per Multicast
  über die Punkt-zu-Punkt-Verbindung. Ausweichlösung: kleine Brücke auf dem
  Pi, die Dienste lokal anbietet und per COBS-Rahmen mit dem STM32 spricht.
- **GPS:** In v2 liefert das Mainboard den GPS-Dienst. Hier hängt der F9P am
  Pi, deshalb läuft dieser Dienst (mit `libxbot-service`, Linux-Port) auf dem Pi.
- **Motoren:** DRV8316CT im 3x-PWM-Modus. Auf der Platine hängen die INLx
  aller drei Treiber gemeinsam an DRV_EN, einzelne Phasen lassen sich also
  nicht hochohmig schalten; deshalb keine Block-Kommutierung, sondern
  Sinus-Kommutierung (SVPWM, alle drei Phasen aktiv) mit dem Spannungszeiger
  90° vor der Mitte des Hall-Sektors. Die Lage der Hall-Sektoren misst die
  Firmware nach jedem Einschalten beim ersten Fahrbefehl selbst (Zeiger
  zweimal langsam herumdrehen, gut 3 s); Reihenfolge und Versatz der
  Hall-Leitungen sind damit egal. PWM 20 kHz mittenzentriert auf TIM8
  (Mähmotor), TIM20 (links), TIM1 (rechts). DRVOFF ist zusätzlich hart mit
  der Stopptaste verbunden.
  **Annahmen (am Gerät prüfen):** Vorwärts-Richtung je Rad
  (`kLeftForward`/`kRightForward` in [`src/app/motors.hpp`](src/app/motors.hpp)),
  Polpaare des Mähmotors (nur Anzeige), Reglerwerte in `kWheelParams`.
- **Software-Basis:** eigener Code, CMSIS (Apache-2.0) direkt auf Registern;
  geplant FreeRTOS (MIT) und lwIP (BSD) für den Transport, `libxbot-service`
  (MIT) für die Dienste. Code aus fw-openmower-v2 (GPL-2.0) nur gezielt und
  gekennzeichnet.

## Fahrplan

1. ✓ Grundgerüst, Pinprüfung, Ein/Aus, CI
2. ✓ Transport SLIP + xbot, EmergencyService, Simulation mit
   Integrationstest. **Offen:** Test mit echtem Pi und `mower_comms_v2`
   (erst NUCLEO-G474RE, dann Platine), vor allem die Dienstsuche per
   Multicast über `sl0`.
3. ✓ Motorregelung, DiffDrive- und Mower-Dienst, Simulation mit
   Motormodell und Integrationstest. **Offen:** Inbetriebnahme an der
   Platine (erst ein Rad aufgebockt), Strommessung prüfen (Nullpunkt,
  Vorzeichen, Abtastzeitpunkt mit dem Oszilloskop), Grenzwerte nach der
  Messung im Mäher festlegen, Kippen über die IMU
4. ✓ IMU, Power (Akku, Lader, Ladekontakte), Kipperkennung, Watchdog,
   Integrationstest `sim_power.py`; Summer mit `sim_sound.py`.
   ✓ Folientastatur (InputService, LEDs, `sim_input.py`).
   **Offen:** Temperaturen, Tasten und LEDs an der echten Folie prüfen. ✓ Motorstrom synchron
   zur PWM mit Stromgrenze und Blockade-Erkennung (`test_motor`,
   `sim_motors.py` mit Last und Blockade)
5. GPS-Dienst auf dem Pi, Einrichtung des Pi (`config.txt`, `slattach`)

## Einrichtung des Pi (Netz zum STM32)

```sh
# /boot/firmware/config.txt: UART3 auf GPIO4/5
#   dtoverlay=uart3
# Gerätename von UART3 mit "ls -l /dev/serial* /dev/ttyAMA*" prüfen (hier ttyAMA3 angenommen)
sudo ldattach -s 921600 SLIP /dev/ttyAMA3   # oder: slattach -p slip -s 921600 /dev/ttyAMA3 &
sudo ip addr add 10.66.0.1 peer 10.66.0.2 dev sl0
sudo ip link set sl0 mtu 1500 multicast on up
```

In `open_mower_ros` dann `HARDWARE_PLATFORM=2` und für `mower_comms_v2`
den Parameter `bind_ip` auf `10.66.0.1` setzen, damit die Dienstsuche
(Multicast 233.255.255.0:4242) über `sl0` läuft. Adressen und Baudrate:
[`src/target/net_config.hpp`](src/target/net_config.hpp). Prüfen:
`ping 10.66.0.2`.

**Annahmen (offen, am Gerät prüfen):**
- Die Säulen-Sensoren melden Anheben mit High (Magnet entfernt sich), siehe
  `kLiftedWhenHigh` in [`src/target/hal_target.cpp`](src/target/hal_target.cpp).
- Akku-NTC 10 kΩ, B = 3950; Akkustrom positiv beim Laden
  ([`include/analog.hpp`](include/analog.hpp)).
- IMU oben auf der Platine, Sensorachsen = Fahrzeugachsen, bis ROS
  `AxisRemap` schickt (wichtig für die Kipperkennung).
- Kippgrenze 35°, Abschaltstrom 0,1 A, Ladezeitlimit 6 h.

## Einrichtung des Pi (Ein/Aus)

```
# /boot/firmware/config.txt
gpio=22-25=ip,np                       # SWD/NRST/BOOT0 hochohmig lassen
dtoverlay=gpio-shutdown,gpio_pin=6     # STM32 zieht GPIO6 auf Low -> Herunterfahren
dtoverlay=gpio-poweroff,gpiopin=26     # Pi meldet "heruntergefahren" mit High
```

Ein langer Druck (2 s) auf den Power-Taster fährt den Pi herunter, wartet
auf GPIO26 (höchstens 60 s), schaltet die 5 V ab und löst die Selbsthaltung.
Logik und Zeiten: [`include/power_logic.hpp`](include/power_logic.hpp).
