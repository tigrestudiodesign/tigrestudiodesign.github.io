"""BROSROB form close-ups v3: rev 3 shoulder pivot. The rev 2 joint block is replaced by a cast lug plate on the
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
for sg in (1,-1):
    def X(v): return v if sg<0 else -v
    lo,hi=sorted((X(-314.0),X(-302.0)))
    prism('shoulder_lug',lug_profile(),lo,hi,'M3',4.0)
    lo,hi=sorted((X(-304.0),X(AXO)))
    cyl('shoulder_axle',float(os.environ.get('AXR','34')),lo,hi,0.0,HUBZ,'M3',3.0)
    lo,hi=sorted((X(-319.0),X(-313.0)))
    cyl('shoulder_pin',16.0,lo,hi,0.0,HUBZ,'M4',1.6)
    for yy in (-22.0,22.0):
        lo,hi=sorted((X(-317.0),X(-313.0)))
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
    cam.location=cl; d=Vector(tg)-Vector(cl); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam_d.lens=lens
    cam_d.dof.use_dof=not prev; cam_d.dof.focus_distance=d.length; cam_d.dof.aperture_fstop=5.6
    scn.render.filepath=f'{outd}/{s}{"_clay" if clay else ""}{"_p" if prev else ""}.png'
    bpy.ops.render.render(write_still=True); print('wrote',scn.render.filepath)
