#!/usr/bin/env python3
"""Generate mascot-mainboard.kicad_sch from the net list below.

Draft schematic for the BuilderSpace mascot mainboard (see ../mainboard-design.md).
Every pin gets a short wire stub ending in a net label, a power symbol or a
no-connect flag, so the connections can be read and checked pin by pin.
Run:  python3 hardware/kicad/gen_schematic.py
Then: kicad-cli sch erc hardware/kicad/mascot-mainboard.kicad_sch
Nothing here has been verified on real hardware.
"""
import os
import re
import uuid

KICAD = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = "mascot-mainboard"
ROOT_UUID = "5b1d0e52-6a7e-4c3f-9d55-000000000001"
NS = uuid.UUID("5b1d0e52-6a7e-4c3f-9d55-0000000000ff")
STUB = 2.54
POWER = ("GND", "+3V3")

_lib_text = {}
_sym_cache = {}
_counter = [0]
out = []
pwr_n = [0]


def uid(tag):
    _counter[0] += 1
    return str(uuid.uuid5(NS, "%s-%d" % (tag, _counter[0])))


def f(v):
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".") if "." in s else s


def lib_block(lib, name):
    if lib not in _lib_text:
        with open(KICAD + lib + ".kicad_sym", encoding="utf-8") as fh:
            _lib_text[lib] = fh.read()
    t = _lib_text[lib]
    i = t.index('\n\t(symbol "%s"\n' % name)
    j = t.find('\n\t(symbol "', i + 5)
    block = t[i + 1:j] if j > 0 else t[i + 1:t.rindex(")")].rstrip()
    return block


def load(lib, name):
    """Return (lib_symbols text, pins) for a library symbol, flattening 'extends'."""
    key = lib + ":" + name
    if key in _sym_cache:
        return _sym_cache[key]
    block = lib_block(lib, name)
    m = re.search(r'\(extends "([^"]+)"', block)
    if m:
        parent = m.group(1)
        block = lib_block(lib, parent)
        block = block.replace('(symbol "%s"' % parent, '(symbol "%s"' % name, 1)
        block = block.replace('(symbol "%s_' % parent, '(symbol "%s_' % name)
    pins = []
    pat = re.compile(
        r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s+\(length [\d.]+\)'
        r'(?:\s+\(hide yes\))?\s+\(name "([^"]*)"[\s\S]*?\(number "([^"]*)"')
    units = [(m2.start(), int(m2.group(1)))
             for m2 in re.finditer(r'\(symbol "%s_(\d+)_\d+"' % re.escape(name), block)]
    for m2 in pat.finditer(block):
        typ, x, y, ang, pname, num = m2.groups()
        unit = max([u for u in units if u[0] < m2.start()] or [(0, 1)])[1]
        pins.append(dict(type=typ, x=float(x), y=float(y), ang=int(ang),
                         name=pname, num=num, unit=unit))
    text = block.replace('(symbol "%s"' % name, '(symbol "%s"' % key, 1)
    _sym_cache[key] = (text, pins)
    return _sym_cache[key]


def renumbered(lib, name, new_name, mapping):
    """Register a copy of a library symbol with different pin numbers (old number -> new)."""
    text, pins = load(lib, name)
    text = text.replace('(symbol "%s:%s"' % (lib, name), '(symbol "%s:%s"' % (lib, new_name), 1)
    text = text.replace('(symbol "%s_' % name, '(symbol "%s_' % new_name)
    text = re.sub(r'\(number "(\d+)"', lambda m: '(number "%s"' % mapping[m.group(1)], text)
    pins = [dict(p, num=mapping[p["num"]]) for p in pins]
    del _sym_cache[lib + ":" + name]
    _sym_cache[lib + ":" + new_name] = (text, pins)


def prop(name, value, x, y, hide=False, justify=None):
    j = " (justify %s)" % justify if justify else ""
    h = " (hide yes)" if hide else ""
    return ('\t\t(property "%s" "%s" (at %s %s 0)%s (effects (font (size 1.27 1.27))%s))\n'
            % (name, value, f(x), f(y), h, j))


