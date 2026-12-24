"""PANTERA BB-01, resolved: carved claw-gill midsole with stitched foxing, rubber cup with lateral outrigger, herringbone tread with a pivot disc."""
import sys; sys.path[:0]=['/home/claude/shoes/w','/home/claude/shoes/x']
import os; os.chdir('/home/claude/shoes/w')
_a=sys.argv; sys.argv=['x']
import pantera as Pn
from irbis2 import *
import irbis2 as X2
sys.argv=_a
import inspect,textwrap
import shapely.geometry as sg, shapely.ops as so
CW2=Pn.CW; CW2['home'].update(out='2B2D31',ac='FF5A1F',bg='D5D3CE'); CW2['away'].update(out='FF5A1F',ac='232428',bg='4B4E55')
UP=('BODY','TONGUE','MUDGUARD','COUNTER','COLLAR','FACING','FLASH','BACK')
_src=inspect.getsource(X2.lugs); _i=_src.index('    def body('); _j=_src.index("    rb=mat('LG'")
_b=_src[_i:_j].replace("dr=.95)","dr=.95,es=1.)").replace("X+nn*(ins if k>3 else -ins)","X+nn*es*(ins if k>3 else -ins)").replace("f1=bm.faces.new([bm.verts[(k-1)*M+x] for x in range(M)]); f2=bm.faces.new([bm.verts[x] for x in range(M)]); bmesh.ops.triangulate(bm,faces=[f1,f2]);","[bm.faces.new([bm.verts[(k-1)*M+int(x)] for x in q3]) for q3 in __import__('mapbox_earcut').triangulate_float64(Q[-1][:,:2].copy(),np.array([M],np.uint32)).reshape(-1,3)];")
assert 'earcut' in _b and 'es*(' in _b
ns=dict(globals()); exec('def mk(gy):\n'+_b+'    return body\n',ns); mk=ns['mk']
D=2.6
def sole_bb(c,T):
    d=np.load('/home/claude/shoes/x/feather.npz'); P=d['P'];no=d['no'];n=len(P); y=P[:,1]; zb=P[:,2]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; Ls=s[-1]
    lat=sst(-no[:,0],.2,.8)            # 1 on the lateral side
    xs=np.sign(np.median([o_ for o_ in [1]])); 
    wrap=np.interp(y,[0,50,120,200,255,287],[13,11,8.5,8.5,10.5,14]); zt=gf(zb+wrap,40,mode='wrap'); gy=ground(zb,y); zg=gy(y); arch=np.exp(-((y-112)/22)**4); zbs=zg+D+1.4*arch
    rise=np.interp(y,[0,18,50,110,250,268,287],[9,7,4,3.6,4,8,13])+7.5*lat*np.exp(-((y-206)/26)**4); zs=gf(np.minimum(zbs+rise,zt-6.5),26,mode='wrap')
    def surf(z):
        o=np.zeros(n)
        for i in range(0,n,4):
            p=Vector((*(P[i,:2]+no[i]*25),z[i]))*.001; h=T.ray_cast(p,Vector((*(-no[i]),0)),.05); o[i:i+4]=25-h[3]*1000 if h[0] else np.nan
        o[np.isnan(o)]=np.nanmedian(o); return gf(o,26,mode='wrap')
    qs=[0,.25,.5,.75,1.]; SF=np.array([surf(zt-q*wrap) for q in qs]); SF[-1]=np.maximum(SF[-1],.6); SF[1:]=np.maximum(SF[1:],SF[:1]); SF=np.maximum(SF,np.r_[SF[1:]-1.2,SF[-1:]]); st=SF[0]; H=zt-zs; out_=2.6*lat*np.exp(-((y-206)/30)**4)
    R=[(st-1.5,zt-4)]
    for q in np.linspace(math.pi,0,14)[:-1]: R.append((st+.2+1.2+1.2*np.cos(q),zt+1.2*np.sin(q)-1.2))
    dir_=np.sign(np.gradient(y)); zone=np.maximum(np.exp(-((y-52)/38)**6),np.exp(-((y-212)/44)**6)); pit=11.5; ii=np.arange(n)
    for u in np.linspace(0,1,170):
        z=zt-1.2-(H-1.2)*u; h=zt-z; a=np.clip(h/(wrap+.01),0,1); x_=a*4; k_=np.minimum(x_.astype(int),3); fr=x_-k_; base=SF[k_,ii]*(1-fr)+SF[k_+1,ii]*fr+.35
        w=2.7+(2.2+out_)*u**1.2-1.3*np.sin(np.pi*u)*sst(H,12,22)
        g=-.8*np.exp(-((h-4.4)/.62)**2)-.55*np.exp(-((h-7.4)/.40)**2)*sst(H,11,14)
        f=sst(h-8.8,0,1.6)*sst(z-zs-1.4,0,1.8)*zone
        t=((y+(z-zs)*1.05)/pit)%1; cl=np.where(t<.62,sst(t,0,.62),1-sst(t,.62,.80))      # raked gills: slow ramp, sharp drop
        g+=f*(2.0*cl-1.5); R.append((base+w+g,z))
    e=gf(R[-1][0],8,mode='wrap'); R[-1]=(e,R[-1][1])
    for q in np.linspace(0,math.pi/2,6)[1:]: R.append((e-.7*np.sin(q),zs-.35*(1-np.cos(q))))
    R.append((e-3,zs-.4)); mid=np.stack([np.c_[P[:,:2]+no*r[:,None],z] for r,z in R])
    O=[(e-3,zs-.5),(e-.8,zs-.5)]
    for q in np.linspace(0,math.pi/2,6): O.append((e-.4+1.1*np.sin(q),zs-.5-.8*(1-np.cos(q))))
    ho=zs-1.3-zbs; hi=sst(ho,3.5,6)
    for u in np.linspace(0,1,44)[1:]:
        z=zs-1.3-(ho-1.2)*u; O.append((e+.7+.3*np.sin(np.pi*u)-.8*u*u-.6*hi*(np.abs(np.sin(np.pi*(z-zbs)/2.6))**6),z))
    e2=O[-1][0]
    for q in np.linspace(0,math.pi/2,7)[1:]: O.append((e2-1.2*(1-np.cos(q)),zbs+1.2-1.2*np.sin(q)))
    ou=np.stack([np.c_[P[:,:2]+no*r[:,None],z] for r,z in O])
    def rings(name,Q,m,cap):
        import bmesh; k=len(Q); i,j=np.meshgrid(np.arange(k-1),np.arange(n),indexing='ij'); i=i.ravel();j=j.ravel(); jj=(j+1)%n; o=mesh(name,Q.reshape(-1,3)*.001,np.c_[i*n+j,i*n+jj,(i+1)*n+jj,(i+1)*n+j],m,48); bm=bmesh.new(); bm.from_mesh(o.data)
        if cap: under(bm,Q[-1])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    rings('SOLE_mid',mid,mat('SOm',c['sole'],rough=.5,sss=.1,grain='noise',gs=.16,scale=2600,dist=.0001),False); rb=mat('SOo',c['out'],rough=.45,grain='noise',gs=.2,scale=1800,dist=.0001); ac=mat('SOa',c['ac'],rough=.45,grain='noise',gs=.2,scale=1800,dist=.0001); rings('SOLE_out',ou,rb,True); lid('SOLE_out_lid',ou[1]+np.array([0,0,.05]),rb)
    # stitches
    src=inspect.getsource(X2.sole); i0=src.index("    k=min(range(len(R))"); exec(textwrap.dedent(src[i0:]),dict(globals(),R=R,zt=zt,mid=mid,no=no,c=dict(st=c['O']),n=n))
    # herringbone blocks, split by a flex groove, round a pivot disc under the ball of the foot
    body=mk(gy); E=P[:,:2]+no*(e+.6)[:,None]; poly=sg.Polygon(E).buffer(0); base=lambda y: gy(y)+D+1.4*np.exp(-((y-112)/22)**4); inn=poly.buffer(-3.2); pc=poly.intersection(sg.box(-90,206,90,210)).centroid; pv=sg.Point(pc.x+(4 if P[np.argmax(lat),0]<0 else -4),208)
    keep=inn.difference(pv.buffer(17)).difference(sg.box(-90,92,90,134)).difference(sg.LineString([(-90,176),(90,170)]).buffer(1.6)).difference(sg.LineString([(-90,241),(90,247)]).buffer(1.6)).difference(sg.LineString([(-90,48),(90,48)]).buffer(1.6)); up=lambda X: base(X[:,1])+.5
    zz=np.arange(-90,91,7.5)
    for y0 in np.arange(-10,300,6.1):
        l=sg.LineString([(x,y0+(3.4 if k%2 else -3.4)) for k,x in enumerate(zz)]).buffer(1.55,cap_style=2,join_style=2)
        g=l.intersection(keep)
        for g in(g.geoms if hasattr(g,'geoms') else [g]):
            if g.geom_type=='Polygon' and g.area>14: body(g,up,rb,dr=.3,name='LUG',tip=0,es=.38)
    for r0,r1,m in((0,6.5,ac),(8.6,11.0,rb),(13,15.4,rb)):
        q=pv.buffer(r1,quad_segs=32)
        if r0:
            for k in range(3):
                w=sg.Polygon([pv.coords[0]]+[(pv.x+40*math.cos(a),pv.y+40*math.sin(a)) for a in np.linspace(k*2.094+.12,(k+1)*2.094-.12,20)]); body(q.difference(pv.buffer(r0,quad_segs=32)).intersection(w),up,m,dr=.3,es=.4)
        else: body(q,up,m,dr=.3,es=.4)
    from shapely import affinity as af
    TT=sg.Polygon([(4,4),(24,4),(24,10),(17,10),(17,24),(11,24),(11,10),(4,10)]); pa=poly.intersection(sg.box(-90,108,90,116)).centroid; body(af.translate(af.scale(af.translate(TT,-14,-14),1.1,-1.1,origin=(0,0)),pa.x,112),up,ac,dr=.3,tip=1.2,es=.45)
