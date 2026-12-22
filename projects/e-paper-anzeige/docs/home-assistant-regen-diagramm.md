# Home Assistant: Template-Sensor `sensor.regen_diagramm`

`paper-1.yaml` zeichnet das Niederschlagsdiagramm aus einem einzigen
Template-Sensor in Home Assistant:

- **State:** Werte als CSV (24 Werte im 5-Minuten-Raster vom Regenradar oder
  10 Werte im Stundenraster)
- **Attribut `interval_min`:** 5 oder 60
- **Attribut `start_epoch`:** Unix-Zeit des ersten Balkens

Sobald das Radar Regen meldet (Summe > 0), liefert der Sensor 2 Stunden im
5-Minuten-Raster. Die Anzeige zeichnet davon die ersten 60 Minuten und nutzt den
Rest für den Text „Regen in … Min“. Sonst zeigt sie die nächsten 10 Stunden.

Die beiden Quell-Entities sind hier Platzhalter. Trage deine eigenen ein:

| Platzhalter | Bedeutung |
|---|---|
| `sensor.radar_niederschlag_aktuell` | Regenradar, Attribut `data` mit Einträgen `datetime`/`value` im 5-Minuten-Raster |
| `sensor.niederschlag_stuendlich` | Vorhersage im Stundenraster, gleiches Format |

```yaml
template:
  - sensor:
      - name: "Regen Diagramm"
        unique_id: regen_diagramm
        state: >
          {% set radar  = state_attr('sensor.radar_niederschlag_aktuell','data') %}
          {% set hourly = state_attr('sensor.niederschlag_stuendlich','data') %}
          {% set use_radar = radar and (radar | map(attribute='value') | map('float',0) | sum) > 0 %}
          {% set src   = radar if use_radar else hourly %}
          {% set count = 24 if use_radar else 10 %}
          {% set start = now().replace(second=0, microsecond=0) %}
          {% if not use_radar %}{% set start = start.replace(minute=0) %}{% endif %}
          {% set ns = namespace(items=[]) %}
          {% if src %}
            {% for e in src %}
              {% if as_datetime(e.datetime) >= start and ns.items|length < count %}
                {% set ns.items = ns.items + [e.value | round(2)] %}
              {% endif %}
            {% endfor %}
          {% endif %}
          {{ ns.items | join(',') }}
        attributes:
          interval_min: >
            {% set radar = state_attr('sensor.radar_niederschlag_aktuell','data') %}
            {{ 5 if (radar and (radar | map(attribute='value') | map('float',0) | sum) > 0) else 60 }}
          start_epoch: >
            {% set radar  = state_attr('sensor.radar_niederschlag_aktuell','data') %}
            {% set hourly = state_attr('sensor.niederschlag_stuendlich','data') %}
            {% set use_radar = radar and (radar | map(attribute='value') | map('float',0) | sum) > 0 %}
            {% set src   = radar if use_radar else hourly %}
            {% set start = now().replace(second=0, microsecond=0) %}
            {% if not use_radar %}{% set start = start.replace(minute=0) %}{% endif %}
            {% set ns = namespace(first=0) %}
            {% if src %}
              {% for e in src %}
                {% if as_datetime(e.datetime) >= start and ns.first == 0 %}
                  {% set ns.first = as_timestamp(e.datetime) | int %}
                {% endif %}
              {% endfor %}
            {% endif %}
            {{ ns.first }}
```

Die Quellwahl steht dreimal im Template, weil State und Attribute getrennt
ausgewertet werden. Wer das vermeiden will, legt `use_radar` als eigenen
`binary_sensor` an und verweist darauf.

**Einheiten prüfen:** Der stündliche Sensor liefert mm/h. Liefert das Radar
mm/5 min, die Werte im Template mit 12 multiplizieren.
