# Sprachausgabe (Lautsprecher am Raspberry Pi)

Der Pi spricht Meldungen offline aus (Text to Speech), zusätzlich zum Summer.
Der Summer bleibt am Mikrocontroller (PD12) und ist für alles da, was ohne
laufenden Pi gemeldet werden muss: Not-Aus, Fehler beim Start, Pi abgestürzt.

## Schaltung

| Teil | Wert | Aufgabe |
|---|---|---|
| U (u_amp) | MAX98357AETE+ (TQFN-16 3x3) | I2S-DAC mit Class-D-Verstärker, filterlos |
| J (j_spk) | JST PH 2-polig stehend | Lautsprecher 4–8 Ω |
| r_pi_12/35/40 | 33 Ω | Serienwiderstände BCLK, LRCLK, DIN am Pi |
| r_amp_sd | 680k 1 % | Pi-GPIO16 → SD_MODE |
| r_amp_gain | 0 Ω | GAIN_SLOT an GND = 12 dB |
| c_amp_vdd, c_amp_hf | 10 µF, 100 nF | Abblockung an VDD |

- Versorgung aus der 5-V-Schiene des Pi (LMR33640, 4 A). Schaltet der
  Mikrocontroller die Pi-Versorgung ab, ist auch der Verstärker aus.
- **SD_MODE:** Pi-GPIO16 High über 680k gegen den internen 100k-Pull-down
  ergibt etwa 0,42 V, das ist der Modus „(L+R)/2“ (Mono-Mischung). GPIO16 Low,
  Pi aus oder Pi im Start: Verstärker abgeschaltet, kein Rauschen, kein
  Knacken. Rechnung laut Datenblatt: R_LARGE = 222,2 × 3,3 V − 100 = 634k; bestückt ist
  der nächste Preferred-Wert bei JLCPCB, 680k (Fenster (L+R)/2: 0,16–0,77 V).
- **Verstärkung:** 0 Ω an GND = 12 dB. Ohne Widerstand 9 dB, 100k gegen GND
  15 dB.
- Leistung laut Datenblatt bei 5 V: 3,2 W an 4 Ω, 1,8 W an 8 Ω (10 % THD).
  Ein 1-W-Lautsprecher braucht daher eine Lautstärkegrenze in der Software
  (siehe unten).
- Kein Ausgangsfilter nötig, der Lautsprecher muss aber mindestens 10 µH
  Induktivität haben (übliche Lautsprecher haben 20–100 µH). Die
  Lautsprecherleitungen (SPK_P, SPK_N) laufen in der Netzklasse „Mittel“
  (0,4 mm). Kabel zum Lautsprecher kurz und verdrillt halten.

### Pi-Pins

| Pi-Pin | GPIO | Funktion |
|---|---|---|
| 12 | GPIO18 | PCM_CLK (BCLK), 33 Ω |
| 35 | GPIO19 | PCM_FS (LRCLK), 33 Ω |
| 40 | GPIO21 | PCM_DOUT (DIN), 33 Ω |
| 36 | GPIO16 | Verstärker ein (SD_MODE über 680k) |

Die Pins waren bisher frei. Pi 4 und Pi 5 haben I2S auf denselben Pins.

### Lage auf der Platine

Verstärker und Stecker sitzen links neben dem Pi (nicht darunter), damit der
Lautsprecher bei montiertem Pi angesteckt werden kann und die
Lautsprecherleitungen kurz bleiben. Die I2S-Leitungen kommen von der Pi-Leiste.

## Pi einrichten

In `/boot/firmware/config.txt` (zusätzlich zu den Einträgen aus
[`../pi/setup/README.md`](../pi/setup/README.md)):

```
dtparam=audio=off                    # analoger Ausgang aus, Karte 0 ist dann der MAX98357A
dtoverlay=max98357a,sdmode-pin=16    # Treiber schaltet GPIO16 nur während der Wiedergabe ein
```

Der Treiber setzt GPIO16 beim Start der Wiedergabe auf High und danach wieder
auf Low. Der Verstärker ist also nur an, solange etwas abgespielt wird.

Test nach dem Neustart:

```sh
aplay -l                                    # Karte "MAX98357A" muss erscheinen
speaker-test -c 1 -t sine -f 440 -l 1
```

### Text to Speech offline mit Piper

[Piper](https://github.com/OHF-voice/piper1-gpl) (GPL-3.0, `pip install piper-tts`,
fertige ARM64-Pakete) läuft auf dem Pi 4 schneller als Echtzeit. Deutsche
Stimme z. B. `de_DE-thorsten-medium`.

```sh
python3 -m venv /opt/piper && /opt/piper/bin/pip install piper-tts
sudo mkdir -p /opt/piper/voices
sudo /opt/piper/bin/python -m piper.download_voices --data-dir /opt/piper/voices de_DE-thorsten-medium
/opt/piper/bin/python -m piper --data-dir /opt/piper/voices -m de_DE-thorsten-medium \
    -f /tmp/meldung.wav -- 'Mähen beendet, fahre zur Ladestation.'
aplay /tmp/meldung.wav
```

Häufige Meldungen einmal erzeugen und als WAV ablegen, dann klingen sie ohne
Verzögerung. Wie OpenMower (im Docker-Container) die Ausgabe auslöst, legt die
Pi-Software fest (offen).

### Lautstärke begrenzen

Für einen 1-W-Lautsprecher an 8 Ω die Lautstärke begrenzen, z. B. mit einem
ALSA-`softvol` in `/etc/asound.conf` oder indem die WAV-Dateien mit höchstens
etwa −4 dBFS erzeugt werden. Mit 4-Ω-Lautsprechern ab 3 W ist das nicht nötig.

## Gehäuse

Das Gehäuse ist wasserdicht verschlossen. Hinter einer geschlossenen Wand
wäre die Sprache deutlich zu leise und dumpf. Daher:

- **Wasserdichter Lautsprecher (IP67, Membran aus Mylar oder beschichtetem
  Kunststoff)** direkt in eine Öffnung des Gehäuses setzen und rundum dicht
  einkleben (z. B. Silikon oder Dichtring). Die Membran ist dann selbst die
  Gehäusewand. Beispiel: PUI Audio AS04008PO-2-WR-R (40 mm, 8 Ω, 1 W,
  Ausführung „WR“ = wasserfest). Schutzart vor dem Kauf im Datenblatt prüfen.
- Öffnung nach unten oder zur Seite, nicht nach oben, damit kein Wasser auf
  der Membran stehen bleibt. Ein Gitter davor schützt vor Gras und Steinen.
- **Druckausgleich:** Ein dicht verschlossenes Gehäuse „atmet“ bei
  Temperaturwechseln. Das drückt auf die Membran und auf die Dichtungen. Ein
  Druckausgleichselement (z. B. Gore-Membran zum Einschrauben oder Aufkleben)
  im Gehäuse verhindert das und lässt kein Wasser durch.
- Alternative mit normalem Lautsprecher: akustisch durchlässige, wasserdichte
  Membran (z. B. Gore Acoustic Vent) vor den Lautsprecher. Das ist teurer
  und leiser als ein IP67-Lautsprecher.

## Datenblätter (nur verlinkt)

- MAX98357A/B: https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf
- Overlay `max98357a` (Parameter `sdmode-pin`, Standard GPIO4):
  https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/max98357a-overlay.dts
