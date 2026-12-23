"""TG-3 gripper · the three CMF finishes on the CAD solids, one camera, one light (Dec 23 2026). Tigre Studio.
Reads parts.json + per-part STLs from tools/tg3_split_stl.py (CAD design 'TG-3 gripper', assembled, mm, +Z to the wrist).
The gripper stands on its wrist adapter, fingers up, on a graded grey sweep. Colours are the 04 CMF spec targets:
  graphite : body #3A3B40 · accent #E08A2E · pad #121214      (CW-01 Graphite / Amber)
  paper    : body #1C1D20 · accent #FF5A1F · pad #0B0B0C      (CW-02 Paper / Hot)
  night    : body #121316 · accent #C6EE3A · pad #0B0B0C      (CW-03 Night / Lime)
usage: python3.11 tools/tg3_colourways.py <parts_dir> <graphite|paper|night|clay> <out.png> [W H spp]
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, Matrix
SRC, CW, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (1600, 2000, 96))]
MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.5, grain=0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3000; n1.inputs['Detail'].default_value = 5
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0002
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
SPEC = {'graphite': ('#3A3B40', '#E08A2E', '#121214'), 'paper': ('#1C1D20', '#FF5A1F', '#0B0B0C'), 'night': ('#121316', '#C6EE3A', '#0B0B0C')}
if CW == 'clay':
    M = {k: mat('clay '+k, '#C9C6C0', .7) for k in ('graphite', 'amber', 'black', 'steel', 'light')}
else:
    body, acc, pad = SPEC[CW]
    # satin paint 35 GU on the body, bead-blasted hard anodise (satin 30 GU) on the accent, matte LSR pads, ground stainless
    M = dict(graphite=mat('body', body, .42, coat=.15, spec=.45, grain=.05), amber=mat('accent', acc, .40, .35, spec=.4, grain=.08),
             black=mat('pad', pad, .8, spec=.25), steel=mat('steel', '#B9BDC4', .26, 1), light=mat('light', '#FFB25A', .3, emit=2.0))
# stand it on the wrist adapter, fingers up: flip about X, then lift the adapter face (CAD z = +21) to the floor
FLIP = Matrix.Translation((0, 0, .021)) @ Matrix.Rotation(math.radians(180), 4, 'X') @ Matrix.Rotation(math.radians(float(os.environ.get('ROTZ', 150))), 4, 'Z')
objs = []
for p in json.load(open(os.path.join(SRC, 'parts.json')))['parts']:
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, p['file'])); o = bpy.context.object; o.name = p['body']; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(M[p['role']])
    o.matrix_world = FLIP @ Matrix.Scale(MM, 4); objs.append(o)
bpy.context.view_layer.update()
allc = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector(min(c[i] for c in allc) for i in range(3)); hi = Vector(max(c[i] for c in allc) for i in range(3)); ctr = (lo+hi)/2; print('bounds', lo, hi)
prod = bpy.data.collections.new('product')
for o in objs: prod.objects.link(o)
# sweep: floor curving up into a back wall, a shade greyer than the page paper; AO darkens the floor where parts meet it
bm = bmesh.new(); R = .12; segs = 24; prof = [(-.6, 0)] + [(.0 + R*math.sin(a), R - R*math.cos(a)) for a in [i/segs*math.pi/2 for i in range(segs+1)]] + [(R, .9)]
prof = [(y+.10, z) for y, z in prof]   # cove starts 100 mm behind the gripper axis
for x in (-.8, .8):
    pass
vs = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-.8, .8)]
for i in range(len(prof)-1): bm.faces.new((vs[0][i], vs[1][i], vs[1][i+1], vs[0][i+1]))
sm = bpy.data.meshes.new('sweep'); bm.to_mesh(sm); bm.free(); sw = bpy.data.objects.new('sweep', sm); bpy.context.collection.objects.link(sw)
for pg in sm.polygons: pg.use_smooth = True
wm = bpy.data.materials.new('sweep'); wm.use_nodes = True; nt = wm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .1
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .05; ao.samples = 16
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .12
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
mix.inputs['A'].default_value = lin('#B3AEA5' if CW != 'clay' else '#B0AEAA')
nt.links.new(ao.outputs['AO'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mix.inputs['B'])
# the back wall falls off to a darker grey with height, so the lit silhouette and rims read against it
geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); fr = nt.nodes.new('ShaderNodeMapRange')
fr.inputs['From Min'].default_value = .02; fr.inputs['From Max'].default_value = .30; fr.inputs['To Min'].default_value = 1; fr.inputs['To Max'].default_value = .42
m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1
nt.links.new(geo.outputs['Position'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], fr.inputs['Value'])
nt.links.new(mix.outputs['Result'], m2.inputs['A']); nt.links.new(fr.outputs['Result'], m2.inputs['B']); nt.links.new(m2.outputs['Result'], b.inputs['Base Color'])
sm.materials.append(wm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#9A968F'); bg.inputs[1].default_value = .05; sc.world = w
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False, spread=180):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]; l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
    return o
c = ctr
soft(Vector((-.50, -.24, .30)), c, .34, .34, 24, '#FFFFFF')                      # key: large, left front, lights product and sweep (shadow falls right-back)
soft(Vector((.48, -.30, .12)), c, .30, .50, 2.2, '#FFFFFF', only=True)            # fill: weak, right
soft(Vector((-.26, .30, .20)), c+Vector((0, 0, .02)), .06, .40, 9, '#FFFFFF', only=True)   # rim left-back: edge line on the left silhouette
soft(Vector((.28, .26, .24)), c+Vector((0, 0, .02)), .06, .40, 9, '#FFFFFF', only=True)    # rim right-back
soft(Vector((0, -.02, .50)), Vector((0, 0, 0)), .12, .12, 4, '#FFFFFF')            # small top light: tightens the contact shadow
# back wall falls off to darker at the top (behind the fingertips the silhouette sits on a darker zone, so the rims read)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
look = Vector((0, 0, ctr.z - .004)); loc = Vector((-.36, -.62, .23))
co.location = loc; d = look-loc; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = float(os.environ.get('LENS', 125))
cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = 11
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -1.2))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wv
pts = [wv(sc, co, p) for p in allc]; print('frame x', min(p.x for p in pts), max(p.x for p in pts), 'y', min(p.y for p in pts), max(p.y for p in pts))
print('DONE', OUT)
