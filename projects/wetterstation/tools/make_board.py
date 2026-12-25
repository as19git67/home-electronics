"""
Erzeugt die Hauptplatine kicad/wetterstation.kicad_pcb als Startpunkt fürs
Layout: Kontur für das Hutschienengehäuse Camdenboss CNMB/6/2 (Platinenebene A
103 × 86,5 mm), Befestigungslöcher,
alle Bauteile platziert. Danach routet Freerouting (siehe route_board.sh) und
finish_board.py legt die GND-Flächen an.

Ab hier wird das Board in KiCad weiterbearbeitet – das Skript überschreibt eine
vorhandene Datei nur mit --force.

Läuft mit dem Python von KiCad (Modul pcbnew), getestet mit KiCad 10:
    python3 tools/make_board.py kicad/wetterstation.net [--force]
Die Netzliste vorher erzeugen:
    kicad-cli sch export netlist -o kicad/wetterstation.net kicad/wetterstation.kicad_sch

Koordinaten: mm, Ursprung = Platinenmitte, +y nach unten (KiCad).
Oben (−y) liegen die Stecker (Molex Micro-Fit 3.0) für die Sensoren, unten (+y)
die Einspeisung (5 V bzw. 24 V) und die Stecker der Bewässerung, rechts die
ESP32-Modul (WROOM-32UE, U.FL-Buchse zur Kante). Bestückungsvarianten (DNP) kommen aus der Netzliste.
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
PROJECT = "wetterstation"
FP_SYS = Path(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
OX, OY = 100.0, 100.0          # Platinenmitte auf dem Blatt

# Gehäuse Camdenboss CNMB/6/2 (Zeichnung CNMB-6-2, Links in docs/gehaeuse-cnmb6.md):
# unterste Platinenebene A 103 × 86,5 mm (103 mm entlang der Hutschiene), Dome
# 5 mm hoch. Die Platine bleibt 98 mm lang und nutzt quer 86 mm, damit die
# Micro-Fit-Buchsen ganz außen in den Klemmenkammern sitzen. Ecken 2 mm Radius.
BOARD_W, BOARD_H, CORNER_R = 98.0, 86.0, 2.0

# Klemmenkammern an beiden Längsseiten: Innenwand bei ±31 mm (62 mm breit),
# Außenwand ±43,5…45 mm mit zwei Seitenfenstern je Seite (ca. 3,8…46,5 mm von
# der Mitte), dazwischen der Mittelsteg (|x| < 3,8 mm). Die Fenster werden von
# den Terminal Covers CNMB/3/TGS verdeckt und für die Stecker ausgeklinkt.
# Die gesteckte Buchse 43025 muss ganz durch ein Fenster passen.

# --------------------------------------------------------------------------
# Feste Positionen: tag -> (x, y, Drehung in Grad)  (Footprint-Ursprung = Pin 1)
# Molex Micro-Fit 3.0 rechtwinklig: bei 0° zeigt die Steckseite nach −y. Die
# Vorderkante des Steckers steht 1,3 mm über die Platinenkante (bis ±44,3 mm,
# also in die Ebene der Außenwand): Nur so bleibt die hintere Pinreihe
# (Padrand bei ±31,6 mm) vor der Innenwand der Klemmenkammer (±31 mm).
# --------------------------------------------------------------------------
MF_OVERHANG = 1.3
MF_Y = -BOARD_H / 2 - MF_OVERHANG + 8.92   # Pin-1-Reihe der oberen Stecker
ZLED_X0, ZLED_PITCH, ZLED_Y = -29.5, 4.5, -15.5   # Zustands-LEDs (Lichtleiter)
PLACE = {
    "j_wk":   (-38.3, MF_Y, 0),       # Windkopf, I²C B (2x2), Platz für Loch H3
    "j_wind": (-27.0, MF_Y, 0),       # Windmesser (2x1)
    "j_rain": (-18.6, MF_Y, 0),       # Regenwippe (2x1)
    "j_th":   (-10.2, MF_Y, 0),       # Sensorkopf, I²C A (2x2), links vom Mittelsteg
    "j_smt":  (17.0, MF_Y, 0),        # SMT50 (1x4, einreihig: nicht mit 2x2 verwechselbar)
    "j_gnss": (34.5, MF_Y, 0),        # GNSS-Basis F9P, UART2 (2x3, nur Wetterstation)
    "j_420":  (8.5, MF_Y, 0),         # Bewässerung: 4–20 mA (2x1), rechts vom Mittelsteg
    "j_dc":   (-40.0, -MF_Y, 180),    # 5 V / 24 V vom Hutschienen-Netzteil, Steckseite unten
    # Bewässerung unten, Steckseite unten (bei 180° liegt Pin 1 rechts)
    # J13, J10, J16 dicht an dicht (Courtyards berühren sich fast), damit J16
    # noch links vom Mittelsteg ins Fenster passt
    "j_ow":   (-29.05, -MF_Y, 180),   # 1-Wire (2x2)
    "j_rel":  (-14.85, -MF_Y, 180),   # Relais (2x3)
    "j_out2": (-6.65, -MF_Y, 180),    # Ausgang 2 24 V (2x1), links vom Mittelsteg
    "j_out1": (7.0, -MF_Y, 180),      # Ausgang 1 24 V (2x1), rechts vom Mittelsteg
    "j_trafo": (21.3, -MF_Y, 180),    # Trafo 24 V AC (1x3, Mitte frei: nicht verwechselbar)
    "j_ac":   (38.6, -MF_Y, 180),     # Ventile 24 V AC mit Rückleiter (2x4)
    "esp":    (32.6, 8.0, 270),       # WROOM-32UE, U.FL-Buchse nach rechts
    "j_prog": (23.0, 24.5, 90),       # Programmierleiste waagerecht über J14 (FT232 1:1)
    "j_boot": (46.3, 32.0, 0),        # 5V / frei / GND / IO0, senkrecht am rechten Rand
    # Bewässerung: Buck 24 V -> 5 V links, Beschaltung als fester Baustein nach
    # Datenblatt Abb. 15 (buck_block.py); bei 180° zeigt VOUT zum 3,3-V-Regler
    "buck":   (-39.2, 6.3, 180),
    # Zustands-LEDs (Bewässerung) in einer Reihe, Raster 4,5 mm, für Lichtleiter
    # durch den Deckel: DC, AC1–AC4, Trafo, DC2 (links nach rechts); Bohrschablone
    # in docs/bohrschablone-leds.md. Widerstände je LED direkt darunter.
    **{f"zled{i}": (ZLED_X0 + ZLED_PITCH * (i - 1), ZLED_Y, 90) for i in range(1, 8)},
    **{f"r_zled{i}": (ZLED_X0 + ZLED_PITCH * (i - 1), ZLED_Y + 3.6, 90) for i in range(1, 8)},
    # Schraubdome CNMB/6: zwei Dome diagonal, 85 mm (entlang der Schiene) ×
    # 50 mm auseinander, symmetrisch zur Gehäusemitte -> ±42,5 / ±25 mm.
    # Beide Diagonalen gebohrt, es werden nur zwei Löcher benutzt. Bohrung
    # 3,7 mm für die Bodenschraube No.6 × 1/4" (ca. 3,5 mm).
    "hole1":  (-42.5, 25.0, 0),
    "hole2":  (42.5, -25.0, 0),
    "hole3":  (-42.5, -25.0, 0),
    "hole4":  (42.5, 25.0, 0),
}

# Kleinteile werden in diese Bereiche gepackt (x0, y0, x1, y1), der Reihe nach
GROUPS = [
    # Windkopf-Bus B (unter J8)
    # (links bleibt Platz für das Loch H3)
    (["ptc_wk", "esd_wk", "r_sda_b", "r_scl_b"], [(-38.2, -25.5, -31.2, -10.5)]),
    # Reed-Eingänge (unter Windmesser/Regenwippe)
    (["esd_reed", "schmitt", "c_schmitt", "r_pu_wind", "r_s_wind", "c_wind",
      "r_pu_rain", "r_s_rain", "c_rain"],
     [(-31.0, -25.5, -10.0, -18.5)]),
    # Bus A, BMP390 (weit weg von Regler und ESP32), Sensorkopf
    (["esd_th", "r_sda_a", "r_scl_a", "fb_3v3s", "c_3v3s", "bmp", "c_bmp", "c_bmp_io"],
     [(-8.0, -25.5, 10.0, -16.0)]),
    # ADS1115, SMT50
    (["ptc_smt", "esd_smt", "ads", "c_ads", "r_ain0", "c_ain0", "r_ain1", "c_ain1",
      "r_vmon_hi", "r_vmon_lo", "c_vmon"],
     [(13.0, -25.5, 38.0, -12.0)]),
    # GNSS-Basis (rechts neben J7, über dem ESP32-Modul)
    (["ptc_gnss", "esd_gnss", "r_gnss_rx"], [(39.0, -21.0, 48.0, -10.5)]),
    # ESP32: VDD/EN-Pins liegen oben rechts am Modul
    (["c_esp_vdd", "c_esp_bulk", "r_en", "c_en"], [(26.0, -9.0, 41.0, -2.6)]),
    (["r_io0", "led", "r_led"], [(16.0, 19.5, 37.5, 24.0)]),   # rechts Loch H4
    # Einspeisung und 3,3-V-Regler unten links (über den unteren Steckern)
    (["f_in", "tvs_in", "d_rev", "c_vin", "r_bypass", "ldo_3v3", "c_5v_bulk", "c_5v_hf",
      "c_ldo_in", "c_ldo_out"],
     [(-33.0, 9.0, -6.0, 26.0)]),
    # Relaistreiber und 1-Wire in der Mitte
    (["uln", "r_ow", "ptc_ow", "esd_ow"], [(-33.0, -9.0, -8.0, 7.0)]),
    # Ausgang 24 V (über J11, links vom Programmieranschluss)
    (["drv_out1", "c_drv_out1", "r_pd_out1", "r_g_out1", "r_gs_out1",
      "q_out1", "d_out1"],
     [(-5.0, 11.0, 21.0, 26.0)]),
    # Ausgang 2 (über J16 und J10)
    (["drv_out2", "c_drv_out2", "r_pd_out2", "r_g_out2", "r_gs_out2",
      "q_out2", "d_out2"],
     [(-18.3, 19.5, 3.0, 29.5)]),
    # Ventile 24 V AC (Photorelais) in der Mitte über den Ausgängen
    (["f_ac", "ssr1", "ssr2", "ssr3", "ssr4", "tvs_ac1", "tvs_ac2", "tvs_ac3", "tvs_ac4",
      "r_ssr1", "r_ssr2", "r_ssr3", "r_ssr4"],
     [(-8.0, -1.5, 21.0, 10.5), (-33.0, 2.5, -9.0, 8.7)]),
    # Einzelsicherungen der Ventile (0,5 A) über J11/J15, nahe der Phase vom Trafo
    (["f_ac1", "f_ac2", "f_ac3", "f_ac4"], [(3.0, 19.5, 15.5, 26.5)]),
    # 4–20 mA (unter J12)
    (["ptc_420", "r_shunt", "tvs_420", "r_ain3", "c_ain3"], [(-6.0, -9.8, 18.0, -2.0)]),
]

# Vorverlegte GND-Anbindungen (gesperrt): (tag, Pad, dx, dy) -> kurze Leitung
# vom Pad nach außen und Via zur GND-Fläche der Unterseite. Freerouting lässt
# sonst beim BMP390 (LGA, 0,5 mm Raster) ein VSS-Pad offen.
GND_VIAS = [("bmp", "3", -0.9, 0.0)]

# GND-Flächen auf beiden Lagen: ganze Platine, 0,5 mm vom Rand
ZONE_INSET = 0.5

# Breitere Leitungen für die Versorgung (Freerouting übernimmt die Netzklasse)
# +5V und +3V3 0,5 mm (Espressif: Versorgung des Moduls mind. 20 mil). Die
# Bausteine mit 0,5-/0,65-mm-Raster (BMP390, ADS1115, 74LVC2G17) hängen an
# +3V3_S hinter einer Ferritperle und werden mit 0,25 mm angeschlossen.
POWER_NETS = ["+5V", "+3V3", "/BUCK_SW", "/VAC1", "/VAC2", "/VAC3", "/VAC4",
              "/VENTIL1", "/VENTIL2", "/VENTIL3", "/VENTIL4"]
POWER_WIDTH = 0.5
# Lastpfad der Bewässerung (24 V bis 3 A an J1, je Ausgang bis 1,5 A): 0,8 mm
# (passt noch an die SOT-23-6-Pins des Buck-Wandlers, Raster 0,95 mm)
# Gemeinsamer Pfad der Ventile 24 V AC (alle vier gleichzeitig bis gut 2 A): 0,8 mm
LOAD_NETS = ["Net-(J1-Pin_1)", "Net-(D1-A1)", "/VIN", "/AUSGANG1", "/AUSGANG2", "/VAC_IN", "/VAC", "/VAC_RET"]
LOAD_WIDTH = 0.8
SIGNAL_WIDTH = 0.25


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def sym_uuid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(["sym", PROJECT, tag])))


def layout_tags():
    src = (ROOT / "wetterstation.py").read_text()
    block = src[src.index("MAIN_LAYOUT = {"):src.index("MAIN_NOTES = [")]
    return re.findall(r'^\s*"(\w+)":\s*g\(', block, re.M)


def parse_netlist(path):
    data = sexpdata.loads(Path(path).read_text())
    S = lambda x: x.value() if isinstance(x, sexpdata.Symbol) else x  # noqa: E731
    kid = lambda n, name: next((c for c in n if isinstance(c, list) and S(c[0]) == name), None)  # noqa: E731
    comps, nets = {}, {}

    def variants(c):
        out = {}
        for v in (kid(c, "variants") or [])[1:]:
            name = kid(v, "name")[1]
            d = out.setdefault(name, {})
            for pr in v[1:]:
                if isinstance(pr, list) and S(pr[0]) == "property" and kid(pr, "name")[1] == "dnp":
                    d["dnp"] = kid(pr, "value")[1] not in ("0", "no")
            for f in (kid(v, "fields") or [])[1:]:
                d[kid(f, "name")[1]] = f[2]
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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    out = Path(args[1]) if len(args) > 1 else KICAD / f"{PROJECT}.kicad_pcb"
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
        tag = tag_of.get(c["tstamp"].strip("/"))
        if not tag:
            raise SystemExit(f"Kein Tag für {ref} ({c['tstamp']})")
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)          # z. B. LCSC für die JLCPCB-Stückliste
            fp.GetField(fname).SetVisible(False)
        set_hand(fp, c["hand"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        # Bestückungsvarianten (KiCad 10): Standard = Wetterstation
        fp.SetDNP(c["dnp"])
        for vname, diff in sorted(c["variants"].items()):
            if not board.HasVariant(vname):
                board.AddVariant(vname)
            v = fp.AddVariant(vname)
            # Varianten führen die Attribute selbst: Handlötteile auch hier
            v.SetExcludedFromBOM(c["hand"])
            v.SetExcludedFromPosFiles(c["hand"])
            if "dnp" in diff:
                v.SetDNP(diff["dnp"])
            for fname, fval in diff.items():
                if fname != "dnp":
                    v.SetFieldValue(fname, fval)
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

    import buck_block
    from layout_block import apply
    parts = {t: by_tag[t] for t in buck_block.PARTS}
    apply(board, by_tag["buck"], parts, buck_block.SPEC)

    placed = set(PLACE) | set(parts)
    for tags, regions in GROUPS:
        fps = [by_tag[t] for t in tags]
        placed |= set(tags)
        left = pack(fps, regions)
        if left:
            raise SystemExit("Kein Platz für: " + ", ".join(f.GetReference() for f in left))
    missing = set(by_tag) - placed
    if missing:
        raise SystemExit(f"Ohne Position: {sorted(missing)}")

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

    # Text auf der Unterseite
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText("Wetterstation / Bewässerung Hauptplatine")
    txt.SetLayer(pcbnew.B_SilkS)
    txt.SetMirrored(True)
    txt.SetPosition(pt(-20.0, 0.0))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5)))
    board.Add(txt)

    board.Save(str(out))
    write_netclasses()
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
