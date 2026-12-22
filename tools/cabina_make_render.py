# CABINA 01 console exploded view (Blender Cycles, bpy 4.2 on python3.11).
# Input: CABINA_01_B_CONSOLE_DOORS_FLOOR.3dm from Drive (CABINA_01), staged next to this script as b_cdf.3dm.
# Run: python3.11 -c "import sys;sys.argv=[\"x\",\"--\",\"ex\",\"2400\",\"128\",\"col\",\"0.36\"];exec(open(\"cabina_make_render.py\").read())"
import bpy, rhino3dm, bmesh
from mathutils import Vector
def load(path, names):
    m=rhino3dm.File3dm.Read(path)
    objs={}
    for o in m.Objects:
        n=o.Attributes.Name
        if n not in names: continue
        g=o.Geometry
        if hasattr(g,'Faces') and hasattr(g.Faces,'ConvertQuadsToTriangles'): pass
        verts=[(v.X/1000,v.Y/1000,v.Z/1000) for v in g.Vertices]
        faces=[]
        for i in range(len(g.Faces)):
            f=g.Faces[i]
            f=list(f)
            if f[2]==f[3]: faces.append(f[:3])
            else: faces.append(f)
        me=bpy.data.meshes.new(n); me.from_pydata(verts,[],faces); me.validate(); me.update()
        ob=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(ob)
        objs[n]=ob
    return objs
