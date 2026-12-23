"""WIRED · renders from the CAD kit (Dec 22 2026). Tigre Studio.
Reads placements.json (body, stl, material, colour, 4x4 matrix in mm) exported from the CAD assembly.
usage: python3.11 tools/wired_cad_render.py <export_dir> <hero|tile|kit> <out.png> [W H spp]
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, Matrix
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1120, 64))]; MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
mats = {}
def mat(kind, col, title=''):
    key = (kind, col, title if 'Magnet' in title else '')
    if key in mats: return mats[key]
    m = bpy.data.materials.new(kind+col); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; mats[key] = m
    N = lambda t: nt.nodes.new(t); L = nt.links.new
    b.inputs['Base Color'].default_value = lin(col); r, met, spec, coat = .5, 0, .4, 0
    def bump(scale, st, dist, det=6, vec=None):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det
        if vec: L(vec, n.inputs['Vector'])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = dist
        L(n.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal']); return n
    if kind == 'Hard maple':
        r = .42; coat = .12; g = N('ShaderNodeNewGeometry'); oi = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (18, 260, 260)
        ad = N('ShaderNodeVectorMath'); L(g.outputs['Position'], ad.inputs[0]); cb = N('ShaderNodeCombineXYZ'); ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 7
        L(oi.outputs['Random'], ml.inputs[0]); L(ml.outputs[0], cb.inputs[1]); L(cb.outputs[0], ad.inputs[1]); L(ad.outputs[0], mp.inputs['Vector'])
        n = bump(1.0, .06, .0002, 8, mp.outputs['Vector']); rp = N('ShaderNodeValToRGB')
        painted = col.upper() == '#FF3D00'
        d, l = ('#EE3600', '#FF4A12') if painted else ('#CFA876', '#E8D0AA')
        rp.color_ramp.elements[0].color = lin(d); rp.color_ramp.elements[1].color = lin(l); rp.color_ramp.elements[0].position = .36; rp.color_ramp.elements[1].position = .62
        L(n.outputs['Fac'], rp.inputs['Fac']); L(rp.outputs['Color'], b.inputs['Base Color'])
    elif kind == 'Wool felt': r, spec = .95, .1; b.inputs['Sheen Weight'].default_value = .35; bump(900, .5, .0006, 10)
    elif kind in ('430 stainless', '6061-T6'): r, met = (.25 if kind[0] == '4' else .33), 1
    elif kind == 'NdFeB N42': r, met = .2, 1
    elif kind == 'Silicone': r, spec = .5, .35
    elif kind == 'Moulded pulp': r, spec = .95, .1; bump(420, .5, .0005, 8)
    elif kind.startswith('Greyboard'): r, spec = .6, .3; bump(2400, .08, .0002)
    elif kind == 'UV varnish': r, coat = .2, .6
    elif kind in ('Print', 'Paper', '350 gsm card', 'UV ink'): r = .5
    b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = met; b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2
    return m
cache = {}; objs = {}
for e in json.load(open(os.path.join(SRC, 'placements.json'))):
    k = (e['stl'], e['color'])
    if k not in cache:
        bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['stl'])); o = bpy.context.object; me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); me.materials.clear(); me.materials.append(mat(e['material'], e['color'], e['title'])); cache[k] = me; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(e['body'], cache[k]); bpy.context.collection.objects.link(o)
    M = Matrix(e['matrix']); M.translation *= MM; o.matrix_world = M @ Matrix.Scale(MM, 4); objs[e['body']] = o
# table: warm paper-grey surface, one soft key from the left, long soft shadows
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -.0002)); fl = bpy.context.object
tm = mat('table', os.environ.get('TABLE', '#CFC8BB')); fl.data.materials.append(tm); tm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#DAD6CE'); bg.inputs[1].default_value = .32; sc.world = w
def soft(loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
soft((-1.0, .55, .85), (0, .05, 0), .7, .5, 34, '#FFF4E4')
soft((.9, -.7, .7), (0, 0, 0), .9, .9, 7, '#EAF1FF')
soft((.1, .9, .5), (0, .1, 0), 1.0, .2, 8)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None, foc=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = ((Vector(foc) if foc else Vector(look))-Vector(loc)).length; cam.dof.aperture_fstop = f
if SHOT == 'hero': aim((-.16, -.70, .47), (-.015, .02, .0), 44, 11, (-.02, -.02, .02))
if SHOT == 'tile': aim((-.37, -.33, .19), (-.19, .0, .012), 66, 16, (-.225, -.03, .02))
if SHOT == 'kit': aim((.10, -.90, 1.02), (.075, .16, 0), 56)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.6))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
