# Fertigung

`bom-jlcpcb.csv` – Stückliste für die Bestückung bei JLCPCB (Spalten Comment,
Designator, Footprint, LCSC Part #), erzeugt aus `kicad/badheizkoerper-ir.kicad_pcb`
(gleiches Format wie `../../tools/export_jlcpcb.py`; die CI meldet Abweichungen).

- Bauteilnummern wie in der Platinendatei: U1 = RAC05, U2 = SHT41, U3 = AP2112K,
  U4 = TCM 310, U5 = ESP32, U6 = AP7361C.
- **U2 (SHT41, DFN 1,5 × 1,5 mm) muss JLCPCB bestücken**, von Hand ist er
  nicht lötbar.
- U4 (TCM 310, C7067046) ist bei JLCPCB ein Pre-order-Teil und war im
  Dezember 2026 nicht auf Lager. Dann in der JLCPCB-Teileauswahl abwählen,
  separat kaufen (z. B. DigiKey 1084-1027-1-ND) und von Hand löten
  (Lötflächen am Modulrand).
- Nicht enthalten (bedrahtet, von Hand gelötet): U1, D1, D2, J1–J4, AE1.
- Zusammen mit der `positions.csv` des Fabrication Toolkit (Ordner
  `kicad/production/`, nicht eingecheckt) hochladen.
- Lagerstand geprüft 12/2026: U3 jetzt C23380830 (C51118 ohne Lager),
  C1 jetzt C5439216 (gleiches Teil wie C2961286, das ohne Lager war).

## Zukaufteile (nicht von JLCPCB)

Je Gerät:

| Teil | Menge | Beispiel-Bestellnummer |
|---|---|---|
| U1 RECOM RAC05-05SK | 1 | DigiKey 945-RAC05-05SK-ND |
| U4 EnOcean TCM 310 (868 MHz), falls JLCPCB nicht liefert | 1 | DigiKey 1084-1027-1-ND |
| Taster C&K EITSYGM11WWB3 (Tasterplatine) | 1 | DigiKey 108-EITSYGM11WWB3CT-ND |
| D1/D2 Vishay TSAL6200 | 2 | DigiKey 751-1201-ND |
| J3 Stiftleiste 1×6, 2,54 mm | 1 | z. B. Adam Tech PH1-06-UA |
| J4 Stiftleiste 1×4, 2,54 mm, dazu 1 Jumper | 1 | z. B. Adam Tech PH1-04-UA |
| Gehäuse BOPLA SE 420 EU, RAL 9016 | 1 | BOPLA 43420209 |
| LED-Abstandshalter ca. 19 mm für 5-mm-LEDs | 2 | – |
| Silikonlitze 0,5 mm² (J1), je ca. 6 cm | 2 | – |
| Antennendraht 86 mm (AE1) | 1 | – |
| Tasterplatine (`kicad/tasterplatine.kicad_pcb`, nur Leiterplatte) | 1 | als zweites Design beim Fertiger |
