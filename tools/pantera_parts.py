"""Cuts the PANTERA shells into the eleven BB-01 V2 pattern parts for the exploded view. Source files: Drive, LAB / PANTERA BB-01 / scripts."""
import numpy as np,json,trimesh,pickle,shapely,igl
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter1d
D=json.load(open('/home/claude/tigrestudiodesign.github.io/pantera/data_v2.json')); S=D['std']; c=S['construction']; st=S['style']; A=lambda k,d=st: np.array(d[k],float)
def rs(P,n): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,d[-1],n); return np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
fe=A('feather_mean',c); bk=A('forme_back',c); tp=A('forme_top',c); fr=A('front_centre_raw',c)
toe=(fe[-1]+fr[-1])/2
std=[np.vstack([fe,toe]),bk,np.vstack([bk[-1:],tp]),np.vstack([fr,toe])]   # heel>toe, heel>topback, topback>topfront, topfront>toe
P_=lambda *q: Polygon(np.vstack(q)).buffer(0)
lace=A('lacing_edge'); lace=lace if lace[0,0]<lace[-1,0] else lace[::-1]; thr=A('throat'); thr=thr if abs(thr[0]-[-15.9,71.2]).sum()<3 else thr[::-1]
top=A('top_line'); top=top if top[0,0]<top[-1,0] else top[::-1]
OPEN=P_([(-16,130)],thr,lace[1:],[(lace[-1,0]-1,260),(-16,260)])
OPEN=OPEN.buffer(-1.5).buffer(1.5)
UNDER=P_(top,[(300,top[-1,1]),(300,-90),(-220,-90),(-220,260),(top[0,0],260)])
BODY=UNDER.difference(OPEN)
mb=A('mud_back_out',S['out']); mb=mb if mb[0,1]>mb[1,1] else mb[::-1]; u=mb[1]-mb[0]
win=A('mudguard_out',S['out']); win=win if win[0,0]<win[-1,0] else win[::-1]
MUD=P_([mb[0]-u*.4,mb[0],mb[1]+u*2.2,(-220,-90),(-220,200),(-15,200)]).intersection(BODY).difference(P_(win,[(win[-1,0]-1,66),(-17,72),(-17,130),(win[0,0],130)]))
fb=A('flash_back'); ff=A('flash_front'); 
def ext(l,a=.0,b=1.2): l=l if l[0,1]>l[1,1] else l[::-1]; v=l[1]-l[0]; return np.array([l[0]-v*a,l[1]+v*b])
fb,ff=ext(fb),ext(ff); FLASH=P_(fb,ff[::-1])
cn=A('counter'); cn=cn if cn[0,0]<cn[-1,0] else cn[::-1]; COUNTER=P_(cn,[(300,cn[-1,1]-10),(300,-90),(cn[0,0],-90)]).intersection(BODY)
cf=A('collar_front'); cf=cf if cf[0,1]>cf[-1,1] else cf[::-1]; cl=A('collar_lower'); cl=cl if cl[0,0]<cl[-1,0] else cl[::-1]; cs=A('collar_split'); cs=cs if cs[0,0]<cs[-1,0] else cs[::-1]
COL=P_(cf,cl,[(300,cl[-1,1]),(300,260),(cf[0,0],260)]).intersection(BODY)
COLU=P_(cs,[(300,cs[-1,1]),(300,260),(60,260),(60,cs[0,1])]).intersection(COL); COLL=COL.difference(COLU)
bf=A('back_facing'); bf=bf if bf[0,1]>bf[-1,1] else bf[::-1]; BACK=P_(bf,[(300,bf[-1,1]),(300,260),(bf[0,0],260)]).intersection(BODY)
ef=A('eyelet_facing'); ef=ef if ef[0,0]<ef[-1,0] else ef[::-1]; i0=np.argmin(np.linalg.norm(lace-ef[0],axis=1)); i1=np.argmin(np.linalg.norm(lace-ef[-1],axis=1))
FAC=P_(ef,lace[min(i0,i1):max(i0,i1)+1][::-1]).buffer(.01)
if FAC.geom_type!='Polygon': FAC=max(FAC.geoms,key=lambda g:g.area)
print('FAC',FAC.bounds,FAC.area)
tg=A('tongue',S['tongue']); TW=Polygon([(-60,40),(124,40),(124,154),(60,157),(-60,157)]).buffer(-9).buffer(9)
TON=unary_union([P_(tg),P_([(-40,62),(-40,260),(140,260),(130,170),(122,125),(60,70),(0,60)])]).intersection(TW)
# half shells into the standard frame
last=trimesh.load('out/last.ply'); LV=np.asarray(last.vertices,float); LF=np.asarray(last.faces,np.int64)
H=[]
from scipy.spatial import cKDTree
B2={k:np.load(f'out/al_{k}.npz') for k in('inside','outside')}; va,vb_=[B2[k]['v'][B2[k]['bnd']] for k in('inside','outside')]
SH=va[cKDTree(vb_).query(va)[0]<1e-4]; shT=cKDTree(SH); RAW=[]
for k in('inside','outside'):
    d=np.load(f'out/al_{k}.npz'); v,f,p,b=d['v'],d['f'],d['p'],d['bnd']; vb=v[b]; n=len(b)
    it=int(np.argmax(vb[:,1])); hm=np.where(vb[:,2]<40)[0]; ih=int(hm[np.argmin(vb[hm,1])]); tz=np.where(vb[:,2]>vb[:,2].max()-5)[0]; on=np.where((shT.query(vb)[0]<1e-4)&(vb[:,2]>125))[0]; mid=60; bb=on[vb[on,1]<mid]; ff_=on[vb[on,1]>mid]; tb=int(bb[np.argmax(vb[bb,2])]); tf=int(ff_[np.argmax(vb[ff_,2])])
    def arc(a,e,avoid):
        f1=[(a+i)%n for i in range((e-a)%n+1)]; f2=[(a-i)%n for i in range((a-e)%n+1)]; return f1 if not any(x in f1[1:-1] for x in avoid) else f2
    segs=[arc(ih,it,(tb,tf)),arc(ih,tb,(it,tf)),arc(tb,tf,(it,ih)),arc(tf,it,(ih,tb))]
    pb=p[b]; X=[];Y=[]
    for s,q,m in zip(segs,std,(40,18,12,34)): X.append(rs(pb[s],m)[:-1]); Y.append(rs(q,m)[:-1])
    X=np.vstack(X); Y=np.vstack(Y); _,ui=np.unique(X.round(3),axis=0,return_index=True); W=RBFInterpolator(X[ui],Y[ui],kernel='thin_plate_spline',smoothing=4.)
    q=W(p); print(k,'map residual',np.linalg.norm(W(X)-Y,axis=1).mean().round(2))
    RAW.append((v,f,q,k))
