"""SOFT SYSTEMS EVO film shot: camera orbit round the E9 print-ready armrest (soft-systems/evo/files/SS03-A_EVO_E9_ARMREST_STL.zip,
unzipped), one TPU colour, Blender Cycles, shadow catcher on a transparent film (composite with irbis_comp.py).
Env: FW FH FSPP FN FARC FONLY FOUT FSTL.  python3.11 tools/film/softevo_orbit.py"""
import bpy, math, os
from mathutils import Vector
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',10))
NF=int(os.environ.get('FN',48)); ARC=float(os.environ.get('FARC',38)); ONLY=os.environ.get('FONLY')
OUT=os.environ.get('FOUT','/tmp/sef/fr/orbit_%03d.png')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=os.environ.get('FSTL','/tmp/e9/SS03-A_EVO_E9_ARMREST.stl'))
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
o.scale=(.001,.001,.001)   # mm -> m
bpy.context.view_layer.update()
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
m=bpy.data.materials.new('TPU'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=lin(os.environ.get('FCOL','F2541C')); b.inputs['Roughness'].default_value=.5
try:
    b.inputs['Subsurface Weight'].default_value=.06; b.inputs['Subsurface Radius'].default_value=(.002,.0008,.0005)
except Exception: pass
o.data.materials.clear(); o.data.materials.append(m)
for p in o.data.polygons: p.use_smooth=False
pts=[o.matrix_world@Vector(c) for c in o.bound_box]
mn=Vector([min(p[i] for p in pts) for i in range(3)]); mx=Vector([max(p[i] for p in pts) for i in range(3)])
C=(mn+mx)/2; z0=mn.z; print('size mm',[(mx[i]-mn[i])*1000 for i in range(3)],flush=True)
bpy.ops.mesh.primitive_plane_add(size=6,location=(C.x,C.y,z0-0.0002))
fl=bpy.context.object; fm=bpy.data.materials.new('floor'); fm.use_nodes=True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=lin('D5D3CE'); fl.data.materials.append(fm); fl.is_shadow_catcher=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=wd.node_tree.nodes['Background']; bg.inputs[0].default_value=lin('D5D3CE'); bg.inputs[1].default_value=.26
def area(loc,size,power,col=(1,1,1)):
    bpy.ops.object.light_add(type='AREA',location=loc); L=bpy.context.object; L.data.size=size; L.data.energy=power; L.data.color=col
    L.rotation_euler=(C-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return L
area(C+Vector((-0.30,-0.25,0.40)),0.35,10)            # key, side-top
area(C+Vector((0.35,-0.20,0.12)),0.45,1.6,(.92,.96,1)) # weak fill
area(C+Vector((0.05,0.32,0.26)),0.18,5,(1,.97,.92))    # rim from behind
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=float(os.environ.get('FLENS',60))
R=float(os.environ.get('FR',0.52)); el=math.radians(float(os.environ.get('FEL',24)))
AZ0=float(os.environ.get('FAZ',-62))
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1); s=t*t*(3-2*t)
    az=math.radians(AZ0+ARC*s); e=el-math.radians(6)*s
    p=C+Vector((R*math.cos(e)*math.cos(az),R*math.cos(e)*math.sin(az),R*math.sin(e)))
    cam.location=p; cam.rotation_euler=(C+Vector((0,0,float(os.environ.get('FTZ',0.014))))-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,flush=True)
