"""
Gemeinsame SKiDL-Bauteilvorlagen für die ESP-Projekte.

Eigene Symbole (statt KiCad-Bibliothek), wo sich das KiCad-Symbol zwischen
den Versionen unterscheidet oder keines existiert. Die Symbole landen beim
Erzeugen in lib/kicad/esp-hardware.kicad_sym (siehe kicad_schematic.py).

Erst importieren, nachdem KICAD_SYMBOL_DIR gesetzt ist (SKiDL liest die
Bibliotheken beim Import).
"""

from skidl import SKIDL, TEMPLATE, Part, Pin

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
