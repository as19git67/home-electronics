"""
Erzeugt aus der SKiDL-Schaltung einen einblättrigen KiCad-Schaltplan.

- Feste Bauteilpositionen (LAYOUT in badheizkoerper_ir.py) -> jeder Lauf
  erzeugt exakt dieselbe Datei (saubere Git-Diffs).
- Feste UUIDs aus den SKiDL-Tags -> stabile Verknüpfung zum Board.
- Verbindungen: direkte Leitung, wenn zwei Pins fluchten; sonst kurzer
  Stich mit Netz-Label bzw. Versorgungssymbol (GND, +5V, +3V3).
"""

from __future__ import annotations

import copy
import math
import os
import uuid
from pathlib import Path

import sexpdata
from sexpdata import Symbol

GRID = 2.54
STUB = 2.54
POWER_NETS = {"GND": "power:GND", "+5V": "power:+5V", "+3V3": "power:+3V3"}
NC_NET = "__NOCONNECT"
CUSTOM_LIB = "esp-hardware"   # gemeinsame Bibliothek aller Projekte in lib/kicad/
LIB_DIR = Path(__file__).resolve().parent.parent / "lib" / "kicad"

_PIN_TYPES = {
    "PWRIN": "power_in", "PWROUT": "power_out", "INPUT": "input", "OUTPUT": "output",
    "BIDIR": "bidirectional", "OPENCOLL": "open_collector", "PASSIVE": "passive",
    "TRISTATE": "tri_state", "NOCONNECT": "no_connect", "UNSPEC": "unspecified",
}


# ---------------------------------------------------------------------------
# S-Expression-Helfer
# ---------------------------------------------------------------------------
def _s(x):
    return x.value() if isinstance(x, Symbol) else x


def _kids(node, name):
    return [c for c in node if isinstance(c, list) and c and _s(c[0]) == name]


def _kid(node, name):
    k = _kids(node, name)
    return k[0] if k else None


def _uid(*parts) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(str(p) for p in parts)))


def _q(text: str) -> str:
    t = str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + t + '"'


def _f(v: float) -> str:
    v = round(v, 4)
    return str(int(v)) if v == int(v) else f"{v:g}"


