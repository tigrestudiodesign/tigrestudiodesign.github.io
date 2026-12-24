"""HILO FB-01 renders, Blender Cycles from the solved thread. Usage: python3.11 hilo_render.py VIEW [test]"""
import sys,os,math,pickle; A_=sys.argv; sys.argv=['x']; sys.path[:0]=['/home/claude/shoes/w','/home/claude/hilo']
from kit import *
from hilo_core import *
import shapely.geometry as sg, shapely
sys.argv=A_
def tubes(name,P,N,rad,h,m,sides=8,cut=None):
    P=P+N*h[:,None]; 
    if cut: P=P[:cut]; N=N[:cut]
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; B=np.cross(T,N); B/=np.linalg.norm(B,axis=1)[:,None]+1e-9; C=np.cross(B,T); an=np.arange(sides)*2*np.pi/sides; V=(P[:,None]+rad*(1.08*np.cos(an)[None,:,None]*B[:,None]+.88*np.sin(an)[None,:,None]*C[:,None])).reshape(-1,3); i,j=np.meshgrid(np.arange(len(P)-1),np.arange(sides),indexing='ij'); i=i.ravel(); j=j.ravel(); k=(j+1)%sides
    return mesh(name,V*.001,np.c_[i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j],m,180)
def heights(S,mods,rad):
    H=[]; 
    for n,q in mods:
        if n=='NET': up=np.gradient(q[:,1])>0; h=np.where(up,rad*.9,rad*2.3); h=gf(h.astype(float),2)
        else: h=np.full(len(q),rad*(1. if n=='LINK' else 3.4))
        if n!='NET' and n!='LINK': h[:4]=np.linspace(rad,h[4],4); h[-4:]=np.linspace(h[-5],rad,4)
        H.append(h)
    return np.concatenate(H)
def plastic(n,c,rough=.38,sss=.12,coat=0,bump=0):
    m=mat(n,c,rough,coat=coat,coatr=.15,sss=sss,grain='noise' if bump else None,gs=bump,scale=1500,dist=.0001); return m
def knit(n,c):
    m=mat(n,c,.9,sheen=.25,grain='noise',gs=.5,scale=1800,dist=.0002,spec=.2); return m
def sock(S,m,off=-.35,cuff=15.,m2=None):
    F=S.F; V=S.V+S.n*off; o=mesh('SOCK',V*.001,F,m,180); md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.0009; md.offset=-1
    # knitted cuff: follows the last above the thread, ends in a rolled edge
    from scipy.spatial import cKDTree
    import trimesh.proximity as tp; tm=trimesh.Trimesh(S.V0,S.F0,process=False); a=np.linspace(0,1,900,endpoint=False); X,N=S.at(a,.985); X=gf(X,9,axis=0,mode='wrap'); y=(X[:,1]-X[:,1].min())/np.ptp(X[:,1]); top=cuff*(1.0-.35*np.exp(-((y-.42)/.22)**2)); rows=[X-N*.3]; cur=X.copy()
    for t in np.linspace(0,1,16)[1:]:
        q=X+np.c_[np.zeros(len(X)),np.zeros(len(X)),top*t]; q,_,f=tp.closest_point(tm,q); q=gf(q,7,axis=0,mode='wrap'); nn=gf(tm.face_normals[f],9,axis=0,mode='wrap'); rows.append(q+nn*(.2+.9*math.sin(math.pi*min(1,t*1.1))**2))
    R_=np.stack(rows); nr=len(R_); n=len(a); i,j=np.meshgrid(np.arange(nr-1),np.arange(n),indexing='ij'); i=i.ravel(); j=j.ravel(); k=(j+1)%n; o2=mesh('SOCK_cuff',R_.reshape(-1,3)*.001,np.c_[i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],m,180); md=o2.modifiers.new('s','SOLIDIFY'); md.thickness=.0016; md.offset=0
    uv=o2.data.uv_layers.new(name='UVMap'); u_=np.stack([np.c_[a[j],i/nr],np.c_[(j+1)/n,i/nr],np.c_[(j+1)/n,(i+1)/nr],np.c_[a[j],(i+1)/nr]],1); 
    if len(o2.data.loops)==u_.size//2: uv.data.foreach_set('uv',u_.ravel())
    T_=m2.node_tree; wv=T_.nodes.new('ShaderNodeUVMap'); sx=T_.nodes.new('ShaderNodeSeparateXYZ'); mu=T_.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=2*math.pi*190; si=T_.nodes.new('ShaderNodeMath'); si.operation='SINE'; bp=T_.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.0005; L=T_.links.new; L(wv.outputs[0],sx.inputs[0]); L(sx.outputs[0],mu.inputs[0]); L(mu.outputs[0],si.inputs[0]); L(si.outputs[0],bp.inputs['Height']); L(bp.outputs[0],T_.nodes['Principled BSDF'].inputs['Normal']); o2.data.materials.clear(); o2.data.materials.append(m2)
    E=rows[-1]; E=np.vstack([E,E[:2]]); NN=np.gradient(E,axis=0); NN=np.cross(NN,[0,0,1.]); NN/=np.linalg.norm(NN,axis=1)[:,None]; tubes('SOCK_rim',E,NN,1.35,np.zeros(len(E)),m,14)
    return o
