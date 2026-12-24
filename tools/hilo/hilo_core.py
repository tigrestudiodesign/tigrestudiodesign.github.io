"""HILO core: one continuous filament laid on a last. Everything is drawn in (theta, u): theta runs round the last, u from the bond line (0) to the collar (1).
Modules are recipes in millimetres, so a new size or a new last re-solves the counts instead of stretching the drawing."""
import numpy as np, trimesh, igl, math, networkx as nx
import scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter1d as gf
from math import gcd
BASE=9.0
def zcut(y,k=1.,kz=1.): return kz*np.interp(np.asarray(y)/k,[-5,0,14,34,56,80,98,112,124,136,150],[70,70,66,59,56,60,67,77,87,98,122])
def grade(size):   # US men's: 1/3 in per full size in length, 1/4 in per full size at the ball girth
    k=size-BASE; return 1+k*8.467/287.5, 1+k*6.35/252.
def load_last(slim=(.955,.95)):
    m=trimesh.load('last.ply'); V=np.array(m.vertices,float); V[:,0]*=slim[0]; V[:,2]=V[:,2]*slim[1]; return V,np.array(m.faces,np.int64)
class Shell:
    def __init__(s,V,F,feather,allow=9.,k=1.,kz=1.):
        zc=lambda y: zcut(y,k,kz); s.k=k; s.kz=kz
        from shapely.geometry import Polygon; import shapely
        s.V0,s.F0=V,F; n=igl.per_vertex_normals(V,F); inner=Polygon(feather[:,:2]).buffer(-allow)
        fc=V[F].mean(1); fn=igl.per_face_normals(V,F,np.array([0.,0,1.])) if True else None; fn=np.asarray(fn[0] if isinstance(fn,tuple) else fn)
        bot=shapely.contains_xy(inner,fc[:,0],fc[:,1])&(fn[:,2]<-.35)
        # cut exactly on the collar curve: snap the crossing vertices onto it
        d=V[:,2]-zc(V[:,1]); V=V.copy(); near=np.abs(d)<1.3
        for i in np.where(near)[0]: V[i,2]-=d[i]*(1 if abs(n[i,2])<.9 else .3)
        d=V[:,2]-zc(V[:,1]); keep=(d[F]<=.05).all(1)&~bot; f=F[keep]; A=igl.facet_components(f); A=np.asarray(A[1] if isinstance(A,tuple) else A).ravel(); f=f[A==np.bincount(A).argmax()]
        u,inv=np.unique(f,return_inverse=True); s.V=V[u]; s.F=inv.reshape(-1,3); s.n=n[u]; s.param(feather)
    def loops(s,F):
        e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); k={(a,b) for a,b in e.tolist()}; nxt={a:b for a,b in k if (b,a) not in k}; L=[]; seen=set()
        for a in list(nxt):
            if a in seen: continue
            l=[a]; seen.add(a); b=nxt[a]
            while b not in seen and b in nxt: l.append(b); seen.add(b); b=nxt[b]
            L.append(l)
        return sorted(L,key=len,reverse=True)
    def param(s,feather):
        V,F=s.V,s.F; L=s.loops(F); top=max(L,key=lambda l:V[l,2].mean() if len(l)>40 else -1); bot=max([l for l in L if l is not top],key=len)
        # small extra holes would break the annulus
        C=igl.cotmatrix(V,F); nV=len(V); fix=np.r_[bot,top]; val=np.r_[np.zeros(len(bot)),np.ones(len(top))]; free=np.setdiff1d(np.arange(nV),fix); u=np.zeros(nV); u[fix]=val; u[free]=sla.spsolve(-C[free][:,free].tocsc(),(C[free][:,fix]@val)); s.u=u
        # cut along the back: shortest path at the heel centre
        hb=bot[int(np.argmin(np.hypot(V[bot,0]+1,V[bot,1])))]; ht=top[int(np.argmin(V[top,1]))]; G=nx.Graph(); 
        for a,b,c in F.tolist():
            for x,y in((a,b),(b,c),(c,a)): G.add_edge(x,y,w=float(np.linalg.norm(V[x]-V[y])*(1+.05*abs((V[x,0]+V[y,0])/2+1))))
        P=nx.shortest_path(G,hb,ht,weight='w'); ps=set(P); on=np.isin(F,P); pos={v:i for i,v in enumerate(P)}
        # faces on the left of the path get duplicated vertices
        dup={v:nV+i for i,v in enumerate(P)}; F2=F.copy(); T=np.array([V[P[min(i+1,len(P)-1)]]-V[P[max(i-1,0)]] for i in range(len(P))]); N=igl.per_vertex_normals(V,F)
        E={}
        for fi,f in enumerate(F.tolist()):
            for a,b in((f[0],f[1]),(f[1],f[2]),(f[2],f[0])): E[(a,b)]=fi
        left=set(); 
        for a,b in zip(P,P[1:]): 
            if (a,b) in E: left.add(E[(a,b)])
        right={E[(b,a)] for a,b in zip(P,P[1:]) if (b,a) in E}
        vf={}
        for fi in np.where(on.any(1))[0]:
            for v in F[fi]:
                if v in ps: vf.setdefault(int(v),[]).append(int(fi))
        # grow each side inside the fan round every path vertex without crossing the path
        path_e={(a,b) for a,b in zip(P,P[1:])}|{(b,a) for a,b in zip(P,P[1:])}; todo=list(left)
        while todo:
            fi=todo.pop(); f=F[fi].tolist()
            for a,b in((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
                if (a in ps or b in ps) and (a,b) not in path_e:
                    g=E.get((b,a)); 
                    if g is not None and g not in left: left.add(g); todo.append(g)
        assert not (left&right)
        for fi in left:
            for k in range(3):
                if int(F[fi,k]) in ps: F2[fi,k]=dup[int(F[fi,k])]
        V2=np.vstack([V,V[P]]); u2=np.r_[u,u[P]]; e=[V2[F2[:,(i+2)%3]]-V2[F2[:,(i+1)%3]] for i in range(3)]; nn=np.cross(e[0],e[1]); A2=np.linalg.norm(nn,axis=1); nn/=A2[:,None]
        g=sum(u2[F2[:,i]][:,None]*np.cross(nn,e[i]) for i in range(3))/A2[:,None]; w=np.cross(nn,g)
        b=np.zeros(len(V2)); 
        for i in range(3): np.add.at(b,F2[:,i],.5*(np.cross(nn,e[i])*w).sum(1))
        C2=igl.cotmatrix(V2,F2); fr=np.arange(1,len(V2)); th=np.zeros(len(V2)); th[fr]=sla.spsolve(-C2[fr][:,fr].tocsc(),b[fr]); per=np.median(th[nV:]-th[P]); s.per=abs(per); th=(th-np.median(th[P]))/per; s.th=th; s.V2,s.F2,s.u2=V2,F2,u2; s.n2=np.vstack([s.n,s.n[P]]); s.cut_err=np.abs(th[nV:]-th[P]-1).max()
        # v: arc length along each theta line, so spacing in mm is honest from bond line to collar
        Q=np.c_[th,u2]; pts=np.vstack([Q-[1,0],Q,Q+[1,0]]); pay=np.tile(np.c_[V2,s.n2],(3,1)); ok=(pts[:,0]>-.12)&(pts[:,0]<1.12); s.I0=LinearNDInterpolator(pts[ok],pay[ok])
        gt=np.linspace(0,1,361); gu=np.linspace(.0005,.9995,240); GT,GU=np.meshgrid(gt,gu,indexing='ij'); X=s.I0(GT.ravel(),GU.ravel())[:,:3].reshape(361,240,3); 
        for a in range(3): X[...,a]=np.where(np.isnan(X[...,a]),np.nanmean(X[...,a]),X[...,a])
        dl=np.linalg.norm(np.diff(X,axis=1),axis=2); cl=np.c_[np.zeros(361),np.cumsum(dl,1)]; s.len=gf(cl[:,-1],2,mode='wrap'); vv=cl/cl[:,-1:]; s.gt=gt; s.vv=gf(vv,3,axis=0,mode='wrap'); s.gu=gu
        s.V2U=np.stack([np.interp(np.linspace(0,1,200),s.vv[i],gu) for i in range(361)])
        s.feather_len=np.linalg.norm(np.diff(X[:,0],axis=0),axis=1).sum(); s.collar_len=np.linalg.norm(np.diff(X[:,-1],axis=0),axis=1).sum()
        fb=X[:,0]; s.th_toe=gt[np.argmax(fb[:,1])]; s.lat_first=fb[90,0]<0
        # phi: even spacing in mm round the last at every height (theta itself bunches up at the heel and thins at the toe)
        T2=np.linspace(0,1,721); hv=np.linspace(0,1,41); th_=np.repeat(T2,41); vv_=np.tile(hv,721); Y,_=s.raw(th_,vv_); Y=Y.reshape(721,41,3); d=np.linalg.norm(np.diff(Y,axis=0),axis=2); d=gf(d,4,axis=0,mode='wrap'); d=gf(d,2.5,axis=1,mode='nearest'); c=np.vstack([np.zeros((1,41)),np.cumsum(d,0)]); s.perim=c[-1]; ph=c/c[-1]; s.hv=hv
        s.P2T=np.stack([np.interp(np.linspace(0,1,721),ph[:,j],T2) for j in range(41)],1)
        s.smooth(); fb=s.at(np.linspace(0,1,720,endpoint=False),0)[0]; s.ph_toe=np.argmax(fb[:,1])/720
    def smooth(s,nu=480,nv=41,sg=1.6):
        """one smooth surface over the mesh: the cut edge of a mesh is a saw-tooth, and measuring along it made the bond line 4 % too long"""
        from scipy.interpolate import make_interp_spline as mk
        ph=np.arange(nu)/nu; v=np.linspace(0,1,nv)
        for it in range(3):   # re-space round the foot on the smooth surface until the millimetres are even
            G=(s.at0(np.repeat(ph,nv),np.tile(v,nu))[0] if it==0 else s.at(np.repeat(ph,nv),np.tile(v,nu))[0]).reshape(nu,nv,3)
            if it==0: G=gf(G,sg,axis=0,mode='wrap')
            else:
                H=np.concatenate([G,G[:1]]); d=np.linalg.norm(np.diff(H,axis=0),axis=2); d=gf(gf(d,2,axis=0,mode='wrap'),1.5,axis=1,mode='nearest'); c=np.vstack([np.zeros((1,nv)),np.cumsum(d,0)]); c/=c[-1]
                Q=np.stack([np.interp(ph,c[:,j],np.linspace(0,1,nu+1)) for j in range(nv)],1); Q=Q-np.interp(0,[0,1],[0,1]); G=s.at(Q.ravel(),np.tile(v,nu))[0].reshape(nu,nv,3)
            # back onto the last itself, and read the normals there
            if it==0: tm=trimesh.Trimesh(s.V0,s.F0,process=False); vn=np.asarray(igl.per_vertex_normals(s.V0,s.F0)); import trimesh.proximity as tp
            C,_,fi=tp.closest_point(tm,G.reshape(-1,3)); bc=trimesh.triangles.points_to_barycentric(s.V0[s.F0[fi]],C); Nn=(vn[s.F0[fi]]*bc[...,None]).sum(1).reshape(nu,nv,3); G=gf(C.reshape(nu,nv,3),1.,axis=0,mode='wrap'); Nn=gf(gf(Nn,3,axis=0,mode='wrap'),1,axis=1,mode='nearest')
            E=np.concatenate([G[-8:],G,G[:9]]); EN=np.concatenate([Nn[-8:],Nn,Nn[:9]]); pe=np.arange(-8,nu+9)/nu
            f=mk(v,mk(pe,E,k=3)(np.arange(-4,2*nu+5)/(2*nu)).transpose(1,0,2),k=3); vv=np.linspace(0,1,161); s.gX=f(vv).transpose(1,0,2)
            f=mk(v,mk(pe,EN,k=3)(np.arange(-4,2*nu+5)/(2*nu)).transpose(1,0,2),k=1); n=f(vv).transpose(1,0,2); s.gN=n/np.linalg.norm(n,axis=2)[...,None]; s.gn=2*nu
        X=s.at(np.repeat(np.arange(1441)/1440,41),np.tile(s.hv,1441))[0].reshape(1441,41,3); s.perim=np.linalg.norm(np.diff(X,axis=0),axis=2).sum(0); s.feather_len=s.perim[0]; s.collar_len=s.perim[-1]
    def raw(s,th,v):
        th=np.asarray(th,float)%1; v=np.clip(np.asarray(v,float),0,1); i=th*360; i0=np.floor(i).astype(int); f=i-i0; j=v*199; j0=np.minimum(j.astype(int),198); g=j-j0; U=s.V2U; i1=np.minimum(i0+1,360)
        u=(U[i0,j0]*(1-g)+U[i0,j0+1]*g)*(1-f)+(U[i1,j0]*(1-g)+U[i1,j0+1]*g)*f; X=s.I0(th,np.clip(u,.0006,.9994)); return X[:,:3],X[:,3:]/np.linalg.norm(X[:,3:],axis=1)[:,None]
    def at0(s,ph,v):
        ph,v=np.broadcast_arrays(np.asarray(ph,float)%1,np.clip(np.asarray(v,float),0,1)); i=ph*720; i0=np.floor(i).astype(int); f=i-i0; j=v*40; j0=np.minimum(j.astype(int),39); g=j-j0; i1=np.minimum(i0+1,720); P=s.P2T
        return s.raw((P[i0,j0]*(1-g)+P[i0,j0+1]*g)*(1-f)+(P[i1,j0]*(1-g)+P[i1,j0+1]*g)*f,v)
    def at(s,ph,v):
        ph,v=np.broadcast_arrays(np.asarray(ph,float)%1,np.clip(np.asarray(v,float),0,1)); i=ph*s.gn+4; i0=np.floor(i).astype(int); f=(i-i0)[...,None]; j=v*160; j0=np.minimum(j.astype(int),159); g=(j-j0)[...,None]
        q=lambda A: (A[i0,j0]*(1-g)+A[i0,j0+1]*g)*(1-f)+(A[i0+1,j0]*(1-g)+A[i0+1,j0+1]*g)*f
        n=q(s.gN); return q(s.gX),n/np.linalg.norm(n,axis=-1)[...,None]
    def rows(s,c,half,v0,v1,gap):
        """heights of rows exactly gap mm apart: the zone ends on a whole row, the gap does not give"""
        t=np.linspace(0,1,601); L=np.mean([np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.at(p,t)[0],axis=0),axis=1))] for p in np.linspace(c-half,c+half,7)],0); a=np.interp(v0,t,L); n=max(3,int(round((np.interp(v1,t,L)-a)/gap))+1)
        return np.interp(a+gap*np.arange(n),L,t)
    def width(s,v): return np.interp(v,s.hv,s.perim)

