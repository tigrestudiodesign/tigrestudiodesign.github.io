# HILO FB-01 plate rev 2 (form study). Run in one work folder with /usr/bin/python3.11 (bpy 4.2): 0_load -> 1_sdf -> 2_field -> 3_render -- <sole|q34> <spp> <out.png>
# Input: hilo/files/HILO_FB-01_M9.3dm (LAST mesh, open at the bottom: its bottom loop is closed with a thin-plate membrane).
import bpy, bmesh, numpy as np, math, json, sys
from mathutils import Vector, Matrix
view=sys.argv[sys.argv.index('--')+1]; spp=int(sys.argv[sys.argv.index('--')+2]); out=sys.argv[sys.argv.index('--')+3]
clay='--clay' in sys.argv
RESF=int(sys.argv[sys.argv.index('--pct')+1]) if '--pct' in sys.argv else 100
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y=1920,1080; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Base Contrast'
sc.render.film_transparent=False; sc.render.resolution_percentage=RESF
def hexrgb(h): return tuple(((int(h[i:i+2],16)/255)**2.2) for i in (0,2,4))
def mat(n,h,r,coat=0,bump=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*hexrgb(h),1); b.inputs['Roughness'].default_value=r
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.25
    if bump:
        nt=m.node_tree; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2500; nz.inputs['Detail'].default_value=2
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.00004
        nt.links.new(nz.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
def mk(n,V,F,m,smooth=True):
    me=bpy.data.meshes.new(n); me.from_pydata(V.tolist(),[],F.tolist()); me.update()
    o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.data.materials.append(m)
    if smooth: me.shade_smooth()
    return o
D=np.load('plate_mesh.npz'); PV=D['V']*.001; PF=D['F']
mp=mat('PL','D8D4CC' if clay else '1F2024',.5 if not clay else .6,coat=.0 if clay else .06,bump=0 if clay else .15)
mt=mat('TP','D8D4CC' if clay else 'F1EDE4',.38)
pl=mk('PLATE',PV,PF,mp)
sm=pl.modifiers.new('s','LAPLACIANSMOOTH'); sm.iterations=4; sm.lambda_factor=0.6
J=json.load(open('tips.json'))
an=np.linspace(0,2*np.pi,72,endpoint=False); e=.78; cx=np.sign(np.cos(an))*np.abs(np.cos(an))**e; sy=np.sign(np.sin(an))*np.abs(np.sin(an))**e
HT={0:5.9,1:6.9,2:3.7}
tips=[]
for t in J['tips']:
    x,y,z,a0,b0,yw,k=t['x'],t['y'],t['z'],t['a'],t['b'],t['yaw'],t['k']; c,s=math.cos(yw),math.sin(yw); H=HT[k]
    prof=[(1.0,z+1.2),(1.0,z),(.93,z-2.2),(.86,z-H+1.4)]+[(.86-.24*(1-math.cos(q)),z-H+1.4-1.4*math.sin(q)) for q in np.linspace(0,math.pi/2,7)[1:]]
    R=[]
    for sc_,zz in prof:
        X=np.c_[b0*sc_*sy,a0*sc_*cx]; R.append(np.c_[x+X[:,0]*c-X[:,1]*s,y+X[:,0]*s+X[:,1]*c,np.full(72,zz)])
    R=np.vstack(R+[np.array([[x,y,prof[-1][1]]]),np.array([[x,y,prof[0][1]]])]); k_=len(prof)
    i,j=np.meshgrid(np.arange(k_-1),np.arange(72),indexing='ij'); i=i.ravel(); j=j.ravel()
    Fq=np.c_[i*72+j,(i+1)*72+j,(i+1)*72+(j+1)%72,i*72+(j+1)%72]
    cap=np.c_[(k_-1)*72+np.arange(72),(k_-1)*72+(np.arange(72)+1)%72,np.full(72,k_*72),np.full(72,k_*72)]
    top=np.c_[(np.arange(72)+1)%72,np.arange(72),np.full(72,k_*72+1),np.full(72,k_*72+1)]
    o=mk('TIP',R*.001,np.vstack([Fq,cap,top]),mt); tips.append(o)
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
obs=[pl]+tips
# orient
bpy.context.view_layer.update()
def allv():
    A=[]
    for o in obs:
        m=np.array(o.matrix_world); v=np.array([vv.co for vv in o.data.vertices])[::3]; A.append(v@m[:3,:3].T+m[:3,3])
    return np.vstack(A)
if view=='sole':
    M=Matrix.Rotation(math.pi,4,'Y')   # upside down, studs up
else:
    # stand on the studs: pitch so heel and forefoot tips touch the same floor
    A=np.array([[t['x'],t['y'],t['z']-HT[t['k']]] for t in J['tips']])*.001
    f=A[[2,3,4,5]]; h=A[[7,8,9,10]]; a=f[f[:,2].argmin()]; b=h[h[:,2].argmin()]
    M=Matrix.Rotation(math.atan2(b[2]-a[2],a[1]-b[1]),4,'X')
for o in obs: o.matrix_world=M@o.matrix_world
bpy.context.view_layer.update(); A=allv(); z=A[:,2].min()
for o in obs: o.matrix_world=Matrix.Translation((0,0,-z))@o.matrix_world
bpy.context.view_layer.update(); A=allv(); mn,mx=A.min(0),A.max(0); C=Vector(((mn+mx)/2).tolist())
# backdrop sweep
bg=mat('BG','A7A49D',.7)
bm=bmesh.new(); W=3.0
for i in range(41):
    t=i/40; ang=t*math.pi/2; R=.6
    yy=-1.2+ (2.0 if t==0 else 0)
verts=[]
prof=[(-3,0)]+[(0.45+1.6*math.sin(q),1.6-1.6*math.cos(q)) for q in np.linspace(0,math.pi/2,32)]+[(2.05,4)]
me=bpy.data.meshes.new('sweep'); V=[];Fs=[]
for k,(d,h) in enumerate(prof):
    V+= [(-W,d,h),(W,d,h)]
    if k: Fs.append((2*k-2,2*k-1,2*k+1,2*k))
me.from_pydata(V,[],Fs); sw=bpy.data.objects.new('sweep',me); sc.collection.objects.link(sw)
cl0=cams[view][0] if 'cams' in dir() else None; sw.data.materials.append(bg); me.shade_smooth()
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs['Color'].default_value=(*hexrgb('B4B1AA'),1); w.node_tree.nodes['Background'].inputs['Strength'].default_value=.06
def area(loc,tgt,sx,sy,E,col=(1,1,1),rimonly=False,spec=1.0):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=E; l.color=col; l.specular_factor=spec
    o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc
    d=Vector(tgt)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    return o
cams={'sole':((-.42,-.34,.50),92),'q34':((.44,-.26,.12),90)}
cl,fl=cams[view]
if view=='sole':
    area(C+Vector((-.60,.15,.42)),C,.9,.6,16)            # big soft key raking across the sole
    area(C+Vector((.55,-.40,.30)),C,.6,.4,2.5,(.93,.96,1))
    area(C+Vector((.30,.70,.30)),C,.9,.08,26,(1,.97,.93))  # rim on the far edge
else:
    area(C+Vector((.15,-.65,.45)),C,.9,.6,20)            # key from the front-left of camera
    area(C+Vector((.70,.25,.15)),C,.6,.4,2.5,(.93,.96,1))
    # rim behind the silhouette. rev 2.1: no specular and hidden from glossy rays. Its mirror image in the inside of the plate, seen at
    # this low camera's grazing angle, was the black-to-white smear; it still lights the backdrop behind the silhouette.
    rim=area(C+Vector((-.45,.55,.30)),C,.9,.08,45,(1,.97,.93)); rim.data.specular_factor=0.0; rim.visible_glossy=False
cam=bpy.data.cameras.new('c'); cam.lens=fl; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=C+Vector(cl); co.rotation_euler=(C-co.location).to_track_quat('-Z','Y').to_euler()
sw.rotation_euler=(0,0,math.atan2(-cl[0],-cl[1])*-1); sw.location=(C.x,C.y,0)
# frame: fit bounding box
cam.sensor_width=36
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view as wc
for it in range(30):
    P=[wc(sc,co,Vector(p)) for p in A[::20]]; P=np.array([[p.x,p.y] for p in P]); span=max(np.ptp(P[:,0]),np.ptp(P[:,1])*1080/1920*1.0)
    f=.80/span; cam.lens*=f**.5; bpy.context.view_layer.update()
    m_=(P.min(0)+P.max(0))/2; cam.shift_x+=(m_[0]-.5)*.6; cam.shift_y+=(m_[1]-.5)*.6*1080/1920
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
print('ok',cam.lens)
