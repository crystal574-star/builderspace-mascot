"""BSM-D10: add the openings, screw posts and the inner tray to the hollow yellow piece.

usage: python build_parts.py <mesh.npz from build_piece.py> <shell folder from build_shell.py> <out folder> [plan.png]
writes yellow-front.stl, yellow-back.stl, yellow-tray.stl (mm, assembled position, face towards +z)

Front half: two eye windows (the screen sits behind them), a microphone hole, four posts for the
closing screws. Back half: speaker holes with a ring that locates the speaker, four posts with sunk
holes for the closing screws, four holes for the tray screws. Both: a notch on the joint at the
bottom for the USB cable. Tray: a flat plate with a grid of holes for cable ties, standing on four
feet shaped to the back wall, screwed on from outside the back.
Positions are in mm at the size being built (about 140 mm wide); part sizes behind them are typical
ones, not measured.
"""
import sys, os
import numpy as np
import trimesh
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from scipy import ndimage as ndi

mesh_path, shell_dir, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
SPEAKER = (-46.0, 8.0)   # centre of the speaker, on the back wall
SPEAKER_D = 28.0
MIC = (-29.0, -62.0)     # microphone hole, on the front
SCREEN = (6.0, 1.0, 60.0, 36.0)       # screen board behind the eyes: centre x, y, width, height (kept clear of posts)
BOARD_ZONE = (71.0, 30.0)             # tray area for the main board lying across, as low in the body as it fits
AUX_ZONE = (56.0, 30.0)               # tray area above it for the amp and spare parts; made narrower if the body is
TRAY_GAP, TRAY_T = 2.0, 1.6           # plate's clearance above the deepest point of the back wall, and its thickness
EAR = 7.5                             # width of the tabs at the board's two ends that take the tray screws
SCREW_PILOT, SCREW_CLEAR, SCREW_HEAD = 2.6, 3.4, 6.5   # M3 self-tapping: hole it bites into, hole it passes through, room for its head
USB_D = 5.5              # notch for the USB cable

z, s = np.load(mesh_path), np.load(os.path.join(shell_dir, "shell.npz"))
P, tri, h, N = z["sheet_pts"], z["sheet_tri"], z["sheet_h"], int(z["n_outline"])
solid = trimesh.Trimesh(z["verts"], z["faces"], process=False)
inner_f, inner_b = s["inner_front"], s["inner_back"]
back_id = np.arange(len(P)); back_id[N:] = len(P) + np.arange(len(P) - N)
cavity = trimesh.Trimesh(np.vstack([inner_f, inner_b[N:]]), np.vstack([tri, back_id[tri][:, ::-1]]), process=False)
front = trimesh.load(os.path.join(shell_dir, "shell-front.stl"))
back = trimesh.load(os.path.join(shell_dir, "shell-back.stl"))
assert solid.is_watertight and cavity.is_watertight and front.is_watertight and back.is_watertight

zb_in = LinearNDInterpolator(inner_b[:, :2], inner_b[:, 2])      # height of the inside of the back wall (negative)
zf_in = LinearNDInterpolator(inner_f[:, :2], inner_f[:, 2])
zb_out = LinearNDInterpolator(P, -h)                            # outside of the back wall
wall = cKDTree(inner_f[:N, :2])                                 # the cavity's outline on the middle plane

U = lambda *m: trimesh.boolean.union(list(m), engine="manifold")
D = lambda a, *b: trimesh.boolean.difference([a, *b], engine="manifold")
I = lambda a, b: trimesh.boolean.intersection([a, b], engine="manifold")


def cyl(x, y, z0, z1, d, sections=40):
    c = trimesh.creation.cylinder(radius=d / 2, height=z1 - z0, sections=sections)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c


def capsule(cx, cy, w, hgt, z0, z1, n=24):
    """Upright capsule-shaped bar, for the eye windows."""
    a = np.linspace(0, np.pi, n)
    top = np.c_[cx + w / 2 * np.cos(a), cy + (hgt - w) / 2 + w / 2 * np.sin(a)]
    bot = np.c_[cx - w / 2 * np.cos(a), cy - (hgt - w) / 2 - w / 2 * np.sin(a)]
    ring = np.vstack([top, bot]); m = len(ring)
    v = np.vstack([np.c_[ring, np.full(m, z0)], np.c_[ring, np.full(m, z1)], [[cx, cy, z0], [cx, cy, z1]]])
    j = (np.arange(m) + 1) % m; i = np.arange(m)
    f = np.vstack([np.c_[i, j, j + m], np.c_[i, j + m, i + m], np.c_[j, i, np.full(m, 2 * m)], np.c_[i + m, j + m, np.full(m, 2 * m + 1)]])
    t = trimesh.Trimesh(v, f); trimesh.repair.fix_normals(t)
    return t


