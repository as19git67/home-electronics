"""
wetterstation – ESP32-Wetterstation mit ESPHome (SKiDL)
=======================================================

Vier Platinen, alle aus diesem Skript:

1. Hauptplatine (kicad/wetterstation.*) im Außengehäuse am Mast
   - ESP32-WROOM-32UE (U.FL für externe Antenne) direkt aufgelötet, eigener
     3,3-V-LDO, Programmierleiste
   - Versorgung 5 V vom Hutschienen-Netzteil: Sicherung, TVS, Verpolschutz,
     3,3-V-LDO AP7361C
   - zwei Reed-Eingänge (Windmesser, Regenwippe): Pull-up, RC-Entprellung,
     Schmitt-Trigger 74LVC2G17, ESD-Schutz
   - I²C-Bus A (kurz): Luftdruck BMP390 auf der Platine, Anschluss für den
     abgesetzten Sensorkopf (SHT45 im Strahlungsschutz)
   - I²C-Bus B (eigener Bus, Kabel bis 2–3 m) zum Windkopf
   - UART-Anschluss für eine RTK-Basis (u-blox ZED-F9P): der ESP32 reicht
     die RTCM-Korrekturdaten per WLAN an einen NTRIP-Caster weiter
   - 16-bit-ADC ADS1115 für den Bodenfeuchtesensor SMT50 (Feuchte und
     Temperatur, je 0–3 V) und die Versorgungsspannung
   - Stecker: Molex Micro-Fit 3.0 (rechtwinklig), Sensoren oben, 5 V unten
2. Windkopf (kicad/windkopf.*) im Gehäuse des Windmessers
   - Helligkeitssensor VEML7700 (3,3 V kommen über das Kabel)
3. Sensorkopf (kicad/sensorkopf.*) im Strahlungsschutz (SHT45) bzw. darauf (VEML7700)
   - SHT45 (Temperatur/Feuchte), abgesetzt vom Gehäuse; Variante „Licht“: VEML7700
4. Bewässerungsplatine (kicad/ventilerweiterung.*, nur Bewässerung) im
   Hutschienengehäuse CNMB/6: alles, was 24 V braucht. Acht Ventile 24 V AC,
   Motorkugelhahn, Relaistreiber, zwei Ausgänge 24 V DC, 4–20-mA-Eingang,
   Wandler 24 V -> 5 V (versorgt auch die Hauptplatine) und Watchdog. Hängt
   per I²C an J9 der Hauptplatine (docs/ventilerweiterung.md).

Die Hauptplatine ist bei Wetterstation und Gartenbewässerung
(../gartenbewaesserung) gleich bestückt und läuft immer mit 5 V. An J8 hängt
bei der Wetterstation der Windkopf (I²C B), bei der Bewässerung der 1-Wire-Bus
(DS18B20 an GPIO32, der 2,2k Pull-up passt für beides).

GPIO-Belegung:
    I²C A (BMP390, ADS1115, Sensorkopf)  GPIO21 (SDA), GPIO22 (SCL)
    I²C B (Windkopf, VEML7700)           GPIO32 (SDA), GPIO33 (SCL)
    Windmesser (Reed)                    GPIO34
    Regenwippe (Reed)                    GPIO35
    Status-LED                           GPIO4
    UART2 GNSS-Basis (F9P) TX / RX       GPIO17 / GPIO16
    Bewässerung: 1-Wire (an J8)          GPIO32
                 I²C an J9               GPIO17 (SDA), GPIO16 (SCL)
                 Watchdog-Takt an J9.3   GPIO25

Aufruf:
    uv run wetterstation.py
        -> ERC und KiCad-Schaltpläne kicad/wetterstation.kicad_sch,
           kicad/windkopf.kicad_sch, kicad/sensorkopf.kicad_sch

Die Schaltpläne werden aus diesem Code erzeugt und sind Dokumentation:
nicht in KiCad editieren, sondern hier ändern und neu erzeugen.
"""

import os
import sys
from pathlib import Path

# Gemeinsame Werkzeuge (kicad_schematic.py, esp_parts.py) liegen in tools/
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

# ---------------------------------------------------------------------------
# KiCad-Bibliotheken finden (macOS-Standardinstallation als Fallback)
# ---------------------------------------------------------------------------
_MAC_KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
if "KICAD_SYMBOL_DIR" not in os.environ and (_MAC_KICAD / "symbols").exists():
    os.environ["KICAD_SYMBOL_DIR"] = str(_MAC_KICAD / "symbols")
for _v in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD8_SYMBOL_DIR",
           "KICAD7_SYMBOL_DIR", "KICAD6_SYMBOL_DIR"):
    if "KICAD_SYMBOL_DIR" in os.environ:
        os.environ.setdefault(_v, os.environ["KICAD_SYMBOL_DIR"])

from skidl import ERC, POWER, SKIDL, TEMPLATE, Net, Part, Pin  # noqa: E402

from esp_parts import AP7361C, ESP32_WROOM  # noqa: E402

# ---------------------------------------------------------------------------
# Bauteil-Vorlagen
# ---------------------------------------------------------------------------
FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric"
FP_1206_FUSE = "Fuse:Fuse_1206_3216Metric"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"

R = Part("Device", "R", dest=TEMPLATE, footprint=FP_R0603)
C = Part("Device", "C", dest=TEMPLATE, footprint=FP_C0603)


def resistor(tag, value, footprint=FP_R0603):
    return R(value=value, footprint=footprint, tag=tag)


def cap(tag, value, footprint=FP_C0603):
    return C(value=value, footprint=footprint, tag=tag)


def terminal(tag, n, value):
    """Schraubklemme im Raster 3,5 mm (z. B. Phoenix PT 1,5/n-3,5-H oder Nachbau)."""
    return Part("Connector_Generic", f"Conn_01x{n:02d}", tag=tag, value=value,
                footprint=f"TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-{n}-3.5-H"
                          f"_1x{n:02d}_P3.50mm_Horizontal")


# Molex Micro-Fit 3.0 (Raster 3 mm), rechtwinklig, Steckseite zur Platinenkante
MICROFIT = {
    # Art: (Pins, Footprint, Printbuchse; Gegenstücke in docs/steckverbinder-molex.md)
    "1x2": (2, "Connector_Molex:Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal", "43650-0202"),
    "1x3": (3, "Connector_Molex:Molex_Micro-Fit_3.0_43650-0300_1x03_P3.00mm_Horizontal", "43650-0302"),
    "1x4": (4, "Connector_Molex:Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal", "43650-0402"),
    "2x1": (2, "Connector_Molex:Molex_Micro-Fit_3.0_43045-0200_2x01_P3.00mm_Horizontal", "43045-0202"),
    "2x2": (4, "Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal", "43045-0402"),
    "2x3": (6, "Connector_Molex:Molex_Micro-Fit_3.0_43045-0600_2x03_P3.00mm_Horizontal", "43045-0602"),
    "2x4": (8, "Connector_Molex:Molex_Micro-Fit_3.0_43045-0800_2x04_P3.00mm_Horizontal", "43045-0802"),
}


def microfit(tag, kind, value):
    """
    Molex Micro-Fit 3.0 Stiftleiste. Pinbelegung der 2x2-Leisten (Draufsicht,
    Steckseite oben): links Pin 1 (VCC) und Pin 3 (GND), rechts Pin 2 und 4
    (SDA/SCL bzw. ADC1/ADC2). 2x1: Pin 1 Signal, Pin 2 GND.
    """
    n, fp, mpn = MICROFIT[kind]
    p = Part("Connector_Generic", f"Conn_01x{n:02d}", tag=tag, value=value, footprint=fp)
    p.fields["MPN"] = f"Molex {mpn}"
    return p


