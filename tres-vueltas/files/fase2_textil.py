# TIGRE STUDIO - TRES VUELTAS. FASE 2 - HOUDINI, EL TEXTIL. Metros, Y arriba. Correr dentro de Houdini 22.
import hou, os
R=os.environ.get("TRES_VUELTAS","C:/TRES-VUELTAS")
SC=['0138F8','FCA000','A30F47','58BFE6','EE4100','81176C']
col=lambda h: hou.Color([(int(h[i:i+2],16)/255) for i in(0,2,4)])
class Red:
    'cada paso es una franja de color, de arriba hacia abajo, con su nota al lado'
    def __init__(s,name,note):
        s.g=hou.node('/obj').createNode('geo',name); s.y=0; s.n=0; s.g.setComment(note); s.g.setGenericFlag(hou.nodeFlag.DisplayComment,True)
    def paso(s,t,nota,nodos):
        'nodos: lista de filas; cada fila es una lista de nodos'
        c=col(SC[s.n%6]); s.n+=1; b=s.g.createNetworkBox(); b.setComment('PASO %02d   %s'%(s.n,t)); b.setColor(c); y0=s.y
        for f in nodos:
            for i,n in enumerate(f): n.setPosition(hou.Vector2(i*3.4,s.y)); n.setColor(c); b.addItem(n)
            s.y-=1.25
        k=s.g.createStickyNote(); k.setText(nota); k.setColor(hou.Color((.95,.93,.9))); k.setTextSize(.32); h=max(1.9,(y0-s.y)); k.setBounds(hou.BoundingRect(-7.6,s.y+.75,-1.4,s.y+.75+h)); b.addItem(k)
        b.setBounds(hou.BoundingRect(-8,s.y+.5,10.5,max(y0+1.0,s.y+.75+h+.5))); s.y=b.position()[1]-1.9
    def nd(s,ty,name,*ins,**p):
        n=s.g.createNode(ty,name)
        for i,x in enumerate(ins):
            if x is not None: n.setInput(i,*(x if isinstance(x,tuple) else (x,)))
        for k,v in p.items():
            q=n.parmTuple(k) if isinstance(v,(tuple,list)) else n.parm(k)
            if q is None: raise Exception(ty+' '+k)
            q.set(v)
        return n
    def vex(s,name,code,*ins,cls='detail',**p):
        n=s.nd('attribwrangle',name,*ins); n.parm('class').set(cls); n.parm('snippet').set(code); g=n.parmTemplateGroup()
        for k,(lab,v) in p.items(): g.append(hou.IntParmTemplate(k,lab,1,default_value=(v,)) if isinstance(v,int) else hou.FloatParmTemplate(k,lab,1,default_value=(v,),min=0,max=max(1,v*2)))
        n.setParmTemplateGroup(g); return n
LAZO='''// UN SOLO TUBO, DOS VUELTAS. Arriba cierra el aro, se cruza adelante consigo mismo y baja a un arco de apoyo
float r=chf("radio"),rb=chf("radio_piso"),h=chf("alto"),inc=chf("inclina"),za=.014,d=.0155; int L=addprim(0,"polyline");
for(int i=0;i<560;i++){ float t,k=0,s; if(i<=200){t=i/200.*2*PI; s=1-t/PI;} else {t=2*PI+(i-200)/360.*2*PI; float x=t-2*PI; k=min(min(x,2*PI-x)/chf("bajada"),1); k=k*k*k*(k*(6*k-15)+10); s=-1+x/PI;}
 float q=(r+d*s)*(1-k)+rb*k; addvertex(0,L,addpoint(0,set(q*sin(t),(h-inc*cos(t))*(1-k)+za*k,q*cos(t)+chf("adelanto")*k))); }
setprimintrinsic(0,"closed",L,1);'''
TEJER='''// TEJER: el hilo vive en el cuadro UV y se lee sobre la tela ya simulada. Entrada 1 = tela
int A=chi("hilos_u"),B=chi("hilos_v"); float on=chf("onda");
for(int k=0;k<2;k++){ int n=k?B:A,q=k?A:B; for(int i=0;i<n;i++){ int L=addprim(0,"polyline"); setprimattrib(0,"familia",L,k);
  float c=k? i/float(n) : i/float(n-1); int M=q*6; for(int j=0;j<=M;j++){ float t=j/float(M); vector uv=k?set(c,t,0):set(t,c,0); uv=clamp(uv,.0005,.9995);
   vector P=uvsample(1,"P","uv",uv),N=normalize(vector(uvsample(1,"N","uv",uv)));
   float f=PI*(t*(k?q-1:q)+i); addvertex(0,L,addpoint(0,P+N*on*cos(f)*(k?-1:1))); } } }'''
