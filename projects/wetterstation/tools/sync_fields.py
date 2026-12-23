"""LCSC-Felder aus der Netzliste in eine fertig geroutete Platine übernehmen.

Ändert nur die Felder der Footprints (keine Lage, kein Routing), auch die der
Bestückungsvarianten, damit neue LCSC-Nummern kein neues Routing erfordern.
make_board.py setzt die Felder beim Neuaufbau ohnehin.

    kicad-cli sch export netlist -o /tmp/w.net kicad/wetterstation.kicad_sch
    python3 tools/sync_fields.py /tmp/w.net kicad/wetterstation.kicad_pcb
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pcbnew  # noqa: E402

from make_board import parse_netlist, set_hand  # noqa: E402


def remove_field(pcb, name, refs):
    """Feld bei den Footprints mit diesen Referenzen direkt aus der Datei löschen."""
    text = Path(pcb).read_text()
    blocks = re.split(r"(?m)^(?=\t\(footprint )", text)
    count = 0
    for i, block in enumerate(blocks):
        ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        if ref and ref.group(1) in refs:
            blocks[i], n = re.subn(rf'(?ms)^\t\t\(property "{name}" .*?^\t\t\)\n', "", block)
            count += n
    Path(pcb).write_text("".join(blocks))
    return count


def main(net, pcb):
    comps, _ = parse_netlist(net)
    board = pcbnew.LoadBoard(pcb)
    changed = 0
    drop = set()
    # board.GetVariantNames() ist in Python nicht iterierbar: aus der Netzliste
    names = sorted({n for c in comps.values() for n in c.get("variants", {})})
    for fp in board.GetFootprints():
        c = comps.get(fp.GetReference())
        if not c:
            continue
        if c.get("value") and fp.GetValue() != c["value"]:
            fp.SetValue(c["value"])
            changed += 1
        before = fp.GetAttributes()
        set_hand(fp, c["hand"])
        changed += before != fp.GetAttributes()
        want = c.get("fields", {}).get("LCSC")
        have = fp.GetFieldText("LCSC") if fp.HasField("LCSC") else None
        if not want and have is not None:
            drop.add(fp.GetReference())   # pcbnew 10 kann Felder nicht entfernen
        elif want and want != have:
            fp.SetField("LCSC", want)
            fp.GetField("LCSC").SetVisible(False)
            changed += 1
        for vname in names:
            diff = c.get("variants", {}).get(vname, {})
            if not board.HasVariant(vname):
                board.AddVariant(vname)
            v = fp.AddVariant(vname)
            if (v.GetExcludedFromBOM(), v.GetExcludedFromPosFiles()) != (c["hand"], c["hand"]):
                v.SetExcludedFromBOM(c["hand"])
                v.SetExcludedFromPosFiles(c["hand"])
                changed += 1
            if v.GetDNP() != diff.get("dnp", c["dnp"]):
                v.SetDNP(diff.get("dnp", c["dnp"]))
                changed += 1
            if "LCSC" not in diff:
                continue
            if fp.GetFieldValueForVariant(vname, "LCSC") != diff["LCSC"]:
                fp.AddVariant(vname).SetFieldValue("LCSC", diff["LCSC"])
                changed += 1
    board.Save(pcb)
    changed += remove_field(pcb, "LCSC", drop)
    print(f"{changed} Felder geändert")


if __name__ == "__main__":
    main(*sys.argv[1:3])
