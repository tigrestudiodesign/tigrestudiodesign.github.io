#! python3
# -*- coding: utf-8 -*-
# TIGRE STUDIO - TRES VUELTAS. FASE 3 - RHINO, FABRICARLO. Milimetros. Correr en Rhino 8 o 9: _-RunPythonScript
import Rhino, scriptcontext as sc, System, os, json, math, traceback
import Rhino.Geometry as G
from math import pi,sin,cos
R=os.environ.get("TRES_VUELTAS","C:/TRES-VUELTAS")
OUT=R+r"\03-FABRICACION"; INFO={}; BOM=[]; P3=G.Point3d
def capa(n,h,padre=None):
    d=sc.doc; full=(padre+'::'+n) if padre else n; i=d.Layers.FindByFullPath(full,-1)
    if i>=0: return i
    L=Rhino.DocObjects.Layer(); L.Name=n; L.Color=System.Drawing.Color.FromArgb(int(h[:2],16),int(h[2:4],16),int(h[4:],16))
    if padre: L.ParentLayerId=d.Layers[d.Layers.FindByFullPath(padre,-1)].Id
    return d.Layers.Add(L)
def add(g,layer,name=''):
    a=Rhino.DocObjects.ObjectAttributes(); a.LayerIndex=layer; a.Name=name
    if isinstance(g,G.Brep): return sc.doc.Objects.AddBrep(g,a)
    if isinstance(g,G.Mesh): return sc.doc.Objects.AddMesh(g,a)
    return sc.doc.Objects.AddCurve(g,a)
NADA=G.PipeCapMode.NONE if hasattr(G.PipeCapMode,'NONE') else getattr(G.PipeCapMode,'None')
def tubo(c,r,ri=0,cap=False):
    q=G.PipeCapMode.Flat if cap else NADA
    b=[x for x in G.Brep.CreatePipe(c,r,False,q,True,.01,.01)]
    if ri: b+=[x for x in G.Brep.CreatePipe(c,ri,False,NADA,True,.01,.01)]
    return b
def lazo(r=300.,rb=330.,h=570.,inc=175.,baja=1.45,za=14.,d=15.5,dy=-110.,n1=72,n2=140):
    P=[]
    for t,w in [(k/float(n1)*2*pi,0) for k in range(n1+1)]+[(2*pi+k/float(n2)*2*pi,1) for k in range(1,n2)]:
        if not w: k=0; s=1-t/pi
        else: x=t-2*pi; k=min(min(x,2*pi-x)/baja,1); k=k**3*(k*(6*k-15)+10); s=-1+x/pi
        q=(r+d*s)*(1-k)+rb*k; P.append(P3(q*sin(t),-q*cos(t)+dy*k,(h-inc*cos(t))*(1-k)+za*k))
    return P
def leer(f,U,V):
    'malla de Houdini (metros, Y arriba) ordenada por su cuadro UV'
    v=[];vt=[];M={}
    for l in open(os.path.join(R,'DATOS',f)):
        s=l.split()
        if not s: continue
        if s[0]=='v': x,y,z=[float(a)*1000 for a in s[1:4]]; v.append(P3(x,-z,y))
        elif s[0]=='vt': vt.append((float(s[1]),float(s[2])))
        elif s[0]=='f':
            for q in s[1:]: a=q.split('/'); u,w=vt[int(a[1])-1]; M[(int(round(u*U)),int(round(w*V)))]=v[int(a[0])-1]
    m=G.Mesh()
    for i in range(U+1):
        for j in range(V+1): m.Vertices.Add(M[(i,j)])
    for i in range(U):
        for j in range(V): m.Faces.AddFace(i*(V+1)+j,(i+1)*(V+1)+j,(i+1)*(V+1)+j+1,i*(V+1)+j+1)
    m.Normals.ComputeNormals(); m.Compact(); return m,M