# --- where things go ---------------------------------------------------------------------------------------
gx, gy = np.meshgrid(np.arange(P[:, 0].min(), P[:, 0].max(), 0.5), np.arange(P[:, 1].min(), P[:, 1].max(), 0.5))
ZB, ZF = zb_in(gx, gy), zf_in(gx, gy)
depth = np.nan_to_num(ZF - ZB, nan=0.0)                         # room front to back at each spot

# tray: a plate just above the back wall. It may only go where the wall is below it, 1.5 mm away from the side walls.
z1t = np.nanmin(ZB) + TRAY_GAP                                  # underside of the plate
clear = ndi.binary_erosion(np.nan_to_num(ZB, nan=99.0) <= z1t - 0.3, structure=np.ones((7, 7)))
xs, ys = gx[0], gy[:, 0]


def room(w, hgt):
    """Cells where a w x hgt box centred there lies wholly in the clear area."""
    return ndi.binary_erosion(clear, structure=np.ones((int(round(hgt / 0.5)) | 1, int(round(w / 0.5)) | 1)))


def box_clear(a, b, c, e):
    m = (gx >= a) & (gx <= c) & (gy >= b) & (gy <= e)
    return bool(clear[m].all())


ok = room(BOARD_ZONE[0] + 2 * EAR, 12.0)                         # a strip wide enough for the board and both tabs
r, c = np.nonzero(ok)
low = r == r.min()                                               # as low as it goes, centred sideways
bx, tab_y = float(xs[int(np.median(c[low]))]), float(ys[r.min()])
by = tab_y - 6.0 + BOARD_ZONE[1] / 2                             # board zone starts level with the bottom of the tabs
while not box_clear(bx - BOARD_ZONE[0] / 2, by - BOARD_ZONE[1] / 2, bx + BOARD_ZONE[0] / 2, by + BOARD_ZONE[1] / 2):
    by += 0.5; tab_y += 0.5
    assert by < 0, "no room for the main board on the tray"
tab_y = next(ty for ty in np.arange(tab_y, by + BOARD_ZONE[1] / 2 - 6, 0.5)
             if box_clear(bx - BOARD_ZONE[0] / 2 - EAR, ty - 6, bx + BOARD_ZONE[0] / 2 + EAR, ty + 6))
ay0 = by + BOARD_ZONE[1] / 2                                     # the second area sits on top of the board zone
aw = next(w for w in np.arange(AUX_ZONE[0], 20, -1.0) if box_clear(bx - w / 2, ay0 - 1, bx + w / 2, ay0 + AUX_ZONE[1]))
tray_boxes = [(bx - BOARD_ZONE[0] / 2 - EAR, tab_y - 6, bx + BOARD_ZONE[0] / 2 + EAR, tab_y + 6),
              (bx - BOARD_ZONE[0] / 2, by - BOARD_ZONE[1] / 2, bx + BOARD_ZONE[0] / 2, ay0),
              (bx - aw / 2, ay0 - 0.5, bx + aw / 2, ay0 + AUX_ZONE[1])]
tray_screws = [(bx - BOARD_ZONE[0] / 2 - EAR / 2, tab_y), (bx + BOARD_ZONE[0] / 2 + EAR / 2, tab_y), (bx, ay0 + AUX_ZONE[1] - 4.0)]
on_tray = np.zeros_like(clear)
for a_, b_, c_, e_ in tray_boxes:
    on_tray |= (gx >= a_) & (gx <= c_) & (gy >= b_) & (gy <= e_)
print(f"tray: board area {BOARD_ZONE[0]:.0f} x {BOARD_ZONE[1]:.0f} mm centred ({bx:.0f}, {by:.0f}), second area {aw:.0f} x {AUX_ZONE[1]:.0f} above it, "
      f"screws at " + ", ".join(f"({a_:.0f}, {b_:.0f})" for a_, b_ in tray_screws)
      + f"; underside {z1t - np.nanmax(ZB[on_tray]):.1f} to {z1t - np.nanmin(ZB[on_tray]):.1f} mm above the back wall; "
      f"room above the plate {np.nanmin(ZF[on_tray]) - z1t - TRAY_T:.1f} to {np.nanmax(ZF[on_tray]) - z1t - TRAY_T:.1f} mm")

# USB notch: the top of the arch between the two feet
low = np.nonzero(P[:N, 1] < 0.5 * P[:N, 1].min())[0]
flat = low[np.abs(z["outline_in"][low, 0]) < 0.15]              # outline runs level there: foot bottoms and the top of the arch
usb = P[flat[np.argmax(P[flat, 1])]]

