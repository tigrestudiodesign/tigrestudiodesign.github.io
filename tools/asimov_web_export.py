"""Export Asimov 1 (SimReady, CC BY 4.0 Asimov Inc.) for the TG-3 web viewer:
one simplified mesh per link and colour class -> tg-3/data/asimov.glb, and the 25 revolute joints
(parent, child, world pivot, world axis, limits) -> tg-3/data/joints.json. Default pose = USD rest pose.
usage: python3 tools/asimov_web_export.py <asimov_1.usd> <out_dir> [faces_per_link]"""
import sys, json, numpy as np, trimesh, fast_simplification as fs
from pxr import Usd, UsdGeom, UsdShade, UsdPhysics, Gf
SRC, OUT = sys.argv[1], sys.argv[2]; BUDGET = int(sys.argv[3]) if len(sys.argv) > 3 else 7000
st = Usd.Stage.Open(SRC); cache = UsdGeom.XformCache()
def cls_of(mat):
    if not mat: return 'frame'
    for p in Usd.PrimRange(mat.GetPrim()):
        sh = UsdShade.Shader(p)
        if not sh: continue
        for n in ('diffuseColor', 'diffuse_color_constant', 'baseColor'):
            i = sh.GetInput(n)
            if i and i.Get() is not None:
                c = i.Get(); return 'cover' if c[0] > .5 and c[2] < .2 else ('dark' if c[0] < .05 else 'frame')
    return 'frame'
scene = trimesh.Scene(); stats = {}
for link in st.GetPrimAtPath('/asimov_1').GetChildren():
    meshes = [p for p in Usd.PrimRange(link) if p.IsA(UsdGeom.Mesh)]
    if not meshes: continue
    parts = {}
    for mp in meshes:
        m = UsdGeom.Mesh(mp); M = np.array(cache.GetLocalToWorldTransform(mp)).T
        P = np.array(m.GetPointsAttr().Get(), dtype=np.float64); P = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
        cnt = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get())
        assert (cnt == 3).all(); F = idx.reshape(-1, 3)
        fc = np.array(['frame'] * len(F), dtype=object)
        for s in UsdGeom.Subset.GetAllGeomSubsets(UsdGeom.Imageable(mp)):
            mat = UsdShade.MaterialBindingAPI(s.GetPrim()).ComputeBoundMaterial()[0]
            fc[np.array(s.GetIndicesAttr().Get(), dtype=int)] = cls_of(mat)
        for c in set(fc):
            parts.setdefault(c, []).append((P, F[fc == c]))
    tot = sum(len(f) for v in parts.values() for _, f in v)
    for c, lst in parts.items():
        P = np.vstack([p for p, _ in lst]); off = np.cumsum([0] + [len(p) for p, _ in lst[:-1]])
        F = np.vstack([f + o for (_, f), o in zip(lst, off)])
        tm = trimesh.Trimesh(P, F, process=True); tm.remove_unreferenced_vertices()
        want = max(200, int(BUDGET * len(F) / tot))
        if c == 'cover': want = max(want, min(len(F), 9000))   # covers are the visible skin: keep them dense
        if len(tm.faces) > want:
            v, f = fs.simplify(tm.vertices.astype(np.float32), tm.faces.astype(np.int32), target_reduction=1 - want / len(tm.faces))
            tm = trimesh.Trimesh(v, f, process=True)
        trimesh.repair.fix_normals(tm, multibody=True)
        scene.add_geometry(tm, node_name=f'{link.GetName()}__{c}', geom_name=f'{link.GetName()}__{c}')
        stats[f'{link.GetName()}__{c}'] = len(tm.faces)
scene.export(f'{OUT}/asimov.glb')
J = []
for p in st.Traverse():
    if not p.IsA(UsdPhysics.RevoluteJoint): continue
    j = UsdPhysics.RevoluteJoint(p); b0 = j.GetBody0Rel().GetTargets()[0]; b1 = j.GetBody1Rel().GetTargets()[0]
    W0 = cache.GetLocalToWorldTransform(st.GetPrimAtPath(b0))
    piv = W0.Transform(Gf.Vec3d(j.GetLocalPos0Attr().Get()))
    q = j.GetLocalRot0Attr().Get(); R = Gf.Rotation(Gf.Quatd(q.GetReal(), Gf.Vec3d(q.GetImaginary())))
    ax = {'X': Gf.Vec3d(1, 0, 0), 'Y': Gf.Vec3d(0, 1, 0), 'Z': Gf.Vec3d(0, 0, 1)}[j.GetAxisAttr().Get()]
    a = W0.TransformDir(R.TransformDir(ax)).GetNormalized()
    J.append(dict(name=p.GetName().replace('_joint', ''), parent=b0.name, child=b1.name, pivot=[round(x, 5) for x in piv],
                  axis=[round(x, 5) for x in a], lo=round(j.GetLowerLimitAttr().Get(), 2), hi=round(j.GetUpperLimitAttr().Get(), 2)))
json.dump(dict(source='Asimov 1 by Asimov Inc., NVIDIA SimReady, CC BY 4.0', up='Z', joints=J), open(f'{OUT}/joints.json', 'w'), indent=1)
print('faces', sum(stats.values()), 'nodes', len(stats), 'joints', len(J))
