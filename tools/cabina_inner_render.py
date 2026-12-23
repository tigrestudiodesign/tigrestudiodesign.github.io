# CABINA 01 console body (part 01): the non-show side, modelled as a proposal and rendered upside down.
# Input: CABINA_01_B_CONSOLE_DOORS_FLOOR.3dm from Drive (CABINA_01), staged as b_cdf.3dm in the working folder.
# Builds on the real CONSOLE loft: 2.5 mm wall, open underside, transverse + spine ribs (1.5 mm, 7.5 mm tall),
# four thread-forming screw bosses with gussets, four trim clip towers, two cup wells. Exact booleans in bpy 4.2.
# Run (python3.11, bpy 4.2): python3.11 cabina_inner_render.py -- RES SPP [clay]
import bpy, bmesh, sys, math, json
import numpy as np, rhino3dm
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
RES=int(args[0]) if args else 800
SPP=int(args[1]) if len(args)>1 else 16
CLAY=len(args)>2 and args[2]=='clay'
S=0.001  # mm -> m
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

m=rhino3dm.File3dm.Read('b_cdf.3dm')
g=[o.Geometry for o in m.Objects if o.Attributes.Name=='CONSOLE'][0]
V=np.array([(v.X,v.Y,v.Z) for v in g.Vertices])
F=[]
for i in range(len(g.Faces)):
    f=list(g.Faces[i]); F.append(f[:3] if f[2]==f[3] else f)

def mesh_obj(name,verts,faces):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.validate(); me.update()
    ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob); return ob

def clean(ob):
    bm=bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

outer=mesh_obj('outer',V,F); clean(outer)
def offset(src,name,d):
    ob=src.copy(); ob.data=src.data.copy(); ob.name=name; sc.collection.objects.link(ob)
    me=ob.data; me.calc_normals_split() if hasattr(me,'calc_normals_split') else None
    bm=bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for v in bm.verts: v.co=v.co-v.normal*d
    bm.to_mesh(me); bm.free(); return ob
in1=offset(outer,'in1',2.5)    # inner skin: 2.5 mm wall
in2=offset(outer,'in2',10.0)   # rib band: 7.5 mm from the inner skin

def box(name,c,s):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c); o=bpy.context.active_object; o.name=name; o.scale=s
    bpy.ops.object.transform_apply(location=True,scale=True); return o
def cyl(name,c,r,h,n=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=c); o=bpy.context.active_object; o.name=name
    bpy.ops.object.transform_apply(location=True); return o
def boolean(a,b,op):
    md=a.modifiers.new('b','BOOLEAN'); md.operation=op; md.object=b; md.solver='EXACT'
    bpy.context.view_layer.objects.active=a; bpy.ops.object.modifier_apply(modifier=md.name)
def kill(o): bpy.data.objects.remove(o,do_unlink=True)

# bottom line of the loft, per x: the opening follows it 14 mm up
xs=np.arange(-1000,-60,10.0); zb=[]
for x in xs:
    s=V[np.abs(V[:,0]-x)<8]; zb.append(s[:,2].min() if len(s) else 600)
zb=np.array(zb)
def zcut(x): return float(np.interp(x,xs,zb))+14
# cutter: heightfield solid under z = zcut(x), |y| < 98
cx=np.arange(-1000,-118,6.0); W=98
cv=[];cf=[]
for x in cx:
    t=zcut(x); cv+= [(x,-W,0),(x,W,0),(x,W,t),(x,-W,t)]
n=len(cx)
for i in range(n-1):
    a=4*i;b=4*(i+1)
    for k in range(4):
        k2=(k+1)%4; cf.append((a+k,a+k2,b+k2,b+k))
cf.append((3,2,1,0)); l=4*(n-1); cf.append((l,l+1,l+2,l+3))
cutter=mesh_obj('cutter',cv,cf); clean(cutter)
# second cutter, full width and 12 mm higher: ribs end square on the straight wall, short of the rim
cv2=[]
for x in cx:
    t=zcut(x)+12; cv2+= [(x,-200,0),(x,200,0),(x,200,t),(x,-200,t)]
cutter2=mesh_obj('cutter2',cv2,cf); clean(cutter2)

# 1 shell
from mathutils.bvhtree import BVHTree
_bm=bmesh.new(); _bm.from_mesh(outer.data); OUTER_BVH=BVHTree.FromBMesh(_bm)
shell=outer
boolean(shell,in1,'DIFFERENCE')
# 2 ribs: transverse every 70 mm + a spine at y=0, 1.5 mm thick, inside the 7.5 mm band
band=in1.copy(); band.data=in1.data.copy(); sc.collection.objects.link(band)
boolean(band,in2,'DIFFERENCE')
RIBX=[-930+70*i for i in range(9)]   # -930 .. -370
ribs=None
for x in RIBX:
    r=box('r',(x*S/S,0,500),(1.5,300,400))
    if ribs is None: ribs=r
    else: boolean(ribs,r,'UNION'); kill(r)
