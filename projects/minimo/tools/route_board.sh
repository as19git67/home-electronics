#!/bin/sh
# Hauptplatine neu erzeugen und routen (überschreibt das Board!).
# Braucht: kicad-cli und ein Python mit pcbnew (KiCad 10) und sexpdata (KPY, sonst python3),
# python3 mit numpy (Rasterrouter), uv, Java, Freerouting 1.9 (Pfad in FREEROUTING),
# ohne Bildschirm mit xvfb-run davor. Dauer rund 1,5 Stunden (Freerouting ca. 1 h).
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
# Testvariante mit Lader MP2759A (kicad/hauptplatine_mp2759.kicad_pcb):
#   MINIMO_LADER=mp2759 FREEROUTING=... sh tools/route_board.sh
# Schritte: Platzieren (make_board) -> Freerouting -> Flächen füllen/Anbindung (finish_board,
# fanout_planes) -> Kurzschlüsse laut DRC entfernen (remove_shorts) -> Reste mit Rasterrouter
# (rest_dump/rest_route/rest_filter/rest_apply) -> Flächen füllen.
# Freerouting auf einem schon (teil)gerouteten Stand hängt: immer von vorn routen.
# MP2759-Variante: make_board setzt die festen Layout-Bausteine (tools/drv_block.py) und
# nutzt den Pin-Tausch aus kicad/pin_swap_mp2759.json; neu berechnen mit
#   python3 tools/pin_swap.py <platzierte Platine> kicad/hauptplatine_mp2759.net kicad/pin_swap_mp2759.json
# danach Schaltplan neu erzeugen (uv run hauptplatine.py --mp2759) und erneut routen.
set -e
cd "$(dirname "$0")/.."
K=kicad
if [ "${MINIMO_LADER:-}" = mp2759 ]; then B=$K/hauptplatine_mp2759; else B=$K/hauptplatine; fi
KPY=${KPY:-python3}
mkdir -p out
drc() { kicad-cli pcb drc --severity-all --format report -o "$2" "$1" || true; }
uv run --frozen python -c "import json, hauptplatine as h; json.dump(sorted(h.LAYOUT), open('out/tags.json', 'w'))"
kicad-cli sch export netlist -o $B.net $B.kicad_sch
$KPY tools/make_board.py $B.net out/tags.json --force
# GND-/VBAT-Pads schon vor dem Routing mit Via an die Innenlagen (gesperrt)
$KPY tools/fanout_planes.py --vorab $B.kicad_pcb $B.kicad_pcb
$KPY -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, 'out/board.dsn')"
# MP2759-Variante: 40 Durchgänge (mit 25 blieb nach dem Umbau von J10 eine Leitung offen)
PASSES=25; [ "${MINIMO_LADER:-}" = mp2759 ] && PASSES=40
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de out/board.dsn -do out/board.ses -mp ${FR_PASSES:-$PASSES}   # dauert rund eine Stunde
$KPY ../../tools/import_ses.py $B.kicad_pcb out/board.ses out/routed.kicad_pcb
$KPY tools/finish_board.py out/routed.kicad_pcb out/finished.kicad_pcb
$KPY tools/fanout_planes.py out/finished.kicad_pcb out/final.kicad_pcb
# DRC braucht die Netzklassen aus der .kicad_pro
cp $B.kicad_pro out/final.kicad_pro
drc out/final.kicad_pcb out/drc.rpt
$KPY tools/remove_shorts.py out/final.kicad_pcb out/drc.rpt out/final2.kicad_pcb
cp $B.kicad_pro out/final2.kicad_pro
drc out/final2.kicad_pcb out/drc.rpt
if [ "${MINIMO_LADER:-}" = mp2759 ]; then
  # MP2759-Variante: drei Runden Rasterrouter; nach jeder Runde nur die eigenen
  # neuen Bahnen mit DRC-Fehler wieder weg (Freerouting-Bahnen bleiben)
  R=out/final2.kicad_pcb
  for i in 1 2 3; do
    $KPY tools/rest_dump.py $R out/obstacles.json
    $KPY tools/rest_cleanup.py ids $R out/ids.json
    REST_RES=${REST_RES:-0.05} python3 tools/rest_route.py out/obstacles.json out/drc.rpt out/rest.json
    $KPY tools/rest_apply.py $R out/rest.json $R
    $KPY tools/rest_cleanup.py dedup $R
    drc $R out/drc.rpt
    $KPY tools/rest_cleanup.py rmnew $R out/drc.rpt out/ids.json
    drc $R out/drc.rpt
    echo "Runde $i: $(grep -c '^\[unconnected_items\]' out/drc.rpt) offen"
  done
  # ungenutzte Fan-out-Vias und lose Stiche weg (nur wenn nichts aufgeht)
  for i in 1 2 3; do
    drc $R out/drc.rpt
    $KPY tools/rest_cleanup.py dangling $R out/drc.rpt
  done
  drc $R out/drc.rpt
  $KPY tools/rest_cleanup.py thermal $R out/drc.rpt
  cp $R $B.kicad_pcb
  rm -f $B.net out/board.dsn out/board.ses out/routed.kicad_pcb out/routed.kicad_pro out/finished.kicad_pcb
  exit 0
fi
# Reste mit dem Rasterrouter (A*, alle Signallagen, Vias); Tabu für Stellen mit DRC-Fehlern
$KPY tools/rest_dump.py out/final2.kicad_pcb out/obstacles.json
python3 tools/rest_route.py out/obstacles.json out/drc.rpt out/rest.json
$KPY tools/rest_apply.py out/final2.kicad_pcb out/rest.json out/rest.kicad_pcb
$KPY tools/finish_board.py out/rest.kicad_pcb out/rest_f.kicad_pcb
cp $B.kicad_pro out/rest_f.kicad_pro
drc out/rest_f.kicad_pcb out/drc_rest.rpt
python3 tools/rest_filter.py out/rest.json out/drc_rest.rpt out/rest2.json
$KPY tools/rest_apply.py out/final2.kicad_pcb out/rest2.json out/rest.kicad_pcb
$KPY tools/finish_board.py out/rest.kicad_pcb $B.kicad_pcb
rm -f $B.net out/board.dsn out/board.ses out/routed.kicad_pcb out/routed.kicad_pro out/finished.kicad_pcb
