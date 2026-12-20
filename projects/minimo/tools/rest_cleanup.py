"""
Hilfen für die Restrunden (route_board.sh, MP2759-Variante):

    python3 rest_cleanup.py ids board.kicad_pcb ids.json      # UUIDs aller Bahnen/Vias merken
    python3 rest_cleanup.py dedup board.kicad_pcb              # doppelte Vias gleichen Netzes weg, Flächen füllen
    python3 rest_cleanup.py rmnew board.kicad_pcb drc.rpt ids.json
        # nur neu hinzugekommene Bahnen/Vias mit DRC-Fehler entfernen; die
        # Bahnen von Freerouting bleiben stehen
    python3 rest_cleanup.py dangling board.kicad_pcb drc.rpt
        # lose Enden (ungenutzte Fan-out-Vias und Stiche der Bausteine) entfernen
    python3 rest_cleanup.py thermal board.kicad_pcb drc.rpt
        # Pads mit starved_thermal (Stege nur in eine Flächeninsel, die Vias
        # ringsum abschneiden) voll an die Fläche anbinden
"""
import json
import re
import sys

import pcbnew

BAD = ("copper_edge_clearance", "clearance", "shorting_items", "tracks_crossing", "hole_clearance",
       "items_not_allowed",
       "hole_to_hole", "track_dangling", "via_dangling")


def main():
    cmd, board = sys.argv[1], sys.argv[2]
    b = pcbnew.LoadBoard(board)
    if cmd == "ids":
        json.dump([t.m_Uuid.AsString() for t in b.GetTracks()], open(sys.argv[3], "w"))
        return
    rm = []
    if cmd == "dedup":
        seen = []
        for t in b.GetTracks():
            if t.GetClass() != "PCB_VIA":
                continue
            p = t.GetPosition()
            if any(abs(x - p.x) < 200000 and abs(y - p.y) < 200000 and n == t.GetNetname() for x, y, n in seen):
                rm.append(t)
            else:
                seen.append((p.x, p.y, t.GetNetname()))
    elif cmd == "rmnew":
        txt = open(sys.argv[3]).read()
        old = set(json.load(open(sys.argv[4])))
        hits = []
        for blk in re.split(r"\n(?=\[)", txt):
            if blk.split("]")[0][1:] in BAD:
                for x, y in re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:Track|Via)", blk):
                    hits.append(pcbnew.VECTOR2I(int(float(x) * 1e6), int(float(y) * 1e6)))
        for t in b.GetTracks():
            if t.m_Uuid.AsString() not in old and not t.IsLocked() and any(t.HitTest(p, 20000) for p in hits):
                rm.append(t)
    elif cmd == "dangling":
        # Kandidaten aus der DRC (Lage und bei Bahnen die Länge), jeder wird nur
        # entfernt, wenn die Zahl offener Verbindungen gleich bleibt
        txt = open(sys.argv[3]).read()
        vias, tracks = [], []
        for blk in re.split(r"\n(?=\[)", txt):
            kind = blk.split("]")[0][1:]
            if kind == "via_dangling":
                vias += [(float(x), float(y)) for x, y in
                         re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): Via", blk)[:1]]
            elif kind == "track_dangling":
                tracks += [(float(x), float(y), float(ln)) for x, y, ln in re.findall(
                    r"@\(([\d.]+) mm, ([\d.]+) mm\): Track \[[^\]]*\] on \S+, length ([\d.]+) mm", blk)[:1]]
        cand = []
        for t in b.GetTracks():
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                if any(abs(p.x / 1e6 - x) < 0.002 and abs(p.y / 1e6 - y) < 0.002 for x, y in vias):
                    cand.append(t)
            elif any(abs(t.GetLength() / 1e6 - ln) < 0.002 and t.HitTest(
                    pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)), 2000) for x, y, ln in tracks):
                cand.append(t)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.BuildConnectivity()
        base = b.GetConnectivity().GetUnconnectedCount(True)
        for t in cand:
            b.Remove(t)
            b.BuildConnectivity()
            if b.GetConnectivity().GetUnconnectedCount(True) > base:
                b.Add(t)
                b.BuildConnectivity()
            else:
                rm.append(t)
        print(f"dangling: {len(rm)} von {len(cand)} entfernt")
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.Save(board)
        return
    if cmd == "thermal":
        n = 0
        for blk in re.split(r"\n(?=\[)", open(sys.argv[3]).read()):
            if not blk.startswith("[starved_thermal]"):
                continue
            for num, ref in re.findall(r"[Pp]ad (\S+) \[[^\]]*\] of (\S+)", blk)[:1]:
                for p in b.FindFootprintByReference(ref).Pads():
                    if p.GetNumber() == num:
                        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
                        n += 1
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.Save(board)
        print(f"thermal: {n} Pads voll angebunden")
        return
    for t in rm:
        b.Remove(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(board)
    print(f"{cmd}: {len(rm)} entfernt")


if __name__ == "__main__":
    main()
