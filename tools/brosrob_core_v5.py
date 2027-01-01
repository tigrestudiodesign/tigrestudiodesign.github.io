"""BROSROB form close-ups v5 (Jan 1 2027): the rev 4 lug cast properly. Wider pocket wall (WALL), a flat band PADGAP mm
between the screw pad and the pocket, and the pad and pin ring lofted with a concave foot fillet (RF) into the lug face and a
rounded top edge, so they read cast in, not glued on. No lug-only light: shared key, fill and rim like the other cards.
The pocket floor and walls are as-cast (darker, rougher, POCKHEX) against the machined rim and pads.
Run (bpy 5.3.1, python3.13): LUGHEX='#55585D' LUGMET=0.2 LUGR=0.38 T_TOP=22 POCKET=4.5 WALL=10 PADGAP=5 python3.13 tools/brosrob_core_v5.py BrosRob_V2_rev1.3dm OUT shoulder

BROSROB form close-ups v4 (Jan 1 2027): the rev 3 lug plate becomes a tapered, pocketed cast lug (see the rev 4 block).
Shipped (bpy 5.3.1): T_TOP=22 POCKET=4.5 WALL=7 LUGL=0.2 python3 tools/brosrob_core_v4.py BrosRob_V2_rev1.3dm OUT shoulder
  -> brosrob/img/core_shoulder_v4.webp (q88). LUGL = a soft card linked to the two lugs only, so the pocket walls read.
BROSROB form close-ups v3: rev 3 shoulder pivot. The rev 2 joint block is replaced by a cast lug plate on the
arm's outer face, a 68 mm drum on the disc axis stopping 8 mm short of the cap, a brushed pin cap and two screws;
the arm top is fitted 18 mm under the rim (GAP, was 6). Otherwise identical to brosrob_core_v2.py.
BROSROB form close-ups v2, Blender Cycles from BrosRob_V2_rev1.3dm (hard core, wheeled).
Same cameras and light as brosrob_core_closeups.py, with three form fixes applied at load:
 arm chain moved out 14 mm per side (clears the waist fins and torso), upper arm top fitted under
 the shoulder disc with a 6 mm gap, the 72 waist fins rebuilt as drafted blades with rounded tops,
 32 mm tall, seated on the pelvis-shell ledge (rev 2b: ZB=890); the pelvis shell's lower edge raised
 858 -> 882 mm so it clears the hip-disc tops (866) by 16 mm; waist camera lowered 90 mm (CZ=0.96) so the gap reads.
python3.11 render.py SRC.3dm OUTDIR SHOT[,SHOT] [--preview] [--clay]"""
import sys, os, math, bpy, bmesh, rhino3dm as r
from mathutils import Vector
src, outd, shots = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
prev='--preview' in sys.argv; clay='--clay' in sys.argv
SWEEP='#5A5753'
KEY=300
S=0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
scn=bpy.context.scene
m=r.File3dm.Read(src)
def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return [x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
def mat(n,hexs,rough,metal=0.0,emit=0.0,coat=0.0,spec=0.5):
    mt=bpy.data.materials.new(n); mt.use_nodes=True; b=mt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*lin(hexs),1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=0.08
    if emit: b.inputs['Emission Color'].default_value=(*lin(hexs),1); b.inputs['Emission Strength'].default_value=emit
    return mt
if clay:
    C=mat('clay','#BDBAB3',0.55); MATS={k:C for k in ['M1','M2','M3','M4','M5','M6','M7','M9']}
else:
    MATS={'M1':mat('shell_white','#E4E1DA',0.42,spec=0.45),
          'M2':mat('shell_grey','#4B4E53',0.5,spec=0.4),
          'M3':mat('metal_dark','#26272A',0.35,metal=0.6),
          'M4':mat('brushed','#A7A9AD',0.28,metal=1.0),
          'M5':mat('glass','#08090A',0.04,coat=1.0,spec=0.8),
          'M6':mat('light_w','#FFF6E8',0.3,emit=6),
          'M7':mat('light_c','#7FE8FF',0.3,emit=8),
          'M9':mat('line','#1A1B1D',0.6)}
ARM=('upper_arm','arm_light','elbow_core','side_vent_fin','forearm','wrist_pod','palm','finger_seg')
DX=14.0; GAP=float(os.environ.get('GAP','18')); HUBZ=1222.0; RIM=104.0
FINS=[]
PB=float(os.environ.get("PB","882"))
for idx,o in enumerate(m.Objects):
    g=o.Geometry; L=m.Layers[o.Attributes.LayerIndex].FullPath.split('::')[-1]; key=L[:2]
    nm=o.Attributes.Name or ''
    raw=[(g.Vertices[i].X,g.Vertices[i].Y,g.Vertices[i].Z) for i in range(len(g.Vertices))]
    if nm=='waist_fin': FINS.append(raw); continue
    if nm=='pelvis_shell':
        # rev 2b: lower edge raised 858 -> 872 mm (6 mm clear of the hip-disc tops at 866); the band below z 900 is
        # remapped linearly so the bottom fillet keeps its shape
        raw=[(x,y,(PB+(z-858.0)*(900.0-PB)/(900.0-858.0)) if z<900.0 else z) for x,y,z in raw]
    elbow_rim = nm.startswith('disc_rim') and min(v[2] for v in raw)>790 and max(v[2] for v in raw)<950
    if nm.startswith(ARM) or elbow_rim:
        sg=1 if sum(v[0] for v in raw)>0 else -1
        raw=[(x+sg*DX,y,z) for x,y,z in raw]
        if nm.startswith('upper_arm'):
            z0=940.0; ztop=max(v[2] for v in raw); R=RIM+GAP; out=[]
            for x,y,z in raw:
                if z>z0:
                    zl=HUBZ-math.sqrt(max(R*R-y*y,0.0)) if abs(y)<R else ztop
                    z=z0+(z-z0)*(min(zl,ztop)-z0)/(ztop-z0)
                out.append((x,y,z))
            raw=out
    vs=[(x*S,y*S,z*S) for x,y,z in raw]
    fs=[]
    for i in range(len(g.Faces)):
        f=g.Faces[i]; fs.append([f[0],f[1],f[2]] if f[2]==f[3] else [f[0],f[1],f[2],f[3]])
    me=bpy.data.meshes.new(o.Attributes.Name or 'p'); me.from_pydata(vs,[],fs)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.00005); bm.to_mesh(me); bm.free()
    me.update()
    ob=bpy.data.objects.new(me.name,me); scn.collection.objects.link(ob); me.materials.append(MATS[key])
    for p in me.polygons: p.use_smooth=True
    ob['L']=key
