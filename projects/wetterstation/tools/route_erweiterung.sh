#!/bin/sh
# Ventilerweiterung komplett neu erzeugen und routen (überschreibt das Board!).
# Braucht: Python mit pcbnew (KiCad 10), Java, Freerouting 1.9 (Pfad in FREEROUTING);
# ohne Bildschirm mit xvfb-run davor.
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_erweiterung.sh
# Läuft KiCad in einem Container ohne Java: STEP=vor bzw. STEP=nach getrennt
# aufrufen und Freerouting dazwischen außerhalb starten (Befehl siehe unten).
set -e
cd "$(dirname "$0")/.."
K=kicad
B=$K/ventilerweiterung
if [ "${STEP:-alle}" != nach ]; then
  kicad-cli sch export netlist -o $B.net $B.kicad_sch
  python3 tools/make_erweiterung.py $B.net --force
  python3 -c "import pcbnew; b=pcbnew.LoadBoard('$B.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, '$K/erw.dsn')"
fi
if [ "${STEP:-alle}" = alle ]; then
  java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de $K/erw.dsn -do $K/erw.ses -mp ${FR_PASSES:-100} -oit ${FR_OIT:-1} -da
fi
if [ "${STEP:-alle}" != vor ]; then
  python3 ../../tools/import_ses.py $B.kicad_pcb $K/erw.ses $K/erw_routed.kicad_pcb
  python3 -c "
import sys
sys.path.insert(0, 'tools')
import make_erweiterung
make_erweiterung.configure()
import finish_board
sys.argv = ['finish_board', '$K/erw_routed.kicad_pcb', '$B.kicad_pcb']
finish_board.main()
"
# Bauteilreferenzen im Bestückungsdruck überlappungsfrei neben die Bauteile setzen
  python3 ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
  rm -f $K/erw.dsn $K/erw.ses $K/erw_routed.kicad_pcb $K/erw_routed.kicad_pro $B.net
fi
