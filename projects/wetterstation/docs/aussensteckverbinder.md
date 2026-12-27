# Außensteckverbinder am Verteilergehäuse

Die Hauptplatine sitzt im Hutschienengehäuse in einem dichten
Kunststoffverteiler (ELS/Spelsberg RK). Die Sensoren werden außen über
wasserdichte Rundsteckverbinder angeschlossen: Einbaubuchse mit Litzen im
Verteiler, Kabelstecker am Sensorkabel. Innen gehen die Litzen der
Einbaubuchsen auf Micro-Fit-Gehäuse und werden auf J4–J8 der Hauptplatine
gesteckt. Die Platine bleibt dafür unverändert.

Datenblätter liegen nicht im Repo, nur die Links unten. Preise und Bestand
stammen aus der Recherche vom Dezember 2026, sie ändern sich.

Die Station hängt draußen, aber unter einem Dach. Dafür reichen die
preiswerten **Weipu SP13** (IP68, ca. 8 € je Anschluss statt ca. 30 € mit
Binder). Die Industrie-Variante mit M12/M8 von Binder steht weiter unten als
Alternative, z. B. falls später fertig konfektionierte Sensorkabel mit
M12-Stecker dazukommen.

## Empfohlen: Weipu SP13

Rundsteckverbinder mit 13-mm-Gewinde, Schraubverriegelung, IP68 gesteckt,
Lötanschluss. Einbaubuchse SP1312/S*n* (Buchse, Einbau mit Mutter von
innen, Bohrung ca. 13 mm, Variante „-C“ mit Schutzkappe an Kette),
Kabelstecker SP1310/P*n* (Stecker). Die Kabelstecker gibt es mit zwei
Kabelklemmen: „I“ für Kabel 4–6,5 mm (z. B. SP1310/P5I-N), „II“ für ca.
5–8 mm. Für die Sensorkabel hier passt „I“; ist ein Kabel dünner als 4 mm,
eine Lage Schrumpfschlauch unter die Dichtung.

Verwechslungsschutz über die Polzahl: Jeder Anschluss bekommt eine andere,
so passt kein Stecker in eine falsche Buchse. Deshalb bekommt der SMT50
einen 6-poligen Stecker (zwei Pins frei), die Regenwippe einen 2-poligen.

| Nr. | Anschluss | Einbaubuchse | Kabelstecker | Platine |
|---|---|---|---|---|
| 1 | Windrad: Reed + I²C | SP1312/S5-C (5-polig) | SP1310/P5 | J8 + J4 |
| 2 | Bodenfeuchte SMT50 | SP1312/S6-C (6-polig) | SP1310/P6 | J7 |
| 3 | Regenwippe (Reed) | SP1312/S2-C (2-polig) | SP1310/P2 | J5 |
| 4 | Sensorkopf SHT45 (I²C) | SP1312/S4-C (4-polig) | SP1310/P4 | J6 |
| 5 | GNSS-Antenne | Delock 88418 (SMA-Einbaubuchse, 50-cm-Kabel mit U.FL/MHF-Stecker; 88419 = 20 cm) | | Nav-Platine |

