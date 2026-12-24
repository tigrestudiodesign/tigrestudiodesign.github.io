"""SOFT SYSTEMS: the nine materials rendered in Blender Cycles from the three Rhino library files (layers A and B of each swatch)."""
import sys; sys.path.insert(0,'/home/claude/shoes/sc'); _a=sys.argv; sys.argv=['x']
from kit import *
sys.argv=_a
import rhino3dm as r3,glob
F={k:glob.glob(f'/mnt/user-data/uploads/**/{k}_*_LIBRARY.3dm',recursive=True)[0] for k in('SS01','SS02','SS03')}
K=.004
def bev(m,rad):
    N=m.node_tree.nodes;L=m.node_tree.links;b=N['Principled BSDF']; e=N.new('ShaderNodeBevel'); e.samples=4; e.inputs['Radius'].default_value=rad*K; k=b.inputs['Normal']
    if k.links: L.new(e.outputs[0],k.links[0].from_node.inputs['Normal'])
    else: L.new(e.outputs[0],k)
    return m
def mats(code):
    f=code[:4]; O='FF5A1F'; G='2B2D31'
    if f=='SS01': return dict(A=bev(mat('A',O,.42,grain='noise',gs=.08,scale=900),.22),B=bev(mat('B',G,.6,grain='noise',gs=.15,scale=900),.2))
    if f=='SS02': return dict(A=bev(mat('A',O,.5),.3),B=mat('B','3A3C41',.95,sheen=.5,grain='weave',gs=.9,scale=420,dist=.0009))
    return dict(A=bev(mat('A',O,.45,sss=.12),.12),B=bev(mat('B',G,.65,grain='noise',gs=.15,scale=900),.2))
def load(code,M,at=(0,0,0),rot=0,tilt=0):
    from mathutils import Matrix
    m=r3.File3dm.Read(F[code[:4]]); V={'A':[],'B':[]}; Q={'A':[],'B':[]}; c={'A':0,'B':0}
    for o in m.Objects:
        p=m.Layers[o.Attributes.LayerIndex].FullPath
        if code not in p or not isinstance(o.Geometry,r3.Mesh): continue
        k=p[-1]; g=o.Geometry; v=np.array([(q.X,q.Y,q.Z) for q in g.Vertices]); f=[]
        if code=='SS02-B' and k=='A': v[:,2]+=(v[:,2]>v[:,2].mean())*len(V['A'])*.006   # crossing lines share one top face: part them so they do not flicker
        for i in range(len(g.Faces)):
            a=[g.Faces[i][q_] for q_ in range(4)]; f.append(a[:3]); 
            if a[2]!=a[3]: f.append((a[0],a[2],a[3]))
        if code=='SS02-B' and k=='A':   # the file fans its concave tops: cut them again as clean polygons
            import mapbox_earcut as me; from shapely.geometry import LineString; from shapely.ops import polygonize,unary_union
            fa=np.array(f); top=v[:,2]>v[:,2].max()-1e-3; S=set()
            for q0 in fa[~top[fa].all(1)]:
                for a0,b0 in((0,1),(1,2),(2,0)):
                    a1,b1=q0[a0],q0[b0]
                    if top[a1] and top[b1]: pa,pb=tuple(np.round(v[a1,:2],4)),tuple(np.round(v[b1,:2],4)); S.add((min(pa,pb),max(pa,pb))) if pa!=pb else None
            G=unary_union(list(polygonize(unary_union([LineString(x) for x in S])))); zt=v[:,2].max(); f=fa[~top[fa].all(1)]
            for g_ in(G.geoms if hasattr(G,'geoms') else [G]):
                xy=np.array(g_.exterior.coords)[:-1]; n0=len(v); v=np.vstack([v,np.c_[xy,np.full(len(xy),zt)]]); nf=me.triangulate_float64(xy,np.array([len(xy)],np.uint32)).reshape(-1,3).astype(int); q1,q2,q3_=xy[nf[:,0]],xy[nf[:,1]],xy[nf[:,2]]; e1=q2-q1; e2=q3_-q1; sg_=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; nf[sg_<0]=nf[sg_<0][:,::-1]; f=np.vstack([f,nf+n0]); print('top',len(xy),round(g_.area,1),round(abs(sg_).sum()/2,1))
        V[k].append(v); Q[k].append(np.array(f)+c[k]); c[k]+=len(v)
    al=np.vstack(V['A']+V['B']); ce=(al.min(0)+al.max(0))/2; ce[2]=al[:,2].min(); T=Matrix.Translation(at)@Matrix.Rotation(rot,4,'Z')@Matrix.Rotation(tilt,4,'X'); out=[]
    for k in 'AB':
        if V[k]: o=mesh(code+k,(np.vstack(V[k])-ce)*K,np.vstack(Q[k]),M[k],30); o.matrix_world=T; out.append(o)
    return out
def stage(bg,c,l,k=1):
    a=math.atan2(c[1]-l[1],c[0]-l[0]); sweep(mat('BG',bg,.55),a,z=-.0002,depth=.9,R=.9); world(bg,.12); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); C=Vector(c)
    area(C+s*.80+d*.15+Vector((0,0,.55)),C,.35,.5,8*k); area(C-s*.9-d*.2+Vector((0,0,.3)),C,.1,.8,1.6*k,(.92,.96,1)); area(C+d*.7-s*.3+Vector((0,0,.5)),C,.8,.1,4.5*k,(1,.97,.93)); area(C+d*1.4+Vector((0,0,1.4)),C+d*2+Vector((0,0,.4)),1.3,.5,7*k)
ALL=dict(zip('ss01-a_mesh_fine ss01-b_mesh_standard ss01-c_mesh_plated ss02-a_skin_voronoi ss02-b_skin_field_lines ss02-c_skin_image ss03-a_core_lattice ss03-b_core_honeycomb ss03-c_core_one_line'.split(),['SS01-A','SS01-B','SS01-C','SS02-A','SS02-B','SS02-C','SS03-A','SS03-B','SS03-C']))
def one(n,test):
    reset(); c=ALL[n]; load(c,mats(c)); t=(0,0,.012 if c[:4]=='SS03' else .002); l=(.34,-.50,.36); stage('E4E1DB',t,l); cam(l,t,64); render(f'/home/claude/w3/{"test" if test else "out2"}/{n}.png',test,w=1400,h=933,spp=26,exp=-.05)
def hero(test):
    reset(); z=0
    load('SS03-A',mats('SS03'),(0,0,0),0); load('SS01-B',mats('SS01'),(0,0,.125),0); load('SS02-C',mats('SS02'),(0,0,.215),0)
    t=(0,0,.104); l=(.50,-.62,.42); stage('E4E1DB',t,l,1.25); cam(l,t,55); render(f'/home/claude/w3/{"test" if test else "out2"}/ss_hero.png',test,w=1600,h=1066,spp=26,exp=-.05)
if __name__=='__main__':
    test=len(sys.argv)>2
    for n in sys.argv[1].split(','): hero(test) if n=='hero' else one(n,test)