sp=box('sp',(-650,0,500),(560,1.5,400)); boolean(ribs,sp,'UNION'); kill(sp)
boolean(ribs,band,'INTERSECT'); kill(band)
# 3 bosses: OD 12, pilot 4.2 (PT-style screw in PP: hole 0.7 d, boss 2 d), 40 mm tall from the rim, gusset to the side wall
BOSS=[(-700,-55),(-700,55),(-540,-55),(-540,55)]
bosses=None
for (x,y) in BOSS:
    z0=zcut(x); b=cyl('b',(x,y,z0+20),6,40)
    gy=1 if y>0 else -1
    gs=box('g',(x,y+gy*30,z0+15),(1.5,60,30)); boolean(b,gs,'UNION'); kill(gs)
    gx=1 if x<-620 else -1   # second gusset along x, away from the cup wells
    gs=box('g2',(x-gx*14,y,z0+12),(28,1.5,24)); boolean(b,gs,'UNION'); kill(gs)
    if bosses is None: bosses=b
    else: boolean(bosses,b,'UNION'); kill(b)
boolean(bosses,in1,'INTERSECT')
for (x,y) in BOSS:
    h=cyl('h',(x,y,zcut(x)+18),2.1,40.2,32); boolean(bosses,h,'DIFFERENCE'); kill(h)
# 4 clip towers under the side trims (3 per side, as part 03 is held): 14 x 10 x 16 mm dog-houses with a 8 x 5 mm window
CLIPX=[-880,-650,-420]
clips=None
for x in CLIPX:
    for gy in (-1,1):
        s=V[(np.abs(V[:,0]-x)<8)&(np.abs(V[:,2]-505)<10)]; yw=np.abs(s[:,1]).max()-2.5
        c=box('c',(x,gy*(yw-5),505),(14,14,16))
        w=box('w',(x,gy*(yw-5),505),(8,30,5)); boolean(c,w,'DIFFERENCE'); kill(w)
        if clips is None: clips=c
        else: boolean(clips,c,'UNION'); kill(c)
boolean(clips,in1,'INTERSECT')
# 5 cup wells under the two cup rings: ID 76, 2.5 mm wall, 90 mm deep from the top skin
wells=None
WELLS=[(-620,-46),(-620,46)]
for (x,y) in WELLS:
    o=cyl('wo',(x,y,535-45),40.5,90,64)
    i=cyl('wi',(x,y,535-45+2.5),38,90,64); boolean(o,i,'DIFFERENCE'); kill(i)
    if wells is None: wells=o
    else: boolean(wells,o,'UNION'); kill(o)
boolean(wells,in1,'INTERSECT')
for (x,y) in WELLS:
    i=cyl('wt',(x,y,560),38,60,64); boolean(shell,i,'DIFFERENCE'); kill(i)
    i=cyl('wr',(x,y,500),38,120,64); boolean(ribs,i,'DIFFERENCE'); kill(i)
kill(in1); kill(in2)
# open the underside on every part
for o in (shell,ribs,bosses,clips,wells):
    boolean(o,cutter,'DIFFERENCE')
for o in (ribs,clips):
    boolean(o,cutter2,'DIFFERENCE')
kill(cutter); kill(cutter2)
parts={'shell':shell,'ribs':ribs,'bosses':bosses,'clips':clips,'wells':wells}
for k,o in parts.items():
    vv=np.array([v.co[:] for v in o.data.vertices]) if len(o.data.vertices) else np.zeros((1,3))
    print('PART',k,len(o.data.vertices),vv.min(0).round(),vv.max(0).round())
if '--dbg' in sys.argv: sys.exit()
for k,o in parts.items():
    o.name=k
    for p in o.data.polygons: p.use_smooth=False
    o.data.set_sharp_from_angle(angle=math.radians(30)) if hasattr(o.data,'set_sharp_from_angle') else None
    for p in o.data.polygons: p.use_smooth=True

# callout anchors in model space (mm), before the flip
anch={'01':(-760,110,zcut(-760)),'02':(-860,-112,470),'03':(-540,55,zcut(-540)+1),'04':(-420,-116,505),'05':(-620,-46,446),'06':(-880,0,527)}

# flip upside down, rest it on its top, scale to metres
R=Matrix.Rotation(math.pi,4,'X')
allv=[]
for o in parts.values():
    o.data.transform(R); allv+= [v.co.copy() for v in o.data.vertices]
A=np.array([(v.x,v.y,v.z) for v in allv])
best=None
for a in np.linspace(-14,14,281):
    ca,sa=math.cos(math.radians(a)),math.sin(math.radians(a))
    z=-sa*A[:,0]+ca*A[:,2]; zm=z.min(); x=ca*A[:,0]+sa*A[:,2]
    lo=x[z<zm+0.8]
    sp_=lo.max()-lo.min() if len(lo) else 0
    if best is None or sp_>best[0]+1: best=(sp_,a)
