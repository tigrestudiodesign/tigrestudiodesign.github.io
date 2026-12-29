# TIGRE STUDIO - TRES VUELTAS. Base comun: tubos, superficies, tejido con Geometry Nodes, set y camara. 1 unidad = 100 mm
import bpy, math
from mathutils import Vector as V
SC=['0138F8','FCA000','A30F47','58BFE6','EE4100','81176C']
def lin(h): return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in [int(h[i:i+2],16)/255 for i in(0,2,4)])+(1,)
def mat(n,h,rough=.4,coat=0.,metal=0.,emi=0.,trans=0.):
    m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); I=b.inputs
    I['Base Color'].default_value=lin(h); I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.1; I['Metallic'].default_value=metal; I['Transmission Weight'].default_value=trans
    if emi: I['Emission Color'].default_value=lin(h); I['Emission Strength'].default_value=emi
    m.diffuse_color=lin(h); return m
def redondear(P,R,cerrado=True,k=10):
    'poligonal con esquinas redondeadas de radio R (lista o numero)'
    n=len(P); out=[]; P=[V(p) for p in P]
    for i in range(n):
        if not cerrado and i in(0,n-1): out.append(P[i]); continue
        a,b,c=P[i-1],P[i],P[(i+1)%n]; u=(a-b).normalized(); w=(c-b).normalized(); ang=u.angle(w)
        r=R[i] if isinstance(R,(list,tuple)) else R
        if ang>math.pi-.02 or r<=0: out.append(b); continue
        d=min(r/math.tan(ang/2),(a-b).length*.49,(c-b).length*.49); r=d*math.tan(ang/2); ce=b+(u+w).normalized()*(r/math.sin(ang/2)); p0=b+u*d-ce; p1=b+w*d-ce; th=p0.angle(p1)
        for j in range(k+1):
            t=j/k; out.append(ce+(p0*math.sin((1-t)*th)+p1*math.sin(t*th))/math.sin(th))
    return out
def tubo(sc,n,P,r=.11,cerrado=True,m=None,res=8):
    c=bpy.data.curves.new(n,'CURVE'); c.dimensions='3D'; s=c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=cerrado
    for q,p in zip(s.points,P): q.co=(*p,1)
    s.use_smooth=True; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True; o=bpy.data.objects.new(n,c); sc.collection.objects.link(o)
    if m: c.materials.append(m)
    return o
