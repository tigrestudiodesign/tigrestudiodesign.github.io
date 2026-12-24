"""PANTERA BB-01 film shot: the HOME boot (Drive glb, LAB / PANTERA BB-01) comes apart into its eleven pattern parts,
sole, laces and lining while the camera swings round, Blender Cycles. Env: FW FH FSPP FN FARC FONLY FOUT FGLB.
Materials are the ones stored in the glb (the page's HOME colourway); only positions and the camera move."""
import bpy, math, os
from mathutils import Vector
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',10))
NF=int(os.environ.get('FN',48)); ARC=float(os.environ.get('FARC',38)); ONLY=os.environ.get('FONLY')
OUT=os.environ.get('FOUT','/tmp/pa/fr/x_%03d.png')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.environ.get('FGLB','/tmp/pa/boot.glb'))
sc=bpy.context.scene
for o in bpy.data.objects:
    if o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=True
# leather grain feel: a touch of sheen on leathers, nap stays dead matte (values from the glb)
for m in bpy.data.materials:
    b=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
    if not b: continue
    if m.name in ('W','TG','G','D'):
        try: b.inputs['Sheen Weight'].default_value=.2
        except Exception: pass

# explode vector per part (metres; boot ~0.30 long, x = lateral(-)/medial(+), y = heel->toe, z = up)
def side(n): return -1 if n.endswith('_outside') else 1
LIFT=0.06   # the sole stays on the floor; everything above it rises
RULES=[('OUTSOLE',(0,0,-LIFT)),('CAP',(0,0,-LIFT)),('MIDSOLE',(0,0,-0.035)),
       ('SOCKLINER',(0,0,0.0)),('LINING',(0,0,0.0)),
       ('BODY',(0.022,0,0.004)),('MUDGUARD',(0.05,0.03,-0.004)),('COUNTER',(0.05,-0.03,-0.004)),
       ('FLASH',(0.07,0,0.01)),('FACING',(0.042,0,0.03)),('COLLAR_L',(0.045,-0.01,0.03)),
       ('COLLAR_U',(0.06,-0.02,0.055)),('BACK',(0.02,-0.05,0.05)),
       ('TONGUE',(0,0.02,0.06))]
def vec(n):
    for k,v in RULES:
        if n.startswith(k):
            x,y,z=v; return Vector((x*side(n) if n.endswith(('_inside','_outside')) else x,y,z+LIFT))
    if n.startswith('L') and n[1:].isdigit(): return Vector((0,0.02,0.08+LIFT))   # laces lift off
    return None
meshes=[o for o in bpy.data.objects if o.type=='MESH']
V={o.name:vec(o.name) for o in meshes}
parts=[o for o in meshes if V[o.name] is not None]
# small loose pieces (stitch rows, eyelets, eyelet holes, T marks) ride with the part they sit on
bpy.ops.object.select_all(action='DESELECT')
st=bpy.data.objects.get('STITCH')
if st:
    st.select_set(True); bpy.context.view_layer.objects.active=st
    bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.select_all(action='DESELECT')
riders=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in V]+[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('STITCH')]
riders=list({o.name:o for o in riders}.values())
dg=bpy.context.evaluated_depsgraph_get()
host_of={}
for r in riders:
    c=sum((r.matrix_world@v.co for v in r.data.vertices),Vector())/max(1,len(r.data.vertices))
    best=None
    for p in parts:
        if p.name.startswith(('LINING','SOCKLINER')) and not r.name.startswith('STITCH'): pass
        ok,loc,nrm,idx=p.closest_point_on_mesh(p.matrix_world.inverted()@c)
        if not ok: continue
        d=(p.matrix_world@loc-c).length
        if best is None or d<best[0]: best=(d,p)
    host_of[r.name]=best[1].name if best else None
base={o.name:o.location.copy() for o in bpy.data.objects if o.type=='MESH'}
def place(e):
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name not in base: continue
        v=V.get(o.name)
        if v is None: v=V.get(host_of.get(o.name)) or Vector()
        o.location=base[o.name]+v*e
# bounds (assembled)
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
mn=Vector([min(p[i] for p in pts) for i in range(3)]); mx=Vector([max(p[i] for p in pts) for i in range(3)])
C=(mn+mx)/2; z0=mn.z-0.0005
bpy.ops.mesh.primitive_plane_add(size=30,location=(C.x,C.y,z0))
fl=bpy.context.object; fl.is_shadow_catcher=True
sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
wd.node_tree.nodes['Background'].inputs[0].default_value=(.66,.65,.62,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.15
def area(loc,size,power,col=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object; L.data.size=size; L.data.energy=power; L.data.color=col
    L.rotation_euler=(C-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return L
area(C+Vector((-0.75,0.25,0.8)),0.8,12)             # key, lateral side-top
area(C+Vector((0.7,0.35,0.3)),1.0,2.0,(.92,.96,1))   # fill
area(C+Vector((0.2,-0.8,0.45)),0.35,9,(1,.97,.92))   # rim behind the heel
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=60
R=float(os.environ.get('FR',1.0)); el=math.radians(17)
CT=C+Vector((0,0,-0.012))
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1)
    u=min(1,max(0,(t-0.12)/0.7)); e=u*u*(3-2*u)            # hold assembled, then come apart, hold exploded
    s=t*t*(3-2*t)
    place(e)
    az=math.radians(150+ARC*s)                               # lateral forefoot 3/4 (toe = +y), swinging toward the side
    Rr=R*(0.78+0.5*e); ct=CT+Vector((0,0,0.085*e))
    p=ct+Vector((Rr*math.cos(el)*math.cos(az),Rr*math.cos(el)*math.sin(az),Rr*math.sin(el)))
    cam.location=p; cam.rotation_euler=(ct-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,'explode',round(e,3),flush=True)
