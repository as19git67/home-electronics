# GPS-Dienst auf dem Pi (ZED-F9P)

Beim OpenMower-v2-Mainboard liefert die Firmware den `GpsService`
(Dienst-ID 6, [`gps_service.json`](https://github.com/xtech/definitions-open-mower)).
Beim Minimo hängt der ZED-F9P der Nav-Platine aber am Pi (UART0, GPIO14/15),
nicht am STM32. Deshalb läuft dieser Dienst als eigener Linux-Prozess auf dem Pi.
`mower_comms_v2` findet ihn per Multicast wie die Dienste der Firmware und merkt
keinen Unterschied.

Das Verhalten entspricht dem `GpsService` der v2-Firmware (v1.5.0):

| Ausgang | Inhalt |
|---|---|
| `Position` | Breite, Länge (Grad), Höhe über NN (m) aus UBX-NAV-PVT |
| `PositionHorizontalAccuracy` / `PositionVerticalAccuracy` | hAcc / vAcc in m |
| `FixType` | `FIX` oder `FLOAT` (nur bei RTK, sonst nicht gesendet) |
| `MotionVectorENU` | Geschwindigkeit Ost, Nord, oben in m/s |

Nachrichten ohne `gnssFixOK` oder mit `invalidLlh` werden wie in der Firmware
verworfen. Der Eingang `RTCM` (vom NTRIP-Client in ROS) geht unverändert an den
Empfänger. Nur das Protokoll UBX wird unterstützt; der Register `Uart` wird
ignoriert, die Schnittstelle steht auf der Kommandozeile. Ändert ROS den Register
`Baudrate`, öffnet der Dienst die Schnittstelle mit der neuen Baudrate neu.

## Bauen und testen

```sh
cmake -S . -B build && cmake --build build -j
ctest --test-dir build                     # UBX-Auswertung
python3 -m venv /tmp/venv
/tmp/venv/bin/pip install ./build/_deps/xbot_framework-src/xbot_service_interface_py
/tmp/venv/bin/python test/sim_gps.py build/minimo-gps-service \
  build/_deps/om_definitions-src/gps_service.json   # Dienst gegen xbot-Client
```

Der Integrationstest spielt erzeugte NAV-PVT-Rahmen über `--port replay:DATEI`
ab, verbindet sich wie `mower_comms_v2` und prüft Position, Genauigkeit,
RTK-Status, Geschwindigkeit und die Weitergabe von RTCM.

`xbot_framework` und die Dienstdefinitionen holt CMake in genau der Version, die
open_mower_ros v1.5.0 einbindet (gleich wie in [`../../firmware`](../../firmware)).
Wenn GitHub-Archive nicht erreichbar sind:
`-DFETCHCONTENT_SOURCE_DIR_LWJSON=… -DFETCHCONTENT_SOURCE_DIR_HEATSHRINK=…`
auf lokale Klone zeigen lassen.

## Auf dem Pi

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j4
sudo install build/minimo-gps-service /usr/local/bin/
sudo install -m 644 minimo-gps.service /etc/systemd/system/
sudo systemctl enable --now minimo-gps
```

- `config.txt`: `enable_uart=1`, `dtoverlay=disable-bt` (UART0 ist dann
  `/dev/ttyAMA0`), serielle Konsole aus.
- Der Dienst bindet an `10.66.0.1` (sl0). Das muss dieselbe Adresse sein wie
  `ll/bind_ip` von `mower_comms_v2` in `mower_params.yaml`.
- In `mower_params.yaml` unter `ll/services/gps`: `baud_rate: 921600`,
  `protocol: "UBX"`, `absolute_coords: true` (Vorgaben aus
  `openmower_defaults_v2.yaml`) und die Datum-Koordinaten.

### Einstellungen am ZED-F9P (UART1)

Noch nicht automatisiert, einmalig per u-center oder später per Skript:

- UART1 921600 Baud, Eingang UBX + RTCM3, Ausgang UBX (NMEA aus)
- UBX-NAV-PVT auf UART1 bei jeder Messung, Messrate 5 Hz (200 ms)
- Dynamikmodell passend für langsame Fahrzeuge
- Im Flash speichern

## Offen

- Test am echten F9P und mit `mower_comms_v2` über sl0 (Multicast über SLIP).
- Konfigurationsskript für den F9P (UBX-CFG-VALSET) statt u-center.
