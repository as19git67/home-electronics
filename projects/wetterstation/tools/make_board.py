"""
Erzeugt die Hauptplatine kicad/wetterstation.kicad_pcb als Startpunkt fürs
Layout: Kontur 86,5 × 50 mm für das Hutschienengehäuse Camdenboss CNMB/3
(Platine A auf dem Boden), vier Befestigungslöcher, alle Bauteile platziert.
Danach routet Freerouting (siehe route_board.sh) und finish_board.py legt die
GND-Flächen an. make_erweiterung.py benutzt dieselben Funktionen für die
Bewässerungsplatine und stellt dazu die Tabellen in configure() um.

Ab hier wird das Board in KiCad weiterbearbeitet – das Skript überschreibt eine
vorhandene Datei nur mit --force.

Läuft mit dem Python von KiCad (Modul pcbnew), getestet mit KiCad 10:
    python3 tools/make_board.py kicad/wetterstation.net [--force]
Die Netzliste vorher erzeugen:
    kicad-cli sch export netlist -o kicad/wetterstation.net kicad/wetterstation.kicad_sch

Koordinaten: mm, Ursprung = Platinenmitte, +y nach unten (KiCad), x quer zur
Hutschiene. Links liegen die Stecker (Molex Micro-Fit 3.0) der 3,3-V-Sensoren,
rechts SMT50, J9 (GNSS bzw. Bewässerungsplatine) und 5 V. Das ESP32-Modul
(WROOM-32UE) sitzt oben in der Mitte, die U.FL-Buchse zur Kante.
"""
import os
import sys
import uuid
from pathlib import Path

