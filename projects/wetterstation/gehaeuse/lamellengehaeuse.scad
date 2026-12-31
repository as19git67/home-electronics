// Lamellengehäuse (Strahlungsschutz) für den Sensorkopf der Wetterstation.
//
// Aufbau von oben nach unten, Lage für Lage verschraubt:
//   Ring     deckt die Krempe der klaren Kuppel ab und klemmt sie fest; von unten
//            durch Deckel und vorhandene Krempenlöcher verschraubt
//   Sockel   hebt die Sensorplatine „Licht“ (VEML7700) unter der Kuppel aus dem Wasser
//   Deckel   mit Abläufen
//   Aufhaenger  geschlossener Teller, trägt die hängende Platine „Klima“ (SHT45)
//   Teller   mit Mittelloch (5 Stück)
//   Boden    geschlossen mit Ablauflöchern (hält Rückstrahlung vom Boden ab)
//   Arm      wahlweise mit flacher Platte für eine Dachlatte (arm_latte) oder mit
//            V-Nut und zwei Schlauchschellen für einen runden Mast (arm)
//   Regenhalter  trägt die Regenwippe auf der anderen Seite der Dachlatte
//
// Alle Teile drucken ohne Stützen in der exportierten Lage (Teller mit der
// Oberseite auf dem Druckbett, der Rand steigt dabei mit 45° an).
//
//   openscad -D 'teil="deckel"' -o deckel.stl lamellengehaeuse.scad
//   sh gehaeuse/export.sh      (alle STL-Dateien)
//
// Maße in mm. Zusammenbau: Oberseite des Deckels bei z = 0, nach unten negativ.

teil = "zusammenbau";   // deckel, ring, sockel, aufhaenger, teller, boden, arm, arm_latte,
                        // regenhalter, zusammenbau, schnitt, dachlatte (alles an der Latte)

/* [Lamellen] */
teller_d      = 110;    // Außendurchmesser der Teller
rand          = 14;     // Breite und Höhe des 45°-Rands
wand          = 2.0;    // Dicke der Teller
luft          = 10;     // lichter Abstand zwischen zwei Tellern
anzahl_teller = 5;      // Teller mit Mittelloch (dazu Deckel, Aufhänger, Boden)
mittelloch_d  = 40;

/* [Verschraubung: Blechschrauben 2,9 × 9,5 von unten in die Hülsen darüber] */
huelse_r       = 30;     // Lochkreisradius
huelse_d      = 10;     // angedruckte Abstandshülsen
// Löcher absichtlich mit Untermaß, nach dem Druck auf Maß bohren
blech_d       = 2.0;    // Kernloch für Blechschraube 2,9: aufbohren auf ca. 2,4
kern_t        = 8.5;    // Tiefe des Kernlochs in den Hülsen
schraube_loch = 2.8;    // Durchgangsloch: aufbohren auf 3,2 (bei M3 auf 3,4)
kopf_d        = 7;      // Senkung für den Schraubenkopf im Arm

/* [Kuppel mit Krempe (Acryl/PC klar), gemessen am gelieferten Teil] */
kuppel_d      = 81.5;   // Außendurchmesser der Halbkugel ohne Krempe
kuppel_wand   = 2.5;
krempe_d      = 107.6;  // Außendurchmesser der Krempe
krempe_dicke  = 2.8;
krempe_loch   = 4.2;    // sechs Löcher, gleichmäßig verteilt
krempe_lochkreis = 94.7;
krempe_spiel  = 1.0;    // je Seite
dichtung      = 1.0;    // Dichtung unter der Krempe, zusammengedrückt (Band 2 mm)
deckel_dicke  = 5;

/* [Abdeckring] */
ring_fuge     = 2.5;    // Abstand zur Kuppel: Platz für die Rundung am Übergang
ring_auflage  = 6.7;    // Dicke über der Krempe; Ring damit 10,2 mm hoch (Mindestmaß 10 mm bei JLC3DP)
ring_vorspann = 0.3;    // so weit drückt der Ring die Dichtung zusätzlich
ring_schrauben = 6;     // durch Deckel und Krempe: Blechschraube 2,9 × 13 oder M3 × 14
einsatz_d     = 4.0;    // Loch für M3-Einschmelzmutter
blech_winkel  = 15;     // Ring so weit drehen, dann passen die Kernlöcher
einsatz_t     = 6;      // Lochtiefe im Sockel
ring_loch_t   = 5.5;    // Lochtiefe im Ring, ab Oberseite der Krempe
ring_wand     = 4;      // Wand außen um die Krempe