def tejer(M,U,V,A,B,on,capas,pref):
    'los mismos hilos de Houdini, ya como curvas para medir y cortar'
    def s(u,v):
        u=min(max(u,0),1)*U; v=min(max(v,0),1)*V; i=min(int(u),U-1); j=min(int(v),V-1); a=u-i; b=v-j; p,q,r,t=M[(i,j)],M[(i+1,j)],M[(i,j+1)],M[(i+1,j+1)]; P=(p*(1-a)+q*a)*(1-b)+(r*(1-a)+t*a)*b; n=G.Vector3d.CrossProduct(q-p,r-p); n.Unitize(); return P3(P)+n*0,n
    T=[0.,0.]
    for k in(0,1):
        n,q=(B,A) if k else (A,B)
        for i in range(n):
            L=[]; N=q*4 if not k else q*6
            for j in range(N+1):
                t=j/float(N); u,v=((i/float(n),t) if k else (t,i/float(n-1))); p,nn=s(u,v); L.append(p+nn*(on*cos(pi*(t*(q-1 if k else q)+i))*(-1 if k else 1)))
            c=G.Curve.CreateInterpolatedCurve(L,3); T[k]+=c.GetLength(); add(c,capas[k],pref+('-RAYO-' if k else '-VUELTA-')+'%02d'%(i+1))
    return T
def bom(p,n,c,mat,med,mm=0,kg=0): BOM.append([p,n,c,mat,med,round(mm),round(kg,2)])
kgt=lambda L,D,t:L*pi/4*(D*D-(D-2*t)**2)*7.85e-6
def bbox(l):
    b=G.BoundingBox.Empty
    for i in l:
        for o in sc.doc.Objects.FindByLayer(sc.doc.Layers[i]) or []: b.Union(o.Geometry.GetBoundingBox(True))
    return [round(b.Max.X-b.Min.X),round(b.Max.Y-b.Min.Y),round(b.Max.Z-b.Min.Z)]
def circ(r,z,c=(0,0)): return G.Circle(G.Plane(P3(c[0],c[1],z),G.Vector3d.ZAxis),r)
def silla():
    capa('SILLA','0138F8'); t=capa('TUBO 28x3','0B0B0C','SILLA'); a=capa('EJE','EE4100','SILLA'); s=capa('TELA SIMULADA','58BFE6','SILLA'); v=capa('CUERDA VUELTAS','81176C','SILLA'); r=capa('CUERDA RAYOS','FCA000','SILLA'); am=capa('AMARRE','FF5A1F','SILLA')
    P=lazo(); c=G.Curve.CreateInterpolatedCurve(P+[P[0]],3,G.CurveKnotStyle.ChordPeriodic); add(c,a,'EJE-SILLA'); L=c.GetLength(); [add(x,t,'TUBO-SILLA') for x in tubo(c,14.,11.)]
    k=[c.CurvatureAt(c.Domain.ParameterAt(i/2000.)).Length for i in range(2000)]; INFO['silla_radio_min']=round(1/max(k),1); INFO['silla_tubo_mm']=round(L)
    try:
        q=c.ToArcsAndLines(.5,.02,8,400); INFO['silla_tramos']=q.SegmentCount if q else 0
        if q:
            F=open(OUT+r'\SILLA-TABLA-DE-DOBLADO.csv','w'); F.write('tramo,tipo,largo_mm,radio_mm,angulo_grados,x0,y0,z0,x1,y1,z1\n')
            for i in range(q.SegmentCount):
                g=q.SegmentCurve(i); ok,arc=g.TryGetArc(.1); A,B=g.PointAtStart,g.PointAtEnd; F.write('%d,%s,%.1f,%s,%s,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f\n'%(i+1,'arco' if ok else 'recta',g.GetLength(),'%.1f'%arc.Radius if ok else '','%.1f'%math.degrees(arc.Angle) if ok else '',A.X,A.Y,A.Z,B.X,B.Y,B.Z))
            F.close()
    except Exception as x: INFO['silla_tramos']=str(x)
    m,M=leer('silla_vacia.obj',96,30); add(m,s,'TELA-VACIA'); T=tejer(M,96,30,20,64,6.,(v,r),'SILLA')
    for i in range(9):
        x=-34+i*8.5; add(G.PolyCurve() if 0 else estadio(x),am,'AMARRE-CRUCE-%d'%(i+1))
    INFO['silla_cuerda_m']=[round(x/1000,1) for x in T]; INFO['silla_caja']=bbox([t]); bom('SILLA','Tubo de acero, un solo eje cerrado, una soldadura',1,'Acero 28 x 3 mm','eje %d mm'%round(L),L,kgt(L,28,3)); bom('SILLA','Cuerda de las vueltas',20,'Cuerda trenzada 15 mm','%.1f m'%(T[0]/1000),T[0]); bom('SILLA','Cuerda de los rayos',64,'Cuerda trenzada 15 mm','%.1f m'%(T[1]/1000),T[1]); bom('SILLA','Amarre del borde y del cruce',1,'Cordon naranja 5 mm','%.1f m'%(64*.13*1.5+9*.16),64*130*1.5+9*160)