import pcbnew
import sexpdata

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "kicad"
LIB = ROOT.parent.parent / "lib" / "kicad"   # gemeinsame Footprints
PROJECT = "wetterstation"
FP_SYS = Path(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
OX, OY = 100.0, 100.0          # Platinenmitte auf dem Blatt

# Camdenboss CNMB/3: Platine A 86,5 × 50 mm (Zeichnung CNMB-3-2, Link in
# docs/gehaeuse-cnmb.md). Zwei Schraubdome diagonal, 50 mm längs × 32,4 mm quer;
# gebohrt sind beide Diagonalen, es werden nur zwei Löcher benutzt. Bohrung
# 3,7 mm für die Bodenschraube No.6 × 1/4" (ca. 3,5 mm).
BOARD_W, BOARD_H, CORNER_R = 86.5, 50.0, 1.0
HOLE_X, HOLE_Y = 25.0, 16.2

# --------------------------------------------------------------------------
# Feste Positionen: tag -> (x, y, Drehung in Grad)  (Footprint-Ursprung = Pin 1)
# Molex Micro-Fit 3.0 rechtwinklig: bei 90° zeigt die Steckseite nach links, bei
# 270° nach rechts. Die Vorderkante der Buchse ist bündig mit der Platinenkante:
# Die Haube wird von oben aufgesetzt, ihre Wand (Innenseite ±43,66 mm) muss an
# den Buchsen vorbei. Alle Buchsen einer Seite liegen in einem Fenster von
# etwa 45,8 mm (|y| < 22,9 mm, siehe docs/gehaeuse-cnmb.md).
# --------------------------------------------------------------------------
MF_OVERHANG = 0.0
MF_X = BOARD_W / 2 + MF_OVERHANG - 8.92      # Pin-1-Reihe
PLACE = {
    # links: 3,3-V-Sensoren
    "j_wk":   (-MF_X, -12.45, 90),    # Windkopf, I²C B (2x2) bzw. 1-Wire
    "j_wind": (-MF_X, -4.16, 90),     # Windmesser (2x1)
    "j_rain": (-MF_X, 4.13, 90),      # Regenwippe (2x1)
    "j_th":   (-MF_X, 15.42, 90),     # Sensorkopf, I²C A (2x2)
    # rechts
    "j_smt":  (MF_X, -17.1, 270),     # SMT50 (1x4, einreihig: nicht mit 2x2 verwechselbar)
    "j_gnss": (MF_X, -0.05, 270),     # GNSS-Basis bzw. Bewässerungsplatine (2x3)
    "j_dc":   (MF_X, 14.0, 270),      # 5 V vom Hutschienen-Netzteil (1x2)
    "esp":    (0.0, -14.4, 0),        # WROOM-32UE, U.FL-Buchse nach oben
    "j_prog": (-14.0, 20.0, 90),      # Programmierleiste (FT232 1:1)
    "j_boot": (4.6, 20.0, 90),        # 5V / frei / GND / IO0
    # Regler links neben Pin 2 (3V3) des Moduls, dazwischen der 22-µF-Kondensator
    "ldo_3v3": (-16.4, -18.6, 180),
    "c_esp_bulk": (-10.85, -22.45, 90),
    "c_esp_vdd": (-14.0, -23.4, 180),
    "r_en":   (-11.1, -18.4, 90),
    "c_en":   (-11.1, -14.9, 90),
    "c_ldo_out": (-17.8, -23.3, 180),
    "c_ldo_in": (-14.6, -13.8, 180),
    # BMP388 weit weg von ESP32 und Regler
    "bmp":    (-27.5, 22.6, 0),
    "hole1":  (-HOLE_X, -HOLE_Y, 0),
    "hole2":  (HOLE_X, HOLE_Y, 0),
    "hole3":  (HOLE_X, -HOLE_Y, 0),
    "hole4":  (-HOLE_X, HOLE_Y, 0),
}

# Beschriftung der Buchsen im Bestückungsdruck: tag -> (Bedeutung, x, y,
# Ausrichtung). Davor kommt die Referenz; place_refs.py setzt sie dann nicht noch
# einmal. Die Texte stehen auf Höhe der Buchse direkt hinter ihr, zwischen
# Buchse und Kleinteilen, damit die Zuordnung klar ist.
BUCHSEN = {
    "j_wk":   ("\nWindkopf I²C\noder 1-Wire", -30.1, -11.0, "links"),
    "j_wind": (" Wind\nReed 3,3 V", -30.1, -4.16, "links"),
    "j_rain": (" Regen\nReed 3,3 V", -30.1, 4.13, "links"),
    "j_th":   (" Klima\nI²C 3,3 V", -30.1, 11.6, "links"),
    "j_smt":  (" SMT50\nBodenfeuchte\nanalog", 32.7, -10.2, "rechts"),
    "j_gnss": (" 5 V\nGNSS oder\nBewässerung", 29.7, 6.4, "rechts"),
    "j_dc":   ("\n5 V DC\nnie 24 V", 32.7, 17.0, "rechts"),
    "j_prog": (" Programmieren (UART)", -7.65, 23.0, "mitte"),
    "j_boot": (" Boot / 5 V", 8.4, 23.0, "mitte"),
}

# Kleinteile werden in diese Bereiche gepackt (x0, y0, x1, y1), der Reihe nach
GROUPS = [
    # Windkopf-Bus B (rechts neben J8)
    (["ptc_wk", "esd_wk", "r_sda_b", "r_scl_b"], [(-20.5, -12.0, -10.2, -5.5)]),
    # Reed-Eingänge (neben Windmesser/Regenwippe)
    (["esd_reed", "schmitt", "c_schmitt", "r_pu_wind", "r_s_wind", "c_wind",
      "r_pu_rain", "r_s_rain", "c_rain"],
     [(-20.5, -4.0, -0.7, 3.8)]),
    # Bus A und Sensorkopf, BMP388
    (["esd_th", "r_sda_a", "r_scl_a", "fb_3v3s", "c_3v3s"], [(-20.5, 5.0, -6.0, 13.0)]),
    (["c_bmp", "c_bmp_io"], [(-25.0, 20.55, -21.0, 24.6)]),
    # SMT50, ADS1115 (neben J7)
    (["esd_smt"], [(29.05, -19.0, 32.65, -5.0)]),
    (["ads", "c_ads", "r_ain0", "c_ain0", "r_ain1", "c_ain1",
      "r_vmon_hi", "r_vmon_lo", "c_vmon", "ptc_smt"], [(11.0, -23.5, 21.0, -5.0)]),
    # GNSS-Basis / Bewässerungsplatine (neben J9)
    (["ptc_gnss", "esd_gnss", "r_gnss_rx", "r_wd"], [(20.5, -4.0, 29.7, 3.6)]),
    # ESP32: VDD/EN-Pins liegen oben links am Modul
    (["r_io0", "led", "r_led"], [(5.0, -2.8, 19.0, 1.0)]),
    # Einspeisung und 3,3-V-Regler
    (["f_in"], [(27.85, 11.0, 32.65, 13.6)]),
    (["d_rev", "tvs_in"], [(4.0, 5.0, 21.8, 10.2)]),
    (["c_5v_bulk", "c_5v_hf"], [(5.0, 11.0, 18.0, 16.0)]),
]

# Vorverlegte GND-Anbindungen (gesperrt): (tag, Pad, dx, dy) -> kurze Leitung
# vom Pad nach außen und Via zur GND-Fläche der Unterseite. Freerouting lässt
# sonst beim BMP390 (LGA, 0,5 mm Raster) ein VSS-Pad offen.
GND_VIAS = [("bmp", "3", -0.9, 0.0)]
# Vorverlegte Leitungen auf der Oberseite (gesperrt): (Netz, Breite, Punkte)
LEITUNGEN = []
BUCK = False                   # Wandler-Baustein aus buck_block.py (tag "buck")
# Kupferflächen auf der Oberseite an Dioden-Pads, siehe finish_board.py
# (hier: 3,3 V vom Regler zum Modul)
KUEHLFLAECHEN = {"U1": [("3", -1.0, -1.6, 5.3, 0.9)]}
# Text auf der Unterseite: (Text, x, y, Größe)
TEXTE = [("Wetterstation / Bewässerung Hauptplatine", 0.0, 6.0, 1.2)]

# GND-Flächen auf beiden Lagen: ganze Platine, 0,5 mm vom Rand
ZONE_INSET = 0.5

# Breitere Leitungen für die Versorgung (Freerouting übernimmt die Netzklasse)
# +5V 0,5 mm. +3V3 zum Modul führt die Fläche aus KUEHLFLAECHEN (Espressif: mind.
# 20 mil), der Rest von +3V3 braucht nur wenige mA. Die
# Bausteine mit 0,5-/0,65-mm-Raster (BMP390, ADS1115, 74LVC2G17) hängen an
# +3V3_S hinter einer Ferritperle und werden mit 0,25 mm angeschlossen.
POWER_NETS = ["+5V", "/V_IN", "Net-(D1-A1)"]
POWER_WIDTH = 0.5
LOAD_NETS = []
LOAD_WIDTH = 0.8
SIGNAL_WIDTH = 0.25


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def sym_uuid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(["sym", PROJECT, tag])))


