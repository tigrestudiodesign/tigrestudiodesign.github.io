"""Node Kit: colourway render in product light, from the real model (node-kit/data/nodekit.glb), Blender Cycles.
Same materials and colour table as tools/nodekit_way_render.py (the builder's WAYS in node-kit/nodekit.js);
only the stage and light change: a graded paper-tone sweep, one large soft key from the side, a weak fill,
a thin white rim linked to the bike only, a long strip above for the highlight line on the gloss tubes,
and a hard-edged contact shadow under the tyres. Standard view, so the hex values read true.
usage: /usr/bin/python3.11 tools/nodekit_cw_product.py "<Way name>" <out.png> [W H spp]
The shipped renders (all three colourways, Dec 30 2026) use one rig: NK_KEYBIKE=.999 NK_TOPBIKE=.01 NK_RIM=0 NK_STRIP=0
  NK_STRIP2=0 NK_TUBESTRIPS=1 NK_TPHI=-25 NK_TTE=160 NK_DTE=160 NK_SW=.04 NK_TLEN=1.6 (top light kept on the sweep only, and two
  thin strips parallel to the top and down tubes, placed on the mirror ray, so each tube carries one unbroken line), EXR, then
  tools/nodekit_cw_tone.py at its defaults.
"""
import sys, os, math, re
import bpy, bmesh
from mathutils import Vector

WAY = sys.argv[1]; OUT = sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1125
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 64
E = lambda k, d: float(os.environ.get(k, d))

js = open('node-kit/nodekit.js').read()
m = re.search(r"'" + re.escape(WAY) + r"':\{([^}]*)\}", js)
WC = dict(re.findall(r"(\w+):'(#[0-9A-Fa-f]{6})'", m.group(1)))

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='node-kit/data/nodekit.glb')
sc = bpy.context.scene
bike = [o for o in bpy.data.objects if o.type == 'MESH']
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = E('NK_EXP', '-2.4')

MAP = {'Frame · Bone': ('frame', .22), 'Lug · Graphite': ('joint', .3), 'Shoe · PA12-GF yellow': ('clip', .55),
       'Latch · Hot orange': ('latch', .45), 'Tan wall': ('touch', .6), 'Saddle': ('touch', .55),
       'Your bottle': ('acc', .3)}
