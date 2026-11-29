"""BSM-D10: set up the hollow yellow piece (front and back half) in Blender from build_shell.py's shell.npz.

Run inside Blender with SHELL (path of shell.npz) and BLEND (path to save to) defined:
    SHELL = "…/shell.npz"; BLEND = "…/bsm-d10-yellow-shell.blend"
    exec(open("…/blender_shell.py", encoding="utf-8").read())
Optional LAYOUT: "assembled" (default), "exploded" (back half pulled 45 mm backwards) or
"open" (the two halves side by side, both showing their inside).

Saves to BLEND first, so the file that was open stays as it was on disk, then clears the scene and
builds the two halves (mm, standing upright, face towards -Y), the glossy material, softbox lights
and two cameras: "Front" looks straight on, "Angle" from the left and a little above.
"""
import bpy, numpy as np
from math import pi
from mathutils import Vector

BODY_MID, BODY_EDGE = "#F8982C", "#FFBE3C"   # orange in the middle, a little yellower at the edge
EYE_DARK = "#120401"
ROUGH = 0.2              # body gloss; lower = shinier
COAT = 1.0               # clear glossy layer on top
SSS = 0.55               # how much light soaks in and comes back out, which gives the soft glow
WORLD = 0.55             # brightness of the surround that lights the piece (the camera always sees white)
SOFTBOXES = [            # name, position (mm), size (mm), brightness
    ("Key", (-300, -380, 330), (420, 420), 4.7),
    ("Fill", (380, -380, -60), (300, 300), 1.5),
    ("Low", (-200, -260, -330), (320, 220), 5.0),
    ("Back", (60, 420, 220), (400, 300), 5.0),
]
LAYOUT = globals().get("LAYOUT", "assembled")

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.images, bpy.data.node_groups):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.001; sc.unit_settings.length_unit = "MILLIMETERS"


def srgb(hexcol):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def node(tree, kind, **props):
    n = tree.nodes.new(kind)
    for k, val in props.items():
        setattr(n, k, val)
    return n


def ranged(nt, src, lo, hi, dst):
    r = node(nt, "ShaderNodeMapRange"); r.inputs["To Min"].default_value = lo; r.inputs["To Max"].default_value = hi
    nt.links.new(src, r.inputs["Value"]); nt.links.new(r.outputs["Result"], dst)


