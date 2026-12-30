# Tagesblatt: eine Aktualisierung pro Nacht

![Vorschau mit Beispielwerten](tagesblatt.png)

[`tagesblatt.yaml`](../tagesblatt.yaml) zeigt nur Inhalte, die den ganzen Tag
gültig bleiben, und zeichnet einmal um 4:30 Uhr. Tagsüber flackert das Display
nicht. Die Datei nutzt dieselbe Hardware, denselben Gerätenamen und dieselben
Zugangsdaten wie `paper-1.yaml` und ersetzt beim Aufspielen die bisherige
Anzeige. Zurück geht es, indem man `paper-1.yaml` wieder aufspielt.

Das Bild oben hat ESPHome auf dem PC aus der echten Zeichenroutine erzeugt.

## Einrichten

1. [`home-assistant/tagesblatt.yaml`](../home-assistant/tagesblatt.yaml) nach
   `config/packages/tagesblatt.yaml` kopieren. Falls noch keine Pakete genutzt
   werden, in `configuration.yaml` ergänzen:

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

2. In der Kopie die Platzhalter durch die eigenen Entities ersetzen (Tabelle
   unten). Die echten Entity-IDs bleiben in Home Assistant, nicht im Repo.
3. Konfiguration prüfen, Home Assistant neu starten. Unter Entwicklerwerkzeuge →
   Zustände zeigt `sensor.tagesblatt` als Zustand das heutige Datum und als
   Attribute die fertigen Texte.
4. `esphome run tagesblatt.yaml`. Beim ersten Start nach 4:30 Uhr zeichnet das
   Gerät sofort, danach nur noch nachts.

| Bereich | Quelle | Eintragen |
|---|---|---|
| Datum, Kalenderwoche | Uhr von Home Assistant | – |
| Sonne | Integration „Sonne“ | – |
| Wetter | Tages- und Stundenvorhersage | `wetter` |
| Müllabfuhr | Kalender, Suche nach „rest“, „bio“, „gelb“, „papier“ im Titel | `muell_kalender`, `muell_suchworte` |
| Energie | vier laufende Zähler in kWh oder Wh | `source` unter `utility_meter` |
| Batterien | alle Entities der Geräteklasse „Batterie“ | `batterie_grenze`, `batterie_ausnahmen` |
| Wartung | Aufgabenliste mit Fälligkeitsdatum | `wartung_liste`, `wartung_vorlauf_tage` |
| Bewässerung | Zeitplan-Helfer (Annahme, Quelle steht noch nicht fest) | `bewaesserung_plaene` |

Die Aufgabenliste entsteht unter Einstellungen → Geräte & Dienste → „Lokale
To-do-Liste“ mit dem Namen „Wartung“. Aufgaben erscheinen 14 Tage vor dem Termin,
zum Beispiel „Enthärter: Salz nachfüllen“. Fehlt die Liste noch, zeigt der
Bereich nur schwache Batterien.

## Verhalten

- **Rot:** Müllabfuhr heute oder morgen, fällige Aufgaben, Batterien bis 5 % oder
  mit Meldung „leer“, Höchstwert unter 3 °C, gefährliche Wetterlage.
- **Energie:** „Gestern“ stimmt erst nach dem ersten vollen Tag, der Monat erst ab
  dem nächsten Monatsersten, weil die Zähler bei 0 beginnen. Am Monatsersten
  steht der ganze Vormonat da.
- **Home Assistant nachts nicht erreichbar:** Das Gerät zeichnet, sobald die Daten
  des Tages da sind. Fehlt nur die Wettervorhersage, wartet es höchstens 60
  Minuten und zeichnet dann ohne sie.
- **Neustart am Tag:** kein Refresh, das Gerät merkt sich den Tag.
- **Von Hand:** Die Taste „Neu zeichnen“ holt den Stand der letzten 15 Minuten aufs
  Display, zum Beispiel nach einer Terminänderung.
- **Uhrzeit ändern:** `stunde` und `minute` unter `substitutions`.
