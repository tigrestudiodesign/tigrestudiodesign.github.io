# TIGRE STUDIO - TRES VUELTAS. FASE 4 - BLENDER, LA FOTO. Usa la tela simulada en Houdini y las medidas de Rhino. 1 unidad = 100 mm
import bpy, math, os, json, sys
from vuelta_base import *
pi=math.pi; sin,cos=math.sin,math.cos
DATOS=None
def cuerda_mat(n,h,esc=26.):
    m=bpy.data.materials.get(n)
    if m: return m
    m=mat(n,h,.82); t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Sheen Weight'].default_value=.35
    c=t.nodes.new('ShaderNodeTexCoord'); w=t.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=esc; w.inputs['Detail'].default_value=3; t.links.new(c.outputs['Object'],w.inputs['Vector']); u=t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.45; u.inputs['Distance'].default_value=.02; t.links.new(w.outputs[0],u.inputs['Height']); t.links.new(u.outputs[0],b.inputs['Normal']); return m
def vidrio():
    'vidrio que deja pasar la luz: para las sombras se porta como transparente'
    m=bpy.data.materials.get('VIDRIO')
    if m: return m
    m=mat('VIDRIO','EDF7F2',.01,0,trans=1.); t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['IOR'].default_value=1.45; o=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL'); p=t.nodes.new('ShaderNodeLightPath'); q=t.nodes.new('ShaderNodeBsdfTransparent'); q.inputs[0].default_value=(.94,.98,.96,1); x=t.nodes.new('ShaderNodeMixShader'); t.links.new(p.outputs['Is Shadow Ray'],x.inputs[0]); t.links.new(b.outputs[0],x.inputs[1]); t.links.new(q.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],o.inputs[0]); return m
def mats(tubo_='121214'):
    return dict(T=mat('TUBO TINTA' if tubo_=='121214' else 'TUBO '+tubo_,tubo_,.32,.5),P=cuerda_mat('CUERDA PAPEL','EFE8DA'),P2=cuerda_mat('CUERDA ARENA','D8CCB6'),O=mat('NARANJA TIGRE','FF6318',.38,.4),L=cuerda_mat('CORDON NARANJA','FF6318',40),B=mat('BOMBILLO','FFD6A0',.5,emi=14),V=vidrio())
def suavizar(P,U,V,n=30):
    'plancha las arrugas del borde sin mover el aro: promedio con los vecinos de la misma vuelta'
    P=[list(p) for p in P]; W=V+1
    for _ in range(n):
        Q=[p[:] for p in P]
        for j in range(V):
            for i in range(U):
                a,b=P[((i-1)%U)*W+j],P[((i+1)%U)*W+j]; Q[i*W+j]=[P[i*W+j][k]*.4+(a[k]+b[k])*.3 for k in range(3)]
        for j in range(W): Q[U*W+j]=Q[j][:]
        P=Q
    return P
def leer(f,U,V):
    v=[];vt=[];M={}
    for l in open(os.path.join(DATOS,f)):
        s=l.split()
        if not s: continue
        if s[0]=='v': x,y,z=[float(a)*10 for a in s[1:4]]; v.append((x,-z,y))
        elif s[0]=='vt': vt.append((float(s[1]),float(s[2])))
        elif s[0]=='f':
            for q in s[1:]: a=q.split('/'); u,w=vt[int(a[1])-1]; M[(int(round(u*U)),int(round(w*V)))]=v[int(a[0])-1]
    return [M[(i,j)] for i in range(U+1) for j in range(V+1)]
def malla(col,n,pts,U,V):
    q=[(i*(V+1)+j,(i+1)*(V+1)+j,(i+1)*(V+1)+j+1,i*(V+1)+j+1) for i in range(U) for j in range(V)]; m=bpy.data.meshes.new(n); m.from_pydata(pts,[],q); uv=m.uv_layers.new(name='UVMap')
    for l in m.loops: i,j=divmod(l.vertex_index,V+1); uv.data[l.index].uv=(i/U,j/V)
    for p in m.polygons: p.use_smooth=True
    o=bpy.data.objects.new(n,m); col.objects.link(o); o.hide_render=True; o.display_type='WIRE'; return o
class Col:
    'una coleccion se porta como escena para poder reusar tubo() y cuerdas()'
    def __init__(s,n): s.collection=bpy.data.collections.new(n); s.name=n
