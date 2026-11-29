"""Run inside Blender: rebuild both puzzle pieces from the traced height maps, as two separate objects."""
import bpy, bmesh, math, json, numpy as np
from mathutils import Vector

TR = r'C:\Users\jdlhx\AppData\Local\Temp\claude\212597341b5d0375\1cc5a047-1009-4816-9746-57af7097a596\scratchpad\trace'
D = bpy.data.objects; M = bpy.data.materials; sc = bpy.context.scene
info = json.load(open(TR + r'\trace.json')); S = info['mm_per_px']; ST = info['step']
CX, CY, WALL = 1000.0, 660.0, 12.0
SEP = {'orange': (-30, 12), 'black': (30, -12)}  # extra x offset (mm), turn (deg)

for o in list(D):
    if o.name.startswith(('Piece_', 'Eye_', 'Rig_')):
        bpy.data.objects.remove(o, do_unlink=True)


def build(name, mat):
    d = np.load(TR + '\\' + name + '_dist.npy'); h = np.load(TR + '\\' + name + '_h.npy') + WALL
    ox, oy = info[name]['origin_px']; ny, nx = d.shape; V = d > 0
    jj, ii = np.meshgrid(np.arange(nx), np.arange(ny))
    X = ((ox + jj * ST) - CX) * S; Z = -((oy + ii * ST) - CY) * S
    idx = -np.ones((ny, nx), int); n = int(V.sum()); idx[V] = np.arange(n)
    verts = np.concatenate([np.stack([X[V], -h[V], Z[V]], 1), np.stack([X[V], h[V], Z[V]], 1)])
    Q = V[:-1, :-1] & V[1:, :-1] & V[:-1, 1:] & V[1:, 1:]
    qi, qj = np.nonzero(Q)
    a = idx[qi, qj]; b = idx[qi, qj + 1]; c = idx[qi + 1, qj + 1]; e = idx[qi + 1, qj]
    faces = [np.stack([a, b, c, e], 1), np.stack([a + n, e + n, c + n, b + n], 1)]
    Qp = np.pad(Q, 1)
    bi, bj = np.nonzero(Qp[:-1, 1:-1] ^ Qp[1:, 1:-1]); p = idx[bi, bj]; q = idx[bi, bj + 1]; faces.append(np.stack([p, q, q + n, p + n], 1))
    bi, bj = np.nonzero(Qp[1:-1, :-1] ^ Qp[1:-1, 1:]); p = idx[bi, bj]; q = idx[bi + 1, bj]; faces.append(np.stack([p, q, q + n, p + n], 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], np.concatenate(faces).tolist()); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for pp in me.polygons: pp.use_smooth = True
    ob = bpy.data.objects.new('Piece_' + name.capitalize(), me); sc.collection.objects.link(ob); me.materials.append(mat)
    sm = ob.modifiers.new('Smooth', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 16
    return ob


def eye(name, piece, cx, cz, w, h, mat, nx=10, nz=24, lift=0.25, depth=2.5):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); r = w / 2; rows = []
    for k in range(nz + 1):
        z = -h / 2 + h * k / nz
        dz = max(abs(z) - (h / 2 - r), 0); half = max(math.sqrt(max(r * r - dz * dz, 0)), 0.15)
        row = []
        for j in range(nx + 1):
            x = -half + 2 * half * j / nx
            ok, loc, nn, ii = piece.ray_cast(Vector((cx + x, -200, cz + z)), Vector((0, 1, 0)))
            row.append(bm.verts.new((cx + x, loc.y - lift, cz + z)))
        rows.append(row)
    for k in range(nz):
        for j in range(nx): bm.faces.new((rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]))
    r2 = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in [g for g in r2['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co.y += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for pp in me.polygons: pp.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat); return ob


build('orange', M['BSM_Orange']); build('black', M['BSM_Black'])
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
sizes = {}
for name, mat in (('orange', M['BSM_Bezel']), ('black', M['BSM_Eye'])):
    piece = D['Piece_' + name.capitalize()]
    pe = piece.evaluated_get(dg)
    eyes = [eye(f'Eye_{name}_{k}', pe, (e['cx'] - CX) * S, -(e['cy'] - CY) * S, e['w'] * S, e['h'] * S, mat) for k, e in enumerate(info[name]['eyes'])]
    vs = [v.co for v in piece.data.vertices]
    lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
    sizes[name] = [round(hi[i] - lo[i], 1) for i in range(3)]
    cx = (lo[0] + hi[0]) / 2
    rig = bpy.data.objects.new('Rig_' + name, None); sc.collection.objects.link(rig)
    rig.location = (cx, 0, -lo[2]); bpy.context.view_layer.update()   # lift so the lowest point sits on z=0
    for o in [piece] + eyes:
        o.parent = rig
    rig.location = (cx + SEP[name][0], 0, 0)
    for o in [piece] + eyes:
        o.location = (o.location.x - cx, o.location.y, o.location.z - lo[2])
    rig.rotation_euler = (0, 0, math.radians(SEP[name][1]))
D['Ground'].location.z = -0.05
print('sizes mm (w, depth, h):', sizes)
