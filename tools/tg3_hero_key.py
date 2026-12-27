"""TG-3 gripper · HERO, ONE KEY SIDE (Dec 26 2026; b134 Dec 27: BEV mm bevel on graphite/amber/silicone parts, RIMALL=1 lets the wide rim reach the fingers; one wide soft rim behind-left that lights the body only, no finger rim): the first-screen hero (FIG 0.1) relit like a product shot. Tigre Studio.
The CAD gripper (91 bodies from the 3D Builds design 'TG-3 gripper', --built --fine, written out by tools/tg3_built_parts.py)
hangs from its Ø38 mm test bar, the robot's wrist size; the bar runs out of the top of the frame. Three-quarter camera from
front-left, a touch below the body so two faces of the shell read. Rig: one large soft key from the left, a weak fill from the
right, two thin strip rims behind (edge lines on both silhouettes), a small top light for the knurl. The wall behind is graded:
a warm amber pool behind the product falling off to near-ink at the edges; the gripper's soft shadow falls on that wall.
CW-01 finish (graphite #3A3B40 body, amber #E08A2E anodised parts, #121214 silicone pads, ground stainless).
usage: python3.11 tools/tg3_hero_key.py <parts_dir> <out.png|out.exr> [W H spp]   (.exr: then tools/tg3_hero_tone.py)   env CLAY=1 for a clay check
shipped settings: LENS=92 LZ=0.004 CX=-0.50 CY=-0.42 WY=0.40 RX=0.06 RY=0.25 FILL=4 PX=0.50 POOL=1.6 BX=0.24 BY=0.12 RSX=0.30 RSY=0.55 RIM=2.6 FRIM=0 BSX=0.14 BRIM=1.5, 1920x1440 at 96 spp (env BORDER=x0,x1,y0,y1 renders a region for quick checks)
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, Matrix
SRC, OUT = sys.argv[1:3]
W, H, SPP = [int(v) for v in (sys.argv[3:6] or (1920, 1440, 160))]
CLAY = os.environ.get('CLAY') == '1'; MM = .001
BEV = float(os.environ.get('BEV', .5)); BSEG = int(os.environ.get('BSEG', 3))   # mm in the part's own units (STL in mm, object scale 0.001)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.5, grain=0, emit=0, gscale=3000):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = gscale; n1.inputs['Detail'].default_value = 5
        tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0002
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M = dict(graphite=mat('graphite', '#3A3B40', .42, coat=.15, grain=.05), amber=mat('amber', '#E08A2E', .36, .6, grain=.05, gscale=5000),
         black=mat('silicone', '#121214', .72, spec=.3), steel=mat('steel', '#B9BDC4', .22, 1), light=mat('light', '#FFB25A', .3, emit=2.4))
if CLAY: M = {k: mat('clay '+k, '#C9C6C0', .7) for k in M}
objs = []
for p in json.load(open(os.path.join(SRC, 'parts.json')))['parts']:
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, p['file'])); o = bpy.context.object; o.name = p['body']; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(M[p['role']])
    if BEV > 0 and p['role'] in ('graphite', 'amber', 'black'):   # b134: round the sharp CAD chamfers in the mesh so a rim spreads into a gradient, not a 1 px line
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = BEV; bv.segments = BSEG; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(30)
        bv.use_clamp_overlap = True; bv.harden_normals = True; bv.profile = .5
    o.matrix_world = Matrix.Scale(MM, 4); objs.append(o)
# Ø38 test bar in the clamp (the robot's wrist size), runs out of the top of the frame
bpy.ops.mesh.primitive_cylinder_add(radius=.019, depth=.5, vertices=192, location=(0, 0, .2575)); bar = bpy.context.object; bpy.ops.object.shade_smooth_by_angle(angle=.5)
bar.data.materials.append(mat('bar', '#1B1C1F' if not CLAY else '#C9C6C0', .3, coat=.5)); objs.append(bar)
bpy.context.view_layer.update()
allc = [o.matrix_world @ Vector(c) for o in objs if o is not bar for c in o.bound_box]
lo = Vector(min(c[i] for c in allc) for i in range(3)); hi = Vector(max(c[i] for c in allc) for i in range(3)); ctr = (lo+hi)/2; print('bounds', lo, hi)
prod = bpy.data.collections.new('product')
for o in objs: prod.objects.link(o)
import re
rimset = bpy.data.collections.new('rimset')   # rims light the body only: on the fingers' small sharp chamfers any rim draws an even line
for o in objs:
    if os.environ.get('RIMALL') == '1' or not re.match(r'f\d', o.name): rimset.objects.link(o)
# graded wall: amber pool behind the product, falling to near-ink at the edges (Mapping scales then adds: centre = -Location/Scale)
WY = float(os.environ.get('WY', .16))
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, WY, ctr.z), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
wm = bpy.data.materials.new('wall'); wm.use_nodes = True; nt = wm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .05
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
S = float(os.environ.get('POOL', 2.3)); cx, cy = float(os.environ.get('PX', .05)), float(os.environ.get('PY', -.005))
mp.inputs['Scale'].default_value = (S, S, S); mp.inputs['Location'].default_value = (-cx*S, -cy*S, 0)
rp = nt.nodes.new('ShaderNodeValToRGB')
rp.color_ramp.elements[0].color = lin('#151416' if not CLAY else '#6E6C68'); rp.color_ramp.elements[1].color = lin('#B5591A' if not CLAY else '#B8B5B0'); rp.color_ramp.elements[1].position = .92
rp.color_ramp.elements.new(.55).color = lin('#5A2C12' if not CLAY else '#8E8C88')
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector']); nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
wl.data.materials.append(wm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#8A7F74'); bg.inputs[1].default_value = .04; sc.world = w
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False, spread=180, recv=None):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]; l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = recv or prod
    return o
c = ctr; K = float(os.environ.get('KEY', 1)); E = lambda k, d: float(os.environ.get(k, d))
# ONE clear key side (b120): the big softbox sits front-RIGHT, so the front face (status light) takes the key and the
# left face (screwed side cover) turns away from it into shadow. Fill is a tenth of the key or less. The strip rims sit
# behind-LEFT, grazing the dark face, so the edge line falls on the shadow-side silhouette.
soft(c+Vector((E('KX', .30), E('KY', -.52), E('KZ', .20))), c, E('KS', .45), E('KS', .45), E('KP', 22)*K, '#FFF4E6')          # key: big softbox front-right-high
soft(c+Vector((-.55, -.30, .00)), c, .40, .40, E('FILL', 1.2)*K, '#FFFFFF', only=True)                                             # fill: weak, camera-left
soft(c+Vector((E('RX', -.22), E('RY', .26), .07)), c+Vector((0, 0, .01)), E('RSX', .12), E('RSY', .45), E('RIM', 9)*K, '#FFFFFF', only=True, recv=rimset)        # strip rim behind-left: body + neck edge line on the dark face
(E('FRIM', 7) > 0) and soft(c+Vector((E('FRX', -.20), E('FRY', .24), -.06)), c+Vector((0, 0, -.06)), E('FSX', .03), .18, E('FRIM', 7)*K, '#FFFFFF', only=True)   # low strip rim behind-left at finger height
soft(c+Vector((E('BX', .26), E('BY', .22), .06)), c+Vector((0, 0, .0)), E('BSX', .12), .40, E('BRIM', 2.5)*K, '#FFE9D2', only=True, recv=rimset)      # faint right-back kicker so the lit side's far edge does not melt into the wall
soft(c+Vector((.02, -.06, .36)), c+Vector((0, 0, .06)), .16, .16, E('TOP', .8)*K, '#FFFFFF', only=True)                         # small top light: knurl and plate edge
wc = bpy.data.collections.new('wallonly'); wc.objects.link(wl)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
look = Vector((.0, 0, ctr.z + float(os.environ.get('LZ', .012)))); loc = look + Vector((float(os.environ.get('CX', -.33)), float(os.environ.get('CY', -.58)), float(os.environ.get('CZ', -.03))))
co.location = loc; d = look-loc; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = float(os.environ.get('LENS', 105))
cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = 11
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
if os.environ.get('BORDER'):
    bx = [float(v) for v in os.environ['BORDER'].split(',')]; sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = bx
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.9))
if OUT.endswith('.exr'):   # scene-linear float, for a soft highlight shoulder in tools/tg3_hero_tone.py (rims stay under white)
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wv
pts = [wv(sc, co, p) for p in allc]; print('frame x', min(p.x for p in pts), max(p.x for p in pts), 'y', min(p.y for p in pts), max(p.y for p in pts))
print('DONE', OUT)
