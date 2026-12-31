# Lamellengehäuse für den Sensorkopf (3D-Druck)

Strahlungsschutz für Lufttemperatur und Luftfeuchte (SHT45), oben mit klarer
Kuppel für einen Helligkeitssensor (VEML7700). Beide Sensoren sitzen auf der
gleichen Platine `kicad/sensorkopf.*`, nur anders bestückt.

![Zusammenbau, Schnitt und Detail der Kuppelbefestigung](lamellengehaeuse.png)

Unten im Bild die Kuppel im Schnitt: Der Ring (blau) deckt die Krempe ab und drückt
sie auf die Dichtung (schwarz). Die Schrauben kommen von unten durch den Deckel und
die sechs vorhandenen Löcher der Krempe in den Ring. Von oben ist keine Schraube zu
sehen, und die Kuppel wird nicht gebohrt (Acryl reißt an Bohrungen leicht).

Modell: [`gehaeuse/lamellengehaeuse.scad`](../gehaeuse/lamellengehaeuse.scad)
(OpenSCAD, alle Maße als Parameter), STL-Dateien in `gehaeuse/stl/`, neu
erzeugen mit `sh gehaeuse/export.sh`. **Stand: konstruiert, am Modell auf
Kollisionen geprüft, noch nicht gedruckt.**

## Druckteile

| Datei | Stück | Zweck |
|---|---|---|
| `deckel.stl` | 1 | Ø 147 mm, Löcher für Ring und Sockel, drei Abläufe Ø 3 mm |
| `ring.stl` | 1 | Ø 118 mm, 10,2 mm hoch, deckt die Krempe der Kuppel ab und klemmt sie |
| `sockel.stl` | 1 | hebt die Lichtplatine 8,6 mm über den Deckel, geschlossener Kabelschacht |
| `aufhaenger.stl` | 1 | geschlossener Teller, daran hängt die Klimaplatine |
| `teller.stl` | 5 | Ø 110 mm, Mittelloch 40 mm |
| `boden.stl` | 1 | geschlossen mit Ablauflöchern, gegen Rückstrahlung vom Boden |
| `arm_latte.stl` | 1 | hält das Gehäuse an einer Dachlatte (flache Platte 44 × 60 mm) |
| *oder* `arm.stl` | 1 | hält das Gehäuse an einem runden Mast (V-Nut, ca. Ø 25–50 mm) |
| `regenhalter.stl` | 1 | trägt die Regenwippe an der Dachlatte, siehe unten |

- Material weißes ASA (UV-fest); PLA verformt sich in der Sonne, PETG geht zur
  Not. Kein dunkles Filament für die Teller.
- Schichthöhe 0,2 mm, 4 Wände, 30 % Füllung, Arm 50 %.
- Keine Stützen: Die STL-Dateien liegen schon richtig (Teller mit der Oberseite
  auf dem Druckbett, der Ring auch).
- Beim Druckdienst JLC3DP ist für ASA eine Mindestgröße von 30 × 30 × 10 mm nötig, alle Teile
  hier halten sie ein.
- Zuerst zwei Teller als Probe drucken, bohren und zusammenschrauben.

### Löcher nachbohren

Alle Schraubenlöcher sind mit Untermaß gedruckt, weil Drucker kleine Löcher ungenau
treffen. Nach dem Druck langsam und ohne Hitze auf Maß bohren:

| Löcher | gedruckt | bohren auf |
|---|---|---|
| Kernlöcher in den Hülsen von Deckel, Aufhänger, Tellern, Boden | 2,0 mm | ca. 2,4 mm, höchstens 8,5 mm tief |
| Kernlöcher in Ring und Sockel | 2,0 mm | ca. 2,4 mm, höchstens so tief wie gedruckt (Ring 5,5 mm, Sockel 6 mm) |
| Durchgangslöcher in Tellern, Aufhänger, Boden, Deckel und Arm | 2,8 mm | 3,2 mm (für M3 im Deckel 3,4 mm) |

Löcher für die Dachlatte sind 4,5 mm groß und werden auf 5 mm gebohrt. Tiefe am Bohrer mit Klebeband markieren. Das Kernloch zuerst an einem Teller mit der
echten Schraube ausprobieren: Sie soll sich fest, aber ohne Aufplatzen eindrehen. Im Arm
liegt über der Senkung eine 0,3 mm dünne Haut, die beim Bohren wegfällt.

## Zukaufteile

