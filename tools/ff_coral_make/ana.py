import json,numpy as np
from shapely.geometry import Polygon,Point
from scipy.spatial import cKDTree
D=json.load(open('coral.json'))
res={}
for k,v in D.items():
    P=np.c_[v['x'],v['y']]
    n=len(P);pts=[]
    for i in range(n):
        p0=(P[i-1]+P[i])/2;c=P[i];p1=(P[i]+P[(i+1)%n])/2
        for t in (0,.5):
            pts.append((1-t)**2*p0+2*(1-t)*t*c+t*t*p1)
    Q=np.array(pts)
    w=np.ptp(Q[:,0]);h=np.ptp(Q[:,1]);s=110/max(w,h)
    Q=(Q-Q.min(0))*s
    poly=Polygon(Q)
    print(k,'valid',poly.is_valid,'bbox mm',round(w*s,1),round(h*s,1),'area',round(poly.area),'perim',round(poly.length),'scale',round(s,4))
    seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[Q,Q[:1]],axis=0),axis=1))][:-1]
    L=poly.length
    T=cKDTree(Q);pairs=T.query_pairs(8.0,output_type='ndarray')
    da=np.abs(seg[pairs[:,0]]-seg[pairs[:,1]]);da=np.minimum(da,L-da)
    dist=np.linalg.norm(Q[pairs[:,0]]-Q[pairs[:,1]],axis=1)
    m=da>3*dist+6
    pp=pairs[m];dd=dist[m]
    mid=(Q[pp[:,0]]+Q[pp[:,1]])/2
    inside=np.array([poly.contains(Point(*x)) for x in mid])
    gi=int(np.argmin(np.where(~inside,dd,1e9)));wi=int(np.argmin(np.where(inside,dd,1e9)))
    gap=float(dd[gi]);web=float(dd[wi])
    print('  smallest air gap mm',round(gap,2),'thinnest branch mm',round(web,2))
    res[k]=dict(Q=Q.tolist(),w=w*s,h=h*s,area=poly.area,perim=poly.length,gap=gap,web=web,gap_pts=[Q[pp[gi,0]].tolist(),Q[pp[gi,1]].tolist()],web_pts=[Q[pp[wi,0]].tolist(),Q[pp[wi,1]].tolist()])
json.dump(res,open('parts.json','w'))
