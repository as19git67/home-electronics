# led-kerzen

LED-Kerzen in Teelichtgröße (etwa 38 mm Durchmesser) smart machen: per Funk
ein- und ausschalten und dimmen, mit flackerndem Licht und einem runden,
aufladbaren Akku von höchstens 10 mm Höhe.

Stand: Recherche (Dezember 2026). Es gibt noch keine Schaltung und kein
Layout. Dieser Ordner hält die Ergebnisse fest: Akku-Auswahl, Funkvarianten,
Laufzeitrechnung und die Empfehlung.

## Ergebnis in Kürze

- **Empfehlung:** Nordic **nRF52840** mit ESPHome als **Zigbee Sleepy End
  Device**, zum Beispiel auf einem Seeed XIAO nRF52840 (21 × 17,5 mm). Im
  Standby zieht er etwa 20–25 µA, mit leuchtender LED etwa 5,6 mA.
- **Laufzeit:** Mit einem runden LiPo um 300 mAh hält die Kerze bei 3 h
  Leuchten pro Tag etwa zwei Wochen. Fast der ganze Verbrauch geht in die LED,
  nicht in den Funk.
- **WLAN scheidet aus.** Mit ESPHome über WLAN hält der Akku weniger als einen
  Tag.

## Akkus: rund, höchstens 10 mm hoch

| Typ | Maße (Ø × Höhe) | Kapazität | Bemerkung |
|---|---|---|---|
| LIR2450 | 24,5 × 5 mm | 110–120 mAh | Standardentladung 0,2 C, maximal je nach Hersteller 0,5–2 C |
| LIR2477 | 24,5 × 7,7 mm | 180–200 mAh | |
| LIR3032 / LIR3048 | 30 × 3,2 / 4,8 mm | bis etwa 250 mAh | |
| Runde LiPo-Pouch-Zelle | 30–35 mm Ø, 5–8 mm | 200–500 mAh | passt am besten ins Teelicht, braucht Schutzschaltung |

Li-Ion-Zellen verlieren durch Selbstentladung etwa 2–3 % pro Monat. Standby-
Laufzeiten über 100 Tage sind deshalb eher theoretisch.

## Kann ESPHome nur über Bluetooth gesteuert werden?

Nein. ESPHome spricht mit Home Assistant über WLAN oder Ethernet (native API),
neuerdings auch über Thread und Zigbee. Bluetooth dient in ESPHome nur als
Sensor-Empfänger oder als Bluetooth-Proxy für andere Geräte. Ein ESP32 im WLAN
zieht dauernd 20–100 mA, kurz sogar über 300 mA, und leert einen Knopfzellen-
Akku in Stunden.

Sparsame Wege:

- **Zigbee als Sleepy End Device** (ESPHome-Komponente `zigbee`): auf nRF52
  seit ESPHome 2026.1, auf ESP32-C5/C6/H2 seit 2026.11 auch als Sleepy End
  Device. Das Gerät schaltet den Empfänger zwischen den Abfragen ab und fragt
  alle 3–7,5 s beim Elternknoten nach. Grenzen: nur `switch`, `number`,
  `sensor` und `binary_sensor`, kein `light`. Auf dem nRF52 höchstens 8
  Endpunkte. Jede Konfigurationsänderung erfordert, das Gerät neu anzulernen.
  Braucht einen Zigbee-Koordinator (ZHA oder Zigbee2MQTT).
- **Thread als Sleepy End Device** (ESPHome-Komponente `openthread`,
  `device_type: MTD` mit `poll_period`): ESP32-C5/C6/H2 und nRF52840. Braucht
  einen Thread Border Router. OTA geht nicht, solange `poll_period` > 0 ist.
- **BLE ohne ESPHome auf der Kerze:** eigene Firmware (z. B. Zephyr) auf nRF52
  oder ESP32-C3. Ein ESPHome-Gerät in der Nähe verbindet sich als Proxy bzw.
  per `ble_client` und schaltet die Kerze.
- **WLAN mit Deep Sleep:** sparsamer, aber Befehle kommen erst beim nächsten
  Aufwachen an.

Der nRF52840 ist kein ESP32. Er ist ein Mikrocontroller von Nordic
Semiconductor (ARM Cortex-M4) mit Bluetooth LE, Zigbee und Thread, aber ohne
WLAN. ESPHome unterstützt ihn als eigene Plattform (`nrf52`, auf Zephyr).
Kleine fertige Module: Seeed XIAO nRF52840 (21 × 17,5 mm), nice!nano.

## Datenblattwerte

