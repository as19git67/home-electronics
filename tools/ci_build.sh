#!/bin/sh
# Ein Projekt bauen: KiCad-Dateien aus dem Code erzeugen, gegen den Stand im
# Repo prüfen und Fertigungsdaten exportieren.
#
#   sh tools/ci_build.sh projects/<name> [ausgabe-ordner]
#
# Läuft in der CI im Container kicad/kicad:10.0, lokal genauso (braucht uv und
# kicad-cli 10). Einstellungen pro Projekt in projects/<name>/ci.conf:
#   GENERATE   Befehl im Projektordner, der die KiCad-Dateien erzeugt (leer = keiner)
#   GENERATED  davon erzeugte Dateien, relativ zum Projektordner (werden verglichen)
#   BOARDS     Projektnamen in kicad/ (Standard: alle kicad/*.kicad_pro)
#   BOM_CHECK  "datei:board" – eingecheckte JLCPCB-Stückliste gegen die erzeugte prüfen
#   GERBER_LAYERS  Lagen für die Gerber (Standard: 2 Lagen, siehe unten)
#
# Exit-Code 1, wenn die erzeugten Dateien nicht zum eingecheckten Stand passen
# (Exporte werden trotzdem vollständig erzeugt).
set -eu
REPO=$(cd "$(dirname "$0")/.." && pwd)
PROJ=$(cd "${1:?Aufruf: ci_build.sh projects/<name> [ausgabe]}" && pwd)
NAME=$(basename "$PROJ")
OUT=$(mkdir -p "${2:-$REPO/out/$NAME}" && cd "${2:-$REPO/out/$NAME}" && pwd)
SUMMARY=${GITHUB_STEP_SUMMARY:-/dev/null}
find "$OUT" -mindepth 1 -delete

