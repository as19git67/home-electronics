"""
badheizkörper-ir – IR-Steuerung für den Badheizkörper (SKiDL)
=============================================================

- ESP32-WROOM-32E direkt aufgelötet, eigener 3,3-V-LDO, Programmierleiste
- zwei IR-Sendedioden (THT) in Reihe, MOSFET-Treiber (SMD)
- Feuchte/Temperatur Sensirion SHT41 (I²C) auf einer Platinenzunge außen
- beleuchteter Taster C&K EITS (LED gelb/grün) auf einer senkrecht eingelöteten
  Tasterplatine, direkt unter dem Netzteil durch den Deckel (Netzstecker oben)
- EnOcean TCM 310 (868 MHz) an UART2
- 230 V AC -> 5 V DC per RECOM RAC05-05SK (5 W / 1 A, verstärkte Isolierung)
- Gehäuse BOPLA SE 420 EU, Netzstecker oben

GPIO-Belegung (wie beim bisherigen D1 mini, ESPHome-Konfiguration bleibt gleich):
    IR-LEDs    GPIO22
    I²C SHT41  GPIO21 (SDA), GPIO23 (SCL)
    LED grün   GPIO18   (zweifarbige LED antiparallel,
    LED rot    GPIO27    GPIO18 und GPIO27 als H-Brücke)
    Taster     GPIO19
    TCM 310    GPIO16 (RX2), GPIO17 (TX2), GPIO26 (Reset)

Aufruf:
    uv run badheizkoerper_ir.py
        -> ERC und einblättriger KiCad-Schaltplan kicad/badheizkoerper-ir.kicad_sch
        -> Tasterplatine: kicad/tasterplatine.kicad_sch und fertig geroutete .kicad_pcb

Der Schaltplan wird aus diesem Code erzeugt und ist Dokumentation:
nicht in KiCad editieren, sondern hier ändern und neu erzeugen.
"""

import os
import sys
from pathlib import Path

# Gemeinsame Werkzeuge (kicad_schematic.py) liegen in tools/ im Wurzelverzeichnis
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

# ---------------------------------------------------------------------------
# KiCad-Bibliotheken finden (macOS-Standardinstallation als Fallback)
# ---------------------------------------------------------------------------
_MAC_KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
if "KICAD_SYMBOL_DIR" not in os.environ and (_MAC_KICAD / "symbols").exists():
    os.environ["KICAD_SYMBOL_DIR"] = str(_MAC_KICAD / "symbols")
# Alle Versionsvarianten setzen, sonst warnt SKiDL für jede fehlende
for _v in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD8_SYMBOL_DIR",
           "KICAD7_SYMBOL_DIR", "KICAD6_SYMBOL_DIR"):
    if "KICAD_SYMBOL_DIR" in os.environ:
        os.environ.setdefault(_v, os.environ["KICAD_SYMBOL_DIR"])

from skidl import (  # noqa: E402  (Import nach Umgebungs-Setup)
    ERC,
    POWER,
    SKIDL,
    TEMPLATE,
    Net,
    Part,
    Pin,
)

# ---------------------------------------------------------------------------
# Bauteil-Vorlagen: Symbol + Footprint (alle aus den KiCad-Standardbibliotheken)
# ---------------------------------------------------------------------------
FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"

R = Part("Device", "R", dest=TEMPLATE, footprint=FP_R0603)
C = Part("Device", "C", dest=TEMPLATE, footprint=FP_C0603)
LED = Part("Device", "LED", dest=TEMPLATE)


def resistor(tag, value, footprint=FP_R0603):
    return R(value=value, footprint=footprint, tag=tag)


