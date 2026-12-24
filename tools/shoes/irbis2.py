"""IRBIS TR-01, resolved: cupsole with stitched foxing, carved wave sidewall and a separate rubber outsole; flat laces; padded tongue with the T label."""
import sys; sys.path.insert(0,'/home/claude/shoes/sc')
_a=sys.argv; sys.argv=['x']
from kit import *
import irbis as I
from irbis import CW
sys.argv=_a
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d as gf
CW['snow'].update(out='34373C',cav='E9E6DF',ac='FF5A1F',st='FF5A1F',bg='D5D3CE'); CW['night'].update(out='25272B',cav='1E1F23',ac='FF5A1F',st='FF5A1F',bg='4B4E55'); CW['ember'].update(out='3A2621',cav='D9481A',ac='F0E7D8',st='D9481A',bg='D9CBBD')
def wverts(o): n=len(o.data.vertices); P=np.empty(n*3,np.float32); o.data.vertices.foreach_get('co',P); M=np.array(o.matrix_world); return P.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def bvh(names):
    V=[];F=[];k=0
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith(names):
            v=wverts(o); f=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',f); V.append(v); F.append(f.reshape(-1,3)+k); k+=len(v)
    return BVHTree.FromPolygons(np.vstack(V).tolist(),np.vstack(F).tolist())
