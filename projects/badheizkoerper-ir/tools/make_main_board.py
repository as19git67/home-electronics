"""
Erzeugt EINMALIG die Hauptplatine kicad/badheizkoerper-ir.kicad_pcb als Startpunkt:
Platinenkontur (BOPLA SE 420 EU mit Sensorzunge), Befestigungslöcher, alle
Bauteile platziert (wie in der Platzstudie), die Netzleitungen von Hand gelegt
und gesperrt. Das Routing der Kleinspannung erledigt danach Freerouting
(siehe route_main_board.sh), zum Schluss kommt eine GND-Fläche auf die
Unterseite.

Ab hier wird das Board in KiCad weiterbearbeitet – das Skript überschreibt
eine vorhandene Datei nur mit --force.

Läuft mit dem Python von KiCad (Modul pcbnew), getestet mit KiCad 7:
    python3 tools/make_main_board.py kicad/badheizkoerper-ir.net [--force]
Die Netzliste vorher erzeugen:
    kicad-cli sch export netlist -o kicad/badheizkoerper-ir.net kicad/badheizkoerper-ir.kicad_sch

Koordinaten: mm, Ursprung = Gehäusemitte, +y nach unten (KiCad), Netzstecker oben.
"""
import os
import re
import sys
import uuid
from pathlib import Path

