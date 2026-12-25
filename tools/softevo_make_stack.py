"""SOFT SYSTEMS EVO · MAKE (transparent film + shadow catcher; composite with tools/softevo_make_comp.py): the E9 print-ready armrest (soft-systems/evo/files/SS03-A_EVO_E9_ARMREST_STL.zip, unzipped)
cut into horizontal print bands and lifted apart on one vertical axis, bed plate at the bottom. Blender Cycles.
Every strut is rebuilt from the STL's own 8-sided tubes (same axis, same radius) and clipped at the band planes;
cut faces get a flat ink section colour. Node balls keep their STL centre and radius; balls cut by a band plane and strut pieces under SMIN mm at a cut are left out.
Env: SSTL (stl path) SOUT (png) SW SH SSPP SGAP (mm between bands) SCUTS (comma z mm).  python3.11 tools/softevo_make_stack.py"""
import bpy, math, os, numpy as np
from mathutils import Vector
STL=os.environ.get('SSTL','/tmp/se/SS03-A_EVO_E9_ARMREST.stl'); OUT=os.environ.get('SOUT','/tmp/se/stack.png')
W=int(os.environ.get('SW',1600)); H=int(os.environ.get('SH',1000)); SPP=int(os.environ.get('SSPP',24))
GAP=float(os.environ.get('SGAP',20)); CUTS=[float(c) for c in os.environ.get('SCUTS','7.5,15,22.5').split(',')]
d=open(STL,'rb').read(); n=int(np.frombuffer(d[80:84],np.uint32)[0])
a=np.frombuffer(d[84:84+n*50],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))
V=a['v'].reshape(-1,3).astype(float); q=np.round(V*1e4).astype(np.int64)
u,inv=np.unique(q,axis=0,return_inverse=True); U=u/1e4; F=inv.ravel().reshape(-1,3)
# STL layout (E9 06.1 BAKE): 4,496 tubes x 32 triangles, then node balls x 80, then the bed plate (348).
NT=4496; tubes=F[:NT*32].reshape(NT,32,3); rest=F[NT*32:]
import scipy.sparse as sp, scipy.sparse.csgraph as cg
e=np.r_[rest[:,[0,1]],rest[:,[1,2]]]; G=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(U),len(U)))
_,lab=cg.connected_components(G,directed=False); fl=lab[rest[:,0]]
groups={}
for i_,l in enumerate(fl): groups.setdefault(l,[]).append(i_)
balls=[];plate=None
for l,ix in groups.items():
    if len(ix)==80: balls.append(rest[ix])
    elif len(ix)>200: plate=rest[ix]
print('tubes',NT,'balls',len(balls),'plate tris',0 if plate is None else len(plate),flush=True)
edges=[-10]+CUTS+[1e9]; NB=len(edges)-1
SEG=8
MINCUT=float(os.environ.get('SMIN',2.0))   # mm: clipped strut pieces shorter than this are left out
def tube_geom(A,B,r,verts,faces,capf):
    ax=B-A; L=np.linalg.norm(ax); 
    if L<1e-6: return
    w=ax/L; t=np.cross(w,[0,0,1.0]) if abs(w[2])<.95 else np.cross(w,[1.0,0,0]); t/=np.linalg.norm(t); s=np.cross(w,t)
    b=len(verts)
    for P in (A,B):
        for k in range(SEG):
            ang=2*math.pi*(k+.5)/SEG; verts.append(P+r*(math.cos(ang)*t+math.sin(ang)*s))
    verts.append(A); verts.append(B); ca=b+2*SEG; cb=ca+1
    for k in range(SEG):
        k2=(k+1)%SEG; faces.append((b+k,b+k2,b+SEG+k2,b+SEG+k)); capf.append(False)
    return b,ca,cb
bands=[dict(v=[],f=[],cut=[]) for _ in range(NB)]
cnt=np.zeros(NB,int)
ends=[[] for _ in range(NB)]
for T in tubes:
    vid,c=np.unique(T,return_counts=True); cen=U[vid[c==8]]
    if len(cen)!=2: continue
    A,B=cen; ring=U[vid[c!=8]]; w=(B-A)/np.linalg.norm(B-A)
    rr=ring-A; r=float(np.mean(np.linalg.norm(rr-np.outer(rr@w,w),axis=1)))
    for k in range(NB):
        z0,z1=edges[k],edges[k+1]
        lo,hi=sorted((A[2],B[2]))
        if hi<=z0 or lo>=z1: continue
        if abs(B[2]-A[2])<1e-6:
            if not(z0<=A[2]<z1): continue
            P,Q,cutP,cutQ=A,B,False,False
        else:
            def at(z): return A+(B-A)*((z-A[2])/(B[2]-A[2]))
            P,Q=(A,B) if A[2]<B[2] else (B,A); cutP=cutQ=False
            if P[2]<z0: P=at(z0); cutP=True
            if Q[2]>z1: Q=at(z1); cutQ=True
        if (cutP or cutQ) and np.linalg.norm(np.array(Q)-np.array(P))<MINCUT: continue   # slivers at a cut plane left out
        bd=bands[k]; vv,ff,cc=bd['v'],bd['f'],bd['cut']
        res=tube_geom(np.array(P),np.array(Q),r,vv,ff,cc)
        if not res: continue
        b,ca,cb=res
        for k2 in range(SEG):
            k3=(k2+1)%SEG
            ff.append((ca,b+k3,b+k2)); cc.append(cutP)
            ff.append((cb,b+SEG+k2,b+SEG+k3)); cc.append(cutQ)
        cnt[k]+=1; ends[k]+= [tuple(A),tuple(B)]