# rev 3 shoulder pivot (replaces the rev 2 joint block): a dark cast lug plate on the arm's outer face rises to a
# round boss on the disc's hub axis; an axle boss runs in to stop 4 mm short of the white disc cap; brushed pin cap
# and two cap screws. Sizes in mm, disc axis along X at (y 0, z HUBZ).
def lug_profile(rc=36.0,hw=42.0,zb=1072.0,n=48):
    # convex hull of a circle (r rc at the hub) and the bottom edge (half width hw at z zb), in (y, z)
    import math as mm
    pts=[]
    a0=mm.asin((hw-rc)/(HUBZ-zb)) if HUBZ-zb>0 else 0.0
    # right tangent from bottom-right corner up to circle, arc over the top, left tangent down
    for i in range(n+1):
        t=-mm.pi/2+a0 + (mm.pi-2*a0)*i/n   # angle from +y axis going over the top: -90+a0 .. 90-a0 measured as normal
        # normal direction rotating from right-down to left-down over the top
        ang=a0 + (mm.pi-2*a0)*i/n
        pts.append((rc*mm.cos(ang), HUBZ+rc*mm.sin(ang)))
    pts=[(hw,zb)]+[(y,z) for y,z in pts]+[(-hw,zb)]
    return pts
def prism(name,prof,x0,x1,mtl,bev):
    bm=bmesh.new(); n=len(prof)
    v0=[bm.verts.new((x0*S,y*S,z*S)) for y,z in prof]; v1=[bm.verts.new((x1*S,y*S,z*S)) for y,z in prof]
    bm.faces.new(v0[::-1]); bm.faces.new(v1)
    for i in range(n):
        j=(i+1)%n; bm.faces.new([v0[i],v0[j],v1[j],v1[i]])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); scn.collection.objects.link(ob); me.materials.append(MATS[mtl]); ob['L']=mtl
    md=ob.modifiers.new('bev','BEVEL'); md.width=bev*S; md.segments=5; md.limit_method='ANGLE'; md.use_clamp_overlap=True
    for p_ in me.polygons: p_.use_smooth=True
    return ob