import pcbnew
import sexpdata

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "kicad"
LIB = ROOT.parent.parent / "lib" / "kicad"   # gemeinsame Footprints
PROJECT = "badheizkoerper-ir"
FP_SYS = Path(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
OX, OY = 100.0, 100.0          # Gehäusemitte auf dem Blatt

# --------------------------------------------------------------------------
# Feste Positionen: tag -> (x, y, Drehung in Grad)  (Footprint-Ursprung)
# --------------------------------------------------------------------------
PLACE = {
    "mains_in": (0.0, -42.25, 0),       # Litzen von den Steckerstiften, Ecken oben links/rechts
    "fuse":     (0.0, -43.65, 0),       # SMD-Sicherung ganz oben
    "acdc":     (5.67, -34.3, 90),      # RAC05: Pin 1 (L); Eingang oben, 5 V unten
    "j_taster": (0.0, -8.5, 0),         # Tasterplatine, EITS-Seite nach unten (+y)
    "ir_led1":  (-13.77, -4.0, 0),      # LED-Mitte bei x = -12,5
    "ir_led2":  (11.23, -4.0, 0),       # LED-Mitte bei x = +12,5
    "tcm310":   (-10.35, 12.2, 270),    # hochkant, 1 mm Kanal zur Gehäusewand, Funk-Pad unten (Antennendraht)
    "tcm_ant":  (-19.8, 32.8, 0),       # Lötpunkt für den 86-mm-Draht
    "esp":      (11.7, 9.81, 180),      # Antenne unten, Pads 0,3 mm vom Rand
    "esp_ldo":  (-6.25, 28.5, 0),
    "j_prog":   (-7.73, 41.27, 90),     # Programmierleiste waagerecht unten (FT232 1:1)
    "j_boot":   (-10.6, 44.9, 90),      # 5V / frei / GND / IO0 darunter
    "sht":      (10.25, 52.15, 90),     # auf der Zungenspitze, außerhalb der Wand
    "c_sht":    (5.6, 44.8, 0),
    "hole1":    (-16.5, -33.0, 0),
    "hole2":    (16.5, -33.0, 0),
    "hole3":    (-14.0, 33.0, 0),
    "hole4":    (14.0, 33.0, 0),
}

# Kleinteile werden in diese Bereiche gepackt (x0, y0, x1, y1), der Reihe nach
GROUPS = [
    (["bulk_cap", "hf_cap"], [(15.0, -21.0, 21.2, -12.0)]),
    (["r_ir", "ir_fet", "r_gate", "r_pulldown", "r_status"], [(-9.0, -6.3, 9.0, -0.4)]),
    (["c_esp_vdd", "c_esp_ldo_in", "c_esp_ldo_out", "r_en", "c_en", "r_io0", "r_sda", "r_scl"],
     [(0.2, 30.0, 10.2, 38.6), (-4.8, 32.8, 0.0, 38.6)]),
    (["tcm_ldo", "c_tcm_ldo_in", "c_tcm_ldo_out", "tcm_fb", "c_tcm_vdd", "c_tcm_hf",
      "r_tcm_rst", "c_tcm_rst", "r_tcm_readen", "c_tcm_readen"],
     [(-21.0, -20.0, -13.3, -12.0), (-21.2, 25.2, -10.6, 29.4), (-10.0, 32.8, -5.2, 38.6)]),
]

# Kontur SE 420 EU: 43 x 93 mm, Ecken 9,5 x 9,5 mm frei (Deckeldome), Zunge unten rechts
OUTLINE = [(-12, -46.5), (12, -46.5), (12, -37), (21.5, -37), (21.5, 37), (12, 37),
           (12, 54), (8.5, 54), (8.5, 46.5),
           (-12, 46.5), (-12, 37), (-21.5, 37), (-21.5, -37), (-12, -37)]

# Netzleitungen (F.Cu, 1 mm, gesperrt)
MAINS_TRACKS = [
    ("/AC_L", [(-10.0, -40.2), (-4.675, -43.65)]),
    ("/AC_L_FUSED", [(4.675, -43.65), (5.67, -42.0), (5.67, -34.3)]),
    ("/AC_N", [(10.0, -40.2), (9.57, -34.3)]),
]
# Leitungen auf der Sensorzunge (F.Cu, 0,2 mm, gesperrt): SHT41 um 90° gedreht,
# oben GND/VDD, unten SDA/SCL; Spuren außen herum.  (Netz, Punkte)
# Pads: GND (9,85|51,45), VDD (10,65|51,45), SDA (9,85|52,85), SCL (10,65|52,85);
# die Spuren enden am Padrand, damit sie nicht in die Sperrfläche des Footprints ragen.
SHT_TRACKS = [
    ("GND", [(9.85, 42.0), (9.85, 51.3)]),
    ("+3V3", [(10.65, 42.0), (10.65, 51.3)]),
    ("/IO21_SDA", [(9.1, 42.0), (9.1, 53.45), (9.85, 53.45), (9.85, 53.0)]),
    ("/IO23_SCL", [(11.4, 42.0), (11.4, 53.45), (10.65, 53.45), (10.65, 53.0)]),
]
# Von Hand gelötet: nicht in BOM/CPL (JLCPCB bestückt sie nicht)
HAND_SOLDERED = {"mains_in", "acdc", "ir_led1", "ir_led2", "j_taster", "j_prog", "j_boot", "tcm_ant"}

# Vorverlegte Kleinspannungs-Leitungen (gesperrt). Ohne sie bleibt Freerouting
# an den engen Stellen hängen:
#  - ESP_EN und +3V3 kommen von den Modul-Pins 3/2 am rechten Rand; unten
#    sperrt die Antennenfläche, also innen per Via auf B.Cu und links an der
#    Antennenfläche vorbei nach unten.
#  - TCM-Pads 27/28/31 liegen zwischen Nachbarpads; der Kanal zwischen TCM und
#    Gehäusewand nimmt IO26 (nach oben) und GND (nach unten zu Pad 1) auf.
#  - +5V: C10 (LDO-Eingang) und die beiden +5V-Pins von U2.
# (Netz, Lage, Breite, Punkte); Vias: (Netz, x, y)
LV_TRACKS = [
    ("/ESP_EN", "F", 0.2, [(20.45, 15.52), (18.7, 15.52)]),
    ("/ESP_EN", "B", 0.2, [(18.7, 15.52), (20.1, 15.52), (20.1, 18.4), (3.2, 18.4), (2.2, 19.4), (2.2, 29.9)]),
    ("+3V3", "F", 0.3, [(20.45, 16.79), (19.0, 16.79)]),
    ("+3V3", "B", 0.3, [(19.0, 16.79), (18.5, 17.3), (3.0, 17.3), (1.5, 18.8), (1.5, 29.9)]),
    ("/IO26_TCM_RST", "F", 0.2, [(-18.925, 6.8), (-20.88, 6.8)]),
    ("GND", "F", 0.25, [(-18.925, 8.6), (-20.88, 8.6), (-20.88, 21.3), (-19.6, 22.6), (-18.125, 22.6)]),
    ("GND", "F", 0.25, [(-18.925, 14.0), (-20.88, 14.0)]),
    ("+5V", "F", 0.3, [(4.585, 31.0), (4.585, 32.3)]),
    ("+5V", "B", 0.3, [(4.585, 32.3), (-7.2, 32.3), (-7.2, 26.2)]),
    ("+5V", "F", 0.3, [(-7.2, 26.2), (-9.4, 26.2)]),
    ("+5V", "F", 0.3, [(-20.062, -19.05), (-20.3, -20.35)]),
    ("+5V", "B", 0.3, [(-20.3, -20.35), (-21.0, -19.6), (-21.0, -16.6), (-20.3, -16.1)]),
    ("+5V", "F", 0.3, [(-20.3, -16.1), (-20.27, -15.02)]),
]
LV_VIAS = [("/ESP_EN", 18.7, 15.52), ("+3V3", 19.0, 16.79), ("+5V", 4.585, 32.3),
           ("+5V", -7.2, 26.2), ("+5V", -20.3, -20.35), ("+5V", -20.3, -16.1)]
LV_ZONE = [(-21.5, -11.0), (21.5, -11.0), (21.5, 37), (12, 37), (12, 42.0), (7.0, 42.0),
           (7.0, 46.5), (-12, 46.5), (-12, 37), (-21.5, 37)]


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def sym_uuid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(["sym", PROJECT, tag])))