def parse_netlist(path):
    data = sexpdata.loads(Path(path).read_text())
    S = lambda x: x.value() if isinstance(x, sexpdata.Symbol) else x  # noqa: E731
    kid = lambda n, name: next((c for c in n if isinstance(c, list) and S(c[0]) == name), None)  # noqa: E731
    comps, nets = {}, {}

    def variants(c):                        # für make_sensorkopf.py
        out = {}
        for v in (kid(c, "variants") or [])[1:]:
            d = out.setdefault(kid(v, "name")[1], {})
            for pr in v[1:]:
                if isinstance(pr, list) and S(pr[0]) == "property" and kid(pr, "name")[1] == "dnp":
                    d["dnp"] = kid(pr, "value")[1] not in ("0", "no")
        return out

    for c in kid(data, "components")[1:]:
        ref = kid(c, "ref")[1]
        comps[ref] = {
            "value": kid(c, "value")[1],
            "footprint": kid(c, "footprint")[1] if kid(c, "footprint") else "",
            "tstamp": kid(c, "tstamps")[1] if kid(c, "tstamps") else kid(c, "tstamp")[1],
            "fields": {S(f[1][1]): f[2] for f in (kid(c, "fields") or [])[1:]
                       if isinstance(f, list) and S(f[0]) == "field" and len(f) > 2
                       and S(f[1][1]) == "LCSC"},
            "dnp": any(isinstance(x, list) and S(x[0]) == "property" and kid(x, "name")[1] == "dnp"
                       for x in c),
            "variants": variants(c),
            "hand": any(isinstance(x, list) and S(x[0]) == "property" and kid(x, "name")[1] == "exclude_from_bom"
                        for x in c),
        }
    for n in kid(data, "nets")[1:]:
        name = kid(n, "name")[1]
        for node in n:
            if isinstance(node, list) and S(node[0]) == "node":
                nets[(kid(node, "ref")[1], kid(node, "pin")[1])] = name
    return comps, nets


