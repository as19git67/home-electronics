"""
wetterstation – ESP32-Wetterstation mit ESPHome (SKiDL)
=======================================================

Drei Platinen, alle aus diesem Skript:

1. Hauptplatine (kicad/wetterstation.*) im Außengehäuse am Mast
   - ESP32-WROOM-32E direkt aufgelötet, eigener 3,3-V-LDO, Programmierleiste
   - Versorgung 9–24 V DC über Kabel: Sicherung, TVS, Verpolschutz,
     Schaltregler RECOM R-78E5.0-1.0 auf 5 V
   - zwei Reed-Eingänge (Windmesser, Regenwippe): Pull-up, RC-Entprellung,
     Schmitt-Trigger 74LVC2G17, ESD-Schutz
   - I²C-Bus A (kurz): Luftdruck BMP280 auf der Platine, Anschluss für den
     abgesetzten Sensorkopf (SHT45 im Strahlungsschutz)
   - I²C-Bus B (lang): PCA9615 (differentielles I²C) zum Windkopf
   - 16-bit-ADC ADS1115 für den Bodenfeuchtesensor SMT50 (Feuchte und
     Temperatur, je 0–3 V), Versorgungsspannung und einen Reserveeingang
2. Windkopf (kicad/windkopf.*) im Gehäuse des Windmessers
   - PCA9615 (Gegenstelle), 3,3-V-LDO, Helligkeitssensor VEML7700
   - Reed-Kontakt des Windrads wird nur durchgereicht
3. Sensorkopf (kicad/sensorkopf.*) im Strahlungsschutz
   - SHT45 (Temperatur/Feuchte), abgesetzt vom Gehäuse

GPIO-Belegung:
    I²C A (BMP280, ADS1115, Sensorkopf)  GPIO21 (SDA), GPIO22 (SCL)
    I²C B (PCA9615 -> Windkopf)          GPIO32 (SDA), GPIO33 (SCL), GPIO26 (EN)
    Windmesser (Reed)                    GPIO34
    Regenwippe (Reed)                    GPIO35
    Status-LED                           GPIO4
    Reserve (digital, an J7)             GPIO27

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


# ---------------------------------------------------------------------------
# Hauptplatine
# ---------------------------------------------------------------------------
def power_input(vin, v5, v3v3, gnd):
    """
    9–24 V DC über das Kabel vom Steckernetzteil im Haus.
    Sicherung -> TVS (fängt Spitzen vom langen Kabel ab) -> Schottky gegen
    Verpolung -> RECOM R-78E5.0-1.0 (Schaltregler 5 V / 1 A, 7–28 V, kein
    Kühlkörper) -> AP7361C-33E (3,3 V / 1 A für die WLAN-Stromspitzen).
    """
    j = terminal("j_dc", 2, "9-24V DC")
    v_raw, v_fused = Net("VIN_RAW"), Net("VIN_FUSED")
    v_raw.drive = POWER
    j[1] += v_raw
    j[2] += gnd
    fuse = Part("Device", "Fuse", tag="f_in", value="1A", footprint=FP_1206_FUSE)
    fuse[1, 2] += v_raw, v_fused
    tvs = Part("Device", "D_TVS", tag="tvs_in", value="SMBJ24CA",
               footprint="Diode_SMD:D_SMB")
    tvs[1, 2] += v_fused, gnd
    d = Part("Diode", "SS34", tag="d_rev", value="SS34", footprint="Diode_SMD:D_SMA")
    d["A"] += v_fused
    d["K"] += vin

    c_in = cap("c_vin", "10uF 50V", FP_C1210)
    c_in[1, 2] += vin, gnd
    c_in_hf = cap("c_vin_hf", "100nF")
    c_in_hf[1, 2] += vin, gnd
    buck = Part("Converter_DCDC", "R-78E5.0-1.0", tag="buck", value="R-78E5.0-1.0")
    buck["IN"] += vin
    buck["GND"] += gnd
    buck["OUT"] += v5
    c5 = cap("c_5v", "22uF", FP_C0805)
    c5[1, 2] += v5, gnd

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
    ESP32-WROOM-32E wie beim Badheizkörper: EN 10k + 1 µF, IO0 10k Pull-up,
    Programmierleiste 1:1 zum Waveshare-FT232-Modul, Zusatzanschluss
    5 V / frei / GND / IO0 zum Flashen ohne Netzteil. Strapping-Pins
    IO2, IO5, IO12, IO15 bleiben frei. Antenne an die Platinenkante.
    gpio: dict ESP-Pinname -> Netz
    """
    esp = ESP32_WROOM(tag="esp", value="ESP32-WROOM-32E-N4")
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
    c_bulk = cap("c_esp_bulk", "10uF", FP_C0805)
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


