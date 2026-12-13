import json,numpy as np,subprocess,os,sys
from matplotlib.path import Path
g=json.load(open('/home/claude/site/repo/talus/geo.json'))
xs=np.array(g['xs']);zb=np.array(g['zb']);zt=np.array(g['zt'])
poly=Path(np.array(g['outline']))
D=4.0;NZ=6
X=np.arange(-4,272,D);Y=np.arange(-52,52,D)
cells=[(i,j) for i in range(len(X)-1) for j in range(len(Y)-1) if poly.contains_point(((X[i]+X[i+1])/2,(Y[j]+Y[j+1])/2))]
nid={};nodes=[]
def node(i,j,k):
    key=(i,j,k)
    if key not in nid:
        x,y=X[i],Y[j];b=np.interp(x,xs,zb);t=np.interp(x,xs,zt)
        nid[key]=len(nodes)+1;nodes.append((x,y,b+(t-b)*k/NZ))
    return nid[key]
els=[]
for (i,j) in cells:
    for k in range(NZ):
        n=[node(i,j,k),node(i+1,j,k),node(i+1,j+1,k),node(i,j+1,k),node(i,j,k+1),node(i+1,j,k+1),node(i+1,j+1,k+1),node(i,j+1,k+1)]
        els.append((n,i,j,k))
BW=60*9.81
G=lambda x,y,cx,cy,s:np.exp(-((x-cx)**2+(y-cy)**2)/(2*s*s))
# medial side = -y (arch cut-in)
phases={
 'heel':dict(F=1.6*BW,contact=lambda x:x<115,p=lambda x,y:G(x,y,40,2,17)+.35*G(x,y,70,8,16)),
 'mid':dict(F=2.5*BW,contact=lambda x:(x>2)&(x<240),p=lambda x,y:.8*G(x,y,45,2,18)+.45*G(x,y,115,18,16)+.9*G(x,y,190,-28,14)+.8*G(x,y,182,30,14)+.5*G(x,y,195,0,14)),
 'toe':dict(F=1.8*BW,contact=lambda x:(x>150)&(x<258),p=lambda x,y:1.0*G(x,y,192,-28,13)+.55*G(x,y,184,28,13)+.6*G(x,y,198,0,13)+.9*G(x,y,240,-18,10)),
}
E_mod=4.0;nu=0.25
for ph,P in phases.items():
    top=[(e,i,j) for (n,i,j,k) in [(None,)+t[1:] if False else (t[0],t[1],t[2],t[3]) for t in els] for e in [0]]  # placeholder
    tops=[(idx+1,i,j) for idx,(n,i,j,k) in enumerate(els) if k==NZ-1]
    w=np.array([P['p']((X[i]+X[i+1])/2,(Y[j]+Y[j+1])/2) for _,i,j in tops])
    w=w/(w.sum()*D*D)*P['F']   # MPa (N/mm2), approx projected area
    f=open(ph+'.inp','w')
    f.write('*NODE\n'+''.join(f'{q},{a:.3f},{b:.3f},{c:.3f}\n' for q,(a,b,c) in enumerate(nodes,1)))
    f.write('*ELEMENT,TYPE=C3D8,ELSET=FOAM\n'+''.join(f'{q},'+','.join(map(str,n))+'\n' for q,(n,i,j,k) in enumerate(els,1)))
    base=[nid[(i,j,0)] for (i,j,k) in nid if k==0 and P['contact'](X[i]) and np.interp(X[i],xs,zb)<{'heel':14,'mid':8,'toe':20}[ph]]
    f.write('*NSET,NSET=BASE\n'+''.join(f'{b}\n' for b in base))
    f.write(f'*MATERIAL,NAME=LAT\n*ELASTIC\n{E_mod},{nu}\n*SOLID SECTION,ELSET=FOAM,MATERIAL=LAT\n*BOUNDARY\nBASE,1,3\n*STEP\n*STATIC\n*DLOAD\n')
    f.write(''.join(f'{e},P2,{v:.5f}\n' for (e,_,_),v in zip(tops,w) if v>1e-5))
    f.write('*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n')
    f.close()
json.dump(dict(X=X.tolist(),Y=Y.tolist(),NZ=NZ,cells=cells,nodes=nodes,keys=[list(k) for k in nid],ids=list(nid.values())),open('mesh.json','w'))
print(len(nodes),len(els))