def set_hand(fp, hand):
    """Handlötteile (Durchsteckteile, Löcher) aus Stückliste und Positionsdateien
    nehmen; sonst beides wie im Schaltplan freigeben (sonst DRC-Warnung)."""
    flags = pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
    fp.SetAttributes(fp.GetAttributes() | flags if hand else fp.GetAttributes() & ~flags)


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    libdir = LIB / f"{lib}.pretty" if lib == "esp-hardware" else FP_SYS / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(libdir), name)
    if fp is None:
        raise SystemExit(f"Footprint nicht gefunden: {fpid} ({libdir})")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def outline_points(inset=0.0):
    """Rechteck mit abgerundeten Ecken als Polygon (für Zonen)."""
    import math
    w, h, r = BOARD_W / 2 - inset, BOARD_H / 2 - inset, max(CORNER_R - inset, 0.1)
    pts = []
    for cx, cy, a0 in ((w - r, -h + r, -90), (w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180)):
        for k in range(7):
            a = math.radians(a0 + k * 15)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


EDGE_KEEPOUT = 0.6   # Sperrstreifen für Leiterbahnen entlang der Kante (mm)


def add_edge_keepouts(board):
    """Sperrstreifen für Leiterbahnen und Vias entlang der Platinenkante:
    Freerouting hält sonst nur seinen eigenen Abstand zur Kontur ein und legt
    Bahnen näher als die 0,5 mm Randabstand des DRC (Kupferflächen und Pads
    bleiben erlaubt)."""
    w, h, k = BOARD_W / 2, BOARD_H / 2, EDGE_KEEPOUT
    for x0, y0, x1, y1 in ((-w, -h, w, -h + k), (-w, h - k, w, h),
                           (-w, -h, -w + k, h), (w - k, -h, w, h)):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetLayerSet(pcbnew.LSET.AllCuMask(2))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            p = pt(x, y)
            ol.Append(p.x, p.y)
        board.Add(z)


