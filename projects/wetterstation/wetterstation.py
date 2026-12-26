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
4. Ventilerweiterung (kicad/ventilerweiterung.*, nur Bewässerung) im eigenen
   Hutschienengehäuse CNMB/3: vier weitere Ventile 24 V AC und ein
   Motorkugelhahn 24 V DC über einen I²C-Portexpander TCA9554 an J9
   (docs/ventilerweiterung.md)

Die Hauptplatine ist zugleich die Platine der Gartenbewässerung
(../gartenbewaesserung): Bestückungsvariante „Bewaesserung“ (KiCad 10,
Design Variants). Standard-Stand = Wetterstation, siehe VARIANT_DNP und
VARIANTS. Zusätzlich auf der Platine (bei der Wetterstation unbestückt):
   - 24 V DC (LOGO!Power) an J1: Buck-Wandler LMR16006 auf 5 V
   - vier Relaistreiber ULN2003A (oder TPL7407LA) für 24-V-Koppelrelais
   - zwei Low-Side-Ausgänge 24 V mit MOSFET (Ventile, Pumpe)
   - 4–20-mA-Eingang (hydrostatischer Füllstandssensor) an ADS1115 AIN3
   - 1-Wire für DS18B20
   - vier Ventilausgänge 24 V AC mit MOSFET-Photorelais CPC1019N

GPIO-Belegung:
    I²C A (BMP390, ADS1115, Sensorkopf)  GPIO21 (SDA), GPIO22 (SCL)
    I²C B (Windkopf, VEML7700)           GPIO32 (SDA), GPIO33 (SCL)
    Windmesser (Reed)                    GPIO34
    Regenwippe (Reed)                    GPIO35
    Status-LED                           GPIO4
    UART2 GNSS-Basis (F9P) TX / RX       GPIO17 / GPIO16
    Bewässerung: Relais 1–4               GPIO13, GPIO18, GPIO19, GPIO23
                 Ausgänge 24 V 1 / 2      GPIO25, GPIO26
                 1-Wire                   GPIO27
                 Ventile 24 V AC 1–4      GPIO2, GPIO12, GPIO32, GPIO33
                 (GPIO32/33 sind bei der Wetterstation I²C B)
                 Ventilerweiterung an J9: SDA GPIO17, SCL GPIO16
                 (bei der Wetterstation UART2 zur GNSS-Basis)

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