def cyl(name,r_,x0,x1,y,z,mtl,bev,n=64):
    import math as mm
    prof=[(y+r_*mm.cos(2*mm.pi*i/n), z+r_*mm.sin(2*mm.pi*i/n)) for i in range(n)]
    return prism(name,prof,x0,x1,mtl,bev)
AXO=float(os.environ.get('AXO','-269'))   # axle boss inner face (disc cap outer face is -261)
# rev 4 lug (Jan 1 2027): the flat 12 mm plate becomes a cast lug. Same outline in (y, z) as rev 3; the outer face is
# tapered, T_TOP mm thick at the boss and T_BOT mm where it meets the arm; a POCKET mm deep pocket is cast into the outer
# face, inset WALL mm from the edge, leaving a solid ring round the boss and a raised pad across the two screws.
T_TOP=float(os.environ.get('T_TOP','18')); T_BOT=float(os.environ.get('T_BOT','8'))
POCKET=float(os.environ.get('POCKET','3.5')); WALL=float(os.environ.get('WALL','6.5'))
BOSSR=float(os.environ.get('BOSSR','27')); PAD=(float(os.environ.get('PADLO','1086')),float(os.environ.get('PADHI','1110')))
ZB=1072.0; ZT=HUBZ+36.0
def tk(z):
    t=min(max((z-ZB)/(ZT-ZB),0.0),1.0); t=t*t*(3-2*t)
    return T_BOT+(T_TOP-T_BOT)*t
def taper_solid(name,prof,xin,off_in,off_out,mtl,bev,segs=5):
    # prof in (y,z); inner face at xin+off_in*dir, outer face at xin - (tk(z)+off_out) ... all along -X (outer = more negative)
    bm=bmesh.new(); n=len(prof)
    v0=[bm.verts.new(((xin-off_in(z))*S,y*S,z*S)) for y,z in prof]
    v1=[bm.verts.new(((xin-off_out(z))*S,y*S,z*S)) for y,z in prof]
    bm.faces.new(v0[::-1]); bm.faces.new(v1)
    for i in range(n):
        j=(i+1)%n; bm.faces.new([v0[i],v0[j],v1[j],v1[i]])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); scn.collection.objects.link(ob); me.materials.append(MATS[mtl]); ob['L']=mtl
    return ob
def dense(pts,step=2.0):
    out=[]
    for i in range(len(pts)):
        (y0,z0),(y1,z1)=pts[i],pts[(i+1)%len(pts)]
        k=max(1,int(math.hypot(y1-y0,z1-z0)/step))
        out+=[(y0+(y1-y0)*t/k,z0+(z1-z0)*t/k) for t in range(k)]
    return out
