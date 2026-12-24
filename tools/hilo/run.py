"""Size run M6-M13: the same recipe solved per size, against the same drawing stretched. Plus robot path, clearance and cycle."""
from hilo_core import *
import json,pickle,sys
SZ=[6,6.5,7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12,13]
D_=1.0; G_M=math.pi/4*D_**2*1.20e-3*1000  # g per m, TPU 1.20 g/cm3
VMAX,WMAX=400.,180.                          # mm/s and deg/s: working assumptions
from scipy.spatial import cKDTree
def clear(S,P,A,stand=8.):
    """nozzle = 3 mm tip opening to a 34 mm heater body 38 mm up; must keep 2 mm off the last. If it does not, lean the tool away from what it would touch"""
    V=S.V0; T=cKDTree(V); from igl import per_vertex_normals as pvn; NV=pvn(S.V0,S.F0); H=np.array([12,20,28,38,52,70.]); Rr=np.array([2.5,5,9,17,17,17.])
    def test(A):
        w=np.full(len(P),9e9); push=np.zeros_like(P)
        for h,rr in zip(H,Rr):
            c=P+A*(stand+h); d,i=T.query(c); m=d-rr; k=m<w; push[k]=(c-V[i])[k]; w=np.minimum(w,m)
        return w,push
    A1=A.copy(); w,push=test(A1); h0=(w<2).mean()
    for _ in range(40):
        bad=w<2.6
        if not bad.any(): break
        q=push/np.linalg.norm(push,axis=1)[:,None]; q=q-A1*(q*A1).sum(1)[:,None]; A1[bad]+=.05*q[bad]; A1=gf(A1,3,axis=0,mode='nearest'); A1/=np.linalg.norm(A1,axis=1)[:,None]; w,push=test(A1)
    return (h0,(w<2).mean(),float(np.degrees(np.arccos(np.clip((A*A1).sum(1),-1,1))).max())),A1
base=shell(9); m9,i9=build(base); K9=i9['net']['K']; out=[]
def med_gap(S,mods,name):
    """median distance from one row to the next, measured on the last"""
    from scipy.spatial import cKDTree
    P=[];idx=[];c=0
    for n,q in mods:
        if n!=name: continue
        X,_=S.at(q[:,0],q[:,1]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; T=cKDTree(X); mid=np.linspace(len(X)*.15,len(X)*.85,60).astype(int); g=[]
        for i in mid:
            d,j=T.query(X[i],k=60); far=np.abs(s[j]-s[i])>12; 
            if far.any(): g.append(d[far][0])
        P+=g
    return float(np.median(P)) if P else None
for z in SZ:
    S=shell(z); mods,info=build(S); P,N,M=lay(S,mods); ds=np.linalg.norm(np.diff(P,axis=0),axis=1); L=ds.sum()/1000
    s_=np.r_[0,np.cumsum(ds)]; sg=np.arange(0,s_[-1],2.); g3=lambda Y,k: gf(np.stack([np.interp(sg,s_,Y[:,c]) for c in range(3)],1),k,axis=0,mode='nearest'); A=g3(N,4); A/=np.linalg.norm(A,axis=1)[:,None]; Pg=g3(P,.01); hit,A2=clear(S,Pg,A); w=np.degrees(np.arccos(np.clip((A2[1:]*A2[:-1]).sum(1),-1,1)))/2.; vv=np.minimum(VMAX,WMAX/np.maximum(gf(w,2),1e-6)); v=np.r_[vv,vv[-1]]; t=(2./v).sum()
    r=dict(size=z,feather=round(S.feather_len,1),K=info['net']['K'],p=info['net']['p'],gap=round(float(info['net']['gap']),3),gap_stretch=round(S.width(0)/K9,3),L=round(L,2),g=round(L*G_M,1),t=round(t),slow=round(100*float((v<VMAX*.98).mean())),hit0=round(100*hit[0],1),hit1=round(100*hit[1],2),tilt=round(hit[2],1),coll=round(float(S.collar_len),1),len_=round(float(np.linalg.norm(np.ptp(S.V[:,1]))),1),n=len(P))
    for k in('HEEL','STRIKE','TOE','COLLAR'): r['g_'+k]=round(med_gap(S,mods,k),2)
    r['mod']={k:round(float(sum(np.linalg.norm(np.diff(S.at(q[:,0],q[:,1])[0],axis=0),axis=1).sum() for n,q in mods if n==k)/1000),2) for k in list(LIB)+['LINK']}
    print(r,flush=True); out.append(r); pickle.dump(dict(P=P.astype('f4'),N=N.astype('f4'),Pg=Pg.astype('f4'),A=A2.astype('f4'),M=M,Mg=M[np.clip(np.searchsorted(s_,sg),0,len(M)-1)],v=v.astype('f4')),open(f'out/s{z}.pkl','wb'))
fl=lambda o: {k:fl(v) for k,v in o.items()} if isinstance(o,dict) else [fl(v) for v in o] if isinstance(o,list) else o.item() if hasattr(o,'item') else o
json.dump(fl(dict(K9=K9,sizes=out,D=D_,gm=G_M,VMAX=VMAX,WMAX=WMAX)),open('out/run.json','w'),indent=1)
