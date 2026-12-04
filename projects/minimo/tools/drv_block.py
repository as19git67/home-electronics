"""
Feste Layout-Bausteine: DRV8316 (RGF, VQFN-40) und Lader MP2759A, je samt
Beschaltung.

Der Autorouter kommt an die 0,5-mm-Pins des DRV8316 schlecht heran: CP,
CPH/CPL, SW_BK und die INL-Pins bleiben sonst offen. Hier ist die Umgebung
eines Treibers einmal von Hand festgelegt (Lage der Kondensatoren und der
Spule, Pin-Ausgänge, Vias) und wird bei jedem Lauf für alle drei Treiber
gesetzt und gesperrt. Freerouting verbindet danach nur noch die Enden.

Koordinaten in mm im Footprint-System des DRV8316 bei Drehung 0 (y nach
unten, Pins 1-12 links von oben nach unten, 13-20 unten, 21-32 rechts von
unten nach oben, 33-40 oben von rechts nach links). Netze werden über Pads
angegeben: ("U", "8") ist Pin 8 des Treibers, ("c_cp", "2") Pad 2 von
m<n>_c_cp. Damit hängt der Baustein nicht an Netznamen.
"""
import math

import pcbnew

mm, tomm = pcbnew.FromMM, pcbnew.ToMM

# Bauteile: Name -> (Pad 1, Pad 2) in Baustein-Koordinaten. Drehung und
# Mittelpunkt ergeben sich daraus.
PARTS = {
    "c_fly": ((-4.6, 0.775), (-4.6, -0.775)),     # 1 CPH, 2 CPL
    "c_cp": ((-4.6, 2.325), (-4.6, 3.875)),       # 1 CP, 2 VBAT
    "c_vm_hf": ((-6.4, 2.325), (-6.4, 3.875)),    # 1 VBAT, 2 GND
    "c_vm": ((-7.075, 6.6), (-4.125, 6.6)),       # 1210: 1 VBAT, 2 GND
    "l_bk": ((-7.0, -3.9), (-4.2, -3.9)),         # 1 SW_BK, 2 5V_HALL
    "c_bk": ((-2.5, -6.375), (-2.5, -4.825)),     # 1 5V_HALL, 2 GND
    "c_vref": ((0.5, -4.775), (0.5, -6.325)),     # 1 3V3, 2 GND
    "c_avdd": ((4.4, 0.825), (4.4, 2.375)),       # 1 AVDD, 2 GND
}