/* [Platine Sensorkopf (tools/make_sensorkopf.py)] */
pl_b = 12; pl_l = 49.5; pl_d = 1.6;
pl_veml   = 31.5;       // Lage des VEML7700 ab der Spitze
pl_binder = 47;         // Kabelbinderlöcher ab der Spitze, bei ±3,5 mm
pl_spiel  = 0.4;
pl_trenn  = 25;         // Trennlinie zum Kürzen der Lichtplatine, ab der Spitze

/* [Sockel der Lichtplatine] */
sockel_h  = 8.6;        // Unterseite der Platine über dem Deckel; Sockel damit 10,2 mm hoch
sockel_fuss_b = 30.4;   // Fuß: Mindestmaß 30 × 30 × 10 mm für ASA bei JLC3DP
sockel_fuss_h = 3;
sockel_schrauben = [-3, 21];    // x-Lage, von unten
sockel_versatz = 4.5;   // y-Lage; über Kreuz je 2 Löcher für M3 und für Blechschrauben
ablauf_r  = 33;

/* [Zugentlastung: Schlitze für Kabelbinder] */
binder_b  = 4;
binder_d  = 2;
kabel_d   = 6;

/* [Arm und Mast] */
arm_l        = 105;     // Gehäusemitte bis Vorderkante Mastplatte
arm_b        = 28;
arm_dicke    = 9;
mast_h       = 60;
mast_b       = 44;
mast_dicke   = 22;
nut_b        = 28;      // Öffnung der V-Nut (Mast ca. Ø 25–50 mm)
schelle_b    = 14;      // Schlauchschelle, Bandbreite 12 mm
schelle_d    = 3;

/* [Dachlatte] */
latte_b      = 48;      // nur zur Ansicht; Breitseite mindestens 44 mm (= mast_b)
latte_d      = 24;      // nur zur Ansicht
platte_d     = 10;      // Dicke der Platte an der Latte
holz_loch    = 4.5;     // für Holzschrauben 4,5: aufbohren auf 5

/* [Regenwippe] */
regen_b       = 120;    // Grundfläche, lange Seite quer zum Arm
regen_t       = 60;
regen_h       = 90;
regen_loch    = 135;    // Lochabstand der Laschen
regen_abstand = 40;     // Platte bis Gehäusewand
regen_auflage = 3;      // so weit steht die Gehäusewand auf dem Rahmen

$fn = 128;
e = 0.01;
wv = wand * sqrt(2);                    // senkrechte Dicke des 45°-Rands
raster = wand + luft;
huelse_boden = rand - wand + 2;         // Arm sitzt 2 mm unter dem Rand des Bodens
lochwinkel = [0, 120, 240];
krempe_r   = krempe_d / 2;
tasche_r   = krempe_r + krempe_spiel;               // Aussparung im Ring
schraube_r = krempe_lochkreis / 2;                  // durch die Löcher der Krempe
ring_r     = tasche_r + ring_wand;
ring_h     = krempe_dicke + dichtung - ring_vorspann + ring_auflage;
deckel_d   = 2 * (ring_r + 0.5 + rand);

// Lage der Teile im Zusammenbau (Oberseite)
z_aufh  = -(deckel_dicke + luft);
z_tell  = function(i) z_aufh - raster * (i + 1);
z_boden = z_tell(anzahl_teller);
z_arm   = z_boden - wand - huelse_boden;
// Jede Lage ist gegen die darüber um 60° gedreht: Hülsen und Löcher wechseln sich ab.
// Deckel 0°, Aufhänger 60°, Teller abwechselnd 0° und 60°, Boden zuletzt
w_tell  = function(i) 60 * (i % 2);

assert(norm([pl_veml, pl_b / 2, sockel_h + pl_d - dichtung]) < kuppel_d / 2 - kuppel_wand - 0.5,
       "Lichtplatine passt nicht in die Kuppel");
