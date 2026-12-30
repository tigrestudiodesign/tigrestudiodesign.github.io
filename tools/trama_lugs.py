"""TRAMA lugs up close. Cycles, from Henry's TRAMA_bici_cuadro_y_ruedas.fbx (Drive). usage: python3.11 lugs.py SHOT OUT.png RX RY SPP"""
import sys, math, bpy, mathutils
from mathutils import Vector
SHOT, OUT = sys.argv[1], sys.argv[2]
RX, RY, SPP = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/trama/frame.fbx')
sc = bpy.context.scene
def srgb2lin(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def hexlin(h): return tuple(srgb2lin(int(h[i:i+2],16)/255) for i in (0,2,4))
MAT = {}
for o in list(sc.objects):
    if o.type != 'MESH': continue
    # smooth by angle so round tubes and lug fillets shade smooth, sharp breaks stay
    for p in o.data.polygons: p.use_smooth = True
    m = o.modifiers.new('ws', 'WEIGHTED_NORMAL'); m.keep_sharp = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    for i, mt in enumerate(o.data.materials):
        if mt is None: continue
        nm = mt.name; hx = nm.split('_')[-1][:6]
        if nm not in MAT:
            M = bpy.data.materials.new('T_'+nm); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']
            try: b.inputs['Base Color'].default_value = (*hexlin(hx), 1)
            except Exception: pass
            metal = any(k in nm for k in ('Stainless','Steel','6061','7075','Bronze','Nickel','Chromed','Magnesium'))
            painted = hx.upper() in ('FF5A1F','26272B','3A3C42','F2EEE6','34363C','8E9199') and ('4130' in nm or '6061' in nm or '7075' in nm or 'Magnesium' in nm)
            if painted:   # powder coat / paint
                # satin powder coat, 30 GU target
                b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = 0.36
                b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.22
            elif metal:   # printed and bead-blasted 316L, bare steel
                b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.55 if '316L' in nm else 0.22   # 316L: bead-blast, <= 8 GU target
            else:
                b.inputs['Roughness'].default_value = 0.6
            MAT[nm] = M
        o.data.materials[i] = MAT[nm]
# floor + sweep
bpy.ops.mesh.primitive_plane_add(size=40, location=(0,0,0)); fl = bpy.context.object
FM = bpy.data.materials.new('floor'); FM.use_nodes = True; fb = FM.node_tree.nodes['Principled BSDF']
fb.inputs['Base Color'].default_value = (*hexlin('D9D3C8'),1); fb.inputs['Roughness'].default_value = 0.55; fl.data.materials.append(FM)
W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True
W.node_tree.nodes['Background'].inputs[0].default_value = (*hexlin('CFC8BC'),1); W.node_tree.nodes['Background'].inputs[1].default_value = 0.35
def area(name, loc, target, size, energy, col=(1,1,1), shape='RECTANGLE', sy=None):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.color = col; L.shape = shape; L.size = size
    if sy: L.size_y = sy
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z','Y').to_euler(); return o
SH = {
 # name: (lug object, camera loc, look-at, lens)
 'head':  ('lug_head',  (0.92, -0.62, 1.10), (0.468, 0.0, 0.905), 85),
 'motor': ('lug_motor', (0.30, -0.95, 0.66), (0.085, 0.0, 0.43), 70),
 'seat':  ('lug_seat',  (0.06, -0.66, 0.90), (-0.07, 0.0, 0.725), 85),
 'yoke':  ('lug_yoke',  (0.20, -0.70, 0.78), (-0.055, 0.0, 0.59), 75),
 'hA': ('lug_head', (0.80, 0.62, 1.12), (0.47, 0.0, 0.90), 90),
 'hB': ('lug_head', (0.30, -0.70, 1.05), (0.47, 0.0, 0.90), 90),
 'hC': ('lug_head', (1.00, -0.25, 0.95), (0.47, 0.0, 0.90), 90),
 'head2': ('lug_head',  (0.95, -0.45, 1.02), (0.47, 0.0, 0.90), 100),
}
lug, cl, la, lens = SH[SHOT]
T = Vector(la)
cs = 1 if cl[1] > 0 else -1
area('key', (T.x+0.9, T.y+0.9*cs, T.z+1.0), T, 1.2, 70)
area('fill', (T.x-1.2, T.y+1.0*cs, T.z+0.2), T, 2.0, 7)
area('rim', (T.x-0.4, T.y-1.1*cs, T.z+0.8), T, 0.4, 45, sy=1.6)
area('top', (T.x, T.y, T.z+1.6), T, 1.5, 15)
cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.clip_start = 0.005; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
co.location = cl; co.rotation_euler = (T - Vector(cl)).to_track_quat('-Z','Y').to_euler(); sc.camera = co
cam.dof.use_dof = True; cam.dof.focus_distance = (T - Vector(cl)).length; cam.dof.aperture_fstop = 5.6
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(__import__('os').environ.get('EXPO','-0.7'))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('done', OUT)