def telar(r,sim,hu,hv,on,gro,ultimo):
    n=r.nd('normal','NORMALES',sim); n.parm('type').set(0); t=r.vex('TEJER',TEJER,None,n,hilos_u=('Hilos U',hu),hilos_v=('Hilos V',hv),onda=('Onda (m)',on)); w=r.nd('polywire','GROSOR_HILO',t); w.parm('radius').set(gro); w.parm('div').set(6); return n,t,w
def silla():
    r=Red('SILLA','un tubo, una hamaca, el peso de una persona')
    a=r.vex('LAZO',LAZO,radio=('Radio aro',.30),radio_piso=('Radio piso',.33),adelanto=('Base adelante',.11),alto=('Alto centro',.57),inclina=('Inclinacion',.175),bajada=('Bajada',1.45)); tb=r.nd('polywire','TUBO_28mm',a); tb.parm('radius').set(.014); tb.parm('div').set(12)
    r.paso('EL TUBO','Grasshopper: Interpolate + Pipe.\nUna sola curva cerrada de 28 mm.',[[a],[tb]])
    g=r.nd('grid','CUADRO_UV',rows=97,cols=31); g.parmTuple('size').set((1,1))
    m=r.vex('DISCO','// el cuadro UV se enrolla en un disco plano que llena el aro\nfloat u=clamp(@P.z+.5,0,1),v=clamp(@P.x+.5,0,1); f@u_=u; f@v_=v; float a=2*PI*u,k=.06+.94*v,s=1-a/PI; if(a<.5)s=lerp(-1.0,s,smooth(0,.5,a)); float r=chf("../LAZO/radio")+.0155*s-.0215; // el borde sigue la cara de ADENTRO del tubo\n @P=set(r*k*sin(a),chf("../LAZO/alto")-chf("../LAZO/inclina")*k*cos(a),r*k*cos(a)); if(v>.999)setpointgroup(0,"borde",@ptnum,1);',g,cls='point')
    uv=r.vex('UV_EN_VERTICES','v@uv=set(point(0,"u_",@ptnum),point(0,"v_",@ptnum),0);',m,cls='vertex'); fu=r.nd('fuse','CERRAR_COSTURA',uv)
    r.paso('LA TELA PLANA','Grasshopper: Divide Domain.\nUn cuadro de 96 x 30 celdas enrollado en disco.\nEl borde sigue la cara de adentro del tubo:\nasi la tela nunca pasa por debajo de la varilla.',[[g],[m],[uv],[fu]])
    out={}; F=[]; W=[]; S=[]; Z=[]
    for i,(nm,kg) in enumerate((('VACIA',0.),('CON_PERSONA',80.))):
        w=r.vex('PESO_'+nm,'// masa real en kg: el tejido mas la persona repartida alrededor del asiento\nfloat tela=chf("tela")/npoints(0),d=length(v@P-set(0,chf("../LAZO/alto"),-.01)),p=exp(-pow(d/chf("ancho"),2)); f@peso=p; f@mass=tela; f@thickness=.004;',fu,cls='point',tela=('Tejido kg',1.1),ancho=('Ancho del cuerpo m',.17))
        e=r.vex('REPARTIR_'+nm,'float s=0; for(int i=0;i<npoints(0);i++)s+=point(0,"peso",i); for(int i=0;i<npoints(0);i++){float m=point(0,"mass",i),p=point(0,"peso",i); setpointattrib(0,"mass",i,m+chf("persona")*p/s);}',w,persona=('Persona kg',kg))
        c=r.nd('vellumconstraints','TELA_'+nm,e); c.parm('constrainttype').set('cloth'); c.parm('domass').set(0); c.parm('dothickness').set(0); c.parm('pingroup').set('borde'); c.parm('stretchrestscale').set(1.07); c.parm('stretchdampingratio').set(.01); c.parm('stretchstiffnessexp').set(10); c.parm('bendstiffnessexp').set(-3)
        v=r.nd('vellumsolver','SOLVER_'+nm,(c,0),(c,1)); v.parm('substeps').set(5); v.parm('niter').set(300); v.parm('veldamping').set(.12); v.parm('doselfcollisions').set(0); v.parm('enablecollisions').set(0); v.parm('dowind').set(0)
        W+=[w,e]; S+=[c]; Z+=[v]
    r.paso('EL PESO','Dos copias de la misma tela: una vacia\ny otra con 80 kg repartidos en el asiento.\nLa masa va en kilos de verdad.',[[W[0],W[2]],[W[1],W[3]]]); r.paso('AMARRAR','Vellum Cloth: el borde queda fijo al tubo.\nLa tela se corta 7 % mas grande que el aro:\nese sobrante es la barriga de la hamaca.',[S])
    r.paso('DEJAR CAER','El solver suelta la tela y la gravedad\nhace la forma. 72 cuadros.',[Z])
    ts=[]; md=[]
    for nm,v in zip(('VACIA','CON_PERSONA'),Z):
        t=r.nd('timeshift','ASENTADA_'+nm,(v,0)); t.parm('frame').deleteAllKeyframes(); t.parm('frame').set(72); ts.append(t)
        md.append(r.vex('MEDIR_'+nm,'''// cuanto baja la tela frente al plano del aro (mm) y cuanto se estira cada punto
vector p0=point(1,"P",@ptnum); float s=0; int q[]=neighbours(0,@ptnum);
foreach(int j;q){ vector a=point(0,"P",j),b=point(1,"P",j); s+=distance(@P,a)/max(distance(p0,b),1e-6); }
f@estira=s/len(q)-1.07; f@baja=(p0.y-@P.y)*1000; vector c0={.95,.93,.9},c1={1,.35,.12}; @Cd=lerp(c0,c1,clamp(f@baja/170,0,1));''',t,fu,cls='point'))
    r.paso('MEDIR','Timeshift: se guarda la tela ya quieta.\nColor = milimetros que baja. Naranja = baja mas.',[ts,md])
    n,t,w=telar(r,md[0],20,64,.006,.0075,1); ou=r.nd('null','SILLA_TERMINADA',r.nd('merge','JUNTAR',tb,w)); r.paso('TEJER','Grasshopper: Iso Curve + Weave + Pipe.\n20 vueltas y 64 rayos leen la tela simulada.',[[n],[t],[w],[r.g.node('JUNTAR')],[ou]]); ou.setDisplayFlag(True); ou.setRenderFlag(True); return r