def cuerdas(sc,n,L,r,m):
    c=bpy.data.curves.new(n,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=3
    for P in L:
        s=c.splines.new('POLY'); s.points.add(len(P)-1)
        for q,p in zip(s.points,P): q.co=(*p,1)
        s.use_smooth=True
    o=bpy.data.objects.new(n,c); sc.collection.objects.link(o); c.materials.append(m); return o
def superficie(sc,n,f,U=48,W=64):
    'malla con UV a partir de f(u,v), u y v de 0 a 1'
    v=[f(i/U,j/W) for i in range(U+1) for j in range(W+1)]; q=[(i*(W+1)+j,(i+1)*(W+1)+j,(i+1)*(W+1)+j+1,i*(W+1)+j+1) for i in range(U) for j in range(W)]
    m=bpy.data.meshes.new(n); m.from_pydata([tuple(x) for x in v],[],q); uv=m.uv_layers.new(name='UVMap')
    for l in m.loops: i,j=divmod(l.vertex_index,W+1); uv.data[l.index].uv=(i/U,j/W)
    for p in m.polygons: p.use_smooth=True
    o=bpy.data.objects.new(n,m); sc.collection.objects.link(o); o.hide_render=True; o.hide_viewport=False; o.display_type='WIRE'; return o
class Red:
    'arma una red de Geometry Nodes por pasos: un marco de color por paso, con su nota arriba'
    def __init__(s,name):
        s.t=bpy.data.node_groups.new(name,'GeometryNodeTree'); s.t.is_modifier=True; s.t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); s.id={}; s.x=0; s.w=0; s.n=0
    def ent(s,n,ty,d=None,a=None,b=None):
        k=s.t.interface.new_socket(n,in_out='INPUT',socket_type='NodeSocket'+ty); s.id[n]=k.identifier
        if d is not None: k.default_value=d
        if a is not None: k.min_value=a; k.max_value=b
    def paso(s,tit,nota):
        if s.n: s.x+=max(s.w,470)+110
        s.n+=1; s.w=0; s.c=0; s.y=0; f=s.t.nodes.new('NodeFrame'); f.label='PASO %02d  %s'%(s.n,tit); f.label_size=24; f.use_custom_color=True; f.color=lin(SC[(s.n-1)%6])[:3]; t=bpy.data.texts.new('NOTA %s %02d'%(s.t.name[:14],s.n)); t.write(nota); f.text=t; s.f=f
        for k,x in enumerate((0,470)):
            r=s.t.nodes.new('NodeReroute'); r.name='ESQUINA %d %d'%(s.n,k); r.parent=f; r.location=(s.x+x,130)
    def _p(s,n):
        n.parent=s.f; k=1 if n.bl_idname=='NodeGroupInput' else len([i for i in n.inputs if i.enabled])+len([o for o in n.outputs if o.enabled])+2*len([i for i in n.inputs if i.enabled and i.type in('VECTOR','ROTATION')])+3; h=62+k*23
        if s.y and s.y+h>860: s.y=0; s.c+=1
        n.width=170; n.location=(s.x+s.c*215,-s.y-90); s.y+=h+22; s.w=max(s.w,(s.c+1)*215)
    def nd(s,ty,ins=None,out=0,lab=None,**pr):
        n=s.t.nodes.new(ty)
        for k,v in pr.items(): setattr(n,k,v)
        s._p(n)
        if lab: n.label=lab
        for k,v in(ins or {}).items():
            i=n.inputs[k]
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
            else: i.default_value=v
        return n if out is None else n.outputs[out]
    def g(s,name):
        n=s.t.nodes.new('NodeGroupInput'); s._p(n)
        for o in n.outputs: o.hide=o.name!=name
        return n.outputs[name]
    def m(s,op,a,b=0.,lab=None): return s.nd('ShaderNodeMath',{0:a,1:b},operation=op,lab=lab)
