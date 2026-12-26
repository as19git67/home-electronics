# wetterstation

Wetterstation mit ESP32 und ESPHome: Windgeschwindigkeit (Reed-Kontakt),
Regenmenge (Regenwippe mit Reed-Kontakt), Helligkeit (VEML7700 im Gehäuse
des Windmessers), Bodenfeuchte und Bodentemperatur (TRUEBNER SMT50),
Lufttemperatur und Luftfeuchte (SHT45 abgesetzt im Strahlungsschutz) und
Luftdruck (BMP390). Optional hängt an J9 eine RTK-Basis mit u-blox ZED-F9P;
der ESP32 reicht deren Korrekturdaten (RTCM) per WLAN weiter, z. B. für den
Mähroboter ([`../minimo`](../minimo/README.md)).

Die Hauptplatine ist zugleich die Platine der
[Gartenbewässerung](../gartenbewaesserung/README.md): eine zweite
Bestückungsvariante („Bewaesserung“, KiCad 10 Design Variants) mit 24-V-Eingang,
Relaistreibern, 24-V-Ausgängen, 4–20-mA-Eingang und 1-Wire. Bei der
Wetterstation bleiben diese Teile unbestückt; Details dort.

Wie beim Badheizkörper ist die Schaltung Code (`wetterstation.py`,
[SKiDL](https://github.com/devbisme/skidl)), daraus entstehen die
KiCad-Schaltpläne. Gemeinsam genutzt (siehe [README im Wurzelverzeichnis](../../README.md)):
`../../tools/kicad_schematic.py`, `../../tools/esp_parts.py` (ESP32-Modul und
3,3-V-Regler), Bibliothek `esp-hardware` in `../../lib/kicad/`.

**Stand:** Schaltpläne aller drei Platinen (ERC und Gegenprobe mit KiCad ohne
Fehler), ESPHome-Konfiguration und eine erste, vollständig geroutete
Hauptplatine für das Hutschienengehäuse (siehe „Platine“) und das fertige
Layout des Sensorkopfs. Der Windkopf bekommt kein Layout (der VEML7700 sitzt schon im Windrad); Schaltplan und Footprint bleiben als Referenz.

## Aufbau

Drei Platinen:

| Platine | Ort | Inhalt |
|---|---|---|
| Hauptplatine `kicad/wetterstation.*` | Hutschienengehäuse im Verteiler (ELS RK) | ESP32, Versorgung, Reed-Eingänge, ADC für SMT50, Luftdruck, I²C-Bus zum Windkopf, UART zur GNSS-Basis |
| Windkopf `kicad/windkopf.*` | im Gehäuse des Windmessers | VEML7700 (3,3 V und Pull-ups von der Hauptplatine) |
| Sensorkopf `kicad/sensorkopf.*` | im bzw. auf dem Lamellengehäuse | SHT45 (Klima) oder VEML7700 (Licht), Lötaugen für ankommendes und weiterführendes Kabel |
| Ventilerweiterung `kicad/ventilerweiterung.*` | nur Bewässerung: Hutschienengehäuse CNMB/2 neben der Hauptplatine | Ventil AC 5–8 und ein Motorkugelhahn 24 V DC über I²C-Portexpander an J9, siehe [`docs/ventilerweiterung.md`](docs/ventilerweiterung.md) |

```
Hutschienen-Netzteil 5 V ── J1 Hauptplatine J8 ──Kabel ≤ 3 m── Windkopf (VEML7700)
                                   │ J4 ─────────── Reed Windmesser (2-adrig)
                                   │ J5 ─────────── Regenwippe (2-adrig)
                                   │ J6 ─ 4-adrig ─ Sensorkopf Klima (SHT45) ── Sensorkopf Licht (VEML7700)
                                   │ J7 ─────────── SMT50 (eigenes Kabel, 10 m)
                                   └ J9 ─ 4-adrig ─ RTK-Basis ZED-F9P (optional)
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

Die CI baut das Projekt wie alle anderen (`ci.conf`): Schaltplan-PDFs,
ERC/DRC-Berichte, Gerber, Bilder und JLCPCB-Listen der Hauptplatine liegen
als Artefakt am Workflow-Lauf. Für die Hauptplatine gibt es dazu je
Bestückungsvariante (`wetterstation/varianten/Wetterstation/` und
`…/Bewaesserung/`) ein eigenes Schaltplan-PDF, in dem die nicht bestückten
Bauteile durchgestrichen sind, eine Stückliste und unter `fabrication-toolkit/`
die JLCPCB-Fertigungsdaten der Variante (Gerber, `bom.csv`, `positions.csv` mit
Drehkorrekturen). Der Ordner `wetterstation/fabrication-toolkit/` daneben
entspricht der Variante Wetterstation.

## Platine (Hauptplatine)

98 × 86 mm für das Hutschienengehäuse Camdenboss CNMB/6/2 (Platinenebene A,
103 × 86,5 mm; Maße und Einbau in [docs/gehaeuse-cnmb6.md](docs/gehaeuse-cnmb6.md)),
Ecken mit 2 mm Radius, 2 Lagen. Die erste Fassung wurde aus Code
erzeugt und automatisch geroutet; sie ist ein **Startpunkt zum Prüfen und
Nacharbeiten** in KiCad.

- Annahme zur Lage: Blick auf die Bestückungsseite, 99 mm waagerecht.
  Oben die Sensorstecker, unten links die Einspeisung (5 V bzw. 24 V) und
  daneben die Stecker der Gartenbewässerung (J13, J10, J16, J11, J15, J14), darüber
  die Programmierleiste J2, unten rechts J3, rechts das
  ESP32-Modul **ESP32-WROOM-32UE** mit U.FL-Buchse für eine externe
  WLAN-Antenne (2,4 GHz, z. B. Stabantenne außen am Verteiler über ein
  kurzes U.FL-auf-SMA/RP-SMA-Pigtail). Footprint
  `esp-hardware:ESP32-WROOM-32UE_Via0.3` (KiCad-Footprint
  `RF_Module:ESP32-WROOM-32UE`, Wärmevias auf 0,3 mm aufgebohrt); gleiche Pinbelegung wie der 32E, LCSC C701344.
- Vier Löcher Ø 3,7 mm für die Schraubdome des CNMB/6 (No.6-Schraube) bei
  ±42,5 / ±25 mm von der Mitte, für beide Diagonalen; benutzt werden zwei.
- Die Micro-Fit-Buchsen stehen 1,3 mm über die Längskanten, damit sie in die
  Klemmenkammern passen, und liegen mit ihren Gegenstücken vor den
  Seitenfenstern, nicht vor dem Mittelsteg (Terminal Covers dort ausklinken).
- `tools/make_board.py` – Kontur, Löcher, Sperrstreifen für Leiterbahnen am Rand (0,6 mm), Platzierung, Netzklassen
  (+5 V und +3,3 V 0,5 mm, Lastpfad 24 V und gemeinsamer 24-V-AC-Pfad der Bewässerung 0,8 mm, sonst
  0,25 mm; BMP390, ADS1115 und 74LVC2G17 hängen an +3V3_S hinter einer
  Ferritperle, weil ihre feinen Pads keine 0,5-mm-Leitung vertragen). Läuft mit dem Python von KiCad 10
  (Modul `pcbnew`) und überschreibt ein Board nur mit `--force`.
- `tools/buck_block.py` – Abwärtswandler U1 (LMR16006Y-Q1) mit Beschaltung als
  fester Baustein nach dem Datenblatt (Abschnitt 11, Abb. 15): Cin, Diode, Spule
  und Cout direkt am IC, Kupferflächen für VIN, SW, VOUT und GND. Einzelheiten in
  [docs/datenblatt-abgleich.md](docs/datenblatt-abgleich.md).
- `tools/make_bohrschablone.py` – Bohrschablone 1:1 für die Lichtleiter der
  Zustands-LEDs (`docs/bohrschablone-leds.svg`, Maße in `docs/bohrschablone-leds.md`).
- `tools/route_board.sh` – alles neu erzeugen und mit Freerouting 1.9
  routen (lokal, ohne Cloud-Dienst), Übernahme mit `../../tools/import_ses.py`, danach
  `tools/finish_board.py` (GND-Flächen auf beiden Lagen, Inseln mit Vias
  angebunden); was Freerouting offen lässt, verbindet der Rasterrouter aus
  `../minimo/tools` (`tools/rest_prep.py` trägt ihm die Sperrflächen um U1 ein).
  Überschreibt das Board.
- Stand: alle Verbindungen geroutet (rund 30 Minuten), DRC ohne Fehler (nur
  Hinweise zum Siebdruck am Platinenrand). Die Referenzen im Bestückungsdruck
  setzt `../../tools/place_refs.py` am Ende des Routings überlappungsfrei neben
  die Bauteile.
- Bestückungsvarianten: Die Footprints tragen DNP und Variante
  „Bewaesserung“ aus der Netzliste, z. B.
  `kicad-cli pcb export pos --exclude-dnp --variant Bewaesserung`.

Vor der Bestellung im PCB-Editor: Leitungen glätten, Lage der Stecker und Dome am echten Gehäuse nachmessen
(Prüfliste in [docs/gehaeuse-cnmb6.md](docs/gehaeuse-cnmb6.md)).

## Platine (Sensorkopf)

12 × 49,5 mm, komplett aus Code (`tools/make_sensorkopf.py`, Python von KiCad 10)
– dort ändern und neu erzeugen, nicht in KiCad. Eine Platine, zwei Bestückungen
(KiCad 10 Design Variants):

| Variante | Bestückt | Einbau |
|---|---|---|
| Klima (Standard) | U1 SHT45, C1 100 nF | senkrecht in der Mitte des Lamellengehäuses, Sensor unten |
| Licht | U2 VEML7700, C2 100 nF, C3 10 µF | auf 24,5 mm gekürzt (Trennlinie) auf dem Sockel unter der klaren Kuppel |

- SHT45 an der Spitze, 100 nF daneben, keine Kupferflächen.
- Zwei gefräste Längsschlitze (1,2 × 18 mm) hinter dem SHT45: Die vier
  Leitungen laufen auf dem Mittelsteg, über die Platine kommt kaum Wärme vom
  Kabel zum Sensor. Der VEML7700 sitzt hinter den Schlitzen auf der Kabelseite.
- Zwei parallele Reihen Lötaugen J1 und J2 (2,54 mm): 1 +3,3 V, 2 SDA, 3 GND,
  4 SCL, 1:1 wie J6 der Hauptplatine. J1 nimmt das Kabel von der Hauptplatine
  auf, von J2 geht es zur zweiten Platine. Darunter zwei Löcher (Ø 2,2 mm) für einen
  Kabelbinder.
- Klimaplatine lackieren, nur den Sensor aussparen.

Gehäuse zum Drucken (OpenSCAD, STL) mit Stückliste und Zusammenbau:
[`docs/lamellengehaeuse.md`](docs/lamellengehaeuse.md).

## Stecker (Molex Micro-Fit 3.0, rechtwinklig)

Steckseite jeweils zur Platinenkante. Pinbelegung in Draufsicht auf die
Platine, Steckseite oben; bei den 2×2-Leisten links Pin 1 (VCC, hinten an der Kante)
und Pin 3 (GND), rechts Pin 2 und Pin 4. Die beiden 5-V-Stecker für Sensoren
(J7, J9) haben eine eigene Bauform, damit kein Kabel mit 3,3-V-Sensor
(Sensorkopf, Windkopf) an die 5 V kommt; Begründung in
[`docs/verwechslungsschutz.md`](docs/verwechslungsschutz.md):

| Stecker | Leiste | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 |
|---|---|---|---|---|---|---|---|
| J1 5 V DC (unten) | 43650-0202 (1×2) | +5 V | GND | | |
| J4 Windmesser | 43045-0202 (2×1) | Reed | GND | | |
| J5 Regenwippe | 43045-0202 (2×1) | Reed | GND | | |
| J6 Sensorkopf (I²C A) | 43045-0402 (2×2) | +3,3 V | SDA | GND | SCL |
| J7 SMT50 | 43650-0402 (1×4) | +5 V (PTC) | ADC1 Feuchte | GND | ADC2 Temperatur |
| J8 Windkopf (I²C B) | 43045-0402 (2×2) | +3,3 V (PTC) | SDA | GND | SCL |
| J9 GNSS-Basis (UART2) | 43045-0602 (2×3) | +5 V (PTC 200 mA) | TX (ESP → F9P RXD1) | frei | GND | RX (F9P TXD1 → ESP) | frei |
| J9 bei der Bewässerung: Ventilerweiterung (I²C) | 43045-0602 (2×3) | +5 V (PTC 200 mA) | SDA (GPIO17) | frei | GND | SCL (GPIO16) | frei |

J10–J16 gehören zur Gartenbewässerung (bei der Wetterstation unbestückt),
Belegung im [README der Bewässerung](../gartenbewaesserung/README.md).

**Außen am Verteiler** kommen die Sensoren über wasserdichte
Rundsteckverbinder an (empfohlen Weipu SP13 mit je eigener Polzahl,
alternativ Binder M12/M8; GNSS-Antenne SMA, Druckausgleichselement):
Teile, Artikelnummern und Pinbelegung in
[`docs/aussensteckverbinder.md`](docs/aussensteckverbinder.md).
Wie alles im RK-Verteiler zusammengesteckt wird (Netzteil, Hauptplatine,
Nav-Platine, Einbaubuchsen): [`docs/anschlussplan.md`](docs/anschlussplan.md).

Footprints aus der KiCad-Bibliothek `Connector_Molex` (43650-0200/-0400,
43045-0200/-0400/-0600; die bestellten Varianten unterscheiden sich nur in der
Oberfläche bzw. sind laut Bibliothek kompatibel – vor der Bestellung im
Molex-Datenblatt gegenprüfen). Gegenstücke fürs Kabel: Steckergehäuse
Micro-Fit 43645 (1-reihig) bzw. 43025 (2-reihig) mit Crimpkontakten 43030.
Einkaufsliste mit allen Teilenummern: [`docs/steckverbinder-molex.md`](../../docs/steckverbinder-molex.md).

## GPIO-Belegung

| Funktion | GPIO |
|---|---|
| I²C A SDA / SCL (BMP390, ADS1115, Sensorkopf) | 21 / 22 |
| I²C B SDA / SCL (Windkopf, VEML7700) | 32 / 33 |
| Windmesser (Reed) | 34 |
| Regenwippe (Reed) | 35 |
| Status-LED | 4 |
| UART2 GNSS-Basis TX / RX (Bewässerung: I²C zur Ventilerweiterung SDA / SCL) | 17 / 16 |
| nur Bewässerung: Relais 1–4 / Ausgang 1–2 / 1-Wire / Ventile AC 1–4 | 13, 18, 19, 23 / 25, 26 / 27 / 2, 12, 32, 33 |
| Flashen: TXD0 / RXD0 / IO0 / EN | 1 / 3 / 0 / – |

Strapping-Pins IO5 und IO15 bleiben frei. IO2 und IO12 sind nur in der Variante
Bewässerung belegt (Ventile AC 1/2): Die LED des Photorelais mit 330 Ω zieht sie beim
Booten auf low, das ist für beide der richtige Pegel. ESPHome: [`wetterstation.yaml`](wetterstation.yaml)
mit den gemeinsamen Paketen in [`esphome/`](esphome/) (Basis, Luft, Boden,
Regen; die Gartenbewässerung nutzt dieselben). Beim Kopieren in den
ESPHome-Ordner von Home Assistant den Ordner `esphome/` mitnehmen. Die CI
(Workflow „ESPHome“) prüft und baut alle ESPHome-Konfigurationen.

## Versorgung

5 V DC vom Hutschienen-Netzteil im selben Verteiler an J1. Kein 230 V auf der
Platine.

- J1 → Sicherung 1 A (1206) → TVS SMBJ5.0CA → Schottky SS34 (Verpolschutz,
  ca. 0,35 V Abfall) → VIN → 0-Ω-Brücke R1 → +5 V → 47 µF → AP7361C-33E (3,3 V / 1 A, Dropout ca. 0,34 V
  bei 1 A, wie beim Badheizkörper). Am Modul 22 µF + 100 nF wie in der
  Peripherieschaltung von Espressif; Barometer, ADC und Schmitt-Trigger
  über Ferritperle (+3V3_S, 1 µF).
- Bei der Gartenbewässerung kommen an J1 24 V; statt R1 ist dann der
  Buck-Wandler LMR16006YQ5 bestückt (siehe dort).
- **Kabel**: Die WLAN-Spitzen (bis ca. 0,5 A) dürfen die 5 V nicht unter
  etwa 4,2 V ziehen. Also Querschnitt mindestens 0,75 mm² (bei 10 m Kabel
  fallen dann ca. 0,25 V ab) und, falls das Netzteil einen Einstellregler
  hat, den Ausgang auf etwa 5,2 V stellen.
- Die 5 V nach dem Verpolschutz werden über 10k/10k am ADS1115 (AIN2)
  gemessen, so sieht man in Home Assistant, ob das Kabel zu dünn ist.
- Bedarf: ESP32 im Mittel ca. 0,1 A, WLAN-Spitzen bis ca. 0,5 A; alle
  Sensoren zusammen < 10 mA. Unter 1 W im Mittel.

Flashen wie beim Badheizkörper über die Stiftleisten „FT232 1:1“ und
„5V/-/GND/IO0“ unten auf der Platine, danach OTA.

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

Der VEML7700 sitzt im Gehäuse des Windmessers, das
Kabel dorthin ist höchstens 2–3 m lang. I²C läuft deshalb direkt, aber auf
einem **eigenen Bus B** (GPIO32/33): Ein Fehler am Außenkabel stört
BMP390, ADS1115 und SHT45 auf Bus A nicht.

- Kabel 4-adrig, am besten verdrillte Paare (SDA mit GND, SCL mit +3,3 V).
  Stecker J8 auf der Hauptplatine und Klemme J1 im Windkopf 1:1:
  1 +3,3 V, 2 SDA, 3 GND, 4 SCL.
- Der Reed-Kontakt des Windrads hat ein eigenes 2-adriges Kabel zu J4.

- Pull-ups 2,2 kΩ nur auf der Hauptplatine (Kabelkapazität ca. 50–100 pF/m),
  Takt 50 kHz. PRTR5V0U2X am Stecker gegen ESD und Einstreuungen.
- +3,3 V zum Windkopf über PTC 100 mA: Ein Kurzschluss im Kabel legt nicht
  die ganze Station lahm. Der VEML7700 braucht nur µA, ein eigener Regler im
  Windkopf ist nicht nötig.
- Längere Kabel gehen so nicht zuverlässig; dafür wäre ein differentieller
  Treiber (z. B. PCA9615 an beiden Enden) nötig.
- VEML7700-TT: eigener Footprint `esp-hardware:Vishay_VEML7700-TT`
  (Padmaße mit dem Pad-Vorschlag „Top View“ im Vishay-Datenblatt abgeglichen). Lichtfenster nach oben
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
  Hauptplatine), Belegung J6 bzw. Sensorkopf: 1 +3,3 V, 2 SDA, 3 GND, 4 SCL.
- Sensorkopf mit Schutzlack überziehen, **nur den Sensor aussparen**.

Luftdruck misst der **BMP388** (pingleich zum BMP390, der nicht lieferbar ist) auf der Hauptplatine (I²C 0x76, relativ
±0,03 hPa): Druck hängt nicht von der Gehäusewärme ab, der Sensor misst also
auch im Verteiler richtig, wenn dieser ein Druckausgleichselement hat
(siehe [`docs/aussensteckverbinder.md`](docs/aussensteckverbinder.md)). Eigener Footprint
`esp-hardware:Bosch_BMP390_LGA-10_2x2mm` (Padmaße mit Abb. 26 im
Bosch-Datenblatt abgeglichen). Die Öffnung im Deckel
frei lassen, beim Lackieren abdecken. Der Verteiler darf nicht luftdicht
sein (Druckausgleichselement, verhindert auch Kondenswasser).

## Bodenfeuchte (SMT50)

TRUEBNER SMT50 (Datenblatt/Anleitung des Herstellers): Versorgung 3,3–30 V
(ca. 3 mA), zwei Ausgänge 0–3 V mit 10 kΩ Ausgangswiderstand, nach 300 ms
stabil, Kabel 10 m (Verlängerung bis 20 m).

- Feuchte (volumetrisch) = U × 50 / 3 %, Temperatur = (U − 0,5) × 100 °C
- Adern: braun +V, weiß GND, grün Temperatur, gelb Feuchte →
  Stecker J7: 1 braun, 2 gelb, 3 weiß, 4 grün
- Versorgung aus 5 V über PTC 100 mA.
- Messung mit **ADS1115** (16 bit, I²C 0x48, ±4,096 V): Der hohe
  Eingangswiderstand belastet die 10-kΩ-Ausgänge nicht; der ESP32-ADC wäre
  dafür zu ungenau und nichtlinear. Vor jedem Eingang PRTR5V0U2X und
  1 kΩ / 100 nF.

## RTK-Basis (ZED-F9P, optional)

Die Wetterstation steht an einem festen, freien Platz und eignet sich als
Referenzstation für RTK-GNSS. Ein ZED-F9P (eigene Platine, z. B. die
Nav-Platine des Mähroboters, oder ein fertiges Modul) hängt an J9
(2×3; Kabel zur 2×2-Buchse der Nav-Platine: J9 Pin 1/2/4/5 → Nav J1 Pin 1/2/3/4):

- **Versorgung** +5 V über PTC 200 mA. F9P-Platinen haben einen eigenen
  3,3-V-Regler und speisen die aktive Antenne (zusammen ca. 150 mA). Die
  Datenleitungen sind 3,3 V, nicht 5-V-fest.
- **Schutz** PRTR5V0U2X an TX/RX, 10k Pull-up an RX (ohne Modul kein Rauschen).
- **F9P einmalig konfigurieren** (u-center, im Flash speichern): Betrieb als
  Basis mit fester Position (*Fixed Mode*, Koordinaten aus einem
  mehrstündigen Survey-in oder besser aus einer Nachbearbeitung, z. B. über
  einen Korrekturdienst); UART1 (auf der Nav-Platine am Stecker) mit 115200 Baud, Ausgabe nur RTCM3:
  1005 (Antennenposition, alle 10 s), 1074, 1084, 1094, 1124 (MSM4 GPS,
  GLONASS, Galileo, BeiDou) und 1230 (GLONASS-Code-Phase-Bias), je 1 Hz.
  Das sind etwa 1–2 kB/s.
- **ESP32** (ESPHome, [`wetterstation.yaml`](wetterstation.yaml)): UART2 auf
  GPIO17/16 und die ESPHome-Komponente
  [`uart_tcp`](https://esphome.io/components/uart_tcp/) (Rolle `server`), die den
  Datenstrom roh per TCP (Port 6638) bereitstellt. Die frühere externe
  Komponente `stream_server` baut mit ESPHome 2026.11 nicht mehr. Kein NTRIP im ESP32.
- **NTRIP-Caster** im Heimnetz, z. B. `str2str` aus RTKLIB im Container:
  `str2str -in tcpcli://wetterstation:6638 -out ntripc://:passwort@:2101/BASE`
  (Zugangsdaten nicht ins Repo). OpenMower bzw. andere Rover verbinden
  sich als NTRIP-Client darauf. Alternativ zusätzlich an einen öffentlichen
  Caster (Centipede, RTK2go) weitergeben.
- **Antenne**: freie Sicht nach oben, Masseplatte (z. B. 10 cm Blech), fest
  montiert. Ändert sich die Lage, muss die Basisposition neu bestimmt werden.

Der Abstand zwischen Basis und Rover beträgt nur wenige Meter bis
Hunderte Meter, damit ist die RTK-Lösung schnell und stabil.

## Bauteile

LCSC-Nummern stehen im Code (`LCSC = {...}`) für alle Teile außer
Durchsteckteile und SHT45; Liste und Hinweise in
[`docs/bestueckung-jlcpcb.md`](docs/bestueckung-jlcpcb.md).
Bedrahtet bzw. von Hand: Micro-Fit-Leisten (Hauptplatine), Schraubklemmen
(Windkopf), Stiftleisten. ADS1115-Eingang AIN3 und GPIO27 sind frei.

## Offene Punkte

- Welche Diagonale der Schraubdome passt und Bauhöhe am Gehäuse prüfen.
- Abgleich mit den Datenblättern: [`docs/datenblatt-abgleich.md`](docs/datenblatt-abgleich.md)
  (Footprints BMP390 und VEML7700 geprüft).
- Umrechnungsfaktoren von Windmesser und Regenwippe der konkreten Geber.
