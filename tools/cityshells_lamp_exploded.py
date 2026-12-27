"""City Shells: the Milan lamp as a one-axis exploded view (Blender Cycles).

Geometry is the hero lamp's (tools/cityshells_hero_lamp.py is executed up to its scene objects; only the rib run-out at the shade edge is eased, see below):
shade + street ribs (one SLA print), aluminium collar ring under the crown, top collar disc + cap,
LED disc, cord and ceiling canopy. Each part is lifted along the lamp's vertical axis only.
Part numbers follow the page's LAMP CMF / HOW IT IS MADE tables (01+02 shade and ribs, 03 collar + cap,
04 cord, 05 canopy, 06 LED module).

usage: EL=-22 DIST=0.98 EXP=0 [INSET=18] python3.11 tools/cityshells_lamp_exploded.py <out.png> [W H spp]   (page: 1600 1600 112)
writes <out>.json with each part's label position (0..1 of the frame) for the HTML number tags.
"""
import sys, os, math, json
OUT = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 1800
H = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 128

src = open(os.path.join(os.path.dirname(__file__), 'cityshells_hero_lamp.py')).read()
head = src.split("root = bpy.data.objects.new('lamp', None)")[0]
# close view only: the rib run-out at the shade edge is eased over 56 mm (hero: 24 mm) and stops at
# 40 % depth, so the flush-cut ends read as clean ends instead of thin hooked tips at 200 %
_a = "u = np.clip(edge / 60.0, 0.0, 1.0)"; _b = "depth = 0.17 + 0.83 * (u * u * (3 - 2 * u))"
assert _a in head and _b in head
head = head.replace(_a, "u = np.clip(edge / 140.0, 0.0, 1.0)").replace(_b, "depth = 0.40 + 0.60 * (u * u * (3 - 2 * u))")
# b148: the ribs stop INSET roof cm (x 0.4 mm) inside the shade outline and are capped there, so no rib
# tip can run past the shade edge in the close view (the hero keeps its flush-cut ends)
INSET = float(os.environ.get('INSET', 18.0))
_c = "LO, HI_X, HI_Y = 0.0, 998.0, 1000.0"; assert _c in head
head = head.replace(_c, "LO, HI_X, HI_Y = %r, %r, %r" % (INSET, 998.0 - INSET, 1000.0 - INSET))
sys.argv = ['x', OUT, 'milan', str(W), str(H), str(SPP)]
g = {'__name__': 'lamp_geo', '__file__': __file__}
exec(compile(head, 'cityshells_hero_lamp.py', 'exec'), g)
cyl_src = 'def cyl(' + src.split('def cyl(')[1].split('\n\n\n')[0]
exec(cyl_src, g)
bpy = g['bpy']; Vector = g['Vector']; np = g['np']
mesh, cyl, principled, new_mat = g['mesh'], g['cyl'], g['principled'], g['new_mat']
M_SHADE, M_RIB, M_ALU, M_CORD = g['M_SHADE'], g['M_RIB'], g['M_ALU'], g['M_CORD']
S, SHADE_T, zsm = g['S'], g['SHADE_T'], g['zsm']
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.cycles.samples = SPP

# LED disc: lit face, but no light thrown through the shade in an exploded view
m, nt, out = new_mat('led_x')
p = nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (0.9, 0.86, 0.8, 1); p.inputs['Roughness'].default_value = 0.4
p.inputs['Emission Color'].default_value = (1.0, 0.78, 0.55, 1); p.inputs['Emission Strength'].default_value = 1.6
nt.links.new(p.outputs[0], out.inputs[0]); M_LED = m
M_PCB = principled('pcb', (0.03, 0.03, 0.035), 0.5)

crown = float(zsm(np.array([499.0]), np.array([500.0]))[0]) * S
print('crown', crown, 'shade z', g['shade_v'][:,2].min(), g['shade_v'][:,2].max())
ROT = math.radians(-28)

def grp(objs, dz, name):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    for o in objs:
        o.parent = e
    e.location = (0, 0, dz); e.rotation_euler = (0, 0, ROT)
    return e

