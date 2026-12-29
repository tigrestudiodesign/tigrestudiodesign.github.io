# FASE 1 - BLENDER, LA IDEA: tres versiones de silla, mesa y lampara, en gris
import bpy, math, sys, os
from vuelta_base import *
pi=math.pi; sin,cos=math.sin,math.cos
def mats(): return mat('ARCILLA TUBO','3A3A3E',.38,.3),mat('ARCILLA HILO','EDE8DF',.72),mat('ARCILLA HILO 2','C9C2B4',.75),mat('ARCILLA PLANO','F4F1EA',.35,.4),mat('LUZ','FFD9A0',.5,emi=9)
def camino(P,t):
    L=[0]
    for a,b in zip(P,P[1:]): L.append(L[-1]+(b-a).length)
    s=t*L[-1]
    for i in range(len(P)-1):
        if s<=L[i+1] or i==len(P)-2: k=(s-L[i])/max(L[i+1]-L[i],1e-6); return P[i].lerp(P[i+1],min(max(k,0),1)),(P[i+1]-P[i]).normalized()
def lazo(r,zb,za=.11,baja=1.05,rb=None,n=360,d=.125):
    """UN SOLO TUBO, DOS VUELTAS, CERRADO. Arriba da la vuelta completa, se cruza adelante consigo mismo
    (una punta por fuera, la otra por dentro), baja por los lados y apoya atras en un arco."""
    rb=rb or r; P=[]; L=[(k/200*2*pi,0) for k in range(201)]+[(2*pi+k/n*2*pi,1) for k in range(1,n)]
    for t,w in L:
        if not w: k=0; s=1-t/pi
        else:
            x=t-2*pi; e=min(x,2*pi-x)/baja; k=min(e,1); k=k*k*k*(k*(6*k-15)+10); s=-1+(x/pi)
        R=(r+d*s)*(1-k)+(rb+d*s*.0)*k; P.append(V((R*sin(t),-R*cos(t),zb(t)*(1-k)+za*k)))
    return P
# ---------- SILLAS
def silla_a():
    T,H,H2,PL,_=mats(); sc=escena('SILLA A  VOLADIZO'); x=2.9
    pr=[(3.2,7.8),(1.75,3.95),(-2.9,4.35),(-2.55,.11),(2.9,.11)]; P=[(x,*p) for p in pr]+[(-x,*p) for p in reversed(pr)]; tubo(sc,'TUBO',redondear(P,.66))
    sc.objects['TUBO'].data.materials.append(T); q=redondear([(0,*p) for p in pr[:3]],[0,1.2,0],False,14)
    def f(u,v):
        p,t=camino(q,.03+.94*v); n=V((0,t.z,-t.y)); s=(1-(2*u-1)**2); return p+V(((2*u-1)*(x),0,0))+n*(.62*s*sin(pi*min(max(v,0.02),.98))**.6)*(-1 if n.z>0 or n.y<0 else 1)
    tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f),24,46,.085,.075,H,H2); camara(sc,(0,-1,4.3)); return sc
def silla_b():
    T,H,H2,PL,_=mats(); sc=escena('SILLA B  DOS VUELTAS'); r=3.0; zb=lambda t:5.7-1.75*cos(t); tubo(sc,'TUBO',lazo(r,zb,rb=3.1),m=T)
    def f(u,v): a=2*pi*u; k=.06+.925*v; return V((r*k*sin(a),-r*k*cos(a),5.7-1.75*cos(a)*k**1.5-1.35*(1-k*k)))
    tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f,96,32),20,64,.075,.06,H,H2); camara(sc,(0,-1,4.5)); return sc
def silla_c():
    T,H,H2,PL,_=mats(); sc=escena('SILLA C  CRUCE'); x=2.95
    for i,(a,b,w) in enumerate((((3.4,8.0),(-2.5,.11),x),((-3.0,4.9),(2.7,.11),x-.27))): tubo(sc,'TUBO %d'%i,redondear([(w,*a),(w,*b),(-w,*b),(-w,*a)],.66),m=T)
    A,B=V((0,3.4,8.0)),V((0,-3.0,4.9)); q=[]
    for i in range(40): t=i/39; p=A.lerp(B,t); q.append(p-V((0,-.35*sin(pi*t),2.75*sin(pi*t**.82)**1.05)))
    def f(u,v): p,t=camino(q,v); return p+V(((2*u-1)*2.55,0,-.12*(1-(2*u-1)**2)))
    tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f),22,50,.085,.075,H,H2); camara(sc,(0,-1,4)); return sc
# ---------- MESAS
def aro(sc,n,r,z,m,g=.11): return tubo(sc,n,[(r*cos(2*pi*i/120),r*sin(2*pi*i/120),z) for i in range(120)],g,m=m)
def disco(sc,n,r,z,h,m):
    bpy_m=bpy.data.meshes.new(n); N=160; pf=[(0,z),(r-.05,z),(r,z+.05),(r,z+h-.05),(r-.05,z+h),(0,z+h)]; v=[(a*cos(2*pi*j/N),a*sin(2*pi*j/N),b) for a,b in pf for j in range(N)]; bpy_m.from_pydata(v,[],[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(5) for j in range(N)]); bpy_m.materials.append(m); o=bpy.data.objects.new(n,bpy_m); sc.collection.objects.link(o); return o
