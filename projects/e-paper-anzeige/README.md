# e-paper-anzeige

E-Paper-Anzeige für Home Assistant: Wetter mit Regenvorhersage, Hausstatus
(offene Türen und Fenster, zwei Türschlösser), zwei Personen und das Auto. Meldet das Radar
Regen, zeigt das Diagramm die nächsten 60 Minuten, sonst die nächsten
10 Stunden.

## Hardware (jetzt)

- Waveshare ESP32 E-Paper-Treiberboard (ESP32, Folienstecker 24-polig)
- Waveshare 7,5" E-Paper 800 × 480, Dreifarb (ESPHome-Modell `7.50in-bv3`),
  hochkant (Rotation 90°). Aufdruck `075RW-Z08`, Controller UC8179. Das Modell
  `7.50in-bv3` steuert nur Schwarz und Weiß an
- Versorgung über USB

## Dateien

| Datei | Inhalt |
|---|---|
| [`paper-1.yaml`](paper-1.yaml) | ESPHome-Konfiguration des Geräts `paper-1` |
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

- Gezeichnet wird nur, wenn sich ein angezeigter Wert ändert, frühestens alle
  180 s (`refresh_abstand`). Jeder Refresh lässt das Panel sichtbar flackern,
  deshalb gibt es in diesem Layout keine Uhr. Die Taste „Neu zeichnen“ in Home
  Assistant erzwingt einen Refresh.
- Erscheint das Bild weiß auf schwarz, `invertiert` auf `"true"` stellen (oder
  umgekehrt).
- Die Komponente `waveshare_epaper` entfällt mit ESPHome 2027.5. Der Nachfolger
  `epaper_spi` hat für dieses Panel das Modell `waveshare-7.5in-bv2-bwr` (mit
  Rot). An diesem Gerät ist es noch nicht ausprobiert.