| Teil | Stück | Hinweis |
|---|---|---|
| Halbkugel Acryl oder Polycarbonat klar, Ø innen 76,5 mm, außen 81,5 mm, Krempe außen 107,6 mm und 2,8 mm dick, sechs Löcher 4,2 mm auf Lochkreis 94,7 mm | 1 | geliefert und gemessen; andere Kuppel: Parameter `kuppel_…` und `krempe_…` |
| Dichtband EPDM, selbstklebend, 10 mm breit, 2 mm dick | ca. 32 cm | unter die Krempe |
| Blechschraube 2,9 × 9,5 A2, Linsenkopf (ISO 7049 / DIN 7981) | 26 | 24 für den Stapel, 2 Sockel, ohne Scheiben. Nicht länger |
| Blechschraube 2,9 × 13 A2, Linsenkopf | 6 | Ring, ohne Scheiben. Nicht länger |
| *Alternativ für Ring und Sockel:* Schraube M3 A2 mit Scheibe | 6 + 2 | Ring M3 × 14, Sockel M3 × 10, mit Einschmelzmuttern |
| Einschmelzmutter M3, Außen-Ø für 4,0-mm-Loch, höchstens 5,2 mm lang | 8 | in Ring und Sockel, nur für M3 |
| Holzschraube 4,5 × 30 A2 mit Scheibe | 6 | nur Dachlatte: 3 je Halter, bei 24 mm dicker Latte nicht länger |
| Schraube M4 A2 mit 2 Scheiben und Stoppmutter | 2 | Regenwippe; Länge = Höhe der Lasche an der Schraube + 16 mm |
| Schlauchschelle, Band höchstens 12 mm, passend zum Mast | 2 | nur runder Mast |
| Kabelbinder 2,5 mm, UV-beständig | 4 | Klimaplatine, Lichtplatine, Aufhänger, Arm |
| Neutralvernetzendes Silikon | | kein essigvernetzendes: greift Elektronik an und stört den Feuchtesensor |

## Platinen und Kabel

| Platine | Bestückung | Lage |
|---|---|---|
| Klima | U1 SHT45, C1 100 nF | hängt senkrecht in der Mitte, Sensor unten |
| Licht | U2 VEML7700, C2 100 nF, C3 10 µF | gekürzt auf dem Sockel unter der Kuppel, U2 genau in der Mitte |

Die lange Form mit den Schlitzen braucht nur die Klimaplatine: Sie hält den SHT45 vom
Kabel fern. Die Lichtplatine an der Linie „Licht: hier trennen“ mit einer feinen Säge
kürzen (drei schmale Stege, Rest 24,5 mm), **vor** dem Bestücken. Schnittkante
glatt feilen, damit sich die vier Leiterbahnen dort nicht berühren, und lackieren.
Ungekürzt passt sie auch auf den Sockel.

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

Der Stapel wird von oben nach unten aufgebaut, der Deckel liegt dabei am besten kopfüber
(mit Kuppel zum Beispiel in einer Schüssel).
Jede Lage wird von unten mit drei Blechschrauben in die Hülsen der Lage darüber geschraubt.
Dazu ist jede Lage gegen die vorige um 60° gedreht: Die drei freien Löcher müssen auf den
Hülsen der Lage darüber liegen.

1. Alle Löcher nachbohren (siehe oben).
2. Beide Kabel an die Klimaplatine löten, alles außer dem Sensor lackieren.
   Rückseite an die Lasche des Aufhängers legen und Platine und Kabel mit einem
   Kabelbinder durch die beiden Lochpaare festziehen.
3. Beide Kabel durch das Langloch im Aufhänger nach oben führen. Das lange Kabel (zur
   Station) auf dem Aufhänger mit einem Kabelbinder durch das Schlitzpaar am Rand
   festziehen (**Zugentlastung**, zwei Paare zur Wahl), dann mit einer Tropfschlaufe nach
   außen und mit einem zweiten Kabelbinder am Schlitzpaar im Arm sichern.
4. Schraubenart wählen (siehe unten), bei M3 die Einschmelzmuttern von unten in Sockel und
   Ring setzen. Sockel mit einer Raupe
   Silikon rund um den Kabelschacht auf den Deckel setzen und mit zwei Schrauben von
   unten befestigen. Das kurze Kabel von unten durch den Schacht führen, an die
   Lichtplatine löten und mit einem Kabelbinder durch ihre beiden Löcher sichern.
   Platine lackieren (U2 abdecken) und mit etwas Silikon in den Sockel setzen. Erst mit
   der Hauptplatine testen, dann den Schacht von unten mit Silikon verschließen.
5. Dichtband auf den Deckel kleben, wo die Krempe aufliegt, bündig mit ihrem Außenrand,
   Stoß dicht an dicht, und über den sechs Löchern durchstechen. Silikon der Lichtplatine
   ganz aushärten lassen. Kuppel so auflegen, dass ihre Löcher über denen im Deckel
   liegen, je einen Tupfer Silikon in die Löcher, Ring darüber und die sechs Schrauben
   (2,9 × 13) von unten über Kreuz anziehen, nur bis der Ring auf dem Deckel aufliegt.
   Die Schrauben dürfen am Rand der Krempenlöcher nicht klemmen. Die Fuge zwischen Kuppel
   und Ring mit Silikon füllen, damit dort kein Wasser steht. Die sechs Rinnen unten am
   Ring und die drei Abläufe im Deckel frei lassen.

   **Deckel aus der Fassung vor Silvester 2026:** Er ist weiter brauchbar, nur sitzen seine
   sechs Löcher weiter außen (Lochkreis 110,6 mm). Kuppel mittig auflegen, die sechs Löcher durch die
   Krempe anzeichnen (Lochkreis 94,7 mm), Kuppel abnehmen und mit 3,2 mm bohren. Dabei die
   Hülsen und Abläufe aussparen. Die alten Löcher mit Silikon verschließen.
