"""BSM-D10: turn a traced outline into a puffed-up solid, like the pieces in the logo.

usage: python build_piece.py <outline.npz from trace_yellow.py> <out mesh.npz> [eye depth mm] [scale] [thickness mm]

The outline stays exactly as traced. The thickness comes from blowing the flat shape up like a
cushion: solve  -laplace(u) = 1  inside with u = 0 on the outline, which is tall where the shape is
wide and low where it is narrow, then squash it so wide areas level off near HALF_T. The edge comes
out round all the way around, and narrow parts end up a little thinner than the middle.
The two eyes are shallow slots pressed into the front, or flush with the surface when the eye depth is 0. Sizes in mm.
"""
import sys
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.interpolate import splprep, splev
from scipy.spatial import Delaunay, cKDTree

src, out = sys.argv[1], sys.argv[2]
EYE_DEPTH = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0   # how far the eye slots are pressed in
SCALE = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0       # enlarges the traced outline and eyes
HALF_T = float(sys.argv[5]) / 2 if len(sys.argv) > 5 else 13.0 * SCALE   # half of the thickness in the middle
PUFF = 15.0 * SCALE      # how wide a part must be before it reaches full thickness; smaller = flatter, boxier
SHARP = 4.0              # how abruptly the thickness levels off
EYE_WALL = 1.3           # width of the slope from the eye's rim down to its floor
EYE_RIM = 0.4            # the slope starts this far outside the traced eye, so the dark part keeps the traced size
EDGE_STEP = 0.25 * SCALE # spacing of points along the outline
BAND = 2.5 * SCALE       # width of the finely meshed band along the outline
GRID = 0.6 * SCALE       # spacing of points in the middle
EYE_GRID = 0.2 * SCALE   # spacing of points around the eyes

z = dict(np.load(src))
z["outline"] = z["outline"] * SCALE
z["eyes"] = np.c_[z["eyes"][:, :4] * SCALE, z["eyes"][:, 4:]]
tck, _ = splprep([z["outline"][:, 0], z["outline"][:, 1]], s=0, per=True)
length = np.hypot(*np.diff(np.array(splev(np.linspace(0, 1, 4001), tck)), axis=1)).sum()
N = int(round(length / EDGE_STEP))
t = np.linspace(0, 1, N, endpoint=False)
B = np.array(splev(t, tck)).T                                   # outline points, counter-clockwise
tan = np.array(splev(t, tck, der=1)).T
tan /= np.hypot(*tan.T)[:, None]
nin = np.c_[-tan[:, 1], tan[:, 0]]                              # pointing into the piece
edge_tree = cKDTree(np.array(splev(np.linspace(0, 1, 8 * N, endpoint=False), tck)).T)


def inside(p):
    """Crossing-number test against the outline polygon."""
    res = np.zeros(len(p), bool)
    x1, y1 = B[:, 0], B[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    for i in range(0, len(p), 2000):
        px, py = p[i:i + 2000, 0, None], p[i:i + 2000, 1, None]
        cross = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-300) + x1)
        res[i:i + 2000] = cross.sum(1) % 2 == 1
    return res


def hexgrid(x0, y0, x1, y1, step):
    ys = np.arange(y0, y1, step * 0.866)
    return np.vstack([np.c_[np.arange(x0 + (step / 2 if j % 2 else 0), x1, step), np.full(len(np.arange(x0 + (step / 2 if j % 2 else 0), x1, step)), y)]
                      for j, y in enumerate(ys)])


def eye_dist(p, eye):
    """Distance to the eye's outline, negative inside. An eye is (centre x, centre y, width, height) and is a
    capsule, or with a fifth number n a superellipse of that exponent (distance then approximate)."""
    cx, cy, w, h = eye[:4]
    if len(eye) > 4:
        n, x, y = eye[4], np.abs(p[:, 0] - cx) / (w / 2) + 1e-9, np.abs(p[:, 1] - cy) / (h / 2) + 1e-9
        k = (x ** n + y ** n) ** (1 / n)
        return (k - 1) / np.hypot(x ** (n - 1) / (w / 2), y ** (n - 1) / (h / 2)) * k ** (n - 1)
    dy = np.clip(p[:, 1] - cy, -(h - w) / 2, (h - w) / 2)
    return np.hypot(p[:, 0] - cx, p[:, 1] - cy - dy) - w / 2


def eye_line(eye, grow, step):
    """Points along the eye's outline moved out by grow."""
    cx, cy, w, h = eye[:4]
    if len(eye) > 4:
        a, b, n = w / 2 + grow, h / 2 + grow, eye[4]
        t = np.linspace(0, 2 * np.pi, max(24, int(2 * np.pi * b / step)), endpoint=False)
        return np.c_[cx + a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), cy + b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]
    r, half = w / 2 + grow, (h - w) / 2
    n_arc, n_line = max(8, int(np.pi * r / step)), max(2, int(2 * half / step))
    a = np.linspace(0, np.pi, n_arc, endpoint=False)
    top = np.c_[cx + r * np.cos(a), cy + half + r * np.sin(a)]
    left = np.c_[np.full(n_line, cx - r), np.linspace(cy + half, cy - half, n_line, endpoint=False)]
    bot = np.c_[cx - r * np.cos(a), cy - half - r * np.sin(a)]
    right = np.c_[np.full(n_line, cx + r), np.linspace(cy - half, cy + half, n_line, endpoint=False)]
    return np.vstack([top, left, bot, right])


