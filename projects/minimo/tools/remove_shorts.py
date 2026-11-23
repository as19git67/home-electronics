"""Entfernt Bahnen, die laut DRC-Bericht zwei Netze kurzschließen (läuft mit KiCads Python).
   python3 remove_shorts.py in.kicad_pcb drc.rpt out.kicad_pcb"""
import math, re, sys
import pcbnew

mm = 1e6
b = pcbnew.LoadBoard(sys.argv[1])
t = open(sys.argv[2]).read()
pts = []
for blk in re.split(r"\n(?=\[)", t):
    if blk.startswith("[shorting_items]"):
        pts += [(float(x), float(y)) for x, y in re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\)", blk)]
def dseg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)
n = 0
for tr in list(b.GetTracks()):
    if tr.GetClass() == "PCB_VIA":
        continue
    s, e = tr.GetStart(), tr.GetEnd()
    if any(dseg(px, py, s.x / mm, s.y / mm, e.x / mm, e.y / mm) < 0.6 for px, py in pts):
        b.Remove(tr); n += 1
b.Save(sys.argv[3])
print(n, "Bahnen entfernt")
