"""usage: python3.11 ren.py spec.py outdir W H spp frames(k list "0:1:36" or "1")"""
import sys,os,json,math,runpy,numpy as np,bpy,struct
from mathutils import Vector,Matrix
SPEC,OUT,W,H,SPP=sys.argv[1:6];W,H,SPP=int(W),int(H),int(SPP);os.makedirs(OUT,exist_ok=True)
S=.01
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
MC={}
KIND=dict(steel=(.3,1,0),dark=(.42,.85,0),alu=(.34,1,0),brass=(.25,1,0),foam=(.75,0,.06),rubber=(.62,0,.05),plastic=(.35,0,0),sand=(.95,0,.5),wood=(.6,0,.15),knit=(.85,0,.12),glue=(.25,0,0),clear=(.1,0,0),leather=(.6,0,.15))
def mat(kind,col):
    k=(kind,col)
    if k in MC:return MC[k]
    r,me,gr=KIND[kind];m=bpy.data.materials.new(str(k));m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=lin(col);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=me
    if kind=='plastic':b.inputs['Coat Weight'].default_value=.4
    if kind=='clear':b.inputs['Transmission Weight'].default_value=.75;b.inputs['Alpha'].default_value=.6
    if gr:
        tc=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=60 if kind!='knit' else 90;n.inputs['Detail'].default_value=5;nt.links.new(tc.outputs['Object'],n.inputs['Vector']);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=gr;bp.inputs['Distance'].default_value=.02;nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    MC[k]=m;return m
def stl(f):
    b=open(f,'rb').read()
    n=struct.unpack('<I',b[80:84])[0];a=np.frombuffer(b,np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),n,84)['v'].reshape(-1,3)
    u,i=np.unique(a.round(4),axis=0,return_inverse=True);return u,i.reshape(-1,3)
def add(name,V,F,m,T=None,sm=30):
    F=np.asarray(F);F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
    me=bpy.data.meshes.new(name);me.from_pydata((np.asarray(V)*S).tolist(),[],F.tolist());me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
    if T is not None:T=T.copy();T.translation*=S;o.matrix_world=T
    me.materials.append(m);bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.shade_smooth_by_angle(angle=math.radians(sm));o.select_set(False);return o
G=runpy.run_path(SPEC,init_globals=dict(mat=mat,stl=stl,add=add,Matrix=Matrix,Vector=Vector,np=np,json=json))
groups=G['groups']  # list of dict(objs, dz)
VIEW=Vector(G.get('view',(1,-1.25,.82))).normalized()
rest=[[o.matrix_world.copy() for o in g['objs']] for g in groups]
def ext(k):
    P=[]
    for g,r in zip(groups,rest):
        for o,M in zip(g['objs'],r):
            for c in o.bound_box:P.append(M@Vector(c)+Vector((g.get('dx',0)*S*k,g.get('dy',0)*S*k,g['dz']*S*k)))
    return P
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);bpy.context.collection.objects.link(co);sc.camera=co;cam.type='ORTHO';q=(-VIEW).to_track_quat('-Z','Y');co.rotation_euler=q.to_euler();cam.clip_end=500
R,U=q@Vector((1,0,0)),q@Vector((0,1,0))
XL,XR,YB,YT=G.get('frame',(.04,.66,.05,.89))   # where the stack may sit in the picture (0-1); labels go right
def fit(k):
    P=ext(k);x=[p.dot(R) for p in P];y=[p.dot(U) for p in P];w=max((max(x)-min(x))/(XR-XL),(max(y)-min(y))/(YT-YB)*W/H);return (min(x)+max(x))/2,(min(y)+max(y))/2,w
A,B=fit(0),fit(1);mx=max(p.length for p in ext(1))
def soft(d,sx,sy,p,c='#FFFFFF'):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;l.color=lin(c)[:3];o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o)
    ctr=sum(ext(.5),Vector())/len(ext(.5));o.location=ctr+Vector(d);o.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
