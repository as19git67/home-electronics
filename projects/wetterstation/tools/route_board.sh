#!/bin/sh
# Hauptplatine komplett neu erzeugen und routen (überschreibt das Board!).
# Braucht: Python mit pcbnew (KiCad 10), Java, Freerouting 1.9 (Pfad in FREEROUTING);
# ohne Bildschirm mit xvfb-run davor.
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
set -e
cd "$(dirname "$0")/.."
K=kicad
B=$K/wetterstation
kicad-cli sch export netlist -o $B.net $B.kicad_sch
python3 tools/make_board.py $B.net --force
python3 -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, '$K/board.dsn')"
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de $K/board.dsn -do $K/board.ses -mp ${FR_PASSES:-300} -oit ${FR_OIT:-1}
python3 ../../tools/import_ses.py $B.kicad_pcb $K/board.ses $K/routed.kicad_pcb
python3 tools/finish_board.py $K/routed.kicad_pcb $B.kicad_pcb
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
python3 ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
rm -f $K/board.dsn $K/board.ses $K/routed.kicad_pcb $K/routed.kicad_pro $B.net
