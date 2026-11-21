"""
Nach dem Autorouting: offene Leitungsenden entfernen, GND-Flächen auf beiden
Lagen über die ganze Platine anlegen und füllen, GND-Inseln auf der
Oberseite mit Vias anbinden. (Nach projects/badheizkoerper-ir/tools/finish_main_board.py)

    python3 tools/finish_board.py routed.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from make_board import OX, OY, ZONE_INSET, outline_points  # noqa: E402


_removed = []   # entfernte Objekte festhalten – sonst stürzt pcbnew beim Aufräumen ab


def remove_dangling(board):
    """Nicht gesperrte Leitungsstücke mit offenem Ende entfernen (Reste von
    Freerouting an vorverlegten Leitungen). Wiederholen, bis nichts mehr hängt."""
    removed = 0
    while True:
        board.BuildConnectivity()
        conn = board.GetConnectivity()
        dead = [t for t in board.GetTracks()
                if t.GetClass() == "PCB_TRACK" and not t.IsLocked()
                and conn.TestTrackEndpointDangling(t, False)]
        if not dead:
            return removed
        for t in dead:
            board.Remove(t)
            _removed.append(t)
        removed += len(dead)


def stitch_islands(board):
    """GND-Inseln auf F.Cu ohne Via/THT-Pad mit je einem Via zur B.Cu-Fläche verbinden."""
    import math
    mm = pcbnew.FromMM
    gnd = board.FindNet("GND")
    zF = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.F_Cu][0]
    zB = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.B_Cu][0]
    fF, fB = zF.GetFilledPolysList(pcbnew.F_Cu), zB.GetFilledPolysList(pcbnew.B_Cu)

    def has_via(o):
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA" and t.GetNetCode() == gnd.GetNetCode() and o.PointInside(t.GetPosition()):
                return True
        return any(p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                   and o.PointInside(p.GetPosition()) for f in board.GetFootprints() for p in f.Pads())

    def inner(ps, pt, r):
        return ps.Contains(pt) and all(
            ps.Contains(pcbnew.VECTOR2I(int(pt.x + r * math.cos(k * math.pi / 8)), int(pt.y + r * math.sin(k * math.pi / 8))))
            for k in range(16))

    added = 0
    for i in range(fF.OutlineCount()):
        o = fF.Outline(i)
        if has_via(o):
            continue
        bb, done = o.BBox(), False
        y = bb.GetTop()
        while y < bb.GetBottom() and not done:
            x = bb.GetLeft()
            while x < bb.GetRight():
                p = pcbnew.VECTOR2I(x, y)
                if o.PointInside(p) and inner(fF, p, mm(0.4)) and inner(fB, p, mm(0.5)):
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(p)
                    v.SetWidth(mm(0.6))
                    v.SetDrill(mm(0.3))
                    v.SetNet(gnd)
                    board.Add(v)
                    added += 1
                    done = True
                    break
                x += mm(0.25)
            y += mm(0.25)
    return added


def main():
    src, out = sys.argv[1:3]
    board = pcbnew.LoadBoard(src)
    print("offene Leitungsenden entfernt:", remove_dangling(board))
    gnd = board.FindNet("GND")
    for layer, prio in ((pcbnew.B_Cu, 0), (pcbnew.F_Cu, 0)):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetZoneName(f"GND {board.GetLayerName(layer)}")
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.3))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in outline_points(ZONE_INSET):
            ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n = stitch_islands(board)
    if n:
        print("Stitching-Vias für GND-Inseln:", n)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    print("GND-Flächen gefüllt ->", out)


if __name__ == "__main__":
    main()
