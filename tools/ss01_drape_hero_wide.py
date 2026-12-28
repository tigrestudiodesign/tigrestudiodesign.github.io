"""SS01-B draped on a dome, Blender Cycles, framed wide so the whole mesh, dome foot and contact shadow sit in frame (Dec 28 2026; same scene as ss01_drape_render.py).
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
    c=s['c'];me=bpy.data.meshes.new('p');me.from_pydata([[(v[a]-c[a])*S for a in range(3)] for v in V],[],F);import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();o=bpy.data.objects.new(q['t'],me);sc.collection.objects.link(o)
    # union of the boxes, then a small edge round so highlights catch
    rm=o.modifiers.new('r','REMESH');rm.mode='SHARP';rm.octree_depth=7;rm.use_remove_disconnected=False
    bv=o.modifiers.new('b','BEVEL');bv.width=.014;bv.use_clamp_overlap=False;bv.segments=3;bv.limit_method='ANGLE';bv.angle_limit=math.radians(30);bv.harden_normals=False;o.modifiers.remove(rm)
    me.materials.append(M[q['t']]);o.location=s['p'];x,y,z,w=s['q'];o.rotation_mode='QUATERNION';o.rotation_quaternion=(w,x,y,z)
bpy.ops.mesh.primitive_uv_sphere_add(segments=192,ring_count=96,radius=R*.997);o=bpy.context.object;bpy.ops.object.shade_smooth();o.data.materials.append(mat('dome','#DAD3C6',.95,.05,0,.06))
bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,-R*1.0));o=bpy.context.object;o.data.materials.append(mat('floor','#B9B2A6',.85,.2))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=lin('#B9B2A6');w.node_tree.nodes['Background'].inputs[1].default_value=.55
def area(loc,size,sy,pw,col=(1,1,1),look=(0,0,1)):
    L=bpy.data.lights.new('a','AREA');L.shape='RECTANGLE';L.size=size;L.size_y=sy;L.energy=pw;L.color=col;o=bpy.data.objects.new('a',L);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(mathutils.Vector(look)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-7,-6,11),1.8,1.8,2050,(1,.98,.95));area((7,6,6.5),6,1.4,800,(1,.95,.9));area((4,-10,5),6,5,160)
c=bpy.data.cameras.new('c');c.lens=float(sys.argv[8]);co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;T_=mathutils.Vector((-.05+LOOKX,0,R*LOOKZ));co.location=T_+(mathutils.Vector((4.2,-10.6,8.6))-mathutils.Vector((-.05,0,R*.36)))*CAMD;co.rotation_euler=(T_-co.location).to_track_quat('-Z','Y').to_euler()
c.dof.use_dof=True;c.dof.focus_distance=(co.location-mathutils.Vector((.5,-1.4,1.2))).length;c.dof.aperture_fstop=5.6
sc.render.engine='CYCLES';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.render.resolution_x=W;sc.render.resolution_y=H;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=float(sys.argv[6]) if len(sys.argv)>6 else 0;sc.render.filepath=OUT;bpy.ops.render.render(write_still=True)
