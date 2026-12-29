"""
minimo – Nav-Platine (SKiDL)
============================

RTK-GNSS-Empfänger u-blox ZED-F9P auf einer kleinen eigenen Platine. Sie hängt
mit einem Kabel (Molex Micro-Fit 3.0 2x3) an J10 der Hauptplatine und dient
unverändert auch als RTK-Basis an J9 der Wetterstation (Kabel 1:1).
Im Mäher ersetzt sie die Service-Platine mit der USB-Buchse („Loop Sensor
Board“, 38,5 x 74 mm, steckt in einer Führung) und übernimmt deren
Hall-Schalter für den Magneten in der Haube (Anheben und Stoß).
Konzept und Annahmen: docs/navplatine.md.

Blöcke:
- Stecker J1 (Micro-Fit 3.0 2x3, stehend 43045-0612; gleiche Belegung wie
  J10 der Hauptplatine und J9 der Wetterstation, Kabel 1:1):
  1 +5 V, 2 TX Host -> F9P (UART1 RXD), 3 Haube (Hall, Open Drain),
  4 GND, 5 RX Host <- F9P (UART1 TXD), 6 frei.
  ESD-Schutz (USBLC6-2SC6) direkt am Stecker, Serienwiderstände in beiden
  Datenleitungen.
- Hall-Schalter Haube: DRV5033FA (omnipolar, Open Drain) an der Stelle des
  Originalsensors (TDK HAL1503, unipolar 5,5/3,7 mT). Ausgang Low, solange
  der Magnet der Haube darüber steht; Haube angehoben oder verschoben ->
  Ausgang offen -> der Pull-up auf der Hauptplatine schaltet die Endstufen
  ab (ausfallsicher, auch bei abgezogenem Kabel).
- Versorgung: +5 V vom Stecker oder vom USB-C (Konfiguration am PC mit
  u-center) über zwei Schottky-Dioden, 3,3-V-LDO AP2112K (600 mA) für den F9P
  und die aktive Antenne. V_USB des F9P aus eigenem LDO (XC6206) nur bei
  gestecktem USB, sonst über 100k auf GND (u-blox: V_USB ohne USB an GND).
- Antenne: U.FL-Buchse (Kabel zur Antenne bzw. zur SMA-Durchführung), Bias-T aus VCC_RF (10 Ohm
  Strombegrenzung, 120 nH, 100 nF), 47 pF Koppelkondensator vor RF_IN,
  ESD-Diode mit 0,25 pF an der Buchse. Für aktive Antennen 3,3 V (z. B.
  u-blox ANN-MB). Kein Antennen-Überwachung (ANT_DETECT/ANT_OFF/ANT_SHORT_N offen).
- Pufferzelle MS621FE (aufladbar) an V_BCKP, geladen aus 3,3 V über Schottky
  und 1 kOhm: Uhrzeit und Bahndaten bleiben erhalten, wenn der Mäher aus ist
  (schneller Neustart, RTK-Fix schneller).
- LEDs: Versorgung, RTK (an bei RTK fixed), TIMEPULSE (blinkt mit Fix).
- Lötpunkte J4 (nicht bestückt): GND, 3V3, UART2 TX/RX, TIMEPULSE, EXTINT,
  RESET_N, SAFEBOOT_N.

Aufruf:
    uv run navplatine.py   -> ERC, Netzliste, kicad/navplatine.kicad_sch
Layout: tools/make_nav_board.py + tools/route_nav.sh (Freerouting 2.x).
"""

import builtins
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bausteine as tp  # noqa: E402  (setzt Pfade und KiCad-Symbolverzeichnis)
from skidl import ERC, POWER, Net, Part, generate_netlist  # noqa: E402

NC = builtins.NC
g = tp.g
NAME = "navplatine"

FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
FP_LED = "LED_SMD:LED_0603_1608Metric"
FP_SOD123 = "Diode_SMD:D_SOD-123"
FP_SOD323 = "Diode_SMD:D_SOD-323"