TILT=best[1]
Ry=Matrix.Rotation(math.radians(TILT),4,'Y')
for o in parts.values(): o.data.transform(Ry)
zmin=min(v.co.z for o in parts.values() for v in o.data.vertices)
xc=np.mean([v.co.x for v in parts['shell'].data.vertices])
T=Matrix.Translation(Vector((-xc,0,-zmin)))
Sm=Matrix.Scale(S,4)
for o in parts.values(): o.data.transform(Sm@T)
def toW(p):
    v=Ry@(R@Vector(p)); v=Sm@(T@v); return v

def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+0.055)/1.055)**2.4 if x>0.04045 else x/12.92 for x in c)+(1,)
def M(name,hexc,rough,spec=.5,bump=0,bscale=900):
    mm=bpy.data.materials.new(name); mm.use_nodes=True; nt=mm.node_tree; p=nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=srgb(hexc); p.inputs['Roughness'].default_value=rough; p.inputs['Specular IOR Level'].default_value=spec
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=6
        b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.0004
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return mm
if CLAY:
    pp=M('clay','#7A7A7A',.55); inner=pp
else:
    pp=M('pp','#3A3A3F',.5,bump=.3)      # graphite PP-T20; the grain is on the show side, here seen at the rim
    inner=M('pp_in','#3A3A3F',.42,spec=.55)  # non-show side: ungrained, slightly glossier
for k,o in parts.items():
    o.data.materials.append(pp if k=='shell' else inner)
# non-show faces of the shell (more than 1 mm inside the original skin) get the ungrained material
shell.data.materials.append(inner)
INV=(Sm@T@Ry@R).inverted()
for pl in shell.data.polygons:
    c=INV@pl.center
    loc,nrm,idx,dist=OUTER_BVH.find_nearest(c)
    if dist is not None and dist>1.0: pl.material_index=1
prod=bpy.data.collections.new('prod'); sc.collection.children.link(prod)
for o in parts.values(): sc.collection.objects.unlink(o); prod.objects.link(o)

# cove
bm=bmesh.new(); Wd=8; segs=32; Rr=1.2
prof=[(-6,0)]+[(Rr*math.sin(i/segs*math.pi/2), Rr*(1-math.cos(i/segs*math.pi/2))) for i in range(segs+1)]+[(Rr,6)]
vs=[(bm.verts.new((u,-Wd/2,z)),bm.verts.new((u,Wd/2,z))) for (u,z) in prof]
for i in range(len(vs)-1): bm.faces.new((vs[i][0],vs[i][1],vs[i+1][1],vs[i+1][0]))
cme=bpy.data.meshes.new('cove'); bm.to_mesh(cme); bm.free()
cove=bpy.data.objects.new('cove',cme); sc.collection.objects.link(cove)
for p in cme.polygons: p.use_smooth=True
cme.materials.append(M('cove','#7E7E83',.9,spec=.2))

cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=70
EL=float(args[3]) if len(args)>3 else 42; AZ=float(args[4]) if len(args)>4 else -58
zc=0.11
tgt=Vector((0,0,zc*0.6))
dirv=Vector((math.cos(math.radians(AZ)),math.sin(math.radians(AZ)),0))
dist=float(args[6]) if len(args)>6 else 2.1
cam.location=tgt+dirv*dist*math.cos(math.radians(EL))+Vector((0,0,dist*math.sin(math.radians(EL))))
cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
cove.location=(-dirv.x*0.9,-dirv.y*0.9,0); cove.rotation_euler=(0,0,math.atan2(-dirv.y,-dirv.x))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.04
perp=Vector((-dirv.y,dirv.x,0))
def area(name,loc,size,energy,sy=None,link=None):
    L=bpy.data.lights.new(name,'AREA'); L.shape='RECTANGLE'; L.size=size; L.size_y=sy or size; L.energy=energy
    o=bpy.data.objects.new(name,L); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(tgt-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if link: o.light_linking.receiver_collection=link
    return o
area('key', tgt-perp*1.7+dirv*0.4+Vector((0,0,1.5)), 1.8, float(args[5]) if len(args)>5 else 170, 1.2)
area('fill', tgt+perp*1.7+dirv*1.4+Vector((0,0,0.6)), 2.2, 22)
area('rim', tgt-dirv*1.5+perp*0.4+Vector((0,0,0.9)), 0.25, 110, 1.8, link=prod)
area('top', tgt+Vector((0,0,1.8)), 1.2, 45, 0.6, link=prod)
sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
sc.render.resolution_x=RES; sc.render.resolution_y=int(RES*0.625)
bpy.context.view_layer.update()
pts={k:[round(world_to_camera_view(sc,cam,toW(p)).x,4),round(1-world_to_camera_view(sc,cam,toW(p)).y,4)] for k,p in anch.items()}
json.dump({'tilt':TILT,'pts':pts},open('pts_inner.json','w'),indent=1)
sc.render.filepath='inner_%s%s.png'%(RES,'_clay' if CLAY else '')
bpy.ops.render.render(write_still=True)
print('DONE',TILT)
