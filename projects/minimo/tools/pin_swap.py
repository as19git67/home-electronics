"""
STM32-Pins der Motoren so tauschen, dass die Leitungen zu den Treibern
kurz bleiben und sich möglichst wenig kreuzen.

Tauschbar ist, was die Firmware nur als Tabelle kennt:
- welcher der drei Pinsätze (Timer für PWM und Hall, ADC-Pins für die
  Strommessung) zu welchem Motor gehört,
- innerhalb eines Satzes die Reihenfolge der Phasen (PWM CH1-3, Hall
  CH1-3 am XOR-Eingang, die drei ADC-Pins),
- welcher nFAULT-Pin zu welchem Treiber gehört.

Bewertet wird an einer platzierten Platine: Länge der Luftlinien vom
STM32-Pin zum anderen Ende des Netzes plus ein Zuschlag je Kreuzung.
Ergebnis: pin_swap_mp2759.json, das hauptplatine.py liest.

    python3 tools/pin_swap.py board.kicad_pcb board.net pin_swap_mp2759.json
"""
import itertools
import json
import math
import sys
from pathlib import Path

import pcbnew
import sexpdata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CROSS = 6.0      # mm Zuschlag je Kreuzung
# Pinsätze wie in hauptplatine.py (Satz k gehört ohne Tausch zu Motor k+1)
SETS = [
    {"pwm": ("PA8", "PA9", "PA10"), "hall": ("PA15", "PB3", "PB10"), "cs": ("PC0", "PC1", "PB1")},
    {"pwm": ("PB6", "PC7", "PB9"), "hall": ("PB4", "PB5", "PB0"), "cs": ("PC3", "PA7", "PB13")},
    {"pwm": ("PB2", "PC2", "PC8"), "hall": ("PA0", "PA1", "PA2"), "cs": ("PA3", "PA6", "PB12")},
]
NFAULT = ("PC12", "PD2", "PC13")
TIMERS = [("TIM1", "TIM2"), ("TIM8", "TIM3"), ("TIM20", "TIM5")]
MOTORS = ("M1 Mähmotor", "M2 Rad links", "M3 Rad rechts")
DOC = Path(__file__).resolve().parents[1] / "docs" / "pinbelegung-mp2759.md"
NETS = {"pwm": "M{n}_PWM_{x}", "hall": "M{n}_H{k}", "cs": "M{n}_I{x}"}
IDENT = {"sets": [0, 1, 2], "perm": {}, "nfault": [0, 1, 2]}


def net_name(t, n, i):
    return NETS[t].format(n=n, x="ABC"[i], k=i + 1)


def mcu_pin_names(netfile):
    S = lambda x: x.value() if isinstance(x, sexpdata.Symbol) else x  # noqa: E731
    data = sexpdata.loads(Path(netfile).read_text())
    kid = lambda n, name: next((c for c in n if isinstance(c, list) and S(c[0]) == name), None)  # noqa: E731
    for lp in kid(data, "libparts")[1:]:
        if kid(lp, "part")[1] == "STM32G474VETx":
            return {kid(p, "num")[1]: kid(p, "name")[1] for p in kid(lp, "pins")[1:]}
    raise SystemExit("STM32 nicht in der Netzliste")


def positions(board, names):
    """Lage der STM32-Pins (nach Name) und der Gegenstellen je Netz."""
    mcu = next(f for f in board.GetFootprints() if f.GetValue().startswith("STM32G474"))
    pin_xy = {}
    for p in mcu.Pads():
        nm = names.get(p.GetNumber())
        if nm:
            q = p.GetPosition()
            pin_xy[nm] = (pcbnew.ToMM(q.x), pcbnew.ToMM(q.y))
    far = {}
    for f in board.GetFootprints():
        if f.GetReference() == mcu.GetReference():
            continue
        for p in f.Pads():
            n = p.GetNetname().lstrip("/")
            q = p.GetPosition()
            far.setdefault(n, []).append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    # Gegenstelle: nächster Pad des Netzes außerhalb des STM32 (RC-Glied oder Treiber)
    return pin_xy, far


