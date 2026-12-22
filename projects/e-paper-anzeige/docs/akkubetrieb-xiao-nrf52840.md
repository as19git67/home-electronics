# Akkubetrieb: Umbau auf Seeed XIAO nRF52840 mit flachem LiPo

Stand: Dezember 2026. Gemessen ist nur die Refresh-Dauer der jetzigen Anzeige
(3–4 s), alles andere ist Abschätzung. Frage: Kann die Anzeige mit
einem XIAO nRF52840 und einem flachen LiPo so laufen, dass sie nicht alle
paar Tage geladen werden muss?

## Ergebnis in Kürze

- **Ja, mit Laufzeiten von Monaten bis über einem Jahr**, wenn die Anzeige
  nicht mehr jede Minute neu zeichnet. Der Verbrauch hängt fast nur an der
  Zahl der Display-Refreshes, nicht am Mikrocontroller.
- **Der jetzige Refresh dauert 3–4 s, nicht 26 s.** Das ESPHome-Modell
  `7.50in-bv3` steuert das Dreifarb-Panel nur in Schwarz-Weiß an. Die 26 s
  gelten erst, wenn auch Rot gezeichnet wird. Eine frühere Fassung rechnete
  mit 26 s und kam auf viel zu kurze Laufzeiten.
- **Mit Refresh alle 15 oder 30 min** hält schon ein 1000-mAh-LiPo mit dem
  jetzigen Panel in Schwarz-Weiß rechnerisch über ein Jahr.
- **Die Uhrzeit im Minutentakt** kostet mit dem jetzigen Panel rund 24 mAh am
  Tag. Ein 2000-mAh-Akku hält damit gut zwei Monate, das Bild flackert aber
  jede Minute 3–4 s.
- **Mit Rot** dauert jeder Refresh bis 26 s und braucht rund sechsmal so viel
  Energie: alle 30 min etwa ein Jahr mit 2000 mAh, alle 15 min fünf Monate.
