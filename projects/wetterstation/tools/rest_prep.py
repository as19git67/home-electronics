"""Vorbereitung für den Rasterrouter (projects/minimo/tools/rest_route.py) auf der
Hauptplatine: Er kennt keine Sperrflächen. Hier werden die Sperrflächen um den
Wandler U1 als Hindernisse eingetragen und offene Verbindungen, die an einem
Pad von U1 enden, auf das Übergabe-Via desselben Netzes am Bausteinrand gelegt.

    python3 tools/rest_prep.py board.kicad_pcb obstacles.json drc.rpt
"""
import json
import re
import sys

import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
areas = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith("Sperre U1")]

with open(sys.argv[2]) as f:
    obs = json.load(f)
for z in areas:
    bb = z.Outline().BBox()
    layers = [int(z.IsOnLayer(pcbnew.F_Cu)), int(z.IsOnLayer(pcbnew.B_Cu))]
    obs["pads"].append(["", layers, T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())])
with open(sys.argv[2], "w") as f:
    json.dump(obs, f)

vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"
        and not any(z.Outline().Contains(t.GetPosition()) for z in areas)]


def to_via(m):
    x, y, net = float(m[1]), float(m[2]), m[3]
    near = [v.GetPosition() for v in vias if v.GetNetname() == net and v.IsLocked()]
    if not near:
        return m[0]
    p = min(near, key=lambda p: (T(p.x) - x) ** 2 + (T(p.y) - y) ** 2)
    return f"@({T(p.x):.4f} mm, {T(p.y):.4f} mm): Via [{net}] on F.Cu - B.Cu"


with open(sys.argv[3]) as f:
    report = f.read()
report = re.sub(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:PTH )?[Pp]ad \S+ \[([^\]]+)\] of U1 on F\.Cu",
                to_via, report)
with open(sys.argv[3], "w") as f:
    f.write(report)
