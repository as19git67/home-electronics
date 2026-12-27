"""
Bauteilreferenzen im Bestückungsdruck (F.SilkS/B.SilkS) überlappungsfrei und
nahe am Bauteil platzieren. Reines Nachbearbeiten der .kicad_pcb: Bauteile,
Leiterbahnen und Flächen bleiben unverändert, nur Lage, Drehung (0°/90°) und
ggf. Größe der Referenztexte ändern sich.

    python3 tools/place_refs.py board.kicad_pcb out.kicad_pcb [--report bericht.txt]

Zusätzlich werden auf der Fab-Lage Referenz und Wert je Bauteil in dessen
Courtyard gesetzt (arrange_fab); mit --nur-fab nur das, der Siebdruck bleibt.

Läuft mit dem Python von KiCad 10 (pcbnew). Vorgehen:
  * Hindernisse je Seite: Pads (Lötstopp-Öffnung) und Bohrungen, Siebdruck der
    Bauteile und der Platine, Courtyards der anderen Bauteile (Text soll nicht
    unter einem Nachbarn verschwinden), Platinenrand, schon gesetzte Texte.
  * Kandidaten um den Bauteilkörper (Pads, Siebdruck, Fab-Umriss): oben, links,
    rechts, unten, mit wachsendem Abstand und seitlich verschoben, Text 0° oder
    90°, Schrifthöhe erst 1,0 mm, dann 0,8 mm (JLCPCB-Mindestgröße).
  * Die am stärksten eingeengten Bauteile kommen zuerst dran; jedes nimmt den
    günstigsten freien Kandidaten (nah, waagrecht, groß, oben bevorzugt).
  * Gegenprobe mit dem KiCad-DRC (silk_overlap, silk_over_copper,
    silk_edge_clearance); bemängelte Texte werden mit gesperrtem Kandidaten
    neu gesetzt.
  * Beginnt ein Text der Platine mit einer Referenz ("J5 24 V DC"), gilt das
    Bauteil als beschriftet; seine eigene Referenz kommt auf die Fab-Lage.
  * Findet sich für ein Bauteil nirgends Platz, darf der Text in einer zweiten
    Stufe über dem Courtyard eines Nachbarn liegen (nicht über Pads), danach
    wird er auf die Fab-Lage verschoben (im Druck unsichtbar, im
    Bestückungsplan weiter vorhanden) und im Bericht genannt.
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict

import pcbnew

MM = pcbnew.FromMM
SIZES = [(1.0, 0.15), (0.8, 0.15)]      # Schrifthöhe, Strichbreite in mm
GAPS = [0.1, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0, 4.0, 5.0]  # Abstand zum Bauteilkörper in mm
PAD_CLR = 0.1        # Abstand Text - Lötstopp-Öffnung
SILK_CLR = 0.15      # Abstand Text - anderer Siebdruck
EDGE_CLR = 0.3       # Abstand Text - Platinenrand
CELL = MM(2.0)       # Raster des Suchindex


class Grid:
    """Achsparallele Rechtecke (x0, y0, x1, y1, tag) mit Rasterindex."""

    def __init__(self):
        self.cells = defaultdict(list)

    def _keys(self, r):
        for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
            for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
                yield i, j

    def add(self, r):
        for k in self._keys(r):
            self.cells[k].append(r)

    def hits(self, r, ignore=None, clr=0):
        for k in self._keys(r):
            for o in self.cells.get(k, ()):
                if ignore is not None and o[4] == ignore:
                    continue
                if (r[0] < o[2] + clr and o[0] < r[2] + clr
                        and r[1] < o[3] + clr and o[1] < r[3] + clr):
                    return o
        return None


def box(b, grow=0, tag=None):
    return (b.GetLeft() - grow, b.GetTop() - grow, b.GetRight() + grow, b.GetBottom() + grow, tag)


def seg_boxes(a, b, half, tag, step=MM(0.3)):
    """Strecke als Kette kleiner Rechtecke (schräge Linien nicht als großes bbox)."""
    n = max(1, int(math.hypot(b.x - a.x, b.y - a.y) // step))
    out = []
    for i in range(n):
        x0 = a.x + (b.x - a.x) * i / n
        y0 = a.y + (b.y - a.y) * i / n
        x1 = a.x + (b.x - a.x) * (i + 1) / n
        y1 = a.y + (b.y - a.y) * (i + 1) / n
        out.append((min(x0, x1) - half, min(y0, y1) - half, max(x0, x1) + half, max(y0, y1) + half, tag))
    return out


def shape_boxes(sh, tag):
    """Siebdruck-Grafik als Rechtecke."""
    half = sh.GetWidth() // 2
    t = sh.GetShape()
    if t == pcbnew.SHAPE_T_SEGMENT:
        return seg_boxes(sh.GetStart(), sh.GetEnd(), half, tag)
    if t == pcbnew.SHAPE_T_RECTANGLE and not sh.IsSolidFill():
        c = sh.GetCorners()
        pts = [c[i] for i in range(len(c))]
        return [r for i in range(len(pts)) for r in seg_boxes(pts[i], pts[(i + 1) % len(pts)], half, tag)]
    if t == pcbnew.SHAPE_T_POLY and not sh.IsSolidFill():
        poly = sh.GetPolyShape()
        out = []
        for o in range(poly.OutlineCount()):
            ol = poly.Outline(o)
            pts = [ol.CPoint(i) for i in range(ol.PointCount())]
            for i in range(len(pts)):
                out += seg_boxes(pts[i], pts[(i + 1) % len(pts)], half, tag)
        return out
    if t in (pcbnew.SHAPE_T_ARC, pcbnew.SHAPE_T_CIRCLE) and not sh.IsSolidFill():
        # Kreis/Bogen als Polygonzug
        c = sh.GetCenter()
        rad = sh.GetRadius()
        if t == pcbnew.SHAPE_T_CIRCLE:
            a0, a1 = 0.0, 2 * math.pi
        else:
            s, e = sh.GetStart(), sh.GetEnd()
            a0 = math.atan2(s.y - c.y, s.x - c.x)
            a1 = a0 + math.radians(sh.GetArcAngle().AsDegrees())
        n = max(4, int(abs(a1 - a0) * rad / MM(0.3)))
        pts = [pcbnew.VECTOR2I(int(c.x + rad * math.cos(a0 + (a1 - a0) * i / n)),
                               int(c.y + rad * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        return [r for i in range(n) for r in seg_boxes(pts[i], pts[i + 1], half, tag)]
    return [box(sh.GetBoundingBox(), 0, tag)]


class Placer:
    def __init__(self, board):
        self.board = board
        self.sides = {pcbnew.F_Cu: (pcbnew.F_SilkS, pcbnew.F_Mask, pcbnew.F_CrtYd, pcbnew.F_Fab),
                      pcbnew.B_Cu: (pcbnew.B_SilkS, pcbnew.B_Mask, pcbnew.B_CrtYd, pcbnew.B_Fab)}
        self.fixed = {s: Grid() for s in self.sides}     # Pads, Siebdruck, Rand
        self.court = {s: Grid() for s in self.sides}     # Courtyards
        self.texts = {s: Grid() for s in self.sides}     # gesetzte Referenzen
        self.body = {}
        # Bauteile, deren Referenz schon in einem Text der Platine steht
        # ("J5 24 V DC"): eigene Referenz nicht zusätzlich drucken
        self.beschriftet = {d.GetText().split()[0] for d in board.GetDrawings()
                            if isinstance(d, pcbnew.PCB_TEXT) and d.GetText().split()
                            and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)}
        self.banned = defaultdict(set)
        self.result = {}
        self._collect()

    def _collect(self):
        b = self.board
        mask_margin = b.GetDesignSettings().m_SolderMaskExpansion
        refs = {fp.Reference().m_Uuid.AsString() for fp in b.GetFootprints()}
        for side, (silk, mask, crt, fab) in self.sides.items():
            g = self.fixed[side]
            for fp in b.GetFootprints():
                tag = fp.GetReference()
                for pad in fp.Pads():
                    on = pad.IsOnLayer(mask) or pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                    if on:
                        g.add(box(pad.GetBoundingBox(), mask_margin + MM(PAD_CLR), ("pad", tag)))
                for it in fp.GraphicalItems():
                    if it.GetLayer() == silk:
                        if isinstance(it, pcbnew.PCB_SHAPE):
                            for r in shape_boxes(it, ("silk", tag)):
                                g.add((r[0] - MM(SILK_CLR), r[1] - MM(SILK_CLR), r[2] + MM(SILK_CLR), r[3] + MM(SILK_CLR), r[4]))
                        elif it.IsVisible() if hasattr(it, "IsVisible") else True:
                            g.add(box(it.GetBoundingBox(), MM(SILK_CLR), ("silk", tag)))
                for f in fp.GetFields():
                    if f.GetLayer() == silk and f.IsVisible() and f.m_Uuid.AsString() not in refs:
                        g.add(box(f.GetBoundingBox(), MM(SILK_CLR), ("silk", tag)))
                cy = fp.GetCourtyard(crt)
                if cy.OutlineCount():
                    self.court[side].add(box(cy.BBox(), 0, tag))
            for d in b.GetDrawings():
                if d.GetLayer() == silk:
                    g.add(box(d.GetBoundingBox(), MM(SILK_CLR), ("silk", "")))
                if d.GetLayer() == pcbnew.Edge_Cuts:
                    rs = shape_boxes(d, ("edge", "")) if isinstance(d, pcbnew.PCB_SHAPE) else [box(d.GetBoundingBox())]
                    for r in rs:
                        g.add((r[0] - MM(EDGE_CLR), r[1] - MM(EDGE_CLR), r[2] + MM(EDGE_CLR), r[3] + MM(EDGE_CLR), r[4]))
            # Durchkontaktierungen mit offener Lötstoppmaske
            for v in b.GetTracks():
                if v.GetClass() == "PCB_VIA" and not v.IsTented(mask):
                    g.add(box(v.GetBoundingBox(), mask_margin + MM(PAD_CLR), ("pad", "via")))
        # Bauteilkörper aller Bauteile, um Texte zu meiden, die näher an einem Nachbarn liegen
        self.bodies = {s: Grid() for s in self.sides}
        for fp in b.GetFootprints():
            if fp.GetLayer() in self.sides:
                self.bodies[fp.GetLayer()].add(self.body_box(fp) + (fp.GetReference(),))
        self.outline = pcbnew.SHAPE_POLY_SET()
        b.GetBoardPolygonOutlines(self.outline, False)

    def body_box(self, fp):
        """Bauteilkörper: Pads, eigener Siebdruck und Fab-Umriss."""
        silk, mask, crt, fab = self.sides[fp.GetLayer()]
        rs = [pad.GetBoundingBox() for pad in fp.Pads()]
        rs += [it.GetBoundingBox() for it in fp.GraphicalItems()
               if it.GetLayer() in (silk, fab) and isinstance(it, pcbnew.PCB_SHAPE)]
        if not rs:
            rs = [fp.GetBoundingBox(False)]
        return (min(r.GetLeft() for r in rs), min(r.GetTop() for r in rs),
                max(r.GetRight() for r in rs), max(r.GetBottom() for r in rs))

    def text_extent(self, fp, h, w, angle):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(fp.GetReference())
        t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
        t.SetTextThickness(MM(w))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetTextAngleDegrees(angle)
        t.SetPosition(pcbnew.VECTOR2I(0, 0))
        r = t.GetBoundingBox()
        return r.GetWidth(), r.GetHeight()

    def candidates(self, fp):
        x0, y0, x1, y1 = self.body_box(fp)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out = []
        for si, (h, w) in enumerate(SIZES):
            for angle in (0, 90):
                tw, th = self.text_extent(fp, h, w, angle)
                for gi, gap in enumerate(GAPS):
                    g = MM(gap)
                    # (Seite, Mittelpunkt bei Versatz 0, Richtung zum Verschieben, Länge der Seite)
                    sides = [("oben", (cx, y0 - g - th / 2), (1, 0), x1 - x0 + tw),
                             ("links", (x0 - g - tw / 2, cy), (0, 1), y1 - y0 + th),
                             ("rechts", (x1 + g + tw / 2, cy), (0, 1), y1 - y0 + th),
                             ("unten", (cx, y1 + g + th / 2), (1, 0), x1 - x0 + tw)]
                    for sname, (px, py), (dx, dy), span in sides:
                        steps = int(span / 2 // MM(0.25))
                        for k in range(0, steps + 1):
                            for sgn in ((1,) if k == 0 else (1, -1)):
                                off = sgn * k * MM(0.25)
                                x, y = px + dx * off, py + dy * off
                                cost = (gap * 2.0 + abs(off) / 1e6 * 0.8 + si * 1.5
                                        + (0.6 if angle else 0)
                                        + {"oben": 0, "links": 0.15, "rechts": 0.15, "unten": 0.3}[sname])
                                rect = (int(x - tw / 2), int(y - th / 2), int(x + tw / 2), int(y + th / 2))
                                cost += self.ambiguity(fp, rect, gap)
                                out.append((cost, rect, (int(x), int(y)), angle, h, w, (sname, gi, k * sgn, angle, si)))
        out.sort(key=lambda c: c[0])
        return out

    def ambiguity(self, fp, rect, gap):
        """Strafe, wenn ein fremder Bauteilkörper näher am Text liegt als der eigene."""
        g = MM(gap)
        r = (rect[0] - g, rect[1] - g, rect[2] + g, rect[3] + g, None)
        o = self.bodies[fp.GetLayer()].hits(r, ignore=fp.GetReference(), clr=-1)
        return 2.0 if o is not None else 0.0

    def inside_board(self, rect):
        for px, py in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[0], rect[3]), (rect[2], rect[3])):
            if not self.outline.Contains(pcbnew.VECTOR2I(px, py)):
                return False
        return True

    def free(self, fp, c, allow_court=False):
        side = fp.GetLayer()
        rect = c[1] + (None,)
        tag = fp.GetReference()
        if c[6] in self.banned[tag]:
            return False
        if self.fixed[side].hits(rect):
            return False
        if self.texts[side].hits(rect, clr=MM(SILK_CLR)):
            return False
        if not allow_court and self.court[side].hits(rect, ignore=tag):
            return False
        return self.inside_board(rect)

    def place_all(self, fps):
        cands = {fp.GetReference(): self.candidates(fp) for fp in fps}
        todo = list(fps)
        # am stärksten eingeengt zuerst (Zahl freier Kandidaten ohne andere Texte)
        def nfree(fp):
            return sum(1 for c in cands[fp.GetReference()] if self.free(fp, c))
        todo.sort(key=nfree)
        missing = []
        for fp in todo:
            for allow in (False, True):
                c = next((c for c in cands[fp.GetReference()] if self.free(fp, c, allow)), None)
                if c:
                    break
            if c is None:
                missing.append(fp)
                continue
            self.texts[fp.GetLayer()].add(c[1] + (fp.GetReference(),))
            self.result[fp.GetReference()] = (c, allow)
        return missing

    def apply(self, fps):
        for fp in fps:
            silk, mask, crt, fab = self.sides[fp.GetLayer()]
            f = fp.Reference()
            r = self.result.get(fp.GetReference())
            if r is None:
                f.SetLayer(fab)
                continue
            c, _ = r
            f.SetLayer(silk)
            f.SetVisible(True)
            f.SetTextSize(pcbnew.VECTOR2I(MM(c[4]), MM(c[4])))
            f.SetTextThickness(MM(c[5]))
            f.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
            f.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            f.SetKeepUpright(False)
            f.SetTextAngleDegrees(c[3])
            f.SetPosition(pcbnew.VECTOR2I(*c[2]))
            f.SetMirrored(fp.GetLayer() == pcbnew.B_Cu)


def _free_band(lo, hi, spans):
    """Größter Abschnitt von lo..hi, den keine der Strecken belegt."""
    best, start = (lo, lo), lo
    for a, b in sorted(spans) + [(hi, hi)]:
        if min(a, hi) - start > best[1] - best[0]:
            best = (start, min(a, hi))
        start = max(start, b)
    return best


def arrange_fab(board):
    """Referenz und Wert auf der Fab-Lage (Bestückungsplan) überlappungsfrei
    setzen: beide Zeilen mittig in den Courtyard des eigenen Bauteils,
    längs zur langen Seite, so groß, wie sie hineinpassen (höchstens 1 mm).
    Courtyards überlappen sich nicht, also auch die Texte nicht. Bei
    Durchsteckteilen kommt der Text in den größten Streifen ohne Bohrungen;
    reicht der nicht, neben das Bauteil zur Platinenmitte hin. Bei reinen
    Befestigungslöchern entfällt er."""
    edges = board.GetBoardEdgesBoundingBox()
    middle = edges.GetCenter()
    for fp in board.GetFootprints():
        fab, crt = ((pcbnew.B_Fab, pcbnew.B_CrtYd) if fp.GetLayer() == pcbnew.B_Cu
                    else (pcbnew.F_Fab, pcbnew.F_CrtYd))
        # Referenztext des Footprints (${REFERENCE}) und Wert-Feld
        texts = [it for it in fp.GraphicalItems()
                 if it.GetLayer() == fab and isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == "${REFERENCE}"][:1]
        value = fp.Value()
        if value.GetLayer() == fab and value.IsVisible():
            texts.append(value)
        if not texts:
            continue
        if str(fp.GetFPIDAsString()).startswith("MountingHole:"):
            for t in texts:
                t.SetVisible(False)
            continue
        cy = fp.GetCourtyard(crt)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        x0, x1, y0, y1 = bb.GetLeft(), bb.GetRight(), bb.GetTop(), bb.GetBottom()
        # Stecker ragen über den Rand: nur den Teil auf der Platine nutzen
        x0, x1 = max(x0, edges.GetLeft()), min(x1, edges.GetRight())
        y0, y1 = max(y0, edges.GetTop()), min(y1, edges.GetBottom())
        angle = 0 if x1 - x0 >= y1 - y0 else 90
        chars = max(len(fp.GetReference()), len(fp.GetValue()) if value in texts else 0, 1)
        drills = [p.GetBoundingBox() for p in fp.Pads() if p.HasHole()]
        if drills:
            if angle == 0:
                y0, y1 = _free_band(y0, y1, [(d.GetTop(), d.GetBottom()) for d in drills])
            else:
                x0, x1 = _free_band(x0, x1, [(d.GetLeft(), d.GetRight()) for d in drills])
            need = int(MM(0.7) * 1.6 * len(texts))
            if (y1 - y0 if angle == 0 else x1 - x0) < need:
                if angle == 0:
                    y0 = bb.GetTop() - need if bb.GetCenter().y > middle.y else bb.GetBottom()
                    y1 = y0 + need
                else:
                    x0 = bb.GetLeft() - need if bb.GetCenter().x > middle.x else bb.GetRight()
                    x1 = x0 + need
        w, h = x1 - x0, y1 - y0
        long_, short = (w, h) if angle == 0 else (h, w)
        size = min(MM(1.0), short * 0.9 / (1.6 * len(texts)), long_ * 0.9 / (0.95 * chars))
        for i, t in enumerate(texts):
            off = int((i - (len(texts) - 1) / 2) * size * 1.6)
            t.SetTextSize(pcbnew.VECTOR2I(int(size), int(size)))
            t.SetTextThickness(int(size * 0.12))
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
            t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            t.SetKeepUpright(False)
            t.SetTextAngleDegrees(angle)
            t.SetMirrored(fp.GetLayer() == pcbnew.B_Cu)
            t.SetPosition(pcbnew.VECTOR2I((x0 + x1) // 2 + (off if angle else 0),
                                          (y0 + y1) // 2 + (0 if angle else off)))


DRC_KINDS = ("silk_overlap", "silk_over_copper", "silk_edge_clearance")


def drc_refs(board, src):
    """Referenzen, die der KiCad-DRC (kicad-cli, mit Regeln aus .kicad_pro/.kicad_dru) im Siebdruck bemängelt."""
    base = os.path.splitext(os.path.basename(src))[0]
    with tempfile.TemporaryDirectory() as d:
        for ext in (".kicad_pro", ".kicad_dru"):
            f = os.path.splitext(src)[0] + ext
            if os.path.exists(f):
                shutil.copy(f, os.path.join(d, base + ext))
        pcb = os.path.join(d, base + ".kicad_pcb")
        rpt = os.path.join(d, "drc.rpt")
        board.Save(pcb)
        subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "report",
                        "-o", rpt, pcb], stdout=subprocess.DEVNULL, check=False)
        txt = open(rpt, encoding="utf-8").read()
    bad = set()
    for block in re.split(r"\n(?=\[)", txt):
        if not block.startswith("[") or block[1:block.index("]")] not in DRC_KINDS:
            continue
        bad.update(re.findall(r"Reference field of (\S+)", block))
    return bad


def main():
    args = sys.argv[1:]
    report = None
    if "--report" in args:
        i = args.index("--report")
        report = args[i + 1]
        del args[i:i + 2]
    only_fab = "--nur-fab" in args
    if only_fab:
        args.remove("--nur-fab")
    src, out = args[:2]
    board = pcbnew.LoadBoard(src)
    arrange_fab(board)
    if only_fab:
        board.Save(out)
        return
    fps = [fp for fp in board.GetFootprints() if fp.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
    placer = Placer(board)
    alle, fps = fps, [fp for fp in fps if fp.GetReference() not in placer.beschriftet]
    missing = placer.place_all(fps)
    placer.apply(alle)
    for rnd in range(5):
        bad = drc_refs(board, src)
        if not bad:
            break
        print(f"DRC-Runde {rnd + 1}: {len(bad)} Texte neu setzen: {' '.join(sorted(bad))}")
        redo = [fp for fp in fps if fp.GetReference() in bad]
        for fp in redo:
            r = placer.result.pop(fp.GetReference(), None)
            if r:
                placer.banned[fp.GetReference()].add(r[0][6])
        # Textindex neu aufbauen
        for s in placer.texts:
            placer.texts[s] = Grid()
        for fp in fps:
            r = placer.result.get(fp.GetReference())
            if r:
                placer.texts[fp.GetLayer()].add(r[0][1] + (fp.GetReference(),))
        missing = [m for m in missing if m.GetReference() not in bad] + placer.place_all(redo)
        placer.apply(fps)
    else:
        bad = drc_refs(board, src)
    board.Save(out)
    small = sorted(r for r, (c, _) in placer.result.items() if c[4] < SIZES[0][0])
    over = sorted(r for r, (c, a) in placer.result.items() if a)
    lines = [f"{len(placer.result)} von {len(fps)} Referenzen im Bestückungsdruck",
             f"kleiner ({SIZES[1][0]} mm): {len(small)} {' '.join(small)}",
             f"über Courtyard eines Nachbarn: {len(over)} {' '.join(over)}",
             f"ohne Platz (auf Fab-Lage): {len(missing)} {' '.join(sorted(m.GetReference() for m in missing))}",
             f"DRC-Befunde Siebdruck an Referenzen: {len(bad)} {' '.join(sorted(bad))}"]
    print("\n".join(lines))
    if report:
        open(report, "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
