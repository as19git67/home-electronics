"""
Erzeugt die Nav-Platine kicad/navplatine.kicad_pcb (4 Lagen) aus der Netzliste:
Kontur, alle Bauteile an festen Positionen, GND-Fläche auf In1,
GND-Vias im Massefeld unter dem ZED-F9P (gesperrt). Danach routet Freerouting
(siehe tools/route_nav.sh), finish_nav_board.py füllt die Flächen.

Läuft mit dem Python von KiCad (Modul pcbnew), getestet mit KiCad 10:
    python3 tools/make_nav_board.py kicad/navplatine.net [--force]

Koordinaten: mm, Ursprung = Platinenmitte, +y nach unten (KiCad).
Platine 74 x 38,5 mm mit Nase, Umriss wie die Service-Platine im Mäher
(„Loop Sensor Board“ mit USB-Buchse), die in einer Führung steckt: beide
Längsseiten 3,5 mm tief in der Nut, dort keine Bauteile. Ansicht Bauteilseite:
links die Schmalseite mit der Nase (unten) und dem Hall-Schalter (oben, an der
Stelle des Originalsensors, unter dem Magneten der Haube), rechts die
Schmalseite mit der USB-C-Buchse an der Stelle der alten USB-Buchse
(Gummipfropfen im Boden). Dazwischen F9P mit U.FL-Antennenbuchse, stehender
Host-Stecker, Versorgung, Pufferzelle, LEDs und die Lötpunkte. Kleinteile
werden in feste Bereiche gepackt. An der RTK-Basis hält dieselbe Platine
mit zwei M3-Bohrungen.
"""
import json
import math
import os
import sys
import uuid
from pathlib import Path

