"""Layout-Vorgaben der Wandler-Datenblätter an der fertigen Platine messen.

    python3 tools/layout_check.py kicad/hauptplatine_mp2759.kicad_pcb

Misst Pad-zu-Pad-Abstände (mm) und die Führung der Schaltknoten. Grenzen sind
Richtwerte aus den Layoutkapiteln (LMR33640 11.1, AP63200 S. 15, MP2759A
PCB Layout Guidelines): Eingangskondensatoren, Boot-Kondensator und
Rückkopplungsteiler nahe am Pin, SW kurz auf einer Lage ohne Via.
Exit-Code 1, wenn eine Grenze verletzt ist.
"""
import math
import sys

import pcbnew


def main(path):
    b = pcbnew.LoadBoard(path)
    fps = {f.GetReference(): f for f in b.GetFootprints()}

    def by_value(val):
        r = [ref for ref, f in fps.items() if f.GetValue() == val]
        return r[0] if r else None

    def pads(ref, net=None, name=None):
        out = []
        for p in fps[ref].Pads():
            if (net is None or p.GetNetname() == net) and (name is None or p.GetName() == name):
                q = p.GetPosition()
                out.append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
        return out

    def dist(a, c):
        return min(math.dist(x, y) for x in a for y in c)

    def sw_layers(net):
        lay, vias, length = set(), 0, 0.0
        for t in b.GetTracks():
            if t.GetNetname() != net:
                continue
            if t.GetClass() == "PCB_VIA":
                vias += 1
            else:
                lay.add(b.GetLayerName(t.GetLayer()))
                length += pcbnew.ToMM(t.GetLength())
        return sorted(lay), vias, length

    bad = 0

    def check(text, value, limit, unit="mm"):
        nonlocal bad
        ok = value <= limit
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {text}: {value:.1f} {unit} (Grenze {limit})")

    u5, u3 = by_value("LMR33640DDDA"), by_value("AP63200WU")
    for ref, pin_vin, pin_sw, pin_bst, pin_fb, vin_net, sw_net, bst_net, fb_net, fbmax in (
            (u5, "2", "8", "7", "5", "/VBAT", "/BUCK5V_SW", "/BUCK5V_BST", "/BUCK5V_FB", 5.0),
            (u3, "3", "5", "6", "1", "/VBAT", "/BUCK3V3_SW", "/BUCK3V3_BST", "/BUCK3V3_FB", 5.0)):
        if not ref:
            continue
        name = fps[ref].GetValue()
        vin, sw, bst, fb = (pads(ref, name=n) for n in (pin_vin, pin_sw, pin_bst, pin_fb))
        vin_caps = []
        for c, f in fps.items():
            if c == ref:
                continue
            nets = {p.GetNetname() for p in f.Pads()}
            if vin_net in nets and "GND" in nets and f.GetReference()[0] == "C":
                vin_caps.append((dist(vin, pads(c, vin_net)), c, f.GetValue()))
            if bst_net in nets:
                check(f"{name}: BST-Pad zu {c}", dist(bst, pads(c, bst_net)), 3.0)
            if sw_net in nets and f.GetReference()[0] == "L":
                check(f"{name}: SW-Pad zu {c}", dist(sw, pads(c, sw_net)), 6.0)
            if fb_net in nets and f.GetReference()[0] in "RC":
                check(f"{name}: FB-Pad zu {c} ({f.GetValue()})", dist(fb, pads(c, fb_net)), fbmax)
        vin_caps.sort()
        for (d, c, v), lim in zip(vin_caps, (3.0, 6.0)):   # nächster C <= 3 mm, zweiter <= 6 mm
            check(f"{name}: VIN-Pad zu {c} ({v})", d, lim)
        lay, vias, length = sw_layers(sw_net)
        check(f"{name}: Vias im Schaltknoten {sw_net} (Lagen {','.join(lay)})", vias, 0, "")
        check(f"{name}: Länge {sw_net}", length, 12.0)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
