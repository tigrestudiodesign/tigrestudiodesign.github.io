"""TRAMA saddle -> GLB for Substance Stager: smooth yarns, fibre maps, PBR finishes, three cameras. usage: stager_glb.py in.json out.glb"""
import bpy,json,base64,sys,math,numpy as np
from mathutils import Matrix,Vector
D=json.load(open(sys.argv[1]));bpy.ops.wm.read_factory_settings(use_empty=True)
lin=lambda h:[(lambda x:x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(1,3,5)]+[1]
n=512;rng=np.random.default_rng(4)
def tile(name,h,s,cs='Non-Color'):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s;l=np.sqrt(dx*dx+dy*dy+1);a=np.stack([-dx/l/2+.5,-dy/l/2+.5,1/l/2+.5,np.ones_like(h)],-1).astype(np.float32)
    im=bpy.data.images.new(name,n,n);im.colorspace_settings.name=cs;im.pixels.foreach_set(a.ravel());im.pack();return im
y,x=np.mgrid[0:n,0:n]/n
f=lambda k:np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n,n)))*np.exp(-((np.fft.fftfreq(n)[None]*n/k)**2+(np.fft.fftfreq(n)[:,None]*n/(k*6))**2))))
nz=f(18);nz/=nz.std();fib=np.abs(np.sin(math.pi*(12*x+12*y)))**.6*1.0+nz*.12
gr=f(120);gr/=gr.std();FIB=tile('fibre_normal',fib,9);GRN=tile('grain_normal',gr*.1,3)
M={}
def mat(k,c):
    if(k,c)in M:return M[(k,c)]
    q=k.lower();m=bpy.data.materials.new(f"{k.split()[0].replace('/','-')}_{c[1:].upper()}_{len(M)}");m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];I=b.inputs;I['Base Color'].default_value=lin(c);r,mt,tx,sc=.45,0,GRN,.25
    if any(s in q for s in('yarn','tenac','webbing','aramid')):r,tx,sc=.82,FIB,.9
    elif any(s in q for s in('steel','stainless','6061','7075','brass')):mt=1;r=.3
    elif 'tpu' in q:r=.6
    elif 'ink' in q:r,tx=.4,None
    elif 'ply' in q:r=.55
    I['Roughness'].default_value=r;I['Metallic'].default_value=mt
    if tx:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=tx;nm=nt.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=sc;nt.links.new(t.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],I['Normal'])
    M[(k,c)]=m;return m
dec=lambda s,t:np.frombuffer(base64.b64decode(s),dtype=t);tris=0
for b in D['bodies']:
    s=D['shapes'][b['shape']];P=dec(s['positions'],np.float32).reshape(-1,3);F=dec(s['indices'],np.uint32).reshape(-1,3)
    me=bpy.data.meshes.new('m');me.from_pydata(P.tolist(),[],F.tolist());me.update();me.polygons.foreach_set('use_smooth',[True]*len(F));yarn='yarn' in b['material'].lower()
    if not yarn and len(s['normals'])==len(s['positions']):me.normals_split_custom_set_from_vertices(dec(s['normals'],np.float32).reshape(-1,3).tolist())
    o=bpy.data.objects.new(b['id'].split('#')[1].replace('silla.',''),me);bpy.context.collection.objects.link(o);me.materials.append(mat(b['material'],b['color']))
    A=np.array(b['matrix']).reshape(4,4).T;o.matrix_world=Matrix.Translation((0,0,.1681))@Matrix.Scale(.001,4)@Matrix(A.tolist())
    if yarn:
        w=o.modifiers.new('w','WELD');w.merge_threshold=.02;u=o.modifiers.new('s','SUBSURF');u.levels=1;dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me
    # box UVs at real scale: one tile = 6 mm for thread, 20 mm for the rest
    T=6. if yarn else 20.;uv=me.uv_layers.new(name='UVMap');co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);pn=np.empty(len(me.polygons)*3,np.float32);me.polygons.foreach_get('normal',pn);pn=pn.reshape(-1,3);lt=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',lt)
    ax=np.repeat(np.abs(pn).argmax(1),lt);c=co[vi]/T;U=np.where(ax[:,None]==0,c[:,[1,2]],np.where(ax[:,None]==1,c[:,[0,2]],c[:,[0,1]]));uv.data.foreach_set('uv',U.astype(np.float32).ravel());tris+=int((lt-2).sum())
def cam(n,p,l,f):
    c=bpy.data.cameras.new(n);c.lens=f;o=bpy.data.objects.new(n,c);bpy.context.collection.objects.link(o);p,l=Vector(p)/1000+Vector((0,0,.1681)),Vector(l)/1000+Vector((0,0,.1681));o.location=p;o.rotation_euler=(l-p).to_track_quat('-Z','Y').to_euler()
def plain(n,c,r,e=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;I=m.node_tree.nodes['Principled BSDF'].inputs;I['Base Color'].default_value=lin(c);I['Roughness'].default_value=r
    if e:I['Emission Color'].default_value=lin(c);I['Emission Strength'].default_value=e
    return m
v=[];fc=[];pr=[(-2.5,0),(.75,0)]+[(.75+.5*math.sin(a),.5-.5*math.cos(a))for a in np.linspace(0,math.pi/2,24)]+[(1.25,2.6)]
for y_,z_ in pr:v+=[(-3,y_,z_),(3,y_,z_)]
for i in range(len(pr)-1):fc.append((2*i,2*i+1,2*i+3,2*i+2))
me=bpy.data.meshes.new('f');me.from_pydata(v,[],fc);me.polygons.foreach_set('use_smooth',[True]*len(fc));me.materials.append(plain('Fondo_CFC8BA','#CFC8BA',.9));bpy.context.collection.objects.link(bpy.data.objects.new('FONDO',me))
def box(n,p,w,h,c,e):
    me=bpy.data.meshes.new(n);me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,3,2,1)]);me.materials.append(plain(n+'_luz',c,.5,e));o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,.15))-Vector(p)).to_track_quat('-Z','Y').to_euler()
box('SOFTBOX_key',(-.75,.1,.95),.42,.42,'#FFF3E2',10);box('SOFTBOX_rim',(.5,.65,.7),.9,.18,'#FFFFFF',6);box('SOFTBOX_fill',(.95,-.9,.7),.8,.8,'#E6EFFF',.5)
cam('CAM_hero',(330,-430,390),(0,0,-34),49);cam('CAM_macro',(120,-200,170),(-12,-8,0),62);cam('CAM_side',(60,-760,120),(0,0,-40),70)
bpy.ops.export_scene.gltf(filepath=sys.argv[2],export_format='GLB',export_cameras=True,export_yup=True);print('tris',tris)