def layout_tags():
    src = (ROOT / "badheizkoerper_ir.py").read_text()
    block = src[src.index("LAYOUT = {"):src.index("NOTES = [")]
    return re.findall(r'^\s*"(\w+)":\s*\(', block, re.M)


def parse_netlist(path):
    data = sexpdata.loads(Path(path).read_text())
    S = lambda x: x.value() if isinstance(x, sexpdata.Symbol) else x  # noqa: E731
    kid = lambda n, name: next((c for c in n if isinstance(c, list) and S(c[0]) == name), None)  # noqa: E731
    comps, nets = {}, {}
    for c in kid(data, "components")[1:]:
        ref = kid(c, "ref")[1]
        comps[ref] = {
            "value": kid(c, "value")[1],
            "footprint": kid(c, "footprint")[1] if kid(c, "footprint") else "",
            "tstamp": kid(c, "tstamps")[1] if kid(c, "tstamps") else kid(c, "tstamp")[1],
            "fields": {S(f[1][1]): f[2] for f in (kid(c, "fields") or [])[1:]
                       if isinstance(f, list) and S(f[0]) == "field"},
        }
    for n in kid(data, "nets")[1:]:
        name = kid(n, "name")[1]
        for node in n:
            if isinstance(node, list) and S(node[0]) == "node":
                nets[(kid(node, "ref")[1], kid(node, "pin")[1])] = name
    return comps, nets


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    libdir = LIB / f"{lib}.pretty" if lib == "esp-hardware" else FP_SYS / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(libdir), name)
    if fp is None:
        raise SystemExit(f"Footprint nicht gefunden: {fpid} ({libdir})")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def add_outline(board, pts, layer=pcbnew.Edge_Cuts, width=0.1):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pt(*a))
        seg.SetEnd(pt(*b))
        seg.SetLayer(layer)
        seg.SetWidth(mm(width))
        board.Add(seg)


