# Lamellengehäuse für den Sensorkopf (3D-Druck)

Strahlungsschutz für Lufttemperatur und Luftfeuchte (SHT45), oben mit klarer
Kuppel für einen Helligkeitssensor (VEML7700). Beide Sensoren sitzen auf der
gleichen Platine `kicad/sensorkopf.*`, nur anders bestückt.

![Zusammenbau, Schnitt und Detail der Kuppelbefestigung](lamellengehaeuse.png)

Unten im Bild der Rand der Kuppel: Der Ring (blau) deckt die Krempe ab und drückt
sie auf die Dichtung (schwarz). Die M3-Schrauben kommen von unten durch den Deckel
in den Ring. Von oben ist keine Schraube zu sehen, und die Kuppel wird nicht gebohrt
(Acryl reißt an Bohrungen leicht).

Modell: [`gehaeuse/lamellengehaeuse.scad`](../gehaeuse/lamellengehaeuse.scad)
(OpenSCAD, alle Maße als Parameter), STL-Dateien in `gehaeuse/stl/`, neu
erzeugen mit `sh gehaeuse/export.sh`. **Stand: konstruiert, am Modell auf
Kollisionen geprüft, noch nicht gedruckt.**

## Druckteile

| Datei | Stück | Zweck |
|---|---|---|
| `deckel.stl` | 1 | Ø 147 mm, Tasche für die Lichtplatine, Muttertaschen, 6 Löcher für den Ring |
| `ring.stl` | 1 | Ø 118 mm, deckt die Krempe der Kuppel ab und klemmt sie |
| `aufhaenger.stl` | 1 | geschlossener Teller, daran hängt die Klimaplatine |
| `teller.stl` | 5 | Ø 110 mm, Mittelloch 40 mm |
| `boden.stl` | 1 | geschlossen mit Ablauflöchern, gegen Rückstrahlung vom Boden |
| `arm.stl` | 1 | hält das Gehäuse am Mast (V-Nut, Mast ca. Ø 25–50 mm) |

- Material weißes ASA (UV-fest); PLA verformt sich in der Sonne, PETG geht zur
  Not. Kein dunkles Filament für die Teller.
- Schichthöhe 0,2 mm, 4 Wände, 30 % Füllung, Arm 50 %.
- Keine Stützen: Die STL-Dateien liegen schon richtig (Teller mit der Oberseite
  auf dem Druckbett, der Ring auch). Der Deckel überbrückt die 13 mm breite Platinentasche.
- Über den drei Muttertaschen im Deckel ist eine 0,3 mm dünne Haut, damit sie sauber
  drucken. Danach mit einem 4,5-mm-Bohrer durchstoßen.
- Zuerst einen Teller als Probe drucken und mit M4-Stange prüfen.

## Zukaufteile

| Teil | Stück | Hinweis |
|---|---|---|
| Halbkugel Acryl oder Polycarbonat klar, Ø 76 mm, 38 mm hoch, Krempe 12,7 mm ringsum (außen 101,6 mm), 3 mm dick | 1 | vor dem Druck nachmessen: `kuppel_d`, `kuppel_wand`, `krempe_b`, `krempe_dicke` |
| Dichtband EPDM, selbstklebend, 10 mm breit, 2 mm dick | ca. 32 cm | unter die Krempe |
| Schraube M3 × 10 A2 mit Scheibe | 6 | von unten in den Ring |
| Einschmelzmutter M3, Außen-Ø für 4,0-mm-Loch, höchstens 5,7 mm lang | 6 | in den Ring; ohne: `einsatz_d = 2.5`, Schrauben direkt in den Kunststoff |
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
5. Einschmelzmuttern von unten in den Ring setzen. Dichtband auf den Deckel kleben, wo
   die Krempe aufliegt, bündig mit ihrem Außenrand, Stoß dicht an dicht. Vorgebohrte Löcher in
   der Krempe werden nicht gebraucht: mit Silikon verschließen, der Ring deckt sie ab. Silikon der Lichtplatine ganz
   aushärten lassen, Kuppel auflegen, Ring darüber und die sechs Schrauben von unten
   über Kreuz anziehen, nur bis der Ring auf dem Deckel aufliegt.
   Die Fuge zwischen Kuppel und Ring mit Silikon füllen, damit dort kein Wasser
   steht. Die sechs Rinnen unten am Ring frei lassen. Die Kabelöffnung nach unten nicht
   luftdicht verschließen, sondern mit etwas Schaumstoff gegen Insekten füllen, sonst
   beschlägt die Kuppel.
6. Teller, Boden und Arm auffädeln, Scheiben und Stoppmuttern handfest anziehen.

Zerlegt wird von unten: Stoppmuttern lösen, Teller abziehen, dann sind auch die
Schrauben des Rings erreichbar. Zum Tausch der Kuppel nur die Silikonfuge aufschneiden.

## Standort

Freier Himmel über der Kuppel, sonst misst der VEML7700 den Schatten.
Der Mast sollte deshalb unterhalb des Deckels enden (der Arm greift unten an). Für die
Temperatur üblich: rund 2 m über Gras, Abstand zu Wänden und dunklen Flächen. Die Kuppel
gelegentlich abwischen.

## Annahmen

Kuppelmaße, Mastdurchmesser und Lage des Arms sind Vorschläge. Deckel und
Ring wachsen mit Kuppel und Krempe mit. Reihenfolge beim Anpassen: Kuppel kaufen und messen, Parameter eintragen, `export.sh`, drucken.
Passt etwas nicht zusammen (zum Beispiel Kuppel zu klein für die Lichtplatine), bricht das Modell
mit einer Meldung ab.