def sst(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def sole(c,T):
    d=np.load('/home/claude/shoes/x/feather.npz'); P=d['P'];no=d['no'];n=len(P); y=P[:,1]; zb=P[:,2]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    wrap=np.interp(y,[0,50,120,200,255,287],[12,10,8.5,9,11.5,14]); zt=gf(zb+wrap,40,mode='wrap')
    gy=ground(zb,y); zg=gy(y); LD=5.0; arch=np.exp(-((y-112)/24)**4)
    zbs=zg+LD+1.6*arch                                                       # underside between the lugs
    zs=gf(zbs+np.interp(y,[0,18,55,110,200,245,270,287],[13,10,4.2,3.6,3.8,5.5,10,14]),30,mode='wrap'); zs=np.minimum(zs,zt-6.5)
    # clearance to the upper at three heights
    def surf(z):
        o=np.zeros(n)
        for i in range(0,n,4):
            p=Vector((*(P[i,:2]+no[i]*25),z[i]))*.001; h=T.ray_cast(p,Vector((*(-no[i]),0)),.05); o[i:i+4]=25-h[3]*1000 if h[0] else np.nan
        o[np.isnan(o)]=np.nanmedian(o); return gf(o,26,mode='wrap')
    qs=[0,.25,.5,.75,1.]; SF=np.array([surf(zt-q*(wrap+.0)) for q in qs]); SF[-1]=np.maximum(SF[-1],.6); SF[1:]=np.maximum(SF[1:],SF[:1]); SF=np.maximum(SF,np.r_[SF[1:]-1.2,SF[-1:]]); st=SF[0]
    R=[]; top=zt; H=zt-zs; 
    # midsole wall, from the inside of the lip outward and down to the split
    for q in np.linspace(math.pi,0,14)[:-1]: R.append((st+.2+1.15+1.15*np.cos(q)*1.0,zt+1.15*np.sin(q)-1.15))
    R.insert(0,(st-1.5,zt-4)); lvl=np.linspace(0,1,150)
    for u in lvl:
        z=zt-1.15-(H-1.15)*u; h=zt-z      # h = mm below the lip
        a=np.clip((zt-z)/(wrap+.01),0,1); x_=a*4; k_=np.minimum(x_.astype(int),3); fr=x_-k_; ii=np.arange(n); base=SF[k_,ii]*(1-fr)+SF[k_+1,ii]*fr+.35
        w=2.5+2.0*u**1.2-.9*np.sin(np.pi*u)*sst(H,14,24)
        g=-.75*np.exp(-((h-4.4)/.62)**2)                         # stitch channel
        g+=-.55*np.exp(-((h-7.4)/.40)**2)*sst(H,11,14)            # foxing line
        d0=h-8.6; d1=(z-zs)-1.6; f=sst(d0,0,2.2)*sst(d1,0,2.2)
        ph=h/3.3+.62*np.sin(2*np.pi*s/118+.8)+.30*np.sin(2*np.pi*s/49)+.1*np.sin(2*np.pi*s/23)
        g+=.62*f*(np.abs(np.sin(np.pi*ph))**.8*2-1.25)
        R.append((base+w+g,z))
    e=R[-1][0]
    for q in np.linspace(0,math.pi/2,6)[1:]: R.append((e-.7*np.sin(q),zs+.0-.45*np.sin(q)*0-.35*(1-np.cos(q))))
    R.append((e-3,zs-.4)); mid=np.stack([np.c_[P[:,:2]+no*r[:,None],z] for r,z in R])
    # rubber cup under the lugs: toe bumper and heel clip rise up the wall
    O=[(e-3,zs-.5),(e-.8,zs-.5)]
    for q in np.linspace(0,math.pi/2,6): O.append((e-.4+1.2*np.sin(q),zs-.5-.8*(1-np.cos(q))))
    ho=zs-1.3-zbs; hi=sst(ho,5,9)
    for u in np.linspace(0,1,40)[1:]:
        z=zs-1.3-(ho-1.2)*u; O.append((e+.8+.3*np.sin(np.pi*u)-1.0*u*u-.8*hi*(np.abs(np.sin(np.pi*(z-zbs)/3.2))**6),z))
    e2=O[-1][0]
    for q in np.linspace(0,math.pi/2,7)[1:]: O.append((e2-1.2*(1-np.cos(q)),zbs+1.2-1.2*np.sin(q)))
    out=np.stack([np.c_[P[:,:2]+no*r[:,None],z] for r,z in O])
    def rings(name,Q,m,cap):
        k=len(Q); V=Q.reshape(-1,3)*.001; i,j=np.meshgrid(np.arange(k-1),np.arange(n),indexing='ij'); i=i.ravel();j=j.ravel(); jj=(j+1)%n; F=np.c_[i*n+j,i*n+jj,(i+1)*n+jj,(i+1)*n+j]; o=mesh(name,V,F,m,48)
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data)
        if cap: under(bm,Q[-1])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
    rings('SOLE_mid',mid,mat('SOm',c['sole'],rough=.52,sss=.1,grain='noise',gs=.16,scale=2600,dist=.0001),False)
    rings('SOLE_out',out,mat('SOo',c['out'],rough=.42,sss=.04,grain='noise',gs=.2,scale=1800,dist=.0001),True)
    lid('SOLE_out_lid',out[1]+np.array([0,0,.05]),bpy.data.materials['SOo'])
    lugs(c,P,no,s,e+.6,zs,zbs,gy)
    # stitches in the channel
    k=min(range(len(R)),key=lambda k:abs(np.median(zt-R[k][1])-4.4)); C=mid[k].copy(); C[:,:2]+=no*.28; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([C,C[:1]]),axis=0),axis=1))]; cc=np.vstack([C,C[:1]]); N=int(L[-1]/4.3); V=[];F=[];b=0
    A=np.linspace(0,2*np.pi,8,endpoint=False)
    for q in range(N):
        t=(q+.5)*L[-1]/N+np.linspace(-1.55,1.55,9); pp=np.c_[[np.interp(t%L[-1],L,cc[:,x]) for x in range(3)]].T; tg=np.gradient(pp,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); up=np.array([0,0,1.]); o_=np.cross(tg,up); o_/=np.linalg.norm(o_,axis=1,keepdims=True)
        rr=.44*np.sqrt(np.clip(1-(np.linspace(-1,1,9)*.97)**4,0,1))
        sg=np.sign((o_*np.c_[[np.interp(t%L[-1],L,np.r_[no[:,x],no[0,x]]) for x in range(2)]+[np.zeros(9)]].T).sum(1))[:,None]; o_=o_*sg
        pp=pp-o_*(.35*(np.linspace(-1,1,9)[:,None]**4))
        V.append((pp[:,None]+rr[:,None,None]*(np.cos(A)[None,:,None]*o_[:,None]+np.sin(A)[None,:,None]*up)).reshape(-1,3)); i,j=np.meshgrid(np.arange(8),np.arange(8),indexing='ij'); i=i.ravel();j=j.ravel(); F.append(b+np.c_[i*8+j,(i+1)*8+j,(i+1)*8+(j+1)%8,i*8+(j+1)%8]); b+=72
    mesh('SOLE_stitch',np.vstack(V)*.001,np.vstack(F),mat('STc',c['st'],.7,sheen=.3),180)
