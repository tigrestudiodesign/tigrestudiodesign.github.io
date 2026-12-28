"""SS01-B draped on a dome in product light (Dec 28 2026, b174): same geometry, poses and camera as ss01_drape_hero_wide.py; new light only.
One large soft key from camera-left, a fill at about a tenth from near the camera, one wide soft rim behind the product light-linked to the mesh parts only,
a curved sweep behind a floor so the backdrop falls off toward the edges, and AO-grounded contact shadow under the dome.
usage: python3.11 tools/ss01_drape_hero_wide.py POSE.json OUT.png SPP W H EXPOSURE R LENS   env CAMD (camera distance scale, 1.0) LOOKZ (look height x R, .36) LOOKX (.0)
SS01-B draped on a dome. Geometry: parts.json (exact boxes of SS01_MESH_STEPS.3dm step 05); poses: Bullet result (ss01_drape_sim.py)."""
import bpy,json,sys,math,mathutils,os
CAMD=float(os.environ.get('CAMD',1));LOOKZ=float(os.environ.get('LOOKZ',.36));LOOKX=float(os.environ.get('LOOKX',0))
D,OUT,SPP,W,H=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]);R=float(sys.argv[7]);S=.1
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;P=json.load(open('parts.json'));Q=json.load(open(D))
def lin(h): c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,h,r,spec=.5,coat=0,bump=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=lin(h);b.inputs['Roughness'].default_value=r;b.inputs['Specular IOR Level'].default_value=spec;b.inputs['Coat Weight'].default_value=coat
    if bump:
        t=m.node_tree.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=60;t.inputs['Detail'].default_value=8;bp=m.node_tree.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.01;m.node_tree.links.new(t.outputs[0],bp.inputs['Height']);m.node_tree.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
PARTS=bpy.data.collections.new('parts')
M={'ring':mat('ring','#F4511A',.46,.45,0),'staple':mat('staple','#17181A',.5,.45)}
for q,s in zip(P,Q):
    obs=[]
    # exact union of the boxes: cells between the box planes, outer faces only, shared vertices
    A=[sorted({round(e[k],3) for bx in q['b'] for e in bx}) for k in range(3)];oc=set()
    mid=lambda k,i:(A[k][i]+A[k][i+1])/2
    for i in range(len(A[0])-1):
        for j in range(len(A[1])-1):
            for l in range(len(A[2])-1):
                m_=(mid(0,i),mid(1,j),mid(2,l))
                if any(all(lo[k]<m_[k]<hi[k] for k in range(3)) for lo,hi in q['b']): oc.add((i,j,l))
    V=[];F=[];ix={}
    def vid(t):
        if t not in ix: ix[t]=len(V);V.append(tuple(A[k][t[k]] for k in range(3)))
        return ix[t]
    for i,j,l in oc:
        for d,f in (((1,0,0),((1,0,0),(1,1,0),(1,1,1),(1,0,1))),((-1,0,0),((0,0,0),(0,0,1),(0,1,1),(0,1,0))),((0,1,0),((0,1,0),(0,1,1),(1,1,1),(1,1,0))),((0,-1,0),((0,0,0),(1,0,0),(1,0,1),(0,0,1))),((0,0,1),((0,0,1),(1,0,1),(1,1,1),(0,1,1))),((0,0,-1),((0,0,0),(0,1,0),(1,1,0),(1,0,0)))):
            if (i+d[0],j+d[1],l+d[2]) not in oc: F.append(tuple(vid((i+u,j+v,l+w_)) for u,v,w_ in f))
    c=s['c'];me=bpy.data.meshes.new('p');me.from_pydata([[(v[a]-c[a])*S for a in range(3)] for v in V],[],F);import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();o=bpy.data.objects.new(q['t'],me);sc.collection.objects.link(o);PARTS.objects.link(o)
    # union of the boxes, then a small edge round so highlights catch
    rm=o.modifiers.new('r','REMESH');rm.mode='SHARP';rm.octree_depth=7;rm.use_remove_disconnected=False
    bv=o.modifiers.new('b','BEVEL');bv.width=.014;bv.use_clamp_overlap=False;bv.segments=3;bv.limit_method='ANGLE';bv.angle_limit=math.radians(30);bv.harden_normals=False;o.modifiers.remove(rm)
    me.materials.append(M[q['t']]);o.location=s['p'];x,y,z,w=s['q'];o.rotation_mode='QUATERNION';o.rotation_quaternion=(w,x,y,z)
