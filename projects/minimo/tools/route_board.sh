#!/bin/sh
# Hauptplatine neu erzeugen und routen (überschreibt das Board!).
# Braucht: kicad-cli und ein Python mit pcbnew (KiCad 10) und sexpdata (KPY, sonst python3),
# python3 mit numpy (Rasterrouter), uv, Java, Freerouting 1.9 (Pfad in FREEROUTING),
# ohne Bildschirm mit xvfb-run davor. Dauer rund 1,5 Stunden (Freerouting ca. 1 h).
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
# Ergebnis: kicad/hauptplatine_mp2759.kicad_pcb (Lader MP2759A)
# Schritte: Platzieren (make_board) -> Freerouting -> Flächen füllen/Anbindung (finish_board,
# fanout_planes) -> Kurzschlüsse laut DRC entfernen (remove_shorts) -> Reste mit Rasterrouter
# (rest_dump/rest_route/rest_apply, eigene fehlerhafte Bahnen wieder weg) -> lose Enden weg.
# Freerouting auf einem schon (teil)gerouteten Stand hängt: immer von vorn routen.
# make_board setzt die festen Layout-Bausteine (tools/drv_block.py) und
# nutzt den Pin-Tausch aus kicad/pin_swap_mp2759.json; neu berechnen mit
#   python3 tools/pin_swap.py <platzierte Platine> kicad/hauptplatine_mp2759.net kicad/pin_swap_mp2759.json
# danach Schaltplan neu erzeugen (uv run hauptplatine.py) und erneut routen.
set -e
cd "$(dirname "$0")/.."
K=kicad
B=$K/hauptplatine_mp2759
KPY=${KPY:-python3}
mkdir -p out
drc() { kicad-cli pcb drc --severity-all --format report -o "$2" "$1" || true; }
uv run --frozen python -c "import json, hauptplatine as h; json.dump(sorted(h.LAYOUT), open('out/tags.json', 'w'))"
kicad-cli sch export netlist -o $B.net $B.kicad_sch
$KPY tools/make_board.py $B.net out/tags.json --force
# GND-/VBAT-Pads schon vor dem Routing mit Via an die Innenlagen (gesperrt)
$KPY tools/fanout_planes.py --vorab $B.kicad_pcb $B.kicad_pcb
$KPY -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, 'out/board.dsn')"
# Schaltknoten der Wandler nur auf der Bauteilseite, ohne Via (Datenblätter: SW kurz und breit)
python3 tools/dsn_layer_rules.py out/board.dsn /BUCK5V_SW /BUCK3V3_SW /CHG_SW
# 66 Durchgänge (mit 25 blieb nach dem Umbau von J10 eine Leitung offen, mit 40 und
# 45 nach dem Lautsprecherverstärker je 1-2; nach dem Umbau auf die Haube J10 2x3 und
# ohne Säulen-Sensoren blieben mit 55, 60, 65, 70, 72, 75, 78, 80, 85 je 1-7 offen,
# mit 66 keine)
PASSES=66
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
# Drei Runden Rasterrouter; nach jeder Runde nur die eigenen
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
# Noch offen: Rasterrouter mit Rip-up (fremde Bahnen dürfen weichen und werden
# neu verbunden), je Block drei Runden, danach wie oben aufräumen; höchstens
# vier Blöcke. Nach dem Umbau der Folientastatur blieb sonst je nach
# Durchgangszahl 1-6 offen.
for b in 1 2 3 4; do
  drc $R out/drc.rpt
  [ "$(grep -c '^\[unconnected_items\]' out/drc.rpt)" -eq 0 ] && break
  for i in 1 2 3; do
    $KPY tools/rest_dump.py $R out/obstacles.json
    $KPY tools/rest_cleanup.py ids $R out/ids.json
    REST_RIPUP=1 REST_RES=${REST_RES:-0.05} python3 tools/rest_route.py out/obstacles.json out/drc.rpt out/rest.json
    $KPY tools/rest_apply.py $R out/rest.json $R
    $KPY tools/rest_cleanup.py dedup $R
    drc $R out/drc.rpt
    $KPY tools/rest_cleanup.py rmnew $R out/drc.rpt out/ids.json
    drc $R out/drc.rpt
    echo "Rip-up $b.$i: $(grep -c '^\[unconnected_items\]' out/drc.rpt) offen"
  done
  for i in 1 2 3; do
    drc $R out/drc.rpt
    $KPY tools/rest_cleanup.py dangling $R out/drc.rpt
  done
  drc $R out/drc.rpt
  $KPY tools/rest_cleanup.py thermal $R out/drc.rpt
done
cp $R $B.kicad_pcb
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
$KPY ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
rm -f $B.net out/board.dsn out/board.ses out/routed.kicad_pcb out/routed.kicad_pro out/finished.kicad_pcb