def instance(lib, name, ref, value, x, y, rot=0, footprint="", hide_ref=False,
             ref_at=None, val_at=None, justify="left", unit=1):
    _, pins = load(lib, name)
    pins = [p for p in pins if p["unit"] in (0, unit)]
    s = '\t(symbol (lib_id "%s:%s") (at %s %s %d) (unit %d)\n' % (lib, name, f(x), f(y), rot, unit)
    s += '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
    s += '\t\t(uuid "%s")\n' % uid(ref + "u" + str(unit))
    rx, ry = ref_at or (x + 2.54, y - 1.27)
    vx, vy = val_at or (x + 2.54, y + 1.27)
    s += prop("Reference", ref, rx, ry, hide=hide_ref, justify=justify)
    s += prop("Value", value, vx, vy, justify=justify)
    s += prop("Footprint", footprint, x, y, hide=True)
    s += prop("Datasheet", "", x, y, hide=True)
    for num in sorted(set(p["num"] for p in pins)):
        s += '\t\t(pin "%s" (uuid "%s"))\n' % (num, uid(ref + num))
    s += ('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit %d))))\n\t)\n'
          % (PROJECT, ROOT_UUID, ref, unit))
    out.append(s)


def wire(x1, y1, x2, y2):
    out.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))\n'
               % (f(x1), f(y1), f(x2), f(y2), uid("w")))


def power(net, x, y, direction):
    """direction: side the stub leaves towards (L, R, U, D)."""
    pwr_n[0] += 1
    if net == "GND":
        rot = {"D": 0, "R": 90, "U": 180, "L": 270}[direction]
    else:
        rot = {"U": 0, "L": 90, "D": 180, "R": 270}[direction]
    dx, dy = {"L": (-4, 0), "R": (4, 0), "U": (0, -4), "D": (0, 4)}[direction]
    instance("power", net, "#PWR%03d" % pwr_n[0], net, x, y, rot=rot, hide_ref=True,
             ref_at=(x, y), val_at=(x + dx, y + dy), justify=None)


def flag(net, x, y):
    """PWR_FLAG on a short wire carrying `net`."""
    pwr_n[0] += 1
    instance("power", "PWR_FLAG", "#FLG%03d" % pwr_n[0], "PWR_FLAG", x, y, hide_ref=True,
             ref_at=(x, y), val_at=(x, y - 5), justify=None)
    wire(x, y, x, y + STUB)
    attach(net, x, y + STUB, "D")


def label(net, x, y, direction):
    ang, just = {"L": (180, "right bottom"), "R": (0, "left bottom"),
                 "U": (90, "left bottom"), "D": (270, "right bottom")}[direction]
    out.append('\t(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))\n'
               % (net, f(x), f(y), ang, just, uid("l")))


def attach(net, x, y, direction):
    if net in POWER:
        power(net, x, y, direction)
    else:
        label(net, x, y, direction)


def connect(net, px, py, ang):
    """Terminate a pin whose connection point is (px, py); ang is the library pin angle."""
    if net is None:
        out.append('\t(no_connect (at %s %s) (uuid "%s"))\n' % (f(px), f(py), uid("nc")))
        return
    direction = {0: "L", 180: "R", 90: "D", 270: "U"}[ang]
    dx, dy = {"L": (-STUB, 0), "R": (STUB, 0), "U": (0, -STUB), "D": (0, STUB)}[direction]
    wire(px, py, px + dx, py + dy)
    attach(net, px + dx, py + dy, direction)


def part(lib, name, ref, value, x, y, nets, footprint="", layout="ic", unit=1):
    """Place a symbol and terminate every pin. `nets` maps pin number or pin name to a net."""
    _, pins = load(lib, name)
    pins = [p for p in pins if p["unit"] in (0, unit)]
    top = max(p["y"] for p in pins)
    bot = min(p["y"] for p in pins)
    if layout == "ic":
        ref_at, val_at = (x + 3.81, y - top - 1.27), (x + 3.81, y - bot + 2.54)
    elif layout == "v":
        ref_at, val_at = (x + 2.54, y - 1.27), (x + 2.54, y + 1.27)
    else:
        ref_at, val_at = (x, y - 5.08), (x, y + 5.08)
    instance(lib, name, ref, value, x, y, footprint=footprint, ref_at=ref_at, val_at=val_at,
             justify="left" if layout != "h" else None, unit=unit)
    done = set()
    for p in pins:
        pos = (p["x"], p["y"])
        if p["num"] in nets:
            net = nets[p["num"]]
        elif p["name"] in nets:
            net = nets[p["name"]]
        else:
            net = None
        if pos in done:
            continue
        if net is None and p["type"] == "no_connect":
            continue
        done.add(pos)
        connect(net, x + p["x"], y - p["y"], p["ang"])