print('struts per band',cnt.tolist(),flush=True)
ballsets=[[] for _ in range(NB)]
for blk in balls:
    p=U[np.unique(blk)]; c=p.mean(0); r=float(np.linalg.norm(p-c,axis=1).mean())
    for k in range(NB):
        if edges[k]<=c[2]<edges[k+1] and c[2]-r>=edges[k] and c[2]+r<=edges[k+1]: ballsets[k].append((c,r)) if (len(ends[k]) and np.min(np.linalg.norm(np.array(ends[k])-c,axis=1))<1.5*r+0.05) else None   # orphan balls (no kept strut) left out   # balls cut by a band plane left out
# ---- Blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def pmat(name,hexc,rough,sss=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(hexc); b.inputs['Roughness'].default_value=rough
    if sss:
        try: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.002,.0008,.0005)
        except Exception: pass
    return m
TPU=pmat('TPU',os.environ.get('SCOL','F2541C'),.5,.06); CUT=pmat('CUT','1B1C1F',.8)
S=.001
def mk(name,verts,faces,mats,mi=None,smooth=True,dz=0):
    me=bpy.data.meshes.new(name); me.from_pydata([(x*S,y*S,(z+dz)*S) for x,y,z in verts],[],faces); me.update()
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',mi)
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def sphere(c,r,dz,col):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=r*S,location=(c[0]*S,c[1]*S,(c[2]+dz)*S))
    o=bpy.context.object; o.data.materials.append(TPU); bpy.ops.object.shade_smooth(); return o
off=[GAP*(k+1) for k in range(NB)]
for k,bd in enumerate(bands):
    if not bd['f']: continue
    # smooth sides, flat caps
    o=mk(f'band{k}',bd['v'],bd['f'],[TPU,CUT],[1 if c else 0 for c in bd['cut']],True,off[k])
    sm=[not (len(f)==3) for f in bd['f']]; o.data.polygons.foreach_set('use_smooth',sm)
    # join balls via a single mesh for speed
    bv=[];bf=[]
    for c,r in ballsets[k]:
        base=len(bv); NS,NR=12,7
        for i_ in range(NR+1):
            th=math.pi*i_/NR
            for j in range(NS):
                ph=2*math.pi*j/NS; bv.append((c[0]+r*math.sin(th)*math.cos(ph),c[1]+r*math.sin(th)*math.sin(ph),c[2]+r*math.cos(th)))
        for i_ in range(NR):
            for j in range(NS):
                j2=(j+1)%NS; bf.append((base+i_*NS+j,base+i_*NS+j2,base+(i_+1)*NS+j2,base+(i_+1)*NS+j))
    if bv: mk(f'balls{k}',bv,bf,[TPU],None,True,off[k])
if plate is not None:
    pv=np.unique(plate); mp={v:i for i,v in enumerate(pv)}
    po=mk('plate',[tuple(U[v]) for v in pv],[tuple(mp[v] for v in f) for f in plate],[TPU],None,False,0)
# bounds
xs=U[:,0]; ys=U[:,1]
C=Vector(((xs.min()+xs.max())/2*S,(ys.min()+ys.max())/2*S,(29+off[-1])/2*S))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.view_settings.view_transform='Standard'
BG=os.environ.get('SBG','D9D6D0')
bpy.ops.mesh.primitive_plane_add(size=8,location=(C.x,C.y,-0.0009)); fl=bpy.context.object
fm=pmat('floor',BG,.7); fl.data.materials.append(fm); fl.is_shadow_catcher=True; sc.render.film_transparent=True
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=wd.node_tree.nodes['Background']; bg.inputs[0].default_value=lin(BG); bg.inputs[1].default_value=float(os.environ.get('SWORLD',.22))
def area(loc,tgt,size,power,col=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object; L.data.size=size; L.data.energy=power; L.data.color=col
    L.rotation_euler=(tgt-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return L
k=float(os.environ.get('SK',1))
area(C+Vector((-0.34,-0.26,0.42)),C,0.40,13*k)             # key, side-top
area(C+Vector((0.40,-0.22,0.10)),C,0.50,1.3*k,(.92,.96,1))  # weak fill
area(C+Vector((0.06,0.34,0.24)),C,0.22,6*k,(1,.97,.92))     # rim from behind
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=float(os.environ.get('SLENS',60))
R=float(os.environ.get('SR',0.60)); el=math.radians(float(os.environ.get('SEL',26))); az=math.radians(float(os.environ.get('SAZ',-60)))
p=C+Vector((R*math.cos(el)*math.cos(az),R*math.cos(el)*math.sin(az),R*math.sin(el)))
cam.location=p; cam.rotation_euler=(C+Vector((0,0,float(os.environ.get('STZ',0))))-p).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print('done',OUT,flush=True)