| Chip | Funk RX | Funk TX (0 dBm) | Schlaf | Quelle |
|---|---|---|---|---|
| nRF52840 | 4,6 mA | 4,8 mA | 1,5 µA System ON mit RTC, 0,4 µA System OFF; Versorgung 1,7–5,5 V | [Key Features](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/keyfeatures_html5.html) |
| ESP32-H2 | 25 mA (802.15.4), 24 mA (BLE) | 36 mA | Modem-Sleep 6–17 mA, Light Sleep 85 µA bzw. 25 µA, Deep Sleep 7 µA | [Datenblatt](https://documentation.espressif.com/esp32-h2_datasheet_en.html) |
| ESP32-C3 | 84 mA (WLAN) | bis 335 mA (WLAN, 21 dBm) | Modem-Sleep 13–28 mA, Light Sleep 130 µA, Deep Sleep 5 µA | [Datenblatt](https://documentation.espressif.com/esp32-c3_datasheet_en.html) |

Messwerte aus der Praxis:

- nRF52 mit ESPHome-Zigbee: etwa 16 µA im Mittel, sobald der Stack sich
  eingependelt hat ([botmonster](https://botmonster.com/smart-home/esphome-zigbee-nrf52-end-device/)).
- ESP32-H2 mit ESPHome-Zigbee: etwa 24 mA, weil kein Light Sleep lief
  ([Home-Assistant-Forum](https://community.home-assistant.io/t/high-energy-consumption-of-esp32-h2/1034671)).
  Light Sleep über [ESP32 Power Management](https://esphome.io/components/power_management/esp32_power_management/)
  ist für Zigbee nicht dokumentiert und unerprobt.

## Laufzeitrechnung

Annahmen:

- LED mit Flackereffekt zieht im Mittel 5 mA. Gekaufte Teelichter kommen mit
  2–3 mA aus, dann verlängert sich die Laufzeit beim Leuchten fast auf das
  Doppelte.
- Nutzbar sind 85 % der Nennkapazität.
- Werte ohne Selbstentladung. Die Ströme der Funkvarianten sind aus den Werten
  oben abgeschätzt, nicht gemessen.

Angaben in Tagen: „nur Standby“ / „3 h Leuchten pro Tag“.

| Variante | Ruhe | Leuchten | Reaktion | LIR2450 (120 mAh) | LIR2477 (180 mAh) | LiPo 200 mAh | LiPo 300 mAh | LiPo 500 mAh |
|---|---|---|---|---|---|---|---|---|
| ESPHome WLAN dauernd (ESP32-C3) | ~25 mA | ~30 mA | < 1 s | 0 / 0,2 | 0 / 0,2 | 0 / 0,3 | 0 / 0,4 | 1 / 0,7 |
| ESPHome WLAN, Deep Sleep, alle 5 min wach (ESP32-C3) | ~1,5 mA | ~25 mA | bis 5 min | 3 / 1,0 | 4 / 1,4 | 5 / 1,6 | 7 / 2,4 | 12 / 4,0 |
| **ESPHome Zigbee-SED (nRF52840)** | ~25 µA | ~5,6 mA | 3–7 s | 170 / 5,9 | 255 / 8,8 | 283 / 9,8 | 425 / 14,7 | 708 / 24,5 |
| ESPHome Zigbee/Thread-SED (ESP32-H2), Light Sleep läuft | ~0,2 mA | ~12 mA | 3–7 s | 21 / 2,5 | 32 / 3,8 | 35 / 4,2 | 53 / 6,3 | 89 / 10,6 |
| ESPHome Zigbee/Thread (ESP32-H2), ohne Light Sleep | ~8 mA | ~13 mA | 3–7 s | 1 / 0,5 | 1 / 0,7 | 1 / 0,8 | 1 / 1,2 | 2 / 2,1 |
| BLE, eigene Firmware (nRF52840) + Proxy | ~20 µA | ~5,6 mA | ~1 s | 212 / 5,9 | 319 / 8,9 | 354 / 9,9 | 531 / 14,8 | 885 / 24,7 |
| BLE, eigene Firmware (ESP32-C3) + Proxy | ~0,5 mA | ~12 mA | ~1 s | 8 / 2,2 | 13 / 3,3 | 14 / 3,7 | 21 / 5,5 | 35 / 9,1 |

Gerechnet als `Kapazität × 0,85 / (Ruhe × 21 h + Leuchten × 3 h)` pro Tag.

## Hinweise für den Entwurf

- WLAN-Spitzen über 300 mA überfordern LIR-Knopfzellen.
- Der nRF52840 verträgt bis 5,5 V (VDDH) und kann direkt am Li-Ion-Akku
  laufen, ohne eigenen Spannungsregler.
- Schutzschaltung und Ladeschaltung sollten nur wenige µA Ruhestrom ziehen,
  sonst bestimmen sie die Standby-Zeit.
- ESPHome-Zigbee kennt kein `light`. Ein/Aus geht über `switch`, die
  Helligkeit über `number`. Ob ESPHome auf dem nRF52 das Flackern per PWM
  sauber erzeugt, muss ein Testaufbau zeigen.

## Offene Punkte

- Gibt es schon einen Zigbee-Koordinator in Home Assistant? Wenn nicht, ist BLE
  mit eigener nRF52-Firmware gleich sparsam.
- Testaufbau: XIAO nRF52840 mit ESPHome-Zigbee, PWM-Flackern und Strommessung.
- Laden: USB-C, Kontakte im Boden oder induktiv.

## Quellen

- [ESPHome Zigbee](https://esphome.io/components/zigbee/)
- [ESPHome OpenThread](https://esphome.io/components/openthread/)
- [ESPHome nRF52](https://esphome.io/components/nrf52/)
- [ESPHome 2026.11.0 (Sleepy End Device auf ESP32)](https://esphome.io/changelog/2026.11.0.html)
- [ESPHome ESP32 Power Management](https://esphome.io/components/power_management/esp32_power_management/)
- [nRF52840 Key Features](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/keyfeatures_html5.html)
- [ESP32-H2 Datenblatt](https://documentation.espressif.com/esp32-h2_datasheet_en.html)
- [ESP32-C3 Datenblatt](https://documentation.espressif.com/esp32-c3_datasheet_en.html)
- [LIR2450 Datenblatt](https://www.batteryspace.com/prod-specs/2419.pdf)
- [Messung nRF52-Zigbee mit ESPHome](https://botmonster.com/smart-home/esphome-zigbee-nrf52-end-device/)
- [Messung ESP32-H2 mit ESPHome](https://community.home-assistant.io/t/high-energy-consumption-of-esp32-h2/1034671)