# ---------------------------------------------------------------------------
# Funktionsblöcke (bewusst keine @subcircuit -> ein einziges Schaltplanblatt)
# ---------------------------------------------------------------------------
def mains_psu(v5, gnd):
    """
    !!! NETZSPANNUNG !!!
    Eurostecker = Schutzklasse II -> verstärkte Isolierung zwischen
    Primär- und Sekundärseite: Kriechstrecke >= 6 mm (besser 8 mm),
    Frässchlitz unter dem Modul, keine Sekundär-Kupferflächen in der
    Primärzone.
    """
    mains = Part(
        "Connector", "Screw_Terminal_01x02", tag="mains_in",
        value="230 V AC",
        footprint="esp-hardware:Netz_Litze_Zugentlastung",
    )
    # SMD-Sicherung 250 VAC (Littelfuse 0443001.DR) ganz oben über dem Netzteil.
    # Schützt die Leiterbahnen vor dem Modul. Ein Varistor entfällt: RAC05-K ist
    # laut Datenblatt ohne externe Bauteile EMV-konform (Surge L-N 1 kV) und hat
    # eine interne Sicherung T1A.
    fuse = Part(
        "Device", "Fuse", tag="fuse", value="T1A 250VAC",
        footprint="esp-hardware:Fuse_Littelfuse_443",
    )
    # RECOM RAC05-05SK (RAC05-K): 5 V / 1 A, 85-264 VAC, 25,4 x 25,4 x 16,5 mm,
    # Schutzklasse II, verstärkte Isolierung, interne Sicherung T1A.
    # Pins 1=AC(L), 2=AC(N), 3=NC, 4=-Vout, 5=+Vout.
    acdc = Part("Converter_ACDC", "RAC05-05SK", tag="acdc", value="RAC05-05SK",
                footprint="Converter_ACDC:Converter_ACDC_RECOM_RAC05-xxSK_THT")

    line_f = Net("AC_L_FUSED")
    neutral = Net("AC_N")
    line_f.drive = POWER   # Netzspannung speist das Modul
    neutral.drive = POWER

    mains[1] & fuse & line_f
    mains[1].net.name = "AC_L"
    # Netznamen /AC_* im Layout -> DRC-Regel 8 mm Abstand zur Kleinspannung
    for n in (mains[1].net, line_f, neutral):
        n.stub = True
    mains[2] += neutral
    line_f += acdc[1]                  # Pin 1 = L
    neutral += acdc[2]                 # Pin 2 = N
    acdc[3] += NC  # noqa: F821

    v5 += acdc[5]                       # +Vout
    gnd += acdc[4]                      # -Vout

    # Pufferkondensator am 5-V-Ausgang (RAC05 hat eigene Ausgangskondensatoren):
    # keramisch, flach – kein Elko nötig.
    bulk = C(value="47uF 16V X5R", tag="bulk_cap", footprint="Capacitor_SMD:C_1210_3225Metric")
    bulk[1] += v5
    bulk[2] += gnd
    hf = C(value="100nF", tag="hf_cap")
    hf[1, 2] += v5, gnd


# ESP32-WROOM-32E: eigenes Symbol statt RF_Module:ESP32-WROOM-32E, weil sich
# das KiCad-Symbol zwischen den Versionen unterscheidet (Pinnummern der GND-Pins).
# Pinbelegung laut Espressif-Datenblatt, passend zu den Pads des Footprints.
_ESP_PINS = [
    ("1", "GND", "PWRIN"), ("2", "VDD", "PWRIN"), ("3", "EN", "INPUT"),
    ("4", "SENSOR_VP", "INPUT"), ("5", "SENSOR_VN", "INPUT"), ("6", "IO34", "INPUT"),
    ("7", "IO35", "INPUT"), ("8", "IO32", "BIDIR"), ("9", "IO33", "BIDIR"),
    ("10", "IO25", "BIDIR"), ("11", "IO26", "BIDIR"), ("12", "IO27", "BIDIR"),
    ("13", "IO14", "BIDIR"), ("14", "IO12", "BIDIR"), ("15", "GND", "PWRIN"),
    ("16", "IO13", "BIDIR"), ("17", "NC", "NOCONNECT"), ("18", "NC", "NOCONNECT"),
    ("19", "NC", "NOCONNECT"), ("20", "NC", "NOCONNECT"), ("21", "NC", "NOCONNECT"),
    ("22", "NC", "NOCONNECT"), ("23", "IO15", "BIDIR"), ("24", "IO2", "BIDIR"),
    ("25", "IO0", "BIDIR"), ("26", "IO4", "BIDIR"), ("27", "IO16", "BIDIR"),
    ("28", "IO17", "BIDIR"), ("29", "IO5", "BIDIR"), ("30", "IO18", "BIDIR"),
    ("31", "IO19", "BIDIR"), ("32", "NC", "NOCONNECT"), ("33", "IO21", "BIDIR"),
    ("34", "RXD0/IO3", "BIDIR"), ("35", "TXD0/IO1", "BIDIR"), ("36", "IO22", "BIDIR"),
    ("37", "IO23", "BIDIR"), ("38", "GND", "PWRIN"), ("39", "GND", "PWRIN"),
]
ESP32_WROOM = Part(
    name="ESP32-WROOM-32E", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="esp-hardware:ESP32-WROOM-32E_Antenne_kompakt",
    pins=[Pin(num=n, name=nm, func=getattr(Pin.types, f)) for n, nm, f in _ESP_PINS],
)
ESP32_WROOM.sym_sides = {
    "left": ["2", "3", "25", "35", "34", "4", "5", "6", "7"],
    "right": ["27", "28", "30", "31", "33", "36", "37", "11", "12",
              "8", "9", "10", "13", "14", "16", "23", "24", "26", "29"],
    "top": ["17", "18", "19", "20", "21", "22", "32"],
    "bottom": ["1", "15", "38", "39"],
}


# Diodes AP7361C-33E (SOT-223, 1 A): eigenes Symbol, unabhängig von der
# KiCad-Version. Pinbelegung laut Datenblatt (Gehäuse "E"): 1 = IN, 2 = GND (Tab), 3 = OUT.
AP7361C = Part(
    name="AP7361C-33E", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    pins=[Pin(num="1", name="VI", func=Pin.types.PWRIN),
          Pin(num="2", name="GND", func=Pin.types.PWRIN),
          Pin(num="3", name="VO", func=Pin.types.PWROUT)],
)
AP7361C.sym_sides = {"left": ["1"], "right": ["3"], "bottom": ["2"]}