U = "U"
# Leitungen auf F.Cu: (Netz-Pad, Breite, Punkte)
TRACKS = [
    # Ladungspumpe
    ((U, "6"), 0.2, [(-2.4, -0.25), (-3.5, -0.25), (-4.3, -0.6)]),             # CPL
    ((U, "7"), 0.2, [(-2.4, 0.25), (-3.5, 0.25), (-4.3, 0.6)]),                # CPH
    ((U, "8"), 0.2, [(-2.4, 0.75), (-3.1, 0.75), (-3.4, 1.05), (-3.4, 1.9), (-4.4, 2.4)]),  # CP
    # VM: Pins 9-11 zusammen, Via zur VBAT-Fläche, C_CP
    ((U, "9"), 0.25, [(-2.4, 1.25), (-2.75, 1.25)]),
    ((U, "10"), 0.25, [(-2.4, 1.75), (-2.75, 1.75)]),
    ((U, "11"), 0.25, [(-2.4, 2.25), (-2.75, 2.25)]),
    ((U, "9"), 0.3, [(-2.75, 1.25), (-2.75, 2.25), (-3.0, 2.25), (-3.25, 2.95)]),
    (("c_cp", "2"), 0.3, [(-4.3, 3.75), (-3.25, 2.95)]),
    # Buck: SW zur Spule zwischen C_FLY und Spule hindurch, FB an die Spule
    ((U, "5"), 0.25, [(-2.4, -0.75), (-3.1, -0.75)]),
    ((U, "5"), 0.4, [(-3.1, -0.75), (-3.95, -1.6), (-6.7, -1.6), (-7.0, -2.3)]),
    ((U, "3"), 0.25, [(-2.4, -1.75), (-3.4, -1.75), (-3.8, -2.15)]),
    (("c_bk", "1"), 0.4, [(-2.7, -6.4), (-3.9, -5.5)]),
    (("c_bk", "2"), 0.3, [(-2.6, -4.6), (-3.1, -3.3)]),
    # Abblockkondensatoren VM: Pads auf Vias
    (("c_vm_hf", "1"), 0.3, [(-6.4, 2.325), (-6.4, 1.2)]),
    (("c_vm_hf", "2"), 0.3, [(-6.4, 3.875), (-7.45, 3.9)]),
    (("c_vm", "1"), 0.4, [(-7.075, 5.9), (-8.25, 5.9)]),
    (("c_vm", "1"), 0.4, [(-7.075, 7.3), (-8.25, 7.3)]),
    (("c_vm", "2"), 0.4, [(-4.125, 5.9), (-2.95, 5.9)]),
    (("c_vm", "2"), 0.4, [(-4.125, 7.3), (-2.95, 7.3)]),
    # Strommessung und VREF nach oben heraus
    ((U, "40"), 0.2, [(-1.75, -3.4), (-1.75, -7.6)]),                          # SOA
    ((U, "39"), 0.2, [(-1.25, -3.4), (-1.25, -7.6)]),                          # SOB
    ((U, "38"), 0.2, [(-0.75, -3.4), (-0.75, -7.6)]),                          # SOC
    ((U, "37"), 0.2, [(-0.25, -3.4), (-0.25, -4.1), (0.3, -4.65)]),            # VREF
    (("c_vref", "1"), 0.25, [(0.5, -4.775), (1.5, -5.0)]),
    (("c_vref", "2"), 0.3, [(0.5, -6.325), (0.5, -7.35)]),
    ((U, "33"), 0.2, [(1.75, -3.4), (1.75, -3.9), (2.55, -4.55)]),             # MODE
    # Steuereingänge: INHx auf Vias (weiter auf B.Cu), INLx als Kamm auf F.Cu
    ((U, "27"), 0.2, [(2.4, -0.25), (3.3, -0.25)]),
    ((U, "29"), 0.2, [(2.4, -1.25), (3.3, -1.25)]),
    ((U, "31"), 0.2, [(2.4, -2.25), (3.3, -2.25)]),
    ((U, "28"), 0.15, [(2.4, -0.75), (4.0, -0.75)]),
    ((U, "30"), 0.15, [(2.4, -1.75), (4.0, -1.75)]),
    ((U, "32"), 0.15, [(2.4, -2.75), (4.0, -2.75)]),
    ((U, "28"), 0.2, [(4.0, -0.75), (4.0, -2.75), (4.0, -3.5)]),
    # AVDD, nSLEEP, nFAULT, DRVOFF
    ((U, "25"), 0.25, [(2.4, 0.75), (4.4, 0.75)]),
    (("c_avdd", "1"), 0.25, [(4.4, 0.8), (5.45, 0.8)]),
    (("c_avdd", "2"), 0.3, [(4.4, 2.375), (5.45, 2.4)]),
    # je auf ein Via, damit keine der drei Leitungen eingeschlossen wird
    ((U, "23"), 0.2, [(2.4, 1.75), (3.65, 1.75), (3.65, 3.3), (4.35, 4.0)]),
    ((U, "22"), 0.2, [(2.4, 2.25), (3.2, 2.25), (3.2, 5.1)]),
    ((U, "21"), 0.2, [(2.4, 2.75), (2.6, 2.95), (2.6, 4.55), (2.5, 4.8)]),
    # Phasen: je zwei Pins zusammen, dann nach unten
    ((U, "13"), 0.25, [(-1.75, 3.4), (-1.75, 3.95), (-1.5, 4.2)]),
    ((U, "14"), 0.25, [(-1.25, 3.4), (-1.25, 3.95), (-1.5, 4.2)]),
    ((U, "13"), 0.6, [(-1.5, 4.2), (-1.5, 5.0)]),
    ((U, "16"), 0.25, [(-0.25, 3.4), (-0.25, 3.95), (0.0, 4.2)]),
    ((U, "17"), 0.25, [(0.25, 3.4), (0.25, 3.95), (0.0, 4.2)]),
    ((U, "16"), 0.6, [(0.0, 4.2), (0.0, 5.0)]),
    ((U, "19"), 0.25, [(1.25, 3.4), (1.25, 3.95), (1.5, 4.2)]),
    ((U, "20"), 0.25, [(1.75, 3.4), (1.75, 3.95), (1.5, 4.2)]),
    ((U, "19"), 0.6, [(1.5, 4.2), (1.5, 5.0)]),
]

