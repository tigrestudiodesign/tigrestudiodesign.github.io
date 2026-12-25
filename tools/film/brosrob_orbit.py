"""BROSROB film shot: camera orbit round the Chapter 02 robot (BrosRob_V2.3dm, Drive 'BrosRob - Soft-Shell Home Humanoid', 5.7 MB)
dressed in the PERFORMANCE KNIT story from Henry's cmf_stories.json (BrosRob_CMF_pipeline.zip, same folder): zones by object name,
as in his apply_cmf.py. Blender Cycles, shadow catcher on a transparent film (composite with irbis_comp.py).
Env: F3DM FCMF FW FH FSPP FN FARC FAZ FEL FR FLENS FONLY FOUT FSTORY.  /usr/bin/python3.11 tools/film/brosrob_orbit.py"""
import bpy, bmesh, math, os, json
import rhino3dm
from mathutils import Vector
W=int(os.environ.get('FW',1280)); H=int(os.environ.get('FH',720)); SPP=int(os.environ.get('FSPP',10))
NF=int(os.environ.get('FN',48)); ARC=float(os.environ.get('FARC',50)); ONLY=os.environ.get('FONLY')
OUT=os.environ.get('FOUT','/tmp/br/fr/orbit_%03d.png'); STORY=os.environ.get('FSTORY','KNIT')
cmf=json.load(open(os.environ.get('FCMF','/tmp/br/pipe/cmf_stories.json')))
st=cmf['stories'][STORY]['zones']
zone_of={n:z for z,ns in cmf['zones'].items() for n in ns}
def base(n):
    for s in ('_R','_L'):
        if n.endswith(s): return n[:-2]
    return n
def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS={}
def pmat(key,hexc,rough,metal=0.,tex=None,emit=None,coat=0.):
    if key in MATS: return MATS[key]
    m=bpy.data.materials.new(key); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(hexc); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.15
    if emit: b.inputs['Emission Color'].default_value=lin(emit); b.inputs['Emission Strength'].default_value=4.
    if tex in ('knit','rib','spacer','foam'):
        tc=nt.nodes.new('ShaderNodeTexCoord'); 
        if tex in ('knit','rib'):
            wv=nt.nodes.new('ShaderNodeTexWave'); wv.wave_type='BANDS'; wv.bands_direction='Z'
            wv.inputs['Scale'].default_value=320 if tex=='knit' else 220; wv.inputs['Distortion'].default_value=2.5
            nt.links.new(tc.outputs['Object'],wv.inputs['Vector']); src=wv.outputs['Fac']; strength=.18
            b.inputs['Sheen Weight'].default_value=.5; b.inputs['Sheen Tint'].default_value=lin(hexc)
        else:
            nz=nt.nodes.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value=260 if tex=='spacer' else 600
            nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); src=nz.outputs['Distance']; strength=.25 if tex=='spacer' else .06
        bm=nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=strength; bm.inputs['Distance'].default_value=.0006
        nt.links.new(src,bm.inputs['Height']); nt.links.new(bm.outputs['Normal'],b.inputs['Normal'])
    MATS[key]=m; return m
def zmat(z):
    s=st[z]; return pmat('Z_'+z,s['hex'],float(s.get('rough',.6)),float(s.get('metal',0)),s.get('tex'),coat=.3 if s.get('tex') is None and not s.get('metal') else 0)
LAYERFALL={'M5_Black_Glass':lambda:pmat('glass','#0E1012',.06,coat=1.),
 'M6_Light_White':lambda:pmat('lw','#FFFFFF',.3,emit='#FFF6EA'),
 'M7_Light_Cyan':lambda:pmat('lc','#7FE3F0',.3,emit='#5FDDEE'),
 'M3_Metal_Dark':lambda:zmat('HARDWARE'),'M4_Metal_Brushed':lambda:pmat('brushed','#9A9DA2',.32,1.),
 'M1_Shell_White':lambda:zmat('HELMET'),'M2_Shell_Grey':lambda:zmat('TORSO'),'M9_Panel_Lines':lambda:zmat('PANEL_LINES')}
