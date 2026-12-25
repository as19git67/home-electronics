# gartenbewaesserung

Steuerung für die Gartenbewässerung mit ESP32 und ESPHome: Füllstand der
Zisterne (hydrostatischer Sensor, 4–20 mA), Temperaturen (DS18B20 an
1-Wire), vier 24-V-Koppelrelais (z. B. Pumpe, Trafo, Nachspeisung), zwei
geschaltete 24-V-DC-Ausgänge und vier Ausgänge für 24-V-AC-Magnetventile
(Photorelais auf der Platine).

**Gleiche Platine wie die Wetterstation.** Es gibt keine eigene Leiterplatte:
Die Hauptplatine aus [`../wetterstation`](../wetterstation/README.md) trägt
beide Schaltungen, die Gartenbewässerung ist nur eine andere
**Bestückungsvariante**. Schaltung, Layout und Fertigungsdaten liegen deshalb
dort (`wetterstation.py`, `kicad/wetterstation.*`), hier stehen nur die
Beschreibung der Variante und die ESPHome-Konfiguration
[`gartenbewaesserung.yaml`](gartenbewaesserung.yaml).

ESP32-Modul ist wie bei der Wetterstation das **ESP32-WROOM-32UE** mit
U.FL-Buchse; die WLAN-Antenne sitzt außen am Verteiler (Pigtail U.FL auf
SMA/RP-SMA).

**Stand:** Schaltung mit beiden Varianten (ERC und Gegenprobe mit KiCad ohne
Fehler), Platine neu platziert und automatisch geroutet (Startpunkt, siehe
README der Wetterstation), ESPHome-Konfiguration. Noch nichts aufgebaut.

## Bestückungsvarianten (KiCad 10)

Die Varianten sind als **Design Variants** von KiCad 10 im Schaltplan
hinterlegt (Menü „Design-Variante“ im Schaltplan- und PCB-Editor):

| | Standard (Wetterstation) | Variante `Bewaesserung` |
|---|---|---|
| Netzteil an J1 | 5 V | 24 V (LOGO!Power o. ä.) |
| F1 / D1 (TVS) | 1 A / SMBJ5.0CA | 3 A / SMBJ28CA |
| 5 V aus VIN | 0-Ω-Brücke R1 | Buck-Wandler LMR16006YQ5 mit Spule, Diode, Kondensatoren |
| Relais, DC-Ausgänge, AC-Ventile, 4–20 mA, 1-Wire | unbestückt | bestückt |
| Windmesser J4, Windkopf J8 | bestückt | unbestückt |
| J9 (2×3) | GNSS-Basis (UART2) | Anschluss der Ventilerweiterung (I²C) |
| Regenwippe J5, Sensorkopf J6, SMT50 J7, BMP390 | bestückt | bestückt (optional, z. B. Regen und Bodenfeuchte fürs Gießen) |

**Unterlagen je Variante aus der CI:** Im Artefakt `wetterstation` des
Workflows „KiCad“ liegt unter `wetterstation/varianten/` je Variante ein
Ordner (`Wetterstation`, `Bewaesserung`) mit

- Schaltplan-PDF, in dem die bei dieser Variante nicht bestückten Bauteile
  durchgestrichen und ausgegraut sind (Schriftfeld: „Bestückungsvariante: …“),
- Stückliste (`…-stueckliste.csv`, nur bestückte Bauteile, nach Wert und
  Footprint gruppiert),
- `fabrication-toolkit/` mit Gerber, `bom.csv` und `positions.csv` (mit Drehkorrekturen)
  für die Bestellung bei JLCPCB. LCSC-Nummern und
  handbestückte Teile: [`../wetterstation/docs/bestueckung-jlcpcb.md`](../wetterstation/docs/bestueckung-jlcpcb.md).

Für je eine Platine beider Varianten in einer Bestellung gibt es die Variante
„Kombi“, siehe [`../wetterstation/docs/bestueckung-jlcpcb.md`](../wetterstation/docs/bestueckung-jlcpcb.md).

Die Platine selbst ist für beide Varianten dieselbe (Gerber im selben
Artefakt). Lokal geht dasselbe im Ordner `../wetterstation` mit

    kicad-cli sch export pdf --variant Bewaesserung -o bewaesserung.pdf kicad/wetterstation.kicad_sch
    kicad-cli sch export bom --exclude-dnp --variant Bewaesserung kicad/wetterstation.kicad_sch

