"""BSM-D10 sketch F: two ordinary jigsaw pieces that plug together, drawn from a few numbers.

usage: python draw_jigsaw.py <out.svg> [check.png]

Each piece is a rounded square with the usual jigsaw features, one per side: a round-headed knob that
is narrower at its root, or the matching socket. Orange has a knob on top and a socket left and right.
Black is orange flipped left-to-right, except that the side facing orange carries a knob instead of a
socket; that knob plugs into orange's right socket. Bottom edges are plain. All sizes in mm.
"""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi

out = sys.argv[1]
BODY = 90.0              # side of the square body
CORNER = 20.0            # corner radius of the body
KNOB_R = 10.0            # radius of a knob's round head
KNOB_OUT = 12.0          # head centre sits this far outside the edge
NECK = 11.0              # width of the knob's neck, narrower than the head so the joint locks
FILLET = 3.0             # radius that rounds every inside corner where a knob meets an edge
GAP = 0.5                # clearance between the two pieces
EYE_W, EYE_H, EYE_DX, EYE_Y = 6.0, 15.0, 8.0, 3.0
PX = 10.0                # raster px per mm

H = BODY / 2
CB = BODY + GAP          # black's centre, measured from orange's centre
xs = np.arange(-H - 40, CB + H + 40, 1 / PX); ys = np.arange(-H - 20, H + 45, 1 / PX)
X, Y = np.meshgrid(xs, ys)


def body(x, y):
    qx, qy = np.abs(x) - (H - CORNER), np.abs(y) - (H - CORNER)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - CORNER < 0


def knob(x, y, ex, ey, dx, dy):
    """Round head on a straight neck; (ex, ey) is the point on the edge it grows from, (dx, dy) the way it points."""
    u = (x - ex) * dx + (y - ey) * dy; v = -(x - ex) * dy + (y - ey) * dx
    return (np.hypot(u - KNOB_OUT, v) < KNOB_R) | ((u > -FILLET - 1) & (u < KNOB_OUT) & (np.abs(v) < NECK / 2))


def grown(mask, r):      # everything within r of the mask
    return ndi.distance_transform_edt(~mask) / PX <= r


def filleted(mask):      # round the inside corners with radius FILLET
    return ndi.distance_transform_edt(grown(mask, FILLET)) / PX > FILLET


# black: body, knob on top, knob on the side facing orange
black_full = filleted(body(X - CB, Y) | knob(X, Y, CB, H, 0, 1) | knob(X, Y, CB - H, 0, -1, 0))
# the neighbours that would sit on the two outer sides, used only to cut the outer sockets
nb_left = filleted((X < -H - GAP) | knob(X, Y, -H - GAP, 0, 1, 0))            # left of orange, knob pointing right
nb_right = filleted((X > CB + H + GAP) | knob(X, Y, CB + H + GAP, 0, -1, 0))  # right of black, knob pointing left
B = black_full & ~grown(nb_right, GAP)
# orange: body and top knob, with a socket wherever a neighbour's knob comes in
O = filleted(body(X, Y) | knob(X, Y, 0, H, 0, 1)) & ~grown(black_full, GAP) & ~grown(nb_left, GAP)


def outline(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :][::3].astype(float)
    return np.c_[xs[0] + c[:, 0] / PX, -(ys[0] + c[:, 1] / PX)]          # mm, y down for drawing


po, pb = outline(O), outline(B)
eyes_o = [(-EYE_DX, -EYE_Y), (EYE_DX, -EYE_Y)]
eyes_b = [(CB - EYE_DX, -EYE_Y), (CB + EYE_DX, -EYE_Y)]
allp = np.vstack([po, pb]); x0, y0 = allp.min(0); x1, y1 = allp.max(0)
K = 3.4; PADX, TOP, ROWGAP, PULL = 90, 130, 170, 190
jw, jh = (x1 - x0) * K, (y1 - y0) * K
Wd = PADX * 2 + jw + PULL; Hd = TOP + jh + ROWGAP + jh + 190
f = 'font-family="Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"'
T = lambda x, y, dx, dy: ((x - x0) * K + dx, (y - y0) * K + dy)


def piece(pts, eyes, dx, dy, fill, stroke, eyefill):
    d = "M" + " L".join("%.1f,%.1f" % T(x, y, dx, dy) for x, y in pts) + " Z"
    s = f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="3" stroke-linejoin="round"/>'
    for cx, cy in eyes:
        ex, ey = T(cx, cy, dx, dy)
        s += f'<rect x="{ex - EYE_W * K / 2:.1f}" y="{ey - EYE_H * K / 2:.1f}" width="{EYE_W * K:.1f}" height="{EYE_H * K:.1f}" rx="{EYE_W * K / 2:.1f}" fill="{eyefill}"/>'
    return s


