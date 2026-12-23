"""Bestückungsvariante (KiCad 10) fest in eine Kopie der Platine übernehmen.

Das Plugin „Fabrication Toolkit“ kennt keine Varianten und liest nur den
Standard-Stand. Dieses Skript setzt DNP, Stücklisten-/Positionsattribute und
Felder (Wert, LCSC, …) der Variante als Standard, damit das Plugin für die
Variante dieselbe Ausgabe mit Drehkorrekturen liefert wie sonst auch.

    python3 tools/apply_variant.py board.kicad_pcb out.kicad_pcb Variante
"""
import sys

import pcbnew


def main(src, out, variant):
    board = pcbnew.LoadBoard(src)
    if not board.HasVariant(variant):
        sys.exit(f"{src}: keine Bestückungsvariante {variant!r}")
    for fp in board.GetFootprints():
        dnp = fp.GetDNPForVariant(variant)
        no_bom = fp.GetExcludedFromBOMForVariant(variant)
        no_pos = fp.GetExcludedFromPosFilesForVariant(variant)
        values = {f.GetName(): fp.GetFieldValueForVariant(variant, f.GetName())
                  for f in fp.GetFields() if f.GetName() != "Reference"}
        fp.SetDNP(dnp)
        fp.SetExcludedFromBOM(no_bom)
        fp.SetExcludedFromPosFiles(no_pos)
        for name, value in values.items():
            fp.GetField(name).SetText(value)
    board.Save(out)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
