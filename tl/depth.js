/* TIGRE DEPTH v1 — the dimensional half of the Tigre layer (loaded by /tl/layer.js).
   Adds depth, not decoration:
     1. page-to-page morphs: the bar stays put, the new page rises over the old one, and a card's
        image flies into the next page's hero (cross-document View Transitions)
     2. masked heading rise (a curtain lifts off each big heading — text nodes are never split,
        so the ES/EN dictionaries keep working)
     3. scroll-driven depth on cover images (compositor-only, CSS scroll timelines)
     4. 3D tilt + specular glare on media cards, magnetic primary buttons (fine pointers only)
     5. a light that follows the pointer across dark bands ([data-td-spot])
   Every piece is additive, skips [data-tl-off] / [data-td-off], and settles instantly under
   prefers-reduced-motion. No dependencies. */
(function () {
  if (window.__tigreDepth) return; window.__tigreDepth = 1;
  var d = document, de = d.documentElement, W = window;
  var RM = W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var FINE = W.matchMedia('(hover:hover) and (pointer:fine)').matches;
  var EASE = 'cubic-bezier(.16,1,.3,1)';

  var css = [
    /* 2 · masked heading rise (replaces the plain fade for h2 only) */
    'h2.td-mask.tl-rv{opacity:1;transform:translate3d(0,.4em,0);-webkit-mask-image:linear-gradient(to bottom,transparent 44%,#000 56%);mask-image:linear-gradient(to bottom,transparent 44%,#000 56%);-webkit-mask-size:100% 220%;mask-size:100% 220%;-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:0 0;mask-position:0 0;transition:mask-position 1.1s ' + EASE + ',-webkit-mask-position 1.1s ' + EASE + ',transform 1.05s ' + EASE + ';transition-delay:var(--tl-d,0s)}',
    'h2.td-mask.tl-rv.tl-in{transform:none;-webkit-mask-position:0 100%;mask-position:0 100%}',
    'h2.td-mask.td-done{-webkit-mask-image:none;mask-image:none}',
    /* 3 · scroll-driven depth on cover images */
    '@supports (animation-timeline:view()){',
    ' .td-sd{animation:td-sd linear both;animation-timeline:view();animation-range:cover 0% cover 100%}',
    ' @keyframes td-sd{from{scale:1.08;translate:0 -3.2%}to{scale:1.08;translate:0 3.2%}}',
    '}',
    /* 4 · tilt + glare, magnetic */
    '.td-tilt{transform-style:preserve-3d;will-change:rotate;transition:rotate .6s ' + EASE + ',scale .6s ' + EASE + '}',
    '.td-tilt.td-on{transition:rotate .12s linear,scale .4s ' + EASE + ';scale:1.015}',
    '.td-glare{position:absolute;inset:0;pointer-events:none;border-radius:inherit;z-index:3;opacity:0;transition:opacity .45s;mix-blend-mode:soft-light;background:radial-gradient(circle at var(--td-gx,50%) var(--td-gy,50%),rgba(255,255,255,.55),rgba(255,255,255,0) 52%)}',
    '.td-on>.td-glare{opacity:1}',
    '.td-mag{transition:translate .5s ' + EASE + '}',
    '.td-mag.td-on{transition:translate .15s linear}',
    /* 5 · pointer light on dark bands */
    '.td-spot{position:absolute;inset:0;pointer-events:none;z-index:0;opacity:0;transition:opacity .6s;mix-blend-mode:screen;background:radial-gradient(560px circle at var(--td-sx,50%) var(--td-sy,50%),color-mix(in oklab,var(--c,var(--tl-acc,#ff3d00)) 16%,transparent),transparent 70%)}',
    '[data-td-spot]:hover>.td-spot{opacity:1}',
    '@media (prefers-reduced-motion:reduce){h2.td-mask.tl-rv{-webkit-mask-image:none!important;mask-image:none!important;transform:none!important;transition:none!important}.td-sd{animation:none!important}.td-tilt,.td-mag{rotate:none!important;translate:none!important;scale:none!important}.td-glare,.td-spot{display:none}}'
  ].join('\n');
  var st = d.createElement('style'); st.id = 'tigre-depth'; st.textContent = css; d.head.appendChild(st);

  var off = function (el) { return el.closest('[data-tl-off],[data-td-off],dialog,[aria-hidden=true]'); };

  function go() {
    /* ---------- 2 · masked headings ---------- */
    // off (2026-12-16): Henry saw the heading curtain as flicker; headings keep layer.js's plain fade
    if (0) d.querySelectorAll('h2.tl-rv:not(.tl-in)').forEach(function (h) { if (parseFloat(getComputedStyle(h).fontSize) >= 28) { h.classList.add('td-mask'); h.addEventListener('transitionend', function f(e) { if (/mask-position/.test(e.propertyName) && h.classList.contains('tl-in')) { h.classList.add('td-done'); h.removeEventListener('transitionend', f); } }); } });

    /* ---------- 3 · scroll-driven cover images ---------- */
    if (!RM && W.CSS && CSS.supports('animation-timeline:view()')) {
      var k = 0;
      d.querySelectorAll('img,video').forEach(function (m) {
        if (k > 40 || off(m) || m.closest('header,nav,footer,a.tl-card,.tl-rail,.tl-ix,.tl-mood,button')) return;
        var s = getComputedStyle(m); if (s.objectFit !== 'cover' || s.animationName !== 'none' || s.position === 'absolute' && m.closest('[class*=hero]')) return;
        var b = m.getBoundingClientRect(); if (b.width < innerWidth * 0.32 || b.height < 220) return;
        var p = m.parentElement, ps = p && getComputedStyle(p); if (!ps || !/hidden|clip/.test(ps.overflow + ps.overflowY)) return;
        m.classList.add('td-sd'); k++;
      });
    }

    if (RM || !FINE) return;

    /* ---------- 4 · tilt + glare on media cards ---------- */
    var tilts = 0;
    d.querySelectorAll('[data-td-tilt], a, button').forEach(function (c) {
      if (tilts > 80 || off(c) || c.closest('header,nav,footer,.tl-rail,.tl-ix')) return;
      if (!c.hasAttribute('data-td-tilt')) {
        if (!c.querySelector('img,video,canvas,svg')) return;
        var b = c.getBoundingClientRect(); if (b.width < 160 || b.width > 760 || b.height < 120) return;
        if (!c.parentElement || !/grid|flex/.test(getComputedStyle(c.parentElement).display)) return;
      }
      var cs = getComputedStyle(c); if (cs.position === 'static') c.style.position = 'relative';
      if (c.parentElement) c.parentElement.style.perspective = c.parentElement.style.perspective || '1100px';
      c.classList.add('td-tilt');
      var g = d.createElement('span'); g.className = 'td-glare'; g.setAttribute('aria-hidden', 'true'); c.appendChild(g);
      var raf = 0, ev = null;
      c.addEventListener('pointerenter', function () { c.classList.add('td-on'); });
      c.addEventListener('pointermove', function (e) {
        ev = e; if (raf) return;
        raf = requestAnimationFrame(function () {
          raf = 0; var r = c.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width - 0.5, y = (ev.clientY - r.top) / r.height - 0.5;
          var m = Math.min(1, Math.hypot(x, y) * 2), max = r.width > 480 ? 5 : 8;
          c.style.rotate = (-y).toFixed(3) + ' ' + x.toFixed(3) + ' 0 ' + (m * max).toFixed(2) + 'deg';
          c.style.setProperty('--td-gx', ((x + 0.5) * 100).toFixed(1) + '%'); c.style.setProperty('--td-gy', ((y + 0.5) * 100).toFixed(1) + '%');
        });
      });
      c.addEventListener('pointerleave', function () { c.classList.remove('td-on'); c.style.rotate = ''; });
      tilts++;
    });

    /* ---------- 4b · magnetic primary buttons ---------- */
    d.querySelectorAll('[data-td-mag], a[class*=btn], a[class*=cta], button[class*=btn], a[class*=go]').forEach(function (b) {
      if (off(b) || b.classList.contains('td-tilt') || b.closest('header,nav,.tl-rail,.tl-ix')) return;
      var r0 = b.getBoundingClientRect(); if (r0.width > 360 || r0.height > 90) return;
      b.classList.add('td-mag');
      b.addEventListener('pointermove', function (e) {
        var r = b.getBoundingClientRect(); b.classList.add('td-on');
        b.style.translate = ((e.clientX - r.left - r.width / 2) * 0.22).toFixed(1) + 'px ' + ((e.clientY - r.top - r.height / 2) * 0.3).toFixed(1) + 'px';
      });
      b.addEventListener('pointerleave', function () { b.classList.remove('td-on'); b.style.translate = ''; });
    });

    /* ---------- 5 · pointer light ---------- */
    d.querySelectorAll('[data-td-spot]').forEach(function (s) {
      if (getComputedStyle(s).position === 'static') s.style.position = 'relative';
      var l = d.createElement('div'); l.className = 'td-spot'; l.setAttribute('aria-hidden', 'true'); s.insertBefore(l, s.firstChild);
      var raf = 0, ev;
      s.addEventListener('pointermove', function (e) {
        ev = e; if (raf) return;
        raf = requestAnimationFrame(function () { raf = 0; var r = s.getBoundingClientRect(); l.style.setProperty('--td-sx', (ev.clientX - r.left) + 'px'); l.style.setProperty('--td-sy', (ev.clientY - r.top) + 'px'); });
      });
    });
  }
  // run after the layer has armed its reveals
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { setTimeout(go, 30); }); else setTimeout(go, 30);
})();
