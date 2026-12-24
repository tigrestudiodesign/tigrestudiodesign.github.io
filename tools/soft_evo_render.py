"""SOFT SYSTEMS EVO: the SS03-A armrest (E3 lattice, three TPU zones) in studio light and set in a concept EV door card. Blender Cycles.
Geometry: SS03-A_EVO_E3_{SIGNAL,OXIDE,GLACIER}.glb, unchanged. The door card is modelled here, only as context."""
import sys; sys.path.insert(0,'/home/claude/shoes/sc'); _a=sys.argv; sys.argv=['x']
from kit import *
sys.argv=_a
import trimesh,glob
from mathutils import Matrix
K=4   # 1 m of part = 4 scene units
CW=dict(signal=dict(soft='54575E',mid='FF4A12',firm='FFB62E',skin='1B1C1F',bg='E4E1DB'),oxide=dict(soft='5E5450',mid='BE1E33',firm='E8933A',skin='1F1A19',bg='DDD3C9'),glacier=dict(soft='7C8893',mid='5FC0EE',firm='F1F6F9',skin='2B3238',bg='DDE4E9'))
def part(cw,at=(0,0,0),rot=0):
    f=glob.glob(f'/mnt/user-data/uploads/**/SS03-A_EVO_E3_{cw.upper()}.glb',recursive=True)[0]; s=trimesh.load(f,process=False); C=CW[cw]; T=Matrix.Translation(at)@Matrix.Rotation(rot,4,'Z')
    for n,g in s.geometry.items():
        z=n.split('_')[-1].lower(); v=np.array(g.vertices); v=np.c_[v[:,0]-.12,-v[:,2]-.04,v[:,1]]*K
        m=mat(cw+z,C[z],.46 if z!='skin' else .6,sss=.08 if z in('mid','firm') else 0,grain='noise',gs=.10,scale=700,spec=.5)
        o=mesh(n,v,np.array(g.faces),m,60); o.matrix_world=T
def stage(bg,c,l,k=1):
    a=math.atan2(c[1]-l[1],c[0]-l[0]); sweep(mat('BG',bg,.6),a,z=-.0006,depth=2.2,R=2.2); world(bg,.16); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); C=Vector(c)
    area(C+s*1.9+d*.5+Vector((0,0,1.3)),C,.8,1.3,62*k); area(C-s*2.1-d*.3+Vector((0,0,.7)),C,.25,1.9,13*k,(.92,.96,1)); area(C+d*1.7-s*.6+Vector((0,0,1.2)),C,2,.25,36*k,(1,.97,.93)); area(C-d*2.4-s*.5+Vector((0,0,.9)),C,1.6,1.0,16*k); area(C+d*3.2+Vector((0,0,3.2)),C+d*4.6+Vector((0,0,.8)),3,1.2,46*k)
def rrect(L,W,r,n=20):
    P=[]
    for cx,cy,a0 in((L/2-r,W/2-r,0),(-L/2+r,W/2-r,90),(-L/2+r,-W/2+r,180),(L/2-r,-W/2+r,270)):
        for a in np.radians(np.linspace(a0,a0+90,n)): P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return np.array(P)
def ring(name,L,W,r,w,h,z,m):   # frame with a rounded section around the part
    sec=[(0,0),(0,h*.7),(w*.12,h*.92),(w*.35,h),(w*.65,h),(w*.88,h*.92),(w,h*.7),(w,0)]; V=[];F=[]; n=None
    for off,zz in sec: p=rrect(L+2*off,W+2*off,r+off); n=len(p); V+=[(x,y,z+zz) for x,y in p]
    for i in range(len(sec)-1):
        for j in range(n): k=(j+1)%n; F.append((i*n+j,(i+1)*n+j,(i+1)*n+k,i*n+k))
    return mesh(name,V,F,m,50)
def fillet(P,n=14):   # polyline of (y,z,r) with rounded corners, same point count every time
    out=[P[0][:2]]
    for i in range(1,len(P)-1):
        A,B,C=[np.array(q[:2],float) for q in P[i-1:i+2]]; r=P[i][2]; u=(A-B)/np.linalg.norm(A-B); v=(C-B)/np.linalg.norm(C-B); t=min(r,.48*np.linalg.norm(A-B),.48*np.linalg.norm(C-B)); a=B+u*t; c=B+v*t
        for s in np.linspace(0,1,n): out.append(tuple((1-s)**2*a+2*s*(1-s)*B+s*s*c))
    out.append(P[-1][:2]); return np.array(out)
def loft(name,prof,X,m,sharp=60):
    rows=[fillet(prof(x)) for x in X]; n=len(rows[0]); V=[(x,y,z) for x,r in zip(X,rows) for y,z in r]; F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(X)-1) for j in range(n-1)]
    return mesh(name,V,F,m,sharp)
