/* TIGRE MOTION v1.1 · DOM motion components for the Tigre System.
   Drop-in: add the data attribute, call TigreMotion.init() (auto-runs on DOMContentLoaded).
   Every component respects prefers-reduced-motion and settles to its final state instantly. */
(function (W, D) {
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE = matchMedia('(hover:hover) and (pointer:fine)').matches;
  const EASE = { out: t => 1 - Math.pow(1 - t, 4), expo: t => t === 1 ? 1 : 1 - Math.pow(2, -10 * t), inOut: t => t < .5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2 };
  const tween = (dur, fn, ease = EASE.out) => new Promise(res => { if (RM) { fn(1); return res() } const t0 = performance.now(); const st = n => { const k = Math.min(1, (n - t0) / dur); fn(ease(k)); k < 1 ? requestAnimationFrame(st) : res() }; requestAnimationFrame(st) });
  const onView = (el, cb, th = .25) => { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); cb(e.target) } }), { threshold: th }); io.observe(el) };
  const css = `
  [data-split] .tm-w{display:inline-block;overflow:hidden;vertical-align:top;padding:.1em .02em .14em;margin:-.1em -.02em -.14em}
  [data-split] .tm-c{display:inline-block;transform:translateY(105%) rotate(6deg);transform-origin:0 100%;transition:transform var(--tm-dur,900ms) cubic-bezier(.16,1,.3,1);transition-delay:calc(var(--i) * var(--tm-stagger,28ms))}
  [data-split].tm-in .tm-c{transform:none}
  [data-odo]{display:inline-flex;font-variant-numeric:tabular-nums}
  [data-odo] .tm-d{display:inline-block;height:1em;overflow:hidden;line-height:1}
  [data-odo] .tm-d i{display:block;font-style:normal;transition:transform 1.4s cubic-bezier(.16,1,.3,1);transition-delay:calc(var(--i) * 70ms)}
  [data-tape]{overflow:hidden;white-space:nowrap}
  [data-tape] .tm-track{display:inline-flex;will-change:transform}
  [data-wipe]{position:relative;overflow:hidden}
  [data-wipe] .tm-bars{position:absolute;inset:0;display:grid;grid-template-columns:repeat(var(--n,9),1fr);pointer-events:none;z-index:2}
  [data-wipe] .tm-bars i{transform-origin:top;transition:transform .9s cubic-bezier(.76,0,.24,1);transition-delay:calc(var(--i) * 55ms)}
  [data-wipe].tm-in .tm-bars i{transform:scaleY(0)}
  [data-wipe] img{transform:scale(1.18);transition:transform 1.6s cubic-bezier(.16,1,.3,1) .2s}
  [data-wipe].tm-in img{transform:none}
  [data-tilt]{transform-style:preserve-3d;transition:transform .5s cubic-bezier(.16,1,.3,1);will-change:transform;position:relative}
  [data-tilt] .tm-glare{position:absolute;inset:0;pointer-events:none;background:radial-gradient(circle at var(--gx,50%) var(--gy,50%),rgba(255,255,255,.35),transparent 55%);opacity:0;transition:opacity .4s;mix-blend-mode:soft-light;border-radius:inherit}
  [data-tilt]:hover .tm-glare{opacity:1}
  [data-magnet]{transition:transform .5s cubic-bezier(.16,1,.3,1);will-change:transform}
  .tm-cursor{position:fixed;left:0;top:0;z-index:9999;pointer-events:none;mix-blend-mode:difference;color:#fff}
  .tm-cursor{opacity:0;transition:opacity .3s}.tm-cursor.on{opacity:1}.tm-cursor .x,.tm-cursor .y,.tm-cursor .rd{transition:opacity .4s}.tm-cursor.idle .x,.tm-cursor.idle .y,.tm-cursor.idle .rd{opacity:0!important}
  .tm-cursor .x,.tm-cursor .y{position:fixed;background:#fff;opacity:.35}
  .tm-cursor .x{left:0;right:0;height:1px}.tm-cursor .y{top:0;bottom:0;width:1px}
  .tm-cursor .ring{position:fixed;width:28px;height:28px;margin:-14px 0 0 -14px;border:1.5px solid #fff;transition:width .3s,height .3s,margin .3s,border-radius .3s}
  .tm-cursor.on-link .ring{width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%}
  .tm-cursor .rd{position:fixed;font:700 10px/1.2 "JetBrains Mono",monospace;letter-spacing:.08em;white-space:nowrap}
  @media (prefers-reduced-motion:reduce){[data-split] .tm-c,[data-odo] .tm-d i,[data-wipe] .tm-bars i,[data-wipe] img{transition:none!important}}`;

  /* MO-01 SPLIT REVEAL · <h1 data-split> */
  function split(el) {
    if (el.dataset.tmDone) return; el.dataset.tmDone = 1; el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim()); let i = 0;
    const walk = node => { [...node.childNodes].forEach(n => {
      if (n.nodeType === 3) { const frag = D.createDocumentFragment(); n.textContent.split(/(\s+)/).forEach(w => { if (!w) return; if (/^\s+$/.test(w)) { frag.appendChild(D.createTextNode(' ')); return }
          const ws = D.createElement('span'); ws.className = 'tm-w'; ws.setAttribute('aria-hidden', 'true'); [...w].forEach(ch => { const c = D.createElement('span'); c.className = 'tm-c'; c.textContent = ch; c.style.setProperty('--i', i++); ws.appendChild(c) }); frag.appendChild(ws) });
        n.replaceWith(frag) }
      else if (n.nodeType === 1 && n.tagName !== 'BR' && !n.matches('svg,img,canvas')) { n.setAttribute('aria-hidden', 'true'); walk(n) } }) };
    walk(el);
    if (RM) { el.classList.add('tm-in'); return } onView(el, e => requestAnimationFrame(() => e.classList.add('tm-in')), .1);
  }
  /* MO-02 SCRAMBLE · <span data-scramble> decodes on view and on hover */
  const GLY = '!<>-_\\/[]{}=+*^?#0123456789ABCDEF';
  function scramble(el) {
    if (el.dataset.tmS) return; el.dataset.tmS = 1;
    const fin = el.dataset.tmText || (el.dataset.tmText = el.textContent); let run = 0;
    const go = () => { if (RM) { el.textContent = fin; return } const id = ++run, t0 = performance.now(), dur = +(el.dataset.scramble || 700);
      const st = n => { if (id !== run) return; const k = Math.min(1, (n - t0) / dur); el.textContent = [...fin].map((c, i) => c === ' ' ? ' ' : (i / fin.length < k ? c : GLY[(Math.random() * GLY.length) | 0])).join(''); if (k < 1) requestAnimationFrame(st) }; requestAnimationFrame(st) };
    onView(el, go); el.addEventListener('mouseenter', go); el.tmPlay = go;
  }
  /* MO-03 ODOMETER · <b data-odo="2134"> rolls each digit like a mechanical counter */
  function odo(el) {
    if (el.dataset.tmO) return; el.dataset.tmO = 1;
    const to = String(el.dataset.odo); el.setAttribute('aria-label', to); if (!el.getAttribute('role')) el.setAttribute('role', 'img'); el.textContent = '';
    const cols = [...to].map((ch, i) => { const d = D.createElement('span'); d.className = 'tm-d'; d.setAttribute('aria-hidden', 'true'); const s = D.createElement('i'); s.style.setProperty('--i', i);
      if (/\d/.test(ch)) { s.innerHTML = Array.from({ length: 20 }, (_, k) => k % 10).join('<br>'); s.dataset.t = 10 + +ch } else { s.textContent = ch; s.dataset.t = 0 } d.appendChild(s); el.appendChild(d); return s });
    const play = () => { cols.forEach(s => { s.style.transition = 'none'; s.style.transform = 'translateY(0)' }); requestAnimationFrame(() => requestAnimationFrame(() => cols.forEach(s => { s.style.transition = ''; s.style.transform = `translateY(-${s.dataset.t}em)` }))) };
    if (RM) { cols.forEach(s => s.style.transform = `translateY(-${s.dataset.t}em)`); return } onView(el, play); el.tmPlay = play;
  }
  /* MO-04 MAGNETIC · <a data-magnet="0.35"> pulls toward the pointer */
  function magnet(el) {
    if (el.dataset.tmM) return; el.dataset.tmM = 1;
    if (!FINE || RM) return; const k = +(el.dataset.magnet || .35);
    el.addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); el.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * k}px,${(e.clientY - r.top - r.height / 2) * k}px)` });
    el.addEventListener('pointerleave', () => el.style.transform = '');
  }
  /* MO-05 VELOCITY TAPE · <div data-tape="60"> marquee that speeds up and skews with scroll velocity */
  const tapes = []; let lastY = scrollY, vel = 0;
  function tape(el) {
    if (el.dataset.tmT) return; el.dataset.tmT = 1;
    const inner = D.createElement('div'); inner.className = 'tm-track'; while (el.firstChild) inner.appendChild(el.firstChild); el.appendChild(inner);
    inner.innerHTML += inner.innerHTML; inner.innerHTML += inner.innerHTML; tapes.push({ el, inner, x: 0, base: +(el.dataset.tape || 60), dir: el.dataset.dir === 'right' ? 1 : -1 });
  }
  function tapeLoop() {
    const y = scrollY; vel += ((y - lastY) - vel) * .12; lastY = y;
    tapes.forEach(t => { const w = t.inner.scrollWidth / 4; if (!RM) t.x += t.dir * (t.base / 60 + Math.abs(vel) * .35); if (t.x < -w) t.x += w; if (t.x > 0) t.x -= w; t.inner.style.transform = `translate3d(${t.x}px,0,0) skewX(${RM ? 0 : Math.max(-12, Math.min(12, -vel * .4))}deg)` });
    requestAnimationFrame(tapeLoop);
  }
  /* MO-06 STRIPE WIPE · <figure data-wipe> Tigre stripe bars lift off the image */
  const STR = ['#58BFE6', '#2D7BEF', '#0138F8', '#81176C', '#E92100', '#FCA000', '#EE4100', '#A30F47', '#1C2FDA'];
  function wipe(el) {
    if (el.dataset.tmW) return; el.dataset.tmW = 1;
    const bars = D.createElement('span'); bars.className = 'tm-bars'; bars.setAttribute('aria-hidden', 'true'); const n = +(el.dataset.wipe || 9); bars.style.setProperty('--n', n);
    for (let i = 0; i < n; i++) { const b = D.createElement('i'); b.style.background = STR[i % STR.length]; b.style.setProperty('--i', i); bars.appendChild(b) } el.appendChild(bars);
    if (RM) { el.classList.add('tm-in'); return } onView(el, e => e.classList.add('tm-in'), .35);
    el.tmPlay = () => { el.classList.remove('tm-in'); void el.offsetWidth; requestAnimationFrame(() => el.classList.add('tm-in')) };
  }
  /* MO-07 TILT · <div data-tilt="10"> perspective tilt with a soft specular glare */
  function tilt(el) {
    if (el.dataset.tmL) return; el.dataset.tmL = 1;
    if (!FINE || RM) return; const max = +(el.dataset.tilt || 10); const g = D.createElement('span'); g.className = 'tm-glare'; el.appendChild(g);
    el.addEventListener('pointermove', e => { const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      el.style.transform = `perspective(900px) rotateX(${(.5 - y) * max}deg) rotateY(${(x - .5) * max}deg) scale(1.02)`; el.style.setProperty('--gx', x * 100 + '%'); el.style.setProperty('--gy', y * 100 + '%') });
    el.addEventListener('pointerleave', () => el.style.transform = '');
  }
  /* MO-08 CROSSHAIR CURSOR · <body data-cursor> technical crosshair with live coordinates */
  function cursor() {
    if (!FINE || RM || D.querySelector('.tm-cursor')) return; const c = D.createElement('div'); c.className = 'tm-cursor'; c.setAttribute('aria-hidden', 'true');
    c.innerHTML = '<i class="x"></i><i class="y"></i><i class="ring"></i><span class="rd"></span>'; D.body.appendChild(c);
    const [x, y, ring, rd] = c.children; let idle, px = innerWidth / 2, py = innerHeight / 2, rx = px, ry = py;
    addEventListener('pointermove', e => { px = e.clientX; py = e.clientY; if (!c.classList.contains('on')) { rx = px; ry = py; c.classList.add('on') } c.classList.remove('idle'); clearTimeout(idle); idle = setTimeout(() => c.classList.add('idle'), 900); c.classList.toggle('on-link', !!e.target.closest('a,button,[data-magnet],input,label')) });
    const loop = () => { rx += (px - rx) * .2; ry += (py - ry) * .2; x.style.top = py + 'px'; y.style.left = px + 'px'; ring.style.left = rx + 'px'; ring.style.top = ry + 'px';
      rd.style.left = px + 14 + 'px'; rd.style.top = py + 14 + 'px'; rd.textContent = `X ${String(Math.round(px)).padStart(4, '0')} · Y ${String(Math.round(py)).padStart(4, '0')}`; requestAnimationFrame(loop) }; loop();
    D.documentElement.addEventListener('pointerleave', () => c.classList.remove('on'));
  }
  /* AUTO MODE · <script src="motion.js" data-auto="full|light"> enhances a page with no markup changes.
     light: cursor, split section heads, decoding eyebrows, magnetic buttons. full: also stripe wipes on figures below the fold.
     Opt out per element with data-no-motion; nothing is applied inside [data-no-motion], svg, nav or the first screen's hero. */
  const SCRIPT = D.currentScript; const AUTO = SCRIPT && SCRIPT.dataset.auto;
  function auto(level) {
    const skip = el => el.closest('[data-no-motion],svg,nav,header,[aria-hidden="true"],.sr,.sr-only,.skip,.visually-hidden');
    if (D.body.dataset.cursor !== 'off') D.body.setAttribute('data-cursor', '');
    D.querySelectorAll('h2').forEach(h => { if (skip(h) || h.dataset.split !== undefined || h.dataset.tmDone) return; const t = h.textContent.trim(); if (!t || t.length > 90) return;
      if (h.querySelector(':scope *:not(br):not(em):not(span):not(b):not(i):not(strong)')) return; if (parseFloat(getComputedStyle(h).fontSize) < 26) return; if (getComputedStyle(h).display === 'none') return; h.setAttribute('data-split', '') });
    D.querySelectorAll('.sh .num,.eyebrow,.sp-eyebrow,[data-eyebrow]').forEach(e => { if (skip(e) || e.children.length || e.textContent.length > 64) return; e.setAttribute('data-scramble', '') });
    D.querySelectorAll('a.cta,a.btn,button.btn,.act,a.mb,.hitb,a.next,a.back').forEach(b => { if (skip(b) || b.closest('.panel,.sheet,form') || b.getBoundingClientRect().width > 520) return; if (!b.hasAttribute('data-magnet')) b.setAttribute('data-magnet', b.matches('a.back,a.next') ? '0.12' : '0.3') });
    let wipes = 0; if (level === 'full') D.querySelectorAll('figure').forEach(f => { if (wipes >= 10 || skip(f) || f.hasAttribute('data-wipe') || f.querySelector('canvas,video,svg,figure')) return; const imgs = f.querySelectorAll(':scope > img'); if (imgs.length !== 1) return;
      const r = f.getBoundingClientRect(), cs = getComputedStyle(f); if (r.width < 320 || r.top < innerHeight * .9 || cs.position !== 'static' || cs.display === 'contents') return; f.setAttribute('data-wipe', '9'); wipes++ });
  }
  function init(root = D) {
    if (!D.getElementById('tm-css')) { const s = D.createElement('style'); s.id = 'tm-css'; s.textContent = css; D.head.appendChild(s) }
    if (AUTO && !W.__tmAutoRan) { W.__tmAutoRan = 1; auto(AUTO) }
    root.querySelectorAll('[data-split]').forEach(split); root.querySelectorAll('[data-scramble]').forEach(scramble); root.querySelectorAll('[data-odo]').forEach(odo);
    root.querySelectorAll('[data-magnet]').forEach(magnet); root.querySelectorAll('[data-tape]').forEach(tape); root.querySelectorAll('[data-wipe]').forEach(wipe); root.querySelectorAll('[data-tilt]').forEach(tilt);
    if (D.body.hasAttribute('data-cursor')) cursor(); if (tapes.length && !W.__tmTape) { W.__tmTape = 1; tapeLoop() }
  }
  W.TigreMotion = { init, tween, EASE, onView, RM };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', () => init()); else init();
})(window, document);