# Vias: (Netz-Pad, x, y, Durchmesser, Bohrung)
VIAS = [
    ((U, "9"), -3.25, 2.95, 0.6, 0.3),           # VBAT
    (("c_bk", "2"), -3.1, -3.3, 0.6, 0.3),       # GND
    (("c_vm_hf", "1"), -6.4, 1.2, 0.6, 0.3),
    (("c_vm_hf", "2"), -7.45, 3.9, 0.6, 0.3),
    (("c_vm", "1"), -8.25, 5.9, 0.6, 0.3),
    (("c_vm", "1"), -8.25, 7.3, 0.6, 0.3),
    (("c_vm", "2"), -2.95, 5.9, 0.6, 0.3),
    (("c_vm", "2"), -2.95, 7.3, 0.6, 0.3),
    (("c_vref", "1"), 1.5, -5.0, 0.6, 0.3),      # 3V3
    (("c_vref", "2"), 0.5, -7.35, 0.6, 0.3),     # GND
    ((U, "33"), 2.55, -4.55, 0.6, 0.3),          # MODE
    ((U, "27"), 3.3, -0.25, 0.5, 0.3),           # INHA
    ((U, "29"), 3.3, -1.25, 0.5, 0.3),           # INHB
    ((U, "31"), 3.3, -2.25, 0.5, 0.3),           # INHC
    ((U, "28"), 4.0, -3.5, 0.6, 0.3),            # DRV_EN
    (("c_avdd", "1"), 5.45, 0.8, 0.6, 0.3),      # AVDD
    (("c_avdd", "2"), 5.45, 2.4, 0.6, 0.3),      # GND
    ((U, "23"), 4.35, 4.0, 0.5, 0.3),            # nSLEEP
    ((U, "22"), 3.2, 5.1, 0.5, 0.3),             # nFAULT
    ((U, "21"), 2.5, 4.8, 0.5, 0.3),             # DRVOFF
]

# GND-Pins mit kurzem Steg nach innen in das Thermal-Pad (dort Vias zur Fläche)
EP_STUB = 0.7

DRV = {"parts": PARTS, "tracks": TRACKS, "vias": VIAS, "ep": True}