# ---------------------------------------------------------------- modules: each returns a list of (phi, v) polylines, drawn in millimetres
def even(p,S,step=1.6):
    """resample a (phi,v) polyline to even mm steps on the last"""
    p=np.asarray(p,float); q=np.vstack([np.c_[np.linspace(a[0],b[0],24,endpoint=False),np.linspace(a[1],b[1],24,endpoint=False)] for a,b in zip(p,p[1:])]+[p[-1:]]); X,_=S.at(q[:,0],q[:,1]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; t=np.linspace(0,s[-1],max(2,int(s[-1]/step)+1)); return np.c_[np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])]
def coprime(K,adv):
    """nearest pass count that closes as ONE thread: every up-down cycle moves p/K of a turn, so p and K must share no factor"""
    best=None
    for k in sorted(range(max(5,K-3),K+4),key=lambda x:abs(x-K)):
        for p in sorted(range(1,k//2),key=lambda x:abs(x-adv*k)):
            if gcd(p,k)==1 and abs(p-adv*k)<=2: return k,p
def net(S,gap=8.4,lean=.13,top=.985,K=None):
    k0=S.width(0)/gap; k,p=coprime(int(round(k0)),lean) if K is None else (K,[q for q in sorted(range(1,K//2),key=lambda x:abs(x-lean*K)) if gcd(q,K)==1][0])
    pts=[]
    for i in range(k):
        a=i*p/k; pts+=[(a,.0),(a+.5*p/k,top)]
    pts.append((p,.0)); pts=np.array(pts); return pts,dict(K=k,p=p,gap=S.width(0)/k)
def serp(S,c,half,v0,v1,gap,taper=.35,along='phi',lean=0.,over=.02):
    """rows across a zone, turned round at the ends; rows are gap mm apart"""
    out=[]
    if along=='phi': R=S.rows(c,half*over,v0,v1,gap); n=len(R)
    else: W=S.width((v0+v1)/2); n=max(3,int(round(W*2*half/gap))+1); half=(n-1)*gap/W/2
    for i in range(n):
        t=i/(n-1)
        if along=='phi': h=half*(1-taper*t**1.5); r=[(c-h,R[i]),(c,R[i]+lean),(c+h,R[i])]
        else: q=c-half+2*half*t; e=np.sin(np.pi*np.clip(.12+.76*t,0,1))**.6; r=[(q,v0),(q+lean,v0+(v1-v0)*e)]
        out+=r if i%2==0 else r[::-1]
    return np.array(out)
def bands(S,side,n=3,strands=4,gap=2.3,foot=(.0,.0),throat=0.,spread=.036):
    """lockdown: ribbons of parallel strands from the arch to the throat"""
    out=[]; k=0
    for b in range(n):
        a0=foot[0]+(foot[1]-foot[0])*(b/(max(1,n-1))); a1=throat+side*spread*(b-(n-1)/2); w0=gap/S.width(0); w1=gap/S.width(.9)*.8
        for j in range(strands):
            t=np.linspace(0,1,9); ph=(a0+(j-(strands-1)/2)*w0)*(1-t)+(a1+(j-(strands-1)/2)*w1)*t+side*.012*np.sin(np.pi*t); r=np.c_[ph,.0+.93*t]; out.append(r if k%2==0 else r[::-1]); k+=1
    return np.vstack(out)
def collar(S,turns_mm=1.9,depth_mm=11,start=0.):
    H=np.median(S.len); n=max(4,int(round(depth_mm/turns_mm))); t=np.linspace(0,n,n*80+1); return np.c_[start+t,.995-(depth_mm/H)*(1-t/n)]
def inv(S,X):
    """3D point on the last -> (phi, v)"""
    from scipy.spatial import cKDTree
    if not hasattr(S,'kt'):
        a,b=np.meshgrid(np.linspace(0,1,1200,endpoint=False),np.linspace(0,1,120),indexing='ij'); S.kq=np.c_[a.ravel(),b.ravel()]; S.kx=S.at(S.kq[:,0],S.kq[:,1])[0]; S.kt=cKDTree(S.kx)
    d,k=S.kt.query(X,k=6); w=1/(d+.02)**2; q=S.kq[k].copy(); q[...,0]=q[:,:1,0]+((q[...,0]-q[:,:1,0]+.5)%1-.5); return (q*w[...,None]).sum(1)/w.sum(1)[:,None]
def mark(S,ph0,v0,size,gap):
    """the Tigre T, square to the shoe: drawn on a flat plane beside the last and dropped onto it"""
    c,n=S.at([ph0],[v0]); c=c[0]; n=n[0]; up=np.array([0,0,1.]); up-=n*(up@n); up/=np.linalg.norm(up); rt=np.cross(up,n); k=size/28; m=int(round(size/gap)); out=[]
    for i in range(m+1):
        y=28*k*(1-i/m); a,b=((0,24) if y>21*k else (8.25,15.75)); x=np.linspace(a*k+.5,b*k-.5,9)-12*k; r=np.c_[x,np.full(9,y-14*k)]; out.append(r if i%2==0 else r[::-1])
    r=np.vstack(out); X=c+r[:,:1]*rt+r[:,1:]*up; import trimesh.proximity as tp
    if not hasattr(S,'tm'): S.tm=trimesh.Trimesh(S.V,S.F,process=False)
    X=tp.closest_point(S.tm,X)[0]; return inv(S,X)
Shell.len_at=lambda s,ph: float(np.interp(s.P2T[int((ph%1)*720),20],s.gt,s.len))
LIB={'NET':'Base net','HEEL':'Heel cup','LOCK':'Lockdown bands','STRIKE':'Strike ribs','TOE':'Toe bumper','COLLAR':'Collar','MARK':'Tigre T'}
BOOT=dict(NET=dict(gap=6.0,lean=.13),HEEL=dict(half=.105,v0=.04,v1=.80,gap=3.0),LOCK=dict(n=3,strands=4,gap=2.3),STRIKE=dict(gap=3.8),TOE=dict(gap=2.7),COLLAR=dict(turns_mm=1.9,depth_mm=11),MARK=dict(size=27,gap=1.45))
def build(S,recipe=BOOT,K=None,naive=None):
    """returns the whole thread as modules in laying order, joined along the bond line, which is hidden under the plate"""
    t=S.ph_toe; med=lambda q: t*q; lat=lambda q: 1-(1-t)*q; seg=[]; info={}      # q: 0 at the heel, 1 at the toe, on either side
    R=recipe
    if 'NET' in R: p,info['net']=net(S,K=K,**R['NET']); seg.append(('NET',p))
    if 'HEEL' in R: r=R['HEEL']; seg.append(('HEEL',serp(S,0.,r['half'],r['v0'],r['v1'],r['gap'],.45)))
    if 'LOCK' in R:
        r=R['LOCK']; seg.append(('LOCK',bands(S,1,foot=(med(.36),med(.52)),throat=med(.80),**r))); seg.append(('LOCK',bands(S,1,foot=(lat(.52),lat(.36)),throat=lat(.80),**r)))
    if 'STRIKE' in R:
        r=R['STRIKE']; w=S.width(.25); seg.append(('STRIKE',serp(S,med(.765),.075,.10,.60,r['gap'],along='v',lean=.030))); seg.append(('STRIKE',serp(S,lat(.80),.048,.12,.52,r['gap'],along='v',lean=-.030)))
    if 'TOE' in R: r=R['TOE']; seg.append(('TOE',serp(S,t,.085,.015,.13,r['gap'],.55,over=.75)))
    if 'MARK' in R: seg.append(('MARK',mark(S,lat(.30),.50,**R['MARK'])))
    if 'COLLAR' in R: seg.append(('COLLAR',collar(S,**R['COLLAR'])))
    out=[]; prev=None
    for n,p in seg:
        q=even(p,S)
        if prev is not None:   # travel along the bond line to the next start
            a,b=prev,q[0].copy(); b0=a[0]+((b[0]-a[0]+.5)%1-.5); link=even([(a[0],a[1]),(a[0],.004),(b0,.004),(b0,b[1])],S); out.append(('LINK',link)); q=q+[b0-b[0],0]
        out.append((n,q)); prev=q[-1]
    return out,info
def lay(S,mods,w=1.25):
    """3D: stack the thread where it crosses itself, bond-line first"""
    P=[];N=[];M=[]
    for n,q in mods:
        X,no=S.at(q[:,0],q[:,1])
        if n=='COLLAR': X=gf(X,1.5,axis=0,mode='nearest')
        P.append(X); N.append(no); M+=[n]*len(X)
    P=np.vstack(P); N=np.vstack(N); M=np.array(M); return P,N,M

def sized(size):
    ky,kg=grade(size); V,F=load_last(); f=np.load('feather.npz')['P'].copy(); f[:,0]*=.955; f[:,2]*=.95
    for A in(V,f): A[:,1]*=ky; A[:,0]*=kg; A[:,2]*=kg
    return V,F,f,ky,kg
def shell(size): V,F,f,ky,kg=sized(size); return Shell(V,F,f,k=ky,kz=kg)
