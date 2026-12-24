"""TG-01 film shot: the A100 knee actuator (20 parts, the same meshes the page's take-apart viewer loads from
tg-01/mech.json) comes apart along its axis while the camera swings round, Blender Cycles.
Run: /usr/bin/python3.11 tools/film/tg01_a100_explode.py   Env: FW FH FSPP FN FARC FONLY FOUT FMAX
Explode offsets are the viewer's own (ex, mm); FMAX is how far the slider goes (viewer default 0.65).
Colours are the part colours stored in mech.json; metal/plastic/board finishes follow each part's spec line."""
import bpy, math, os, json, base64
import numpy as np
from mathutils import Vector, Matrix
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',10))
NF=int(os.environ.get('FN',48)); ARC=float(os.environ.get('FARC',40)); ONLY=os.environ.get('FONLY')
EMAX=float(os.environ.get('FMAX',0.75)); OUT=os.environ.get('FOUT','/tmp/tgf/fr/x_%03d.png')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
P=[p for p in json.load(open(os.path.join(REPO,'tg-01/mech.json'))) if p['asm']=='A100']
ROT=Matrix.Rotation(math.radians(90),4,'Y')          # actuator axis (+z, output end) -> +x, lying on its side
def hexrgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return [x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
def finish(p):
    s=p['spec'].lower(); n=p['name'].lower()
    if 'anodised' in s: return dict(metal=1,rough=.42)                       # bead-blast black anodise
    if 'board' in n or 'encoder board' in n: return dict(metal=0,rough=.35)  # solder-masked PCB
    if 'copper' in s: return dict(metal=1,rough=.3)
    if 'ndfeb' in s: return dict(metal=1,rough=.32)
    if 'connector' in n: return dict(metal=0,rough=.5)
    if 'laminations' in s: return dict(metal=1,rough=.38)
    if p['c'].lower()=='#b4b8be': return dict(metal=1,rough=.5)            # machined/bead-blast aluminium flange
    return dict(metal=1,rough=.34)                                          # steel / machined aluminium
objs=[]
for p in P:
    v=np.frombuffer(base64.b64decode(p['v']),dtype=np.int16).reshape(-1,3).astype(float)/20000
    idx=np.frombuffer(base64.b64decode(p['i']),dtype=np.uint32 if p['w']==4 else np.uint16).reshape(-1,3)
    me=bpy.data.meshes.new(p['name']); me.from_pydata(v.tolist(),[],idx.tolist()); me.validate(); me.update()
    o=bpy.data.objects.new(p['name'],me); sc.collection.objects.link(o)
    me.transform(ROT)
    for f in me.polygons: f.use_smooth=True
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    except Exception: pass
    o.select_set(False)
    m=bpy.data.materials.new(p['name']); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    f=finish(p); b.inputs['Base Color'].default_value=(*hexrgb(p['c']),1)
    b.inputs['Metallic'].default_value=f['metal']; b.inputs['Roughness'].default_value=f['rough']
    me.materials.append(m)
    ex=ROT@Vector((p['ex'][0],p['ex'][1],p['ex'][2]))/1000
    objs.append((o,ex))
def place(e):
    for o,ex in objs: o.location=ex*e
# bounds, assembled and exploded
def bounds(e):
    place(e); bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o,_ in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
mn0,mx0=bounds(0); mn1,mx1=bounds(EMAX)
z0=min(mn0.z,mn1.z)-0.0004
lift=-z0                                                # rest the lowest part on the floor
for o,_ in objs: o.data.transform(Matrix.Translation((0,0,lift)))
C0=(mn0+mx0)/2+Vector((0,0,lift)); C1=(mn1+mx1)/2+Vector((0,0,lift))
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0)); fl=bpy.context.object; fl.is_shadow_catcher=True
sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=6; sc.cycles.glossy_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
wd.node_tree.nodes['Background'].inputs[0].default_value=(.70,.69,.66,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.14
def area(loc,size,power,col=(1,1,1),aim=None):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object; L.data.size=size; L.data.energy=power; L.data.color=col
    L.rotation_euler=((aim or C1)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return L
area(C1+Vector((-0.35,-0.9,1.0)),1.2,40)                  # key: big soft box, front-left, high (long strip highlight on metal)
area(C1+Vector((0.9,-0.6,0.25)),1.4,6,(.92,.96,1))        # fill, right, low
area(C1+Vector((-0.15,0.95,0.55)),0.5,22,(1,.97,.92))        # rim from behind: separates the dark housing from the paper
area(C1+Vector((0,0,1.4)),0.6,5)                          # top card: highlight along the cylinders
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=55
el=math.radians(22)
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1)
    u=min(1,max(0,(t-0.12)/0.68)); e=EMAX*u*u*(3-2*u)       # hold assembled, come apart, hold exploded
    s=t*t*(3-2*t)
    place(e)
    k=e/EMAX; ct=C0*(1-k)+C1*k
    span=(mx0-mn0).length*(1-k)+(mx1-mn1).length*k
    R=span*float(os.environ.get('FRK',2.0))+0.22*(1-k)
    az=math.radians(float(os.environ.get('FAZ',-62))+ARC*s)                              # from the output-flange 3/4 swinging toward the side view
    p=ct+Vector((R*math.cos(el)*math.cos(az),R*math.cos(el)*math.sin(az),R*math.sin(el)))
    cam.location=p; cam.rotation_euler=(ct-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,'explode',round(e,3),flush=True)