def ground(zb,y):
    g=np.arange(-6,300,2.); z0=np.interp(g,[0,14,40,120,200,250,287.5],[2.6,.6,0,0,.4,3.2,11.5]); th=np.interp(g,[0,60,170,240,287.5],[27,25,17,16,15]); lo=np.array([zb[np.abs(y-np.clip(q,4,286))<3].min() for q in g]); z=gf(np.minimum(z0,lo-th),7); return lambda q: np.interp(q,g,z)
def lid(name,R,m):
    # closed top of the rubber cup, seen only when the sole is taken apart
    import bmesh; o=mesh(name,R*.001,np.array([[0,1,2]]),m,60); bm=bmesh.new(); [bm.verts.new(tuple(v*.001)) for v in R]; under(bm,R); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
def under(bm,R):
    # strips across the foot so the underside follows the rocker
    bm.verts.ensure_lookup_table(); n=len(R); N0=len(bm.verts)-n; a=int(np.argmin(R[:,1])); b=int(np.argmax(R[:,1])); A=[(a+k)%n for k in range((b-a)%n+1)]; B=[(a-k)%n for k in range((a-b)%n+1)]
    i=j=0
    while i<len(A)-1 or j<len(B)-1:
        if j>=len(B)-1 or (i<len(A)-1 and R[A[i+1],1]<=R[B[j+1],1]): f=(A[i],A[i+1],B[j]); i+=1
        else: f=(A[i],B[j+1],B[j]); j+=1
        if len(set(f))==3:
            try: bm.faces.new([bm.verts[N0+q] for q in f])
            except ValueError: pass
