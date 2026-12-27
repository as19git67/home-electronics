// Distanzhülse zwischen Schraubdom und Platine im Camdenboss CNMB
// (docs/gehaeuse-cnmb.md). Je Platine zwei Stück, dazu Blechschrauben 3,5 × 9,5 mm.
//   openscad --export-format binstl -o stl/cnmb_distanzhuelse.stl cnmb_distanzhuelse.scad
hoehe  = 3.8;   // gemessen: Oberkante Wannenrand bis Oberkante Dom
aussen = 6.0;   // Dom ist 5 mm dick; größer stößt an den erhöhten Wannenboden
innen  = 4.0;   // Schraube 3,5 mm
$fn = 96;

difference() {
    cylinder(d = aussen, h = hoehe);
    translate([0, 0, -1]) cylinder(d = innen, h = hoehe + 2);
}