def red_tejer():
    'TEJER SOBRE CUALQUIER SUPERFICIE: los hilos viven en el UV y se leen sobre la malla'
    t=bpy.data.node_groups.get('TEJER SOBRE SUPERFICIE')
    if t: return t,t['ids'].to_dict()
    r=Red('TEJER SOBRE SUPERFICIE'); r.ent('Superficie','Object'); r.ent('Hilos U','Int',26,4,200); r.ent('Hilos V','Int',34,4,300); r.ent('Grosor','Float',.075,.01,.4); r.ent('Onda','Float',.07,0,.4); r.ent('Cerrada','Int',0,0,1); r.ent('Material U','Material'); r.ent('Material V','Material')
    r.paso('LA SUPERFICIE','Se escoge una malla con UV.\nPuede venir de Blender, Houdini o Rhino.')
    ob=r.nd('GeometryNodeObjectInfo',{'Object':r.g('Superficie')},out=None,transform_space='RELATIVE'); su=ob.outputs['Geometry']; uv=r.nd('GeometryNodeInputNamedAttribute',{'Name':'UVMap'},data_type='FLOAT_VECTOR'); po=r.nd('GeometryNodeInputPosition'); no=r.nd('GeometryNodeInputNormal')
    out=[]
    for k in(0,1):
        A,B=('Hilos U','Hilos V') if k==0 else ('Hilos V','Hilos U')
        r.paso('HILOS EN UN SENTIDO' if k==0 else 'HILOS EN EL OTRO','Grasshopper: Divide Domain + Iso Curve.\nLineas rectas en el cuadro UV, de 0 a 1.' if k==0 else 'Lo mismo, girado. La onda va al reves para que\nun hilo pase por encima cuando el otro va por debajo.')
        n=r.g(A); q=r.g(B); n1=r.m('SUBTRACT',n,1.) if k==0 else r.m('ADD',r.m('SUBTRACT',n,1.),r.g('Cerrada')); st=r.m('DIVIDE',.99996,n1,'separacion')
        off=r.nd('ShaderNodeCombineXYZ',{(1 if k==0 else 0):st}); ln=r.nd('GeometryNodeMeshLine',{'Count':n,'Start Location':(.00002,.00002,0),'Offset':off},mode='OFFSET',count_mode='TOTAL')
        c=r.nd('GeometryNodeCurvePrimitiveLine',{'Start':(0,0,0),'End':(.99996,0,0) if k==0 else (0,.99996,0)}); c=r.nd('GeometryNodeResampleCurve',{'Curve':c,'Count':r.m('MULTIPLY',q,7.)})
        i=r.nd('GeometryNodeRealizeInstances',{'Geometry':r.nd('GeometryNodeInstanceOnPoints',{'Points':ln,'Instance':c})})
        r.paso('LEER LA SUPERFICIE','Sample UV Surface: a cada punto del cuadro le\nbusca su sitio y su direccion en la malla.')
        p=r.nd('GeometryNodeInputPosition'); xy=r.nd('ShaderNodeSeparateXYZ',{0:p},out=None).outputs
        a,b=(xy[0],xy[1]) if k==0 else (xy[1],xy[0])
        q1=r.m('SUBTRACT',q,1.) if k else r.m('ADD',r.m('SUBTRACT',q,1.),r.g('Cerrada')); n2=r.m('SUBTRACT',n,1.) if k==0 else r.m('ADD',r.m('SUBTRACT',n,1.),r.g('Cerrada')); fa=r.m('MULTIPLY',r.m('ADD',r.m('MULTIPLY',a,q1),r.m('ROUND',r.m('MULTIPLY',b,n2))),math.pi,'fase'); on=r.m('MULTIPLY',r.m('COSINE',fa),r.m('MULTIPLY',r.g('Onda'),1. if k==0 else -1.),'sube y baja')
        P=r.nd('GeometryNodeSampleUVSurface',{'Mesh':su,'Value':po,'UV Map':uv,'Sample UV':p},data_type='FLOAT_VECTOR'); N=r.nd('GeometryNodeSampleUVSurface',{'Mesh':su,'Value':no,'UV Map':uv,'Sample UV':p},data_type='FLOAT_VECTOR')
        so=r.nd('ShaderNodeVectorMath',{0:N,'Scale':on},operation='SCALE'); i=r.nd('GeometryNodeSetPosition',{'Geometry':i,'Position':r.nd('ShaderNodeVectorMath',{0:P,1:so},operation='ADD')}); out.append(i)
    r.paso('GROSOR Y COLOR','Grasshopper: Pipe.\nUn circulo recorre cada hilo.'); e=[]
    for i,mm in zip(out,('Material U','Material V')):
        ci=r.nd('GeometryNodeCurvePrimitiveCircle',{'Resolution':12,'Radius':r.g('Grosor')}); me=r.nd('GeometryNodeSetShadeSmooth',{0:r.nd('GeometryNodeCurveToMesh',{'Curve':i,'Profile Curve':ci,'Fill Caps':True})}); e.append(r.nd('GeometryNodeSetMaterial',{'Geometry':me,'Material':r.g(mm)}))
    j=r.nd('GeometryNodeJoinGeometry',out=None)
    for x in e: r.t.links.new(x,j.inputs[0])
    o=r.t.nodes.new('NodeGroupOutput'); r._p(o); r.t.links.new(j.outputs[0],o.inputs[0]); r.t['ids']=r.id; return r.t,r.id
def tejer(sc,n,sup,hu,hv,gro,onda,mu,mv,cerrada=0):
    t,ids=red_tejer(); me=bpy.data.meshes.new(n); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); m=o.modifiers.new('TEJER','NODES'); m.node_group=t
    for k,v in(('Superficie',sup),('Hilos U',hu),('Hilos V',hv),('Grosor',gro),('Onda',onda),('Cerrada',cerrada),('Material U',mu),('Material V',mv)): getattr(m.properties.inputs,ids[k]).value=v
    return o