def lines_of(cfg, pin_xy, far):
    out = []
    for n in (1, 2, 3):
        s = SETS[cfg["sets"][n - 1]]
        for t in ("pwm", "hall", "cs"):
            perm = cfg["perm"].get(f"m{n}_{t}", [0, 1, 2])
            for k, pin in enumerate(s[t]):
                net = net_name(t, n, perm[k])
                a = pin_xy[pin]
                b = min(far[net], key=lambda q: math.hypot(q[0] - a[0], q[1] - a[1]))
                out.append((a, b))
        a = pin_xy[NFAULT[cfg["nfault"][n - 1]]]
        net = f"M{n}_nFAULT"
        b = min(far[net], key=lambda q: math.hypot(q[0] - a[0], q[1] - a[1]))
        out.append((a, b))
    return out


def crosses(l1, l2):
    (a, b), (c, d) = l1, l2

    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def cost(cfg, pin_xy, far):
    ls = lines_of(cfg, pin_xy, far)
    length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in ls)
    x = sum(crosses(ls[i], ls[j]) for i in range(len(ls)) for j in range(i + 1, len(ls)))
    return length + CROSS * x, length, x


def optimise(pin_xy, far):
    perms = [list(p) for p in itertools.permutations(range(3))]
    best = None
    for sets in perms:
        for nf in perms:
            cfg = {"sets": sets, "perm": {}, "nfault": nf}
            c = cost(cfg, pin_xy, far)[0]
            improved = True
            while improved:
                improved = False
                for n in (1, 2, 3):
                    for t in ("pwm", "hall", "cs"):
                        key = f"m{n}_{t}"
                        for p in perms:
                            old = cfg["perm"].get(key, [0, 1, 2])
                            if p == old:
                                continue
                            cfg["perm"][key] = p
                            c2 = cost(cfg, pin_xy, far)[0]
                            if c2 < c - 1e-6:
                                c, improved = c2, True
                            else:
                                cfg["perm"][key] = old
            if best is None or c < best[0]:
                best = (c, json.loads(json.dumps(cfg)))
    return best[1]


def doc(cfg):
    rows = []
    for n in (1, 2, 3):
        si = cfg["sets"][n - 1]
        s = SETS[si]
        cells = []
        for t in ("pwm", "hall", "cs"):
            perm = cfg["perm"].get(f"m{n}_{t}", [0, 1, 2])
            inv = {perm[k]: pin for k, pin in enumerate(s[t])}
            cells.append(" ".join(inv[i] for i in range(3)))
        rows.append(f"| {MOTORS[n - 1]} | {TIMERS[si][0]}: {cells[0]} | {TIMERS[si][1]}: {cells[1]} "
                    f"| {cells[2]} | {NFAULT[cfg['nfault'][n - 1]]} |")
    return "\n".join([
        "# Pinbelegung Motoren, Hauptplatine",
        "",
        "Erzeugt von `tools/pin_swap.py` (nicht von Hand ändern). Die Pins sind gegenüber",
        "der ursprünglichen Belegung getauscht, damit die Platine vollständig routbar wird. Die",
        "Firmware muss diese Tabelle übernehmen. Reihenfolge je Spalte: Phase A B C,",
        "Hall H1 H2 H3, Strom IA IB IC.",
        "",
        "| Motor | PWM (INHA INHB INHC) | Hall (H1 H2 H3) | Strom (IA IB IC) | nFAULT |",
        "|---|---|---|---|---|",
        *rows, ""])


def main():
    board_f, net_f, out = sys.argv[1:4]
    board = pcbnew.LoadBoard(board_f)
    pin_xy, far = positions(board, mcu_pin_names(net_f))
    # Die Platine kann schon mit einem Tausch erzeugt sein: Netze sind die
    # gleichen, nur die STM32-Pins wechseln. Gegenstellen hängen nicht davon ab.
    c0 = cost(IDENT, pin_xy, far)
    cfg = optimise(pin_xy, far)
    c1 = cost(cfg, pin_xy, far)
    print(f"ohne Tausch: {c0[1]:.0f} mm, {c0[2]} Kreuzungen; "
          f"mit Tausch: {c1[1]:.0f} mm, {c1[2]} Kreuzungen")
    Path(out).write_text(json.dumps(cfg, indent=1) + "\n")
    DOC.write_text(doc(cfg))


if __name__ == "__main__":
    main()