def estadio(x,y=-300.,z=395.,a=15.5,r=17.):
    P=[P3(x,y-a+r*cos(t),z+r*sin(t)) for t in [pi/2+pi*i/12. for i in range(13)]]+[P3(x,y+a+r*cos(t),z+r*sin(t)) for t in [-pi/2+pi*i/12. for i in range(13)]]; return G.PolylineCurve(P+[P[0]])
def aro(R0,z,r,ri,lay,name):
    c=circ(R0,z).ToNurbsCurve(); [add(x,lay,name) for x in tubo(c,r,ri)]; return 2*pi*R0
def mesa():
    capa('MESA','FCA000'); t=capa('AROS 22x1.5','0B0B0C','MESA'); c1=capa('CUERDA IDA','81176C','MESA'); c2=capa('CUERDA VUELTA','58BFE6','MESA'); v=capa('VARILLAS 16x1.5','FF5A1F','MESA'); tp=capa('TAPA VIDRIO','58BFE6','MESA')
    L=aro(210,11,11,9.5,t,'ARO-ABAJO')+aro(190,450,11,9.5,t,'ARO-ARRIBA'); g=math.radians(100); T=0
    for s,l in((-1,c1),(1,c2)):
        for i in range(54):
            a=(i+(.5 if s<0 else 0))/54.*2*pi; c=G.LineCurve(P3(210*cos(a),210*sin(a),11),P3(190*cos(a+s*g),190*sin(a+s*g),450)); T+=c.GetLength(); add(c,l,'CUERDA-%02d'%(i+1))
    V=0
    for k in range(3):
        a=k*2*pi/3; c=G.LineCurve(P3(192*cos(a),192*sin(a),11),P3(172*cos(a+g),172*sin(a+g),450)); V+=c.GetLength(); [add(x,v,'VARILLA-%d'%(k+1)) for x in tubo(c,8,6.5)]
    cy=G.Cylinder(circ(230,461),10).ToBrep(True,True); f=G.Brep.CreateFilletEdges(cy,[e.EdgeIndex for e in cy.Edges if e.IsClosed],[1.5]*len([e for e in cy.Edges if e.IsClosed]),[1.5]*len([e for e in cy.Edges if e.IsClosed]),G.BlendType.Fillet,G.RailType.RollingBall,.01); add(f[0] if f and len(f) else cy,tp,'TAPA')
    INFO['mesa_cuerda_m']=round(T/1000,1); INFO['mesa_una_cuerda']=round(T/108,1); INFO['mesa_varilla']=round(V/3,1); INFO['mesa_caja']=bbox([t,tp]); INFO['mesa_cintura']=round(min(((210*(1-x/50.)+190*cos(g)*x/50.)**2+(190*sin(g)*x/50.)**2)**.5 for x in range(51)),1)
    bom('MESA','Aros',2,'Acero 22 x 1.5 mm','radio 210 y 190',L,kgt(L,22,1.5)); bom('MESA','Varillas inclinadas',3,'Acero 16 x 1.5 mm','%.1f mm c/u'%(V/3),V,kgt(V,16,1.5)); bom('MESA','Cuerdas rectas',108,'Cuerda trenzada 9 mm','%.1f mm c/u + amarre'%(T/108),T); bom('MESA','Tapa redonda',1,'Vidrio templado 10 mm, canto pulido','diametro 460',0,pi*.23**2*.01*2500)
