"""TRAMA seat lug up close. Cycles, from Henry's TRAMA_bici_cuadro_y_ruedas.fbx (Drive) with the seat lug
replaced by the filleted solid from tools/trama_seat_lug_sdf.py (same tube axes, measured on the FBX).
usage: python3.11 trama_seat_lug.py LUG.npz OUT.png|OUT.exr RX RY SPP [VIEW]   env KEY, EXPO, WORLD, FSTOP, CLAY=1
Page image (Dec 31 2026): lug_hi.npz (voxel 0.3) -> OUT.exr 1800 1286 160 back, then tg3_hero_tone.py EXPO -0.8 KNEE .80"""
import sys, os, math, bpy, numpy as np
from mathutils import Vector, Matrix
LUG, OUT = sys.argv[1], sys.argv[2]
RX, RY, SPP = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
VIEW = sys.argv[6] if len(sys.argv) > 6 else 'rear'
CLAY = os.environ.get('CLAY') == '1'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.environ.get('FBX', '/home/claude/trama/frame.fbx'))
sc = bpy.context.scene
def srgb2lin(c): return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
def hexlin(h): return tuple(srgb2lin(int(h[i:i+2], 16)/255) for i in (0, 2, 4))
def mat(name, hx, metal=0.0, rough=0.5, coat=0.0, coat_r=0.2):
    M = bpy.data.materials.new(name); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*hexlin('B8B4AC' if CLAY else hx), 1)
    b.inputs['Metallic'].default_value = 0 if CLAY else metal; b.inputs['Roughness'].default_value = 0.6 if CLAY else rough
    b.inputs['Coat Weight'].default_value = 0 if CLAY else coat; b.inputs['Coat Roughness'].default_value = coat_r
    return M
MAT = {}
for o in list(sc.objects):
    if o.type != 'MESH': continue
    if o.name == 'lug_seat': o.hide_render = True; continue      # replaced below
    for p in o.data.polygons: p.use_smooth = True
    try: o.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True
    for i, mt in enumerate(o.data.materials):
        if mt is None: continue
        nm = mt.name; hx = nm.split('_')[-1][:6]
        if nm not in MAT:
            if '4130' in nm or ('FF5A1F' in nm):
                MAT[nm] = mat('T_'+nm, hx, 0, 0.34, 0.3, 0.18)            # satin powder coat
            elif '316L' in nm:
                MAT[nm] = mat('T_'+nm, hx, 1, 0.5)                        # printed, bead-blasted
            elif any(k in nm for k in ('Stainless', 'Steel', '6061', '7075', 'Bronze', 'Nickel', 'Chromed', 'Magnesium')):
                MAT[nm] = mat('T_'+nm, hx, 1 if hx.upper() in ('C9CCD2', 'AEB1B8', 'D3D6DB', 'C9A15A', 'B9BBC0') else 0, 0.3)
            else:
                MAT[nm] = mat('T_'+nm, hx, 0, 0.6)
        o.data.materials[i] = MAT[nm]
# the model's separate seat collar (a plain ring on the post, t 65-85 mm) gives way to the clamp printed into the lug
import bmesh
po = bpy.data.objects['post']; Mp = po.matrix_world
A_ = Vector((-0.23, 0, 1)).normalized(); S0_ = Vector((-0.07355, 0, 0.720))
bm = bmesh.new(); bm.from_mesh(po.data)
def tr(v):
    d = Mp @ v.co - S0_; t = d.dot(A_); return t, (d - A_*t).length
kill = [f for f in bm.faces if any(0.060 < tr(v)[0] < 0.100 for v in f.verts)]
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(po.data); bm.free()
# the old lug's own clamp bolt (in fix_frame) goes with it
ff = bpy.data.objects['fix_frame']; Mf = ff.matrix_world
bm = bmesh.new(); bm.from_mesh(ff.data)
kill = [f for f in bm.faces if any((Mf @ v.co).x < -0.090 and (Mf @ v.co).z > 0.735 for v in f.verts)]
print('fix_frame faces removed', len(kill))
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(po.data if False else ff.data); bm.free()
# post shaft through the clamp (the collar faces carried it there)
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=0.0135, radius2=0.0139, depth=0.190, location=tuple(S0_ + A_*0.155),
    rotation=A_.to_track_quat('Z', 'Y').to_euler(), end_fill_type='NOTHING')