def lampara():
    r=Red('LAMPARA','de pie: un tubo, una pantalla de malla que cuelga')
    pt=r.vex('PATA','''// UN SOLO TUBO: da la vuelta en el piso, sube y se dobla para que la pantalla cuelgue en el centro de la base
float R=chf("radio_base"),q=chf("doblez"),z0=.014,h=chf("alto"); vector P[]; for(int i=0;i<=120;i++){float t=radians(20)+i/120.*radians(340); append(P,set(R*sin(t),z0,-R*cos(t)));}
for(int i=1;i<=16;i++){float t=i/16.*PI/2; append(P,set(q*sin(t),z0+q*(1-cos(t)),-R));}
vector a=set(q,0,-R),d=normalize(-a); float b=length(a)/2; append(P,a+set(0,h,0)); for(int i=1;i<=32;i++){float t=i/32.*PI; append(P,a+set(0,h+b*sin(t),0)+d*b*(1-cos(t)));} append(P,set(0,h-chf("punta"),0));
int L=addprim(0,"polyline"); foreach(vector p;P)addvertex(0,L,addpoint(0,p));''',radio_base=('Radio base',.23),doblez=('Radio del doblez',.09),alto=('Alto del poste',1.37),punta=('Punta',.04)); w0=r.nd('polywire','TUBO_28mm',pt); w0.parm('radius').set(.014); w0.parm('div').set(12)
    r.paso('LA PATA','El mismo tubo de la silla: una vuelta en el piso,\nsube y se dobla. La punta queda en el centro.',[[pt],[w0]])
    a=r.vex('AROS','// tres aros: abajo, cintura y arriba\nfloat y[]=array(0,chf("altura_cintura"),chf("alto")),q[]=array(chf("radio_abajo"),chf("radio_cintura"),chf("radio_arriba")); for(int k=0;k<3;k++){int L=addprim(0,"polyline"); for(int i=0;i<96;i++){float t=i/96.*2*PI; addvertex(0,L,addpoint(0,set(q[k]*cos(t),y[k],q[k]*sin(t))));} setprimintrinsic(0,"closed",L,1);}',radio_abajo=('Radio abajo',.15),radio_cintura=('Radio cintura',.078),radio_arriba=('Radio arriba',.11),altura_cintura=('Altura cintura',.215),alto=('Alto',.38))
    b=r.vex('VARILLAS','// tres varillas rectas, inclinadas: hacen el trabajo de separar los aros\nfloat g=radians(chf("giro")); for(int k=0;k<3;k++){float t=k*2*PI/3; float a=.143,b=.103; int L=addprim(0,"polyline"); addvertex(0,L,addpoint(0,set(a*cos(t),0,a*sin(t)))); addvertex(0,L,addpoint(0,set(b*cos(t+g),chf("../AROS/alto"),b*sin(t+g))));}',giro=('Giro grados',116.)); w1=r.nd('polywire','AROS_10mm',a); w1.parm('radius').set(.005); w1.parm('div').set(12); w2=r.nd('polywire','VARILLAS_6mm',b); w2.parm('radius').set(.003); w2.parm('div').set(10)
    r.paso('AROS Y VARILLAS','Tres aros y tres varillas rectas inclinadas.\nLas varillas empujan, la malla hala.',[[a,b],[w1,w2]])
    g=r.nd('grid','CUADRO_UV',rows=97,cols=61); g.parmTuple('size').set((1,1))
    m=r.vex('MANGA','// un cilindro recto. La fila de la cintura se marca para amarrarla al aro del medio\nfloat u=clamp(@P.z+.5,0,1),v=clamp(@P.x+.5,0,1); f@u_=u; f@v_=v; float a=2*PI*u,R=lerp(chf("../AROS/radio_abajo"),chf("../AROS/radio_arriba"),v); @P=set(R*cos(a),lerp(0,chf("../AROS/alto"),v),R*sin(a)); if(v<.001||v>.999)setpointgroup(0,"puntas",@ptnum,1); if(abs(v-.5333)<.004)setpointgroup(0,"cintura",@ptnum,1); f@mass=.12/npoints(0); f@thickness=.002;',g,cls='point')
    uv=r.vex('UV_EN_VERTICES','v@uv=set(point(0,"u_",@ptnum),point(0,"v_",@ptnum),0);',m,cls='vertex'); fu=r.nd('fuse','CERRAR_COSTURA',uv)
    r.paso('LA MANGA','Un tubo recto de malla, como una media,\nantes de ponerlo sobre los aros.',[[g],[m],[uv],[fu]])
    an=r.vex('CERRAR_CINTURA','// en 40 cuadros el aro del medio se aprieta y se lleva la malla\nfloat k=smooth(1,40,@Frame); if(inpointgroup(0,"cintura",@ptnum)){ vector h=set(@P.x,0,@P.z); float R=length(h); h*=lerp(R,chf("../AROS/radio_cintura")+.0065,k)/R; @P=set(h.x,lerp(@P.y,chf("../AROS/altura_cintura"),k),h.z);}',fu,cls='point')
    c=r.nd('vellumconstraints','MALLA_ELASTICA',an); c.parm('constrainttype').set('cloth'); c.parm('domass').set(0); c.parm('dothickness').set(0); c.parm('pingroup').set('puntas cintura'); c.parm('matchanimation').set(1); c.parm('stretchrestscale').set(.72); c.parm('stretchstiffnessexp').set(3); c.parm('bendstiffnessexp').set(-4)
    v=r.nd('vellumsolver','SOLVER',(c,0),(c,1)); v.parm('substeps').set(4); v.parm('niter').set(200); v.parm('veldamping').set(.15); v.parm('doselfcollisions').set(0); v.parm('enablecollisions').set(0); v.parm('dowind').set(0)
    t=r.nd('timeshift','TENSA',(v,0)); t.parm('frame').deleteAllKeyframes(); t.parm('frame').set(72); r.paso('TENSAR','La malla se corta 28 % mas chica que la manga,\nasi que hala para cerrarse. La cintura la guia.',[[an],[c],[v],[t]])
    n,q,w=telar(r,t,36,48,.0028,.0027,1); pa=r.nd('merge','PANTALLA',w1,w2,w); xf=r.nd('xform','COLGAR',pa); xf.parm('ty').set(.86); ou=r.nd('null','LAMPARA_TERMINADA',r.nd('merge','JUNTAR',w0,xf)); r.paso('TEJER','36 vueltas y 48 hilos verticales.\nEntre hilo e hilo queda el hueco de la luz.',[[n],[q],[w]]); r.paso('COLGAR','La pantalla sube 860 mm y cuelga de la punta.\nEl bombillo queda en la mitad.',[[pa],[xf],[r.g.node('JUNTAR')],[ou]]); ou.setDisplayFlag(True); ou.setRenderFlag(True); return r