GENERATE="" GENERATED="" BOARDS="" BOM_CHECK=""
GERBER_LAYERS="F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
[ -f "$PROJ/ci.conf" ] && . "$PROJ/ci.conf"
cd "$PROJ"
[ -n "$BOARDS" ] || BOARDS=$(for p in kicad/*.kicad_pro; do basename "$p" .kicad_pro; done)

# Globale KiCad-Bibliothekstabellen anlegen, falls es noch keine gibt (frischer
# Container), sonst meldet der DRC jede Standardbibliothek als fehlend.
KVER=$(kicad-cli version | cut -d. -f1-2)
CFG=${KICAD_CONFIG_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/kicad/$KVER}
mkdir -p "$CFG"
for t in fp-lib-table sym-lib-table; do
  [ -f "$CFG/$t" ] || cp "/usr/share/kicad/template/$t" "$CFG/$t"
done

git rev-parse --git-dir >/dev/null || { echo "::error::Kein nutzbares git-Repository (safe.directory?)"; exit 2; }

echo "## $NAME" >> "$SUMMARY"
STALE=0
if [ -n "$GENERATE" ]; then
  echo "== $NAME: KiCad-Dateien aus dem Code erzeugen"
  sh -c "$GENERATE"

  # KiCad speichert im eigenen Format (Einrückung, Feldreihenfolge). Damit der
  # Vergleich mit den eingecheckten, in KiCad gespeicherten Dateien nur echte
  # Änderungen zeigt, die erzeugten Dateien einmal mit kicad-cli neu speichern.
  for f in $GENERATED; do
    case $f in
      *.kicad_sch) kicad-cli sch upgrade --force "$f" >/dev/null ;;
      *.kicad_pcb) kicad-cli pcb upgrade --force "$f" >/dev/null ;;
    esac
  done

  # Ignoriert: zufällige UUIDs, die KiCad beim Laden für Textfelder vergibt,
  # und die Zeile (embedded_fonts no), die nur der Editor schreibt.
  IGNORE='^[[:space:]]*\((uuid "[^"]*"|embedded_fonts no)\)$'
  if ! git -c core.quotepath=off diff --exit-code -I "$IGNORE" -- $GENERATED > "$OUT/abweichungen.diff"; then
    STALE=1
    echo "::error::$NAME: Die KiCad-Dateien im Repo passen nicht zum Code. '$GENERATE' im Projektordner ausführen und das Ergebnis einchecken (Details: abweichungen.diff im Artefakt)."
    git --no-pager diff --stat -I "$IGNORE" -- $GENERATED
    echo ":x: Die eingecheckten KiCad-Dateien passen **nicht** zum Code, siehe \`abweichungen.diff\`." >> "$SUMMARY"
  else
    rm "$OUT/abweichungen.diff"
    echo ":white_check_mark: Die eingecheckten KiCad-Dateien entsprechen dem Code." >> "$SUMMARY"
  fi
fi

for b in $BOARDS; do
  d="$OUT/$b"
  mkdir -p "$d/gerber"
  echo "== $NAME: Exporte für $b"
  if [ -f "kicad/$b.kicad_sch" ]; then
    kicad-cli sch export pdf -o "$d/$b-schaltplan.pdf" "kicad/$b.kicad_sch"
    kicad-cli sch erc --format report --severity-all -o "$d/$b-erc.rpt" "kicad/$b.kicad_sch" || true
  fi
  [ -f "kicad/$b.kicad_pcb" ] || continue
  kicad-cli pcb drc --schematic-parity --format report --severity-all -o "$d/$b-drc.rpt" "kicad/$b.kicad_pcb" || true
  kicad-cli pcb export gerbers --no-protel-ext --layers "$GERBER_LAYERS" -o "$d/gerber/" "kicad/$b.kicad_pcb" >/dev/null
  kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format pdf \
    -o "$d/gerber/" "kicad/$b.kicad_pcb" >/dev/null
  (cd "$d/gerber" && python3 -m zipfile -c "../$b-gerber.zip" ./*)
  # Platinen-PDF: Übersicht (alle Lagen übereinander) und je Lage eine Seite,
  # auf A4 mit Schriftfeld skaliert
  kicad-cli pcb export pdf --mode-single --scale 0 --include-border-title \
    --layers F.Cu,B.Cu,F.SilkS,B.SilkS,Edge.Cuts \
    -o "$d/$b-platine-uebersicht.pdf" "kicad/$b.kicad_pcb" >/dev/null
  kicad-cli pcb export pdf --mode-multipage --scale 0 --include-border-title --sketch-pads-on-fab-layers \
    --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Fab,B.Fab --common-layers Edge.Cuts \
    -o "$d/$b-platine-lagen.pdf" "kicad/$b.kicad_pcb" >/dev/null
  kicad-cli pcb render --side top --quality basic -w 1600 -h 1000 -o "$d/$b-oben.png" "kicad/$b.kicad_pcb" >/dev/null || true
  kicad-cli pcb render --side bottom --quality basic -w 1600 -h 1000 -o "$d/$b-unten.png" "kicad/$b.kicad_pcb" >/dev/null || true
  python3 "$REPO/tools/export_jlcpcb.py" "kicad/$b.kicad_pcb" "$d"
  {
    echo "<details><summary>$b: ERC/DRC</summary>"
    echo
    echo '```'
    cat "$d/$b-erc.rpt" "$d/$b-drc.rpt" 2>/dev/null | grep -E '^\*\* Found' || true
    echo '```'
    echo "</details>"
  } >> "$SUMMARY"
done

# Eingecheckte Stückliste gegen die frisch erzeugte prüfen (nur Hinweis)
if [ -n "$BOM_CHECK" ]; then
  file=${BOM_CHECK%%:*}; b=${BOM_CHECK#*:}
  if ! diff -u --strip-trailing-cr "$file" "$OUT/$b/$b-bom-jlcpcb.csv" > "$OUT/bom-abweichungen.diff"; then
    echo "::warning::$NAME: $file weicht von der Platine ab (bom-abweichungen.diff im Artefakt)."
    echo ":warning: \`$file\` weicht von der Platine ab, siehe \`bom-abweichungen.diff\`." >> "$SUMMARY"
  else
    rm "$OUT/bom-abweichungen.diff"
  fi
fi

exit $STALE
