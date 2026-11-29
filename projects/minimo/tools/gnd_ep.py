"""GND-Pins von QFN-ICs mit Thermal-Pad nach innen ans Thermal-Pad anbinden statt
mit eigenem Via nach außen. Das Via und sein Anschlussstück neben dem Pin fallen
weg, dadurch werden die Pin-Ausgänge daneben frei (DRV8316, MP2759A).
   python3 gnd_ep.py in.kicad_pcb out.kicad_pcb U5 U6 U7 ..."""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
MM = 1e6
gnd = b.GetNetInfo().NetsByName()["GND"]

def box(item):
    bb = item.GetBoundingBox()
    return bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()

# erst alles als Zahlen einsammeln, dann ändern (Swig verträgt Remove mitten drin schlecht)
vias, segs = [], []
for t in b.GetTracks():
    if t.GetNetname() != "GND":
        continue
    if t.GetClass() == "PCB_VIA":
        vias.append((t, t.GetStart().x, t.GetStart().y))
    else:
        segs.append((t, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLength()))
stubs, rm = [], set()
for ref in sys.argv[3:]:
    fp = b.FindFootprintByReference(ref)
    pads = [(p.GetNumber(), p.GetNetname(), box(p)) for p in fp.Pads()]
    gp = [p for p in pads if p[1] == "GND"]
    epn = max(gp, key=lambda p: (p[2][2] - p[2][0]) * (p[2][3] - p[2][1]))[0]
    eb = [p[2] for p in pads if p[0] == epn]
    el, et = min(x[0] for x in eb), min(x[1] for x in eb)
    er, ebo = max(x[2] for x in eb), max(x[3] for x in eb)
    ex, ey = (el + er) // 2, (et + ebo) // 2
    for num, net, (l, t_, r, bo) in gp:
        if num == epn:
            continue
        cx, cy = (l + r) // 2, (t_ + bo) // 2
        for v, vx, vy in vias:
            inside = el <= vx <= er and et <= vy <= ebo
            if ((vx - cx) ** 2 + (vy - cy) ** 2) ** 0.5 < 1.9 * MM and not inside:
                rm.add(id(v)); v._rm = True
                for s, x1, y1, x2, y2, ln in segs:
                    if ln < 2.5 * MM and (abs(x1 - vx) + abs(y1 - vy) < 30000 or abs(x2 - vx) + abs(y2 - vy) < 30000):
                        s._rm = True
        if (r - l) > (bo - t_):
            end = (el + 100000 if ex > cx else er - 100000, cy)
        else:
            end = (cx, et + 100000 if ey > cy else ebo - 100000)
        stubs.append(((cx, cy), end))
n_rm = 0
for t, *_ in vias + segs:
    if getattr(t, "_rm", False):
        b.Remove(t); n_rm += 1
for (x1, y1), (x2, y2) in stubs:
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(x1, y1)); t.SetEnd(pcbnew.VECTOR2I(x2, y2))
    t.SetWidth(int(0.2 * MM)); t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print(f"{len(stubs)} GND-Pins nach innen angebunden, {n_rm} Vias/Bahnstücke entfernt")