for mt in bpy.data.materials:
    if not mt.node_tree: continue
    p = next((n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p: continue
    if mt.name in MAP:
        part, r = MAP[mt.name]
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin(WC[part]); p.inputs['Roughness'].default_value = r
        if part in ('frame', 'joint'):   # 85 GU painted steel + clear coat
            p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = .03
    if mt.name == 'Snack pod':
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin('#F2C14E' if WC['clip'].upper() == '#0B0B0C' else WC['clip'])
    if mt.name == 'Tyre':
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin('#141414'); p.inputs['Roughness'].default_value = .8
# tyre wall band (the builder draws it as a thin torus inside the tyre: WR-.03, r .006, colour 'wall')
if os.environ.get('NK_WALL', '1') == '1':
    mw = bpy.data.materials.new('wall'); mw.use_nodes = True
    pw = mw.node_tree.nodes['Principled BSDF']; pw.inputs['Base Color'].default_value = lin(WC['wall']); pw.inputs['Roughness'].default_value = .75
    for t in [o for o in bpy.data.objects if o.name.startswith('wheel_') and o.name.endswith('_tyre')]:
        ps = [t.matrix_world @ Vector(c) for c in t.bound_box]
        lo_ = Vector(map(min, *ps)); hi_ = Vector(map(max, *ps)); dim = hi_ - lo_; c = (lo_ + hi_) / 2
        thin = min(range(3), key=lambda i: dim[i]); WRr = max(dim) / 2
        rot = {0: (0, math.pi / 2, 0), 1: (math.pi / 2, 0, 0), 2: (0, 0, 0)}[thin]
        for sgn in (-1, 1):
            off = Vector((0, 0, 0)); off[thin] = sgn * .0105
            bpy.ops.mesh.primitive_torus_add(major_radius=WRr - .027, minor_radius=.0075, major_segments=160, minor_segments=24, location=c + off, rotation=rot)
            bpy.context.active_object.data.materials.append(mw); bpy.ops.object.shade_smooth(); bike.append(bpy.context.active_object)

for o in bike:
    for poly in o.data.polygons: poly.use_smooth = True

lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in bike:
    for c in o.bound_box:
        v = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
ctr = (lo + hi) / 2; size = hi - lo
ground = lo.z + E('NK_SINK', '.004')   # tyres sit 4 mm into the sweep: a loaded tyre's contact patch, not a tangent point
ax = Vector((1, 0, 0)) if size.x >= size.y else Vector((0, 1, 0))
side = Vector((0, 1, 0)) if size.x >= size.y else Vector((1, 0, 0))   # camera sits on -side

# cyclorama: floor that bends up into a back wall, radius 1.2 m, behind the bike (+side)
bm = bmesh.new()
R = 1.2; back = 2.2
prof = [(-8.0 + i * .25, 0.0) for i in range(int((back - R + 8) / .25) + 1)]
for k in range(1, 17):
    a = k / 16 * math.pi / 2
    prof.append((back - R + R * math.sin(a), R - R * math.cos(a)))
prof += [(back, R + i * .4) for i in range(1, 12)]
rows = []
for x in (-7.0, 7.0):
    rows.append([bm.verts.new(ctr + ax * x + side * d + Vector((0, 0, ground - ctr.z + z))) for d, z in prof])
for j in range(len(prof) - 1):
    bm.faces.new((rows[0][j], rows[0][j + 1], rows[1][j + 1], rows[1][j]))
me = bpy.data.meshes.new('cyc'); bm.to_mesh(me); cyc = bpy.data.objects.new('cyc', me)
bpy.context.collection.objects.link(cyc)
for poly in me.polygons: poly.use_smooth = True
mf = bpy.data.materials.new('sweep'); mf.use_nodes = True
pf = mf.node_tree.nodes['Principled BSDF']; pf.inputs['Base Color'].default_value = lin(os.environ.get('NK_BG', '#D9D2C5'))
pf.inputs['Roughness'].default_value = .9
me.materials.append(mf)

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#D9D2C5'); w.node_tree.nodes['Background'].inputs[1].default_value = E('NK_WORLD', '.05')

def area(name, e, s, loc, col=(1, 1, 1), sy=None, aim=None):
    a = bpy.data.lights.new(name, 'AREA'); a.energy = e; a.color = col
    if sy: a.shape = 'RECTANGLE'; a.size = s; a.size_y = sy
    else: a.size = s
    o = bpy.data.objects.new(name, a); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = ((aim if aim is not None else ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

# key: large soft box, camera-left of the bike's front, high; casts the shadow back and right onto the sweep
key = area('key', E('NK_KEY', '700'), E('NK_KS', '.6'), ctr + side * -E('NK_KSD', '1.1') + ax * E('NK_KAX', '2.6') + Vector((0, 0, E('NK_KZ', '2.0'))), (1, .97, .92))
fill = area('fill', E('NK_FILL', '30'), 3.0, ctr + side * -3.2 + ax * -2.0 + Vector((0, 0, .7)), (.95, .97, 1))
# strip above, along the bike: its reflection is the highlight line on the gloss top and down tubes
strip = area('strip', E('NK_STRIP', '260'), max(size.x, size.y) * E('NK_SLEN', '1.1'), ctr + Vector((0, 0, 1.25)) + side * -.35, sy=E('NK_SW', '.22'))
if os.environ.get('NK_SSIDE'):   # strip moved toward the camera and aimed at the bike: its line lands on the front of the tube
    strip.location = ctr + side * -E('NK_SSIDE', '1') + Vector((0, 0, E('NK_SZ', '1')))
    strip.rotation_euler = (ctr - strip.location).to_track_quat('-Z', 'Y').to_euler()
else:
    strip.rotation_euler = (math.radians(-12), 0, 0) if ax.x else (0, math.radians(12), math.pi / 2)
# second strip, in front of the bike and low, tilted along the down tube: its reflection is the line on the down tube
strip2 = area('strip2', E('NK_STRIP2', '140'), E('NK_S2W', '.22'), ctr + side * -1.6 + ax * .35 + Vector((0, 0, .55)), sy=1.2)
# broad soft top over the floor: the tyre blocks it right underneath, which gives the tight contact shadow
top = area('top', E('NK_TOP', '110'), E('NK_TS', '.5'), ctr + Vector((0, 0, 2.2)))
# thin rim from behind-right, linked to the bike only, so the sweep is not washed
rim = area('rim', E('NK_RIM', '320'), .9, ctr + side * 2.0 + ax * -1.8 + Vector((0, 0, 1.4)))
if os.environ.get('NK_RIMLEN'):   # long rim strip: its line runs the whole length of the top tube instead of stopping part way
    rim.data.shape = 'RECTANGLE'; rim.data.size = E('NK_RIMLEN', '3'); rim.data.size_y = .15
    rim.location = ctr + side * 2.0 + Vector((0, 0, 1.4)); rim.rotation_euler = (ctr - rim.location).to_track_quat('-Z', 'Y').to_euler()
bc = bpy.data.collections.new('bike_only'); sc.collection.children.link(bc)
for o in bike: bc.objects.link(o)
rim.light_linking.receiver_collection = bc
strip.light_linking.receiver_collection = bc
strip2.light_linking.receiver_collection = bc
# optional split key (Bone): the sweep keeps the full key and its cast shadow, the bike gets NK_KEYBIKE x the key,
# so a near-white gloss frame sits at ~200-215 and the strip's highlight line reads above it (lesson l-cream-gloss-line)
KB = E('NK_KEYBIKE', '1'); KSW = E('NK_KEYSWEEP', '1')
if KB != 1 or KSW != 1:
    sw = bpy.data.collections.new('sweep_only'); sc.collection.children.link(sw); sw.objects.link(cyc)
    key.light_linking.receiver_collection = sw; key.data.energy *= KSW
    kb = area('key_bike', key.data.energy / KSW * KB, key.data.size, tuple(key.location), (1, .97, .92))
    kb.light_linking.receiver_collection = bc
    tb = E('NK_TOPBIKE', '1')
    tsw = E('NK_TOPSWEEP', '1')
    if tb != 1 or tsw != 1:
        top.light_linking.receiver_collection = sw; top.data.energy *= tsw
        t2 = area('top_bike', top.data.energy / tsw * tb, top.data.size, tuple(top.location)); t2.light_linking.receiver_collection = bc

cam = bpy.data.cameras.new('c'); cam.lens = E('NK_LENS', '58')
co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = ctr + side * -3.55 + ax * 1.35 + Vector((0, 0, .32))
tgt = ctr + Vector((0, 0, .02))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = 8
# tube strips (NK_TUBESTRIPS=1): one long thin strip parallel to the top tube and one parallel to the down tube, each in
# front of and above its tube, so each tube gets one continuous highlight line along its whole length. The tube ends are
# picked as pixels in the 2000 x 1125 frame and projected back onto the bike's plane.
if os.environ.get('NK_TUBESTRIPS') == '1':
    from mathutils import Matrix
    bpy.context.view_layer.update()
    def px2world(u, v):
        fr = [co.matrix_world @ c for c in cam.view_frame(scene=sc)]   # tr, br, bl, tl
        tr, br, bl, tl = fr
        fu, fv = u / 2000, v / 1125
        top_ = tl.lerp(tr, fu); bot_ = bl.lerp(br, fu); pt = top_.lerp(bot_, fv)
        o = co.matrix_world.translation; d = (pt - o).normalized()
        t = (side.dot(ctr) - side.dot(o)) / side.dot(d)
        return o + d * t
    for nm, envk, dflt, en in (('strip_tt', 'NK_TT', '840,336,1210,304', 'NK_TTE'), ('strip_dt', 'NK_DT', '1230,450,960,704', 'NK_DTE')):
        u1, v1, u2, v2 = [float(x) for x in os.environ.get(envk, dflt).split(',')]
        p1, p2 = px2world(u1, v1), px2world(u2, v2); mid = (p1 + p2) / 2; dv = (p2 - p1).normalized()
        off = (side * -E('NK_TSIDE', '1.3') + Vector((0, 0, E('NK_TZ', '1.1')))).normalized() * E('NK_TD', '1.7')
        if os.environ.get('NK_TPHI'):   # place the strip where the mirror ray lands for a line at NK_TPHI deg above the tube's middle
            v = (mid - co.matrix_world.translation).normalized()
            nb = (-v - dv * (-v).dot(dv)).normalized(); up_ = Vector((0, 0, 1)); upp = (up_ - dv * up_.dot(dv) - nb * up_.dot(nb)).normalized()
            ph = math.radians(E('NK_TPHI', '30')); n_ = (nb * math.cos(ph) + upp * math.sin(ph)).normalized()
            r_ = v - 2 * v.dot(n_) * n_; off = r_.normalized() * E('NK_TD', '1.7')
        loc = mid + off
        L = bpy.data.lights.new(nm, 'AREA'); L.shape = 'RECTANGLE'; L.size = (p2 - p1).length * E('NK_TLEN', '3'); L.size_y = E('NK_SW', '.025')
        L.energy = E(en, '200'); ob = bpy.data.objects.new(nm, L); bpy.context.collection.objects.link(ob)
        zl = (loc - mid).normalized(); xl = (dv - zl * dv.dot(zl)).normalized(); yl = zl.cross(xl)
        ob.matrix_world = Matrix((xl, yl, zl)).transposed().to_4x4() @ Matrix.Identity(4)
        ob.location = loc
        ob.light_linking.receiver_collection = bc
        print(nm, 'from', tuple(round(x, 3) for x in p1), 'to', tuple(round(x, 3) for x in p2))
sc.render.filepath = OUT
if os.environ.get('NK_BORDER'):   # test crops only: x0,y0,x1,y1 as fractions (y from the bottom)
    b = [float(v) for v in os.environ['NK_BORDER'].split(',')]
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = b
if OUT.endswith('.exr'):   # linear EXR: highlights rolled off later by tools/nodekit_cw_tone.py (soft knee, then sRGB)
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    sc.view_settings.view_transform = 'Standard'
else:
    sc.render.image_settings.file_format = 'PNG'
print('way', WAY, WC, 'size', tuple(round(x, 2) for x in size), 'axis', tuple(ax))
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
