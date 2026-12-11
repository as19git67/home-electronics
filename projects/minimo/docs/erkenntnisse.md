# Minimo-Umbau – Erkenntnisse

Stand: 21.11.2026

## Ziel

Gardena SILENO minimo 250 komplett entkernen und auf OpenMower (ROS, RTK-GNSS, ohne Begrenzungsdraht) umbauen. Die Platinen werden neu entworfen. Als Grundlage dienen die alten tmow-Boards.

---

## 1. Befund am geöffneten Mäher

### Öffnen
- Äußere Schale: Den grauen Rahmen neben der Stopptaste nach oben ziehen, dann die Schale an den vier Aufnahmen aushaken. Gardena verwendet dafür ein Gabelwerkzeug (Art. 59-32.156.01), das es auch als Nachbau gibt.
- Elektronikwanne: Torx-Schrauben, Dichtungsstreifen zwischen den Chassishälften (Ersatzteil 574874717). Das HMI-Oberteil (Tastatur) hängt am Flachbandkabel.

### Aufbau der geöffneten Wanne
- **Hälfte A:** beide Hinterräder mit den Radmotoren (quer, nebeneinander hinter der Achse), dahinter der Akku im Halter, davor die Hauptplatine mit den vier Säulen der Schale. Dazu die USB-Service-Platine neben dem Akku.
- **Hälfte B:** Mähmotor senkrecht auf dem Mähwerk (10-poliger Stecker am Kabelende, Steckverbindung über die Trennfuge), **Ballastgewicht** (Stahlblock, laut Ersatzteilliste 507,8 g), runde Aufnahme vorne (vermutlich Vorderrad) und viel Freiraum über der Wabenstruktur.
- Mit Torx-Schrauben verschraubt, umlaufender Dichtungsstreifen.
- Folgen für das Design: Kabel zum Mähmotor bleibt steckbar. Der Ballast trimmt den Schwerpunkt; wenn er für Elektronik weichen soll, muss das Gewicht an gleicher Stelle ersetzt werden.

### Hauptplatine
- Etikett: **Main Board Type 15**, 598 91 31-01 **Rev G**, FCC ID ZASHQ-BLE-1J (Bluetooth)
- Leiterplatte: **MAINBOARD TYPE 15**, 598 91 35-01E
- Die Bauteile sitzen auf der **Unterseite**. Oben sind nur Vias und Testpunkte zu sehen, dazu Steckverbinder und ein radiales Bauteil mit Aufdruck „104“.
- Mit Schutzlack überzogen. Testpunkte teilweise ausgespart.
- **Bauteilseite (Foto 20.11.2026):**
  - Hauptprozessor: **ST STM32 …ZGT6** (LQFP144, 1 MB Flash), Familie unter orangem Lackstrich verdeckt (Kandidaten z. B. STM32F103ZG, STM32F413ZG)
  - 5-Pad-Reihe neben dem Prozessor, unbestückt → vermutlich SWD
  - Macronix-Chip (MXIC) daneben → vermutlich externer SPI-Flash
  - Bluetooth-Modul HQ-BLE-1 (590 54 13-01) mit Leiterplattenantenne
  - Links unten mehrere SO-14/SO-8 → vermutlich Auswertung Begrenzungsdraht
  - Spule 10 µH + 2× 150 µF/10 V → Logik-Schaltregler
  - Rechts: 3× TO-252-5 + 2× 3× SO-8 → vermutlich Endstufen der drei Motoren; LQFP-48 + SOICs → Motor-MCU oder Gate-Treiber (Aufdrucke noch offen); 3× 330 µF Puffer
  - Mitte unten: DPAKs, große Diode, 4 Shunt-Widerstände, 10 MΩ → vermutlich Ladepfad
- **Maße (Scan 300 dpi und Messung, 22.11.2026):**
  - Hauptteil ca. 104 × 165 mm (aus dem Scan, ±1 mm), Gesamtlänge mit Lasche ca. 199 mm
  - Lasche vorne: **52 × 34 mm** (gemessen)
  - Langlöcher für die Ladekontakt-Laschen: **1,4 × 4 mm** (gemessen); die ausgelötete Kontaktplatte des Originals wird wiederverwendet
  - Zwei Löcher **Ø 5,8 mm** (Säulenhalter der Schale), ein Loch **Ø 14 mm** (gemessen)
  - **Messschieber (22.11.2026)**, Lasche links, Bauteilseite oben, Ursprung unten links (x nach rechts, y nach oben):
    - Platine **102,2 × 199 mm** inkl. Lasche; Lasche 34 × 52 mm, mittig (25,3 + 52 + 25,3)
    - Ø 5,8 mm bei (37 | 63) und (7 | 39); Ø 14 mm bei (48 | 51)
    - Ø 2,9 mm bei (112,0 | 4,15), (195,05 | 4,15) und (87,35 | 97,35)
    - Stopp-Sensor (6-polig) bei etwa (111,5 | 98,7), 3,5 mm vom Rand
    - Langlöcher 1,4 × 4 mm (Längsachse in x): Rand 21,5 mm vom Laschenende → Mitte x = 23,5; Abstand 38,5 mm, symmetrisch zur Mitte → y = 31,85 und 70,35 (falls 38,5 mm Mittenabstand ist)
    - Molex-Buchsen (Rückseite, senkrecht), Mitte **11 mm vom Längsrand** (gemessen); Lage längs aus Scan B (±1 mm), Zuordnung aus dem Einbaufoto; Längsachse parallel zum Rand, Rastnase zum Rand:
      - unten (y = 11): Radmotor 8-polig bei x ≈ 180,6; Akku 4-polig bei x ≈ 155,6; daneben die Modularbuchse (entfällt)
      - oben (y = 91,2): Radmotor 8-polig bei x ≈ 180,6; Mähmotor 10-polig bei x ≈ 149,4
      - welcher Radmotor links/rechts ist, offen (Firmware kann tauschen)
    - Ursprung und Zuordnung oben/unten aus Foto abgeleitet, Bestätigung ausstehend
