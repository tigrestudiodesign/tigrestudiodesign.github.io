"""Exploded views of PANTERA BB-01 and IRBIS TR-01 (Blender Cycles). Needs the kit, geometry scripts and meshes kept in Drive: LAB / PANTERA BB-01 and LAB / IRBIS TR-01."""
import sys; which=sys.argv[1]; test=len(sys.argv)>2; sys.argv=['x']
sys.path[:0]=['/home/claude/shoes/w','/home/claude/shoes/x']
import os; os.chdir('/home/claude/shoes/w')
from pantera import *
import json
from bpy_extras.object_utils import world_to_camera_view as wv
reset()
def smooth_rim(o,it=60):
    import bmesh
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-6); E=[e for e in bm.edges if len(e.link_faces)==1]; nb={}
    for e in E:
        a,b=e.verts; nb.setdefault(a,[]).append(b); nb.setdefault(b,[]).append(a)
    R=[v for v in nb if len(nb[v])==2]
    ring=set(R); near=set(R)
    for _ in range(5): near|={e.other_vert(v) for v in list(near) for e in v.link_edges}
    near-=ring
    for k in range(it):
        q={v:(v.co*.4+(nb[v][0].co+nb[v][1].co)*.3) for v in R}
        for v,c in q.items(): v.co=c
        if k%4==0:
            q={v:(v.co*.4+sum((e.other_vert(v).co for e in v.link_edges),Vector())*(.6/len(v.link_edges))) for v in near}
            for v,c in q.items(): v.co=c
    bm.to_mesh(o.data); bm.free()
def mv(pre,d,tag=None):
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith(pre): o.location=Vector(o.location)+Vector(d)*.001
GR={}
if which=='pantera':
    import pantera2 as p2; c=CW['home']; p2.shoe(c)
    for o in list(bpy.data.objects):
        if o.name.startswith(('STITCH',)) or o.name.rsplit('_',1)[0] in G['R'] or o.name in G['R']: bpy.data.objects.remove(o)
    Q=pickle.load(open('ix/out/pantera_parts.pkl','rb'))['R']
    le=dict(rough=.42,grain='leather',gs=.4,scale=1100,dist=.00014,sheen=.05); su=dict(rough=.95,sheen=.28,grain='noise',gs=.8,scale=2600,dist=.0003,spec=.25); so=dict(rough=.62,sheen=.15,grain='leather',gs=.3,scale=1700)
    W=mat('W1',c['W'],**le); K=mat('K1',c['K'],**su); Gm=mat('G1',c['G'],**so); Dm=mat('D1',c['D'],**so); O=mat('O1',c['O'],.34,grain='leather',gs=.25,scale=1300,dist=.0001)
    M=dict(LINING=mat('LI',c['lin'],.9,sheen=.4),VAMP=W,QUARTER=W,TONGUE=mat('T1',c['W'],.85,sheen=.3,grain='weave',gs=.7,scale=1300,dist=.0003),FOAM=mat('F1','D6CFBF',.95,grain='noise',gs=.9,scale=1600,dist=.0004),COLLAR_L=Gm,COLLAR_U=Dm,COUNTER=K,MUDGUARD=K,FACING=Gm,FLASH=O,BACK=O)
    for k,(V,F,d) in Q.items(): mesh(k,V*.001,F,M[k.rsplit('_',1)[0]],60)
    for o in bpy.data.objects:
        if o.name.startswith('SOCKLINER'): smooth_rim(o)
    L=tuple('L%d'%i for i in range(15))
    P=[(('SOLE_out','LUG'),(0,0,-122)),(('SOLE_mid','SOLE_stitch'),(0,0,-76)),(('SOCKLINER',),(0,0,-42)),(('LINING',),(0,0,-10)),(('VAMP',),(0,74,30)),(('MUDGUARD',),(0,176,-20)),(('QUARTER',),(0,-16,64)),(('COUNTER',),(0,-112,-14)),(('FLASH',),(-46,64,-14)),(('FACING',),(0,40,128)),(('Torus','Circle'),(0,40,128)),(('TONGUE',),(0,72,176)),(L,(0,86,216)),(('FOAM',),(0,-46,112)),(('COLLAR_L',),(0,-58,160)),(('COLLAR_U',),(0,-66,190)),(('BACK',),(0,-150,120))]
    LB=[('01',('VAMP',)),('02',('MUDGUARD',)),('03',('QUARTER',)),('04',('COUNTER',)),('05',('FACING',)),('06',('FLASH',)),('07',('COLLAR_L',)),('08',('COLLAR_U',)),('09',('BACK',)),('10',('FOAM',)),('11',('TONGUE',)),('A',L),('B',('LINING',)),('C',('SOCKLINER',)),('D',('SOLE_mid',)),('E',('SOLE_out',))]
    C=Vector((0,.152,.128)); l=Vector((-1.85,.34,.50)); lens=67; zf=-.225
