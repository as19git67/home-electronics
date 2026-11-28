"""Schritt 2 von route_rest: offene Verbindungen aus dem DRC-Bericht mit einem Rasterrouter
   (A*, alle Signallagen, Durchkontaktierungen) verbinden. Läuft mit normalem Python (numpy).
   python3 rest_route.py out/obstacles.json out/drc.rpt out/rest.json"""
import heapq, json, math, re, sys
import numpy as np

RES = 0.1
VIA_D, VIA_DRILL = 0.6, 0.3
VIA_COST = 25.0
EXP_MAX = int(__import__("os").environ.get("REST_EXP_MAX", 4_000_000))
obs = json.load(open(sys.argv[1]))
allx = [p[0] for e in obs["edge"] for p in e]; ally = [p[1] for e in obs["edge"] for p in e]
X0, Y0 = min(allx) - 1, min(ally) - 1
NX, NY = int((max(allx) + 1 - X0) / RES) + 2, int((max(ally) + 1 - Y0) / RES) + 2
names = {}
def nid(n):
    if n == "":
        return -2  # ohne Netz: blockiert für alle
    return names.setdefault(n, len(names) + 1)
LNAMES = obs.get("layers", ["F.Cu", "B.Cu"])
NL = len(LNAMES)
occ = [np.zeros((NY, NX), np.int32) for _ in range(NL)]

def paint(l, x0, y0, x1, y1, n):
    i0, i1 = max(int(math.floor((x0 - X0) / RES)), 0), min(int(math.ceil((x1 - X0) / RES)) + 1, NX)
    j0, j1 = max(int(math.floor((y0 - Y0) / RES)), 0), min(int(math.ceil((y1 - Y0) / RES)) + 1, NY)
    if i0 >= i1 or j0 >= j1:
        return
    a = occ[l][j0:j1, i0:i1]
    a[(a == 0)] = n
    a[(a != 0) & (a != n)] = -1 if n != -2 else -1

def paint_seg(l, x1, y1, x2, y2, w, n):
    d = math.hypot(x2 - x1, y2 - y1); k = max(int(d / 0.05), 1)
    for s in range(k + 1):
        x = x1 + (x2 - x1) * s / k; y = y1 + (y2 - y1) * s / k
        paint(l, x - w / 2, y - w / 2, x + w / 2, y + w / 2, n)

for n, on_l, x0, y0, x1, y1 in obs["pads"]:
    for l, on in enumerate(on_l):
        if on:
            paint(l, x0, y0, x1, y1, nid(n))
for n, l, x1, y1, x2, y2, w in obs["segs"]:
    paint_seg(l, x1, y1, x2, y2, w, nid(n))
for n, x, y, d in obs["vias"]:
    for l in range(NL):
        paint(l, x - d / 2, y - d / 2, x + d / 2, y + d / 2, nid(n))
for ring in obs["edge"]:
    for (xa, ya), (xb, yb) in zip(ring, ring[1:] + ring[:1]):
        for l in range(NL):
            paint_seg(l, xa, ya, xb, yb, 0.6, -2)

def dilate(m, r):
    out = m.copy()
    for ax in (0, 1):
        acc = out.copy()
        for s in range(1, r + 1):
            if ax == 0:
                acc[s:, :] |= out[:-s, :]; acc[:-s, :] |= out[s:, :]
            else:
                acc[:, s:] |= out[:, :-s]; acc[:, :-s] |= out[:, s:]
        out = acc
    return out

def cell(x, y):
    return int(round((x - X0) / RES)), int(round((y - Y0) / RES))

def width_of(net):
    return 0.25 if net in ("/VBAT", "+3V3") or "SW" in net else 0.2

