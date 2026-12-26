/* Geometry kit: every solid is closed, turned outward and grouped by colour. Z is up. */
const C = { oak: '#C99A5B', ply: '#DDBB85', ink: '#26272B', hot: '#FF5A1F', bone: '#E9E2D2', rust: '#B4532A', grey: '#A3A8B0', glass: '#9CC7D8', leaf: '#4C8A57', sky: '#58BFE6', blue: '#2D7BEF', stone: '#CFC8BA', brick: '#B5553A', sand: '#DCCDAF', glow: '#FFD79A', plum: '#81176C' };
const TAU = Math.PI * 2, rad = d => d * Math.PI / 180, lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = a => Math.hypot(...a), unit = a => mul(a, 1 / (len(a) || 1));
const mix = (a, b, t) => a.map((x, i) => lerp(x, b[i], t)), seq = (n, f) => Array.from({ length: Math.max(0, Math.round(n)) }, (_, i) => f(i));
const polar = (r, a, z = 0) => [r * Math.cos(a), r * Math.sin(a), z], ngon = (n, r, a0 = 0, cx = 0, cy = 0) => seq(n, i => [cx + r * Math.cos(a0 + TAU * i / n), cy + r * Math.sin(a0 + TAU * i / n)]);
const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], area2 = p => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1] }, 0) / 2;
const YZ = (a, b, c) => [c, a, b], XZ = (a, b, c) => [a, c, b];
const inside = (p, q) => { let c = false; for (let i = 0, j = q.length - 1; i < q.length; j = i++) if (q[i][1] > p[1] !== q[j][1] > p[1] && p[0] < (q[j][0] - q[i][0]) * (p[1] - q[i][1]) / (q[j][1] - q[i][1]) + q[i][0]) c = !c; return c };
const inset = (poly, d) => { const c = [0, 1].map(k => poly.reduce((s, p) => s + p[k], 0) / poly.length), r = Math.min(...poly.map((p, i) => { const q = poly[(i + 1) % poly.length], e = [q[0] - p[0], q[1] - p[1]]; return Math.abs((c[0] - p[0]) * e[1] - (c[1] - p[1]) * e[0]) / Math.hypot(...e) })), f = Math.max(.05, 1 - d / r); return poly.map(p => [c[0] + (p[0] - c[0]) * f, c[1] + (p[1] - c[1]) * f]) };
function voronoi(pts, w, h) {                                   // cells clipped to a w x h sheet
  return pts.map((p, i) => { let c = rect(0, 0, w, h); pts.forEach((q, j) => { if (i === j || c.length < 3) return; const n = [q[0] - p[0], q[1] - p[1]], m = (q[0] ** 2 + q[1] ** 2 - p[0] ** 2 - p[1] ** 2) / 2, s = v => v[0] * n[0] + v[1] * n[1] - m, o = []; c.forEach((a, k) => { const b = c[(k + 1) % c.length], sa = s(a), sb = s(b); if (sa <= 0) o.push(a); if (sa < 0 && sb > 0 || sa > 0 && sb < 0) o.push([lerp(a[0], b[0], sa / (sa - sb)), lerp(a[1], b[1], sa / (sa - sb))]) }); c = o }); return c });
}
function relax(pts, w, h, n) { for (; n--;) pts = voronoi(pts, w, h).map((c, i) => c.length < 3 ? pts[i] : [0, 1].map(k => c.reduce((s, p) => s + p[k], 0) / c.length)); return pts }
function Kit(T) {
  const M = {}; let n = 0;
  const solid = (col, t) => {                                    // t: flat list of points, three per triangle
    let v = 0; const o = t[0]; for (let i = 0; i < t.length; i += 3) v += dot(sub(t[i], o), cross(sub(t[i + 1], o), sub(t[i + 2], o)));
    const m = M[col] || (M[col] = []); for (let i = 0; i < t.length; i += 3) { const [a, b, c] = v < 0 ? [t[i], t[i + 2], t[i + 1]] : [t[i], t[i + 1], t[i + 2]]; m.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]) } n++;
  };
  const k = {
    M, get n() { return n }, solid,
    loft(rings, col, o = {}) {
      const t = [], m = rings[0].length, L = rings.length, q = (a, b, c, d) => t.push(a, b, c, a, c, d);
      for (let i = 0; i < (o.loop ? L : L - 1); i++) for (let j = 0; j < m; j++) { const A = rings[i], B = rings[(i + 1) % L], h = (j + 1) % m; q(A[j], A[h], B[h], B[j]) }
      if (!o.loop) [[rings[0], 1], [rings[L - 1], 0]].forEach(([r, f]) => { const c = mul(r.reduce(add, [0, 0, 0]), 1 / m); for (let j = 0; j < m; j++) { const h = (j + 1) % m; f ? t.push(c, r[h], r[j]) : t.push(c, r[j], r[h]) } });
      solid(col, t);
    },
    prism(p, z0, z1, col, xf = (x, y, z) => [x, y, z], holes = []) {
      p = area2(p) < 0 ? [...p].reverse() : p; holes = holes.map(h => area2(h) > 0 ? [...h].reverse() : h);
      const V = a => a.map(q => new T.Vector2(q[0], q[1])), all = p.concat(...holes), t = [];
      T.ShapeUtils.triangulateShape(V(p), holes.map(V)).forEach(f => { let [a, b, c] = f.map(i => all[i]); if (area2([a, b, c]) < 0) [b, c] = [c, b]; t.push(xf(...a, z1), xf(...b, z1), xf(...c, z1), xf(...a, z0), xf(...c, z0), xf(...b, z0)) });
      [p, ...holes].forEach(r => r.forEach((a, i) => { const b = r[(i + 1) % r.length], A = xf(...a, z0), B = xf(...b, z0), D = xf(...b, z1), E = xf(...a, z1); t.push(A, B, D, A, D, E) })); solid(col, t);
    },
    box(c, s, col, rot = 0) { const [x, y, z] = s, co = Math.cos(rot), si = Math.sin(rot); k.loft([-1, 1].map(h => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [c[0] + a * x / 2 * co - b * y / 2 * si, c[1] + a * x / 2 * si + b * y / 2 * co, c[2] + h * z / 2])), col) },
    frame(p, q, up = [0, 0, 1]) { const d = unit(sub(q, p)); let s = cross(d, up); if (len(s) < 1e-4) s = cross(d, [0, 1, 0]); s = unit(s); return [d, s, cross(s, d)] },
    beam(p, q, w, h, col, up) { const [, s, u] = k.frame(p, q, up); k.loft([p, q].map(c => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => add(c, add(mul(s, a * w / 2), mul(u, b * h / 2))))), col) },
    rod(p, q, r, col, m = 8, r2 = r) { const [, s, u] = k.frame(p, q); k.loft([[p, r], [q, r2]].map(([c, R]) => seq(m, i => add(c, add(mul(s, R * Math.cos(TAU * i / m)), mul(u, R * Math.sin(TAU * i / m)))))), col) },
    tube(path, r, col, m = 8, loop = false) { const L = path.length; k.loft(path.map((c, i) => { const a = loop ? path[(i + L - 1) % L] : path[Math.max(0, i - 1)], b = loop ? path[(i + 1) % L] : path[Math.min(L - 1, i + 1)], [, s, u] = k.frame(a, b); return seq(m, j => add(c, add(mul(s, r * Math.cos(TAU * j / m)), mul(u, r * Math.sin(TAU * j / m))))) }), col, { loop }) },
    band(path, w, h, col, loop = false) { const L = path.length; k.loft(path.map((c, i) => { const a = loop ? path[(i + L - 1) % L] : path[Math.max(0, i - 1)], b = loop ? path[(i + 1) % L] : path[Math.min(L - 1, i + 1)], [, s, u] = k.frame(a, b); return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => add(c, add(mul(s, x * w / 2), mul(u, y * h / 2)))) }), col, { loop }) },
    lathe(prof, col, m = 48, c = [0, 0, 0], loop = false) { k.loft(prof.map(([r, z]) => seq(m, i => add(c, polar(Math.max(r, 1e-3), TAU * i / m, z)))), col, { loop }) },
    ball(c, r, col, m = 16) { k.lathe(seq(m / 2 + 1, i => { const a = -Math.PI / 2 + Math.PI * i / (m / 2); return [r * Math.cos(a), r * Math.sin(a)] }), col, m, c) },
    ring(poly, hole, z0, z1, col, xf = (x, y, z) => [x, y, z]) { // plate with one hole: same point count in both loops
      const t = [], m = poly.length, q = (a, b, c, d) => t.push(a, b, c, a, c, d); for (let i = 0; i < m; i++) { const j = (i + 1) % m, a = poly[i], b = poly[j], c = hole[j], d = hole[i]; q(xf(...a, z1), xf(...b, z1), xf(...c, z1), xf(...d, z1)); q(xf(...a, z0), xf(...d, z0), xf(...c, z0), xf(...b, z0)); q(xf(...a, z0), xf(...b, z0), xf(...b, z1), xf(...a, z1)); q(xf(...c, z0), xf(...d, z0), xf(...d, z1), xf(...c, z1)) } solid(col, t);
    },
    cell(poly, open, z0, z1, col, xf, round = 0) {               // cell with an opening; round is a fixed hole radius
      const c = [0, 1].map(a => poly.reduce((s, p) => s + p[a], 0) / poly.length), an = [...seq(round ? 16 : 24, i => -Math.PI + TAU * i / (round ? 16 : 24)), ...poly.map(p => Math.atan2(p[1] - c[1], p[0] - c[0]))].sort((a, b) => a - b).filter((a, i, l) => !i || a - l[i - 1] > 1e-3);
      const hit = an.map(a => { const d = [Math.cos(a), Math.sin(a)]; let r = 1e9; poly.forEach((p, i) => { const q = poly[(i + 1) % poly.length], e = [q[0] - p[0], q[1] - p[1]], w = [p[0] - c[0], p[1] - c[1]], D = d[0] * e[1] - d[1] * e[0]; if (Math.abs(D) < 1e-9) return; const t = (w[0] * e[1] - w[1] * e[0]) / D, u = (w[0] * d[1] - w[1] * d[0]) / D; if (t > 0 && u > -1e-6 && u < 1 + 1e-6) r = Math.min(r, t) }); return r });
      let s = hit; for (let i = 0; i < 3; i++) s = s.map((x, j) => (x * 2 + s[(j + 1) % s.length] + s.at(j - 1)) / 4);
      const P = f => an.map((a, i) => [c[0] + f(i) * Math.cos(a), c[1] + f(i) * Math.sin(a)]); k.ring(P(i => hit[i]), P(i => round ? Math.min(round, hit[i] * .94) : Math.min(s[i] * open, hit[i] * .95)), z0, z1, col, xf);
    }
  }; return k;
}
