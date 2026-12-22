# e-paper-anzeige

E-Paper-Anzeige für Home Assistant: Uhrzeit, Wetter-Icon und ein
Niederschlagsdiagramm, das bei Regen automatisch vom 10-Stunden-Überblick
auf die 2-Stunden-Radaransicht umschaltet.

## Hardware (jetzt)

- Waveshare ESP32 E-Paper-Treiberboard (ESP32, Folienstecker 24-polig)
- Waveshare 7,5" E-Paper 800 × 480, Dreifarb (ESPHome-Modell `7.50in-bv3`),
  hochkant (Rotation 90°), weiß auf schwarz
- Versorgung über USB

## Dateien

| Datei | Inhalt |
|---|---|
| [`paper-1.yaml`](paper-1.yaml) | ESPHome-Konfiguration des Geräts `paper-1` |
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

2. In Home Assistant den Template-Sensor aus
   `docs/home-assistant-regen-diagramm.md` anlegen und die Quell-Entities
   eintragen. `weather.home` in `paper-1.yaml` ggf. anpassen.
3. `esphome run paper-1.yaml`

Die Schriften (Roboto, Material Design Icons) lädt ESPHome beim Bauen aus dem
Netz. Vom MDI-Zeichensatz sind nur die elf Wetter-Glyphen eingebunden; mit dem
ganzen Zeichensatz stürzte das Gerät beim Start ab.

## Hinweise

- `update_interval: 30s` zeichnet die Uhr laufend neu. Das Modell
  `7.50in-bv3` steuert das Dreifarb-Panel nur in Schwarz-Weiß an, ein Refresh
  dauert gemessen 3–4 s. Am Netz ist das egal, für Akkubetrieb zu oft (siehe
  Bewertung).
- Die Positionen im Lambda sind Startwerte für 480 × 800 (hochkant).