assert(norm([25, sockel_fuss_b / 2]) < ablauf_r - 1.5 - 1, "Sockelfuß verdeckt die Abläufe");
assert(ring_loch_t < ring_auflage - 0.6, "Schraubenloch durchstößt den Ring");
assert(schraube_r - einsatz_d / 2 - 1.2 > kuppel_d / 2 + ring_fuge, "Ring zu schmal neben den Schraubenlöchern");
assert(huelse_r - huelse_d / 2 > mittelloch_d / 2, "Hülsen ragen ins Mittelloch");
assert(kern_t < luft && kern_t >= 9.5 - wand, "Kernloch passt nicht zur Schraube 2,9 × 9,5");
assert(rand > raster, "Rand kürzer als das Raster: seitlicher Lichteinfall");
assert(4 + pl_l < (anzahl_teller + 1) * raster - wand - 5, "Platine stößt am Boden an");
echo(deckel_d = deckel_d, ring_d = 2 * ring_r, ring_h = ring_h);
echo(schrauben_2_9x9_5 = 3 * (anzahl_teller + 3) + 2, schrauben_2_9x13 = ring_schrauben, hoehe_ohne_kuppel = -z_arm + arm_dicke);

module huelsen(w = 0) for (a = lochwinkel) rotate(a + w) translate([huelse_r, 0, 0]) children();

// Teller, Oberseite bei z = 0; ri = Radius Mittelloch, h = Höhe der Hülsen, w = Winkel
// der Hülsen; die Löcher zum Anschrauben an die Lage darüber sitzen 60° daneben
module lamelle(d, ri, dicke, h, w = 0, loecher = true) {
    ra = d / 2; rf = ra - rand;
    difference() {
        union() {
            rotate_extrude() polygon([[ri, 0], [rf, 0], [ra, -rand], [ra - wv, -rand],
                                      [rf + dicke - wv, -dicke], [ri, -dicke]]);
            huelsen(w) translate([0, 0, -dicke - h]) cylinder(d = huelse_d, h = h + e);
        }
        huelsen(w) translate([0, 0, -dicke - h - 1]) cylinder(d = blech_d, h = kern_t + 1, $fn = 32);
        if (loecher) huelsen(w + 60) translate([0, 0, -dicke - 1]) cylinder(d = schraube_loch, h = dicke + 2, $fn = 32);
    }
}

module teller() lamelle(teller_d, mittelloch_d / 2, wand, luft);

module boden() difference() {
    lamelle(teller_d, 0, wand, huelse_boden);
    for (a = [0 : 60 : 300]) rotate(a + 30) translate([15, 0, -wand - 1]) cylinder(d = 4, h = wand + 2, $fn = 32);
    translate([0, 0, -wand - 1]) cylinder(d = 4, h = wand + 2, $fn = 32);
}

// Lasche: Platinenende 4 mm unter dem Teller, Rückseite liegt an der Lasche an
lasche_ende = 4 + pl_l - 44.6;          // endet vor den Lötaugen
module aufhaenger() difference() {
    union() {
        lamelle(teller_d, 0, wand, luft, 60);
        translate([-pl_d / 2 - 4, -8, -wand - lasche_ende]) cube([4, 16, lasche_ende + e]);
    }
    for (y = [-3.5, 3.5]) translate([-10, y, -wand - 4 - (pl_l - pl_binder)])
        rotate([0, 90, 0]) cylinder(d = 2.6, h = 12, $fn = 32);
    // Zugentlastung: Kabel liegt oben auf, Binder durch beide Schlitze (zwei Abgänge)
    for (a = [30, 330]) rotate(a) translate([34, 0, -wand - 1]) binderschlitze(wand + 2);
    // Kabeldurchgang: Kabel zur Station und Kabel zur Lichtplatine
    hull() for (y = [-4, 4]) translate([9, y, -wand - 1]) cylinder(d = 10, h = wand + 2, $fn = 48);
}

module binderschlitze(h) for (y = [-1, 1])
    translate([-binder_b / 2, y * (kabel_d / 2 + binder_d / 2) - binder_d / 2, 0]) cube([binder_b, binder_d, h]);