import pcbnew
import sexpdata

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "kicad"
LIB = ROOT.parent.parent / "lib" / "kicad"
PROJECT = "navplatine"
FP_SYS = Path(os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
OX, OY = 100.0, 100.0          # Platinenmitte auf dem Blatt

BOARD_W, BOARD_H, CORNER_R = 74.0, 38.5, 1.0   # Originalplatine (gemessen)
GUIDE = 3.5                    # Nut der Führung an beiden Längsseiten
PART_Y = BOARD_H / 2 - GUIDE - 0.25   # Bauteile nur innerhalb |y| <= PART_Y
# Nase (Schlitz) in der linken Schmalseite: 8 mm tief, Mitte 6,2 mm von der
# unteren Längsseite, 3,2 mm breit (Breite aus dem Foto geschätzt)
NOTCH_Y, NOTCH_W, NOTCH_D = BOARD_H / 2 - 6.2, 3.2, 8.0
# Hall-Schalter: Mitte 4,5 mm von der Schmalseite mit der Nase, 5,5 mm von der
# Längsseite gegenüber der Nase (wie der HAL1503 des Originals)
HALL_X, HALL_Y = -BOARD_W / 2 + 4.5, -BOARD_H / 2 + 5.5
# USB-C: Mitte 13,5 mm von der Längsseite mit der Nase; das Original ragt
# 2 mm über die Kante, die USB-C-Buchse 1 mm (Schirmbeine brauchen Randabstand)
USB_Y = BOARD_H / 2 - 13.5
USB_OVER = 1.0

U_X, U_Y = -13.0, 0.0          # ZED-F9P (17 x 22 mm), RF_IN = Pad 2 links oben
RF_Y = U_Y - 6.05              # Höhe von RF_IN
UFL_X = -29.5                  # U.FL-Buchse links vom F9P, auf Höhe RF_IN
BIAS_X = -25.6                 # Bias-T und ESD zwischen U.FL und F9P
J1_X, J1_Y = 0.0, -12.2        # stehender Micro-Fit 2x3 (Pin 1), oben Mitte
LED_Y = 9.4

# Feste Positionen: tag -> (x, y, Drehung)
PLACE = {
    "gnss":      (U_X, U_Y, 0),
    "sma":       (UFL_X, RF_Y, 180),     # wird auf Pad 1 = RF_Y ausgerichtet
    # HF-Pfad auf einer Linie: U.FL -> RF_IN (ohne Koppel-C); Bias-T und ESD daneben
    "esd_ant":   (BIAS_X, RF_Y - 1.6, 90),
    "l_bias":    (BIAS_X, RF_Y + 1.6, 90),
    "c_bias":    (BIAS_X, RF_Y + 4.9, 90),
    "r_bias":    (BIAS_X, RF_Y + 8.2, 90),
    # Host-Stecker stehend (Kabel von der Bauteilseite)
    "j_host":    (J1_X, J1_Y, 0),
    # USB-C an der rechten Schmalseite (Öffnung nach rechts)
    "usb":       (BOARD_W / 2 - 3.7 + USB_OVER, USB_Y, 90),
    # Hall-Schalter an der Originalstelle
    "u_hall":    (HALL_X, HALL_Y, 0),
    # Abblockung direkt an VCC (Pads 33/34)
    "c_vcc_hf":  (U_X + 11.6, U_Y + 0.4, 90),
    "c_vcc":     (U_X + 11.8, U_Y + 3.8, 90),
    # Pufferzelle oben rechts
    "bt":        (30.0, -8.3, 0),
    # Anzeigen (eine Reihe rechts unter dem F9P) und Lötpunkte am unteren Rand
    "r_led_pwr": (0.5, LED_Y, 0),
    "led_pwr":   (3.7, LED_Y, 0),
    "r_led_rtk": (6.9, LED_Y, 180),
    "led_rtk":   (10.1, LED_Y, 180),
    "r_led_tp":  (13.3, LED_Y, 0),
    "led_tp":    (16.5, LED_Y, 0),
    "j_test":    (-3.0, 13.2, 90),
    "hole1":     (-25.0, 16.2, 0),     # Domabstand CNMB/3: 50 x 32,4 mm (diagonal)
    "hole2":     (25.0, -16.2, 0),
}

# Kleinteile werden in diese Bereiche gepackt (x0, y0, x1, y1), der Reihe nach
GROUPS = [
    # Serienwiderstände über dem F9P (TXD/RXD oben rechts am Modul)
    (["r_rxd1", "r_txd1"], [(-21.0, -PART_Y, -6.0, -11.6)]),
    # Hall-Schalter: Abblockung, Serienwiderstand, Filter
    (["c_hall", "r_hall", "c_haube"], [(-30.2, -PART_Y, -22.0, -9.0)]),
    # ESD-Schutz und Eingangsdiode direkt am Host-Stecker
    (["esd_host", "c_in", "d_in"], [(10.6, -PART_Y, 21.0, -9.8), (10.6, -9.2, 20.8, -6.4)]),
    # USB: Schutz, CC, V_USB-Regler vor der Buchse
    (["esd_usb", "c_usb_in", "ldo_usb", "c_usb_out", "r_vusb", "r_cc1", "r_cc2"],
     [(19.6, -4.0, 28.4, 12.0)]),
    # Versorgung und Pufferzelle
    (["ldo", "c_ldo_in", "c_ldo_out", "d_usb", "d_bckp", "r_bckp", "c_bckp"],
     [(10.6, -5.9, 20.8, -1.0), (0.4, -0.5, 19.4, 7.6)]),
]

# Jedes GND-Pad (außer am F9P, die hängen am Massefeld darunter) bekommt vor dem Routing einen
# kurzen Stich mit Via zu den Masselagen (gesperrt). Freerouting muss GND dann
# nicht mehr verlegen; die Außenlagen-Flächen kommen erst danach.
FANOUT_SKIP = {"gnss"}
STUB_LENS = (1.0, 1.3, 1.7)

# Netzklassen: HF 50 Ohm (koplanar mit Masse auf In1, JLC 4 Lagen 7628:
# 0,21 mm Prepreg -> ca. 0,35 mm Breite), Versorgung 0,4 mm, Rest 0,2 mm
# (Netznamen aus dem Schaltplan mit "/" davor, Versorgungssymbole ohne)
RF_NETS = ["/ANT"]
RF_WIDTH, RF_CLEAR = 0.35, 0.3
POWER_NETS = ["/+5V_IN", "/VBUS", "/VIN", "+3V3", "/VCC_RF", "/ANT_BIAS"]
POWER_WIDTH = 0.4
SIGNAL_WIDTH = 0.2
ZONE_INSET = 0.4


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
            # „nicht in Stückliste“ (HANDLOETEN in navplatine.py)
            "hand": any(isinstance(x, list) and S(x[0]) == "property"
                        and kid(x, "name")[1] == "exclude_from_bom" for x in c),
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


def outline_points(inset=0.0):
    """Umriss im Uhrzeigersinn (Bildschirm), Bögen als Polygon (15°)."""
    d = inset
    w, h, r = BOARD_W / 2 - d, BOARD_H / 2 - d, max(CORNER_R - d, 0.1)
    pts = []

    def arc(cx, cy, rad, a0, a1):
        n = max(int(abs(a1 - a0) / 15), 1)
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))

    arc(-w + r, -h + r, r, 180, 270)
    arc(w - r, -h + r, r, 270, 360)
    arc(w - r, h - r, r, 0, 90)
    arc(-w + r, h - r, r, 90, 180)
    # Nase: von unten kommend in den Schlitz und wieder heraus
    nr = NOTCH_W / 2 + d
    ncx = -BOARD_W / 2 + NOTCH_D - NOTCH_W / 2
    pts.append((-w, NOTCH_Y + nr))
    pts.append((ncx, NOTCH_Y + nr))
    arc(ncx, NOTCH_Y, nr, 90, -90)
    pts.append((-w, NOTCH_Y - nr))
    return pts


