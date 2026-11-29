"""Bauteil um dx/dy (mm) verschieben und die an seinen Pads endenden Bahnen mitziehen.
   python3 move_fp.py in.kicad_pcb out.kicad_pcb U9 0.3 0"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
ref, dx, dy = sys.argv[3], pcbnew.FromMM(float(sys.argv[4])), pcbnew.FromMM(float(sys.argv[5]))
fp = b.FindFootprintByReference(ref)
boxes = []
for p in fp.Pads():
    bb = p.GetBoundingBox()
    boxes.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom(), p.GetNetname()))
def inpad(x, y, net):
    return any(l <= x <= r and t <= y <= bo and n == net for l, t, r, bo, n in boxes)
ends = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    s, e, net = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y), t.GetNetname()
    ends.append((t, inpad(*s, net), inpad(*e, net), s, e))
pos = fp.GetPosition()
fp.SetPosition(pcbnew.VECTOR2I(pos.x + dx, pos.y + dy))
n = 0
for t, ms, me, s, e in ends:
    if ms:
        t.SetStart(pcbnew.VECTOR2I(s[0] + dx, s[1] + dy)); n += 1
    if me:
        t.SetEnd(pcbnew.VECTOR2I(e[0] + dx, e[1] + dy)); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print(f"{ref} verschoben, {n} Bahnenden mitgezogen")
