# HILO FB-01 plate rev 2 (form study). Run in one work folder with /usr/bin/python3.11 (bpy 4.2): 0_load -> 1_sdf -> 2_field -> 3_render -- <sole|q34> <spp> <out.png>
# Input: hilo/files/HILO_FB-01_M9.3dm (LAST mesh, open at the bottom: its bottom loop is closed with a thin-plate membrane).
import rhino3dm as r, numpy as np, sys
f=r.File3dm.Read(sys.argv[1] if len(sys.argv)>1 else 'hilo/files/HILO_FB-01_M9.3dm')
th=[]
for o in f.Objects:
  g=o.Geometry; n=type(g).__name__
  if n=='Mesh':
    V=np.array([[v.X,v.Y,v.Z] for v in g.Vertices])
    F=[]
    for i in range(g.Faces.Count):
      a=g.Faces[i]; F.append(list(a))
    F=np.array(F)
  elif n=='PolylineCurve':
    P=np.array([[g.Point(i).X,g.Point(i).Y,g.Point(i).Z] for i in range(g.PointCount)]); th.append(P)
print(V.shape,F.shape,F[:2])
tri=np.vstack([F[:,[0,1,2]],F[F[:,2]!=F[:,3]][:,[0,2,3]]])
np.savez('last.npz',V=V,F=tri)
np.savez('thread.npz',*th)
print([len(t) for t in th])
for y in range(0,290,15):
  s=V[np.abs(V[:,1]-y)<1.5]
  zb=s[:,2].min(); b=s[s[:,2]<zb+4]
  print(y,round(zb,1),round(b[:,0].min(),1),round(b[:,0].max(),1), 'top',round(s[:,2].max(),1), 'xext',round(s[:,0].min(),1),round(s[:,0].max(),1))
