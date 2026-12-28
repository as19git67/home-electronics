// Abstandsring für den Schraubdom im Camdenboss CNMB (docs/gehaeuse-cnmb.md).
// Der Ring wird über den Dom gesteckt und hält die Platine auf Höhe des
// Wannenrands. Je Platine zwei Stück, dazu Blechschrauben 3,5 × 9,5 mm.
//   openscad --export-format binstl -o stl/cnmb_abstandsring.stl cnmb_abstandsring.scad
//
// Druck bei JLC3DP in Resin oder Nylon: Mindestgröße 5 × 5 × 5 mm, Löcher fallen
// bis 0,3 mm kleiner aus. Ausgerichtet mit der Auflage für die Platine nach unten.

/* [Gemessen am CNMB/6] */
abstand   = 3.8;   // Oberkante Dom bis Oberkante Wannenrand
dom_d     = 4.7;   // Außendurchmesser des Doms
dom_h     = 5.0;   // Höhe des Doms

/* [Ring] */
aussen    = 8.8;   // höchstens 9 mm Platz
spiel     = 0.4;   // im Durchmesser, Dom zu Ring
frei      = 0.5;   // Ring endet über dem Taschenboden, sitzt also sicher auf dem Dom
schraube  = 3.7;   // Durchgang für 3,5 mm; nicht größer, sonst fehlt die Auflage auf dem Dom

$fn = 128;
hoehe = abstand + dom_h - frei;
echo(hoehe = hoehe);

difference() {
    cylinder(d = aussen, h = hoehe);
    translate([0, 0, -1]) cylinder(d = schraube, h = hoehe + 2);
    translate([0, 0, abstand]) cylinder(d = dom_d + spiel, h = hoehe);
    // Einführfase am offenen Ende
    translate([0, 0, hoehe - 0.5])
        cylinder(d1 = dom_d + spiel, d2 = dom_d + spiel + 1.02, h = 0.51);
}
