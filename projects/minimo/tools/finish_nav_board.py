"""
Nav-Platine nach dem Autorouting: offene Leitungsenden entfernen, GND-Flächen
auf allen vier Lagen füllen, Masseinseln auf den Außenlagen mit je einem Via
an die Innenlagen anbinden.

    python3 tools/finish_nav_board.py routed.kicad_pcb out.kicad_pcb
"""
import math
import sys

import pcbnew

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from make_nav_board import ZONE_INSET, add_zone, outline_points  # noqa: E402

_removed = []   # entfernte Objekte festhalten – sonst stürzt pcbnew beim Aufräumen ab


def remove_dangling(board):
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
    """GND-Inseln auf F.Cu/B.Cu ohne Via/THT-Pad mit einem Via anbinden. Das Via
    sitzt nur dort, wo auf allen vier Lagen GND-Fläche ist (kein fremdes Kupfer)."""
    mm = pcbnew.FromMM
    gnd = board.FindNet("GND")
    layers = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
    fills = {}
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() == gnd.GetNetCode():
            fills[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
    conns = [t.GetPosition() for t in board.GetTracks()
             if t.GetClass() == "PCB_VIA" and t.GetNetCode() == gnd.GetNetCode()]
    conns += [p.GetPosition() for f in board.GetFootprints() for p in f.Pads()
              if p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]

    def inner(ps, pt, r):
        return ps.Contains(pt) and all(
            ps.Contains(pcbnew.VECTOR2I(int(pt.x + r * math.cos(k * math.pi / 8)),
                                        int(pt.y + r * math.sin(k * math.pi / 8))))
            for k in range(16))

    added = 0
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        ps = fills[layer]
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            if any(o.PointInside(c) for c in conns):
                continue
            bb, done = o.BBox(), False
            y = bb.GetTop()
            while y < bb.GetBottom() and not done:
                x = bb.GetLeft()
                while x < bb.GetRight():
                    p = pcbnew.VECTOR2I(x, y)
                    if o.PointInside(p) and all(inner(fills[lay], p, mm(0.45)) for lay in layers):
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(p)
                        v.SetWidth(mm(0.6))
                        v.SetDrill(mm(0.3))
                        v.SetNet(gnd)
                        board.Add(v)
                        conns.append(p)
                        added += 1
                        done = True
                        break
                    x += mm(0.1)
                y += mm(0.1)
            if not done:
                print("WARNUNG: keine Stelle für ein Via in der GND-Insel bei",
                      pcbnew.ToMM(bb.Centre().x), pcbnew.ToMM(bb.Centre().y))
    return added


def main():
    src, out = sys.argv[1:3]
    board = pcbnew.LoadBoard(src)
    print("offene Leitungsenden entfernt:", remove_dangling(board))
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        add_zone(board, gnd, layer, outline_points(ZONE_INSET))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n = stitch_islands(board)
    if n:
        print("Vias für GND-Inseln:", n)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    print("Flächen gefüllt ->", out)


if __name__ == "__main__":
    main()