6. Aufhänger mit drei Schrauben an den Deckel schrauben, dann nacheinander die fünf
   Teller, den Boden und zuletzt den Arm (Schraubenköpfe in den Senkungen). Schrauben
   nur mäßig anziehen.

### Blechschrauben oder M3

Gilt nur für Ring und Sockel. Sie haben Löcher für beides, größere (Ø 4,0) für
M3-Einschmelzmuttern und kleinere für Blechschrauben. Der Deckel passt zu beiden:

- **Ring:** sechs große und sechs kleine Löcher, um 15° versetzt. Ring so drehen, dass
  die gewünschte Sorte über den sechs Löchern im Deckel steht.
- **Sockel:** zwei große und zwei kleine Löcher über Kreuz. Der Deckel hat dort vier Löcher,
  die zwei unbenutzten mit Silikon verschließen.

Blechschrauben von Hand und nur mäßig anziehen, beim Wiedereinschrauben in den alten
Gewindegang setzen. Wer die Kuppel öfter abnimmt, nimmt besser Einschmelzmuttern.

Zerlegt wird von unten, Lage für Lage. Bis zur Klimaplatine sind es 21 Schrauben (Arm, Boden,
fünf Teller), bis zum Ring 24. Platinen deshalb vor dem Zusammenbau testen.

## Montage an der Dachlatte mit Regenwippe

![Gehäuse und Regenwippe an der Dachlatte, rechts der Halter](regenhalter.png)

Gehäuse und Regenwippe sitzen auf gegenüberliegenden Breitseiten der Latte. Diese müssen
mindestens 44 mm breit sein. Der Halter passt zu einer Wippe mit 60 × 120 mm Grundfläche,
90 mm Höhe und 135 mm Lochabstand (Löcher 4,3 mm). Der Rahmen trägt nur den Rand des
Gehäuses, darunter ist er offen: Wasser und Kabel gehen frei nach unten weg.

1. Latte senkrecht ausrichten und an mindestens zwei Stellen fest verschrauben. Das obere
   Ende schräg absägen und gegen Nässe streichen.
2. Beide Halter **ohne** Gehäuse und Wippe anschrauben, sonst kommt man nicht an die
   Schrauben. In der Latte mit 3 mm vorbohren. Auflage der Regenwippe 13 mm höher als die
   des Gehäusearms, dann sind beide Oberkanten gleich hoch und die Schrauben treffen
   sich nicht.
3. Die Latte endet 2 cm unter dem Deckel, damit nichts in die Wippe spritzt.
4. Gehäuse ohne Arm fertig bauen, auf den Arm setzen und von unten mit drei
   Blechschrauben befestigen.
5. Wippe aufsetzen, mit der Wasserwaage in beide Richtungen ausrichten: Scheiben unter die
   Laschen oder hinter die Platte legen. Kabel am Schlitzpaar mit einem Kabelbinder sichern.

Am Giebel auf zwei Dinge achten:

- **Abstand zum Dach:** Ein sonniges Dach erwärmt die Luft darüber. Gehäuse möglichst 1 m
  über den First setzen. Je länger die Latte frei steht, desto dicker muss sie sein.
- **Schwingen:** Schwankt die Latte im Wind, kann die Wippe ohne Regen zählen. Dann die
  Latte abstreben oder eine dickere nehmen (zum Beispiel 40 × 60 mm).

## Wenn doch Wasser eindringt

Silikonfuge und Dichtband halten Wasser ab. Kommt trotzdem etwas unter die
Krempe, läuft es über den Deckel zu den drei Abläufen, tropft auf den
geschlossenen Aufhänger und dort über den Rand nach außen. Die Lichtplatine steht
8,6 mm höher, ihr Kabelschacht ist ringsum geschlossen. Durch die Abläufe trocknet auch
Kondenswasser unter der Kuppel ab.

## Standort

Freier Himmel über der Kuppel, sonst misst der VEML7700 den Schatten.
Der Mast sollte deshalb unterhalb des Deckels enden (der Arm greift unten an). Für die
Temperatur üblich: rund 2 m über Gras, Abstand zu Wänden und dunklen Flächen. Die Kuppel
gelegentlich abwischen.

## Annahmen

Mastdurchmesser, Lattenmaße und Lage des Arms sind Vorschläge. Deckel und
Ring wachsen mit Kuppel und Krempe mit. Reihenfolge bei einer anderen Kuppel: messen, Parameter eintragen, `export.sh`, drucken.
Passt etwas nicht zusammen (zum Beispiel Kuppel zu klein für die Lichtplatine), bricht das Modell
mit einer Meldung ab.
