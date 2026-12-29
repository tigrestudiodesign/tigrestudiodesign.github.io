"""BROSROB form close-ups, Blender Cycles from BrosRob_V2_rev1.3dm (hard core, wheeled).
python3.11 render.py SRC.3dm OUTDIR SHOT[,SHOT] [--preview] [--clay]"""
import sys, math, bpy, bmesh, rhino3dm as r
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
for o in m.Objects:
    g=o.Geometry; L=m.Layers[o.Attributes.LayerIndex].FullPath.split('::')[-1]; key=L[:2]
    vs=[(g.Vertices[i].X*S,g.Vertices[i].Y*S,g.Vertices[i].Z*S) for i in range(len(g.Vertices))]
    fs=[]
    for i in range(len(g.Faces)):
        f=g.Faces[i]; fs.append([f[0],f[1],f[2]] if f[2]==f[3] else [f[0],f[1],f[2],f[3]])
    me=bpy.data.meshes.new(o.Attributes.Name or 'p'); me.from_pydata(vs,[],fs)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.00005); bm.to_mesh(me); bm.free()
    me.update()
    ob=bpy.data.objects.new(me.name,me); scn.collection.objects.link(ob); me.materials.append(MATS[key])
    for p in me.polygons: p.use_smooth=True
    ob['L']=key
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
 'waist':    ((0.62,-0.88,1.05),(0.11,-0.06,0.875),85,(1.5,-1.4,1.7)),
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
