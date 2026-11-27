#!/bin/sh
# Hauptplatine neu erzeugen und routen (überschreibt das Board!).
# Braucht: Python mit pcbnew (KiCad 10) und sexpdata, uv, Java, Freerouting 1.9
# (Pfad in FREEROUTING), ohne Bildschirm mit xvfb-run davor.
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
# Testvariante mit Lader MP2759A (kicad/hauptplatine_mp2759.kicad_pcb):
#   MINIMO_LADER=mp2759 FREEROUTING=... sh tools/route_board.sh
set -e
cd "$(dirname "$0")/.."
K=kicad
if [ "${MINIMO_LADER:-}" = mp2759 ]; then B=$K/hauptplatine_mp2759; else B=$K/hauptplatine; fi
mkdir -p out
uv run --frozen python -c "import json, hauptplatine as h; json.dump(sorted(h.LAYOUT), open('out/tags.json', 'w'))"
kicad-cli sch export netlist -o $B.net $B.kicad_sch
python3 tools/make_board.py $B.net out/tags.json --force
# GND-/VBAT-Pads schon vor dem Routing mit Via an die Innenlagen (gesperrt)
python3 tools/fanout_planes.py --vorab $B.kicad_pcb $B.kicad_pcb
python3 -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, 'out/board.dsn')"
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de out/board.dsn -do out/board.ses -mp ${FR_PASSES:-25}   # dauert rund eine Stunde
python3 ../../tools/import_ses.py $B.kicad_pcb out/board.ses out/routed.kicad_pcb
python3 tools/finish_board.py out/routed.kicad_pcb out/finished.kicad_pcb
python3 tools/fanout_planes.py out/finished.kicad_pcb $B.kicad_pcb
rm -f $B.net out/board.dsn out/board.ses out/routed.kicad_pcb out/routed.kicad_pro out/finished.kicad_pcb
