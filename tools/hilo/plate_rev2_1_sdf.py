# HILO FB-01 plate rev 2 (form study). Run in one work folder with /usr/bin/python3.11 (bpy 4.2): 0_load -> 1_sdf -> 2_field -> 3_render -- <sole|q34> <spp> <out.png>
# Input: hilo/files/HILO_FB-01_M9.3dm (LAST mesh, open at the bottom: its bottom loop is closed with a thin-plate membrane).
import numpy as np, time, sys, bpy, networkx as nx, trimesh
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator, RegularGridInterpolator
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from matplotlib.path import Path
t0=time.time()
L=np.load('last.npz'); V=L['V']; F=L['F']; RES=0.4
x0,x1,y0,y1,z0,z1=-50,60,-6,294,-16,50
xs=np.arange(x0,x1,RES); ys=np.arange(y0,y1,RES); zs=np.arange(z0,z1,RES); nx_,ny,nz=len(xs),len(ys),len(zs)
T=BVHTree.FromPolygons(V.tolist(),F.tolist())
m=trimesh.Trimesh(V,F,process=False); e=m.edges_sorted; u,c=np.unique(e,axis=0,return_counts=True); b=u[c==1]
G=nx.Graph(); G.add_edges_from(b.tolist()); comps=sorted(nx.connected_components(G),key=lambda s:V[list(s)][:,2].mean())
loop=[n for n in nx.cycle_basis(G.subgraph(comps[0]))][0]; LP=V[loop]; print('loop',len(LP))
np.save('loop.npy',LP)
X2,Y2=np.meshgrid(xs,ys,indexing='ij'); G2=np.c_[X2.ravel(),Y2.ravel()]
poly=Path(LP[:,:2]); inpoly=poly.contains_points(G2).reshape(X2.shape)
rbf=RBFInterpolator(LP[:,:2],LP[:,2],kernel='thin_plate_spline',smoothing=1.0)
zm=rbf(G2).reshape(X2.shape).astype(np.float32)
din=nd.distance_transform_edt(inpoly)*RES; dout=nd.distance_transform_edt(~inpoly)*RES; sd2=np.where(inpoly,-din,dout)
print('membrane', time.time()-t0, zm[inpoly].min(), zm[inpoly].max())
# coarse side distance
cs=4; xc,yc,zc=xs[::cs],ys[::cs],zs[::cs]
D=np.empty((len(xc),len(yc),len(zc)),np.float32)
for i,x in enumerate(xc):
    for j,y in enumerate(yc):
        for k,z in enumerate(zc):
            h=T.find_nearest(Vector((x,y,z))); d=(Vector((x,y,z))-h[0]); D[i,j,k]=d.length*(1 if d.dot(h[1])>=0 else -1)
print('coarse',time.time()-t0)
ds=nd.zoom(D,cs,order=1)[:nx_,:ny,:nz].astype(np.float32)
print(ds.shape,(nx_,ny,nz))
band=np.abs(ds)<8.5;  # rev 2.1: wide enough that the coarse/fine switch never reaches the floor blend (it drew a seam along the arch)
idx=np.argwhere(band); print('band',len(idx))
for (i,j,k) in idx:
    p=Vector((xs[i],ys[j],zs[k])); h=T.find_nearest(p); d=p-h[0]; ds[i,j,k]=d.length*(1 if d.dot(h[1])>=0 else -1)
print('fine',time.time()-t0)
memb=np.where(inpoly[:,:,None], -(zs[None,None,:]-zm[:,:,None]), -99).astype(np.float32)
ds=np.where(inpoly[:,:,None],-np.abs(ds),ds)
k=6.0; h=np.clip(.5+.5*(ds-memb)/k,0,1); dl=(memb+(ds-memb)*h+k*h*(1-h)).astype(np.float32); del h
_,ind=nd.distance_transform_edt(~inpoly,return_indices=True); zbf=zm[ind[0],ind[1]]
np.save('dl.npy',dl); np.savez('cols.npz',zb=zbf,sd2=sd2,foot=inpoly,xs=xs,ys=ys,zs=zs)
print('done',time.time()-t0)
