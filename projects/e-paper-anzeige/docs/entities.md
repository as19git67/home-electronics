# Entity-IDs für `paper-1.yaml`

Die Entity-IDs des Hauses stehen in der `secrets.yaml` von ESPHome (neben
`paper-1.yaml`, nicht die `secrets.yaml` von Home Assistant) und
damit nicht im Repo, denn sie enthalten oft Namen oder Kennzeichen. Die Namen
in den vier Personenfeldern kommen aus dem `friendly_name` der
Personen-Entities.

## 1. `secrets.yaml` ergänzen

Alle Werte rechts sind Platzhalter. Eine falsche oder fehlende Entity stört
nicht: Die Anzeige zeigt an der Stelle „–“.

```yaml
paper_1__entity_schloss_1: lock.tuer_1
paper_1__entity_schloss_2: lock.tuer_2
paper_1__entity_person_1: person.person_1
paper_1__entity_person_2: person.person_2
paper_1__entity_person_3: person.person_3
paper_1__entity_person_4: person.person_4
paper_1__entity_auto_ort: device_tracker.auto          # home/not_home oder Name einer Zone
paper_1__entity_auto_soc: sensor.auto_akkustand        # Zahl in Prozent
paper_1__entity_auto_kabel: binary_sensor.auto_ladekabel   # on = angesteckt
paper_1__entity_auto_laedt: binary_sensor.auto_laedt       # on oder charging = lädt
```

| Schlüssel | Anzeige |
|---|---|
| `paper_1__entity_schloss_1`, `paper_1__entity_schloss_2` | Name · Zu / Offen / Klemmt; nicht verriegelt erscheint schwarz gefüllt |
| `paper_1__entity_person_1` bis `paper_1__entity_person_4` | Name · Zuhause / Unterwegs / Zone; abwesend erscheint schwarz gefüllt |
| `paper_1__entity_auto_ort` | Auto: Zuhause / Unterwegs / Zone |
| `paper_1__entity_auto_soc` | Ladestand mit Akkusymbol |
| `paper_1__entity_auto_kabel`, `paper_1__entity_auto_laedt` | Ladekabel: Angesteckt (lädt) / Angesteckt / Nicht angesteckt |

Direkt in `paper-1.yaml` stehen `weather.home` (Zustand und Temperatur),
`sensor.wetter_temp_min` und `sensor.weather_today_max_temp` (Tiefst- und
Höchstwert von heute), `sensor.regen_diagramm` und die Namen der Schlösser (`name_schloss_1`,
`name_schloss_2` unter `substitutions`).

## 2. Template-Sensor in Home Assistant anlegen

Unter `kontakte` trägst du die eigenen Türen und Fenster mit ihrer Beschriftung
ein.

`sensor.paper_offen` listet alles, was offen ist. Die Anzeige zeigt davon die
ersten drei in der Reihenfolge der Liste, Wichtiges gehört also nach oben. Als
geschlossen gelten `off`, `geschlossen`, `closed` und `zu`, jeder andere
gemeldete Zustand als offen. Beschriftungen dürfen kein Komma enthalten.

```yaml
template:
  - sensor:
      - name: "Paper offen"
        unique_id: paper_offen
        state: >
          {% set kontakte = {
            'binary_sensor.haustuer': 'Haustüre',
            'binary_sensor.fenster_bad': 'Fenster Bad',
            'sensor.garagentor': 'Garagentor',
          } %}
          {% set ns = namespace(offen=[], unbekannt=0) %}
          {% for id, name in kontakte.items() %}
            {% set z = states(id) | lower %}
            {% if z in ['unknown', 'unavailable', ''] %}
              {% set ns.unbekannt = ns.unbekannt + 1 %}
            {% elif z not in ['off', 'geschlossen', 'closed', 'zu'] %}
              {% set ns.offen = ns.offen + [name] %}
            {% endif %}
          {% endfor %}
          {% if ns.offen %}{{ ns.offen | join(',') }}
          {% elif ns.unbekannt %}alle zu ({{ ns.unbekannt }} unklar)
          {% else %}alle zu{% endif %}
```

Der Regen-Sensor ist in
[`home-assistant-regen-diagramm.md`](home-assistant-regen-diagramm.md)
beschrieben.
