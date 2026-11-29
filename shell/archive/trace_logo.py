"""Trace the two puzzle pieces out of the logo and write height-field inputs for Blender."""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, outdir = sys.argv[1], sys.argv[2]
MM_PER_PX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.13
STEP = 3

_rgba = Image.open(src).convert("RGBA")
_white = Image.new("RGBA", _rgba.size, (255, 255, 255, 255))
im = np.asarray(Image.alpha_composite(_white, _rgba).convert("RGB")).astype(np.int32)
H, W, _ = im.shape
r, g, b = im[..., 0], im[..., 1], im[..., 2]
luma = (r * 299 + g * 587 + b * 114) // 1000
crop = np.zeros((H, W), bool)
crop[: int(H * 0.70)] = True  # drop the wordmark

dark = (luma < 105) & crop
coloured = (b < 205) & crop  # white ground and the pale halo both have high blue


def largest(mask):
    lab, n = ndi.label(mask)
    if n == 0:
        return mask
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sizes)))


sil = ndi.binary_fill_holes(largest(ndi.binary_closing(coloured, iterations=3)))
warm = sil & ((r - b) > 60) & (luma >= 105)
score = ndi.gaussian_filter(warm.astype(float) - (sil & (luma < 105)).astype(float), 9.0)
black = largest(ndi.binary_opening(sil & (score < 0), iterations=6))
black = ndi.binary_fill_holes(black) & sil
black = (ndi.gaussian_filter(black.astype(float), 5.0) > 0.5) & sil
orange = largest(ndi.binary_opening(sil & ~black, iterations=10))
orange = ndi.binary_fill_holes(orange) & sil
black = ndi.binary_fill_holes(largest(sil & ~orange))  # slivers and rim highlights go back to black

# Two real jigsaw pieces that share one seam: black keeps its whole tab, orange gets the matching socket.
GAP_PX = max(1, round(0.4 / MM_PER_PX))  # 0.4 mm clearance all along the seam
disk = np.hypot(*np.mgrid[-16:17, -16:17]) <= 16


def tidy(mask):
    mask = largest(ndi.binary_opening(mask, structure=disk))  # round convex corners (about 2 mm)
    return ndi.gaussian_filter(mask.astype(float), 5.0) > 0.5


# Design the seam instead of copying the logo's overlap: one smooth line plus a classic jigsaw tab.
yy, xx = np.mgrid[0:H, 0:W]
rows = [y for y in range(430, 1150) if not (640 < y < 830) and black[y].any() and orange[y].any()]
seam_x = np.array([np.nonzero(black[y])[0].min() for y in rows])
coef = np.polyfit(np.array(rows), seam_x, 2)
line = np.polyval(coef, yy)                      # seam x for every row
black = largest(sil & (xx > line))
TAB_Y = 745
xb = float(np.polyval(coef, TAB_Y))
HEAD_R, NECK_HALF, REACH = 88, 46, 96            # px: 22.9 mm head, 12 mm neck, head centre 12.5 mm out
head = np.hypot(xx - (xb - REACH), yy - TAB_Y) <= HEAD_R
neck = (xx >= xb - REACH) & (xx <= xb + 30) & (np.abs(yy - TAB_Y) <= NECK_HALF)
black = tidy(black | ((head | neck) & sil))
info_tab = {"centre_px": [round(xb - REACH), TAB_Y], "head_d_mm": round(2 * HEAD_R * MM_PER_PX, 1), "neck_mm": round(2 * NECK_HALF * MM_PER_PX, 1)}
keep_out = ndi.binary_dilation(black, iterations=GAP_PX)
orange = tidy(largest(sil & ~keep_out)) & ~keep_out
orange = largest(orange)

info = {"mm_per_px": MM_PER_PX, "step": STEP, "image": [W, H], "seam_gap_mm": GAP_PX * MM_PER_PX, "tab": info_tab}
dbg = np.full((H, W, 3), 255, np.uint8)
for name, mask, colour in (("orange", orange, (240, 150, 40)), ("black", black, (30, 30, 34))):
    dist = ndi.distance_transform_edt(mask) * MM_PER_PX
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
    np.save(f"{outdir}/{name}_dist.npy", dist[y0:y1:STEP, x0:x1:STEP].astype(np.float32))
    # pillow height: round edge of radius R, then a nearly flat face; blur away medial-axis creases
    R, DOME = 6.5, 1.5
    hgt = np.where(dist < R, np.sqrt(np.clip(R * R - (R - dist) ** 2, 0, None)), R + DOME * np.clip((dist - R) / max(dist.max() - R, 1e-6), 0, 1))
    sig = 1.5 / MM_PER_PX
    blur = ndi.gaussian_filter(hgt * mask, sig) / np.maximum(ndi.gaussian_filter(mask.astype(float), sig), 1e-6)
    wgt = np.clip(dist / 4.0, 0, 1)
    hgt = (hgt * (1 - wgt) + blur * wgt) * mask
    np.save(f"{outdir}/{name}_h.npy", hgt[y0:y1:STEP, x0:x1:STEP].astype(np.float32))
    # eyes: orange has dark eyes, black has bright eyes
    inner = ndi.binary_erosion(mask, iterations=25)
    eyes_mask = ((luma < 90) if name == "orange" else (luma > 170)) & inner
    lab, n = ndi.label(ndi.binary_opening(eyes_mask, iterations=2))
    comps = []
    for i in range(1, n + 1):
        yy, xx = np.nonzero(lab == i)
        if yy.size < 400:
            continue
        comps.append({"cx": float(xx.mean()), "cy": float(yy.mean()), "w": int(xx.max() - xx.min() + 1), "h": int(yy.max() - yy.min() + 1), "area": int(yy.size)})
    comps = sorted(comps, key=lambda c: -c["area"])[:2]
    info[name] = {"origin_px": [int(x0), int(y0)], "bbox_px": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                  "size_mm": [round((xs.max() - xs.min()) * MM_PER_PX, 1), round((ys.max() - ys.min()) * MM_PER_PX, 1)],
                  "max_dist_mm": round(float(dist.max()), 1), "eyes": sorted(comps, key=lambda c: c["cx"])}
    dbg[mask] = colour
json.dump(info, open(f"{outdir}/trace.json", "w"), indent=1)
Image.fromarray(dbg).resize((W // 3, H // 3)).save(f"{outdir}/trace_debug.png")
print(json.dumps(info, indent=1))

