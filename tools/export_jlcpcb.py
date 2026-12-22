"""Stückliste (BOM) und Bestückdaten (CPL) im JLCPCB-Format aus einer Platine.

Läuft mit dem Python von KiCad (pcbnew), z. B. in der CI:

    python3 tools/export_jlcpcb.py projects/badheizkoerper-ir/kicad/badheizkoerper-ir.kicad_pcb out/ [variante]

Schreibt `<name>-bom-jlcpcb.csv` (Comment, Designator, Footprint, LCSC Part #)
und `<name>-cpl-jlcpcb.csv` (Designator, Val, Package, Mid X, Mid Y, Rotation,
Layer). Wie beim Plugin „Fabrication Toolkit“ fehlen Bauteile mit den
Attributen „nicht in Stückliste“ bzw. „nicht in Positionsdateien“ und DNP.
Koordinaten in mm relativ zum Bohr-/Hilfsursprung, Y nach oben.
Drehungen sind die KiCad-Werte: in der JLCPCB-Vorschau prüfen.

Mit Bestückungsvariante (KiCad 10) gelten DNP, Attribute und Felder (Wert,
LCSC) dieser Variante, die Dateien heißen dann `<name>-<variante>-…`.
"""

import csv
import re
import sys
from pathlib import Path

import pcbnew


def natural_key(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def field(fp, name, variant=""):
    for f in fp.GetFields():
        if f.GetName().lower() == name.lower():
            if variant:
                return fp.GetFieldValueForVariant(variant, f.GetName()).strip()
            return f.GetText().strip()
    return ""


def main(pcb_path, out_dir, variant=""):
    board = pcbnew.LoadBoard(str(pcb_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(pcb_path).stem
    if variant:
        if not board.HasVariant(variant):
            sys.exit(f"{pcb_path}: keine Bestückungsvariante {variant!r}")
        stem += f"-{variant}"
    origin = board.GetDesignSettings().GetAuxOrigin()

    groups = {}
    cpl = []
    hand = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if variant:
            dnp = fp.GetDNPForVariant(variant)
            no_bom = fp.GetExcludedFromBOMForVariant(variant)
            no_pos = fp.GetExcludedFromPosFilesForVariant(variant)
        else:
            dnp, no_bom, no_pos = fp.IsDNP(), fp.IsExcludedFromBOM(), fp.IsExcludedFromPosFiles()
        value = field(fp, "Value", variant) or fp.GetValue()
        package = str(fp.GetFPID().GetLibItemName())
        # Durchsteckteile, die aus der Stückliste genommen sind: Handlötliste
        if no_bom and not dnp and fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE \
                and not ref.startswith("H"):
            hand.setdefault((value, package), []).append(ref)
        if not (no_bom or dnp):
            key = (value, package, field(fp, "LCSC", variant))
            groups.setdefault(key, []).append(ref)
        if not (no_pos or dnp):
            pos = fp.GetPosition()
            cpl.append([
                ref, value, package,
                f"{pcbnew.ToMM(pos.x - origin.x):.4f}",
                f"{-pcbnew.ToMM(pos.y - origin.y):.4f}",
                f"{fp.GetOrientationDegrees() % 360:g}",
                "bottom" if fp.IsFlipped() else "top",
            ])

    rows = []
    for (value, package, lcsc), refs in groups.items():
        refs.sort(key=natural_key)
        rows.append([value, ",".join(refs), package, lcsc])
    rows.sort(key=lambda r: natural_key(r[1]))
    cpl.sort(key=lambda r: natural_key(r[0]))

    bom_file = out_dir / f"{stem}-bom-jlcpcb.csv"
    with bom_file.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writerows(rows)
    cpl_file = out_dir / f"{stem}-cpl-jlcpcb.csv"
    with cpl_file.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        w.writerows(cpl)

    if hand:
        with (out_dir / f"{stem}-handloeten.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["Designator", "Comment", "Footprint"])
            w.writerows(sorted(([",".join(sorted(r, key=natural_key)), v, p] for (v, p), r in hand.items()),
                               key=lambda r: natural_key(r[0])))

    missing = [r[1] for r in rows if not r[3]]
    print(f"{bom_file}: {len(rows)} Positionen, {cpl_file}: {len(cpl)} Bauteile")
    if missing:
        print("Ohne LCSC-Nummer: " + "; ".join(missing))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
