# HILO FB-01 plate rev 2 (form study). Run in one work folder with /usr/bin/python3.11 (bpy 4.2): 0_load -> 1_sdf -> 2_field -> 3_render -- <sole|q34> <spp> <out.png>
# Input: hilo/files/HILO_FB-01_M9.3dm (LAST mesh, open at the bottom: its bottom loop is closed with a thin-plate membrane).
import numpy as np, math, json, sys
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage import measure
dl0=np.load('dl.npy'); C=np.load('cols.npz'); zb=C['zb']; sd2=C['sd2']; foot=C['foot']; xs,ys,zs=C['xs'],C['ys'],C['zs']
RES=xs[1]-xs[0]; nx,ny,nz=dl0.shape
zbr=zb.copy(); zb=nd.gaussian_filter(zb,2.5/RES)
dl=nd.gaussian_filter(dl0,1.6); dls=nd.gaussian_filter(dl0,6.0); del dl0
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h+k*h*(1-h)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
X2,Y2=np.meshgrid(xs,ys,indexing='ij')

# footprint half widths per y
def hw(y):
    j=int(round((y-ys[0])/RES)); c=np.where(foot[:,j])[0]; return xs[c.max()],xs[c.min()]
STUD=[(262,.50,1),(262,-.50,1),(236,.68,0),(236,-.70,0),(205,.72,0),(205,-.74,0),(214,-.02,2),(56,.55,1),(56,-.55,1),(24,.42,1),(24,-.42,1)]
pos=[]
for sy,fx,kind in STUD:
    xm,xl=hw(sy); c=(xm+xl)/2; pos.append((c+fx*(xm-xl)/2,sy,kind))
FLOOR=1.8; HB={0:4.6,1:4.6,2:3.8}
AB={0:(7.6,5.0),1:(6.6,5.2),2:(5.2,5.2)}
YAW=lambda x,k:{0:math.radians(18)*np.sign(x),1:math.radians(-12)*np.sign(x),2:0}[k]
# ---- underside extra height E(x,y) ----
E=np.zeros_like(X2)
boss=np.zeros_like(X2)
for (x,y,k) in pos:
    a0,b0=AB[k]; yw=YAW(x,k); c,s=math.cos(yw),math.sin(yw)
    u=(X2-x)*c+(Y2-y)*s; v=-(X2-x)*s+(Y2-y)*c   # u across (b0), v along (a0)
    r=np.sqrt((u/b0)**2+(v/a0)**2)              # 1 at the stud outline
    rb=1.08; f=0.95                              # boss wall just outside the tip, flare of ~0.95 outline radii
    t=np.clip((r-rb)/f,0,1)
    prof=HB[k]*np.where(r<=rb,1.0,(1-t)**2.2)     # concave flare into the plate
    boss=np.maximum(boss,prof)
# ribs: spine forking to the studs, width and height tapering, rising into each boss
def P(p): return np.array(p[:2],float)
lines=[]
sp=[(-1,22),(0,56),(1,110),(3,160)]
lines.append((np.array(sp,float),[2.4,2.6,2.6,2.6],[3.0,2.8,2.6,2.6]))
for p in pos[:7]:
    m=((3+p[0])/2,(160+p[1])/2+6); lines.append((np.array([(3,160),m,P(p)]),[2.6,1.9,HB[p[2]]],[2.6,1.5,3.4]))
for p in pos[7:9]: lines.append((np.array([(0,56),P(p)]),[2.6,HB[p[2]]],[2.6,3.4]))
for p in pos[9:]: lines.append((np.array([(-1,30),P(p)]),[2.4,HB[p[2]]],[2.6,3.4]))
S=[];H=[];W=[]
for pts,hh,ww in lines:
    seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; L=seg[-1]
    tt=np.linspace(0,L,int(L/0.2)+2); S.append(np.c_[np.interp(tt,seg,pts[:,0]),np.interp(tt,seg,pts[:,1])])
    H.append(np.interp(tt,seg,hh)); W.append(np.interp(tt,seg,ww))