def status_led(gpio, gnd):
    """Grüne LED an GPIO4 (high = an), ca. 1 mA – reicht im Gehäuse zur Kontrolle."""
    r = resistor("r_led", "1k")
    led = Part("Device", "LED", tag="led", value="grün",
               footprint="LED_SMD:LED_0603_1608Metric")
    gpio & r & led["A K"] & gnd
    r[2].net.name = "LED_A"


def reed_inputs(v3v3, gnd, wind_line, out_wind, out_rain):
    """
    Reed-Kontakte schalten nach GND. Je Eingang:
      10k Pull-up an der Leitung (Kontaktstrom ~0,3 mA), 1k in Reihe,
      100 nF nach GND -> Anstieg ~1,1 ms, Abfall ~0,1 ms. Prellen (< 1 ms)
      wird geschluckt; Windrad bis > 100 Hz (bei 2,4 km/h je Hz > 240 km/h).
      74LVC2G17 macht daraus saubere Flanken für den Pulszähler (PCNT).
      PRTR5V0U2X klemmt Störungen vom Kabel auf 3,3 V/GND.
    Der Windmesser kommt über das Windkopf-Kabel (wind_line), die
    Regenwippe über eine eigene Klemme.
    """
    j = terminal("j_rain", 2, "Regenwippe")
    rain_line = Net("RAIN_REED")
    j[1, 2] += rain_line, gnd
    esd("esd_reed", wind_line, rain_line, v3v3, gnd)

    u = LVC2G17(tag="schmitt", value="74LVC2G17")
    u["VCC"] += v3v3
    u["GND"] += gnd
    c_u = cap("c_schmitt", "100nF")
    c_u[1, 2] += v3v3, gnd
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


