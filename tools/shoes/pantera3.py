"""PANTERA BB-01, finish pass: real grain and nap, woven laces, the Tigre T on tongue and collar, new studio light, HOME + AWAY pair.
Geometry of the eleven pattern parts and the sole is unchanged (pantera2.py). Usage: python3.11 pantera3.py VIEW[,VIEW] [test]"""
import sys; A_=sys.argv; sys.argv=['x']
import os,math; sys.path[:0]=['/home/claude/shoes/w','/home/claude/shoes/x']; os.chdir('/home/claude/shoes/w')
import pantera2 as P2; from pantera2 import *
import pantera as Pn, shapely.geometry as sg, trimesh
from scipy.ndimage import gaussian_filter1d
sys.argv=A_
C3={'home':dict(P2.CW2['home'],W='EDE9E0',K='232324',G='8A8E95',D='50535A',O='FF5510',lace='F3F0E8',sole='EEEAE1',out='232428',st='E4DFD4',met='3A3C40',bg='B4B1AA'),
'away':dict(P2.CW2['away'],W='34363B',K='1D1E21',G='4A4D54',D='3A3C42',O='FF5510',lace='FF5510',sole='2B2C30',out='FF5510',lin='FF5510',st='8B8F96',met='C9CCD1',bg='4B4E55')}
def leather(n,c,rough,cell=950,depth=.00016,crease=.5,sheen=0,coat=0,dark=.8):
    m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; N=T.nodes.new; L=T.links.new; b=T.nodes['Principled BSDF']; I=b.inputs; I['Sheen Weight'].default_value=sheen; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.25; I['Specular IOR Level'].default_value=.45
    tc=N('ShaderNodeTexCoord'); w=N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=cell*.35; w.inputs['Detail'].default_value=2; mx=N('ShaderNodeMix'); mx.data_type='VECTOR'; mx.inputs[0].default_value=.0009; L(tc.outputs['Object'],w.inputs['Vector']); L(tc.outputs['Object'],mx.inputs[4]); L(w.outputs['Color'],mx.inputs[5])
    v=N('ShaderNodeTexVoronoi'); v.feature='DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value=cell; L(mx.outputs[1],v.inputs['Vector']); r=N('ShaderNodeMapRange'); r.inputs['From Max'].default_value=.16; r.interpolation_type='SMOOTHSTEP'; L(v.outputs[0],r.inputs[0])
    n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=130; n2.inputs['Detail'].default_value=5; n2.inputs['Roughness'].default_value=.62; L(tc.outputs['Object'],n2.inputs['Vector'])
    b1=N('ShaderNodeBump'); b1.inputs['Strength'].default_value=.75; b1.inputs['Distance'].default_value=depth; L(r.outputs[0],b1.inputs['Height']); b2=N('ShaderNodeBump'); b2.inputs['Strength'].default_value=crease; b2.inputs['Distance'].default_value=.0007; L(n2.outputs[0],b2.inputs['Height']); L(b1.outputs[0],b2.inputs['Normal']); L(b2.outputs[0],I['Normal'])
    cr=N('ShaderNodeMapRange'); cr.inputs['To Min'].default_value=dark; L(r.outputs[0],cr.inputs[0]); mc=N('ShaderNodeMix'); mc.data_type='RGBA'; mc.blend_type='MULTIPLY'; mc.inputs[0].default_value=1; mc.inputs[6].default_value=(*lin(c),1); L(cr.outputs[0],mc.inputs[7]); L(mc.outputs[2],I['Base Color'])
    rr=N('ShaderNodeMapRange'); rr.inputs['From Min'].default_value=.3; rr.inputs['From Max'].default_value=.7; rr.inputs['To Min'].default_value=rough-.07; rr.inputs['To Max'].default_value=rough+.09; L(n2.outputs[0],rr.inputs[0]); L(rr.outputs[0],I['Roughness']); return m