def astar(n, net, starts, goals, w, clr):
    r = int(math.ceil((w / 2 + clr) / RES))
    rv = int(math.ceil((VIA_D / 2 + clr) / RES))
    blk = []
    other = []
    for l in range(NL):
        o = (occ[l] != 0) & (occ[l] != n)
        other.append(o)
        bl = dilate(o, r)
        bl &= ~(occ[l] == n)
        blk.append(bl)
    anyo = np.logical_or.reduce(other)
    vblk = dilate(anyo, rv) | np.logical_or.reduce([o == -2 for o in occ]) | anyo
    bk = [b.tobytes() for b in blk]; vb = vblk.tobytes()
    gset = {(l, i, j) for l, i, j in goals}
    gl = list(gset)
    def hfun(l, i, j):
        return min(max(abs(i - gi), abs(j - gj)) + 0.414 * min(abs(i - gi), abs(j - gj)) for _, gi, gj in gl[:4]) if len(gl) <= 4 else 0
    heap = []; g = {}; par = {}
    for s in starts:
        g[s] = 0.0; heapq.heappush(heap, (hfun(*s) * 1.3, 0.0, s))
    exp = 0
    nbr = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
           (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    while heap:
        f, gc, cur = heapq.heappop(heap)
        if gc > g.get(cur, 1e18) + 1e-9:
            continue
        if cur in gset:
            path = [cur]
            while cur in par:
                cur = par[cur]; path.append(cur)
            return path[::-1]
        exp += 1
        if exp > EXP_MAX:
            return None
        l, i, j = cur
        for di, dj, c in nbr:
            ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY):
                continue
            if bk[l][nj * NX + ni]:
                continue
            if di and dj and (bk[l][j * NX + ni] or bk[l][nj * NX + i]):
                continue
            nx = (l, ni, nj); ng = gc + c
            if ng < g.get(nx, 1e18):
                g[nx] = ng; par[nx] = cur
                heapq.heappush(heap, (ng + hfun(*nx) * 1.3, ng, nx))
        if not vb[j * NX + i]:
            for nl in range(NL):
                if nl == l:
                    continue
                nx = (nl, i, j); ng = gc + VIA_COST
                if ng < g.get(nx, 1e18):
                    g[nx] = ng; par[nx] = cur
                    heapq.heappush(heap, (ng + hfun(*nx) * 1.3, ng, nx))
    return None

# --- offene Verbindungen aus dem DRC-Bericht
txt = open(sys.argv[2]).read().split("Found")[0] if False else open(sys.argv[2]).read()
sec = txt[txt.index("unconnected pads"):] if "unconnected pads" in txt else ""
items = re.findall(r"\[unconnected_items\][^\n]*\n(?:\s+(?!@)[^\n]*\n)*?\s+@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]*)\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]*)", sec)
def layers(desc):
    if "PTH" in desc or "Via" in desc or "F.Cu - B.Cu" in desc:
        return list(range(NL))
    m = re.search(r"on ([A-Za-z0-9]+\.Cu)", desc)
    return [LNAMES.index(m.group(1))] if m and m.group(1) in LNAMES else [0]
jobs = []
for x1, y1, d1, x2, y2, d2 in items:
    net = re.search(r"\[([^\]]+)\]", d1).group(1)
    jobs.append((math.hypot(float(x1) - float(x2), float(y1) - float(y2)), net,
                 (float(x1), float(y1), layers(d1)), (float(x2), float(y2), layers(d2))))
# REST_MAX_DIST: nur kurze Verbindungen (Vorab-Routing an den IC-Pins vor Freerouting)
MAXD = float(__import__("os").environ.get("REST_MAX_DIST", "1e9"))
jobs = [j for j in jobs if j[0] <= MAXD]
jobs.sort(key=lambda j: j[0])
print(len(jobs), "offene Verbindungen")
res = {"segs": [], "vias": [], "failed": []}
for dist, net, a, bpt in jobs:
    n = nid(net); w = width_of(net)
    path = None
    # zuletzt mit Mindestmaßen (0,15 mm Bahn/Abstand) für das Ausfädeln an Feinraster-Pins
    for ww, clr in ((w, 0.2), (w, 0.16), (0.15, 0.15)):
        st = [(l,) + cell(a[0], a[1]) for l in a[2]]
        go = [(l,) + cell(bpt[0], bpt[1]) for l in bpt[2]]
        path = astar(n, net, st, go, ww, clr)
        if path:
            w = ww
            break
    if not path:
        res["failed"].append([net, a, bpt]); print("FEHLT", net, a[:2], bpt[:2], round(dist, 1)); continue
    pts = [(l, X0 + i * RES, Y0 + j * RES) for l, i, j in path]
    pts[0] = (pts[0][0], a[0], a[1]); pts[-1] = (pts[-1][0], bpt[0], bpt[1])
    # Strecken und Vias
    k = 0
    while k < len(pts) - 1:
        l, x, y = pts[k]
        if pts[k + 1][0] != l:
            res["vias"].append([net, x, y]); [paint(m, x - VIA_D / 2, y - VIA_D / 2, x + VIA_D / 2, y + VIA_D / 2, n) for m in range(NL)]
            k += 1; continue
        e = k + 1
        dx, dy = pts[e][1] - x, pts[e][2] - y
        while e + 1 < len(pts) and pts[e + 1][0] == l:
            ndx, ndy = pts[e + 1][1] - pts[e][1], pts[e + 1][2] - pts[e][2]
            if abs(ndx * dy - ndy * dx) > 1e-6 or ndx * dx + ndy * dy < 0 and False:
                break
            e += 1
        res["segs"].append([net, l, x, y, pts[e][1], pts[e][2], w]); paint_seg(l, x, y, pts[e][1], pts[e][2], w, n)
        k = e
    print("ok", net, round(dist, 1))
res["layers"] = LNAMES
json.dump(res, open(sys.argv[3], "w"))
print(len(jobs) - len(res["failed"]), "verbunden,", len(res["failed"]), "fehlen")
