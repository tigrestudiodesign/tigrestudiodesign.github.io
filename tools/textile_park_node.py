"""TEXTILE PARK: proposed frame hardware shared by tools/textile_park_built.py and tools/textile_park_exploded2.py (Dec 29 2026).
node(): one cast node per frame node: a core with a socket for every tube it takes (and for the foot post), joined with a
small fillet (a ball node with a crisp shoulder at every socket), socket mouths cut square; built as a signed-distance field
meshed with marching cubes. Dec 30: each socket is trimmed by the bisector plane it shares with every neighbouring socket, so
two sockets meet in one clean mitre seam instead of cutting through each other (at the 48 deg pairs plain cylinders overlap
out to r/sin(24 deg) = 123 mm from the centre, past the 92 mm core). bead(): the weld bead where a tube enters its socket. bolt(): washer, chamfered hex nut and the
bolt end above it. All proposed: none of this is in the Grasshopper / Karamba model, which only has the tube centre lines."""
import math, numpy as np, bpy, mathutils
from skimage.measure import marching_cubes
V3 = mathutils.Vector
RC, RS, LS, K, STEP = .092, .050, .150, .012, .0018      # core radius, socket radius, socket length, fillet, grid step (m)

def _cyl(P, u, L, r, rr=.004):
    h = P @ u; rad = np.linalg.norm(P - h[:, None] * u[None], axis=1)
    dx = rad - (r - rr); dy = np.abs(h - L / 2) - (L / 2 - rr)
    return np.minimum(np.maximum(dx, dy), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - rr

def _smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)

DRAFT = .05                                                         # boss draft, about 3 deg a side

def _vcap(P, z0, z1, r, rr):
    """vertical capped cylinder on the node axis from z0 to z1, radius r, all edges rounded by rr."""
    rad = np.hypot(P[:, 0], P[:, 1]) - DRAFT * (z1 - P[:, 2])          # widens toward its foot: cast draft
    dx = rad - (r - rr); dy = np.abs(P[:, 2] - (z0 + z1) / 2) - ((z1 - z0) / 2 - rr)
    return np.minimum(np.maximum(dx, dy), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - rr

def node(c, socks, m, name='node', boss=None):
    """c: centre (Vector); socks: list of (unit dir, socket length, socket radius).
    boss=(zb, rb, rf) (Dec 31): foot node. The ball core is replaced by a vertical cast boss of radius rb that runs flat down to
    the plate top at zb (relative to c), with a 14 mm flange of radius rf at its foot, both blended in by the socket fillet."""
    R = max([L for _, L, _ in socks] + ([-boss[0] + .012, boss[2] + .006] if boss else [])) + .012; n = int(2 * R / STEP) + 1; g = np.linspace(-R, R, n)
    X, Y, Z = np.meshgrid(g, g, g, indexing='ij'); P = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    if boss:
        zb, rb, rf = boss
        d = _smin(_vcap(P, zb, .045, rb, .026), _vcap(P, zb, zb + .014, rf, .004), .016)
        d = np.maximum(d, zb - P[:, 2])                                  # dead flat underside on the plate
    else:
        d = np.linalg.norm(P, axis=1) - RC
    U = [np.array(u, float) / np.linalg.norm(u) for u, _, _ in socks]
    for i, (u, L, r) in enumerate(socks):
        di = _cyl(P, U[i], L, r)
        for j in range(len(socks)):
            if j != i: w = U[j] - U[i]; di = np.maximum(di, P @ (w / np.linalg.norm(w)))   # keep only this socket's side of the shared bisector
        d = _smin(d, di, K)
    vs, fs, _, _ = marching_cubes(d.reshape(n, n, n), 0, spacing=(STEP,) * 3)
    vs = vs - R + np.array(c)
    me = bpy.data.meshes.new(name); me.from_pydata(vs.tolist(), [], fs[:, ::-1].tolist()); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
    sm = o.modifiers.new('s', 'SMOOTH'); sm.factor = .5; sm.iterations = 1
    return o

def bead(c, u, L, rt, m):
    """weld bead round a tube of radius rt where it enters a socket mouth at distance L along u."""
    q = V3(c) + V3(u) * (L + .0015)
    bpy.ops.mesh.primitive_torus_add(major_radius=rt + .0045, minor_radius=.0085, major_segments=64, minor_segments=12, location=q)
    o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V3(u).to_track_quat('Z', 'Y'); o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

def weld_mat(lin, hexc):
    m = bpy.data.materials.new('weld'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = .22; b.inputs['Coat Weight'].default_value = .5
    tc = t.nodes.new('ShaderNodeTexCoord'); w = t.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = 260; w.inputs['Distortion'].default_value = 3; w.inputs['Detail'].default_value = 4
    g = t.nodes.new('ShaderNodeBump'); g.inputs['Strength'].default_value = .55; g.inputs['Distance'].default_value = .0008
    t.links.new(tc.outputs['Object'], w.inputs['Vector']); t.links.new(w.outputs['Fac'], g.inputs['Height']); t.links.new(g.outputs[0], b.inputs['Normal']); return m

def bolt(x, y, z, m, rb=.009, top=.024):
    """washer + chamfered hex nut sitting on a plate whose top face is at z, and the bolt end above the nut."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.021, depth=.003, location=(x, y, z + .0015)); o = bpy.context.object; o.data.materials.append(m)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .0008; bv.segments = 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.0165, depth=.012, location=(x, y, z + .003 + .006)); o = bpy.context.object; o.data.materials.append(m); o.rotation_euler[2] = math.radians(15)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .0018; bv.segments = 2; bv.limit_method = 'ANGLE'
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rb, depth=top - .015, location=(x, y, z + .015 + (top - .015) / 2)); o = bpy.context.object; o.data.materials.append(m)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .0015; bv.segments = 3; bpy.ops.object.shade_smooth()

def nut(x, y, z, m):
    """exploded hardware: washer + chamfered hex nut lifted onto the bolt axis, bottom face at z (the stud stops below it)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.021, depth=.003, location=(x, y, z + .0015)); o = bpy.context.object; o.data.materials.append(m)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .0008; bv.segments = 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.0165, depth=.012, location=(x, y, z + .022 + .006)); o = bpy.context.object; o.data.materials.append(m); o.rotation_euler[2] = math.radians(15)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .0018; bv.segments = 2; bv.limit_method = 'ANGLE'