def i2c_local(v3v3, gnd, sda, scl):
    """
    I²C-Bus A (100 kHz): BMP280 und ADS1115 auf der Platine, Sensorkopf über
    ein kurzes Kabel (bis ca. 2 m, 4 Adern). 4,7k Pull-ups, ESD an der Klemme.
    """
    for tag, net in (("r_sda_a", sda), ("r_scl_a", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += v3v3, net

    # Luftdruck: im Gehäuse unkritisch (Druck hängt nicht von der Gehäusewärme ab),
    # Gehäuse braucht aber einen Druckausgleich (Membranventil).
    bmp = Part("Sensor_Pressure", "BMP280", tag="bmp", value="BMP280")
    bmp["VDD"] += v3v3
    bmp["VDDIO"] += v3v3
    bmp["CSB"] += v3v3          # CSB high = I²C
    bmp["SDO"] += gnd           # Adresse 0x76
    for gp in bmp["GND"]:
        gp += gnd
    bmp["SDI"] += sda
    bmp["SCK"] += scl
    c = cap("c_bmp", "100nF")
    c[1, 2] += v3v3, gnd

    j = terminal("j_th", 4, "Sensorkopf")
    j[1, 2, 3, 4] += v3v3, sda, scl, gnd
    esd("esd_th", sda, scl, v3v3, gnd)


def adc_smt50(v5, v3v3, vin, gnd, sda, scl, aux_io):
    """
    TRUEBNER SMT50: Versorgung 3,3–30 V (~3 mA), Ausgänge 0–3 V,
    Ausgangswiderstand 10 kΩ, nach 300 ms stabil.
      Feuchte  VWC [%] = U × 50 / 3      Temperatur T [°C] = (U − 0,5) × 100
    Aderfarben: braun +V, weiß GND, grün Temperatur, gelb Feuchte.
    ADS1115 (16 bit, ±4,096 V, Eingangswiderstand MΩ) belastet die 10-kΩ-
    Ausgänge nicht – der ESP32-ADC wäre dafür zu ungenau.
      AIN0 SMT50 Feuchte, AIN1 SMT50 Temperatur,
      AIN2 Versorgung (100k/10k: 24 V -> 2,18 V), AIN3 Reserve an J7
    Eingänge: ESD-Klemme, 1k + 100 nF (Tiefpass, begrenzt den Strom in die
    Schutzdioden).
    """
    smt_v = Net("SMT50_V")
    ptc = Part("Device", "Polyfuse", tag="ptc_smt", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v5, smt_v
    j = terminal("j_smt", 4, "SMT50")
    moist, temp = Net("SMT50_FEUCHTE"), Net("SMT50_TEMP")
    j[1, 2, 3, 4] += smt_v, gnd, temp, moist      # braun, weiß, grün, gelb
    esd("esd_smt", moist, temp, v3v3, gnd)

    ads = Part("Analog_ADC", "ADS1115IDGS", tag="ads", value="ADS1115")
    ads["VDD"] += v3v3
    ads["GND"] += gnd
    ads["ADDR"] += gnd            # Adresse 0x48
    ads["SDA"] += sda
    ads["SCL"] += scl
    ads[2] += NC  # noqa: F821   ALERT/RDY
    c = cap("c_ads", "100nF")
    c[1, 2] += v3v3, gnd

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

    r1 = resistor("r_vmon_hi", "100k")
    r2 = resistor("r_vmon_lo", "10k")
    r1[1, 2] += vin, ain[2]
    r2[1, 2] += ain[2], gnd
    c_vm = cap("c_vmon", "100nF")
    c_vm[1, 2] += ain[2], gnd

    # Reserve: z. B. Windfahne (Widerstandsteiler) oder ein weiterer Kontakt
    j5 = terminal("j_aux", 4, "Reserve")
    aux_an, aux_dig = Net("AUX_ANALOG"), Net("AUX_DIGITAL")
    j5[1, 2, 3, 4] += v3v3, aux_an, aux_dig, gnd
    esd("esd_aux", aux_an, aux_dig, v3v3, gnd)
    rc("ain3", aux_an, ain[3])
    r_io = resistor("r_aux_io", "1k")
    r_io[1, 2] += aux_dig, aux_io


def dbus_end(prefix, vdd_a, vdd_b, gnd, sda, scl, en, dsda_p, dsda_m, dscl_p, dscl_m):
    """
    NXP PCA9615 (differentielles I²C) an einem Kabelende:
    - VDD(A) = I²C-Seite (3,3 V), VDD(B) = Leitungsseite (5 V, laut Datenblatt am besten)
    - je Paar Bias/Abschluss wie im Datenblatt (R1–R2–R1) an BEIDEN Enden:
      P über 390 Ω nach VDD(B), M über 390 Ω nach GND, 100 Ω zwischen P und M
      (gleiche Werte wie die SparkFun-QwiicBus-Platinen)
    - Kabel: verdrillte Paare (Netzwerkkabel), Datenblatt: 3 m bei 1 MHz,
      länger bei kleinerem Takt (hier 50–100 kHz)
    """
    u = Part("Interface", "PCA9615DP", tag=f"{prefix}_pca", value="PCA9615DP")
    u[1] += vdd_a
    u[2] += sda
    u[3] += en
    u[4] += scl
    u[5] += gnd
    u[6] += dscl_m
    u[7] += dscl_p
    u[8] += dsda_p
    u[9] += dsda_m
    u[10] += vdd_b
    for side, vdd in (("a", vdd_a), ("b", vdd_b)):
        c1 = cap(f"{prefix}_c_{side}", "100nF")
        c1[1, 2] += vdd, gnd
        c2 = cap(f"{prefix}_c_{side}2", "1uF")
        c2[1, 2] += vdd, gnd
    for pair, p, m in (("scl", dscl_p, dscl_m), ("sda", dsda_p, dsda_m)):
        rp = resistor(f"{prefix}_r_{pair}_p", "390R")
        rp[1, 2] += vdd_b, p
        rt = resistor(f"{prefix}_r_{pair}_t", "100R")
        rt[1, 2] += p, m
        rm = resistor(f"{prefix}_r_{pair}_m", "390R")
        rm[1, 2] += m, gnd
    for tag, net in ((f"{prefix}_r_sda", sda), (f"{prefix}_r_scl", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += vdd_a, net
    return u


def windkopf_link(v5, v3v3, gnd, sda, scl, en, wind_line):
    """
    I²C-Bus B über PCA9615 zum Windkopf, Klemme J8 für ein Netzwerkkabel:
      1/2 DSCL+/−  3/4 DSDA+/−  5/6 +5 V/GND  7/8 GND/Reed Windrad
    +5 V zum Windkopf über PTC (Kurzschluss im Kabel legt die Station nicht lahm).
    EN an GPIO26: Bus B lässt sich abschalten/neu starten, ohne Bus A zu stören.
    """
    dsda_p, dsda_m = Net("DSDA_P"), Net("DSDA_M")
    dscl_p, dscl_m = Net("DSCL_P"), Net("DSCL_M")
    dbus_end("wk", v3v3, v5, gnd, sda, scl, en, dsda_p, dsda_m, dscl_p, dscl_m)
    r_en = resistor("r_en_b", "10k")
    r_en[1, 2] += v3v3, en

    v5_wk = Net("+5V_WK")
    ptc = Part("Device", "Polyfuse", tag="ptc_wk", value="PTC 100mA", footprint=FP_1206_FUSE)
    ptc[1, 2] += v5, v5_wk
    j = terminal("j_wk", 8, "Windkopf")
    j[1, 2, 3, 4] += dscl_p, dscl_m, dsda_p, dsda_m
    j[5, 6, 7, 8] += v5_wk, gnd, gnd, wind_line


def mounting_holes():
    for i in range(1, 5):
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="Befestigung",
             footprint="MountingHole:MountingHole_3.2mm_M3")


def build_main():
    gnd = Net("GND")
    v5 = Net("+5V")
    v3v3 = Net("+3V3")
    vin = Net("VIN")
    for n in (gnd, v5, v3v3, vin):
        n.drive = POWER
    sda_a, scl_a = Net("IO21_SDA_A"), Net("IO22_SCL_A")
    sda_b, scl_b, en_b = Net("IO32_SDA_B"), Net("IO33_SCL_B"), Net("IO26_EN_B")
    wind, rain = Net("IO34_WIND"), Net("IO35_RAIN")
    led, aux = Net("IO4_LED"), Net("IO27_AUX")
    wind_line = Net("WIND_REED")

    power_input(vin, v5, v3v3, gnd)
    esp32_module(v5, v3v3, gnd, {
        "IO21": sda_a, "IO22": scl_a, "IO32": sda_b, "IO33": scl_b, "IO26": en_b,
        "IO34": wind, "IO35": rain, "IO4": led, "IO27": aux,
    })
    status_led(led, gnd)
    reed_inputs(v3v3, gnd, wind_line, wind, rain)
    i2c_local(v3v3, gnd, sda_a, scl_a)
    adc_smt50(v5, v3v3, vin, gnd, sda_a, scl_a, aux)
    windkopf_link(v5, v3v3, gnd, sda_b, scl_b, en_b, wind_line)
    mounting_holes()
    assign_lcsc()


# ---------------------------------------------------------------------------
# Windkopf
# ---------------------------------------------------------------------------
def build_windkopf():
    """
    Kleine Platine im Gehäuse des Windmessers: PCA9615-Gegenstelle,
    AP2112K-3.3 aus den 5 V vom Kabel, VEML7700 (Lichtfenster nach oben,
    unter einer klaren, UV-beständigen Abdeckung). Der Reed-Kontakt des
    Windrads wird an Klemme J2 angeschlossen und nur ans Kabel durchgereicht.
    """
    gnd = Net("GND")
    v5 = Net("+5V")
    v3v3 = Net("+3V3")
    for n in (gnd, v5, v3v3):
        n.drive = POWER
    sda, scl = Net("SDA"), Net("SCL")
    dsda_p, dsda_m = Net("DSDA_P"), Net("DSDA_M")
    dscl_p, dscl_m = Net("DSCL_P"), Net("DSCL_M")
    wind = Net("WIND_REED")

    j = terminal("j_kabel", 8, "zur Station")
    j[1, 2, 3, 4] += dscl_p, dscl_m, dsda_p, dsda_m
    j[5, 6, 7, 8] += v5, gnd, gnd, wind
    jr = terminal("j_reed", 2, "Reed Windrad")
    jr[1, 2] += wind, gnd

    ldo = Part("Regulator_Linear", "AP2112K-3.3", footprint="Package_TO_SOT_SMD:SOT-23-5",
               tag="ldo", value="AP2112K-3.3")
    ldo["VIN"] += v5
    ldo["EN"] += v5
    ldo["GND"] += gnd
    ldo["NC"] += NC  # noqa: F821
    ldo["VOUT"] += v3v3
    c_i = cap("c_ldo_in", "1uF")
    c_i[1, 2] += v5, gnd
    c_o = cap("c_ldo_out", "1uF")
    c_o[1, 2] += v3v3, gnd

    # EN direkt an VDD(A): die Gegenstelle ist immer aktiv
    dbus_end("wk", v3v3, v5, gnd, sda, scl, v3v3, dsda_p, dsda_m, dscl_p, dscl_m)

    u = VEML7700(tag="veml", value="VEML7700-TT")
    u["VDD"] += v3v3
    u["GND"] += gnd
    u["SDA"] += sda
    u["SCL"] += scl
    c = cap("c_veml", "100nF")
    c[1, 2] += v3v3, gnd
    assign_lcsc()


# ---------------------------------------------------------------------------
# Sensorkopf
# ---------------------------------------------------------------------------
def build_sensorkopf():
    """
    SHT45-AD1F auf einer kleinen Platine im Strahlungsschutz (Lamellenhütte),
    mindestens 10–20 cm unter/neben dem Stationsgehäuse. Unter dem Sensor kein
    Kupfer außer den Pads, Platine schmal und ohne Kupferflächen, damit kaum
    Wärme vom Kabel zum Sensor kommt. Pull-ups sitzen auf der Hauptplatine.
    """
    gnd = Net("GND")
    v3v3 = Net("+3V3")
    for n in (gnd, v3v3):
        n.drive = POWER
    sda, scl = Net("SDA"), Net("SCL")
    j = solder_pads("j_kabel", 4, "zur Station")
    j[1, 2, 3, 4] += v3v3, sda, scl, gnd
    sht = Part("Sensor_Humidity", "SHT4x", tag="sht", value="SHT45-AD1F")
    sht["VDD"] += v3v3
    sht["VSS"] += gnd
    sht["SDA"] += sda
    sht["SCL"] += scl
    c = cap("c_sht", "100nF")
    c[1, 2] += v3v3, gnd


# ---------------------------------------------------------------------------
# LCSC-Teilenummern (JLCPCB), nur sicher zugeordnete; Rest siehe README
# ---------------------------------------------------------------------------
_SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
LCSC = {
    ("100R", FP_R0603): "C22775",
    ("390R", FP_R0603): "C23151",
    ("1k", FP_R0603): "C21190",
    ("4k7", FP_R0603): "C23162",
    ("10k", FP_R0603): "C25804",
    ("100k", FP_R0603): "C25803",
    ("100nF", FP_C0603): "C14663",
    ("1uF", FP_C0603): "C15849",
    ("10uF", FP_C0805): "C15850",
    ("22uF", FP_C0805): "C45783",
    ("AP7361C-33E", "Package_TO_SOT_SMD:SOT-223-3_TabPin2"): "C500795",
    ("AP2112K-3.3", _SOT23_5): "C51118",
    ("ESP32-WROOM-32E-N4", "esp-hardware:ESP32-WROOM-32E_Antenne_kompakt"): "C701341",
    ("SS34", "Diode_SMD:D_SMA"): "C8678",
    ("ADS1115", "Package_SO:TSSOP-10_3x3mm_P0.5mm"): "C37593",
    ("PRTR5V0U2X", "Package_TO_SOT_SMD:SOT-143"): "C12333",
    ("BMP280", "Package_LGA:Bosch_LGA-8_2x2.5mm_P0.65mm_ClockwisePinNumbering"): "C83291",
}


def assign_lcsc():
    import builtins
    for part in builtins.default_circuit.parts:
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
    "c_vin":     g(40, 21, 0),
    "c_vin_hf":  g(46, 21, 0),
    "buck":      g(54, 18, 0, "A"),
    "c_5v":      g(62, 21, 0),
    "ldo_3v3":   g(76, 18, 0, "A"),
    "c_ldo_in":  g(67, 21, 0),
    "c_ldo_out": g(86, 21, 0),
    "hole1":     g(96, 16, 0, "R"),
    "hole2":     g(101, 16, 0, "R"),
    "hole3":     g(106, 16, 0, "R"),
    "hole4":     g(111, 16, 0, "R"),
    # Reed-Eingänge (links Mitte)
    "j_rain":     g(8, 46, 0, True, "A"),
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
    "j_aux":      g(8, 94, 0, True, "A"),
    "esd_aux":    g(16, 103, 0, "A"),
    "r_ain3":     g(31, 94, 90, "A"),
    "c_ain3":     g(37, 98, 0),
    "r_aux_io":   g(31, 90, 90, "A"),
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
    # I²C A: BMP280 + Sensorkopf (rechts oben)
    "r_sda_a":    g(116, 30, 0),
    "r_scl_a":    g(120, 30, 0),
    "bmp":        g(132, 34, 0, "A"),
    "c_bmp":      g(142, 34, 0),
    "j_th":       g(156, 32, 0, False, "R"),
    "esd_th":     g(150, 44, 0, "A"),
    # I²C B: PCA9615 -> Windkopf (rechts unten)
    "wk_r_sda":   g(116, 62, 0),
    "wk_r_scl":   g(120, 62, 0),
    "r_en_b":     g(124, 62, 0),
    "wk_pca":     g(134, 72, 0, "A"),
    "wk_c_a":     g(118, 84, 0),
    "wk_c_a2":    g(122, 84, 0),
    "wk_c_b":     g(126, 84, 0),
    "wk_c_b2":    g(130, 84, 0),
    "wk_r_scl_p": g(144, 60, 0),
    "wk_r_scl_t": g(144, 73, 0),
    "wk_r_scl_m": g(144, 86, 0),
    "wk_r_sda_p": g(150, 60, 0),
    "wk_r_sda_t": g(150, 73, 0),
    "wk_r_sda_m": g(150, 86, 0),
    "ptc_wk":     g(140, 96, 90, "A"),
    "j_wk":       g(158, 74, 0, False, "R"),
}

MAIN_NOTES = [
    (g(4, 9)[0], g(4, 9)[1], "Versorgung 9-24 V DC -> 5 V -> 3,3 V", 2),
    (g(4, 31)[0], g(4, 31)[1], "Kabel vom Steckernetzteil im Haus. TVS fängt Spitzen vom Kabel ab,\n"
                               "SS34 schützt gegen Verpolung, R-78E: Schaltregler 7-28 V -> 5 V / 1 A.", 1.27),
    (g(4, 35)[0], g(4, 35)[1], "Reed-Eingänge: Windmesser (über Windkopf-Kabel) und Regenwippe", 2),
    (g(4, 62)[0], g(4, 62)[1], "Bodenfeuchte SMT50 + ADC ADS1115 (I²C A, 0x48)", 2),
    (g(40, 102)[0], g(40, 102)[1],
     "SMT50: braun +V, weiß GND, grün Temperatur, gelb Feuchte (je 0-3 V, Ri 10 kΩ).\n"
     "Feuchte = U x 50/3 %, Temperatur = (U - 0,5) x 100 °C.\n"
     "AIN2 = VIN/11, AIN3 = Reserve (J7).", 1.27),
    (g(60, 35)[0], g(60, 35)[1], "ESP32-WROOM-32E mit Programmierleiste", 2),
    (g(112, 24)[0], g(112, 24)[1], "I²C A: Luftdruck BMP280 (0x76) + Sensorkopf SHT45 (0x44)", 2),
    (g(112, 55)[0], g(112, 55)[1], "I²C B: PCA9615 (differentiell) -> Windkopf mit VEML7700", 2),
    (g(112, 103)[0], g(112, 103)[1],
     "Kabel: Netzwerkkabel, Paare 1/2 DSCL, 3/4 DSDA, 5/6 +5 V/GND, 7/8 GND/Reed.\n"
     "Abschluss 390/100/390 Ω an beiden Enden. Bus B mit 50-100 kHz betreiben.", 1.27),
]

WINDKOPF_LAYOUT = {
    "j_kabel":    g(10, 34, 0, True, "A"),
    "j_reed":     g(10, 56, 0, True, "A"),
    "ldo":        g(30, 18, 0, "A"),
    "c_ldo_in":   g(22, 22, 0),
    "c_ldo_out":  g(38, 22, 0),
    "wk_pca":     g(50, 42, 0, "A"),
    "wk_c_a":     g(38, 60, 0),
    "wk_c_a2":    g(42, 60, 0),
    "wk_c_b":     g(56, 60, 0),
    "wk_c_b2":    g(60, 60, 0),
    "wk_r_scl_p": g(24, 28, 0),
    "wk_r_scl_t": g(24, 42, 0),
    "wk_r_scl_m": g(24, 56, 0),
    "wk_r_sda_p": g(30, 28, 0),
    "wk_r_sda_t": g(30, 42, 0),
    "wk_r_sda_m": g(30, 56, 0),
    "wk_r_sda":   g(64, 32, 0),
    "wk_r_scl":   g(68, 32, 0),
    "veml":       g(80, 42, 0, "A"),
    "c_veml":     g(92, 42, 0),
}
WINDKOPF_NOTES = [
    (g(6, 12)[0], g(6, 12)[1], "Windkopf – PCA9615-Gegenstelle + VEML7700 im Gehäuse des Windmessers", 2),
    (g(6, 66)[0], g(6, 66)[1],
     "Klemme J1 1:1 wie J8 auf der Hauptplatine (Netzwerkkabel, verdrillte Paare).\n"
     "Reed-Kontakt des Windrads an J2, wird nur ans Kabel durchgereicht.\n"
     "VEML7700: Lichtfenster nach oben unter eine klare, UV-beständige Abdeckung.", 1.27),
]

SENSORKOPF_LAYOUT = {
    "j_kabel": g(30, 40, 0, True, "A"),
    "sht":     g(50, 40, 0, "A"),
    "c_sht":   g(40, 40, 0),
}
SENSORKOPF_NOTES = [
    (g(20, 26)[0], g(20, 26)[1], "Sensorkopf – SHT45 im Strahlungsschutz", 2),
    (g(20, 52)[0], g(20, 52)[1],
     "Abgesetzt vom Stationsgehäuse (mind. 10-20 cm), in einer belüfteten Lamellenhütte.\n"
     "Unter dem Sensor kein Kupfer außer den Pads, Platine ohne Kupferflächen.\n"
     "Pull-ups (4,7 kΩ) auf der Hauptplatine. Kabel bis ca. 2 m.", 1.27),
]

BOARDS = [
    # (Projektname, Aufbau, Layout, Hinweise, Titel, Papier)
    ("wetterstation", build_main, MAIN_LAYOUT, MAIN_NOTES, "Wetterstation – Hauptplatine", "A3"),
    ("windkopf", build_windkopf, WINDKOPF_LAYOUT, WINDKOPF_NOTES, "Wetterstation – Windkopf", "A4"),
    ("sensorkopf", build_sensorkopf, SENSORKOPF_LAYOUT, SENSORKOPF_NOTES,
     "Wetterstation – Sensorkopf", "A4"),
]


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
                        label_nets={"VIN"})
        print(f"Schaltplan: kicad/{project}.kicad_sch")
        result = verify_with_kicad(builtins.default_circuit, sch)
        if result is None:
            print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden)")
        elif result:
            print(f"Gegenprobe mit KiCad: {project} stimmt")
        else:
            raise SystemExit(f"FEHLER: {project} – Schaltplan weicht von der Schaltung ab!")
