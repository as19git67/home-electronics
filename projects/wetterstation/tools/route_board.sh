#!/bin/sh
# Platine komplett neu erzeugen und routen (überschreibt das Board!):
#   FREEROUTING=~/freerouting-1.9.0.jar sh tools/route_board.sh [Board]
# Board: wetterstation (Hauptplatine, Standard) oder ventilerweiterung
# (Bewässerungsplatine). Braucht: kicad-cli, ein Python mit pcbnew (KiCad 10)
# und sexpdata (KPY, sonst python3), Java, Freerouting 1.9 (Pfad in
# FREEROUTING); ohne Bildschirm mit xvfb-run davor. Dauer wenige Minuten.
# Schritte: Platzieren -> Freerouting -> GND-Flächen (finish_board) ->
# Bauteilreferenzen. Am Ende steht die Zahl der offenen Verbindungen (Soll 0).
set -e
cd "$(dirname "$0")/.."
N=${1:-wetterstation}
case $N in
  wetterstation) MAKE=make_board PASSES=${FR_PASSES:-25} ;;
  ventilerweiterung) MAKE=make_erweiterung PASSES=${FR_PASSES:-12} ;;
  *) echo "Unbekanntes Board: $N" >&2; exit 1 ;;
esac
KPY=${KPY:-python3}
B=kicad/$N
W=kicad/route_$N
mkdir -p "$W"
cp $B.kicad_pro "$W/pro"
kicad-cli sch export netlist -o "$W/net" $B.kicad_sch
$KPY tools/$MAKE.py "$W/net" --force
cp $B.kicad_pro "$W/pro"            # Netzklassen aus write_netclasses
$KPY tools/export_dsn.py $B.kicad_pcb "$W/board.dsn"
java -jar "${FREEROUTING:?Pfad zu freerouting-1.9.0.jar}" -de "$W/board.dsn" -do "$W/board.ses" -mp "$PASSES" -oit "${FR_OIT:-1}" -da
$KPY ../../tools/import_ses.py $B.kicad_pcb "$W/board.ses" "$W/routed.kicad_pcb"
$KPY tools/finish_board.py "$W/routed.kicad_pcb" $B.kicad_pcb $N
$KPY ../../tools/place_refs.py $B.kicad_pcb $B.kicad_pcb
kicad-cli pcb drc --severity-all --format report -o "$W/drc.rpt" $B.kicad_pcb >/dev/null || true
echo "Offene Verbindungen: $(grep -c '^\[unconnected_items\]' "$W/drc.rpt" || true)"
cp "$W/pro" $B.kicad_pro            # kicad-cli drc schreibt die Datei um
rm -rf "$W"
