"""Gezielte Nacharbeit wie von Hand: für jede offene Verbindung die fremden Bahnen
und Vias im Umkreis R um ihre Endpunkte wegräumen, die Verbindung zuerst und dann
die weggeräumten Netze neu routen (rest_route.py, feines Raster). Übernommen wird
nur, wenn danach weniger offen ist und keine neuen Fehler entstehen; sonst zurück.
Läuft mit KiCads Python, ruft kicad-cli und rest_route.py (uv, numpy) auf.
   python3 local_rip.py board.kicad_pcb arbeitsordner [R1,R2,...]"""
import os, re, shutil, subprocess, sys
import pcbnew

B, D = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
RADII = [float(r) for r in (sys.argv[3] if len(sys.argv) > 3 and B != "--rip" else "1.0,1.6,2.5").split(",")]
HERE = os.path.dirname(os.path.abspath(__file__))
if D and B != "--rip":
    os.makedirs(D, exist_ok=True)
ENV = dict(os.environ, REST_RES=os.environ.get("REST_RES", "0.025"), REST_WIN=os.environ.get("REST_WIN", "5"),
           REST_VIA_D=os.environ.get("REST_VIA_D", "0.5"), REST_EXP_MAX="3000000")
BAD = r"^\[(clearance|shorting_items|copper_edge_clearance|hole_to_hole|solder_mask_bridge|hole_clearance|items_not_allowed)\]"

def drc(board, rpt):
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "report", "--severity-all", "-o", rpt, board],
                   capture_output=True)
    t = open(rpt).read()
    return len(re.findall(r"^\[unconnected_items\]", t, re.M)), len(re.findall(BAD, t, re.M)), t

def pairs(t):
    return re.findall(r"\[unconnected_items\][^\n]*\n[^\n]*\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]*)\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]*)", t)

def rest(board, rpt, prio):
    o, j = os.path.join(D, "obst.json"), os.path.join(D, "rest.json")
    subprocess.run([sys.executable, os.path.join(HERE, "rest_dump.py"), board, o], capture_output=True)
    subprocess.run(["uv", "run", "--frozen", "--with", "numpy", "python", os.path.join(HERE, "rest_route.py"), o, rpt, j],
                   env=dict(ENV, REST_PRIO=prio), capture_output=True)
    subprocess.run([sys.executable, os.path.join(HERE, "rest_apply.py"), board, j, board], env=ENV, capture_output=True)
    # Flächen neu füllen, sonst meldet DRC Abstandsfehler zu den alten Füllungen
    subprocess.run([sys.executable, "-c", "import pcbnew, sys; b = pcbnew.LoadBoard(sys.argv[1]); "
                    "pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1])", board], capture_output=True)

def rip(src, dst, pts, net, R):
    """im eigenen Prozess (zweites LoadBoard bringt Swig durcheinander)"""
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--rip", src, dst, repr(pts), net, str(R)],
                       capture_output=True, text=True)
    nums = [l for l in r.stdout.splitlines() if l.strip().isdigit()]
    if not nums:
        print("rip-Fehler:", r.stderr[-800:], flush=True); return -1
    return int(nums[-1])

def rip_here(src, dst, pts, net, R):
    b = pcbnew.LoadBoard(src)
    kill = []
    for t in b.GetTracks():
        if t.GetNetname() == net or t.IsLocked():
            continue
        s, e = t.GetStart(), t.GetEnd()
        for px, py in pts:
            # Abstand Punkt-Strecke
            ax, ay, bx, by = s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6
            dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
            u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
            if ((px - ax - u * dx) ** 2 + (py - ay - u * dy) ** 2) ** 0.5 < R:
                kill.append(t); break
    for t in kill:
        b.Remove(t)
    b.Save(dst)
    return len(kill)

if sys.argv[1] == "--rip":
    import ast
    print(rip_here(sys.argv[2], sys.argv[3], ast.literal_eval(sys.argv[4]), sys.argv[5], float(sys.argv[6])))
    sys.exit(0)

pro = B[:-len(".kicad_pcb")] + ".kicad_pro"
n0, e0, t = drc(B, os.path.join(D, "drc.rpt"))
print(f"Start: {n0} offen, {e0} Fehler", flush=True)
done = set()
while True:
    todo = [p for p in pairs(t) if (p[0], p[1], p[3], p[4]) not in done]
    if not todo:
        break
    x1, y1, d1, x2, y2, d2 = todo[0]
    done.add((x1, y1, x2, y2))
    net = re.search(r"\[([^\]]+)\]", d1).group(1)
    pts = [(float(x1), float(y1)), (float(x2), float(y2))]
    for R in RADII:
        tmp = os.path.join(D, "try.kicad_pcb"); shutil.copy(pro, os.path.join(D, "try.kicad_pro"))
        k = rip(B, tmp, pts, net, R)
        if k < 0:
            continue
        rpt = os.path.join(D, "try.rpt")
        drc(tmp, rpt)
        for _ in range(2):
            rest(tmp, rpt, f"{x1},{y1}")
            n, e, tt = drc(tmp, rpt)
        kinds = sorted(set(re.findall(BAD, tt, re.M)))
        print(f"{net} R={R}: {k} weggeräumt -> {n} offen, {e} Fehler {kinds}", flush=True)
        if n < n0 and e <= e0:
            shutil.copy(tmp, B); n0, e0, t = n, e, tt
            print(f"  übernommen: {n0} offen", flush=True)
            done = set()   # neue Lage: alle Reste neu versuchen
            break
    else:
        continue
print(f"Ende: {n0} offen, {e0} Fehler")
