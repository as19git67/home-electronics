"""Schritt 2b von route_rest: Bahnen und Vias aus rest.json entfernen, die laut DRC-Bericht
   Abstands-, Loch- oder Kurzschlussfehler erzeugen. Läuft mit normalem Python.
   python3 rest_filter.py out/rest.json out/drc_nach_rest.rpt out/rest_gefiltert.json"""
import json, math, re, sys

t = open(sys.argv[2]).read()
pts = []
for blk in re.split(r"\n(?=\[)", t):
    if re.match(r"\[(clearance|hole_to_hole|shorting_items|holes_co_located)\]", blk):
        pts += [(float(x), float(y)) for x, y in re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\)", blk)]
r = json.load(open(sys.argv[1]))

def dseg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)

n0, v0 = len(r["segs"]), len(r["vias"])
r["segs"] = [s for s in r["segs"] if not any(dseg(px, py, s[2], s[3], s[4], s[5]) < 0.35 for px, py in pts)]
r["vias"] = [v for v in r["vias"] if not any(math.hypot(px - v[1], py - v[2]) < 0.6 for px, py in pts)]
print(f"{len(pts)} Fehlerstellen: {n0 - len(r['segs'])} Bahnen, {v0 - len(r['vias'])} Vias entfernt")
json.dump(r, open(sys.argv[3], "w"))