import bpy, sys, math, json, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MODE=args[0] if args else 'ex'      # ex | as
RES=int(args[1]) if len(args)>1 else 600
SPP=int(args[2]) if len(args)>2 else 16
CLAY = len(args)>3 and args[3]=='clay'
bpy.ops.wm.read_factory_settings(use_empty=True)
names=['CONSOLE','CONSOLE_TRIM_L','CONSOLE_TRIM_R','CONSOLE_TRIM_F','CONSOLE_LID','DRIVE_DIAL','DIAL_LIGHT','CUP_RING_0','CUP_0','CUP_RING_1','CUP_1','CONSOLE_STEM','CONSOLE_FOOT','CLIMATE_POD','CLIMATE_KNOB_0','CLIMATE_KNOB_1','CLIMATE_KNOB_2']
O=load('b_cdf.3dm',names)
FLOOR=-0.34
off={'CONSOLE_FOOT':-.34,'CONSOLE_STEM':-.16,'CONSOLE_TRIM_L':.12,'CONSOLE_TRIM_R':.12,'CONSOLE_TRIM_F':.12,'CUP_RING_0':.19,'CUP_RING_1':.19,'CUP_0':.25,'CUP_1':.25,'CONSOLE_LID':.34,'DIAL_LIGHT':.18,'DRIVE_DIAL':.28,'CLIMATE_POD':.18,'CLIMATE_KNOB_0':.28,'CLIMATE_KNOB_1':.28,'CLIMATE_KNOB_2':.28}
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+0.055)/1.055)**2.4 if x>0.04045 else x/12.92 for x in c)+(1,)
def M(name,hexc,rough,metal=0,spec=.5,bump=0,bscale=400,emit=None,coat=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=srgb(hexc); p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal; p.inputs['Specular IOR Level'].default_value=spec
    p.inputs['Coat Weight'].default_value=coat
    if emit: p.inputs['Emission Color'].default_value=srgb(emit); p.inputs['Emission Strength'].default_value=2.5
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=6
        b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.0004
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return m
if CLAY:
    c=M('clay','#9A9A9A',.5)
    mats={n:c for n in names}
else:
    body=M('grain','#2E2E32',.55,bump=.35,bscale=900)
    lid=M('leather','#FF5A1F',.62,spec=.05,bump=.25,bscale=600)
    alu=M('alu','#C8CACC',.28,metal=1)
    knurl=M('knurl','#BFC1C4',.22,metal=1)
    rub=M('rubber','#121214',.8,spec=.3)
    light=M('light','#9CD8FF',.4,emit='#6EC8FF')
    gloss=M('gloss','#121214',.08,spec=.6,coat=1)
    dark=M('dark','#26262A',.5)
    mats={'CONSOLE':body,'CONSOLE_LID':lid,'CONSOLE_TRIM_L':alu,'CONSOLE_TRIM_R':alu,'CONSOLE_TRIM_F':alu,'CUP_RING_0':alu,'CUP_RING_1':alu,'CUP_0':rub,'CUP_1':rub,'DRIVE_DIAL':knurl,'DIAL_LIGHT':light,'CLIMATE_POD':gloss,'CLIMATE_KNOB_0':knurl,'CLIMATE_KNOB_1':knurl,'CLIMATE_KNOB_2':knurl,'CONSOLE_STEM':dark,'CONSOLE_FOOT':dark}
for n,o in O.items():
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    if n in ('CONSOLE_STEM',):
        bmesh.ops.holes_fill(bm,edges=bm.edges,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.append(mats[n])
    for p in o.data.polygons: p.use_smooth=True
    mod=o.modifiers.new('ws','WEIGHTED_NORMAL') if False else None
    o.data.set_sharp_from_angle(angle=math.radians(40)) if hasattr(o.data,'set_sharp_from_angle') else None
    if n.startswith('CUP_RING') or n=='DIAL_LIGHT':
        sm=o.modifiers.new('ss','SUBSURF'); sm.levels=sm.render_levels=2
    if MODE=='ex': o.location.z+=off.get(n,0)
sc=bpy.context.scene
prod=bpy.data.collections.new('prod'); sc.collection.children.link(prod)
for o in O.values():
    sc.collection.objects.unlink(o); prod.objects.link(o)
# cove backdrop
bpy.ops.mesh.primitive_plane_add(size=1)
cv=bpy.context.active_object; cv.name='cove'
bm=bmesh.new()
W=8; segs=32; R=1.0
prof=[(-5,0)]+[(R*math.sin(i/segs*math.pi/2), R*(1-math.cos(i/segs*math.pi/2))) for i in range(segs+1)]+[(R,5)]
vs=[]
for (u,z) in prof:
    vs.append((bm.verts.new((u,-W/2,z)),bm.verts.new((u,W/2,z))))
for i in range(len(vs)-1):
    bm.faces.new((vs[i][0],vs[i][1],vs[i+1][1],vs[i+1][0]))
me=cv.data; bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
cm=M('cove','#7C7C80',.9,spec=.2); me.materials.clear(); me.materials.append(cm)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=85
EL=32
AZ=-62
tgt=Vector((-.54,0,.31 if MODE=='ex' else .33))
dirv=Vector((math.cos(math.radians(AZ)),math.sin(math.radians(AZ)),0)).normalized()
camdist=4.6 if MODE=='ex' else 2.6
cam.location=tgt+dirv*camdist*math.cos(math.radians(EL))+Vector((0,0,camdist*math.sin(math.radians(EL))))
d=tgt-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
# cove sits behind product opposite the camera
cv.location=(tgt.x-dirv.x*0.7, tgt.y-dirv.y*0.7, 0 if MODE=='as' else FLOOR)
cv.rotation_euler=(0,0,math.atan2(-dirv.y,-dirv.x))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.05
def area(name,loc,size,energy,target,sx=None,link=None,color=(1,1,1)):
    L=bpy.data.lights.new(name,'AREA'); L.shape='RECTANGLE'; L.size=size; L.size_y=sx or size; L.energy=energy; L.color=color
    o=bpy.data.objects.new(name,L); sc.collection.objects.link(o); o.location=loc
    dd=Vector(target)-Vector(loc); o.rotation_euler=dd.to_track_quat('-Z','Y').to_euler()
    if link: o.light_linking.receiver_collection=link
    return o
perp=Vector((-dirv.y,dirv.x,0))
LIDK=float(args[4]) if len(args)>4 else 1.0
nolid=bpy.data.collections.new('nolid')
for n,o in O.items():
    if n!='CONSOLE_LID': nolid.objects.link(o)
nolid.objects.link(cv)
rimc=bpy.data.collections.new('rimc')
for n,o in O.items():
    if n!='CONSOLE_LID': rimc.objects.link(o)
kpos=tgt+perp*-1.9+dirv*0.6+Vector((0,0,1.6))
area('key', kpos, 2.2, 220, tgt, 1.4, link=nolid)
lidc=bpy.data.collections.new('lidc'); lidc.objects.link(O['CONSOLE_LID'])
area('keylid', kpos, 2.2, 220*LIDK, tgt, 1.4, link=lidc)
area('fill', tgt+perp*1.8+dirv*1.6+Vector((0,0,0.5)), 2.5, 35, tgt, link=nolid)
area('rim', tgt-dirv*1.6+perp*0.5+Vector((0,0,1.2)), 0.25, 120, tgt, 2.0, link=rimc)
area('top', tgt+Vector((0,0,2.2)), 1.6, 50, tgt, 0.8, link=nolid)
sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0
sc.render.resolution_x=RES; sc.render.resolution_y=int(RES*0.75)
bpy.context.view_layer.update()
# callout anchors
pts={}
for n,o in O.items():
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    c=sum(vs,Vector())/len(vs)
    top=max(vs,key=lambda v:v.z)
    p=world_to_camera_view(sc,cam,c)
    pts[n]=[round(p.x,4),round(1-p.y,4)]
json.dump(pts,open('out/pts_%s.json'%MODE,'w'),indent=1)
sc.render.filepath='out/%s_%s%s.png'%(MODE,RES,'_clay' if CLAY else '')
bpy.ops.render.render(write_still=True)
print('DONE')
