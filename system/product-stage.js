/* TIGRE PRODUCT STAGE v1 · one 3D viewer for every product in the Tigre hardware family.
   Reads the files that tools/rt01_pack.py writes from the CAD (model.json, model.bin.gz, plates.bin.gz, explode.json).
   Exports: load(base), Stage(el, model, opts), Sheet(el, model, opts). Needs an importmap with "three". See system/PRODUCT-LINE.md. */
import * as T from 'three';
import {OrbitControls} from '../vendor/three/OrbitControls.js';
import {RoomEnvironment} from '../vendor/three/RoomEnvironment.js';
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const gunzip = async r => { if (!r.ok) throw Error(r.status); return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() };

/* ---------- geometry: crease normals and feature edges, worked out here so the download stays small ---------- */
function build(buf, e) {
  const q = new Uint16Array(buf, e.v[0], e.v[1] * 4), n = e.v[1], P = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = q[i * 4 + k] / 65535 * e.s[k] + e.lo[k];
  const I = e.i[2] === 2 ? new Uint16Array(buf, e.i[0], e.i[1]) : new Uint32Array(buf, e.i[0], e.i[1]), t = I.length / 3;
  const N = new Float32Array(t * 3), A = new Float32Array(t), thin = new Uint8Array(t), deg = new Uint32Array(n + 1);
  for (let f = 0; f < t; f++) {
    const a = I[f * 3] * 3, b = I[f * 3 + 1] * 3, c = I[f * 3 + 2] * 3;
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z) || 1; N[f * 3] = x / l; N[f * 3 + 1] = y / l; N[f * 3 + 2] = z / l; A[f] = l; const m = Math.max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz, (ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2); thin[f] = l / Math.sqrt(m) < .03 ? 1 : 0;
    for (let k = 0; k < 3; k++) deg[I[f * 3 + k] + 1]++;
  }
  for (let i = 0; i < n; i++) deg[i + 1] += deg[i];
  const at = deg.slice(), adj = new Uint32Array(I.length); for (let f = 0; f < t; f++) for (let k = 0; k < 3; k++) adj[at[I[f * 3 + k]]++] = f;
  const pos = new Float32Array(I.length * 3), nor = new Float32Array(I.length * 3), C = Math.cos(.55);
  for (let f = 0; f < t; f++) for (let k = 0; k < 3; k++) {
    const v = I[f * 3 + k], o = (f * 3 + k) * 3; let x = 0, y = 0, z = 0;
    for (let j = deg[v]; j < deg[v + 1]; j++) { const g = adj[j]; if (N[f * 3] * N[g * 3] + N[f * 3 + 1] * N[g * 3 + 1] + N[f * 3 + 2] * N[g * 3 + 2] > C) { x += N[g * 3] * A[g]; y += N[g * 3 + 1] * A[g]; z += N[g * 3 + 2] * A[g] } }
    const l = Math.hypot(x, y, z) || 1; nor[o] = x / l; nor[o + 1] = y / l; nor[o + 2] = z / l; pos[o] = P[v * 3]; pos[o + 1] = P[v * 3 + 1]; pos[o + 2] = P[v * 3 + 2];
  }
  const M = new Map(), E = [], cE = Math.cos(.42);
  for (let f = 0; f < t; f++) for (let k = 0; k < 3; k++) { const a = I[f * 3 + k], b = I[f * 3 + (k + 1) % 3], key = a < b ? a * n + b : b * n + a, g = M.get(key); if (g === undefined) M.set(key, f); else { M.set(key, -1); if (g >= 0 && !thin[f] && !thin[g] && N[f * 3] * N[g * 3] + N[f * 3 + 1] * N[g * 3 + 1] + N[f * 3 + 2] * N[g * 3 + 2] < cE) E.push(a, b) } }
  const ed = new Float32Array(E.length * 3); E.forEach((v, i) => ed.set(P.subarray(v * 3, v * 3 + 3), i * 3));
  const G = new T.BufferGeometry(); G.setAttribute('position', new T.BufferAttribute(pos, 3)); G.setAttribute('normal', new T.BufferAttribute(nor, 3)); G.computeBoundingBox(); G.computeBoundingSphere();
  const L = new T.BufferGeometry(); L.setAttribute('position', new T.BufferAttribute(ed, 3)); return {G, L};
}
const cache = {};
export function load(base) {
  return cache[base] ??= (async () => {
    const [J, X, B] = await Promise.all([fetch(base + 'model.json').then(r => r.json()), fetch(base + 'explode.json').then(r => r.json()), fetch(base + 'model.bin.gz').then(gunzip)]);
    const geo = {}; for (const k in J.meshes) geo[k] = build(B, J.meshes[k]);
    let pl; return {J, X, geo, plates: () => pl ??= fetch(base + 'plates.bin.gz').then(gunzip).then(b => { const g = {}; for (const k in J.plateMeshes) g[k] = build(b, J.plateMeshes[k]); return g })};
  })();
}
export {T};
export const LOOK = {final: {bg: null}, clay: {bg: null}, blueprint: {bg: '#0B2C8C', line: '#DDE7FF'}, xray: {bg: null}};
const HEX = c => new T.Color(c);