def door():
    X=np.linspace(-4,4,161); sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    fab=mat('fab','5A5E65',.95,sheen=.6,grain='weave',gs=.8,scale=150,dist=.0016); soft=mat('soft','CFC8BC',.62,grain='leather',gs=.22,scale=95,dist=.0012); low=mat('low','5A5E65',.7,grain='noise',gs=.2,scale=300,dist=.001); met=mat('met','C9CBCE',.26,1); blk=mat('blk','101114',.35); glow=mat('glow','FF5A1F',.5,emit='FF5A1F',es=1.6)
    nose=lambda x:-.27+.13*sm(x,.75,1.7)+.05*sm(-x,.75,2.4); up=lambda x:.10*sm(x,.65,2.2)   # the ledge narrows and climbs toward the front
    loft('upper',lambda x:[(.62,1.25,0),(.44,1.18,.10),(.40,.62+up(x),.12),(.345,.40+up(x),0)],X,fab)
    loft('gapU',lambda x:[(.345,.40+up(x),0),(.40,.392+up(x),.004),(.40,.376+up(x),.004),(.345,.368+up(x),0)],X,blk)
    c=bpy.data.curves.new('g','CURVE'); c.dimensions='3D'; c.bevel_depth=.0075; sp=c.splines.new('POLY'); sp.points.add(len(X)-1)
    for p,x in zip(sp.points,X): p.co=(x,.35,.384+up(x),1)
    c.materials.append(glow); link(bpy.data.objects.new('g',c))
    loft('ledge',lambda x:[(.345,.368+up(x),0),(.30,.0+up(x),.11),(nose(x),0+up(x),.05),(nose(x)-.012,-.15+up(x),.09),(.16,-.32+up(x)*.5,.16),(.27,-.40+up(x)*.4,0)],X,soft)
    loft('gapL',lambda x:[(.27,-.40+up(x)*.4,0),(.32,-.405+up(x)*.4,.004),(.32,-.421+up(x)*.4,.004),(.272,-.426+up(x)*.4,0)],X,blk)
    loft('lower',lambda x:[(.272,-.426+up(x)*.4,0),(.24,-.70,.2),(.30,-1.5,.1),(.34,-2.2,0)],X,low)
    ring('frame',.96+.012,.32+.012,.112+.006,.013,.022,-.002,met)
    for i in range(3):   # window switches ahead of the armrest
        x=.70+i*.105; z=up(x); o=box('sw',(x,.03,z+.010),(.082,.15,.030),blk,.011); o.rotation_euler=(0,-.05,0)
    b=box('cup',(.93,.372,.56+up(.98)),(.46,.05,.17),blk,.024); l=box('lev',(.905,.338,.56+up(.98)),(.36,.028,.062),met,.013)
def go(n,test):
    reset(); O=f'/home/claude/w3/{"evot" if test else "evo"}/{n}.png'
    if n in CW: t=(.0,0,.045); l=(-1.05,-2.15,1.12); part(n); stage(CW[n]['bg'],t,l); cam(l,t,88); return render(O,test,1600,998,spp=30,exp=.0)
    if n=='detail': t=(-.235,-.02,.085); l=(-1.02,-1.02,.52); part('signal'); stage(CW['signal']['bg'],(0,0,.05),l); cam(l,t,72,fstop=11*.35,focus=(-.27,-.09,.10)); return render(O,test,1600,1179,spp=36)
    if n=='edge': t=(.23,-.10,.055); l=(1.05,-.98,.34); part('glacier'); stage(CW['glacier']['bg'],(0,0,.05),l); cam(l,t,80,fstop=4,focus=(.36,-.15,.05)); return render(O,test,1600,1000,spp=36)
    if n=='family': 
        for c,y in(('glacier',.50),('signal',0),('oxide',-.50)): part(c,(0,y,0))
        t=(.03,-.10,-.03); l=(-1.75,-2.3,2.35); stage('E4E1DB',t,l,1.5); cam(l,t,65); return render(O,test,1920,1080,spp=30)
    if n=='door':
        door(); part('signal',(0,0,.004)); world('DDE3EA',.30); t=(.20,.08,.21); l=(-1.0,-2.5,1.22); cam(l,t,53)
        area((-2.2,-1.6,2.6),(0,0,0),1.4,1.4,95); area((2.6,-1.3,1.7),(.3,.1,.1),.4,2,40,(.9,.95,1)); area((0,.9,2.3),(0,-.1,0),3.4,.5,60,(1,.96,.9)); area((-.4,-3,.0),(0,.2,-.7),2.5,.7,14)
        return render(O,test,1920,1080,spp=36)
if __name__=='__main__':
    for n in sys.argv[1].split(','): go(n,len(sys.argv)>2)
