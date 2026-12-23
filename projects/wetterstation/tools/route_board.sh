#!/bin/sh
# Hauptplatine komplett neu erzeugen und routen (überschreibt das Board!).
# Braucht: kicad-cli, ein Python mit pcbnew (KiCad 10) und sexpdata (KPY, sonst
# python3), python3 mit numpy (Rasterrouter), Java, Freerouting 1.9 (Pfad in
# FREEROUTING); ohne Bildschirm mit xvfb-run davor. Dauer rund 30 Minuten.
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh
# Schritte: Platzieren (make_board, U1 als fester Baustein) -> Freerouting ->
# GND-Flächen (finish_board) -> Reste mit dem Rasterrouter aus
# projects/minimo/tools -> lose Enden weg.
set -e
cd "$(dirname "$0")/.."
K=kicad
B=$K/wetterstation
KPY=${KPY:-python3}
R=../minimo/tools
W=$K/rest
mkdir -p $W
cp $B.kicad_pro $W/pro.orig
kicad-cli sch export netlist -o $B.net $B.kicad_sch
$KPY tools/make_board.py $B.net --force
$KPY tools/export_dsn.py $B.kicad_pcb $K/board.dsn
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de $K/board.dsn -do $K/board.ses -mp ${FR_PASSES:-120} -oit ${FR_OIT:-1} -da
$KPY ../../tools/import_ses.py $B.kicad_pcb $K/board.ses $K/routed.kicad_pcb
$KPY tools/finish_board.py $K/routed.kicad_pcb $B.kicad_pcb
# write_netclasses (make_board) hat die Netzklassen gesetzt; kicad-cli drc
# schreibt die .kicad_pro um, deshalb jedes Mal zurücksetzen
cp $B.kicad_pro $W/pro
drc() { kicad-cli pcb drc --severity-all --format report -o $W/drc.rpt $B.kicad_pcb >/dev/null || true; cp $W/pro $B.kicad_pro; }
offen() { grep -c '^\[unconnected_items\]' $W/drc.rpt || true; }
drc
for i in 1 2 3 4; do
  [ "$(offen)" -eq 0 ] && break
  $KPY $R/rest_dump.py $B.kicad_pcb $W/obs.json
  $KPY tools/rest_prep.py $B.kicad_pcb $W/obs.json $W/drc.rpt
  $KPY $R/rest_cleanup.py ids $B.kicad_pcb $W/ids.json
  REST_RIPUP=$([ $i -gt 1 ] && echo 1 || echo 0) REST_RES=0.05 python3 $R/rest_route.py $W/obs.json $W/drc.rpt $W/rest.json
  $KPY $R/rest_apply.py $B.kicad_pcb $W/rest.json $B.kicad_pcb
  $KPY $R/rest_cleanup.py dedup $B.kicad_pcb
  drc
  $KPY $R/rest_cleanup.py rmnew $B.kicad_pcb $W/drc.rpt $W/ids.json
  drc
  echo "Restrouter Runde $i: $(offen) offen"
done
$KPY $R/rest_cleanup.py dangling $B.kicad_pcb $W/drc.rpt
drc
echo "Offene Verbindungen: $(offen)"
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
$KPY ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
cp $W/pro.orig $B.kicad_pro
rm -rf $W $K/board.dsn $K/board.ses $K/routed.kicad_pcb $K/routed.kicad_pro $B.net
