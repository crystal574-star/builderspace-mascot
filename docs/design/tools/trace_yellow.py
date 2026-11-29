"""BSM-D10 sketch H: the yellow piece, traced from the logo as it is.

usage: python trace_yellow.py <logo image> <out.svg> [overlay.png] [outline.npz]

The yellow piece lies in front in the logo, so its whole outline is visible, socket included. This
takes the logo's silhouette, removes the dark piece and the thin glow, and turns the edge of what is
left into one smooth closed curve. The two eyes are measured from the logo as well. Nothing is redrawn or idealised.
MM sets the real size: millimetres per logo pixel.
With a fourth argument the outline and eyes are also saved in millimetres, for build_piece.py.
"""
import sys
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev

src, out = sys.argv[1], sys.argv[2]
MM = 0.1                 # mm per logo pixel (logo is 2000 px wide); gives a piece about 100 mm wide
HALO = 3                 # px of glow to shave off the traced edge
ROUND = 30               # px; outward corners sharper than this radius are rounded off (the tip where the seam starts)
SMOOTH = 4.0             # px; evens out pixel steps without moving the outline

rgba = Image.open(src).convert("RGBA")
alpha = np.asarray(rgba)[..., 3]
im = np.asarray(Image.alpha_composite(Image.new("RGBA", rgba.size, (255, 255, 255, 255)), rgba).convert("RGB")).astype(np.int32)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
luma = (r * 299 + g * 587 + b * 114) // 1000


def disk(rad):
    return np.hypot(*np.mgrid[-rad:rad + 1, -rad:rad + 1]) <= rad


def largest(m):
    lab, n = ndi.label(m)
    return lab == (1 + int(np.argmax(ndi.sum(m, lab, range(1, n + 1)))))


sil = alpha > 128                                               # both pieces together, against the transparent background
sil[int(im.shape[0] * 0.72):] = False                           # leave out the lettering below
sil = ndi.binary_fill_holes(sil)
black = ndi.binary_fill_holes(largest(ndi.binary_opening(sil & (luma < 150), structure=disk(3))))   # the dark piece, glints filled in
m = largest(ndi.binary_opening(sil & ~black, structure=disk(22)))  # what is left is the yellow piece; opening drops the glow around the dark one
m = ndi.binary_fill_holes(m)                                    # eyes
m = ndi.binary_erosion(m, structure=disk(HALO))
m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, disk(ROUND).astype(np.uint8)).astype(bool)
m = ndi.gaussian_filter(m.astype(float), SMOOTH) > 0.5

# eyes: the two dark capsules inside
inner = ndi.binary_erosion(m, iterations=30)
lab, n = ndi.label(ndi.binary_opening((luma < 90) & inner, iterations=2))
eyes = []
for i in range(1, n + 1):
    yy, xx = np.nonzero(lab == i)
    if yy.size >= 400:
        eyes.append((yy.size, xx.mean(), yy.mean(), np.ptp(xx) + 1, np.ptp(yy) + 1))
eyes = sorted(sorted(eyes, reverse=True)[:2], key=lambda e: e[1])

cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
tck, _ = splprep([c[::4, 0], c[::4, 1]], s=len(c) / 4 * 1.0, per=True)   # one smooth closed curve through the edge
pts = np.array(splev(np.linspace(0, 1, 900, endpoint=False), tck)).T
x0, y0 = pts.min(0); x1, y1 = pts.max(0)
pw, ph = (x1 - x0) * MM, (y1 - y0) * MM
dev = np.abs(ndi.distance_transform_edt(~(ndi.binary_dilation(m) ^ m))[np.clip(pts[:, 1].round().astype(int), 0, m.shape[0] - 1),
                                                                       np.clip(pts[:, 0].round().astype(int), 0, m.shape[1] - 1)])

K = 0.5 / MM * 0.1       # drawing px per logo px (5 px per mm at MM = 0.1)
PAD, TOP = 110, 120
Wd, Hd = PAD * 2 + (x1 - x0) * K, TOP + (y1 - y0) * K + 150
T = lambda x, y: ((x - x0) * K + PAD, (y - y0) * K + TOP)
f = 'font-family="Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"'
d = "M" + " L".join("%.1f,%.1f" % T(x, y) for x, y in pts) + " Z"
eye_svg = ""
for _, cx, cy, w, h in eyes:
    ex, ey = T(cx, cy)
    eye_svg += f'<rect x="{ex - w * K / 2:.1f}" y="{ey - h * K / 2:.1f}" width="{w * K:.1f}" height="{h * K:.1f}" rx="{w * K / 2:.1f}" fill="#3A1B05"/>'
by = TOP + (y1 - y0) * K
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd:.0f} {Hd:.0f}" width="{Wd:.0f}" height="{Hd:.0f}">
<rect width="100%" height="100%" fill="#f4f2ee"/>
<text x="{PAD}" y="50" font-size="24" font-weight="700" fill="#1e2126" {f}>BuilderSpace 吉祥物 · 黄色那一块</text>
<text x="{PAD}" y="78" font-size="14" fill="#5b616b" {f}>BSM-D10 草图 H · 正面 · 轮廓和眼睛都是从 logo 上描的</text>
<path d="{d}" fill="#F2A23A" stroke="#C97A12" stroke-width="3.5" stroke-linejoin="round"/>
{eye_svg}
<text x="{PAD}" y="{by + 60:.0f}" font-size="15" fill="#1e2126" {f}>约 {pw:.0f} × {ph:.0f} mm（按整块宽约 100 mm 暂定，未对实物）</text>
<text x="{PAD}" y="{by + 86:.0f}" font-size="13" fill="#7a7f88" {f}>右边的凹口就是 logo 里黑色那块插进来的位置。</text>
</svg>'''
open(out, "w", encoding="utf-8").write(svg)
print(f"piece {pw:.1f} x {ph:.1f} mm; eyes (w x h mm, centre px): " + ", ".join(f"{w * MM:.1f}x{h * MM:.1f} at ({cx:.0f},{cy:.0f})" for _, cx, cy, w, h in eyes)
      + f"; smooth curve stays within {dev.max() * MM:.2f} mm of the traced edge")
if len(sys.argv) > 3:    # the traced curve drawn back over the logo, to check it by eye
    ov = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_RGB2BGR)
    cv2.polylines(ov, [pts.round().astype(np.int32)], True, (255, 60, 0), 3, cv2.LINE_AA)
    for _, cx, cy, w, h in eyes:
        cv2.rectangle(ov, (int(cx - w / 2), int(cy - h / 2)), (int(cx + w / 2), int(cy + h / 2)), (255, 60, 0), 2)
    cv2.imwrite(sys.argv[3], ov[: int(im.shape[0] * 0.72)])
if len(sys.argv) > 4:    # outline and eyes in mm, x to the right, y up, origin at the middle of the piece
    cx0, cy0 = (x0 + x1) / 2, (y0 + y1) / 2
    np.savez_compressed(sys.argv[4], outline=np.c_[(pts[:, 0] - cx0) * MM, (cy0 - pts[:, 1]) * MM],
                        eyes=np.array([[(cx - cx0) * MM, (cy0 - cy) * MM, w * MM, h * MM] for _, cx, cy, w, h in eyes]))