eyes = z["eyes"]
all_eye = lambda p: np.min([eye_dist(p, e) for e in eyes], axis=0)

# points: the outline, rings just inside it (closer together near the edge, where the surface turns fastest),
# a coarse grid in the middle, and a fine grid with exact rim and floor lines around each eye
rings = []
for k in range(1, 11):
    d = BAND * (k / 10) ** 2
    q = B + nin * d
    rings.append(q[edge_tree.query(q)[0] > 0.9 * d])
rings = np.vstack(rings)
lo, hi = B.min(0), B.max(0)
mid = hexgrid(lo[0], lo[1], hi[0], hi[1], GRID)
mid = mid[inside(mid)]
mid = mid[(edge_tree.query(mid)[0] > BAND + 0.3) & (all_eye(mid) > 1.0 + GRID / 2)]
near = []
for e in eyes:
    g = hexgrid(e[0] - e[2], e[1] - e[3], e[0] + e[2], e[1] + e[3], EYE_GRID)
    ed = eye_dist(g, e)
    g = g[(ed < 1.0) & (np.abs(ed) > 0.09) & (np.abs(ed - EYE_RIM) > 0.09) & (np.abs(ed - EYE_RIM + EYE_WALL) > 0.09)]
    near += [g, eye_line(e, 0, 0.15), eye_line(e, EYE_RIM, 0.15), eye_line(e, EYE_RIM - EYE_WALL, 0.15)]
P = np.vstack([B, rings, mid] + near)
keep = np.ones(len(P), bool)
for i, j in cKDTree(P).query_pairs(0.02):                       # drop near-duplicates, never an outline point
    keep[max(i, j)] = False
P = P[keep]

tri = Delaunay(P).simplices
tri = tri[inside(P[tri].mean(1))]
a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
area2 = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
tri[area2 < 0] = tri[area2 < 0][:, ::-1]
tri = tri[np.abs(area2) > 1e-9]
used = np.zeros(len(P), bool); used[tri] = True
assert used.all(), "some points ended up outside the mesh"

# the open edges of the sheet must be exactly the outline, in order, so front and back can share them
e = np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
ue, cnt = np.unique(e, axis=0, return_counts=True)
rim = ue[cnt == 1]
ok = (rim.max(1) < N) & (((rim[:, 1] - rim[:, 0]) == 1) | ((rim[:, 0] == 0) & (rim[:, 1] == N - 1)))
assert len(rim) == N and ok.all(), f"sheet edge is not the outline: {len(rim)} open edges for {N} outline points, {int((~ok).sum())} wrong"

# -laplace(u) = 1 on the triangles (linear elements), u = 0 on the outline
a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
area = 0.5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
grads = [np.c_[b[:, 1] - c[:, 1], c[:, 0] - b[:, 0]], np.c_[c[:, 1] - a[:, 1], a[:, 0] - c[:, 0]], np.c_[a[:, 1] - b[:, 1], b[:, 0] - a[:, 0]]]
rows, cols, vals = [], [], []
for i in range(3):
    for j in range(3):
        rows.append(tri[:, i]); cols.append(tri[:, j]); vals.append((grads[i] * grads[j]).sum(1) / (4 * area))
K = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(len(P), len(P)))
f = np.bincount(tri.ravel(), np.repeat(area / 3, 3), len(P))
free = np.arange(N, len(P))
u = np.zeros(len(P))
u[free] = spsolve(K[free][:, free].tocsc(), f[free])
u = np.maximum(u, 0)

x = np.sqrt(4 * u) / PUFF
h = HALF_T * x / (1 + x ** SHARP) ** (1 / SHARP)                # height of the surface above the middle plane
ed = all_eye(P)
s = np.clip((EYE_RIM - ed) / EYE_WALL, 0, 1)
front = h - EYE_DEPTH * s * s * (3 - 2 * s)

# front sheet and back sheet joined along the outline
inner = np.arange(N, len(P))
back_id = np.arange(len(P)); back_id[inner] = len(P) + np.arange(len(inner))
verts = np.vstack([np.c_[P, front], np.c_[P[inner], -h[inner]]])
faces = np.vstack([tri, back_id[tri][:, ::-1]])
edge = edge_tree.query(P)[0]; edge[:N] = 0
np.savez(out, verts=verts, faces=faces,
         eye=np.r_[ed, np.full(len(inner), 99.0)],             # distance to the nearest eye rim, negative inside; 99 on the back
         edge=np.r_[edge, edge[inner]],                          # distance to the outline
         outline=B, eyes=eyes,
         # the flat sheet both sides are made from, for build_shell.py: its points (outline points first, in order),
         # its triangles, the smooth height, the front height with the eyes pressed in, and the outline's inward normals
         sheet_pts=P, sheet_tri=tri, sheet_h=h, sheet_front=front, n_outline=N, outline_in=nin)
vol = (area * (front[tri].mean(1) + h[tri].mean(1))).sum()
print(f"{len(verts)} points, {len(faces)} triangles; {np.ptp(P[:, 0]):.1f} x {np.ptp(P[:, 1]):.1f} mm, thickest {2 * h.max():.1f} mm, "
      f"volume {vol / 1000:.0f} cm3")
mids = edge > np.percentile(edge, 60)                             # points well away from the outline
print(f"  thickness away from the edge: {2 * h[mids].min():.1f} to {2 * h[mids].max():.1f} mm")