def add_outline(board):
    pts = outline_points()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-4:
            continue
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pt(*a))
        seg.SetEnd(pt(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)


def add_zone(board, net, layer, pts, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.25))
    z.SetMinThickness(mm(0.2))
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


def add_via(board, net, x, y, size=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(size))
    v.SetDrill(mm(drill))
    v.SetNet(net)
    v.SetLocked(True)
    board.Add(v)


def add_track(board, net, a, b, width):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(*a))
    t.SetEnd(pt(*b))
    t.SetWidth(mm(width))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(net)
    t.SetLocked(True)
    board.Add(t)


def pad_xy(fp, num):
    p = next(p for p in fp.Pads() if p.GetNumber() == num)
    return pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY


def courtyard(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    return cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)


def pack(fps, regions, gap=0.5):
    """Regal-Packen: links nach rechts, Zeile für Zeile."""
    queue = list(fps)
    for (x0, y0, x1, y1) in regions:
        cx, cy, row_h = x0, y0, 0.0
        rest = []
        for fp in queue:
            fp.SetPosition(pt(0, 0))
            bb = courtyard(fp)
            w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
            offx = OX - pcbnew.ToMM(bb.GetX())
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


def fanout_gnd(board, gnd, by_tag):
    """GND-Pads mit Stich und Via anbinden. Richtung zuerst vom Bauteil weg,
    sonst quer dazu; nur wo Via und Stich frei von fremden Pads sind."""
    clear = mm(0.25)
    others = [p for f in board.GetFootprints() for p in f.Pads()]
    vias = []
    edge = board.GetBoardEdgesBoundingBox()

    def free(pos, r, own):
        if not (edge.GetLeft() + mm(0.6) < pos.x < edge.GetRight() - mm(0.6)
                and edge.GetTop() + mm(0.6) < pos.y < edge.GetBottom() - mm(0.6)):
            return False
        for p in others:
            if p.GetNetCode() == gnd.GetNetCode() and p is own:
                continue
            bb = p.GetBoundingBox()
            bb.Inflate(r + clear)
            if bb.Contains(pos):
                if p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    return False
        for v in vias:
            if math.hypot(v.x - pos.x, v.y - pos.y) < mm(0.6) + clear:
                return False
        return True

    def hole_free(pos):
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or p.HasHole():
                    if math.hypot(p.GetPosition().x - pos.x, p.GetPosition().y - pos.y) <                             max(p.GetSize().x, p.GetSize().y) / 2 + mm(0.6):
                        return False
        return True

    n = 0
    done_pos = set()
    for tag, fp in sorted(by_tag.items()):
        if tag in FANOUT_SKIP:
            continue
        for pad in fp.Pads():
            if pad.GetNetCode() != gnd.GetNetCode() or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            a, c = pad.GetPosition(), fp.GetPosition()
            if (a.x, a.y) in done_pos:      # gestapelte Pads (USB-C A1/B12)
                continue
            dx, dy = a.x - c.x, a.y - c.y
            if math.hypot(dx, dy) < mm(0.05):
                dx, dy = 0, -1
            nrm = math.hypot(dx, dy)
            dirs = [(dx / nrm, dy / nrm), (-dy / nrm, dx / nrm), (dy / nrm, -dx / nrm)]
            done = False
            for ux, uy in dirs:
                for L in STUB_LENS:
                    b = pcbnew.VECTOR2I(int(a.x + ux * mm(L)), int(a.y + uy * mm(L)))
                    mids = [pcbnew.VECTOR2I(int(a.x + ux * mm(L) * k / 4), int(a.y + uy * mm(L) * k / 4))
                            for k in (2, 3)]
                    if free(b, mm(0.3), pad) and hole_free(b) and all(free(m, mm(0.15), pad) for m in mids):
                        t = pcbnew.PCB_TRACK(board)
                        t.SetStart(a)
                        t.SetEnd(b)
                        t.SetWidth(mm(0.3))
                        t.SetLayer(pcbnew.F_Cu)
                        t.SetNet(gnd)
                        t.SetLocked(True)
                        board.Add(t)
                        add_via(board, gnd, pcbnew.ToMM(b.x) - OX, pcbnew.ToMM(b.y) - OY)
                        vias.append(b)
                        n += 1
                        done_pos.add((a.x, a.y))
                        done = True
                        break
                if done:
                    break
            if not done:
                print(f"WARNUNG: kein Platz für GND-Via an {fp.GetReference()} Pad {pad.GetNumber()}")
    return n


