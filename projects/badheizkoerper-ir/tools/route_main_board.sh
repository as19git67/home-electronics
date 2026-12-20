#!/bin/sh
# Hauptplatine komplett neu erzeugen und routen (überschreibt das Board!).
# Braucht: Python mit pcbnew (KiCad 7), Java, Freerouting 1.9 (Pfad in FREEROUTING).
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_main_board.sh
set -e
cd "$(dirname "$0")/.."
K=kicad
kicad-cli sch export netlist -o $K/badheizkoerper-ir.net $K/badheizkoerper-ir.kicad_sch
python3 tools/make_main_board.py $K/badheizkoerper-ir.net --force
python3 -c "import pcbnew; b=pcbnew.LoadBoard('$K/badheizkoerper-ir.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, '$K/board.dsn')"
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de $K/board.dsn -do $K/board.ses -mp 150
python3 ../../tools/import_ses.py $K/badheizkoerper-ir.kicad_pcb $K/board.ses $K/routed.kicad_pcb --skip /AC
python3 tools/finish_main_board.py $K/routed.kicad_pcb $K/badheizkoerper-ir.kicad_pcb
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
python3 ../../tools/place_refs.py $K/badheizkoerper-ir.kicad_pcb $K/badheizkoerper-ir.kicad_pcb
rm -f $K/board.dsn $K/board.ses $K/routed.kicad_pcb
