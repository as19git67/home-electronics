"""
Nach dem Autorouting: offene Leitungsenden entfernen, Flächen füllen
(In1 GND und In2 VBAT liegen schon im Board; auf F.Cu/B.Cu gibt es keine
Flächen, das vermeidet Inseln).

    python3 tools/finish_board.py routed.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew

sys.path.insert(0, __file__.rsplit("/", 1)[0])

_removed = []   # entfernte Objekte festhalten – sonst stürzt pcbnew beim Aufräumen ab


def remove_dangling(board):
    removed = 0
    while True:
        board.BuildConnectivity()
        conn = board.GetConnectivity()
        dead = [t for t in board.GetTracks()
                if t.GetClass() == "PCB_TRACK" and not t.IsLocked()
                and conn.TestTrackEndpointDangling(t, False)]
        if not dead:
            return removed
        for t in dead:
            board.Remove(t)
            _removed.append(t)
        removed += len(dead)


def main():
    src, out = sys.argv[1:3]
    mm = pcbnew.FromMM
    board = pcbnew.LoadBoard(src)
    print("offene Leitungsenden entfernt:", remove_dangling(board))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(out)
    print("Flächen gefüllt ->", out)


if __name__ == "__main__":
    main()
