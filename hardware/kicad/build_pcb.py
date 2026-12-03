#!/usr/bin/env python3
"""Build mascot-mainboard.kicad_pcb: board outline, part placement, nets, ground pours.

Run with KiCad's own Python (it provides the pcbnew module):
  KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
  $KPY hardware/kicad/build_pcb.py
Reads the net list exported from mascot-mainboard.kicad_sch. Does not route tracks.
Draft only: nothing here has been verified on real hardware.
"""
import os
import subprocess
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
APP = "/Applications/KiCad/KiCad.app/Contents/"
FPDIR = APP + "SharedSupport/footprints/"
CLI = APP + "MacOS/kicad-cli"
SCH = os.path.join(HERE, "mascot-mainboard.kicad_sch")
PCB = os.path.join(HERE, "mascot-mainboard.kicad_pcb")
NET = os.path.join(HERE, "mascot-mainboard.net.xml")

OX, OY = 100.0, 100.0          # board origin (top-left corner) on the sheet, mm
W, H = 52.0, 42.0              # board size, mm

# ref: (x, y, rotation) in mm from the board's top-left corner
PLACE = {
    "U1": (13.5, 6.75, 0),      # antenna overhangs the top edge
    "C2": (1.7, 3.6, 90), "C3": (1.7, 7.4, 90),
    "R1": (1.7, 11.0, 90), "C1": (1.7, 14.4, 90),
    "SW3": (27.1, 5.6, 90), "SW2": (27.1, 15.4, 90),
    "TP1": (24.0, 22.4, 0), "TP2": (27.0, 22.4, 0),
    # bottom edge sockets
    "J6": (6.0, 36.9, 0), "J1": (17.2, 38.3, 0), "J3": (27.8, 36.9, 0), "J4": (39.5, 36.9, 0),
    # right edge
    "J2": (46.9, 13.0, 90), "J5": (48.6, 26.6, 0),
    # charger and USB protection
    "U4": (5.0, 24.8, 0), "C4": (11.0, 22.4, 0), "R4": (11.0, 24.6, 0), "C5": (11.0, 26.8, 0),
    "LED2": (2.6, 29.6, 0), "R5": (6.4, 29.6, 0),
    "R2": (15.0, 22.4, 0), "R3": (15.0, 24.4, 0), "D1": (16.0, 29.4, 0),
    # battery protection
    "U5": (20.6, 25.6, 0), "Q2": (20.6, 29.6, 0), "R13": (20.6, 22.0, 0),
    "R14": (15.0, 26.4, 0), "R15": (24.3, 26.0, 0),
    "R12": (10.6, 29.2, 0), "C13": (10.6, 31.0, 0),
    # power path and regulator
    "SW1": (35.0, 3.7, 180), "D2": (37.0, 8.4, 0),
    "Q1": (33.6, 12.3, 0), "R6": (38.2, 11.8, 0),
    "U2": (34.0, 16.4, 0), "C6": (38.6, 14.4, 0), "C7": (38.6, 17.4, 0),
    "R8": (33.0, 20.4, 0), "R9": (36.4, 20.4, 0), "C8": (39.8, 20.4, 0),
    "LED1": (39.8, 22.8, 0), "R7": (36.4, 22.8, 0),
    # audio
    "U3": (29.0, 27.4, 0), "C10": (33.6, 25.6, 0), "C11": (33.6, 27.8, 0), "C12": (33.6, 30.2, 0),
    "R10": (24.6, 30.4, 0),
    "MK1": (39.2, 26.8, 0), "C9": (39.6, 30.4, 0),
    "R11": (44.4, 30.4, 0),
}


POWER_NETS = ["+3V3", "/VBUS", "/VBAT", "/VSYS", "/VSW", "/BAT_N", "/PROT_D", "/SPK_P", "/SPK_N"]


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def main():
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", NET, SCH],
                   check=True, capture_output=True)
    root = ET.parse(NET).getroot()
    comps = {c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
             for c in root.iter("comp")}
    pad_net = {}
    for n in root.iter("net"):
        for node in n.findall("node"):
            pad_net[(node.get("ref"), node.get("pin"))] = n.get("name")
    os.remove(NET)

    board = pcbnew.NewBoard(PCB)
    nets = {}
    for name in sorted(set(pad_net.values())):
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        nets[name] = item

    # design rules: widths in mm. Power nets get wider tracks.
    bds = board.GetDesignSettings()
    bds.m_MinThroughDrill = mm(0.3)
    bds.m_TrackMinWidth = mm(0.15)
    bds.m_MinClearance = mm(0.15)
    ns = bds.m_NetSettings
    default = ns.GetDefaultNetclass()
    default.SetTrackWidth(mm(0.2))
    default.SetClearance(mm(0.2))
    default.SetViaDiameter(mm(0.6))
    default.SetViaDrill(mm(0.3))
    power = pcbnew.NETCLASS("Power")
    power.SetTrackWidth(mm(0.5))
    power.SetClearance(mm(0.2))
    power.SetViaDiameter(mm(0.8))
    power.SetViaDrill(mm(0.4))
    ns.SetNetclass("Power", power)
    ground = pcbnew.NETCLASS("Ground")
    ground.SetTrackWidth(mm(0.3))
    ground.SetClearance(mm(0.2))
    ground.SetViaDiameter(mm(0.6))
    ground.SetViaDrill(mm(0.3))
    ns.SetNetclass("Ground", ground)
    ns.SetNetclassPatternAssignment("GND", "Ground")
    for name in POWER_NETS:
        ns.SetNetclassPatternAssignment(name, "Power")

    missing = [r for r in comps if r not in PLACE]
    if missing:
        raise SystemExit("no position for: %s" % missing)

    for ref, (value, fpname) in sorted(comps.items()):
        lib, name = fpname.split(":")
        fp = pcbnew.FootprintLoad(FPDIR + lib + ".pretty", name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        x, y, rot = PLACE[ref]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            if 0 < pad.GetDrillSize().x < mm(0.3):      # factory minimum hole
                pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.3), mm(0.3)))
                if pad.GetSize().x < mm(0.6):
                    pad.SetSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
            net = pad_net.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(nets[net])

    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pt(0, 0))
    edge.SetEnd(pt(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(0.1))
    board.Add(edge)

    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetNet(nets["GND"])
        zone.SetLayer(layer)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            outline.Append(mm(OX + x), mm(OY + y))
        zone.SetLocalClearance(mm(0.25))
        zone.SetMinThickness(mm(0.25))
        board.Add(zone)

    # keep tracks, vias and pours away from the board edges (0.6 mm; the top edge is next to the antenna)
    m = 0.6
    for x0, y0, x1, y1 in ((0, 0, W, m), (0, H - m, W, H), (0, 0, m, H), (W - m, 0, W, H)):
        keep = pcbnew.ZONE(board)
        keep.SetIsRuleArea(True)
        keep.SetDoNotAllowTracks(True)
        keep.SetDoNotAllowVias(True)
        keep.SetDoNotAllowZoneFills(True)
        keep.SetDoNotAllowPads(False)
        keep.SetDoNotAllowFootprints(False)
        keep.SetLayerSet(pcbnew.LSET.AllCuMask())
        o = keep.Outline()
        o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(mm(OX + x), mm(OY + y))
        board.Add(keep)

    pcbnew.SaveBoard(PCB, board)
    print("wrote", PCB, "footprints:", len(comps), "nets:", len(nets))


if __name__ == "__main__":
    main()
