# Software auf dem Pi: OpenMower oder Eigenentwicklung? (Stand 08.12.2026)

Frage: Lohnt sich statt `open_mower_ros` (ROS 1 Noetic im Docker-Container) eine
komplett eigene Implementierung von Navigation, Mähplanung, UI und iOS-App, um
Abhängigkeiten von bestimmten ROS- und OpenMower-Versionen zu vermeiden?

**Empfehlung:** OpenMower weiter nutzen, aber auf einen festen Stand pinnen
(Release-Tag und Docker-Image, derzeit v1.5.0 von `open_mower_ros` und
`fw-openmower-v2`). Keine Komplett-Eigenentwicklung. Einzelne Teile nur
ersetzen, wenn sie konkret stören; für iOS genügt die Web-App als PWA.

## Was von ROS und OpenMower tatsächlich genutzt wird

Ausgewertet: `open_mower_ros` (Stand 29.11.2026), Launch-Dateien
`src/open_mower/launch/open_mower.launch` und `include/_*.launch`.

| Funktion | Umsetzung | Herkunft, Lizenz | Umfang |
|---|---|---|---|
| Lokalisierung | `xbot_positioning`: eigener EKF aus GPS, IMU, Radodometrie (kein `robot_localization`) | OpenMower, MIT | ca. 3.300 Zeilen |
| Navigation | `move_base_flex` (`mbf_costmap_nav`) mit Costmaps, globaler Planer `global_planner`, lokaler Planer `ftc_local_planner` (Bahnfolger) | ROS-Navigation (BSD) + OpenMower (BSD, ca. 1.400 Zeilen) | größter Anteil echtes ROS-Ökosystem |
| Mähbahnplanung | `slic3r_coverage_planner` über einem Slic3r-Fork; per `OM_PLANNER=external` auslagerbar | OpenMower, AGPL-3 | ca. 700 Zeilen + Slic3r |
| Kartenverwaltung | `mower_map` (Mähflächen, Hindernisse, Ladestation) | OpenMower, GPL-3 | ca. 800 Zeilen |
| Zustandsmaschine | `mower_logic`: Idle, Undocking, Mowing, Docking, AreaRecording, PerimeterDocking | OpenMower, GPL-3 | ca. 5.400 Zeilen |
| Hardware-Anbindung | `mower_comms_v2` über `xbot_framework` (UDP, Multicast-Dienstsuche) | OpenMower, GPL-3 / MIT | ca. 2.200 Zeilen |
| RTK-Korrekturen | `ros_ntrip_client` | Fremdprojekt | |
| MQTT, Home Assistant, Fernsteuerung | `xbot_monitoring`, `xbot_mqtt`, `xbot_remote`, `twist_mux`, `joy` | OpenMower, MIT | ca. 2.500 Zeilen |
| Web-UI | Flutter-Web-App `open_mower_app` (gebaut in `web/`, in OpenMowerOS als `openmowerapp`); neu: [openmower-app](https://github.com/xtech/openmower-app) (Next.js, bisher Karteneditor und Diagnose, nur `edge`); daneben das Community-Projekt `openmower-gui` | OpenMower | |

Fazit: ROS dient vor allem als Transport (Topics, Services, Parameter, Launch).
Echte ROS-Funktionalität steckt in `move_base_flex` mit Costmaps und
`global_planner`. Das Fachwissen (EKF, Bahnfolger, Zustandsmaschine, Docking)
ist OpenMower-eigener Code, zu großen Teilen unter MIT.

## Aktivität der Projekte (12 Monate bis 08.12.2026)

Aus der Git-Historie (Default-Branch, ohne Bots):

| Repo | Commits | Autoren | Releases/Tags | Letzter Commit |
|---|---|---|---|---|
| [open_mower_ros](https://github.com/ClemensElflein/open_mower_ros) | 238 | 14 | 5 (v1.5.0 am 21.11.2026) | 29.11.2026 |
| [fw-openmower-v2](https://github.com/xtech/fw-openmower-v2) | 80 | 7 | 23 (v1.5.0) | 02.12.2026 |
| [openmower-app](https://github.com/xtech/openmower-app) | 112 | 5 | 0 (nur `edge`) | 02.10.2026 |
| [OpenMowerOS](https://github.com/ClemensElflein/OpenMowerOS) | 29 | 4 | Images als GitHub-Releases | 29.08.2026 |
| [openmower-gui](https://github.com/cedbossneo/openmower-gui) | 1 (106 auf Nebenbranches) | ca. 1 | 0 | main 03/2026, Branch v2 07/2026 |
| [OpenMowerNext](https://github.com/jkaflik/OpenMowerNext) | 1 (43 auf Nebenbranches) | 1 | 0 | main 05/2026, Branches 06/2026 |

`open_mower_ros` hat seit März 2026 13 bis 36 Commits pro Monat. Laut
Repo-Seite (Stand 30.10.2026) 18 offene Issues und 15 offene PRs. Einen
offiziellen ROS-2-Plan gibt es nicht; das Docker-Image basiert auf
`ros:noetic-ros-base-focal`.

OpenMowerNext (ROS 2 Jazzy) ist laut eigener Beschreibung ein Lernprojekt
einer Person; die [Roadmap](https://jkaflik.github.io/OpenMowerNext/roadmap.html)
nennt keinen erreichten Meilenstein. Als Basis nicht geeignet.

## Eigenentwicklung: Aufwand (grobe Schätzung, Freizeit-Tempo)

| Teil | Aufwand |
|---|---|
| EKF (GPS-RTK, IMU, Odometrie) und Bahnfolger | 4–6 Wochen |
| Globaler Planer und Mähbahnplanung (z. B. Fields2Cover oder Clipper2 + Bahnen) | 4–8 Wochen |
| Zustandsmaschine mit Docking, Regen, Fortsetzen, Fehlern | 4–6 Wochen |
| Karten aufzeichnen und speichern | 1–2 Wochen |
| Web-UI mit Karteneditor | 4–8 Wochen |
| Native iOS-App (zusätzlich, plus Apple-Entwicklerkonto) | 4–8 Wochen |
| MQTT/Home Assistant | 1 Woche |
| Simulation, Tests, Abstimmung im Garten | nicht zu unterschätzen |

Zusammen etwa 6 bis 12 Monate. Nutzen: volle Kontrolle, keine
ROS-Versionsbindung. Risiko: die Feldabstimmung (Docking, Bahnfolge bei
schlechtem Fix, Wiederaufnahme), die OpenMower bereits hinter sich hat.

## Wie ernst ist die Versionsabhängigkeit?

- Noetic ohne Support: im Docker-Container im Heimnetz wenig kritisch.
- Das eigentliche Risiko: Die Minimo-Firmware ahmt das v2-Mainboard nach.
  Ändert upstream das xbot-Protokoll oder die Dienstdefinitionen
  (z. B. „Large RPC payloads“, #377), muss die Firmware nachziehen.
  Gegenmittel: Firmware gegen einen festen Release-Tag entwickeln und
  testen, Updates bewusst übernehmen.

## Vorgehen

1. OpenMower auf Release-Tag und Image-Digest pinnen.
2. Pi-seitige Ergänzungen selbst bauen, wo der Minimo von v2 abweicht
   (GPS-Dienst für den ZED-F9P am Pi, Einrichtung von SLIP und UART).
3. Erst wenn ein Teil konkret stört, gezielt ersetzen, zuerst die UI.
   Für iOS: Web-App als PWA auf dem Home-Bildschirm.
4. Bei Komplettausstieg die MIT-Teile (`xbot_positioning`, `xbot_monitoring`,
   `xbot_framework`, `ftc_local_planner` unter BSD) als Bausteine nutzen.