def solder_pads(tag, n, value):
    """Lötaugen im Raster 2,54 mm für die Kabeladern der kleinen Sensorplatinen."""
    return Part("Connector_Generic", f"Conn_01x{n:02d}", tag=tag, value=value,
                footprint=f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical")


def esd(tag, io1, io2, vcc, gnd):
    """Nexperia PRTR5V0U2X: zwei Leitungen gegen ESD/Überspannung auf die Versorgung klemmen."""
    u = Part("Power_Protection", "PRTR5V0U2X", tag=tag, value="PRTR5V0U2X")
    u["VCC"] += vcc
    u["GND"] += gnd
    u["I/O1"] += io1
    u["I/O2"] += io2
    return u


# 74LVC2G17 (zwei Schmitt-Trigger-Puffer, SOT-363): eigenes einteiliges Symbol,
# das KiCad-Symbol hat drei Teile (der Generator zeichnet nur einteilige).
# Pinbelegung laut Datenblatt (Nexperia/TI, Gehäuse SOT-363/SC-70-6):
# 1 = 1A, 2 = GND, 3 = 2A, 4 = 2Y, 5 = VCC, 6 = 1Y.
LVC2G17 = Part(
    name="74LVC2G17", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="Package_TO_SOT_SMD:SOT-363_SC-70-6",
    pins=[Pin(num="1", name="1A", func=Pin.types.INPUT),
          Pin(num="2", name="GND", func=Pin.types.PWRIN),
          Pin(num="3", name="2A", func=Pin.types.INPUT),
          Pin(num="4", name="2Y", func=Pin.types.OUTPUT),
          Pin(num="5", name="VCC", func=Pin.types.PWRIN),
          Pin(num="6", name="1Y", func=Pin.types.OUTPUT)],
)
LVC2G17.sym_sides = {"left": ["5", "1", "3", "2"], "right": ["6", "4"]}

# Vishay VEML7700-TT (Umgebungslicht, I²C 0x10, VDD 2,5–3,6 V): kein KiCad-Symbol.
# Pins laut Datenblatt: 1 = SCL, 2 = VDD, 3 = GND, 4 = SDA.
VEML7700 = Part(
    name="VEML7700", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="esp-hardware:Vishay_VEML7700-TT",
    pins=[Pin(num="1", name="SCL", func=Pin.types.INPUT),
          Pin(num="2", name="VDD", func=Pin.types.PWRIN),
          Pin(num="3", name="GND", func=Pin.types.PWRIN),
          Pin(num="4", name="SDA", func=Pin.types.BIDIR)],
)
VEML7700.sym_sides = {"left": ["4", "1"], "right": ["2", "3"]}

# Bosch BMP390 (Luftdruck, LGA-10 2 x 2 mm, VDD/VDDIO 1,65–3,6 V): kein KiCad-Symbol.
# Pins laut Datenblatt: 1 VDDIO, 2 SCK, 3 VSS, 4 SDI, 5 SDO, 6 CSB, 7 INT,
# 8 VSS, 9 VSS, 10 VDD. I²C-Adresse 0x76 (SDO an GND) bzw. 0x77 (SDO an VDDIO).
BMP390 = Part(
    name="BMP390", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="esp-hardware:Bosch_BMP390_LGA-10_2x2mm",
    pins=[Pin(num="1", name="VDDIO", func=Pin.types.PWRIN),
          Pin(num="2", name="SCK", func=Pin.types.INPUT),
          Pin(num="3", name="VSS", func=Pin.types.PWRIN),
          Pin(num="4", name="SDI", func=Pin.types.BIDIR),
          Pin(num="5", name="SDO", func=Pin.types.INPUT),
          Pin(num="6", name="CSB", func=Pin.types.INPUT),
          Pin(num="7", name="INT", func=Pin.types.OUTPUT),
          Pin(num="8", name="VSS", func=Pin.types.PWRIN),
          Pin(num="9", name="VSS", func=Pin.types.PWRIN),
          Pin(num="10", name="VDD", func=Pin.types.PWRIN)],
)
BMP390.sym_sides = {"left": ["4", "2", "5", "6"], "right": ["10", "1", "7"],
                    "bottom": ["3", "8", "9"]}


# TI TCA9539 (16-bit-Portexpander mit RESET, I²C 0x74–0x77): kein KiCad-Symbol.
# Pins laut Datenblatt SCPS202C (TSSOP-24): 1 /INT, 2 A1, 3 /RESET, 4–11 P00–P07, 12 GND,
# 13–20 P10–P17, 21 A0, 22 SCL, 23 SDA, 24 VCC. Registergleich mit TCA9555.
TCA9539 = Part(
    name="TCA9539PWR", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
    pins=[Pin(num="1", name="INT", func=Pin.types.OPENCOLL),
          Pin(num="2", name="A1", func=Pin.types.INPUT),
          Pin(num="3", name="RESET", func=Pin.types.INPUT),
          *[Pin(num=str(4 + i), name=f"P0{i}", func=Pin.types.BIDIR) for i in range(8)],
          Pin(num="12", name="GND", func=Pin.types.PWRIN),
          *[Pin(num=str(13 + i), name=f"P1{i}", func=Pin.types.BIDIR) for i in range(8)],
          Pin(num="21", name="A0", func=Pin.types.INPUT),
          Pin(num="22", name="SCL", func=Pin.types.INPUT),
          Pin(num="23", name="SDA", func=Pin.types.BIDIR),
          Pin(num="24", name="VCC", func=Pin.types.PWRIN)],
)
TCA9539.sym_sides = {"left": ["24", "23", "22", "21", "2", "3", "1", "12"],
                     "right": [str(n) for n in (*range(4, 12), *range(13, 21))]}


# ---------------------------------------------------------------------------
# Hauptplatine
# ---------------------------------------------------------------------------
def power_input(v_raw, v5, v3v3, gnd):
    """
    5 V DC an J1 (Hutschienen-Netzteil, Wetterstation) oder an J9 Pin 6 (von der
    Bewässerungsplatine), beide am selben Netz V_IN; nie beides zugleich anschließen.
    Sicherung 1 A -> TVS (Spitzen vom Kabel) -> Schottky SS34 gegen Verpolung
    (~0,35 V Abfall) -> +5 V -> 47 µF Puffer -> AP7361C-33E (3,3 V / 1 A,
    Dropout ~0,36 V bei 1 A).
    5-V-Kabel kurz halten bzw. >= 0,75 mm², sonst sackt die Spannung bei den
    WLAN-Stromspitzen (bis ~0,5 A) zu weit ab.
    """
    j = microfit("j_dc", "1x2", "5V DC")
    v_fused = Net("V_IN_FUSED")
    j[1] += v_raw
    j[2] += gnd
    fuse = Part("Device", "Fuse", tag="f_in", value="1A", footprint=FP_1206_FUSE)
    fuse[1, 2] += v_raw, v_fused
    tvs = Part("Device", "D_TVS", tag="tvs_in", value="SMBJ5.0CA",
               footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += v_fused, gnd
    d = Part("Diode", "SS34", tag="d_rev", value="SS34", footprint="Diode_SMD:D_SMA")
    d["A"] += v_fused
    d["K"] += v5

    c_bulk = cap("c_5v_bulk", "47uF 10V X5R", FP_C1210)
    c_bulk[1, 2] += v5, gnd
    c_hf = cap("c_5v_hf", "100nF")
    c_hf[1, 2] += v5, gnd

    ldo = AP7361C(tag="ldo_3v3", value="AP7361C-33E")
    ldo["VI"] += v5
    ldo["VO"] += v3v3
    ldo["GND"] += gnd
    c_li = cap("c_ldo_in", "10uF", FP_C0805)
    c_li[1, 2] += v5, gnd
    c_lo = cap("c_ldo_out", "22uF", FP_C0805)
    c_lo[1, 2] += v3v3, gnd


def esp32_module(v5, v3v3, gnd, gpio):
    """
    ESP32-WROOM-32UE (wie der 32E beim Badheizkörper, aber mit U.FL-Buchse für
    eine externe Antenne; gleiche Pins): 3V3 mit 22 µF + 100 nF und EN 10k + 1 µF
    wie die Peripherieschaltung im Espressif-Datenblatt (v2.1, S. 39), IO0 10k Pull-up,
    Programmierleiste 1:1 zum Waveshare-FT232-Modul, Zusatzanschluss
    5 V / frei / GND / IO0 zum Flashen ohne Netzteil. Strapping-Pins
    IO2, IO5, IO12, IO15 bleiben frei. U.FL-Buchse zur Platinenkante.
    gpio: dict ESP-Pinname -> Netz
    """
    esp = ESP32_WROOM(tag="esp", value="ESP32-WROOM-32UE-N4",
                      footprint="esp-hardware:ESP32-WROOM-32UE_Via0.3")
    esp["VDD"] += v3v3
    for n in ("1", "15", "38", "39"):
        esp[n] += gnd
    en, io0 = Net("ESP_EN"), Net("ESP_IO0")
    txd0, rxd0 = Net("ESP_TXD0"), Net("ESP_RXD0")
    esp["EN"] += en
    esp["IO0"] += io0
    esp["TXD0/IO1"] += txd0
    esp["RXD0/IO3"] += rxd0
    for name, net in gpio.items():
        esp[name] += net
    used = {"1", "2", "3", "15", "25", "34", "35", "38", "39"} | {
        str(esp[name].num) for name in gpio}
    for pin in esp.pins:
        if str(pin.num) not in used:
            pin += NC  # noqa: F821

    c_vdd = cap("c_esp_vdd", "100nF")
    c_vdd[1, 2] += v3v3, gnd
    c_bulk = cap("c_esp_bulk", "22uF", FP_C0805)   # Espressif: 22 µF + 100 nF an 3V3
    c_bulk[1, 2] += v3v3, gnd
    r_en = resistor("r_en", "10k")
    r_en[1, 2] += v3v3, en
    c_en = cap("c_en", "1uF")
    c_en[1, 2] += en, gnd
    r_io0 = resistor("r_io0", "10k")
    r_io0[1, 2] += v3v3, io0

    prog = Part("Connector_Generic", "Conn_01x06", tag="j_prog", value="FT232 1:1",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    prog[1] += NC  # noqa: F821   VCCIO (Modul) – nicht anschließen
    prog[2, 3, 4, 5] += gnd, rxd0, txd0, en
    prog[6] += NC  # noqa: F821   CTS# (Modul)
    boot = Part("Connector_Generic", "Conn_01x04", tag="j_boot", value="5V/-/GND/IO0",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    boot[1] += v5
    boot[2] += NC  # noqa: F821
    boot[3, 4] += gnd, io0


def sensor_supply(v3v3, v3s, gnd):
    """
    +3V3_S für die Bausteine mit 0,5-/0,65-mm-Raster (BMP390, ADS1115,
    74LVC2G17) über eine Ferritperle: Die Hauptleitung +3V3 kann so breit
    geführt werden, wie Espressif es für die Modulversorgung verlangt
    (mind. 20 mil), und Barometer und ADC bekommen eine ruhigere Versorgung.
    """
    fb = Part("Device", "FerriteBead_Small", tag="fb_3v3s", value="GZ1608D601TF",
              footprint="Inductor_SMD:L_0603_1608Metric")
    fb[1, 2] += v3v3, v3s
    c = cap("c_3v3s", "1uF")
    c[1, 2] += v3s, gnd


def status_led(gpio, gnd):
    """Grüne LED an GPIO4 (high = an), ca. 1 mA – reicht im Gehäuse zur Kontrolle."""
    r = resistor("r_led", "1k")
    led = Part("Device", "LED", tag="led", value="grün",
               footprint="LED_SMD:LED_0805_2012Metric")
    gpio & r & led["A K"] & gnd
    r[2].net.name = "LED_A"


def reed_inputs(v3v3, v3s, gnd, wind_line, out_wind, out_rain):
    """
    Reed-Kontakte schalten nach GND. Je Eingang:
      10k Pull-up an der Leitung (Kontaktstrom ~0,3 mA), 1k in Reihe,
      100 nF nach GND -> Anstieg ~1,1 ms, Abfall ~0,1 ms. Prellen (< 1 ms)
      wird geschluckt; Windrad bis > 100 Hz (bei 2,4 km/h je Hz > 240 km/h).
      74LVC2G17 macht daraus saubere Flanken für den Pulszähler (PCNT).
      PRTR5V0U2X klemmt Störungen vom Kabel auf 3,3 V/GND.
    Windmesser und Regenwippe haben je eine eigene 2-polige Micro-Fit-Leiste
    (Pin 1 Kontakt, Pin 2 GND).
    """
    jw = microfit("j_wind", "2x1", "Windmesser")
    jw[1, 2] += wind_line, gnd
    j = microfit("j_rain", "2x1", "Regenwippe")
    rain_line = Net("RAIN_REED")
    j[1, 2] += rain_line, gnd
    esd("esd_reed", wind_line, rain_line, v3v3, gnd)

    u = LVC2G17(tag="schmitt", value="74LVC2G17")
    u["VCC"] += v3s
    u["GND"] += gnd
    c_u = cap("c_schmitt", "100nF")
    c_u[1, 2] += v3s, gnd
    for name, line, inp, out in (("wind", wind_line, "1A", "1Y"), ("rain", rain_line, "2A", "2Y")):
        r_pu = resistor(f"r_pu_{name}", "10k")
        r_pu[1, 2] += v3v3, line
        node = Net(f"{name.upper()}_RC")
        r_s = resistor(f"r_s_{name}", "1k")
        r_s[1, 2] += line, node
        c = cap(f"c_{name}", "100nF")
        c[1, 2] += node, gnd
        u[inp] += node
    u["1Y"] += out_wind
    u["2Y"] += out_rain


def i2c_local(v3v3, v3s, gnd, sda, scl):
    """
    I²C-Bus A (100 kHz): BMP390 und ADS1115 auf der Platine, Sensorkopf über
    ein kurzes Kabel (bis ca. 2 m, 4 Adern). 4,7k Pull-ups, ESD am Stecker.
    Stecker J6 (Micro-Fit 2x2): 1 +3,3 V, 3 GND, 2 SDA, 4 SCL.
    """
    for tag, net in (("r_sda_a", sda), ("r_scl_a", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += v3v3, net

    # Luftdruck: im Gehäuse unkritisch (Druck hängt nicht von der Gehäusewärme ab),
    # Gehäuse braucht aber einen Druckausgleich (Membranventil).
    bmp = BMP390(tag="bmp", value="BMP388")    # pingleich zum BMP390
    bmp["VDD"] += v3s
    bmp["VDDIO"] += v3s
    bmp["CSB"] += v3s           # CSB high = I²C
    bmp["SDO"] += gnd           # Adresse 0x76
    for gp in bmp["VSS"]:
        gp += gnd
    bmp["SDI"] += sda
    bmp["SCK"] += scl
    bmp["INT"] += NC  # noqa: F821
    for tag in ("c_bmp", "c_bmp_io"):   # je 100 nF an VDD und VDDIO (Datenblatt)
        c = cap(tag, "100nF")
        c[1, 2] += v3s, gnd

    j = microfit("j_th", "2x2", "Sensorkopf")
    j[1, 2, 3, 4] += v3v3, sda, gnd, scl
    esd("esd_th", sda, scl, v3v3, gnd)


def adc_smt50(v5, v3v3, v3s, gnd, sda, scl):
    """
    TRUEBNER SMT50: Versorgung 3,3–30 V (~3 mA), Ausgänge 0–3 V,
    Ausgangswiderstand 10 kΩ, nach 300 ms stabil.
      Feuchte  VWC [%] = U × 50 / 3      Temperatur T [°C] = (U − 0,5) × 100
    Aderfarben: braun +V, weiß GND, grün Temperatur, gelb Feuchte.
    ADS1115 (16 bit, ±4,096 V, Eingangswiderstand MΩ) belastet die 10-kΩ-
    Ausgänge nicht – der ESP32-ADC wäre dafür zu ungenau.
      AIN0 SMT50 Feuchte, AIN1 SMT50 Temperatur,
      AIN2 Versorgung (10k/10k: 5 V -> 2,5 V), AIN3 frei (an GND)
    Stecker J7 (Micro-Fit 1x4, einreihig): 1 +5 V (über PTC), 2 Feuchte (ADC1),
    3 GND, 4 Temperatur (ADC2). Einreihig, damit kein 2x2-Kabel mit 3,3-V-
    Sensoren (Sensorkopf SHT45, Windkopf VEML7700) an die 5 V kommt.
    Eingänge: ESD-Klemme, 1k + 100 nF (Tiefpass, begrenzt den Strom in die
    Schutzdioden).
    """
    smt_v = Net("SMT50_V")
    ptc = Part("Device", "Polyfuse", tag="ptc_smt", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v5, smt_v
    j = microfit("j_smt", "1x4", "SMT50")
    moist, temp = Net("SMT50_FEUCHTE"), Net("SMT50_TEMP")
    j[1, 2, 3, 4] += smt_v, moist, gnd, temp      # braun, gelb, weiß, grün
    esd("esd_smt", moist, temp, v3v3, gnd)

    ads = Part("Analog_ADC", "ADS1115IDGS", tag="ads", value="ADS1115")
    ads["VDD"] += v3s
    ads["GND"] += gnd
    ads["ADDR"] += gnd            # Adresse 0x48
    ads["SDA"] += sda
    ads["SCL"] += scl
    ads[2] += NC  # noqa: F821   ALERT/RDY
    c = cap("c_ads", "100nF")
    c[1, 2] += v3s, gnd

    def rc(tag, src, dst):
        r = resistor(f"r_{tag}", "1k")
        r[1, 2] += src, dst
        cc = cap(f"c_{tag}", "100nF")
        cc[1, 2] += dst, gnd

    ain = [Net(f"ADC_AIN{i}") for i in range(3)]
    for i, a in enumerate(ain):
        ads[f"AIN{i}"] += a
    ads["AIN3"] += gnd
    rc("ain0", moist, ain[0])
    rc("ain1", temp, ain[1])

    r1 = resistor("r_vmon_hi", "10k")
    r2 = resistor("r_vmon_lo", "10k")
    r1[1, 2] += v5, ain[2]
    r2[1, 2] += ain[2], gnd
    c_vm = cap("c_vmon", "100nF")
    c_vm[1, 2] += ain[2], gnd


def windkopf_link(v3v3, gnd, sda, scl):
    """
    I²C-Bus B direkt zum Windkopf (Kabel höchstens 2–3 m), getrennt von Bus A:
    Ein Fehler am Außenkabel stört BMP390, ADS1115 und SHT45 nicht.
    - 2,2k Pull-ups (Kabelkapazität ~50–100 pF/m), Takt 50 kHz
    - PRTR5V0U2X an der Klemme gegen ESD/Einstreuungen vom Kabel
    - +3,3 V zum Windkopf über PTC (Kurzschluss im Kabel legt die Station nicht lahm)
    Stecker J8 (Micro-Fit 2x2): 1 +3,3 V, 3 GND, 2 SDA, 4 SCL.
    Kabel am besten verdrillte Paare (SDA mit GND, SCL mit +3,3 V).
    Der Reed-Kontakt des Windrads hat einen eigenen Stecker (J4).
    Bei der Bewässerung (kein Windkopf) ist J8 der 1-Wire-Anschluss: DS18B20 mit
    VDD an 1, DQ an 2 (GPIO32), GND an 3; Pin 4 bleibt frei.
    """
    for tag, net in (("r_sda_b", sda), ("r_scl_b", scl)):
        r = resistor(tag, "2k2")
        r[1, 2] += v3v3, net
    esd("esd_wk", sda, scl, v3v3, gnd)

    v_wk = Net("+3V3_WK")
    ptc = Part("Device", "Polyfuse", tag="ptc_wk", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v3v3, v_wk
    j = microfit("j_wk", "2x2", "Windkopf / 1-Wire")
    j[1, 2, 3, 4] += v_wk, sda, gnd, scl


def gnss_link(v_raw, v5, v3v3, gnd, tx, rx, wd):
    """
    J9: bei der Wetterstation UART2 zu einer RTK-Basis mit u-blox ZED-F9P (eigene
    Platine oder fertiges Modul, z. B. die Nav-Platine des Mähroboters). Der ESP32
    leitet die RTCM-Daten (ca. 1 kB/s bei 1 Hz) per TCP weiter, ein NTRIP-Caster
    (str2str) verteilt sie. Bei der Bewässerung hängt hier die Bewässerungsplatine
    (I²C, Watchdog-Takt, 5-V-Einspeisung).
    - +5 V über PTC 200 mA: F9P-Platinen haben einen eigenen 3,3-V-Regler und
      versorgen die aktive Antenne (zusammen ca. 150 mA)
    - Datenleitungen 3,3 V, PRTR5V0U2X gegen ESD vom Kabel
    - 10k Pull-up an RX: ohne gestecktes Modul kein Rauschen am Eingang
    Stecker J9 (Micro-Fit 2x3): 1 +5 V (Ausgang), 2 TX bzw. SDA, 3 Watchdog-Takt
    (GPIO25 über 4,7k; auch 24 V an diesem Pin zerstören den ESP32 so nicht),
    4 GND, 5 RX bzw. SCL, 6 +5 V (Eingang, vor der Sicherung F1). Kabel zur
    Nav-Platine 1:1; dort ist Pin 3 der Hall-Schalter der Haube (Open Drain,
    ungenutzt) und Pin 6 frei. 2x3, damit kein 2x2-Kabel mit 3,3-V-Sensoren an
    die 5 V kommt.
    """
    v_gnss = Net("+5V_GNSS")
    ptc = Part("Device", "Polyfuse", tag="ptc_gnss", value="PTC 200mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v5, v_gnss
    r = resistor("r_gnss_rx", "10k")
    r[1, 2] += v3v3, rx
    esd("esd_gnss", tx, rx, v3v3, gnd)
    wd_j = Net("WD_J9")
    r_wd = resistor("r_wd", "4k7")
    r_wd[1, 2] += wd, wd_j
    j = microfit("j_gnss", "2x3", "GNSS / Bewässerung")
    j[1, 2, 3, 4, 5, 6] += v_gnss, tx, wd_j, gnd, rx, v_raw


def mounting_holes():
    # Schraubdome im Hutschienengehäuse (diagonal, Ø 3 mm, außen Ø 4,8 mm).
    # Ob die Maße gespiegelt gelesen wurden, ist offen: Löcher für beide
    # Diagonalen (H1/H2 wie gemessen, H3/H4 gespiegelt), es werden zwei benutzt.
    for i in range(1, 5):
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="Befestigung",
             footprint="MountingHole:MountingHole_3.7mm")


def build_main():
    gnd = Net("GND")
    v5 = Net("+5V")
    v3v3 = Net("+3V3")
    v3s = Net("+3V3_S")
    v_raw = Net("V_IN")
    for n in (gnd, v5, v3v3, v3s, v_raw):
        n.drive = POWER
    sda_a, scl_a = Net("IO21_SDA_A"), Net("IO22_SCL_A")
    sda_b, scl_b = Net("IO32_SDA_B"), Net("IO33_SCL_B")
    wind, rain = Net("IO34_WIND"), Net("IO35_RAIN")
    led = Net("IO4_LED")
    gnss_tx, gnss_rx = Net("IO17_GNSS_TX"), Net("IO16_GNSS_RX")
    wd = Net("IO25_WD")
    wind_line = Net("WIND_REED")

    power_input(v_raw, v5, v3v3, gnd)
    esp32_module(v5, v3v3, gnd, {
        "IO21": sda_a, "IO22": scl_a, "IO32": sda_b, "IO33": scl_b,
        "IO34": wind, "IO35": rain, "IO4": led,
        "IO17": gnss_tx, "IO16": gnss_rx, "IO25": wd,
    })
    sensor_supply(v3v3, v3s, gnd)
    status_led(led, gnd)
    reed_inputs(v3v3, v3s, gnd, wind_line, wind, rain)
    i2c_local(v3v3, v3s, gnd, sda_a, scl_a)
    adc_smt50(v5, v3v3, v3s, gnd, sda_a, scl_a)
    windkopf_link(v3v3, gnd, sda_b, scl_b)
    gnss_link(v_raw, v5, v3v3, gnd, gnss_tx, gnss_rx, wd)
    mounting_holes()
    assign_lcsc(HAND_SMD)


# ---------------------------------------------------------------------------
# Windkopf
# ---------------------------------------------------------------------------
def build_windkopf():
    """
    Kleine Platine im Gehäuse des Windmessers: VEML7700 (Lichtfenster nach
    oben, unter einer klaren, UV-beständigen Abdeckung) mit 100 nF + 1 µF.
    Versorgung 3,3 V und Pull-ups kommen von der Hauptplatine. Klemme J1
    1:1 wie J8 der Hauptplatine (1 +3,3 V, 2 SDA, 3 GND, 4 SCL). Der
    Reed-Kontakt des Windrads geht mit eigenem Kabel direkt zur Hauptplatine (J4).
    """
    gnd = Net("GND")
    v3v3 = Net("+3V3")
    for n in (gnd, v3v3):
        n.drive = POWER
    sda, scl = Net("SDA"), Net("SCL")

    j = terminal("j_kabel", 4, "zur Station")
    j[1, 2, 3, 4] += v3v3, sda, gnd, scl

    u = VEML7700(tag="veml", value="VEML7700-TT")
    u["VDD"] += v3v3
    u["GND"] += gnd
    u["SDA"] += sda
    u["SCL"] += scl
    for tag, val in (("c_veml", "100nF"), ("c_veml2", "1uF")):
        c = cap(tag, val)
        c[1, 2] += v3v3, gnd
    assign_lcsc()

# ---------------------------------------------------------------------------
# Sensorkopf
# ---------------------------------------------------------------------------
def build_sensorkopf():
    """
    Eine Platine, drei Bestückungen:
    - Klima (Standard): SHT45-AD1F im Strahlungsschutz (Lamellengehäuse),
      mindestens 10–20 cm unter/neben dem Stationsgehäuse. Unter dem Sensor kein
      Kupfer außer den Pads, Platine schmal und ohne Kupferflächen, damit kaum
      Wärme vom Kabel zum Sensor kommt.
    - Licht: VEML7700 mit 100 nF + 10 µF (Datenblatt S. 6), Platine liegt unter
      einer klaren Kuppel auf dem Deckel des Lamellengehäuses.
    - Komplett: beide Sensoren mit allen Kondensatoren. Ungekürzt nur als einzige
      Platine am Bus, eine zweite hätte dieselben Adressen.
    J1 und J2 sind 1:1 parallel: Das Kabel von J6 der Hauptplatine kommt an J1 der
    ersten Platine an, von J2 geht es zu J1 der zweiten. Beide Sensoren hängen an
    I²C-Bus A (SHT45 0x44, VEML7700 0x10; der VEML7700 im Windrad ist an Bus B).
    Pull-ups sitzen auf der Hauptplatine.
    """
    gnd = Net("GND")
    v3v3 = Net("+3V3")
    for n in (gnd, v3v3):
        n.drive = POWER
    sda, scl = Net("SDA"), Net("SCL")
    j = solder_pads("j_kabel", 4, "zur Station")
    j[1, 2, 3, 4] += v3v3, sda, gnd, scl          # 1:1 wie J6 der Hauptplatine
    j2 = solder_pads("j_weiter", 4, "weiter")
    j2[1, 2, 3, 4] += v3v3, sda, gnd, scl
    sht = Part("Sensor_Humidity", "SHT4x", tag="sht", value="SHT45-AD1F")
    sht["VDD"] += v3v3
    sht["VSS"] += gnd
    sht["SDA"] += sda
    sht["SCL"] += scl
    c = cap("c_sht", "100nF")
    c[1, 2] += v3v3, gnd
    u = VEML7700(tag="veml", value="VEML7700-TT")
    u["VDD"] += v3v3
    u["GND"] += gnd
    u["SDA"] += sda
    u["SCL"] += scl
    for tag, val, fp in (("c_veml", "100nF", FP_C0603), ("c_veml2", "10uF", FP_C0805)):
        c = cap(tag, val, fp)
        c[1, 2] += v3v3, gnd
    assign_lcsc()


# ---------------------------------------------------------------------------
# Bewässerungsplatine (kicad/ventilerweiterung.*)
# ---------------------------------------------------------------------------
def build_ventilerweiterung():
    """
    Bewässerungsplatine im Hutschienengehäuse Camdenboss CNMB/6 neben der
    Hauptplatine: alles, was 24 V braucht.

    J1 (Micro-Fit 2x3) geht 1:1 an J9 der Hauptplatine: 1 +5 V von dort (nur
    nach J6 durchgeschleift), 2 SDA (GPIO17), 3 Watchdog-Takt (GPIO25), 4 GND,
    5 SCL (GPIO16), 6 +5 V zur Hauptplatine. J6 schleift 1–5 für eine weitere
    Platine durch, Pin 6 bleibt dort frei (keine zwei 5-V-Quellen).
    - J5 24 V DC: 3 A, TVS, SS34, Buck LMR16006 auf 5 V, AP7361C auf
      3,3 V. Die 5 V versorgen auch die Hauptplatine (zusammen Spitze ca. 0,5 A,
      der Wandler kann 0,6 A).
    - Portexpander TCA9539 (0x74, Lötbrücken JP1/JP2 bis 0x77) mit RESET-Eingang
      für den Watchdog, siehe watchdog(). Nach RESET sind alle Pins Eingänge:
      Photorelais ohne Strom, Relais und Ausgänge über Pull-downs aus.
      P00–P07 Ventil AC 1–8 (low = an), P10 Kugelhahn (low = auf), P11/P12
      Endlagen zu/auf, P13–P15 Relais 1–3, P16/P17 Ausgang 24 V 1/2 (high = an)
    - 330R in Reihe zu SDA/SCL, damit der Low-Pegel mit mehreren Platinen passt
    """
    gnd, v5, v3v3 = Net("GND"), Net("+5V"), Net("+3V3")
    v24_in, v24 = Net("24V_IN"), Net("+24V")
    v5_bus = Net("+5V_J9")
    for n in (gnd, v5, v3v3, v24_in, v24, v5_bus):
        n.drive = POWER
    sda, scl, sda_j, scl_j = Net("SDA"), Net("SCL"), Net("SDA_J1"), Net("SCL_J1")
    wd, reset = Net("WD_TAKT"), Net("RESET")

    # Stecker zuerst, damit die Nummern J1–J11 dieser Reihenfolge folgen
    j_bus = microfit("j_bus", "2x3", "Hauptplatine J9")
    j_ac1 = microfit("j_ac1", "2x4", "Ventile AC 1-4")
    j_trafo = microfit("j_trafo", "1x3", "Trafo 24VAC")
    j_kh = microfit("j_kh", "2x3", "Kugelhahn 24VDC")
    j_24 = microfit("j_24", "1x2", "24V DC")
    j_bus2 = microfit("j_bus2", "2x3", "Bus weiter")
    j_ac2 = microfit("j_ac2", "2x4", "Ventile AC 5-8")
    j_rel = microfit("j_rel", "1x4", "Relais 24V")
    j_out = [microfit("j_out1", "2x1", "Ausgang 1 24V"), microfit("j_out2", "2x1", "Ausgang 2 24V")]
    j_420 = microfit("j_420", "2x1", "4-20mA")

    supply_24v(j_24, v24_in, v24, v5, v3v3, gnd)

    j_bus[1, 2, 3, 4, 5, 6] += v5_bus, sda_j, wd, gnd, scl_j, v5
    j_bus2[1, 2, 3, 4, 5] += v5_bus, sda_j, wd, gnd, scl_j
    j_bus2[6] += NC  # noqa: F821
    for tag, a, b in (("r_sda_s", sda_j, sda), ("r_scl_s", scl_j, scl)):
        r = resistor(tag, "330R")
        r[1, 2] += a, b
    esd("esd_bus", sda, scl, v3v3, gnd)
    for tag, net in (("r_sda", sda), ("r_scl", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += v3v3, net

    exp = TCA9539(tag="exp", value="TCA9539PWR")
    a0, a1 = Net("A0"), Net("A1")
    exp["VCC"] += v3v3
    exp["GND"] += gnd
    exp["SDA"] += sda
    exp["SCL"] += scl
    exp["RESET"] += reset
    exp["INT"] += NC  # noqa: F821
    exp[21] += a0
    exp[2] += a1
    c_exp = cap("c_exp", "100nF")
    c_exp[1, 2] += v3v3, gnd
    # Adresse: Brücke 1-2 (Auslieferung) = GND, 2-3 = +3,3 V
    for i, net in enumerate((a0, a1)):
        jp = Part("Jumper", "SolderJumper_3_Bridged12", tag=f"jp_a{i}", value=f"A{i}",
                  footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm")
        jp[1, 2, 3] += gnd, net, v3v3
    watchdog(wd, reset, v3v3, gnd)

    p_ac = [Net(f"P0{i}_VENTIL{i + 1}") for i in range(8)]
    p_ctl, p_zu, p_auf = Net("P10_KUGELHAHN"), Net("P11_ZU"), Net("P12_AUF")
    p_rel = [Net("P13_RELAIS1"), Net("P14_RELAIS2"), Net("P15_RELAIS3")]
    p_out = [Net("P16_AUSGANG1"), Net("P17_AUSGANG2")]
    for num, net in zip((*range(4, 12), *range(13, 21)), (*p_ac, p_ctl, p_zu, p_auf, *p_rel, *p_out)):
        exp[num] += net

    ac_valves(v3v3, p_ac, j_trafo, (j_ac1, j_ac2))
    ball_valve(v24, v3v3, gnd, p_ctl, p_zu, p_auf, j_kh)
    relay_driver(v24, gnd, p_rel, j_rel)
    for i in (1, 2):
        switched_output(v24, v5, gnd, i, p_out[i - 1], j_out[i - 1])
    state_leds(gnd, (("trafo", "Trafo", p_rel[1]), ("dc1", "DC1", p_out[0]), ("dc2", "DC2", p_out[1])))
    level_4_20ma(v24, v3v3, gnd, sda, scl, j_420)
    mounting_holes()
    assign_lcsc(HAND_SMD_ERW)


def supply_24v(j, v24_in, v24, v5, v3v3, gnd):
    """
    24 V DC vom Hutschienen-Netzteil an J5 (LOGO!Power): Sicherung 3 A, TVS
    SMBJ28CA, SS34 gegen Verpolung (~0,35 V), 10 µF -> +24 V.
    Buck LMR16006YQ5 (TI SNVSAC1: 4–40 V, Spitzen bis 65 V, 0,6 A, fest 5 V,
    2,1 MHz; bestellbar als LMR16006YQ5DDCRQ1), Werte nach Datenblatt: Cin
    2,2 µF 50 V, CBOOT 100 nF, Spule 6,8 µH / 1,6 A, SHDN über 100k an VIN.
    +5 V -> AP7361C-33E -> +3,3 V für Expander, ADC und die LEDs der Photorelais.
    """
    v_f = Net("24V_F")
    j[1, 2] += v24_in, gnd
    fuse = Part("Device", "Fuse", tag="f_in", value="3A", footprint=FP_1206_FUSE)
    fuse[1, 2] += v24_in, v_f
    tvs = Part("Device", "D_TVS", tag="tvs_in", value="SMBJ28CA", footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += v_f, gnd
    d = Part("Diode", "SS34", tag="d_rev", value="SS34", footprint="Diode_SMD:D_SMA")
    d["A"] += v_f
    d["K"] += v24
    c_vin = cap("c_vin", "10uF 50V", FP_C1210)
    c_vin[1, 2] += v24, gnd

    buck = Part("Regulator_Switching", "LMR16006YQ5", tag="buck", value="LMR16006YQ5")
    buck.fields["MPN"] = "LMR16006YQ5DDCRQ1"
    sw, cb, shdn = Net("BUCK_SW"), Net("BUCK_CB"), Net("BUCK_SHDN")
    buck["VIN"] += v24
    buck["~{SHDN}"] += shdn      # immer an, laut Datenblatt über 100k an VIN
    r_sh = resistor("r_buck_shdn", "100k")
    r_sh[1, 2] += v24, shdn
    buck["GND"] += gnd
    buck["SW"] += sw
    buck["CB"] += cb
    buck["FB"] += v5             # feste 5-V-Ausführung: FB direkt an den Ausgang
    c_bin = cap("c_buck_in", "2.2uF 50V", FP_C1206)
    c_bin[1, 2] += v24, gnd
    c_cb = cap("c_buck_cb", "100nF")
    c_cb[1, 2] += cb, sw
    d_fw = Part("Diode", "B360", tag="d_buck", value="B360", footprint="Diode_SMD:D_SMA")
    d_fw["A"] += gnd
    d_fw["K"] += sw
    ind = Part("Device", "L", tag="l_buck", value="6.8uH Isat>=1.6A",
               footprint="Inductor_SMD:L_Changjiang_FNR5040S")
    ind[1, 2] += sw, v5
    c_bout = cap("c_buck_out", "22uF", FP_C0805)
    c_bout[1, 2] += v5, gnd

    ldo = AP7361C(tag="ldo_3v3", value="AP7361C-33E")
    ldo["VI"] += v5
    ldo["VO"] += v3v3
    ldo["GND"] += gnd
    c_li = cap("c_ldo_in", "10uF", FP_C0805)
    c_li[1, 2] += v5, gnd
    c_lo = cap("c_ldo_out", "22uF", FP_C0805)
    c_lo[1, 2] += v3v3, gnd


def watchdog(wd, reset, v3v3, gnd):
    """
    Schaltet alles ab, wenn der ESP32 stehen bleibt, neu startet oder das Kabel
    fehlt. Der ESP32 taktet GPIO25 (10 Hz). Eine Ladungspumpe (1 µF, BAT54S)
    hält 10 µF auf ca. 2,5 V, solange Flanken kommen; Q1 leitet dann und Q2
    sperrt, RESET ist high. Bleibt der Takt aus (egal ob high oder low), entlädt
    1 MΩ die 10 µF, nach etwa 5 bis 14 s (Streuung der Schwelle des AO3400A,
    0,65–1,45 V) zieht Q2 RESET auf low und der TCA9539 gibt alle Ausgänge frei.
    Beim Einschalten ist RESET low, bis der ESP32 etwa 1 s getaktet hat.
    """
    pump, hold, stop = Net("WD_PUMPE"), Net("WD_LADUNG"), Net("WD_STOP")
    c1 = cap("c_wd1", "1uF")
    c1[1, 2] += wd, pump
    d = Part("Diode", "BAT54S", tag="d_wd", value="BAT54S", footprint="Package_TO_SOT_SMD:SOT-23")
    d[1, 2, 3] += gnd, hold, pump      # 1 Anode, 2 Kathode, 3 Mitte
    c2 = cap("c_wd2", "10uF", FP_C0805)
    c2[1, 2] += hold, gnd
    r = resistor("r_wd_entl", "1M")
    r[1, 2] += hold, gnd
    q1 = Part("Transistor_FET", "AO3400A", tag="q_wd1", value="AO3400A",
              footprint="Package_TO_SOT_SMD:SOT-23")
    q1["G"] += hold
    q1["S"] += gnd
    q1["D"] += stop
    r1 = resistor("r_wd_stop", "100k")
    r1[1, 2] += v3v3, stop
    q2 = Part("Transistor_FET", "AO3400A", tag="q_wd2", value="AO3400A",
              footprint="Package_TO_SOT_SMD:SOT-23")
    q2["G"] += stop
    q2["S"] += gnd
    q2["D"] += reset
    r2 = resistor("r_wd_reset", "10k")
    r2[1, 2] += v3v3, reset


def ac_valves(v3v3, ctls, jt, jacks):
    """
    Acht Ventile 24 V AC (eigener Trafo), geschaltet mit MOSFET-Photorelais
    CPC1019N (Littelfuse/IXYS, SOP-4): 60 V Sperrspannung (Spitze), AC bis 1 A
    Spitze dauerhaft, 3 A für 10 ms, max. 0,6 Ω, LED-Steuerstrom max. 2 mA (über
    60 °C mind. 4 mA empfohlen). 24 V AC +10 % = 37 V Spitze; typische Ventile
    0,2–0,3 A, Einschalten bis 0,5 A (eff.).
    - LED des Photorelais (330 Ω, ca. 6 mA) und Zustands-LED (680 Ω) hängen an
      +3,3 V, der Expander schaltet nach GND (low = an, ca. 8 mA je Pin)
    - Bidirektionale TVS SMAJ40CA je Photorelais: klemmt die Abschaltspitze der
      Ventilspule (Durchbruch ab 44 V) unter dessen 60 V
    - Je vier Ventile eine Sicherung 2 A träge, je Ventil 0,5 A flink: ein
      Kurzschluss im Ventilkabel trennt in ca. 1 ms, weit unter den 3 A / 10 ms
    Die AC-Seite ist von der Elektronik galvanisch getrennt (1500 V eff.).
    Stecker J3 Trafo (Micro-Fit 1x3): 1 Phase, 2 frei, 3 Rückleiter. Eigene
    Bauform, weil nur aus diesem Kabel Wechselspannung kommt.
    Stecker J2 (Ventil 1–4) und J7 (Ventil 5–8), Micro-Fit 2x4: Ventil an Pin
    1–4 (geschaltet), Rückleiter an Pin 5–8, je Ventil eine Spalte.
    """
    v_in, v_ret = Net("VAC_IN"), Net("VAC_RET")
    jt[1, 3] += v_in, v_ret
    jt[2] += NC  # noqa: F821
    for g_nr, j in enumerate(jacks, start=1):
        v_ac = Net(f"VAC_{'AB'[g_nr - 1]}")
        f = Part("Device", "Fuse", tag=f"f_grp{g_nr}", value="2A träge", footprint=FP_1206_FUSE)
        f[1, 2] += v_in, v_ac
        for pin in range(1, 5):
            i = 4 * (g_nr - 1) + pin
            ctl = ctls[i - 1]
            r = resistor(f"r_ssr{i}", "330R")
            led_a = Net(f"SSR{i}_LED")
            r[1, 2] += v3v3, led_a
            k = Part("Relay_SolidState", "CPC1019N", tag=f"ssr{i}", value="CPC1019N")
            out, v_sw = Net(f"VENTIL{i}"), Net(f"VAC{i}")
            f_i = Part("Device", "Fuse", tag=f"f_ac{i}", value="0,5A flink", footprint=FP_1206_FUSE)
            f_i[1, 2] += v_ac, v_sw
            k[1] += led_a
            k[2] += ctl
            k[3] += v_sw
            k[4] += out
            tvs = Part("Device", "D_TVS", tag=f"tvs_ac{i}", value="SMAJ40CA",
                       footprint="Diode_SMD:D_SMA")
            tvs[1, 2] += v_sw, out
            rl = resistor(f"r_zled{i}", "680R")
            led = Part("Device", "LED", tag=f"zled{i}", value=f"grün AC{i}",
                       footprint="LED_SMD:LED_0805_2012Metric")
            v3v3 & rl & led["A K"] & ctl
            j[pin] += out
            j[pin + 4] += v_ret


def relay_driver(v24, gnd, inputs, j):
    """
    Drei Kanäle für 24-V-Koppelrelais (Hutschiene, Spule ca. 10–40 mA).
    ULN2003A schaltet mit 3,3 V sicher bis ca. 150 mA je Kanal; Freilaufdioden
    intern (COM an +24 V). Eingänge haben interne Widerstände nach GND: ohne
    Ansteuerung (Start, Watchdog) bleiben die Relais aus. Pinkompatibel: TPL7407LA.
    Relais 2 schaltet den Trafo der AC-Ventile.
    Stecker J8 (Micro-Fit 1x4): 1 +24 V, 2–4 Relais 1–3 (nach GND geschaltet).
    1x4 statt 2x3: Das Buskabel (2x3) passt so nicht an einen Stecker mit
    24 V an Pin 1.
    """
    u = Part("Transistor_Array", "ULN2003A", tag="uln", value="ULN2003A",
             footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm")
    u["COM"] += v24
    u["GND"] += gnd
    j[1] += v24
    for i, inp in enumerate(inputs, start=1):
        out = Net(f"RELAIS{i}")
        u[f"I{i}"] += inp
        u[f"O{i}"] += out
        j[i + 1] += out
    for i in range(4, 8):
        u[f"I{i}"] += gnd
        u[f"O{i}"] += NC  # noqa: F821


def switched_output(v24, v5, gnd, i, inp, j):
    """
    Low-Side-Ausgang i für 24 V DC (Magnetventil), bis 1,5 A dauerhaft, beide
    Ausgänge zusammen höchstens 2 A (F1 3 A, Verpolschutz SS34).
    Der Gate-Treiber 74AHCT1G125 an 5 V hebt die 3,3 V des Expanders auf
    5 V (TTL-Schwelle), damit ein 60-V-MOSFET voll durchschaltet. 100k am
    Treibereingang hält den Ausgang nach Start oder Watchdog aus. Freilaufdiode
    B360 gegen die Abschaltspitze der Spule.
    MOSFET: DMN6075S (60 V, SOT-23, RDS(on) max. 120 mΩ bei 4,5 V,
    RθJA 157 K/W bzw. 110 K/W mit Kupferfläche): bei 1,5 A ca. 0,27 W, ca.
    30–40 K über Umgebung. Pinkompatibel z. B. IRLML0060.
    Je Ausgang ein eigener Stecker J9 bzw. J10 (Micro-Fit 2x1): 1 +24 V, 2 Ausgang.
    """
    r_pd = resistor(f"r_pd_out{i}", "100k")
    r_pd[1, 2] += inp, gnd
    drv = Part("74xGxx", "74AHCT1G125", tag=f"drv_out{i}", value="74AHCT1G125",
               footprint="Package_TO_SOT_SMD:SOT-23-5")
    drv[1] += gnd             # /OE: immer aktiv
    drv[2] += inp
    drv[3] += gnd
    drv[5] += v5
    c = cap(f"c_drv_out{i}", "100nF")
    c[1, 2] += v5, gnd
    gate, g_drv, out = Net(f"OUT{i}_GATE"), Net(f"OUT{i}_DRV"), Net(f"AUSGANG{i}")
    drv[4] += g_drv
    r_g = resistor(f"r_g_out{i}", "100R")
    r_g[1, 2] += g_drv, gate
    r_gs = resistor(f"r_gs_out{i}", "100k")
    r_gs[1, 2] += gate, gnd
    q = Part("Transistor_FET", "DMN6075S", tag=f"q_out{i}", value="DMN6075S",
             footprint="Package_TO_SOT_SMD:SOT-23")
    q["G"] += gate
    q["S"] += gnd
    q["D"] += out
    d = Part("Diode", "B360", tag=f"d_out{i}", value="B360", footprint="Diode_SMD:D_SMA")
    d["A"] += out
    d["K"] += v24
    j[1, 2] += v24, out


def state_leds(gnd, signals):
    """
    Zustands-LEDs für die high-aktiven Ausgänge (Trafo, DC 1/2): 680 Ω nach GND.
    Alle Zustands-LEDs sitzen in einer Reihe im Raster 4,5 mm für Lichtleiter
    (3 mm) durch den Gehäusedeckel (Bohrschablone: docs/bohrschablone-leds.md).
    """
    for tag, name, sig in signals:
        r = resistor(f"r_led_{tag}", "680R")
        led = Part("Device", "LED", tag=f"led_{tag}", value=f"grün {name}",
                   footprint="LED_SMD:LED_0805_2012Metric")
        sig & r & led["A K"] & gnd


def level_4_20ma(v24, v3v3, gnd, sda, scl, j):
    """
    Hydrostatischer Füllstandssensor, 2-Leiter 4–20 mA, versorgt aus den 24 V.
    Schleife: +24 V -> PTC 50 mA -> J11 Pin 1 -> Sensor -> J11 Pin 2 ->
    Shunt 120 Ω (0,1 %) -> GND. 4 mA = 0,48 V, 20 mA = 2,4 V am eigenen
    ADS1115 (I²C 0x49, AIN0, über 4,7k + 100 nF).
    Bei Kurzschluss im Kabel begrenzt der PTC. Die Diode H5VHD3BC sitzt hinter
    dem 4,7k am ADC-Eingang: Der begrenzt den Strom in Diode und ADC auf < 5 mA
    (ADS1115 erlaubt 10 mA); Spitzen vom Kabel nimmt der niederohmige Shunt auf.
    Stecker J11 (Micro-Fit 2x1): 1 Schleife + (24 V), 2 Schleife − (Signal).
    """
    loop_p, loop_m, ain = Net("LOOP_PLUS"), Net("LOOP_MINUS"), Net("ADC_AIN0")
    ptc = Part("Device", "Polyfuse", tag="ptc_420", value="PTC 50mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v24, loop_p
    j[1, 2] += loop_p, loop_m
    shunt = resistor("r_shunt", "120R 0.1%", FP_R1206)
    shunt[1, 2] += loop_m, gnd
    tvs = Part("Device", "D_TVS", tag="tvs_420", value="H5VHD3BC",
               footprint="Diode_SMD:D_SOD-323")
    tvs[1, 2] += ain, gnd
    r = resistor("r_ain", "4k7")
    r[1, 2] += loop_m, ain
    c = cap("c_ain", "100nF")
    c[1, 2] += ain, gnd
    ads = Part("Analog_ADC", "ADS1115IDGS", tag="ads", value="ADS1115")
    ads["VDD"] += v3v3
    ads["GND"] += gnd
    ads["ADDR"] += v3v3           # Adresse 0x49
    ads["SDA"] += sda
    ads["SCL"] += scl
    ads[2] += NC  # noqa: F821   ALERT/RDY
    ads["AIN0"] += ain
    for n in ("AIN1", "AIN2", "AIN3"):
        ads[n] += gnd
    c_ads = cap("c_ads", "100nF")
    c_ads[1, 2] += v3v3, gnd


def ball_valve(v24, v3v3, gnd, p_ctl, p_zu, p_auf, j):
    """
    Motorkugelhahn 24 V DC mit Steuereingang und Endlagenmeldung, ausgelegt für
    FSA BM-1-24LM5FS-2W (2 W, M12 5-polig): dauernd +24 V und GND, Steuersignal
    +24 V = auf, ohne Signal = zu, je Endlage ein Ausgang mit 24 V.
    - +24 V über 1 A flink
    - Steuersignal: Photorelais CPC1019N (wie die AC-Kanäle, low-aktiv am
      Expander), davor 0,5 A flink, darüber SMAJ40CA; 10k nach GND, damit das
      Signal ausgeschaltet sicher 0 V hat
    - Endlagen: Teiler 10k/1,8k (24 V -> 3,7 V, 28,8 V -> 4,4 V; der TCA9539
      verträgt 5,5 V und erkennt High ab 2,31 V = 15 V am Kabel), 100 nF und
      H5VHD3BC gegen Störungen. Kabel ab: beide low.
    - LEDs Auf/Zu direkt am 24-V-Signal der Endlage (10k, ca. 2 mA)
    Stecker J4 (Micro-Fit 2x3): 1 Meldung zu, 2 Meldung auf, 3 +24 V, 4 GND,
    5 Steuersignal, 6 frei. Buskabel versehentlich in J4: Die 24 V an Pin 3
    treffen auf den Watchdog-Takt, dessen 4,7k auf der Hauptplatine den Strom
    auf ca. 4 mA begrenzt (docs/ventilerweiterung.md).
    """
    v_kh = Net("24V_KH")
    f = Part("Device", "Fuse", tag="f_dc", value="1A", footprint=FP_1206_FUSE)
    f[1, 2] += v24, v_kh

    ctl, v_sw, led_a = Net("KH_STEUER"), Net("24V_STEUER"), Net("SSR9_LED")
    f_c = Part("Device", "Fuse", tag="f_ctl", value="0,5A flink", footprint=FP_1206_FUSE)
    f_c[1, 2] += v_kh, v_sw
    r = resistor("r_ssr9", "330R")
    r[1, 2] += v3v3, led_a
    k = Part("Relay_SolidState", "CPC1019N", tag="ssr9", value="CPC1019N")
    k[1] += led_a
    k[2] += p_ctl
    k[3] += v_sw
    k[4] += ctl
    tvs = Part("Device", "D_TVS", tag="tvs_ctl", value="SMAJ40CA", footprint="Diode_SMD:D_SMA")
    tvs[1, 2] += v_sw, ctl
    r_pd = resistor("r_pd_ctl", "10k")
    r_pd[1, 2] += ctl, gnd

    fbs = []
    for name, pin in (("zu", p_zu), ("auf", p_auf)):
        fb = Net(f"KH_{name.upper()}")
        fbs.append(fb)
        r_hi = resistor(f"r_{name}_hi", "10k")
        r_hi[1, 2] += fb, pin
        r_lo = resistor(f"r_{name}_lo", "1k8")
        r_lo[1, 2] += pin, gnd
        c_fb = cap(f"c_{name}", "100nF")
        c_fb[1, 2] += pin, gnd
        d_fb = Part("Device", "D_TVS", tag=f"tvs_{name}", value="H5VHD3BC",
                    footprint="Diode_SMD:D_SOD-323")
        d_fb[1, 2] += pin, gnd
        rl = resistor(f"r_led_{name}", "10k")
        led = Part("Device", "LED", tag=f"led_{name}", value=f"grün {name.capitalize()}",
                   footprint="LED_SMD:LED_0805_2012Metric")
        fb & rl & led["A K"] & gnd
    j[1, 2, 3, 4, 5] += fbs[0], fbs[1], v_kh, gnd, ctl
    j[6] += NC  # noqa: F821


# ---------------------------------------------------------------------------
# LCSC-Teilenummern (JLCPCB-Bestückung), gesucht 2026-12-14 über lcsc.com.
# Schlüssel: (Wert, Footprint). Ohne Eintrag: Durchsteckteile und Löcher (HANDLOETEN)
# – siehe docs/bestueckung-jlcpcb.md.
# ---------------------------------------------------------------------------
_SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
LCSC = {
    # Widerstände
    ("100R", FP_R0603): "C22775",
    ("330R", FP_R0603): "C23138",
    ("680R", FP_R0603): "C23228",
    ("1k", FP_R0603): "C21190",
    ("1k8", FP_R0603): "C4177",
    ("2k2", FP_R0603): "C4190",
    ("4k7", FP_R0603): "C23162",
    ("10k", FP_R0603): "C25804",
    ("120R 0.1%", FP_R1206): "C870389",                   # RT1206BRD07120RL, 250 mW
    ("100k", FP_R0603): "C25803",
    ("1M", FP_R0603): "C22935",
    ("0R", FP_R1206): "C17888",
    # Kondensatoren
    ("100nF", FP_C0603): "C14663",
    ("1uF", FP_C0603): "C15849",
    ("10uF", FP_C0805): "C15850",
    ("22uF", FP_C0805): "C45783",
    ("2.2uF 50V", FP_C1206): "C50254",
    ("10uF 50V", FP_C1210): "C13585",               # Basic, 1206 auf 1210-Pads
    ("47uF 10V X5R", FP_C1210): "C96123",           # Basic, 1206 auf 1210-Pads
    # Halbleiter
    ("ESP32-WROOM-32UE-N4", "esp-hardware:ESP32-WROOM-32UE_Via0.3"): "C701344",
    ("AP7361C-33E", "Package_TO_SOT_SMD:SOT-223-3_TabPin2"): "C500795",
    ("LMR16006YQ5", "Package_TO_SOT_SMD:SOT-23-6"): "C962072",   # LMR16006YQ5DDCRQ1
    ("ADS1115", "Package_SO:TSSOP-10_3x3mm_P0.5mm"): "C37593",
    ("TCA9539PWR", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm"): "C131972",
    ("AO3400A", "Package_TO_SOT_SMD:SOT-23"): "C20917",         # Basic
    ("BAT54S", "Package_TO_SOT_SMD:SOT-23"): "C47546",          # BAT54S,215
    ("BMP388", "esp-hardware:Bosch_BMP390_LGA-10_2x2mm"): "C779278",
    ("74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6"): "C80500",  # 74LVC2G17GW,125
    ("74AHCT1G125", _SOT23_5): "C12494",                      # 74AHCT1G125GV,125
    ("ULN2003A", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"): "C7512",  # ULN2003ADR
    ("CPC1019N", "Package_SO:SOP-4_3.8x4.1mm_P2.54mm"): "C1854946",  # CPC1019NTR
    ("DMN6075S", "Package_TO_SOT_SMD:SOT-23"): "C155242",       # DMN6075S-7
    ("PRTR5V0U2X", "Package_TO_SOT_SMD:SOT-143"): "C12333",
    ("H5VHD3BC", "Diode_SMD:D_SOD-323"): "C20615804",   # Preferred
    ("SS34", "Diode_SMD:D_SMA"): "C8678",
    ("B360", "Diode_SMD:D_SMA"): "C94193",                     # B360A-13-F
    ("SMAJ40CA", "Diode_SMD:D_SMA"): "C223989",
    ("SMBJ5.0CA", "Diode_SMD:D_SMB"): "C19077559",    # Preferred
    ("SMBJ28CA", "Diode_SMD:D_SMB"): "C19077583",     # Preferred
    ("grün", "LED_SMD:LED_0805_2012Metric"): "C2297",      # KT-0805G, Basic
    **{(f"grün {n}", "LED_SMD:LED_0805_2012Metric"): "C2297"   # KT-0805G
       for n in ("DC1", "DC2", "AC1", "AC2", "AC3", "AC4", "AC5", "AC6", "AC7", "AC8", "Trafo", "Auf", "Zu")},
    ("VEML7700-TT", "esp-hardware:Vishay_VEML7700-TT"): "C1850416",
    # SHT45-AD1F-R2 (R2 = Rollengröße)
    ("SHT45-AD1F", "Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad"): "C5360602",
    # Induktivitäten, Sicherungen
    ("GZ1608D601TF", "Inductor_SMD:L_0603_1608Metric"): "C1002",   # Basic, 600 Ohm
    ("6.8uH Isat>=1.6A", "Inductor_SMD:L_Changjiang_FNR5040S"): "C167965",  # FNR5040S6R8MT
    ("1A", FP_1206_FUSE): "C151135",                           # 0466001.NRHF, 63 V
    ("2A träge", FP_1206_FUSE): "C99538",                      # 0437002.WR
    ("0,5A flink", FP_1206_FUSE): "C151133",                   # 0466.500NRHF
    ("PTC 50mA", FP_1206_FUSE): "C315892",                     # 1206L005/60WR
    ("PTC 100mA", FP_1206_FUSE): "C2153714",                   # 1206L010/60WR
    ("PTC 200mA", FP_1206_FUSE): "C207035",                    # 1206L020YR, 24 V
}


# Durchsteckteile und Befestigungslöcher: bestückt JLCPCB nicht. Sie haben keine
# LCSC-Nummer und sind im Schaltplan „nicht in Stückliste“ (auf der Platine auch
# „nicht in Positionsdateien“); gelötet wird von Hand.
HANDLOETEN = ("Connector_Molex:", "Connector_PinHeader", "TerminalBlock", "MountingHole:",
              "Jumper:")


# SMD-Teile, die je Platine nur einmal vorkommen, bei JLCPCB Extended wären und
# sich gut von Hand löten lassen (Tags). Behandlung wie die Durchsteckteile;
# Bestellnummern in docs/bestueckung-jlcpcb.md.
HAND_SMD = ("f_in", "ptc_gnss", "ldo_3v3")                                # Hauptplatine
HAND_SMD_ERW = ("f_in", "f_dc", "ptc_420", "r_shunt", "ldo_3v3")         # Bewässerungsplatine


def assign_lcsc(hand_tags=()):
    import builtins
    for part in builtins.default_circuit.parts:
        if part.tag in hand_tags or str(part.footprint).startswith(HANDLOETEN):
            part.handloeten = True
        if part.tag in hand_tags:
            continue
        nr = LCSC.get((part.value, part.footprint))
        if nr and not part.fields.get("LCSC"):
            part.fields["LCSC"] = nr


KICAD_DIR = Path(__file__).resolve().parent / "kicad"

# ---------------------------------------------------------------------------
# Schaltplan-Anordnung: tag -> (x, y, Drehung[, gespiegelt][, Beschriftung])
# ---------------------------------------------------------------------------
G = 2.54


def g(x, y, *rest):
    """Position im 2,54-mm-Raster (Angabe in Rastern)."""
    return (round(x * G, 2), round(y * G, 2), *rest)


MAIN_LAYOUT = {
    # Versorgung (oben links)
    "j_dc":      g(8, 18, 0, True, "A"),
    "f_in":      g(18, 18, 90, "A"),
    "tvs_in":    g(25, 23, 270),
    "d_rev":     g(32, 18, 180, "A"),
    "c_5v_bulk": g(42, 21, 0),
    "c_5v_hf":   g(48, 21, 0),
    "ldo_3v3":   g(66, 18, 0, "A"),
    "c_ldo_in":  g(57, 21, 0),
    "c_ldo_out": g(76, 21, 0),
    "fb_3v3s":   g(84, 18, 90, "A"),
    "c_3v3s":    g(90, 21, 0),
    "hole1":     g(112, 104, 0, "R"),
    "hole2":     g(118, 104, 0, "R"),
    "hole3":     g(124, 104, 0, "R"),
    "hole4":     g(130, 104, 0, "R"),
    # Reed-Eingänge (links Mitte)
    "j_wind":     g(8, 41, 0, True, "A"),
    "j_rain":     g(8, 47, 0, True, "A"),
    "esd_reed":   g(16, 54, 0, "A"),
    "r_pu_wind":  g(24, 40, 0),
    "r_pu_rain":  g(28, 40, 0),
    "r_s_wind":   g(38, 46, 90, "A"),
    "r_s_rain":   g(38, 52, 90, "A"),
    "c_wind":     g(46, 50, 0),
    "c_rain":     g(50, 56, 0),
    "schmitt":    g(60, 49, 0, "A"),
    "c_schmitt":  g(66, 42, 0),
    # SMT50 + ADC (links unten)
    "j_smt":      g(8, 72, 0, True, "A"),
    "ptc_smt":    g(18, 67, 90, "A"),
    "esd_smt":    g(16, 84, 0, "A"),
    "r_ain0":     g(31, 74, 90, "A"),
    "c_ain0":     g(37, 78, 0),
    "r_ain1":     g(31, 70, 90, "A"),
    "c_ain1":     g(41, 78, 0),
    "ads":        g(54, 76, 0, "A"),
    "c_ads":      g(64, 68, 0),
    "r_vmon_hi":  g(44, 86, 0),
    "r_vmon_lo":  g(48, 92, 0),
    "c_vmon":     g(52, 92, 0),
    # ESP32 (Mitte)
    "esp":        g(88, 64, 0, "A"),
    "c_esp_vdd":  g(62, 58, 0),
    "c_esp_bulk": g(66, 58, 0),
    "r_en":       g(74, 50, 0),
    "c_en":       g(70, 60, 0),
    "r_io0":      g(78, 50, 0),
    "j_prog":     g(74, 90, 0, True, "L"),
    "j_boot":     g(74, 100, 0, True, "L"),
    "r_led":      g(104, 86, 0),
    "led":        g(104, 92, 90),
    # I²C A: BMP390 + Sensorkopf (rechts oben)
    "r_sda_a":    g(116, 30, 0),
    "r_scl_a":    g(120, 30, 0),
    "bmp":        g(132, 34, 0, "A"),
    "c_bmp":      g(142, 34, 0),
    "c_bmp_io":   g(146, 34, 0),
    "j_th":       g(156, 32, 0, False, "R"),
    "esd_th":     g(150, 44, 0, "A"),
    # I²C B: direkt zum Windkopf (rechts unten)
    "r_sda_b":    g(118, 62, 0),
    "r_scl_b":    g(122, 62, 0),
    "esd_wk":     g(134, 72, 0, "A"),
    "ptc_wk":     g(136, 86, 90, "A"),
    "j_wk":       g(156, 72, 0, False, "R"),
    # UART2 zur GNSS-Basis (rechts oben)
    "r_gnss_rx":  g(116, 13, 0),
    "esd_gnss":   g(130, 15, 0, "A"),
    "ptc_gnss":   g(142, 10, 90, "A"),
    "j_gnss":     g(156, 14, 0, False, "R"),
    "r_wd":       g(146, 18, 90, "A"),
}

MAIN_NOTES = [
    (g(4, 9)[0], g(4, 9)[1], "Versorgung 5 V DC (J1 Hutschienen-Netzteil oder J9 Pin 6) -> 3,3 V", 2),
    (g(4, 31)[0], g(4, 31)[1], "Kabel vom Hutschienen-Netzteil: >= 0,75 mm², Ausgang ggf. auf 5,2-5,3 V stellen.\nTVS fängt Spitzen ab, "
                               "SS34 schützt gegen Verpolung.", 1.27),
    (g(4, 35)[0], g(4, 35)[1], "Reed-Eingänge: Windmesser und Regenwippe", 2),
    (g(4, 62)[0], g(4, 62)[1], "Bodenfeuchte SMT50 + ADC ADS1115 (I²C A, 0x48)", 2),
    (g(40, 102)[0], g(40, 102)[1],
     "SMT50: braun +V (1), gelb Feuchte (2), weiß GND (3), grün Temperatur (4).\n"
     "Feuchte = U x 50/3 %, Temperatur = (U - 0,5) x 100 °C.\n"
     "AIN2 = +5V/2, AIN3 frei.", 1.27),
    (g(60, 35)[0], g(60, 35)[1], "ESP32-WROOM-32UE (externe Antenne) mit Programmierleiste", 2),
    (g(112, 6)[0], g(112, 6)[1], "J9: RTK-Basis u-blox ZED-F9P (UART2) oder Bewässerungsplatine (I²C, Watchdog, 5 V an Pin 6)", 2),
    (g(112, 24)[0], g(112, 24)[1], "I²C A: Luftdruck BMP390 (0x76) + Sensorkopf SHT45 (0x44)", 2),
    (g(112, 55)[0], g(112, 55)[1], "I²C B: direkt zum Windkopf mit VEML7700 (0x10), Kabel bis 2-3 m. Bewässerung: 1-Wire (DQ an Pin 2)", 2),
    (g(112, 96)[0], g(112, 96)[1],
     "Kabel bis 2-3 m, verdrillte Paare SDA/GND und SCL/+3,3 V.\n"
     "2,2k Pull-ups nur hier, Bus B mit 50 kHz.\n"
     "Stecker Micro-Fit 3.0: 2x2 Pin 1 VCC, 3 GND, 2 SDA, 4 SCL;\n"
     "2x1 Pin 1 Signal, 2 GND; J1 Pin 1 +5 V, 2 GND.\n"
     "5-V-Stecker J7 (1x4) und J9 (2x3) mit eigener Bauform: kein Verwechseln mit 3,3-V-Sensoren.", 1.27),
]

WINDKOPF_LAYOUT = {
    "j_kabel":    g(20, 40, 0, True, "A"),
    "veml":       g(50, 42, 0, "A"),
    "c_veml":     g(62, 42, 0),
    "c_veml2":    g(66, 42, 0),
}
WINDKOPF_NOTES = [
    (g(6, 30)[0], g(6, 30)[1], "Windkopf – VEML7700 im Gehäuse des Windmessers", 2),
    (g(6, 70)[0], g(6, 70)[1],
     "Klemme J1 1:1 wie J8 auf der Hauptplatine: 1 +3,3 V, 2 SDA, 3 GND, 4 SCL\n"
     "(Kabel bis 2-3 m, verdrillte Paare). 3,3 V und Pull-ups von der Hauptplatine.\n"
     "Reed-Kontakt des Windrads mit eigenem Kabel direkt an J4 der Hauptplatine.\n"
     "VEML7700: Lichtfenster nach oben unter eine klare, UV-beständige Abdeckung.", 1.27),
]

SENSORKOPF_LAYOUT = {
    "j_kabel":  g(20, 40, 0, True, "A"),
    "j_weiter": g(20, 52, 0, True, "A"),
    "c_sht":    g(34, 40, 0),
    "sht":      g(46, 40, 0, "A"),
    "veml":     g(66, 40, 0, "A"),
    "c_veml":   g(78, 40, 0),
    "c_veml2":  g(84, 40, 0),
}
SENSORKOPF_NOTES = [
    (g(14, 26)[0], g(14, 26)[1], "Sensorkopf – SHT45 (Klima) oder VEML7700 (Licht)", 2),
    (g(30, 32)[0], g(30, 32)[1], "Bestückung Klima (Standard) und Komplett", 1.27),
    (g(60, 32)[0], g(60, 32)[1], "Bestückung Licht und Komplett", 1.27),
    (g(14, 62)[0], g(14, 62)[1],
     "Klima: im Lamellengehäuse, abgesetzt vom Stationsgehäuse (mind. 10-20 cm).\n"
     "Licht: flach unter der klaren Kuppel auf dem Deckel.\n"
     "Komplett: beide Sensoren, ungekürzt nur als einzige Platine am Bus (Adressen).\n"
     "Unter dem SHT45 kein Kupfer außer den Pads, Platine ohne Kupferflächen.\n"
     "J1 und J2 parallel: J1 von der Hauptplatine (J6), J2 weiter zur zweiten Platine.\n"
     "Pull-ups (4,7 kΩ) auf der Hauptplatine. Kabel insgesamt bis ca. 2 m.", 1.27),
]
# Bestückungsvarianten: Standard = Klima (SHT45), „Licht“ = VEML7700,
# „Komplett“ = alles
SENSORKOPF_LICHT = ["veml", "c_veml", "c_veml2"]
SENSORKOPF_VARIANTS = {
    "Licht": {
        **{t: {"dnp": False} for t in SENSORKOPF_LICHT},
        **{t: {"dnp": True} for t in ("sht", "c_sht")},
    },
    "Komplett": {t: {"dnp": False} for t in SENSORKOPF_LICHT},
}

ERWEITERUNG_LAYOUT = {
    # 24 V -> 5 V -> 3,3 V (oben links)
    "j_24":      g(8, 18, 0, True, "A"),
    "f_in":      g(18, 18, 90, "A"),
    "tvs_in":    g(25, 23, 270),
    "d_rev":     g(32, 18, 180, "A"),
    "c_vin":     g(39, 22, 0),
    "c_buck_in": g(44, 22, 0),
    "r_buck_shdn": g(50, 28, 0),
    "buck":      g(58, 22, 0, "A"),
    "c_buck_cb": g(69, 17, 0),
    "d_buck":    g(72, 27, 90, "A"),
    "l_buck":    g(79, 20, 90, "A"),
    "c_buck_out": g(87, 24, 0),
    "c_ldo_in":  g(93, 24, 0),
    "ldo_3v3":   g(102, 20, 0, "A"),
    "c_ldo_out": g(112, 24, 0),
    # Bus, Expander, Watchdog (links Mitte)
    "j_bus":     g(8, 42, 0, True, "A"),
    "j_bus2":    g(8, 60, 0, True, "A"),
    "r_sda_s":   g(20, 40, 90, "A"),
    "r_scl_s":   g(20, 46, 90, "A"),
    "r_sda":     g(30, 38, 0),
    "r_scl":     g(34, 38, 0),
    "esd_bus":   g(30, 52, 0, "A"),
    "exp":       g(56, 52, 0, "A"),
    "c_exp":     g(44, 40, 0),
    "jp_a0":     g(38, 62, 0, "A"),
    "jp_a1":     g(38, 70, 0, "A"),
    "c_wd1":     g(14, 78, 0),
    "d_wd":      g(24, 80, 0, "A"),
    "c_wd2":     g(33, 82, 0),
    "r_wd_entl": g(38, 82, 0),
    "q_wd1":     g(48, 82, 0, "A"),
    "r_wd_stop": g(56, 78, 0),
    "q_wd2":     g(64, 82, 0, "A"),
    "r_wd_reset": g(72, 78, 0),
    # Ventile AC 1–8 (rechts), je Zeile Photorelais, Sicherung, TVS, Zustands-LED
    **{k: v for i in range(1, 9) for k, v in (
        (f"r_ssr{i}", g(128, 14 + 17 * (i - 1), 90, "A")),
        (f"ssr{i}", g(140, 16 + 17 * (i - 1), 0, "A")),
        (f"f_ac{i}", g(154, 10 + 17 * (i - 1), 90, "A")),
        (f"tvs_ac{i}", g(162, 16 + 17 * (i - 1), 0)),
        (f"r_zled{i}", g(174, 14 + 17 * (i - 1), 90, "A")),
        (f"zled{i}", g(180, 20 + 17 * (i - 1), 90)),
    )},
    "f_grp1":    g(194, 10, 90, "A"),
    "f_grp2":    g(194, 18, 90, "A"),
    "j_trafo":   g(212, 14, 0, False, "R"),
    "j_ac1":     g(212, 40, 0, False, "R"),
    "j_ac2":     g(212, 108, 0, False, "R"),
    # Relais, Ausgänge (Mitte)
    "uln":       g(92, 48, 0, "A"),
    "j_rel":     g(112, 46, 0, False, "R"),
    **{k: v for i in (1, 2) for k, v in (
        (f"r_pd_out{i}", g(12, 80 + 18 * i, 0)),
        (f"drv_out{i}", g(20, 76 + 18 * i, 0, "A")),
        (f"c_drv_out{i}", g(28, 70 + 18 * i, 0)),
        (f"r_g_out{i}", g(33, 76 + 18 * i, 90, "A")),
        (f"r_gs_out{i}", g(38, 80 + 18 * i, 0)),
        (f"q_out{i}", g(44, 76 + 18 * i, 0, "A")),
        (f"d_out{i}", g(52, 71 + 18 * i, 90, "A")),
        (f"j_out{i}", g(64, 78 + 18 * i, 0, False, "R")),
    )},
    # 4–20 mA
    "ptc_420":   g(82, 76, 90, "A"),
    "j_420":     g(114, 76, 0, False, "R"),
    "r_shunt":   g(106, 86, 0),
    "r_ain":     g(98, 84, 90, "A"),
    "tvs_420":   g(92, 90, 0),
    "c_ain":     g(88, 90, 0),
    "ads":       g(84, 100, 0, "A"),
    "c_ads":     g(96, 100, 0),
    # Motorkugelhahn (unten)
    "f_dc":      g(14, 132, 90, "A"),
    "f_ctl":     g(24, 132, 90, "A"),
    "r_ssr9":    g(22, 142, 90, "A"),
    "ssr9":      g(34, 144, 0, "A"),
    "tvs_ctl":   g(46, 140, 0),
    "r_pd_ctl":  g(52, 150, 0),
    **{k: v for i, n in enumerate(("zu", "auf")) for k, v in (
        (f"r_{n}_hi", g(62, 132 + 16 * i, 90, "A")),
        (f"r_{n}_lo", g(70, 136 + 16 * i, 0)),
        (f"c_{n}", g(76, 136 + 16 * i, 0)),
        (f"tvs_{n}", g(82, 136 + 16 * i, 0)),
        (f"r_led_{n}", g(92, 132 + 16 * i, 90, "A")),
        (f"led_{n}", g(98, 137 + 16 * i, 90)),
    )},
    "j_kh":      g(114, 138, 0, False, "R"),
    # Zustands-LEDs Trafo, DC 1/2
    **{k: v for i, n in enumerate(("trafo", "dc1", "dc2")) for k, v in (
        (f"r_led_{n}", g(82 + 12 * i, 114, 90, "A")),
        (f"led_{n}", g(87 + 12 * i, 119, 90)),
    )},
    "hole1":     g(196, 140, 0, "R"),
    "hole2":     g(202, 140, 0, "R"),
    "hole3":     g(208, 140, 0, "R"),
    "hole4":     g(214, 140, 0, "R"),
}
ERWEITERUNG_NOTES = [
    (g(4, 8)[0], g(4, 8)[1], "Bewässerungsplatine: 24 V DC (J5) -> 5 V (auch für die Hauptplatine) -> 3,3 V", 2),
    (g(4, 33)[0], g(4, 33)[1], "J1 1:1 an J9 der Hauptplatine: 1 +5 V, 2 SDA, 3 Watchdog-Takt, 4 GND, 5 SCL, 6 +5 V zur Hauptplatine", 1.27),
    (g(4, 73)[0], g(4, 73)[1], "Watchdog: ohne Takt an J1 Pin 3 geht RESET nach 5-14 s auf low, alles schaltet ab", 1.27),
    (g(4, 86)[0], g(4, 86)[1], "Ausgänge 24 V DC low-side, je bis 1,5 A, zusammen bis 2 A", 1.27),
    (g(80, 36)[0], g(80, 36)[1], "Relais 1-3 (Relais 2 = Trafo), J8 Pin 1 +24 V", 1.27),
    (g(76, 70)[0], g(76, 70)[1], "Füllstand 4-20 mA, ADS1115 an 0x49", 1.27),
    (g(4, 126)[0], g(4, 126)[1], "Motorkugelhahn FSA BM-1-24LM5FS-2W: J4 1 zu, 2 auf, 3 +24 V, 4 GND, 5 Steuersignal", 1.27),
    (g(120, 6)[0], g(120, 6)[1], "Ventile 24 V AC 1-8 (P00-P07 low = an), Photorelais CPC1019N", 2),
]

BOARDS = [
    # (Projektname, Aufbau, Layout, Hinweise, Titel, Papier)
    ("wetterstation", build_main, MAIN_LAYOUT, MAIN_NOTES,
     "Wetterstation / Gartenbewässerung – Hauptplatine", "A2"),
    ("windkopf", build_windkopf, WINDKOPF_LAYOUT, WINDKOPF_NOTES, "Wetterstation – Windkopf", "A4"),
    ("sensorkopf", build_sensorkopf, SENSORKOPF_LAYOUT, SENSORKOPF_NOTES,
     "Wetterstation – Sensorkopf", "A4"),
    ("ventilerweiterung", build_ventilerweiterung, ERWEITERUNG_LAYOUT, ERWEITERUNG_NOTES,
     "Gartenbewässerung – Bewässerungsplatine 24 V", "A2"),
]

# Platinen mit Bestückungsvarianten (KiCad 10)
BOARD_VARIANTS = {
    "sensorkopf": {"dnp": SENSORKOPF_LICHT, "variants": SENSORKOPF_VARIANTS},
}


if __name__ == "__main__":
    import builtins

    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    KICAD_DIR.mkdir(exist_ok=True)
    write_lib_tables(KICAD_DIR)
    for project, build, layout, notes, title, paper in BOARDS:
        builtins.default_circuit.reset()
        build()
        ERC()
        if write_project_file(KICAD_DIR, project):
            print(f"KiCad-Projekt angelegt: kicad/{project}.kicad_pro")
        sch = KICAD_DIR / f"{project}.kicad_sch"
        write_schematic(builtins.default_circuit, layout, notes, sch, project,
                        title=title, paper=paper, source="wetterstation.py",
                        **BOARD_VARIANTS.get(project, {}))
        print(f"Schaltplan: kicad/{project}.kicad_sch")
        result = verify_with_kicad(builtins.default_circuit, sch)
        if result is None:
            print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden)")
        elif result:
            print(f"Gegenprobe mit KiCad: {project} stimmt")
        else:
            raise SystemExit(f"FEHLER: {project} – Schaltplan weicht von der Schaltung ab!")