# closing screws: four spots well inside, clear of everything else, as far apart as possible
cand = np.c_[gx.ravel(), gy.ravel()][::1]
ok = (depth.ravel() >= 26) & (wall.query(cand)[0] >= 8.5)
sx, sy, sw, sh = SCREEN
ok &= ~((np.abs(cand[:, 0] - sx) < sw / 2 + 7) & (np.abs(cand[:, 1] - sy) < sh / 2 + 7))
ok &= ~ndi.binary_dilation(on_tray, structure=np.ones((29, 29))).ravel()      # 7 mm clear of the tray
ok &= np.hypot(cand[:, 0] - SPEAKER[0], cand[:, 1] - SPEAKER[1]) > SPEAKER_D / 2 + 8
ok &= np.hypot(cand[:, 0] - MIC[0], cand[:, 1] - MIC[1]) > 12
ok &= ~((np.abs(cand[:, 0] - usb[0]) < 9) & (cand[:, 1] < usb[1] + 22))
cand = cand[ok]
posts = [cand[np.argmax(cand[:, 1])]]
for _ in range(3):
    dmin = np.min([np.hypot(*(cand - p).T) for p in posts], axis=0)
    posts.append(cand[np.argmax(dmin)])
print("closing screws at", ", ".join(f"({p[0]:.0f}, {p[1]:.0f})" for p in posts), "| USB notch at (%.0f, %.0f)" % tuple(usb),
      "| eyes", ", ".join(f"({e[0]:.1f}, {e[1]:.1f}) {e[2]:.1f} x {e[3]:.1f}" for e in z["eyes"]))

# --- front half ---------------------------------------------------------------------------------------------
BIG = 80.0
f_posts = I(U(*[cyl(px, py, 0.05, BIG, 8.0) for px, py in posts]), solid)
cuts = [capsule(e[0], e[1], e[2], e[3], 1.0, BIG) for e in z["eyes"]]
cuts.append(cyl(MIC[0], MIC[1], 1.0, BIG, 2.0, 24))
usb_cut = cyl(0, 0, -7, 7, USB_D); usb_cut.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
usb_cut.apply_translation([usb[0], usb[1], 0])
cuts.append(usb_cut)
cuts += [cyl(px, py, -1, 9.5, SCREW_PILOT, 24) for px, py in posts]
front2 = D(U(front, f_posts), *cuts)

# --- back half ----------------------------------------------------------------------------------------------
b_posts = I(U(*[cyl(px, py, -BIG, 0, 9.5) for px, py in posts]), solid)
ring_top = np.nanmax(ZB[np.hypot(gx - SPEAKER[0], gy - SPEAKER[1]) < SPEAKER_D / 2 + 1.6]) + 3.0
ring = I(D(cyl(*SPEAKER, -BIG, ring_top, SPEAKER_D + 0.6 + 2.6, 96), cyl(*SPEAKER, -BIG - 1, ring_top + 1, SPEAKER_D + 0.6, 96)), solid)
cuts = [usb_cut]
pitch = 3.4
for i in range(-4, 5):                                          # speaker holes in a honeycomb pattern
    for j in range(-4, 5):
        hx, hy = (i + 0.5 * (j % 2)) * pitch, j * pitch * 0.866
        if np.hypot(hx, hy) <= 10.5:
            cuts.append(cyl(SPEAKER[0] + hx, SPEAKER[1] + hy, -BIG, 0, 1.6, 16))
n_holes = len(cuts) - 1
for px, py in posts:                                            # closing screws: head sits deep in a well, 5 mm of post under it
    cuts += [cyl(px, py, -BIG, -5.0, SCREW_HEAD, 32), cyl(px, py, -6, 1, SCREW_CLEAR, 24)]
for px, py in tray_screws:                                      # tray screws: through the wall, head sunk 1 mm
    zo = float(zb_out(px, py))
    cuts += [cyl(px, py, -BIG, z1t, SCREW_CLEAR, 24), cyl(px, py, -BIG, zo + 1.0, SCREW_HEAD, 32)]
back2 = D(U(back, b_posts, ring), *cuts)

# --- tray ----------------------------------------------------------------------------------------------------
def slab(a, b, c, e):
    m = trimesh.creation.box(extents=[c - a, e - b, TRAY_T]); m.apply_translation([(a + c) / 2, (b + e) / 2, z1t + TRAY_T / 2])
    return m


plate = U(*[slab(*bxs) for bxs in tray_boxes])
feet = I(U(*[cyl(px, py, -BIG, z1t + 0.1, 7.0) for px, py in tray_screws]), cavity)
tops = [cyl(px, py, z1t + TRAY_T - 0.1, z1t + TRAY_T + 4.0, 7.0) for px, py in tray_screws]
cuts = [cyl(px, py, -BIG, BIG, SCREW_PILOT, 24) for px, py in tray_screws]
for hx in np.arange(gx.min(), gx.max(), 8.0):                    # holes for cable ties, kept 3 mm inside the plate's edge
    for hy in np.arange(gy.min(), gy.max(), 8.0):
        near = (np.abs(gx - hx) <= 4.6) & (np.abs(gy - hy) <= 4.6)
        if on_tray[near].all() and near.any() and min(np.hypot(hx - a_, hy - b_) for a_, b_ in tray_screws) > 7:
            cuts.append(cyl(hx, hy, z1t - 1, z1t + TRAY_T + 1, 3.2, 20))
