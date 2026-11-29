"""Draw the two mascot pieces apart, each as a complete piece, as a simple SVG sheet.

usage: python draw_pieces.py <logo image> <out.svg> [mm_per_px]
Orange keeps the outline traced from the logo. Black is hidden behind orange on its left side in the
logo, so its visible right half is mirrored about the centre line of its eyes to make a whole piece.
"""
import sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1], sys.argv[2]
MM = float(sys.argv[3]) if len(sys.argv) > 3 else 0.13

rgba = Image.open(src).convert("RGBA")
im = np.asarray(Image.alpha_composite(Image.new("RGBA", rgba.size, (255, 255, 255, 255)), rgba).convert("RGB")).astype(np.int32)
H, W, _ = im.shape
r, g, b = im[..., 0], im[..., 1], im[..., 2]
luma = (r * 299 + g * 587 + b * 114) // 1000
crop = np.zeros((H, W), bool); crop[: int(H * 0.70)] = True


def largest(m):
    lab, n = ndi.label(m)
    return m if n == 0 else lab == (1 + int(np.argmax(ndi.sum(m, lab, range(1, n + 1)))))


def disk(rad):
    return np.hypot(*np.mgrid[-rad:rad + 1, -rad:rad + 1]) <= rad


def rounded(m, rad, sigma):
    m = ndi.binary_closing(np.pad(m, 40), structure=disk(26))[40:-40, 40:-40]   # fill small nicks
    m = largest(ndi.binary_opening(m, structure=disk(rad)))
    return ndi.gaussian_filter(m.astype(float), sigma) > 0.5


def eyes_of(m, bright):
    inner = ndi.binary_erosion(m, iterations=25)
    lab, n = ndi.label(ndi.binary_opening(((luma > 170) if bright else (luma < 90)) & inner, iterations=2))
    found = []
    for i in range(1, n + 1):
        yy, xx = np.nonzero(lab == i)
        if yy.size >= 400:
            found.append((yy.size, float(xx.mean()), float(yy.mean()), int(np.ptp(xx)) + 1, int(np.ptp(yy)) + 1))
    return sorted(sorted(found, reverse=True)[:2], key=lambda e: e[1])


sil = ndi.binary_fill_holes(largest(ndi.binary_closing((b < 205) & crop, iterations=3)))
warm = sil & ((r - b) > 60) & (luma >= 105)
score = ndi.gaussian_filter(warm.astype(float) - (sil & (luma < 105)).astype(float), 9.0)
black_seen = ndi.binary_fill_holes(largest(ndi.binary_opening(sil & (score < 0), iterations=6))) & sil
orange_seen = ndi.binary_fill_holes(largest(ndi.binary_opening(sil & ~black_seen, iterations=10))) & sil

orange_eyes = eyes_of(orange_seen, bright=False)
black_eyes = eyes_of(black_seen, bright=True)

orange = rounded(orange_seen, 36, 12.0)
axis = int(round((black_eyes[0][1] + black_eyes[1][1]) / 2))       # centre line of the black piece
half = black_seen[:, axis:]
span = min(half.shape[1], axis)
black = np.zeros_like(black_seen)
black[:, axis:axis + span] = half[:, :span]
black[:, axis - span + 1:axis + 1] = half[:, :span][:, ::-1]
black = rounded(ndi.binary_fill_holes(black), 24, 10.0)
if len(sys.argv) > 5:  # optional: dump the two whole-piece masks for other tools
    np.savez_compressed(sys.argv[5], orange=orange, black=black, orange_eyes=np.array(orange_eyes), black_eyes=np.array(black_eyes))


