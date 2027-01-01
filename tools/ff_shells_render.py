"""FOUND FORMS · THREE SHELLS as a lit product shot (Blender Cycles).
Geometry: the page's own relaxed shell (found-forms/live.js, LOAD 62 %, 4000 steps), exported as the solved quad net by
tools/ff_export.js (key "shellNet": 10 rings x 36 spokes), scaled to the 185 mm x 91 mm TARGET size in the section's table.
Each shell is the same net, smoothed (Catmull-Clark) and given a 4.5 mm slip-cast wall. Finishes follow the THREE SHELLS CMF table:
  EX4 Brick   · matte glaze, the solved net left visible as a glossy glazed grid (lines follow the net's rings and spokes through UVs)
  EX5 Sunflower · high-gloss glaze
  EX6 Mint    · satin glaze, orange glaze on both edges (the floor rim and the opening), like the page's orange rims
Nothing here has been cast: it is a render of the rule.
Light: one large soft key from camera-left, weak fill (about a tenth), a dim overhead panel for the gloss to reflect, a rim from behind-right
linked to the shells only, graded sweep darker toward the back, contact shadows from the key.
usage: /usr/bin/python3.11 tools/ff_shells_render.py GEOM.json OUT.png|OUT.exr [W H SPP]   env KEY RIM EXPO CAM_EL CAM_AZ DIST LENS
"""
import sys, os, math, json, numpy as np, bpy
from mathutils import Vector

G = json.load(open(sys.argv[1])); OUT = sys.argv[2]
W, H, SPP = (int(x) for x in (sys.argv[3:6] or (1800, 1200, 96)))
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]

RI, SP = 9, 36
S = .075                       # net units -> metres: 2.48 units long -> 186 mm, rise 1.23 -> 92 mm

def principled(m):
    return m.node_tree.nodes['Principled BSDF']