def pata(R0=230.,q=90.,h=1370.,pt=40.,z0=14.):
    'una vuelta en el piso, el poste y el arco: la punta queda en el centro'
    P=[P3(R0*sin(a),R0*cos(a),z0) for a in [math.radians(20+340*i/80.) for i in range(81)]]+[P3(q*sin(a),R0,z0+q*(1-cos(a))) for a in [pi/2*i/12 for i in range(1,13)]]
    b=(q*q+R0*R0)**.5/2; d=G.Vector3d(-q,-R0,0); d.Unitize(); c1=G.Curve.CreateInterpolatedCurve(P,3); A=P3(q,R0,h); c2=G.LineCurve(P[-1],A); M=A+d*b+G.Vector3d(0,0,b); E=A+d*(2*b); c3=G.Arc(A,M,E).ToNurbsCurve(); c4=G.LineCurve(E,P3(E.X,E.Y,h-pt)); return G.Curve.JoinCurves([c1,c2,c3,c4],.05)[0],b
def lampara():
    capa('LAMPARA','A30F47'); pa=capa('PATA 28x3','0B0B0C','LAMPARA'); t=capa('AROS 10','0B0B0C','LAMPARA'); v=capa('VARILLAS 6','FF5A1F','LAMPARA'); s=capa('MALLA SIMULADA','58BFE6','LAMPARA'); a=capa('HILO VUELTAS','81176C','LAMPARA'); b=capa('HILO VERTICAL','FCA000','LAMPARA'); l=capa('LUZ','FCA000','LAMPARA'); Z=860.
    c,rb=pata(); LP=c.GetLength(); add(c,pa,'EJE-PATA'); [add(x,pa,'TUBO-PATA') for x in tubo(c,14.,11.)]
    L=aro(150,Z,5,0,t,'ARO-ABAJO')+aro(78,Z+215,5,0,t,'ARO-CINTURA')+aro(110,Z+380,5,0,t,'ARO-ARRIBA'); g=math.radians(116); V=0
    for k in range(3):
        q=k*2*pi/3; k1=G.LineCurve(P3(143*cos(q),143*sin(q),Z),P3(103*cos(q+g),103*sin(q+g),Z+380)); V+=k1.GetLength(); [add(x,v,'VARILLA-%d'%(k+1)) for x in tubo(k1,3,0,True)]; add(G.LineCurve(P3(110*cos(q),110*sin(q),Z+380),P3(0,0,1330)),v,'CORDON-%d'%(k+1))
    m,M=leer('lampara.obj',96,60)
    for k in M: M[k]=M[k]+G.Vector3d(0,0,Z)
    m.Translate(0,0,Z); add(m,s,'MALLA-TENSADA'); T=tejer(M,96,60,36,48,2.8,(a,b),'LAMPARA'); add(G.Sphere(P3(0,0,Z+235),40).ToBrep(),l,'BOMBILLO-LED-80')
    INFO['lampara_hilo_m']=[round(x/1000,1) for x in T]; INFO['lampara_caja']=bbox([pa,t]); INFO['lampara_varilla']=round(V/3,1); INFO['lampara_pata_mm']=round(LP); INFO['lampara_arco_radio']=round(rb,1)
    bom('LAMPARA','Pata: base, poste y arco en un tubo',1,'Acero 28 x 3 mm','eje %d mm, dobleces R90 y R%d'%(round(LP),round(rb)),LP,kgt(LP,28,3)); bom('LAMPARA','Aros de la pantalla',3,'Varilla de acero 10 mm','radio 150, 78 y 110',L,L*pi*25*7.85e-6); bom('LAMPARA','Varillas inclinadas',3,'Varilla de acero 6 mm','%.1f mm c/u'%(V/3),V,V*pi*9*7.85e-6); bom('LAMPARA','Hilo de las vueltas',36,'Cordon elastico 5.5 mm','%.1f m'%(T[0]/1000),T[0]); bom('LAMPARA','Hilo vertical',48,'Cordon elastico 5.5 mm','%.1f m'%(T[1]/1000),T[1]); bom('LAMPARA','Bombillo LED',1,'Globo 80 mm, luz fria al tacto','por definir')
