/* TIGRE MOTION 3D v1 · WebGL components for the Tigre System (three.js r165 via import map).
   field(canvas)  contour-line field that bends around the pointer (the tiger coat)
   morph(canvas)  particle cloud that morphs between forms, pointer pushes particles
   liquid(figure) image that ripples and splits RGB under the pointer
   orbit(canvas, dial) product on a turntable driven by a knurled dial
   All pause off-screen and freeze under prefers-reduced-motion. */
import * as THREE from 'three';
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || '#000';
const visible = (el, cb) => new IntersectionObserver(es => cb(es[0].isIntersecting), { threshold: 0 }).observe(el);
const sizer = (r, cam, el, onSize) => { const f = () => { const w = el.clientWidth, h = el.clientHeight; r.setSize(w, h, false); if (cam && cam.isPerspectiveCamera) { cam.aspect = w / h; cam.updateProjectionMatrix() } onSize && onSize(w, h) }; new ResizeObserver(f).observe(el); f() };
const NOISE = `vec3 m3(vec3 x){return x-floor(x*(1./289.))*289.;}vec4 m4(vec4 x){return x-floor(x*(1./289.))*289.;}vec4 pm(vec4 x){return m4(((x*34.)+1.)*x);}
float sn(vec3 v){const vec2 C=vec2(1./6.,1./3.);vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.-g;vec3 i1=min(g,l.zxy);vec3 i2=max(g,l.zxy);
vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-.5;i=m3(i);vec4 p=pm(pm(pm(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
vec4 j=p-49.*floor(p*(1./49.));vec4 x_=floor(j*(1./7.));vec4 y_=floor(j-7.*x_);vec4 x=(x_*2.+.5)/7.-1.;vec4 y=(y_*2.+.5)/7.-1.;vec4 h=1.-abs(x)-abs(y);vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
vec4 s0=floor(b0)*2.+1.;vec4 s1=floor(b1)*2.+1.;vec4 sh=-step(h,vec4(0.));vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
vec4 n=1.79284291400159-.85373472095314*vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3));p0*=n.x;p1*=n.y;p2*=n.z;p3*=n.w;vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.);m=m*m;
return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));}`;

/* MO-09 FIELD */
export function field(canvas, o = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const U = { t: { value: 0 }, res: { value: new THREE.Vector2(1, 1) }, mouse: { value: new THREE.Vector2(.5, .5) }, pull: { value: 0 }, bands: { value: o.bands || 22 },
    ink: { value: new THREE.Color(o.ink || css('--ink')) }, ground: { value: new THREE.Color(o.ground || css('--ground')) }, hot: { value: new THREE.Color(o.hot || '#FF5A1F') } };
  const mat = new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: `precision highp float;varying vec2 v;uniform float t,pull,bands;uniform vec2 res,mouse;uniform vec3 ink,ground,hot;${NOISE}
    void main(){vec2 p=v;p.x*=res.x/res.y;vec2 m=mouse;m.x*=res.x/res.y;float d=distance(p,m);
    float h=sn(vec3(p*1.6,t*.06))*.6+sn(vec3(p*3.4+7.,t*.09))*.25;h+=pull*.55*exp(-d*d*9.);
    float f=fract(h*bands*.5);float w=fwidth(h*bands*.5);float line=smoothstep(.5-w*1.4,.5,f)-smoothstep(.5,.5+w*1.4,f);
    float band=step(.5,fract(h*bands*.25));vec3 c=mix(ground,mix(ground,ink,.08),band);c=mix(c,mix(ink,hot,smoothstep(.25,0.,d)),line*.9);gl_FragColor=vec4(c,1.);}`,
    extensions: { derivatives: true } });
  scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
  sizer(r, null, canvas, (w, h) => U.res.value.set(w, h));
  let tm = new THREE.Vector2(.5, .5), on = true, pullT = 0;
  canvas.addEventListener('pointermove', e => { const b = canvas.getBoundingClientRect(); tm.set((e.clientX - b.left) / b.width, 1 - (e.clientY - b.top) / b.height); pullT = 1 });
  canvas.addEventListener('pointerleave', () => pullT = 0); visible(canvas, v => on = v);
  const theme = () => { U.ink.value.set(o.ink || css('--ink')); U.ground.value.set(o.ground || css('--ground')) }; new MutationObserver(theme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  r.setAnimationLoop(n => { if (!on) return; if (!RM) U.t.value = n / 1000; U.mouse.value.lerp(tm, .08); U.pull.value += (pullT - U.pull.value) * .05; r.render(scene, cam) });
  return { setBands: b => U.bands.value = b, renderer: r };
}