export class Stage {
  /* opts: {finish:{paper:{role:hex}}, role:mesh=>role, metal:Set, face:'face', view:[x,y,z], look:[x,y,z], span, onPick, bed} */
  constructor(el, model, o = {}) {
    Object.assign(this, {el, model, o, ex: 0, exT: 0, cut: 0, mode: 'final', parts: [], vis: true, dirty: 2, anim: []});
    const r = this.r = new T.WebGLRenderer({antialias: true, alpha: true, powerPreference: 'low-power'}); r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = T.NeutralToneMapping ?? T.ACESFilmicToneMapping; r.toneMappingExposure = 1.02; r.localClippingEnabled = true;
    el.prepend(r.domElement); r.domElement.setAttribute('role', 'img'); r.domElement.setAttribute('aria-label', o.label || '3D model'); r.domElement.tabIndex = 0;
    const s = this.s = new T.Scene(), p = new T.PMREMGenerator(r); s.environment = p.fromScene(new RoomEnvironment(), .04).texture; s.environmentIntensity = .55; p.dispose();
    const k = new T.DirectionalLight('#fff3e4', 2.1); k.position.set(-300, -420, 620); const f = new T.DirectionalLight('#dfe8ff', .7); f.position.set(520, -200, 160); const b = new T.DirectionalLight('#ffffff', .9); b.position.set(60, 500, 380); s.add(k, f, b);
    this.c = new T.PerspectiveCamera(26, 1, 5, 9000); this.c.up.set(0, 0, 1); this.plane = new T.Plane(new T.Vector3(-1, 0, 0), 1e4);
    this.ctl = new OrbitControls(this.c, r.domElement); this.ctl.enableDamping = !RM; this.ctl.dampingFactor = .09; this.ctl.enableZoom = false; this.ctl.enablePan = false; this.ctl.addEventListener('change', () => this.dirty = 2); this.ctl.addEventListener('start', () => { this.fly = null; this.spin = false });
    r.domElement.style.touchAction = 'pan-y'; r.domElement.addEventListener('wheel', e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); this.zoom(e.deltaY > 0 ? 1.08 : .92) } }, {passive: false});
    r.domElement.addEventListener('keydown', e => { const d = {ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.1], ArrowDown: [0, .1]}[e.key]; if (!d) return; e.preventDefault(); this.orbit(...d) });
    this.root = new T.Group(); s.add(this.root); this.shadow = this.contact(); s.add(this.shadow); if (!o.bed) this.product();
    this.wide = o.wide || 1;   /* how much wider than tall the subject is, so narrow screens step back */
    this.span = o.span || 330; this.setView(o.view || [.62, -.84, .36], o.look || [0, 0, 92], this.span, 0);
    new ResizeObserver(() => this.size()).observe(el); this.size(); new IntersectionObserver(e => { this.vis = e.at(-1).isIntersecting; this.dirty = 2 }).observe(el);
    if (o.onPick) this.picker(); const loop = t => { requestAnimationFrame(loop); if (this.vis && !document.hidden) this.tick(t) }; requestAnimationFrame(loop);
  }
  contact() { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 8, 64, 64, 62); g.addColorStop(0, 'rgba(0,0,0,.55)'); g.addColorStop(.55, 'rgba(0,0,0,.22)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); const m = new T.Mesh(new T.PlaneGeometry(...(this.o.shadow?.size || [330, 360])), new T.MeshBasicMaterial({map: new T.CanvasTexture(c), transparent: true, depthWrite: false})); m.position.set(...(this.o.shadow?.at || [0, 0, -8.4])); m.visible = !this.o.bed; return m }
  mats(col, mesh) {
    const clip = [this.plane], metal = this.o.metal?.has(mesh), std = new T.MeshStandardMaterial({color: HEX(col), roughness: metal ? .32 : .52, metalness: metal ? 1 : 0, clippingPlanes: clip, side: T.DoubleSide});
    if (mesh === this.o.face) { const u = this.glow ??= {uEye: {value: .9}, uSmile: {value: 1}, uAmt: {value: .75}}; std.emissive = HEX('#FFE2B4'); std.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLoc;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLoc=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vLoc;uniform float uEye,uSmile,uAmt;').replace('#include <emissivemap_fragment>', 'float gg=vLoc.z<.2?.0:(vLoc.y>-5.?step(abs(vLoc.y-10.),14.*uEye+.01):smoothstep(0.,3.,24.*uSmile+.5-abs(vLoc.x)));totalEmissiveRadiance*=gg*uAmt;') } }
    return {std, clay: new T.MeshStandardMaterial({color: '#B9B5AC', roughness: .85, clippingPlanes: clip, side: T.DoubleSide}),
      fill: this.mFill ??= new T.MeshBasicMaterial({color: LOOK.blueprint.bg, clippingPlanes: clip, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2}),
      ghost: new T.MeshStandardMaterial({color: HEX(col), transparent: true, opacity: this.o.shell?.has(mesh) ? .09 : .5, depthWrite: false, clippingPlanes: clip, side: T.DoubleSide, roughness: .4})};
  }
  line() { return this.mLine ??= new T.LineBasicMaterial({color: LOOK.blueprint.line, clippingPlanes: [this.plane]}) }
  hid() { return this.mHid ??= new T.LineBasicMaterial({color: '#7E9BE8', transparent: true, opacity: .16, depthFunc: T.GreaterDepth, depthWrite: false, clippingPlanes: [this.plane]}) }
  soft() { return this.mSoft ??= new T.LineBasicMaterial({color: '#000000', transparent: true, opacity: .32, clippingPlanes: [this.plane]}) }
  colour(mesh) { return this.o.finish[this.fin ||= Object.keys(this.o.finish)[0]][this.o.role(mesh)] || '#B9BEC5' }
  piece(g, col, meta) { const m = new T.Mesh(g.G, null), ou = new T.Mesh(g.G, this.mHull ??= hull(LOOK.blueprint.line, .4, [this.plane])), l = new T.LineSegments(g.L, null), h = new T.LineSegments(g.L, null), n = new T.Group(); n.add(m, ou, l, h); ou.visible = false; l.renderOrder = 2; h.renderOrder = 1; const p = {n, m, ou, l, h, mt: this.mats(col, meta.mesh), ...meta}; m.userData.p = p; this.parts.push(p); return p }
  product() {
    const {J, X, geo} = this.model; if (J.rig) { this.rig = J.rig; this.pose = {}; for (const j of J.rig.joints) this.pose[j.id] = j.at; this.solve() }
    for (const b of J.bodies) { if (this.o.only && !this.o.only(b.b)) continue;
      const p = this.piece(geo[b.m], this.colour(b.m), {id: b.b, mesh: b.m, title: b.t}); p.m4 = new T.Matrix4().makeBasis(new T.Vector3(...b.x), new T.Vector3(...b.y), new T.Vector3(...b.z)); p.q = new T.Quaternion().setFromRotationMatrix(p.m4); p.o = new T.Vector3(...b.o); p.e = new T.Vector3(...(X[b.b] || X[b.m] || [0, 0, 0])); p.j = this.rig?.link[b.b]; p.k = 0; p.on = 1; p.onT = 1; p.n.quaternion.copy(p.q); p.n.position.copy(p.o); this.root.add(p.n);
    }
    this.setMode('final');
  }
  /* rig: joints from the CAD, each a turn about an axis at the exported pose, or with slide:1 a move along it. pose = {joint: degrees or mm} */
  solveFor(pose) { const M = {}, by = Object.fromEntries(this.rig.joints.map(j => [j.id, j])), f = id => { if (M[id]) return M[id]; const j = by[id], o = new T.Vector3(...j.o), a = (pose[j.of || id] - j.at) * Math.PI / 180, m = j.slide ? new T.Matrix4().makeTranslation(new T.Vector3(...j.ax).multiplyScalar(pose[j.of || id] - j.at)) : new T.Matrix4().makeTranslation(o).multiply(new T.Matrix4().makeRotationAxis(new T.Vector3(...j.ax), a)).multiply(new T.Matrix4().makeTranslation(o.clone().negate())); return M[id] = j.p ? f(j.p).clone().multiply(m) : m }; for (const j of this.rig.joints) f(j.id); return M }
  solve() { this.M = this.solveFor(this.pose); this.Q = {}; for (const k in this.M) this.Q[k] = new T.Quaternion().setFromRotationMatrix(this.M[k]) }
  setPose(p) { let ch = false; for (const k in p) if (Math.abs(this.pose[k] - p[k]) > 1e-4) { this.pose[k] = p[k]; ch = true } if (ch) { this.solve(); this.dirty = Math.max(this.dirty, 1) } return ch }
  hit(ev, filter) { const R = this._R ??= new T.Raycaster(), b = this.r.domElement.getBoundingClientRect(); R.setFromCamera(new T.Vector2((ev.clientX - b.left) / b.width * 2 - 1, 1 - (ev.clientY - b.top) / b.height * 2), this.c); return R.intersectObjects(this.parts.filter(p => p.n.visible && (!filter || filter(p))).map(p => p.m), false)[0]?.object.userData.p }
  screen(v) { const b = this.r.domElement.getBoundingClientRect(), q = v.clone().project(this.c); return [b.left + (q.x + 1) / 2 * b.width, b.top + (1 - q.y) / 2 * b.height] }
  async bed(i, info) { const g = await this.model.plates(), P = this.model.J.plates[i]; this.root.clear(); this.parts = []; const b = new T.Mesh(new T.BoxGeometry(256, 256, 4), new T.MeshStandardMaterial({color: '#1B1C1F', roughness: .7})); b.position.set(128, 128, -2.1); const gr = new T.GridHelper(256, 8, '#4a4c52', '#36383d'); gr.rotation.x = Math.PI / 2; gr.position.set(128, 128, .05); this.root.add(b, gr); P.parts.forEach(([k, t, c], j) => { const p = this.piece(g[k], this.o.bedColour?.[c] || c, {id: k, mesh: k, title: t}); p.o = new T.Vector3(); p.e = new T.Vector3(); p.k = 0; p.on = 0; p.onT = 1; p.delay = RM ? 0 : j * 60; p.t0 = performance.now(); p.drop = 90; this.root.add(p.n) }); this.setMode(this.mode); return P }
  setMode(m) { this.mode = m; for (const p of this.parts) { p.m.material = m === 'blueprint' ? p.mt.fill : m === 'clay' ? p.mt.clay : m === 'xray' ? p.mt.ghost : p.mt.std; p.l.visible = m !== 'clay'; p.l.material = m === 'blueprint' ? this.line() : this.soft(); p.l.visible = m === 'blueprint' || m === 'xray'; p.h.visible = p.ou.visible = m === 'blueprint'; p.h.material = this.hid(); p.m.renderOrder = m === 'xray' && this.o.shell?.has(p.mesh) ? 3 : 0 } this.shadow.material.opacity = m === 'blueprint' ? 0 : 1; this.el.dataset.mode = m; this.dirty = 2 }
  setFinish(f) { this.fin = f; for (const p of this.parts) { const c = HEX(this.colour(p.mesh)); p.mt.std.color.copy(c); p.mt.ghost.color.copy(c) } this.dirty = 2 }
  explode(v, now) { this.exT = v; if (now || RM) this.ex = v; this.dirty = 2 }
  section(v) { this.plane.constant = v >= 1 ? 1e4 : (this.o.cut?.[0] ?? -100) + v * (this.o.cut?.[1] ?? 205); this.dirty = 2 }
  highlight(ids) { this.hl = ids; for (const p of this.parts) { const on = ids && (ids.includes(p.id) || ids.includes(p.mesh)); if (p.mt.std.emissive && p.mesh !== this.o.face) { p.mt.std.emissive.set(on ? '#FF5A1F' : '#000'); p.mt.std.emissiveIntensity = .55 } p.mt.clay.color.set(on ? '#FF5A1F' : '#B9B5AC'); if (p.l.material === this.mLine || p.l.material === this.mHot) p.l.material = on ? (this.mHot ??= new T.LineBasicMaterial({color: '#FF7A45', clippingPlanes: [this.plane]})) : this.line() } this.dirty = 2 }
  /* build sequence: steps = [[ids or mesh names]...]; parts of steps after n stay hidden, those of step n fly in along their exploded path */
  step(steps, n) { const at = p => steps.findIndex(s => s.includes(p.id) || s.includes(p.mesh)); let j = 0; for (const p of this.parts) { const i = at(p), was = p.stepOn; p.stepOn = i <= n; if (i > n) { p.on = p.onT = 0; p.k = 1 } else if (i === n && !RM) { p.on = 0; p.onT = 1; p.k = 1; p.t0 = performance.now(); p.delay = j++ * 55; p.fly = 1 } else { p.on = p.onT = 1; p.k = 0; p.fly = 0 } } this.dirty = 2 }
  setView(dir, look, span, ms = 900) { const d = new T.Vector3(...dir).normalize(), l = new T.Vector3(...look); this.span = span; const to = {l, d, span}; if (!ms || RM) { this.fly = null; this.put(l, d, span) } else { const cl = this.ctl.target.clone(), cd = this.c.position.clone().sub(cl); this.fly = {a: {l: cl, d: cd.clone().normalize(), span: this.cur}, b: to, t0: performance.now(), ms} } this.dirty = 2 }
  put(l, d, span) { this.cur = span; const a = this.c.aspect || 1, h = Math.max(span, span * (this.wide || 1) / a * 1.02), dist = h / 2 / Math.tan(this.c.fov * Math.PI / 360); this.ctl.target.copy(l); this.c.position.copy(l).addScaledVector(d, dist); this.c.lookAt(l) }
  zoom(f) { const l = this.ctl.target, d = this.c.position.clone().sub(l).normalize(); this.put(l.clone(), d, Math.min(1900, Math.max(90, this.cur * f))); this.dirty = 2 }
  orbit(a, b) { const l = this.ctl.target, s = new T.Spherical(), v = this.c.position.clone().sub(l).applyAxisAngle(new T.Vector3(1, 0, 0), -Math.PI / 2); s.setFromVector3(v); s.theta += a; s.phi = Math.min(3, Math.max(.1, s.phi + b)); v.setFromSpherical(s).applyAxisAngle(new T.Vector3(1, 0, 0), Math.PI / 2); this.c.position.copy(l).add(v); this.c.lookAt(l); this.dirty = 2 }
  picker() { const R = new T.Raycaster(), v = new T.Vector2(), e = this.r.domElement; let d; const hit = ev => { const b = e.getBoundingClientRect(); v.set((ev.clientX - b.left) / b.width * 2 - 1, 1 - (ev.clientY - b.top) / b.height * 2); R.setFromCamera(v, this.c); return R.intersectObjects(this.parts.filter(p => p.n.visible).map(p => p.m), false).find(h => this.plane.distanceToPoint(h.point) >= 0 && !(this.mode === 'xray' && this.o.shell?.has(h.object.userData.p.mesh)))?.object.userData.p }; e.addEventListener('pointerdown', x => d = [x.clientX, x.clientY]); e.addEventListener('pointerup', x => { if (d && Math.hypot(x.clientX - d[0], x.clientY - d[1]) < 6) this.o.onPick(hit(x) || null) }) }
  size() { const b = this.el.getBoundingClientRect(); if (!b.width) return; this.r.setSize(b.width, b.height, false); this.c.aspect = b.width / b.height; this.c.updateProjectionMatrix(); const l = this.ctl.target.clone(), d = this.c.position.clone().sub(l).normalize(); if (d.lengthSq()) this.put(l, d, this.cur || this.span); this.dirty = 2 }
  tick(t) {
    let go = this.dirty > 0; const E = x => 1 - Math.pow(1 - x, 4);
    if (this.fly) { const f = this.fly, k = Math.min(1, Math.max(0, (t - f.t0) / f.ms)), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; this.put(f.a.l.clone().lerp(f.b.l, e), f.a.d.clone().lerp(f.b.d, e).normalize(), f.a.span + (f.b.span - f.a.span) * e); if (k === 1) this.fly = null; go = true }
    if (Math.abs(this.exT - this.ex) > .0005) { this.ex += (this.exT - this.ex) * .13; go = true } else this.ex = this.exT;
    if (this.spin && !RM) { this.root.rotation.z = Math.sin(t / 2600) * .22; go = true } else if (this.root.rotation.z) { this.root.rotation.z *= .9; if (Math.abs(this.root.rotation.z) < .001) this.root.rotation.z = 0; go = true }
    if (this.onframe?.(t)) go = true;
    if (go || this.moving) { this.moving = false; for (const p of this.parts) { if (p.t0) { const k = Math.min(1, Math.max(0, (t - p.t0 - p.delay) / 900)); p.on = k > 0 ? 1 : 0; p.k = 1 - E(k); if (k < 1) this.moving = true; else { p.t0 = 0; p.k = 0; p.on = p.onT } } p.n.visible = p.on > 0; if (p.drop) p.n.position.set(0, 0, p.drop * p.k); else p.n.position.copy(p.o).addScaledVector(p.e, this.ex + p.k * .8); if (p.free) { p.n.position.setFromMatrixPosition(p.free); p.n.quaternion.setFromRotationMatrix(p.free) } else if (p.j) { p.n.position.applyMatrix4(this.M[p.j]); p.n.quaternion.copy(this.Q[p.j]).multiply(p.q) } } }
    this.ctl.update(); if (go || this.moving || this.dirty > 0) { this.shadow.material.opacity = this.mode === 'blueprint' ? 0 : Math.max(0, 1 - this.ex * 1.6); this.r.render(this.s, this.c); this.dirty = Math.max(0, this.dirty - 1) }
  }
}

/* outline for round shapes: the back of each part, pushed out along its normals */
function hull(color, w, clip) { const m = new T.MeshBasicMaterial({color, side: T.BackSide, clippingPlanes: clip || null}); m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `vec3 transformed=position+normal*${w.toFixed(2)};`) }; m.customProgramCacheKey = () => 'hull' + w; return m }

