"""IRBIS TR-01 film shot: camera orbit round the seven textured upper parts (Drive glb), Blender Cycles. Env: FW FH FSPP FN FARC FONLY FOUT."""
import bpy, math, os, sys, numpy as np
from mathutils import Vector
import scipy.sparse as sp
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',12))
NF=int(os.environ.get('FN',72)); ARC=float(os.environ.get('FARC',70)); ONLY=os.environ.get('FONLY')
OUT=os.environ.get('FOUT','/tmp/ir/fr/orbit_%03d.png')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.environ.get('FGLB','/tmp/ir/shoe_light.glb'))
keep=('UPPER_','COLLAR_ROLL')
for o in list(bpy.data.objects):
    if o.type!='MESH' or not o.name.startswith(keep): bpy.data.objects.remove(o)
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
COL={'TOECAP':('E9E6DF',.62),'VAMP':('E9E6DF',.85),'QUARTER':('E9E6DF',.68),'EYESTAY':('FF5A1F',.38),'COUNTER':('1E1F23',.45),'COLLAR':('2A2C31',.6),'TONGUE':('E9E6DF',.7),'COLLAR_ROLL':('2A2C31',.7)}
DYE=lin('54575E')
def height(o):
    me=o.data; n=len(me.vertices)
    P=np.empty(n*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)
    E=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
    A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr()
    d=np.asarray(A.sum(1)).ravel(); d[d==0]=1; M=sp.diags(1/d)@A
    S=P.copy()
    for _ in range(40): S=.5*S+.5*(M@S)
    me.calc_normals_split() if hasattr(me,'calc_normals_split') else None
    N=np.empty(n*3); me.vertices.foreach_get('normal',N); N=N.reshape(-1,3)
    return ((P-S)*N).sum(1)
for o in bpy.data.objects:
    key=next(k for k in COL if k in o.name)
    hexc,r=COL[key]
    m=bpy.data.materials.new(key); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=r
    try: b.inputs['Sheen Weight'].default_value=.15 if key in('VAMP','COLLAR') else 0
    except: pass
    if key in ('VAMP','QUARTER'):
        h=height(o); t=np.clip((h-0.00008)/0.00006,0,1)
        ca=o.data.color_attributes.new('dye','FLOAT_COLOR','POINT')
        C=np.zeros((len(h),4)); C[:,0]=t; C[:,3]=1; ca.data.foreach_set('color',C.ravel())
        at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='dye'
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
        mx.inputs[6].default_value=lin(hexc); mx.inputs[7].default_value=DYE
        nt.links.new(at.outputs['Fac'],mx.inputs[0]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
        rr=nt.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value=r; rr.inputs[4].default_value=.5
        nt.links.new(at.outputs['Fac'],rr.inputs[0]); nt.links.new(rr.outputs[0],b.inputs['Roughness'])
    else:
        b.inputs['Base Color'].default_value=lin(hexc)
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
# bounds
pts=[o.matrix_world@Vector(c) for o in bpy.data.objects for c in o.bound_box]
mn=Vector([min(p[i] for p in pts) for i in range(3)]); mx_=Vector([max(p[i] for p in pts) for i in range(3)])
C=(mn+mx_)/2; z0=mn.z
# sweep backdrop
bpy.ops.mesh.primitive_plane_add(size=30,location=(C.x,C.y,z0-0.0005))
fl=bpy.context.object
bm=bpy.data.materials.new('floor'); bm.use_nodes=True; bb=bm.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value=lin('D5D3CE'); bb.inputs['Roughness'].default_value=.8
fl.data.materials.append(bm); fl.is_shadow_catcher=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=lin('D5D3CE'); wd.node_tree.nodes['Background'].inputs[1].default_value=.12
def area(loc,size,power,col=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object; L.data.size=size; L.data.energy=power; L.data.color=col
    d=C-Vector(loc); L.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return L
area(C+Vector((-0.6,0.15,0.75)),0.7,9)          # key, side-top
area(C+Vector((0.7,0.2,0.25)),0.9,1.6,(.92,.96,1)) # fill
area(C+Vector((0.15,-0.7,0.35)),0.3,7,(1,.97,.92)) # rim from behind heel
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=70
R=0.88; el=math.radians(19)
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1); s=t*t*(3-2*t)
    az=math.radians(195-ARC*s)   # start lateral-forefoot 3/4
    p=C+Vector((R*math.cos(el)*math.cos(az),R*math.cos(el)*math.sin(az),R*math.sin(el)))+Vector((0,0,0.0))
    cam.location=p; cam.rotation_euler=(C+Vector((0,0,-0.005))-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,flush=True)