LIFT = {'led': -0.215, 'collar': -0.140, 'shade': 0.0, 'cap': 0.060, 'cord': 0.100, 'canopy': 0.150}

shade = mesh('shade', g['shade_v'], g['shade_f'], M_SHADE)
so = shade.modifiers.new('wall', 'SOLIDIFY'); so.thickness = SHADE_T; so.offset = 1.0; so.use_even_offset = True
ribs = mesh('ribs', g['rib_v'], g['rib_f'], M_RIB); ribs.data.set_sharp_from_angle(angle=math.radians(50))
M_RIBEND = principled("rib_end", tuple(float(x) for x in os.environ.get("ENDC", "0.42,0.04,0.006").split(",")), 0.9)   # rib end caps: a darker matte orange, so a cap that faces the key does not read as a pale tab (b148)
ribs.data.materials.append(M_RIBEND)
for f in ribs.data.polygons:
    f.select = False
    if len(f.vertices) > 4:
        f.use_smooth = False; f.material_index = 1
import bmesh
bm = bmesh.new(); bm.from_mesh(ribs.data)
_n0 = [f.normal.copy() for f in bm.faces]
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # some end caps were wound inward and lit as pale tabs
print('faces flipped', sum(1 for f, n in zip(bm.faces, _n0) if f.normal.dot(n) < 0))
bm.to_mesh(ribs.data); bm.free()
# finishes as the CMF table: bead-blasted satin aluminium, matte graphite braided cord
M_ALU.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.33
M_ALU.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.66, 0.67, 0.69, 1)
M_CORD.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
M_CORD.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = tuple(float(x) for x in os.environ.get('CORDC', '0.012,0.012,0.013,1').split(','))
M_CORD.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.08
print('cord users', M_CORD.users)
hub = mesh('hub', g['hub_v'], g['hub_f'], M_ALU); hub.data.set_sharp_from_angle(angle=math.radians(50))
hb = hub.modifiers.new('bv', 'BEVEL'); hb.width = 0.0006; hb.segments = 2; hb.limit_method = 'ANGLE'
cap = cyl('cap', 0.017, 0.026, M_ALU, (0, 0, crown + SHADE_T + 0.013), bevel=0.0015)
topc = cyl('collar_top', 0.024, 0.004, M_ALU, (0, 0, crown + SHADE_T + 0.002), bevel=0.001)
led = cyl('led', 0.024, 0.003, M_LED, (0, 0, crown - 0.0025), bevel=0.0006)
pcb = cyl('led_back', 0.0235, 0.0016, M_PCB, (0, 0, crown - 0.0002))
cordL = 0.06
cord = cyl('cord', 0.0016, cordL, M_CORD, (0, 0, crown + SHADE_T + 0.026 + cordL / 2), verts=24)
canopy = cyl('canopy', 0.05, 0.022, M_ALU, (0, 0, crown + SHADE_T + 0.026 + cordL + 0.011), bevel=0.003)

parts = {
    'shade': grp([shade, ribs], LIFT['shade'], 'g_shade'),
    'collar': grp([hub], LIFT['collar'], 'g_collar'),
    'led': grp([led, pcb], LIFT['led'], 'g_led'),
    'cap': grp([cap, topc], LIFT['cap'], 'g_cap'),
    'cord': grp([cord], LIFT['cord'], 'g_cord'),
    'canopy': grp([canopy], LIFT['canopy'], 'g_canopy'),
}

# thin dashed assembly axis (drawn as short dark segments) between parts
M_AX = principled('axis', (0.35, 0.33, 0.31), 0.6)
zs = []
for z0, z1 in ((LIFT['led'] + crown + 0.002, LIFT['collar'] + crown - 0.02), (LIFT['collar'] + crown + 0.001, LIFT['collar'] + crown + 0.05),
               (crown + SHADE_T + 0.004, LIFT['cap'] + crown + SHADE_T - 0.001)):
    z = z0
    while z + 0.006 < z1:
        cyl('ax', 0.0005, 0.006, M_AX, (0, 0, z + 0.003), verts=8); z += 0.011

