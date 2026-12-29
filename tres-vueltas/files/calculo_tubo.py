# TIGRE STUDIO - TRES VUELTAS. Marco 3D de barras: aguanta el tubo de la silla? (estatico, lineal). mm, N, MPa
import numpy as np, sys
from math import pi,sin,cos
def lazo(r=300,rb=310,h=570,inc=175,baja=1.05,za=14,d=15.5,dy=0,n1=120,n2=240):
    P=[]
    for t,w in [(k/n1*2*pi,0) for k in range(n1+1)]+[(2*pi+k/n2*2*pi,1) for k in range(1,n2)]:
        if not w: k=0; s=1-t/pi
        else: x=t-2*pi; k=min(min(x,2*pi-x)/baja,1); k=k**3*(k*(6*k-15)+10); s=-1+x/pi
        R=(r+d*s)*(1-k)+rb*k; P.append((R*sin(t),-R*cos(t)+dy*k,(h-inc*cos(t))*(1-k)+za*k))
    return np.array(P),n1
def radio_min(P):
    a,b,c=np.roll(P,1,0),P,np.roll(P,-1,0); A=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; return np.linalg.norm(a-b,axis=1)*np.linalg.norm(b-c,axis=1)*np.linalg.norm(c-a,axis=1)/(4*A+1e-9)
def marco(P,n1,D,t,kg,E=205000.,extra=()):
    N=len(P); ed=[(i,(i+1)%N) for i in range(N)]+[(0,n1)]+list(extra); d=D-2*t; A=pi/4*(D*D-d*d); I=pi/64*(D**4-d**4); J=2*I; G=E/2.6
    K=np.zeros((6*N,6*N)); loc=[]
    for a,b in ed:
        v=P[b]-P[a]; L=np.linalg.norm(v); x=v/L; up=np.array([0,0,1.]) if abs(x[2])<.95 else np.array([1.,0,0]); y=np.cross(up,x); y/=np.linalg.norm(y); z=np.cross(x,y); R=np.vstack([x,y,z]); T=np.kron(np.eye(4),R)
        k=np.zeros((12,12)); 
        def s(i,j,v): k[i,j]+=v; k[j,i]+= v if i!=j else 0
        for q,(i,j) in ((E*A/L,(0,6)),(G*J/L,(3,9))): s(i,i,q); s(j,j,q); s(i,j,-q)
        for u,w,g in ((1,5,1),(2,4,-1)):
            c=E*I/L**3; s(u,u,12*c); s(u+6,u+6,12*c); s(u,u+6,-12*c); s(u,w,g*6*c*L); s(u,w+6,g*6*c*L); s(u+6,w,-g*6*c*L); s(u+6,w+6,-g*6*c*L); s(w,w,4*c*L*L); s(w+6,w+6,4*c*L*L); s(w,w+6,2*c*L*L)
        ix=np.r_[6*a:6*a+6,6*b:6*b+6]; K[np.ix_(ix,ix)]+=T.T@k@T; loc.append((ix,k,T))
    F=np.zeros(6*N); w=np.array([1+.35*cos(2*pi*i/n1) for i in range(n1)]); w/=w.sum()   # algo mas de peso hacia adelante
    F[[6*i+2 for i in range(n1)]]-=kg*9.81*w
    fijo=[i for i in range(N) if P[i,2]<P[:,2].min()+1.5 and i>n1]; dof=np.setdiff1d(np.arange(6*N),np.concatenate([[6*i,6*i+1,6*i+2] for i in fijo])); u=np.zeros(6*N); u[dof]=np.linalg.solve(K[np.ix_(dof,dof)],F[dof]); S=np.zeros(N)
    for e,(ix,k,T) in enumerate(loc[:N]):
        f=k@(T@u[ix]); S[e]=max(np.hypot(f[4],f[5]),np.hypot(f[10],f[11]))*D/2/I+max(abs(f[0]),0)/A
    return u.reshape(-1,6),S
if __name__=='__main__':
    for b,rb,dy in((1.3,330,-90),(1.45,330,-110),(1.5,340,-130),(1.35,340,-100)):
        P,n=lazo(baja=b,rb=rb,dy=dy); r=radio_min(P); pie=P[P[:,2]<15.5]; print('bajada',b,rb,dy,'radio min',round(np.sort(r)[3]),'mm largo',round(np.linalg.norm(P-np.roll(P,1,0),axis=1).sum()),'apoyo y',pie[:,1].min().round(),pie[:,1].max().round())
        for D,g in((22,1.5),(28,3)):
            for kg in (80,120):
                u,S=marco(P,n,D,g,kg); print('  %s x %s %dkg  esfuerzo %.0f MPa  baja %.0f mm'%(D,g,kg,S.max(),-u[:n,2].min()))