def lazo(r=3.,rb=3.3,h=5.7,inc=1.75,baja=1.45,za=.14,d=.155,dy=-1.1,n1=200,n2=360):
    P=[]
    for t,w in [(k/n1*2*pi,0) for k in range(n1+1)]+[(2*pi+k/n2*2*pi,1) for k in range(1,n2)]:
        if not w: k=0; s=1-t/pi
        else: x=t-2*pi; k=min(min(x,2*pi-x)/baja,1); k=k**3*(k*(6*k-15)+10); s=-1+x/pi
        q=(r+d*s)*(1-k)+rb*k; P.append(V((q*sin(t),-q*cos(t)+dy*k,(h-inc*cos(t))*(1-k)+za*k)))
    return P
def lazos_curvas(c,n,L,r,m):
    'vueltas de cordon cerradas'
    k=bpy.data.curves.new(n,'CURVE'); k.dimensions='3D'; k.bevel_depth=r; k.bevel_resolution=3
    for P in L:
        s=k.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True; s.use_smooth=True
        for q,p in zip(s.points,P): q.co=(*p,1)
    o=bpy.data.objects.new(n,k); c.collection.objects.link(o); k.materials.append(m); return o
def pastilla(a,b,r,eje,n=9):
    'estadio que abraza dos puntos a y b, perpendicular al eje'
    a,b=V(a),V(b); u=b-a
    if u.length<1e-4: u=V((0,0,1)).cross(eje)
    u.normalize(); w=eje.normalized().cross(u); return [b+r*(u*cos(t)+w*sin(t)) for t in [-pi/2+pi*i/n for i in range(n+1)]]+[a+r*(u*cos(t)+w*sin(t)) for t in [pi/2+pi*i/n for i in range(n+1)]]
def silla(M,f='silla_vacia.obj',nom='SILLA'):
    c=Col(nom); tubo(c,nom+' TUBO',lazo(),.14,True,M['T'],10); s=malla(c.collection,nom+' TELA DE HOUDINI',suavizar(leer(f,96,30),96,30),96,30); tejer(c,nom+' TEJIDO',s,20,64,.075,.06,M['P'],M['P2'],1)
    'el amarre abraza el tubo y la primera vuelta de cuerda, que ahora va pegada por dentro'
    pl=lambda a,R:V((R*sin(a),-R*cos(a),5.7-1.75*cos(a))); L=[]
    def adentro(a):
        s=1-a/pi
        if a<.5: q=a/.5; q=q*q*(3-2*q); s=-1+(s+1)*q
        return 3+.155*s-.215
    for i in range(64):
        a=2*pi*(i+.5)/64; e=pl(a+.01,3)-pl(a-.01,3); s0=1-a/pi
        if .13<a<2*pi-.13: L.append(pastilla(pl(a,3+.155*s0),pl(a,adentro(a)+.05),.166,e))
    for k in range(11):
        x=-.36+k*.072; L.append(pastilla((x,-3.155,3.95),(x,-2.845,3.95),.17,V((1,0,0))))
    lazos_curvas(c,nom+' AMARRE',L,.03,M['L']); return c.collection
def aro(c,n,r,z,g,m): return tubo(c,n,[(r*cos(2*pi*i/160),r*sin(2*pi*i/160),z) for i in range(160)],g,True,m,10)
def mesa(M):
    c=Col('MESA'); aro(c,'MESA ARO ABAJO',2.1,.11,.11,M['T']); aro(c,'MESA ARO ARRIBA',1.9,4.5,.11,M['T']); g=math.radians(100); W=[]
    for s,m in((-1,M['P2']),(1,M['P'])):
        L=[]
        for i in range(54):
            a=(i+(.5 if s<0 else 0))/54*2*pi; A,B=V((2.1*cos(a),2.1*sin(a),.11)),V((1.9*cos(a+s*g),1.9*sin(a+s*g),4.5)); q=[A.lerp(B,k/12) for k in range(13)]; L.append([p+V((p.x,p.y,0)).normalized()*(.03*s) for p in q])
            for R0,z,b in((2.1,.11,a),(1.9,4.5,a+s*g)): W.append(pastilla((R0*cos(b),R0*sin(b),z),(R0*cos(b),R0*sin(b),z),.125,V((-sin(b),cos(b),0))))
        cuerdas(c,'MESA CUERDAS %d'%s,L,.045,m)
    lazos_curvas(c,'MESA AMARRE',W,.022,M['P'])
    for k in range(3): a=k*2*pi/3; tubo(c,'MESA VARILLA %d'%k,[(1.92*cos(a),1.92*sin(a),.11),(1.72*cos(a+g),1.72*sin(a+g),4.5)],.08,False,M['O'])
    import bmesh
    b=bmesh.new(); bmesh.ops.create_cone(b,cap_ends=True,segments=180,radius1=2.3,radius2=2.3,depth=.1); bmesh.ops.bevel(b,geom=[e for e in b.edges if abs(e.verts[0].co.z-e.verts[1].co.z)<1e-6],offset=.012,segments=1,affect='EDGES'); bmesh.ops.translate(b,verts=b.verts,vec=(0,0,4.665)); me=bpy.data.meshes.new('MESA TAPA'); b.to_mesh(me); b.free(); me.materials.append(M['V']); c.collection.objects.link(bpy.data.objects.new('MESA TAPA',me)); return c.collection