def courtyard(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() \
        else fp.GetBoundingBox(False, False)
    return bb


def pack(board, fps, regions, gap=0.6):
    """Einfaches Regal-Packen: links nach rechts, Zeile für Zeile."""
    queue = list(fps)
    for (x0, y0, x1, y1) in regions:
        cx, cy, row_h = x0, y0, 0.0
        rest = []
        for fp in queue:
            fp.SetPosition(pt(0, 0))
            bb = courtyard(fp)
            w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
            offx = OX - pcbnew.ToMM(bb.GetX())   # Ursprung relativ zur linken oberen Ecke
            offy = OY - pcbnew.ToMM(bb.GetY())
            if cx + w > x1:
                cx, cy, row_h = x0, cy + row_h + gap, 0.0
            if cy + h > y1 or w > x1 - x0:
                rest.append(fp)
                continue
            fp.SetPosition(pt(cx + offx, cy + offy))
            cx += w + gap
            row_h = max(row_h, h)
        queue = rest
        if not queue:
            return []
    return queue


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    out = KICAD / f"{PROJECT}.kicad_pcb"
    if out.exists() and not force:
        raise SystemExit(f"{out} existiert schon – wird nicht überschrieben (--force).")
    comps, pin_net = parse_netlist(args[0] if args else KICAD / f"{PROJECT}.net")

    tag_of = {sym_uuid(t): t for t in layout_tags()}
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    by_tag = {}
    for ref, c in sorted(comps.items()):
        tag = tag_of.get(c["tstamp"])
        if not tag:
            raise SystemExit(f"Kein Tag für {ref} ({c['tstamp']})")
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        if tag in HAND_SOLDERED:   # nicht in Stückliste/Bestückungsliste für JLCPCB
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        for fname, fval in c["fields"].items():
            fp.SetProperty(fname, fval)      # z. B. LCSC für die JLCPCB-Stückliste
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp']}"))
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        by_tag[tag] = fp

    for tag, (x, y, rot) in PLACE.items():
        fp = by_tag[tag]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)

    placed = set(PLACE)
    for tags, regions in GROUPS:
        fps = [by_tag[t] for t in tags if t in by_tag]
        placed |= set(tags)
        left = pack(board, fps, regions)
        if left:
            raise SystemExit("Kein Platz für: " + ", ".join(f.GetReference() for f in left))
    missing = set(by_tag) - placed
    if missing:
        raise SystemExit(f"Ohne Position: {sorted(missing)}")

    add_outline(board, OUTLINE)

    for name, poly in MAINS_TRACKS:
        for a, b in zip(poly, poly[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(1.0))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(nets[name])
            t.SetLocked(True)
            board.Add(t)

    for name, poly in SHT_TRACKS:
        for a, b in zip(poly, poly[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(0.2))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(nets[name])
            t.SetLocked(True)
            board.Add(t)

    for name, layer, width, poly in LV_TRACKS:
        for a, b in zip(poly, poly[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(width))
            t.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
            t.SetNet(nets[name])
            t.SetLocked(True)
            board.Add(t)
    for name, x, y in LV_VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(nets[name])
        v.SetLocked(True)
        board.Add(v)

    # Kein Kupfer unter dem SHT41 (Datenblatt) – Sperrfläche beidseitig
    ko = pcbnew.ZONE(board)
    ko.SetIsRuleArea(True)
    ko.SetDoNotAllowCopperPour(True)
    ko.SetDoNotAllowTracks(False)
    ko.SetDoNotAllowVias(True)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    ko.SetLayerSet(ls)
    ko.SetDoNotAllowPads(False)
    ko.SetDoNotAllowFootprints(False)
    ol = ko.Outline()
    ol.NewOutline()
    for x, y in ((8.6, 50.6), (11.9, 50.6), (11.9, 53.9), (8.6, 53.9)):
        ol.Append(mm(OX + x), mm(OY + y))
    ko.SetZoneName("SHT41-frei")
    board.Add(ko)

    # Text auf der Unterseite
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText("badheizkoerper-ir  SE420")
    txt.SetLayer(pcbnew.B_SilkS)
    txt.SetMirrored(True)
    txt.SetPosition(pt(-4.0, 18.0))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    board.Add(txt)

    board.Save(str(out))
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
