"""
Specctra-DSN für Freerouting schreiben, ohne die Kupferflächen des
Wandler-Bausteins (buck_block.py; Begründung dort unter HILFE).

    python3 tools/export_dsn.py board.kicad_pcb board.dsn
"""
import sys

import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
flaechen = [z for z in board.Zones() if not z.GetIsRuleArea()]   # Referenz behalten (pcbnew)
for z in flaechen:
    board.Remove(z)
if not pcbnew.ExportSpecctraDSN(board, sys.argv[2]):
    sys.exit("DSN-Export fehlgeschlagen")