R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
CBIG = "Capacitor_SMD:C_0805_2012Metric"


def res(ref, value, x, y, a, b):
    part("Device", "R", ref, value, x, y, {"1": a, "2": b}, R, "v")


def cap(ref, value, x, y, a, b="GND", big=False):
    part("Device", "C", ref, value, x, y, {"1": a, "2": b}, CBIG if big else C, "v")


# ---------------------------------------------------------------- the design

# U1 main controller
part("RF_Module", "ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R8", 215.9, 139.7, {
    "3V3": "+3V3", "GND": "GND", "EN": "EN", "IO0": "BOOT",
    "IO1": "TOUCH", "IO2": "EXT_IO2",
    "IO4": "MIC_WS", "IO5": "MIC_SCK", "IO6": "MIC_SD",
    "IO7": "AMP_DIN", "IO15": "AMP_BCLK", "IO16": "AMP_LRC", "IO17": "AMP_SD",
    "IO8": "VIN_SENSE",
    "IO9": "LCD_DC", "IO10": "LCD_CS", "IO11": "LCD_SDA", "IO12": "LCD_SCL",
    "IO13": "LCD_BL", "IO14": "LCD_RST",
    "IO18": "EXT_IO18",
    "USB_D-": "USB_DN", "USB_D+": "USB_DP",
    "TXD0": "UART_TX", "RXD0": "UART_RX",
}, "RF_Module:ESP32-S3-WROOM-1")
res("R1", "10k", 160.02, 111.76, "+3V3", "EN")
cap("C1", "1u", 170.18, 111.76, "EN")
cap("C2", "10u", 236.22, 101.6, "+3V3", big=True)
cap("C3", "100n", 246.38, 101.6, "+3V3")
part("Switch", "SW_Push", "SW2", "RESET", 160.02, 132.08, {"1": "EN", "2": "GND"},
     "Button_Switch_SMD:SW_SPST_TL3342", "h")
part("Switch", "SW_Push", "SW3", "BOOT", 160.02, 149.86, {"1": "BOOT", "2": "GND"},
     "Button_Switch_SMD:SW_SPST_TL3342", "h")
part("Connector", "TestPoint", "TP1", "UART_TX", 259.08, 116.84, {"1": "UART_TX"},
     "TestPoint:TestPoint_Pad_D1.5mm", "v")
part("Connector", "TestPoint", "TP2", "UART_RX", 269.24, 116.84, {"1": "UART_RX"},
     "TestPoint:TestPoint_Pad_D1.5mm", "v")

# USB-C: power in and program download
part("Connector", "USB_C_Receptacle_USB2.0_16P", "J1", "USB-C", 40.64, 66.04, {
    "VBUS": "VBUS", "GND": "GND", "SHIELD": "GND",
    "CC1": "CC1", "CC2": "CC2", "D+": "USB_DP", "D-": "USB_DN",
}, "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12")
res("R2", "5.1k", 76.2, 73.66, "CC1", "GND")
res("R3", "5.1k", 86.36, 73.66, "CC2", "GND")
part("Power_Protection", "USBLC6-2SC6", "D1", "USBLC6-2SC6", 96.52, 86.36, {
    "1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "2": "GND",
}, "Package_TO_SOT_SMD:SOT-23-6")
cap("C4", "10u", 76.2, 35.56, "VBUS", big=True)