def planos():
    'plantillas 1:1 en el piso, a un lado'
    capa('PLANTILLAS 1-1','81176C'); co=capa('CORTE','FF0000','PLANTILLAS 1-1'); ma=capa('MARCAS','0138F8','PLANTILLAS 1-1'); X={}
    def pon(n,l): X[n]=[add(c,k,n) for c,k in l]
    x,y=1500.,0.; r=300*1.07; l=[(circ(r,0,(x,y)).ToNurbsCurve(),co)]+[(circ(r*(.06+.94*i/19.),0,(x,y)).ToNurbsCurve(),ma) for i in range(19)]+[(G.LineCurve(P3(x+.06*r*cos(2*pi*i/64),y+.06*r*sin(2*pi*i/64),0),P3(x+r*cos(2*pi*i/64),y+r*sin(2*pi*i/64),0)),ma) for i in range(64)]; pon('SILLA-PLANTILLA-DE-TEJIDO',l)
    x=2500.; l=[(circ(230,0,(x,y)).ToNurbsCurve(),co),(circ(210,0,(x,y)).ToNurbsCurve(),ma),(circ(190,0,(x,y)).ToNurbsCurve(),ma)]
    for i in range(108):
        q=i/108.*2*pi
        for R0 in(190,210): l.append((G.LineCurve(P3(x+(R0-9)*cos(q),y+(R0-9)*sin(q),0),P3(x+(R0+9)*cos(q),y+(R0+9)*sin(q),0)),ma))
    for k in range(3): l+=[(circ(8,0,(x+192*cos(k*2*pi/3),y+192*sin(k*2*pi/3))).ToNurbsCurve(),ma),(circ(8,0,(x+172*cos(k*2*pi/3+math.radians(100)),y+172*sin(k*2*pi/3+math.radians(100)))).ToNurbsCurve(),ma)]
    pon('MESA-TAPA-Y-ANGULOS',l)
    e=.72; r1,r2,h=150.,110.,380.; s=((r1-r2)**2+h*h)**.5; R2=r2*s/(r1-r2); R1=R2+s; th=2*pi*r1/R1; x,y=3700.,-(R1+R2)/2*e; at=lambda q,w:P3(x+q*e*sin(w),y+q*e*cos(w),0)
    arc=lambda q:G.Arc(at(q,-th/2),at(q,0),at(q,th/2)).ToNurbsCurve(); l=[(arc(R1),co),(arc(R2),co),(G.LineCurve(at(R1,-th/2),at(R2,-th/2)),co),(G.LineCurve(at(R1,th/2),at(R2,th/2)),co),(arc(R1-s*.5333),ma)]+[(G.LineCurve(at(R1,-th/2+th*i/48.),at(R2,-th/2+th*i/48.)),ma) for i in range(1,48)]; pon('LAMPARA-MANGA-DESARROLLADA',l)
    for n,ids in X.items():
        sc.doc.Objects.UnselectAll(); [sc.doc.Objects.Select(i) for i in ids]; Rhino.RhinoApp.RunScript('_-Export "%s\\%s.dxf" _Enter _Enter'%(OUT,n),False); INFO[n]=os.path.exists('%s\\%s.dxf'%(OUT,n))
    sc.doc.Objects.UnselectAll()
def objetos(n):
    r=[]
    for i in range(sc.doc.Layers.Count):
        L=sc.doc.Layers[i]
        if not L.IsDeleted and L.FullPath.split('::')[0]==n: r+=[o for o in (sc.doc.Objects.FindByLayer(L) or [])]
    return r