def esp32_module(v5, v3v3, gnd, io18, io19, io21, io22, io23, io27, io16, io17, io26):
    """
    ESP32-WROOM-32E direkt aufgelötet (statt aufgestecktem D1 mini): gleicher
    Chip, gleiche GPIO-Nummern, aber 18 x 25,5 x 3,1 mm statt ~31 x 39 x 13 mm.

    - eigener LDO AP7361C-33E (1 A, keramikstabil): WLAN-Spitzen bis ~500 mA
    - EN: 10k nach 3V3 + 1 µF nach GND (Einschalt-Reset laut Espressif)
    - IO0: 10k Pull-up, zum Flashen über die Programmierleiste auf GND
    - Programmierleiste 1x6: GND, 3V3, TXD0, RXD0, EN, IO0 (z. B. ESP-Prog oder
      USB-Seriell-Adapter 3,3 V). Erstes Flashen OHNE Netzspannung, danach OTA.
    - Strapping-Pins IO2, IO5, IO12, IO15 bleiben frei.
    - Antenne an die Platinenkante, darunter und daneben kein Kupfer.
    """
    esp = ESP32_WROOM(tag="esp", value="ESP32-WROOM-32E-N4")
    esp.fields["LCSC"] = "C701341"
    esp["VDD"] += v3v3
    for n in ("1", "15", "38", "39"):
        esp[n] += gnd
    esp["IO16"] += io16
    esp["IO17"] += io17
    esp["IO18"] += io18
    esp["IO19"] += io19
    esp["IO21"] += io21
    esp["IO22"] += io22
    esp["IO26"] += io26
    esp["IO23"] += io23
    esp["IO27"] += io27
    en, io0 = Net("ESP_EN"), Net("ESP_IO0")
    txd0, rxd0 = Net("ESP_TXD0"), Net("ESP_RXD0")
    esp["EN"] += en
    esp["IO0"] += io0
    esp["TXD0/IO1"] += txd0
    esp["RXD0/IO3"] += rxd0
    used = {"1", "2", "3", "15", "25", "27", "28", "30", "31", "33", "34", "35", "36", "37", "11", "12", "38", "39"}
    for pin in esp.pins:
        if str(pin.num) not in used:
            pin += NC  # noqa: F821

    ldo = AP7361C(tag="esp_ldo", value="AP7361C-33E")
    ldo["VI"] += v5
    ldo["VO"] += v3v3
    ldo["GND"] += gnd
    c_in = C(value="10uF", tag="c_esp_ldo_in", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_in[1, 2] += v5, gnd
    c_out = C(value="22uF", tag="c_esp_ldo_out", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_out[1, 2] += v3v3, gnd
    c_vdd = C(value="100nF", tag="c_esp_vdd")
    c_vdd[1, 2] += v3v3, gnd

    r_en = resistor("r_en", "10k")
    r_en[1, 2] += v3v3, en
    c_en = C(value="1uF", tag="c_en")
    c_en[1, 2] += en, gnd
    r_io0 = resistor("r_io0", "10k")
    r_io0[1, 2] += v3v3, io0

    # Programmierleiste in der Reihenfolge des Waveshare-FT232-Moduls
    # (VCCIO, GND, TXD, RXD, RTS#, CTS#) -> 6-poliges Kabel 1:1.
    # VCCIO und CTS# bleiben frei; RTS# zieht EN (Reset).
    prog = Part("Connector_Generic", "Conn_01x06", tag="j_prog", value="FT232 1:1",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    prog[1] += NC  # noqa: F821   VCCIO (Modul) – nicht anschließen
    prog[2, 3, 4, 5] += gnd, rxd0, txd0, en
    prog[6] += NC  # noqa: F821   CTS# (Modul)
    # Zusatzanschluss: 5 V zum Flashen einspeisen (z. B. USB), der LDO auf der
    # Platine macht daraus 3,3 V. IO0 vom DTR# des Moduls oder per Jumper
    # 3-4 auf GND = Flash-Modus. Pin 2 bleibt frei, damit ein Jumper nie
    # 5 V auf GND kurzschließen kann.
    boot = Part("Connector_Generic", "Conn_01x04", tag="j_boot", value="5V/-/GND/IO0",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    boot[1] += v5
    boot[2] += NC  # noqa: F821
    boot[3, 4] += gnd, io0


# EnOcean TCM 310 (868 MHz Gateway-Transceiver, ESP3 über UART).
# Kein KiCad-Symbol -> eigenes Bauteil. Pins laut TCM 310 User Manual v1.8
# (Mai 2022), Kap. 3.2. Die n.c.-Pads (3, 9-14, 19-22, 29, 30, 32-34) existieren
# nur im Footprint und dürfen nicht angeschlossen werden.
# Footprint: lib/kicad/esp-hardware.pretty/EnOcean_TCM3xx.kicad_mod, konvertiert aus dem
# EnOcean-Eagle-Footprint mit tools/eagle_tcm3xx_to_kicad.py.
TCM310 = Part(
    name="TCM310", tool=SKIDL, dest=TEMPLATE, ref_prefix="U",
    footprint="esp-hardware:EnOcean_TCM3xx",
    pins=[
        Pin(num="2", name="VDD", func=Pin.types.PWRIN),
        Pin(num="23", name="IOVDD", func=Pin.types.PWRIN),
        Pin(num="27", name="RESET", func=Pin.types.INPUT),
        Pin(num="18", name="READ_EN", func=Pin.types.INPUT),
        Pin(num="15", name="SER_RX", func=Pin.types.INPUT),
        Pin(num="16", name="SER_TX", func=Pin.types.OUTPUT),
        Pin(num="4", name="RF_WHIP", func=Pin.types.PASSIVE),
        Pin(num="6", name="RF_50", func=Pin.types.PASSIVE),
        Pin(num="8", name="RVDD", func=Pin.types.PWROUT),
        Pin(num="25", name="DVDD", func=Pin.types.PWROUT),
        *[Pin(num=str(n), name="GND", func=Pin.types.PWRIN) for n in (1, 5, 7, 17, 24, 26, 28, 31)],
    ],
)
TCM310.sym_sides = {
    "left": ["2", "23", "15", "16", "27", "18"],
    "right": ["4", "6", "8", "25"],
    "bottom": ["1", "5", "7", "17", "24", "26", "28", "31"],
}


def enocean_tcm310(v5, gnd, uart_tx, uart_rx, reset):
    """
    TCM 310 nach User Manual v1.8:
    - eigene 3,3-V-Versorgung (AP2112K) – max. 50 mVpp Ripple, empfohlen < 10 mVpp;
      der ESP32-LDO trägt die WLAN-Stromspitzen
    - Ferrit 600 Ω @ 100 MHz (Sunlord GZ1608D601TF, gleichwertig Würth 742863160) in der Zuleitung + 22 µF X5R direkt am Modul
    - IOVDD = VDD (darf VDD nie übersteigen)
    - RESET und READ_EN je 10k || 10 nF nach GND; RESET zusätzlich vom ESP
    - UART 57600 Baud (ESP3): ESP-TX -> SER_RX, SER_TX -> ESP-RX
    - Whip-Antenne 86 mm an RF_WHIP; RF_50 unbenutzt
    """
    ldo = Part("Regulator_Linear", "AP2112K-3.3", footprint="Package_TO_SOT_SMD:SOT-23-5",
               tag="tcm_ldo")
    ldo["VIN"] += v5
    ldo["EN"] += v5
    ldo["GND"] += gnd
    ldo["NC"] += NC  # noqa: F821
    v_ldo = Net("TCM_LDO_OUT")
    v_ldo.drive = POWER
    ldo["VOUT"] += v_ldo
    c_ldo_in = C(value="1uF", tag="c_tcm_ldo_in")
    c_ldo_in[1, 2] += v5, gnd
    c_ldo_out = C(value="1uF", tag="c_tcm_ldo_out")
    c_ldo_out[1, 2] += v_ldo, gnd

    v_tcm = Net("+3V3_TCM")
    v_tcm.drive = POWER
    fb = Part("Device", "FerriteBead", value="GZ1608D601TF", tag="tcm_fb",
              footprint="Inductor_SMD:L_0603_1608Metric")
    fb[1, 2] += v_ldo, v_tcm
    c_vdd = C(value="22uF X5R", tag="c_tcm_vdd", footprint="Capacitor_SMD:C_0805_2012Metric")
    c_vdd[1, 2] += v_tcm, gnd
    c_hf = C(value="100nF", tag="c_tcm_hf")
    c_hf[1, 2] += v_tcm, gnd

    u = TCM310(tag="tcm310", value="TCM310")
    u.fields["LCSC"] = "C7067046"   # TCM310 (868 MHz), bei JLCPCB als Pre-order
    u["VDD"] += v_tcm
    u["IOVDD"] += v_tcm
    for gp in u["GND"]:
        gp += gnd
    u["SER_RX"] += uart_tx
    u["SER_TX"] += uart_rx
    u["RESET"] += reset
    r_rst = resistor("r_tcm_rst", "10k")
    r_rst[1, 2] += reset, gnd
    c_rst = C(value="10nF", tag="c_tcm_rst")
    c_rst[1, 2] += reset, gnd
    read_en = Net("TCM_READ_EN")
    u["READ_EN"] += read_en
    r_ren = resistor("r_tcm_readen", "10k")
    r_ren[1, 2] += read_en, gnd
    c_ren = C(value="10nF", tag="c_tcm_readen")
    c_ren[1, 2] += read_en, gnd

    ant = Part("Device", "Antenna", value="Draht 86 mm", tag="tcm_ant",
               footprint="TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm")
    whip = Net("TCM_WHIP")
    u["RF_WHIP"] += whip
    ant[1] += whip
    for nc in (u["RF_50"], u["RVDD"], u["DVDD"]):
        nc += NC  # noqa: F821


def ir_transmitter(v5, gnd, ctrl):
    """
    Zwei IR-LEDs in Reihe, Low-Side-MOSFET aus 5 V.
    Pulsstrom ca. 70–110 mA: (5 V - 2 x 1,35..1,6 V) / 22 Ohm.
    IR-LEDs bewusst bedrahtet: stehend, auf ~20-mm-Abstandshaltern, strahlen
    durch zwei Bohrungen (Ø 5 mm) im Deckel nach vorne.
    """
    fp_ir = "LED_THT:LED_D5.0mm"
    ir1 = LED(value="TSAL6200", footprint=fp_ir, tag="ir_led1")
    ir2 = LED(value="TSAL6200", footprint=fp_ir, tag="ir_led2")
    r_led = resistor("r_ir", "22R", FP_R1206)   # Pulsleistung ~0,25 W
    fet = Part("Transistor_FET", "AO3400A", tag="ir_fet",
               footprint="Package_TO_SOT_SMD:SOT-23")
    r_gate = resistor("r_gate", "100R")
    r_pd = resistor("r_pulldown", "100k")

    v5 & r_led & ir1["A K"] & ir2["A K"] & fet["D"]
    fet["S"] += gnd
    ctrl & r_gate & fet["G"]
    fet["G"] & r_pd & gnd
    ir1["A"].net.name = "IR_A"
    ir1["K"].net.name = "IR_MID"
    ir2["K"].net.name = "IR_DRAIN"
    fet["G"].net.name = "IR_GATE"


def humidity_sensor(v3v3, gnd, sda, scl):
    """
    Sensirion SHT41-AD1F: Feuchte ±1,8 % rF, Temperatur ±0,2 °C, I²C 0x44,
    PTFE-Filtermembran, eingebautes Heizelement gegen Kondenswasser.
    Sitzt auf einer Zunge der Hauptplatine, die unten durch die Gehäusewand
    nach außen ragt (Raumluft statt warmer Gehäuseluft). Unter dem Sensor kein
    Kupfer (Datenblatt), auf der Zunge keine Kupferfläche (wenig Wärmeeintrag).
    """
    sht = Part("Sensor_Humidity", "SHT4x", tag="sht", value="SHT41-AD1F")
    sht.fields["LCSC"] = "C7461862"   # SHT41-AD1F-R2 (R2 = Rollengröße)
    sht["VDD"] += v3v3
    sht["VSS"] += gnd
    sht["SDA"] += sda
    sht["SCL"] += scl
    c = C(value="100nF", tag="c_sht")
    c[1, 2] += v3v3, gnd
    for tag, net in (("r_sda", sda), ("r_scl", scl)):
        r = resistor(tag, "4k7")
        r[1, 2] += v3v3, net


# C&K EITS: rechtwinkliger Taster mit eingebauter LED, THT. Kein KiCad-Symbol ->
# eigenes Bauteil. Pins laut Datenblatt (Rev. VL 04/23/26, S. 6): 1+2 und 3+4 intern
# verbunden, Taster schließt zwischen beiden Paaren; LED 5 = Kathode, 6 = Anode.
EITS = Part(
    name="EITS", tool=SKIDL, dest=TEMPLATE, ref_prefix="SW",
    footprint="esp-hardware:CK_EITS_THT_RightAngle",
    pins=[
        Pin(num="1", name="A", func=Pin.types.PASSIVE),
        Pin(num="2", name="A", func=Pin.types.PASSIVE),
        Pin(num="3", name="B", func=Pin.types.PASSIVE),
        Pin(num="4", name="B", func=Pin.types.PASSIVE),
        Pin(num="5", name="K", func=Pin.types.PASSIVE),
        Pin(num="6", name="A_LED", func=Pin.types.PASSIVE),
    ],
)
EITS.sym_sides = {"left": ["1", "2"], "right": ["3", "4"], "top": ["6"], "bottom": ["5"]}


def button_with_led(btn_gpio, led_a_gpio, led_k_gpio, gnd):
    """
    Anschluss der Tasterplatine (EITS, siehe build_tasterplatine). Die
    Tasterplatine steht senkrecht auf der Hauptplatine, ihre vier Zungen sind
    in vier durchkontaktierte Langlöcher gelötet – kein Steckverbinder.

    Taster: zwischen IO19 und GND, interner Pull-up im ESP32.
    Zweifarbige LED gelb/grün (EITS-YG): zwei LEDs antiparallel zwischen Pin 6
    und Pin 5. Direkt von zwei GPIOs getrieben (H-Brücke im ESP32):
      IO18 high / IO27 low  -> grün,   IO27 high / IO18 low -> rot,
      beide gleich          -> aus;    schnell abwechselnd    -> gelb/orange.
    100 Ohm Vorwiderstand: (3,3 V - ~2,0 V - Pinabfall) / 100 Ohm ~ 10 mA.
    """
    led_a = Net("LED_A")
    j = Part("Connector_Generic", "Conn_01x04", tag="j_taster", value="Tasterplatine",
             footprint="esp-hardware:Tasterplatine_Sockel")
    j[1, 2, 3, 4] += led_a, gnd, btn_gpio, led_k_gpio     # = Zungen A G B K

    r = resistor("r_status", "100R")
    led_a_gpio & r & led_a


def build_tasterplatine():
    """
    Tasterplatine (14,5 x 24,7 mm + Zungen): beleuchteter Taster C&K
    EITSYGM11WWB3 (gelb/grün, 160 gf, THT, Kappe schwarz mit Ein/Aus-Symbol), zeigt durch
    den Deckel nach vorne. Zungen A G B K passen auf Tasterplatine_Sockel.
    """
    gnd = Net("GND")
    btn, led_a, led_k = Net("BTN"), Net("LED_A"), Net("LED_K")
    sw = EITS(tag="button", value="EITSYGM11WWB3")
    sw[1, 2] += btn
    sw[3, 4] += gnd
    sw[6] += led_a
    sw[5] += led_k
    j = Part("Connector_Generic", "Conn_01x04", tag="j_kante", value="Zungen",
             footprint="esp-hardware:Tasterplatine_Kante")
    j[1, 2, 3, 4] += led_a, gnd, btn, led_k


def mounting_holes():
    """Vier Befestigungslöcher für die Platinendome des SE 420 EU (Schrauben ~2,9 mm)."""
    for i in range(1, 5):
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="Befestigung",
             footprint="MountingHole:MountingHole_3.2mm_M3")


# ---------------------------------------------------------------------------
# Gesamtsystem
# ---------------------------------------------------------------------------
def build():
    gnd = Net("GND")
    gnd.drive = POWER
    v5 = Net("+5V")
    v5.drive = POWER
    v3v3 = Net("+3V3")
    v3v3.drive = POWER     # vom ESP32-LDO
    io18, io19, io22 = (Net(n) for n in ("IO18_LED_GN", "IO19_BTN", "IO22_IR"))
    io27 = Net("IO27_LED_RT")
    io21, io23 = Net("IO21_SDA"), Net("IO23_SCL")
    io16 = Net("IO16_TCM_TX")    # TCM SER_TX -> ESP RX2
    io17 = Net("IO17_TCM_RX")    # ESP TX2 -> TCM SER_RX
    io26 = Net("IO26_TCM_RST")

    # Im Schaltplan als Label statt als Draht darstellen – hält die Blätter
    # übersichtlich (und ohne Stubs scheitert SKiDLs Schaltplan-Router).
    for n in (gnd, v5, v3v3, io18, io19, io21, io22, io23, io27, io16, io17, io26):
        n.stub = True

    mains_psu(v5, gnd)
    mounting_holes()

    ir_transmitter(v5, gnd, io22)
    humidity_sensor(v3v3, gnd, sda=io21, scl=io23)
    button_with_led(io19, io18, io27, gnd)
    enocean_tcm310(v5, gnd, uart_tx=io17, uart_rx=io16, reset=io26)
    esp32_module(v5, v3v3, gnd, io18, io19, io21, io22, io23, io27, io16, io17, io26)
    assign_lcsc()


# ---------------------------------------------------------------------------
# LCSC-Teilenummern für die Bestückung bei JLCPCB (geprüft 10/2026).
# Basic = ohne Rüstgebühr, Extended = kleine Gebühr je Teilesorte.
# Bedrahtete Teile (Netzteil, IR-LEDs, Stiftleiste, Tasterplatine) und der
# Module mit fester Nummer (ESP32, TCM310, SHT41) stehen direkt beim Bauteil.
# ---------------------------------------------------------------------------
_R0603, _R1206 = "Resistor_SMD:R_0603_1608Metric", "Resistor_SMD:R_1206_3216Metric"
_C0603, _C0805, _C1210 = ("Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric",
                          "Capacitor_SMD:C_1210_3225Metric")
LCSC = {
    ("100R", _R0603): "C22775",          # Basic
    ("10k", _R0603): "C25804",           # Basic
    ("100k", _R0603): "C25803",          # Basic
    ("4k7", _R0603): "C23162",           # Basic
    ("22R", _R1206): "C17958",           # Basic, 250 mW
    ("100nF", _C0603): "C14663",         # Basic, 50 V X7R
    ("10nF", _C0603): "C57112",          # Basic, 50 V X7R
    ("1uF", _C0603): "C15849",           # Basic, 50 V X5R
    ("10uF", _C0805): "C15850",          # Basic, 25 V X5R
    ("22uF", _C0805): "C45783",          # Basic, 25 V X5R
    ("22uF X5R", _C0805): "C45783",
    ("47uF 16V X5R", _C1210): "C2961286",  # Extended, Walsin 1210X476K160NT
    ("GZ1608D601TF", "Inductor_SMD:L_0603_1608Metric"): "C1002",  # Basic, 600 Ω @ 100 MHz
    ("AO3400A", "Package_TO_SOT_SMD:SOT-23"): "C20917",           # Basic
    ("AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5"): "C51118",     # Extended
    ("AP7361C-33E", "Package_TO_SOT_SMD:SOT-223-3_TabPin2"): "C500795",  # Extended
    ("T1A 250VAC", "esp-hardware:Fuse_Littelfuse_443"): "C95352",      # Extended, 0443001.DR
}


def assign_lcsc():
    import builtins
    for part in builtins.default_circuit.parts:
        nr = LCSC.get((part.value, part.footprint))
        if nr and not part.fields.get("LCSC"):
            part.fields["LCSC"] = nr


KICAD_DIR = Path(__file__).resolve().parent / "kicad"
PROJECT = "badheizkoerper-ir"   # = Name der .kicad_pro in kicad/

# ---------------------------------------------------------------------------
# Schaltplan-Anordnung: tag -> (x, y, Drehung[, gespiegelt]) in mm, Blatt A3
# ---------------------------------------------------------------------------
LAYOUT = {
    # tag: (x, y, Drehung[, gespiegelt (True)][, Beschriftung "R"/"RR"/"L"/"A"/"AB"])
    # 230 V Netzteil
    "mains_in":   (25.4, 40.64, 0, True, "A"),
    "fuse":       (55.88, 40.64, 90, "A"),
    "acdc":       (101.6, 43.18, 0, "A"),
    "hole1":      (25.4, 58.42, 0, "R"),
    "hole2":      (38.1, 58.42, 0, "R"),
    "hole3":      (50.8, 58.42, 0, "R"),
    "hole4":      (63.5, 58.42, 0, "R"),
    "bulk_cap":   (127.0, 48.26, 0),
    "hf_cap":     (142.24, 48.26, 0),
    # ESP32-WROOM-32E
    "esp":           (205.74, 220.98, 0, "A"),
    "esp_ldo":       (63.5, 190.5, 0, "A"),
    "c_esp_ldo_in":  (50.8, 198.12, 0),
    "c_esp_ldo_out": (76.2, 198.12, 0),
    "c_esp_vdd":     (88.9, 198.12, 0),
    "r_en":          (127.0, 190.5, 0),
    "c_en":          (139.7, 205.74, 0),
    "r_io0":         (154.94, 190.5, 0),
    "j_prog":        (292.1, 215.9, 0, True, "L"),
    "j_boot":        (292.1, 238.76, 0, True, "L"),
    # IR-Sender
    "r_ir":       (50.8, 93.98, 0),
    "ir_led1":    (50.8, 104.14, 90),
    "ir_led2":    (50.8, 114.3, 90),
    "ir_fet":     (48.26, 128.27, 0),
    "r_gate":     (27.94, 128.27, 90),
    "r_pulldown": (38.1, 138.43, 0),
    # SHT41 (Feuchte/Temperatur)
    "sht":        (137.16, 104.14, 0, "A"),
    "c_sht":      (157.48, 104.14, 0),
    "r_sda":      (96.52, 99.06, 0),
    "r_scl":      (106.68, 99.06, 0),
    # LED, Taster
    "r_status":   (226.06, 106.68, 90),
    "j_taster":   (246.38, 109.22, 0),
    # EnOcean TCM 310
    "c_tcm_ldo_in":  (302.26, 53.34, 0),
    "tcm_ldo":       (320.04, 50.8, 0, "A"),
    "c_tcm_ldo_out": (330.2, 53.34, 0),
    "tcm_fb":        (337.82, 48.26, 90, "A"),
    "c_tcm_vdd":     (347.98, 96.52, 0),
    "c_tcm_hf":      (363.22, 96.52, 0),
    "tcm310":        (381.0, 60.96, 0, "A"),
    "tcm_ant":       (406.4, 53.34, 270, "A"),
    "r_tcm_rst":     (302.26, 96.52, 0),
    "c_tcm_rst":     (312.42, 96.52, 0),
    "r_tcm_readen":  (325.12, 96.52, 0),
    "c_tcm_readen":  (335.28, 96.52, 0),
}

NOTES = [
    (20, 25, "230 V Netzteil", 2),
    (20, 68, "Achtung Netzspannung! Kriechstrecke primär/sekundär >= 6 mm (besser 8 mm),\n"
             "Frässchlitz unter PS1, keine 5-V-Kupferflächen in der Netzzone.", 1.27),
    (40, 170, "ESP32-WROOM-32E (direkt aufgelötet) mit 3,3-V-LDO", 2),
    (40, 230, "Erstes Flashen über die Programmierleiste (GND 3V3 TX RX EN IO0) OHNE Netz,\n"
              "danach Updates per ESPHome-OTA. Antenne an die Platinenkante,\n"
              "darunter kein Kupfer.", 1.27),
    (20, 80, "IR-Sender (2x IR-LED)", 2),
    (85, 80, "Feuchte + Temperatur (SHT41, I²C)", 2),
    (85, 130, "Sensor auf einer Zunge der Hauptplatine, ragt unten aus dem Gehäuse.\n"
              "Unter dem Sensor kein Kupfer, Zunge thermisch freigeschlitzt.", 1.27),
    (212, 80, "Tasterplatine (C&K EITS, durch den Deckel)", 2),
    (212, 150, "Eigene kleine Platine, senkrecht eingelötet (Zungen in Langlöchern).\n"
               "Schaltplan: tasterplatine.kicad_sch", 1.27),
    (290, 25, "EnOcean TCM 310 (868 MHz, ESP3 über UART2)", 2),
    (290, 118, "Eigene 3,3 V (AP2112K) + Ferrit + 22 µF: TCM verlangt < 50 mVpp Ripple.\n"
               "UART 57600 Baud: IO17 -> SER_RX, SER_TX -> IO16. RESET an IO26.\n"
               "Antenne: 86 mm Draht an RF_WHIP, gestreckt, weg von Netzteil und Kupfer.\n"
               "Unter dem Modul kein Kupfer auf der Oberseite, darunter GND-Fläche.", 1.27),
]


# Tasterplatine: eigenes kleines Projekt (kicad/tasterplatine.*), Blatt A4
TASTER_PROJECT = "tasterplatine"
TASTER_LAYOUT = {
    "j_kante": (78.74, 99.06, 0, True, "L"),
    "button":  (132.08, 99.06, 0, "RR"),
}
TASTER_NOTES = [
    (40, 60, "Tasterplatine – C&K EITS, ragt durch den Deckel", 2),
    (40, 130, "Steht senkrecht auf der Hauptplatine: 4 Zungen (A G B K) in den durchkontaktierten\n"
              "Langlöchern von Tasterplatine_Sockel, von unten und in der Kehle oben verlöten.\n"
              "LED gelb/grün antiparallel, Vorwiderstand auf der Hauptplatine (GPIO18/GPIO27).", 1.27),
]


def taster_board(write_schematic, verify_with_kicad, write_project_file):
    """Zweites Projekt: Schaltplan und fertig geroutetes Layout der Tasterplatine."""
    import builtins

    from kicad_pcb_taster import write_tasterplatine_pcb

    builtins.default_circuit.reset()
    build_tasterplatine()
    ERC()
    if write_project_file(KICAD_DIR, TASTER_PROJECT):
        print(f"KiCad-Projekt angelegt: kicad/{TASTER_PROJECT}.kicad_pro")
    sch = KICAD_DIR / f"{TASTER_PROJECT}.kicad_sch"
    write_schematic(builtins.default_circuit, TASTER_LAYOUT, TASTER_NOTES, sch, TASTER_PROJECT,
                    title="badheizkörper-ir – Tasterplatine", paper="A4", merge_library=True)
    print(f"Schaltplan: kicad/{TASTER_PROJECT}.kicad_sch")
    result = verify_with_kicad(builtins.default_circuit, sch)
    if result is False:
        raise SystemExit("FEHLER: Tasterplatine – Schaltplan weicht von der Schaltung ab!")
    if result:
        print("Gegenprobe mit KiCad: Tasterplatine stimmt")
    pcb = KICAD_DIR / f"{TASTER_PROJECT}.kicad_pcb"
    write_tasterplatine_pcb(builtins.default_circuit, pcb)
    print(f"Layout: kicad/{TASTER_PROJECT}.kicad_pcb")


if __name__ == "__main__":
    import builtins

    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    build()
    ERC()

    KICAD_DIR.mkdir(exist_ok=True)
    if write_project_file(KICAD_DIR, PROJECT):
        print(f"KiCad-Projekt angelegt: kicad/{PROJECT}.kicad_pro")
    write_lib_tables(KICAD_DIR)
    # Reste der früheren mehrblättrigen SKiDL-Ausgabe entfernen
    for old in KICAD_DIR.glob(f"{PROJECT}_*.kicad_sch"):
        old.unlink()
    write_schematic(builtins.default_circuit, LAYOUT, NOTES,
                    KICAD_DIR / f"{PROJECT}.kicad_sch", PROJECT,
                    title="badheizkörper-ir", paper="A3",
                    label_nets={"AC_L", "AC_L_FUSED", "AC_N"})
    print(f"Schaltplan: kicad/{PROJECT}.kicad_sch")

    result = verify_with_kicad(builtins.default_circuit, KICAD_DIR / f"{PROJECT}.kicad_sch")
    if result is None:
        print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden "
              "oder Netzliste nicht lesbar)")
    elif result:
        print("Gegenprobe mit KiCad: Schaltplan entspricht exakt der Schaltung")
    else:
        raise SystemExit("FEHLER: KiCad liest aus dem Schaltplan andere Verbindungen!")

    taster_board(write_schematic, verify_with_kicad, write_project_file)
