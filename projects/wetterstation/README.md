# wetterstation

Wetterstation mit ESP32 und ESPHome: Windgeschwindigkeit (Reed-Kontakt),
Regenmenge (Regenwippe mit Reed-Kontakt), Helligkeit (VEML7700 im Gehäuse
des Windmessers), Bodenfeuchte und Bodentemperatur (TRUEBNER SMT50),
Lufttemperatur und Luftfeuchte (SHT45 abgesetzt im Strahlungsschutz) und
Luftdruck (BMP280).

Wie beim Badheizkörper ist die Schaltung Code (`wetterstation.py`,
[SKiDL](https://github.com/devbisme/skidl)), daraus entstehen die
KiCad-Schaltpläne. Gemeinsam genutzt (siehe [README im Wurzelverzeichnis](../../README.md)):
`../../tools/kicad_schematic.py`, `../../tools/esp_parts.py` (ESP32-Modul und
3,3-V-Regler), Bibliothek `esp-hardware` in `../../lib/kicad/`.

**Stand:** Schaltpläne aller drei Platinen (ERC und Gegenprobe mit KiCad ohne
Fehler) und ESPHome-Konfiguration. Die Layouts folgen, sobald Gehäuse und
Steckverbinder feststehen (siehe „Offene Punkte“).

## Aufbau

Drei Platinen:

| Platine | Ort | Inhalt |
|---|---|---|
| Hauptplatine `kicad/wetterstation.*` | Außengehäuse am Mast | ESP32, Versorgung, Reed-Eingänge, ADC für SMT50, Luftdruck, PCA9615 |
| Windkopf `kicad/windkopf.*` | im Gehäuse des Windmessers | PCA9615-Gegenstelle, VEML7700, 3,3-V-LDO, Klemme für den Reed-Kontakt |
| Sensorkopf `kicad/sensorkopf.*` | im Strahlungsschutz | SHT45 mit 100 nF, vier Lötaugen fürs Kabel |

```
Steckernetzteil 12 V ──Kabel── Hauptplatine ──Netzwerkkabel── Windkopf (VEML7700, Reed Windrad)
                                  │  │  └─ 4-adrig ─ Sensorkopf (SHT45) im Strahlungsschutz
                                  │  └──── SMT50 (eigenes Kabel, 10 m)
                                  └─────── Regenwippe (2-adrig)
```

## Workflow

    uv run wetterstation.py

erzeugt die drei Schaltpläne in `kicad/` (A3 bzw. A4), legt beim ersten Lauf
die `.kicad_pro` und die Bibliothekstabellen an und ergänzt eigene Symbole in
`../../lib/kicad/esp-hardware.kicad_sym`. Jede Platine wird doppelt geprüft:
SKiDL-ERC und Gegenprobe mit `kicad-cli` (gleiche Verbindungen im Schaltplan
wie im Code). Positionen der Symbole stehen in `MAIN_LAYOUT`,
`WINDKOPF_LAYOUT`, `SENSORKOPF_LAYOUT`. Änderungen immer im Code, nicht in
KiCad.

Die CI baut das Projekt wie alle anderen (`ci.conf`): Schaltplan-PDFs und
ERC-Berichte liegen als Artefakt am Workflow-Lauf.

## GPIO-Belegung

| Funktion | GPIO |
|---|---|
| I²C A SDA / SCL (BMP280, ADS1115, Sensorkopf) | 21 / 22 |
| I²C B SDA / SCL (PCA9615 → Windkopf) | 32 / 33 |
| PCA9615 EN (Bus B ein/aus) | 26 |
| Windmesser (Reed) | 34 |
| Regenwippe (Reed) | 35 |
| Status-LED | 4 |
| Reserve digital (J7) | 27 |
| Flashen: TXD0 / RXD0 / IO0 / EN | 1 / 3 / 0 / – |

Strapping-Pins IO2, IO5, IO12, IO15 bleiben frei. ESPHome: [`wetterstation.yaml`](wetterstation.yaml)
(geprüft mit `esphome config`).

## Versorgung

9–24 V DC über ein zweiadriges Kabel vom Steckernetzteil im Haus (z. B. 12 V,
mind. 0,5 A). Kein 230 V im Außengehäuse, lange Kabel sind unkritisch.

- J1 → Sicherung 1 A (1206) → TVS SMBJ24CA → Schottky SS34 (Verpolschutz) →
  **RECOM R-78E5.0-1.0** (Schaltregler 7–28 V → 5 V / 1 A, THT, ohne Kühlkörper)
  → AP7361C-33E (3,3 V / 1 A, wie beim Badheizkörper).
- Die Eingangsspannung wird über 100k/10k am ADS1115 (AIN2) gemessen.
- Bedarf: ESP32 im Mittel ca. 0,1 A bei 3,3 V, WLAN-Spitzen bis ca. 0,5 A;
  alle Sensoren zusammen < 10 mA. Aus 12 V also unter 1 W.

Flashen wie beim Badheizkörper über J2 (FT232-Modul 1:1) und J3
(5 V / frei / GND / IO0), danach OTA.

## Reed-Eingänge (Wind, Regen)

Beide Kontakte schalten nach GND. Je Eingang 10 kΩ Pull-up an der Leitung,
1 kΩ in Reihe, 100 nF nach GND (Anstieg ca. 1,1 ms, Abfall ca. 0,1 ms) und
ein Schmitt-Trigger **74LVC2G17** vor dem GPIO. Prellen unter 1 ms wird
geschluckt, das Windrad darf bis über 100 Hz liefern (bei 2,4 km/h je Hz
über 240 km/h). Ein **PRTR5V0U2X** klemmt Störungen vom Kabel auf 3,3 V/GND.

ESPHome zählt mit `pulse_counter` (Hardwarezähler PCNT) die fallenden Flanken.
Umrechnungsfaktoren oben in der YAML (`wind_kmh_per_hz`, `rain_mm_per_tip`)
an die eigenen Geber anpassen: Regenwippe mit einer bekannten Wassermenge
auslitern.

## Helligkeit (VEML7700) im Windkopf

Der VEML7700 sitzt mit dem Reed-Kontakt im Gehäuse des Windmessers. Das
Kabel dorthin ist lang und liegt draußen, darum läuft I²C dort
**differentiell** über zwei **NXP PCA9615** (auf der Hauptplatine und im
Windkopf).

- Kabel: Netzwerkkabel (Außenkabel, verdrillte Paare). Klemme J8 auf der
  Hauptplatine und J1 im Windkopf 1:1:

  | Klemme | Signal | Paar |
  |---|---|---|
  | 1 / 2 | DSCL+ / DSCL− | 1 |
  | 3 / 4 | DSDA+ / DSDA− | 2 |
  | 5 / 6 | +5 V / GND | 3 |
  | 7 / 8 | GND / Reed Windrad | 4 |

- Abschluss an **beiden** Enden je Paar wie im Datenblatt (R1–R2–R1):
  P über 390 Ω an VDD(B), M über 390 Ω an GND, 100 Ω zwischen P und M
  (dieselben Werte wie auf den SparkFun-QwiicBus-Platinen).
- VDD(B) = 5 V („best operation“ laut Datenblatt), VDD(A) = 3,3 V.
- Das Datenblatt nennt 3 m Kabel bei 1 MHz und „länger bei kleinerem Takt“;
  Bus B läuft deshalb mit 50 kHz. Bis etwa 20 m ist das in der Praxis
  üblich, längere Strecken vorher testen.
- +5 V zum Windkopf über PTC 100 mA: ein Kurzschluss im Kabel legt nicht die
  ganze Station lahm. GPIO26 schaltet den PCA9615 der Hauptplatine ab
  (Bus-Reset, falls der Windkopf hängt).
- VEML7700-TT: eigener Footprint `esp-hardware:Vishay_VEML7700-TT`
  (Padmaße wie im SparkFun-Footprint; **vor der Bestellung mit der
  Maßzeichnung im Vishay-Datenblatt abgleichen**). Lichtfenster nach oben
  unter eine klare, UV-beständige Abdeckung (z. B. PMMA), nicht hinter
  getöntem Kunststoff.

## Lufttemperatur und -feuchte (SHT45 im Strahlungsschutz)

Der Sensor sitzt **nicht** im Stationsgehäuse (Eigenwärme von Regler, ESP32
und Sonne auf dem Gehäuse würde die Messung verfälschen), sondern auf dem
kleinen **Sensorkopf** in einem belüfteten Strahlungsschutz
(Lamellenhütte, fertig zu kaufen oder aus Untersetzern gebaut):

- Hütte mindestens 10–20 cm vom Stationsgehäuse, am besten darunter bzw.
  auf der Nordseite des Masts, ca. 2 m über Boden (Normhöhe).
- **SHT45-AD1F** (mit PTFE-Membran gegen Staub und Spritzwasser): ±0,1 °C,
  ±1 % rF, I²C 0x44; eingebaute Heizung gegen Betauung bei Nebel, in ESPHome
  sehr sparsam eingestellt (`heater_max_duty: 0.01`).
- Sensorkopf schmal, ohne Kupferflächen, Sensor am Platinenende: kaum Wärme
  über Kabel und Kupfer. Kabel 4-adrig bis ca. 2 m (Pull-ups 4,7 kΩ auf der
  Hauptplatine), Belegung J5 bzw. Sensorkopf: 1 +3,3 V, 2 SDA, 3 SCL, 4 GND.
- Sensorkopf mit Schutzlack überziehen, **nur den Sensor aussparen**.

Luftdruck misst der **BMP280** auf der Hauptplatine: Druck hängt nicht von
der Gehäusewärme ab. Das Gehäuse braucht dafür ein Druckausgleichselement
(Membranventil, verhindert auch Kondenswasser).

## Bodenfeuchte (SMT50)

TRUEBNER SMT50 (Datenblatt/Anleitung des Herstellers): Versorgung 3,3–30 V
(ca. 3 mA), zwei Ausgänge 0–3 V mit 10 kΩ Ausgangswiderstand, nach 300 ms
stabil, Kabel 10 m (Verlängerung bis 20 m).

- Feuchte (volumetrisch) = U × 50 / 3 %, Temperatur = (U − 0,5) × 100 °C
- Adern: braun +V, weiß GND, grün Temperatur, gelb Feuchte →
  Klemme J6: 1 braun, 2 weiß, 3 grün, 4 gelb
- Versorgung aus 5 V über PTC 100 mA.
- Messung mit **ADS1115** (16 bit, I²C 0x48, ±4,096 V): Der hohe
  Eingangswiderstand belastet die 10-kΩ-Ausgänge nicht; der ESP32-ADC wäre
  dafür zu ungenau und nichtlinear. Vor jedem Eingang PRTR5V0U2X und
  1 kΩ / 100 nF.

## Reserve (J7)

4-polige Klemme: 1 +3,3 V, 2 analog (ADS1115 AIN3), 3 digital (GPIO27),
4 GND, beide Leitungen geschützt wie oben. Gedacht z. B. für eine Windfahne
(Widerstandsnetzwerk + Teiler) oder einen weiteren Kontakt.

## Bauteile

LCSC-Nummern stehen im Code (`LCSC = {...}`) nur, wo sie sicher sind
(Widerstände/Kondensatoren aus der Basic-Liste, AP7361C, AP2112K, ESP32,
SS34, ADS1115, PRTR5V0U2X, BMP280). Noch zu ergänzen: PCA9615DP,
74LVC2G17GW, SHT45-AD1F, SMBJ24CA, Sicherung und PTCs (1206), VEML7700-TT.
Bedrahtet bzw. von Hand: R-78E5.0-1.0, Schraubklemmen (Raster 3,5 mm),
Stiftleisten.

## Offene Punkte

- **Gehäuse** der Hauptplatine: Vorschlag IP65/IP66-Kunststoffgehäuse mit
  Kabelverschraubungen (M12/M16) unten, Druckausgleichselement, Montage am
  Mast mit Abstand zum Strahlungsschutz. Erst danach Platinenkontur und Layout.
- **Steckverbinder**: Vorschlag Schraubklemmen (Raster 3,5 mm) innen,
  Kabel über Kabelverschraubungen. Alternativ M8/M12-Rundsteckverbinder
  außen, dann sind Sensoren ohne Öffnen tauschbar.
- Footprints VEML7700-TT (Windkopf) gegen die Herstellerzeichnung prüfen.
- Umrechnungsfaktoren von Windmesser und Regenwippe der konkreten Geber.
