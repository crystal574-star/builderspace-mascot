"""Place all the parts at once for a given size and thickness, and draw the result.

usage: python layout_check.py <scale> <outer thickness mm> [out.png]
Part sizes are typical ones, not measured. Each part is a box; depth is counted front to back.
A board with pin headers and plug-in jumper wires on them needs PLUG mm of depth; the main board and
the amp sit on the tray, which takes TRAY mm more. Speaker and mic sit on the shell wall.
"""
import sys, numpy as np, cv2
sys.path.insert(0, 'docs/design/tools')
from fit_check import cavity, STEP

PLUG = 26
TRAY = 3.1               # depth the tray takes under the parts that sit on it (1.5 mm clear of the back wall + 1.6 mm plate)
SCREEN = (36, 60)        # screen board, short x long
ACTIVE = (30.6, 40.8)    # the part of it that lights up, assumed centred on the board
PANEL = 6                # screen thickness against the face
BOARD = (28, 69)         # main board
EYE_GAP, EYE_W, EYE_H = 15.38, 5.3, 14.2   # at scale 1


def minbox(a, L, W):
    """Smallest value of `a` under an L x W box centred on each cell."""
    ker = np.ones((max(1, int(round(W / STEP))), max(1, int(round(L / STEP)))), np.uint8)
    return cv2.erode(a.astype(np.float32), ker, borderValue=-1)


def solve(k, thick):
    gx, gy, d, zf, zb = cavity(k, thick / (25.8 * k))
    x0, y0 = gx[0, 0], gy[0, 0]
    ex, ey = 7.76 * k, 0.51 * k
    col = lambda x: int(round((x - x0) / STEP)); row = lambda y: int(round((y - y0) / STEP))

    def stamp(a, cx, cy, L, W, val):
        a[max(row(cy - W / 2), 0):row(cy + W / 2) + 1, max(col(cx - L / 2), 0):col(cx + L / 2) + 1] += val

    def place(free, L, W, H, score):
        best = None
        for l, w in ((L, W), (W, L)):
            ok = minbox(free, l, w) >= H
            if ok.any():
                ys, xs = np.nonzero(ok)
                s = score(gx[ys, xs], gy[ys, xs]); i = int(np.argmin(s))
                if best is None or s[i] < best[0]:
                    best = (float(s[i]), float(gx[ys[i], xs[i]]), float(gy[ys[i], xs[i]]), l, w)
        return best

    results = []
    for portrait in (True, False):
        sw, sh = SCREEN if portrait else SCREEN[::-1]
        aw, ah = ACTIVE if portrait else ACTIVE[::-1]
        slx = (aw - (EYE_GAP + EYE_W) * k) / 2 - 1; sly = (ah - EYE_H * k) / 2 - 1
        if slx < 0 or sly < 0:
            continue
        for dx in np.unique(np.r_[0, np.arange(-slx, slx + 0.01, 2)]):
            for dy in np.unique(np.r_[0, np.arange(-sly, sly + 0.01, 2)]):
                for end in (-1, 1):
                    sx, sy = ex + dx, ey + dy
                    used = np.zeros_like(d)
                    stamp(used, sx, sy, sw, sh, PANEL)
                    if portrait: hdr = (sx, sy + end * (sh / 2 - 4), sw, 8)
                    else: hdr = (sx + end * (sw / 2 - 4), sy, 8, sh)
                    stamp(used, *hdr, PLUG - PANEL)
                    if (minbox(d, sw, sh)[row(sy), col(sx)] < PANEL) or (minbox(d, hdr[2], hdr[3])[row(hdr[1]), col(hdr[0])] < PLUG):
                        continue
                    free = d - used
                    parts = [('screen', sx, sy, sw, sh, PANEL), ('screen pins', *hdr, PLUG)]
                    okall = True
                    for name, (L, W, H), score in (
                            ('main board', (*BOARD, PLUG + TRAY), lambda X, Y: Y + 0.2 * np.abs(X - ex)),
                            ('speaker', (30, 30, 10), lambda X, Y: -np.abs(X - ex) + 0.3 * Y),
                            ('amp', (20, 19, 24 + TRAY), lambda X, Y: Y),
                            ('mic', (15, 15, 22), lambda X, Y: Y + 0.3 * np.abs(X))):
                        b = place(free, L, W, H, score)
                        if b is None:
                            okall = False; break
                        parts.append((name, b[1], b[2], b[3], b[4], H))
                        u = np.zeros_like(d); stamp(u, b[1], b[2], b[3], b[4], H); free = free - u
                    if okall:
                        results.append((abs(dx) + abs(dy), parts))
    return (gx, gy, d, min(results, key=lambda r: r[0])[1] if results else None)


if __name__ == '__main__':
    k, thick = float(sys.argv[1]), float(sys.argv[2])
    gx, gy, d, parts = solve(k, thick)
    print('scale x%.2f: %.0f x %.0f x %.0f mm, cavity depth up to %.1f mm -> %s' % (k, 100.1 * k, 107.9 * k, thick, d.max(), 'all parts placed' if parts else 'does NOT all fit'))
    if parts:
        for p in parts: print('   %-12s centre (%.0f, %.0f)  %g x %g, %g deep' % p)
    if parts and len(sys.argv) > 3:
        from PIL import Image, ImageDraw, ImageFont
        names = {'screen': ('屏幕', (40, 40, 40)), 'screen pins': ('排针', (120, 120, 120)), 'main board': ('主板 S3', (40, 100, 210)),
                 'speaker': ('喇叭', (30, 140, 70)), 'amp': ('功放', (190, 100, 30)), 'mic': ('麦克风', (150, 60, 160))}
        S, pad = 6, 40; x0, y0 = gx[0, 0], gy[0, 0]
        W_, H_ = int((gx.max() - x0) * S) + 2 * pad, int((gy.max() - y0) * S) + 2 * pad + 50
        img = Image.new('RGB', (W_, H_), (250, 248, 244)); dr = ImageDraw.Draw(img)
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20); small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
        T = lambda x, y: (pad + (x - x0) * S, H_ - 50 - pad - (y - y0) * S)
        o = np.load('local/d10/yellow_outline.npz')['outline'] * k
        dr.polygon([T(x, y) for x, y in o], fill=(246, 178, 74), outline=(200, 122, 18))
        cs, _ = cv2.findContours((d > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea)[:, 0, :]
        dr.polygon([T(x0 + x * STEP, y0 + y * STEP) for x, y in c[::3]], fill=(255, 236, 190))
        ex, ey = 7.76 * k, 0.51 * k
        for name, cx, cy, L, W, H in parts:
            lab, colr = names[name]
            a, b = T(cx - L / 2, cy + W / 2); c2, e2 = T(cx + L / 2, cy - W / 2)
            dr.rectangle([a, b, c2, e2], outline=colr, width=3)
            dr.text((a + 5, b + 3) if name != 'screen' else (c2 - 44, e2 - 26), lab, fill=colr, font=small)
        for s in (-1, 1):
            cx = ex + s * EYE_GAP / 2 * k; w, h = EYE_W * k, EYE_H * k
            a, b = T(cx - w / 2, ey + h / 2); c2, e2 = T(cx + w / 2, ey - h / 2)
            dr.rounded_rectangle([a, b, c2, e2], radius=w * S / 2, fill=(40, 20, 6))
        dr.text((pad, H_ - 62), '从正面看 · 宽 %.0f × 高 %.0f × 厚 %.0f mm · 浅色是壳内空间' % (100.1 * k, 107.9 * k, thick), fill=(40, 40, 40), font=font)
        img.save(sys.argv[3])
