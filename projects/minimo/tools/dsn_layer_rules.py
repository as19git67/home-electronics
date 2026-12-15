"""Schaltknoten nur auf der Bauteilseite routen lassen (Layout-Vorgabe der
Wandler-Datenblätter: SW kurz, breit, ohne Lagenwechsel).

Ergänzt in der Specctra-Datei je Schaltknoten eine eigene Netzklasse mit
`(circuit (use_layer F.Cu))` und der Breite der bisherigen Klasse:

    python3 tools/dsn_layer_rules.py out/board.dsn /BUCK5V_SW /BUCK3V3_SW /CHG_SW
"""
import re
import sys


def main(path, nets):
    s = open(path).read()
    new = []
    for net in nets:
        # Klasse, die das Netz enthält (Kopfzeile "(class NAME net net ...")
        m = None
        for cm in re.finditer(r"\n    \(class (\S+)([^()]*)\n", s):
            names = (cm.group(1) + " " + cm.group(2)).split()[1:]
            if net in names:
                m = cm
                break
        if not m:
            sys.exit(f"{path}: Netz {net} in keiner Klasse")
        # Regelblock der Klasse bis zur schließenden Klammer auf Einrückung 4
        end = s.index("\n    )\n", m.end()) + len("\n    )\n")
        block = s[m.start() + 1:end]
        width = re.search(r"\(width (\d+)\)", block).group(1)
        clr = re.search(r"\(clearance (\d+)\)", block).group(1)
        vias = re.findall(r'\(use_via "([^"]+)"\)', block)
        # Netz aus der alten Klasse entfernen (nur im Kopf vor "(circuit")
        h = block.index("(circuit")
        head = re.sub(r"(?<=\s)" + re.escape(net) + r"(?=\s)", "", block[:h], count=1)
        s = s[:m.start() + 1] + head + block[h:] + s[end:]
        new.append(f"""    (class SW{len(new) + 1} {net}
      (circuit
        (use_layer F.Cu)
        {"".join(f'(use_via "{v}")' for v in vias)}
      )
      (rule
        (width {width})
        (clearance {clr})
      )
    )
""")
    # neue Klassen vor der ersten bestehenden Klasse einfügen
    i = s.index("\n    (class ") + 1
    s = s[:i] + "".join(new) + s[i:]
    open(path, "w").write(s)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