/* MO-10 POINT MORPH */
export function morph(canvas, o = {}) {
  const N = o.count || 14000, r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(40, 1, .1, 50); cam.position.set(0, 0, 6);
  const shapes = {
    sphere: i => { const y = 1 - (i / (N - 1)) * 2, rr = Math.sqrt(1 - y * y), a = i * 2.39996; return [Math.cos(a) * rr * 1.6, y * 1.6, Math.sin(a) * rr * 1.6] },
    knot: i => { const t = i / N * Math.PI * 2 * 1, p = 2, q = 3, a = t, rr = Math.cos(q * a) + 2, j = (i * 7.31) % 1 * Math.PI * 2, s = .22; const c = [rr * Math.cos(p * a) * .55, rr * Math.sin(p * a) * .55, -Math.sin(q * a) * .55]; return [c[0] + Math.cos(j) * s, c[1] + Math.sin(j) * s, c[2] + Math.cos(j * 1.3) * s] },
    lattice: i => { const n = 10, k = i % (n * n * n), x = k % n, y = (k / n | 0) % n, z = k / (n * n) | 0, f = (i / (n * n * n) | 0) / (N / (n * n * n)), d = .3; const e = [0, 0, 0]; e[(i % 3)] = f * d; return [(x - n / 2 + .5) * d + e[0], (y - n / 2 + .5) * d + e[1], (z - n / 2 + .5) * d + e[2]] },
    wheel: i => { const ring = i % 4; if (ring < 2) { const a = i / N * Math.PI * 2 * 9.7, R = 1.7 + ring * .07 + Math.sin(i) * .02; return [Math.cos(a) * R, Math.sin(a) * R, (Math.random() - .5) * .12] } const s = i % 28, a = s / 28 * Math.PI * 2, u = (i * 13.37 % 1); return [Math.cos(a) * u * 1.65, Math.sin(a) * u * 1.65, (s % 2 ? .08 : -.08) * (1 - u)] },
  };
  const names = o.shapes || ['sphere', 'knot', 'lattice', 'wheel'];
  const attr = names.map(nm => { const a = new Float32Array(N * 3); for (let i = 0; i < N; i++) { const p = shapes[nm](i); a.set(p, i * 3) } return a });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(attr[0].slice(), 3)); g.setAttribute('aTo', new THREE.BufferAttribute(attr[1].slice(), 3));
  const rnd = new Float32Array(N); for (let i = 0; i < N; i++) rnd[i] = Math.random(); g.setAttribute('aR', new THREE.BufferAttribute(rnd, 1));
  const U = { k: { value: 0 }, t: { value: 0 }, mouse: { value: new THREE.Vector3(9, 9, 0) }, px: { value: r.getPixelRatio() }, c1: { value: new THREE.Color('#58BFE6') }, c2: { value: new THREE.Color('#FF5A1F') }, c3: { value: new THREE.Color('#0138F8') } };
  const m = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.NormalBlending,
    vertexShader: `uniform float k,t,px;uniform vec3 mouse;attribute vec3 aTo;attribute float aR;varying float vR;varying float vD;
    void main(){float e=clamp((k*1.6-aR*.6),0.,1.);e=e*e*(3.-2.*e);vec3 p=mix(position,aTo,e);p+=normalize(p+.001)*sin(t*1.5+aR*20.)*.02;
    vec4 mv=modelViewMatrix*vec4(p,1.);vec3 wp=(modelMatrix*vec4(p,1.)).xyz;float d=distance(wp.xy,mouse.xy);mv.xy+=normalize(wp.xy-mouse.xy+.0001)*.45*exp(-d*d*3.);
    gl_Position=projectionMatrix*mv;gl_PointSize=(2.2+aR*2.2)*px*(5./-mv.z);vR=aR;vD=wp.z;}`,
    fragmentShader: `uniform vec3 c1,c2,c3;varying float vR;varying float vD;void main(){vec2 c=gl_PointCoord-.5;if(dot(c,c)>.25)discard;vec3 col=mix(mix(c1,c3,smoothstep(0.,.6,vR)),c2,smoothstep(.82,1.,vR));gl_FragColor=vec4(col,.9);}` });
  const pts = new THREE.Points(g, m); scene.add(pts); sizer(r, cam, canvas);
  let cur = 0, on = true, kT = 0, autoT = 0; const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), hit = new THREE.Vector3(), mm = new THREE.Vector2(9, 9);
  canvas.addEventListener('pointermove', e => { const b = canvas.getBoundingClientRect(); mm.set((e.clientX - b.left) / b.width * 2 - 1, -(e.clientY - b.top) / b.height * 2 + 1); ray.setFromCamera(mm, cam); ray.ray.intersectPlane(plane, hit) && U.mouse.value.copy(hit) });
  canvas.addEventListener('pointerleave', () => U.mouse.value.set(9, 9, 0));
  const go = i => { const pos = g.attributes.position, to = g.attributes.aTo; if (U.k.value > .5) pos.array.set(to.array); to.array.set(attr[(i + attr.length) % attr.length]); pos.needsUpdate = to.needsUpdate = true; U.k.value = 0; kT = 1; cur = (i + attr.length) % attr.length; o.onShape && o.onShape(names[cur]) };
  pos0: { g.attributes.position.array.set(attr[0]); }
  canvas.addEventListener('click', () => go(cur + 1)); visible(canvas, v => on = v);
  r.setAnimationLoop(n => { if (!on) return; const t = n / 1000; if (!RM) { U.t.value = t; pts.rotation.y = t * .12; pts.rotation.x = Math.sin(t * .2) * .15 }
    U.k.value += (kT - U.k.value) * (RM ? 1 : .025); if (o.auto !== false && !RM && n - autoT > 5200) { autoT = n; go(cur + 1) } r.render(scene, cam) });
  go(1); return { go, get shape() { return names[cur] }, names };
}