def separar():
    'las tres piezas en fila, a escala real'
    for n,x in(('MESA',720.),('LAMPARA',1330.)):
        for o in objetos(n): sc.doc.Objects.Transform(o.Id,G.Transform.Translation(x,0,0),True)
    for o in objetos('PLANTILLAS 1-1'): sc.doc.Objects.Transform(o.Id,G.Transform.Translation(900,0,0),True)
def fotos():
    'capturas encuadradas y centradas'
    V=sc.doc.Views.ActiveView; vp=V.ActiveViewport; D=R+r'\RENDERS\03-RHINO'
    if not os.path.isdir(D): os.makedirs(D)
    if not V.Maximized: V.Maximized=True
    vp.WorldAxesVisible=False; vp.ConstructionGridVisible=False; vp.ConstructionAxesVisible=False; sc.doc.Objects.UnselectAll()
    ps=['SILLA','MESA','LAMPARA']; raiz=ps+['PLANTILLAS 1-1']
    for nom,l,w,h in [('COLECCION',ps,2000,2000)]+[(p,[p],1600,1600) for p in ps]:
        for n in raiz: sc.doc.Layers[sc.doc.Layers.FindByFullPath(n,-1)].IsVisible=(n in l)
        for m in('Shaded','Rendered'):
            Rhino.RhinoApp.RunScript('_-SetDisplayMode _Viewport=_Active _Mode=_%s _Enter'%m,False); vp.ChangeToPerspectiveProjection(True,70.)
            bb=G.BoundingBox.Empty
            for n in l:
                for o in objetos(n): bb.Union(o.Geometry.GetBoundingBox(True))
            c=bb.Center; d=G.Vector3d(-.5,-.8,.3); d.Unitize(); vp.SetCameraLocations(c,c+d*(bb.Diagonal.Length*3.1)); vp.CameraUp=G.Vector3d.ZAxis; V.Redraw(); Rhino.RhinoApp.Wait(); b=V.CaptureToBitmap(System.Drawing.Size(w,h),False,False,False); b.Save(D+'\\%s-%s.png'%(nom,m.upper()))
    for n in raiz: sc.doc.Layers[sc.doc.Layers.FindByFullPath(n,-1)].IsVisible=True
def main():
    if not os.path.isdir(OUT): os.makedirs(OUT)
    sc.doc=Rhino.RhinoDoc.ActiveDoc; sc.doc.ModelUnitSystem=Rhino.UnitSystem.Millimeters; sc.doc.ModelAbsoluteTolerance=.01; sc.doc.Views.RedrawEnabled=False
    for o in [x for x in sc.doc.Objects if x.Name or not sc.doc.Path or 'TRES-VUELTAS' in sc.doc.Path]: sc.doc.Objects.Delete(o,True)
    for f in(silla,mesa,lampara,planos):
        try: f()
        except Exception: INFO['ERROR '+f.__name__]=traceback.format_exc()
    F=open(OUT+r'\LISTA-DE-MATERIALES.csv','w'); F.write('pieza,parte,cantidad,material,medida,largo_total_mm,peso_kg\n'); [F.write(','.join('"%s"'%x for x in b)+'\n') for b in BOM]; F.close()
    sc.doc.Views.RedrawEnabled=True; INFO['version']=str(Rhino.RhinoApp.Version); INFO['objetos']=len([x for x in sc.doc.Objects]); INFO['kg']={p:round(sum(b[6] for b in BOM if b[0]==p),2) for p in('SILLA','MESA','LAMPARA')}
    separar(); INFO['guardado']=sc.doc.WriteFile(R+r'\03-RHINO-FABRICACION.3dm',Rhino.FileIO.FileWriteOptions())
    try: fotos()
    except Exception: INFO['ERROR fotos']=traceback.format_exc()
    F=open(OUT+r'\informe.json','w'); json.dump(INFO,F,indent=1); F.close(); Rhino.RhinoApp.WriteLine('TRES VUELTAS LISTO')
main()