(ohne `--variant` kommt die Wetterstation).

**Wichtig:** J1 ist bei beiden Varianten derselbe Stecker. Eine Platine mit
Wetterstation-Bestückung an 24 V löst Sicherung und TVS aus (Platine bleibt
heil, F1 tauschen). Platinen nach dem Bestücken beschriften.

## Aufbau

```
LOGO!Power 24 V ── J1 ── F1 3 A ── TVS ── SS34 ── VIN (24 V) ──┬── Buck LMR16006 ── +5 V ── AP7361C ── +3,3 V
                                                               ├── J10 Relais 1–4 (ULN2003A) ── Koppelrelais (Hutschiene)
                                                               ├── J11 Ausgang 1 (MOSFET low-side) ── Magnetventil 24 V DC
                                                               ├── J16 Ausgang 2 (MOSFET low-side) ── Magnetventil 24 V DC
                                                               └── PTC 50 mA ── J12 4–20 mA ── Füllstandssensor ── Shunt 120 Ω
Trafo 24 V AC ── J15 ── F 2 A träge ── je Ventil F 0,5 A flink ── 4 × Photorelais CPC1019N ── J14 Ventil 1–4 ── Ventile ── J14 Rückleiter ── J15
J9 ── Kabel 2×3 ── Ventilerweiterung (CNMB/2): TCA9554 ── 4 × CPC1019N ── J3 Ventil 5–8 (Trafo parallel an J2)
230 V ── Koppelrelais (Hutschiene, gesteuert von Relais 2 an J10) ── Trafo
                                                    +3,3 V ── PTC ── J13 1-Wire ── DS18B20
```

## Ventilerweiterung (Ventil AC 5–8)

Vier weitere AC-Ventile auf einer eigenen Platine im Hutschienengehäuse
CNMB/2, per Kabel an J9 (I²C über GPIO17/16, Portexpander TCA9554). Schaltung,
Platine und offene Prüfpunkte:
[`../wetterstation/docs/ventilerweiterung.md`](../wetterstation/docs/ventilerweiterung.md).
ESPHome: Paket [`erweiterung.yaml`](erweiterung.yaml), in
`gartenbewaesserung.yaml` unter `packages:` eingebunden. Ohne Erweiterung die
Zeile auskommentieren. Fehlt die Platine trotz Paket, zeigt „Ventilerweiterung
erkannt“ aus und Ventil AC 5–8 bleiben zu (erkannt wird beim Start).

## Anschlussplan Verteilergehäuse

Wie Netzteil, Koppelrelais, Trafo, Schalter, Steckdose, Platine und
Reihenklemmen im zweireihigen Hutschienengehäuse verdrahtet werden (Erdkabel
L1–L3/N/PE, Pumpe, Ventile, Sensoren im Brunnenschacht):
[`docs/anschlussplan.md`](docs/anschlussplan.md) mit Zeichnung
[`docs/anschlussplan.pdf`](docs/anschlussplan.pdf).

## Stecker (Molex Micro-Fit 3.0, rechtwinklig)

Zusätzlich zu den Steckern der Wetterstation (Belegung dort). J10, J11, J13,
J14, J15 und J16 sitzen an der Unterkante neben J1 (J11, J15, J14 rechts, J16
direkt links vom Mittelsteg des Gehäuses CNMB/6), J12 oben zwischen J6 und J7.
Die Programmierleiste J2 sitzt dafür etwa 12 mm von der Unterkante entfernt
über J14, J3 senkrecht am rechten Rand neben J14.

J15 (Trafo, 24 V AC) ist bewusst einreihig 1×3 mit freiem Mittelpin: Aus
diesem Kabel kommt als einzigem Spannung, in einer der 2×1-Buchsen (J5, J11,
J12, J16) würde es Schutzdioden bzw. den MOSFET zerstören. Übersicht aller
Verwechslungsfälle: [`../wetterstation/docs/verwechslungsschutz.md`](../wetterstation/docs/verwechslungsschutz.md).