- **Stopptaste:** magnetisch. Beim Drücken fährt ein Magnet seitlich an einen **6-poligen IC** heran, der am Rand der Platine **87,5 mm von der Seite ohne Lasche** sitzt (gemessen). Typ offen, vermutlich Hall-Sensor (Aufdruck ablesen).
- **Vorderer Zapfen der Platine (Fotos 20.11.2026):**
  - Stehende Spule **„104“** (Code in µH → 100 mH), vermutlich **Empfangsspule für den Begrenzungsdraht** → entfällt im Neudesign
  - Zwei längliche THT-Lötstellen links/rechts neben den Säulenhaltern = **Ladekontakte** (bestätigt). Einer läuft am Platinenrand direkt zur **ES3B** (Eingangsdiode, Rückstromsperre Akku → Kontakte).
  - **Ladestation (gemessen 22.11.2026):** Leerlauf **28,4 V DC**. Plus liegt am **linken** Kontakt, gesehen in Einfahrrichtung (hinter dem Mäher stehend, Blick zur Station). Belastet und dauerhaft anliegend oder erst nach Erkennung des Mähers: noch offen. Gegenprobe: Der Kontakt, der zur ES3B läuft, sollte Plus sein.
  - **Netzteil der Station (Typenschild, 27.11.2026):** **28 V, 1 A, 28 VA.** Der Lader darf also höchstens etwa 1 A aus der Station ziehen. Unter Last nicht gemessen; laut Typenschild hält es bei 1 A noch 28 V.
  - **Ladestrom des Originals (laut Handbuch des Minimo):** etwa 1–1,5 A. Die nur einseitige Eingangsdiode (ES3B) spricht für einen reinen Abwärtswandler im Original.
  - Rundes Loch, darunter graue strukturierte Kunststofffläche → Funktion offen (Stopptaste? Lichtleiter?)
  - Unterseite: schwarzer Gummirahmen mit zwei Bechern (fluchten mit den Säulenhaltern) und grün oxidierter Metallplatte in der Mitte → Funktion offen; Grünspan deutet auf Feuchtigkeit an dieser Stelle hin
