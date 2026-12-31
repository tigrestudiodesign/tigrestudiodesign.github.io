"""TEXTILE PARK: the park in late sun, built from the same geometry as the single-ball render (Dec 31 2026).
Each ball is built by tools/textile_park_built.py's own frame / cast node / foot / panel / lacing / rubber-ring code
(frame lines, hole recipe and colour from the page's #park-data; hardware proposed, see textile_park_node.py), then moved
to its place in the park. Same sun and sky as the single-ball hero. Nothing here is built; the render is a proposal.
usage: python3.11 tools/textile_park_row.py park.json OUT.png [W H SPP]
env: BALLS "bi:x,y,rotdeg;..." (default below)  CAM "x,y,z,tx,ty,tz,lens"  EXP (default .30)
Shipped Dec 31 2026 (park_built.webp): defaults below (tree line pushed back 27 m and scaled 1.4x with a low shrub row, sun at -4,7,3.67,
balls 01 and 04 moved forward so every ball stands in direct sun), 1920 1080 96, EXP .30, cwebp -q 90. Earlier wip try: rendered from a saved .blend with the
camera, ring colour, paving size and tree line set the way the defaults now do; cwebp -q 90)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[:]
J, OUT = A[1], A[2]; W, H, SPP = (int(x) for x in (A[3:6] or (960, 540, 16)))
BALLS = [(int(b.split(':')[0]), *[float(v) for v in b.split(':')[1].split(',')]) for b in
         os.environ.get('BALLS', '7:0,0,12;2:-8.4,4.4,37;0:5.0,9.5,20;3:-0.6,15.0,4').split(';')]
CAM = [float(v) for v in os.environ.get('CAM', '4.4,-11.4,2.9,-1.2,6.0,2.0,30').split(',')]
geo = open(os.path.join(HERE, 'textile_park_exploded.py')).read(); geo = geo[:geo.index('# ---------- scene ----------')]
bsrc = open(os.path.join(HERE, 'textile_park_built.py')).read(); part = bsrc[bsrc.index('def lin(h)'):bsrc.index("PV = mat('paving'")]
G = {'__name__': 'row'}; first = True
for bi, x, y, rot in BALLS:
    sys.argv = ['x', J, str(bi), OUT, '1', '1', '1']; exec(compile(geo, 'geo', 'exec'), G)
    bpy = G['bpy']
    if first:
        bpy.ops.wm.read_factory_settings(use_empty=True); first = False
    G.update(os=os, sys=sys, math=math, random=random, HERE=HERE, V3=G['mathutils'].Vector, sc=bpy.context.scene, LIFT=.13, TR=.04, HUB=.078); random.seed(4 + bi)
    before = set(bpy.data.objects)
    exec(compile(part, 'ball', 'exec'), G)
    new = [o for o in bpy.data.objects if o not in before and o.parent is None and o.users_collection]
    e = bpy.data.objects.new('ball%d' % bi, None); G['sc'].collection.objects.link(e); e.location = (x, y, 0); e.rotation_euler = (0, 0, math.radians(rot))
    for o in new: o.parent = e
    c = G['lin'](G['HEX'])                                               # rubber ring in the ball's own colour (built.py mixes in orange)
    for m in bpy.data.materials:
        if m.name.startswith('rubber') and not m.name.startswith('rubber pale') and not m.get('row'):
            m['row'] = 1
            for n in m.node_tree.nodes:
                if n.type == 'VALTORGB': n.color_ramp.elements[0].color = c; n.color_ramp.elements[1].color = tuple(v * .75 for v in c[:3]) + (1,)
    for m in bpy.data.materials:                                         # pale centre disc a step darker so the white feet read
        if m.name.startswith('rubber pale') and not m.get('row'):
            m['row'] = 1
            for n in m.node_tree.nodes:
                if n.type == 'VALTORGB': n.color_ramp.elements[0].color = G['lin']('#ABA598'); n.color_ramp.elements[1].color = G['lin']('#99938A')
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = G['lin']('#ABA598')
    print('ball', bi, len(new), 'objects')
sys.argv = A; bpy = G['bpy']; sc = bpy.context.scene; V3 = G['mathutils'].Vector; mat = G['mat']; lin = G['lin']; add = G['add']; tube = G['tube']; FR = G['FR']; random.seed(11)
# paving: one slab grid as a brick texture (1.2 m slabs, 6 mm joints), lawn beyond, trees behind
PV = bpy.data.materials.new('paving'); PV.use_nodes = True; t = PV.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .86
tc = t.nodes.new('ShaderNodeTexCoord'); br = t.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1; br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 1.2; br.inputs['Row Height'].default_value = 1.2; br.inputs['Mortar Size'].default_value = .006; br.inputs['Mortar Smooth'].default_value = .3
br.inputs['Color1'].default_value = lin('#8E918E'); br.inputs['Color2'].default_value = lin('#999B97'); br.inputs['Mortar'].default_value = lin('#6C6F6C'); t.links.new(tc.outputs['Object'], br.inputs['Vector'])
nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 8; t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = .18; t.links.new(br.outputs['Color'], mx.inputs[6]); t.links.new(nz.outputs['Color'], mx.inputs[7]); t.links.new(mx.outputs[2], b.inputs['Base Color'])
bm_ = t.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .5; bm_.inputs['Distance'].default_value = .003; t.links.new(br.outputs['Fac'], bm_.inputs['Height']); t.links.new(bm_.outputs[0], b.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6.5, -.0005)); o = bpy.context.object; o.scale = (28, 31, 1); o.data.materials.append(PV)
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -.03)); bpy.context.object.data.materials.append(mat('lawn', '#4E6B2C', .95, h2='#77903F', scale=1.5, bump=.8, dist=.08))
LF = [mat('leaf%d' % i, a, .8, h2=c, scale=5, bump=1., dist=.25, trans=.25) for i, (a, c) in enumerate((('#3F5A26', '#6E8C3A'), ('#4B6A2E', '#8CA24A'), ('#33502A', '#5C7F3C')))]; BK = mat('bark', '#5B4A3A', .9)
base = []
for k in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(0, -500, 0)); o = bpy.context.object; tx = bpy.data.textures.new('t%d' % k, 'CLOUDS'); tx.noise_scale = .34; d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .75; tx2 = bpy.data.textures.new('u%d' % k, 'CLOUDS'); tx2.noise_scale = .09; d2 = o.modifiers.new('d2', 'DISPLACE'); d2.texture = tx2; d2.strength = .28; add(o, LF[k]); base.append(o)
TY, TS = float(os.environ.get('TREE_Y', 14)), float(os.environ.get('TREE_S', 1.4))   # tree line pushed back and scaled up (Dec 31 retry) so its shadow stops short of the balls
for i in range(int(46 * 1.1)):
    x = -50 + i * 2.1 + random.uniform(-.7, .7); y = random.uniform(30, 42) + TY; s = random.uniform(2.0, 3.4) * TS; tube((x, y, 0), (x, y, 2.8 * TS), .16 * TS, BK, 12)
    for q in range(3): c = base[(i + q) % 3].copy(); sc.collection.objects.link(c); c.location = (x + random.uniform(-.9, .9) * TS, y + random.uniform(-.6, .6) * TS, (3.4 + q * .7) * TS + s * .55); c.scale = [s * random.uniform(.6, .85)] * 3; c.rotation_euler = (random.random() * 6, random.random() * 6, 0)
    c = base[i % 3].copy(); sc.collection.objects.link(c); c.location = (x + random.uniform(-1, 1), y - 1.8 * TS, 1.3 * TS); c.scale = (s * .62, s * .5, s * .38); c.rotation_euler = (0, 0, random.random() * 6)   # low shrub under the crowns: no pale sky gap behind the frames
WD = mat('wood', '#A9774A', .6, h2='#8A5C36', scale=9, bump=.2, dist=.003)                    # two benches, 450 mm high
for bx, by in ((-4.4, 2.4), (4.3, 3.6)):
    for k in range(4): bpy.ops.mesh.primitive_cube_add(size=1, location=(bx, by + k * .105, .44)); o = bpy.context.object; o.scale = (1.8, .09, .035); o.data.materials.append(WD); bv = o.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3
    for x in (bx - .7, bx + .7): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, by + .15, .21)); o = bpy.context.object; o.scale = (.06, .36, .42); o.data.materials.append(FR)
for (bx, by, h) in ((2.75, -1.35, '#0138F8'), (-3.2, 4.9, '#E92100'), (5.6, 5.1, '#58BFE6')):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.11, location=(bx, by, .11)); add(bpy.context.object, mat('ball', h, .4, coat=.3))
# late sun from behind the balls (back-left): rims on the tubes, hole shadows fall toward the camera
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA' if 'NISHITA' in [i.identifier for i in sk.bl_rna.properties['sky_type'].enum_items] else 'HOSEK_WILKIE'
if sk.sky_type == 'NISHITA': sk.sun_disc = False; sk.sun_elevation = math.radians(24); sk.sun_rotation = math.radians(-62); sk.air_density = 1.1; sk.dust_density = 1.6
nt.links.new(sk.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .10
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 4.6; s.angle = math.radians(.9); s.color = lin('#FFE3BE')[:3]; so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.rotation_euler = (V3((0, 0, 0)) - V3([float(v) for v in os.environ.get('SUN', '-4.0,7.0,3.67').split(',')])).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = CAM[:3]; tg = V3(CAM[3:6]); cam.lens = CAM[6]; co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (V3((0, 0, 1.5)) - co.location).length; cam.dof.aperture_fstop = 4.0
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 7; sc.cycles.adaptive_threshold = .02; sc.cycles.use_auto_tile = True; sc.cycles.tile_size = 512   # 512 px tiles: full-frame tiles ran out of memory on an 8 GB box
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', .30))
if os.environ.get('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