def glaze(name, col, rough, coat=0., coat_r=.05, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = principled(m)
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = coat_r
    b.inputs['Specular IOR Level'].default_value = spec
    return m

def brick_grid():
    """matte brick glaze; a glossy glazed line on every ring and spoke of the solved net"""
    m = bpy.data.materials.new('brick grid'); m.use_nodes = True; t = m.node_tree; b = principled(m)
    b.inputs['Base Color'].default_value = lin('#9E2A22'); b.inputs['Specular IOR Level'].default_value = .18
    uv = t.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'net'
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(uv.outputs['UV'], sep.inputs['Vector'])
    def line(axis, n):
        mul = t.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = n
        t.links.new(sep.outputs[axis], mul.inputs[0])
        fr = t.nodes.new('ShaderNodeMath'); fr.operation = 'PINGPONG'; fr.inputs[1].default_value = .5
        t.links.new(mul.outputs[0], fr.inputs[0])                      # 0 on a net line, .5 mid-face
        st = t.nodes.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = .018; st.inputs['From Max'].default_value = .034
        st.inputs['To Min'].default_value = 1; st.inputs['To Max'].default_value = 0; st.clamp = True
        t.links.new(fr.outputs[0], st.inputs['Value']); return st
    a, c = line('X', SP), line('Y', RI)
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; t.links.new(a.outputs[0], mx.inputs[0]); t.links.new(c.outputs[0], mx.inputs[1])
    rr = t.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .8; rr.inputs['To Max'].default_value = .10
    t.links.new(mx.outputs[0], rr.inputs['Value']); t.links.new(rr.outputs[0], b.inputs['Roughness'])
    cc = t.nodes.new('ShaderNodeMapRange'); cc.inputs['To Min'].default_value = 0; cc.inputs['To Max'].default_value = .85
    t.links.new(mx.outputs[0], cc.inputs['Value']); t.links.new(cc.outputs[0], b.inputs['Coat Weight'])
    b.inputs['Coat Roughness'].default_value = .06
    bm = t.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = .5; bm.inputs['Distance'].default_value = .00025
    t.links.new(mx.outputs[0], bm.inputs['Height']); t.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def sweep_mat():
    m = bpy.data.materials.new('sweep'); m.use_nodes = True; t = m.node_tree; b = principled(m)
    b.inputs['Roughness'].default_value = .85
    tc = t.nodes.new('ShaderNodeTexCoord'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); ramp = t.nodes.new('ShaderNodeValToRGB')
    t.links.new(tc.outputs['Generated'], sep.inputs['Vector']); t.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = .25; ramp.color_ramp.elements[0].color = lin('#5E5A54')
    ramp.color_ramp.elements[1].position = .95; ramp.color_ramp.elements[1].color = lin('#1C1B19')
    t.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

# ---------- the shell: solved net -> mesh with net UVs -> Catmull-Clark -> 4.5 mm wall -> rounded wall edges
V = np.array(G['shellNet']['V'], float); F = [tuple(f) for f in G['shellNet']['F']]
V[:, :2] -= (V[:, :2].max(0)+V[:, :2].min(0))/2; V *= S

def shell(name, body, edge=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    uvl = me.uv_layers.new(name='net')
    for p in me.polygons:
        js = [F[p.index][k] % SP for k in range(4)]
        for k, li in enumerate(p.loop_indices):
            vi = me.loops[li].vertex_index; i, j = divmod(vi, SP)
            if j == 0 and max(js) == SP-1: j = SP               # the seam face takes u = 1
            uvl.data[li].uv = (j/SP, i/RI)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(body)
    if edge: me.materials.append(edge)
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    s1 = o.modifiers.new('cc', 'SUBSURF'); s1.levels = s1.render_levels = 3; s1.uv_smooth = 'PRESERVE_BOUNDARIES'
    so = o.modifiers.new('wall', 'SOLIDIFY'); so.thickness = .0045; so.offset = 1; so.use_rim = True; so.use_even_offset = True
    if edge: so.material_offset_rim = 1
    bv = o.modifiers.new('round', 'BEVEL'); bv.width = .0012; bv.segments = 4; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
    bv.harden_normals = False
    return o

# the wall grows to the inside (offset +1 with the net's normals pointing inward puts the outer face on the solved surface)
A = shell('EX4 brick', brick_grid())
B = shell('EX5 sunflower', glaze('sunflower gloss', '#F4B81A', .07, coat=.9, coat_r=.02))
C = shell('EX6 mint', glaze('mint satin', '#9ED9B4', .34, coat=.25, coat_r=.2), glaze('orange edge', '#FF4A1C', .22, coat=.6, coat_r=.05))
for o, (x, y, r) in zip((A, B, C), ((-.19, .05, 118), (0.0, -.03, 132), (.19, .045, 104))):
    o.location = (x, y, 0); o.rotation_euler.z = math.radians(r)
# make sure the wall sits on the floor: evaluate and lift by the lowest point
dg = bpy.context.evaluated_depsgraph_get()
for o in (A, B, C):
    ev = o.evaluated_get(dg); zmin = min((o.matrix_world @ v.co).z for v in ev.data.vertices); o.location.z -= zmin

# ---------- sweep
bpy.ops.mesh.primitive_plane_add(size=1); sw = bpy.context.object; sw.name = 'sweep'
sw.scale = (1.9, 1.2, 1); bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=70); bpy.ops.object.mode_set(mode='OBJECT')
for v in sw.data.vertices:
    y = v.co.y
    if y > .2:
        d = y-.2; R = .3
        a = min(d/R, math.pi/2); v.co.y = .2+R*math.sin(a); v.co.z = R*(1-math.cos(a)) + max(0, d-R*math.pi/2)
sw.data.materials.append(sweep_mat()); bpy.ops.object.shade_smooth()

# ---------- lights
def area(name, size, energy, loc, aim, col=(1, 1, 1), shape='DISK', ratio=.5):
    L = bpy.data.lights.new(name, 'AREA'); L.size = size; L.energy = energy; L.color = col; L.shape = shape
    if shape == 'RECTANGLE': L.size_y = size*ratio
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

K = E('KEY', 26)
key = area('key', .7, K, (-.78, .12, .46), (0, 0, .03), (1, .97, .93), 'RECTANGLE')
# a scrim on the brick shell only: the dark matte glaze takes the same key at BRICK x the power, so it reads as the table's
# Brick #9E2A22 next to its swatch instead of washing out to coral (the glossy pair keep the full key for their reflections)
kb = area('key brick', .7, K*E('BRICK', .3), (-.78, .12, .46), (0, 0, .03), (1, .97, .93), 'RECTANGLE')
area('fill', .9, K*.07, (.55, -.95, .35), (0, 0, .03), (.93, .96, 1))
area('top', 1.2, K*.12, (-.05, .12, .9), (0, 0, 0), (1, 1, 1), 'RECTANGLE')
rim = area('rim', .25, E('RIM', 26), (.46, .36, .22), (0, 0, .05), (1, 1, 1))
col = bpy.data.collections.new('shells')
for o in (A, B, C): col.objects.link(o)
rim.light_linking.receiver_collection = col
kc = bpy.data.collections.new('key receivers'); kc.objects.link(B); kc.objects.link(C); kc.objects.link(sw)
key.light_linking.receiver_collection = kc
bc = bpy.data.collections.new('brick'); bc.objects.link(A); kb.light_linking.receiver_collection = bc

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.02, .02, .021, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3

# ---------- camera
EL, AZ = math.radians(E('CAM_EL', 30)), math.radians(E('CAM_AZ', -6)); D = E('DIST', 1.32)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0, .005, .035))
cam.location = tgt + Vector((D*math.cos(EL)*math.sin(AZ), -D*math.cos(EL)*math.cos(AZ), D*math.sin(EL)))
cam.rotation_euler = (tgt-cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = E('LENS', 85); cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt-cam.location).length; cam.data.dof.aperture_fstop = E('FSTOP', 11)

# ---------- render
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100
sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.max_bounces = 8
if os.environ.get('BORDER'):
    x0, y0, x1, y1 = (float(v) for v in os.environ['BORDER'].split(',')); r.use_border = True; r.use_crop_to_border = True
    r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = x0, y0, x1, y1
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0)
if OUT.endswith('.exr'):                                          # scene-linear, toned by tools/tg3_hero_tone.py (soft knee)
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'; sc.view_settings.exposure = 0
else:
    r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
