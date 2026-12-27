# gartenbewaesserung

Steuerung für die Gartenbewässerung mit ESP32 und ESPHome: Füllstand der
Zisterne (hydrostatischer Sensor, 4–20 mA), Temperaturen (DS18B20 an
1-Wire), drei 24-V-Koppelrelais (z. B. Pumpe, Trafo, Nachspeisung), acht
Ausgänge für 24-V-AC-Magnetventile (Photorelais auf der Platine), ein
Motorkugelhahn 24 V DC und zwei geschaltete 24-V-DC-Ausgänge.

**Zwei Platinen**, Schaltung und Layout liegen in
[`../wetterstation`](../wetterstation/README.md):

| Platine | Gehäuse | Aufgabe |
|---|---|---|
| Hauptplatine `kicad/wetterstation.*` | CNMB/3 (3 TE) | ESP32, 1-Wire, optional Regen, Bodenfeuchte, Klima; gleich bestückt wie bei der Wetterstation |
| Bewässerungsplatine `kicad/ventilerweiterung.*` | CNMB/6 (6 TE) | alles mit 24 V, versorgt die Hauptplatine mit 5 V, Watchdog |

Hier stehen die Beschreibung und die ESPHome-Konfiguration
[`gartenbewaesserung.yaml`](gartenbewaesserung.yaml). Aufbau, Stecker und
Portexpander der Bewässerungsplatine:
[`../wetterstation/docs/ventilerweiterung.md`](../wetterstation/docs/ventilerweiterung.md).

ESP32-Modul ist wie bei der Wetterstation das **ESP32-WROOM-32UE** mit
U.FL-Buchse; die WLAN-Antenne sitzt außen am Verteiler (Pigtail U.FL auf
SMA/RP-SMA).

**Stand:** Schaltung (ERC und Gegenprobe mit KiCad ohne Fehler), beide Platinen
platziert und automatisch geroutet, ESPHome-Konfiguration. Noch nichts aufgebaut.

**Wichtig:** J1 der Hauptplatine bei der Bewässerung **nicht bestücken**. Sie ist
baugleich mit der 24-V-Buchse J5 der Bewässerungsplatine
([Grund](../wetterstation/docs/verwechslungsschutz.md)). Bestellung bei JLCPCB:
[`../wetterstation/docs/bestueckung-jlcpcb.md`](../wetterstation/docs/bestueckung-jlcpcb.md).

## Aufbau

```
LOGO!Power 24 V ── J5 ── F1 3 A ── TVS ── SS34 ── +24 V ──┬── Buck LMR16006 ── +5 V ──┬── AP7361C ── +3,3 V
                                                          │                           └── J1 Pin 6 ── Hauptplatine J9
                                                          ├── J8 Relais 1–3 (ULN2003A) ── Koppelrelais (Hutschiene)
                                                          ├── J9, J10 Ausgang 1, 2 (MOSFET low-side) ── Magnetventile 24 V DC
                                                          ├── J4 Motorkugelhahn 24 V DC (Steuersignal, 2 Endlagen)
                                                          └── PTC 50 mA ── J11 4–20 mA ── Füllstandssensor ── Shunt 120 Ω ── ADS1115
Trafo 24 V AC ── J3 ── 2 × F 2 A träge ── je Ventil F 0,5 A flink ── 8 × Photorelais CPC1019N ── J2, J7 ── Ventile ── Rückleiter ── J3
230 V ── Koppelrelais (Hutschiene, gesteuert von Relais 2 an J8) ── Trafo
Hauptplatine J9 ── Kabel 2×3 ── J1: I²C ── TCA9539 (alle Ausgänge); Takt ── Watchdog ── RESET
Hauptplatine J8 ── 1-Wire ── DS18B20
```

## Anschlussplan Verteilergehäuse

Wie Netzteil, Koppelrelais, Trafo, Schalter, Steckdose, Platine und
Reihenklemmen im zweireihigen Hutschienengehäuse verdrahtet werden (Erdkabel
L1–L3/N/PE, Pumpe, Ventile, Sensoren im Brunnenschacht):
[`docs/anschlussplan.md`](docs/anschlussplan.md) mit Zeichnung
[`docs/anschlussplan.pdf`](docs/anschlussplan.pdf).