/* MO-11 LIQUID HOVER */
export function liquid(fig) {
  const img = fig.querySelector('img'); if (!img) return; const canvas = document.createElement('canvas'); canvas.className = 'tm-liquid'; fig.appendChild(canvas);
  const r = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), tex = new THREE.TextureLoader().load(img.currentSrc || img.src); tex.colorSpace = THREE.SRGBColorSpace;
  const U = { tex: { value: tex }, mouse: { value: new THREE.Vector2(.5, .5) }, amt: { value: 0 }, t: { value: 0 }, res: { value: new THREE.Vector2(1, 1) }, ir: { value: 1.6 } };
  img.addEventListener('load', () => U.ir.value = img.naturalWidth / img.naturalHeight); if (img.complete && img.naturalWidth) U.ir.value = img.naturalWidth / img.naturalHeight;
  scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: `uniform sampler2D tex;uniform vec2 mouse,res;uniform float amt,t,ir;varying vec2 v;
    vec2 cover(vec2 u){float cr=res.x/res.y;vec2 s=cr>ir?vec2(1.,ir/cr):vec2(cr/ir,1.);return (u-.5)*s+.5;}
    void main(){vec2 u=v;vec2 d=u-mouse;d.x*=res.x/res.y;float l=length(d);float w=sin(l*38.-t*6.)*.012*amt*exp(-l*4.);vec2 o=normalize(d+.0001)*w;
    vec2 cu=cover(u+o);float s=.008*amt*exp(-l*3.);float r=texture2D(tex,cover(u+o+vec2(s,0.))).r,g=texture2D(tex,cu).g,b=texture2D(tex,cover(u+o-vec2(s,0.))).b;gl_FragColor=vec4(r,g,b,1.);}` })));
  sizer(r, null, fig, (w, h) => U.res.value.set(w, h)); let tgt = 0, mt = new THREE.Vector2(.5, .5), on = true;
  fig.addEventListener('pointermove', e => { const b = fig.getBoundingClientRect(); mt.set((e.clientX - b.left) / b.width, 1 - (e.clientY - b.top) / b.height); tgt = 1 });
  fig.addEventListener('pointerleave', () => tgt = 0); visible(fig, v => on = v);
  r.setAnimationLoop(n => { if (!on) return; U.t.value = n / 1000; U.mouse.value.lerp(mt, .12); U.amt.value += ((RM ? 0 : tgt) - U.amt.value) * .06; r.render(scene, cam) });
}

