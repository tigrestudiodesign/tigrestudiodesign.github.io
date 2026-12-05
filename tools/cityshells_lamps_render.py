"""City Shells: pendant-lamp family renders (Fig 5.1 / 5.2) from the real analysis meshes.

Each lamp is the city's shell + rib mesh from city-shells/data/<slug>.json (cm, 10 x 10 m roof)
scaled 1 : 25 (40 cm pendant). Cycles, 2700 K LED under the crown, frosted translucent shade,
orange printed ribs, dark room with ceiling so the cords land somewhere.

usage: python3 tools/cityshells_lamps_render.py <out.png> <slugA,slugB,slugC> [W H samples]
"""
import sys, json, math
import bpy
from mathutils import Vector

OUT = sys.argv[1]
SLUGS = sys.argv[2].split(',')
W = int(sys.argv[3]) if len(sys.argv) > 3 else 2560
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96
S = 0.4 / 1000.0          # cm on the 10 m roof -> metres on the 40 cm lamp
CEIL = 2.7

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.cycles.transmission_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.011, 0.010, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0


def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(build(nt), out.inputs[0])
    return m


def principled(nt, col, rough, metal=0.0, coat=0.0):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    return p.outputs[0]


def shade_mat(nt):
    # 2 mm frosted resin: mostly translucent warm white, some diffuse, a soft sheen
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (1.0, 0.93, 0.84, 1)
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (0.86, 0.83, 0.78, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs[0].default_value = (1, 1, 1, 1); gl.inputs[1].default_value = 0.35
    m1 = nt.nodes.new('ShaderNodeMixShader'); m1.inputs[0].default_value = 0.68
    nt.links.new(df.outputs[0], m1.inputs[1]); nt.links.new(tr.outputs[0], m1.inputs[2])
    m2 = nt.nodes.new('ShaderNodeMixShader'); m2.inputs[0].default_value = 0.06
    nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(gl.outputs[0], m2.inputs[2])
    return m2.outputs[0]


M_SHADE = mat('shade', shade_mat)
M_RIB = mat('rib', lambda nt: principled(nt, (1.0, 0.16, 0.035), 0.42))
M_ALU = mat('alu', lambda nt: principled(nt, (0.82, 0.83, 0.85), 0.22, metal=1.0))
M_CORD = mat('cord', lambda nt: principled(nt, (0.03, 0.03, 0.03), 0.5))
M_ROOM = mat('room', lambda nt: principled(nt, (0.10, 0.095, 0.09), 0.9))


def led_mat(nt):
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1.0, 0.78, 0.55, 1); e.inputs[1].default_value = 14
    return e.outputs[0]


M_LED = mat('led', led_mat)


def mesh_obj(name, v, f, m, smooth=True):
    pts = [((v[i] - 500) * S, (v[i + 1] - 500) * S, v[i + 2] * S) for i in range(0, len(v), 3)]
    tris = [tuple(f[i:i + 3]) for i in range(0, len(f), 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], tris); me.validate(); me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me); o.data.materials.append(m)
    bpy.context.collection.objects.link(o)
    return o


def cyl(name, r, h, m, loc, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def lamp(slug, loc, rotz):
    d = json.load(open(f'city-shells/data/{slug}.json'))
    root = bpy.data.objects.new('lamp_' + slug, None); bpy.context.collection.objects.link(root)
    sh = mesh_obj(slug + '_shell', d['shell']['v'], d['shell']['f'], M_SHADE)
    sol = sh.modifiers.new('t', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = 0
    rb = mesh_obj(slug + '_ribs', d['ribs']['v'], d['ribs']['f'], M_RIB, smooth=False)
    v = d['shell']['v']
    crown = max(v[i + 2] for i in range(0, len(v), 3)) * S
    parts = [sh, rb,
             cyl(slug + '_cap', 0.016, 0.022, M_ALU, (0, 0, crown + 0.011)),
             cyl(slug + '_led', 0.03, 0.002, M_LED, (0, 0, crown - 0.012))]
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rotz))
    top = loc[2] + crown + 0.022
    cyl(slug + '_cord', 0.0012, CEIL - top, M_CORD, (loc[0], loc[1], (CEIL + top) / 2), verts=12)
    # the LED itself: a small warm point light under the crown
    L = bpy.data.lights.new(slug + '_L', 'POINT'); L.energy = 14; L.shadow_soft_size = 0.02
    L.color = (1.0, 0.72, 0.45)
    lo = bpy.data.objects.new(slug + '_L', L); bpy.context.collection.objects.link(lo)
    lo.location = (loc[0], loc[1], loc[2] + crown - 0.022)


# three lamps, staggered heights and depths, each turned so a different face of its city shows
A, B, C = SLUGS
lamp(A, (-0.62, 0.12, 1.96), 18)
lamp(B, (0.00, -0.12, 1.80), -9)
lamp(C, (0.62, 0.16, 1.92), 33)

# room: a dark ceiling, to catch the spill
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, CEIL)); bpy.context.active_object.data.materials.append(M_ROOM)

# soft cool rim from behind-left so the shade edges read against the dark
R = bpy.data.lights.new('rim', 'AREA'); R.energy = 18; R.size = 1.2; R.spread = math.radians(35); R.color = (0.78, 0.86, 1.0)
ro = bpy.data.objects.new('rim', R); bpy.context.collection.objects.link(ro)
ro.location = (-1.6, 1.9, 1.75); ro.rotation_euler = (math.radians(-70), math.radians(-40), 0)
ro.rotation_mode = 'XYZ'
d = Vector((0, 0.05, 1.9)) - ro.location
ro.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

cam = bpy.data.cameras.new('cam'); cam.lens = 34; cam.sensor_width = 36
co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = (0.0, -1.62, 0.92)
tgt = Vector((0.0, 0.02, 1.94))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = 4.0

sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
