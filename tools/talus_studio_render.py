"""TALUS studio hero: the web model (lab03.glb / hp03.glb, meshopt-decoded) in a seamless product-photo cove.
One large soft key from the side, a weak fill, thin rims on the heel and the black sole edge, a gradient
backdrop and a contact shadow. Standard view transform so the knit colour matches the CMF chip.
Materials come from tools/talus_lab_render.py (same knit, printed elastomer and TPU recipes).

usage: /usr/bin/python3.11 tools/talus_studio_render.py <decoded.glb> <cw=ember|hp_ember> <out.png> [W H spp] [clay]
decode first: npx gltf-transform dequantize talus/lab03.glb /tmp/lab03_d.glb   (Blender 4.2 cannot read EXT_meshopt)
env: LIGHTKNIT=1 for the HP-03 vent knit; EXPO exposure (site heroes: -1.45 LAB-03, -1.3 HP-03); KEY, RIMH, RIMS light watts.
camera: the old rock hero camera, shoe on the ground.
"""
import sys, os, math
import bpy
from mathutils import Vector
GLB, CW, OUT = sys.argv[1:4]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 2400
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 96
CLAY = len(sys.argv) > 7 and sys.argv[7] == 'clay'

# reuse the material recipes (header of talus_lab_render.py, up to imp_ply) without running its scene code
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'talus_lab_render.py')).read()
head = src[:src.index('def imp_ply')]
sys.argv = ['x', '', '', 'gyroid', 'knit', 'hero', OUT, str(W), str(H), str(SPP), CW]
G = {'__name__': 'talus_head'}; exec(compile(head, 'talus_lab_render.py', 'exec'), G)
bpy, PAL, plain, resin, upper_mat, lin = G['bpy'], G['PAL'], G['plain'], G['resin'], G['upper_mat'], G['lin']
sc = bpy.context.scene

bpy.ops.import_scene.gltf(filepath=GLB)
parts = []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    if o.name.startswith('Torus'): bpy.data.objects.remove(o); continue      # eyelets are hidden (scale 0) in the web model too
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); bpy.ops.object.shade_smooth()
    o.data.materials.clear(); k = o.name.split('.')[0]
    if k == 'midsole' and os.environ.get('RENORM', '1') == '1':   # quantized web normals streak the rim: rebuild them from the faces
        bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.object.shade_smooth()
    if CLAY: m = plain('clay', '#BDBAB4', .55)
    elif k == 'midsole': m = resin()
    elif k == 'upper':
        m = upper_mat('knit'); ub = m.node_tree.nodes['Principled BSDF']   # yarn sheen tinted by the yarn, so the knit keeps the chip's saturation
        ub.inputs['Sheen Tint'].default_value = lin(PAL['upper']); ub.inputs['Sheen Weight'].default_value = .25
        ub.inputs['Roughness'].default_value = .82; ub.inputs['Specular IOR Level'].default_value = .3   # yarn is matte: a falloff, not a sheen of white
    elif k == 'collar': m = plain('collar tricot', PAL['upper2'], .85, sheen=.6)
    elif k == 'lugs': m = plain('rubber', PAL['rub'], .5)   # moulded rubber, satin: lets the low rim draw the outsole edge
    elif k == 'bow1': m = plain('lace', PAL['lace'], .55, sheen=.4)
    elif k in ('toecap', 'eyestay'): m = plain('TPU ' + k, PAL['acc'], .32, coat=.5)
    else: m = plain('TPU ' + k, PAL['acc'], .26, coat=.6)          # heel clip, cage, pull loop: gloss TPU
    o.data.materials.append(m); parts.append(o)
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)

