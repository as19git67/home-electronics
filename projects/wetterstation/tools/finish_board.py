"""
Nach dem Autorouting: offene Leitungsenden entfernen, GND-Flächen auf beiden
Lagen über die ganze Platine anlegen und füllen, GND-Inseln auf der
Oberseite mit Vias anbinden. (Nach projects/badheizkoerper-ir/tools/finish_main_board.py)

    python3 tools/finish_board.py routed.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from make_board import OX, OY, PLACE, ZONE_INSET, outline_points  # noqa: E402
import buck_block  # noqa: E402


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
    """GND-Inseln ohne Via mit je einem Via zur Fläche der anderen Lage verbinden
    (auf beiden Lagen; eine Insel, die nur an einem THT-Pad hängt, gilt sonst
    im DRC als „starved thermal“)."""
    import math
    mm = pcbnew.FromMM
    gnd = board.FindNet("GND")
    zF = next(z for z in board.Zones() if z.GetZoneName() == "GND F.Cu")
    zB = next(z for z in board.Zones() if z.GetZoneName() == "GND B.Cu")
    fF, fB = zF.GetFilledPolysList(pcbnew.F_Cu), zB.GetFilledPolysList(pcbnew.B_Cu)

    def has_via(o, layer):
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA" and t.GetNetCode() == gnd.GetNetCode() and o.PointInside(t.GetPosition()):
                return True
        # auf F.Cu verbindet ein THT-Pad die Insel mit B.Cu; auf B.Cu reicht das
        # nicht, wenn die Insel nur an diesem Pad hängt
        return layer == pcbnew.F_Cu and any(
            p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            and o.PointInside(p.GetPosition()) for f in board.GetFootprints() for p in f.Pads())

    def inner(ps, pt, r):
        return ps.Contains(pt) and all(
            ps.Contains(pcbnew.VECTOR2I(int(pt.x + r * math.cos(k * math.pi / 8)), int(pt.y + r * math.sin(k * math.pi / 8))))
            for k in range(16))

    added = 0
    islands = [(fF.Outline(i), pcbnew.F_Cu) for i in range(fF.OutlineCount())]
    if fB.OutlineCount() > 1:     # B.Cu: alles außer der Hauptfläche
        big = max(range(fB.OutlineCount()), key=lambda i: fB.Outline(i).Area())
        islands += [(fB.Outline(i), pcbnew.B_Cu) for i in range(fB.OutlineCount()) if i != big]
    for o, layer in islands:
        if has_via(o, layer):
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


def prepare_buck(board):
    """Hilfsleitungen des Wandler-Bausteins (buck_block.HILFE) entfernen, VIN- und
    VOUT-Fläche verlängern und die Aussparung für die GND-Fläche der Oberseite
    liefern (None ohne Baustein)."""
    helper = [z for z in board.Zones() if z.GetZoneName().startswith("Sperre U1") and z.GetIsRuleArea()]
    if not helper:
        return None
    # gesperrte Leitungen in den Sperrflächen sind genau die Hilfsleitungen
    # (Router-Leitungen kommen dort nicht hin); eine reicht über den Rand hinaus
    for t in [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.IsLocked()]:
        if any(z.GetLayer() == t.GetLayer() and (z.Outline().Contains(t.GetStart()) or z.Outline().Contains(t.GetEnd()))
               for z in helper):
            board.Remove(t)
            _removed.append(t)
    x0, y0, _ = PLACE["buck"]          # Drehung 180°

    def poly(pts):
        ps = pcbnew.SHAPE_POLY_SET()
        ps.NewOutline()
        for x, y in pts:
            ps.Append(pcbnew.FromMM(OX + x0 - x), pcbnew.FromMM(OY + y0 - y))
        return ps

    fps = {f.GetReference(): f for f in board.GetFootprints()}
    for (teil, pin), pts in buck_block.RAND:
        # (U, 5) = VIN; VOUT am Cout ist dasselbe Netz wie FB (Pin 3)
        num = pin if teil == buck_block.U else "3"
        name = next(p for p in fps["U1"].Pads() if p.GetNumber() == num).GetNetname()
        z = next(z for z in board.Zones() if z.GetZoneName() == f"{name} U1 F")
        z.Outline().BooleanAdd(poly(pts))
    return poly(buck_block.NOTCH)


# Kupferflächen auf der Oberseite an den Pads des Verpolschutzes D2 (SS34): Mit
# beiden 24-V-Ausgängen fließen gut 2 A, das sind rund 1 W in der Diode. Die
# Flächen führen die Wärme ab und verstärken den Lastpfad. (Pad, x0, y0, x1, y1)
# in mm ab Padmitte.
KUEHLFLAECHEN = {"D2": [("1", -2.4, -1.8, 1.4, 4.0), ("2", -1.4, -1.8, 2.4, 4.0)]}


def add_kuehlflaechen(board):
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    for ref, flaechen in KUEHLFLAECHEN.items():
        for num, x0, y0, x1, y1 in flaechen:
            pad = next(p for p in fps[ref].Pads() if p.GetNumber() == num)
            c = pad.GetPosition()
            z = pcbnew.ZONE(board)
            z.SetLayer(pcbnew.F_Cu)
            z.SetNet(pad.GetNet())
            z.SetZoneName(f"{pad.GetNetname()} {ref}")
            z.SetAssignedPriority(5)
            z.SetLocalClearance(pcbnew.FromMM(0.25))
            z.SetMinThickness(pcbnew.FromMM(0.25))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            ol = z.Outline()
            ol.NewOutline()
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                ol.Append(c.x + pcbnew.FromMM(x), c.y + pcbnew.FromMM(y))
            board.Add(z)


def main():
    src, out = sys.argv[1:3]
    board = pcbnew.LoadBoard(src)
    print("offene Leitungsenden entfernt:", remove_dangling(board))
    gnd = board.FindNet("GND")
    notch = prepare_buck(board)
    for layer, prio in ((pcbnew.B_Cu, 0), (pcbnew.F_Cu, 0)):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetZoneName(f"GND {board.GetLayerName(layer)}")
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        # SMD-Pads voll angebunden (sonst bleibt an engen Stellen nur ein Steg),
        # THT-Pads mit Wärmefalle
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.3))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in outline_points(ZONE_INSET):
            ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
        if notch and layer == pcbnew.F_Cu:
            ol.BooleanSubtract(notch)
        board.Add(z)
    add_kuehlflaechen(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n = stitch_islands(board)
    if n:
        print("Stitching-Vias für GND-Inseln:", n)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    print("GND-Flächen gefüllt ->", out)


if __name__ == "__main__":
    main()
