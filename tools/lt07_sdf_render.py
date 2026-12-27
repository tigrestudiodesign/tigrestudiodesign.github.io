"""LATTICE TEXTILES form close-up, step 2: render the signed-distance rebuild of 07 LATTICE GRADIENTE (tools/lt07_sdf_build.py)
in Blender Cycles. A fine crop is in focus; a coarse rebuild of the whole sample (with the crop cut out) fills the blurred background.
SIGNAL colours from the recipe's CMF model, graded by strut radius; graphite skin. Light as tools/film/lt07_lattice_film.py.
usage: python3 tools/lt07_sdf_render.py FINE.npz COARSE.npz OUT.png   env M_CX M_CY M_CZ M_TX M_TY M_TZ (mm) M_LENS M_FSTOP M_W M_H M_SPP
       M_PROJ="x,y,z;x,y,z" prints pixel positions of model points (mm) for call-outs; M_NORENDER=1 stops before rendering."""
import sys, os, math, numpy as np, bpy, mathutils
FINE, COARSE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
E = lambda k, d: float(os.environ.get('M_' + k, d))
U = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
ZC = np.array([(1.0, .102, .012), (1.0, .184, .008), (1.0, .267, .004), (1.0, .349, 0.0), (1.0, .435, 0.0)])  # SIGNAL_CORD 000..100 (glb)
GRAPH = np.array([.027, .027, .031])
def mat():
    m = bpy.data.materials.new('lt07'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    w = nt.nodes.new('ShaderNodeAttribute'); w.attribute_name = 'w'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .78; mr.inputs['To Max'].default_value = .34
    nt.links.new(w.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m
M = mat()
def add(path, name, cut=None, xr=None):
    d = np.load(path); v, f, n, w, r = d['v'], d['f'], d['n'], d['w'], d['r']; rmin, rmax = float(d['rmin']), float(d['rmax'])
    if xr is not None:   # keep one side of a seam between two fine crops (their box caps fall outside the kept range)
        c = v[f].mean(1)[:, 0]; f = f[(c >= xr[0]) & (c < xr[1])]
    if cut is not None:   # drop coarse faces inside the fine crop
        x0, x1, y0, y1, z0, z1 = cut; c = v[f].mean(1)
        keep = ~((c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)); f = f[keep]
    t = np.clip((rmax - r) / (rmax - rmin), 0, 1) * 4; a = np.minimum(t.astype(int), 3); fr = (t - a)[:, None]
    col = ZC[a] * (1 - fr) + ZC[a + 1] * fr
    ww = np.clip(w, 0, 1)[:, None]; col = col * ww + GRAPH * (1 - ww)
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', (v * U).ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); me.polygons.foreach_set('loop_total', np.full(len(f), 3))
    me.update(); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[col, np.ones(len(v))].ravel())
    wa = me.attributes.new('w', 'FLOAT', 'POINT'); wa.data.foreach_set('value', np.clip(w, 0, 1))
    me.normals_split_custom_set_from_vertices([tuple(-x) for x in n]) if os.environ.get('M_CN') else None
    me.materials.append(M); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if E('SMOOTH', 0) > 0:   # light Laplacian pass: removes voxel ripples the rim light catches (shrink well under 0.01 mm)
        md = ob.modifiers.new('sm', 'SMOOTH'); md.factor = .5; md.iterations = int(E('SMOOTH', 0))
    print(name, len(v), len(f), flush=True); return ob
fd = np.load(FINE); fb = [float(x) for x in os.environ.get('M_FINEBOX', '').split(',')] if os.environ.get('M_FINEBOX') else None
SX = E('SEAMX', 0)
if os.environ.get('M_FINE2'): add(FINE, 'fine', xr=(-1e9, SX)); add(os.environ['M_FINE2'], 'fine2', xr=(SX, 1e9))
else: add(FINE, 'fine')
if COARSE not in ('-', ''): add(COARSE, 'coarse', fb)
# floor: the rocker skin rests at its lowest point (x=120) on the table
bpy.ops.mesh.primitive_plane_add(size=4, location=(.12, .045, -1.2 * U - 1e-5)); fl = bpy.context.object
fm = bpy.data.materials.new('floor'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#BDB6A9') + [1]; b.inputs['Roughness'].default_value = .85
fl.data.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#CFC9BD') + [1]; w.node_tree.nodes['Background'].inputs[1].default_value = E('WORLD', .15)
tgt = mathutils.Vector((E('TX', 125), E('TY', 5), E('TZ', 4))) * U; pos = mathutils.Vector((E('CX', 110), E('CY', -60), E('CZ', 8))) * U
k = (tgt - pos).length * 1.2
def strip(loc, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p * k * k; l.color = lin(col)
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (tgt - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
dv = (tgt - pos).normalized(); side = dv.cross(mathutils.Vector((0, 0, 1))).normalized()
key = strip(tgt - side * 1.1 * k - dv * .5 * k + mathutils.Vector((0, 0, 1.0 * k)), 2.0 * k, .3 * k, E('KEY', 26), '#FFF4E6')
rim = strip(tgt + side * .6 * k + dv * 1.3 * k + mathutils.Vector((0, 0, .5 * k)), 1.6 * k, .18 * k, E('RIM', 22), '#DCE8FF')
fill = strip(tgt + side * 1.2 * k - dv * .9 * k + mathutils.Vector((0, 0, 1.2 * k)), 1.2 * k, 1.2 * k, E('FILL', 2.5))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = E('LENS', 100); cam.clip_start = .001; co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = E('FSTOP', 0) > 0; cam.dof.aperture_fstop = max(E('FSTOP', 16), .1); cam.dof.focus_distance = (tgt - pos).length
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(E('SPP', 48)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = int(E('W', 1920)), int(E('H', 1200)); sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False
if os.environ.get('M_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    for tok in os.environ['M_PROJ'].split(';'):
        x, y, z = [float(t) for t in tok.split(',')]; v = world_to_camera_view(sc, co, mathutils.Vector((x, y, z)) * U)
        print('PROJ', tok, round(v.x * sc.render.resolution_x), round((1 - v.y) * sc.render.resolution_y))
    if os.environ.get('M_NORENDER'): sys.exit(0)
if os.environ.get('M_BORDER'):
    x0, y0, x1, y1 = [float(t) for t in os.environ['M_BORDER'].split(',')]; sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1 - y1, 1 - y0
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE')