def mesa_a():
    T,H,H2,PL,_=mats(); sc=escena('MESA A  RELOJ',el=20); ra,rb,z1=2.1,1.9,4.5; aro(sc,'ARO ABAJO',ra,.11,T); aro(sc,'ARO ARRIBA',rb,z1,T); disco(sc,'TAPA',2.3,z1+.13,.14,PL); N=54; tw=1.75
    for s,m in((1,H),(-1,H2)): cuerdas(sc,'CUERDAS %d'%s,[[V((ra*cos(a),ra*sin(a),.11)).lerp(V((rb*cos(a+s*tw),rb*sin(a+s*tw),z1)),k/6)*1 for k in range(7)] for a in [2*pi*i/N+(0 if s>0 else pi/N) for i in range(N)]],.045,m)
    camara(sc,(0,-1.5,4)); return sc
def mesa_b():
    T,H,H2,PL,_=mats(); sc=escena('MESA B  DOS VUELTAS',el=20); r=2.05; tubo(sc,'TUBO',lazo(r,lambda t:4.5,baja=1.3),m=T); disco(sc,'TAPA',1.86,4.44,.12,PL)
    f=lambda u,v:V(((1.96-.35*sin(pi*v))*cos(2*pi*u),(1.96-.35*sin(pi*v))*sin(2*pi*u),4.4-1.5*v)); tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f,96,24),16,70,.055,.05,H,H2); camara(sc,(0,-1.5,4)); return sc
def mesa_c():
    T,H,H2,PL,_=mats(); sc=escena('MESA C  BANDEJA',el=22); aro(sc,'ARO',2.25,4.3,T)
    for k in range(3):
        a=2*pi*k/3+.4; e=V((cos(a),sin(a),0)); s=V((-sin(a),cos(a),0)); tubo(sc,'PATA %d'%k,redondear([e*2.25+s*.75+V((0,0,4.3)),e*2.0+s*.9+V((0,0,.11)),e*2.0-s*.9+V((0,0,.11)),e*2.25-s*.75+V((0,0,4.3))],.5,False),cerrado=False,m=T)
    f=lambda u,v:V(((.1+2.12*v)*cos(2*pi*u),(.1+2.12*v)*sin(2*pi*u),4.3-.55*(1-v*v))); tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f,96,30),18,60,.07,.055,H,H2); camara(sc,(0,-1.5,4)); return sc
# ---------- LAMPARAS
def bombillo(sc,z,r,m):
    s=superficie(sc,'BOMBILLO',lambda u,v:V((r*sin(pi*(.001+.998*v))*cos(2*pi*u),r*sin(pi*(.001+.998*v))*sin(2*pi*u),z+r*cos(pi*v))),40,24); s.hide_render=False; s.display_type='TEXTURED'; s.data.materials.append(m)
def lampara_a():
    T,H,H2,PL,LU=mats(); sc=escena('LAMPARA A  CINTURA',el=12,luz=.62); aro(sc,'ARO 1',1.6,.11,T); aro(sc,'ARO 2',1.7,6.0,T); aro(sc,'ARO 3',.92,3.2,T,.07)
    def f(u,v):
        z=.2+5.75*v; a=(1.6-.92)*max(0,(3.2-z)/3.0)**1.7+(1.7-.92)*max(0,(z-3.2)/2.75)**1.7; R=.94+a; w=2*pi*u+.9*v; return V((R*cos(w),R*sin(w),z))
    tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f,96,60),44,60,.034,.035,H,H2); bombillo(sc,4.6,.5,LU); tubo(sc,'POSTE',[(0,0,.1),(0,0,4.2)],.08,False,T); disco(sc,'BASE',1.5,.02,.12,T); camara(sc,(0,-1,4)); return sc
def lampara_b():
    T,H,H2,PL,LU=mats(); sc=escena('LAMPARA B  CAPULLO',el=12,luz=.62); aro(sc,'ARO 1',.95,.11,T); aro(sc,'ARO 2',1.75,3.3,T,.06); aro(sc,'ARO 3',.7,6.1,T); N=64
    def P(a,s): return [V(((.95+.8*sin(pi*min(k/12,1))**.8 if False else (.95*(1-k/12)+.7*(k/12)+.95*sin(pi*k/12))*1)*cos(a+s*1.2*k/12),(.95*(1-k/12)+.7*(k/12)+.95*sin(pi*k/12))*sin(a+s*1.2*k/12),.11+6*k/12)) for k in range(13)]
    for s,m in((1,H),(-1,H2)): cuerdas(sc,'CUERDAS %d'%s,[P(2*pi*i/N,s) for i in range(N)],.034,m)
    bombillo(sc,3.3,.55,LU); tubo(sc,'POSTE',[(0,0,.1),(0,0,2.8)],.08,False,T); disco(sc,'BASE',.9,.02,.12,T); camara(sc,(0,-1,3.3)); return sc
def lampara_c():
    T,H,H2,PL,LU=mats(); sc=escena('LAMPARA C  ARCO',el=10,luz=.62); tubo(sc,'TUBO',redondear([(1.6,0,.11),(1.6,0,7.4),(-1.6,0,7.4),(-1.6,0,.11),(-1.6,2.0,.11),(1.6,2.0,.11)],[.6,1.55,1.55,.6,.6,.6]),m=T); aro(sc,'ARO 1',.5,5.6,T,.06); aro(sc,'ARO 2',1.25,3.1,T,.06); tubo(sc,'CABLE',[(0,0,7.35),(0,0,4.9)],.03,False,T)
    f=lambda u,v:V(((.5+.75*v**1.5)*cos(2*pi*u),(.5+.75*v**1.5)*sin(2*pi*u),5.6-2.5*v)); tejer(sc,'TEXTIL',superficie(sc,'SUPERFICIE',f,96,40),30,48,.036,.035,H,H2); bombillo(sc,4.4,.42,LU); camara(sc,(0,-1,4.4)); return sc
TODAS=[silla_a,silla_b,silla_c,mesa_a,mesa_b,mesa_c,lampara_a,lampara_b,lampara_c]
