"""
Feste Layout-Bausteine: ein IC samt Beschaltung, Kupferflächen, Vias und
Sperrflächen relativ zum IC setzen (gemeinsam für alle Projekte; die Maße der
Bausteine stehen im jeweiligen Projekt, z. B. projects/minimo/tools/drv_block.py
und projects/wetterstation/tools/buck_block.py).

Koordinaten in mm im Footprint-System des IC bei Drehung 0 (y nach unten).
Netze werden über Pads angegeben: ("U", "8") ist Pin 8 des IC, ("c_cp", "2")
Pad 2 des Bauteils c_cp. Damit hängt ein Baustein nicht an Netznamen.
"""
import math

import pcbnew

mm, tomm = pcbnew.FromMM, pcbnew.ToMM

U = "U"
# GND-Pins mit kurzem Steg nach innen in das Thermal-Pad (dort Vias zur Fläche)
EP_STUB = 0.7


def _fit(fp, numbers=("1", "13", "21", "33")):
    """Abbildung Baustein -> Platine (nm) aus den Pads des Footprints."""
    pads = [p for p in fp.Pads() if p.GetNumber() in numbers]
    c = fp.GetPosition()
    best = None
    for k in range(4):
        a = math.radians(90 * k)
        ca, sa = round(math.cos(a)), round(math.sin(a))
        err = 0
        for p in pads:
            lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
            x = tomm(c.x) + ca * lx - sa * ly
            y = tomm(c.y) + sa * lx + ca * ly
            err += abs(x - tomm(p.GetPosition().x)) + abs(y - tomm(p.GetPosition().y))
        if best is None or err < best[0]:
            best = (err, ca, sa)
    err, ca, sa = best
    if err > 0.01:
        raise SystemExit(f"{fp.GetReference()}: Lage des Footprints nicht bestimmbar")
    cx, cy = tomm(c.x), tomm(c.y)
    return lambda x, y: pcbnew.VECTOR2I(mm(cx + ca * x - sa * y), mm(cy + sa * x + ca * y))


def _place_part(fp, p1, p2):
    """Teil so drehen und schieben, dass Pad 1 auf p1 und Pad 2 auf p2 liegt."""
    def pad(n):
        return next(p for p in fp.Pads() if p.GetNumber() == n).GetPosition()
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        o1, o2 = pad("1"), pad("2")
        if abs((o2.x - o1.x) - (p2.x - p1.x)) < mm(0.01) and abs((o2.y - o1.y) - (p2.y - p1.y)) < mm(0.01):
            fp.SetPosition(pcbnew.VECTOR2I(p1.x - o1.x, p1.y - o1.y))
            return
    raise SystemExit(f"{fp.GetReference()}: Pads passen nicht auf den Baustein")


