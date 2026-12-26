#!/bin/sh
# Alle Druckteile des Lamellengehäuses als STL nach gehaeuse/stl/ exportieren.
# Braucht OpenSCAD (2021.01 oder neuer) im Pfad.
set -e
cd "$(dirname "$0")"
mkdir -p stl
for t in deckel ring sockel aufhaenger teller boden arm arm_latte regenhalter; do
  openscad -q -D "teil=\"$t\"" --export-format binstl -o "stl/$t.stl" lamellengehaeuse.scad &
done
wait
