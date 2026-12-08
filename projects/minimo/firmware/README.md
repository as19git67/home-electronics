# Minimo-Firmware (STM32G474VET6)

Firmware für den Mikrocontroller der Hauptplatine `hauptplatine_mp2759`.
Gegenüber dem Raspberry Pi verhält sie sich wie ein OpenMower-v2-Mainboard,
damit die OpenMower-Software ([open_mower_ros](https://github.com/ClemensElflein/open_mower_ros),
App, Kartierung) unverändert läuft.

## Stand

Grundgerüst: Takt 170 MHz aus HSI16, sicherer Startzustand aller Ausgänge
(Endstufen aus, Treiber schlafen), Selbsthaltung und Ein/Aus mit geordnetem
Herunterfahren des Pi, Status-LED. Die Pinbelegung steht in
[`include/board.hpp`](include/board.hpp) und wird in der CI gegen
[`../hauptplatine.py`](../hauptplatine.py) und
[`../docs/pinbelegung-mp2759.md`](../docs/pinbelegung-mp2759.md) geprüft.

```sh
# Build (arm-none-eabi-gcc, CMake ≥ 3.22; CMSIS wird beim Konfigurieren geholt)
cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
cmake --build build
# Logiktests auf dem PC
cmake -S test -B build-test && cmake --build build-test && ctest --test-dir build-test
# Pinbelegung prüfen
python3 tools/check_pins.py
```

Flashen vom Pi aus über SWD (GPIO24/25, NRST GPIO23) mit OpenOCD
(`bcm2835gpio`), siehe [`../docs/hauptplatine.md`](../docs/hauptplatine.md).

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
                                                 │  Mower, IMU, Input, Meta
                                                 ├─ 3× DRV8316CT: Hall-Block-Kommutierung
                                                 ├─ Lader MP2759A, Akku, Ladekontakte
                                                 └─ Ein/Aus, Hall-Schalter, Regen, Summer
```

- **Transport:** xbot_framework spricht UDP. Auf dem einen UART läuft SLIP;
  der Pi bekommt mit `slattach` eine Netzwerkschnittstelle, auf dem STM32
  läuft lwIP mit `slipif`. Zu prüfen als erstes: Dienstsuche per Multicast
  über die Punkt-zu-Punkt-Verbindung. Ausweichlösung: kleine Brücke auf dem
  Pi, die Dienste lokal anbietet und per COBS-Rahmen mit dem STM32 spricht.
- **GPS:** In v2 liefert das Mainboard den GPS-Dienst. Hier hängt der F9P am
  Pi, deshalb läuft dieser Dienst (mit `libxbot-service`, Linux-Port) auf dem Pi.
- **Motoren:** DRV8316CT im 3x-PWM-Modus; Block-Kommutierung nach den Hall-
  Sensoren (Hall-XOR am Timer für die Drehzahl), Strommessung über die
  integrierten Verstärker, Drehzahlregelung für die Räder, Anlauf und
  Blockiererkennung für den Mähmotor. DRVOFF ist zusätzlich hart mit der
  Stopptaste verbunden.
- **Software-Basis:** eigener Code, CMSIS (Apache-2.0) direkt auf Registern;
  geplant FreeRTOS (MIT) und lwIP (BSD) für den Transport, `libxbot-service`
  (MIT) für die Dienste. Code aus fw-openmower-v2 (GPL-2.0) nur gezielt und
  gekennzeichnet.

## Fahrplan

1. ✓ Grundgerüst, Pinprüfung, Ein/Aus, CI
2. Transport SLIP + xbot-Dienstsuche gegen `mower_comms_v2` (erst auf einem
   NUCLEO-G474RE mit Pi, dann auf der Platine)
3. Motorregelung (ein Rad, dann alle drei), Emergency-Dienst mit Stopptaste,
   Säulen und Kippen
4. IMU, Power (Akku, Lader, Ladekontakte), Input, Mower, Summer
5. GPS-Dienst auf dem Pi, Einrichtung des Pi (`config.txt`, `slattach`)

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