def apply(board, drv, parts, spec, lock=True):
    """Baustein um den Footprint drv setzen. parts: Name -> Footprint.
    Gibt die neuen Leitungen und Vias zurück (für Sperrflächen beim Platzieren)."""
    T = _fit(drv, spec.get("fit_pads", ("1", "13", "21", "33")))
    for name, (a, b) in spec["parts"].items():
        _place_part(parts[name], T(*a), T(*b))

    def net(ref):
        fp = drv if ref[0] == U else parts[ref[0]]
        return next(p for p in fp.Pads() if p.GetNumber() == ref[1]).GetNet()

    items = []
    for ref, w, pts, *lay in spec["tracks"]:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(T(*a))
            t.SetEnd(T(*b))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.B_Cu if lay == ["B"] else pcbnew.F_Cu)
            t.SetNet(net(ref))
            t.SetLocked(lock)
            board.Add(t)
            items.append(t)
    for ref, x, y, d, drill in spec["vias"]:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(T(x, y))
        v.SetWidth(mm(d))
        v.SetDrill(mm(drill))
        v.SetNet(net(ref))
        v.SetLocked(lock)
        board.Add(v)
        items.append(v)
    # Flächen: Teilstücke gleichen Netzes und gleicher Lage zu einer Fläche
    # vereinigen (überlappende Flächen gleichen Netzes meldet die DRC sonst)
    merged = {}
    sperre = {net(r).GetNetname() for r in spec.get("sperre", [])}
    for ref, lay, pts in spec.get("zones", []):
        key = (net(ref).GetNetname(), lay)
        if key not in merged:
            merged[key] = (net(ref), pcbnew.SHAPE_POLY_SET())
        poly = pcbnew.SHAPE_POLY_SET()
        poly.NewOutline()
        for x, y in pts:
            q = T(x, y)
            poly.Append(q.x, q.y)
        merged[key][1].BooleanAdd(poly)
    flaechen = []
    for (name, lay), (nt, poly) in merged.items():
        poly.Simplify()
        if spec.get("getrennt"):
            # KiCad behält je Fläche nur den ersten Umriss: nicht
            # zusammenhängende Teilstücke als eigene Flächen anlegen
            for i in range(poly.OutlineCount()):
                teil = pcbnew.SHAPE_POLY_SET()
                teil.AddOutline(poly.Outline(i))
                flaechen.append((name, lay, nt, teil))
        else:
            flaechen.append((name, lay, nt, poly))
    for prio, (name, lay, nt, poly) in enumerate(flaechen, 1):
        z = pcbnew.ZONE(board)
        z.SetLayer(pcbnew.B_Cu if lay == "B" else pcbnew.F_Cu)
        z.SetNet(nt)
        z.SetZoneName(f"{name} {drv.GetReference()} {lay}")
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetLocked(lock)
        z.Outline().Append(poly)
        board.Add(z)
        if lay != "B":       # B.Cu-Fläche sperrt keine Bauteilplätze oben
            items.append(z)
        # Sperrfläche für fremde Leitungen (Vias bleiben erlaubt): Freerouting
        # routet sonst quer über die Flächen und zerschneidet sie. Gilt für die
        # GND-Fläche unten und für GND/SW/VIN oben; VOUT bleibt frei, weil der
        # Router dort die Netze nach außen führt. VIN ist auch gesperrt: eine
        # fremde Bahn trennte sonst den Teil am Pin von den Vias ab.
        if lay == "B" or name in sperre:
            k = pcbnew.ZONE(board)
            k.SetIsRuleArea(True)
            k.SetDoNotAllowTracks(True)
            k.SetDoNotAllowVias(False)
            k.SetDoNotAllowPads(False)
            k.SetDoNotAllowFootprints(False)
            k.SetDoNotAllowZoneFills(False)
            k.SetLayer(z.GetLayer())
            k.SetZoneName(f"Sperre {name} {drv.GetReference()} {lay}")
            k.SetLocked(lock)
            if lay == "B" and "sperre_b" in spec:
                # nur der Kern: die große Sperrfläche verengte die Wege der
                # übrigen Netze (offene Verbindungen beim Routen)
                kp = pcbnew.SHAPE_POLY_SET()
                kp.NewOutline()
                for x, y in spec["sperre_b"]:
                    q = T(x, y)
                    kp.Append(q.x, q.y)
                k.Outline().Append(kp)
            else:
                k.Outline().Append(poly)
            board.Add(k)
    # frei festgelegte Sperrflächen (statt je Netz über "sperre")
    for key, layer, lay in (("sperre_f", pcbnew.F_Cu, "F"), ("sperre_unten", pcbnew.B_Cu, "B")):
        if key not in spec:
            continue
        k = pcbnew.ZONE(board)
        k.SetIsRuleArea(True)
        k.SetDoNotAllowTracks(True)
        k.SetDoNotAllowVias(False)
        k.SetDoNotAllowPads(False)
        k.SetDoNotAllowFootprints(False)
        k.SetDoNotAllowZoneFills(False)
        k.SetLayer(layer)
        k.SetZoneName(f"Sperre {drv.GetReference()} {lay}")
        k.SetLocked(lock)
        ol = k.Outline()
        ol.NewOutline()
        for x, y in spec[key]:
            q = T(x, y)
            ol.Append(q.x, q.y)
        board.Add(k)
    if not spec["ep"]:
        return items
    # GND-Stege ins Thermal-Pad
    ep = next(p for p in drv.Pads() if p.GetNumber() == "41" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)
    for p in drv.Pads():
        if p.GetNetname() != ep.GetNetname() or p.GetNumber() == "41":
            continue
        lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
        if abs(lx) > 2.0:
            e = (lx - math.copysign(EP_STUB, lx), ly)
        else:
            e = (lx, ly - math.copysign(EP_STUB, ly))
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(T(lx, ly))
        t.SetEnd(T(*e))
        t.SetWidth(mm(0.2))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(p.GetNet())
        t.SetLocked(lock)
        board.Add(t)
        items.append(t)
    return items