STUD=[(262,.50,1),(262,-.50,1),(236,.68,0),(236,-.70,0),(205,.72,0),(205,-.74,0),(214,-.02,2),(56,.55,1),(56,-.55,1),(24,.42,1),(24,-.42,1)]
def plate(S,mp,mt,ky=1.,kg=1.,tips=True):
    n=1200; a=np.linspace(0,1,n,endpoint=False); L=np.array([S.len_at(x) for x in a]); L=gf(L,8,mode='wrap'); b,_=S.at(a,0); y=b[:,1]/ky; med=b[:,0]>0
    lip=9+np.interp(y,[0,18,45,85,125,170,230,268,290],[9,8,3,.2,.4,.2,.6,4,7]); lip=gf(lip,14,mode='wrap'); rows=[]
    for q in np.linspace(1,0,14): X,N=S.at(a,lip*q/L); N=gf(N,5,axis=0,mode='wrap'); N/=np.linalg.norm(N,axis=1)[:,None]; rows.append(gf(X,2,axis=0,mode='wrap')+N*1.5)
    import igl; B0=rows[-1]; sp=np.c_[np.interp(B0[:,1],[10*ky,30*ky,120*ky,220*ky,262*ky],[-1,-1,2,5,2])*kg,np.clip(B0[:,1],22*ky,258*ky)]
    from mathutils.bvhtree import BVHTree; T=BVHTree.FromPolygons((S.V0).tolist(),S.F0.tolist())
    for t in np.linspace(0,1,40)[1:]:
        xy=B0[:,:2]*(1-t)+sp*t; z=np.empty(n)
        for i in range(n):
            r=T.ray_cast(Vector((xy[i,0],xy[i,1],-80)),Vector((0,0,1)),200); z[i]=r[0][2] if r[0] else np.nan
        z=np.where(np.isnan(z),np.nanmedian(z),z); w=min(1,t*5); rows.append(np.c_[xy,(z-1.5)*w+B0[:,2]*(1-w)])
    R=np.stack(rows); 
    for _ in range(3): R[14:]=gf(R[14:],2,axis=1,mode='wrap')
    nr=len(R); i,j=np.meshgrid(np.arange(nr-1),np.arange(n),indexing='ij'); i=i.ravel(); j=j.ravel(); k=(j+1)%n; F=np.c_[i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j]
    V=R.reshape(-1,3); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,3]]-V[F[:,0]]); VN=np.zeros_like(V); [np.add.at(VN,F[:,c],fn) for c in range(4)]; VN/=np.linalg.norm(VN,axis=1)[:,None]+1e-9; cen=V.mean(0)+[0,0,30]; sgn=np.sign(((V-cen)*VN).sum(1).mean()); VN*=sgn; VN=VN.reshape(nr,n,3); VN[14:]=[0,0,-1]; VN=gf(VN,1.5,axis=0,mode='nearest').reshape(-1,3); VN/=np.linalg.norm(VN,axis=1)[:,None]
    # ribs: a spine that forks to the studs
    K=np.array([kg,ky]); hw=lambda y_: (b[med][np.argmin(abs(b[med][:,1]-y_*ky)),0],b[~med][np.argmin(abs(b[~med][:,1]-y_*ky)),0])
    pos=[]
    for sy,fx,kind in STUD: xm,xl=hw(sy); c=(xm+xl)/2; pos.append((c+fx*(xm-xl)/2,sy*ky,kind))
    ln=[sg.LineString([(-1*kg,22*ky),(0,56*ky),(1*kg,110*ky),(3*kg,160*ky)])]+[sg.LineString([(3*kg,160*ky),((3*kg+p[0])/2+0,(160*ky+p[1])/2+6),p[:2]]) for p in pos[:7]]+[sg.LineString([(0,56*ky),p[:2]]) for p in pos[7:9]]+[sg.LineString([(-1*kg,30*ky),p[:2]]) for p in pos[9:]]
    U=shapely.union_all(ln); d=shapely.distance(U,shapely.points(V[:,:2])); rib=2.6*np.exp(-(d/3.4)**4)+0; edge=np.repeat(np.r_[np.linspace(0,1,14),np.ones(nr-14)],n); th=np.where(np.arange(len(V))<14*n,.7+1.1*edge,1.8+rib*np.clip((np.arange(len(V))//n-13)/6,0,1)); O=V+VN*th[:,None]
    VV=np.vstack([V,O]); m0=len(V); FF=np.vstack([F,F[:,::-1]+m0]); rim=np.arange(n); FF=np.vstack([FF,np.c_[rim,rim+m0,(rim+1)%n+m0,(rim+1)%n]]); o=mesh('PLATE',VV*.001,FF,mp,50)
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    T2=BVHTree.FromPolygons(O.tolist(),F.tolist())
    for q,(x,y_,kind) in enumerate(pos):
        r=T2.ray_cast(Vector((x,y_,-80)),Vector((0,0,1)),200); z0=r[0][2]+1.5; H={0:10.5,1:11.5,2:7.5}[kind]; a0,b0={0:(7.6,5.0),1:(6.6,5.2),2:(5.2,5.2)}[kind]; yaw={0:math.radians(18)*np.sign(x),1:math.radians(-12)*np.sign(x),2:0}[kind]; an=np.linspace(0,2*np.pi,72,endpoint=False); e=.78; cx=np.sign(np.cos(an))*np.abs(np.cos(an))**e; sy_=np.sign(np.sin(an))*np.abs(np.sin(an))**e
        def ring(s,z,fl=0): X=np.c_[b0*s*sy_+0,(a0*s)*cx]; c,s_=math.cos(yaw),math.sin(yaw); return np.c_[x+X[:,0]*c-X[:,1]*s_,y_+X[:,0]*s_+X[:,1]*c,np.full(72,z)]
        prof=[(1.55,z0+BUP),(1.5,z0+.5),(1.34,z0-1.2),(1.12,z0-2.8),(1.02,z0-4.),(1.0,z0-4.6)]; tip=[(1.0,z0-4.6),(.84,z0-H+1.6)]+[(.84-.22*(1-math.cos(t)),z0-H+1.6-1.6*math.sin(t)) for t in np.linspace(0,math.pi/2,7)[1:]]
        for nm,pr,mm in(('BASE',prof,mp),('TIP',tip,mt)):
            R_=np.vstack([ring(*p) for p in pr]+[np.array([[x,y_,pr[-1][1]]])]); k_=len(pr); i,j=np.meshgrid(np.arange(k_-1),np.arange(72),indexing='ij'); i=i.ravel(); j=j.ravel(); F_=np.c_[i*72+j,(i+1)*72+j,(i+1)*72+(j+1)%72,i*72+(j+1)%72]; cap=np.c_[(k_-1)*72+np.arange(72),np.full(72,k_*72),np.full(72,k_*72),(k_-1)*72+(np.arange(72)+1)%72]; o=mesh(f'STUD_{nm}{q}',R_*.001,F_,mm,60)
            if nm=='TIP': mesh(f'STUD_TOP{q}',np.vstack([R_[:72],[[x,y_,pr[0][1]]]])*.001,np.c_[np.arange(72),np.full(72,72),(np.arange(72)+1)%72],mm,60)
            if nm=='TIP': c_=mesh(f'STUD_CAP{q}',R_*.001,np.c_[(k_-1)*72+np.arange(72),(k_-1)*72+(np.arange(72)+1)%72,np.full(72,k_*72)],mm,60)
BUP=7.
CWH={'signal':dict(t='FF5510',s='1D1E22',p='1F2024',c='F1EDE4',bg='B9B6AF'),'papel':dict(t='F1EDE3',s='FF5510',p='E9E5DB',c='FF5510',bg='7E838A'),'noche':dict(t='30333A',s='FF5510',p='17181B',c='FF5510',bg='4B4E55')}
def wv_(o): m=np.array(o.matrix_world); V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',V); return V.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def boot(cw,size=9.,parts=('sock','thread','plate'),cut=None):
    c=CWH[cw]; S=shell(size); mods,_=build(S); ky,kg=grade(size); P,N,M=lay(S,mods); obs0=set(bpy.data.objects)
    if 'sock' in parts: sock(S,knit('SK',c['s']),m2=knit('SK2',c['s']))
    if 'thread' in parts: tubes('THREAD',P,N,.56,heights(S,mods,.56)-.2,plastic('TH',c['t'],.36,.18),cut=cut)
    if 'plate' in parts: plate(S,plastic('PL',c['p'],.40,.05,coat=.08,bump=.12),plastic('TP',c['c'],.35,.1),ky,kg)
    return S,mods,[o for o in bpy.data.objects if o not in obs0]
from mathutils import Matrix
def rest(obs):
    """pitch the boot until the heel and forefoot studs stand on the same floor"""
    bpy.context.view_layer.update(); t=lambda s: np.vstack([wv_(o) for o in obs if o.name.startswith('STUD_TIP') and s(int(''.join(ch for ch in o.name.split('.')[0][8:] if ch.isdigit())))]); f=t(lambda i:2<=i<=5); h=t(lambda i:i>=7); a=f[f[:,2].argmin()]; b=h[h[:,2].argmin()]; ang=math.atan2(b[2]-a[2],a[1]-b[1]); M=Matrix.Rotation(ang,4,'X')
    for o in obs: o.matrix_world=M@o.matrix_world
    bpy.context.view_layer.update(); z=min(wv_(o)[:,2].min() for o in obs if o.name.startswith('STUD'))
    for o in obs: o.matrix_world=Matrix.Translation((0,0,-z))@o.matrix_world
    bpy.context.view_layer.update()
def studio(bg,l,t,C,dk=False,k=1.):
    a=math.atan2(t[1]-l[1],t[0]-l[0]); sweep(mat('BG',bg,.5),a,z=0,depth=1.15,R=1.0); world(bg,.07 if not dk else .13); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); u=lambda z: Vector((0,0,z)); C=Vector(C); k*=1.3 if dk else 1
    area(C+s*.80-d*.30+u(.62),C,.34,.46,12*k); area(C-s*.95+d*.10+u(.42),C,.16,1.1,7.5*k,(.93,.96,1)); area(C+d*.72+u(.72),C+u(.02),1.3,.16,15*k,(1,.97,.93)); area(C-d*.95-s*.25+u(.10),C,.9,.22,1.5*k); area(C+d*1.5+u(1.5),C+d*2.2+u(.45),1.6,.5,10*k)
VW={'hero':((-.74,.58,.25),(.003,.142,.050),84,None),'strike':((.30,.56,.30),(.022,.190,.045),84,9),'heel':((-.52,-.24,.17),(-.010,.060,.045),84,9),'sole':((0,0,0),(0,0,0),80,None),'side':((-1.,.143,.09),(0,.143,.045),92,None)}
def main(v,test):
    reset(); out=f'/home/claude/hilo/{"t" if test else "r"}/{v}.png'; os.makedirs(os.path.dirname(out),exist_ok=True); W,H=1920,1080
    if v.split('_')[0] in VW:
        b,_,cw=v.partition('_'); cw=cw or 'signal'; S,mods,o=boot(cw); l,t,f,fs=VW[b]
        if b=='sole':
            bpy.context.view_layer.update(); M=Matrix.Rotation(math.radians(98),4,'Y')
            for x in o: x.matrix_world=M@x.matrix_world
            bpy.context.view_layer.update(); A=np.vstack([wv_(x)[::10] for x in o]); z=A[:,2].min(); 
            for x in o: x.matrix_world=Matrix.Translation((0,0,-z))@x.matrix_world
            A[:,2]-=z; m_=(A.min(0)+A.max(0))/2; l=tuple(m_+[-.95,.12,.24]); t=tuple(m_)
        else: rest(o)
        studio(CWH[cw]['bg'],l,t,(.003,.142,.05),cw=='noche'); cam(l,t,f,fs,t)
    elif v=='pair':
        S,_,a=boot('papel'); rest(a)
        for x in a: x.matrix_world=Matrix.Translation((.150,-.045,0))@Matrix.Rotation(math.radians(-15),4,'Z')@x.matrix_world
        S,_,b=boot('signal'); rest(b); l,t=(-.80,.80,.32),(.034,.148,.040); studio('8F9297',l,t,(.03,.13,.05)); cam(l,t,90,None,t)
    elif v=='sizes':
        L_=[]; 
        for k,z in enumerate((6,8,10,13)):
            S,_,a=boot('signal' if k%2==0 else 'papel',z); rest(a); L_.append(a)
            for x in a: x.matrix_world=Matrix.Translation((.205-.137*k,-.04+.0*k,0))@x.matrix_world
        l,t=(-.62,1.02,.72),(-.005,.095,.02); studio('8F9297',l,t,(0,.12,.05),k=1.5); cam(l,t,66,None,t)
    elif v=='explode':
        globals()['BUP']=1.0; S,_,a=boot('signal'); Dz=lambda n: .098 if n.startswith('THREAD') else .0 if n.startswith('SOCK') else -.052 if n.startswith(('PLATE','STUD_BASE')) else -.080
        for x in a: x.matrix_world=Matrix.Translation((0,0,Dz(x.name)+.135))@x.matrix_world
        l,t=(-1.05,.72,.42),(0,.142,.165); studio('A9A7A2',l,t,(0,.14,.16),k=1.25); cam(l,t,72,None,t)
        from bpy_extras.object_utils import world_to_camera_view as wc; import json; bpy.context.view_layer.update(); o_={}
        for n,p in {'1':(-.032,.10,.045+.098+.135),'2':(-.030,.05,.040+.135),'3':(-.036,.19,.004-.052+.135),'4':(-.03,.205,-.012-.080+.135)}.items(): q=wc(bpy.context.scene,bpy.context.scene.camera,Vector(p)); o_[n]=[round(q.x*100,1),round(100-q.y*100,1)]
        json.dump(o_,open('/home/claude/hilo/out/explode.json','w'))
    elif v=='robot':
        d=pickle.load(open('/home/claude/hilo/out/s9.pkl','rb')); P,N,M,Pg,A,Mg=(d[k] for k in('P','N','M','Pg','A','Mg')); w=np.where((Mg=='STRIKE')&(A[:,2]>.80)&(Pg[:,1]>195))[0]; i=int(w[int(len(w)*.62)]); q=Pg[i].astype(float); ax=A[i].astype(float); ax/=np.linalg.norm(ax); cut=int(np.argmin(np.linalg.norm(P-Pg[i],axis=1)+1e3*(M!='STRIKE')))
        S,mods,a=boot('signal',parts=('thread',),cut=cut); lm=plastic('LAST','B9BBBD',.34,0); mesh('LAST',(S.V0-0*S.V0)*.001,S.F0,lm,180); st=mat('ST','9DA1A6',.28,1); dk=mat('DK','232428',.45); br=mat('BR','C9A25A',.3,1); og=mat('OG','FF5510',.4)
        cyl('POST',(0,.062,.215),.014,.17,st,.001); cyl('FLG',(0,.062,.140),.026,.010,st,.002); cyl('FLG2',(0,.062,.292),.036,.016,dk,.003)
        def part(name,h0,h1,r0,r1,m):
            bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=r0*.001,radius2=r1*.001,depth=(h1-h0)*.001,location=Vector((q+ax*(h0+h1)/2))*.001,rotation=Vector(ax).to_track_quat('Z','Y').to_euler()); o=bpy.context.object; o.name=name; o.data.materials.append(m); bv=o.modifiers.new('b','BEVEL'); bv.width=.0008; bv.segments=4; bv.limit_method='ANGLE'; bpy.ops.object.shade_smooth(); o.modifiers.new('w','WEIGHTED_NORMAL'); return o
        part('TIP',8,20,1.4,4.5,br); part('NUT',20,27,8,8,br); part('HEAT',27,46,17,17,dk); 
        for k in range(7): part(f'FIN{k}',49+k*5,51.5+k*5,17,17,st)
        part('CORE',46,86,7,7,st); part('BODY',86,150,22,22,dk); part('RING',104,109,22.6,22.6,og); part('ARM',150,330,30,34,plastic('AR','E9E5DB',.4,.05)); 
        z=np.linspace(0,1,12)[:,None]; line=q+ax*(9*z); nn=np.cross(ax,[0,0,1.]); nn/=np.linalg.norm(nn); tubes('DROP',line,np.tile(nn,(12,1)),.56,np.zeros(12),bpy.data.materials['TH'])
        bpy.context.view_layer.update()
        for o in list(bpy.data.objects):
            if o.type=='MESH': o.matrix_world=Matrix.Translation((0,0,.07))@o.matrix_world
        l,t=(-.86,.46,.25),(-.004,.160,.150); studio('4F5359',l,t,(0,.14,.12),True,k=1.25); cam(l,t,80,14,Vector(q)*.001+Vector((0,0,.07)))
    render(out,test,W,H,spp=36,nt=.05,exp=-.04)
if __name__=='__main__': main(sys.argv[1],len(sys.argv)>2)