qs=[q[cKDTree(v).query(SH)[1]] for v,f,q,k in RAW]; dq=(qs[0]-qs[1])/2; print('centre mismatch mm',np.abs(dq*2).mean(0).round(2),np.abs(dq*2).max(0).round(2))
for (v,f,q,k),sg in zip(RAW,(-1,1)):
    ds,ii=shT.query(v,k=6); w=1/(ds+1e-3)**2; w/=w.sum(1,keepdims=True); q=q+sg*(dq[ii]*w[...,None]).sum(1)*np.exp(-(ds[:,:1]/22)**2)
    Z=np.c_[v,q]; Vs,Fs=trimesh.remesh.subdivide_to_size(Z,f,max_edge=.75,max_iter=12)
    _,tri,cp=igl.point_mesh_squared_distance(Vs[:,:3].copy(),LV,LF); bc=trimesh.triangles.points_to_barycentric(LV[LF[tri]],cp); vn=(last.vertex_normals[LF[tri]]*bc[:,:,None]).sum(1); vn/=np.linalg.norm(vn,axis=1)[:,None]
    H.append(dict(V=cp,F=Fs,n=vn,q=Vs[:,3:5],k=k)); print(k,len(Vs),len(Fs))
def sd(poly,q): pt=shapely.points(q); d=shapely.distance(poly.boundary,pt); return np.where(shapely.contains(poly,pt),d,-d)
def clip(h,s):
    """cut the triangles exactly on s=0"""
    V=np.c_[h['V'],h['n'],h['q'],s]; F=h['F']; pos=s[F]>0; k=pos.sum(1); out=[F[k==3]]; ex=[]; cache={}; base=len(V)
    def cut(a,b):
        key=(min(a,b),max(a,b))
        if key not in cache: t=V[a,8]/(V[a,8]-V[b,8]); cache[key]=base+len(ex); ex.append(V[a]*(1-t)+V[b]*t)
        return cache[key]
    nf=[]
    for f,p in zip(F[(k>0)&(k<3)],pos[(k>0)&(k<3)]):
        f=f.tolist(); p=p.tolist()
        if sum(p)==1: i=p.index(True); a,b,c=f[i],f[(i+1)%3],f[(i+2)%3]; nf.append((a,cut(a,b),cut(a,c)))
        else: i=p.index(False); a,b,c=f[i],f[(i+1)%3],f[(i+2)%3]; x,y=cut(a,b),cut(a,c); nf+=[(x,b,c),(x,c,y)]
    V=np.vstack([V]+([np.array(ex)] if ex else [])); F=np.vstack(out+([np.array(nf)] if nf else [])); u,inv=np.unique(F,return_inverse=True); V=V[u]; return V,inv.reshape(-1,3)
