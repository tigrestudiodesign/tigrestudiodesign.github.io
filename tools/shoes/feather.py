import numpy as np,trimesh
from scipy.ndimage import gaussian_filter1d as gf
last=trimesh.load('/home/claude/shoes/sc/last.ply'); V=last.vertices; n=last.face_normals; print(last.bounds)
down=n[:,2]<-.35
import networkx as nx
adj=last.face_adjacency; k=down[adj[:,0]]&down[adj[:,1]]; G=nx.Graph(); G.add_nodes_from(np.where(down)[0]); G.add_edges_from(adj[k])
big=max(nx.connected_components(G),key=len); bm=last.submesh([sorted(big)],append=True)
e=bm.edges_sorted; u,c=np.unique(e,axis=0,return_counts=True); H=nx.Graph(); H.add_edges_from(u[c==1].tolist()); cy=max(nx.cycle_basis(H),key=len); P=bm.vertices[cy]
N=2880; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]),axis=0),axis=1))]; t=np.linspace(0,d[-1],N+1)[:-1]
P=np.c_[[np.interp(t,d,np.r_[P[:,i],P[0,i]]) for i in range(3)]].T; P=gf(P,22,axis=0,mode='wrap')
tg=np.roll(P[:,:2],-1,0)-np.roll(P[:,:2],1,0); tg/=np.linalg.norm(tg,axis=1)[:,None]; no=np.c_[tg[:,1],-tg[:,0]]
if ((P[:,:2]-P[:,:2].mean(0))*no).sum(1).mean()<0: no=-no
np.savez('/home/claude/shoes/x/feather.npz',P=P,no=no,L=d[-1]); print(P.min(0),P.max(0),d[-1],P[np.argmin(P[:,1])],P[np.argmax(P[:,1])])