def pata(R0=2.3,q=.9,h=13.7,pt=.4,z0=.14):
    P=[V((R0*sin(a),R0*cos(a),z0)) for a in [math.radians(20+340*i/160) for i in range(161)]]+[V((q*sin(a),R0,z0+q*(1-cos(a)))) for a in [pi/2*i/20 for i in range(1,21)]]
    A=V((q,R0,h)); d=V((-q,-R0,0)); b=d.length/2; d.normalize(); P+=[A]+[A+d*b*(1-cos(a))+V((0,0,b*sin(a))) for a in [pi*i/40 for i in range(1,41)]]; return P+[P[-1]-V((0,0,pt))]
def lampara(M,prendida=1.,nom='LAMPARA'):
    c=Col(nom); Z=8.6; tubo(c,nom+' PATA',pata(),.14,False,M['T'],12)
    for r,z in((1.5,Z),(.78,Z+2.15),(1.1,Z+3.8)): aro(c,nom+' ARO %d'%(r*100),r,z,.05,M['T'])
    g=math.radians(116)
    for k in range(3):
        a=k*2*pi/3; tubo(c,nom+' VARILLA %d'%k,[(1.43*cos(a),1.43*sin(a),Z),(1.03*cos(a+g),1.03*sin(a+g),Z+3.8)],.03,False,M['O']); tubo(c,nom+' CORDON %d'%k,[(1.1*cos(a),1.1*sin(a),Z+3.8),(0,0,13.35)],.028,False,M['L'])
    s=malla(c.collection,nom+' MALLA DE HOUDINI',[(x,y,z+Z) for x,y,z in leer('lampara.obj',96,60)],96,60); tejer(c,nom+' TEJIDO',s,36,48,.027,.028,M['P'],M['P'],1)
    W=[pastilla((R0*cos(b),R0*sin(b),z),(R0*cos(b),R0*sin(b),z),.068,V((-sin(b),cos(b),0))) for R0,z in((1.5,Z),(1.1,Z+3.8)) for b in [2*pi*(i+.5)/48 for i in range(48)]]; lazos_curvas(c,nom+' AMARRE',W,.018,M['L'])
    zb=Z+2.35; b=malla(c.collection,nom+' BOMBILLO',[(.4*sin(pi*(.001+.998*j/20))*cos(2*pi*i/32),.4*sin(pi*(.001+.998*j/20))*sin(2*pi*i/32),zb+.4*cos(pi*j/20)) for i in range(33) for j in range(21)],32,20); b.hide_render=False; b.display_type='TEXTURED'; b.data.materials.append(M['B']); b.visible_shadow=False
    tubo(c,nom+' PORTALAMPARA',[(0,0,zb+.38),(0,0,zb+.85)],.15,False,M['T']); tubo(c,nom+' CABLE',[(0,0,zb+.85),(0,0,13.4)],.022,False,M['T']); tubo(c,nom+' TAPON',[(0,0,13.24),(0,0,13.36)],.145,False,M['O'])
    l=bpy.data.lights.new(nom+' LUZ','POINT'); l.energy=2600*prendida; l.color=(1,.74,.46); l.shadow_soft_size=.08; o=bpy.data.objects.new(nom+' LUZ',l); o.location=(0,0,zb); c.collection.objects.link(o); return c.collection
def poner(sc,col,p=(0,0,0),rz=0):
    e=bpy.data.objects.new('PIEZA '+col.name+' '+sc.name,None); e.instance_type='COLLECTION'; e.instance_collection=col; e.location=p; e.rotation_euler=(0,0,math.radians(rz)); sc.collection.objects.link(e); return e