| Stecker | Leiste | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 | Pin 7 | Pin 8 |
|---|---|---|---|---|---|---|---|---|---|
| J1 Versorgung | 43650-0202 (1×2) | +24 V | GND | | | | |
| J10 Relais | 43045-0602 (2×3) | +24 V | Relais 1 | Relais 2 | +24 V | Relais 3 | Relais 4 |
| J11 Ausgang 1 | 43045-0202 (2×1) | +24 V | Ausgang (−) | | | | |
| J16 Ausgang 2 | 43045-0202 (2×1) | +24 V | Ausgang (−) | | | | |
| J12 4–20 mA | 43045-0202 (2×1) | Schleife + (24 V) | Schleife − (Signal) | | | | |
| J13 1-Wire | 43045-0402 (2×2) | +3,3 V | DQ | GND | GND | | |
| J14 Ventile 24 V AC | 43045-0802 (2×4) | Ventil 1 | Ventil 2 | Ventil 3 | Ventil 4 | Rückleiter 1 | Rückleiter 2 | Rückleiter 3 | Rückleiter 4 |
| J15 Trafo 24 V AC | 43650-0302 (1×3) | 24 V AC (über Sicherung zu den Photorelais) | frei | Rückleiter | | | | | |

Relais und Ausgänge schalten nach GND (low-side): Die Last hängt zwischen
+24 V und dem Ausgangspin. Gegenstücke: Micro-Fit 43025 (2-reihig) bzw. 43645
(1-reihig) mit Crimpkontakten 43030. Einkaufsliste mit allen Teilenummern:
[`docs/steckverbinder-molex.md`](../../docs/steckverbinder-molex.md).

## GPIO-Belegung (zusätzlich)

| Funktion | GPIO |
|---|---|
| Relais 1 / 2 / 3 / 4 | 13 / 18 / 19 / 23 |
| Ausgang 1 / 2 (24 V) | 25 / 26 |
| 1-Wire (DS18B20) | 27 |
| Ventil AC 1 / 2 / 3 / 4 | 2 / 12 / 32 / 33 |
| 4–20 mA | ADS1115 AIN3 (I²C A, 0x48) |

Keiner der Pins gibt beim Booten Pulse aus. GPIO2 und GPIO12 sind
Strapping-Pins: Die LED des Photorelais mit 330 Ω zieht sie beim Start auf
low, das ist für beide der richtige Pegel (GPIO12 low = 3,3-V-Flash).
GPIO32/33 sind bei der Wetterstation der I²C-Bus B zum Windkopf; dessen
Teile sind bei der Bewässerung nicht bestückt.

## Schaltungsteile

**Versorgung 24 V.** LMR16006YQ5 (TI LMR16006Y-Q1, bestellbar als
LMR16006YQ5DDCRQ1: 4–40 V Eingang, Spitzen bis 65 V, 0,6 A, feste 5 V,
2,1 MHz, SOT-23-6) mit 6,8 µH (Sättigungsstrom mind. 1,6 A), Freilaufdiode
B360, 22 µF am Ausgang, 2,2 µF/50 V am Eingang und SHDN über 100 kΩ an VIN,
alles wie im Datenblatt. Reicht für den ESP32 mit WLAN-Spitzen (ca. 0,5 A an
5 V) und die Sensoren. Die TVS-Diode SMBJ28CA klemmt Spitzen bei gut 45 V,
also unter den 65 V, die der Regler kurzzeitig verträgt. An VIN zusätzlich
10 µF/50 V. Abgleich mit den Datenblättern:
[`../wetterstation/docs/datenblatt-abgleich.md`](../wetterstation/docs/datenblatt-abgleich.md). Bei einer
GNSS-Basis an J9 (bei der Bewässerung nicht vorgesehen) würde der Buck knapp.

**Relais (ULN2003A).** Für 24-V-Koppelrelais auf der Hutschiene (Spule
ca. 10–40 mA) passt der ULN2003A gut: Er schaltet mit den 3,3 V des ESP32
sicher bis ca. 150 mA je Kanal (Datenblatt: 2,4 V Eingang für 200 mA), die
Freilaufdioden sind eingebaut (COM an +24 V), und die internen Widerstände
halten die Ausgänge beim Booten aus. Spannungsabfall ca. 1 V, bei 24-V-Spulen
egal. Pinkompatibel ist der **TPL7407LA** (TI, MOSFET-Ausgänge, 40 V,
kleinerer Abfall). Nicht für Magnetventile direkt gedacht (Summe aller Kanäle
thermisch begrenzt), dafür sind die FET-Ausgänge da. Kanäle 5–7 bleiben
frei; mehr Relais gingen mit einem I²C-Portexpander auf Bus A.