# ---------------------------------------------------------------------------
# Lader MP2759A (FCQFN-19, 3x3): Leistungsteil nach Datenblatt dicht am IC.
# Links IN (1), PMID (2), SW (3) mit 1,7 mm langen Pads im 0,55-mm-Raster:
# IN nach oben zu C_IN und zur Schottky-Diode, PMID gerade nach links zu
# C_PMID, SW nach unten über C_BST zur Spule. PGND (5-7) auf zwei Vias.
# Übrige Pins (Einstellwiderstände, CSP/BATT) verbindet der Router.
# ---------------------------------------------------------------------------
CHG_PARTS = {
    "c_in": ((-2.3, -3.0), (-2.3, -5.95)),        # 1206: 1 DOCK_IN, 2 GND
    "d_pmid": ((-5.4, -2.75), (-5.4, -6.75)),     # SMA: 1 K (PMID), 2 A (DOCK_IN)
    "c_pmid": ((-3.825, 0.0), (-6.775, 0.0)),     # 1206: 1 PMID, 2 GND
    "c_bst": ((-1.0, 2.9), (-2.55, 2.9)),         # 0603: 1 BST, 2 SW
    "l": ((-6.9, 2.975), (-6.9, 8.425)),          # SRP7028A: 1 SW, 2 LOUT
    "r_sns": ((-2.4, 7.025), (-1.0, 7.025)),      # LVK12: 1 LOUT, 2 CSP, 3 BATT, 4 VBAT
}
CHG_TRACKS = [
    ((U, "1"), 0.25, [(-1.35, -0.55), (-1.8, -0.55), (-2.3, -1.05)]),         # IN
    ((U, "1"), 0.5, [(-2.3, -1.05), (-2.3, -2.5)]),
    (("c_in", "1"), 0.5, [(-3.0, -3.0), (-3.9, -3.9), (-3.9, -6.0), (-4.6, -6.7)]),
    ((U, "2"), 0.25, [(-1.35, 0.0), (-1.8, 0.0)]),                            # PMID
    ((U, "2"), 0.4, [(-1.8, 0.0), (-3.5, 0.0)]),
    (("c_pmid", "1"), 0.5, [(-4.0, -0.5), (-4.9, -1.6)]),
    ((U, "3"), 0.25, [(-1.35, 0.55), (-1.8, 0.55)]),                          # SW
    ((U, "3"), 0.3, [(-1.8, 0.55), (-2.6, 1.35)]),
    ((U, "3"), 0.5, [(-2.6, 1.35), (-2.6, 2.9), (-5.4, 2.9)]),
    ((U, "4"), 0.2, [(-1.1, 1.4), (-1.1, 2.6)]),                              # BST
    ((U, "5"), 0.2, [(-0.6, 1.4), (-0.6, 1.95)]),                             # PGND
    ((U, "6"), 0.2, [(-0.2, 1.4), (-0.2, 1.95)]),
    ((U, "7"), 0.2, [(0.2, 1.4), (0.2, 1.95)]),
    ((U, "5"), 0.25, [(-0.6, 1.95), (0.2, 1.95)]),
    ((U, "5"), 0.3, [(0.0, 1.95), (0.0, 3.4)]),
    (("c_in", "2"), 0.4, [(-2.3, -5.95), (-2.3, -7.1), (-2.95, -7.6)]),
    (("c_pmid", "2"), 0.4, [(-6.775, 0.0), (-7.95, 0.4)]),
    (("c_pmid", "2"), 0.4, [(-6.775, 0.0), (-7.95, -0.5)]),
    # Spule -> Shunt, Kelvin-Messleitungen CSP/BATT über B.Cu zum IC
    (("l", "2"), 0.5, [(-6.0, 7.6), (-2.4, 7.025)]),
    (("r_sns", "2"), 0.2, [(-1.0, 7.025), (0.4, 7.025)]),
    (("r_sns", "2"), 0.2, [(0.4, 7.025), (0.95, 6.4), (0.95, -2.5), (1.05, -2.6)], "B"),
    (("r_sns", "2"), 0.2, [(1.05, -2.6), (0.95, -2.25), (0.6, -1.9), (0.6, -1.4)]),
    ((U, "16"), 0.2, [(0.1, -1.4), (0.25, -2.6)]),                           # GND
    (("r_sns", "3"), 0.2, [(-1.0, 9.775), (0.4, 9.775)]),
    (("r_sns", "3"), 0.2, [(0.4, 9.775), (1.75, 8.4), (1.75, -1.05), (2.4, -1.7)], "B"),
    (("r_sns", "3"), 0.2, [(2.4, -1.7), (1.55, -1.1)]),
]
CHG_VIAS = [
    ((U, "5"), 0.0, 2.6, 0.6, 0.3),
    ((U, "5"), 0.0, 3.4, 0.6, 0.3),
    (("c_in", "2"), -2.3, -7.1, 0.6, 0.3),
    (("c_in", "2"), -2.95, -7.6, 0.6, 0.3),
    (("c_pmid", "2"), -7.95, 0.4, 0.6, 0.3),
    (("c_pmid", "2"), -7.95, -0.5, 0.6, 0.3),
    (("r_sns", "2"), 0.4, 7.025, 0.6, 0.3),       # CSP
    (("r_sns", "2"), 1.05, -2.6, 0.6, 0.3),
    ((U, "16"), 0.25, -2.6, 0.6, 0.3),
    (("r_sns", "3"), 0.4, 9.775, 0.6, 0.3),       # BATT
    (("r_sns", "3"), 2.4, -1.7, 0.6, 0.3),
]
CHG = {"parts": CHG_PARTS, "tracks": CHG_TRACKS, "vias": CHG_VIAS, "ep": False,
       "fit_pads": ("1", "5", "10", "15")}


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


