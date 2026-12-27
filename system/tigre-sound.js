/* TIGRE SOUND v1 · the studio's sound layer.
   Everything is synthesised live with Web Audio: no recordings, no samples, nothing downloaded.
   Off by default. A small "SOUND" switch mounts next to the page's theme switch (or bottom-left if there is none);
   the choice is remembered. Browsers only allow audio after a click or key press, so a remembered "on" waits for one.

   Score:
   · FIELD BED   a low A drone (two detuned saws, a fifth, a sub) through a breathing low-pass, plus a band of air.
                 Ink mode sits darker and lower, Paper mode opens up. Scrolling opens the filter like a camera push.
   · BELLS       now and then one FM bell from A major pentatonic, far away in a long generated room.
   · DETENTS     hover over anything clickable: a tiny knurled tick. Press: a short clack and a pitched blip.
   · PASSES      a soft whoosh the first time each section title comes into view.
   · SWITCHES    power-up riser when sound turns on, a thunk and a filter sweep when the theme flips.
   Respects prefers-reduced-motion (no whooshes, still meters). Fades out when the tab is hidden. */
(function () {
  if (window.TigreSound) return;
  var d = document, de = d.documentElement, W = window;
  var A = W.AudioContext || W.webkitAudioContext; if (!A) return;
  var RM = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var KEY = 'tigre-sound';
  var want = false; try { want = localStorage.getItem(KEY) === '1'; } catch (e) {}
  var ac = null, live = false, nodes = {}, bellT = 0, lastTick = 0, lastEl = null, lastWhoosh = 0, btn = null, bars = [];
  var PENTA = [440, 493.88, 554.37, 659.25, 739.99, 880, 987.77, 1108.73, 1318.51];

  function dark() { return de.classList.contains('is-dark') || de.getAttribute('data-theme') === 'dark'; }
  function now() { return ac.currentTime; }
  function noiseBuf(sec) { var n = ac.sampleRate * sec, b = ac.createBuffer(1, n, ac.sampleRate), c = b.getChannelData(0); for (var i = 0; i < n; i++) c[i] = Math.random() * 2 - 1; return b; }
  function room(sec) { var n = ac.sampleRate * sec, b = ac.createBuffer(2, n, ac.sampleRate);
    for (var ch = 0; ch < 2; ch++) { var c = b.getChannelData(ch); for (var i = 0; i < n; i++) c[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.6); } return b; }
  function env(g, t, a, peak, rel) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + rel); }
  function pan(v) { if (ac.createStereoPanner) { var p = ac.createStereoPanner(); p.pan.value = v; return p; } return ac.createGain(); }

  function build() {
    ac = new A();
    var N = nodes;
    N.master = ac.createGain(); N.master.gain.value = 0.0001;
    N.comp = ac.createDynamicsCompressor(); N.comp.threshold.value = -20; N.comp.ratio.value = 3;
    N.an = ac.createAnalyser(); N.an.fftSize = 64;
    N.master.connect(N.comp); N.comp.connect(N.an); N.an.connect(ac.destination);
    N.verb = ac.createConvolver(); N.verb.buffer = room(3.2); N.verbG = ac.createGain(); N.verbG.gain.value = 0.55; N.verb.connect(N.verbG); N.verbG.connect(N.master);
    N.noise = noiseBuf(2);
    /* field bed */
    N.lp = ac.createBiquadFilter(); N.lp.type = 'lowpass'; N.lp.Q.value = 0.9; N.lp.frequency.value = dark() ? 230 : 420;
    N.bed = ac.createGain(); N.bed.gain.value = 0.0001; N.lp.connect(N.bed); N.bed.connect(N.master);
    [[55, 'sawtooth', 0.32, -0.3], [55.33, 'sawtooth', 0.32, 0.3], [82.41, 'triangle', 0.45, 0], [27.5, 'sine', 0.9, 0], [110.2, 'sawtooth', 0.08, 0.5]].forEach(function (o) {
      var s = ac.createOscillator(), g = ac.createGain(), p = pan(o[3]); s.type = o[1]; s.frequency.value = o[0]; g.gain.value = o[2]; s.connect(g); g.connect(p); p.connect(N.lp); s.start(); });
    var lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = 0.06; lg.gain.value = 70; lfo.connect(lg); lg.connect(N.lp.frequency); lfo.start();
    /* air */
    var air = ac.createBufferSource(); air.buffer = N.noise; air.loop = true;
    N.bp = ac.createBiquadFilter(); N.bp.type = 'bandpass'; N.bp.frequency.value = 1600; N.bp.Q.value = 0.5;
    N.air = ac.createGain(); N.air.gain.value = 0.012; var ap = pan(0);
    air.connect(N.bp); N.bp.connect(N.air); N.air.connect(ap); ap.connect(N.master); air.start();
    if (ap.pan) { var al = ac.createOscillator(), alg = ac.createGain(); al.frequency.value = 0.035; alg.gain.value = 0.6; al.connect(alg); alg.connect(ap.pan); al.start(); }
    N.an.data = new Uint8Array(N.an.frequencyBinCount);
  }

  /* ---- one-shots ---- */
  function bell(f, lvl, t) { t = t || now(); var c = ac.createOscillator(), m = ac.createOscillator(), mg = ac.createGain(), g = ac.createGain(), p = pan(Math.random() * 1.2 - 0.6);
    c.frequency.value = f; m.frequency.value = f * 3.5; mg.gain.setValueAtTime(f * 2.2, t); mg.gain.exponentialRampToValueAtTime(1, t + 2.4);
    m.connect(mg); mg.connect(c.frequency); c.connect(g); g.connect(p); p.connect(nodes.verb); p.connect(nodes.master);
    env(g, t, 0.004, lvl, 3.2); c.start(t); m.start(t); c.stop(t + 3.4); m.stop(t + 3.4); }
  function hiss(t, dur, f0, f1, lvl, q, dest) { var s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(), p = pan(Math.random() * 0.8 - 0.4);
    s.buffer = nodes.noise; f.type = 'bandpass'; f.Q.value = q || 1; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
    s.connect(f); f.connect(g); g.connect(p); p.connect(dest || nodes.master); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(lvl, t + dur * 0.55); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.start(t, Math.random()); s.stop(t + dur + 0.05); return g; }
  function thump(t, f0, f1, lvl, dur) { var o = ac.createOscillator(), g = ac.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    o.connect(g); g.connect(nodes.master); env(g, t, 0.003, lvl, dur); o.start(t); o.stop(t + dur + 0.05); }
  function tick() { if (!live) return; var t = now(); if (t - lastTick < 0.045) return; lastTick = t;
    var s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = nodes.noise; f.type = 'highpass'; f.frequency.value = 2600 + Math.random() * 1400;
    s.connect(f); f.connect(g); g.connect(nodes.master); env(g, t, 0.001, 0.05, 0.018); s.start(t, Math.random() * 1.5); s.stop(t + 0.04); }
  function clack() { if (!live) return; var t = now(); thump(t, 190, 55, 0.18, 0.09); hiss(t, 0.03, 4000, 1500, 0.05, 0.8);
    var o = ac.createOscillator(), g = ac.createGain(); o.type = 'triangle'; o.frequency.value = PENTA[(Math.random() * 6) | 0];
    o.connect(g); g.connect(nodes.master); g.connect(nodes.verb); env(g, t + 0.01, 0.004, 0.035, 0.25); o.start(t); o.stop(t + 0.35); }
  function whoosh() { if (!live || RM) return; var t = now(); if (t - lastWhoosh < 1.4) return; lastWhoosh = t; hiss(t, 0.9, 260, 2600, 0.03, 1.4, nodes.verb); hiss(t, 0.9, 260, 2600, 0.02, 1.4); }
  function powerUp() { var t = now(); hiss(t, 1.3, 180, 5200, 0.05, 1.2, nodes.verb); hiss(t, 1.3, 180, 5200, 0.03, 1.2);
    thump(t + 1.25, 120, 38, 0.5, 0.5); bell(440, 0.06, t + 1.27); bell(659.25, 0.04, t + 1.33); bell(880, 0.03, t + 1.41); }
  function themeFlip() { if (!live) return; var t = now(), dk = dark(); thump(t, dk ? 90 : 140, dk ? 40 : 70, 0.3, 0.25);
    var f = nodes.lp.frequency; f.cancelScheduledValues(t); f.setValueAtTime(f.value, t); f.exponentialRampToValueAtTime(dk ? 900 : 1400, t + 0.12); f.exponentialRampToValueAtTime(dk ? 230 : 420, t + 1.4);
    hiss(t, 0.5, dk ? 3000 : 400, dk ? 400 : 3000, 0.03, 1.2, nodes.verb); }

  /* ---- scroll push + bells + meter ---- */
  var lastY = W.scrollY, vel = 0;
  W.addEventListener('scroll', function () { var y = W.scrollY; vel = Math.min(1, vel + Math.abs(y - lastY) / 900); lastY = y; }, { passive: true });
  function frame() {
    if (live) { var t = now(), base = dark() ? 230 : 420;
      nodes.lp.frequency.setTargetAtTime(base + vel * 900, t, 0.25); nodes.air.gain.setTargetAtTime(0.012 + vel * 0.03, t, 0.3); vel *= 0.94;
      if (t > bellT) { if (bellT) bell(PENTA[3 + ((Math.random() * 6) | 0)], 0.018 + Math.random() * 0.012); bellT = t + 8 + Math.random() * 10; }
      if (bars.length && !RM) { nodes.an.getByteFrequencyData(nodes.an.data); for (var i = 0; i < bars.length; i++) { var v = nodes.an.data[1 + i * 3] / 255; bars[i].style.transform = 'scaleY(' + (0.2 + v * 0.8).toFixed(2) + ')'; } } }
    requestAnimationFrame(frame);
  }

  /* ---- on / off ---- */
  function start() { if (!ac) build(); var go = function () { live = true; var t = now(); nodes.master.gain.cancelScheduledValues(t); nodes.master.gain.setValueAtTime(Math.max(0.0001, nodes.master.gain.value), t); nodes.master.gain.exponentialRampToValueAtTime(1, t + 0.08); nodes.bed.gain.cancelScheduledValues(t); nodes.bed.gain.setValueAtTime(0.0001, t); nodes.bed.gain.setValueAtTime(0.0001, t + 1.1); nodes.bed.gain.exponentialRampToValueAtTime(0.1, t + 3.6); powerUp(); bellT = t + 6; };
    if (ac.state === 'suspended') ac.resume().then(go); else go(); }
  function stop() { if (!ac || !live) return; live = false; var t = now(); hiss(t, 0.5, 3000, 200, 0.03, 1.2);
    nodes.master.gain.cancelScheduledValues(t); nodes.master.gain.setValueAtTime(Math.max(0.0001, nodes.master.gain.value), t); nodes.master.gain.exponentialRampToValueAtTime(0.0001, t + 0.7);
    setTimeout(function () { if (!live && ac) ac.suspend(); }, 800); bars.forEach(function (b) { b.style.transform = ''; }); }
  function set(on) { want = on; try { localStorage.setItem(KEY, on ? '1' : '0'); } catch (e) {} paint(); if (on) start(); else stop(); }
  function paint() { if (!btn) return; btn.setAttribute('aria-pressed', want ? 'true' : 'false'); btn.setAttribute('aria-label', want ? 'Sound on. Turn sound off' : 'Sound off. Turn sound on'); btn.classList.toggle('on', want); }

  /* a remembered "on" waits for the first gesture */
  function firstGesture(e) { if (want && !live && !(btn && btn.contains(e.target))) start(); }
  d.addEventListener('pointerdown', firstGesture, true); d.addEventListener('keydown', firstGesture, true);
  d.addEventListener('visibilitychange', function () { if (!ac || !live) return; var t = now(); nodes.master.gain.setTargetAtTime(d.hidden ? 0.0001 : 1, t, 0.3); });

  var CLICKABLE = 'a[href],button,[role=button],[role=tab],summary,input[type=range],label[for]';
  d.addEventListener('pointerover', function (e) { if (!live || e.pointerType === 'touch') return; var el = e.target.closest && e.target.closest(CLICKABLE); if (el && el !== lastEl) { lastEl = el; if (el !== btn) tick(); } else if (!el) lastEl = null; }, true);
  d.addEventListener('pointerdown', function (e) { if (!live) return; var el = e.target.closest && e.target.closest(CLICKABLE); if (el && el !== btn) clack(); }, true);
  var wasDark = dark(); new MutationObserver(function () { var k = dark(); if (k !== wasDark) { wasDark = k; themeFlip(); } }).observe(de, { attributes: true, attributeFilter: ['class', 'data-theme'] });
  if ('IntersectionObserver' in W) { var seen = new WeakSet(), io = new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting && !seen.has(en.target)) { seen.add(en.target); whoosh(); } }); }, { threshold: 0.6 });
    var watch = function () { d.querySelectorAll('main h2, section h2').forEach(function (h) { if (!h.__tsw) { h.__tsw = 1; io.observe(h); } }); };
    watch(); new MutationObserver(function () { clearTimeout(watch.t); watch.t = setTimeout(watch, 300); }).observe(d.body || de, { childList: true, subtree: true }); }

  /* ---- the switch ---- */
  var css = '.tsnd{display:inline-flex;align-items:center;gap:8px;height:34px;min-width:44px;padding:0 12px;flex:none;border:1px solid color-mix(in srgb,currentColor 55%,transparent);border-radius:17px;background:transparent;color:inherit;cursor:pointer;font:700 11px/1 var(--mono,"JetBrains Mono",ui-monospace,Menlo,monospace);letter-spacing:.12em;text-transform:uppercase;transition:border-color .25s}'
    + '.tsnd:hover,.tsnd:focus-visible{border-color:#FF5A1F}.tsnd:focus-visible{outline:2px solid #FF5A1F;outline-offset:2px}'
    + '.tsnd .tsb{display:inline-flex;align-items:flex-end;gap:2px;height:14px}.tsnd .tsb i{display:block;width:2px;height:14px;background:currentColor;opacity:.85;transform:scaleY(var(--h,.4));transform-origin:50% 100%;transition:transform .12s linear,background .25s,opacity .25s}'
    + '.tsnd .tsb i:nth-child(1),.tsnd .tsb i:nth-child(5){--h:.35}.tsnd .tsb i:nth-child(2),.tsnd .tsb i:nth-child(4){--h:.65}.tsnd .tsb i:nth-child(3){--h:1}.tsnd.on .tsb i{background:#FF5A1F;opacity:1;transform:scaleY(.4)}.tsnd .tsl::after{content:" OFF";opacity:.55}.tsnd.on .tsl::after{content:" ON";color:#FF5A1F;opacity:1}'
    + '.tsnd.tsfix{position:fixed;left:16px;bottom:16px;z-index:60;background:#0B0B0C;color:#F2EEE6;border-color:rgba(242,238,230,.35)}'
    + '@media(min-width:621px) and (max-width:1240px){.tsnd:not(.tsfix){padding:0 12px}.tsnd:not(.tsfix) .tsl{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}'
    + '@media(max-width:620px){.tsnd{padding:0 10px;gap:6px}.tsnd .tsl{font-size:0}.tsnd .tsl::before{content:"SND";font-size:10px;letter-spacing:.1em}.tsnd .tsl::after{content:none!important}.tsnd.on .tsl::before{color:#FF5A1F}}@media(prefers-reduced-motion:reduce){.tsnd .tsb i{transition:none}}';
  function mount() {
    if (btn) return; var st = d.createElement('style'); st.id = 'tsnd-css'; st.textContent = css; d.head.appendChild(st);
    btn = d.createElement('button'); btn.type = 'button'; btn.className = 'tsnd'; btn.title = 'Sound design, synthesised live in your browser';
    btn.innerHTML = '<span class="tsb" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span class="tsl">Sound</span>';
    bars = [].slice.call(btn.querySelectorAll('i'));
    var anchor = d.querySelector('header #theme, header .knurl, .v3-tog, header [aria-label*="mode" i]');
    if (anchor && anchor.parentNode) { anchor.parentNode.insertBefore(btn, anchor); btn.style.marginRight = innerWidth < 621 ? '6px' : '10px'; }
    else { btn.classList.add('tsfix'); d.body.appendChild(btn); }
    btn.addEventListener('click', function () { set(!want); });
    paint(); requestAnimationFrame(frame);
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', mount); else mount();
  W.TigreSound = { _n: nodes, on: function () { set(true); }, off: function () { set(false); }, get live() { return live; } };
})();