from shapely.geometry import Polygon as SP, Point as SPt, box as Sbox
OUTL=lug_profile()
poly=SP(OUTL)
PADGAP=float(os.environ.get('PADGAP','5'))
cut=poly.buffer(-WALL,join_style=1).difference(SPt(0,HUBZ).buffer(BOSSR+float(os.environ.get('RINGGAP','3')),64)).difference(Sbox(-100,PAD[0]-PADGAP,100,PAD[1]+PADGAP))
cut=cut.buffer(-3,join_style=1).buffer(3,join_style=1)   # 3 mm corner radius on every pocket corner
LUGM=MATS['M3'] if clay else mat('lug_graphite',os.environ.get('LUGHEX','#3A3C40'),float(os.environ.get('LUGR','0.5')),metal=float(os.environ.get('LUGMET','0.3')))   # v5: bead-blasted graphite, a shade lighter than the drum, so the cast surfaces read under the shared light
POCKM=None if clay else mat('lug_ascast',os.environ.get('POCKHEX','#3E4044'),float(os.environ.get('POCKR','0.62')),metal=0.15)
LUGPARTS=[]
cuts=[g for g in (cut.geoms if hasattr(cut,'geoms') else [cut]) if g.area>40 and g.centroid.y>PAD[1]]   # only the pocket above the screw pad; no sliver slot below it
for sg in (1,-1):
    def X(v): return v if sg<0 else -v
    xin=X(-302.0)
    if sg<0:
        body=taper_solid('shoulder_lug',dense(OUTL),-302.0,lambda z:0.0,lambda z:tk(z),'M3',0)
        body.data.materials[0]=LUGM
    else:
        prof=[(y,z) for y,z in dense(OUTL)][::-1]
        body=taper_solid('shoulder_lug',prof,302.0,lambda z:0.0,lambda z:-tk(z),'M3',0)
        body.data.materials[0]=LUGM
    for k,c in enumerate(cuts):
        cp=[(y,z) for y,z in list(c.exterior.coords)[:-1]]
        cp=dense(cp,1.5)
        if sg<0: co=taper_solid('lug_cut%d'%k,cp,-302.0,lambda z:tk(z)-POCKET,lambda z:tk(z)+6,'M3',0)
        else: co=taper_solid('lug_cut%d'%k,cp[::-1],302.0,lambda z:-(tk(z)-POCKET),lambda z:-(tk(z)+6),'M3',0)
        bo=body.modifiers.new('pocket%d'%k,'BOOLEAN'); bo.operation='DIFFERENCE'; bo.solver='EXACT'; bo.object=co
        if not clay:
            co.data.materials[0]=POCKM; bo.material_mode='TRANSFER'   # v5: as-cast pocket floor and walls, machined rim
        co.hide_render=True; co.hide_viewport=True
    md=body.modifiers.new('bev','BEVEL'); md.width=float(os.environ.get('LBEV','2.2'))*S; md.segments=6
    md.limit_method='ANGLE'; md.angle_limit=math.radians(40); md.use_clamp_overlap=True; md.harden_normals=True
    wn=body.modifiers.new('wn','WEIGHTED_NORMAL'); wn.keep_sharp=True
    for p_ in body.data.polygons: p_.use_smooth=True
    # raised features on the outer face: a pad across the two screws and a ring round the pin, PADUP mm proud,
    # each with its own rounded edge so the step catches the key
    PADUP=float(os.environ.get('PADUP','1.8')); RF=float(os.environ.get('RF','1.1')); RT=float(os.environ.get('RT','0.5'))
    padp=SP([(y,z) for y,z in OUTL]).buffer(-float(os.environ.get('PADIN','6'))-RF,join_style=1).intersection(Sbox(-100,PAD[0]+1.5,100,PAD[1]-1.5)).buffer(-3,join_style=1).buffer(3,join_style=1)
    ring=SPt(0,HUBZ).buffer(BOSSR-2.5,64)
    # loft profile (outward offset d, height h above the lug face): sunk foot, concave fillet RF, wall, convex top round RT
    PRO=[(RF+0.3,-1.0)]
    for i in range(9):
        th=math.radians(90*i/8); PRO.append((RF-RF*math.sin(th), RF-RF*math.cos(th)))
    for i in range(1,9):
        th=math.radians(90*i/8); PRO.append((-RT+RT*math.cos(th), PADUP-RT+RT*math.sin(th)))
    def loft(name,outline):
        pts=dense(outline,1.0); n=len(pts)
        # vertex normals of the (convex, CCW) outline
        ar=sum(pts[i][0]*pts[(i+1)%n][1]-pts[(i+1)%n][0]*pts[i][1] for i in range(n)); ccw=ar>0
        nrm=[]
        for i in range(n):
            (y0,z0),(y1,z1)=pts[i-1],pts[(i+1)%n]; ty,tz=y1-y0,z1-z0; l=math.hypot(ty,tz) or 1
            ny,nz=(tz/l,-ty/l) if ccw else (-tz/l,ty/l); nrm.append((ny,nz))
        bm=bmesh.new(); rings=[]
        for d,h in PRO:
            rr=[]
            for (y,z),(ny,nz) in zip(pts,nrm):
                yy,zz=y+ny*d,z+nz*d; xo=tk(zz)+h
                rr.append(bm.verts.new(((-302.0-xo)*S*(-1 if sg>0 else 1) if False else ((-(302.0+xo)) if sg<0 else (302.0+xo))*S, yy*S, zz*S)))
            rings.append(rr)
        for k in range(len(rings)-1):
            A,B=rings[k],rings[k+1]
            for i in range(n):
                j=(i+1)%n; bm.faces.new([A[i],A[j],B[j],B[i]])
        cy=sum(p[0] for p in pts)/n; cz=sum(p[1] for p in pts)/n
        top=bm.verts.new((((-(302.0+tk(cz)+PADUP)) if sg<0 else (302.0+tk(cz)+PADUP))*S,cy*S,cz*S))
        T=rings[-1]
        for i in range(n): bm.faces.new([T[i],T[(i+1)%n],top])
        bot=bm.verts.new((((-(302.0+tk(cz)-1.0)) if sg<0 else (302.0+tk(cz)-1.0))*S,cy*S,cz*S))
        Bt=rings[0]
        for i in range(n): bm.faces.new([Bt[(i+1)%n],Bt[i],bot])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob=bpy.data.objects.new(name,me); scn.collection.objects.link(ob); me.materials.append(LUGM); ob['L']='M3'
        for p_ in me.polygons: p_.use_smooth=True
        return ob
    for nm_,g_ in (('lug_pad',padp),('lug_ring',ring)):
        LUGPARTS.append(loft(nm_,[(y,z) for y,z in list(g_.exterior.coords)[:-1]]))
    lo,hi=sorted((X(-304.0),X(AXO)))
    cyl('shoulder_axle',float(os.environ.get('AXR','34')),lo,hi,0.0,HUBZ,'M3',3.0)
    xo=302.0+tk(HUBZ)+PADUP   # top of the pin ring
    lo,hi=sorted((X(-(xo-1.0)),X(-(xo+5.0))))
    cyl('shoulder_pin',16.0,lo,hi,0.0,HUBZ,'M4',1.6)
    for yy in (-22.0,22.0):
        xs=302.0+tk(1098.0)+PADUP
        lo,hi=sorted((X(-(xs-1.0)),X(-(xs+3.5))))
        cyl('lug_screw',5.5,lo,hi,yy,1098.0,'M4',1.0,n=32)