S=np.vstack(S);H=np.concatenate(H);W=np.concatenate(W)
tree=cKDTree(S); G=np.c_[X2.ravel(),Y2.ravel()]
dd,ii=tree.query(G,k=24,distance_upper_bound=8)
ok=np.isfinite(dd); ii=np.where(ok,ii,0)
q=np.where(ok,dd/W[ii],9)
prof=np.where(q<1,np.sqrt(np.clip(1-q*q,0,1)),0)        # rounded top
skirt=np.where((q>=.75)&(q<1.9),0.55*np.clip(1-(q-.75)/1.15,0,1)**2,0)  # fillet skirt
rib=(H[ii]*np.maximum(prof,skirt*np.where(q<1,0,1))).max(1).reshape(X2.shape)
rib*=sst(2.0,7.0,-sd2)                               # ribs fade before the edge
hh=np.clip(.5+.5*(rib-boss)/1.2,0,1); E=np.maximum(rib,boss)+1.2*hh*(1-hh)*sst(0,0.6,np.minimum(rib,boss)); E=np.where(E<0.02,0,E)
E*=sst(0.0,2.5,-sd2)
E=nd.gaussian_filter(E,0.6)
# ---- flex groove across the forefoot, on the metatarsal line ----
ga=np.array([hw(181)[1]-4,181.]); gb=np.array([hw(196)[0]+4,196.])
dv=gb-ga; tq=np.clip(((X2-ga[0])*dv[0]+(Y2-ga[1])*dv[1])/(dv@dv),0,1)
dg=np.hypot(X2-(ga[0]+tq*dv[0]),Y2-(ga[1]+tq*dv[1]))
# keep the groove off the bosses
gmask=sst(0.3,1.0,4.6-boss)  # 1 away from bosses
# ---- 3D fields ----
Z=zs[None,None,:]
zb3=zb[:,:,None]
# band height above the local bottom: heel counter up high, toe bumper, 9 mm elsewhere
Y1=ys
band=np.interp(Y1,[-6,8,22,45,70,95,200,250,270,285,294],[27,27,25,17,10.5,9,9,9.5,12,13,13])
band3=band[None,:,None]
hrel=Z-zb3
wf=((1-sst(7,12,np.abs(sd2)))[:,:,None]*(1-sst(6,11,np.abs(hrel)))).astype(np.float32)
dl=dl*(1-wf)+dls*wf; del dls,wf
th=FLOOR-1.0*sst(band3-5,band3,hrel)               # wall thins toward the top edge
shell=np.abs(dl-th/2)-th/2
cut=hrel-band3                                       # <0 below the edge line
plate=smax(shell,cut,0.6)
# underside: solid between zb-FLOOR-E and zb-0.6 inside the footprint
E3=E[:,:,None]
zr3=zbr[:,:,None]
under=np.maximum((zr3-FLOOR-E3+0.05)-Z, Z-(zr3-0.9))
under=np.maximum(under,sd2[:,:,None]+3.0)
under=np.maximum(under,(0.12-E)[:,:,None]*4)
plate=smin(plate,under,0.9)
# groove as a tube along the floor underside
zc=(zbr-FLOOR-0.55)[:,:,None]
groove=np.sqrt((dg[:,:,None]/1.35)**2+(Z-zc)**2)-1.55
groove=np.where(gmask[:,:,None]>0.5,groove,9)
plate=smax(plate,-groove,0.6)
plate=nd.gaussian_filter(plate.astype(np.float32),0.7)
print('field ok')
vv,ff,nn,_=measure.marching_cubes(plate.astype(np.float32),0.0,spacing=(RES,RES,RES))
vv+= [xs[0],ys[0],zs[0]]
np.savez('plate_mesh.npz',V=vv,F=ff)
# stud tips: records for Blender
tips=[]
for (x,y,k) in pos:
    i=int(round((x-xs[0])/RES)); j=int(round((y-ys[0])/RES))
    tips.append(dict(x=float(x),y=float(y),k=int(k),z=float(zb[i,j]-FLOOR-HB[k]),a=AB[k][0],b=AB[k][1],yaw=float(YAW(x,k))))
json.dump(dict(tips=tips,groove=[ga.tolist(),gb.tolist()]),open('tips.json','w'))
print(len(vv),len(ff))