def mesa():
    r=Red('MESA','cuerdas rectas que dibujan una curva')
    a=r.vex('AROS','float y[]=array(.011,chf("alto")),q[]=array(chf("radio_abajo"),chf("radio_arriba")); for(int k=0;k<2;k++){int L=addprim(0,"polyline"); for(int i=0;i<96;i++){float t=i/96.*2*PI; addvertex(0,L,addpoint(0,set(q[k]*cos(t),y[k],q[k]*sin(t))));} setprimintrinsic(0,"closed",L,1);}',radio_abajo=('Radio abajo',.21),radio_arriba=('Radio arriba',.19),alto=('Alto',.45)); w1=r.nd('polywire','AROS_22mm',a); w1.parm('radius').set(.011); w1.parm('div').set(12)
    r.paso('DOS AROS','Todo lo curvo de esta mesa sale de aqui.',[[a],[w1]])
    c=r.vex('CUERDAS','// cada cuerda es una RECTA entre los dos aros, corrida un angulo. Media ida, media vuelta\nint n=chi("cuerdas"); float g=radians(chf("giro")),a=chf("../AROS/radio_abajo"),b=chf("../AROS/radio_arriba"),h=chf("../AROS/alto"),L=0; for(int s=-1;s<2;s+=2)for(int i=0;i<n;i++){float t=(i+(s<0?.5:0))/float(n)*2*PI; vector A=set(a*cos(t),.011,a*sin(t)),B=set(b*cos(t+s*g),h,b*sin(t+s*g)); L=distance(A,B); int p=addprim(0,"polyline"); addvertex(0,p,addpoint(0,A)); addvertex(0,p,addpoint(0,B)); setprimattrib(0,"familia",p,s);} f@largo_cuerda_mm=L*1000; f@cuerda_total_m=L*n*2;',cuerdas=('Cuerdas por sentido',54),giro=('Giro grados',100.)); w2=r.nd('polywire','CUERDA_9mm',c); w2.parm('radius').set(.0045); w2.parm('div').set(6)
    r.paso('CUERDAS RECTAS','Grasshopper: dos Divide Curve + Shift List + Line.\nSe corre la lista y las rectas dibujan\nun reloj de arena. Nada esta doblado.',[[c],[w2]])
    b=r.vex('VARILLAS','// tres tubos en el mismo angulo de las cuerdas, por dentro: empujan los aros\nfloat g=radians(chf("../CUERDAS/giro")); for(int k=0;k<3;k++){float t=k*2*PI/3; vector A=set(.192*cos(t),.011,.192*sin(t)),B=set(.172*cos(t+g),chf("../AROS/alto"),.172*sin(t+g)); int p=addprim(0,"polyline"); addvertex(0,p,addpoint(0,A)); addvertex(0,p,addpoint(0,B));}'); w3=r.nd('polywire','VARILLAS_16mm',b); w3.parm('radius').set(.008); w3.parm('div').set(10); r.paso('VARILLAS','Las cuerdas solo halan. Tres tubos inclinados\nempujan los aros y cierran la estructura.',[[b],[w3]])
    tp=r.nd('tube','TAPA_DE_VIDRIO'); tp.parm('type').set('poly'); tp.parm('cap').set(1); tp.parm('cols').set(96); tp.parmTuple('rad').set((.23,.23)); tp.parm('height').set(.01); tp.parm('ty').setExpression('ch("../AROS/alto")+.011+.005'); r.paso('LA TAPA','Vidrio de 10 mm, 460 de diametro.\nEs transparente para que el tejido se siga viendo.',[[tp]]); ou=r.nd('null','MESA_TERMINADA',r.nd('merge','JUNTAR',w1,w2,w3,tp)); r.paso('LA MESA','Todo junto.',[[r.g.node('JUNTAR')],[ou]]); ou.setDisplayFlag(True); ou.setRenderFlag(True); return r
