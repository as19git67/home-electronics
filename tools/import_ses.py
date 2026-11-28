"""
Übernimmt das Ergebnis von Freerouting (.ses) in ein KiCad-Board, ohne die
KiCad-GUI (pcbnew.ImportSpecctraSES braucht in KiCad 7 ein offenes Board).

    python3 tools/import_ses.py board.kicad_pcb board.ses out.kicad_pcb [--skip NETZPRÄFIX ...]

Bereits vorhandene (gesperrte) Leiterbahnen bleiben; Netze mit einem der
--skip-Präfixe werden aus der .ses nicht übernommen (z. B. /AC = Netz, von Hand gelegt).
"""
import sys

import pcbnew
import sexpdata


def S(x):
    return x.value() if isinstance(x, sexpdata.Symbol) else x


def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and S(c[0]) == name]


def main():
    src, ses, out = sys.argv[1:4]
    skip = sys.argv[sys.argv.index("--skip") + 1:] if "--skip" in sys.argv else []
    board = pcbnew.LoadBoard(src)
    data = sexpdata.loads(open(ses).read())
    routes = kids(data, "routes")[0]
    res = kids(routes, "resolution")[0]
    per_mm = {"um": 1000.0, "mm": 1.0, "mil": 1 / 0.0254}[S(res[1])] * float(res[2])

    def p(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(float(x) / per_mm), pcbnew.FromMM(-float(y) / per_mm))

    vias = {}
    for ps in kids(kids(routes, "library_out")[0], "padstack") if kids(routes, "library_out") else []:
        name = S(ps[1])
        d = float(kids(kids(ps, "shape")[0], "circle")[0][2]) / per_mm
        vias[name] = d

    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu,
              **{f"In{i}.Cu": getattr(pcbnew, f"In{i}_Cu") for i in range(1, 31)}}
    n_w = n_v = 0
    for net in kids(kids(routes, "network_out")[0], "net"):
        name = S(net[1])
        if any(name.startswith(s) for s in skip):
            continue
        ni = board.FindNet(name)
        if ni is None:
            raise SystemExit(f"Netz fehlt im Board: {name}")
        for w in kids(net, "wire"):
            path = kids(w, "path")[0]
            layer, width = S(path[1]), float(path[2]) / per_mm
            xy = path[3:]
            pts = [p(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
            for a, b in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a)
                t.SetEnd(b)
                t.SetWidth(pcbnew.FromMM(width))
                t.SetLayer(layers[layer])
                t.SetNet(ni)
                board.Add(t)
                n_w += 1
        for v in kids(net, "via"):
            ps, x, y = S(v[1]), v[2], v[3]
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(p(x, y))
            via.SetWidth(pcbnew.FromMM(vias.get(ps, 0.6)))
            via.SetDrill(pcbnew.FromMM(0.3))
            via.SetNet(ni)
            board.Add(via)
            n_v += 1
    board.Save(out)
    print(f"{n_w} Leiterbahnstücke, {n_v} Vias übernommen -> {out}")


if __name__ == "__main__":
    main()