mat = bpy.data.materials.new("Yellow_glossy"); mat.use_nodes = True
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
a_eye = node(nt, "ShaderNodeAttribute", attribute_name="eye")     # distance to the nearest eye outline, negative inside
m_eye = node(nt, "ShaderNodeMapRange"); m_eye.inputs["From Min"].default_value = -0.12; m_eye.inputs["From Max"].default_value = 0.08
nt.links.new(a_eye.outputs["Fac"], m_eye.inputs["Value"])
body_fac = m_eye.outputs["Result"]                                 # 0 inside the eyes, 1 on the body
a_edge = node(nt, "ShaderNodeAttribute", attribute_name="edge")   # distance to the piece's outline
ramp = node(nt, "ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, srgb(BODY_EDGE)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 1.0, srgb(BODY_MID)
m_edge = node(nt, "ShaderNodeMapRange"); m_edge.inputs["From Max"].default_value = 9.0
nt.links.new(a_edge.outputs["Fac"], m_edge.inputs["Value"]); nt.links.new(m_edge.outputs["Result"], ramp.inputs["Fac"])
mix = node(nt, "ShaderNodeMix", data_type="RGBA"); mix.inputs["A"].default_value = srgb(EYE_DARK)
nt.links.new(body_fac, mix.inputs["Factor"]); nt.links.new(ramp.outputs["Color"], mix.inputs["B"]); nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
ranged(nt, body_fac, 0.3, ROUGH, bsdf.inputs["Roughness"])
ranged(nt, body_fac, 0.0, SSS, bsdf.inputs["Subsurface Weight"])
ranged(nt, body_fac, 0.0, COAT, bsdf.inputs["Coat Weight"])       # no clear coat and little mirror shine inside the eyes, so they stay dark
ranged(nt, body_fac, 0.12, 0.5, bsdf.inputs["Specular IOR Level"])
bsdf.inputs["Subsurface Radius"].default_value = (5.0, 2.5, 0.8)  # mm
bsdf.inputs["Subsurface Scale"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.04; bsdf.inputs["IOR"].default_value = 1.5

z = np.load(SHELL)


def half(name, key):
    v = z[key + "_verts"]
    co = np.c_[v[:, 0], -v[:, 2], v[:, 1]].astype(np.float32)     # x stays, the outline's y becomes up, the face looks towards -Y
    f = z[key + "_faces"].astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32)); me.polygons.foreach_set("loop_total", np.full(len(f), 3, np.int32))
    me.update(calc_edges=True); me.validate()
    for attr in ("eye", "edge"):
        me.attributes.new(attr, "FLOAT", "POINT").data.foreach_set("value", z[key + "_" + attr].astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.set_sharp_from_angle(angle=0.6)                            # keep the joint's corners crisp
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


front, back = half("Shell_Front", "front"), half("Shell_Back", "back")
if LAYOUT == "exploded":
    back.location.y = 45
elif LAYOUT == "open":
    front.rotation_euler.z = pi; front.location.x = -56          # turned round, so its inside faces the camera
    back.location.x = 56
bpy.context.view_layer.update()

world = sc.world or bpy.data.worlds.new("World"); sc.world = world; world.use_nodes = True
wt = world.node_tree
bg = next(n for n in wt.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (1, 1, 1, 1)
lp = node(wt, "ShaderNodeLightPath")                               # the camera sees plain white; the piece is lit by a dimmer surround
st = node(wt, "ShaderNodeMix", data_type="FLOAT"); st.inputs["A"].default_value = WORLD; st.inputs["B"].default_value = 1.0
wt.links.new(lp.outputs["Is Camera Ray"], st.inputs["Factor"]); wt.links.new(st.outputs["Result"], bg.inputs["Strength"])

corners = np.array([o.matrix_world @ Vector(c) for o in (front, back) for c in o.bound_box])
lo, hi = corners.min(0), corners.max(0)
mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))


def softbox(name, loc, size, strength):
    bm = bpy.data.meshes.new(name)
    sx, sy = size[0] / 2, size[1] / 2
    bm.from_pydata([(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, bm); sc.collection.objects.link(o)
    o.location = mid + Vector(loc)
    o.rotation_euler = Vector(loc).to_track_quat("Z", "Y").to_euler()   # facing the piece
    m = bpy.data.materials.new(name); m.use_nodes = True
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    em = node(m.node_tree, "ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    outn = node(m.node_tree, "ShaderNodeOutputMaterial"); m.node_tree.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    bm.materials.append(m)
    o.visible_camera = False


for args in SOFTBOXES:
    softbox(*args)


def camera(name, offset, ortho=None, lens=85):
    cd = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, cd); sc.collection.objects.link(o)
    o.location = mid + Vector(offset)
    o.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
    cd.clip_start, cd.clip_end = 1, 5000
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    else:
        cd.lens = lens


WIDE = float(hi[0] - lo[0]) + 24                                   # width the front camera shows, mm
camera("Front", (0, -600, 0), ortho=WIDE)
camera("Angle", (-330, -300, 120), lens=85)
sc.camera = bpy.data.objects["Front"]
sc.render.engine = "CYCLES"
sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x = 1600 if WIDE > 180 else 1200
sc.render.resolution_y = int(sc.render.resolution_x * (float(hi[2] - lo[2]) + 24) / WIDE)
sc.render.film_transparent = False
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
bpy.ops.wm.save_mainfile()
print("built", LAYOUT, [(o.name, [round(x, 1) for x in o.dimensions]) for o in (front, back)], "saved", bpy.data.filepath)
