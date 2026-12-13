# Einrichtung des Pi 4 für den Minimo

Grundlage ist das offizielle [OpenMowerOS v2](https://github.com/ClemensElflein/OpenMowerOS)
(Raspberry Pi OS mit Docker/Dockge, `open_mower_ros` als Container). Für den
Minimo kommen drei Dinge dazu: die SLIP-Verbindung zum STM32, der GPS-Dienst
für den ZED-F9P ([`../gps-service`](../gps-service)) und eigene Parameter.

## 1. OpenMowerOS und feste Version

Image flashen wie im OpenMowerOS-README. Dann in Dockge
(`http://openmower.local:5001/compose/openmower`) die `.env` anpassen:

```sh
VERSION="1.5.0"        # fest, nicht "latest": die Firmware ist gegen v1.5.0 getestet
HARDWARE_PLATFORM=2
MOWER="CUSTOM"
```

Eine neuere Version erst übernehmen, wenn die Minimo-Firmware und der
GPS-Dienst dagegen getestet sind (xbot_framework und Dienstdefinitionen in
`firmware/cmake/xbot.cmake` und `gps-service/cmake/xbot.cmake` mitziehen).

**Zu prüfen:** Ob OpenMowerOS anhand von `FIRMWARE` selbst versucht, eine
v2-Firmware zu flashen. Die Minimo-Firmware kommt über SWD vom Pi
(siehe [`../../docs/hauptplatine.md`](../../docs/hauptplatine.md)), nicht über
den Ethernet-Bootloader der v2-Boards.

## 2. config.txt

```
# /boot/firmware/config.txt
enable_uart=1
dtoverlay=disable-bt        # UART0 (GPIO14/15) für den F9P als /dev/ttyAMA0
dtoverlay=uart3             # UART3 (GPIO4/5) für den STM32
dtparam=audio=off           # analoger Ausgang aus
dtoverlay=max98357a,sdmode-pin=16   # Lautsprecher (I2S GPIO18/19/21), Verstärker ein über GPIO16
```

Sprachausgabe (Piper, Lautstärke, Gehäuse): [`../../docs/sprachausgabe.md`](../../docs/sprachausgabe.md).

Serielle Konsole abschalten (`raspi-config` → Interface → Serial: Login-Shell
nein, Schnittstelle ja). Gerätenamen prüfen: `ls -l /dev/serial* /dev/ttyAMA*`.
Die Einträge für Ein/Aus stehen im [Firmware-README](../../firmware/README.md).

## 3. SLIP zum STM32

```sh
sudo apt install net-tools          # slattach
sudo install minimo-slip-up /usr/local/sbin/
sudo install -m 644 minimo-slip.service /etc/systemd/system/
sudo systemctl enable --now minimo-slip
ping 10.66.0.2
```

## 4. GPS-Dienst

Bauen und installieren wie in [`../gps-service/README.md`](../gps-service/README.md).
Die Unit startet nach `minimo-slip` und bindet an `10.66.0.1`.

## 5. Parameter

[`mower_params.yaml`](mower_params.yaml) und [`inputs.yaml`](inputs.yaml)
(Tasten der Folientastatur) nach `/home/openmower/params/` kopieren
und die mit ANPASSEN markierten Werte eintragen (Datum, IMU-Achsen, Spurweite,
Encoder). Dann den Stack in Dockge neu starten.

## Prüfen

```sh
ip addr show sl0                    # 10.66.0.1 peer 10.66.0.2, MULTICAST
systemctl status minimo-slip minimo-gps
docker logs open_mower_ros 2>&1 | grep -i -E "service|gps"
```