def lugs(c,P,no,s,off,zs,zbs,gy):
    import shapely.geometry as sg, shapely.ops as so
    from shapely import affinity as af
    n=len(P); E=P[:,:2]+no*off[:,None]; L=s[-1]; fw=np.sign(np.gradient(P[:,1])); W={k:gf(v,20,mode='wrap') for k,v in dict(x=E[:,0],y=E[:,1],a=no[:,0],b=no[:,1]).items()}
    at=lambda k,q: np.interp(q%L,s,W[k]); poly=sg.Polygon(E).buffer(0); base=lambda y: gy(y)+5.0+1.6*np.exp(-((y-112)/24)**4)
    def body(q,up,mm,tip=None,name='LUG',dr=.95):
        # one lug: polygon outline, drafted 10 deg, broken edge at the tread face
        q=q.buffer(-.9,join_style=1).buffer(.9,quad_segs=8); 
        if q.is_empty or q.geom_type!='Polygon' or q.area<14: return
        r=q.exterior; M=max(48,int(r.length/.45)); X=np.array([r.interpolate(k/M,normalized=True).coords[0] for k in range(M)]); tg=np.roll(X,-1,0)-np.roll(X,1,0); tg/=np.linalg.norm(tg,axis=1)[:,None]; nn=np.c_[tg[:,1],-tg[:,0]]
        if not r.is_ccw: nn=-nn
        lo=gy(X[:,1])+(tip or 0); hi=up(X); R=[]
        for k,(ins,f,d) in enumerate([(2.2,1,.0),(.9,1,-.25),(.25,1,-1.0),(0,1,-2.0),(-dr*.5,.5,0),(-dr,0,1.1),(-dr-.15,0,.5),(-dr-.55,0,.12),(-dr-1.1,0,0)]):
            z=hi+d if f==1 else (lo*.5+hi*.5 if f==.5 else lo+d); R.append(np.c_[X+nn*(-ins if k<3 else ins)[...,None] if False else X+nn*(ins if k>3 else -ins),z])
        Q=np.stack(R); k=len(Q); i,j=np.meshgrid(np.arange(k-1),np.arange(M),indexing='ij'); i=i.ravel();j=j.ravel(); F=np.c_[i*M+j,i*M+(j+1)%M,(i+1)*M+(j+1)%M,(i+1)*M+j]
        o=mesh(name,Q.reshape(-1,3)*.001,F,mm,35); import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); f1=bm.faces.new([bm.verts[(k-1)*M+x] for x in range(M)]); f2=bm.faces.new([bm.verts[x] for x in range(M)]); bmesh.ops.triangulate(bm,faces=[f1,f2]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=math.radians(35)); return o
    rb=mat('LG',c['out'],rough=.5,grain='noise',gs=.25,scale=1500,dist=.0001); ac=mat('LA',c['ac'],rough=.5,grain='noise',gs=.2,scale=1500,dist=.0001)
    K=int(round(L/21.5)); used=[]
    for q in range(K):
        s0=(q+.5)*L/K; y0=at('y',s0); f=np.interp(s0,s,fw); arch=np.exp(-((y0-112)/22)**4); dirn=(1 if y0>112 else -1)*f; sk=5.2*dirn*(1 if 22<y0<268 else 0); dp=17-7*arch; wd=8.3
        pr=[(-wd,-2.4),(-1.5,-2.5),(-1.0,.4),(1.0,.4),(1.5,-2.5),(wd,-2.4),(wd+sk*.35,dp*.45),(wd*.62+sk,dp*.86),(sk*1.25,dp),(-wd*.62+sk,dp*.86),(-wd+sk*.35,dp*.45)]
        d=[]
        for (a0,b0),(a1,b1) in zip(pr,pr[1:]+pr[:1]):
            for u in np.linspace(0,1,8)[:-1]: a=a0+(a1-a0)*u; b=b0+(b1-b0)*u; tight=max(.55,1-b/60); w=s0+a*tight; d.append((at('x',w)-at('a',w)*b,at('y',w)-at('b',w)*b))
        g=sg.Polygon(d).buffer(0); g=max(g.geoms,key=lambda x:x.area) if hasattr(g,'geoms') else g; used.append(g)
        rise=np.interp(s0,s,zs-zbs)*(.62 if y0<30 or y0>262 else .74)
        def up(X,rise=rise,g=g):
            din=np.array([poly.exterior.distance(sg.Point(x))*(1 if poly.contains(sg.Point(x)) else -1) for x in X]); return base(X[:,1])+.6+rise*(1-sst(din,.3,2.6))
        body(g,up,rb,tip=1.6*arch if arch>.2 else 0)
    U=so.unary_union(used).buffer(2.4); inner=poly.buffer(-7).difference(U)
    T=sg.Polygon([(4,4),(24,4),(24,10),(17,10),(17,24),(11,24),(11,10),(4,10)]); T=af.scale(af.translate(T,-14,-14),1.05,-1.05,origin=(0,0)); xc=float(np.mean([np.interp(108,[1,2],[0,0]) for _ in [0]])); pc=poly.intersection(sg.box(-90,104,90,112)).centroid; T=af.scale(af.translate(T,pc.x,108),-1,1,origin=(pc.x,108)); body(T,lambda X:base(X[:,1])+.6,ac,tip=2.4,name='LUGT',dr=.4); inner=inner.difference(T.buffer(4))
    # rosettes: the irbis print as broken rings of lugs
    cand=[]
    for ky,y0 in enumerate(np.arange(25,276,23.6)):
        if 84<y0<132: continue
        ln=poly.intersection(sg.box(-90,y0-1,90,y0+1)); xm=ln.centroid.x; w=ln.bounds[2]-ln.bounds[0]-36; m=max(1,int(round(w/24)))
        for q in range(m): cand.append((xm+(q-(m-1)/2)*24.2,y0+(5 if (q%2) and m>1 else 0)))
    for k,(x0,y0) in enumerate(cand):
        ring=sg.Point(x0,y0).buffer(10.6,quad_segs=24).difference(sg.Point(x0,y0).buffer(4.6,quad_segs=24)); ph=(1 if y0>112 else -1)*math.pi/2+.25*(k%3-1)
        for q in range(3):
            a=ph+q*2*math.pi/3; hw=math.radians(43); w=sg.Polygon([(x0,y0)]+[(x0+30*math.cos(a+u),y0+30*math.sin(a+u)) for u in np.linspace(-hw,hw,9)]); g=ring.intersection(w).intersection(inner)
            for g in (g.geoms if hasattr(g,'geoms') else [g]):
                if g.geom_type=='Polygon' and g.area>22: body(g,lambda X:base(X[:,1])+.6,ac if q==0 else rb,dr=.7)
