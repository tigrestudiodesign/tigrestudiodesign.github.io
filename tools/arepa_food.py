"""Arepa.AI food geometry: hand-pressed griddled arepas as real volumes (numpy field -> marching cubes), used by arepa_still_render.py.
11 cm wide, about 1.7 cm thick. Uneven rim, dry cracks, crumb; plancha char sits on the high spots of the two faces only.
torn=True pulls the disc apart on a ragged line: moist open crumb inside and a layer of melted queso that runs over the edge."""
import numpy as np, bpy
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes


def noise(seed):
    g = np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32)*2-1
    def f(P, sc, oct=1, rough=.5, order=1):
        o = 0.; a = 1.; t = 0.
        for k in range(oct):
            o = o+a*map_coordinates(g, [np.asarray(P[..., i]*sc*2**k+7.3*i+k*3.1) for i in range(3)], order=order, mode='grid-wrap'); t += a; a *= rough
        return o/t
    return f


def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def body(P, n, R, h):
    r = np.hypot(P[..., 0], P[..., 1]); th = np.arctan2(P[..., 1], P[..., 0]); C = np.stack([np.cos(th), np.sin(th), 0*th], -1)
    Rr = R*(1+.03*n(C, 1.3, 2)); hh = h*(1+.10*n(P*[1, 1, 0], 28, 2)-.10*(r/R)**2)
    q = np.stack([np.clip(r-(Rr-hh*.95), 0, None), np.abs(P[..., 2])], -1)
    d = np.where(r < Rr-hh*.95, np.abs(P[..., 2])-hh, np.hypot(q[..., 0], q[..., 1])-hh)
    side = ss(.75, 1., r/Rr)
    d = d-.0011*n(P, 55, 3)-.00035*n(P, 420, 2)                     # hand-pressed lumps, dry crumb
    cr = 1-np.abs(n(P*[1, 1, .45], 95, 2))*7; d = d+np.clip(cr, 0, 1)*(.0005+.0012*side)*ss(-.15, .35, n(P, 40, 2))   # dry cracks, deeper on the rim
    return d


def mesh(name, V, ax, colfn, mat):
    v, f, _, _ = marching_cubes(V, 0, spacing=[a[1]-a[0] for a in ax]); v = v+[a[0] for a in ax]
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); me.update()
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    c = colfn(v); at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def L(h): c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


def fmat(name, rough, sss, spec=.3, grain=.4, scale=900):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; t.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .55, .25); b.inputs['Subsurface Scale'].default_value = .0025
    tc = t.nodes.new('ShaderNodeTexCoord'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6; n.inputs['Roughness'].default_value = .7
    g = t.nodes.new('ShaderNodeBump'); g.inputs['Strength'].default_value = grain; g.inputs['Distance'].default_value = .0004
    t.links.new(tc.outputs['Object'], n.inputs['Vector']); t.links.new(n.outputs['Fac'], g.inputs['Height']); t.links.new(g.outputs['Normal'], b.inputs['Normal']); return m


def arepa(seed, torn=False, R=.055, h=.0085, step=.00045, clay=None):
    """returns an empty at the disc's centre bottom"""
    n = noise(seed); m1 = clay or fmat('masa', .74, .12); m2 = clay or fmat('queso', .3, .5, .45, .1, 260)
    ax = [np.arange(-.062, .062, step), np.arange(-.062, .062, step), np.arange(-.0125, .0125, step)]
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(np.float32); V = body(P, n, R, h)
    cut = lambda Q: Q[..., 0]-(.010+.007*n(Q*[0, 1, 0], 34, 3)+.0025*n(Q, 190, 2))      # ragged tear line
    if torn:
        T = cut(P); pores = np.clip(n(P, 560, 2)+.02, 0, 1)*.0052+np.clip(n(P, 230, 1)-.30, 0, 1)*.0075-.0012*n(P, 130, 2)
        V = np.maximum(V, T+pores); gap = np.abs(P[..., 2]-.0008)-.0016; V = np.maximum(V, -np.maximum(gap, -(T+.012)))   # slot where the queso sits
    masa, gold, brown, black, inner = L('#EBCB86'), L('#D79A45'), L('#7A4119'), L('#2A150B'), L('#F6E6B9')
    def col(v):
        r = np.hypot(v[:, 0], v[:, 1])/R; up = ss(.45, .95, np.abs(v[:, 2])/h)*(1-ss(.80, .97, r))
        k = n(v*[1, 1, 0]+[0, 0, .3*np.sign(v[:, 2:3])[:, 0].mean()], 40, 3, .6)+.35*n(v, 260, 3, .7)
        t = up*ss(-.34, .10, k); br = up*ss(.04, .28, k); bl = up*ss(.24, .44, k)
        spk = up*ss(.42, .60, n(v, 330, 2)); br = np.maximum(br, .75*spk)
        c = masa*(1+.10*n(v, 150, 3)[:, None]); c = c+(gold-c)*(.25*ss(.1, .9, 1-np.abs(v[:, 2])/h)*0+t*.85)[:, None]
        c = c+(brown-c)*(br*.9)[:, None]; c = c+(black-c)*(bl*.8)[:, None]
        if torn:
            i = 1-ss(.0012, .0034, -cut(v)); c = c+(inner*(1+.08*n(v, 420, 2)[:, None])-c)*i[:, None]
        return np.clip(c, 0, 1)
    root = bpy.data.objects.new('arepa', None); bpy.context.collection.objects.link(root)
    o = mesh('masa', V, ax, col, m1); o.parent = root; o.location.z = h
    if torn:
        n2 = noise(seed+50); r = np.hypot(P[..., 0], P[..., 1]); yl = P[0, :, 0]; dl = .0022+.0062*ss(-.1, .55, n2(np.stack([0*yl[:, 1], yl[:, 1], 0*yl[:, 1]], -1), 44, 1, order=3)); drip = dl[None, :, None]   # melted layer, running out in tongues
        z = P[..., 2]-.0008+np.clip(cut(P)+.001, 0, 1)*.32                          # sags once it leaves the bread
        d = np.maximum(np.hypot(np.clip(np.maximum(cut(P)-drip+.002, r-.047), -1e3, 1e3).clip(0), z)-.0023-.0005*n2(P, 120, 1, order=1), P[..., 0]*0-1)
        q = mesh('queso', d, ax, lambda v: np.clip(L('#F6E3A6')*(1+.05*n2(v, 200, 2)[:, None]), 0, 1), m2); q.parent = root; q.location.z = h
    return root


def crumbs(seed, spots, z, mat):
    """loose crumbs around the torn piece"""
    g = np.random.default_rng(seed); import bmesh
    bm = bmesh.new()
    for cx, cy, sp, k in spots:
        for _ in range(k):
            r = .0004+.0017*g.random()**4; x, y = cx+sp*g.normal(), cy+sp*.7*g.normal()
            vs = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)['verts']; j = .45+.9*g.random(len(vs)); fx = .7+.7*g.random()
            for v, q in zip(vs, j): v.co = (v.co.x*q*fx+x, v.co.y*q/fx+y, max(-r*.55, v.co.z*q*.75)+z+r*.55)
    me = bpy.data.meshes.new('crumbs'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); c = L('#E8C67E'); at.data.foreach_set('color', np.tile([*c, 1], len(me.vertices)).astype(np.float32))
    o = bpy.data.objects.new('crumbs', me); bpy.context.collection.objects.link(o); return o
