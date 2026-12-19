"""
Erzeugt die Platine der Ventilerweiterung (kicad/ventilerweiterung.kicad_pcb)
als Startpunkt fürs Autorouting: Kontur 86,5 × 33 mm für das
Hutschienengehäuse Camdenboss CNMB/2 (Platine A auf dem Boden, wie die
Nav-Platine des Mähroboters), zwei Befestigungslöcher, alle Bauteile fest
platziert. Danach routet Freerouting (route_erweiterung.sh) und
finish_board.py legt die GND-Flächen an.

Aufbau (Bestückungsseite von oben, x quer zur Hutschiene):
- links (Klemmenkammer): J1 Erweiterung (Micro-Fit 2x3, zu J9 der Hauptplatine)
- Mitte links: 3,3-V-Regler, ESD, Pull-ups, Portexpander TCA9554
- Mitte: Zustands-LEDs in einer Reihe (Raster 4,5 mm, für Lichtleiter)
- rechts: vier Kanäle (Photorelais, Sicherung, TVS) je eine Zeile
- rechts (Klemmenkammer): J3 Ventile (2x4) und J2 Trafo (1x3)
Gleichspannung links, Wechselspannung rechts.

Läuft mit dem Python von KiCad 10 (Modul pcbnew):
    python3 tools/make_erweiterung.py kicad/ventilerweiterung.net [--force]

Koordinaten: mm, Ursprung = Platinenmitte, +y nach unten (KiCad).
"""
import sys
import uuid
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_board as mb  # noqa: E402

PROJECT = "ventilerweiterung"
# Camdenboss CNMB/2: Platine A 86,5 × 33 mm (Zeichnung CNMB-2-2, Link in
# docs/ventilerweiterung.md). Schraubdome diagonal 50 mm längs × 21 mm quer.
BOARD_W, BOARD_H, CORNER_R = 86.5, 33.0, 1.0
HOLE_X, HOLE_Y = 25.0, 10.5

# Micro-Fit wie auf der Hauptplatine 1,3 mm über die Kante, damit die hintere
# Pinreihe vor der Innenwand der Klemmenkammer bleibt.
MF_X = BOARD_W / 2 + mb.MF_OVERHANG - 8.92   # Pin-1-Reihe (Abstand zur Mitte)

ROWS = [-12.0, -6.5, -1.0, 4.5]          # Zeilen der vier Kanäle
SSR_X, FUSE_X, TVS_X, RSSR_X = 10.0, 18.5, 26.5, 3.5
LED_X0, LED_PITCH, LED_Y = -13.5, 4.5, -13.5

PLACE = {
    # Stecker: Steckseite nach außen (90° = links, 270° = rechts)
    "j_bus":   (-MF_X, 3.0, 90),          # Pins 1–3 nach oben, Pins 4–6 innen
    "j_ac":    (MF_X, -12.12, 270),       # Pins 1–4 (Ventile) außen, 5–8 innen
    "j_trafo": (MF_X, 5.09, 270),
    "f_ac":    (17.0, 9.6, 0),           # gemeinsame Sicherung 2 A träge, neben H2
    # Versorgung und Bus
    "c_5v":    (-27.0, 11.0, 90),
    "ldo_3v3": (-20.0, 10.0, 0),
    "c_3v3":   (-13.5, 10.0, 90),
    "r_sda_s": (-29.0, -2.5, 90),         # 1k in Reihe direkt am Stecker
    "r_scl_s": (-29.0, 2.5, 90),
    "esd_bus": (-25.5, 0.0, 0),
    "r_sda":   (-21.0, -1.5, 0),
    "r_scl":   (-21.0, 1.0, 0),
    "exp":     (-4.0, 4.5, 180),          # P0–P3 rechts (zu den Kanälen)
    "c_exp":   (-4.0, 10.0, 0),
    "hole1":   (-HOLE_X, -HOLE_Y, 0),
    "hole2":   (HOLE_X, HOLE_Y, 0),
    **{f"ssr{i}": (SSR_X, y, 0) for i, y in enumerate(ROWS, 1)},
    # Pin 2 (zum Photorelais) links, Pin 1 (gemeinsame Phase) rechts
    **{f"f_ac{i}": (FUSE_X, y + 1.27, 180) for i, y in enumerate(ROWS, 1)},
    **{f"tvs_ac{i}": (TVS_X, y, 0) for i, y in enumerate(ROWS, 1)},
    **{f"r_ssr{i}": (RSSR_X, y - 1.27, 0) for i, y in enumerate(ROWS, 1)},
    **{f"zled{i}": (LED_X0 + LED_PITCH * (i - 1), LED_Y, 90) for i in range(1, 5)},
    **{f"r_zled{i}": (LED_X0 + LED_PITCH * (i - 1), LED_Y + 3.6, 90) for i in range(1, 5)},
}