def ribbon(name,p,nr,w,th,m):
    p=np.asarray(p); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(t,nr); b/=np.linalg.norm(b,axis=1,keepdims=True); nn=np.cross(b,t); k=20; A=np.linspace(0,2*np.pi,k,endpoint=False); ca=np.sign(np.cos(A))*np.abs(np.cos(A))**.45; sa=np.sign(np.sin(A))*np.abs(np.sin(A))**.8
    V=(p[:,None]+w[:,None,None]/2*ca[None,:,None]*b[:,None]+th/2*sa[None,:,None]*nn[:,None]).reshape(-1,3); n=len(p); i,j=np.meshgrid(np.arange(n-1),np.arange(k),indexing='ij'); i=i.ravel();j=j.ravel(); return mesh(name,V,np.c_[i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k],m,180)
def laces(c):
    e=wverts(bpy.data.objects['EYELETS']).reshape(12,-1,3).mean(1); B,A=e[:6][::-1],e[6:][::-1]   # bottom pair first
    if A[0,0]<B[0,0]: A,B=B,A
    T=bvh(('UPPER_',)); m=mat('LA2',c['lace'],rough=.9,sheen=.35,grain='noise',gs=.5,scale=3200,dist=.00018); ctr=np.array([0,.13,0])
    seg=[(A[0],B[0],0)]
    for i in range(5): seg+=[(A[i],B[i+1],1),(B[i],A[i+1],0)]
    seg.append((A[5],B[5],1.5))
    for q,(a,b,lv) in enumerate(seg):
        n=60; t=np.linspace(0,1,n)[:,None]; p=a*(1-t)+b*t; ax=np.array([0,.55,.84])   # out of the throat
        O=np.array([0,.02,-.03]); hit=[]
        for x in p:
            h=T.ray_cast(Vector(x+ax*.05),Vector(-ax),.09); hit.append(h[0] if h[0] else Vector(x))
        h=np.array(hit); f=np.sin(np.pi*t[:,0])**.35; hh=((h-p)@ax); hh=np.maximum(gf(np.maximum(hh,0),6),hh*.0)
        r=hh+(.0009+lv*.0010*np.sin(np.pi*t[:,0])**2)*f; r=gf(r,3); r[0]=-.0008; r[-1]=-.0008; r=gf(r,1.2); p=p+ax*r[:,None]
        d=b-a; d/=np.linalg.norm(d); g=np.gradient(p,axis=0); nr=ax-(g@ax)[:,None]*g/((g**2).sum(1)[:,None]); w=.0030+.0030*sst(np.minimum(t[:,0],1-t[:,0]),0,.16)
        ribbon(f'LACES_{q}',p,nr,w,.0012,m)
    bpy.data.objects.remove(bpy.data.objects['LACES'])
