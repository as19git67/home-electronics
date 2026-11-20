# Fertigung

`bom-jlcpcb.csv` – Stückliste für die Bestückung bei JLCPCB (Spalten Comment,
Designator, Footprint, LCSC Part #), erzeugt aus `kicad/badheizkoerper-ir.kicad_pcb`.

- Bauteilnummern wie in der Platinendatei: U1 = RAC05, U2 = SHT41, U3 = AP2112K,
  U4 = TCM 310, U5 = ESP32, U6 = AP7361C.
- Nicht enthalten (von Hand gelötet): U1, U2, U4, D1, D2, J1–J4, AE1.
- Zusammen mit der `positions.csv` des Fabrication Toolkit (Ordner
  `kicad/production/`, nicht eingecheckt) hochladen.
- Offen: C6/C11 (C45783, 22 µF 0805) war bei JLCPCB nicht lieferbar –
  Ersatz z. B. C602037 (22 µF 25 V X5R).
