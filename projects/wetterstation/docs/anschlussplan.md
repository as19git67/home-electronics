# Anschlussplan RK-Verteiler

Zeichnung: [`anschlussplan.svg`](anschlussplan.svg) bzw.
[`anschlussplan.pdf`](anschlussplan.pdf) (A3 quer, nicht maßstäblich). Sie
zeigt, wie Netzteil, Hauptplatine, Nav-Platine und die Einbaubuchsen im
RK-Verteiler verbunden werden, nicht die genaue Lage der Stecker auf den
Platinen. Belegung aus dem [README](../README.md) (Abschnitt „Stecker“) und
[`aussensteckverbinder.md`](aussensteckverbinder.md).

Neu erzeugen (im Ordner `projects/wetterstation`):

    pip install cairosvg          # nur für das PDF
    python3 tools/make_anschlussplan.py

## Aufbau

Dichter Kunststoffverteiler der RK-Serie (ELS/Spelsberg) mit einer
Hutschiene, von links nach rechts:

| Gerät | Breite | Inhalt |
|---|---|---|
| A2 Camdenboss CNMB/2 | 2 TE | Nav-Platine ZED-F9P (RTK-Basis), aus [`projects/minimo`](../../minimo/docs/navplatine.md) |
| A1 Camdenboss CNMB/6/2 | 6 TE | Hauptplatine, Variante „Wetterstation“ ([`gehaeuse-cnmb6.md`](gehaeuse-cnmb6.md)) |
| G1 Hutschienen-Netzteil 5 V DC | 1 TE | z. B. Mean Well HDR-15-5 (Annahme A2) |

Alle Durchführungen sitzen an der Unterseite des Verteilers: vier
Weipu-SP13-Einbaubuchsen (B1–B4), SMA-Durchführung für die GNSS-Antenne
(B5), Druckausgleichselement (DA) und Kabelverschraubung für die
230-V-Zuleitung (KV). Die WLAN-Antenne klebt innen an der Wand.

## Verbindungen innen

| Von | Nach | Leitung |
|---|---|---|
| KV L / N | G1 L / N | Netzzuleitung 230 V |
| KV PE | X1 (PE-Klemme) | Netzteil Schutzklasse II, PE nur aufgelegt (A3) |
| G1 +V / −V | J1 Pin 1 / 2 | 0,5 mm², Micro-Fit 43645-0200 |
| J9 Pin 1/2/4/5 | Nav J1 Pin 1/2/3/4 | Micro-Fit 43025-0600 (J9, 2×3) / 43025-0400 (Nav, 2×2) (A6) |
| Nav SMA | B5 | RG316 ca. 20 cm (A7) |
| ESP32 U.FL | WLAN-Klebeantenne | Molex 146153-0100 |

Einbaubuchsen (Litzen 0,25 mm², ca. 15 cm, angelötet, auf Micro-Fit
gecrimpt):

| Buchse | Anschluss | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 |
|---|---|---|---|---|---|---|---|
| B1 SP1312/S5-C | Windrad | J8.1 +3,3 V | J8.2 SDA B | J8.3 + J4.2 GND | J8.4 SCL B | J4.1 Reed | |
| B2 SP1312/S6-C | SMT50 | J7.1 +5 V | J7.2 Feuchte | J7.3 GND | J7.4 Temperatur | frei | frei |
| B3 SP1312/S2-C | Regenwippe | J5.1 Reed | J5.2 GND | | | | |
| B4 SP1312/S4-C | Sensorkopf | J6.1 +3,3 V | J6.2 SDA A | J6.3 GND | J6.4 SCL A | | |
| B5 SMA IP67 | GNSS-Antenne | Nav-Platine SMA | | | | | |

Kabelstecker außen: SP1310/P5, P6, P2, P4 (siehe
[`aussensteckverbinder.md`](aussensteckverbinder.md)).

## Annahmen und offene Punkte

Diese Punkte stehen auch in der Zeichnung (A1–A12):

1. **A1 RK-Verteiler:** Größe offen. Hutschiene mindestens 9 TE (1 + 6 + 2),
   dazu Platz für die Kabelbögen unter den Steckern; Tiefe für das CNMB
   (58 mm) plus Hutschiene.
2. **A2 Netzteil:** 5 V, 1 TE, Typ offen, z. B. Mean Well HDR-15-5
   (5 V / 2,4 A, Schutzklasse II, kein PE). Bedarf unter 1 A.
3. **A3 Zuleitung:** 230 V über Kabelverschraubung, im Haus abgesichert
   (Leitungsschutzschalter + FI 30 mA, Außenbereich). PE der Zuleitung auf
   PE-Klemme X1. Arbeiten an 230 V nur durch eine Elektrofachkraft.
4. **A4 Einbaulage:** Nav – Hauptplatine – Netzteil. Das CNMB/6 sitzt um
   180° gedreht, damit die Sensorstecker nach unten zu den Einbaubuchsen
   zeigen und J1 oben zum Netzteil. Nav-Platine mit J1/USB-C unten, SMA
   oben (umgekehrt geht auch).
5. **A5 Gehäuse:** Terminal Covers des CNMB/6 an den Steckerstellen
   ausklinken; im CNMB/2 Öffnungen für SMA, J1 und USB-C bohren/feilen.
6. **A6 Nav-Platine:** Verbindung J9 Pin 1/2/4/5 ↔ J1 Pin 1/2/3/4 (+5 V über PTC 200 mA,
   UART1 des F9P an UART2 des ESP32). J9-Ende Gold-, Nav-Ende
   Zinnkontakte. Offen ist, was der ESP mit den RTK-Daten macht
   (z. B. Weiterleitung an den Mäher).
7. **A7 SMA-Kabel:** CBA-SMAMR-SMAF2IP (200 mm) oder Delock 12110 (30 cm);
   Länge bis zur Unterseite vor dem Kauf prüfen, sonst Nav-Platine drehen.
8. **A8 Einbaubuchsen:** Litzen 0,25 mm² an die Lötkelche,
   Schrumpfschlauch, Micro-Fit 43025-0200/-0400 mit Kontakten 43030-0008.
9. **A9 SMT50:** Aderfarben weichen von der Norm ab (weiß = GND), nach
   Pinnummer löten.
10. **A10 WLAN-Antenne** innen, nicht hinter Metall, nicht neben der
    GNSS-Antenne.
11. **A11 Druckausgleich** ist Pflicht (Kondenswasser, BMP390 misst im
    Verteiler).
12. **A12 Windrad-Kabel** höchstens 2–3 m (I²C direkt). Lage der Buchsen
    frei, ca. 25–30 mm Abstand für die Überwurfmuttern.