EXTRA={'face_plate':'GLASS','helmet_cap':'HELMET','neck':'COLUMN','hand_back':'HANDS','hip_plate':'PELVIS','waist_actuator':'HARDWARE'}
m3=rhino3dm.File3dm.Read(os.environ.get('F3DM','/tmp/br/v2.3dm'))
L={i:l.FullPath.split('::')[-1] for i,l in enumerate(m3.Layers)}
parts=[]
for k,ob in enumerate(m3.Objects):
    g=ob.Geometry; nm=ob.Attributes.Name or 'part'; b=base(nm)
    vs=[(v.X*.001,v.Y*.001,v.Z*.001) for v in g.Vertices]
    fs=[]
    for i in range(len(g.Faces)):
        f=tuple(g.Faces[i]); fs.append(tuple(f[:3]) if f[2]==f[3] else tuple(f))
    me=bpy.data.meshes.new(nm); me.from_pydata(vs,[],fs); me.update()
    o=bpy.data.objects.new(nm,me); bpy.context.collection.objects.link(o)
    z=zone_of.get(b) or EXTRA.get(b)
    lay=L[ob.Attributes.LayerIndex]
    if z=='GLASS': m=LAYERFALL['M5_Black_Glass']()
    elif lay in ('M5_Black_Glass','M6_Light_White','M7_Light_Cyan'): m=LAYERFALL[lay]()
    elif z and z in st: m=zmat(z)
    else: m=LAYERFALL.get(lay,lambda:zmat('HARDWARE'))()
    me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    me.set_sharp_from_angle(angle=math.radians(40)) if hasattr(me,'set_sharp_from_angle') else None
    parts.append(o)
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in parts for c in o.bound_box]
mn=Vector([min(p[i] for p in pts) for i in range(3)]); mx=Vector([max(p[i] for p in pts) for i in range(3)])
C=(mn+mx)/2; z0=mn.z; S=mx-mn; print('size mm',[round(x*1000) for x in S],flush=True)
UPZ=os.environ.get('FUPY')  # if the model is Y-up
bpy.ops.mesh.primitive_plane_add(size=30,location=(C.x,C.y,z0-0.0005))
fl=bpy.context.object; fm=bpy.data.materials.new('floor'); fm.use_nodes=True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=lin('D5D3CE'); fl.data.materials.append(fm); fl.is_shadow_catcher=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.cycles.max_bounces=4; sc.render.resolution_x=W; sc.render.resolution_y=H
sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
sc.view_settings.exposure=float(os.environ.get('FEXP',0))
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=wd.node_tree.nodes['Background']; bg.inputs[0].default_value=lin('D5D3CE'); bg.inputs[1].default_value=.3
Hh=S.z
def area(loc,size,power,col=(1,1,1),tgt=None):
    bpy.ops.object.light_add(type='AREA',location=loc); Lt=bpy.context.object; Lt.data.size=size; Lt.data.energy=power; Lt.data.color=col
    Lt.rotation_euler=((tgt or C)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); Lt.visible_camera=False; return Lt
k=Hh
area(C+Vector((-1.1*k,-1.0*k,1.1*k)),1.0*k,140*k*k)             # key, big softbox camera-left high
area(C+Vector((1.3*k,-0.8*k,0.2*k)),1.2*k,14*k*k,(.92,.96,1))   # weak cool fill
area(C+Vector((0.3*k,1.2*k,0.9*k)),0.35*k,90*k*k,(1,.97,.92))   # rim from behind
bpy.ops.object.camera_add(); cam=bpy.context.object; sc.camera=cam; cam.data.lens=float(os.environ.get('FLENS',50)); cam.data.shift_x=float(os.environ.get('FSX',0)); cam.data.shift_y=float(os.environ.get('FSY',0))
R=float(os.environ.get('FR',3.4))*k; el=math.radians(float(os.environ.get('FEL',10)))
AZ0=float(os.environ.get('FAZ',-120)); TZ=float(os.environ.get('FTZ',0.0))
frames=[int(ONLY)] if ONLY else range(NF)
for i in frames:
    t=i/max(1,NF-1); s=t*t*(3-2*t)
    az=math.radians(AZ0+ARC*s)
    p=C+Vector((R*math.cos(el)*math.cos(az),R*math.cos(el)*math.sin(az),R*math.sin(el)))
    cam.location=p; cam.rotation_euler=(C+Vector((0,0,TZ*k))-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=OUT%i; bpy.ops.render.render(write_still=True)
    print('frame',i,flush=True)