def add_outline(board):
    w, h, r = BOARD_W / 2, BOARD_H / 2, CORNER_R
    lines = [((-w + r, -h), (w - r, -h)), ((w, -h + r), (w, h - r)),
             ((w - r, h), (-w + r, h)), ((-w, h - r), (-w, -h + r))]
    for a, b in lines:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pt(*a))
        seg.SetEnd(pt(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)
    for cx, cy, sx, sy in ((w - r, -h + r, w - r, -h), (w - r, h - r, w, h - r),
                           (-w + r, h - r, -w + r, h), (-w + r, -h + r, -w, -h + r)):
        arc = pcbnew.PCB_SHAPE(board)
        arc.SetShape(pcbnew.SHAPE_T_ARC)
        arc.SetCenter(pt(cx, cy))
        arc.SetStart(pt(sx, sy))
        arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        arc.SetLayer(pcbnew.Edge_Cuts)
        arc.SetWidth(mm(0.1))
        board.Add(arc)


def courtyard(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    return cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)


def pack(fps, regions, gap=0.8):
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


def write_netclasses():
    """Netzklassen in die .kicad_pro schreiben (KiCad liest sie beim Laden des
    Boards, der DSN-Export für Freerouting übernimmt sie)."""
    import json
    pro = KICAD / f"{PROJECT}.kicad_pro"
    data = json.loads(pro.read_text())

    def cls(name, width, via, drill, prio):
        return {"name": name, "clearance": 0.2, "track_width": width,
                "via_diameter": via, "via_drill": drill,
                "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "priority": prio}
    data["net_settings"] = {
        "classes": [cls("Default", SIGNAL_WIDTH, 0.6, 0.3, 2147483647),
                    cls("Versorgung", POWER_WIDTH, 0.8, 0.4, 1),
                    cls("Last", LOAD_WIDTH, 1.0, 0.5, 0)],
        "meta": {"version": 4},
        "netclass_patterns": [{"netclass": "Versorgung", "pattern": n} for n in POWER_NETS]
                             + [{"netclass": "Last", "pattern": n} for n in LOAD_NETS],
    }
    pro.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def add_buchsen(board, refs):
    """Referenz und Bedeutung der Buchsen auf F.SilkS (refs: tag -> Referenz)."""
    align = {"links": pcbnew.GR_TEXT_H_ALIGN_LEFT, "mitte": pcbnew.GR_TEXT_H_ALIGN_CENTER,
             "rechts": pcbnew.GR_TEXT_H_ALIGN_RIGHT}
    for tag, (text, x, y, wo) in BUCHSEN.items():
        t = pcbnew.PCB_TEXT(board)
        t.SetText(refs[tag] + text)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetHorizJustify(align[wo])
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(pt(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        t.SetTextThickness(mm(0.15))
        board.Add(t)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    out = Path(args[1]) if len(args) > 1 else KICAD / f"{PROJECT}.kicad_pcb"
    if out.exists() and not force:
        raise SystemExit(f"{out} existiert schon – wird nicht überschrieben (--force).")
    comps, pin_net = parse_netlist(args[0] if args else KICAD / f"{PROJECT}.net")

    parts = {}
    if BUCK:
        import buck_block
        parts = buck_block.PARTS
    tags = [*PLACE, *parts, *(t for group, _ in GROUPS for t in group)]
    tag_of = {sym_uuid(t): t for t in tags}
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    by_tag = {}
    for ref, c in sorted(comps.items()):
        tag = tag_of.get(c["tstamp"].strip("/"))
        if not tag:
            raise SystemExit(f"Keine Position für {ref} ({c['value']})")
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)          # z. B. LCSC für die JLCPCB-Stückliste
            fp.GetField(fname).SetVisible(False)
        set_hand(fp, c["hand"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        fp.SetDNP(c["dnp"])
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        by_tag[tag] = fp
    if set(tags) - set(by_tag):
        raise SystemExit(f"Nicht in der Netzliste: {sorted(set(tags) - set(by_tag))}")

    for tag, (x, y, rot) in PLACE.items():
        fp = by_tag[tag]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)

    if BUCK:
        from layout_block import apply
        apply(board, by_tag["buck"], {t: by_tag[t] for t in parts}, buck_block.SPEC)

    for group, regions in GROUPS:
        left = pack([by_tag[t] for t in group], regions)
        if left:
            raise SystemExit("Kein Platz für: " + ", ".join(f.GetReference() for f in left))

    add_outline(board)
    add_edge_keepouts(board)

    gnd = nets["GND"]
    for tag, padnum, dx, dy in GND_VIAS:
        pad = next(p for p in by_tag[tag].Pads() if p.GetNumber() == padnum)
        a = pad.GetPosition()
        b = pcbnew.VECTOR2I(a.x + mm(dx), a.y + mm(dy))
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(a)
        t.SetEnd(b)
        t.SetWidth(mm(0.25))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(gnd)
        t.SetLocked(True)
        board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(b)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(gnd)
        v.SetLocked(True)
        board.Add(v)

    for name, width, pts in LEITUNGEN:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(*a))
            t.SetEnd(pt(*b))
            t.SetWidth(mm(width))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(nets[name])
            t.SetLocked(True)
            board.Add(t)

    add_buchsen(board, {t: by_tag[t].GetReference() for t in BUCHSEN})

    for text, x, y, size in TEXTE:
        txt = pcbnew.PCB_TEXT(board)
        txt.SetText(text)
        txt.SetLayer(pcbnew.B_SilkS)
        txt.SetMirrored(True)
        txt.SetPosition(pt(x, y))
        txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        txt.SetTextThickness(mm(size * 0.15))
        board.Add(txt)

    board.Save(str(out))
    write_netclasses()
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
