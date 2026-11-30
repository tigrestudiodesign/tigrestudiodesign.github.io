/* ROBOT PERFORATION · material explorer (Part 02). Data lives in #xpl-data (JSON) so the page works without a build step. */
(function () {
  var root = document.getElementById('xpl'); if (!root) return;
  var data = JSON.parse(document.getElementById('xpl-data').textContent);
  var list = root.querySelector('.xpl-list'), view = root.querySelector('.xpl-view'), img = view.querySelector('img'),
      lens = view.querySelector('.xpl-lens'), card = root.querySelector('.xpl-card');
  var cur = 0, ZL = 2.6;
  data.forEach(function (m, i) {
    var b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'tab'); b.id = 'xpl-t' + i;
    b.setAttribute('aria-controls', 'xpl-panel');
    b.innerHTML = '<span class="n">' + m.n + '</span><span class="dot" style="background:' + m.hex + '"></span><span class="t">' + m.name + '</span>';
    b.addEventListener('click', function () { show(i, true); });
    list.appendChild(b);
  });
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function show(i, focus) {
    cur = (i + data.length) % data.length; var m = data[cur];
    [].forEach.call(list.children, function (b, k) { b.setAttribute('aria-selected', k === cur ? 'true' : 'false'); b.tabIndex = k === cur ? 0 : -1; });
    if (focus) { list.children[cur].focus({ preventScroll: true }); list.children[cur].scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
    view.classList.remove('zoom'); img.style.transformOrigin = '50% 50%';
    img.style.opacity = .35; var nx = new Image(); nx.onload = function () { img.src = m.img; img.alt = m.alt; img.style.opacity = 1; }; nx.src = m.img;
    lens.style.backgroundImage = 'url("' + m.img + '")';
    view.querySelector('.hud-l').textContent = m.n + ' / ' + String(data.length).padStart(2, '0') + ' · ' + m.zone;
    view.querySelector('.hud-r').textContent = m.scale;
    var rows = m.spec.map(function (r) { return '<tr><th scope="row">' + esc(r[0]) + '</th><td>' + (r[0] === 'COLOUR' ? '<span class="sw" style="background:' + m.hex + '"></span>' : '') + esc(r[1]) + '</td></tr>'; }).join('');
    card.innerHTML = '<span class="k">' + m.n + ' · ' + esc(m.zone) + '</span><h3>' + esc(m.name) + '</h3><p class="d">' + esc(m.desc) + '</p>' +
      '<table class="xpl-spec"><tbody>' + rows + '</tbody></table>' +
      '<div class="xpl-on"><img src="' + m.on + '" alt="' + esc(m.onAlt) + '" loading="lazy"><div><span>ON THE ROBOT</span><b>' + esc(m.onLabel) + '</b></div></div>' +
      '<div class="xpl-nav"><button type="button" data-d="-1">← PREV</button><button type="button" data-d="1">NEXT →</button></div>' +
      '<p class="xpl-note">Swatch rendered with the exact shader used on the robot. Hardness values are concept targets.</p>';
    card.querySelectorAll('.xpl-nav button').forEach(function (b) { b.addEventListener('click', function () { show(cur + (+b.dataset.d), false); }); });
  }
  list.addEventListener('keydown', function (e) {
    var k = e.key; if (k === 'ArrowDown' || k === 'ArrowRight') { e.preventDefault(); show(cur + 1, true); }
    else if (k === 'ArrowUp' || k === 'ArrowLeft') { e.preventDefault(); show(cur - 1, true); }
    else if (k === 'Home') { e.preventDefault(); show(0, true); } else if (k === 'End') { e.preventDefault(); show(data.length - 1, true); }
  });
  function pos(e) { var r = view.getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height, r: r }; }
  view.addEventListener('pointermove', function (e) {
    var p = pos(e);
    if (view.classList.contains('zoom')) { img.style.transformOrigin = (p.x * 100) + '% ' + (p.y * 100) + '%'; return; }
    if (e.pointerType !== 'mouse') return;
    var w = p.r.width * ZL, h = p.r.height * ZL;
    lens.style.left = (p.x * p.r.width) + 'px'; lens.style.top = (p.y * p.r.height) + 'px';
    lens.style.backgroundSize = w + 'px ' + h + 'px';
    lens.style.backgroundPosition = (95 - p.x * w) + 'px ' + (95 - p.y * h) + 'px';
  });
  view.addEventListener('click', function (e) {
    var p = pos(e); img.style.transformOrigin = (p.x * 100) + '% ' + (p.y * 100) + '%'; view.classList.toggle('zoom');
  });
  view.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); view.classList.toggle('zoom'); } if (e.key === 'Escape') view.classList.remove('zoom'); });
  view.addEventListener('pointerleave', function () { if (view.classList.contains('zoom')) img.style.transformOrigin = '50% 50%'; });
  show(0, false);
})();