**Ausgänge 24 V (J11, J16).** Zwei gleiche Kanäle, je ein N-MOSFET 60 V (DMN6075S, SOT-23; pinkompatibel
z. B. IRLML0060) low-side, je bis **1,5 A dauerhaft**, **zusammen höchstens 2 A** (24-V-Magnetventile
brauchen typisch 0,2–1 A; eine Pumpe über ein Relais an J10 schalten). Damit der MOSFET voll durchschaltet, hebt ein 74AHCT1G125 an
5 V das 3,3-V-Signal auf 5 V; 100 kΩ am Treibereingang und zwischen Gate und
Source halten den Ausgang beim Booten sicher aus. Freilaufdiode B360.

Strombudget an J1 mit zwei Ventilen zu je 1 A: 2,0 A Ventile, bis 0,16 A Relais
(4 × 40 mA), ca. 0,13 A Elektronik (Buck, 5 V / 0,5 A in WLAN-Spitzen), 0,02 A
Füllstand, zusammen etwa **2,3 A**. Das Netzteil braucht dafür mindestens
2,5 A (24 V). F1 mit 3 A ist damit zu gut drei Vierteln ausgelastet, mehr sollte
es dauerhaft nicht sein; daher die Grenze von 2 A für beide Ausgänge. Der
Verpolschutz D2 (SS34, 3 A) setzt dabei rund 1 W um und bekommt deshalb eigene
Kupferflächen. Beide Ventile brauchen je eine Freilaufdiode auf der Platine
(D10, D23), am Ventil ist keine nötig.

DMN6075S laut Diodes-Datenblatt (DS37023): 60 V, RDS(on) max. 85 mΩ bei
10 V und 120 mΩ bei 4,5 V, VGS(th) 1–3 V, RθJA 157 K/W (minimale Pads) bzw.
110 K/W (Kupferfläche). Mit 5 V Gate sind das bei 1,5 A höchstens 0,27 W,
also etwa 30–40 K über der Umgebung; bei 2 A wären es bis 0,48 W (über 50 K),
das ist im geschlossenen Verteiler im Sommer zu knapp. Die Lastleitungen
(J1, VIN, Ausgänge) sind 0,8 mm breit.

**Motorkugelhahn statt Magnetventil (Möglichkeit, nicht erprobt).** Ein
Kugelhahn 24 V DC mit getrennten Leitungen für Auf und Zu und **gemeinsamem
Plus** passt an die beiden Ausgänge: Plus an J11 Pin 1, Auf an J11 Pin 2, Zu an
J16 Pin 2; nie beide gleichzeitig einschalten (in ESPHome mit `interlock`). Hat er
Plus und eine Steuerleitung (Rückstellung selbsttätig), reicht ein Ausgang. Braucht er
einen gemeinsamen Minus oder eine Umpolung, geht es nur über Koppelrelais an
J10. Potentialfreie Endlagenkontakte (nach GND schaltend) passen an die beiden
Reed-Eingänge J5 (GPIO35) und J4 (GPIO34): Die Eingangsschaltung ist in der
Variante Bewässerung bestückt, nur die Buchse J4 muss nachgelötet werden; J5
ist dann nicht mehr für die Regenwippe frei. Vor dem Kauf Anschlussbild und
Anlaufstrom prüfen.

**Füllstand 4–20 mA.** Zweileiter-Sensor, versorgt aus den 24 V über PTC
50 mA. Der Strom fließt durch einen 120-Ω-Shunt (0,1 %, Bauform 1206) nach
GND: 4 mA = 0,48 V, 20 mA = 2,4 V, gemessen vom ADS1115 (AIN3, ±4,096 V,
über 1 kΩ / 100 nF). H5VHD3BC klemmt Spitzen vom Kabel. Bei Kurzschluss
im Kabel begrenzt der PTC. Typische Sensoren brauchen 10–12 V an den
Klemmen, bei 24 V bleibt genug Reserve für lange Kabel. Ein Strom unter
3,6 mA bedeutet Kabelbruch (in ESPHome als „nicht verfügbar“ gemeldet).
Der Shunt ist auch bei der Wetterstation bestückt, dann liegt AIN3 auf GND.

