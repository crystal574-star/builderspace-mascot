"""BSM-D10: make the yellow piece hollow and split it into a front and a back half that fit together.

usage: python build_shell.py <mesh.npz from build_piece.py> <out folder>
writes shell-front.stl, shell-back.stl (mm, in their assembled position, face towards +z) and shell.npz

The inside surface is the outside surface moved inwards by WALL, so the wall is the same thickness
everywhere; behind the eyes it bulges in by the depth of the eye slots, so the wall is not thinner there.
The two halves meet on the middle plane (z = 0), where the piece is widest. The joint is stepped:
the back half carries a lip (the inner half of the wall, standing LIP above the middle plane) and the
front half has the matching rebate, with PLAY between them sideways and GAP above the lip.
"""
import sys, os
import numpy as np
import trimesh
from scipy import sparse
from scipy.spatial import Delaunay, cKDTree

src, outdir = sys.argv[1], sys.argv[2]
WALL = 2.4               # wall thickness
LIP = 2.0                # height of the lip on the back half
PLAY = 0.2               # sideways play between lip and rebate
GAP = 0.3                # space above the lip

z = np.load(src)
P, tri, h, front, N = z["sheet_pts"], z["sheet_tri"], z["sheet_h"], z["sheet_front"], int(z["n_outline"])
eye, edge = z["eye"][: len(P)], z["edge"][: len(P)]
dent = h - front                                                # how far the eye slots are pressed in, per point

# normals of the smooth front surface; on the outline they lie flat, pointing straight out
V = np.c_[P, h]
fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
vn = np.zeros_like(V)
for i in range(3):
    np.add.at(vn, tri[:, i], fn)
vn[:N] = np.c_[-z["outline_in"], np.zeros(N)]
vn /= np.linalg.norm(vn, axis=1)[:, None]


A = sparse.coo_matrix((np.ones(tri.size), (tri.ravel(), np.roll(tri, 1, axis=1).ravel())), shape=(len(P), len(P))).tocsr()
A = ((A + A.T) > 0).astype(float)                              # which points are joined by an edge


def moved_in(t):
    """The smooth front surface moved inwards by t. Where the outside turns more tightly than t the moved surface
    would fold over itself; those spots are relaxed (each point pulled to the middle of its neighbours) until it
    lies flat again, which leaves the wall a little thicker there."""
    F = V - t * vn
    for _ in range(200):
        f2 = np.cross(F[tri[:, 1]] - F[tri[:, 0]], F[tri[:, 2]] - F[tri[:, 0]])
        bad = (f2 * fn).sum(1) <= 0
        if not bad.any():
            return F
        near = np.zeros(len(P)); near[tri[bad]] = 1
        near = (A @ (A @ near) + near) > 0                       # the folded triangles' points and two rings around them
        near[:N] = False                                        # the edge on the middle plane stays put
        avg = (A @ F) / np.asarray(A.sum(1))
        F[near] = 0.5 * F[near] + 0.5 * avg[near]
    raise SystemExit(f"moving the surface in by {t} mm still folds over after relaxing")


def inside(p, poly):
    res = np.zeros(len(p), bool)
    x1, y1 = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    for i in range(0, len(p), 2000):
        px, py = p[i:i + 2000, 0, None], p[i:i + 2000, 1, None]
        res[i:i + 2000] = (((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-300) + x1)).sum(1) % 2 == 1
    return res


def cut(v, t, level, keep_above):
    """Cut a surface at height `level` and keep one side. Returns points, triangles and the cut line as an ordered loop of point numbers."""
    s = (v[:, 2] - level) * (1 if keep_above else -1) + 1e-9
    keep = s > 0
    cnt = keep[t].sum(1)
    new, cache, segs, extra = [], {}, [], []

    def mid(a, b):                                              # where the edge from a (kept) to b (dropped) crosses the level
        key = (min(a, b), max(a, b))
        if key not in cache:
            f = s[a] / (s[a] - s[b])
            q = v[a] + f * (v[b] - v[a]); q[2] = level
            cache[key] = len(v) + len(new); new.append(q)
        return cache[key]

    for tr in t[(cnt == 1) | (cnt == 2)]:
        k = keep[tr]
        if k.sum() == 1:
            i = int(np.argmax(k)); a, b, c = tr[i], tr[(i + 1) % 3], tr[(i + 2) % 3]
            p, q = mid(a, b), mid(a, c)
            extra.append((a, p, q))
        else:
            i = int(np.argmin(k)); a, b, c = tr[i], tr[(i + 1) % 3], tr[(i + 2) % 3]
            p, q = mid(b, a), mid(c, a)
            extra += [(b, c, q), (b, q, p)]
        segs.append((p, q))
    nxt = {}
    for p, q in segs:
        nxt.setdefault(p, []).append(q); nxt.setdefault(q, []).append(p)
    loop, prev, cur = [segs[0][0]], None, segs[0][0]
    while True:
        a, b = nxt[cur]
        step = b if a == prev else a
        if step == loop[0]:
            break
        loop.append(step); prev, cur = cur, step
    assert len(loop) == len(nxt), "the cut is not one closed line"
    return np.vstack([v, np.array(new)]), np.vstack([t[cnt == 3], np.array(extra)]), np.array(loop)