def label(c):
    o=[o for o in bpy.data.objects if o.name.startswith('UPPER_TONGUE')][0]; v=wverts(o); T=bvh(('UPPER_TONGUE',)); xm=np.median(v[:,0]); tp=v[(np.abs(v[:,0]-xm)<.004)]; top=tp[np.argmax(tp[:,2])]
    ax=Vector((0,.62,.78)).normalized(); r=T.ray_cast(Vector(top)+Vector((0,.003,-.0072))+ax*.03,-ax,.08); p0=np.array(r[0]); nn=np.array(r[1]); nn*=np.sign(nn@np.array(ax)); 
    nn=np.array([nn[0]*.3,nn[1],nn[2]]); nn/=np.linalg.norm(nn); ux=np.cross([0,0,1.],nn); ux/=np.linalg.norm(ux); uy=np.cross(nn,ux); S=.0118; n=150; g=np.linspace(-.5,.5,n); X,Y=np.meshgrid(g,g,indexing='ij'); Q=p0+S*(X[...,None]*ux+Y[...,None]*uy)
    hh=np.zeros((n,n))
    for i in range(n):
        for j in range(n):
            h=T.ray_cast(Vector(Q[i,j]+nn*.02),Vector(-nn),.05); hh[i,j]=.02-h[3] if h[0] else np.nan
    hh=np.where(np.isnan(hh),np.nanmedian(hh),hh); from scipy.ndimage import gaussian_filter,maximum_filter; hh=gaussian_filter(maximum_filter(hh,9),8)
    a=(X+.5)*28;b=(.5-Y)*28; tm=((a>5)&(a<23)&(b>6)&(b<11.4))|((a>11.2)&(a<16.8)&(b>6)&(b<22)); ed=np.minimum(.5-np.abs(X),.5-np.abs(Y)); cr=sst(ed,0,.05)
    H=hh+.0002+.0007*cr+.0005*gaussian_filter(tm.astype(float),1.0); V=(Q+nn*H[...,None]).reshape(-1,3); i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing='ij'); i=i.ravel();j=j.ravel(); F=np.c_[i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1]; k=tm[i,j]
    mesh('LABEL_b',V,F[~k],mat('LBb',c['eye'],.6,sheen=.2,grain='weave',gs=.3,scale=2500),60); mesh('LABEL_t',V,F[k],mat('LBt','0B0B0C' if c['eye']!='F0E7D8' else 'D9481A',.5),60)
def shoe(c):
    I.shoe(c); T=bvh(('UPPER_',)); bpy.data.objects.remove(bpy.data.objects['SOLE_cupsole']); sole(c,T); laces(c); label(c)
    for m,nm in((bpy.data.materials['V'],'V'),(bpy.data.materials['Q'],'Q')):
        for x in m.node_tree.nodes:
            if x.type=='MAP_RANGE' and abs(x.inputs['From Min'].default_value-.00006)<1e-6: x.inputs['From Min'].default_value=.00013; x.inputs['From Max'].default_value=.00017
    for o in [o for o in bpy.data.objects if o.name.startswith('BD_UPPER_TONGUE')]: bpy.data.objects.remove(o)
    o=[o for o in bpy.data.objects if o.name.startswith('UPPER_TONGUE')][0]
    for i,(p,cl) in enumerate(I.loops(o)):
        p=np.roll(p,-int(np.argmin(p[:,2])),0); k=np.where(p[:,2]>.1135)[0]
        if len(k)<40: continue
        p=gf(p[k[0]:k[-1]+1],14,axis=0,mode='nearest'); I.bind((p,False),.0021,bpy.data.materials['CR'],f'BD_TONGUE_{i}')
        for e in(p[0],p[-1]): bpy.ops.mesh.primitive_uv_sphere_add(radius=.0021,location=e); b=bpy.context.object; b.name='BD_TONGUE_e'; b.data.materials.append(bpy.data.materials['CR']); bpy.ops.object.shade_smooth()
    # calm the ripple where it pinches at the toe tip
    import scipy.sparse as sp
    o=[o for o in bpy.data.objects if o.name.startswith('UPPER_TOECAP')][0]; me=o.data; P=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',P); P=P.reshape(-1,3).astype(float); W3=wverts(o)[:,1]; E=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2); u,inv=np.unique(np.round(P*2e5).astype(np.int64),axis=0,return_inverse=True); inv=inv.ravel(); E=inv[E]; k=len(u); Q=np.zeros((k,3)); Q[inv]=P; yy=np.zeros(k); yy[inv]=W3; A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(k,k)).tocsr(); A.data[:]=1; D=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1)); W=D@A; g=sst(yy,.268,.281)[:,None]
    for _ in range(220): Q=Q*(1-.6*g)+.6*g*(W@Q)
    me.vertices.foreach_set('co',Q[inv].astype(np.float32).ravel()); me.update(); pull(c,T)
