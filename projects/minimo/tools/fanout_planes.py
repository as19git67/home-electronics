"""
Pads der Flächennetze (GND auf In1, VBAT auf In2), die Freerouting nicht
angebunden hat: kurze Leitung zu einem Via in der Nähe. Es werden nur Stellen
gewählt, an denen Leitung und Via den Abstand zu fremdem Kupfer einhalten.

    python3 tools/fanout_planes.py in.kicad_pcb out.kicad_pcb
    python3 tools/fanout_planes.py --vorab in.kicad_pcb out.kicad_pcb

--vorab: schon vor dem Autorouter (nur direkt am Pad, bis 1,8 mm), Leitung
und Via gesperrt, damit Freerouting sie stehen lässt und drumherum routet.
"""
import math
import sys

import pcbnew

mm, tomm = pcbnew.FromMM, pcbnew.ToMM
PLANE_NETS = ("GND", "/VBAT")
CLEAR = 0.2          # Abstand zu fremdem Kupfer
VIA_D, VIA_DRILL, TRACK_W = 0.6, 0.3, 0.25


def foreign_items(board, net):
    items = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != net:
                items.append(pad)
    for t in board.GetTracks():
        if t.GetNetname() != net:
            items.append(t)
    return items


def too_close(holes, q, d=0.8):
    return any(tomm(math.hypot(h.x - q.x, h.y - q.y)) < d for h in holes)


def blocked(items, p, radius, board):
    acc = mm(radius + CLEAR)
    for it in items:
        if it.HitTest(p, acc):
            return True
    # Platinenrand und Bohrungen
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            if d.GetEffectiveShape().Collide(p, mm(radius + 0.3)):
                return True
    return False


def main():
    vorab = "--vorab" in sys.argv
    src, out = [a for a in sys.argv[1:] if not a.startswith("--")][:2]
    radii = (1.0, 1.4, 1.8) if vorab else (1.0, 1.4, 1.8, 2.3, 2.9, 3.6, 4.5, 5.5)
    board = pcbnew.LoadBoard(src)
    board.BuildConnectivity()
    added = failed = 0
    for net in PLANE_NETS:
        pads = [p for fp in board.GetFootprints() for p in fp.Pads()
                if p.GetNetname() == net and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
        tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net]
        items = foreign_items(board, net)
        holes = [v.GetPosition() for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
        holes += [p_.GetPosition() for fp in board.GetFootprints() for p_ in fp.Pads()
                  if p_.GetDrillSizeX() > 0]
        # Kupferflächen dieses Netzes auf den Außenlagen (feste Wandler-Bausteine):
        # Pads darin hängen schon über die Fläche an deren Vias
        own_zones = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net
                     and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
        for pad in pads:
            pos = pad.GetPosition()
            if any(z.GetLayer() == pad.GetLayer() and z.Outline().Contains(pos) for z in own_zones):
                continue
            # schon über ein Via/Leitung angebunden?
            near = [v for v in vias if tomm(math.hypot(v.GetPosition().x - pos.x,
                                                       v.GetPosition().y - pos.y)) < 1.2]
            if near:
                continue
            # Pads eines festen Bausteins (gesperrte Leitung am Pad) sind schon angebunden
            if any(t.IsLocked() and (pad.HitTest(t.GetStart()) or pad.HitTest(t.GetEnd()))
                   for t in tracks if t.GetNetCode() == pad.GetNetCode()):
                continue
            layer = pad.GetLayer()
            done = False
            for r in radii:
                for k in range(16):
                    a = k * math.pi / 8
                    q = pcbnew.VECTOR2I(pos.x + mm(r * math.cos(a)), pos.y + mm(r * math.sin(a)))
                    if blocked(items, q, VIA_D / 2, board) or too_close(holes, q):
                        continue
                    if any(blocked(items, pcbnew.VECTOR2I(
                            pos.x + int((q.x - pos.x) * s / 10), pos.y + int((q.y - pos.y) * s / 10)),
                            TRACK_W / 2, board) for s in range(1, 10)):
                        continue
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(pos)
                    t.SetEnd(q)
                    t.SetWidth(mm(TRACK_W))
                    t.SetLayer(layer)
                    t.SetNet(pad.GetNet())
                    t.SetLocked(vorab)
                    board.Add(t)
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(q)
                    v.SetWidth(mm(VIA_D))
                    v.SetDrill(mm(VIA_DRILL))
                    v.SetNet(pad.GetNet())
                    v.SetLocked(vorab)
                    board.Add(v)
                    vias.append(v)
                    holes.append(q)
                    items.append(t)
                    items.append(v)
                    added += 1
                    done = True
                    break
                if done:
                    break
            if not done:
                failed += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    print(f"Anbindung an die Flächen: {added} Pads mit Via, {failed} ohne freien Platz")


if __name__ == "__main__":
    main()
