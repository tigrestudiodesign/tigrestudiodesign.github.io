"""TALUS LAB-03 web model: decimated parts + site accessories -> one GLB for the take-apart viewer.
usage: python3 tools/talus_lab_glb.py <dec_dir with midsole/upper/cage/heelclip/toecap.ply> <lab_dir with collar.json> <raw.glb> <out.glb>
"""
import sys, os, json
import bpy, bmesh
from mathutils import Matrix
DEC, LAB, GLB, OUT = sys.argv[1:5]
bpy.ops.wm.read_factory_settings(use_empty=True)
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def mat(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; return m
M = {'lattice': mat('lattice', '#ECE6DA', .5), 'knit': mat('knit', '#C8322B', .8), 'tpu': mat('tpu', '#17181A', .35), 'collar': mat('collar', '#7E1A16', .9),
     'rubber': mat('rubber', '#17181A', .7), 'lace': mat('lace', '#F2EEE6', .6)}
for n, mk in [('midsole', 'lattice'), ('upper', 'knit'), ('cage', 'tpu'), ('heelclip', 'tpu'), ('toecap', 'tpu'), ('eyestay', 'tpu')]:
    bpy.ops.wm.ply_import(filepath=os.path.join(DEC, n + '.ply')); o = bpy.context.selected_objects[0]; o.name = n
    o.scale = (.001,) * 3; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); o.data.materials.append(M[mk])
P = json.load(open(os.path.join(LAB, 'collar.json')))
cd = bpy.data.curves.new('collar', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = .0027; cd.bevel_resolution = 4; cd.use_fill_caps = True
sp = cd.splines.new('POLY'); sp.points.add(len(P) - 1)
for k, (x, y, z) in enumerate(P):
    sp.points[k].co = (x * .001, y * .001, z * .001 - .001, 1); e = min(k, len(P) - 1 - k); sp.points[k].radius = .25 + .75 * min(1, e / 7) ** .7
co = bpy.data.objects.new('collar', cd); bpy.context.collection.objects.link(co); co.data.materials.append(M['collar'])
bpy.context.view_layer.objects.active = co; co.select_set(True); bpy.ops.object.convert(target='MESH')
LJ = os.path.join(LAB, 'laces.json')
if os.path.exists(LJ):   # braided lace: every other strand, light bevel, for the web
    Ld = json.load(open(LJ)); cd = bpy.data.curves.new('bow1', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = Ld['r'] * .0013; cd.bevel_resolution = 1
    for S in Ld['strands'][::2]:
        S = S[::3]; sp = cd.splines.new('POLY'); sp.points.add(len(S) - 1)
        for k, (x, y, z) in enumerate(S): sp.points[k].co = (x * .001, y * .001, z * .001, 1)
    lo = bpy.data.objects.new('bow1', cd); bpy.context.collection.objects.link(lo); lo.data.materials.append(M['lace'])
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = lo; lo.select_set(True); bpy.ops.object.convert(target='MESH')
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o in before or o.type != 'MESH': continue
    if o.name.startswith('bow1') and 'bow1' in [x.name for x in before]: bpy.data.objects.remove(o); continue
    if o.name in ('bow1', 'pull_loop', 'lugs') or o.name.startswith('Torus'):
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4); o.data.transform(Matrix.Scale(.1, 4))
        if o.name.startswith('Torus'): o.data.transform(Matrix.Translation((0, 0, .0016)))
        if o.name == 'lugs' and os.environ.get('ZBLIFT'):   # HP-03: the outsole follows the trimmed bottom
            import numpy as _np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import talus_lab as _TL; LX, LZ = _TL.HP03_LIFT
            for v in o.data.vertices: v.co.z += float(_np.interp(v.co.x * 1000, LX, LZ)) / 1000
        o.data.materials.clear(); o.data.materials.append(M['rubber'] if o.name == 'lugs' else M['lace'] if o.name == 'bow1' else M['tpu'])
        if o.name == 'bow1':
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < .091 and v.co.x < .118) or (v.co.z < .1005 and .1145 < v.co.x < .1215)], context='VERTS'); bm.to_mesh(o.data); bm.free()
    else:
        bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.type not in ('MESH',): bpy.data.objects.remove(o)
names = sorted(o.name for o in bpy.data.objects); print('parts', names)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_materials='EXPORT')
print('OK', OUT, os.path.getsize(OUT))