def escena(n,bg='ECE8DF',az=-38,el=16,luz=1.):
    sc=bpy.data.scenes.new(n); sc['az']=az; sc['el']=el
    def L(nn,p,e,s,c):
        l=bpy.data.lights.new(nn,'AREA'); l.energy=e*luz; l.size=s; l.color=c; o=bpy.data.objects.new(nn+' '+n,l); o.location=p; o.rotation_euler=(V((0,0,3.5))-V(p)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
    L('PRINCIPAL',(-9,-11,14),2300,6,(1,.92,.84)); L('RELLENO',(13,-5,7),800,8,(.72,.82,1)); L('CONTRALUZ',(4,13,12),1900,5,(1,.84,.7))
    w=bpy.data.worlds.new(n); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=lin(bg); w.node_tree.nodes['Background'].inputs[1].default_value=.8; sc.world=w
    N=48; v=[]
    for i in range(N):
        t=i/(N-1)
        if t<.55: y,z=-60+100*t/.55,0
        elif t<.8: a=(t-.55)/.25*math.pi/2; y,z=40+16*math.sin(a),16*(1-math.cos(a))
        else: y,z=56,16+90*(t-.8)/.2
        v+=[(-260,y,z),(260,y,z)]
    m=bpy.data.meshes.new('FONDO'); m.from_pydata(v,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(N-1)]); [setattr(p,'use_smooth',True) for p in m.polygons]; m.materials.append(mat('FONDO '+bg,bg,.75)); sc.collection.objects.link(bpy.data.objects.new('FONDO '+n,m))
    r=sc.render; r.engine='CYCLES'; r.resolution_x=1600; r.resolution_y=1600; sc.cycles.samples=192; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; return sc
def camara(sc,foco,lente=70,margen=.12,f=None,az=None,el=None,solo=None):
    'la pieza completa, centrada y con aire; el foco en el punto de interes'
    from bpy_extras.object_utils import world_to_camera_view as W
    az=math.radians(sc['az'] if az is None else az); el=math.radians(sc['el'] if el is None else el); c=bpy.data.objects.new('CAMARA '+sc.name,bpy.data.cameras.new(sc.name)); sc.collection.objects.link(c); sc.camera=c; c.data.lens=lente; c.data.clip_end=2000
    dg=sc.view_layers[0].depsgraph; dg.update(); P=[]
    for i in dg.object_instances:
        o=i.object
        if o.type not in('MESH','CURVE') or 'FONDO' in o.name or o.hide_render or (solo and not solo(o)): continue
        m=o.to_mesh(); k=max(1,len(m.vertices)//3000); P+=[i.matrix_world@v.co for v in list(m.vertices)[::k]]; o.to_mesh_clear()
    ce=(V([min(p[a] for p in P) for a in range(3)])+V([max(p[a] for p in P) for a in range(3)]))/2; d=V((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))); D=40.
    q=(-d).to_track_quat('-Z','Y'); rx,ry=q@V((1,0,0)),q@V((0,1,0)); X,Y=sc.render.resolution_x,sc.render.resolution_y; mx=max(X,Y); sx=sy=0
    def caja():
        R=[]
        for p in P: w=p-(ce+d*D); z=-w.dot(d); R.append((w.dot(rx)/z*lente/36-sx,w.dot(ry)/z*lente/36-sy))
        return min(a[0] for a in R),max(a[0] for a in R),min(a[1] for a in R),max(a[1] for a in R)
    for _ in range(12):
        a,b,l,h=caja(); D*=max((b-a)*mx/X,(h-l)*mx/Y)/(1-2*margen); a,b,l,h=caja(); sx+=(a+b)/2; sy+=(l+h)/2
    c.location=ce+d*D; c.rotation_euler=q.to_euler(); c.data.shift_x=sx; c.data.shift_y=sy; a,b,l,h=caja(); a,b,l,h=a*mx/X+.5,b*mx/X+.5,l*mx/Y+.5,h*mx/Y+.5
    print(sc.name,'bordes %.2f %.2f %.2f %.2f'%(a,1-b,l,1-h))
    if f: e=bpy.data.objects.new('FOCO '+sc.name,None); e.location=foco; sc.collection.objects.link(e); c.data.dof.use_dof=True; c.data.dof.focus_object=e; c.data.dof.aperture_fstop=f; c.data.dof.aperture_blades=9
    return c
