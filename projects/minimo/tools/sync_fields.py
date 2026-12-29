"""LCSC-Felder, Werte und Handlöt-Attribute aus der Netzliste in eine fertig geroutete Platine übernehmen.

Ändert nur Felder und Attribute der Footprints (keine Lage, kein Routing), damit neue
oder geänderte LCSC-Nummern im Schaltplan nicht ein neues Routing erfordern.
make_board.py setzt die Felder beim Neuaufbau ohnehin.

    python3 tools/sync_fields.py out/hauptplatine_mp2759.net kicad/hauptplatine_mp2759.kicad_pcb
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pcbnew  # noqa: E402

from make_board import parse_netlist  # noqa: E402


def main(net, pcb):
    comps, _ = parse_netlist(net)
    board = pcbnew.LoadBoard(pcb)
    changed = 0
    for fp in board.GetFootprints():
        c = comps.get(fp.GetReference())
        if not c:
            continue
        if c.get("value") and fp.GetValue() != c["value"]:
            fp.SetValue(c["value"])
            changed += 1
        want = c.get("fields", {}).get("LCSC")
        have = fp.GetFieldText("LCSC") if fp.HasField("LCSC") else None
        if want and want != have:
            fp.SetField("LCSC", want)
            fp.GetField("LCSC").SetVisible(False)
            changed += 1
        elif not want and have is not None:
            fp.RemoveField("LCSC")
            changed += 1
        # Handgelötetes: nicht in Stückliste, nicht in Positionsdateien
        if (fp.IsExcludedFromBOM(), fp.IsExcludedFromPosFiles()) != (c["hand"], c["hand"]):
            fp.SetExcludedFromBOM(c["hand"])
            fp.SetExcludedFromPosFiles(c["hand"])
            changed += 1
    board.Save(pcb)
    print(f"{changed} Footprints geändert")


if __name__ == "__main__":
    main(*sys.argv[1:3])