# backdrop: a dark graded cove behind the lamp, brightest behind the key side
m, nt, out = new_mat('cove')
bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.85
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); rm = nt.nodes.new('ShaderNodeValToRGB')
rm.color_ramp.elements[0].position = 0.0; rm.color_ramp.elements[0].color = (0.10, 0.095, 0.09, 1)
rm.color_ramp.elements[1].position = 1.0; rm.color_ramp.elements[1].color = (0.012, 0.012, 0.014, 1)
mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = -1.2; mp.inputs['From Max'].default_value = 1.4
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['X'], mp.inputs['Value']); nt.links.new(mp.outputs[0], rm.inputs[0])
nt.links.new(rm.outputs[0], bs.inputs['Base Color']); nt.links.new(bs.outputs[0], out.inputs[0]); M_COVE = m
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.1, 0.1), rotation=(math.radians(90), 0, 0)); bpy.context.active_object.data.materials.append(M_COVE)
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.004, 0.005, 1)

def aim(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()

def area(name, loc, tgt, sx, sy, e, col=(1, 1, 1), spread=None):
    L = bpy.data.lights.new(name, 'AREA'); L.shape = 'RECTANGLE'; L.size = sx; L.size_y = sy; L.energy = e; L.color = col
    if spread: L.spread = math.radians(spread)
    o = bpy.data.objects.new(name, L); bpy.context.collection.objects.link(o); o.location = loc; aim(o, tgt); return o

C = (0, 0, 0.065)
area('key', (-0.95, -0.75, 0.55), (0, 0, 0.05), 0.7, 0.5, 34, (1.0, 0.97, 0.93), spread=55)
area('under', (-0.35, -0.55, -0.55), (0, 0, 0.0), 0.6, 0.4, float(os.environ.get('UNDER', 4)), (1.0, 0.96, 0.92))      # lifts the rib undersides
area('rim', (0.75, 0.70, 0.45), (0, 0, 0.08), 0.12, 0.9, 26, (0.86, 0.92, 1.0))
area('wall', (-0.6, 0.55, 0.9), (-0.4, 1.1, 0.2), 1.0, 1.0, 22, (1.0, 0.95, 0.9))     # glow on the cove behind the key side

cam = bpy.data.cameras.new('cam'); cam.lens = 58; cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
D = float(os.environ.get('DIST', 1.02)); EL = math.radians(float(os.environ.get('EL', -9)))
AZ = math.radians(float(os.environ.get('AZ', -18)))
co.location = (D * math.cos(EL) * math.sin(AZ), -D * math.cos(EL) * math.cos(AZ), C[2] + D * math.sin(EL))
aim(co, C)
cam.dof.use_dof = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get('EXP', 0.3))

# label anchors (part centre, right edge-ish), projected to the frame
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
anch = {}
for k, e in parts.items():
    pts = []
    for o in e.children:
        mw = o.matrix_world
        pts += [mw @ Vector(c) for c in o.bound_box]
    P = np.array([tuple(p) for p in pts])
    ctr = Vector(P.mean(0))
    v = world_to_camera_view(sc, co, ctr)
    xs = [world_to_camera_view(sc, co, Vector(p)).x for p in P]
    anch[k] = {'x': round(v.x, 4), 'y': round(1 - v.y, 4), 'xmax': round(max(xs), 4)}
json.dump(anch, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
print('anchors', anch)

for o in bpy.data.objects:
    if o.type == 'MESH' and o.name[:2] in ('co', 'ca', 'le', 'hu'): print('MAT', o.name, [m.name for m in o.data.materials])
if os.environ.get('NORENDER'): sys.exit(0)
if os.environ.get('HIDE'):
    for n in os.environ['HIDE'].split(','): bpy.data.objects[n].hide_render = True
if os.environ.get('BORDER'):
    x0, x1, y0, y1 = map(float, os.environ['BORDER'].split(',')); sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, y0, y1
sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