bpy.ops.mesh.primitive_uv_sphere_add(segments=192,ring_count=96,radius=R*.997);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(mat('dome','#DAD3C6',.95,.05,0,.06))
# floor + curved sweep behind (a cyclorama), mid warm grey so the graphite staples and the pale dome both separate
SW=os.environ.get('SWEEP','#8F8a82')
import bmesh as _bm
me=bpy.data.meshes.new('sweep');bm=_bm.new();Rr=9.0;Y0=7.0;Z0=-R;Wd=60
prof=[(y,Z0) for y in [-40,-20,-5,0,3,Y0]]+[(Y0+Rr*math.sin(t),Z0+Rr*(1-math.cos(t))) for t in [i*math.pi/2/24 for i in range(1,25)]]+[(Y0+Rr,Z0+Rr+30)]
rows=[[bm.verts.new((x,y,z)) for (y,z) in prof] for x in (-Wd,Wd)]
for i in range(len(prof)-1): bm.faces.new((rows[0][i],rows[1][i],rows[1][i+1],rows[0][i+1]))
bm.to_mesh(me);bm.free();o=bpy.data.objects.new('sweep',me);sc.collection.objects.link(o)
for f in me.polygons: f.use_smooth=True
SWC=bpy.data.collections.new('sweep');SWC.objects.link(o);o.rotation_euler=(0,0,float(os.environ.get('SWROT','0.38')));o.data.materials.append(mat('sweep',SW,.9,.15))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=lin('#7a756e');w.node_tree.nodes['Background'].inputs[1].default_value=float(os.environ.get('WORLD','.06'))
def area(loc,size,sy,pw,col=(1,1,1),look=(0,0,1),shape='RECTANGLE',spread=180):
    L=bpy.data.lights.new('a','AREA');L.spread=math.radians(spread);L.shape=shape;L.size=size;L.size_y=sy;L.energy=pw;L.color=col;o=bpy.data.objects.new('a',L);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(mathutils.Vector(look)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
KP=float(os.environ.get('KEY','5200'));FP=float(os.environ.get('FILL','.1'));RP=float(os.environ.get('RIM','1400'));BP=float(os.environ.get('BACK','260'))
# key: big soft box from camera-left, a little in front, above (camera right vector is about (+.93,+.37))
KPOS=tuple(map(float,os.environ.get('KPOS','-11,-1.5,7').split(',')));key=area(KPOS,7,5,KP,(1,.975,.95),(0,0,R*.3),spread=float(os.environ.get('KSPREAD','45')))
# fill: near the camera, broad, about a tenth of the key
area((7,-12,3),8,6,KP*FP,(1,.98,.96),(0,0,R*.2))
# rim: one wide soft strip behind the product (beyond it from the camera), linked to the mesh parts only
rim=area((-2.5,9.0,6.5),3.2,9,RP,(1,.96,.92),(0,0,R*.55))
rim.light_linking.receiver_collection=PARTS
# backdrop pool: a soft light on the sweep behind the product so the backdrop is brightest there and falls off to the edges
back=area((1.5,-2,9),5,5,BP,(1,.97,.93),(-3.5,9.5,-R+1.5),'ELLIPSE')
back.light_linking.receiver_collection=SWC  # the pool lights the backdrop only, never the product
c=bpy.data.cameras.new('c');c.lens=float(sys.argv[8]);co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;T_=mathutils.Vector((-.05+LOOKX,0,R*LOOKZ));co.location=T_+(mathutils.Vector((4.2,-10.6,8.6))-mathutils.Vector((-.05,0,R*.36)))*CAMD;co.rotation_euler=(T_-co.location).to_track_quat('-Z','Y').to_euler()
c.dof.use_dof=True;c.dof.focus_distance=(co.location-mathutils.Vector((.5,-1.4,1.2))).length;c.dof.aperture_fstop=5.6
sc.render.engine='CYCLES';sc.cycles.use_fast_gi=False;BORDER=os.environ.get('BORDER')
if BORDER: x0,y0,x1,y1=map(float,BORDER.split(','));sc.render.use_border=True;sc.render.use_crop_to_border=True;sc.render.border_min_x,sc.render.border_min_y,sc.render.border_max_x,sc.render.border_max_y=x0,y0,x1,y1
sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.render.resolution_x=W;sc.render.resolution_y=H;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=float(sys.argv[6]) if len(sys.argv)>6 else 0;sc.render.filepath=OUT;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16';bpy.ops.render.render(write_still=True)