**1-Wire.** DS18B20 (auch mehrere parallel, z. B. Wasser, Boden,
Schaltkasten) an J13, 4,7 kΩ Pull-up, +3,3 V über PTC 100 mA, PRTR5V0U2X
gegen ESD. Bei Kabeln über ca. 20 m den Pull-up auf 2,2 kΩ verkleinern.

**Ventile 24 V AC.** Vier MOSFET-Photorelais **CPC1019N** (Littelfuse/IXYS,
SOP-4), laut Datenblatt (Rev. R07): 60 V Sperrspannung (Spitze), Laststrom
AC 1 A Spitze dauerhaft und 3 A für 10 ms, max. 0,6 Ω, Steuerstrom max.
2 mA (über 60 °C mind. 4 mA empfohlen), 1500 V eff. Isolation. 24 V AC mit
+10 % sind 37 V Spitze; übliche Gartenventile ziehen 0,2–0,3 A und beim
Einschalten bis etwa 0,5 A (eff.). Die LED hängt über 330 Ω direkt am GPIO
(ca. 6 mA). Je Ausgang klemmt eine bidirektionale TVS-Diode SMAJ40CA
(Durchbruch ab 44 V) die Abschaltspitze der Spule unter den 60 V. In der
Phase vom Trafo sitzt eine gemeinsame Sicherung 2 A träge (alle vier Ventile
gleichzeitig: 0,8–1,2 A Haltestrom, beim Einschalten kurz bis gut 2 A), vor
jedem Photorelais zusätzlich 0,5 A flink: Halte- und Einschaltstrom lösen sie
nicht aus, ein Kurzschluss im Ventilkabel trennt in etwa 1 ms, bevor das
CPC1019N (3 A für 10 ms) Schaden nimmt. Die Rückleitung des Trafos kommt
über J15 auf die Platine und geht an J14 einzeln zu jedem Ventil (Pin 1–4
geschaltet, Pin 5–8 Rückleiter, jedes Ventil eine Spalte), so lässt sich
jedes Ventil einzeln abstecken. Die AC-Seite hat keine Verbindung zur
Elektronik.

**Zustands-LEDs.** Sieben grüne LEDs (0805, je 680 Ω nach GND, ca. 2 mA am
GPIO) zeigen den Soll-Zustand: DC-Ventil 1 (GPIO25), AC-Ventil 1–4 (GPIO 2,
12, 32, 33), Trafo (Relais 2, GPIO18) und DC-Ventil 2 (GPIO26). Sie sitzen in einer Reihe im Raster
4,5 mm für Lichtleiter (3 mm) durch den Gehäusedeckel, Maße und Schablone in
[../wetterstation/docs/bohrschablone-leds.md](../wetterstation/docs/bohrschablone-leds.md).
Die LEDs von GPIO2/12 ziehen beim Booten ebenfalls nach low, das passt.

**Trafo nur bei Bedarf (230 V).** Nicht auf dieser Platine: Sie bleibt frei
von Netzspannung. Stattdessen schaltet Relais 2 (J10) ein Koppelrelais oder
Hutschienen-SSR mit 24-V-DC-Eingang, das die 230 V zum Trafo schaltet
(Ringkerntrafo: hoher Einschaltstrom, Relais bzw. SSR reichlich bemessen).
ESPHome schaltet den Trafo mit dem ersten AC-Ventil ein und
`trafo_off_delay` nach dem letzten wieder aus.

## ESPHome

[`gartenbewaesserung.yaml`](gartenbewaesserung.yaml): Relais und Ausgänge als
Schalter (beim Start aus), Ventile mit Sicherheitsabschaltung nach einer
einstellbaren Höchstzeit, Füllstand in cm und Prozent, Trockenlaufschutz der
Pumpe (Relais 1) bei zu niedrigem Füllstand, DS18B20. Vor dem Einsatz
`level_range_cm` (Messbereich des Sensors) und die Behälterhöhe einstellen.

Der gemeinsame Teil (WLAN, API, Status-LED, I²C, ADS1115, 5-V-Überwachung)
kommt als Paket aus [`../wetterstation/esphome/`](../wetterstation/esphome/).
Sind Sensorkopf, SMT50 oder Regenwippe angeschlossen, die passende Zeile
unter `packages:` einkommentieren (`luft`, `boden`, `regen`). Beim Kopieren
in den ESPHome-Ordner von Home Assistant die Ordnerstruktur beibehalten.