ps = bpy.context.object; ps.name = 'post_shaft'
for p in ps.data.polygons: p.use_smooth = True
ps.modifiers.new('wn', 'WEIGHTED_NORMAL')
ps.data.materials.append(po.data.materials[0])
# the rebuilt lug
D = np.load(LUG); V = D['v']; Fc = D['f']
me = bpy.data.meshes.new('lug_seat_v2'); me.from_pydata([tuple(p) for p in V], [], [tuple(f) for f in Fc]); me.update()
for p in me.polygons: p.use_smooth = True
lug = bpy.data.objects.new('lug_seat_v2', me); sc.collection.objects.link(lug)
M316 = mat('lug316', 'B9BBC0', 1, 0.5); me.materials.append(M316)
# clamp bolt (M5 socket cap + barrel nut) on the lug's local frame
def nz(v): v = Vector(v); v.normalize(); return v
A = nz((-0.23, 0, 1.0)); E1 = nz(Vector((0, 1, 0)).cross(A)); E1 = E1 if E1.x > 0 else -E1
S0 = Vector((-0.07355, 0, 0.720))
BC = S0 + A*0.058 - E1*0.027          # bolt axis point (t 58, 25 mm behind the axis)
BOLT = mat('bolt', 'C9CCD2', 1, 0.28)
def cyl(name, r, h, y0, segs=64, bevel=0.0006):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=(BC.x, y0 + h/2, BC.z), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object; o.name = name
    b = o.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(BOLT); return o
head = cyl('bolt_head', 0.00425, 0.005, -0.0085-0.005)       # socket head on the camera side
# hex socket in the head
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0023, depth=0.006, location=(BC.x, -0.0085-0.005, BC.z), rotation=(math.radians(90), 0, 0))
hx_ = bpy.context.object; hx_.hide_render = True
bo = head.modifiers.new('hex', 'BOOLEAN'); bo.object = hx_; bo.operation = 'DIFFERENCE'
head.modifiers.move(len(head.modifiers)-1, 0)
nut = cyl('barrel_nut', 0.0040, 0.0045, 0.0085)
# floor + backdrop
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); fl = bpy.context.object
fl.data.materials.append(mat('floor', 'D9D3C8', 0, 0.55))
W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True
W.node_tree.nodes['Background'].inputs[0].default_value = (*hexlin('CFC8BC'), 1)
W.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', '0.25'))
def area(name, loc, target, size, energy, sy=None):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.shape = 'RECTANGLE'; L.size = size
    L.size_y = sy if sy else size
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
T = S0 + A*0.034 - E1*0.006
VIEWS = {   # camera location, lens
 'rear':  ((T.x-0.34, T.y-0.30, T.z+0.12), 90),
 'side':  ((T.x-0.10, T.y-0.44, T.z+0.10), 90),
 'high':  ((T.x-0.30, T.y-0.26, T.z+0.26), 90),
 'back':  ((T.x-0.40, T.y-0.20, T.z+0.17), 100),
 'front': ((T.x+0.30, T.y-0.32, T.z+0.10), 100),
 'flank': ((T.x-0.06, T.y-0.46, T.z+0.13), 85),
}
cl, lens = VIEWS[VIEW]; cl = Vector(cl)
side = -1 if cl.y < T.y else 1
k = float(os.environ.get('KEY', '60'))
area('key', (T.x+0.25, T.y+0.75*side, T.z+0.75), T, 0.9, k)                       # large soft key, camera side, high
area('fill', (T.x-0.9, T.y+0.4*side, T.z+0.1), T, 1.6, k*0.08)
area('rim', (T.x-0.55, T.y-0.7*side, T.z+0.55), T, 0.25, k*0.9, sy=1.2)         # thin strip behind
cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.clip_start = 0.005
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
co.location = cl; co.rotation_euler = (T - cl).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
cam.dof.use_dof = True; cam.dof.focus_distance = (T - cl).length; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', '14'))
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.5'))
sc.render.filepath = OUT
if OUT.endswith('.exr'):   # scene-linear; tone with tools/tg3_hero_tone.py (soft highlight knee)
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
else:
    sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('done', OUT)
