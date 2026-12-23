"""ENCHUFA · renders from the CAD kit (Dec 2026). usage: python3 render.py built.json SHOT out.png W H SPP"""
import sys,json,base64,math,os
import numpy as np,bpy
from mathutils import Vector,Matrix
SRC,SHOT,OUT=sys.argv[1:4];W,H,SPP=map(int,sys.argv[4:7]);MM=.001
D=json.load(open(SRC));bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
mats={}
def mat(kind,col):
    k=(kind,col)
    if k in mats:return mats[k]
    m=bpy.data.materials.new(kind+col);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];mats[k]=m;N=nt.nodes.new;L=nt.links.new
    b.inputs['Base Color'].default_value=lin(col);r,spec,coat=.5,.4,0
    def bump(scale,dist,det=6,vec=None):
        n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det
        if vec:L(vec,n.inputs['Vector'])
        bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=.4;bp.inputs['Distance'].default_value=dist;L(n.outputs['Fac'],bp.inputs['Height']);L(bp.outputs['Normal'],b.inputs['Normal']);return n
    if kind in('Birch plywood','Birch dowel'):
        r,coat=.5,.08;tc=N('ShaderNodeTexCoord');oi=N('ShaderNodeObjectInfo');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.02,.3,.3)
        ad=N('ShaderNodeVectorMath');ml=N('ShaderNodeMath');ml.operation='MULTIPLY';ml.inputs[1].default_value=900;L(oi.outputs['Random'],ml.inputs[0]);cb=N('ShaderNodeCombineXYZ');L(ml.outputs[0],cb.inputs[1]);L(tc.outputs['Object'],ad.inputs[0]);L(cb.outputs[0],ad.inputs[1]);L(ad.outputs[0],mp.inputs['Vector'])
        n=bump(1.0,.00008,7,mp.outputs['Vector']);rp=N('ShaderNodeValToRGB')
        paint=col.upper()=='#FF5A1F';d,l=('#EC4A12','#FF5E24')if paint else('#D9BC8C','#F0DDB8')
        rp.color_ramp.elements[0].color=lin(d);rp.color_ramp.elements[1].color=lin(l);rp.color_ramp.elements[0].position=.34;rp.color_ramp.elements[1].position=.62;L(n.outputs['Fac'],rp.inputs['Fac'])
        # ply edge: 1 mm veneers, every third a dark glue line; only on side faces
        sx=N('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sx.inputs[0]);w=N('ShaderNodeMath');w.operation='MODULO';w.inputs[1].default_value=2.0;L(sx.outputs[2],w.inputs[0]);g=N('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=1.0;L(w.outputs[0],g.inputs[0])
        ge=N('ShaderNodeNewGeometry');sn=N('ShaderNodeSeparateXYZ');L(ge.outputs['Normal'],sn.inputs[0]);ab=N('ShaderNodeMath');ab.operation='ABSOLUTE';L(sn.outputs[2],ab.inputs[0]);lt=N('ShaderNodeMath');lt.operation='LESS_THAN';lt.inputs[1].default_value=.4;L(ab.outputs[0],lt.inputs[0]);mu=N('ShaderNodeMath');mu.operation='MULTIPLY';L(g.outputs[0],mu.inputs[0]);L(lt.outputs[0],mu.inputs[1]);mu2=N('ShaderNodeMath');mu2.operation='MULTIPLY';mu2.inputs[1].default_value=.75;L(mu.outputs[0],mu2.inputs[0])
        mx=N('ShaderNodeMix');mx.data_type='RGBA';L(mu2.outputs[0],mx.inputs[0]);L(rp.outputs['Color'],mx.inputs[6]);mx.inputs[7].default_value=lin('#9A6B3C');L(mx.outputs[2],b.inputs['Base Color'])
    elif kind.startswith('TPE'):r,spec=.42,.45;bump(1500,.00002);b.inputs['Subsurface Weight'].default_value=.06;b.inputs['Subsurface Radius'].default_value=(.002,.002,.002)
    elif kind=='Moulded pulp':r,spec=.95,.1;bump(420,.0005,8)
    elif kind.startswith('Greyboard'):r,spec=.55,.3;bump(2400,.00003)
    elif kind=='UV ink':r,spec=.7,.2
    b.inputs['Roughness'].default_value=r;b.inputs['Specular IOR Level'].default_value=spec;b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.25;return m
def img(path,x,y,w,h,z,M):
    me=bpy.data.meshes.new('p');me.from_pydata([(x-w/2,y-h/2,z),(x+w/2,y-h/2,z),(x+w/2,y+h/2,z),(x-w/2,y+h/2,z)],[],[(0,1,2,3)]);uv=me.uv_layers.new()
    for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=c
    m=bpy.data.materials.new('i');m.use_nodes=True;nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(os.path.abspath(path));b=nt.nodes['Principled BSDF'];nt.links.new(t.outputs['Color'],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.5;me.materials.append(m)
    o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o);o.matrix_world=Matrix.Scale(MM,4)@M;return o
def rounded(o,r):
    pass
dec=lambda s,t:np.frombuffer(base64.b64decode(s),dtype=t)
cache={};objs={}
def mesh(k,b):
    if (k,b['color'])in cache:return cache[(k,b['color'])]
    s=D['shapes'][k];P=dec(s['positions'],np.float32).reshape(-1,3);I=dec(s['indices'],np.uint32).reshape(-1,3);NN=dec(s['normals'],np.float32).reshape(-1,3) if len(s['normals'])==len(s['positions']) else None
    me=bpy.data.meshes.new('m');me.from_pydata(P.tolist(),[],I.tolist());me.update()
    if NN is not None:me.polygons.foreach_set('use_smooth',[True]*len(I));me.normals_split_custom_set_from_vertices(NN.tolist())
    me.materials.append(mat(b['material'],b['color']));cache[(k,b['color'])]=me;return me
SEL={'hero':lambda n:True,'cover':lambda n:True,'kit':lambda n:n.split('.')[0]in('base','tray','rules','deck','lid')or n[0]in'bf','macro':lambda n:n.split('.')[0]in('t_s','t_r','t_n','t_k','t_q','t_a','t_z','t_pt')or n[0]=='w','slider':lambda n:n.startswith('t_s.'),'stack':lambda n:n[:2]in('t_','w0','w1','w2','w3','w4','w5','w6','w7','w8')}[SHOT]
EX={'t_s.body':0,'t_s.pin':7,'t_s.mid':17,'t_s.wheel':31,'t_s.nums':31,'t_s.top':49,'t_s.ink':49,'t_s.words':49,'t_s.rim_0':49}
Ms={}
for b in D['bodies']:
    n=b['id'].split('#')[1];M=Matrix(np.array(b['matrix']).reshape(4,4).T.tolist());Ms[n]=M
    if not SEL(n):continue
    if SHOT=='slider':M=Matrix.Translation((0,0,EX[n]))@M
    o=bpy.data.objects.new(n,mesh(b['shape'],b));bpy.context.collection.objects.link(o);o.matrix_world=Matrix.Scale(MM,4)@M;objs[n]=o
if 'lid'in objs:
    img('g_lid.png',0,0,218.4,186.4,68.06,Ms['lid'])
    side=Ms['lid']@Matrix.Translation((0,-93.56,34))@Matrix.Rotation(math.pi/2,4,'X');img('g_side.png',0,0,218.4,67.6,0,side)
if 'deck'in objs:img('g_card.png',0,0,51,82,9.66,Ms['deck'])
if 'shown_card'in objs:img('g_card.png',0,0,51,82,.46,Ms['shown_card'])
def sweep():
    # a paper-coloured sweep: floor and wall in one curve
    v=[];f=[];pr=[(-2,0),(1.0,0)]+[(1.0+.6*math.sin(a),.6-.6*math.cos(a))for a in np.linspace(0,math.pi/2,14)]+[(1.6,3)]
    for y,z in pr:v+=[(-4,y,z-.0002),(4,y,z-.0002)]
    for i in range(len(pr)-1):f.append((2*i,2*i+1,2*i+3,2*i+2))
    me=bpy.data.meshes.new('s');me.from_pydata(v,[],f);me.polygons.foreach_set('use_smooth',[True]*len(f));m=mat('table',os.environ.get('TABLE','#D6D0C4'));m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.85;me.materials.append(m);o=bpy.data.objects.new('s',me);bpy.context.collection.objects.link(o)
sweep()
w=bpy.data.worlds.new('w');w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=lin('#E4E0D8');bg.inputs[1].default_value=.42;sc.world=w
def soft(loc,look,sx,sy,p,col):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;l.color=lin(col)[:3];o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=loc;o.visible_camera=False;o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
soft((-1.0,.35,.95),(0,.0,0),.6,.6,25,'#FFF6EA');soft((.9,-.9,.8),(0,0,0),1,1,9,'#EAF1FF');soft((.2,1.0,.7),(0,.1,0),1.2,.3,7,'#FFFFFF')
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);bpy.context.collection.objects.link(co);sc.camera=co;cam.clip_start=.005
def aim(loc,look,lens,f=None,foc=None):
    co.location=loc;d=Vector(look)-Vector(loc);co.rotation_euler=d.to_track_quat('-Z','Y').to_euler();cam.lens=lens
    if f:cam.dof.use_dof=True;cam.dof.focus_distance=((Vector(foc)if foc else Vector(look))-Vector(loc)).length;cam.dof.aperture_fstop=f