module deckel() difference() {
    lamelle(deckel_d, 0, deckel_dicke, luft, 0, false);
    // Schrauben für den Ring, Kopf unten im Trockenen
    ringschrauben() translate([0, 0, -deckel_dicke - 1]) cylinder(d = schraube_loch, h = deckel_dicke + 2, $fn = 32);
    // Kabel von unten durch den Sockel an die Lötaugen
    kabelschacht(-deckel_dicke - 1, deckel_dicke + 2);
    // Sockel, von unten verschraubt
    for (v = [1, -1]) sockelschrauben(v) translate([0, 0, -deckel_dicke - 1]) cylinder(d = schraube_loch, h = deckel_dicke + 2, $fn = 32);
    // Abläufe (und Belüftung) für Wasser unter der Kuppel, tropft auf den Aufhänger
    for (a = [60, 180, 300]) rotate(a) translate([ablauf_r, 0, -deckel_dicke - 1]) cylinder(d = 3, h = deckel_dicke + 2, $fn = 32);
}
// v = 1: Einschmelzmuttern M3, v = -1: Blechschrauben
module sockelschrauben(v) for (i = [0, 1])
    translate([sockel_schrauben[i], (i == 0 ? v : -v) * sockel_versatz, 0]) children();
module kabelschacht(z, h) translate([36 - pl_veml, -5, z]) cube([48.3 - 36, 10, h]);

// Sockel für die Lichtplatine, steht auf dem Deckel (Unterseite z = 0). Der Schacht
// ist ringsum geschlossen: Wasser auf dem Deckel kommt nicht an Platine und Kabel.
// Zur Spitze hin offen, die ungekürzte Platine steht dort einfach über.
sockel_x0 = pl_trenn - pl_veml - 1;
sockel_x1 = 25;
module sockel() difference() {
    b = pl_b + 2 * pl_spiel + 4;
    union() {
        translate([sockel_x0, -b / 2, 0]) cube([sockel_x1 - sockel_x0, b, sockel_h + pl_d]);
        translate([sockel_x0, -sockel_fuss_b / 2, 0]) cube([sockel_x1 - sockel_x0, sockel_fuss_b, sockel_fuss_h]);
    }
    translate([sockel_x0 - 1, -pl_b / 2 - pl_spiel, sockel_h])
        cube([pl_l - pl_veml + pl_spiel - sockel_x0 + 1, pl_b + 2 * pl_spiel, pl_d + 1]);
    kabelschacht(-1, sockel_h + 2);
    sockelschrauben(1) translate([0, 0, -1]) cylinder(d = einsatz_d, h = einsatz_t + 1, $fn = 32);
    sockelschrauben(-1) translate([0, 0, -1]) cylinder(d = blech_d, h = einsatz_t + 1, $fn = 32);
}
module ringschrauben() for (i = [0 : ring_schrauben - 1])
    rotate((i + 0.5) * 360 / ring_schrauben) translate([schraube_r, 0, 0]) children();

// Abdeckring, Unterseite (liegt auf dem Deckel) bei z = 0
module ring() difference() {
    innen = kuppel_d / 2 + ring_fuge;         // Fuge zur Kuppel, mit Silikon gefüllt
    th = ring_h - ring_auflage;
    rotate_extrude() polygon([[tasche_r, 0], [ring_r, 0], [ring_r, ring_h - 2], [ring_r - 2, ring_h],
                              [innen + 1.5, ring_h], [innen, ring_h - 1.5], [innen, th], [tasche_r, th]]);
    ringschrauben() translate([0, 0, th - 1]) cylinder(d = einsatz_d, h = ring_loch_t + 1, $fn = 32);
    rotate(blech_winkel) ringschrauben() translate([0, 0, th - 1]) cylinder(d = blech_d, h = ring_loch_t + 1, $fn = 32);
    // Ablaufrinnen: Wasser, das doch unter den Ring kommt, läuft nach außen
    for (i = [0 : ring_schrauben - 1]) rotate(i * 360 / ring_schrauben)
        translate([tasche_r - 1, -1.5, -1]) cube([ring_r - tasche_r + 2, 3, 2]);
}

// Zwickel zwischen Arm und Platte, Platte beginnt bei x = 0
module zwickel() for (y = [-arm_b / 2, arm_b / 2 - 6]) translate([0, y + 6, -e]) rotate([90, 0, 0])
    linear_extrude(6) polygon([[-32, 0], [e, 0], [e, 32]]);

