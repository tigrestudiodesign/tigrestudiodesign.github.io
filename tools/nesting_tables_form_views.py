"""Nesting Tables · FORM views from the same procedural geometry as tools/nesting_tables_render.py.
The geometry + materials block of that script is executed as-is (single source of truth); only the studio,
lights and cameras are replaced with a product-photography cove (large soft key from the side, weak fill,
thin rim, grid cove with a contact shadow).

Usage: /usr/bin/python3.11 tools/nesting_tables_form_views.py -- OUT.png SHOT
  SHOT = seq (env T=0..1, 1 = pulled apart, 0 = closed) | top | joint | base | clay
  env RES (long side px, default 1200), SPP (default 48), CLAY=1 for a grey check render"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[sys.argv.index('--')+1]; SHOT = sys.argv[sys.argv.index('--')+2]
src = open(os.path.join(HERE, 'nesting_tables_render.py')).read().split('# ---------------- studio')[0]
sys.argv = [sys.argv[0], '--', OUT, 'form']          # geometry block reads OUT/SHOT from argv; 'form' skips its own layouts
G = {'__name__': 'nt_geom'}; exec(compile(src, 'nesting_tables_render.py', 'exec'), G)
import bpy, bmesh, mathutils
from mathutils import Vector
sc = G['sc']; X = G['X']; Y = G['Y']; hx = G['hx']; GROUP = G['GROUP']
RES = int(os.environ.get('RES', '1200')); SPP = int(os.environ.get('SPP', '48'))
CX, CY = X(451.5), Y(192.5)                           # centre of the closed block in plan

prod = [o for o in sc.objects]
# close-ups show the smooth-shaded box faces wobbling; keep faces flat and smooth only across the bevels
for o in prod:
    if o.type == 'MESH' and any(m.type == 'BEVEL' for m in o.modifiers):
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
if os.environ.get('CLAY'):
    cl = bpy.data.materials.new('clay'); cl.use_nodes = True; b = cl.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hx('#E8E4DC'); b.inputs['Roughness'].default_value = .7
    for o in prod:
        if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(cl)

# ---- nest sequence: slide each table out along the direction it leaves the block
if SHOT == 'seq':
    t = float(os.environ.get('T', '1'))
    for k, d in (('lilac', (-0.34, -0.10)), ('sage', (0.0, 0.40)), ('yellow', (0.36, -0.12))):
        for o in GROUP[k]:
            if o.parent is None: o.location = (o.location[0]+d[0]*t, o.location[1]+d[1]*t, o.location[2])

# ---- studio: grid cove, a shade greyer than the page paper
def cove(R=1.1, back=1.9):
    bm = bmesh.new()
    prof = [(-4.0, 0.0)] + [(back-R + R*math.sin(math.radians(90*i/24)), R - R*math.cos(math.radians(90*i/24))) for i in range(25)] + [(back, 4.0)]
    rows = [[bm.verts.new((CX+x, CY+y, z)) for (y, z) in prof] for x in (-5, 5)]
    for j in range(len(prof)-1): bm.faces.new((rows[0][j], rows[1][j], rows[1][j+1], rows[0][j+1]))
    me = bpy.data.meshes.new('cyc'); bm.to_mesh(me); o = bpy.data.objects.new('cyc', me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('floor'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .1; br.inputs['Row Height'].default_value = .1; br.inputs['Mortar Size'].default_value = .0009
    for k in ('Color1', 'Color2'): br.inputs[k].default_value = hx(os.environ.get('FLOOR', '#E3DED4'))
    br.inputs['Mortar'].default_value = hx('#CDC6B9'); L.new(tc.outputs['Object'], br.inputs['Vector'])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .08; ao.samples = 16
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .45; L.new(ao.outputs['AO'], mr.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(br.outputs['Color'], mul.inputs['A']); L.new(mr.outputs['Result'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color'])
    o.data.materials.append(m); return o
cove()
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs['Color'].default_value = hx('#D9D3C7'); wd.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WSTR', '0.08'))
pc = bpy.data.collections.new('prod'); sc.collection.children.link(pc)
for o in prod:
    for c in o.users_collection: c.objects.unlink(o)
    pc.objects.link(o)
def area(name, loc, size, energy, col='#ffffff', tgt=(0, 0, .2), sx=None, link=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size
    if sx: l.size_y = sx
    l.energy = energy; l.color = hx(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = Vector(loc)+Vector((CX, CY, 0))
    o.rotation_euler = (Vector(tgt)+Vector((CX, CY, 0))-o.location).to_track_quat('-Z', 'Y').to_euler()
    if link: o.light_linking.receiver_collection = pc
    return o
K = float(os.environ.get('KEY', '60'))
# key: big softbox camera-left and above; fill: weak, camera-right; rims: behind, product only; top: gentle sheen on the tops
area('key', (-1.9, -1.2, 1.7), 1.6, K, tgt=(0, 0, .25), sx=1.1)
area('fill', (2.0, -1.4, .7), 1.6, K*.12, '#EEF3FF')
area('rim', (1.2, 1.6, 1.1), .5, K*.45, tgt=(0, 0, .3), sx=1.4, link=True)
area('rim2', (-1.4, 1.4, 1.0), .4, K*.25, tgt=(0, 0, .3), sx=1.2, link=True)
area('top', (0, -.3, 2.4), 1.2, K*.22, tgt=(0, 0, .3))

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
def look(loc, tgt, lens, f=None):
    co.location = loc; d = Vector(tgt)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.aperture_fstop = f; cam.dof.focus_distance = d.length
def res(a):
    sc.render.resolution_x = RES; sc.render.resolution_y = int(RES*a)
if SHOT in ('seq', 'clay'):
    look((CX+1.55, CY-2.75, 2.05), (CX+0.06, CY-0.01, 0.16), 50, 16); res(0.66)
elif SHOT == 'top':
    cam.type = 'ORTHO'; cam.ortho_scale = 1.2; co.location = (CX, CY, 3.0); co.rotation_euler = (0, 0, 0); res(1.0)
elif SHOT == 'joint':   # yellow top: the notch where the terrazzo post and green strip come up flush with the linoleum
    look((X(489)+0.40, Y(368)-0.24, 0.64), (X(471), Y(336), 0.43), 85, 5.6); res(0.75)
elif SHOT == 'base':    # terrazzo post + green strip meeting the floor
    look((X(470)-0.30, Y(368)-0.52, 0.16), (X(474), Y(368), 0.07), 85, 5.6); res(0.75)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', '1'))
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXP', '0'))
sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print('DONE', OUT)