def pull(c,T):
    # webbing pull loop down the back seam
    p=[];nr=[]
    for z in np.linspace(.074,.1045,40):
        h=T.ray_cast(Vector((-.0025,-.03,z)),Vector((0,1,0)),.08)
        if h[0]: p.append(np.array(h[0])+np.array([0,-.0010,0]))
    p=gf(np.array(p),5,axis=0,mode='nearest'); e=p[-1]; q=np.linspace(0,1,40)[1:]; an=q*np.pi*1.12
    lp=np.c_[np.full(39,e[0]),e[1]+.0055*(1-np.cos(an))-.0055*q*0-.001*np.sin(an),e[2]+.017*np.sin(an)]; pp=gf(np.vstack([p,lp]),2.5,axis=0,mode='nearest'); g=np.gradient(pp,axis=0); nr=np.cross(np.tile([1.,0,0],(len(pp),1)),g); nr/=np.linalg.norm(nr,axis=1,keepdims=True)
    ribbon('PULL',pp,nr,np.full(len(pp),.0115),.0017,mat('PL',c['eye'],.75,sheen=.3,grain='weave',gs=.6,scale=1000,dist=.0003))
Vw={'hero':((.66,.60,.205),(.004,.143,.0565),86),'low':((.74,.30,.075),(.006,.143,.058),88),'heel':((.42,-.34,.16),(.004,.095,.060),76),'sole':((.40,.02,.075),(.03,.075,.028),105),'toe':((.33,.50,.13),(.02,.235,.03),95),'eye':((.25,.30,.25),(.010,.125,.088),82),'tread':((0,0,0),(0,0,0),104),'top':((.10,.16,.95),(.004,.143,.04),78)}
GZ=0
def light(c,l,t,k=1,night=False,tread=False):
    a=math.atan2(t[1]-l[1],t[0]-l[0]); bg=mat('BG',c['bg'],.55); sweep(bg,a,z=-.0002,depth=1.0,R=1.0); world(c['bg'],.10 if not night else .16)
    for o in bpy.data.objects:
        if o.name=='SW': o.location.z=GZ
    d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); C=Vector((.004,.145,.05))
    area(C+s*.85-d*.10+Vector((0,0,.62)),C,.42,.62,13*k)                  # one soft key, raking from the side
    area(C-s*1.05-d*.25+Vector((0,0,.28)),C,.10,.95,2.6*k,(.92,.96,1))     # weak strip fill
    area(C+d*.75-s*.35+Vector((0,0,.62)),C,.95,.12,11*k,(1,.97,.93))        # thin rim
    if tread: area(C-d*.8-s*.5+Vector((0,0,.75)),C,.5,.5,9*k)
    area(C+d*1.5+Vector((0,0,1.5)),C+d*2.1+Vector((0,0,.5)),1.4,.5,9*k)     # glow on the backdrop
def tip_side():
    # shoe laid on its medial side, tread to the camera
    from mathutils import Matrix
    M=Matrix.Rotation(math.radians(97),4,'Y'); 
    for o in bpy.data.objects:
        if o.type=='MESH': o.matrix_world=M@o.matrix_world
    bpy.context.view_layer.update()
def zmin(): bpy.context.view_layer.update(); return min(wverts(o)[:,2].min() for o in bpy.data.objects if o.type=='MESH' and o.name!='SW')
def go(cw,v,test=False,out=None):
    c=CW[cw]; reset(); shoe(c); l,t,f=Vw[v]
    global GZ
    if v=='tread': tip_side()
    GZ=zmin()-.0002; z_=GZ
    if v=='tread': C0=np.vstack([wverts(o)[::50] for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('LUG')]); m_=(C0.min(0)+C0.max(0))/2; l=tuple(m_+np.array([-.95,.10,.20])); t=tuple(m_+np.array([0,0,-.002]))
    light(c,l,t,1.35 if cw=='night' else 1,cw=='night',v=='tread'); cam(l,t,f,9 if v in('sole','toe','eye') else None,t); render(out or f'/home/claude/w3/{"test" if test else "out2"}/irbis_{cw}_{v}.png',test,spp=36,exp=-.08)
if __name__=='__main__':
    for v in sys.argv[2].split(','): go(sys.argv[1],v,len(sys.argv)>3)