# Battery charger and battery socket
part("Battery_Management", "TP4056-42-ESOP8", "U4", "TP4056", 119.38, 40.64, {
    "V_{CC}": "VBUS", "CE": "VBUS", "TEMP": "BAT_NTC", "PROG": "CHG_PROG",
    "BAT": "VBAT", "~{CHRG}": "CHG_LED", "GND": "GND", "EPAD": "GND",
}, "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias")
res("R4", "3.9k", 149.86, 60.96, "CHG_PROG", "GND")
part("Device", "LED", "LED2", "CHARGE", 96.52, 22.86, {"K": "CHG_LED", "A": "CHG_LED_A"},
     "LED_SMD:LED_0603_1608Metric", "h")
res("R5", "1k", 86.36, 35.56, "VBUS", "CHG_LED_A")
cap("C5", "10u", 165.1, 35.56, "VBAT", big=True)
# Battery socket: +, NTC (temperature sensor inside the pack), -. Pin order must match the
# battery that is actually bought. R14/R15 are sized for a 10k B3435 NTC (charge 0-45 C).
part("Connector_Generic", "Conn_01x03", "J6", "BATTERY 3.7V +NTC", 185.42, 35.56,
     {"1": "VBAT", "2": "BAT_NTC", "3": "BAT_N"},
     "Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal", "h")
res("R14", "5.6k", 198.12, 60.96, "VBUS", "BAT_NTC")
res("R15", "100k", 185.42, 60.96, "BAT_NTC", "GND")

# Battery protection: cuts the battery off on over-charge, over-discharge and short circuit.
# Q2 pin order follows the Fuxinsemi FS8205A SOT-23-6L datasheet Ver2.1 (JLCPCB C56622842, FOSAN):
# 1 S1, 2 D1/D2, 3 S2, 4 G2, 5 D1/D2, 6 G1. KiCad has no symbol with this order, so one is derived.
renumbered("Transistor_FET", "Q_Dual_NMOS_S1G1D2S2G2D1", "FS8205A_SOT23-6",
           {"1": "1", "2": "6", "6": "2", "3": "5", "4": "3", "5": "4"})
part("Battery_Management", "DW01A", "U5", "DW01A", 124.46, 86.36, {
    "VCC": "PROT_VCC", "GND": "BAT_N", "OD": "PROT_OD", "OC": "PROT_OC", "CS": "PROT_CS",
}, "Package_TO_SOT_SMD:SOT-23-6")
res("R12", "100", 149.86, 83.82, "VBAT", "PROT_VCC")
cap("C13", "100n", 160.02, 83.82, "PROT_VCC", "BAT_N")
res("R13", "1k", 170.18, 83.82, "PROT_CS", "GND")
part("Transistor_FET", "FS8205A_SOT23-6", "Q2", "FS8205A", 124.46, 111.76,
     {"S": "BAT_N", "G": "PROT_OD", "D": "PROT_D"}, "Package_TO_SOT_SMD:SOT-23-6", unit=1)
part("Transistor_FET", "FS8205A_SOT23-6", "Q2", "FS8205A", 142.24, 111.76,
     {"S": "GND", "G": "PROT_OC", "D": "PROT_D"}, "Package_TO_SOT_SMD:SOT-23-6", unit=2)
flag("BAT_N", 104.14, 106.68)
flag("PROT_VCC", 104.14, 91.44)

# Power path: USB feeds the system through D2, the battery through Q1 when USB is absent
part("Device", "D_Schottky", "D2", "SS14", 215.9, 22.86, {"A": "VBUS", "K": "VSYS"},
     "Diode_SMD:D_SMA", "h")
part("Transistor_FET", "AO3401A", "Q1", "AO3401A", 233.68, 48.26,
     {"G": "VBUS", "D": "VBAT", "S": "VSYS"}, "Package_TO_SOT_SMD:SOT-23")
res("R6", "10k", 213.36, 48.26, "VBUS", "GND")
part("Switch", "SW_SPDT", "SW1", "POWER", 259.08, 30.48, {"B": "VSYS", "A": "VSW"},
     "Button_Switch_SMD:SW_SPDT_PCM12", "h")
