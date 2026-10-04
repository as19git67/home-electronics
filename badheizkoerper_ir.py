"""
badheizkörper-ir – IR-Steuerung für den Badheizkörper (SKiDL)
=============================================================

- ESP32 D1 mini (WROOM-32, MH-ET-LIVE-MiniKit-Layout) aufgesteckt über
  2x Buchsenleiste 1x8 (innere, D1-mini-kompatible Reihen)
- zwei IR-Sendedioden (THT) in Reihe, MOSFET-Treiber (SMD)
- Anschluss für DS18B20 (1-Wire) am Kabel
- grüne Status-LED (SMD), Taster
- 230 V AC -> 5 V DC per Hi-Link HLK-10M05
- USB-A und USB-C als Ladeausgänge (nur Strom)

GPIO-Belegung (laut Silkscreen des vorhandenen Boards):
    IR-LEDs    GPIO22
    1-Wire     GPIO21
    LED grün   GPIO18
    Taster     GPIO19

Aufruf:
    uv run badheizkoerper_ir.py   -> ERC + Netzliste (badheizkoerper_ir.net)
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# KiCad-Bibliotheken finden (macOS-Standardinstallation als Fallback)
# ---------------------------------------------------------------------------
_MAC_KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")
if "KICAD_SYMBOL_DIR" not in os.environ and (_MAC_KICAD / "symbols").exists():
    os.environ["KICAD_SYMBOL_DIR"] = str(_MAC_KICAD / "symbols")
for _v in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR"):
    if "KICAD_SYMBOL_DIR" in os.environ:
        os.environ.setdefault(_v, os.environ["KICAD_SYMBOL_DIR"])

from skidl import (  # noqa: E402  (Import nach Umgebungs-Setup)
    ERC,
    POWER,
    Net,
    Part,
    TEMPLATE,
    generate_netlist,
    subcircuit,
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
# Teilschaltungen
# ---------------------------------------------------------------------------
@subcircuit
def mains_psu(v5, gnd, tag="psu"):
    """
    !!! NETZSPANNUNG !!!
    Eurostecker = Schutzklasse II -> verstärkte Isolierung zwischen
    Primär- und Sekundärseite: Kriechstrecke >= 6 mm (besser 8 mm),
    Frässchlitz unter dem Modul, keine Sekundär-Kupferflächen in der
    Primärzone.
    """
    mains = Part(
        "Connector", "Screw_Terminal_01x02", tag="mains_in",
        value="230V AC (Eurostecker)",
        footprint="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    )
    fuse = Part(
        "Device", "Fuse", tag="fuse", value="T 500mA 250V (TR5)",
        footprint="Fuse:Fuseholder_TR5_Littelfuse_No560_No460",
    )
    varistor = Part(
        "Device", "Varistor", tag="varistor", value="275VAC (S07K275)",
        footprint="Varistor:RV_Disc_D7mm_W3.4mm_P5mm",
    )
    # Footprint explizit setzen: SKiDL übernimmt sonst den des Basissymbols HLK-PM01!
    acdc = Part("Converter_ACDC", "HLK-10M05", tag="acdc",
                footprint="Converter_ACDC:Converter_ACDC_Hi-Link_HLK-10Mxx")

    line_f = Net("AC_L_FUSED")
    neutral = Net("AC_N")
    line_f.drive = POWER   # Netzspannung speist das Modul
    neutral.drive = POWER

    mains[1] & fuse & line_f
    mains[2] += neutral
    line_f += acdc["AC/L"], varistor[1]
    neutral += acdc["AC/N"], varistor[2]

    v5 += acdc["+Vout"]
    gnd += acdc["-Vout"]

    bulk = Part(
        "Device", "C_Polarized", tag="bulk_cap", value="220uF 16V",
        footprint="Capacitor_SMD:CP_Elec_6.3x7.7",
    )
    bulk[1] += v5
    bulk[2] += gnd
    hf = C(value="100nF", tag="hf_cap")
    hf[1, 2] += v5, gnd


@subcircuit
def esp32_d1_mini(v5_in, v3v3, gnd, io18, io19, io21, io22):
    """
    Zwei 1x8-Buchsenleisten im D1-mini-Raster (Reihenabstand 22,86 mm).
    Draufsicht auf die Trägerplatine, USB des Moduls zeigt nach unten:
        links  (J_RST): RST, SVP, IO26, IO18, IO19, IO23, IO5, 3.3V
        rechts (J_TXD): TXD, RXD, IO22, IO21, IO17, IO16, GND, VCC(5V)
    """
    fp = "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical"
    left = Part("Connector", "Conn_01x08_Socket", value="D1mini RST-Reihe", footprint=fp, tag="sock_rst")
    right = Part("Connector", "Conn_01x08_Socket", value="D1mini TXD-Reihe", footprint=fp, tag="sock_txd")

    left[4] += io18
    left[5] += io19
    left[8] += v3v3
    right[3] += io22
    right[4] += io21
    right[7] += gnd
    right[8] += v5_in

    # Nicht genutzte Pins bewusst als NC markieren (ERC)
    for p in (left[1], left[2], left[3], left[6], left[7],
              right[1], right[2], right[5], right[6]):
        p += NC  # noqa: F821  (SKiDL stellt NC global bereit)


@subcircuit
def ir_transmitter(v5, gnd, ctrl):
    """
    Zwei IR-LEDs in Reihe, Low-Side-MOSFET aus 5 V.
    Pulsstrom ca. 70–110 mA: (5 V - 2 x 1,35..1,6 V) / 22 Ohm.
    IR-LEDs bewusst bedrahtet: liegend am Platinenrand, frei ausrichtbar.
    """
    fp_ir = "LED_THT:LED_D5.0mm_Horizontal_O1.27mm_Z3.0mm"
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


@subcircuit
def onewire_port(v3v3, gnd, data):
    """DS18B20 am Kabel (nicht auf der Platine – sonst misst er das Netzteil)."""
    conn = Part("Connector", "Conn_01x03_Pin", value="DS18B20 GND/DQ/VDD", tag="ds18b20_conn",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")
    conn[1, 2, 3] += gnd, data, v3v3
    pullup = resistor("r_1wire", "4k7")
    pullup[1, 2] += v3v3, data


@subcircuit
def status_led(gpio, gnd):
    """GPIO high = LED an, ca. 1–2 mA."""
    led = LED(value="grün", footprint="LED_SMD:LED_0603_1608Metric", tag="status_led")
    r = resistor("r_status", "330R")
    gpio & r & led["A K"] & gnd


@subcircuit
def push_button(gpio, gnd):
    """Taster gegen GND, interner Pull-up im ESP32 (ESPHome: INPUT_PULLUP)."""
    sw = Part("Switch", "SW_Push", footprint="Button_Switch_SMD:SW_SPST_TL3342", tag="button")
    sw[1, 2] += gpio, gnd


@subcircuit
def charge_ports(v5, gnd, tag="usb"):
    """
    Jeder Port mit eigener PTC-Sicherung (SMD 1812).

    USB-C: Rp-Pull-ups an CC1/CC2 auf 5 V signalisieren die Stromfähigkeit:
        56k = Default USB (~0,5–0,9 A), 22k = 1,5 A, 10k = 3 A
    Mit HLK-10M05 (2 A gesamt) -> 56k. Bei HLK-20M05 -> 22k.
    Hinweis: VBUS liegt dauerhaft an (kein Source-Controller).

    USB-A: D+ und D- gebrückt = BC1.2 'Dedicated Charging Port'.
    """
    fp_ptc = "Fuse:Fuse_1812_4532Metric"

    usb_c = Part("Connector", "USB_C_Receptacle_PowerOnly_6P", tag="usb_c",
                 footprint="Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x-0190_6P_TopMnt_Horizontal")
    ptc_c = Part("Device", "Polyfuse", value="1.5A hold", footprint=fp_ptc, tag="ptc_c")
    vbus_c = Net("VBUS_C")
    vbus_c.drive = POWER
    v5 & ptc_c & vbus_c
    vbus_c += usb_c["A9"], usb_c["B9"]
    gnd += usb_c["A12"], usb_c["B12"], usb_c["SHIELD"]
    rp1, rp2 = resistor("rp_cc1", "56k"), resistor("rp_cc2", "56k")
    vbus_c & rp1 & usb_c["CC1"]
    vbus_c & rp2 & usb_c["CC2"]

    usb_a = Part("Connector", "USB_A", tag="usb_a",
                 footprint="Connector_USB:USB_A_Molex_67643_Horizontal")
    ptc_a = Part("Device", "Polyfuse", value="1.5A hold", footprint=fp_ptc, tag="ptc_a")
    vbus_a = Net("VBUS_A")
    vbus_a.drive = POWER
    v5 & ptc_a & vbus_a & usb_a["VBUS"]
    gnd += usb_a["GND"], usb_a["Shield"]
    dcp = Net("USB_A_DCP")
    dcp += usb_a["D+"], usb_a["D-"]


# ---------------------------------------------------------------------------
# Gesamtsystem
# ---------------------------------------------------------------------------
def build():
    gnd = Net("GND")
    gnd.drive = POWER
    v5 = Net("+5V")
    v5.drive = POWER
    v5_esp = Net("+5V_ESP")
    v3v3 = Net("+3V3")
    v3v3.drive = POWER     # vom LDO auf dem D1 mini
    io18, io19, io21, io22 = (Net(n) for n in ("IO18_LED", "IO19_BTN", "IO21_1WIRE", "IO22_IR"))

    mains_psu(v5, gnd, tag="psu")

    # Rückspeiseschutz: steckt am D1 mini USB (Flashen), sollen dessen 5 V
    # nicht in Netzteil und Ladeports zurückfließen.
    d_bf = Part("Diode", "SS34", footprint="Diode_SMD:D_SMA", tag="d_backfeed")
    v5 & d_bf["A K"] & v5_esp

    esp32_d1_mini(v5_esp, v3v3, gnd, io18, io19, io21, io22, tag="esp")
    ir_transmitter(v5, gnd, io22, tag="ir")
    onewire_port(v3v3, gnd, io21, tag="onewire")
    status_led(io18, gnd, tag="led")
    push_button(io19, gnd, tag="btn")
    charge_ports(v5, gnd, tag="usb")


if __name__ == "__main__":
    build()
    ERC()
    generate_netlist(file_="badheizkoerper_ir.net")
