"""HILO FB-01 film shot: the one thread laid on the size 9 last in its real order (NET, heel, bands, strike ribs, toe, T, collar),
from the page's own Rhino file (export with hilo_export.py). The tube grows by arc length while the camera swings from the
lateral heel 3/4 to the lateral toe 3/4. Blender Cycles, shadow catcher on a transparent film (composite with irbis_comp.py).
Env: FW FH FSPP FN FONLY FOUT FNPZ FAZ FARC.  python3.11 tools/film/hilo_lay.py"""
import bpy, math, os, numpy as np
from mathutils import Vector
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',10))
NF=int(os.environ.get('FN',48)); ONLY=os.environ.get('FONLY'); OUT=os.environ.get('FOUT','/tmp/hf/fr/lay_%03d.png')
d=np.load(os.environ.get('FNPZ','/tmp/hf/m9.npz')); P=d['Po']*.001; V=d['V']*.001; F=d['F']
bpy.ops.wm.read_factory_settings(use_empty=True)
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def mat(n,hexc,rough,coat=0.,sss=0.):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(hexc); b.inputs['Roughness'].default_value=rough
    try:
        b.inputs['Coat Weight'].default_value=coat; b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.002,.0008,.0005)
    except Exception: pass
    return m
# the last
me=bpy.data.meshes.new('LAST'); me.from_pydata(V.tolist(),[],F.tolist()); me.update()
last=bpy.data.objects.new('LAST',me); bpy.context.collection.objects.link(last)
for p in me.polygons: p.use_smooth=True
last.data.materials.append(mat('LAST','70747A',.42)); so=last.modifiers.new('s','SOLIDIFY'); so.thickness=.0012; so.offset=-1; so.use_quality_normals=True; so.use_even_offset=False
# the thread: one curve, beveled, grown by length
cu=bpy.data.curves.new('THREAD','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.00056; cu.bevel_resolution=2; cu.use_fill_caps=True
cu.bevel_factor_mapping_end='SPLINE'
sp=cu.splines.new('POLY'); sp.points.add(len(P)-1); sp.points.foreach_set('co',np.c_[P,np.ones(len(P))].ravel().tolist())
th=bpy.data.objects.new('THREAD',cu); bpy.context.collection.objects.link(th); th.data.materials.append(mat('TH','FF5510',.36,0,.18))
L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
tip=bpy.data.objects.new('TIP',None)  # leading end marker for framing only
mn=V.min(0); mx=V.max(0); C=Vector(((mn+mx)/2).tolist()); C.z=mn[2]+.045; z0=float(mn[2])
bpy.ops.mesh.primitive_plane_add(size=6,location=(C.x,C.y,z0-0.0002)); fl=bpy.context.object
fm=mat('floor','D5D3CE',.6); fl.data.materials.append(fm); fl.is_shadow_catcher=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=wd.node_tree.nodes['Background']; bg.inputs[0].default_value=lin('D5D3CE'); bg.inputs[1].default_value=.25
def area(loc,size,power,col=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); A=bpy.context.object; A.data.size=size; A.data.energy=power; A.data.color=col
    A.rotation_euler=(C-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return A
area(C+Vector((-0.42,0.10,0.48)),0.45,float(os.environ.get('FKEY',7)))              # key: large, soft, from the lateral side and above
area(C+Vector((0.40,0.25,0.15)),0.55,1.6,(.92,.96,1))    # weak fill from the medial side
area(C+Vector((0.10,-0.42,0.30)),0.22,6,(1,.97,.92))  # rim from behind the heel
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=float(os.environ.get('FLENS',55))
R=float(os.environ.get('FR',0.56)); AZ0=float(os.environ.get('FAZ',-150)); ARC=float(os.environ.get('FARC',-62))
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1); s=t*t*(3-2*t)
    g=min(1.,t/0.9)  # the thread finishes at 90 %, the camera settles on the finished upper
    cu.bevel_factor_end=max(1e-4,g)
    az=math.radians(AZ0+ARC*s); el=math.radians(26-6*s)
    Rr=R*(1+.16*s); p=C+Vector((Rr*math.cos(el)*math.cos(az),Rr*math.cos(el)*math.sin(az),Rr*math.sin(el)))
    cam.location=p; cam.rotation_euler=(C+Vector((0,0,float(os.environ.get('FTZ',0.018))))-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,flush=True)