POWER_NETS = ["+5V", "+3V3", "/VAC1", "/VAC2", "/VAC3", "/VAC4",
              "/VENTIL5", "/VENTIL6", "/VENTIL7", "/VENTIL8"]
LOAD_NETS = ["/VAC_IN", "/VAC", "/VAC_RET"]


def configure():
    """Die Hilfsfunktionen aus make_board.py auf diese Platine umstellen."""
    mb.PROJECT = PROJECT
    mb.BOARD_W, mb.BOARD_H, mb.CORNER_R = BOARD_W, BOARD_H, CORNER_R
    mb.POWER_NETS, mb.LOAD_NETS = POWER_NETS, LOAD_NETS


def main():
    configure()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    out = Path(args[1]) if len(args) > 1 else mb.KICAD / f"{PROJECT}.kicad_pcb"
    if out.exists() and not force:
        raise SystemExit(f"{out} existiert schon – wird nicht überschrieben (--force).")
    comps, pin_net = mb.parse_netlist(args[0] if args else mb.KICAD / f"{PROJECT}.net")
    tag_of = {str(uuid.uuid5(uuid.NAMESPACE_URL, f"sym/{PROJECT}/{t}")): t for t in PLACE}

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    seen = set()
    for ref, c in sorted(comps.items()):
        tag = tag_of.get(c["tstamp"].strip("/"))
        if not tag:
            raise SystemExit(f"Keine Position für {ref} ({c['value']})")
        seen.add(tag)
        fp = mb.load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for fname, fval in c["fields"].items():
            fp.SetField(fname, fval)
            fp.GetField(fname).SetVisible(False)
        fp.SetAttributes(fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM)
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp'].strip('/')}"))
        board.Add(fp)
        for pad in fp.Pads():
            name = pin_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        x, y, rot = PLACE[tag]
        fp.SetPosition(mb.pt(x, y))
        fp.SetOrientationDegrees(rot)
    if set(PLACE) - seen:
        raise SystemExit(f"Nicht in der Netzliste: {sorted(set(PLACE) - seen)}")

    mb.add_outline(board)
    mb.add_edge_keepouts(board)

    for text, x, y, size in (("Gartenbewässerung Ventilerweiterung", 0.0, -2.0, 1.2),
                             ("J1 an J9 der Hauptplatine", 0.0, 1.0, 1.0)):
        txt = pcbnew.PCB_TEXT(board)
        txt.SetText(text)
        txt.SetLayer(pcbnew.B_SilkS)
        txt.SetMirrored(True)
        txt.SetPosition(mb.pt(x, y))
        txt.SetTextSize(pcbnew.VECTOR2I(mb.mm(size), mb.mm(size)))
        txt.SetTextThickness(mb.mm(size * 0.15))
        board.Add(txt)

    board.Save(str(out))
    mb.write_netclasses()
    print("Board geschrieben:", out)


if __name__ == "__main__":
    main()
