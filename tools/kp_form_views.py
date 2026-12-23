"""PARAMETRIC KEYPAD · FORM views from the CAD solids (Dec 23 2026). Tigre Studio.
Adapted from keypad_cad_render.py. Reads parts.json and the placed per-body STLs (mm, Z up, front to -Y, USB-C on the +Y rear wall),
exported with the 3D Builds CLI from the design 'Teclado paramétrico' (one --stl --body per part, placed by the assembly's bounding boxes).
usage: python3.11 tools/kp_form_views.py <cad_dir> <under|rear|section|seam> <out.png> [W H spp]   (CLAY=1 for a clay check; TINT=0 for the first, untinted section)
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (1600, 1000, 64))]
MM = .001; CLAY = os.environ.get('CLAY') == '1'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.4, grain=0, scale=2600):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    if CLAY: col, rough, metal, coat, grain = '#C9C6C0', .6, 0, 0, 0
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Specular IOR Level'].default_value = spec
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0001
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
# colours and materials as in the part files and the hero render (Signal colourway)
STEEL = mat('steel', '#A9ADB3', .3, 1); BRASS = mat('brass', '#C9A45A', .3, 1); EPOXY = mat('epoxy', '#17181A', .45); PCB = mat('pcb', '#0F3A2C', .6, spec=.2)
ORANGE = mat('orange', '#FF4D12', .45, spec=.3, grain=.12); INK = mat('legend', '#26272A', .6)
DARK = mat('anodise', '#24262A', .42, .65, grain=.1)
M = dict(caja=mat('case', '#E4E1DA', .62, spec=.25, grain=.15), placa=DARK, base=DARK, pcb=PCB, placa_usb=PCB, interruptor=mat('switch', '#1E1F22', .4), zocalo=mat('socket', '#2B2D31', .6),
  led=mat('led', '#F4F1E6', .3), vastago=ORANGE, tecla=mat('pbt', '#F3F1EB', .5, spec=.3, grain=.15), tecla_encendido=ORANGE, encoder=mat('zinc', '#8D9197', .4, 1), eje=BRASS,
  perilla=mat('knob', '#1B1C1F', .34, .7), punto=ORANGE, usb=mat('shell', '#B9BDC3', .28, 1), usb_lengueta=EPOXY, conector_usb=mat('cream', '#EFE9D8', .5), controlador=EPOXY, memoria=EPOXY,
  regulador=EPOXY, cristal=STEEL, pasivo=mat('ceramic', '#C8B48A', .5), separador=BRASS, tornillo=STEEL, pata=mat('rubber', '#2A2B2E', .85))
M['conector_placa'] = M['conector_usb']
if SHOT == 'section' and os.environ.get('TINT', '1') == '1':   # section only: lift the dark lower stack so plate, board and base read as separate layers
    M['placa'] = mat('plate_t', '#8E99A6', .45, .55)            # switch plate: light slate anodise
    M['base'] = mat('base_t', '#5E6672', .45, .55)              # base: mid slate, darker than the plate
    M['pcb'] = M['placa_usb'] = mat('pcb_t', '#2E7D5B', .6, spec=.2)   # main board: lighter solder-mask green
CUT = mat('cut', '#FF5A1F', .7, spec=.15)   # section faces: Tigre orange, flat
_flat = {}
def flat(m):   # matte copy of a part's material for its section faces (orange parts go darker so the orange case cut stays alone)
    if m.name not in _flat:
        k = .12 if m.name == 'orange' else 1.0 if m.name.endswith('_t') else .8
        c = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        f = bpy.data.materials.new(m.name+'_cut'); f.use_nodes = True; b = f.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = [c[0]*k, c[1]*k, c[2]*k, 1]; b.inputs['Roughness'].default_value = .8; b.inputs['Specular IOR Level'].default_value = .15
        _flat[m.name] = f
    return _flat[m.name]
def pick(b):
    k = max((k for k in M if b.startswith(k)), key=len); return M[k]
D = json.load(open(os.path.join(SRC, 'parts.json')))['parts']; parts = []
def load(e):
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['file'])); o = bpy.context.object; me = o.data; o.name = e['body']
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(pick(e['body'])); return o
for e in D: parts.append(load(e))
# legends: up-facing triangles that sit below the plain key profile (power key has the same form, no number)
ref = next(o for o in parts if o.name == 'tecla_encendido'); t = BVHTree.FromPolygons([v.co.copy() for v in ref.data.vertices], [list(p.vertices) for p in ref.data.polygons])
RO = Vector(next(e for e in D if e['body'] == 'tecla_encendido')['origin'])
for e, o in zip(D, parts):
    if e['body'][:6] == 'tecla_' and e['body'][6:].isdigit():
        o.data.materials.append(INK); d0 = RO-Vector(e['origin'])
        for p in o.data.polygons:
            c = p.center+d0; hit = t.ray_cast(Vector((c.x, c.y, 60)), Vector((0, 0, -1)))[0]
            if hit and p.normal.z > .5 and .03 < hit.z-c.z < 1.2 and c.z > 20: p.material_index = 1
if SHOT == 'section':   # cut every body on the plane y = YC, keep the rear half, section faces get CUT
    YC = float(os.environ.get('YC', -9.25))
    bpy.ops.mesh.primitive_cube_add(size=1); cb = bpy.context.object; cb.name = 'cutter'
    cb.scale = (300, 200, 300); cb.location = (0, YC-100, 0); cb.data.materials.append(CUT); cb.hide_render = True; cb.hide_viewport = True
    keep = []
    for o in parts:
        e = next(x for x in D if x['body'] == o.name)
        if e['max'][1] <= YC: bpy.data.objects.remove(o); continue
        if e['min'][1] < YC:
            cm = CUT if o.name == 'caja' else flat(o.data.materials[0]); cb.data.materials[0] = cm; o.data.materials.append(cm)
            md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cb
            try: md.material_mode = 'TRANSFER'
            except Exception: pass
            bpy.context.view_layer.objects.active = o
            try: bpy.ops.object.modifier_apply(modifier='cut')
            except Exception as ex: print('cut failed', o.name, ex)
        keep.append(o)
    parts = keep
for o in parts: o.scale = (MM,)*3
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
ctr = Vector((0, 0, .011))

# cove: floor plus a swept wall behind, turned to sit behind the camera's subject
TURN = {'rear': 180}.get(SHOT, 0); BELOW = SHOT in ('under', 'seam')
R = .25; Y0 = .16
prof = [(-2, 0)]+[(Y0+R*math.sin(a), R-R*math.cos(a)) for a in [i*math.pi/80 for i in range(41)]]+[(Y0+R, 2.5)]
bm = bmesh.new(); A = [bm.verts.new((-3, y, z+zmin)) for y, z in prof]; B = [bm.verts.new((3, y, z+zmin)) for y, z in prof]
for i in range(len(prof)-1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free(); cv = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(cv)
for f in me.polygons: f.use_smooth = True
me.materials.append(mat('cove', '#BDB3A2', .95, spec=.1)); cv.rotation_euler.z = math.radians(TURN)
if BELOW: cv.hide_render = True     # floating, seen from below: backdrop only
w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[0].default_value = lin('#B9B6B0'); bg.inputs[1].default_value = .2; sc.world = w
if BELOW:   # camera sees a warm studio backdrop gradient, lighting stays neutral
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); b2 = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Window'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = lin('#A99E8C'); ramp.color_ramp.elements[1].color = lin('#CFC6B6')
    nt.links.new(ramp.outputs[0], b2.inputs[0]); b2.inputs[1].default_value = 1
    out = nt.nodes['World Output']; nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
prod = bpy.data.collections.new('product'); bpy.context.scene.collection.children.link(prod)
for o in parts:
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = f
V = {'under': ((-.15, -.22, -.13), (.001, .002, .013), 76, None),
     'rear': ((.17, .25, .10), (.011, .004, .009), 85, 16),
     'section': ((-.05, -.30, .11), (-.002, -.004, .010), 105, None),
     'seam': ((-.090, -.085, -.052), (-.031, -.017, .002), 80, 11)}[SHOT]
aim(*V)
# lights placed relative to the camera: big soft key from camera-left and above the subject, weaker fill right, thin rim behind
fw = (Vector(V[1])-Vector(V[0])).normalized(); rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
if BELOW: up = -up      # light from below the product too, so the underside is lit
def soft(off, sx, sy, p, col='#FFFFFF', only=False):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); loc = Vector(V[1])+off; o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(V[1])-loc).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
soft(-rt*.30+up*.22-fw*.05, .30, .34, 2.2, '#FFFAF3')            # key
soft(rt*.36+up*.08-fw*.20, .40, .40, .55, '#EAF0FF')             # fill
soft(fw*.30+up*.12, .40, .05, .9, only=True)                     # rim
soft(up*.42-fw*.02, .40, .25, .5)                                # top softbox (reflection on gloss parts)
if BELOW:   # seen from below: a broad strip where the base mirrors it, so the dark anodised lid reads as metal, and more fill on the walls
    rv = fw.copy(); rv.z = -rv.z
    soft(rv*.32, .5, .22, 1.6, '#FFFFFF')
    soft(-fw*.25+rt*.05+Vector((0, 0, -.1)), .5, .5, .8, '#FFF8EE')
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.25))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('DONE', OUT)
