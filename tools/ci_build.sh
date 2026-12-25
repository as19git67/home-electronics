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
#   STANDARD_VARIANT  Name des Standard-Stands, wenn der Schaltplan
#              Bestückungsvarianten hat (Standard: "Standard");
#              STANDARD_VARIANT_<platine> setzt ihn für eine einzelne Platine
#
# Bestückungsvarianten (KiCad 10, Design Variants) werden aus dem Schaltplan
# gelesen. Dann entsteht je Variante (Standard-Stand eingeschlossen) ein Ordner
# <platine>/varianten/<variante>/ mit Schaltplan-PDF (nicht bestückte Bauteile
# durchgestrichen), Stückliste und JLCPCB-Fertigungsdaten: mit FT_DIR aus dem
# Fabrication Toolkit (Unterordner fabrication-toolkit/, mit Drehkorrekturen),
# sonst aus export_jlcpcb.py mit den rohen KiCad-Drehungen.
#
# Umgebung: FT_DIR = Checkout des Plugins „Fabrication Toolkit“ (in der CI
# gesetzt). Dann läuft es für jede Platine über seine Kommandozeile, mit den
# Optionen aus kicad/fabrication-toolkit-options.json (wie in KiCad gespeichert).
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

GENERATE="" GENERATED="" BOARDS="" BOM_CHECK="" STANDARD_VARIANT="Standard"
GERBER_LAYERS="F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
[ -f "$PROJ/ci.conf" ] && . "$PROJ/ci.conf"
STANDARD_PROJEKT=$STANDARD_VARIANT
cd "$PROJ"
[ -n "$BOARDS" ] || BOARDS=$(for p in kicad/*.kicad_pro; do if [ -f "$p" ]; then basename "$p" .kicad_pro; fi; done)
if [ -z "$GENERATE" ] && [ -z "$BOARDS" ]; then
  echo "== $NAME: keine KiCad-Dateien, nichts zu bauen"
  echo "## $NAME" >> "$SUMMARY"
  echo "Noch keine Platine (nur Dokumentation)." >> "$SUMMARY"
  exit 0
fi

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
  varianten=""
  eval "STANDARD_VARIANT=\${STANDARD_VARIANT_$(printf %s "$b" | tr -c 'A-Za-z0-9_' _):-$STANDARD_PROJEKT}"
  mkdir -p "$d/gerber"
  echo "== $NAME: Exporte für $b"
  # Mit der KiCad-Version im Container öffnen und im aktuellen Format speichern
  # (Kopie in kicad-aktuell/). Meldet, wenn sich das Dateiformat dadurch ändert.
  mkdir -p "$d/kicad-aktuell"
  for f in "kicad/$b.kicad_sch" "kicad/$b.kicad_pcb"; do
    [ -f "$f" ] || continue
    cp "$f" "$d/kicad-aktuell/"
    c="$d/kicad-aktuell/$(basename "$f")"
    case $f in
      *.kicad_sch) kicad-cli sch upgrade --force "$c" >/dev/null ;;
      *.kicad_pcb) kicad-cli pcb upgrade --force "$c" >/dev/null ;;
    esac
    alt=$(grep -m1 -o '(version [0-9]*)' "$f" || true)
    neu=$(grep -m1 -o '(version [0-9]*)' "$c" || true)
    if [ "$alt" != "$neu" ]; then
      echo "::warning::$NAME: $f ist im Format $alt, KiCad $(kicad-cli version) speichert $neu (neu gespeichert in kicad-aktuell/)."
      echo ":warning: \`$f\`: Dateiformat $alt, aktuelles KiCad speichert $neu (siehe \`kicad-aktuell/\`)." >> "$SUMMARY"
    fi
  done
  if [ -f "kicad/$b.kicad_pro" ]; then cp "kicad/$b.kicad_pro" "$d/kicad-aktuell/"; fi

  if [ -f "kicad/$b.kicad_sch" ]; then
    kicad-cli sch export pdf -D "VARIANT=$STANDARD_VARIANT" -o "$d/$b-schaltplan.pdf" "kicad/$b.kicad_sch"
    kicad-cli sch erc --format report --severity-all -o "$d/$b-erc.rpt" "kicad/$b.kicad_sch" || true
    varianten=$(python3 - "kicad/$b.kicad_sch" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
print(" ".join(sorted(set(re.findall(r'\(variant\s+\(name "([^"\s]+)"\)', text)))))
PY
)
    if [ -n "$varianten" ]; then
      echo "== $NAME: Bestückungsvarianten für $b: $STANDARD_VARIANT (Standard) $varianten"
      echo "$b: je Bestückungsvariante Schaltplan-PDF und Stücklisten in \`$b/varianten/\` ($STANDARD_VARIANT, $varianten)." >> "$SUMMARY"
      for v in "" $varianten; do
        label=${v:-$STANDARD_VARIANT}
        vd="$d/varianten/$label"
        mkdir -p "$vd"
        if [ -n "$v" ]; then set -- --variant "$v"; else set --; fi
        # ${VARIANT} im Schriftfeld: beim Standard-Stand leer, daher setzen
        kicad-cli sch export pdf "$@" -D "VARIANT=$label" -o "$vd/$b-$label-schaltplan.pdf" "kicad/$b.kicad_sch" >/dev/null
        kicad-cli sch export bom "$@" --exclude-dnp --group-by "Value,Footprint,LCSC" \
          --fields 'Reference,Value,Footprint,LCSC,${QUANTITY}' --labels 'Referenz,Wert,Footprint,LCSC,Anzahl' \
          -o "$vd/$b-$label-stueckliste.csv" "kicad/$b.kicad_sch" >/dev/null
        if [ -f "kicad/$b.kicad_pcb" ]; then
          if [ -n "$v" ]; then
            python3 "$REPO/tools/export_jlcpcb.py" "kicad/$b.kicad_pcb" "$vd" "$v"
          else
            python3 "$REPO/tools/export_jlcpcb.py" "kicad/$b.kicad_pcb" "$vd"
            for k in bom cpl; do mv "$vd/$b-$k-jlcpcb.csv" "$vd/$b-$label-$k-jlcpcb.csv"; done
          fi
        fi
      done
    fi
  fi
  [ -f "kicad/$b.kicad_pcb" ] || continue
  kicad-cli pcb drc --schematic-parity --format report --severity-all -o "$d/$b-drc.rpt" "kicad/$b.kicad_pcb" || true
  kicad-cli pcb export gerbers --no-protel-ext --layers "$GERBER_LAYERS" -o "$d/gerber/" "kicad/$b.kicad_pcb" >/dev/null
  kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format pdf \
    -o "$d/gerber/" "kicad/$b.kicad_pcb" >/dev/null
  (cd "$d/gerber" && python3 -m zipfile -c "../$b-gerber.zip" ./*)
  # Platinen-PDF: Übersicht (alle Lagen übereinander) und je Lage eine Seite,
  # im Maßstab 1:1 auf A4 mit Schriftfeld (nicht auf die Seite skaliert, damit
  # ein Ausdruck mit 100 % maßhaltig ist) und mit 100-mm-Messlineal zur Kontrolle
  pdfdir=$(mktemp -d)
  python3 "$REPO/tools/pdf_messlineal.py" "kicad/$b.kicad_pcb" "$pdfdir/$b.kicad_pcb"
  [ -f "kicad/$b.kicad_pro" ] && cp "kicad/$b.kicad_pro" "$pdfdir/"
  kicad-cli pcb export pdf --mode-single --scale 1 --include-border-title \
    --layers F.Cu,B.Cu,F.SilkS,B.SilkS,Edge.Cuts,Dwgs.User \
    -o "$d/$b-platine-uebersicht.pdf" "$pdfdir/$b.kicad_pcb" >/dev/null
  kicad-cli pcb export pdf --mode-multipage --scale 1 --include-border-title --sketch-pads-on-fab-layers \
    --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Fab,B.Fab --common-layers Edge.Cuts,Dwgs.User \
    -o "$d/$b-platine-lagen.pdf" "$pdfdir/$b.kicad_pcb" >/dev/null
  rm -rf "$pdfdir"
  kicad-cli pcb render --side top --quality basic -w 1600 -h 1000 -o "$d/$b-oben.png" "kicad/$b.kicad_pcb" >/dev/null || true
  kicad-cli pcb render --side bottom --quality basic -w 1600 -h 1000 -o "$d/$b-unten.png" "kicad/$b.kicad_pcb" >/dev/null || true
  python3 "$REPO/tools/export_jlcpcb.py" "kicad/$b.kicad_pcb" "$d"

  # Plugin „Fabrication Toolkit“ (JLCPCB-Fertigungsdaten mit Drehkorrekturen)
  # auf einer Kopie des kicad-Ordners, damit nichts im Repo entsteht
  if [ -n "${FT_DIR:-}" ]; then
    tmp=$(mktemp -d)
    cp -r kicad/. "$tmp/"
    rm -rf "$tmp/production"
    ft_args=$(python3 - "kicad/fabrication-toolkit-options.json" <<'PY'
import json, sys
try:
    o = json.load(open(sys.argv[1]))
except FileNotFoundError:
    o = {"AUTO TRANSLATE": True, "AUTO FILL": True, "EXCLUDE DNP": True}
flags = {"AUTO TRANSLATE": "-t", "AUTO FILL": "-f", "EXCLUDE DNP": "-e",
         "EXTEND_EDGE_CUT": "-u1", "ALTERNATIVE_EDGE_CUT": "-u2", "ALL_ACTIVE_LAYERS": "-aaL"}
args = [f for k, f in flags.items() if o.get(k)]
if o.get("EXTRA_LAYERS"):
    args += ["-aL", o["EXTRA_LAYERS"]]
print(" ".join(args))
PY
)
    # Das Plugin kennt keine Bestückungsvarianten: je Variante auf einer Kopie
    # laufen lassen, in der die Variante als Standard gesetzt ist
    for v in "" $varianten; do
      echo "== $NAME: Fabrication Toolkit für $b ${v:-(Standard)} ($ft_args)"
      ziel="$d/fabrication-toolkit"
      if [ -n "$v" ]; then
        python3 "$REPO/tools/apply_variant.py" "kicad/$b.kicad_pcb" "$tmp/$b.kicad_pcb" "$v"
        ziel="$d/varianten/$v/fabrication-toolkit"
      fi
      rm -rf "$tmp/production"
      # shellcheck disable=SC2086
      (cd "$FT_DIR" && python3 -m plugins.cli -p "$tmp/$b.kicad_pcb" $ft_args -nI -nB 2>&1 | grep -v "^[0-9:]*: Debug:" || true)
      if [ -d "$tmp/production" ]; then
        mkdir -p "$ziel"
        cp -r "$tmp/production/." "$ziel/"
        if [ -z "$v" ] && [ -n "$varianten" ]; then
          mkdir -p "$d/varianten/$STANDARD_VARIANT/fabrication-toolkit"
          cp -r "$tmp/production/." "$d/varianten/$STANDARD_VARIANT/fabrication-toolkit/"
        fi
        # Mit Toolkit-Ausgabe die Bestückdaten ohne Drehkorrekturen weglassen,
        # damit sie nicht versehentlich bei JLCPCB landen
        if [ -n "$varianten" ]; then
          rm -f "$d/varianten/${v:-$STANDARD_VARIANT}/$b-${v:-$STANDARD_VARIANT}-"*-jlcpcb.csv
        fi
      else
        echo "::warning::$NAME: Fabrication Toolkit hat für $b ${v:-(Standard)} nichts erzeugt."
      fi
    done
    rm -rf "$tmp"
  fi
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