# ---------------------------------------------------------------------------
# Hauptplatine
# ---------------------------------------------------------------------------
def power_input(vin, v5, v3v3, gnd):
    """
    Hutschienen-Netzteil zweiadrig an J1: Wetterstation 5 V, Bewässerung 24 V.
    Sicherung -> TVS (Spitzen vom Kabel) -> Schottky SS34 gegen Verpolung
    (~0,35 V Abfall) = VIN.
    Wetterstation: 0-Ω-Brücke VIN -> +5 V, Buck unbestückt.
    Bewässerung: Buck LMR16006YQ5 (TI SNVSAC1: 4–40 V, Spitzen bis 65 V, 0,6 A,
      fest 5 V, 2,1 MHz; bestellbar als LMR16006YQ5DDCRQ1) VIN -> +5 V,
      Brücke unbestückt; Sicherung 3 A, TVS SMBJ28CA statt SMBJ5.0CA.
    +5 V -> 47 µF Puffer -> AP7361C-33E (3,3 V / 1 A, Dropout ~0,36 V bei 1 A).
    5-V-Kabel kurz halten bzw. >= 0,75 mm², sonst sackt die Spannung bei den
    WLAN-Stromspitzen (bis ~0,5 A) zu weit ab.
    """
    j = microfit("j_dc", "1x2", "5V/24V DC")
    v_raw, v_fused = Net("V_IN"), Net("V_IN_FUSED")
    v_raw.drive = POWER
    j[1] += v_raw
    j[2] += gnd
    fuse = Part("Device", "Fuse", tag="f_in", value="1A", footprint=FP_1206_FUSE)
    fuse[1, 2] += v_raw, v_fused
    tvs = Part("Device", "D_TVS", tag="tvs_in", value="SMBJ5.0CA",
               footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += v_fused, gnd
    d = Part("Diode", "SS34", tag="d_rev", value="SS34", footprint="Diode_SMD:D_SMA")
    d["A"] += v_fused
    d["K"] += vin
    c_vin = cap("c_vin", "10uF 50V", FP_C1210)
    c_vin[1, 2] += vin, gnd

    # Wetterstation: Brücke
    r_br = resistor("r_bypass", "0R", FP_R1206)
    r_br[1, 2] += vin, v5

    # Bewässerung: Buck-Wandler 24 V -> 5 V (Werte nach Datenblatt LMR16006Y-Q1,
    # SNVSAC1: Cin 2,2 µF 50 V, CBOOT 100 nF, Spule 6,8 µH / 1,6 A, Diode 0,5–1 A
    # mit 25 % Reserve über VIN max., SHDN über 100k an VIN)
    buck = Part("Regulator_Switching", "LMR16006YQ5", tag="buck", value="LMR16006YQ5")
    buck.fields["MPN"] = "LMR16006YQ5DDCRQ1"
    sw, cb, shdn = Net("BUCK_SW"), Net("BUCK_CB"), Net("BUCK_SHDN")
    buck["VIN"] += vin
    buck["~{SHDN}"] += shdn      # immer an, laut Datenblatt über 100k an VIN
    r_sh = resistor("r_buck_shdn", "100k")
    r_sh[1, 2] += vin, shdn
    buck["GND"] += gnd
    buck["SW"] += sw
    buck["CB"] += cb
    buck["FB"] += v5             # feste 5-V-Ausführung: FB direkt an den Ausgang
    c_bin = cap("c_buck_in", "2.2uF 50V", FP_C1206)
    c_bin[1, 2] += vin, gnd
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
      AIN2 Versorgung (10k/10k: 5 V -> 2,5 V), AIN3 4–20 mA (Bewässerung)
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

    ain = [Net(f"ADC_AIN{i}") for i in range(4)]
    for i, a in enumerate(ain):
        ads[f"AIN{i}"] += a
    rc("ain0", moist, ain[0])
    rc("ain1", temp, ain[1])

    r1 = resistor("r_vmon_hi", "10k")
    r2 = resistor("r_vmon_lo", "10k")
    r1[1, 2] += v5, ain[2]
    r2[1, 2] += ain[2], gnd
    c_vm = cap("c_vmon", "100nF")
    c_vm[1, 2] += ain[2], gnd
    return ain[3]                 # AIN3: 4–20 mA (Bewässerung)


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
    """
    for tag, net in (("r_sda_b", sda), ("r_scl_b", scl)):
        r = resistor(tag, "2k2")
        r[1, 2] += v3v3, net
    esd("esd_wk", sda, scl, v3v3, gnd)

    v_wk = Net("+3V3_WK")
    ptc = Part("Device", "Polyfuse", tag="ptc_wk", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v3v3, v_wk
    j = microfit("j_wk", "2x2", "Windkopf")
    j[1, 2, 3, 4] += v_wk, sda, gnd, scl


def gnss_link(v5, v3v3, gnd, tx, rx):
    """
    UART2 zu einer RTK-Basis mit u-blox ZED-F9P (eigene Platine oder fertiges
    Modul, z. B. die Nav-Platine des Mähroboters). Der ESP32 leitet die
    RTCM-Daten (ca. 1 kB/s bei 1 Hz) per TCP weiter (ESPHome stream_server),
    ein NTRIP-Caster (str2str) verteilt sie.
    - +5 V über PTC 200 mA: F9P-Platinen haben einen eigenen 3,3-V-Regler und
      versorgen die aktive Antenne (zusammen ca. 150 mA)
    - Datenleitungen 3,3 V, PRTR5V0U2X gegen ESD vom Kabel
    - 10k Pull-up an RX: ohne gestecktes Modul kein Rauschen am Eingang
    Stecker J9 (Micro-Fit 2x3, nur bei der Wetterstation bestückt; J10 2x3
    nur bei der Bewässerung): 1 +5 V, 2 TX (ESP -> F9P RXD1), 4 GND,
    5 RX (F9P TXD1 -> ESP), 3 und 6 frei. UART1 des F9P wie auf der
    Nav-Platine. 2x3 statt 2x2, damit kein 2x2-Kabel mit 3,3-V-Sensoren an
    die 5 V kommt. Kabel zur Nav-Platine (2x2): J9 1/2/4/5 -> J1 1/2/3/4.
    """
    v_gnss = Net("+5V_GNSS")
    ptc = Part("Device", "Polyfuse", tag="ptc_gnss", value="PTC 200mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v5, v_gnss
    r = resistor("r_gnss_rx", "10k")
    r[1, 2] += v3v3, rx
    esd("esd_gnss", tx, rx, v3v3, gnd)
    j = microfit("j_gnss", "2x3", "GNSS F9P")
    j[1, 2, 4, 5] += v_gnss, tx, gnd, rx
    j[3, 6] += NC, NC  # noqa: F821


def relay_driver(vin, gnd, inputs):
    """
    Bewässerung: vier Kanäle für 24-V-Koppelrelais (Hutschiene, Spule ca.
    10–40 mA). ULN2003A schaltet mit 3,3 V vom ESP32 sicher bis ca. 150 mA je
    Kanal; Freilaufdioden intern (COM an +24 V). Eingänge haben interne
    Widerstände nach GND: ohne Ansteuerung (Boot, Reset) bleiben die Relais aus.
    Pinkompatibel: TPL7407LA (MOSFET-Ausgänge, 40 V, kleinerer Spannungsabfall).
    Stecker J10 (Micro-Fit 2x3): 1 und 4 +24 V, 2/3/5/6 Relais 1–4 (nach GND
    geschaltet). Kanäle 5–7 bleiben frei.
    """
    u = Part("Transistor_Array", "ULN2003A", tag="uln", value="ULN2003A",
             footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm")
    u["COM"] += vin
    u["GND"] += gnd
    outs = [Net(f"RELAIS{i + 1}") for i in range(4)]
    for i, (inp, out) in enumerate(zip(inputs, outs)):
        u[f"I{i + 1}"] += inp
        u[f"O{i + 1}"] += out
    for i in range(5, 8):
        u[f"I{i}"] += gnd
        u[f"O{i}"] += NC  # noqa: F821
    j = microfit("j_rel", "2x3", "Relais 24V")
    j[1, 2, 3, 4, 5, 6] += vin, outs[0], outs[1], vin, outs[2], outs[3]


def switched_output(vin, v5, gnd, i, inp, value):
    """
    Bewässerung: Low-Side-Ausgang i für 24 V DC (Magnetventil), bis 1,5 A
    dauerhaft, beide Ausgänge zusammen höchstens 2 A (F1 3 A, Verpolschutz SS34).
    Der Gate-Treiber 74AHCT1G125 an 5 V hebt die 3,3 V vom ESP32 auf
    5 V (TTL-Schwelle), damit ein 60-V-MOSFET voll durchschaltet. 100k am
    Treibereingang hält den Ausgang beim Booten aus. Freilaufdiode B360
    gegen die Abschaltspitze der Spule.
    MOSFET: DMN6075S (60 V, SOT-23, RDS(on) max. 120 mΩ bei 4,5 V,
    RθJA 157 K/W bzw. 110 K/W mit Kupferfläche): bei 1,5 A ca. 0,27 W, ca.
    30–40 K über Umgebung. Pinkompatibel z. B. IRLML0060.
    Je Ausgang ein eigener Stecker J11 bzw. J16 (Micro-Fit 2x1): 1 +24 V,
    2 Ausgang. Kein gemeinsamer 2x2: Dort passten die Kabel der 3,3-V-Sensoren
    hinein (docs/verwechslungsschutz.md).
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
    d["K"] += vin
    j = microfit(f"j_out{i}", "2x1", value)
    j[1, 2] += vin, out


def level_4_20ma(vin, gnd, ain3):
    """
    Bewässerung: hydrostatischer Füllstandssensor, 2-Leiter 4–20 mA,
    versorgt aus den 24 V. Schleife: +24 V -> PTC 50 mA -> J12 Pin 1 ->
    Sensor -> J12 Pin 2 -> Shunt 120 Ω (0,1 %) -> GND.
    4 mA = 0,48 V, 20 mA = 2,4 V am ADS1115 AIN3 (über 4,7k + 100 nF).
    Bei Kurzschluss im Kabel (oder falsch gestecktem Kabel) begrenzt der PTC,
    der Shunt (2512, 1 W) hält das bis zum Auslösen aus. Die ESD-Diode sitzt
    hinter dem 4,7k am ADC-Eingang: Direkt an der Schleife hätte sie bei einem
    Kurzschluss bis zum Auslösen des PTC mehrere Ampere abbekommen. Der 4,7k
    begrenzt den Strom in die Diode bzw. den ADC-Eingang auf < 5 mA (ADS1115
    erlaubt 10 mA); Spitzen vom Kabel nimmt der niederohmige Shunt auf.
    Der Shunt ist auch bei der Wetterstation bestückt (AIN3 liegt dann auf GND).
    Stecker J12 (Micro-Fit 2x1): 1 Schleife + (24 V), 2 Schleife − (Signal).
    """
    loop_p, loop_m = Net("LOOP_PLUS"), Net("LOOP_MINUS")
    ptc = Part("Device", "Polyfuse", tag="ptc_420", value="PTC 50mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += vin, loop_p
    j = microfit("j_420", "2x1", "4-20mA")
    j[1, 2] += loop_p, loop_m
    shunt = resistor("r_shunt", "120R 0.1%", FP_R1206)
    shunt[1, 2] += loop_m, gnd
    tvs = Part("Device", "D_TVS", tag="tvs_420", value="H5VHD3BC",
               footprint="Diode_SMD:D_SOD-323")
    tvs[1, 2] += ain3, gnd
    r = resistor("r_ain3", "4k7")
    r[1, 2] += loop_m, ain3
    c = cap("c_ain3", "100nF")
    c[1, 2] += ain3, gnd


def ac_valves(gnd, inputs):
    """
    Bewässerung: vier Ventile 24 V AC (eigener Trafo, z. B. Klingeltrafo),
    geschaltet mit MOSFET-Photorelais CPC1019N (Littelfuse/IXYS, SOP-4):
    60 V Sperrspannung (Spitze), AC bis 1 A Spitze dauerhaft, 3 A für 10 ms,
    max. 0,6 Ω, LED-Steuerstrom max. 2 mA (über 60 °C mind. 4 mA empfohlen).
    24 V AC +10 % = 37 V Spitze; typische Ventile 0,2–0,3 A, Einschalten bis
    0,5 A (eff.).
    - LED direkt am GPIO über 330 Ω (ca. 6 mA). Ohne Ansteuerung (Boot) aus.
    - Bidirektionale TVS SMAJ40CA je Ausgang: klemmt die Abschaltspitze der
      Ventilspule (Durchbruch ab 44 V) unter den 60 V des Photorelais.
    - Sicherung 2 A träge in der Phase vom Trafo (gemeinsam für alle vier
      Ventile): Vier Ventile gleichzeitig halten mit 0,8–1,2 A und ziehen beim
      Einschalten kurz bis gut 2 A; 1 A wäre dafür zu knapp.
    - Je Ventil zusätzlich 0,5 A flink vor dem Photorelais: Haltestrom
      0,2–0,3 A und Einschaltstrom bis 0,6 A (1–2 Perioden) lösen sie nicht aus,
      ein Kurzschluss im Ventilkabel (>= 10-facher Strom) trennt in ca. 1 ms,
      weit unter den 3 A / 10 ms des CPC1019N.
    Die AC-Seite ist von der Elektronik galvanisch getrennt (1500 V eff.).
    Stecker J15 Trafo (Micro-Fit 1x3, einreihig): 1 Phase, 2 frei, 3 Rückleiter.
    Eigene Bauform, weil nur aus diesem Kabel Wechselspannung kommt: Ein
    Trafokabel in einer 2x1-Buchse (Regen, Ausgang, 4–20 mA) zerstörte
    Schutzdioden bzw. MOSFET. Mittelpin frei: mehr Abstand, und ein 1x2-
    Stecker erreicht nie beide Kontakte.
    Stecker J14 Ventile (Micro-Fit 2x4): Ventil i an Pin i (geschaltet) und
    Pin i+4 (Rückleiter), je Ventil eine Spalte, damit jedes Ventil einzeln
    abgesteckt werden kann.
    """
    v_in, v_ac, v_ret = Net("VAC_IN"), Net("VAC"), Net("VAC_RET")
    f = Part("Device", "Fuse", tag="f_ac", value="2A träge", footprint=FP_1206_FUSE)
    f[1, 2] += v_in, v_ac
    outs = []
    for i, inp in enumerate(inputs, start=1):
        r = resistor(f"r_ssr{i}", "330R")
        led_a = Net(f"SSR{i}_LED")
        r[1, 2] += inp, led_a
        k = Part("Relay_SolidState", "CPC1019N", tag=f"ssr{i}", value="CPC1019N")
        out, v_sw = Net(f"VENTIL{i}"), Net(f"VAC{i}")
        f_i = Part("Device", "Fuse", tag=f"f_ac{i}", value="0,5A flink", footprint=FP_1206_FUSE)
        f_i[1, 2] += v_ac, v_sw
        k[1] += led_a
        k[2] += gnd
        k[3] += v_sw
        k[4] += out
        tvs = Part("Device", "D_TVS", tag=f"tvs_ac{i}", value="SMAJ40CA",
                   footprint="Diode_SMD:D_SMA")
        tvs[1, 2] += v_sw, out
        outs.append(out)
    j = microfit("j_ac", "2x4", "Ventile 24VAC")
    j[1, 2, 3, 4] += outs
    j[5, 6, 7, 8] += v_ret, v_ret, v_ret, v_ret
    jt = microfit("j_trafo", "1x3", "Trafo 24VAC")
    jt[1, 3] += v_in, v_ret
    jt[2] += NC  # noqa: F821


def state_leds(gnd, signals, start=1):
    """
    Bewässerung: Zustands-LEDs (Soll-Zustand, direkt am Steuer-GPIO) für die
    DC-Ausgänge, die vier AC-Ventile und den Trafo (Relais 2). Je LED 680 Ω nach
    GND, ca. 2 mA zusätzlich am GPIO. Die LEDs sitzen in einer Reihe im
    Raster 4,5 mm, damit Lichtleiter (3 mm) durch Bohrungen im Gehäusedeckel
    passen (Bohrschablone: docs/bohrschablone-leds.md).
    GPIO2 und GPIO12 sind Strapping-Pins und müssen beim Booten low sein: Die
    LED nach GND zieht sie nicht hoch.
    Nicht in Reihe zur LED des Photorelais: An 3,3 V bliebe zu wenig Spannung,
    das CPC1019N schaltete nicht mehr sicher durch.
    """
    for i, (name, sig) in enumerate(signals, start=start):
        r = resistor(f"r_zled{i}", "680R")
        led = Part("Device", "LED", tag=f"zled{i}", value=f"grün {name}",
                   footprint="LED_SMD:LED_0805_2012Metric")
        sig & r & led["A K"] & gnd


def onewire(v3v3, gnd, dq):
    """
    Bewässerung: 1-Wire für DS18B20 (Wasser-, Boden-, Schaltschranktemperatur),
    mehrere Fühler parallel. 4,7k Pull-up, +3,3 V über PTC, ESD am Stecker.
    Stecker J13 (Micro-Fit 2x2): 1 +3,3 V, 2 DQ, 3 GND, 4 GND.
    """
    v_ow = Net("+3V3_1WIRE")
    ptc = Part("Device", "Polyfuse", tag="ptc_ow", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v3v3, v_ow
    r = resistor("r_ow", "4k7")
    r[1, 2] += v3v3, dq
    esd("esd_ow", dq, v_ow, v3v3, gnd)
    j = microfit("j_ow", "2x2", "1-Wire")
    j[1, 2, 3, 4] += v_ow, dq, gnd, gnd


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
    vin = Net("VIN")
    for n in (gnd, v5, v3v3, v3s, vin):
        n.drive = POWER
    sda_a, scl_a = Net("IO21_SDA_A"), Net("IO22_SCL_A")
    sda_b, scl_b = Net("IO32_SDA_B"), Net("IO33_SCL_B")
    wind, rain = Net("IO34_WIND"), Net("IO35_RAIN")
    led = Net("IO4_LED")
    gnss_tx, gnss_rx = Net("IO17_GNSS_TX"), Net("IO16_GNSS_RX")
    wind_line = Net("WIND_REED")
    relays = [Net(f"IO{n}_RELAIS{i + 1}") for i, n in enumerate((13, 18, 19, 23))]
    outs = [Net("IO25_AUSGANG1"), Net("IO26_AUSGANG2")]
    ow = Net("IO27_1WIRE")
    ac = [Net("IO2_VENTIL1"), Net("IO12_VENTIL2")]

    power_input(vin, v5, v3v3, gnd)
    esp32_module(v5, v3v3, gnd, {
        "IO21": sda_a, "IO22": scl_a, "IO32": sda_b, "IO33": scl_b,
        "IO34": wind, "IO35": rain, "IO4": led,
        "IO17": gnss_tx, "IO16": gnss_rx,
        "IO13": relays[0], "IO18": relays[1], "IO19": relays[2], "IO23": relays[3],
        "IO25": outs[0], "IO26": outs[1], "IO27": ow,
        "IO2": ac[0], "IO12": ac[1],
    })
    sensor_supply(v3v3, v3s, gnd)
    status_led(led, gnd)
    reed_inputs(v3v3, v3s, gnd, wind_line, wind, rain)
    i2c_local(v3v3, v3s, gnd, sda_a, scl_a)
    ain3 = adc_smt50(v5, v3v3, v3s, gnd, sda_a, scl_a)
    windkopf_link(v3v3, gnd, sda_b, scl_b)
    gnss_link(v5, v3v3, gnd, gnss_tx, gnss_rx)
    relay_driver(vin, gnd, relays)
    switched_output(vin, v5, gnd, 1, outs[0], "Ausgang 24V")
    level_4_20ma(vin, gnd, ain3)
    onewire(v3v3, gnd, ow)
    # Ventile 3/4 an GPIO32/33: bei der Bewässerung ist I²C B (Windkopf) unbestückt
    ac_valves(gnd, [ac[0], ac[1], sda_b, scl_b])
    state_leds(gnd, [("DC", outs[0]), ("AC1", ac[0]), ("AC2", ac[1]), ("AC3", sda_b),
                     ("AC4", scl_b), ("Trafo", relays[1])])
    # Zweiter 24-V-Ausgang zuletzt, damit die Referenzen der übrigen Teile bleiben
    switched_output(vin, v5, gnd, 2, outs[1], "Ausgang 2 24V")
    state_leds(gnd, [("DC2", outs[1])], start=7)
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
    Eine Platine, zwei Bestückungen (nie beide Sensoren zugleich nötig):
    - Klima (Standard): SHT45-AD1F im Strahlungsschutz (Lamellengehäuse),
      mindestens 10–20 cm unter/neben dem Stationsgehäuse. Unter dem Sensor kein
      Kupfer außer den Pads, Platine schmal und ohne Kupferflächen, damit kaum
      Wärme vom Kabel zum Sensor kommt.
    - Licht: VEML7700 mit 100 nF + 10 µF (Datenblatt S. 6), Platine liegt unter
      einer klaren Kuppel auf dem Deckel des Lamellengehäuses.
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
# Ventilerweiterung (Bewässerung)
# ---------------------------------------------------------------------------
def build_ventilerweiterung():
    """
    Vier weitere Ventile 24 V AC und ein Motorkugelhahn 24 V DC für die
    Bewässerung auf einer eigenen Platine im Hutschienengehäuse Camdenboss
    CNMB/3 neben der Hauptplatine. Kugelhahn: siehe ball_valve().

    Verbindung: J1 (Micro-Fit 2x3) 1:1 an J9 der Hauptplatine. J9 ist bei der
    Wetterstation der GNSS-Anschluss, bei der Bewässerung der
    Erweiterungsanschluss: 1 +5 V (über PTC 200 mA auf der Hauptplatine),
    2 SDA (GPIO17), 4 GND, 5 SCL (GPIO16), 3 und 6 frei. J6 schleift dieselben
    Leitungen für eine weitere Platine durch. J5 (Micro-Fit 1x2 wie J1 der
    Hauptplatine) bringt 24 V DC vom Netzteil für den Kugelhahn.
    - Eigener 3,3-V-Regler AP7361C: J9 führt nur +5 V. Der Portexpander läuft an
      3,3 V, damit die 3,3-V-Pegel des ESP32 sicher als High gelten (bei 5 V
      bräuchte er 3,5 V).
    - Portexpander TCA9554, ESPHome-Komponente pca9554. I²C-Adresse 0x20, über
      die Lötbrücken JP1 (A0) und JP2 (A1) auch 0x21–0x23 (A2 an GND).
      Pull-ups 4,7k hier (auf der Hauptplatine nur 10k an SCL), ESD am Stecker.
    - Je Kanal Photorelais CPC1019N wie auf der Hauptplatine. Die LED des
      Photorelais (330 Ω) und die Zustands-LED (680 Ω) hängen an +3,3 V und
      werden vom Expander nach GND geschaltet (Ausgang low = an, zusammen ca.
      7 mA, der TCA9554 senkt bis 25 mA je Pin). Nach dem Einschalten und ohne
      I²C sind alle Pins Eingänge mit Pull-up: Ventile aus.
    - AC-Seite wie auf der Hauptplatine: 2 A träge gemeinsam, je Ventil 0,5 A
      flink, TVS SMAJ40CA über dem Photorelais.
    - 330R in Reihe zu SDA/SCL zwischen Bus und Expander: Mit den Pull-ups
      mehrerer Platinen am Bus bliebe bei 1k der Low-Pegel der Quittung über
      den 0,8 V des ESP32 (vier Platinen mit 330R: ca. 0,6 V).
    Stecker J3 Trafo (Micro-Fit 1x3 wie J15): 1 Phase, 2 frei, 3 Rückleiter.
    Stecker J2 Ventile (Micro-Fit 2x4 wie J14): Ventil 5–8 an Pin 1–4,
    Rückleiter an Pin 5–8.
    """
    gnd = Net("GND")
    v5 = Net("+5V")
    v3v3 = Net("+3V3")
    for n in (gnd, v5, v3v3):
        n.drive = POWER
    sda, scl = Net("SDA"), Net("SCL")

    j = microfit("j_bus", "2x3", "Erweiterung")
    sda_j, scl_j = Net("SDA_J1"), Net("SCL_J1")
    j[1, 2, 4, 5] += v5, sda_j, gnd, scl_j
    for tag, a, b in (("r_sda_s", sda_j, sda), ("r_scl_s", scl_j, scl)):
        r = resistor(tag, "330R")
        r[1, 2] += a, b
    j[3, 6] += NC, NC  # noqa: F821
    c_in = cap("c_5v", "10uF", FP_C0805)
    c_in[1, 2] += v5, gnd
    ldo = AP7361C(tag="ldo_3v3", value="AP7361C-33E")
    ldo["VI"] += v5
    ldo["VO"] += v3v3
    ldo["GND"] += gnd
    c_out = cap("c_3v3", "22uF", FP_C0805)
    c_out[1, 2] += v3v3, gnd
    esd("esd_bus", sda, scl, v3v3, gnd)
    for tag, net in (("r_sda", sda), ("r_scl", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += v3v3, net

    exp = Part("Interface_Expansion", "TCA9554PW", tag="exp", value="TCA9554PWR")
    exp["VDD"] += v3v3
    exp["GND"] += gnd
    exp["SDA"] += sda
    exp["SCL"] += scl
    # Pinnummern statt Namen (TSSOP-16: 1–3 A0–A2, 4–7 P0–P3, 9–12 P4–P7,
    # 13 INT): SKiDL ordnet „P1“ sonst auch Pin 1 (A0) zu
    a0, a1 = Net("A0"), Net("A1")
    exp[1, 2, 3] += a0, a1, gnd
    exp[13] += NC  # noqa: F821
    p_ctl, p_zu, p_auf = Net("P4_KUGELHAHN"), Net("P5_ZU"), Net("P6_AUF")
    exp[9, 10, 11] += p_ctl, p_zu, p_auf
    exp[12] += NC  # noqa: F821
    c_exp = cap("c_exp", "100nF")
    c_exp[1, 2] += v3v3, gnd

    v_in, v_ac, v_ret = Net("VAC_IN"), Net("VAC"), Net("VAC_RET")
    f = Part("Device", "Fuse", tag="f_ac", value="2A träge", footprint=FP_1206_FUSE)
    f[1, 2] += v_in, v_ac
    outs = []
    for i in range(1, 5):
        ctl = Net(f"P{i - 1}_VENTIL{i + 4}")
        exp[3 + i] += ctl
        r = resistor(f"r_ssr{i}", "330R")
        led_a = Net(f"SSR{i}_LED")
        r[1, 2] += v3v3, led_a
        k = Part("Relay_SolidState", "CPC1019N", tag=f"ssr{i}", value="CPC1019N")
        out, v_sw = Net(f"VENTIL{i + 4}"), Net(f"VAC{i}")
        f_i = Part("Device", "Fuse", tag=f"f_ac{i}", value="0,5A flink", footprint=FP_1206_FUSE)
        f_i[1, 2] += v_ac, v_sw
        k[1] += led_a
        k[2] += ctl
        k[3] += v_sw
        k[4] += out
        tvs = Part("Device", "D_TVS", tag=f"tvs_ac{i}", value="SMAJ40CA",
                   footprint="Diode_SMD:D_SMA")
        tvs[1, 2] += v_sw, out
        outs.append(out)
        rl = resistor(f"r_zled{i}", "680R")
        led = Part("Device", "LED", tag=f"zled{i}", value=f"grün AC{i + 4}",
                   footprint="LED_SMD:LED_0805_2012Metric")
        v3v3 & rl & led["A K"] & ctl
    j_ac = microfit("j_ac", "2x4", "Ventile 24VAC")
    j_ac[1, 2, 3, 4] += outs
    j_ac[5, 6, 7, 8] += v_ret, v_ret, v_ret, v_ret
    jt = microfit("j_trafo", "1x3", "Trafo 24VAC")
    jt[1, 3] += v_in, v_ret
    jt[2] += NC  # noqa: F821
    for i in (1, 2):
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="Befestigung",
             footprint="MountingHole:MountingHole_3.7mm")
    # zuletzt, damit die Referenzen der AC-Kanäle bleiben
    v24_in = Net("24V_IN")
    v24_in.drive = POWER
    ball_valve(v24_in, v3v3, gnd, p_ctl, p_zu, p_auf)
    j24 = microfit("j_24", "1x2", "24V DC")
    j24[1, 2] += v24_in, gnd
    j2 = microfit("j_bus2", "2x3", "Bus weiter")
    j2[1, 2, 4, 5] += v5, sda_j, gnd, scl_j
    j2[3, 6] += NC, NC  # noqa: F821
    # Adresse: Brücke 1-2 (Auslieferung) = GND, 2-3 = +3,3 V
    for i, net in enumerate((a0, a1)):
        jp = Part("Jumper", "SolderJumper_3_Bridged12", tag=f"jp_a{i}", value=f"A{i}",
                  footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm")
        jp[1, 2, 3] += gnd, net, v3v3
    for i in (3, 4):          # zweite Diagonale, siehe docs/ventilerweiterung.md
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="Befestigung",
             footprint="MountingHole:MountingHole_3.7mm")
    assign_lcsc()


def ball_valve(v24_in, v3v3, gnd, p_ctl, p_zu, p_auf):
    """
    Motorkugelhahn 24 V DC mit Steuereingang und Endlagenmeldung, ausgelegt für
    FSA BM-1-24LM5FS-2W (2 W, M12 5-polig): dauernd +24 V und GND, Steuersignal
    +24 V = auf, ohne Signal = zu, je Endlage ein Ausgang mit 24 V.
    - 24 V vom Netzteil an J5: 1 A flink, TVS SMBJ28CA, SS34 gegen Verpolung
    - Steuersignal: Photorelais CPC1019N (wie die AC-Kanäle, low-aktiv am
      Expander), davor 0,5 A flink, darüber SMAJ40CA; 10k nach GND, damit das
      Signal ausgeschaltet sicher 0 V hat
    - Endlagen: Teiler 10k/1,8k (24 V -> 3,7 V, 28,8 V -> 4,4 V; der TCA9554
      verträgt 5,5 V und erkennt High ab 2,31 V = 15 V am Kabel), 100 nF und
      H5VHD3BC gegen Störungen. Kabel ab: beide low (Pull-up 100k im Expander
      gegen 1,8k ergibt 0,06 V).
    - LEDs Auf/Zu direkt am 24-V-Signal der Endlage (10k, ca. 2 mA)
    Stecker J4 (Micro-Fit 2x3): 1 Meldung zu, 2 Meldung auf, 3 +24 V, 4 GND,
    5 Steuersignal, 6 frei. Belegung so gewählt, dass die Kabel von J1/J6 und
    J4 vertauscht nichts zerstören (docs/ventilerweiterung.md).
    """
    v_f, v24 = Net("24V_F"), Net("+24V")
    v24.drive = POWER
    f = Part("Device", "Fuse", tag="f_dc", value="1A", footprint=FP_1206_FUSE)
    f[1, 2] += v24_in, v_f
    tvs = Part("Device", "D_TVS", tag="tvs_dc", value="SMBJ28CA", footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += v_f, gnd
    d = Part("Diode", "SS34", tag="d_dc", value="SS34", footprint="Diode_SMD:D_SMA")
    d["A"] += v_f
    d["K"] += v24
    c = cap("c_dc", "10uF 50V", FP_C1210)
    c[1, 2] += v24, gnd

    ctl, v_sw, led_a = Net("KH_STEUER"), Net("24V_STEUER"), Net("SSR5_LED")
    f_c = Part("Device", "Fuse", tag="f_ctl", value="0,5A flink", footprint=FP_1206_FUSE)
    f_c[1, 2] += v24, v_sw
    r = resistor("r_ssr5", "330R")
    r[1, 2] += v3v3, led_a
    k = Part("Relay_SolidState", "CPC1019N", tag="ssr5", value="CPC1019N")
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
    j = microfit("j_kh", "2x3", "Kugelhahn 24VDC")
    j[1, 2, 3, 4, 5] += fbs[0], fbs[1], v24, gnd, ctl
    j[6] += NC  # noqa: F821


# ---------------------------------------------------------------------------
# LCSC-Teilenummern (JLCPCB-Bestückung), gesucht 2026-12-14 über lcsc.com.
# Schlüssel: (Wert, Footprint). Ohne Eintrag: Durchsteckteile und Löcher (HANDLOETEN),
# SHT45-AD1F (bei LCSC nicht geführt) – siehe docs/bestueckung-jlcpcb.md.
# Werte der Variante „Bewaesserung“ (3 A, SMBJ28CA) stehen bei VARIANTS.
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
    ("TCA9554PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"): "C477924",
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
       for n in ("DC", "DC2", "AC1", "AC2", "AC3", "AC4", "AC5", "AC6", "AC7", "AC8", "Trafo", "Auf", "Zu")},
    ("VEML7700-TT", "esp-hardware:Vishay_VEML7700-TT"): "C1850416",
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


# SMD-Teile der Hauptplatine, die je Platine nur einmal vorkommen, bei JLCPCB
# Extended wären und sich gut von Hand löten lassen (Tags aus build_main):
# F1, F4, F5, F7, R22, U2. Behandlung wie die Durchsteckteile;
# Bestellnummern in docs/bestueckung-jlcpcb.md.
HAND_SMD = ("f_in", "ptc_gnss", "ptc_420", "f_ac", "r_shunt", "ldo_3v3")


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
    "hole1":     g(206, 152, 0, "R"),
    "hole2":     g(212, 152, 0, "R"),
    "hole3":     g(218, 152, 0, "R"),
    "hole4":     g(224, 152, 0, "R"),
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
    # ---- Bewässerung (rechte Spalte) ----
    # 24 V -> 5 V
    "c_vin":      g(172, 22, 0),
    "c_buck_in":  g(177, 22, 0),
    "r_bypass":   g(186, 11, 90, "A"),
    "buck":       g(192, 22, 0, "A"),
    "c_buck_cb":  g(203, 17, 0),
    "d_buck":     g(206, 27, 90, "A"),
    "l_buck":     g(213, 20, 90, "A"),
    "r_buck_shdn": g(184, 28, 0),
    "c_buck_out": g(221, 24, 0),
    # Relais
    "uln":        g(192, 52, 0, "A"),
    "j_rel":      g(222, 50, 0, False, "R"),
    # Ausgänge 24 V
    "r_pd_out1":  g(172, 76, 0),
    "drv_out1":   g(180, 72, 0, "A"),
    "c_drv_out1": g(186, 66, 0),
    "r_g_out1":   g(191, 72, 90, "A"),
    "r_gs_out1":  g(196, 76, 0),
    "q_out1":     g(202, 72, 0, "A"),
    "d_out1":     g(209, 67, 90, "A"),
    "j_out1":     g(222, 80, 0, False, "R"),
    "r_pd_out2":  g(172, 94, 0),
    "drv_out2":   g(180, 90, 0, "A"),
    "c_drv_out2": g(186, 84, 0),
    "r_g_out2":   g(191, 90, 90, "A"),
    "r_gs_out2":  g(196, 94, 0),
    "q_out2":     g(202, 90, 0, "A"),
    "d_out2":     g(209, 85, 90, "A"),
    "j_out2":     g(222, 96, 0, False, "R"),
    # 4-20 mA
    "ptc_420":    g(180, 112, 90, "A"),
    "j_420":      g(222, 112, 0, False, "R"),
    "r_shunt":    g(206, 120, 0),
    "tvs_420":    g(212, 120, 0),
    "r_ain3":     g(194, 117, 90, "A"),
    "c_ain3":     g(188, 122, 0),
    # 1-Wire
    "ptc_ow":     g(180, 134, 90, "A"),
    "r_ow":       g(190, 138, 0),
    "esd_ow":     g(202, 144, 0, "A"),
    "j_ow":       g(222, 136, 0, False, "R"),
    # Ventile 24 V AC (unten links)
    "f_ac":       g(92, 118, 90, "A"),
    "r_ssr1":     g(14, 124, 90, "A"),
    "ssr1":       g(24, 124, 0, "A"),
    "tvs_ac1":    g(36, 124, 0),
    "f_ac1":      g(30, 120, 90, "A"),
    "r_ssr2":     g(14, 136, 90, "A"),
    "ssr2":       g(24, 136, 0, "A"),
    "tvs_ac2":    g(36, 136, 0),
    "f_ac2":      g(30, 132, 90, "A"),
    "r_ssr3":     g(50, 124, 90, "A"),
    "ssr3":       g(60, 124, 0, "A"),
    "tvs_ac3":    g(72, 124, 0),
    "f_ac3":      g(66, 120, 90, "A"),
    "r_ssr4":     g(50, 136, 90, "A"),
    "ssr4":       g(60, 136, 0, "A"),
    "tvs_ac4":    g(72, 136, 0),
    "f_ac4":      g(66, 132, 90, "A"),
    "j_trafo":    g(104, 112, 0, False, "R"),
    "j_ac":       g(104, 130, 0, False, "R"),
    # Zustands-LEDs (unter den Ventilen)
    "r_zled1":    g(14, 150, 90, "A"),
    "zled1":      g(20, 150, 180),
    "r_zled2":    g(31, 150, 90, "A"),
    "zled2":      g(37, 150, 180),
    "r_zled3":    g(48, 150, 90, "A"),
    "zled3":      g(54, 150, 180),
    "r_zled4":    g(65, 150, 90, "A"),
    "zled4":      g(71, 150, 180),
    "r_zled5":    g(82, 150, 90, "A"),
    "zled5":      g(88, 150, 180),
    "r_zled6":    g(99, 150, 90, "A"),
    "zled6":      g(105, 150, 180),
    "r_zled7":    g(116, 150, 90, "A"),
    "zled7":      g(122, 150, 180),
}

# ---------------------------------------------------------------------------
# Bestückungsvarianten (KiCad 10). Standard = Wetterstation; die Variante
# „Bewaesserung“ nennt nur die Abweichungen.
# ---------------------------------------------------------------------------
IRRIGATION_ONLY = [
    "buck", "c_buck_in", "c_buck_cb", "d_buck", "l_buck", "c_buck_out", "r_buck_shdn",
    "uln", "j_rel",
    *[f"{p}{i}" for i in (1, 2)
      for p in ("r_pd_out", "drv_out", "c_drv_out", "r_g_out", "r_gs_out", "q_out", "d_out", "j_out")],
    "ptc_420", "j_420", "tvs_420",
    "ptc_ow", "r_ow", "esd_ow", "j_ow",
    "f_ac", "j_trafo", "j_ac", *[f"{p}{i}" for i in range(1, 5) for p in ("r_ssr", "ssr", "tvs_ac", "f_ac")],
    *[f"{p}{i}" for i in range(1, 8) for p in ("r_zled", "zled")],
]
# Bei der Bewässerung weggelassen: Brücke statt Buck, Windmesser, Windkopf.
# J9 (GNSS) bleibt bestückt: bei der Bewässerung Anschluss der Ventilerweiterung
# (I²C auf GPIO17 = SDA, GPIO16 = SCL, +5 V über PTC), siehe build_ventilerweiterung.
# Regenwippe, SMT50, BMP390 und Sensorkopf können bleiben (sinnvoll fürs Gießen).
WEATHER_ONLY = [
    "r_bypass",
    "j_wind",
    "j_wk", "ptc_wk", "esd_wk", "r_sda_b", "r_scl_b",
]
VARIANT_DNP = IRRIGATION_ONLY
# Variante „Kombi“: nur zum Bestellen. Eine Bestellung bei JLCPCB bestückt je eine
# Platine für Wetterstation und Bewässerung gleich; bestückt wird alles außer dem,
# was auf der jeweils anderen Platine stören würde. Das Fehlende wird von Hand
# gelötet, entlötet wird nichts (Liste: docs/bestueckung-jlcpcb.md).
KOMBI_OFFEN = [
    "buck", "tvs_in", "r_bypass",       # U1, D1, R1: Versorgung 5 V bzw. 24 V
    "r_sda_b", "r_scl_b",               # R16, R17: würden Ventil 3/4 beim Booten ansteuern
    "r_ssr3", "r_ssr4", "r_zled4", "r_zled5",  # R27, R28, R32, R33: belasten I²C B
]
VARIANTS = {
    "Kombi": {
        **{t: {"dnp": False} for t in IRRIGATION_ONLY if t not in KOMBI_OFFEN},
        **{t: {"dnp": True} for t in KOMBI_OFFEN},
    },
    "Bewaesserung": {
        **{t: {"dnp": False} for t in IRRIGATION_ONLY},
        **{t: {"dnp": True} for t in WEATHER_ONLY},
        "f_in": {"Value": "3A"},                             # Handlötteil, 0466003.NRHF
        "tvs_in": {"Value": "SMBJ28CA", "LCSC": "C19077583"},
    },
}

MAIN_NOTES = [
    (g(4, 9)[0], g(4, 9)[1], "Versorgung 5 V DC (Hutschienen-Netzteil) -> 3,3 V", 2),
    (g(4, 31)[0], g(4, 31)[1], "Kabel vom Hutschienen-Netzteil: >= 0,75 mm², Ausgang ggf. auf 5,2-5,3 V stellen.\nTVS fängt Spitzen ab, "
                               "SS34 schützt gegen Verpolung.", 1.27),
    (g(4, 35)[0], g(4, 35)[1], "Reed-Eingänge: Windmesser und Regenwippe", 2),
    (g(4, 62)[0], g(4, 62)[1], "Bodenfeuchte SMT50 + ADC ADS1115 (I²C A, 0x48)", 2),
    (g(40, 102)[0], g(40, 102)[1],
     "SMT50: braun +V (1), gelb Feuchte (2), weiß GND (3), grün Temperatur (4).\n"
     "Feuchte = U x 50/3 %, Temperatur = (U - 0,5) x 100 °C.\n"
     "AIN2 = +5V/2, AIN3 = 4-20 mA (Bewässerung).", 1.27),
    (g(60, 35)[0], g(60, 35)[1], "ESP32-WROOM-32UE (externe Antenne) mit Programmierleiste", 2),
    (g(112, 6)[0], g(112, 6)[1], "UART2: RTK-Basis u-blox ZED-F9P (RTCM -> NTRIP)", 2),
    (g(112, 24)[0], g(112, 24)[1], "I²C A: Luftdruck BMP390 (0x76) + Sensorkopf SHT45 (0x44)", 2),
    (g(112, 55)[0], g(112, 55)[1], "I²C B: direkt zum Windkopf mit VEML7700 (0x10), Kabel bis 2-3 m", 2),
    (g(168, 4)[0], g(168, 4)[1], "Bewässerung (Variante „Bewaesserung“, bei der Wetterstation unbestückt)", 2),
    (g(168, 8)[0], g(168, 8)[1], "24 V (LOGO!Power) -> 5 V: Buck LMR16006YQ5. Wetterstation: 0-Ohm-Brücke R statt Buck.", 1.27),
    (g(168, 40)[0], g(168, 40)[1], "Relais 1-4: ULN2003A (oder TPL7407LA), COM an +24 V, J10 Pin 1/4 +24 V", 1.27),
    (g(168, 62)[0], g(168, 62)[1], "Ausgänge 24 V low-side (J11, J16), je bis 1,5 A, zusammen bis 2 A: Treiber 74AHCT1G125 an 5 V, MOSFET 60 V", 1.27),
    (g(168, 104)[0], g(168, 104)[1], "Füllstand 4-20 mA: 120 Ohm -> 0,48-2,4 V an ADS1115 AIN3", 1.27),
    (g(168, 130)[0], g(168, 130)[1], "1-Wire DS18B20: 4,7k Pull-up, J13 1 +3,3 V, 2 DQ, 3/4 GND", 1.27),
    (g(6, 112)[0], g(6, 112)[1], "Ventile 24 V AC (Bewässerung): Photorelais CPC1019N, GPIO 2/12/32/33 (32/33 = I²C B der Wetterstation)", 1.27),
    (g(6, 144)[0], g(6, 144)[1],
     "Zustands-LEDs (Bewässerung, Soll-Zustand am GPIO) für Lichtleiter im Deckel, Raster 4,5 mm: "
     "DC, AC1-AC4, Trafo (Relais 2), DC2", 1.27),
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
    (g(30, 32)[0], g(30, 32)[1], "Bestückung Klima (Standard)", 1.27),
    (g(60, 32)[0], g(60, 32)[1], "Bestückung Licht", 1.27),
    (g(14, 62)[0], g(14, 62)[1],
     "Klima: im Lamellengehäuse, abgesetzt vom Stationsgehäuse (mind. 10-20 cm).\n"
     "Licht: flach unter der klaren Kuppel auf dem Deckel.\n"
     "Unter dem SHT45 kein Kupfer außer den Pads, Platine ohne Kupferflächen.\n"
     "J1 und J2 parallel: J1 von der Hauptplatine (J6), J2 weiter zur zweiten Platine.\n"
     "Pull-ups (4,7 kΩ) auf der Hauptplatine. Kabel insgesamt bis ca. 2 m.", 1.27),
]
# Bestückungsvarianten: Standard = Klima (SHT45), „Licht“ = VEML7700
SENSORKOPF_LICHT = ["veml", "c_veml", "c_veml2"]
SENSORKOPF_VARIANTS = {
    "Licht": {
        **{t: {"dnp": False} for t in SENSORKOPF_LICHT},
        **{t: {"dnp": True} for t in ("sht", "c_sht")},
    },
}

ERWEITERUNG_LAYOUT = {
    # Bus und Versorgung (links)
    "j_bus":     g(8, 20, 0, True, "A"),
    "c_5v":      g(22, 24, 0),
    "ldo_3v3":   g(32, 20, 0, "A"),
    "c_3v3":     g(42, 24, 0),
    "esd_bus":   g(22, 42, 0, "A"),
    "r_sda_s":   g(16, 30, 0),
    "r_scl_s":   g(12, 30, 0),
    "r_sda":     g(38, 36, 0),
    "r_scl":     g(42, 36, 0),
    "exp":       g(60, 52, 0, "A"),
    "c_exp":     g(56, 36, 0),
    # Kanäle 5–8 (Mitte), je Zeile Photorelais, Sicherung, TVS, Zustands-LED
    **{k: v for i in range(1, 5) for k, v in (
        (f"r_ssr{i}", g(84, 16 + 18 * (i - 1), 90, "A")),
        (f"ssr{i}", g(96, 18 + 18 * (i - 1), 0, "A")),
        (f"f_ac{i}", g(110, 12 + 18 * (i - 1), 90, "A")),
        (f"tvs_ac{i}", g(118, 18 + 18 * (i - 1), 0)),
        (f"r_zled{i}", g(130, 16 + 18 * (i - 1), 90, "A")),
        (f"zled{i}", g(136, 22 + 18 * (i - 1), 90)),
    )},
    # AC-Anschlüsse (rechts)
    "j_trafo":   g(160, 14, 0, False, "R"),
    "f_ac":      g(150, 10, 90, "A"),
    "j_ac":      g(160, 44, 0, False, "R"),
    "hole1":     g(150, 80, 0, "R"),
    "hole2":     g(156, 80, 0, "R"),
    # Motorkugelhahn (unten)
    "f_dc":      g(14, 100, 90, "A"),
    "tvs_dc":    g(22, 104, 0),
    "d_dc":      g(30, 100, 180, "A"),
    "c_dc":      g(38, 104, 0),
    "f_ctl":     g(50, 96, 90, "A"),
    "r_ssr5":    g(48, 106, 90, "A"),
    "ssr5":      g(60, 108, 0, "A"),
    "tvs_ctl":   g(74, 104, 0),
    "r_pd_ctl":  g(82, 114, 0),
    **{k: v for i, n in enumerate(("zu", "auf")) for k, v in (
        (f"r_{n}_hi", g(94, 98 + 20 * i, 90, "A")),
        (f"r_{n}_lo", g(102, 102 + 20 * i, 0)),
        (f"c_{n}", g(108, 102 + 20 * i, 0)),
        (f"tvs_{n}", g(114, 102 + 20 * i, 0)),
        (f"r_led_{n}", g(126, 98 + 20 * i, 90, "A")),
        (f"led_{n}", g(132, 103 + 20 * i, 90)),
    )},
    "j_kh":      g(152, 106, 0, False, "R"),
    "j_24":      g(6, 100, 0, True, "A"),
    "j_bus2":    g(8, 46, 0, True, "A"),
    "jp_a0":     g(60, 26, 0, "A"),
    "jp_a1":     g(60, 34, 0, "A"),
    "hole3":     g(162, 80, 0, "R"),
    "hole4":     g(168, 80, 0, "R"),
}
ERWEITERUNG_NOTES = [
    (g(4, 8)[0], g(4, 8)[1], "Ventilerweiterung: 4 Ventile 24 V AC und 1 Motorkugelhahn 24 V DC über I²C (Bewässerung)", 2),
    (g(4, 70)[0], g(4, 70)[1],
     "J1 1:1 an J9 der Hauptplatine (Micro-Fit 2x3): 1 +5 V, 2 SDA (GPIO17), 4 GND, 5 SCL (GPIO16), 3/6 frei.\n"
     "J6 schleift den Bus durch. JP1/JP2: Adresse 0x20 (Auslieferung) bis 0x23 für weitere Platinen.\n"
     "Eigener 3,3-V-Regler: J9 führt nur +5 V. TCA9554 (ESPHome pca9554),\n"
     "Ausgang low = Ventil an; ohne I²C oder nach dem Einschalten alle Ventile aus.\n"
     "J3 Trafo 1x3 (1 Phase, 3 Rückleiter), J2 Ventile 2x4 (Ventil 5-8 an 1-4, Rückleiter 5-8).", 1.27),
    (g(4, 90)[0], g(4, 90)[1], "Motorkugelhahn 24 V DC (FSA BM-1-24LM5FS-2W)", 2),
    (g(4, 126)[0], g(4, 126)[1],
     "J5: 24 V DC vom Netzteil (1 +24 V, 2 GND) wie J1 der Hauptplatine.\n"
     "J4: 1 Meldung zu (M12 Pin 4), 2 Meldung auf (Pin 5), 3 +24 V (Pin 1), 4 GND (Pin 3),\n"
     "5 Steuersignal (Pin 2), 6 frei. P4 low = Steuersignal +24 V = auf.\n"
     "Endlagen 24 V über 10k/1,8k an P5 (zu) und P6 (auf), high = Endlage erreicht.", 1.27),
]

BOARDS = [
    # (Projektname, Aufbau, Layout, Hinweise, Titel, Papier)
    ("wetterstation", build_main, MAIN_LAYOUT, MAIN_NOTES,
     "Wetterstation / Gartenbewässerung – Hauptplatine", "A2"),
    ("windkopf", build_windkopf, WINDKOPF_LAYOUT, WINDKOPF_NOTES, "Wetterstation – Windkopf", "A4"),
    ("sensorkopf", build_sensorkopf, SENSORKOPF_LAYOUT, SENSORKOPF_NOTES,
     "Wetterstation – Sensorkopf", "A4"),
    ("ventilerweiterung", build_ventilerweiterung, ERWEITERUNG_LAYOUT, ERWEITERUNG_NOTES,
     "Gartenbewässerung – Ventilerweiterung (4 × 24 V AC, Kugelhahn)", "A2"),
]

# Platinen mit Bestückungsvarianten (KiCad 10)
BOARD_VARIANTS = {
    "wetterstation": {"dnp": VARIANT_DNP, "variants": VARIANTS},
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