def todo():
    hou.hipFile.clear(suppress_save_prompt=True); hou.setUpdateMode(hou.updateMode.Manual); hou.setFps(24); hou.playbar.setFrameRange(1,72); hou.playbar.setPlaybackRange(1,72); hou.setFrame(1)
    for i,f in enumerate((silla,mesa,lampara)): q=f(); q.g.setPosition(hou.Vector2(i*4,0)); q.g.setColor(col(SC[i])); q.g.parm('tx').set((i-1)*.8)
    hou.hipFile.save(R+'/02-HOUDINI-TEXTIL.hipnc')

def guardar():
    'exporta las telas quietas, los cuadros de la caida y las medidas'
    import json; os.makedirs(R+'/DATOS/caida',exist_ok=True); g=lambda p:hou.node('/obj/'+p).geometry()
    for a,b in (('SILLA/MEDIR_VACIA','silla_vacia'),('SILLA/MEDIR_CON_PERSONA','silla_persona'),('LAMPARA/TENSA','lampara')): g(a).saveToFile(R+'/DATOS/'+b+'.obj')
    s=hou.node('/obj/SILLA/SOLVER_CON_PERSONA'); [s.geometryAtFrame(f).saveToFile(R+'/DATOS/caida/f%02d.obj'%i) for i,f in enumerate(range(1,73,3))]
    D={}
    for n in ('SILLA','MESA','LAMPARA'):
        q=hou.node('/obj/'+n); D[n]={'nodes':[[c.name(),c.type().name().split('::')[0],list(c.position()),[round(x,3) for x in c.color().rgb()],[i.name() for i in c.inputs() if i]] for c in q.children()],'boxes':[[b.comment(),list(b.position()),list(b.size()),[round(x,3) for x in b.color().rgb()]] for b in q.networkBoxes()],'notes':[[k.text(),list(k.position()),list(k.size())] for k in q.stickyNotes()]}
    with open(R+'/DATOS/redes_houdini.json','w') as f: json.dump(D,f)
    M={}
    for n in ('VACIA','CON_PERSONA'):
        a=g('SILLA/MEDIR_'+n); P=a.pointFloatAttribValues('P'); v=a.pointFloatAttribValues('v_'); M[n]={'centro_mm':round(1000*min(P[3*i+1] for i in range(len(v)) if v[i]<.001),1),'min_mm':round(1000*min(P[1::3]),1),'baja_max':round(max(a.pointFloatAttribValues('baja')),1)}
    with open(R+'/DATOS/medidas.json','w') as f: json.dump(M,f)
    return M
