import json,numpy as np,itertools,sys
from shapely.geometry import Polygon
from shapely import affinity
R=json.load(open('parts.json'))
base={k:Polygon(v['Q']).simplify(0.12) for k,v in R.items()}
def rot(p,a):
    q=affinity.rotate(p,a,origin='centroid');b=q.bounds
    return affinity.translate(q,-b[0],-b[1])
def mindx(p,q,gap):  # q placed right of p: smallest x offset with dist>=gap (y aligned at same baseline)
    lo,hi=0,p.bounds[2]+gap+1
    for _ in range(22):
        m=(lo+hi)/2
        if p.distance(affinity.translate(q,m,0))>=gap: hi=m
        else: lo=m
    return hi
def layout(ra,rb,W,H,gap,margin,kinds=('circle','free')):
    A=rot(base[kinds[0]],ra);B=rot(base[kinds[1]],rb)
    seq=[A,B]
    d1=mindx(A,B,gap);d2=mindx(B,A,gap)
    # one row
    def row(x0,y0):
        out=[];x=x0;i=0
        while True:
            p=seq[i%2];q=affinity.translate(p,x,y0)
            if q.bounds[2]>W-margin: break
            out.append((i%2,q));x+= d1 if i%2==0 else d2;i+=1
        return out
    best=None
    r0=row(margin,margin)
    for ox in np.linspace(0,d1+d2,9):
        # find min dy
        lo,hi=0,max(A.bounds[3],B.bounds[3])+gap+1
        probe=row(margin+ox,0)
        for _ in range(20):
            m=(lo+hi)/2
            ok=all(a[1].distance(affinity.translate(b[1],0,margin+m))>=gap for a in r0 for b in probe if abs(a[1].centroid.x-b[1].centroid.x)<150)
            if ok: hi=m
            else: lo=m
        dy=hi
        parts=[];k=0
        while True:
            xo=margin+(ox if k%2 else 0)
            yy=margin+k*dy
            rr=row(xo,yy)
            rr=[r for r in rr if r[1].bounds[3]<=H-margin and r[1].bounds[0]>=margin]
            if not rr: break
            parts+=rr;k+=1
            if margin+(k)*dy>H: break
        # check all pairwise
        if best is None or len(parts)>len(best[0]): best=(parts,ra,rb,ox,dy)
    return best
def search(W,H,gap,margin,kinds,step=45):
    best=None
    for ra in range(0,360,step):
        for rb in range(0,360,step):
            b=layout(ra,rb,W,H,gap,margin,kinds)
            if best is None or len(b[0])>len(best[0]): best=b
    return best
def verify(parts,gap,W,H,margin):
    for i,j in itertools.combinations(range(len(parts)),2):
        if parts[i][1].distance(parts[j][1])<gap-1e-6: return False
    return all(p[1].bounds[0]>=margin-1e-6 and p[1].bounds[1]>=margin-1e-6 and p[1].bounds[2]<=W-margin+1e-6 and p[1].bounds[3]<=H-margin+1e-6 for p in parts)
out={}
jobs={'proof':(600,400,4,10,('circle','free')),'acrylic':(1220,610,4,10,('circle','circle')),'alu':(1220,610,6,15,('free','free'))}
for name,(W,H,gap,mg,kinds) in jobs.items():
    b=search(W,H,gap,mg,kinds)
    parts=b[0];ok=verify(parts,gap,W,H,mg)
    area=sum(p[1].area for p in parts)
    print(name,len(parts),'parts  kinds',[p[0] for p in parts].count(0),[p[0] for p in parts].count(1),'yield %.1f%%'%(100*area/(W*H)),'rot',b[1],b[2],'valid',ok)
    out[name]=dict(W=W,H=H,gap=gap,margin=mg,kinds=kinds,yield_=area/(W*H),n=len(parts),parts=[dict(k=p[0],xy=list(p[1].exterior.coords)) for p in parts])
json.dump(out,open('nest.json','w'))
