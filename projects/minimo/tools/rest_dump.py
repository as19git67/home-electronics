"""Schritt 1 von route_rest: Hindernisse der Platine als JSON ausgeben (läuft mit KiCads Python).
   python3 rest_dump.py board.kicad_pcb out/obstacles.json"""
import json, sys
import pcbnew

mm = 1e-6
b = pcbnew.LoadBoard(sys.argv[1])
F, B = pcbnew.F_Cu, pcbnew.B_Cu
# Signallagen: bei 6 Lagen sind In1/In4 Flächen (GND/VBAT), In2/In3 Signal
SIG = [F, pcbnew.In2_Cu, pcbnew.In3_Cu, B] if b.GetCopperLayerCount() == 6 else [F, B]
out = {"layers": [b.GetLayerName(l) for l in SIG], "pads": [], "segs": [], "vias": [], "edge": []}
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        out["pads"].append([p.GetNetname(), [int(p.IsOnLayer(l)) for l in SIG],
                            bb.GetLeft() * mm, bb.GetTop() * mm, bb.GetRight() * mm, bb.GetBottom() * mm])
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        out["vias"].append([t.GetNetname(), p.x * mm, p.y * mm, t.GetWidth(F) * mm])
    else:
        s, e = t.GetStart(), t.GetEnd()
        if t.GetLayer() not in SIG:
            continue
        out["segs"].append([t.GetNetname(), SIG.index(t.GetLayer()),
                            s.x * mm, s.y * mm, e.x * mm, e.y * mm, t.GetWidth() * mm,
                            t.m_Uuid.AsString()])
ol = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(ol, False)
for i in range(ol.OutlineCount()):
    for j in range(1 + ol.HoleCount(i)):
        ch = ol.Outline(i) if j == 0 else ol.Hole(i, j - 1)
        out["edge"].append([[ch.CPoint(k).x * mm, ch.CPoint(k).y * mm] for k in range(ch.PointCount())])
json.dump(out, open(sys.argv[2], "w"))
print(len(out["pads"]), "Pads", len(out["segs"]), "Bahnen", len(out["vias"]), "Vias")