def outline(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return max(cs, key=cv2.contourArea)[:, 0, :][::5].astype(float)


def bbox(pts):
    return pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()


po, pb = outline(orange), outline(black)
ox0, oy0, ox1, oy1 = bbox(po); bx0, by0, bx1, by1 = bbox(pb)
K = 0.42                      # drawing px per image px
GAP, PADX, TOP = 150, 110, 150
ow, oh, bw, bh = (ox1 - ox0) * K, (oy1 - oy0) * K, (bx1 - bx0) * K, (by1 - by0) * K
base = TOP + max(oh, bh)      # both pieces stand on the same line
Wd = PADX * 2 + ow + GAP + bw
Hd = base + 190


def place(pts, x0, y1, left):
    return np.c_[(pts[:, 0] - x0) * K + left, (pts[:, 1] - y1) * K + base]


def path(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def eye_rects(eyes, x0, y1, left, fill):
    s = ""
    for _, cx, cy, w, h in eyes:
        x, y = (cx - x0) * K + left, (cy - y1) * K + base
        s += f'<rect x="{x - w * K / 2:.1f}" y="{y - h * K / 2:.1f}" width="{w * K:.1f}" height="{h * K:.1f}" rx="{w * K / 2:.1f}" fill="{fill}"/>'
    return s


lo, lb = PADX, PADX + ow + GAP
f = 'font-family="Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"'


def dim_h(x0, x1, y, text):
    return (f'<g stroke="#8a8f98" stroke-width="1.2" fill="none"><path d="M{x0:.1f},{y} L{x1:.1f},{y}"/><path d="M{x0:.1f},{y - 6} L{x0:.1f},{y + 6}"/><path d="M{x1:.1f},{y - 6} L{x1:.1f},{y + 6}"/></g>'
            f'<text x="{(x0 + x1) / 2:.1f}" y="{y + 20}" text-anchor="middle" font-size="14" fill="#5b616b" {f}>{text}</text>')


def dim_v(x, y0, y1, text):
    return (f'<g stroke="#8a8f98" stroke-width="1.2" fill="none"><path d="M{x},{y0:.1f} L{x},{y1:.1f}"/><path d="M{x - 6},{y0:.1f} L{x + 6},{y0:.1f}"/><path d="M{x - 6},{y1:.1f} L{x + 6},{y1:.1f}"/></g>'
            f'<text x="{x - 10}" y="{(y0 + y1) / 2:.1f}" text-anchor="middle" font-size="14" fill="#5b616b" transform="rotate(-90 {x - 10} {(y0 + y1) / 2:.1f})" {f}>{text}</text>')


mm = lambda px: f"约 {px * MM:.0f} mm"
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd:.0f} {Hd:.0f}" width="{Wd:.0f}" height="{Hd:.0f}">
<rect width="100%" height="100%" fill="#f4f2ee"/>
<text x="{PADX}" y="52" font-size="24" font-weight="700" fill="#1e2126" {f}>BuilderSpace 吉祥物 · 两块分开的样子</text>
<text x="{PADX}" y="80" font-size="14" fill="#5b616b" {f}>BSM-D10 草图 A · 两块各自是完整的拼图 · 尺寸暂定，未对实物</text>
<path d="M{PADX - 40},{base + 1} L{Wd - PADX + 40},{base + 1}" stroke="#c9c5bd" stroke-width="2"/>
<path d="{path(place(po, ox0, oy1, lo))}" fill="#F2A23A" stroke="#C97A12" stroke-width="3" stroke-linejoin="round"/>
{eye_rects(orange_eyes, ox0, oy1, lo, "#3A1B05")}
<path d="{path(place(pb, bx0, by1, lb))}" fill="#1B1B1F" stroke="#000000" stroke-width="3" stroke-linejoin="round"/>
{eye_rects(black_eyes, bx0, by1, lb, "#F6E3B8")}
{dim_h(lo, lo + ow, base + 34, mm(ox1 - ox0))}
{dim_h(lb, lb + bw, base + 34, mm(bx1 - bx0))}
{dim_v(lo - 34, base - oh, base, mm(oy1 - oy0))}
{dim_v(lb + bw + 50, base - bh, base, mm(by1 - by0))}
<text x="{lo + ow / 2:.1f}" y="{base + 92}" text-anchor="middle" font-size="18" font-weight="700" fill="#1e2126" {f}>橙色</text>
<text x="{lo + ow / 2:.1f}" y="{base + 116}" text-anchor="middle" font-size="14" fill="#5b616b" {f}>ESP32-C3 · 没有屏幕 · 眼睛是深色竖条</text>
<text x="{lb + bw / 2:.1f}" y="{base + 92}" text-anchor="middle" font-size="18" font-weight="700" fill="#1e2126" {f}>黑色</text>
<text x="{lb + bw / 2:.1f}" y="{base + 116}" text-anchor="middle" font-size="14" fill="#5b616b" {f}>ESP32-S3 · 有屏幕 · 眼睛由屏幕显示</text>
<text x="{PADX}" y="{Hd - 26}" font-size="13" fill="#7a7f88" {f}>橙色轮廓描自 logo。黑色在 logo 里左侧被橙色挡住，这里把它看得见的右半边对称补全成一整块。</text>
</svg>'''
open(out, "w", encoding="utf-8").write(svg)
if len(sys.argv) > 4:  # optional quick raster check of the shapes (no text)
    chk = np.full((int(Hd), int(Wd), 3), 240, np.uint8)
    cv2.fillPoly(chk, [place(po, ox0, oy1, lo).astype(np.int32)], (58, 162, 242))
    cv2.fillPoly(chk, [place(pb, bx0, by1, lb).astype(np.int32)], (31, 27, 27))
    for eyes, x0, y1, left, col in ((orange_eyes, ox0, oy1, lo, (5, 27, 58)), (black_eyes, bx0, by1, lb, (184, 227, 246))):
        for _, cx, cy, w, h in eyes:
            x, y = (cx - x0) * K + left, (cy - y1) * K + base
            cv2.rectangle(chk, (int(x - w * K / 2), int(y - h * K / 2)), (int(x + w * K / 2), int(y + h * K / 2)), col, -1)
    cv2.imwrite(sys.argv[4], chk)
print("orange mm", round((ox1 - ox0) * MM), round((oy1 - oy0) * MM), "black mm", round((bx1 - bx0) * MM), round((by1 - by0) * MM), "area ratio black/orange", round(black.sum() / orange.sum(), 2))