def cerca(sc,pos,obj,lente,f):
    c=bpy.data.objects.new('CAMARA '+sc.name,bpy.data.cameras.new(sc.name)); c.location=pos; c.rotation_euler=(V(obj)-V(pos)).to_track_quat('-Z','Y').to_euler(); c.data.lens=lente; c.data.dof.use_dof=True; e=bpy.data.objects.new('FOCO '+sc.name,None); e.location=obj; sc.collection.objects.link(e); c.data.dof.focus_object=e; c.data.dof.aperture_fstop=f; c.data.dof.aperture_blades=9; sc.collection.objects.link(c); sc.camera=c
def pared(sc,y,h,suelo):
    for n,v,c in(('FONDO PARED',[(-80,y,-1),(80,y,-1),(80,y,60),(-80,y,60)],h),('FONDO SUELO',[(-80,-60,0),(80,-60,0),(80,y,0),(-80,y,0)],suelo)):
        m=bpy.data.meshes.new(n); m.from_pydata(v,[],[(0,1,2,3)]); m.materials.append(mat('MURO '+c,c,.85)); sc.collection.objects.link(bpy.data.objects.new(n+' '+sc.name,m))
def sin_fondo(sc):
    for o in [o for o in sc.collection.objects if o.name.startswith('FONDO')]: bpy.data.objects.remove(o)
def color_baja(o,vals,U,V):
    'pinta la tela con los milimetros que bajo'
    at=o.data.attributes.new('baja','FLOAT','POINT'); at.data.foreach_set('value',vals); m=bpy.data.materials.get('MAPA') or bpy.data.materials.new('MAPA'); m.use_nodes=True; t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=.6
    if len(t.nodes)<4:
        a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='baja'; r=t.nodes.new('ShaderNodeMapRange'); r.inputs['From Max'].default_value=1.25; k=t.nodes.new('ShaderNodeValToRGB'); e=k.color_ramp.elements; e[0].color=lin('F2EEE6'); e[1].color=lin('A30F47'); e.new(.45).color=lin('FCA000'); e.new(.78).color=lin('FF6318'); k.color_ramp.interpolation='CONSTANT'
        for i in range(1,0): pass
        t.links.new(a.outputs['Fac'],r.inputs['Value']); t.links.new(r.outputs[0],k.inputs[0]); t.links.new(k.outputs[0],b.inputs['Base Color'])
        k.color_ramp.interpolation='LINEAR'
    o.data.materials.append(m); o.hide_render=False; o.display_type='TEXTURED'
def construir():
    M=mats(); S=silla(M); T=mesa(M); L=lampara(M); LA=lampara(M,0.04,'LAMPARA DIA'); E=[]
    def nueva(n,ex=-.35,**k): s=escena(n,**k); s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; s.view_settings.exposure=ex; E.append(s); return s
    grupo=lambda s,l:(poner(s,S,(-4.4,-.3,0),20),poner(s,T,(2.1,-1.5,0),10),poner(s,l,(5.6,1.6,0),-28))
    s=nueva('01 COLECCION',bg='EEECE8',az=0,el=11); grupo(s,LA); s.render.resolution_x=2400; s.render.resolution_y=1800; camara(s,(.5,-1.5,3.2),50,.11,.45)
    s=nueva('02 SILLA',bg='EEECE8',az=-34,el=14); poner(s,S); camara(s,(0,-2.8,4.2),70,.13,.45)
    s=nueva('03 MESA',bg='EEECE8',az=-20,el=15); poner(s,T); camara(s,(0,-2,4.),70,.14,.4)
    s=nueva('04 LAMPARA',ex=.15,bg='1A1714',az=-32,el=4,luz=.05); sin_fondo(s); pared(s,4.2,'6A6058','4A4038'); s.world.node_tree.nodes['Background'].inputs[1].default_value=.05; poner(s,L); s.render.resolution_x=1600; s.render.resolution_y=2000; camara(s,(0,-1.4,10.6),60,.1,.6)
    s=nueva('05 COLECCION NOCHE',ex=.55,bg='141210',az=0,el=9,luz=.22); sin_fondo(s); pared(s,5.4,'5A524A','3A332D'); s.world.node_tree.nodes['Background'].inputs[1].default_value=.07; grupo(s,L); s.render.resolution_x=2400; s.render.resolution_y=1800; camara(s,(.5,-1.5,3.2),50,.11,.5)
    s=nueva('06 DETALLE CRUCE',bg='EEECE8'); poner(s,S); cerca(s,(-3.4,-10.6,6.6),(0,-2.95,3.95),75,.25)
    s=nueva('07 DETALLE MESA',bg='EEECE8'); poner(s,T); cerca(s,(-2.2,-9.6,8.2),(0,-1.2,4.3),70,.22)
    s=nueva('11 DETALLE PANTALLA',ex=-.1,bg='141210',luz=.12); sin_fondo(s); pared(s,5.2,'5A524A','3A332D'); s.world.node_tree.nodes['Background'].inputs[1].default_value=.07; poner(s,L); cerca(s,(-5.2,-9.8,11.6),(0,-.6,10.75),68,.3)
    s=nueva('08 PESO',bg='EEECE8',az=-30,el=16); 
    for i,(f,k) in enumerate((('silla_vacia.obj','baja_vacia'),('silla_persona.obj','baja'))):
        c=Col('SILLA MAPA %d'%i); tubo(c,'MAPA TUBO %d'%i,lazo(),.14,True,M['T'],10); p=leer(f,96,30); o=malla(c.collection,'MAPA TELA %d'%i,p,96,30); R0=[5.7-1.75*cos(2*pi*a/96)*(.06+.94*b/30) for a in range(97) for b in range(31)]; color_baja(o,[max(0,(z-q[2])) for z,q in zip(R0,p)],96,30); poner(s,c.collection,(i*7.6*cos(math.radians(-30)),i*7.6*sin(math.radians(-30)),0))
    s.render.resolution_x=2400; s.render.resolution_y=1350; camara(s,(3,-3,4),70,.11)
    MN=dict(M); MN['T']=mat('TUBO SENAL','FF6318',.3,.6); MN['L']=cuerda_mat('CORDON TINTA','121214',40); SN=silla(MN,nom='SILLA SENAL')
    s=nueva('09 SENAL',bg='FF6318',az=-34,el=14); poner(s,SN); s.render.resolution_x=1600; s.render.resolution_y=2000; camara(s,(0,-2.8,4.2),70,.14,.45)
    for s in E:
        s.cycles.transparent_max_bounces=16; s.cycles.transmission_bounces=16; s.cycles.max_bounces=16
        for o in s.collection.objects:
            if o.type=='LIGHT' and s.name[:2] in('01','03','07') and o.name.startswith('CONTRALUZ'): o.visible_glossy=False
    return E
