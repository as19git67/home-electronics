# Anschlussplan Verteilergehäuse

Zeichnung: [`anschlussplan.svg`](anschlussplan.svg) bzw.
[`anschlussplan.pdf`](anschlussplan.pdf) (A2 quer, nicht maßstäblich). Sie
zeigt, wie die externen Komponenten an Platine, Geräte und Reihenklemmen
angeschlossen werden, nicht die genaue Lage der Stecker auf der Platine
(der Umbau auf das Camdenboss CNMB/6 kann sie noch verschieben).

Neu erzeugen (im Ordner `projects/gartenbewaesserung`):

    pip install cairosvg          # nur für das PDF
    python3 tools/make_anschlussplan.py

## Aufbau

Zweireihiges Hutschienengehäuse im Garten, Zuleitung über ein Erdkabel vom
Haus (L1, L2, L3, N, PE).

| Reihe | Gerät | Anschluss |
|---|---|---|
| 1 | G1 Netzteil 24 V DC | an L2 nach Q1; Ausgang auf J1 der Platine |
| 1 | K1 Koppelrelais (1 TE, Spule 24 V DC) | Kontakt 11–14 schaltet L2 nach Q1 zum Trafo; Spule A1 an J10 Pin 1 (+24 V), A2 an J10 Pin 3 (Relais 2) |
| 1 | T1 Trafo 230 V / 24 V AC | primär über K1 an L2; sekundär auf J15 |
| 1 | Q1 Schalter (1 TE) | schaltet L2 für G1 und K1/T1 |
| 1 | X0 Schuko-Steckdose (Hutschiene) | an L3 |
| 2 | A1 Platine Variante „Bewaesserung“ im CNMB/6 | siehe Stecker unten |
| 2 | A2 Ventilerweiterung im CNMB/3 (3 TE), neben A1 | J1 an J9 der Platine A1, J5 an 24 V von G1 |
| 2 | Reihenklemmen X3, X4, X1, X2, X5, X6 | Feldkabel |

L1 schaltet ein KNX-Aktor im Haus (nicht in diesem Gehäuse) und geht über
X1.1 → X2.1 direkt zur Pumpe im Brunnenschacht.

## Klemmenplan

| Klemme | innen (Gerät/Platine) | außen (Feldkabel) |
|---|---|---|
| X1.1 L1 | Brücke → X2.1 | Erdkabel L1 (im Haus per KNX geschaltet) |
| X1.2 L2 | Q1 Klemme 1 | Erdkabel L2 |
| X1.3 L3 | X0 L | Erdkabel L3 |
| X1.4 N | G1 N, T1 N, X0 N, Brücke → X2.2 | Erdkabel N |
| X1.5 PE | G1 PE, T1 PE, X0 PE, Brücke → X2.3 | Erdkabel PE |
| X2.1 L1 | von X1.1 | Pumpe L |
| X2.2 N | von X1.4 | Pumpe N |
| X2.3 PE | von X1.5 | Pumpe PE |
| X3.1–4 | J14 Pin 1–4 (Ventil 1–4, geschaltet) | Ventil 1–4 |
| X3.5–8 | J14 Pin 5–8 (Rückleiter 1–4) | Rückleiter Ventil 1–4 |
| X4.1 | J13 Pin 1 (+3,3 V) | 1-Wire-Kabel 1 und 2: VDD (rot) |
| X4.2 | J13 Pin 2 (DQ) | 1-Wire-Kabel 1 und 2: DQ (gelb) |
| X4.3 | J13 Pin 3 (GND) | 1-Wire-Kabel 1 und 2: GND (schwarz) |
| X4.4 | J12 Pin 1 (Schleife +, 24 V) | 4–20-mA-Sensor + |
| X4.5 | J12 Pin 2 (Schleife −, Signal) | 4–20-mA-Sensor − |
| X5.1 | A2 J4 Pin 3 (+24 V) | Kugelhahn M12 Pin 1 (braun) |
| X5.2 | A2 J4 Pin 5 (Steuersignal, +24 V = auf) | Kugelhahn M12 Pin 2 (weiß) |
| X5.3 | A2 J4 Pin 4 (GND) | Kugelhahn M12 Pin 3 (blau) |
| X5.4 | A2 J4 Pin 1 (Rückmeldung zu, 24 V) | Kugelhahn M12 Pin 4 (schwarz) |
| X5.5 | A2 J4 Pin 2 (Rückmeldung auf, 24 V) | Kugelhahn M12 Pin 5 (grau) |
| X6.1–4 | A2 J2 Pin 1–4 (Ventil 5–8, geschaltet) | Ventil 5–8 |
| X6.5–8 | A2 J2 Pin 5–8 (Rückleiter 5–8) | Rückleiter Ventil 5–8 |

Aderfarben der DS18B20 sind die übliche Belegung wasserdichter Fühler
(rot/gelb/schwarz); beim gekauften Fühler prüfen.

Platinenseitige Verdrahtung A1 (Micro-Fit, 0,5 mm²):