# waist fins rebuilt: drafted blade, rounded top, base at z 890 on the raised pelvis-shell ledge
fv=[];ff=[]
for raw in FINS:
    cx=sum(v[0] for v in raw)/len(raw); cy=sum(v[1] for v in raw)/len(raw)
    n=math.hypot(cx,cy); ux,uy=cx/n,cy/n; tx,ty=-uy,ux
    rs=[v[0]*ux+v[1]*uy for v in raw]; r0,r1=min(rs)-1.0,max(rs)
    zb=float(__import__("os").environ.get("ZB","890"))
    # (r, z_top, half thickness): moulding draft, each blade 7.0 mm thick at its base and 3.6 mm at the top,
    # a level top edge rounded to a full radius by the bevel below; thins slightly toward the outer edge
    P=[(r0,922.0,3.5),(r1,922.0,3.1)]
    b=len(fv)
    for (r,zt,h) in P:
        for z,hh in ((zb,h),(zt,h*0.514)):
            for sgn in (-1,1):
                fv.append(((r*ux+sgn*hh*tx)*S,(r*uy+sgn*hh*ty)*S,z*S))
    # verts: root(bot-,bot+,top-,top+) tip(bot-,bot+,top-,top+)
    q=lambda a,b2,c,d:[b+a,b+b2,b+c,b+d]
    ff+= [q(0,1,3,2),q(4,6,7,5),q(0,2,6,4),q(1,5,7,3),q(2,3,7,6),q(0,4,5,1)]
me=bpy.data.meshes.new('waist_fins'); me.from_pydata(fv,[],ff); me.update()
ob=bpy.data.objects.new('waist_fins',me); scn.collection.objects.link(ob); me.materials.append(MATS['M2']); ob['L']='M2'
bv=ob.modifiers.new('bev','BEVEL'); bv.width=0.0017; bv.segments=8; bv.limit_method='ANGLE'; bv.use_clamp_overlap=True; bv.harden_normals=False
for p in me.polygons: p.use_smooth=True
# smooth by angle (4.2)
for ob in [o for o in scn.objects if o.type=='MESH']:
    bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
for ob in scn.objects: ob.select_set(False)
# set: one curved sweep (floor bends up behind the robot)
import math as _m
verts=[];faces=[];NX=2;ys=[]
y0,R=0.45,1.0
prof=[]
for i in range(40): prof.append((-3+i*(3+y0)/39,0.0))
for i in range(1,25):
    a=_m.radians(90*i/24); prof.append((y0+R*_m.sin(a),R-R*_m.cos(a)))
for i in range(1,8): prof.append((y0+R,R+i*0.5))
for j,(y,z) in enumerate(prof):
    verts+= [(-4,y,z),(4,y,z)]
    if j: faces.append([2*j-2,2*j-1,2*j+1,2*j])
