# Entity-IDs für `paper-1.yaml`

Die Entity-IDs des Hauses stehen in der `secrets.yaml` von ESPHome (neben
`paper-1.yaml`, nicht die `secrets.yaml` von Home Assistant) und
damit nicht im Repo, denn sie enthalten oft Namen oder Kennzeichen. Die Namen
in den beiden Personenfeldern kommen aus dem `friendly_name` der
Personen-Entities.

## 1. `secrets.yaml` ergänzen

Alle Werte rechts sind Platzhalter. Eine falsche oder fehlende Entity stört
nicht: Die Anzeige zeigt an der Stelle „–“.

```yaml
entity_schloss_1: lock.tuer_1
entity_schloss_2: lock.tuer_2
entity_person_1: person.person_1
entity_person_2: person.person_2
entity_auto_ort: device_tracker.auto          # home/not_home oder Name einer Zone
entity_auto_soc: sensor.auto_akkustand        # Zahl in Prozent
entity_auto_kabel: binary_sensor.auto_ladekabel   # on = angesteckt
entity_auto_laedt: binary_sensor.auto_laedt       # on oder charging = lädt
```

| Schlüssel | Anzeige |
|---|---|
| `entity_schloss_1`, `entity_schloss_2` | Name · Zu / Offen / Klemmt; nicht verriegelt erscheint schwarz gefüllt |
| `entity_person_1`, `entity_person_2` | Name · Zuhause / Unterwegs / Zone |
| `entity_auto_ort` | Auto: Zuhause / Unterwegs / Zone |
| `entity_auto_soc` | Ladestand mit Akkusymbol |
| `entity_auto_kabel`, `entity_auto_laedt` | Ladekabel: Angesteckt (lädt) / Angesteckt / Nicht angesteckt |

Direkt in `paper-1.yaml` stehen `weather.home` (Zustand und Temperatur),
`sensor.regen_diagramm` und die Namen der Schlösser (`name_schloss_1`,
`name_schloss_2` unter `substitutions`).

## 2. Template-Sensoren in Home Assistant anlegen

Wetter-Entities haben seit Home Assistant 2024.4 kein `forecast`-Attribut mehr,
Tiefst- und Höchstwert kommen deshalb aus `weather.get_forecasts`. Bei den
Lichtern, Türen und Fenstern trägst du die eigenen Entities mit ihrer
Beschriftung ein.

`sensor.paper_offen` listet alles, was offen ist. Die Anzeige zeigt davon die
ersten drei in der Reihenfolge der Liste, Wichtiges gehört also nach oben. Als
geschlossen gelten `off`, `geschlossen`, `closed` und `zu`, jeder andere
gemeldete Zustand als offen. Beschriftungen dürfen kein Komma enthalten.

```yaml
template:
  - trigger:
      - trigger: time_pattern
        minutes: "/30"
      - trigger: homeassistant
        event: start
    action:
      - action: weather.get_forecasts
        target:
          entity_id: weather.home
        data:
          type: daily
        response_variable: vorhersage
    sensor:
      - name: "Paper Temperatur min"
        unique_id: paper_temperatur_min
        unit_of_measurement: "°C"
        state: "{{ vorhersage['weather.home'].forecast[0].templow }}"
      - name: "Paper Temperatur max"
        unique_id: paper_temperatur_max
        unit_of_measurement: "°C"
        state: "{{ vorhersage['weather.home'].forecast[0].temperature }}"

  - sensor:
      - name: "Paper Lichter"
        unique_id: paper_lichter
        state: >
          {% set lampen = {
            'light.flur': 'Flur',
            'light.kueche': 'Küche',
          } %}
          {% set ns = namespace(an=[]) %}
          {% for id, name in lampen.items() if is_state(id, 'on') %}
            {% set ns.an = ns.an + [name] %}
          {% endfor %}
          {{ ns.an | count ~ ' an (' ~ ns.an | join(', ') ~ ')' if ns.an else 'alle aus' }}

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

Daraus entstehen `sensor.paper_temperatur_min`, `sensor.paper_temperatur_max`,
`sensor.paper_lichter` und `sensor.paper_offen`. Der Regen-Sensor ist in
[`home-assistant-regen-diagramm.md`](home-assistant-regen-diagramm.md)
beschrieben.
