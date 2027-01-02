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
| Batterien | Aufgabenliste oder alle Entities der Geräteklasse „Batterie“, siehe unten | `batterie_grenze`, `batterie_ausnahmen` |
| Wartung | Aufgabenliste mit Fälligkeitsdatum | `wartung_liste`, `wartung_vorlauf_tage` |
| Bewässerung | Textsensor mit den heutigen Läufen, siehe unten | `bewaesserung_sensor` |

**Wartung:** Jede vorhandene To-do-Liste geht. Aufgaben mit Termin erscheinen 14
Tage vorher, zum Beispiel „Enthärter: Salz nachfüllen“, Aufgaben ohne Termin
sofort mit dem Vermerk „offen“.

**Batterien:** Trägt eine Automation schwache Batterien schon in die
Aufgabenliste ein, bleibt `batterie_grenze` auf 0. Sonst dort zum Beispiel 15
eintragen, dann sucht das Paket selbst nach Batterien bis 15 %.

Unabhängig davon meldet das Paket Batteriesensoren, die seit 12 Stunden
„unavailable“ oder „unknown“ sind, in einer gemeinsamen Zeile mit „kein Signal“.
Manche Geräte fallen bei leerer Batterie ohne Warnung aus. Ein Neustart von Home
Assistant lässt die 12 Stunden neu beginnen. Verwaiste Entities ohne Integration
zählen nicht, stillgelegte Geräte gehören in `batterie_ausnahmen`. Dauer oder
Abschalten über `batterie_stumm_stunden`.

**Bewässerung:** Der Sensor liefert einen Text wie
`Beete 04:12 + 22:26, Hecke 04:12 + 22:26, Rasen 03:42` oder `keine`. Bereiche mit
gleichen Zeiten fasst das Paket zusammen. Steckt die Planung in Automationen,
bildet ein Template-Sensor deren Bedingungen kurz nach Mitternacht nach. Er
enthält hausspezifische Entities und bleibt deshalb in Home Assistant.

## Verhalten

- **Rot:** Müllabfuhr heute oder morgen, fällige Aufgaben, selbst gesuchte
  Batterien bis 5 % oder mit Meldung „leer“, Höchstwert unter 3 °C, gefährliche Wetterlage.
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