def nubuck(n,c):   # brushed nap: soft patches where the pile lies the other way
    m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; N=T.nodes.new; L=T.links.new; b=T.nodes['Principled BSDF']; I=b.inputs; I['Roughness'].default_value=.95; I['Specular IOR Level'].default_value=.18; I['Sheen Weight'].default_value=.55; I['Sheen Roughness'].default_value=.45; I['Sheen Tint'].default_value=(.80,.79,.77,1)
    tc=N('ShaderNodeTexCoord'); a=N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=46; a.inputs['Detail'].default_value=6; a.inputs['Roughness'].default_value=.68; f=N('ShaderNodeTexNoise'); f.inputs['Scale'].default_value=3200; f.inputs['Detail'].default_value=2
    for x in(a,f): L(tc.outputs['Object'],x.inputs['Vector'])
    r=N('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.36; r.inputs['From Max'].default_value=.64; r.inputs['To Min'].default_value=.78; r.inputs['To Max'].default_value=1.55; L(a.outputs[0],r.inputs[0]); fr=N('ShaderNodeMapRange'); fr.inputs['From Min'].default_value=.3; fr.inputs['From Max'].default_value=.7; fr.inputs['To Min'].default_value=.7; fr.inputs['To Max'].default_value=1.35; L(f.outputs[0],fr.inputs[0]); mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; L(r.outputs[0],mu.inputs[0]); L(fr.outputs[0],mu.inputs[1])
    mc=N('ShaderNodeVectorMath'); mc.operation='SCALE'; mc.inputs[0].default_value=lin(c); L(mu.outputs[0],mc.inputs['Scale']); L(mc.outputs[0],I['Base Color']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=.00022; L(f.outputs[0],bp.inputs['Height']); L(bp.outputs[0],I['Normal']); return m
def woven(n,c,pu,pv,depth=.00022):   # UV in metres: herringbone tubular lace
    m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; N=T.nodes.new; L=T.links.new; b=T.nodes['Principled BSDF']; I=b.inputs; I['Roughness'].default_value=.88; I['Sheen Weight'].default_value=.18; I['Specular IOR Level'].default_value=.25
    uv=N('ShaderNodeUVMap'); s=N('ShaderNodeSeparateXYZ'); L(uv.outputs[0],s.inputs[0])
    def M(op,a,b_=None):
        x=N('ShaderNodeMath'); x.operation=op
        for i,q in enumerate((a,b_)):
            if q is None: continue
            if isinstance(q,(int,float)): x.inputs[i].default_value=q
            else: L(q,x.inputs[i])
        return x.outputs[0]
    zz=M('PINGPONG',M('DIVIDE',s.outputs[1],pv),1.); h=M('ABSOLUTE',M('SINE',M('MULTIPLY',M('ADD',M('DIVIDE',s.outputs[0],pu),zz),math.pi))); rib=M('ABSOLUTE',M('SINE',M('MULTIPLY',M('DIVIDE',s.outputs[1],pv),math.pi))); hh=M('MULTIPLY',M('POWER',h,.6),M('POWER',rib,.35))
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=depth; L(hh,bp.inputs['Height']); L(bp.outputs[0],I['Normal']); r=N('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.6; r.inputs['From Max'].default_value=.7; L(hh,r.inputs[0]); mc=N('ShaderNodeVectorMath'); mc.operation='SCALE'; mc.inputs[0].default_value=lin(c); L(r.outputs[0],mc.inputs['Scale']); L(mc.outputs[0],I['Base Color']); return m
def ribbon3(p,n,w,t,m,name,seg=28):
    p=np.asarray(p); f=lambda q: np.stack([np.interp(np.linspace(0,1,180),np.linspace(0,1,len(q)),q[:,k]) for k in range(3)],1); p=gaussian_filter1d(f(p),2,axis=0,mode='nearest'); n=f(n); n/=np.linalg.norm(n,axis=1,keepdims=True); w,t=6.6,1.25
    T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; a=np.cross(n,T); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(T,a); A=np.linspace(0,2*np.pi,seg,endpoint=False); sq=lambda x,e: np.sign(x)*np.abs(x)**e; X=w/2*sq(np.cos(A),.75); Z=t/2*sq(np.sin(A),.55)*(1-.25*(1-np.abs(np.cos(A)))**2)
    V=(p[:,None]+X[None,:,None]*a[:,None]+Z[None,:,None]*b[:,None]).reshape(-1,3); N=len(p); i,j=np.meshgrid(np.arange(N-1),np.arange(seg),indexing='ij'); i=i.ravel(); j=j.ravel(); j2=(j+1)%seg; F=np.c_[i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j]; o=mesh(name,V*.001,F,m,180)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; UV=np.empty((len(F),4,2)); UV[:,0]=np.c_[s[i],X[j]]; UV[:,1]=np.c_[s[i],X[j2]]; UV[:,2]=np.c_[s[i+1],X[j2]]; UV[:,3]=np.c_[s[i+1],X[j]]
    if len(o.data.loops)==UV.size//2: o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',(UV*.001+1).ravel())
    return o
Pn.ribbon=ribbon3
TG=sg.Polygon([(0,0),(20.75,0)]+[(20.75+3.25*math.sin(a),3.25-3.25*math.cos(a)) for a in np.linspace(0,math.pi/2,10)]+[(24,7),(15.75,7),(15.75,28),(8.25,28),(8.25,7),(0,7)])
def decal(tree,ctr,nrm,up,size,th,m,name,pad=None,poly=None):
    """raise a flat shape off a curved panel: ctr / nrm in mm, up = direction of the mark's top"""
    nrm=np.array(nrm,float); nrm/=np.linalg.norm(nrm); up=np.array(up,float); up-=nrm*(up@nrm); up/=np.linalg.norm(up); rt=np.cross(up,nrm); k=size/28; g=poly or sg.Polygon([((x-12)*k,(14-y)*k) for x,y in TG.exterior.coords]); g=g.buffer(-.35*k).buffer(.35*k)
    V,F=trimesh.creation.triangulate_polygon(g,engine='earcut') if False else (None,None)
    st=.28; x0,y0,x1,y1=g.bounds; xs=np.arange(x0-st,x1+st*2,st); ys=np.arange(y0-st,y1+st*2,st); X,Y=np.meshgrid(xs,ys); Q=np.c_[X.ravel(),Y.ravel()]; import shapely; pt=shapely.points(Q); d=np.where(shapely.contains(g,pt),1,-1)*shapely.distance(g.boundary,pt)
    out=d<0; sel=out&(d>-st*1.5); bd=shapely.get_coordinates(shapely.line_interpolate_point(g.boundary,shapely.line_locate_point(g.boundary,pt[sel]))); Q[sel]=bd; d[sel]=0; ok=~out|sel; W=len(xs); R3=np.zeros((len(Q),3)); hit=np.zeros(len(Q),bool); h=th*np.sqrt(np.clip(1-(1-np.clip(d/.55,0,1))**2,0,1))-.12
    for i in np.where(ok)[0]:
        o=Vector((np.array(ctr)+rt*Q[i,0]+up*Q[i,1]+nrm*22)*.001); r=tree.ray_cast(o,Vector(-nrm),.05)
        if r[0]: nn=np.array(r[1]); nn=nn if nn@nrm>0 else -nn; R3[i]=np.array(r[0])*1000+nrm*h[i]; hit[i]=True
    F=[]; ny=len(ys)
    for j in range(ny-1):
        for i in range(W-1):
            q=[j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i]
            if all(hit[x] for x in q): F.append(q)
    return mesh(name,R3*.001,np.array(F),m,55)
def smooth_panels(names,it):
    import bmesh
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith(names):
            bm=bmesh.new(); bm.from_mesh(o.data); vs=[v for v in bm.verts if not v.is_boundary]
            for _ in range(it): bmesh.ops.smooth_vert(bm,verts=vs,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
            bm.to_mesh(o.data); bm.free()
def shoe3(c):
    P2.shoe(c); R=dict(W=leather('W3',c['W'],.40,cell=1500,depth=.00009,crease=.34,dark=.93),K=nubuck('K3',c['K']),G=leather('G3',c['G'],.58,cell=700,depth=.00012,crease=.7,sheen=.08),G2=leather('G4',c['G'],.46,crease=.35),D=leather('D3',c['D'],.58,cell=700,depth=.00012,crease=.7,sheen=.08),O=leather('O3',c['O'],.30,cell=1200,depth=.00007,crease=.2,coat=.25),LA=woven('LA3',c['lace'],.0011,.0011),TG=leather('TG3',c['W'],.62,cell=1100,depth=.0001,crease=.7,dark=.9))
    sw=dict(BODY='W',TONGUE='TG',MUDGUARD='K',COUNTER='K',COLLAR_L='G',COLLAR_U='D',FACING='G2',FLASH='O',BACK='O')
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        for k,v in sw.items():
            if o.name.startswith(k+'_') or o.name==k: o.data.materials.clear(); o.data.materials.append(R[v])
        if o.name[0]=='L' and o.name[1:].split('.')[0].isdigit(): o.data.materials.clear(); o.data.materials.append(R['LA'])
    smooth_panels(('COLLAR_','BACK'),14)
    rb=mat('T3',c['O'],.38,coat=.2,grain='noise',gs=.12,scale=2400,dist=.0001); wl=mat('T4',c['lace'] if c['W']!='34363B' else 'F3F0E8',.4)
    # outer side of the collar (the outside is -x) and the tongue top
    tc=bvh(('COLLAR_U',)); r=tc.ray_cast(Vector((-.12,.050,.1095)),Vector((1,0,0)),.2); p=np.array(r[0])*1000; decal(tc,p,(-1,0,.02),(0,.12,1),19,.9,rb,'MARK_c')
    tt=bvh(('TONGUE',)); co=np.vstack([wverts(o) for o in bpy.data.objects if o.name.startswith('TONGUE')])*1000 if 0 else None
    q=[(abs(h[1][0]),h) for h in(tt.ray_cast(Vector((x*.001,.24,.1165)),Vector((0,-1,0)),.3) for x in range(-18,16)) if h[0]]; r=min(q,key=lambda z:z[0])[1]; nn=np.array(r[1]); nn=nn if nn[1]>0 else -nn; print('tongue',[round(x*1000) for x in r[0]],nn.round(2)); decal(tt,np.array(r[0])*1000,(0,nn[1],nn[2]),(0,-.3,1),15,1.0,rb,'MARK_t')
V3={'hero':((-.72,.60,.23),(.004,.142,.061),80,None,1920,1080),'pair':((-.80,.80,.30),(.034,.148,.050),88,None,1920,1080),'collar':((-.36,-.20,.21),(-.004,.052,.098),76,9,1920,1080),'lace':((-.20,.42,.26),(-.004,.150,.082),76,9,1920,1080),'fore':((-.42,.36,.10),(-.03,.196,.034),84,11,1920,1080),'away':((-.72,.60,.23),(.004,.142,.061),80,None,1920,1080),'side':((-1.0,.142,.10),(0,.142,.062),92,None,1920,1080)}
def light3(c,l,t,cw,C=Vector((.004,.142,.055))):
    a=math.atan2(t[1]-l[1],t[0]-l[0]); dk=cw=='away'; bg=mat('BG',c['bg'],.5); sweep(bg,a,z=X2.GZ,depth=1.15,R=1.0); world(c['bg'],.07 if not dk else .14); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); u=lambda z: Vector((0,0,z)); k=1.35 if dk else 1
    area(C+s*.80-d*.30+u(.62),C,.34,.46,12.5*k)                          # key, front left
    area(C-s*.95+d*.10+u(.42),C,.16,1.1,7.5*k,(.93,.96,1))              # long strip: draws the edge of the black panels
    area(C+d*.72+u(.72),C+u(.02),1.3,.16,15*k,(1,.97,.93))              # rim over the collar and laces
    area(C-d*.95-s*.25+u(.10),C,.9,.22,1.3*k)                           # low front card, opens the shadows on the nubuck
    area(C+d*1.5+u(1.5),C+d*2.2+u(.45),1.6,.5,10*k)                     # glow on the backdrop
def go3(v,test,out):
    cw='away' if v=='away' else 'home'; reset(); l,t,f,fs,w,h=V3[v]
    if v=='pair':
        shoe3(C3['away']); keep=[o for o in bpy.data.objects]; 
        for o in keep: o.name='AW_'+o.name
        shoe3(C3['home']); from mathutils import Matrix; M=Matrix.Translation((.150,-.050,0))@Matrix.Rotation(math.radians(-14),4,'Z')
        bpy.context.view_layer.update()
        for o in keep: o.matrix_world=M@o.matrix_world
    else: shoe3(C3[cw])
    X2.GZ=zmin()-.0002; light3(C3[cw],l,t,cw,Vector((.03,.13,.055)) if v=='pair' else Vector((.004,.142,.055))); cam(l,t,f,fs,t); render(out,test,w,h,spp=36,nt=.05,exp=-.10 if v=='fore' else -.02)
if __name__=='__main__':
    test=len(sys.argv)>2
    for v in sys.argv[1].split(','): go3(v,test,f'/home/claude/w3/{"test" if test else "p3"}/p3_{v}.png')