/* ---------- orthographic sheet: several true views in one canvas, dimensions in SVG over it ---------- */
export class Sheet {
  /* views: [{el, dir:[..], up:[..], box:[u0,v0,u1,v1] mm, dims:[{a:[u,v], b:[u,v], off, t}], iso}] ; ink(), paper(), hot() give theme colours */
  constructor(el, model, o) {
    this.el = el; this.o = o; const r = this.r = new T.WebGLRenderer({antialias: true, alpha: true}); r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.domElement.className = 'sheet-gl'; r.domElement.setAttribute('aria-hidden', 'true'); el.prepend(r.domElement);
    const s = this.s = new T.Scene(); this.fill = new T.MeshBasicMaterial({polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2, side: T.DoubleSide}); this.ln = new T.LineBasicMaterial(); this.hu = hull('#fff', .42);
    for (const b of model.J.bodies) { const g = model.geo[b.m], n = new T.Group(), m = new T.Matrix4().makeBasis(new T.Vector3(...b.x), new T.Vector3(...b.y), new T.Vector3(...b.z)); n.add(new T.Mesh(g.G, this.fill), new T.Mesh(g.G, this.hu), new T.LineSegments(g.L, this.ln)); n.name = b.m; if (o.flat?.test(b.m)) n.children[1].visible = false; n.quaternion.setFromRotationMatrix(m); n.position.set(...b.o); s.add(n) }
    new ResizeObserver(() => this.draw()).observe(el); new MutationObserver(() => this.draw()).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']}); this.draw();
  }
  draw() {
    const R = this.el.getBoundingClientRect(); if (!R.width) return; const r = this.r; r.setSize(R.width, R.height, false); r.setScissorTest(false); r.setClearColor(0, 0); r.clear(); r.setScissorTest(true); this.fill.color.set(this.o.paper()); this.ln.color.set(this.o.ink()); this.hu.color.set(this.o.ink());
    for (const v of this.o.views) {
      const b = v.el.getBoundingClientRect(), w = b.width, h = b.height, [u0, v0, u1, v1] = v.box, k = Math.min(w / (u1 - u0), h / (v1 - v0)), cu = (u0 + u1) / 2, cv = (v0 + v1) / 2, hw = w / 2 / k, hh = h / 2 / k;
      const c = new T.OrthographicCamera(-hw, hw, hh, -hh, 1, 3000), d = new T.Vector3(...v.dir).normalize(), up = new T.Vector3(...v.up), rt = up.clone().cross(d).normalize(), tu = d.clone().cross(rt), l = rt.multiplyScalar(cu).add(tu.multiplyScalar(cv)); c.up.copy(up); c.position.copy(l).addScaledVector(d, 1200); c.lookAt(l); c.updateMatrixWorld();
      const x = b.left - R.left, y = R.bottom - b.bottom; r.setViewport(x, y, w, h); r.setScissor(x, y, w, h); for (const n of this.s.children) if (n.name) n.children[2].visible = !v.plain?.includes(n.name); r.render(this.s, c);
      let g = v.svg; if (!g) { g = v.svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); g.setAttribute('aria-hidden', 'true'); v.el.append(g) } g.setAttribute('viewBox', `0 0 ${w} ${h}`);
      const U = p => [w / 2 + (p[0] - cu) * k, h / 2 - (p[1] - cv) * k]; g.innerHTML = (v.dims || []).map(q => { const a = U(q.a), z = U(q.b), ver = Math.abs(a[0] - z[0]) < 1, o = q.off * Math.max(.8, Math.min(1, w / 460));
        const A = ver ? [a[0] + o, a[1]] : [a[0], a[1] + o], Z = ver ? [z[0] + o, z[1]] : [z[0], z[1] + o], m = [(A[0] + Z[0]) / 2, (A[1] + Z[1]) / 2], tk = ver ? [[A[0] - 4, A[1] + 4, A[0] + 4, A[1] - 4], [Z[0] - 4, Z[1] + 4, Z[0] + 4, Z[1] - 4]] : [[A[0] - 4, A[1] + 4, A[0] + 4, A[1] - 4], [Z[0] - 4, Z[1] + 4, Z[0] + 4, Z[1] - 4]];
        return `<path class="ext" d="M${a}L${A}M${z}L${Z}"/><path class="dim" d="M${A}L${Z}${tk.map(e => `M${e[0]},${e[1]}L${e[2]},${e[3]}`).join('')}"/><text x="${m[0]}" y="${m[1]}" ${ver ? `transform="rotate(-90 ${m[0]} ${m[1]})"` : ''} dy="-5" text-anchor="middle">${q.t}</text>` }).join('') + (v.notes || []).map(q => { const p = U(q.at); return `<path class="dim" d="M${p}l${q.d[0]},${q.d[1]}h${q.d[0] < 0 ? -14 : 14}"/><circle class="pt" cx="${p[0]}" cy="${p[1]}" r="2.5"/><text x="${p[0] + q.d[0] + (q.d[0] < 0 ? -18 : 18)}" y="${p[1] + q.d[1] + 4}" text-anchor="${q.d[0] < 0 ? 'end' : 'start'}">${q.t}</text>` }).join('');
    }
  }
}