## Stecker

Bewässerungsplatine: Tabelle in
[`../wetterstation/docs/ventilerweiterung.md`](../wetterstation/docs/ventilerweiterung.md#stecker).
Von der Hauptplatine werden gebraucht:

| Stecker | Leiste | Belegung |
|---|---|---|
| J9 | 43045-0602 (2×3) | Kabel 1:1 zu J1 der Bewässerungsplatine |
| J8 1-Wire | 43045-0402 (2×2) | 1 +3,3 V, 2 DQ, 3 GND, 4 frei |

Relais und DC-Ausgänge schalten nach GND (low-side): Die Last hängt zwischen
+24 V und dem Ausgangspin. Gegenstücke: Micro-Fit 43025 (2-reihig) bzw. 43645
(1-reihig) mit Crimpkontakten 43030. Einkaufsliste mit allen Teilenummern:
[`docs/steckverbinder-molex.md`](../../docs/steckverbinder-molex.md).
Verwechslungsfälle: [`../wetterstation/docs/verwechslungsschutz.md`](../wetterstation/docs/verwechslungsschutz.md).

## Schaltungsteile

**Versorgung 24 V.** LMR16006YQ5 (TI LMR16006Y-Q1, bestellbar als
LMR16006YQ5DDCRQ1: 4–40 V Eingang, Spitzen bis 65 V, 0,6 A, feste 5 V,
2,1 MHz, SOT-23-6) mit 6,8 µH (Sättigungsstrom mind. 1,6 A), Freilaufdiode
B360, 22 µF am Ausgang, 2,2 µF/50 V am Eingang und SHDN über 100 kΩ an VIN,
alles wie im Datenblatt. Reicht für den ESP32 mit WLAN-Spitzen (ca. 0,5 A an
5 V) und die Sensoren. Die TVS-Diode SMBJ28CA klemmt Spitzen bei gut 45 V,
also unter den 65 V, die der Regler kurzzeitig verträgt. An +24 V zusätzlich
10 µF/50 V. Abgleich mit den Datenblättern:
[`../wetterstation/docs/datenblatt-abgleich.md`](../wetterstation/docs/datenblatt-abgleich.md).

**Relais (ULN2003A).** Für 24-V-Koppelrelais auf der Hutschiene (Spule
ca. 10–40 mA) passt der ULN2003A gut: Er schaltet mit den 3,3 V des Portexpanders
sicher bis ca. 150 mA je Kanal (Datenblatt: 2,4 V Eingang für 200 mA), die
Freilaufdioden sind eingebaut (COM an +24 V), und die internen Widerstände
halten die Ausgänge beim Booten aus. Spannungsabfall ca. 1 V, bei 24-V-Spulen
egal. Pinkompatibel ist der **TPL7407LA** (TI, MOSFET-Ausgänge, 40 V,
kleinerer Abfall). Nicht für Magnetventile direkt gedacht (Summe aller Kanäle
thermisch begrenzt), dafür sind die FET-Ausgänge da. Kanäle 4–7 bleiben
frei, die 16 Pins des Portexpanders sind alle belegt.

**Ausgänge 24 V (J9, J10).** Zwei gleiche Kanäle, je ein N-MOSFET 60 V (DMN6075S, SOT-23; pinkompatibel
z. B. IRLML0060) low-side, je bis **1,5 A dauerhaft**, **zusammen höchstens 2 A** (24-V-Magnetventile
brauchen typisch 0,2–1 A; eine Pumpe über ein Relais an J8 schalten). Damit der MOSFET voll durchschaltet, hebt ein 74AHCT1G125 an
5 V das 3,3-V-Signal auf 5 V; 100 kΩ am Treibereingang und zwischen Gate und
Source halten den Ausgang beim Booten sicher aus. Freilaufdiode B360.

Das Strombudget an J5 steht in
[`ventilerweiterung.md`](../wetterstation/docs/ventilerweiterung.md#versorgung): Netzteil
mindestens 2,5 A. Der Verpolschutz D2 (SS34, 3 A) setzt bei 2 A für beide Ausgänge
rund 1 W um und bekommt deshalb eigene Kupferflächen. Beide Ventile haben eine
Freilaufdiode auf der Platine (D27, D28), am Ventil ist keine nötig.

DMN6075S laut Diodes-Datenblatt (DS37023): 60 V, RDS(on) max. 85 mΩ bei
10 V und 120 mΩ bei 4,5 V, VGS(th) 1–3 V, RθJA 157 K/W (minimale Pads) bzw.
110 K/W (Kupferfläche). Mit 5 V Gate sind das bei 1,5 A höchstens 0,27 W,
also etwa 30–40 K über der Umgebung; bei 2 A wären es bis 0,48 W (über 50 K),
das ist im geschlossenen Verteiler im Sommer zu knapp. Die Lastleitungen
(J5, +24 V, Ausgänge) sind 0,8 mm breit.

An J9 hängt das Entwässerungsventil [FSA M-1_2-24-C](https://fsa-valve.com/media/bf/d7/e1/1798281692/DB_M-1_2-24-C_DE.pdf)
(24 V DC, 20 W, stromlos geschlossen), J10 ist frei.

**Motorkugelhahn.** FSA BM-1-24LM5FS-2W an J4. Nicht an J9/J10 (die schalten nach
GND) und nicht an die 3,3-V-Eingänge J4/J5 der Hauptplatine: Er braucht ein
Steuersignal +24 V und meldet die Endlagen mit 24 V.

**Füllstand 4–20 mA.** Zweileiter-Sensor, versorgt aus den 24 V über PTC
50 mA. Der Strom fließt durch einen 120-Ω-Shunt (0,1 %, Bauform 1206) nach
GND: 4 mA = 0,48 V, 20 mA = 2,4 V, gemessen von einem eigenen ADS1115 (0x49, AIN0, ±4,096 V,
über 4,7 kΩ / 100 nF). H5VHD3BC klemmt Spitzen vom Kabel. Bei Kurzschluss
im Kabel begrenzt der PTC. Typische Sensoren brauchen 10–12 V an den
Klemmen, bei 24 V bleibt genug Reserve für lange Kabel. Ein Strom unter
3,6 mA bedeutet Kabelbruch (in ESPHome als „nicht verfügbar“ gemeldet).

**1-Wire.** DS18B20 (auch mehrere parallel, z. B. Wasser, Boden,
Schaltkasten) an J8 der Hauptplatine (GPIO32), 2,2 kΩ Pull-up, +3,3 V über PTC 100 mA, PRTR5V0U2X
gegen ESD. Der kleine Pull-up passt auch für längere Kabel.

**Ventile 24 V AC.** Acht MOSFET-Photorelais **CPC1019N** (Littelfuse/IXYS,
SOP-4), laut Datenblatt (Rev. R07): 60 V Sperrspannung (Spitze), Laststrom
AC 1 A Spitze dauerhaft und 3 A für 10 ms, max. 0,6 Ω, Steuerstrom max.
2 mA (über 60 °C mind. 4 mA empfohlen), 1500 V eff. Isolation. 24 V AC mit
+10 % sind 37 V Spitze; übliche Gartenventile ziehen 0,2–0,3 A und beim
Einschalten bis etwa 0,5 A (eff.). Die LED hängt über 330 Ω an +3,3 V, der Portexpander
schaltet nach GND (ca. 6 mA). Je Ausgang klemmt eine bidirektionale TVS-Diode SMAJ40CA
(Durchbruch ab 44 V) die Abschaltspitze der Spule unter den 60 V. In der
Phase vom Trafo sitzt je vier Ventile eine Sicherung 2 A träge (vier Ventile
gleichzeitig: 0,8–1,2 A Haltestrom, beim Einschalten kurz bis gut 2 A), vor
jedem Photorelais zusätzlich 0,5 A flink: Halte- und Einschaltstrom lösen sie
nicht aus, ein Kurzschluss im Ventilkabel trennt in etwa 1 ms, bevor das
CPC1019N (3 A für 10 ms) Schaden nimmt. Die Rückleitung des Trafos kommt
über J3 auf die Platine und geht an J2 und J7 einzeln zu jedem Ventil (Pin 1–4
geschaltet, Pin 5–8 Rückleiter, jedes Ventil eine Spalte), so lässt sich
jedes Ventil einzeln abstecken. Die AC-Seite hat keine Verbindung zur
Elektronik.

**Zustands-LEDs.** 13 grüne LEDs (0805) in einer Reihe für Lichtleiter durch den
Deckel: AC-Ventile 1–8, Trafo, DC 1 und 2, Kugelhahn zu und auf. Maße und Schablone in
[../wetterstation/docs/bohrschablone-leds.md](../wetterstation/docs/bohrschablone-leds.md).

**Watchdog.** Stürzt der ESP32 ab oder geht das Kabel zur Hauptplatine ab, schaltet die
Platine nach etwa 5 bis 14 s alles aus
([Einzelheiten](../wetterstation/docs/ventilerweiterung.md#portexpander-und-watchdog)).

**Trafo nur bei Bedarf (230 V).** Nicht auf dieser Platine: Sie bleibt frei
von Netzspannung. Stattdessen schaltet Relais 2 (J8) ein Koppelrelais oder
Hutschienen-SSR mit 24-V-DC-Eingang, das die 230 V zum Trafo schaltet
(Ringkerntrafo: hoher Einschaltstrom, Relais bzw. SSR reichlich bemessen).
ESPHome schaltet den Trafo mit dem ersten AC-Ventil ein und
`trafo_off_delay` nach dem letzten wieder aus.

## ESPHome

[`gartenbewaesserung.yaml`](gartenbewaesserung.yaml): Relais und Ausgänge als
Schalter (beim Start aus), Ventile mit eigenem Timer, Füllstand in cm und Prozent, Trockenlaufschutz der
Pumpe (Relais 1) bei zu niedrigem Füllstand, DS18B20. Vor dem Einsatz
`level_range_cm` (Messbereich des Sensors) und die Behälterhöhe einstellen.

**Timer der Ventile.** Die Dauer läuft im ESP32, nicht in Home Assistant. Je
AC-Ventil gibt es „Dauer“ (1 bis `ac_valve_max_minutes` = 120 min, bleibt gespeichert)
und „Restzeit“. Eine Automation muss nur noch die Dauer setzen und das Ventil
einschalten, zum Beispiel:

```yaml
actions:
  - action: number.set_value
    target: {entity_id: number.gartenbewaesserung_ventil_ac_1_dauer}
    data: {value: 45}
  - action: switch.turn_on
    target: {entity_id: switch.gartenbewaesserung_ventil_ac_1}
```

Startet Home Assistant neu oder fällt das WLAN aus, läuft der Timer weiter; der ESP32
startet ohne Verbindung nur neu, wenn nichts eingeschaltet ist. Startet der ESP32
selbst neu, schließen alle Ventile und der Timer ist gelöscht. Die 24-V-DC-Ventile
schließen nach `valve_max_minutes`.

Pakete neben der Datei: `platine.yaml` (Portexpander, Watchdog, Füllstand),
`ventil_ac.yaml` und `ventil_dc.yaml` (je Ventil einmal eingebunden),
`kugelhahn.yaml`. Ohne Kugelhahn dessen Zeile auskommentieren, sonst meldet
„Kugelhahn Störung“ dauernd an. Fehlt die Bewässerungsplatine beim Start, zeigt
„Bewässerungsplatine erkannt“ aus und die Ventile bleiben zu.

Der gemeinsame Teil (WLAN, API, Status-LED, I²C, ADS1115, 5-V-Überwachung)
kommt als Paket aus [`../wetterstation/esphome/`](../wetterstation/esphome/).
Sind Sensorkopf, SMT50 oder Regenwippe angeschlossen, die passende Zeile
unter `packages:` einkommentieren (`luft`, `boden`, `regen`). Beim Kopieren
in den ESPHome-Ordner von Home Assistant die Ordnerstruktur beibehalten.
