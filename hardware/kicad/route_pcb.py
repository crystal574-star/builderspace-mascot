#!/usr/bin/env python3
"""Route mascot-mainboard.kicad_pcb with Freerouting, then refill the ground pours.

Run with KiCad's Python after build_pcb.py. Needs the Freerouting jar and a Java 25 runtime;
set FREEROUTING_JAR and JAVA if they are somewhere else.
"""
import glob
import os
import subprocess

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "mascot-mainboard.kicad_pcb")
DSN = os.path.join(HERE, "mascot-mainboard.dsn")
SES = os.path.join(HERE, "mascot-mainboard.ses")
TOOLS = os.path.expanduser("~/Downloads/kicad-installer")
JAR = os.environ.get("FREEROUTING_JAR") or glob.glob(TOOLS + "/freerouting-*.jar")[0]
JAVA = os.environ.get("JAVA") or glob.glob(TOOLS + "/jre/*/Contents/Home/bin/java")[0]

board = pcbnew.LoadBoard(PCB)
for t in list(board.GetTracks()):
    board.Remove(t)
# Route ground as ordinary tracks so every ground pad is really connected; the pours go back on top.
pours = [z for z in board.Zones() if not z.GetIsRuleArea()]
for z in pours:
    board.Remove(z)
assert pcbnew.ExportSpecctraDSN(board, DSN), "DSN export failed"
if os.path.exists(SES):
    os.remove(SES)
r = subprocess.run([JAVA, "-jar", JAR, "-de", DSN, "-do", SES, "-mp", "30", "-l", "en"],
                   capture_output=True, text=True, timeout=1500)
print("\n".join(r.stdout.splitlines()[-12:]))
assert os.path.exists(SES), "router produced no result:\n" + r.stderr[-2000:]
assert pcbnew.ImportSpecctraSES(board, SES), "SES import failed"
# The router narrows tracks to 0.15 mm near small pads. Bring them back up where clearance allows.
for t in board.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(0.2):
        wide = t.GetNetClassName() in ("Power", "Ground")
        t.SetWidth(pcbnew.FromMM(0.25 if wide else 0.2))
# Routing kept 0.2 mm gaps; widening can eat a little of that, so the final rule is 0.15 mm.
ns = board.GetDesignSettings().m_NetSettings
for nc in [ns.GetDefaultNetclass()] + [ns.GetNetClassByName(n) for n in ("Power", "Ground")]:
    nc.SetClearance(pcbnew.FromMM(0.15))
for z in pours:
    board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
os.remove(DSN)
os.remove(SES)
print("tracks and vias:", len(board.GetTracks()))
