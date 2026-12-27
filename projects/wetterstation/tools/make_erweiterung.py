"""
Erzeugt die Bewässerungsplatine (kicad/ventilerweiterung.kicad_pcb) als
Startpunkt fürs Autorouting: Kontur 98 × 86 mm für das Hutschienengehäuse
Camdenboss CNMB/6, vier Befestigungslöcher, alle Bauteile platziert. Danach
routet Freerouting (route_board.sh ventilerweiterung) und finish_board.py legt die
GND-Flächen an. Die Arbeit machen die Funktionen aus make_board.py.

Aufbau (Bestückungsseite von oben, x entlang der Hutschiene):
- oben links J2/J7 Ventile 24 V AC, darunter acht Kanäle (je Spalte TVS,
  Sicherung, Photorelais); oben rechts J3 Trafo und J8 Relais mit ULN2003A
- Mitte: Zustands-LEDs in einer Reihe (für Lichtleiter durch den Deckel)
- unten links J5 24 V DC, J1/J6 Bus; darüber Wandler 24 V -> 5 V, Regler
  3,3 V, Portexpander und Watchdog
- unten rechts J4 Motorkugelhahn, J9/J10 Ausgänge 24 V DC, J11 4–20 mA

Läuft mit dem Python von KiCad 10 (Modul pcbnew):
    python3 tools/make_erweiterung.py kicad/ventilerweiterung.net [--force]

Koordinaten: mm, Ursprung = Platinenmitte, +y nach unten (KiCad).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_board as mb  # noqa: E402

PROJECT = "ventilerweiterung"
# Gehäuse Camdenboss CNMB/6/2 (Zeichnung CNMB-6-2, Links in docs/gehaeuse-cnmb.md):
# unterste Platinenebene A 103 × 86,5 mm (103 mm entlang der Hutschiene), Dome
# 5 mm hoch. Die Platine ist 98 mm lang und nutzt quer 86 mm, damit die
# Micro-Fit-Buchsen ganz außen in den Klemmenkammern sitzen. Ecken 2 mm Radius.
BOARD_W, BOARD_H, CORNER_R = 98.0, 86.0, 2.0

# Klemmenkammern an beiden Längsseiten: Innenwand bei ±31 mm (62 mm breit),
# Außenwand ±43,5…45 mm mit zwei Seitenfenstern je Seite (ca. 3,8…46,5 mm von
# der Mitte), dazwischen der Mittelsteg (|x| < 3,8 mm). Die Fenster werden von
# den Terminal Covers CNMB/3/TGS verdeckt und für die Stecker ausgeklinkt.
# Die gesteckte Buchse 43025 muss ganz durch ein Fenster passen.
MF_Y = BOARD_H / 2 + mb.MF_OVERHANG - 8.92   # Pin-1-Reihe der Stecker

# Acht Kanäle 24 V AC: Spalten im Raster der Zustands-LEDs
AC_X0, PITCH = -35.9, 5.2
TVS_Y, FUSE_Y, SSR_Y, R_Y, LED_Y = -26.05, -21.1, -16.0, -10.5, -7.1
LEDS = [*(f"zled{i}" for i in range(1, 9)), "led_trafo", "led_dc1", "led_dc2", "led_zu", "led_auf"]
AC = {i: AC_X0 + PITCH * (i - 1) for i in range(1, 9)}

PLACE = {
    # Stecker: 0° = Steckseite oben, 180° = unten (Pin 1 liegt dann rechts)
    "j_ac1":   (-34.5, -MF_Y, 0),
    "j_ac2":   (-17.15, -MF_Y, 0),
    "j_trafo": (8.1, -MF_Y, 0),
    "j_rel":   (23.0, -MF_Y, 0),
    "j_24":    (-39.1, MF_Y, 180),
    "j_bus":   (-24.9, MF_Y, 180),
    "j_bus2":  (-10.6, MF_Y, 180),
    "j_kh":    (14.2, MF_Y, 180),
    "j_out1":  (22.5, MF_Y, 180),
    "j_out2":  (30.8, MF_Y, 180),
    "j_420":   (39.1, MF_Y, 180),
    # Ventile 24 V AC: Photorelais mit der Schaltseite zu den Steckern
    **{f"tvs_ac{i}": (x, TVS_Y, 90) for i, x in AC.items()},
    **{f"f_ac{i}": (x, FUSE_Y, 0) for i, x in AC.items()},
    **{f"ssr{i}": (x, SSR_Y, 90) for i, x in AC.items()},
    **{f"r_ssr{i}": (x - 1.27, R_Y, 90) for i, x in AC.items()},
    # Zustands-LEDs in einer Reihe (Bohrschablone: docs/bohrschablone-leds.md)
    **{t: (AC_X0 + PITCH * i, LED_Y, 90) for i, t in enumerate(LEDS)},
    **{f"r_{t}": (AC_X0 + PITCH * i + (0.9 if i < 8 else 0), R_Y, 90) for i, t in enumerate(LEDS)},
    "f_grp1":  (6.5, -27.2, 90),
    "f_grp2":  (10.0, -27.2, 90),
    "uln":     (28.5, -23.2, 90),
    # Beschaltung als fester Baustein nach Datenblatt Abb. 15 (buck_block.py);
    # bei 180° zeigt VOUT nach unten zum Regler
    "buck":    (-39.2, 6.3, 180),
    "exp":     (-11.5, 2.0, 90),
    # Schraubdome CNMB/6: zwei Dome diagonal, 85 mm (entlang der Schiene) ×
    # 50 mm auseinander, symmetrisch zur Gehäusemitte -> ±42,5 / ±25 mm.
    # Beide Diagonalen gebohrt, es werden nur zwei Löcher benutzt.
    "hole1":   (-42.5, 25.0, 0),
    "hole2":   (42.5, -25.0, 0),
    "hole3":   (-42.5, -25.0, 0),
    "hole4":   (42.5, 25.0, 0),
}
GROUPS = [
    # Einspeisung 24 V über J5, Regler 3,3 V rechts neben dem Wandler
    (["f_in", "tvs_in", "c_vin", "d_rev"], [(-37.8, 19.8, -18.0, 29.5)]),
    (["c_ldo_in", "c_ldo_out", "ldo_3v3"], [(-29.6, 3.0, -19.0, 18.0)]),
    # Bus, Expander, Watchdog
    (["esd_bus", "r_sda_s", "r_scl_s", "r_sda", "r_scl"], [(-17.0, 21.0, -5.0, 29.5)]),
    (["c_exp", "jp_a0", "jp_a1"], [(-17.0, 8.0, -2.5, 14.0)]),
    (["c_wd1", "d_wd", "c_wd2", "r_wd_entl", "q_wd1", "r_wd_stop", "q_wd2", "r_wd_reset"],
     [(-1.5, -4.0, 11.5, 12.0)]),
    # Motorkugelhahn über J4
    (["ssr9", "r_ssr9", "f_ctl", "tvs_ctl", "r_pd_ctl", "f_dc",
      "r_zu_hi", "r_zu_lo", "c_zu", "tvs_zu", "r_auf_hi", "r_auf_lo", "c_auf", "tvs_auf"],
     [(0.0, 13.0, 19.0, 29.5)]),
    # Ausgänge 24 V DC über J9 und J10
    *((["drv_out%d" % i, "c_drv_out%d" % i, "r_pd_out%d" % i, "r_g_out%d" % i, "r_gs_out%d" % i,
        "q_out%d" % i, "d_out%d" % i], [(x, 13.0, x + 8.6, 29.5)]) for i, x in ((1, 19.8), (2, 29.2))),
    # 4–20 mA rechts
    (["ptc_420", "r_shunt", "r_ain", "c_ain", "tvs_420", "ads", "c_ads"], [(31.0, -4.0, 47.5, 10.0)]),
]
# Beschriftung der Buchsen (siehe make_board.py)
BUCHSEN = {
    "j_ac1":   (" Ventile\nAC 1-4", -39.0, -36.7, "rechts"),
    "j_ac2":   (" Ventile\nAC 5-8", -3.8, -36.7, "links"),
    "j_trafo": (" Trafo\n24 V AC", 14.0, -29.9, "mitte"),
    "j_rel":   ("\nRelais\n24 V DC", 36.2, -36.7, "links"),
    "j_24":    (" 24 V DC", -40.8, 29.55, "mitte"),
    "j_bus":   (" Hauptplatine", -27.9, 29.55, "mitte"),
    "j_bus2":  (" Bus weiter", -13.6, 29.55, "mitte"),
    "j_kh":    (" Kugelhahn", 11.2, 29.35, "mitte"),
    "j_out1":  ("\n24V DC 1", 22.5, 28.88, "mitte"),
    "j_out2":  ("\n24V DC 2", 30.8, 28.88, "mitte"),
    "j_420":   ("\n4-20 mA", 39.1, 28.88, "mitte"),
}
POWER_NETS = ["+5V", "/BUCK_SW", "/24V_KH", "/24V_STEUER", "/KH_STEUER", "/+5V_J9",
              *(f"/VAC{i}" for i in AC), *(f"/VENTIL{i}" for i in AC)]
# Lastpfad 24 V (bis 3 A an J5, je Ausgang bis 1,5 A) und gemeinsamer Pfad der
# Ventile 24 V AC (je Sicherung bis 2 A): 0,8 mm (passt noch an die
# SOT-23-6-Pins des Wandlers, Raster 0,95 mm)
LOAD_NETS = ["Net-(J5-Pin_1)", "Net-(D1-A1)", "/+24V", "/AUSGANG1", "/AUSGANG2",
             "/VAC_IN", "/VAC_A", "/VAC_B", "/VAC_RET"]
# 24 V außen um den Wandler zu seinem Eingang: Freerouting findet den Weg
# zwischen Baustein und Regler sonst nicht
LEITUNGEN = [("/+24V", 0.8, [(-42.1, 1.5), (-41.5, 0.9), (-34.2, 0.9), (-33.6, 1.5), (-33.6, 19.0)])]
# Verpolschutz D2 (SS34): Mit beiden 24-V-Ausgängen fließen gut 2 A, das sind
# rund 1 W in der Diode. Die Flächen führen die Wärme ab und verstärken den
# Lastpfad.
KUEHLFLAECHEN = {"D2": [("1", -2.4, -1.8, 1.4, 4.0), ("2", -1.4, -1.8, 2.4, 4.0)]}
TEXTE = [("Bewässerungsplatine 24 V", 12.0, -2.0, 1.5), ("J1 an J9 der Hauptplatine", 12.0, 1.0, 1.2)]


def configure():
    """Die Tabellen in make_board.py auf diese Platine umstellen."""
    for name in ("PROJECT", "BOARD_W", "BOARD_H", "CORNER_R", "PLACE", "GROUPS", "POWER_NETS",
                 "LOAD_NETS", "KUEHLFLAECHEN", "LEITUNGEN", "TEXTE", "BUCHSEN"):
        setattr(mb, name, globals()[name])
    mb.GND_VIAS, mb.BUCK = [], True


if __name__ == "__main__":
    configure()
    mb.main()