def write_netclasses():
    pro = KICAD / f"{PROJECT}.kicad_pro"
    data = json.loads(pro.read_text())

    def cls(name, width, clear, via, drill, prio):
        return {"name": name, "clearance": clear, "track_width": width,
                "via_diameter": via, "via_drill": drill,
                "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "priority": prio}
    data["net_settings"] = {
        "classes": [cls("Default", SIGNAL_WIDTH, 0.15, 0.6, 0.3, 2147483647),
                    cls("Versorgung", POWER_WIDTH, 0.15, 0.6, 0.3, 1),
                    cls("HF", RF_WIDTH, RF_CLEAR, 0.6, 0.3, 0)],
        "meta": {"version": 4},
        "netclass_patterns": [{"netclass": "Versorgung", "pattern": n} for n in POWER_NETS]
                             + [{"netclass": "HF", "pattern": n} for n in RF_NETS],
    }
    # Vollständige Platineneinstellungen als Vorlage (eine nur teilweise
    # ausgefüllte design_settings ignoriert KiCad), dann die eigenen Grenzen
    ds = data.setdefault("board", {}).setdefault("design_settings", {})
    if "defaults" not in ds:
        tmpl = json.loads((KICAD / "hauptplatine_mp2759.kicad_pro").read_text())
        data["board"]["design_settings"] = ds = tmpl["board"]["design_settings"]
    # Fertigungsgrenzen JLCPCB (4 Lagen)
    rules = ds.setdefault("rules", {})
    rules.update({"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.45,
                  "min_through_hole_diameter": 0.2, "min_copper_edge_clearance": 0.3,
                  "min_hole_to_hole": 0.25})
    pro.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[1]) if len(args) > 1 else KICAD / f"{PROJECT}.kicad_pcb"
    if out.exists() and "--force" not in sys.argv:
        raise SystemExit(f"{out} existiert schon – wird nicht überschrieben (--force).")
    comps, pin_net = parse_netlist(args[0] if args else KICAD / f"{PROJECT}.net")
    tag_of = {sym_uuid(t): t for t in list(PLACE) + [t for ts, _ in GROUPS for t in ts]}

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    # In1 = durchgehende Masse (Bezug für die HF-Leitung): keine Leiterbahnen
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    by_tag = {}
    for ref, c in sorted(comps.items()):
        tag = tag_of.get(c["tstamp"].strip("/"))
        if not tag:
            raise SystemExit(f"Keine Position für {ref} ({c['tstamp']})")
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)
            fp.GetField(fname).SetVisible(False)
        # Handgelötetes und Bohrungen weder in Stückliste noch in Positionsdateien
        fp.SetExcludedFromBOM(c["hand"])
        fp.SetExcludedFromPosFiles(c["hand"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        fp.SetDNP(c["dnp"])
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        if tag in PLACE:
            x, y, rot = PLACE[tag]
            fp.SetPosition(pt(x, y))
            fp.SetOrientationDegrees(rot)
            if tag == "sma":    # Signalpad der U.FL-Buchse genau auf Höhe RF_IN
                _, py = pad_xy(fp, "1")
                fp.SetPosition(pt(x, y + (RF_Y - py)))
        # Bestückungsdruck klein halten
        ref_t = fp.Reference()
        ref_t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref_t.SetTextThickness(mm(0.12))
        by_tag[tag] = fp

    for tags, regions in GROUPS:
        left = pack([by_tag[t] for t in tags], regions)
        if left:
            raise SystemExit("Kein Platz für: " + ", ".join(f.GetReference() for f in left))

    add_outline(board)
    gnd = nets["GND"]
    zone = outline_points(ZONE_INSET)
    # Vor dem Routing nur die Massefläche In1: Freerouting bindet dann jedes
    # GND-Pad per Via an. Die Flächen auf F.Cu, In2 und B.Cu legt erst
    # finish_nav_board.py an.
    add_zone(board, gnd, pcbnew.In1_Cu, zone)
    # Massefeld unter dem F9P (F.Cu, nur innerhalb der Pad-Reihen) mit den
    # Vias unten verbindet die 48 inneren GND-Pads mit In1
    add_zone(board, gnd, pcbnew.F_Cu, [(U_X + x, U_Y + y) for x, y in
                                       ((-7.0, -9.45), (7.0, -9.45), (7.0, 9.45), (-7.0, 9.45))], prio=1)

    # In den Nuten der Führung (beide Längsseiten) keine Bahnen und Vias,
    # nur die Masseflächen
    for sy in (-1, 1):
        ga = pcbnew.ZONE(board)
        ga.SetIsRuleArea(True)
        ga.SetLayerSet(pcbnew.LSET.AllCuMask())
        ga.SetDoNotAllowTracks(True)
        ga.SetDoNotAllowVias(True)
        ga.SetDoNotAllowPads(False)
        ga.SetDoNotAllowZoneFills(False)
        ga.SetDoNotAllowFootprints(False)
        ga.SetZoneName("Nut der Führung")
        ol = ga.Outline()
        ol.NewOutline()
        y0, y1 = sy * (BOARD_H / 2 - GUIDE), sy * (BOARD_H / 2 + 1.0)
        for x, y in ((-BOARD_W / 2 - 1, y0), (BOARD_W / 2 + 1, y0),
                     (BOARD_W / 2 + 1, y1), (-BOARD_W / 2 - 1, y1)):
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(ga)

    # Unter dem F9P auf der Oberseite keine Leiterbahnen (nur Massefeld)
    ka = pcbnew.ZONE(board)
    ka.SetIsRuleArea(True)
    ka.SetLayer(pcbnew.F_Cu)
    ka.SetDoNotAllowTracks(True)
    ka.SetDoNotAllowVias(False)
    ka.SetDoNotAllowPads(False)
    ka.SetDoNotAllowZoneFills(False)
    ka.SetDoNotAllowFootprints(False)
    ka.SetZoneName("Keine Bahnen unter dem F9P")
    ol = ka.Outline()
    ol.NewOutline()
    for x, y in ((-6.4, -8.9), (6.4, -8.9), (6.4, 8.9), (-6.4, 8.9)):
        ol.Append(mm(OX + U_X + x), mm(OY + U_Y + y))
    board.Add(ka)
    # Ecken des F9P (Pin-1-Markierung ist eine Masseöffnung an der Unterseite):
    # dort keine Bahnen und keine Vias auf F.Cu
    for sx in (-1, 1):
        for sy in (-1, 1):
            ca = pcbnew.ZONE(board)
            ca.SetIsRuleArea(True)
            ca.SetLayer(pcbnew.F_Cu)
            ca.SetDoNotAllowTracks(True)
            ca.SetDoNotAllowVias(True)
            ca.SetDoNotAllowPads(False)
            ca.SetDoNotAllowZoneFills(False)
            ca.SetDoNotAllowFootprints(False)
            ca.SetZoneName("F9P-Ecke frei")
            ol = ca.Outline()
            ol.NewOutline()
            for x, y in ((7.4, 8.0), (8.7, 8.0), (8.7, 11.2), (7.4, 11.2)):
                ol.Append(mm(OX + U_X + sx * x), mm(OY + U_Y + sy * y))
            board.Add(ca)

    # Massefeld unter dem F9P: Vias zwischen den Masse-Pads (Raster 2,1 mm)
    for i in range(-2, 2):
        for k in range(-3, 3):
            add_via(board, gnd, U_X + 1.05 + 2.1 * i, U_Y + 1.05 + 2.1 * k)
    # Via-Zaun entlang der HF-Leitung (beidseits, 1 mm Abstand zur Mitte)
    # (u-blox: HF-Leitung beidseits mit Masse-Vias einfassen, RF_IN umgeben),
    # ausgespart an U.FL, Bias-T/ESD und RF_IN
    x0 = pad_xy(by_tag["sma"], "1")[0] + 2.4
    x1 = U_X - 7.5 - 1.6
    x = x0
    while x <= x1:
        if abs(x - BIAS_X) > 1.3:
            for dy in (-1.0, 1.0):
                add_via(board, gnd, x, RF_Y + dy)
        x += 1.2

    # HF-Leitung vorab als gerade 50-Ohm-Bahn SMA -> RF_IN, mit kurzen Stichen zu
    # ESD-Diode und Bias-Drossel (gesperrt, Freerouting lässt sie liegen)
    ant = next(p for p in by_tag["gnss"].Pads() if p.GetNumber() == "2").GetNet()
    sma_xy, rf_xy = pad_xy(by_tag["sma"], "1"), pad_xy(by_tag["gnss"], "2")
    add_track(board, ant, sma_xy, rf_xy, RF_WIDTH)
    for tag in ("esd_ant", "l_bias"):
        fp = by_tag[tag]
        p = next(p for p in fp.Pads() if p.GetNetCode() == ant.GetNetCode())
        x, y = pad_xy(fp, p.GetNumber())
        add_track(board, ant, (x, RF_Y), (x, y), RF_WIDTH)

    print("GND-Vias vorab:", fanout_gnd(board, gnd, by_tag))

    txt = pcbnew.PCB_TEXT(board)
    txt.SetText("minimo Nav (ZED-F9P)")
    txt.SetLayer(pcbnew.B_SilkS)
    txt.SetMirrored(True)
    txt.SetPosition(pt(8.0, 0.0))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5)))
    board.Add(txt)

    board.Save(str(out))
    write_netclasses()
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
