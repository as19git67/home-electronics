# Dokumentation

## Platzstudien (`platzstudien/`)

Entstanden vor dem Platinenlayout, um Gehäuse und Bauteilanordnung festzulegen.
Maße in mm, Ursprung = Gehäusemitte, Stecker oben.

| Datei | Inhalt | Stand |
|---|---|---|
| `se420-netzteil-oben.png` | **Gewählte Anordnung** im BOPLA SE 420 EU: RAC05 oben über den Steckerstiften, Tasterplatine mittig darunter, IR-LEDs links/rechts, TCM 310 links, ESP32 rechts, SHT41 auf der Zunge unten. Seitenansicht mit Höhen (Taste ragt ~0,95 mm über den Deckel). | Grundlage des Layouts. Inzwischen geändert: Netzanschluss über Litzen statt Lötfahnen, kein Schlitz an der Sensorzunge, Programmieranschluss J3 (1×6) + J4 (1×4). |
| `se420-rac20-erste-studie.png` | Erste Studie mit RAC20 und ESP32-D1-mini – passt nicht. | verworfen |
| `se430.png`, `se430-usb-a.png` | Varianten im größeren SE 430, mit/ohne USB. | verworfen (SE 420 reicht, kein USB) |

## Layout (`layout/`)

Renderings von Haupt- und Tasterplatine (Kupfer oben/unten, Bestückungsdruck).
Maßgeblich sind die KiCad-Dateien in `../kicad/`.

## Footprints (`footprints/`)

Vorschaubilder der selbst erstellten Footprints für C&K EITS und EnOcean TCM 310
(Abgleich mit den Datenblättern).

## Datenblätter

Nicht im Repository (Urheberrecht des Herstellers), nur verlinkt:

- RECOM RAC05-K: https://recom-power.com/pdf/Powerline_AC-DC/RAC05-K.pdf
- C&K / Littelfuse EITS: https://www.littelfuse.com/assetdocs/littelfuse-ck-tactile-eits-series-datasheet?assetguid=e51357b1-0001-483a-a083-8385239a496b
- BOPLA SE 420 EU (Zeichnungen PDF/DXF): `../../../datasheets/bopla/`