# LCSC-Teilenummern (JLCPCB), nur sicher zugeordnete Standardteile
LCSC = {
    ("100nF", FP_C): "C14663",
    ("1uF", FP_C): "C15849",
    ("10uF", FP_C0805): "C15850",
    ("1k", FP_R): "C21190",
    ("5.1k", FP_R): "C23186",
    ("100k", FP_R): "C25803",
    ("AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5"): "C51118",
    ("XC6206P332MR", "Package_TO_SOT_SMD:SOT-23"): "C5446",
    ("USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6"): "C7519",
    ("B5819W", FP_SOD123): "C8598",
    ("TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"): "C165948",
    # ergänzt 2026-12-14 (lcsc.com/jlcpcb.com); ohne Nummer: Pufferzelle MS621FE,
    # Lötpunkte J4, Bohrungen – siehe docs/bestueckung-jlcpcb.md
    ("ZED-F9P", "RF_GPS:ublox_ZED"): "C5120257",   # ZED-F9P-04B; eigenes Modul: bei JLCPCB abwählen
    ("10", FP_R): "C22859",
    ("100", FP_R): "C22775",
    ("2.2uF", FP_C): "C23630",
    ("grün", FP_LED): "C12624",
    ("blau", FP_LED): "C2288",
    ("orange", FP_LED): "C111340",
    ("BAT54WS", FP_SOD323): "C438012",
    ("PESD0402-140", "Diode_SMD:D_0402_1005Metric"): "C10662",
    ("47nH LQG15HS47NJ02", "Inductor_SMD:L_0402_1005Metric"): "C97998",
    ("U.FL (Antenne)", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical"): "C88374",
    ("DRV5033FAQDBZR", "Package_TO_SOT_SMD:SOT-23"): "C2869057",
    ("1nF", FP_C): "C1588",
}

# Bestückt JLCPCB nicht (Tags): Host-Buchse J1 und Pufferzelle BT1 werden von Hand
# gelötet, die Bohrungen sind keine Bauteile. Im Schaltplan „nicht in Stückliste“,
# auf der Platine auch „nicht in Positionsdateien“. U1 (ZED-F9P) bleibt drin.
HANDLOETEN = ("j_host", "bt", "hole1", "hole2")


def part(lib, name, tag, value, footprint):
    p = Part(lib, name, tag=tag, value=value, footprint=footprint)
    nr = LCSC.get((value, footprint))
    if nr:
        p.fields["LCSC"] = nr
    return p


def res(tag, value, a, b, footprint=FP_R):
    part("Device", "R", tag, value, footprint)[1, 2] += a, b


def cap(tag, value, a, b, footprint=FP_C):
    part("Device", "C", tag, value, footprint)[1, 2] += a, b


def led(tag, value, anode, cathode):
    d = part("Device", "LED", tag, value, FP_LED)
    d["A"] += anode
    d["K"] += cathode


def build():
    gnd = Net("GND")
    gnd.drive = POWER
    v5_in = Net("+5V_IN")       # vom Stecker (Host)
    v5_in.drive = POWER
    vbus = Net("VBUS")          # vom USB-C
    vbus.drive = POWER
    vin = Net("VIN")            # nach den Dioden, Eingang LDO
    vin.drive = POWER
    v3v3 = Net("+3V3")
    v3v3.drive = POWER
    v_usb = Net("V_USB")

    gnss = part("RF_GPS", "ZED-F9P", "gnss", "ZED-F9P", "RF_GPS:ublox_ZED")
    for pin in gnss.pins:
        if pin.name == "GND":
            pin += gnd
    gnss["VCC"] += v3v3
    gnss["V_USB"] += v_usb

    # --- Stecker zur Hauptplatine / Wetterstation (wie J10 bzw. J9) -------
    host_tx, host_rx = Net("HOST_TX"), Net("HOST_RX")    # Sicht des Hosts
    rxd1, txd1 = Net("F9P_RXD1"), Net("F9P_TXD1")
    j = part("Connector_Generic", "Conn_02x03_Odd_Even", "j_host", "Host (J10/J9)",
             "Connector_Molex:Molex_Micro-Fit_3.0_43045-0612_2x03_P3.00mm_Vertical")
    haube = Net("HAUBE")
    j[1] += v5_in
    j[2] += host_tx
    j[3] += haube
    j[4] += gnd
    j[5] += host_rx
    j[6] += NC
    esd = part("Power_Protection", "USBLC6-2SC6", "esd_host", "USBLC6-2SC6",
               "Package_TO_SOT_SMD:SOT-23-6")
    esd["I/O1", 1] += host_tx
    esd["I/O2", 3] += host_rx
    esd["VBUS"] += v5_in
    esd["GND"] += gnd
    # Host -> F9P: 1k begrenzt den Strom, falls der Host treibt, während der
    # F9P noch ohne Versorgung ist; F9P -> Host: 100 Ohm gegen Reflexionen
    res("r_rxd1", "1k", host_tx, rxd1)
    res("r_txd1", "100", txd1, host_rx)
    gnss["RXD/SPI_MOSI"] += rxd1
    gnss["TXD/SPI_MISO"] += txd1
    cap("c_in", "10uF", v5_in, gnd, FP_C0805)

    # --- USB-C (Konfiguration am PC) -------------------------------------
    usb = part("Connector", "USB_C_Receptacle_USB2.0_16P", "usb", "TYPE-C-31-M-12",
               "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12")
    dp, dm = Net("USB_DP"), Net("USB_DM")
    usb["VBUS"] += vbus
    usb["GND"] += gnd
    usb["SHIELD"] += gnd
    for pin in usb["D+"]:
        pin += dp
    for pin in usb["D-"]:
        pin += dm
    cc1, cc2 = Net("CC1"), Net("CC2")
    usb["CC1"] += cc1
    usb["CC2"] += cc2
    res("r_cc1", "5.1k", cc1, gnd)
    res("r_cc2", "5.1k", cc2, gnd)
    usb["SBU1"] += NC
    usb["SBU2"] += NC
    esd_usb = part("Power_Protection", "USBLC6-2SC6", "esd_usb", "USBLC6-2SC6",
                   "Package_TO_SOT_SMD:SOT-23-6")
    esd_usb["I/O1", 1] += dp
    esd_usb["I/O2", 3] += dm
    esd_usb["VBUS"] += vbus
    esd_usb["GND"] += gnd
    gnss["USB_DP"] += dp
    gnss["USB_DM"] += dm
    # V_USB nur bei gestecktem USB (3,3 V aus eigenem LDO), sonst über 100k auf GND
    ldo_usb = part("Regulator_Linear", "XC6206PxxxMR", "ldo_usb", "XC6206P332MR",
                   "Package_TO_SOT_SMD:SOT-23")
    ldo_usb["VI"] += vbus
    ldo_usb["VO"] += v_usb
    ldo_usb["GND"] += gnd
    cap("c_usb_in", "1uF", vbus, gnd)
    cap("c_usb_out", "1uF", v_usb, gnd)
    res("r_vusb", "100k", v_usb, gnd)

    # --- Versorgung -------------------------------------------------------
    for tag, a in (("d_in", v5_in), ("d_usb", vbus)):
        d = part("Device", "D_Schottky", tag, "B5819W", FP_SOD123)
        d["A"] += a
        d["K"] += vin
    ldo = part("Regulator_Linear", "AP2112K-3.3", "ldo", "AP2112K-3.3",
               "Package_TO_SOT_SMD:SOT-23-5")
    ldo["VIN"] += vin
    ldo["EN"] += vin
    ldo["GND"] += gnd
    ldo["VOUT"] += v3v3
    ldo["NC"] += NC
    cap("c_ldo_in", "1uF", vin, gnd)
    cap("c_ldo_out", "10uF", v3v3, gnd, FP_C0805)
    cap("c_vcc", "10uF", v3v3, gnd, FP_C0805)       # direkt an VCC des F9P
    cap("c_vcc_hf", "1uF", v3v3, gnd)        # u-blox: 1 µF direkt an VCC
    led_pwr_a = Net("LED_PWR")
    res("r_led_pwr", "1k", v3v3, led_pwr_a)
    led("led_pwr", "grün", led_pwr_a, gnd)

    # --- Antenne (Bias-T aus VCC_RF) --------------------------------------
    # wie u-blox-Referenz (Integration Manual R16, Bild 45 / Tabelle 42): kein
    # Koppelkondensator, die Drossel speist direkt am Knoten RF_IN/Antenne ein
    ant, vcc_rf, bias = Net("ANT"), Net("VCC_RF"), Net("ANT_BIAS")
    sma = part("Connector", "Conn_Coaxial", "sma", "U.FL (Antenne)",
               "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical")
    sma[1] += ant
    sma[2] += gnd
    tvs = part("Device", "D_TVS", "esd_ant", "PESD0402-140", "Diode_SMD:D_0402_1005Metric")
    tvs[1, 2] += ant, gnd
    # u-blox-Vorgabe: 47 nH, >= 300 mA, Z > 500 Ohm bei 1-1,8 GHz (nur 0402)
    part("Device", "L", "l_bias", "47nH LQG15HS47NJ02",
         "Inductor_SMD:L_0402_1005Metric")[1, 2] += bias, ant
    res("r_bias", "10", vcc_rf, bias)
    cap("c_bias", "100nF", bias, gnd)
    gnss["RF_IN"] += ant
    gnss["VCC_RF"] += vcc_rf

    # --- Hall-Schalter für den Magneten der Haube ---------------------------
    # Open Drain, Pull-up (3,3 V) auf der Hauptplatine; 100 Ohm + 1 nF gegen
    # Störungen auf dem Kabel. Versorgung aus 3,3 V (2,5-38 V zulässig).
    hall, hall_out = part("Sensor_Magnetic", "DRV5033FAxDBZ", "u_hall", "DRV5033FAQDBZR",
                          "Package_TO_SOT_SMD:SOT-23"), Net("HALL_OUT")
    hall["VCC"] += v3v3
    hall["GND"] += gnd
    hall["OUT"] += hall_out
    cap("c_hall", "100nF", v3v3, gnd)
    res("r_hall", "100", hall_out, haube)
    cap("c_haube", "1nF", haube, gnd)

    # --- Pufferzelle -------------------------------------------------------
    v_bckp, bck_d = Net("V_BCKP"), Net("BCKP_D")
    v_bckp.drive = POWER
    d = part("Device", "D_Schottky", "d_bckp", "BAT54WS", FP_SOD323)
    d["A"] += v3v3
    d["K"] += bck_d
    res("r_bckp", "1k", bck_d, v_bckp)
    bt = part("Device", "Battery_Cell", "bt", "MS621FE", "Battery:BatteryHolder_Seiko_MS621F")
    bt["+"] += v_bckp
    bt["-"] += gnd
    cap("c_bckp", "2.2uF", v_bckp, gnd)        # u-blox: >= 2 µF an V_BCKP
    gnss["V_BCKP"] += v_bckp

    # --- Anzeigen ----------------------------------------------------------
    rtk, tp_ = Net("RTK_STAT"), Net("TIMEPULSE")
    gnss["RTK_STAT"] += rtk
    gnss["TIMEPULSE"] += tp_
    led_rtk_a, led_tp_a = Net("LED_RTK"), Net("LED_TP")
    res("r_led_rtk", "1k", v3v3, led_rtk_a)
    led("led_rtk", "orange", led_rtk_a, rtk)      # RTK_STAT low = RTK fixed
    res("r_led_tp", "1k", tp_, led_tp_a)
    led("led_tp", "blau", led_tp_a, gnd)

    # --- Lötpunkte (nicht bestückt) ---------------------------------------
    txd2, rxd2, extint = Net("F9P_TXD2"), Net("F9P_RXD2"), Net("EXTINT")
    reset, safeboot = Net("~{RESET}"), Net("~{SAFEBOOT}")
    gnss["TXD2"] += txd2
    gnss["RXD2"] += rxd2
    gnss["EXTINT"] += extint
    gnss["~{RESET}"] += reset
    gnss["~{SAFEBOOT}"] += safeboot
    jt = part("Connector_Generic", "Conn_01x08", "j_test", "Lötpunkte",
              "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
    for n, net in enumerate((gnd, v3v3, txd2, rxd2, tp_, extint, reset, safeboot), 1):
        jt[n] += net

    # Offen: Antennenüberwachung, I2C/SPI, D_SEL (offen = UART/I2C), TX_READY,
    # GEOFENCE_STAT, reservierte Pins
    for name in ("ANT_DETECT", "ANT_OFF", "~{ANT_SHORT}", "SDA/~{SPI_CS}", "SCL/SPI_CLK",
                 "D_SEL", "TX_READY", "GEOFENCE_STAT"):
        gnss[name] += NC
    for pin in gnss.pins:
        if pin.name == "Reserved":
            pin += NC

    # Zwei Bohrungen M3 an den Stellen der Originalplatine. Im Mäher hält die
    # Führung die Platine (Bohrungen frei), an der RTK-Basis Abstandsbolzen.
    for i in range(1, 3):
        Part("Mechanical", "MountingHole", tag=f"hole{i}", value="3,7",
             footprint="MountingHole:MountingHole_3.7mm")


# ---------------------------------------------------------------------------
# Schaltplan: Positionen im 2,54-mm-Raster (A3 quer)
# ---------------------------------------------------------------------------
LAYOUT = {
    "gnss":       g(80, 56, 0),
    # Antenne rechts vom F9P (RF_IN oben rechts)
    "sma":        g(132, 52, 0, True),
    "esd_ant":    g(124, 58, 0),
    "l_bias":     g(118, 44, 0),
    "r_bias":     g(110, 40, 90),
    "c_bias":     g(114, 46, 0),
    # Host-Stecker und Schutz links oben
    "j_host":     g(14, 40, 0, "A"),
    "esd_host":   g(30, 44, 0),
    "r_rxd1":     g(44, 46, 90),
    "r_txd1":     g(44, 50, 90),
    "c_in":       g(22, 32, 0),
    # USB links unten
    "usb":        g(14, 76, 0, "A"),
    "esd_usb":    g(36, 76, 0),
    "r_cc1":      g(26, 88, 0),
    "r_cc2":      g(30, 88, 0),
    "ldo_usb":    g(52, 86, 0, "A"),
    "c_usb_in":   g(44, 92, 0),
    "c_usb_out":  g(60, 92, 0),
    "r_vusb":     g(64, 92, 0),
    # Versorgung oben
    "d_in":       g(36, 16, 0),
    "d_usb":      g(36, 22, 0),
    "ldo":        g(56, 18, 0),
    "c_ldo_in":   g(46, 26, 0),
    "c_ldo_out":  g(66, 26, 0),
    "c_vcc":      g(72, 26, 0),
    "c_vcc_hf":   g(78, 26, 0),
    "r_led_pwr":  g(88, 18, 0),
    "led_pwr":    g(88, 26, 90),
    # Pufferzelle
    "d_bckp":     g(100, 18, 0),
    "r_bckp":     g(110, 18, 90),
    "bt":         g(114, 24, 0),
    "c_bckp":     g(122, 24, 0),
    # Anzeigen und Lötpunkte rechts unten
    "r_led_rtk":  g(108, 70, 90),
    "led_rtk":    g(116, 70, 180),
    "r_led_tp":   g(108, 78, 90),
    "led_tp":     g(116, 78, 0),
    "j_test":     g(132, 88, 0),
    "hole1":      g(150, 14, 0, "R"),
    "hole2":      g(150, 20, 0, "R"),
    "u_hall":     g(132, 100, 0),
    "c_hall":     g(124, 104, 0),
    "r_hall":     g(142, 96, 90),
    "c_haube":    g(150, 102, 0),
}


def _note(x, y, text, size=2):
    return (*g(x, y), text, size)


NOTES = [
    _note(4, 6, "Versorgung: +5 V vom Host oder vom USB-C, 3,3 V (AP2112K) für F9P und aktive Antenne"),
    _note(4, 30, "Kabel zur Hauptplatine J10 / Wetterstation J9 (Micro-Fit 3.0 2x3, 1:1)"),
    _note(4, 64, "USB-C: Konfiguration mit u-center (V_USB nur bei gestecktem USB)"),
    _note(96, 34, "Antenne U.FL, Bias-T aus VCC_RF (3,3 V, 10 Ohm Strombegrenzung)"),
    _note(96, 10, "Pufferzelle MS621FE (aufladbar)"),
    _note(100, 64, "RTK: an = RTK fixed; TIMEPULSE: blinkt mit Fix"),
    _note(120, 80, "Lötpunkte (nicht bestückt)"),
    _note(118, 90, "Hall-Schalter Haube (Low = Magnet da)"),
    _note(4, 104, "UART1 des F9P an den Host (UBX, NMEA, RTCM3 ein/aus). UART2 nur auf Lötpunkten.\n"
                  "D_SEL offen = UART/I2C. RESET/SAFEBOOT nur für Wiederherstellung.", 1.27),
]


if __name__ == "__main__":
    from kicad_schematic import (verify_with_kicad, write_lib_tables, write_project_file,
                                 write_schematic)

    build()
    for _p in builtins.default_circuit.parts:   # auch Teile ohne part()-Helfer
        _nr = LCSC.get((_p.value, _p.footprint))
        if _nr:
            _p.fields["LCSC"] = _nr
        if _p.tag in HANDLOETEN:
            _p.handloeten = True
    ERC()
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    generate_netlist(file_=str(out / f"{NAME}.net"))
    KICAD_DIR = HERE / "kicad"
    write_lib_tables(KICAD_DIR)
    if write_project_file(KICAD_DIR, NAME):
        print(f"KiCad-Projekt angelegt: kicad/{NAME}.kicad_pro")
    sch = KICAD_DIR / f"{NAME}.kicad_sch"
    write_schematic(builtins.default_circuit, LAYOUT, NOTES, sch, NAME,
                    title="minimo – Nav-Platine (ZED-F9P)", paper="A3",
                    source="navplatine.py", dnp=("j_test",))
    print(f"Schaltplan: kicad/{NAME}.kicad_sch")
    result = verify_with_kicad(builtins.default_circuit, sch)
    if result is None:
        print("Hinweis: Gegenprobe mit KiCad übersprungen (kicad-cli nicht gefunden)")
    elif result:
        print(f"Gegenprobe mit KiCad: {NAME} stimmt")
    else:
        raise SystemExit(f"FEHLER: {NAME} – Schaltplan weicht von der Schaltung ab!")