- **Ein reines Schwarz-Weiß-Panel (7,5" V2)** lohnt sich vor allem für die Uhr
  im Minutentakt, weil es Teil-Refresh kann. Bei 15 oder 30 min bringt es kaum
  mehr Laufzeit.
- **Haken: ESPHome kann das auf dem nRF52 nicht.** ESPHome läuft zwar auf dem
  XIAO nRF52840, aber Displays und die native API gibt es dort nicht, und
  über Zigbee kann das Gerät nur Zahlen und Schalter empfangen (höchstens
  8 Endpunkte). Für Wetter-Icon und 24 Diagrammbalken reicht das nicht. Die
  Daten kommen am besten per Bluetooth LE von einem ESPHome-ESP32 am Netz,
  auf dem XIAO läuft eigene Firmware (Arduino mit GxEPD2 oder Zephyr).
- **Ein ESP32 mit WLAN im Deep Sleep** schafft mit 2000 mAh nur Wochen bis
  wenige Monate, weil jedes Aufwachen mit WLAN-Anmeldung und
  Home-Assistant-Verbindung mehrere Sekunden bei rund 100 mA dauert.

## Kann der XIAO nRF52840 das Display ansteuern?

Ja. Das Display hängt an SPI (nur Schreiben) plus CS, DC, RST und BUSY,
das hat der XIAO alles.

| Punkt | Wert |
|---|---|
| Auflösung | 800 × 480 |
| Bildpuffer | 48 000 Byte je Farbebene, beim Dreifarb-Panel zwei Ebenen = 96 kB |
| RAM nRF52840 | 256 kB, der Puffer passt komplett hinein |
| Refresh Dreifarb-Panel (B), nur Schwarz-Weiß | 3–4 s, gemessen an der jetzigen Anzeige (`7.50in-bv3`, Aufdruck `075RW-Z08-C2`) |
| Refresh Dreifarb-Panel (B), mit Rot | etwa 26 s voll, 48 mW typisch beim Refresh, Standby unter 0,01 µA (Waveshare) |
| Refresh Schwarz-Weiß 7,5" V2 | etwa 5 s voll, Teil-Refresh unter 1 s (Annahme nach Waveshare-Angaben, nicht nachgelesen) |

**Treiberboard:** Das Panel hat ein 24-poliges Folienkabel. Das Seeed
**ePaper Driver Board for XIAO** hat dieselbe Buchse, führt das 7,5"-Panel in
Schwarz-Weiß und Dreifarb (800 × 480) als unterstützt mit dem XIAO nRF52840
und hat einen JST-Akkustecker mit Laderegler und einen Schalter. Belegung:
RST D0, CS D1, BUSY D2, DC D3, SCK D8, MOSI D10. Ob das Seeed-Board genau den
Controller des Waveshare-Panels (B V3) treibt, ist vor dem Kauf zu prüfen;
die Bibliothek GxEPD2 kennt beide 7,5"-Varianten und kann das Panel mit dem
Aufdruck `Z08` (dort GDEW075Z08 und GDEY075Z08) auch im schnellen
Schwarz-Weiß-Modus ansteuern.

Der XIAO nRF52840 hat selbst ebenfalls einen Lader (50 oder 100 mA, über
P0.13) und misst die Akkuspannung an P0.31, wenn P0.14 low ist.

## Annahmen der Rechnung

| Größe | Wert | Quelle |
|---|---|---|
| Ruhestrom XIAO + Treiberboard + Spannungsteiler | 20 µA (0,48 mAh/Tag) | Seeed nennt unter 5 µA für den XIAO, Rest Sicherheitszuschlag; messen |
| Energie je Refresh Dreifarb-Panel, nur Schwarz-Weiß | 14,5 mA × 4 s ≈ **0,016 mAh** | Dauer gemessen (oberer Wert), Leistung wie mit Rot angenommen |
| Energie je Refresh Dreifarb-Panel, mit Rot | 48 mW × 26 s ≈ 14,5 mA × 26 s ≈ **0,105 mAh** | Waveshare |
| Energie je Refresh Schwarz-Weiß V2 | ≈ 8 mA × 5 s ≈ **0,012 mAh** | Annahme |
| Energie je Teil-Refresh Schwarz-Weiß | ≈ **0,001 mAh** | Annahme |
| Rechnen + BLE-Empfang je Aktualisierung | ≈ 5 mA × 0,5 s, vernachlässigbar | Annahme |
| Nutzbare Akkukapazität | 80 % | Alterung, Abschaltschwelle |

Während das Panel den Refresh macht, schläft der nRF52 und wartet per
Interrupt auf BUSY. Nach dem Refresh geht das Panel in den Deep-Sleep-Modus,
das Bild bleibt ohne Strom stehen.

## Verbrauch pro Tag

| Szenario | Dreifarb-Panel, nur Schwarz-Weiß (jetzt) | Dreifarb-Panel mit Rot | Schwarz-Weiß V2 |
|---|---|---|---|
| A: Uhr jede Minute (1440 Refreshes) | ≈ 24 mAh | ≈ 152 mAh | ≈ 2,5 mAh (Teil-Refresh, stündlich voll) |
| B: alle 15 min (96) | ≈ 2,0 mAh | ≈ 10,7 mAh | ≈ 1,7 mAh |
| C: alle 30 min, 6–23 Uhr (34) | ≈ 1,0 mAh | ≈ 4,1 mAh | ≈ 0,9 mAh |

## Laufzeit mit flachem LiPo

Jetziges Dreifarb-Panel, nur Schwarz-Weiß:

| Akku (Beispielmaß) | A | B | C |
|---|---|---|---|
| 1000 mAh (ca. 5 × 34 × 50 mm) | 5 Wochen | > 1 Jahr | > 1 Jahr |
| 2000 mAh (ca. 6 × 50 × 80 mm) | 2 Monate | > 1 Jahr | > 1 Jahr |
| 4000 mAh (ca. 8 × 60 × 100 mm) | 4,5 Monate | > 1 Jahr | > 1 Jahr |

Zum Vergleich mit Rot und mit dem Schwarz-Weiß-Panel V2:

| Akku | A mit Rot | B mit Rot | C mit Rot | A V2 | B V2 |
|---|---|---|---|---|---|
| 1000 mAh | 5 Tage | 2,5 Monate | 6,5 Monate | 10 Monate | > 1 Jahr |
| 2000 mAh | 10 Tage | 5 Monate | 13 Monate | > 1 Jahr | > 1 Jahr |
| 4000 mAh | 3 Wochen | 10 Monate | > 1 Jahr | > 1 Jahr | > 1 Jahr |

Das 7,5"-Panel misst etwa 170 × 111 mm, ein 2000- bis 4000-mAh-LiPo passt
flach dahinter. Über ein Jahr hinaus begrenzt die Selbstentladung des LiPo
(2–3 % pro Monat), Werte darüber sind theoretisch.

## Datenweg zu Home Assistant

| Weg | Bewertung |
|---|---|
| **BLE über ESPHome-Gateway** (empfohlen) | Ein ESP32 am Netz mit ESPHome holt Wetter, Uhrzeit und `sensor.regen_diagramm` aus Home Assistant und stellt sie als BLE-Charakteristik bereit (Komponente `esp32_ble_server`, zu prüfen). Der XIAO wacht auf, verbindet sich kurz, liest etwa 60 Byte (Zeit, Wettercode, 24 Werte, Intervall, Startzeit), zeichnet und schläft wieder. Jedes vorhandene ESPHome-Gerät in Reichweite kann das Gateway sein. |
| Zigbee (ESPHome auf nRF52) | Empfangen gehen nur `number` und `switch`, höchstens 8 Endpunkte. Für 24 Balken plus Icon nicht geeignet. |
| Thread / Matter | Möglich, aber eigene Firmware mit viel Aufwand und ein Thread-Border-Router nötig. |
| BLE-Advertising vom Gateway | Spart den Verbindungsaufbau, aber Nutzdaten je Paket knapp; nur als Optimierung. |

Weil der XIAO keine Uhr aus Home Assistant bekommt, liefert das Gateway bei
jeder Verbindung die Zeit mit; der RTC-Takt des nRF52 reicht für den Rest.

Sinnvoll für Akkubetrieb: nur neu zeichnen, wenn sich etwas geändert hat
(Wettercode oder Diagramm), und statt der Uhrzeit „Stand HH:MM“ anzeigen.

## Vergleich: ESP32 im Deep Sleep mit ESPHome

| Größe | Wert (Annahme) |
|---|---|
| Aufwachen, WLAN, API-Verbindung, Werte abwarten | ≈ 8 s × 100 mA ≈ 0,22 mAh |
| ESPHome bleibt wach, solange das Panel 4 s refresht | ≈ 4 s × 80 mA ≈ 0,09 mAh |
| Summe je Aktualisierung (mit 0,016 mAh fürs Panel) | ≈ 0,33 mAh, rund zwanzigmal so viel wie beim nRF52 |
| Ruhestrom Waveshare ESP32-Treiberboard | unbekannt, mit USB-Seriell-Wandler und LDO eher im mA-Bereich; nicht für Akku gebaut |

Mit 2000 mAh hält ein ESP32 bei Szenario C etwa 4,5 Monate und bei Szenario B
etwa sieben Wochen, aber nur auf einer Platine mit vernachlässigbarem Ruhestrom.
Auf dem Waveshare-Board bestimmt der Ruhestrom die Laufzeit: Bei angenommenen
1 mA (24 mAh am Tag) bleiben bei Szenario C etwa sechs Wochen. Vorteil: Die
vorhandene `paper-1.yaml` bliebe fast unverändert (plus `deep_sleep`).

## Empfehlung

1. Für Akkubetrieb auf den XIAO nRF52840 mit Seeed ePaper Driver Board
   wechseln, Daten per BLE von einem ESPHome-Gateway.
2. Das vorhandene Dreifarb-Panel weiterverwenden und nur in Schwarz-Weiß
   ansteuern. Refresh alle 15 bis 30 min oder nur bei Änderung, Uhrzeit durch
   „Stand HH:MM“ ersetzen. 1000 bis 2000 mAh reichen dann über ein Jahr.
3. Ein Schwarz-Weiß-Panel 7,5" V2 nur kaufen, wenn die Uhr im Minutentakt
   bleiben soll oder das Flackern beim Refresh stört.
4. Vor dem Bau den Ruhestrom des Seeed-Boards mit XIAO messen; liegt er weit
   über 20 µA, verschiebt das vor allem die Szenarien mit wenigen Refreshes.

## Quellen

- [Waveshare 7.5inch e-Paper HAT (B) Manual](https://www.waveshare.com/wiki/7.5inch_e-Paper_HAT_(B)_Manual) – 800 × 480, 26 s Refresh, 48 mW, Standby < 0,01 µA
- [Seeed Wiki: XIAO nRF52840](https://wiki.seeedstudio.com/XIAO_BLE/) – Standby < 5 µA, 256 kB RAM, Ladestrom, Akkumessung
- [Seeed Wiki: ePaper Driver Board for XIAO](https://wiki.seeedstudio.com/xiao_eink_expansion_board_v2/) – unterstützte Panels, Pins, Akkustecker
- [ESPHome nRF52 Platform](https://esphome.io/components/nrf52/) und [ESPHome Zigbee](https://esphome.io/components/zigbee/) – Einschränkungen auf nRF52
- [GxEPD2, GDEW075Z08](https://github.com/ZinggJM/GxEPD2/blob/master/src/epd3c/GxEPD2_750c_GDEW075Z08.h) – schneller Schwarz-Weiß-Modus des Dreifarb-Panels
- [ESPHome `waveshare_epaper`](https://github.com/esphome/esphome/blob/dev/esphome/components/waveshare_epaper/waveshare_epaper.cpp) – `7.50in-bv3` zeichnet nur Schwarz-Weiß, `7.50in-bv3-bwr` auch Rot