else:
    import irbis2
    irbis2.shoe(irbis2.CW['snow']); u=lambda k:('UPPER_'+k,'BD_UPPER_'+k)
    for o in bpy.data.objects:
        if o.name.startswith('SOCKLINER'): smooth_rim(o)
    P=[(('SOLE_out','LUG'),(0,0,-128)),(('SOLE_mid','SOLE_stitch'),(0,0,-78)),(('PULL',),(0,-70,64)),(('LABEL','BD_TONGUE'),(0,44,112)),(('SOCKLINER',),(0,0,-28)),(u('TOECAP'),(0,104,-8)),(u('VAMP'),(0,52,14)),(u('QUARTER'),(0,0,8)),(u('COUNTER'),(0,-88,0)),(u('COLLAR'),(0,-34,64)),(('COLLAR_ROLL',),(0,-34,98)),(u('EYESTAY'),(0,34,66)),(('EYELETS',),(0,34,66)),(u('TONGUE'),(0,44,112)),(('LACES',),(0,52,150))]
    LB=[('01',('UPPER_TOECAP',)),('02',('UPPER_VAMP',)),('03',('UPPER_QUARTER',)),('04',('UPPER_EYESTAY',)),('05',('UPPER_COUNTER',)),('06',('UPPER_COLLAR',)),('07',('UPPER_TONGUE',)),('A',('LACES',)),('B',('COLLAR_ROLL',)),('C',('SOCKLINER',)),('D',('SOLE_mid',)),('E',('SOLE_out',))]
    C=Vector((0,.142,.068)); l=Vector((-1.62,.32,.40)); lens=71; zf=-.215
for p,d in P: mv(p,d)
bpy.context.view_layer.update()
bg='BFC4C9' if which=='pantera' else 'C9CED2'
a=math.atan2(C[1]-l[1],C[0]-l[0]); sweep(mat('BG',bg,.6),a,z=zf,depth=1.3,R=.9,c=(0,.14)); world(bg,.34)
d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); c=C.copy()
area(c-d*.3-s*.6+Vector((0,0,1.2)),c,.7,1.1,17); area(c+s*1.3+Vector((0,0,.4)),c,.2,1.3,8,(.9,.95,1)); area(c+d*.9-s*.3+Vector((0,0,.9)),c,1.2,.2,12,(1,.96,.9)); area(c-d*1.3+s*.2+Vector((0,0,.3)),c,1.1,.6,3.8)
co=cam(l,C,lens); sc=bpy.context.scene; sc.render.resolution_x=1920; sc.render.resolution_y=1080; bpy.context.view_layer.update(); out={}
for n,p in LB:
    X=[]
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith(p) and not (n=='06' and which=='irbis' and 0) and not o.name.startswith('COLLAR_U' if n=='07' and which=='pantera' else '~'):
            m=len(o.data.vertices); v=np.empty(m*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)[::max(1,m//400)]; X+=[tuple(wv(sc,co,o.matrix_world@Vector(q)))[:2] for q in v]
    X=np.array(X); out[n]=[round(float(x),4) for x in(X[:,0].min(),1-X[:,1].max(),X[:,0].max(),1-X[:,1].min())]
json.dump(out,open(f'/home/claude/w3/{which}_labels.json','w')); print(out)
render(f'/home/claude/w3/{"test" if test else "out2"}/{which}_explode.png',test,exp=-.02)