// Drei Holzschrauben: oben zwei, unten eine zwischen den Zwickeln
module holzloecher() for (p = [[-12, 42], [12, 42], [0, 16]])
    translate([-1, p[0], p[1]]) rotate([0, 90, 0]) cylinder(d = holz_loch, h = platte_d + 2, $fn = 32);

// Arm: Oberseite bei z = 0, Mastplatte nach oben; latte = flache Platte statt V-Nut
module arm(latte = false) difference() {
    mast_dicke = latte ? platte_d : mast_dicke;
    union() {
        translate([0, 0, -arm_dicke]) linear_extrude(arm_dicke) difference() {
            union() {
                for (a = lochwinkel) hull() {
                    circle(d = 16);
                    rotate(a + 60) translate([huelse_r, 0]) circle(d = 16);
                }
                translate([0, -arm_b / 2]) square([arm_l + mast_dicke, arm_b]);
                translate([arm_l, -mast_b / 2]) square([mast_dicke, mast_b]);
            }
            // Gehäusemitte offen lassen, damit Wasser aus dem Boden abtropft
            circle(d = 8);
        }
        translate([arm_l, -mast_b / 2, -arm_dicke]) cube([mast_dicke, mast_b, mast_h]);
        // Zwickel zwischen Arm und Mastplatte
        translate([arm_l, 0, 0]) zwickel();
    }
    // Schrauben in den Boden, Kopf von unten versenkt. Eine 0,3-mm-Haut überbrückt
    // beim Druck die Senkung, sie fällt beim Aufbohren weg
    huelsen(60) {
        translate([0, 0, -arm_dicke - 1]) cylinder(d = kopf_d, h = arm_dicke - wand + 1 - 0.3, $fn = 48);
        translate([0, 0, -wand]) cylinder(d = schraube_loch, h = wand + 1, $fn = 32);
    }
    // Zugentlastung für das Kabel auf dem Arm
    translate([68, 0, -arm_dicke - 1]) binderschlitze(arm_dicke + 2);
    if (latte) translate([arm_l, 0, 0]) holzloecher();
    else {
    // V-Nut 90° für den Mast
    translate([0, 0, -arm_dicke - 1]) linear_extrude(mast_h + 2)
        polygon([[arm_l + mast_dicke - nut_b / 2, 0], [arm_l + mast_dicke + e, -nut_b / 2 - e],
                 [arm_l + mast_dicke + e, nut_b / 2 + e]]);
    // Schlitze für die Schlauchschellen, zwischen Vorderkante und V-Nut
    for (z = [4, mast_h - arm_dicke - schelle_b - 5]) translate([arm_l + 2.5, -mast_b / 2 - 1, z])
        cube([schelle_d, mast_b + 2, schelle_b]);
    }
}

// Halter für die Regenwippe: Auflage bei z = 0, Platte zur Latte bei x = 0 … platte_d,
// Wippe bei negativem x. Der Rahmen trägt nur den Rand, darunter ist alles offen
// für Ablauf und Kabel.
regen_x = -(regen_abstand + regen_t / 2);
module regenhalter() difference() {
    rx = regen_t + 12; ry = regen_loch + 26;
    union() {
        translate([0, 0, -arm_dicke]) linear_extrude(arm_dicke) difference() {
            union() {
                translate([regen_x - rx / 2, -ry / 2]) offset(6) offset(-6) square([rx, ry]);
                translate([regen_x + regen_t / 2, -arm_b / 2]) square([regen_abstand + platte_d, arm_b]);
            }
            translate([regen_x, 0]) square([regen_t - 2 * regen_auflage, regen_b - 2 * regen_auflage], center = true);
        }
        translate([0, -mast_b / 2, -arm_dicke]) cube([platte_d, mast_b, mast_h]);
        zwickel();
    }
    holzloecher();
    // Langlöcher für M4, gleichen den Lochabstand um ±2 mm aus
    for (y = [-1, 1]) hull() for (d = [-2, 2])
        translate([regen_x, y * regen_loch / 2 + d, -arm_dicke - 1]) cylinder(d = 4.5, h = arm_dicke + 2, $fn = 32);
    translate([-16, 0, -arm_dicke - 1]) binderschlitze(arm_dicke + 2);
}

