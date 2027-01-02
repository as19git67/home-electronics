# e-paper-anzeige

E-Paper-Anzeige für Home Assistant: Wetter mit Regenvorhersage, Hausstatus
(offene Türen und Fenster, zwei Türschlösser), vier Personen und das Auto. Meldet das Radar
Regen, zeigt das Diagramm die nächsten 60 Minuten, sonst die nächsten
10 Stunden.

## Hardware (jetzt)

- Waveshare ESP32 E-Paper-Treiberboard (ESP32, Folienstecker 24-polig)
- Waveshare 7,5" E-Paper 800 × 480, Dreifarb (ESPHome-Modell `7.50in-bv3`),
  hochkant (Rotation 90°). Aufdruck `075RW-Z08`, Controller UC8179. Angesteuert
  mit `epaper_spi`, Modell `waveshare-7.5in-bv2-bwr`, Schwarz und Weiß. Rot sind: Temperatur
  unter 3 °C, Symbol bei Gewitter, Hagel, Starkregen, Schneeregen und Unwetter,
  offene Türen, Fenster und Tore sowie ein Auto-Akku unter 20 %
- Versorgung über USB

## Dateien

| Datei | Inhalt |
|---|---|
| [`paper-1.yaml`](paper-1.yaml) | ESPHome-Konfiguration des Geräts `paper-1` |
| [`tagesblatt.yaml`](tagesblatt.yaml) | Alternative Anzeige für dasselbe Gerät: Tagesblatt mit nur einer Aktualisierung pro Nacht, siehe [`docs/tagesblatt.md`](docs/tagesblatt.md) |
| [`home-assistant/tagesblatt.yaml`](home-assistant/tagesblatt.yaml) | Paket für Home Assistant, das die Inhalte des Tagesblatts liefert |
| [`testbild.yaml`](testbild.yaml) | Skalen an den Rändern, um den vom Passepartout verdeckten Bereich abzulesen |
| [`docs/entities.md`](docs/entities.md) | Liste der nötigen Entity-IDs und Template-Sensor für offene Türen und Fenster |
| [`docs/home-assistant-regen-diagramm.md`](docs/home-assistant-regen-diagramm.md) | Template-Sensor `sensor.regen_diagramm` für Home Assistant |
| [`mock/layout-mock.svg`](mock/layout-mock.svg) | Layout-Entwurf 480 × 800 (Wetter und Regenradar 60 min, Hausstatus, Personen und Auto); Namen und Werte sind Platzhalter |
| [`docs/akkubetrieb-xiao-nrf52840.md`](docs/akkubetrieb-xiao-nrf52840.md) | Bewertung: Umbau auf XIAO nRF52840 mit flachem LiPo, Laufzeiten |

## Einrichten

1. `secrets.yaml` neben `paper-1.yaml` anlegen (nicht einchecken):

   ```yaml
   wifi_ssid: "..."
   wifi_password: "..."
   api_key: "..."        # 32 Byte Base64, z. B. head -c 32 /dev/urandom | base64
   ota_password: "..."
   ap_password: "..."
   ```

   Dazu kommen die Entity-IDs aus [`docs/entities.md`](docs/entities.md).

2. In Home Assistant die Template-Sensoren aus
   `docs/home-assistant-regen-diagramm.md` und `docs/entities.md` anlegen und
   die Quell-Entities eintragen. `weather.home` in `paper-1.yaml` ggf. anpassen.
3. `esphome run paper-1.yaml`

Die Schriften (Roboto, Material Design Icons) lädt ESPHome beim Bauen aus dem
Netz. Vom MDI-Zeichensatz sind nur die genutzten Glyphen eingebunden; mit dem
ganzen Zeichensatz stürzte das Gerät beim Start ab.

## Hinweise

- Gezeichnet wird nur, wenn sich ein angezeigter Wert ändert: bei Hausstatus,
  Personen und Auto frühestens nach 30 s (`abstand_haus`), bei Wetter und Regen
  nach 180 s (`abstand_wetter`). Der Hersteller empfiehlt bei Dreifarb-Panels
  mindestens 180 s zwischen zwei Refreshs; häufiges Zeichnen kann das Panel
  schneller altern lassen. Jeder Refresh flackert sichtbar, deshalb gibt es in
  diesem Layout keine Uhr. Die Taste „Neu zeichnen“ in Home Assistant erzwingt
  einen Refresh.
- Erscheint das Bild weiß auf schwarz, `invertiert` auf `"true"` stellen (oder
  umgekehrt).
- Die ältere Komponente `waveshare_epaper` mit `7.50in-bv3` lieferte am Gerät
  nur ein verwaschenes Bild.
- Oben rechts steht „Stand“ mit Datum und Uhrzeit: der Zeitpunkt, zu dem beim
  letzten Zeichnen zuletzt eine Verbindung zu Home Assistant bestand. Im Betrieb
  wird mindestens stündlich neu gezeichnet.
