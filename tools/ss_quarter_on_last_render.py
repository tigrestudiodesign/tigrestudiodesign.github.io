"""Render the APP-A quarter panel laid on Henry's TS-LAST-01 last (geometry from ss_quarter_on_last.py).
usage: /usr/bin/python3.11 ss_quarter_on_last_render.py WRAP.npz OUT.png W H SPP [wide|sq]
Product light: one big soft key from the side, fill under a tenth, a thin rim linked to the panel only, graded sweep, contact shadow."""
import bpy, sys, math, os, numpy as np
from mathutils import Vector
NPZ, OUT, RX, RY, SPP = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); CROP = sys.argv[6] if len(sys.argv) > 6 else 'wide'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough=.5, coat=0, sheen=0, bump=0, scale=900):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Specular IOR Level'].default_value = .35
    if bump:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .002; L.new(t.outputs[0], p.inputs['Height']); L.new(p.outputs[0], b.inputs['Normal'])
    return m
D = np.load(NPZ)
def ob(name, m, smooth_angle=30, recalc=False):
    V = D[name+'_V'] * K; F = D[name+'_F'].tolist()
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.update()
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth_angle)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
O, G = '#FF4A12', '#2A2C30'
or_ = mat('grip', O, .46, coat=.08, bump=.08); or2 = mat('grip2', '#E8461A', .48, bump=.08); mid = mat('mid', '#B83A14', .52, bump=.08); gr = mat('flex', G, .6, bump=.10)
tu = mat('tulle', '#BDB4A4', .88, sheen=.15, bump=.25, scale=2600)   # printed-on tulle, drawn as a fine matte fabric (no weave modelled)
last = mat('last', '#9A948A', .62, bump=.03, scale=400)
parts = [ob('b5', or_), ob('b4', or2), ob('b3', mid), ob('b2', mid), ob('b1', gr), ob('tulle', tu, 80, True)]
lo = ob('last', last, 70, True)
# sweep, a shade darker than the page paper
def sweep(col, yb=1.6, R=1.4):
    P = [(y, 0) for y in np.linspace(-9, yb, 6)] + [(yb+R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 30)][1:] + [(yb+R, z) for z in (4, 12)]
    V = [(x, y, z) for y, z in P for x in (-14, 14)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]
    me = bpy.data.meshes.new('sw'); me.from_pydata(V, [], F); me.shade_smooth(); me.materials.append(mat('bg', col, .9)); o = bpy.data.objects.new('sw', me); bpy.context.collection.objects.link(o)
sweep('#CFC6B8')
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WORLD', '.06')); sc.world = w
C = Vector((1.33, 0, .36))
KE = float(os.environ.get('KEY', '260'))
KX = float(os.environ.get('KX', '-1.9')); area((C.x+KX, -float(os.environ.get('KY', '2.4')), float(os.environ.get('KZ', '2.4'))), C, 1.4, 1.1, KE, '#FFF4E6')                         # key: big, soft, high front-left of the lateral side
area((C.x-1.6*KX, -1.6, .9), C, 1.6, 1.6, KE*.05, '#FFE8D6')                       # fill, under a tenth
area((C.x-.6*KX, 1.9, 1.6), C, .25, 2.2, KE*float(os.environ.get('RIM', '.8')), '#FFFFFF', parts)         # rim on the far edge, product only
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co); sc.camera = co
if CROP == 'sq':
    c.lens = float(os.environ.get('LENS', '40')); co.location = (C.x+float(os.environ.get('CX', '-1.5')), -float(os.environ.get('CY', '4.3')), float(os.environ.get('CZ', '1.8'))); look = C + Vector((0, 0, .02))
else:
    c.lens = float(os.environ.get('LENS', '50')); co.location = (C.x+float(os.environ.get('CX', '.9')), -float(os.environ.get('CY', '4.6')), float(os.environ.get('CZ', '1.7'))); look = C + Vector((0, 0, -.02))
co.rotation_euler = (look-co.location).to_track_quat('-Z', 'Y').to_euler()
c.dof.use_dof = True; c.dof.aperture_fstop = 9; c.dof.focus_distance = (Vector((C.x, -.35, .4))-co.location).length
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXP', '0')); sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print('DONE', OUT)