| Stecker | Pin | Gegenstelle |
|---|---|---|
| J1 | 1 / 2 | G1 + / − |
| J10 | 1 / 3 | K1 A1 / A2 (Relais 2 schaltet nach GND) |
| J15 | 1 / 3 | T1 sekundär 24 V AC (Pin 2 frei) |
| J9 | 1 / 2 / 4 / 5 | A2 J1 Pin 1 / 2 / 4 / 5 (+5 V, SDA, GND, SCL) |
| J12 | 1 / 2 | X4.4 / X4.5 |
| J13 | 1 / 2 / 3 | X4.1 / X4.2 / X4.3 (Pin 4 GND frei) |
| J14 | 1–8 | X3.1–8 |
| J11, J16, J10 Pin 2/4/5/6, J9 Pin 3/6 | – | frei |

Ventilerweiterung A2 (Micro-Fit, 0,5 mm²):

| Stecker | Pin | Gegenstelle |
|---|---|---|
| J1 | 1 / 2 / 4 / 5 | A1 J9 Pin 1 / 2 / 4 / 5 (Kabel 1:1, Pin 3/6 frei) |
| J5 | 1 / 2 | G1 + / − (24 V für den Kugelhahn, direkt vom Netzteil) |
| J6 | 1–6 | frei, schleift den Bus für eine weitere Platine durch |
| J3 | 1 / 3 | T1 sekundär 24 V AC, parallel zu A1 J15 (Pin 2 frei) |
| J4 | 1–5 | X5 (siehe Klemmenplan), Pin 6 frei |
| J2 | 1–8 | X6.1–8 |

**Kabel J9–J1 beschriften:** Steckt es in J10 der Platine A1, löst dort die
Sicherung F1 aus. J3 so anschließen wie J15 (Pin 1 an dieselbe Trafoklemme).

## Annahmen und offene Punkte

Diese Punkte sind nicht festgelegt und stehen auch in der Zeichnung (A1–A16):

1. **A1 Absicherung im Haus:** L1, L2, L3 je eigener Leitungsschutzschalter,
   Werte offen. Steckdose X0 und Pumpe im Außenbereich: Fehlerstromschutz
   30 mA (im Haus) vorgesehen.
2. **A2 Gemeinsamer N:** Ein N für L1–L3 setzt einen gemeinsamen (4-poligen)
   FI voraus. Getrennte FI je Phase mit gemeinsamem N lösen aus.
3. **A3 PE:** Erdkabel-PE auf X1.5, von dort zu G1, T1 (falls Schutzklasse
   I), X0 und zur Pumpe. Verteiler aus Kunststoff.
4. **A4 Querschnitte:** Erdkabel nach Länge und Absicherung im Haus;
   230 V im Verteiler z. B. 1,5 mm² mit Aderendhülsen. Micro-Fit-Seite
   0,5 mm² (siehe [`docs/steckverbinder-molex.md`](../../../docs/steckverbinder-molex.md)).
5. **A5 Trafo:** Leistung und Primärsicherung laut Datenblatt des Trafos
   offen. Kontakt von K1 für den Einschaltstrom (Ringkern) bemessen.
6. **A6 SELV:** 0 V des Netzteils und die 24-V-AC-Seite sind nicht mit PE
   verbunden.
7. **A7 1-Wire / Steckdose:** Beide 1-Wire-Kabel parallel auf X4.1–3
   (Klemmen mit zwei Klemmstellen außen oder Brücken). Lage von X0 in Reihe 1
   angenommen (in der Beschreibung ohne Platz).
8. **A8 Pumpe:** Der KNX-Aktor schaltet die Pumpe, sie hat einen eigenen
   Trockenlaufschutz. Relais 1 der Platine (in `gartenbewaesserung.yaml`
   „Pumpe“) bleibt frei.
9. **A9 Reserve:** J11 und J16 (24-V-DC-Ausgänge, zusammen höchstens
   2 A) und Relais 1, 3, 4 bleiben frei. Der Kugelhahn gehört nicht an J11/J16
   und nicht an die 3,3-V-Eingänge J4/J5 von A1.
10. **A10 Q1** trennt nur L2. Zum Arbeiten im Verteiler L1–L3 im Haus
    abschalten. Arbeiten an 230 V nur durch eine Elektrofachkraft.
11. **A11 Ventile:** Kabel und Lage der Ventile offen; die Platine führt je
    Ventil einen eigenen Rückleiter.
12. **A12 Schirm** des 4–20-mA-Kabels (falls vorhanden): Anschluss offen.
13. **A13 Ventile 5–8** nur, wenn gebraucht; sonst entfallen J2, J3 und X6.
    Trafo-Leistung (A5) für alle gleichzeitig offenen Ventile bemessen.
14. **A14 Kugelhahn** (FSA BM-1-24LM5FS-2W) so montieren, dass er ohne
    Steuersignal geschlossen ist. Fallen die 24 V aus, bleibt er stehen. Den
    Strom des Steuereingangs nennt das Datenblatt nicht (Annahme: höchstens
    0,1 A).
15. **A15 Kabel und Lage des Kugelhahns** offen. Feldkabel mit M12-Buchse
    (5-polig, A-kodiert). Antrieb IP44: vor Strahlwasser und Überflutung
    schützen.
16. **A16 Weitere Platine:** J6 der Ventilerweiterung schleift I²C und +5 V
    durch (Kabel 2×3 1:1 an J1 der nächsten Platine). Dort die Adresse mit
    JP1/JP2 umstellen; alle zusammen höchstens 200 mA aus J9.