# seamless cove: flat floor that sweeps up behind the shoe, no horizon line
bg = '#D9D6D0'
bpy.ops.mesh.primitive_plane_add(size=4, location=(.14, .4, zmin)); fl = bpy.context.object
import bmesh
bm = bmesh.new(); bm.from_mesh(fl.data)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=60, use_grid_fill=True)
for v in bm.verts:
    x, y = v.co.x + .14, v.co.y + .4          # world xy; sweep up behind (+y) and to the left (-x), rounded corner
    d = math.hypot(max(0, y - .14), max(0, -.10 - x))
    v.co.z += d * d * 1.1
bm.to_mesh(fl.data); bm.free(); bpy.ops.object.shade_smooth()
cm, nt, b = G['newmat']('cove'); b.inputs['Roughness'].default_value = .9
# gradient backdrop: lighter behind the shoe, falling off to the corners
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, 1.8); mp.inputs['Location'].default_value = (.014, .07, -.22)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin('#A9A59E'); ramp.color_ramp.elements[1].color = lin(bg)
ramp.color_ramp.elements[1].position = .55
nt.links.new(gr.outputs['Color'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
fl.data.materials.append(cm)

w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#8E8B86')
w.node_tree.nodes['Background'].inputs[1].default_value = .35; sc.world = w
ctr = Vector((.135, 0, zmin + .05))
SHOE = bpy.data.collections.new('shoe')
for o in parts: SHOE.objects.link(o)
LUGS = bpy.data.collections.new('lugs')
for o in parts:
    if o.name.startswith('lugs'): LUGS.objects.link(o)
def area(n, loc, sx, sy, e, col='#FFFFFF', tgt=None, shape='RECTANGLE', spread=180):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = shape; l.size = sx; l.size_y = sy; l.energy = e; l.color = lin(col)[:3]; l.spread = math.radians(spread)
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False; o.visible_glossy = n == 'key' or n.startswith('rim')
    o.rotation_euler = ((tgt or ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if n.startswith('rim'): o.light_linking.receiver_collection = LUGS if n == 'rim_sole' else SHOE   # rims light the shoe only: no spill on the cove
    return o
# key: one big softbox to camera-left, high and to the side; its shape is what the gloss TPU reflects
area('key', (.06, -.40, .46), .6, .42, float(os.environ.get('KEY', '2.8')), '#FFF4E8', spread=100)
# fill: weak, opposite side, low, cool
area('fill', (.62, -.30, .10), .5, .5, .7, '#E6EDF6')
# rims: a thin strip behind-left grazes the heel silhouette; a low strip draws the outsole edge
area('rim_heel', (-.24, .06, .12), .05, .30, float(os.environ.get('RIMH', '14')), '#FFFFFF', Vector((.02, 0, zmin + .045)), spread=40)
area('rim_sole', (.40, -.24, zmin + .006), .50, .02, float(os.environ.get('RIMS', '0.9')), '#FFFFFF', Vector((.13, 0, zmin + .002)), spread=30)   # outsole only (linked): a low strip draws the black lug edges
area('top', (.14, 0, .42), .5, .2, .8, '#FFFFFF')
# backdrop light: puts the bright pool on the cove behind the shoe
area('bgpool', (.12, -.25, .36), .9, .6, 3.2, '#FFFFFF', Vector((.12, .50, .12)))

# soft wash on the far-left cove, beyond the key's hemisphere, so the backdrop falls off smoothly
area('bgleft', (.55, -.15, .36), .9, .9, 2.4, '#FFFFFF', Vector((-.45, .75, .55)), spread=70)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
# same camera as the old rock hero (talus_lab_render.py 'rock' with the shoe on the ground)
lift = zmin + .0056
co.location = (.44, -.36, .13 + lift); tg = Vector((.13, 0, .073 + lift)); cam.lens = 38
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((.15, -.02, .05 + lift)) - co.location).length; cam.dof.aperture_fstop = 8; cam.clip_start = .005
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = float(os.environ.get('EXPO', '0'))
if os.environ.get('BORDER'):
    x0, y0, x1, y1 = map(float, os.environ['BORDER'].split(',')); sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = x0, y0, x1, y1
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('DONE', OUT)