// Ansicht: Gehäuse und Regenwippe an der Dachlatte, Oberkanten gleich hoch
module dachlatte() {
    x1 = arm_l + platte_d;
    color("burlywood") translate([x1, -latte_b / 2, -420]) cube([latte_d, latte_b, 400]);
    translate([x1 + latte_d, 0, -regen_h]) rotate(180) translate([-platte_d, 0, 0]) {
        color("dimgray") regenhalter();
        color("lightgray") translate([regen_x - regen_t / 2, -regen_b / 2, e]) cube([regen_t, regen_b, regen_h]);
        color("lightgray") translate([regen_x - 12, -regen_loch / 2 - 10, e]) cube([24, regen_loch + 20, 14]);
    }
    zusammenbau();
}

// Farbe und beim Schnittbild (teil = "schnitt") vordere Hälfte weg
module f(farbe, alpha = 1) color(farbe, alpha) render() difference() {
    children();
    if (teil == "schnitt") translate([-200, -400, -300]) cube([400, 400, 500]);
}

module platine(licht) {                 // nur zur Ansicht, Spitze bei x = 0
    x0 = licht ? pl_trenn : 0;          // Lichtplatine gekürzt
    color("green") difference() {
        translate([x0, -pl_b / 2, 0]) cube([pl_l - x0, pl_b, pl_d]);
        for (y = [-3, 3]) translate([9, y - 0.6, -1]) cube([18, 1.2, 4]);
    }
    color("black") if (licht) translate([pl_veml - 1.2, -3.4, pl_d]) cube([2.4, 6.8, 3]);
                   else translate([1.75, -0.75, pl_d]) cube([1.5, 1.5, 0.5]);
}

module zusammenbau() {
    translate([-pl_veml, 0, sockel_h]) platine(true);
    f("orange") sockel();
    // hängend, Spitze unten, Bestückungsseite zum Kabeldurchgang (+x)
    translate([-pl_d / 2, 0, z_aufh - wand - 4 - pl_l]) rotate([90, 0, 90]) rotate([0, 0, 90]) platine(false);
    f("white") deckel();
    f("lightsteelblue") ring();
    f("black") translate([0, 0, e]) difference() {
        cylinder(r = krempe_r, h = dichtung - 2 * e);
        translate([0, 0, -1]) cylinder(r = krempe_r - 10, h = dichtung + 2);
    }
    f("silver") ringschrauben() translate([0, 0, -deckel_dicke - 3]) {
        cylinder(d = 5.5, h = 3, $fn = 32); cylinder(d = 3, h = 16, $fn = 32); }
    f("lightsteelblue") translate([0, 0, z_aufh]) aufhaenger();
    for (i = [0 : anzahl_teller - 1]) f(i % 2 ? "gainsboro" : "white") translate([0, 0, z_tell(i)]) rotate(w_tell(i)) teller();
    f("lightsteelblue") translate([0, 0, z_boden]) rotate(w_tell(anzahl_teller)) boden();
    f("dimgray") translate([0, 0, z_arm]) rotate(w_tell(anzahl_teller) - 60) arm(teil == "dachlatte");
    // durchsichtig, daher zuletzt
    f("lightblue", 0.3) translate([0, 0, dichtung]) difference() {
        union() {
            sphere(d = kuppel_d);
            cylinder(r = krempe_r, h = krempe_dicke);
        }
        ringschrauben() translate([0, 0, -1]) cylinder(d = krempe_loch, h = krempe_dicke + 2, $fn = 32);
        sphere(d = kuppel_d - 2 * kuppel_wand);
        translate([-100, -100, -200]) cube(200);
    }
}

module drucklage() rotate([180, 0, 0]) children();

if (teil == "deckel") drucklage() deckel();
else if (teil == "sockel") sockel();
else if (teil == "ring") translate([0, 0, ring_h]) drucklage() ring();
else if (teil == "aufhaenger") drucklage() aufhaenger();
else if (teil == "teller") drucklage() teller();
else if (teil == "boden") drucklage() boden();
else if (teil == "arm") translate([0, 0, arm_dicke]) arm();
else if (teil == "arm_latte") translate([0, 0, arm_dicke]) arm(true);
else if (teil == "regenhalter") translate([0, 0, arm_dicke]) regenhalter();
else if (teil == "dachlatte") dachlatte();
else zusammenbau();