def both(dy, pull):
    left = PADX + (PULL - pull) / 2
    return piece(po, eyes_o, left, dy, "#F2A23A", "#C97A12", "#3A1B05") + piece(pb, eyes_b, left + pull, dy, "#1B1B1F", "#000", "#F6E3B8")


size = lambda p: (np.ptp(p[:, 0]), np.ptp(p[:, 1]))
(ow, oh), (bw, bh) = size(po), size(pb)
ratio = B.sum() / O.sum()
# measure the side knob on black: narrowest width at its root and widest width of its head
cols = B[:, (xs > CB - H - KNOB_OUT - KNOB_R + 0.3) & (xs < CB - H - FILLET - 0.3)]
rows = np.abs(ys) < KNOB_R + 2
widths = cols[rows].sum(0) / PX
head_w = widths.max(); root_w = widths[np.argmax(widths):].min()
seam_gap = (ndi.distance_transform_edt(~O)[B].min() - 1) / PX
y_a, y_b = TOP, TOP + jh + ROWGAP
lab_y = y_b + jh + 40
cx_o = PADX + (0 - x0) * K; cx_b = PADX + PULL + (CB - x0) * K
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd:.0f} {Hd:.0f}" width="{Wd:.0f}" height="{Hd:.0f}">
<rect width="100%" height="100%" fill="#f4f2ee"/>
<text x="{PADX}" y="50" font-size="24" font-weight="700" fill="#1e2126" {f}>BuilderSpace 吉祥物 · 两块普通拼图，能拼在一起</text>
<text x="{PADX}" y="78" font-size="14" fill="#5b616b" {f}>BSM-D10 草图 F · 正面 · 尺寸暂定，未对实物</text>
<text x="{PADX}" y="{y_a - 14}" font-size="16" font-weight="700" fill="#1e2126" {f}>① 拼在一起</text>
{both(y_a, 0)}
<path d="M{PADX},{y_b - 70} L{Wd - PADX},{y_b - 70}" stroke="#d6d2ca" stroke-width="1.5"/>
<text x="{PADX}" y="{y_b - 14}" font-size="16" font-weight="700" fill="#1e2126" {f}>② 分开，每块都是完整的一块</text>
{both(y_b, PULL)}
<text x="{cx_o:.0f}" y="{lab_y:.0f}" text-anchor="middle" font-size="18" font-weight="700" fill="#1e2126" {f}>橙色</text>
<text x="{cx_o:.0f}" y="{lab_y + 24:.0f}" text-anchor="middle" font-size="14" fill="#5b616b" {f}>ESP32-C3 · 没有屏幕 · 约 {ow:.0f} × {oh:.0f} mm</text>
<text x="{cx_b:.0f}" y="{lab_y:.0f}" text-anchor="middle" font-size="18" font-weight="700" fill="#1e2126" {f}>黑色</text>
<text x="{cx_b:.0f}" y="{lab_y + 24:.0f}" text-anchor="middle" font-size="14" fill="#5b616b" {f}>ESP32-S3 · 有屏幕 · 约 {bw:.0f} × {bh:.0f} mm</text>
<text x="{PADX}" y="{Hd - 54}" font-size="13" fill="#7a7f88" {f}>每块是圆角方形，头顶一个凸起，底边是平的。黑色朝橙色那一边的凸起插进橙色的凹口：圆头宽 {head_w:.0f} mm，根部 {root_w:.0f} mm，缝隙 {GAP} mm。</text>
<text x="{PADX}" y="{Hd - 30}" font-size="13" fill="#7a7f88" {f}>黑色是橙色左右翻转，只有接缝这一边不同：橙色是凹口，黑色是凸起。两块外侧各留一个凹口。</text>
</svg>'''
open(out, "w", encoding="utf-8").write(svg)
print(f"orange {ow:.1f}x{oh:.1f} mm, black {bw:.1f}x{bh:.1f} mm, area black/orange {ratio:.3f}, overlap {int((O & B).sum())}, "
      f"knob head {head_w:.1f} mm, root {root_w:.1f} mm, smallest gap between pieces {seam_gap:.2f} mm")
if len(sys.argv) > 2:
    chk = np.full((int(Hd), int(Wd), 3), 240, np.uint8)
    for dy, pull in ((y_a, 0), (y_b, PULL)):
        left = PADX + (PULL - pull) / 2
        for pts, eyes, dx, col, ecol in ((po, eyes_o, left, (58, 162, 242), (5, 27, 58)), (pb, eyes_b, left + pull, (31, 27, 27), (184, 227, 246))):
            cv2.fillPoly(chk, [np.array([T(x, y, dx, dy) for x, y in pts], np.int32)], col)
            for cx, cy in eyes:
                ex, ey = T(cx, cy, dx, dy)
                cv2.rectangle(chk, (int(ex - EYE_W * K / 2), int(ey - EYE_H * K / 2)), (int(ex + EYE_W * K / 2), int(ey + EYE_H * K / 2)), ecol, -1)
    cv2.imwrite(sys.argv[2], chk)
