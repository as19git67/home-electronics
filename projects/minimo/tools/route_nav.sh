#!/bin/sh
# Nav-Platine neu erzeugen und vollautomatisch routen (überschreibt das Board!).
# Braucht: kicad-cli und ein Python mit pcbnew (KiCad 10) und sexpdata (KPY, sonst
# python3), Java 21, Freerouting 2.x (Pfad in FREEROUTING), uv.
#   FREEROUTING=~/freerouting-2.1.0.jar sh tools/route_nav.sh
# Freerouting läuft ohne GUI und ohne Nutzungsstatistik (Telemetrie aus).
# Dauer: wenige Minuten.
set -e
cd "$(dirname "$0")/.."
B=kicad/navplatine
KPY=${KPY:-python3}
mkdir -p out
kicad-cli sch export netlist -o out/navplatine.net $B.kicad_sch
$KPY tools/make_nav_board.py out/navplatine.net --force
$KPY -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, 'out/nav.dsn')"
FREEROUTING__USAGE_AND_DIAGNOSTIC_DATA__DISABLE_ANALYTICS=true \
java -jar "${FREEROUTING:?Pfad zu freerouting-2.x.jar}" -de out/nav.dsn -do out/nav.ses \
  -mp ${FR_PASSES:-100} --gui.enabled=false \
  --usage_and_diagnostic_data.disable_analytics=true
$KPY ../../tools/import_ses.py $B.kicad_pcb out/nav.ses out/nav_routed.kicad_pcb
$KPY tools/finish_nav_board.py out/nav_routed.kicad_pcb $B.kicad_pcb
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
$KPY ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
kicad-cli pcb drc --severity-all --format report -o out/nav_drc.rpt $B.kicad_pcb || true
echo "offen: $(grep -c '^\[unconnected_items\]' out/nav_drc.rpt)"
rm -f out/nav.dsn out/nav.ses out/nav_routed.kicad_pcb out/nav_routed.kicad_pro