me=bpy.data.meshes.new('sweep'); me.from_pydata(verts,[],faces); me.update()
for p in me.polygons: p.use_smooth=True
fl=bpy.data.objects.new('sweep',me); scn.collection.objects.link(fl)
mf=bpy.data.materials.new('sweep'); mf.use_nodes=True; nt=mf.node_tree; b=nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(*lin(SWEEP),1); b.inputs['Roughness'].default_value=0.85; b.inputs['Specular IOR Level'].default_value=0.2
fl.data.materials.append(mf)
w=scn.world or bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(*lin('#2A2A2C'),1); w.node_tree.nodes['Background'].inputs[1].default_value=0.12
def area(n,loc,target,size,energy,col=(1,1,1),shape='RECTANGLE',sx=None,sy=None):
    ld=bpy.data.lights.new(n,'AREA'); ld.energy=energy; ld.color=col; ld.shape=shape
    ld.size=sx or size; ld.size_y=sy or size
    ob=bpy.data.objects.new(n,ld); scn.collection.objects.link(ob); ob.location=loc
    d=Vector(target)-Vector(loc); ob.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return ob
cam_d=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cam_d); scn.collection.objects.link(cam); scn.camera=cam
SH={
 'shoulder': ((-0.80,-0.78,1.40),(-0.225,-0.02,1.21),90,(-1.3,-1.6,1.9)),
 'waist':    ((0.62,-0.88,float(os.environ.get('CZ','0.96'))),(0.11,-0.06,0.875),85,(1.5,-1.4,1.7)),
 'foot':     ((0.62,-0.72,0.34),(0.11,-0.05,0.06),80,(1.2,-1.6,1.3)),
 'head':     ((-0.62,-0.92,1.68),(0.0,-0.02,1.53),85,(-1.4,-1.3,2.1)),
 'full':     ((1.4,-3.0,1.15),(0,0,0.86),62,(2.0,-2.0,2.6)),
}
scn.render.engine='CYCLES'; scn.cycles.device='CPU'
scn.cycles.samples=24 if prev else 160; scn.cycles.use_denoising=True
scn.view_settings.view_transform='AgX'; scn.view_settings.look='AgX - Base Contrast'
scn.render.resolution_x=1600 if not prev else 800; scn.render.resolution_y=1200 if not prev else 600
for s in shots:
    cl,tg,lens,kl=SH[s]
    for o in [o for o in scn.objects if o.type=='LIGHT']: bpy.data.objects.remove(o)
    T=Vector(tg); cv=(Vector(cl)-T); cv.z=0; dist=(Vector(cl)-T).length
    side=1 if kl[0]*cl[0]>=0 and kl[0]>0 else -1
    if kl[0]<0: side=-1
    from mathutils import Matrix
    kv=(Matrix.Rotation(math.radians(-70*side),3,'Z')@cv).normalized()
    area('key',tuple(T+kv*1.6+Vector((0,0,0.9))),tg,1.3,KEY)
    fv=(Matrix.Rotation(math.radians(35*side),3,'Z')@cv).normalized()
    area('fill',tuple(T+fv*2.2+Vector((0,0,0.2))),tg,2.4,KEY*0.06)
    rv=(Matrix.Rotation(math.radians(150*side),3,'Z')@cv).normalized()
    area('rim',tuple(T+rv*1.4+Vector((0,0,0.5))),tg,0.3,KEY*0.45,sx=0.12,sy=1.0)
    if s=='shoulder' and float(os.environ.get('LUGL','0'))>0:
        lg=area('lugkey',tuple(Vector(cl)+Vector((-0.25,0.10,0.55))),tg,0.5,KEY*float(os.environ.get('LUGL','0')))
        lc=bpy.data.collections.get('lug_rx') or bpy.data.collections.new('lug_rx')
        for o in scn.objects:
            if (o.name.startswith('shoulder_lug') or o.name.startswith('lug_pad') or o.name.startswith('lug_ring')) and o.name not in lc.objects: lc.objects.link(o)
        lg.light_linking.receiver_collection=lc
    cam.location=cl; d=Vector(tg)-Vector(cl); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam_d.lens=lens
    cam_d.dof.use_dof=not prev; cam_d.dof.focus_distance=d.length; cam_d.dof.aperture_fstop=5.6
    scn.render.filepath=f'{outd}/{s}{"_clay" if clay else ""}{"_p" if prev else ""}.png'
    bpy.ops.render.render(write_still=True); print('wrote',scn.render.filepath)