s=B[2]/10;soft((-7*s,-5*s,9*s),8*s,6*s,1500*s*s,'#FFF4E6');soft((9*s,-4*s,2*s),5*s,8*s,620*s*s,'#DDE8FF');soft((-3*s,-10*s,1.5*s),9*s,5*s,560*s*s,'#FFFFFF');soft((3*s,9*s,7*s),9*s,3*s,900*s*s)
w=bpy.data.worlds.new('w');w.use_nodes=True;sc.world=w;nt=w.node_tree;bg=nt.nodes['Background'];tc=nt.nodes.new('ShaderNodeTexCoord');se=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],se.inputs[0]);nt.links.new(se.outputs['Z'],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0]);cr.color_ramp.elements[0].color=(.34,.34,.36,1);cr.color_ramp.elements[1].color=(.9,.9,.88,1);bg.inputs[1].default_value=.7
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.film_transparent=True;sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y=W,H;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=G.get('expo',0);sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'

if os.environ.get('FULL'):
    Q=json.loads(os.environ['FULL'])   # {"d":[[x,y,z]..], "c":[x,y,z], "span":mm}
    for g,r,d in zip(groups,rest,Q['d']):
        for o,M in zip(g['objs'],r):
            m=M.copy();m.translation=m.translation+Vector(d)*S;o.matrix_world=m
    cam.ortho_scale=Q['span']*S;c=Vector(Q['c'])*S;co.location=c+VIEW*60;sc.render.image_settings.color_mode='RGBA';sc.view_settings.exposure=Q.get('e',0);sc.cycles.max_bounces=6
    sc.render.filepath=OUT+'/full.png';bpy.context.view_layer.update();bpy.ops.render.render(write_still=True);print('DONE');sys.exit()
import pickle
# one picture (colour + depth) per group, at the assembled scale; comp.py moves and stacks them by depth
PX=float(os.environ.get('PXMM',0)) or W/ (B[2]/S) *1.0      # px per mm at the exploded scale
Z1=min(2.2,B[2]/A[2]); PM=PX*float(os.environ.get('SS',1.6))
sc.view_layers[0].use_pass_z=True;sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16'
meta=dict(pm=PM,A=[v/S for v in A],B=[v/S for v in B],R=list(R),U=list(U),V=list(VIEW),W=W,H=H,rect=(XL,XR,YB,YT),labels=G['labels'],title=G['title'],expo=G.get('expo',0),groups=[])
only=[int(v) for v in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else range(len(groups))
for gi,(g,r) in enumerate(zip(groups,rest)):
    P=[M@Vector(c) for o,M in zip(g['objs'],r) for c in o.bound_box];x=[p.dot(R) for p in P];y=[p.dot(U) for p in P];pad=.03
    x0,x1,y0,y1=min(x)-pad,max(x)+pad,min(y)-pad,max(y)+pad;w=int((x1-x0)/S*PM)+1;h=int((y1-y0)/S*PM)+1
    D=Vector((g.get('dx',0),g.get('dy',0),g['dz']))
    pin=g.get('pin');Pm=[r[0]@Vector(c) for c in g['objs'][0].bound_box];c=Vector(pin)*S if pin else None
    if c is None:
        zz=(min(p.z for p in Pm)+max(p.z for p in Pm))/2;q_=max(Pm,key=lambda p:p.dot(R));c=Vector((q_.x,q_.y,zz))
    meta['groups'].append(dict(x0=x0/S,y1=y1/S,w=w,h=h,d=[D.dot(R),D.dot(U),D.dot(VIEW)],pin=[c.dot(R)/S,c.dot(U)/S],hide=g.get('hide',0)))
    if gi not in only: continue
    for o in bpy.data.objects:
        if o.type=='MESH':o.hide_render=o not in g['objs']
    sc.render.resolution_x,sc.render.resolution_y=w,h;cam.ortho_scale=max(w,h)/PM*S
    co.location=R*((x0+x1)/2)+U*((y0+y1)/2)+VIEW*(mx*3+20);meta['cz']=(mx*3+20)/S
    sc.render.filepath=f'{OUT}/g{gi}.exr';bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
json.dump(meta,open(OUT+'/meta.json','w'));print('DONE',OUT)