# ---------------------------------------------------------------------------
# Symbolbibliotheken
# ---------------------------------------------------------------------------
class SymbolLibs:
    def __init__(self, sym_dir: Path, custom: dict[str, list] | None = None):
        self.dir = sym_dir
        self._files: dict[str, list] = {}
        self.custom = custom or {}

    def _lib(self, lib: str):
        if lib not in self._files:
            path = self.dir / f"{lib}.kicad_sym"
            self._files[lib] = sexpdata.loads(path.read_text())
        return self._files[lib]

    def get(self, lib_id: str) -> list:
        """Flaches (extends aufgelöstes) Symbol, umbenannt auf 'Lib:Name'."""
        if lib_id in self.custom:
            return copy.deepcopy(self.custom[lib_id])
        lib, name = lib_id.split(":", 1)
        syms = {_s(s[1]): s for s in _kids(self._lib(lib), "symbol")}
        sym = copy.deepcopy(syms[name])
        ext = _kid(sym, "extends")
        if ext:
            parent = copy.deepcopy(syms[_s(ext[1])])
            pname = _s(parent[1])
            child_props = {_s(p[1]): p for p in _kids(sym, "property")}
            new = [Symbol("symbol"), name]
            for el in parent[2:]:
                if isinstance(el, list) and _s(el[0]) == "property" and _s(el[1]) in child_props:
                    new.append(child_props.pop(_s(el[1])))
                elif isinstance(el, list) and _s(el[0]) == "symbol":
                    el[1] = _s(el[1]).replace(pname, name, 1)
                    new.append(el)
                else:
                    new.append(el)
            new.extend(child_props.values())
            sym = new
        sym[1] = lib_id
        return sym

    @staticmethod
    def pins(sym) -> dict[str, tuple[float, float, float]]:
        """Pinnummer -> (x, y, Winkel) in Bibliothekskoordinaten (y nach oben)."""
        out = {}
        for sub in _kids(sym, "symbol"):
            unit, style = (_s(sub[1]).rsplit("_", 2) + ["0", "1"])[1:3]
            if unit not in ("0", "1") or style not in ("0", "1"):
                continue
            for pin in _kids(sub, "pin"):
                at = _kid(pin, "at")
                num = _s(_kid(pin, "number")[1])
                out[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
        return out

    @staticmethod
    def bbox(sym):
        xs, ys = [], []

        def walk(node):
            for el in node:
                if not isinstance(el, list) or not el:
                    continue
                t = _s(el[0])
                if t in ("xy", "start", "end", "center", "mid") and len(el) >= 3:
                    xs.append(float(el[1]))
                    ys.append(float(el[2]))
                elif t == "pin":
                    at = _kid(el, "at")
                    ln = float(_kid(el, "length")[1])
                    a = math.radians(float(at[3]) if len(at) > 3 else 0)
                    xs.extend([float(at[1]), float(at[1]) + ln * math.cos(a)])
                    ys.extend([float(at[2]), float(at[2]) + ln * math.sin(a)])
                elif t not in ("property",):
                    walk(el)

        for sub in _kids(sym, "symbol"):
            walk(sub)
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (-2.54, -2.54, 2.54, 2.54)


# ---------------------------------------------------------------------------
# Geometrie
# ---------------------------------------------------------------------------
def _xf(px, py, x0, y0, rot, mirror_y=False):
    """Bibliothekskoordinaten -> Schaltplankoordinaten (y nach unten)."""
    if mirror_y:
        px = -px
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    return round(x0 + rx, 4), round(y0 - ry, 4)


def _outward(pin_angle, rot, mirror_y=False):
    """Richtung vom Pin-Anschlusspunkt weg vom Symbol, als Bildschirmwinkel."""
    a = pin_angle + 180.0
    if mirror_y:
        a = 180.0 - a
    a = (a + rot) % 360
    return round(a / 90) * 90 % 360  # 0=rechts, 90=oben, 180=links, 270=unten


def _step(x, y, ang, dist):
    dx = {0: dist, 180: -dist}.get(ang, 0)
    dy = {90: -dist, 270: dist}.get(ang, 0)
    return round(x + dx, 4), round(y + dy, 4)


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------
def write_schematic(circuit, layout, notes, out_path: Path, project: str,
                    title: str, paper: str = "A4", merge_library: bool = True,
                    source: str = "badheizkoerper_ir.py", label_nets=(),
                    dnp=(), variants=None):
    """
    dnp: Tags, die im Standard-Stand nicht bestückt werden.
    variants: Bestückungsvarianten (KiCad 10), {Variante: {Tag: {"dnp": bool,
    "Value": ..., "LCSC": ...}}} – nur die Abweichungen vom Standard.
    """
    variants = variants or {}
    sym_dir = Path(os.environ["KICAD_SYMBOL_DIR"])
    custom_syms = {}
    for part in circuit.parts:
        if getattr(part, "sym_sides", None) and CUSTOM_LIB + ":" + part.name not in custom_syms:
            custom_syms[f"{CUSTOM_LIB}:{part.name}"] = make_box_symbol(part)
    libs = SymbolLibs(sym_dir, custom_syms)
    root_uuid = _uid("kicad-root", project)

    parts = {p.tag: p for p in circuit.parts}
    missing = set(parts) - set(layout)
    if missing:
        raise ValueError(f"Keine Position in LAYOUT für: {sorted(missing)}")

    lib_syms: dict[str, list] = {}
    items: list[str] = []
    pin_points: dict[str, list] = {}   # Netz -> [(x, y, outward, ref)]

    def lib_id_of(part):
        if getattr(part, "sym_sides", None):
            return f"{CUSTOM_LIB}:{part.name}"
        return f"{os.path.basename(str(part.lib.filename)).removesuffix('.kicad_sym')}:{part.name}"

    # --- Bauteile ---------------------------------------------------------
    for tag, part in sorted(parts.items()):
        x, y, rot, *rest = layout[tag]
        mirror = any(r is True for r in rest)
        mode = next((r for r in rest if isinstance(r, str)), None)
        lid = lib_id_of(part)
        if lid not in lib_syms:
            lib_syms[lid] = libs.get(lid)
        sym = lib_syms[lid]
        pins = libs.pins(sym)

        x0, y0, x1, y1 = libs.bbox(sym)
        corners = [_xf(cx, cy, x, y, rot, mirror) for cx in (x0, x1) for cy in (y0, y1)]
        left = min(c[0] for c in corners)
        right = max(c[0] for c in corners)
        top = min(c[1] for c in corners)
        bottom = max(c[1] for c in corners)
        cx, midy = (left + right) / 2, (top + bottom) / 2

        if mode is None:
            outs = {_outward(pa, rot, mirror) for (_, _, pa) in pins.values()}
            mode = "AB" if len(pins) == 2 and outs <= {0, 180} else "R"

        # Spiegelung und 180°-Drehung kehren die angezeigte Justierung um
        flip = mirror != (rot in (90, 180))

        def just(display):
            if display == "center":
                return ""
            if flip:
                display = "right" if display == "left" else "left"
            return f" (justify {display})"

        if mode == "AB":
            fields = [(cx, top - 1.27, "center"), (cx, bottom + 2.54, "center")]
        elif mode == "A":
            fields = [(cx, top - 3.81, "center"), (cx, top - 1.27, "center")]
        elif mode == "RR":   # rechts, mit Platz für Versorgungssymbole an rechten Pins
            fields = [(right + 7.62, midy - 1.27, "left"), (right + 7.62, midy + 1.27, "left")]
        elif mode == "L":
            fields = [(left - 1.27, midy - 1.27, "right"), (left - 1.27, midy + 1.27, "right")]
        elif mode == "LT":   # links neben der oberen Ecke (Pins oben in der Mitte)
            fields = [(left - 1.27, top + 1.27, "right"), (left - 1.27, top + 3.81, "right")]
        else:
            fields = [(right + 1.27, midy - 1.27, "left"), (right + 1.27, midy + 1.27, "left")]

        su = _uid("sym", project, tag)
        props = [
            ("Reference", part.ref, *fields[0], False),
            ("Value", part.value, *fields[1], False),
            ("Footprint", part.footprint or "", x, y, "center", True),
            ("Datasheet", "", x, y, "center", True),
        ]
        # Zusatzfelder (z. B. LCSC-Teilenummer für die Bestückung bei JLCPCB)
        for fname, fval in sorted((getattr(part, "fields", None) or {}).items()):
            if fname in EXTRA_FIELDS and fval:
                props.append((fname, str(fval), x, y, "center", True))
        fang = 90 if rot % 180 == 90 else 0          # Text bleibt waagerecht
        prop_txt = "".join(
            f'\n    (property {_q(n)} {_q(v)} (at {_f(px)} {_f(py)} {fang})'
            f'\n      (effects (font (size 1.27 1.27)){just(j)}{" hide" if h else ""}))'
            for n, v, px, py, j, h in props
        )
        pin_txt = "".join(f'\n    (pin {_q(n)} (uuid {_uid("pin", su, n)}))' for n in sorted(pins))
        mirror_txt = " (mirror y)" if mirror else ""
        items.append(
            f'  (symbol (lib_id {_q(lid)}) (at {_f(x)} {_f(y)} {_f(rot)}){mirror_txt} (unit 1)'
            f'\n    (in_bom {"no" if getattr(part, "handloeten", False) else "yes"}) (on_board yes)'
            f' (dnp {"yes" if tag in dnp else "no"})'
            f'\n    (uuid {su}){prop_txt}{pin_txt}'
            f'\n    (instances (project {_q(project)} (path "/{root_uuid}" (reference {_q(part.ref)}) (unit 1)'
            f'{_variant_txt(tag, variants)})))'
            f'\n  )'
        )

        for pin in part.pins:
            px, py, pa = pins[str(pin.num)]
            sx, sy = _xf(px, py, x, y, rot, mirror)
            net = pin.net.name if pin.net else NC_NET
            entry = (sx, sy, _outward(pa, rot, mirror), part.ref)
            lst = pin_points.setdefault(net, [])
            if not any(e[:2] == entry[:2] for e in lst):   # gestapelte Pins (z. B. USB-C GND)
                lst.append(entry)

    # --- Verbindungen -----------------------------------------------------
    pwr_count = 0

    def junction(pt):
        items.append(f'  (junction (at {_f(pt[0])} {_f(pt[1])}) (diameter 0) (color 0 0 0 0)'
                     f' (uuid {_uid("junction", pt)}))')

    def wire(a, b):
        items.append(
            f'  (wire (pts (xy {_f(a[0])} {_f(a[1])}) (xy {_f(b[0])} {_f(b[1])}))'
            f' (stroke (width 0) (type default)) (uuid {_uid("wire", a, b)}))'
        )

    for net in sorted(pin_points):
        pts = sorted(pin_points[net])
        if net == NC_NET:
            for sx, sy, _, ref in pts:
                items.append(f'  (no_connect (at {_f(sx)} {_f(sy)}) (uuid {_uid("nc", sx, sy)}))')
            continue

        # label_nets: immer mit Label zeichnen -> fester Netzname im Layout (DRC-Regeln)
        if net not in POWER_NETS and net not in label_nets and _route_direct(pts, wire, junction):
            continue

        if net in POWER_NETS:
            others = [e for n2, lst in pin_points.items() if n2 != net for e in lst]
            pts = _merge_power_pins(pts, wire, others)

        for sx, sy, ang, ref in pts:
            ex, ey = _step(sx, sy, ang, STUB)
            if ref != "__merged__":
                wire((sx, sy), (ex, ey))
            else:
                ex, ey = sx, sy
            if net in POWER_NETS:
                pwr_count += 1
                lid = POWER_NETS[net]
                if lid not in lib_syms:
                    lib_syms[lid] = libs.get(lid)
                ground = net == "GND"
                # Versorgung zeigt nach oben, GND nach unten (Symbol-Grundlage)
                rot = {
                    True: {270: 0, 90: 180, 0: 90, 180: 270},
                    False: {90: 0, 270: 180, 0: 270, 180: 90},
                }[ground][ang]
                pref = f"#PWR{pwr_count:02d}"
                pu = _uid("pwr", project, net, sx, sy)
                vx, vy = _step(ex, ey, ang, 3.81 if ang in (0, 180) else 5.08)
                if ang in (0, 180):
                    vy -= 0.0
                vang = 90 if rot % 180 == 90 else 0
                vjust = {0: "left", 180: "right"}.get(ang, "")
                vhide = " hide" if (ground and ang in (0, 180)) else ""
                items.append(
                    f'  (symbol (lib_id {_q(lid)}) (at {_f(ex)} {_f(ey)} {_f(rot)}) (unit 1)'
                    f'\n    (in_bom yes) (on_board yes) (dnp no) (uuid {pu})'
                    f'\n    (property "Reference" {_q(pref)} (at {_f(ex)} {_f(ey)} 0)'
                    f' (effects (font (size 1.27 1.27)) hide))'
                    f'\n    (property "Value" {_q(net)} (at {_f(vx)} {_f(vy)} {vang})'
                    f' (effects (font (size 1.27 1.27)){" (justify " + vjust + ")" if vjust else ""}{vhide}))'
                    f'\n    (property "Footprint" "" (at {_f(ex)} {_f(ey)} 0) (effects (font (size 1.27 1.27)) hide))'
                    f'\n    (property "Datasheet" "" (at {_f(ex)} {_f(ey)} 0) (effects (font (size 1.27 1.27)) hide))'
                    f'\n    (pin "1" (uuid {_uid("pin", pu)}))'
                    f'\n    (instances (project {_q(project)} (path "/{root_uuid}" (reference {_q(pref)}) (unit 1))))'
                    f'\n  )'
                )
            else:
                just = "right" if ang in (180, 270) else "left"
                items.append(
                    f'  (label {_q(net)} (at {_f(ex)} {_f(ey)} {ang})'
                    f' (effects (font (size 1.27 1.27)) (justify {just} bottom))'
                    f' (uuid {_uid("label", net, ex, ey)}))'
                )

    # --- Blocktitel und Hinweise -----------------------------------------
    for i, (x, y, text, size) in enumerate(notes):
        items.append(
            f'  (text {_q(text)} (at {_f(x)} {_f(y)} 0)'
            f' (effects (font (size {_f(size)} {_f(size)}){" bold" if size > 1.6 else ""}) (justify left bottom))'
            f' (uuid {_uid("text", i, text)}))'
        )

    lib_txt = "\n".join("    " + sexpdata.dumps(s) for _, s in sorted(lib_syms.items()))
    out = (
        f"(kicad_sch (version 20230121) (generator eeschema)\n"
        f"  (uuid {root_uuid})\n"
        f'  (paper "{paper}")\n'
        f"  (title_block (title {_q(title)}) (rev \"\")"
        f' (comment 1 "Erzeugt aus {source} - Änderungen im Code machen, nicht hier")'
        # ${VARIANT}: Name der gewählten Bestückungsvariante (KiCad 10), beim
        # Standard-Stand leer bzw. per kicad-cli -D VARIANT=... gesetzt
        + (' (comment 2 "Bestückungsvariante: ${VARIANT}")' if variants else "")
        + ")\n"
        f"  (lib_symbols\n{lib_txt}\n  )\n"
        + "\n".join(items)
        + '\n  (sheet_instances (path "/" (page "1")))\n)\n'
    )
    out_path.write_text(out)
    write_symbol_library(LIB_DIR / f"{CUSTOM_LIB}.kicad_sym", custom_syms, merge_library)


# ---------------------------------------------------------------------------
# Direkte Leitungen statt Labels, wo die Geometrie es hergibt
# ---------------------------------------------------------------------------
def _variant_txt(tag, variants) -> str:
    """Abweichungen einer Bestückungsvariante (KiCad 10) für eine Symbolinstanz."""
    out = ""
    for name in sorted(variants):
        diff = variants[name].get(tag)
        if not diff:
            continue
        txt = f" (variant (name {_q(name)})"
        if "dnp" in diff:
            txt += f' (dnp {"yes" if diff["dnp"] else "no"})'
        for fname in sorted(k for k in diff if k != "dnp"):
            txt += f" (field (name {_q(fname)}) (value {_q(diff[fname])}))"
        out += txt + ")"
    return out


def _route_direct(pts, wire, junction) -> bool:
    """
    1) Zwei fluchtende, zueinander zeigende Pins -> gerade Leitung.
       Weitere Pins, die senkrecht auf diese Leitung zeigen -> Abzweig mit Punkt.
    2) Genau zwei benachbarte Pins mit gleicher Richtung (z. B. D+/D-)
       -> Stiche plus Querverbindung.
    """
    def facing(a, b):
        (ax, ay, aa, _), (bx, by, ba, _) = a, b
        if ay == by and aa == 0 and ba == 180 and ax < bx:
            return True
        if ay == by and aa == 180 and ba == 0 and bx < ax:
            return True
        if ax == bx and aa == 270 and ba == 90 and ay < by:
            return True
        if ax == bx and aa == 90 and ba == 270 and by < ay:
            return True
        return False

    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            if not facing(a, b):
                continue
            rest = [p for p in pts if p is not a and p is not b]
            horiz = a[1] == b[1]
            lo, hi = sorted((a[0], b[0]) if horiz else (a[1], b[1]))
            branches = []
            for p in rest:
                if horiz and lo < p[0] < hi and ((p[2] == 90 and p[1] > a[1]) or (p[2] == 270 and p[1] < a[1])):
                    branches.append((p, (p[0], a[1])))
                elif not horiz and lo < p[1] < hi and ((p[2] == 180 and p[0] > a[0]) or (p[2] == 0 and p[0] < a[0])):
                    branches.append((p, (a[0], p[1])))
                else:
                    break
            else:
                # Hauptleitung an jedem Abzweig teilen – KiCad verbindet sonst nicht
                stops = sorted({a[:2], b[:2], *(tee for _, tee in branches)})
                for s0, s1 in zip(stops, stops[1:]):
                    wire(s0, s1)
                for p, tee in branches:
                    wire(p[:2], tee)
                    junction(tee)
                return True

    if len(pts) == 2:
        (ax, ay, aa, _), (bx, by, ba, _) = pts
        if aa == ba and aa in (0, 180) and ax == bx and abs(ay - by) <= 5.08:
            ea, eb = _step(ax, ay, aa, STUB), _step(bx, by, ba, STUB)
            wire((ax, ay), ea); wire((bx, by), eb); wire(ea, eb)
            return True
        if aa == ba and aa in (90, 270) and ay == by and abs(ax - bx) <= 5.08:
            ea, eb = _step(ax, ay, aa, STUB), _step(bx, by, ba, STUB)
            wire((ax, ay), ea); wire((bx, by), eb); wire(ea, eb)
            return True
    return False


def _merge_power_pins(pts, wire, others=()):
    """Benachbarte Pins (<= 7,62 mm) mit gleicher Richtung -> ein Symbol.
    others: Pins anderer Netze; liegt einer dazwischen, wird nicht verbunden
    (die Sammelleitung liefe sonst über dessen Anschluss)."""
    out, used = [], set()

    def blocked(a, b):
        for o in others:
            if o[2] != a[2]:
                continue
            if a[2] in (90, 270) and o[1] == a[1] and min(a[0], b[0]) < o[0] < max(a[0], b[0]):
                return True
            if a[2] in (0, 180) and o[0] == a[0] and min(a[1], b[1]) < o[1] < max(a[1], b[1]):
                return True
        return False

    for i, a in enumerate(pts):
        if i in used:
            continue
        group = [a]
        for j, b in enumerate(pts[i + 1:], i + 1):
            if j in used or b[2] != a[2]:
                continue
            same_line = (a[2] in (90, 270) and a[1] == b[1]) or (a[2] in (0, 180) and a[0] == b[0])
            if (same_line and max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 7.63
                    and not blocked(group[-1], b)):
                group.append(b)
                used.add(j)
        if len(group) == 1:
            out.append(a)
            continue
        ends = [_step(p[0], p[1], p[2], STUB) for p in group]
        for p, e in zip(group, ends):
            wire(p[:2], e)
        ends.sort()
        for e0, e1 in zip(ends, ends[1:]):
            wire(e0, e1)
        mx = ends[len(ends) // 2] if len(ends) > 2 else ends[-1]
        out.append((mx[0], mx[1], a[2], "__merged__"))
    return out


# ---------------------------------------------------------------------------
# Gegenprobe mit KiCad selbst
# ---------------------------------------------------------------------------
def find_kicad_cli():
    import shutil
    for cand in (shutil.which("kicad-cli"),
                 "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"):
        if cand and Path(cand).exists():
            return cand
    return None


def verify_with_kicad(circuit, sch_path: Path) -> bool | None:
    """
    Lässt kicad-cli die Netzliste aus dem erzeugten Schaltplan exportieren und
    vergleicht sie mit der SKiDL-Schaltung. None = kicad-cli nicht gefunden.
    """
    import subprocess
    import tempfile

    cli = find_kicad_cli()
    if not cli:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        net_file = Path(tmp) / "check.net"
        subprocess.run([cli, "sch", "export", "netlist", "-o", str(net_file), str(sch_path)],
                       check=True, capture_output=True)
        text = net_file.read_text()

    want, nc_want = {}, set()
    for p in circuit.parts:
        for pin in p.pins:
            name = pin.net.name if pin.net else NC_NET
            if name == NC_NET:
                nc_want.add((p.ref, str(pin.num)))
            else:
                want.setdefault(name, set()).add((p.ref, str(pin.num)))
    want_sets = {frozenset(v) for v in want.values()}

    parsed = parse_kicad_netlist(text)
    if parsed is None:
        print("  WARNUNG: keine Netze aus der KiCad-Netzliste gelesen – Format unbekannt?")
        return None
    have, nc_have = parsed

    ok = want_sets == have and nc_want == nc_have
    if not ok:
        for n in sorted(map(sorted, want_sets - have)):
            print("  fehlt/abweichend im Schaltplan:", n)
        for n in sorted(map(sorted, have - want_sets)):
            print("  nur im Schaltplan:", n)
    return ok


def parse_kicad_netlist(text: str):
    """(Netze, offene Pins) aus einer KiCad-Netzliste – unabhängig von der
    Formatierung (KiCad 7 kompakt, neuere Versionen mehrzeilig)."""
    tree = sexpdata.loads(text)
    nets_node = _kid(tree, "nets") or []
    have, nc_have = set(), set()
    for net in _kids(nets_node, "net"):
        name_node = _kid(net, "name")
        name = str(_s(name_node[1])) if name_node else ""
        nodes = set()
        for node in _kids(net, "node"):
            ref = str(_s(_kid(node, "ref")[1]))
            pin = str(_s(_kid(node, "pin")[1]))
            if not ref.startswith("#"):
                nodes.add((ref, pin))
        if not nodes:
            continue
        if name.startswith("unconnected"):
            nc_have |= nodes
        else:
            have.add(frozenset(nodes))
    return (have, nc_have) if have else None


# ---------------------------------------------------------------------------
# KiCad-Projektdatei
# ---------------------------------------------------------------------------
# Felder, die aus SKiDL (part.fields) in den Schaltplan übernommen werden
EXTRA_FIELDS = ("LCSC",)


def write_project_file(kicad_dir: Path, project: str) -> bool:
    """
    Legt eine minimale .kicad_pro an, falls noch keine existiert.
    KiCad ergänzt beim ersten Öffnen alle Standardeinstellungen. Eine
    vorhandene Datei (mit deinen Einstellungen) wird nie überschrieben.
    """
    import json

    pro = kicad_dir / f"{project}.kicad_pro"
    if pro.exists():
        return False
    data = {
        "meta": {"filename": pro.name, "version": 1},
        "sheets": [[_uid("kicad-root", project), "Root"]],
        "text_variables": {},
    }
    pro.write_text(json.dumps(data, indent=2) + "\n")
    return True


def write_lib_tables(kicad_dir: Path):
    """Projekt-Bibliothekstabellen anlegen (nur falls noch nicht vorhanden).
    Sie verweisen relativ auf die gemeinsame Bibliothek in lib/kicad/."""
    rel = Path(os.path.relpath(LIB_DIR, kicad_dir)).as_posix()
    fp = kicad_dir / "fp-lib-table"
    if not fp.exists():
        fp.write_text(
            '(fp_lib_table\n  (version 7)\n'
            f'  (lib (name "{CUSTOM_LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{CUSTOM_LIB}.pretty")'
            '(options "")(descr "Gemeinsame Footprints (lib/kicad)"))\n)\n')
    sym = kicad_dir / "sym-lib-table"
    if not sym.exists():
        sym.write_text(
            '(sym_lib_table\n  (version 7)\n'
            f'  (lib (name "{CUSTOM_LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{CUSTOM_LIB}.kicad_sym")'
            '(options "")(descr "Gemeinsame Symbole (lib/kicad, erzeugt)"))\n)\n')


def write_symbol_library(path: Path, custom_syms: dict, merge: bool = False):
    """
    Selbst gezeichnete Symbole zusätzlich als Bibliothek ablegen.
    merge=True behält vorhandene Symbole (die Bibliothek teilen sich alle Projekte).
    """
    by_name = {}
    if merge and path.exists():
        for node in sexpdata.loads(path.read_text())[1:]:
            if isinstance(node, list) and node and _s(node[0]) == "symbol":
                by_name[node[1]] = sexpdata.dumps(node)
    for lid, sym in custom_syms.items():
        s = copy.deepcopy(sym)
        s[1] = lid.split(":", 1)[1]
        by_name[s[1]] = sexpdata.dumps(s)
    syms = ["  " + by_name[n] for n in sorted(by_name)]
    path.write_text("(kicad_symbol_lib (version 20220914) (generator esp-hardware)\n"
                    + "\n".join(syms) + "\n)\n")


# ---------------------------------------------------------------------------
# Eigene Symbole (für Bauteile ohne KiCad-Bibliothekssymbol)
# ---------------------------------------------------------------------------
def make_box_symbol(part) -> list:
    """
    Rechteck-Symbol aus den SKiDL-Pins. part.sym_sides legt fest, welche
    Pinnummern links, rechts, oben und unten liegen (Reihenfolge = Anordnung).
    """
    sides = part.sym_sides
    pins = {str(p.num): p for p in part.pins}
    n_lr = max(len(sides.get("left", [])), len(sides.get("right", [])))
    n_tb = max(len(sides.get("top", [])), len(sides.get("bottom", [])))
    h = max(n_lr + 1, 3) * GRID / 2
    h = math.ceil(h / GRID) * GRID
    w = max(n_tb + 1, 6) * GRID / 2
    w = math.ceil(w / GRID) * GRID

    def pin_txt(num, x, y, ang):
        p = pins[num]
        ptype = _PIN_TYPES.get(str(p.func).split(".")[-1], "passive")
        return (f'(pin {ptype} line (at {_f(x)} {_f(y)} {ang}) (length 2.54) '
                f'(name {_q(p.name)} (effects (font (size 1.27 1.27)))) '
                f'(number {_q(num)} (effects (font (size 1.27 1.27)))))')

    body, pin_items = [], []
    for i, num in enumerate(sides.get("left", [])):
        pin_items.append(pin_txt(num, -w - GRID, h - GRID * (i + 1), 0))
    for i, num in enumerate(sides.get("right", [])):
        pin_items.append(pin_txt(num, w + GRID, h - GRID * (i + 1), 180))
    for i, num in enumerate(sides.get("bottom", [])):
        pin_items.append(pin_txt(num, -w + GRID * (i + 1), -h - GRID, 90))
    for i, num in enumerate(sides.get("top", [])):
        pin_items.append(pin_txt(num, -w + GRID * (i + 1), h + GRID, 270))
    missing = set(pins) - {n for side in sides.values() for n in side}
    if missing:
        raise ValueError(f"{part.name}: Pins ohne Seite im Symbol: {sorted(missing)}")

    name = part.name
    text = (
        f'(symbol "{CUSTOM_LIB}:{name}" (in_bom yes) (on_board yes)'
        f' (property "Reference" "U" (at 0 {_f(h + 1.27)} 0) (effects (font (size 1.27 1.27))))'
        f' (property "Value" {_q(name)} (at 0 {_f(-h - 1.27)} 0) (effects (font (size 1.27 1.27))))'
        f' (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
        f' (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
        f' (symbol "{name}_0_1" (rectangle (start {_f(-w)} {_f(h)}) (end {_f(w)} {_f(-h)})'
        f' (stroke (width 0.254) (type default)) (fill (type background))))'
        f' (symbol "{name}_1_1" {" ".join(pin_items)}))'
    )
    return sexpdata.loads(text)