part("Regulator_Linear", "XC6220B331MR", "U2", "XC6220B331MR", 304.8, 35.56, {
    "VIN": "VSW", "CE": "VSW", "VOUT": "+3V3", "GND": "GND",
}, "Package_TO_SOT_SMD:SOT-23-5")
cap("C6", "10u", 281.94, 55.88, "VSW", big=True)
cap("C7", "10u", 330.2, 40.64, "+3V3", big=True)
part("Device", "LED", "LED1", "POWER", 353.06, 30.48, {"K": "GND", "A": "PWR_LED_A"},
     "LED_SMD:LED_0603_1608Metric", "h")
res("R7", "2.2k", 370.84, 38.1, "+3V3", "PWR_LED_A")
res("R8", "100k", 335.28, 60.96, "VSW", "VIN_SENSE")
res("R9", "100k", 347.98, 60.96, "VIN_SENSE", "GND")
cap("C8", "100n", 360.68, 60.96, "VIN_SENSE")
flag("VBUS", 35.56, 20.32)
flag("GND", 48.26, 20.32)
flag("VSW", 281.94, 20.32)

# Microphone
part("Sensor_Audio", "ICS-43434", "MK1", "ICS-43434", 53.34, 142.24, {
    "VDD": "+3V3", "GND": "GND", "LR": "GND",
    "WS": "MIC_WS", "SCK": "MIC_SCK", "SD": "MIC_SD",
}, "Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm")
cap("C9", "100n", 83.82, 142.24, "+3V3")

# Speaker amplifier
part("Audio", "MAX98357A", "U3", "MAX98357A", 60.96, 198.12, {
    "VDD": "VSW", "GND": "GND", "PAD": "GND",
    "DIN": "AMP_DIN", "BCLK": "AMP_BCLK", "LRCLK": "AMP_LRC",
    "~{SD_MODE}": "AMP_SD", "OUTP": "SPK_P", "OUTN": "SPK_N",
}, "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm")
res("R10", "100k", 30.48, 220.98, "AMP_SD", "GND")
cap("C10", "100n", 96.52, 220.98, "VSW")
cap("C11", "10u", 106.68, 220.98, "VSW", big=True)
cap("C12", "22u", 116.84, 220.98, "VSW", big=True)
part("Connector_Generic", "Conn_01x02", "J3", "SPEAKER", 111.76, 190.5,
     {"1": "SPK_P", "2": "SPK_N"},
     "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "h")

# Screen socket. Pin order is provisional until the real module is measured.
part("Connector_Generic", "Conn_01x08", "J2", "LCD ST7789", 320.04, 139.7, {
    "1": "GND", "2": "+3V3", "3": "LCD_SCL", "4": "LCD_SDA",
    "5": "LCD_RST", "6": "LCD_DC", "7": "LCD_CS", "8": "LCD_BL",
}, "Connector_JST:JST_PH_S8B-PH-SM4-TB_1x08-1MP_P2.00mm_Horizontal", "h")

# Touch electrode socket
part("Connector_Generic", "Conn_01x02", "J4", "TOUCH PAD", 320.04, 185.42,
     {"1": "TOUCH_PAD"},
     "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "h")
res("R11", "470", 289.56, 187.96, "TOUCH", "TOUCH_PAD")

# Spare socket
part("Connector_Generic", "Conn_01x04", "J5", "SPARE", 320.04, 215.9, {
    "1": "+3V3", "2": "GND", "3": "EXT_IO2", "4": "EXT_IO18",
}, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "h")

# ---------------------------------------------------------------- write file

lib_syms = "".join("\t\t" + text.replace("\n", "\n\t") + "\n"
                   for text, _ in (_sym_cache[k] for k in sorted(_sym_cache)))
doc = ('(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n'
       '\t(uuid "%s")\n\t(paper "A3")\n'
       '\t(title_block (title "BuilderSpace mascot mainboard") (rev "A draft")'
       ' (comment 1 "Generated by gen_schematic.py. Not verified on hardware."))\n'
       '\t(lib_symbols\n%s\t)\n%s'
       '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n'
       % (ROOT_UUID, lib_syms, "".join(out)))
path = os.path.join(HERE, PROJECT + ".kicad_sch")
with open(path, "w", encoding="utf-8") as fh:
    fh.write(doc)
print("wrote", path, "symbols:", sum(1 for s in out if s.startswith("\t(symbol")))
