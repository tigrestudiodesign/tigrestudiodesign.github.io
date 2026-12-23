import rhino3dm,json
m=rhino3dm.File3dm.Read('SS01_MESH_STEPS/SS01_MESH_STEPS.3dm');L={i:l.FullPath for i,l in enumerate(m.Layers)};out=[]
for o in m.Objects:
    p=L[o.Attributes.LayerIndex];g=o.Geometry
    if '05 ·' in p and type(g).__name__=='Mesh':
        V=[(g.Vertices[i].X-376,g.Vertices[i].Y-24,g.Vertices[i].Z) for i in range(len(g.Vertices))]
        bx=[]
        for k in range(0,len(V),24):
            q=V[k:k+24];bx.append([[min(v[a] for v in q) for a in range(3)],[max(v[a] for v in q) for a in range(3)]])
        out.append({'t':'ring' if 'result' in p else 'staple','b':bx})
json.dump(out,open('parts.json','w'));print(len(out),out[0]['b'][:4],out[-1]['b'])