def correr(R):
    'construye todo, guarda el archivo y deja la cola de renders andando'
    import traceback
    global DATOS
    ns=bpy.app.driver_namespace; DATOS=R+'/DATOS'; D=R+'/RENDERS/04-FINAL'; os.makedirs(D+'/CAIDA',exist_ok=True)
    t=bpy.data.scenes.new('TEMPORAL'); bpy.context.window.scene=t
    for s in [s for s in bpy.data.scenes if s!=t]: bpy.data.scenes.remove(s)
    for k in (bpy.data.objects,bpy.data.collections,bpy.data.node_groups,bpy.data.texts,bpy.data.materials): [k.remove(x) for x in list(k)]
    bpy.data.orphans_purge(do_recursive=True); ss=construir()
    s=escena('10 CAIDA',bg='EEECE8',az=-60,el=9); s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; s.view_settings.exposure=-.35; c=silla(mats(),'silla_persona.obj','SILLA CAIDA'); poner(s,c); camara(s,(0,-2,4.5),70,.13); s.render.resolution_x=s.render.resolution_y=900
    bpy.context.window.scene=ss[0]; bpy.data.scenes.remove(t); p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for d in p.devices: d.use=True
    for q in ss+[s]: q.cycles.device='GPU'; q.cycles.samples=320
    s.cycles.samples=80
    for q in ss: q.render.filepath=D+'/'+q.name.replace(' ','-')+'.png'
    bpy.ops.wm.save_as_mainfile(filepath=R+'/04-BLENDER-FINAL.blend'); ns['cola']=[(q.name,None) for q in ss]+[(s.name,i) for i in range(24)]; ns['hechos']=[]; ns['e']='construido'
    def uno():
        if not ns['cola']: ns['e']='renders listos'; return None
        n,i=ns['cola'].pop(0)
        try:
            if i is not None:
                M=bpy.data.objects['SILLA CAIDA TELA DE HOUDINI']; P=suavizar(leer('caida/f%02d.obj'%i,96,30),96,30); M.data.vertices.foreach_set('co',[a for v in P for a in v]); M.data.update(); bpy.data.scenes[n].render.filepath=D+'/CAIDA/c%02d.png'%i
            bpy.ops.render.render(write_still=True,scene=n); ns['hechos'].append((n,i))
        except Exception: ns['e']=traceback.format_exc()
        return .6
    bpy.app.timers.register(uno,first_interval=1)