def band(a, b):
    """Strip of triangles between two loops with the same number of points."""
    j = (np.arange(len(a)) + 1) % len(a)
    return np.vstack([np.c_[a, a[j], b[j]], np.c_[a, b[j], b]])


def ring(pa, pb):
    """Flat ring between an outer loop of points pa and an inner loop pb (both n x 3, same height)."""
    pts = np.vstack([pa, pb])
    t = Delaunay(pts[:, :2]).simplices
    c = pts[t].mean(1)
    return pts, t[inside(c, pa[:, :2]) & ~inside(c, pb[:, :2])]


class Part:
    """Collects surfaces, then welds them into one closed mesh."""
    def __init__(self):
        self.v, self.f, self.eye, self.edge, self.n = [], [], [], [], 0

    def add(self, v, f, eye_=None, edge_=None, mirror=False):
        v = v * [1, 1, -1] if mirror else v
        self.v.append(v); self.f.append(np.asarray(f) + self.n); self.n += len(v)
        self.eye.append(np.full(len(v), 99.0) if eye_ is None else np.r_[eye_, np.full(len(v) - len(eye_), 99.0)])
        self.edge.append(np.full(len(v), 20.0) if edge_ is None else np.r_[edge_, np.full(len(v) - len(edge_), 20.0)])

    def weld(self):
        v, f = np.vstack(self.v), np.vstack(self.f)
        _, first, inv = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
        f = inv.ravel()[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        used = np.unique(f); remap = np.full(len(first), -1); remap[used] = np.arange(len(used))
        m = trimesh.Trimesh(v[first][used], remap[f], process=False)
        trimesh.repair.fix_normals(m)
        assert m.is_watertight and m.is_winding_consistent and m.volume > 0, "half is not a closed solid"
        return m, np.concatenate(self.eye)[first][used], np.concatenate(self.edge)[first][used]


inner = moved_in(WALL)                                          # inside surface (front side); the back side is its mirror image
lip_out = moved_in(WALL / 2 + PLAY / 2)                         # outer face of the lip
rebate = moved_in(WALL / 2 - PLAY / 2)                          # wall of the rebate that the lip sits in
inner_f = inner - np.c_[np.zeros((len(P), 2)), dent]            # behind the eyes the inside bulges in by the slot depth
rim = np.arange(N)
on_plane = np.c_[P[:N], np.zeros(N)]                            # the outline on the middle plane

# back half: outside back, flat edge in to the lip, the lip (outer face, top, inner face), inside back
back = Part()
back.add(np.c_[P, h], tri, eye * 0 + 99.0, edge, mirror=True)
back.add(np.vstack([on_plane, lip_out[:N]]), band(rim, rim + N))
v1, t1, l1 = cut(lip_out, tri, LIP, False); back.add(v1, t1)
v2, t2, l2 = cut(inner_f, tri, LIP, False); back.add(v2, t2)
back.add(*ring(v1[l1], v2[l2]))
back.add(inner, tri, mirror=True)

# front half: outside front with the eyes, flat edge in to the rebate, rebate wall and floor, inside front above the rebate
frontp = Part()
frontp.add(np.c_[P, front], tri, eye, edge)
frontp.add(np.vstack([on_plane, rebate[:N]]), band(rim, rim + N))
v3, t3, l3 = cut(rebate, tri, LIP + GAP, False); frontp.add(v3, t3)
v4, t4, l4 = cut(inner_f, tri, LIP + GAP, True); frontp.add(v4, t4)
frontp.add(*ring(v3[l3], v4[l4]))

thick = cKDTree(np.vstack([V, V * [1, 1, -1]])).query(inner)[0]   # from each inside point to the nearest outside point
os.makedirs(outdir, exist_ok=True)
out = {}
for name, part in (("front", frontp), ("back", back)):
    m, e1, e2 = part.weld()
    m.export(os.path.join(outdir, f"shell-{name}.stl"))
    out.update({f"{name}_verts": m.vertices, f"{name}_faces": m.faces, f"{name}_eye": e1, f"{name}_edge": e2})
    print(f"{name} half: {len(m.faces)} triangles, closed solid, {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.1f} mm, "
          f"plastic {m.volume / 1000:.1f} cm3 (about {m.volume / 1000 * 1.24:.0f} g in PLA)")
out.update(outer_front=np.c_[P, front], inner_front=inner_f, inner_back=inner * [1, 1, -1])   # surfaces point by point, for checking what fits inside
np.savez(os.path.join(outdir, "shell.npz"), **out)
print(f"wall {WALL} mm (measured {thick.min():.2f} to {thick.max():.2f}); lip {LIP} mm high, {WALL / 2 - PLAY / 2:.2f} mm thick, play {PLAY} mm sideways and {GAP} mm above; "
      f"room inside, front to back: up to {2 * inner[:, 2].max():.1f} mm, {inner[:, 2].max() + inner_f[eye < 0, 2].min():.1f} mm behind the eyes")