- **Nahaufnahmen (20.11.2026):**
  - LQFP-48: **ST STM8S105…** (vermutlich STM8S105C6, 8-Bit) → Zweit-MCU im Motorbereich
  - Mähmotor-Stufe (am 8/10-poligen Stecker): **3× onsemi FDD8424H** (11.12.2026 abgelesen; früher als „…42AN“ notiert): N- und P-Kanal-MOSFET, 40 V, im TO-252-4L (Dual-DPAK) → je ein Baustein = eine Halbbrücke pro Phase. Shunts **R010** (10 mΩ; früher als R100 notiert). Belastbarkeit siehe [Leistungsgrenzen der Original-Endstufen](#leistungsgrenzen-der-original-endstufen-11122026).
  - Radmotor-Stufen: je **3× onsemi NTMD5838NL** (Aufdruck „D5838N PM19“, bestätigt; insgesamt 6 Stück, je 3 am Stecker eines Radmotors): Doppel-N-Kanal-MOSFET, 40 V, ca. 20 mΩ, Logic Level, SO-8 → je ein SO-8 = eine Halbbrücke pro Phase. Shunt **R047** (47 mΩ) pro Radmotor. **Anzahl offen:** Am 11.12.2026 wurden je Radmotor zwei Bausteine gezählt (Aufdruck „D5838N“, zweite Zeile „PM19“ = Los-/Datumscode). Zwei Doppel-FETs sind nur vier Schalter, eine Drehstrombrücke braucht sechs; entweder sitzt ein dritter Baustein woanders oder die Brücke ist anders aufgebaut.
  - Ladepfad: **onsemi ES3B** (3 A / 100 V, ultraschnell), DPAK „4P04L“ (vermutlich P-Kanal-FET als Ladeschalter), **4× R200** (0,2 Ω) als Strommessung, 1R00, 10 MΩ
  - Elkos: 3× 330 µF/35 V (Motorpuffer), 220 µF/35 V, 100 µF/35 V, 2× 150 µF/10 V (Logik)
  - 2× SOIC-14 neben dem STM8: Funktion offen (Gate-Treiber oder Komparatoren)
  - Folgerung: Ströme im einstelligen Amperebereich; ES3B legt einen Ladestrom deutlich unter 3 A nahe. Vor der FET-Auswahl trotzdem im Betrieb messen.
- Größe grob geschätzt: **ca. 21 cm lang, ca. 9–10 cm breit**. Muss noch genau gemessen werden.
- Vier schwarze Halter mit Schrauben an den Ecken, sehr wahrscheinlich die Säulen für die äußere Schale. Darunter vermutlich Hall-Sensoren für Stoß- und Anhebeerkennung. **Die Positionen müssen auf der neuen Platine exakt übernommen werden.**
- Großes rundes Loch im vorderen Bereich, vermutlich für die Mechanik der Stopptaste.

### Leistungsgrenzen der Original-Endstufen (11.12.2026)

Abschätzung aus den Datenblättern, noch nicht gemessen. Ziel: eine Obergrenze
für Dauerstrom und Leistung der Motoren, um unsere Auslegung zu prüfen.

**Datenblätter (nur verlinkt):**
[onsemi FDD8424H](https://www.onsemi.com/products/discrete-power-modules/mosfets/small-signal-mosfets/fdd8424h)
(Rev. 1.5, [PDF](https://www.farnell.com/datasheets/2014546.pdf)),
[onsemi NTMD5838NL](https://www.onsemi.com/pdf/datasheet/ntmd5838nl-d.pdf) (Rev. 1, 2019).

| Kennwert | FDD8424H N-Kanal | FDD8424H P-Kanal | NTMD5838NL (je FET) |
|---|---|---|---|
| U_DS | 40 V | −40 V | 40 V |
| R_DS(on) max bei 10 V, 25 °C | 24 mΩ | 54 mΩ | 20 mΩ |
| R_DS(on) max bei 10 V, 125 °C | 37 mΩ | 80 mΩ | ca. 30 mΩ (Annahme ×1,5, Bild 5) |
| I_D Dauer bei T_A = 25 °C | 9,0 A | −6,5 A | 7,4 A |
| I_D Puls | 55 A | −40 A | 35 A |
| R_thJA, 1 in² Kupfer (2 oz) | 40 K/W | | 58 K/W |
| R_thJA, Mindest-Pad / 100 mm² | 96 K/W | | 106 K/W |
| T_J max | 150 °C | | 150 °C |

**Rechenweg:** Blockkommutierung über die Hall-Sensoren, jeder Schalter leitet
ein Drittel der Zeit. Je Halbbrücken-Baustein also
P ≈ I² · (R_high + R_low) / 3 plus etwas Schaltverlust (grob 0,012 W/A bei
18 V, 20 kHz, 200 ns Flanken; Frequenz und Gate-Treiber des Originals
unbekannt). Ziel T_J ≤ 125 °C, Luft in der geschlossenen Schale 40–60 °C.
Die drei Bausteine sitzen dicht beieinander und heizen sich gegenseitig;
deshalb liegt der Wert der Originalplatine eher zwischen den beiden
Datenblattfällen.

**Mähmotor (FDD8424H, 3 Stück):** P ≈ 0,039 · I² (heiß, 37 + 80 mΩ).

| R_thJA | Luft 40 °C | Luft 60 °C |
|---|---|---|
| 40 K/W (1 in²) | 7,2 A | 6,3 A |
| 60 K/W (Annahme Originalplatine) | 5,9 A | 5,1 A |
| 96 K/W (Mindest-Pad) | 4,6 A | 4,0 A |

- **Endstufe:** etwa **4–6 A Dauerstrom**, also bei 18 V rund 70–100 W
  Aufnahme. Das deckt sich mit der Schätzung „4–5 A machbar“.
- **Motor selbst ist enger:** Wicklung 2,5 Ω (Phase–Phase, mit Messleitungen).
  Kupferverlust I² · 2,5 Ω: 2 A → 10 W, 3 A → 22,5 W, 4 A → 40 W. Für einen
  so kleinen Motor sind 20 W und mehr Dauerverlust zu viel. **Realistisch
  1–3 A Dauer (18–54 W Aufnahme)**, eher am unteren Ende.
- **Plausibilität über den Akku:** Gardena gibt 70 min Mähzeit und 60 min
  Ladezeit an ([Produktseite](https://www.gardena.com/nz/products/lawn-care/robotic-mower/robotic-mower-sileno-minimo-250-m2/970462814)).
  Mit 1–1,5 A Ladestrom bei rund 19 V kommen pro Zyklus etwa 20–30 Wh in den
  Akku, also im Mittel rund 17–25 W für den ganzen Mäher. Abzüglich Elektronik
  und Radmotoren bleiben für den Mähmotor im Schnitt vermutlich nur **etwa
  0,5–1 A** (10–18 W). Spitzen in hohem Gras liegen darüber.
- **Anlauf und Blockade:** Der Strom ist durch die Wicklung begrenzt,
  18 V / 2,5 Ω ≈ 7 A, bei vollem Akku (21 V) ≈ 8 A.
- **Shunt R010:** bei 5 A nur 0,25 W, begrenzt nichts.

**Radmotoren (NTMD5838NL, Doppel-N-FET je Halbbrücke):** P ≈ 0,02 · I²
(2 × 30 mΩ / 3).

| R_thJA | Luft 40 °C | Luft 60 °C |
|---|---|---|
| 58 K/W (1 in²) | 8,3 A | 7,2 A |
| 106 K/W (100 mm²) | 6,0 A | 5,2 A |

- Die Endstufe ist nie die Grenze: Die Wicklung (4,2 Ω) lässt höchstens
  18 V / 4,2 Ω ≈ 4,3 A (21 V: 5 A) zu, und das nur im Stillstand.
- Kupferverlust I² · 4,2 Ω: 1 A → 4,2 W, 2 A → 17 W. **Realistisch unter
  1 A Dauer** je Rad (Fahren in der Ebene), Spitzen von 2–3 A beim Anfahren
  oder am Hang.
- Shunt R047: bei 2 A 0,19 W.

**Vergleich mit unserer Auslegung (DRV8316CT, Hauptplatine):**

| Punkt | Original | Hauptplatine | Bewertung |
|---|---|---|---|
| Dauerstrom Mähmotor | Endstufe 4–6 A | DRV8316 etwa 4 A je Phase (R_thJA 25,7 K/W, siehe [Datenblatt-Abgleich](datenblatt-abgleich-hauptplatine.md)) | reicht für die realistischen 1–3 A |
| Spitzenstrom | Puls 40–55 A | 8 A Spitze, OCP 16 A | Anlauf- und Blockierstrom (7–8 A) liegt an der 8-A-Grenze → sanfter Anlauf (in der Firmware vorhanden) und eine Stromgrenze in der Firmware nötig |
| Messbereich | Shunt 10 mΩ | GAIN 0,15 V/A → ±11 A | deckt Blockierstrom ab |
| Radmotoren | Endstufe 6–8 A | DRV8316, GAIN 0,30 V/A → ±5,5 A | deckt den Stillstandsstrom (≤ 5 A) ab |
| Leiterbahnen | – | Netzklasse Motor 0,8 mm, 35 µm | nach IPC-2221 (außen, +20 K) etwa 2,8 A Dauer; reicht für realistische Ströme, für 4–5 A Dauer 70 µm Kupfer oder breiter (die Bahnen sind kurz, das entschärft es) |

**Geplante Messung:** Sobald die erste Hauptplatine im Mäher läuft und die
Motoren richtig drehen: Strom über den Akkushunt und die Strommessung der
DRV8316 aufzeichnen, Mähmotor im Leerlauf, in hohem Gras und beim Anlauf;
Radmotoren in der Ebene, am Hang, beim Anfahren. Dazu Gehäusetemperatur der
DRV8316 und des Mähmotors. Damit die Firmware-Stromgrenzen festlegen und
entscheiden, ob 70 µm Kupfer nötig ist.

**Strommessung in der Firmware (Stand PR #33):** Die drei Messausgänge
(SOA/SOB/SOC) jedes DRV8316 liegen an ADC-Pins (Belegung in
`firmware/src/target/analog_hw.cpp`). Die Firmware liest sie mit 100 Hz,
mittelt, rechnet in A um und meldet einen gefilterten Effektivwert an
OpenMower (Mähmotorstrom, Strom links/rechts). Grenzen:
- Die Abtastung ist nicht auf die PWM synchronisiert. Der DRV8316 misst am
  Low-Side-FET, daher sind die Werte nur grob.
- Die Ströme werden nur gemeldet, nicht ausgewertet: keine Stromgrenze,
  keine Blockade-Erkennung über den Strom. Schutz kommt nur vom DRV8316
  selbst (OCP 16 A, Übertemperatur über nFAULT).

Nötig für brauchbare Werte und Schutz: ADC-Wandlung vom Motortimer (TIM8,
TIM20, TIM1) in der PWM-Mitte auslösen, je Hall-Sektor die Phase mit
leitendem Low-Side-FET auswerten, Nullpunkt im Stillstand abgleichen. Darauf
aufbauend eine Stromgrenze (Tastgrad zurücknehmen) und eine
Blockade-Erkennung (Strom hoch, Drehzahl null), Grenzwerte nach der Messung.

### Steckverbinder an der Hauptplatine
| Stecker | Beschreibung | Vermutete Funktion |
|---|---|---|
| 2 × weiß, 2-reihig, 8-polig | je 8 Adern | Radmotoren links/rechts |
| weiß, 2-reihig, 10-polig | 8 Adern, 2 Kammern leer | Mähmotor |
| schwarz, Adern rot/gelb, Kabeletikett 293270-04 Rev B | dickere Adern | Akku und/oder Ladekontakte |
| schwarze Buchse mit grauem Kabel | – | unklar (Schleifensensor-Platine?) |
| Flachbandkabel (FFC) | – | HMI / Tastatur im Oberteil |

### Weitere Komponenten
- **Akku** in schwarzem Halter (PC/ABS) neben den Radmotoren. **4 Adern** am Pack: **rot, schwarz, 2× gelb** (vermutlich Plus, Minus und NTC-Paar; gleiche Farbe spricht gegen eine Datenleitung). Kabeletikett 293270-04 Rev B gehört vermutlich zu diesem Kabel → schwarzer Stecker auf der Hauptplatine = Akkuanschluss. Etikett noch nicht fotografiert.
  - Recherche: Gardena-Ersatzteil 529807401 „Batterie Li-Ion 18 V“, Nachbauten 18–18,5 V / 2500 mAh, Husqvarna-Verwandter 584 85 28-01 mit 18,25 V → **5S** (Ladeschluss 21 V). Schutzelektronik (BMS) gegen Überladung/Kurzschluss dokumentiert → kein Balancer nötig, Lader muss 5S können und ein abgeschaltetes BMS (0 V am Stecker) wecken.
  - Nachbau-Packs ab ca. 30 €, als Testobjekt für die Ladeschaltung brauchbar.
  - **Messung 20.11.2026** (Stecker abgezogen):
    - rot–schwarz: **19,6 V** → **5S bestätigt** (≈ 3,92 V/Zelle), BMS-Ausgang eingeschaltet
    - gelb–gelb: 14,7 kΩ · schwarz–gelb A: **3,9 kΩ** · schwarz–gelb B: **10,7 kΩ**
    - 3,9 + 10,7 ≈ 14,7 kΩ → beide Gelben gehen einzeln über je einen Widerstand an Minus, keine direkte Verbindung untereinander
    - Messspitzen getauscht: gleiche Werte → **reine Widerstände**, keine Halbleiter/Datenleitung
    - Lage im Stecker: **rot – gelb A (3,9 kΩ) – gelb B (10,7 kΩ) – schwarz** (gelb A neben rot, gelb B neben schwarz)
    - Erwärmungstest: gelb B (10,7 kΩ) sinkt → **gelb B = NTC (≈10 kΩ bei 25 °C)** gegen Minus. Gelb A (3,9 kΩ) = **Festwiderstand**, vermutlich Akku-Kennung (Typ/Kapazität).

  **Akkustecker, fertig:** schwarzer Mini-Fit-Jr.-Stecker 2×2, Kabelansicht mit Rastnase oben (22.11.2026):
  oben links schwarz, oben rechts gelb; unten links rot, unten rechts gelb.
  Gelb neben Rot (unten rechts) = gelb A, gelb neben Schwarz (oben rechts) = gelb B.

  | Pin (Footprint 5566-04A) | Lage (Kabelansicht, Nase oben) | Farbe | Funktion |
  |---|---|---|---|
  | 1 | unten rechts | gelb A | Kennwiderstand 3,9 kΩ gegen Minus |
  | 2 | unten links | rot | Plus (5S, 15–21 V) |
  | 3 | oben rechts | gelb B | NTC ≈10 kΩ gegen Minus |
  | 4 | oben links | schwarz | Minus |

  Gegenprobe (22.11.2026): schwarz – gelb oben rechts ≈ 11 kΩ (NTC), schwarz – gelb unten rechts 3,9 kΩ → bestätigt. Rastnase wie bei allen Steckern zur Platinenkante.

  Für das Design: gelb A und gelb B je mit Pull-up auf 3,3 V an einen ADC des STM32. NTC-Wert für die Ladefreigabe (typisch 0–45 °C), Kennwiderstand zur Plausibilitätsprüfung (Akku gesteckt?).
- **Kleine Service-Platine mit USB-B-Buchse** neben dem Akku. Meldet sich am PC als „Husqvarna Automower FS USB ACM“.
- Laut Ersatzteilliste außerdem: separate Platine für den Schleifensensor (Antriebsseite, 597181601), Kabelsatz Hauptplatine (589351003), Ballastgewicht 507,8 g.

### Motoren
Alle drei Motoren haben **8 Adern**, sind also fast sicher **BLDC mit Hall-Sensoren**: 3 Phasen plus 5 Adern Hall (5 V, GND, H1, H2, H3). Durch Messung noch zu bestätigen.

**Mähmotor**
- Aufdruck: Husqvarna **5992677-01C**, **1999-1E70059-18VDC**, S/N 310851J1000313
- Gehört zur Familie des Ersatzteils 599 26 77-04 (Messermotor)
- 18 V DC Nennspannung
- Kein Datenblatt gefunden

**Radmotoren**
- Ersatzteil: Antriebsmotor Hinterrad 529343201
- Je 8 Adern, 8-poliger Stecker
- Aufdruck noch nicht erfasst

### Steckerbelegung

Konvention: Blick auf die Kabelseite, Rastnase oben. Reihe A ist oben, Reihe B unten, Position 1 jeweils links.

**Mähmotor (10-polig)**
| Pos. | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| A (oben) | leer | leer | grau | grün | lila |
| B (unten) | rot | gelb | weiß | blau | schwarz |

Widerstandsmessung (Motor abgesteckt, 27.10.2026):
- blau–weiß, blau–gelb, weiß–gelb: je **2,5 Ω** (inkl. Messleitungen)
- schwarz–grau, schwarz–grün, schwarz–lila: je **8,5 MΩ**
- alle anderen Kombinationen: offen, auch rot–schwarz

Vorläufige Zuordnung:
| Ader | Funktion |
|---|---|
| blau, weiß, gelb | **Phasen U/V/W** (Reihenfolge offen) |
| schwarz | **GND Hall** |
| grau, grün, lila | **Hall-Signale H1–H3** (vermutlich Open-Collector, Pull-ups auf der Hauptplatine) |
| rot | **Hall-Versorgung** (Spannung offen) |

Diodentest:
- Plus rot, Minus schwarz: **0,86 V** · Plus schwarz, Minus rot: **sperrt**
  → Versorgung bestätigt; offenbar Verpolschutz in den Hall-ICs (keine Diode GND→VCC)
- Plus schwarz, Minus grau/grün/lila: je **0,62 V** · umgekehrt: **sperrt**
  → Hall-Ausgänge **Open-Collector/Open-Drain**, Diode GND→Ausgang. **Pull-ups auf eigener Platine nötig** (auf MCU-Logikpegel, z. B. 3,3 V)

Am laufenden Originalboard (Motor gesteckt):
- rot–schwarz: **5 V** → Hall-Versorgung 5 V
- grau/grün/lila–schwarz: **0 V oder 5 V** je nach Stellung → Pull-ups auf dem Originalboard nach 5 V

Für das eigene Design: Hall mit 5 V versorgen, Pull-ups auf 3,3 V (Open-Collector, daher ohne Pegelwandler), RC-Filter pro Eingang.

Noch offen: Kommutierungsreihenfolge, Hall-Zyklen pro Umdrehung (Polpaarzahl).

**Radmotor links (8-polig)**
| Pos. | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| A (oben) | schwarz | blau | weiß | gelb |
| B (unten) | rot | grün | lila | grau |

(Ursprünglich mit Rastnase unten abgelesen und um 180° gedreht umgerechnet.)

Gleiche Farben wie am Mähmotor, aber andere Anordnung.

Messung (20.11.2026, Motor abgesteckt):
- gelb–weiß, gelb–blau, weiß–blau: je **4,2 Ω** (inkl. Messleitungen; Mähmotor 2,5 Ω)
- schwarz–grau/lila/grün: je **8 MΩ**
- gelb–rot, gelb–schwarz: offen

| Ader | Funktion |
|---|---|
| gelb, weiß, blau | **Phasen U/V/W** (Reihenfolge offen) |
| rot | Hall-Versorgung (vermutlich 5 V wie Mähmotor) |
| schwarz | GND Hall |
| grau, lila, grün | Hall-Signale H1–H3 (Open-Collector) |

Gleicher Aufbau wie der Mähmotor, höherer Wicklungswiderstand (mehr Windungen, weniger Strom, mehr Drehmoment pro Ampere). Die gleiche Treiberstufe passt für alle drei Motoren.
**Radmotor rechts (8-polig):** identisch belegt wie links.

---

## 2. Alte tmow-Boards (Eagle 9.6.2)

### tmow_nav – Pi-3-HAT
- u-blox **ZED-F9P** an Pi-UART (33-Ω-Serienwiderstände) und I²C (2k2 Pull-ups, Qwiic-Buchse). UART2 auf Stiftleiste für RTCM.
- Aktive Antenne über SMA mit Bias-T. Backup-Akku ML414H.
- **LSM9DS1** (IMU) und **MCP2515** (CAN) an SPI1. Die Chip-Selects liegen auf GPIO18/17/16, der CAN-Interrupt auf GPIO25. Dafür ist ein eigenes Device-Tree-Overlay nötig.
- Schwachstellen:
  - CAN-Abschluss 120 Ω fest bestückt
  - 3V3 des Pi wird auf den CAN-Stecker geführt und versorgt externe Boards
  - Pi wird über GPIO-5V gespeist, ohne Rückspeiseschutz
  - V_USB des ZED-F9P offen (Integration Manual prüfen)
  - LSM9DS1 abgekündigt

### tmow_mow – Mähwerk-Antrieb
- ATmega32A + MCP2515 + SN65HVD230, Treiber **DRV10987** (sensorlos, integrierte FETs, ca. 2 A dauerhaft).
- Schwachstellen:
  - ATmega bei 3,3 V mit 16 MHz vom MCP2515-CLKOUT, außerhalb der Spezifikation
  - sensorlos, für Radantriebe ungeeignet
  - Stromreserve knapp
  - kein Verpolschutz, keine TVS-Diode, CAN-Abschluss fest

### tmow_power
- Nur ein Buck-Regler **LM43602** auf 5 V/2 A. EN fest an VIN, kein Eingangsstecker im Plan, keine Ladeschaltung. Die Spule ist überdimensioniert.

### tmow_energy_gustl – vollständigere Version des Energy-Boards
- Lader **BQ25703A** (NVDC Buck-Boost), 10-mΩ-Shunts, 5 V/6 A über **TPS56637** (schaltbar), 3,3 V über **TPS54308** mit Dioden-ODER aus VIN, VSYS und VBATT.
- Zwei schaltbare Ausgänge über **TPS2HB16** mit Strommessung, angesteuert per MCP23S08.
- ATmega32A + CAN, RTC DS3231, OLED, 3 Taster, 4S-Balancer. Platine 144 × 90 mm, 2 Lagen.
- Schwachstellen:
  - **für 4S ausgelegt** (CELL_BATPRESZ ≈ 80 % VDDA). Der Minimo-Akku hat 18 V Nennspannung, das spricht für 5S. Dafür wäre ein Lader aus der BQ25730/BQ25731-Familie nötig. **Aber:** BQ25730/31 arbeiten nur bis 26 V am Eingang (abs. max. 32 V), die Station liefert 28,4 V → ungeeignet.
  - Teiler zur Zellspannungsmessung entladen den Akku dauerhaft, auch bei ausgeschaltetem Schalter (ca. 2,6 mA oberste, ca. 7 mA unterste Zelle). Zusätzlich laufen die Zellen auseinander.
  - Balancer-Widerstände 47 Ω in 0603: ca. 0,37 W pro Widerstand, Bauform zu klein.
  - Gate-Source-Spannung am obersten Balancer-FET bei 5S ca. 21 V
  - am Ladeeingang kein Verpolschutz und keine TVS-Diode
  - CAN-Abschluss fest; ATmega-Takt wie bei tmow_mow
- Gut gelöst:
  - Lader startet im Hi-Z-Zustand
  - VCC auf dem CAN-Stecker über Lötbrücke SJ2 wählbar (offen lassen)
  - schaltbare Versorgung der Motor-Boards
  - RTC für zeitgesteuertes Aufwachen

---

## 3. Architektur (Stand 22.11.2026)

Leitgedanke: Der ZED-F9P wird einmal gekauft und wandert nie mehr. Er sitzt auf einer eigenen kleinen Platine mit fest definierter Steckschnittstelle. Die Hauptplatine (Lader, Motortreiber, MCU) darf beliebig oft neu.

**Zwei Platinen plus Pi:**

1. **Hauptplatine** (Kontur der Originalplatine): 5S-Lader mit Verpolschutz und TVS am Dock-Eingang (Station 28,4 V: z. B. **BQ25756**, 4,2–70 V Eingang, 1–14 Zellen, externe FETs, I²C oder Standalone; BQ2573x scheidet aus, max. 26 V), 3,3-V-Dauerversorgung für den MCU, schaltbare 5-V-Schiene für Pi und Nav-Platine, drei gleiche BLDC-Stufen (**DRV8316CT**, Endstufe mit integrierten FETs und Strommessung, Schaltung unverändert von der Testplatine; ursprünglich DRV8323 plus 6 FETs, verworfen), **STM32G474** (3 Advanced-Timer, OpAmps, RTC), Hall-Eingänge mit Pull-ups auf 3,3 V und RC-Filter, Stop/Anheben/Stoß hart auf die Gate-Treiber-Enables verdrahtet. **IMU** (Beschleunigung + Gyro, **LSM6DS3TR-C** wie OpenMower v2; vorher BMI088 geplant) per SPI mit Interrupt direkt am STM32, möglichst nahe der Drehachse zwischen den Antriebsrädern. **40-polige Buchse für den Pi** (kopfüber, Platz für die Buchsen am Rand). **Steckverbinder für die Nav-Platine.** Kein CAN. Keine ATmega-Firmware wiederverwendbar.
2. **Nav-Platine** (ca. 40 × 30 mm, am vorderen Ende, weit weg von den Motorbrücken): neuer **ZED-F9P** mit Antennenbuchse, Bias-T, Backup-Zelle, eigener **3,3-V-LDO** aus 5 V. Keine IMU, kein Controller. Dieselbe Platine dient auch als RTK-Basis an der Wetterstation (J9 dort, siehe `projects/wetterstation`).
3. **Pi 4** auf dem Header der Hauptplatine (Entscheidung 22.11.2026; Pi 3 entfällt, er hat nur einen brauchbaren UART). Das alte tmow_nav-HAT bleibt als Testaufbau (RTK-Test im Garten).

**Schnittstelle Nav-Platine ↔ Hauptplatine / Wetterstation** (Entscheidung 22.11.2026): Kabel mit **Molex Micro-Fit 3.0 2×2**, Belegung identisch mit J9 der Wetterstation:

| Pin | Signal |
|---|---|
| 1 | +5 V (auf dem Host über PTC abgesichert) |
| 2 | TX Host → F9P (RTCM rein, Konfiguration) |
| 3 | GND |
| 4 | RX F9P → Host (UBX/NMEA raus bzw. RTCM an der Basis) |

- Ein UART genügt: Der F9P nimmt RTCM auf derselben Schnittstelle an, auf der er Positionen ausgibt (wie bei OpenMower üblich). Im Mäher geht der UART zum Pi (PL011, GPIO14/15, Bluetooth per Overlay aus).
- Datenpegel 3,3 V. Auf der Nav-Platine liegt **UART1** des F9P am Stecker (alle Protokolle; UART2 nur auf Lötpunkten), siehe [navplatine.md](navplatine.md).
- Nicht nach außen geführt: TIMEPULSE (PPS), RESET, SAFEBOOT → als Lötpunkte/Testpads auf der Nav-Platine (SAFEBOOT nur zur Wiederherstellung).
- **Kein Kompass:** Magnetometer neben drei BLDC-Motoren, Akku und Motorströmen wäre stark gestört; die Fahrtrichtung kommt aus GNSS-Bewegung und Gyro.
- **IMU auf der Hauptplatine statt auf der Nav-Platine:** Kipp- und Anhebeerkennung muss auch ohne Nav-Platine funktionieren; die Hauptplatine ist fest mit dem Chassis verschraubt (weniger Schwingung als ein Steckmodul); die IMU kostet wenig und muss nicht geschont werden.

**Pi ↔ STM32:** UART auf GPIO4/5 (Pi 4: UART3, Pi 5: UART2); GPIO0/1 bleiben für die HAT-EEPROM-Kennung frei. Details in [hauptplatine.md](hauptplatine.md).

**Lader: MP2759A statt BQ25756 (Vergleich 26.–27.11.2026, Entscheidung 28.11.2026):**
Der MP2759A (MPS, nur Buck, FETs integriert, 4–36 V, OVLO 36 V, abs. max. 45 V, 1–6S per Widerstand, bis 3 A, QFN-19 3 × 3 mm) reicht, weil das Netzteil der Station bei 1 A noch 28 V hält. Bei vollem Akku braucht er nur 1,5–2,4 V Abstand zwischen Eingang und Akku, also 22,3–23,4 V an den Kontakten.
- Wegfall gegenüber dem BQ25756: kein Buck-Boost (bei schwacher Station kein Vollladen), kein I2C und kein ADC (VBAT, IBAT, VAC, IAC, TS), Ladeschluss nur in Stufen (5S: 4,1 / 4,15 / 4,2 V pro Zelle, OTP-Variante), kein MPPT, weniger Spannungsreserve am Eingang (die SMBJ33CA klemmt bei vollem Pulsstrom über 45 V), keine Firmware-Vorlage aus OpenMower v2. Der Verlust von I2C/ADC wiegt wenig: Der BQ wurde nur aus der Station versorgt (nur angedockt erreichbar), alle Werte waren per Widerstand gesetzt, Akku- und Stationsspannung misst der STM32 selbst.
- Gewinn: rund 20 Bauteile weniger (4 Leistungs-FETs, Eingangsshunt, Bootstrap-Dioden, 1210-Kondensatoren, RC-Filter), etwa 40 % weniger Fläche, kein Layout mit zwei Schaltknoten, einfachere Firmware, NTC/JEITA eingebaut.
- Folgen für die Schaltung: Eingangsstrombegrenzung auf ca. 1 A (Netzteil 28 V / 1 A, vorher 2 A angenommen), VLIM ca. 23 V, Elko ≥ 47 µF am Eingang (Datenblatt ab 20 V). Der Lader misst Akku- und Systemstrom gemeinsam (das System bleibt am Akku, sonst läge die Systemschiene angedockt auf ca. 28 V), daher beendet die Firmware das Laden über den getrennt gemessenen Akkustrom und zieht dafür VLIM nach GND. Ohne Firmware hält er die Ladeschlussspannung, nach 20 h schaltet der Sicherheitstimer ab.
- Wie der BQ hat er keine Unterspannungsabschaltung für den Akku (das machen BMS und Firmware). Vorladen unter 3,0 V pro Zelle mit 10/20 % des Ladestroms, unter 2,0 V pro Zelle Erhaltungsladung mit 100 mA, das passt zum Wecken eines abgeschalteten BMS (nicht geprüft).
- Am Akku kommen bei 28 W Eingang rund 1,0–1,2 A an, abzüglich Pi und STM32 (ca. 5 W). Das passt zu den 1–1,5 A des Originals ohne Pi.
- Datenblatt: [MP2759A (Farnell)](https://www.farnell.com/datasheets/3632066.pdf), Eval-Board [EV2759A](https://www.mouser.com/pdfDocs/EV2759A-Q-00A.pdf).

Verworfen: ein einzelnes Board mit CM4 (F9P nicht wiederverwendbar, Respin trifft alles); Pi+HAT-Stapel am CAN-Kabel; drei separate Motorboards; Balancer (Pack hat BMS); OLED/Taster; MCP2515; DS3231.

**Platinenstrategie v1 (22.11.2026):** Bei JLCPCB machen die Grundkosten der Bestückung und die teuren Einzelteile den Preis aus, nicht die Stückzahl der billigen Teile. Daher kommt in v1 der Hauptplatine schon alles drauf, was am Ende drauf sein soll (Lader, Motorstufen, MCU, IMU, Pi-Header) – eine große Platine in der Originalkontur. Blöcke lassen sich per Jumper/Lötbrücke freischalten oder abtrennen (z. B. Lader bestückt, aber abschaltbar), Bauteile mit unsicherem Bedarf als DNP-Option. Nur der ZED-F9P sitzt auf der eigenen Nav-Platine, weil er über 100 € kostet und nur einmal gekauft werden soll.

**Ansteuerung der Motoren:** FOC im STM32 mit Hall-Sensoren (Timer-Hall-Interface), keine Trapez-Kommutierung. Vorteile: leiser, rund, das Drehmoment (Iq) ist direkt bekannt. Schlupf/Durchdrehen: Raddrehzahl per Input-Capture der Hall-Flanken, Vergleich mit dem Strom (wenig Drehmoment bei hoher Drehzahl) und mit der Bewegung aus IMU/GNSS. Einschränkung: Hall-Sensoren liefern nur 6 Schritte je elektrischer Umdrehung, bei sehr kleiner Drehzahl ist die Drehzahlauflösung grob.

**Kommunikation:** Pi ↔ STM32 per UART. Ethernet erst, wenn die OpenMower-v2-Software es erzwingt (v2-Hardware: CM4 + Trägerplatine, Ethernet zum STM32). Ethernet hätte den Vorteil, dass ROS zum Debuggen auch auf einem Desktop laufen kann; ohne Ethernet geht das über USB am STM32.

**ROS auf dem Pi:** OpenMower (Kartierung, Pfadplanung, Lokalisierung, Web-Oberfläche, NTRIP-Client) braucht ROS und damit einen Linux-Rechner. Der STM32 übernimmt alles Zeitkritische (FOC, Strom, Hall, Sicherheit, Lader, Sensoren).

**RTK-Korrekturdaten (NTRIP):**
- SAPOS Bayern HEPS: Caster `sapos-rtk.bayern.de:2101`, Mountpoint `VRS_3_4G_BY` (virtuelle Referenzstation, braucht NMEA-GGA vom Rover), Bereitstellungsgebühr ca. 20 €/Jahr
- frei: Centipede-Netz, RTK2go (Basen von Privatleuten, Abdeckung schwankt)
- eigene Basis: Nav-Platine an J9 der Wetterstation (`projects/wetterstation`, README „RTK-Basis“): F9P als feste Basis, RTCM per ESP32 (`stream_server`) zu `str2str` als NTRIP-Caster im Heimnetz. Zugangsdaten nicht ins Repo.

Sensorik: RTK-GNSS bleibt gesetzt (OpenMower, F9P vorhanden). Vorher Fix-Qualität an den kritischen Stellen des Gartens einen Tag loggen. Kamera später per USB für Hinderniserkennung möglich; LiDAR nur mit anderem Rechner, daher Rechner als austauschbares Modul.

Offen: freie Höhe. Pi 3 kopfüber auf der Hauptplatine ≈ 20 mm (Buchsen nach unten), ohne USB/Ethernet-Buchsen ≈ 10 mm. Pi Zero 2 W ≈ 10 mm, aber nur 512 MB RAM.

**Lage des Pi (Vorschlag 22.11.2026):** am hinteren Ende zwischen den Molex-Buchsen, x ≈ 112–197 mm, y ≈ 23–79 mm (eingezeichnet in `kontur.py` / `kontur_1zu1.pdf`). Abstand zu den Buchsengehäusen ca. 6 mm, keine Befestigungsbohrung des Originals im Weg. Kopfüber auf einem 2×20-Pfostenstecker: Die USB-/Ethernet-Buchsen des Pi zeigen dann zur Hauptplatine, darunter nur flache Bauteile; ihre Schmalseite liegt an der Heckkante. Wärme des SoC staut sich zwischen den Platinen (beim Pi 4 Kühlung vorsehen). Mit der 1:1-PDF und einem echten Pi im geöffneten Mäher prüfen, ob die Höhe unter der Schale reicht.

---

## 4. Tooling (wie Projekt badheizkoerper-ir)

- **SKiDL + uv** (`uv.lock`), feste Bauteil-Tags, Werte und Footprints im Code
- Eigener Schaltplan-Generator `kicad_schematic.py`, Netzlistenvergleich mit `kicad-cli`
- Platzierung per `pcbnew`-Skript (`LAYOUT`-Dict), kritische Leiterbahnen von Hand vorgelegt und gesperrt
- **Freerouting** headless über DSN/SES, danach DRC mit `kicad-cli`
- BOM mit LCSC-Nummern für JLCPCB
- Ein Repo für alle Boards mit gemeinsamer Bibliothek (CAN-Knoten, Regler, Stecker)
- Leistungspfade (Lader, Motorbrücken) nicht automatisch routen; vermutlich 4 Lagen
- Keine persönlichen Daten im Repo

---

## 5. Offene Punkte / nächste Schritte

- [x] Mähmotor: Widerstandsmessung aller Aderpaare → Phasen blau/weiß/gelb, Hall rot/schwarz/grau/grün/lila
- [x] Mähmotor: Diodentest → Versorgung mit Verpolschutz, Ausgänge Open-Collector
- [x] Radmotoren: Belegung (beide identisch), Phasen 4,2 Ω, Hall wie Mähmotor
- [ ] Radmotoren: Aufdruck fotografieren (optional), Hall-Spannung am laufenden Board gegenprüfen (optional)
- [x] Hall-Versorgung Mähmotor: 5 V
- [ ] Hall-Versorgung Radmotoren messen
- [ ] Motorströme im Betrieb messen, besonders den Anlaufstrom des Mähmotors: sobald die erste Hauptplatine im Mäher läuft (Plan siehe [Leistungsgrenzen der Original-Endstufen](#leistungsgrenzen-der-original-endstufen-11122026))
- [ ] Radmotor-Endstufe: Anzahl der NTMD5838NL je Motor nachzählen (zwei oder drei?)
- [ ] Unterseite der Hauptplatine fotografieren (Mikrocontroller, Motortreiber, Ladeschaltung)
- [x] Akku: Spannung 19,6 V (5S), gelbe Adern 3,9 kΩ und 10,7 kΩ gegen Minus
- [x] Akku: Belegung komplett (rot +, gelb A Kennwiderstand 3,9 kΩ, gelb B NTC, schwarz −)
- [ ] Akku: Etikett fotografieren (optional)
- [x] Ladekontakte gefunden: Lötlaschen am vorderen Zapfen, ein Kontakt → ES3B
- [x] Ladekontaktplatte von der Originalplatine ausgelötet (22.11.2026): wird auf der neuen Hauptplatine wiederverwendet, kein Ersatzteil nötig. Die Langlöcher (1,4 × 4 mm) müssen dazu genau passen.
- [x] Ladestation: Leerlauf 28,4 V DC, Plus links in Einfahrrichtung
- [x] Ladestation: Netzteil laut Typenschild 28 V / 1 A / 28 VA; Original lädt laut Handbuch mit 1–1,5 A
- [ ] Ladestation: Spannung unter Last (z. B. 1 A) und ob sie dauerhaft anliegt oder erst bei angedocktem Mäher; Kontakt zur ES3B als Plus bestätigen
- [ ] Funktion des grauen Kabels klären
- [ ] Hauptplatine vermessen: Kontur, Schraubpunkte, Halterpositionen, Steckerpositionen, Loch für die Stopptaste
- [ ] Freie Höhe über der Platine bei geschlossenem Oberteil messen (Platz für Pi und HAT?)
- [ ] Stoß- und Anhebesensoren lokalisieren (Hall-Sensor oder Schalter?)
- [x] Architektur: Hauptplatine mit Pi-Header und IMU + Nav-Platine (nur F9P, Kabel Micro-Fit 2×2 wie J9 der Wetterstation); Pi↔STM32 per UART, zusätzlich USB am STM32 für Desktop-Entwicklung; Ethernet erst bei Bedarf (OpenMower v2)
- [ ] Prüfen, ob das OpenMower-v2-Core-Board einzeln erhältlich ist (Discord) – Alternative: nur ein Minimo-Carrier-Board entwerfen
- [x] Motorströme nicht messbar (Originalmäher fährt ohne Begrenzungsdraht nicht) → stattdessen Testplatine mit Strommessung, siehe [testplatine.md](testplatine.md)
- [x] Steckerserie: **Molex Mini-Fit Jr. (4,2 mm)** – 4-polige Platinenbuchse als Mini-Fit Jr. identifiziert, Gegenstecker aus dem Lager passt auch in die 8-poligen Buchsen
- [x] Akkustecker: schwarzer Mini-Fit-Jr.-Stecker (2×2) vom Akku, steckt in der weißen 4-poligen Platinenbuchse; Kammerbelegung erfasst und per Widerstandsmessung bestätigt
- [x] Modularbuchse (RJ) auf der Hauptplatine: Kabel zur USB-Service-Platine hinten im Mäher; nur bei geöffnetem Mäher zugänglich → entfällt. Firmware-Update des STM32 stattdessen vom Pi aus (SWD über GPIO oder UART-Bootloader)
