"""How big must the piece be for the parts to fit? Scales the shell (wall stays 2.4 mm) and tries each part as a box."""
import sys, numpy as np, cv2
from scipy.interpolate import griddata
z = np.load('local/d10/shell/shell.npz')
O, F, B = z['outer_front'], z['inner_front'], z['inner_back']
WALL = 2.4
STEP = 0.5
def cavity(k, thick=1.0):
    """Depth map of the cavity (mm) when the outline is scaled by k and the thickness by k*thick."""
    Os = O * [k, k, k * thick]
    Fs = Os + (F - O); Bs = Os * [1, 1, -1] + (B - O * [1, 1, -1])
    lo = Os[:, :2].min(0) - 2; hi = Os[:, :2].max(0) + 2
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], STEP), np.arange(lo[1], hi[1], STEP))
    zf = griddata(Fs[:, :2], Fs[:, 2], (gx, gy), method='linear', fill_value=np.nan)
    zb = griddata(Bs[:, :2], Bs[:, 2], (gx, gy), method='linear', fill_value=np.nan)
    d = zf - zb
    d[np.isnan(d)] = 0
    return gx, gy, np.maximum(d, 0), zf, zb
def fits(depth, L, W, H, angles=range(0, 180, 5)):
    ok = (depth >= H).astype(np.uint8)
    best = None
    for a in angles:
        n = int(np.ceil(np.hypot(L, W) / STEP)) | 1
        ker = np.zeros((n, n), np.uint8)
        box = cv2.boxPoints(((n / 2, n / 2), (L / STEP, W / STEP), a)).astype(np.int32)
        cv2.fillConvexPoly(ker, box, 1)
        e = cv2.erode(ok, ker, borderValue=0)
        if e.any():
            ys, xs = np.nonzero(e); i = len(ys) // 2
            return a, xs[i], ys[i]
    return None
if __name__ == '__main__':
    gx, gy, d, zf, zb = cavity(1.0)
    print('now: cavity depth max %.1f mm; area with depth >= 10: %.0f mm2, >= 15: %.0f, >= 18: %.0f, >= 20: %.0f' % (d.max(), *[(d >= t).sum() * STEP * STEP for t in (10, 15, 18, 20)]))
    parts = {
        'C3 SuperMini, pins + plug-in wires (22.5 x 18 x 24)': (22.5, 18, 24),
        'C3 SuperMini, wires soldered flat (22.5 x 18 x 6)': (22.5, 18, 6),
        'S3 board 57 x 28, pins + plug-in wires (h 26)': (57, 28, 26),
        'S3 board 69 x 28, pins + plug-in wires (h 26)': (69, 28, 26),
        'S3 board 57 x 28, lying flat no plugs (h 14)': (57, 28, 14),
        'S3 board 69 x 28, lying flat no plugs (h 14)': (69, 28, 14),
        '2.0in screen board 60 x 36 (h 8)': (60, 36, 8),
        'speaker 28 round x 6': (28, 28, 6),
        'speaker 40 x 20 box x 8': (40, 20, 8),
        'amp MAX98357 19 x 18 x 12 with pins': (19, 18, 12),
        'mic INMP441 14 x 14 x 10 with pins': (14, 14, 10),
    }
    for name, (L, W, H) in parts.items():
        need = None
        for k in np.arange(1.0, 2.01, 0.05):
            if fits(cavity(k)[2], L, W, H) is not None:
                need = k; break
        thick_only = None
        for t in np.arange(1.0, 2.01, 0.05):
            if fits(cavity(1.0, t)[2], L, W, H) is not None:
                thick_only = t; break
        print('%-52s fits at scale %s (width %s mm, thickness %s mm) | keeping 100 mm width: thickness %s' % (
            name, 'x%.2f' % need if need else '>2', '%.0f' % (100.1 * need) if need else '-', '%.0f' % (25.8 * need) if need else '-',
            '%.0f mm' % (25.8 * thick_only) if thick_only else 'does not fit at any thickness up to 52 mm'))