def iso(h,s,lev):
    V=np.c_[h['V'],h['n'],h['q']]; F=h['F']; s=s-lev; import networkx as nx; G=nx.Graph(); pts={}
    for f in F[(np.abs(np.sign(s[F]).sum(1))<3)]:
        e=[]
        for a,b in((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
            if (s[a]>0)!=(s[b]>0):
                key=(min(a,b),max(a,b)); 
                if key not in pts: t=s[a]/(s[a]-s[b]); pts[key]=V[a]*(1-t)+V[b]*t
                e.append(key)
        if len(e)==2: G.add_edge(*e)
    out=[]
    for cc in nx.connected_components(G):
        if len(cc)<14: continue
        g=G.subgraph(cc); en=[k for k,d in g.degree if d==1]; path=[en[0] if en else next(iter(cc))]; seen=set(path)
        while True:
            nb=[k for k in g[path[-1]] if k not in seen]
            if not nb: break
            path.append(nb[0]); seen.add(nb[0])
        if not en: path.append(path[0])
        out.append(np.array([pts[k] for k in path]))
    return out
sm=lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def rnd(d,r): return np.sqrt(np.clip(1-(1-np.clip(d/r,0,1))**2,0,1))

FEz=np.vstack([fe,toe]); FEz=FEz[np.argsort(FEz[:,0])]
from scipy.ndimage import gaussian_filter1d as gf
UP=P_(np.c_[FEz[:,0],FEz[:,1]+3.2],[(320,FEz[-1,1]+3.2),(320,400),(-320,400),(-320,FEz[0,1]+3.2)]).buffer(-4).buffer(4)
PC={p['name']:p for p in D['pieces']}
def pc(n):
    c=max(PC[n]['cut'],key=len) if isinstance(PC[n]['cut'][0][0],list) else PC[n]['cut']; g=Polygon(c).buffer(0); return g if g.geom_type=='Polygon' else max(g.geoms,key=lambda x:x.area)
RAWB=UNDER.difference(OPEN)
Pn={k:pc(k) for k in PC}
for k,g in Pn.items(): print(k,[round(x) for x in g.bounds],round(g.area),'in body',round(g.intersection(RAWB).area))
VA=RAWB.intersection(Pn['VAMP'].union(P_([(-220,-90),(-220,60),(-100,60),(40,-90)])));
fl=A('flash_front'); FRONT=P_([(137.4,11.2),(82.2,79.4),(70,92),(30,92),(-20,130),(-260,130),(-260,-120),(240,-120)]); BACKR=P_([(200,-116),(109,14.5),(66.6,66.9),(60,70),(20,74),(-20,90),(-20,300),(400,300),(400,-116)])
Pn['VAMP']=Pn['VAMP'].intersection(FRONT); Pn['QUARTER']=Pn['QUARTER'].union(P_([(60,40),(60,300),(400,300),(400,40)]).intersection(Pn['QUARTER'])).intersection(BACKR)
ST=[]
PARTS=[('LINING',RAWB,-.2,0,0),('VAMP',Pn['VAMP'],1.35,.9,0),('QUARTER',Pn['QUARTER'],1.35,.9,0),('TONGUE',TON,.5,3.0,0),('FOAM',Pn['COLLAR FOAM'],6.,3.5,2.),('COLLAR_L',COLL,1.9,2.4,2.2),('COLLAR_U',COLU,1.9,2.6,3.0),('COUNTER',COUNTER,2.5,1.0,0),('MUDGUARD',MUD,2.5,1.0,0),('FACING',FAC,2.5,.9,0),('FLASH',FLASH.intersection(BODY),2.5,.9,0),('BACK',BACK,2.6,1.,3.)]
R={}
for name,poly,lev,r,pf in PARTS:
    if name in('VAMP','QUARTER','FOAM'): poly=poly.intersection(RAWB)
    if name!='TONGUE': poly=poly.intersection(UP)
    if poly.geom_type!='Polygon': poly=max(poly.geoms,key=lambda g:g.area)
    for h in H:
        s=sd(poly,h['q']); V,F=clip(h,s); d=V[:,8]
        if not len(F): continue
        ht=np.full(len(V),lev) if name=='LINING' else (-.15+(lev+.15)*rnd(d,r)+pf*sm(d/11))
        if name=='TONGUE': o=sd(OPEN,V[:,6:8]); ht=.2+(1.0+3.2*sm((o-1)/10))*rnd(d,r)
        # solid: outer skin plus the flat inner face
        P=V[:,:3]+V[:,3:6]*ht[:,None]; inn=V[:,:3]+V[:,3:6]*(-.16); n=len(P)
        R[f'{name}_{h["k"]}']=(np.vstack([P,inn]),np.vstack([F,F[:,::-1]+n]),d) if name!='LINING' else (P,F[:,::-1],d)
    print(name,len(R.get(f'{name}_outside',[[],[]])[1]))
pickle.dump(dict(R=R),open('out/pantera_parts.pkl','wb'))