Bezug: Conrad, Voelkner und TME führen Weipu SP13 (Einzelteile ca. 3,50–5,50 €,
z. B. [TME](https://www.tme.eu/dk/en/katalog/p,weipu_669/),
[Conrad SP1312/S2](https://www.conrad.com/en/p/weipu-sp1312-s-2-bullet-connector-socket-built-in-total-number-of-pins-2-series-round-connectors-sp13-1-p-736273.html));
Sets aus Buchse, Stecker und Kappe gibt es bei eBay für ca. 5–7 €. Auf
„Weipu“ achten: Nachbauten haben oft schlechtere Dichtungen.

Pinbelegung SP13 (Pin-Nummern stehen auf dem Isolierkörper):

| Pin | 1 Windrad (5) | 2 SMT50 (6) | 3 Regen (2) | 4 Sensorkopf (4) |
|---|---|---|---|---|
| 1 | +3,3 V → J8.1 | +5 V, SMT50 braun → J7.1 | Reed → J5.1 | +3,3 V → J6.1 |
| 2 | SDA B → J8.2 | Feuchte, gelb → J7.2 | GND → J5.2 | SDA A → J6.2 |
| 3 | GND → J8.3 + J4.2 | GND, weiß → J7.3 | | GND → J6.3 |
| 4 | SCL B → J8.4 | Temperatur, grün → J7.4 | | SCL A → J6.4 |
| 5 | Reed → J4.1 | frei | | |
| 6 | | frei | | |

Innen an die Lötkelche der Buchse kurze Litzen (0,25 mm², ca. 15 cm)
anlöten, Schrumpfschlauch drüber und auf Micro-Fit-Gehäuse crimpen (siehe
„Pinbelegung“ unten). Druckausgleichselement, SMA-Durchführung und
WLAN-Antenne wie unten beschrieben.

Nicht empfohlen: GX12/GX16 („Aviation Connector“). Sie haben keine
Dichtung, und beim Stecken berühren sich kurz falsche Kontakte.

## Alternative: Industrie-Steckverbinder M12/M8 (Binder)

Bürklin verkauft einige Binder-Teile nur an Geschäftskunden; dieselben
Artikelnummern gibt es auch bei RS, Farnell, Mouser und Distrelec.

| Nr. | Anschluss | System | Einbaubuchse (Verteiler) | Kabelstecker (Sensor) | Platine |
|---|---|---|---|---|---|
| 1 | Windrad: Reed + I²C (VEML7700) | M12 A-kodiert, 5-polig | Binder **09 3442 700 05** | Binder **99 1437 814 05** | J8 + J4 |
| 2 | Bodenfeuchte SMT50 | M8, 4-polig | Binder **09 3390 00 04** | Binder **99 3363 00 04** | J7 |
| 3 | Regenwippe (Reed) | M8, 3-polig | Binder **09 3412 00 03** | Binder **99 3365 00 03** | J5 |
| 4 | Sensorkopf SHT45 (I²C) | M12 A-kodiert, 4-polig | Binder **09 3432 700 04** | Binder **99 1429 814 04** | J6 |
| 5 | GNSS-Antenne (Nav-Platine) | SMA | Amphenol RF **132170-12-EE** | Antennenkabel mit SMA-Stecker | Nav-Platine |

Verwechslungsschutz: M8 3-polig und 4-polig passen mechanisch nicht
ineinander, M8 nicht in M12. Der 5-polige Windrad-Stecker passt nicht in die
4-polige Buchse. Umgekehrt passt der 4-polige Sensorkopf-Stecker in die
5-polige Windrad-Buchse; weil Pin 1–4 bei beiden gleich belegt sind, hängt
der SHT45 dann nur am falschen I²C-Bus (B statt A), es geht nichts kaputt.
Trotzdem Buchsen und Stecker beschriften.

### Einbaubuchsen (im Verteiler)

| Teil | Beschreibung | Link |
|---|---|---|
| Binder 09 3442 700 05 | M12-A Buchse 5-polig, Serie 763, Einzellitzen 0,2 m (0,25 mm²), Befestigungsgewinde M16×1,5, IP68 | [Bürklin 66P1276](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/09-3442-700-05/66P1276) |
| Binder 09 3432 700 04 | dieselbe Buchse 4-polig | [Bürklin 66P1214](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/09-3432-700-04/66P1214) |
| Binder 09 3390 00 04 | M8 Buchse 4-polig, Serie 718, Einzellitzen 0,2 m, Gewinde M8×0,5, IP67 | [Bürklin 66P1093](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/09-3390-00-04/66P1093) |
| Binder 09 3412 00 03 | M8 Buchse 3-polig, Einzellitzen 0,2 m, IP67/IP69K | [Bürklin 67F9955](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/09-3412-00-03/67F9955) |

Bohrungsdurchmesser, Einbaurichtung (Vorder- oder Hinterwandmontage) und
maximale Wandstärke vor dem Bohren im Binder-Datenblatt nachsehen; die
Händlerseiten sind hier nicht eindeutig. Die Wand des RK-Verteilers ist
dünn genug für alle Varianten. Buchsen an der **Unterseite** des Verteilers
einbauen (Steckseite nach unten, Wasser läuft ab), mit etwa 30 mm (M12) bzw.
25 mm (M8) Abstand Mitte zu Mitte, damit man die Überwurfmuttern greifen
kann.

### Kabelstecker (am Sensorkabel, selbst konfektionieren)

| Teil | Beschreibung | Kabel-Ø | Link |
|---|---|---|---|
| Binder 99 1437 814 05 | M12-A Stecker 5-polig, Schraubklemmen, gerade, IP67 | 4–6 mm | [Bürklin 66P3692](https://buerklin.com/en/p/binder/sensor-actuator-connectors/99-1437-814-05/66P3692) |
| Binder 99 1429 814 04 | M12-A Stecker 4-polig, Schraubklemmen, gerade, IP67 | 4–6 mm | [Bürklin 66P3638](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/99-1429-814-04/66P3638) |
| Binder 99 3363 00 04 | M8 Stecker 4-polig, Löten, gerade, IP67, 0,14–0,5 mm² | 3,5–5 mm | [Bürklin 67F5640](https://buerklin.com/en/p/binder/sensor-actuator-connectors/99-3363-00-04/67F5640) |
| Binder 99 3365 00 03 | M8 Stecker 3-polig, Löten, gerade, IP67 | 3,5–5 mm | [Bürklin 70P1960](https://www.buerklin.com/en/p/binder/sensor-actuator-connectors/99-3365-00-03/70P1960) |

- Den Außendurchmesser des SMT50-Kabels vor der Bestellung messen (vier
  Adern 0,25 mm²). Liegt er über 5 mm, statt M8 einen M12-Stecker 4-polig
  mit 4–6 mm nehmen und Buchse 2 ebenfalls in M12 4-polig, dann aber
  B-Kodierung oder eine andere Polzahl wählen, damit sie nicht mit dem
  Sensorkopf verwechselt wird.
- Windrad und Sensorkopf: PUR-Außenkabel 5 × 0,25 mm² bzw. 4 × 0,25 mm²,
  Ø 4–6 mm, UV-beständig. Alternativ fertig konfektionierte M12-Kabel
  (Stecker auf offenes Ende) und das offene Ende im Sensor anklemmen.

## Zubehör (für beide Varianten)

| Teil | Zweck | Link |
|---|---|---|
| Phoenix Contact PROT-M12 (1680539), nur M12-Variante | Verschlussschraube für eine M12-Buchse ohne Stecker | [Phoenix](https://www.phoenixcontact.com/us/products/1680539) |
| Phoenix Contact PROT-M8 (1682540), nur M8-Variante | dasselbe für M8 | [Phoenix](https://www.phoenixcontact.com/us/products/1682540) |
| LAPP SKINDICHT VENT 51730200 (schwarz) bzw. 51730202 (lichtgrau) | Druckausgleichselement M12×1,5 mit Membran, IP66/67/69 | [Bürklin 32P2409](https://buerklin.com/en/p/lapp/accessories-for-enclosures/51730200/32P2409) |
| Amphenol RF 132170-12-EE | SMA-Durchführung Buchse/Buchse, Schott, IP68 | [Digi-Key](https://www.digikey.fr/en/products/detail/amphenol-rf/132170-12-EE/16710728) |
| Kabel SMA-Stecker auf U.FL (MHF), ca. 20 cm | innen von der Durchführung zur U.FL-Buchse der Nav-Platine | beliebiger Hersteller |
| Delock 88418 | statt der beiden Zeilen darüber: Antennenkabel SMA-Einbaubuchse (normal, nicht RP-SMA) auf U.FL/MHF-Stecker, 50 cm (88419: 20 cm), Kabel 1,13 mm, Gewinde 10 mm; ob spritzwassergeschützt, ist nicht angegeben (Dichtung/Klebeband am Gehäuse) | [Alternate](https://www.alternate.de/DeLOCK/Antennenkabel-SMA-Buchse-zum-Einbau-MHF-U-FL-LP-068-komp-Stecker/html/product/1515203) |
| Molex 146153-0100 | WLAN-Klebeantenne 2,4/5 GHz mit U.FL, 100 mm Kabel (siehe unten) | [Molex](https://www.molex.com/en-us/products/part-detail/1461530100) |

## Pinbelegung M12/M8 und Micro-Fit innen

Die Zuordnung zu J4–J9 gilt für beide Varianten; bei SP13 ist nur die Polzahl
der Außenstecker anders (Tabelle oben). Aderfarben nach der üblichen Norm für Sensor-Steckverbinder (IEC 60947-5-2):
1 braun, 2 weiß, 3 blau, 4 schwarz, 5 grau. Die Litzen der Binder-Buchsen
haben dieselben Farben (im Datenblatt prüfen). Innen auf
Micro-Fit-Gehäuse crimpen: 43025-0200 (für J4/J5) bzw. 43025-0400
(für J6/J7/J8) mit Crimpkontakten 43030 für 20–24 AWG.

### 1 Windrad – M12 A 5-polig

Eine Buchse für beide Leitungen des Windrads. Innen teilt sich die Buchse
auf J8 (I²C-Bus B) und J4 (Reed). GND geht auf beide Stecker.

| M12 Pin | Farbe | Signal | Platine |
|---|---|---|---|
| 1 | braun | +3,3 V (PTC 100 mA) | J8 Pin 1 |
| 2 | weiß | SDA (Bus B) | J8 Pin 2 |
| 3 | blau | GND | J8 Pin 3 und J4 Pin 2 |
| 4 | schwarz | SCL (Bus B) | J8 Pin 4 |
| 5 | grau | Reed Windrad | J4 Pin 1 |

Im Windrad: Klemme J1 des Windkopfs 1:1 (1 +3,3 V, 2 SDA, 3 GND, 4 SCL),
Reed-Kontakt zwischen Ader 5 und Ader 3. Kabel höchstens 2–3 m.

### 2 SMT50 – M8 4-polig

| M8 Pin | Signal | SMT50-Ader | Platine |
|---|---|---|---|
| 1 | +5 V (PTC 100 mA) | braun | J7 Pin 1 |
| 2 | Feuchte (ADC1) | gelb | J7 Pin 2 |
| 3 | GND | weiß | J7 Pin 3 |
| 4 | Temperatur (ADC2) | grün | J7 Pin 4 |

Achtung: Die Aderfarben des SMT50 weichen von der Norm ab (weiß ist GND).
Beim Anlöten des Steckers nach dieser Tabelle gehen, nicht nach Farben.

### 3 Regenwippe – M8 3-polig

M8 3-polig hat die Pins 1, 3 und 4.

| M8 Pin | Farbe | Signal | Platine |
|---|---|---|---|
| 1 | braun | frei | – |
| 3 | blau | GND | J5 Pin 2 |
| 4 | schwarz | Reed Regenwippe | J5 Pin 1 |

Pin 1 bleibt frei (z. B. später Heizung oder Versorgung).

### 4 Sensorkopf – M12 A 4-polig

| M12 Pin | Farbe | Signal | Platine | Sensorkopf-Lötauge |
|---|---|---|---|---|
| 1 | braun | +3,3 V | J6 Pin 1 | 1 |
| 2 | weiß | SDA (Bus A) | J6 Pin 2 | 2 |
| 3 | blau | GND | J6 Pin 3 | 3 |
| 4 | schwarz | SCL (Bus A) | J6 Pin 4 | 4 |

Alles 1:1, wie bisher zwischen J6 und Sensorkopf.

### 5 GNSS-Antenne und Nav-Platine

Die Nav-Platine (ZED-F9P, [`../../minimo/docs/navplatine.md`](../../minimo/docs/navplatine.md))
sitzt mit im Verteiler neben der Hauptplatine. Seit 21.12.2026 hat sie den
Umriss der Service-Platine des Mähers (74 × 38,5 mm, zwei M3-Bohrungen) und
sitzt im CNMB/3 (Bohrungen im Domraster, siehe Nav-Platine).

- **Antenne:** Die Nav-Platine hat eine U.FL-Buchse. Innen ein Kabel U.FL auf
  SMA-Einbaubuchse (IP67) in der Gehäusewand, oder ein kurzes U.FL-auf-SMA-Kabel
  an die SMA-Durchführung 132170-12-EE. Außen das Antennenkabel mit
  SMA-Stecker (z. B. u-blox ANN-MB-00) direkt auf die Durchführung. Die
  3,3-V-Fernspeisung der aktiven Antenne geht durch die Durchführung. Die
  Steckverbindung außen mit Selbstverschweißband umwickeln.
- **Nav-Platine ↔ Hauptplatine** (innen, nicht wasserdicht nötig):
  Kabel 1:1 von J9 der Hauptplatine zu J1 der Nav-Platine, beide 2×3
  (Gehäuse 43025-0600 an beiden Enden), Crimpkontakte 43030. J9 ist 2×3,
  damit dort kein 2×2-Kabel eines 3,3-V-Sensors an die 5 V kommt. Die Pins 3
  und 6 im Kabel **nicht** belegen: An J9 liegen dort Watchdog-Takt und
  5-V-Eingang für die Bewässerungsplatine.

| Signal | J9 Hauptplatine | J1 Nav-Platine |
|---|---|---|
| +5 V (PTC 200 mA) | 1 | 1 |
| TX ESP32 → RXD UART1 | 2 | 2 |
| nicht belegen (Nav: Hall-Schalter Haube) | 3 | 3 |
| GND | 4 | 4 |
| RX ESP32 ← TXD UART1 | 5 | 5 |
| nicht belegen (J9: +5 V Eingang) | 6 | 6 |

### WLAN-Antenne (ESP32-WROOM-32UE)

Der RK-Verteiler ist aus Kunststoff, die WLAN-Antenne kann also **innen**
bleiben: Klebeantenne Molex 146153-0100 direkt an die U.FL-Buchse des
Moduls, mit dem Kabel so weit wie möglich von der Hauptplatine weg an die
Gehäusewand kleben (nicht hinter Metall, nicht direkt an der
GNSS-Antenne). Reicht der Empfang nicht, nachrüsten: U.FL-auf-RP-SMA-Pigtail
mit Schottdurchführung und O-Ring plus Stabantenne außen.

## Druckausgleich und Luftdruck

Ein dichter Verteiler atmet bei jedem Temperaturwechsel über die
Dichtungen und zieht dabei feuchte Luft an, die innen kondensiert. Deshalb
kommt ein Druckausgleichselement mit Membran (LAPP SKINDICHT VENT
51730200, M12×1,5) an die Unterseite. Damit misst auch der BMP390 auf der
Hauptplatine den Außendruck: Die Membran gleicht in Sekunden aus,
Luftdruck ändert sich über Stunden.

Der BMP390 bleibt deshalb auf der Hauptplatine. Im Strahlungsschutz wäre
er Nebel und Tau ausgesetzt (keine Schutzmembran, offene Öffnung im
Deckel), dazu kämen Druckschwankungen durch Wind an den Lamellen. Die
Temperaturabhängigkeit gleicht der BMP390 intern aus.