def shoe(c):
    Pn.shoe(c)
    for o in list(bpy.data.objects):
        if o.name.startswith(('MIDSOLE','OUTSOLE','CAP')): bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if m.name=='LA':
            for x in m.node_tree.nodes:
                if x.type=='BUMP': x.inputs['Strength'].default_value=.25
    sole_bb(c,bvh(UP))
Vb={'hero':((-.66,.62,.205),(.004,.142,.066),84),'collar':((-.33,-.22,.23),(.0,.060,.085),74),'lace':((-.22,.36,.25),(-.006,.140,.075),74),'side':((-.92,.16,.10),(.004,.142,.063),94),'fore':((-.40,.36,.10),(-.03,.205,.028),92),'tread':((0,0,0),(0,0,0),104)}
def light(c,l,t,k,tread):
    X2.light(c,l,t,k,False,tread)
def go(cw,v,test=False,out=None):
    c=CW2[cw]; reset(); shoe(c); l,t,f=Vb[v]
    if v=='tread':
        tip_side(); C0=np.vstack([wverts(o)[::20] for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('LUG')]); m_=(C0.min(0)+C0.max(0))/2; l=tuple(m_+np.array([-.95,.10,.20])); t=tuple(m_+np.array([0,0,-.002]))
    X2.GZ=zmin()-.0002; light(c,l,t,1.35 if cw=='away' else 1,v=='tread'); cam(l,t,f,9 if v in('collar','lace','fore') else None,t); render(out or f'/home/claude/w3/{"test" if test else "out2"}/pan_{cw}_{v}.png',test,spp=24,exp=-.08)
if __name__=='__main__':
    for v in sys.argv[2].split(','): go(sys.argv[1],v,len(sys.argv)>3)
