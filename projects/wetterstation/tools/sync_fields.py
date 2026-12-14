"""LCSC-Felder aus der Netzliste in eine fertig geroutete Platine übernehmen.

Ändert nur die Felder der Footprints (keine Lage, kein Routing), auch die der
Bestückungsvarianten, damit neue LCSC-Nummern kein neues Routing erfordern.
make_board.py setzt die Felder beim Neuaufbau ohnehin.

    kicad-cli sch export netlist -o /tmp/w.net kicad/wetterstation.kicad_sch
    python3 tools/sync_fields.py /tmp/w.net kicad/wetterstation.kicad_pcb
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
        want = c.get("fields", {}).get("LCSC")
        have = fp.GetFieldText("LCSC") if fp.HasField("LCSC") else None
        if want and want != have:
            fp.SetField("LCSC", want)
            fp.GetField("LCSC").SetVisible(False)
            changed += 1
        elif not want and have is not None:
            fp.RemoveField("LCSC")
            changed += 1
        for vname, diff in sorted(c.get("variants", {}).items()):
            if "LCSC" not in diff:
                continue
            if fp.GetFieldValueForVariant(vname, "LCSC") != diff["LCSC"]:
                fp.AddVariant(vname).SetFieldValue("LCSC", diff["LCSC"])
                changed += 1
    board.Save(pcb)
    print(f"{changed} Felder geändert")


if __name__ == "__main__":
    main(*sys.argv[1:3])