c=lambda n:Ms[n].translation*MM
if SHOT=='hero':aim((-.03,-.80,.60),(.060,-.004,.012),50,18,(0,-.05,0))
if SHOT=='cover':aim((-.05,-.84,.55),(.062,-.004,.012),50,18,(0,-.05,0));cam.shift_y=.118;cam.lens=40
if SHOT=='kit':p=c('base');aim(p+Vector((.02,-.36,.54)),p+Vector((.052,-.012,.02)),44)
if SHOT=='macro':p=c('t_s.body');aim(p+Vector((-.10,-.21,.135)),p+Vector((.052,-.012,.004)),62,11,p+Vector((.0,-.02,.012)))
if SHOT=='slider':p=c('t_s.body');aim(p+Vector((-.12,-.25,.17)),p+Vector((-.002,.0,.027)),66)
if SHOT=='stack':p=c('t_k.body');aim(p+Vector((.11,-.19,.12)),p+Vector((.042,.006,.012)),66,13,p+Vector((.019,-.006,.02)))
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6;sc.render.resolution_x,sc.render.resolution_y=W,H
sc.view_settings.view_transform='Standard';sc.view_settings.exposure=float(os.environ.get('EXPO',-.35));sc.render.filepath=os.path.abspath(OUT);bpy.ops.render.render(write_still=True)
