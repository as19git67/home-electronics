# Lamellengehäuse für den Sensorkopf (3D-Druck)

Strahlungsschutz für Lufttemperatur und Luftfeuchte (SHT45), oben mit klarer
Kuppel für einen Helligkeitssensor (VEML7700). Beide Sensoren sitzen auf der
gleichen Platine `kicad/sensorkopf.*`, nur anders bestückt.

![Zusammenbau und Schnitt](lamellengehaeuse.png)

Modell: [`gehaeuse/lamellengehaeuse.scad`](../gehaeuse/lamellengehaeuse.scad)
(OpenSCAD, alle Maße als Parameter), STL-Dateien in `gehaeuse/stl/`, neu
erzeugen mit `sh gehaeuse/export.sh`. **Stand: konstruiert, am Modell auf
Kollisionen geprüft, noch nicht gedruckt.**

## Druckteile

| Datei | Stück | Zweck |
|---|---|---|
| `deckel.stl` | 1 | Ø 120 mm, Nut für die Kuppel, Tasche für die Lichtplatine, Muttertaschen |
| `aufhaenger.stl` | 1 | geschlossener Teller, daran hängt die Klimaplatine |
| `teller.stl` | 5 | Ø 110 mm, Mittelloch 40 mm |
| `boden.stl` | 1 | geschlossen mit Ablauflöchern, gegen Rückstrahlung vom Boden |
| `arm.stl` | 1 | hält das Gehäuse am Mast (V-Nut, Mast ca. Ø 25–50 mm) |

- Material weißes ASA (UV-fest); PLA verformt sich in der Sonne, PETG geht zur
  Not. Kein dunkles Filament für die Teller.
- Schichthöhe 0,2 mm, 4 Wände, 30 % Füllung, Arm 50 %.
- Keine Stützen: Die STL-Dateien liegen schon richtig (Teller mit der Oberseite
  auf dem Druckbett). Der Deckel überbrückt die 13 mm breite Platinentasche.
- Über den drei Muttertaschen im Deckel ist eine 0,3 mm dünne Haut, damit sie sauber
  drucken. Danach mit einem 4,5-mm-Bohrer durchstoßen.
- Zuerst einen Teller als Probe drucken und mit M4-Stange prüfen.

## Zukaufteile

| Teil | Stück | Hinweis |
|---|---|---|
| Halbkugel Acryl oder Polycarbonat klar, Außen-Ø 80 mm, Wand 3 mm, ohne Rand | 1 | vor dem Druck nachmessen: `kuppel_d`, `kuppel_wand` |
| Gewindestange M4, Edelstahl A2, 120 mm | 3 | aus einer 1-m-Stange absägen |
| Mutter M4 A2 | 3 | in die Taschen im Deckel |
| Stoppmutter und Scheibe M4 A2 | je 3 | unter dem Arm |
| Schlauchschelle, Band höchstens 12 mm, passend zum Mast | 2 | |
| Kabelbinder 2,5 mm, UV-beständig | 2 | |
| Neutralvernetzendes Silikon | | kein essigvernetzendes: greift Elektronik an und stört den Feuchtesensor |

## Platinen und Kabel

| Platine | Bestückung | Lage |
|---|---|---|
| Klima | U1 SHT45, C1 100 nF | hängt senkrecht in der Mitte, Sensor unten |
| Licht | U2 VEML7700, C2 100 nF, C3 10 µF | flach unter der Kuppel, U2 genau in der Mitte |

Verdrahtung hintereinander, immer 1:1 (1 +3,3 V, 2 SDA, 3 GND, 4 SCL):

```
Hauptplatine J6 ── Kabel ── J1 [Klima] J2 ── ca. 10 cm ── J1 [Licht]
```

Gesamtlänge bis ca. 2 m (I²C). Adressen an Bus A: SHT45 0x44, VEML7700 0x10. Der
VEML7700 im Windrad hat dieselbe Adresse, hängt aber an Bus B.

ESPHome: Paket `esphome/licht.yaml` (Sensor „Helligkeit Strahlungsschutz“), in
`wetterstation.yaml` schon eingebunden. In praller Sonne (über 100 000 lx) ist der
VEML7700 laut ESPHome ungenau.

## Zusammenbau

1. Muttern von oben in den Deckel legen, Stangen von unten hineindrehen, bis sie
   oben bündig sind.
2. Beide Kabel an die Klimaplatine löten, alles außer dem Sensor lackieren.
   Rückseite an die Lasche des Aufhängers legen und Platine und Kabel mit einem
   Kabelbinder durch die beiden Lochpaare festziehen.
3. Beide Kabel durch das Langloch im Aufhänger nach oben führen: das kurze durch die
   Öffnung im Deckel, das lange zwischen Deckel und Aufhänger nach außen, dann mit
   einer Tropfschlaufe zum Mast.
4. Lichtplatine von unten verdrahten (Adern durch die Öffnung im Deckel, oben
   verlötet), in die Tasche legen und mit etwas Silikon fixieren.
   Erst mit der Hauptplatine testen.
5. Silikon ganz aushärten lassen, dann die Kuppel mit Silikon in die Nut
   kleben, Fuge außen glatt abziehen. Die Kabelöffnung nach unten nicht luftdicht
   verschließen, sondern mit etwas Schaumstoff gegen Insekten füllen, sonst beschlägt
   die Kuppel.
6. Teller, Boden und Arm auffädeln, Scheiben und Stoppmuttern handfest anziehen.

Die Muttern sitzen danach unzugänglich unter der Kuppel. Zerlegt wird immer von
unten, die Klimaplatine bleibt so ohne Eingriff an der Kuppel erreichbar.

## Standort

Freier Himmel über der Kuppel, sonst misst der VEML7700 den Schatten.
Der Mast sollte deshalb unterhalb des Deckels enden (der Arm greift unten an). Für die
Temperatur üblich: rund 2 m über Gras, Abstand zu Wänden und dunklen Flächen. Die Kuppel
gelegentlich abwischen.

## Annahmen

Kuppelmaße, Mastdurchmesser und Lage des Arms sind Vorschläge. Reihenfolge beim
Anpassen: Kuppel kaufen und messen, Parameter eintragen, `export.sh`, drucken.
Passt etwas nicht zusammen (zum Beispiel Mutter in der Kuppelnut), bricht das Modell
mit einer Meldung ab.
