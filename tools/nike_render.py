"""Nike page illustrations · renders from the 3D Builds models (Dec 2026).
usage: python3 nike_render.py built.json out.png W H SPP camx,camy,camz lookx,looky,lookz lens(mm) [backdrop]   (camera in mm)
Generic models, redrawn for the page: no brand marks, no real equipment."""
import sys,json,base64,math,os
import numpy as np,bpy
from mathutils import Vector,Matrix
SRC,OUT=sys.argv[1:3];W,H,SPP=map(int,sys.argv[3:6]);v3=lambda s:Vector([float(x)/1000 for x in s.split(',')])
CAM,LOOK=v3(sys.argv[6]),v3(sys.argv[7]);LENS=float(sys.argv[8]);BG=sys.argv[9] if len(sys.argv)>9 else '#CFC8BA'
PAL=json.loads(os.environ.get('PAL','{}'));YARN=int(os.environ.get('YARN','0'));D=json.load(open(SRC));bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
mats={}
def mat(kind,col):
    k=(kind,col)
    if k in mats:return mats[k]
    m=bpy.data.materials.new(kind+col);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];mats[k]=m;I=b.inputs
    I['Base Color'].default_value=lin(col);q=kind.lower();r,spec,coat=.42,.45,.12;bump=None
    if 'tpu' in q:r,spec,coat=.55,.3,0
    elif 'painted' in q or '4130' in q:r,coat=.38,.2
    elif any(s in q for s in('steel','stainless','6061','4130','316','brass','alumin','chrome','metal')):I['Metallic'].default_value=1;r=.28;bump=(900,.00002)
    elif any(s in q for s in('acrylic','glass','clear')):I['Alpha'].default_value=.55;r,coat=.12,1
    elif 'silicone' in q:r,spec,coat=.34,.5,.1;I['Subsurface Weight'].default_value=.12;I['Subsurface Radius'].default_value=(.004,.003,.002)
    elif any(s in q for s in('canvas','tenacity','webbing','knit','yarn','polyester','nylon','textile')):r,spec,coat=.9,.15,0;bump=(1800,.00012);I['Sheen Weight'].default_value=.35
    elif any(s in q for s in('kraft','card','paper')):r,spec,coat=.85,.15,0;bump=(900,.00005)
    elif 'ink' in q:r,spec,coat=.38,.4,.1
    elif 'rubber' in q:r,spec,coat=.7,.25,0
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=bump[0];n.inputs['Detail'].default_value=5;bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=bump[1];nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],I['Normal'])
    I['Roughness'].default_value=r;I['Specular IOR Level'].default_value=spec;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.3;return m
dec=lambda s,t:np.frombuffer(base64.b64decode(s),dtype=t);cache={};lo=1e9
for b in D['bodies']:
    k=(b['shape'],b['color'],b['material']);s=D['shapes'][b['shape']]
    P=dec(s['positions'],np.float32).reshape(-1,3);A=np.array(b['matrix']).reshape(4,4).T
    lo=min(lo,(P@A[:3,:3].T+A[:3,3])[:,2].min())
    if k not in cache:
        F=dec(s['indices'],np.uint32).reshape(-1,3);me=bpy.data.meshes.new('m');me.from_pydata(P.tolist(),[],F.tolist());me.update()
        if len(s['normals'])==len(s['positions']):me.polygons.foreach_set('use_smooth',[True]*len(F));me.normals_split_custom_set_from_vertices(dec(s['normals'],np.float32).reshape(-1,3).tolist())
        me.materials.append(mat(b['material'],PAL.get(b['color'].lower()+'|'+b['material'],PAL.get(b['color'].lower(),b['color']))));cache[k]=me
    o=bpy.data.objects.new(b['id'],cache[k]);bpy.context.collection.objects.link(o);o.matrix_world=Matrix.Scale(.001,4)@Matrix(A.tolist())
    if YARN and any(t in b['material'].lower() for t in('yarn','tenacity')):
        w=o.modifiers.new('w','WELD');w.merge_threshold=.02;sb=o.modifiers.new('s','SUBSURF');sb.levels=sb.render_levels=YARN
S=(CAM-LOOK).length  # scene scale: the lights follow the camera distance
v=[];f=[];pr=[(-4,0),(1.1*S,0)]+[(1.1*S+.7*S*math.sin(a),.7*S-.7*S*math.cos(a))for a in np.linspace(0,math.pi/2,16)]+[(1.8*S,5*S)]
for y,z in pr:v+=[(-9,LOOK.y+y,lo/1000+z-.0002),(9,LOOK.y+y,lo/1000+z-.0002)]
for i in range(len(pr)-1):f.append((2*i,2*i+1,2*i+3,2*i+2))
me=bpy.data.meshes.new('s');me.from_pydata(v,[],f);me.polygons.foreach_set('use_smooth',[True]*len(f));m=mat('Backdrop',BG);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9;m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=0;me.materials.append(m);bpy.context.collection.objects.link(bpy.data.objects.new('s',me))
w=bpy.data.worlds.new('w');w.use_nodes=True;g=w.node_tree.nodes['Background'];g.inputs[0].default_value=lin('#E4E0D8');g.inputs[1].default_value=.42;sc.world=w
def soft(p,sx,sy,e,col):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size=sx*S;l.size_y=sy*S;l.energy=e*S*S;l.color=lin(col)[:3];o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=LOOK+Vector(p)*S;o.visible_camera=False;o.rotation_euler=(LOOK-o.location).to_track_quat('-Z','Y').to_euler()
soft((-1.0,.1,1.05),.5,.5,30,'#FFF6EA');soft((.95,-.9,.8),1,1,10,'#EAF1FF');soft((.2,1.0,.8),1.2,.3,9,'#FFFFFF')
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(co);sc.camera=co;c.clip_start=.005;c.clip_end=50;co.location=CAM;co.rotation_euler=(LOOK-CAM).to_track_quat('-Z','Y').to_euler();c.lens=LENS
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=12;sc.render.resolution_x,sc.render.resolution_y=W,H
sc.view_settings.view_transform='Standard';sc.view_settings.exposure=float(os.environ.get('EXPO',-.35));sc.render.filepath=os.path.abspath(OUT);bpy.ops.render.render(write_still=True)