def apply(board, drv, parts, spec=DRV, lock=True):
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

# IMU LSM6DS3TR-C (LGA-14): VDD (8) und VDDIO (5) unter dem Gehäuse vorbei
# verbinden; der Router kommt sonst nicht zwischen die 0,5-mm-Pads
IMU = {"parts": {}, "ep": False, "fit_pads": ("1", "5", "8", "12"), "vias": [],
       "tracks": [((U, "5"), 0.2, [(-0.5, 0.912), (-0.5, 1.55), (1.45, 1.55), (1.45, 0.75)])]}

# USB-C (HRO TYPE-C-31-M-12): die doppelten D+/D- Pads sind verschränkt
# (B7 A6 A7 B6). D- unter dem Gehäuse (Mundseite) verbinden, D+ auf der
# Innenseite; damit bleibt A7 eingeschlossen und der Router nimmt B7.
# Ohne den Baustein blieb ein D+-Pad offen.
USB = {"parts": {}, "ep": False, "fit_pads": ("A5", "B5", "A8", "B8"), "vias": [],
       "tracks": [((U, "A7"), 0.2, [(0.25, -3.6), (0.25, -2.85), (-0.75, -2.85), (-0.75, -3.6)]),
                  ((U, "A6"), 0.2, [(-0.25, -4.5), (-0.25, -5.3), (0.75, -5.3), (0.75, -4.5)])]}


def qfp_fanout(board, fp, want, lock=True, row_a=0.55, row_b=1.4, via_d=0.5, drill=0.3):
    """Fan-out eines QFP: ausgewählte Signalpins (want(netname) -> bool)
    bekommen einen kurzen Steg nach außen auf ein Via, abwechselnd in zwei
    Reihen (gerade/ungerade Pinnummer), damit kein Pin zwischen den
    Ausgängen der Nachbarn eingeschlossen wird."""
    items = []
    c = fp.GetPosition()
    for p in fp.Pads():
        if not p.GetNetname() or not want(p.GetNetname()):
            continue
        lx, ly = tomm(p.GetFPRelativePosition().x), tomm(p.GetFPRelativePosition().y)
        sx, sy = tomm(p.GetSize().x), tomm(p.GetSize().y)
        if abs(lx) > abs(ly):
            n, half = (math.copysign(1, lx), 0.0), sx / 2
        else:
            n, half = (0.0, math.copysign(1, ly)), sy / 2
        d = half + (row_a if int(p.GetNumber()) % 2 == 0 else row_b)
        q = p.GetPosition()
        v = pcbnew.VECTOR2I(q.x + mm(n[0] * d), q.y + mm(n[1] * d))
        # Drehung des Footprints (nur 0° vorgesehen)
        if fp.GetOrientationDegrees() % 360:
            raise SystemExit("qfp_fanout: nur ungedrehte Footprints")
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(q)
        t.SetEnd(v)
        t.SetWidth(mm(0.15))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(p.GetNet())
        t.SetLocked(lock)
        board.Add(t)
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(v)
        via.SetWidth(mm(via_d))
        via.SetDrill(mm(drill))
        via.SetNet(p.GetNet())
        via.SetLocked(lock)
        board.Add(via)
        items += [t, via]
    return items