/* MO-12 KNURL ORBIT · a knurled dial (Tarka hardware) spins a product on a turntable */
export function orbit(canvas, dial, o = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace; r.shadowMap.enabled = true;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, .1, 50); cam.position.set(0, 1.7, 7.4); cam.lookAt(0, .7, 0);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x333333, 1.2)); const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 4); key.castShadow = true; scene.add(key);
  const rim = new THREE.DirectionalLight(0xff5a1f, 1.6); rim.position.set(-4, 2, -3); scene.add(rim);
  const table = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, .08, 96), new THREE.MeshStandardMaterial({ color: 0x1a1a1c, roughness: .4, metalness: .6 })); table.receiveShadow = true; scene.add(table);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1.6, .012, 8, 160), new THREE.MeshBasicMaterial({ color: 0xff5a1f })); ring.rotation.x = Math.PI / 2; ring.position.y = .04; scene.add(ring);
  const prod = new THREE.Group(); prod.position.y = .04; scene.add(prod);
  /* default product: a faceted joint node with stubs (Node Lab in miniature) */
  const node = new THREE.Mesh(new THREE.IcosahedronGeometry(.42, 1), new THREE.MeshStandardMaterial({ color: 0xFF5A1F, roughness: .35, metalness: .2, flatShading: true })); node.position.y = .9; node.castShadow = true; prod.add(node);
  const tm = new THREE.MeshStandardMaterial({ color: 0xE8E1D3, roughness: .3, metalness: .1 });
  [[0, 1, 0], [.9, -.2, .2], [-.8, -.45, .1], [.1, -.6, -.8]].forEach(d => { const v = new THREE.Vector3(...d).normalize(), L = .9, c = new THREE.Mesh(new THREE.CylinderGeometry(.11, .11, L, 32), tm); c.position.copy(v.clone().multiplyScalar(L / 2 + .25)).add(node.position); c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v); c.castShadow = true; prod.add(c) });
  sizer(r, cam, canvas);
  /* dial */
  dial.classList.add('tm-knurl'); dial.innerHTML = '<span class="kn-face"></span><span class="kn-mark"></span><b class="kn-read">000°</b>'; dial.setAttribute('role', 'slider'); dial.setAttribute('aria-label', 'Rotate the product'); dial.setAttribute('aria-valuemin', 0); dial.setAttribute('aria-valuemax', 359); dial.tabIndex = 0;
  const face = dial.querySelector('.kn-face'), read = dial.querySelector('.kn-read'); let ang = 0, tgt = 0, drag = null, vel = 0, on = true;
  const setA = a => { tgt = a; }; const norm = a => ((a % 360) + 360) % 360;
  dial.addEventListener('pointerdown', e => { const b = dial.getBoundingClientRect(); drag = { cx: b.left + b.width / 2, cy: b.top + b.height / 2, a0: Math.atan2(e.clientY - b.top - b.height / 2, e.clientX - b.left - b.width / 2), t0: tgt }; dial.setPointerCapture(e.pointerId) });
  dial.addEventListener('pointermove', e => { if (!drag) return; const a = Math.atan2(e.clientY - drag.cy, e.clientX - drag.cx); let d = (a - drag.a0) * 180 / Math.PI; if (d > 180) d -= 360; if (d < -180) d += 360; const nt = drag.t0 + d; vel = nt - tgt; tgt = nt; drag.a0 = a; drag.t0 = tgt });
  dial.addEventListener('pointerup', () => drag = null); dial.addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { tgt += 15; e.preventDefault() } if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { tgt -= 15; e.preventDefault() } });
  visible(canvas, v => on = v);
  r.setAnimationLoop(n => { if (!on) return; if (!drag && Math.abs(vel) > .05) { tgt += vel; vel *= .94 } if (!drag && !RM && o.idle !== false && Math.abs(vel) < .05) tgt += .08;
    ang += (tgt - ang) * .14; prod.rotation.y = ang * Math.PI / 180; face.style.transform = `rotate(${ang}deg)`; const a = Math.round(norm(ang)); read.textContent = String(a).padStart(3, '0') + '°'; dial.setAttribute('aria-valuenow', a);
    if (!RM) node.rotation.x = Math.sin(n / 1600) * .2; r.render(scene, cam) });
  return { product: prod, setAngle: setA };
}
