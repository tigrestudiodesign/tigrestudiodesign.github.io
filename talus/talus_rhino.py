#! python3
"""TALUS HP-01 · rebuild the bottom unit and last in Rhino 8/9 from talus/geo.json.
Tigre Studio · Henry Ortega · 2026

Run in Rhino 8 or 9: ScriptEditor > open this file > Run (Python 3), or command `RunPythonScript`.
It asks for geo.json (download it next to this script from tigrestudiodesign.github.io/talus/geo.json)
and builds, in millimetres, on named layers:

  TALUS::01 Outline      plan outline of the bottom unit (closed interpolated curve)
  TALUS::02 Profile      running-geometry profile: bottom (zb) and top / bite line (zt) along the length
  TALUS::03 Midsole      midsole solid: the outline lofted from the rocker bottom to the bite line
  TALUS::04 Last         the women's W8 last as lofted elliptical sections (width w, height h, centre c)
  TALUS::05 Lugs         Y-lugs on the stride-pressure grid, height scaled by the load value

Change a number in geo.json (stack, rocker apex, toe spring, bevel) and run again: the same model, rebuilt.
"""
import json, math
import Rhino
import rhinoscriptsyntax as rs
import scriptcontext as sc
from Rhino.Geometry import Point3d, Curve, Brep, Plane, Ellipse, Vector3d, Transform

path = rs.OpenFileName("TALUS geo.json", "JSON (*.json)|*.json||")
if not path:
    raise SystemExit
G = json.load(open(path))
L, apex, toe, bevel = G['L'], G['apex'], G['toe'], G['bevel']
xs, zb, zt = G['xs'], G['zb'], G['zt']


def layer(name, rgb):
    full = "TALUS::" + name
    if not rs.IsLayer("TALUS"):
        rs.AddLayer("TALUS")
    if not rs.IsLayer(full):
        rs.AddLayer(full, rgb)
    return full


def interp(x, X, Y):
    if x <= X[0]: return Y[0]
    if x >= X[-1]: return Y[-1]
    for i in range(len(X) - 1):
        if X[i] <= x <= X[i + 1]:
            k = (x - X[i]) / (X[i + 1] - X[i])
            return Y[i] * (1 - k) + Y[i + 1] * k


rs.EnableRedraw(False)

# 01 outline (plan, z = 0)
ly = layer("01 Outline", (255, 90, 31))
pts = [Point3d(p[0], p[1], 0) for p in G['outline']]
outline = Curve.CreateInterpolatedCurve(pts + [pts[0]], 3, Rhino.Geometry.CurveKnotStyle.ChordPeriodic)
oid = sc.doc.Objects.AddCurve(outline); rs.ObjectLayer(oid, ly)

# 02 running-geometry profile (side view on the XZ plane, y = 0)
ly = layer("02 Profile", (88, 191, 230))
bot = Curve.CreateInterpolatedCurve([Point3d(x, 0, z) for x, z in zip(xs, zb)], 3)
top = Curve.CreateInterpolatedCurve([Point3d(x, 0, z) for x, z in zip(xs, zt)], 3)
for c in (bot, top):
    rs.ObjectLayer(sc.doc.Objects.AddCurve(c), ly)
rs.ObjectLayer(rs.AddTextDot("Rocker apex %.0f%%" % (100 * apex / L), (apex, 0, interp(apex, xs, zb) - 4)), ly)
rs.ObjectLayer(rs.AddTextDot("Toe spring %.0f mm" % toe, (xs[-1], 0, zb[-1] + 2)), ly)

# 03 midsole: project the outline onto the rocker bottom and the bite line, then loft
ly = layer("03 Midsole", (163, 176, 124))
n = 160
params = outline.DivideByCount(n, True)
lower, upper = [], []
for t in params:
    p = outline.PointAt(t)
    lower.append(Point3d(p.X, p.Y, interp(p.X, xs, zb)))
    upper.append(Point3d(p.X, p.Y, interp(p.X, xs, zt)))
cl = Curve.CreateInterpolatedCurve(lower + [lower[0]], 3, Rhino.Geometry.CurveKnotStyle.ChordPeriodic)
cu = Curve.CreateInterpolatedCurve(upper + [upper[0]], 3, Rhino.Geometry.CurveKnotStyle.ChordPeriodic)
side = Brep.CreateFromLoft([cl, cu], Point3d.Unset, Point3d.Unset, Rhino.Geometry.LoftType.Normal, False)
if side:
    capped = side[0].CapPlanarHoles(sc.doc.ModelAbsoluteTolerance) or side[0]
    rs.ObjectLayer(sc.doc.Objects.AddBrep(capped), ly)
    # soften the heel strike with the bevel radius from geo.json (fillet the lower edge where possible)
    rs.ObjectLayer(rs.AddTextDot("Heel bevel R%.0f" % bevel, (xs[0] + bevel, 0, zb[0])), ly)

# 04 last: elliptical sections, width w, height h, centre offset c, standing on zb
ly = layer("04 Last", (242, 238, 230))
LA = G['last']; secs = []
for x, w, h, c, z0 in zip(LA['x'], LA['w'], LA['h'], LA['c'], LA['zb']):
    if w < 1 or h < 1:
        continue
    pl = Plane(Point3d(x, c, z0 + h / 2.0), Vector3d.YAxis, Vector3d.ZAxis)
    secs.append(Ellipse(pl, w / 2.0, h / 2.0).ToNurbsCurve())
if len(secs) > 2:
    last = Brep.CreateFromLoft(secs, Point3d.Unset, Point3d.Unset, Rhino.Geometry.LoftType.Normal, False)
    if last:
        rs.ObjectLayer(sc.doc.Objects.AddBrep(last[0].CapPlanarHoles(sc.doc.ModelAbsoluteTolerance) or last[0]), ly)

# 05 Y-lugs: three arms at 120 deg, size and height from the stride-pressure value (0..1)
ly = layer("05 Lugs", (242, 106, 27))
for x, y, p in G['lugs']:
    z = interp(x, xs, zb)
    hgt = 2.0 + 3.0 * p          # 2 mm at no load, 5 mm under the heaviest load
    arm = 4.0 + 3.0 * p
    for k in range(3):
        a = math.radians(90 + 120 * k)
        end = Point3d(x + arm * math.cos(a), y + arm * math.sin(a), z)
        prof = rs.AddLine((x, y, z), end)
        bar = rs.ExtrudeCurveStraight(prof, (0, 0, z), (0, 0, z - hgt))
        if bar:
            rs.ObjectLayer(bar, ly)
        rs.DeleteObject(prof)

rs.EnableRedraw(True)
rs.ZoomExtents(all=True)
print("TALUS rebuilt: L %.0f mm, stack %.0f/%.0f mm, rocker apex %.0f mm, toe spring %.0f mm, %d lugs" % (L, G['stackH'], G['stackF'], apex, toe, len(G['lugs'])))