n_ties = len(cuts) - len(tray_screws)
tray = D(U(plate, feet, *tops), *cuts)
foot_h = [z1t - float(zb_in(px, py)) for px, py in tray_screws]

os.makedirs(outdir, exist_ok=True)
for name, m in (("front", front2), ("back", back2), ("tray", tray)):
    assert m.is_watertight and m.volume > 0, f"{name} is not a closed solid"
    m.export(os.path.join(outdir, f"yellow-{name}.stl"))
    print(f"{name}: closed solid, {len(m.faces)} triangles, {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.1f} mm, "
          f"{m.volume / 1000:.1f} cm3 (about {m.volume / 1000 * 1.24:.0f} g in PLA), pieces: {len(m.split(only_watertight=False))}")
print(f"overlap front/back {I(front2, back2).volume:.2f} mm3, tray/back {I(tray, back2).volume:.2f} mm3, tray/front {I(tray, front2).volume:.2f} mm3; "
      f"tray sticks out of the cavity by {D(tray, cavity).volume:.2f} mm3")
print(f"tray: {n_ties} tie holes; speaker: {n_holes} holes of 1.6 mm, ring inside {SPEAKER_D + 0.6:.1f} mm; tray feet {min(foot_h):.1f} to {max(foot_h):.1f} mm tall; "
      f"tray screws bite through {min(foot_h) + TRAY_T + 4:.1f} mm or more of plastic")

if len(sys.argv) > 4:                                            # plan, seen from the front
    from PIL import Image, ImageDraw, ImageFont
    S, pad = 6, 40
    bx0, by0 = gx.min(), gy.min()
    W_, H_ = int((gx.max() - bx0) * S) + 2 * pad, int((gy.max() - by0) * S) + 2 * pad + 50
    img = Image.new("RGB", (W_, H_), (250, 248, 244)); dr = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20); small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    T = lambda x, y: (pad + (x - bx0) * S, H_ - 50 - pad - (y - by0) * S)
    dr.polygon([T(*p) for p in P[:N]], fill=(246, 178, 74))
    dr.polygon([T(*p) for p in inner_f[:N, :2]], fill=(255, 236, 190))

    def rect(a, b, c, e, col, label, where="tl"):
        (p, q), (r, t_) = T(a, e), T(c, b)
        dr.rectangle([p, q, r, t_], outline=col, width=3)
        dr.text((p + 5, q + 3) if where == "tl" else (p + 5, t_ - 26), label, fill=col, font=small)

    def dot(x, y, d, col, label, fill=None):
        (p, q), (r, t_) = T(x - d / 2, y + d / 2), T(x + d / 2, y - d / 2)
        dr.ellipse([p, q, r, t_], outline=col, width=3, fill=fill)
        if label: dr.text((r + 4, q - 4), label, fill=col, font=small)

    rect(sx - sw / 2, sy - sh / 2, sx + sw / 2, sy + sh / 2, (40, 40, 40), "屏幕（贴在脸后面）", "bl")
    for i, bxs in enumerate(tray_boxes[1:]):
        rect(*bxs, (40, 100, 210), ("托板：主板横放在这里", "托板：功放等")[i])
    dot(*SPEAKER, SPEAKER_D, (30, 140, 70), "喇叭，孔开在背面")
    dot(*MIC, 2.0 + 4, (150, 60, 160), "麦克风孔")
    for i, (px, py) in enumerate(posts): dot(px, py, 8.0, (190, 60, 40), "合壳螺丝" if i == 0 else "")
    for i, (px, py) in enumerate(tray_screws): dot(px, py, 7.0, (40, 100, 210), "")
    dot(usb[0], usb[1], USB_D, (90, 90, 90), "USB 线缺口")
    for e in z["eyes"]:
        (p, q), (r, t_) = T(e[0] - e[2] / 2, e[1] + e[3] / 2), T(e[0] + e[2] / 2, e[1] - e[3] / 2)
        dr.rounded_rectangle([p, q, r, t_], radius=e[2] * S / 2, fill=(40, 20, 6))
    dr.text((pad, H_ - 62), "从正面看 · %.0f × %.0f × %.0f mm · 浅色是壳内空间 · 红圈是合壳螺丝，蓝圈是托板螺丝" % (np.ptp(P[:, 0]), np.ptp(P[:, 1]), 2 * h.max()), fill=(40, 40, 40), font=font)
    img.save(sys.argv[4])
