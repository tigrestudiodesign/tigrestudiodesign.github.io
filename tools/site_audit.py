"""Site-wide audit: crawls every page a visitor can reach and checks each at 1440 and 390 px.
Reports JS errors, failed requests (4xx/5xx on this site), broken images, horizontal overflow, empty links,
dead in-site links (missing files/folders) and hash links that land nowhere.
Visible href="#" links are listed as notes (the System page shows demo navs on purpose); they are not counted as issues.

Usage: python3 tools/site_audit.py [--quick] [--offline]
  (starts its own server on 8791 if none is running; writes /tmp/site_audit.json and prints a summary)
  --offline  abort requests to other sites (CDNs, fonts) at once; use where the sandbox has no internet
  --quick  checks only the start pages: / , full/ and each case-study site, no hash-route crawl

What it crawls (Dec 2026 layout):
  /                 the Tigre Field home; its cases are hash routes #/work/<slug>, sections #/about etc.
  /full/            the hash-routed full portfolio (pages at full/#<id>, top menu in NAV)
  /<folder>/        case-study sites (pantera/, city-shells/, ohm/ ...), found by following links
A hash link is alive when its target renders a page (case or project view) or names an element id that exists there.
Files (PDF, zip, video, css/js, games/*.html) are checked for HTTP 200 only, not crawled."""
import subprocess, time, socket, atexit, os, sys, json, re
import urllib.parse as up, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791
def _up():
    k = socket.socket()
    try: k.connect(('127.0.0.1', PORT)); k.close(); return
    except Exception: pass
    pr = subprocess.Popen(['python3', '-m', 'http.server', str(PORT)], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(pr.kill); time.sleep(1)
_up()
from playwright.sync_api import sync_playwright
B = f'http://localhost:{PORT}/'
QUICK = '--quick' in sys.argv
FILE_EXT = ('.pdf', '.zip', '.mp4', '.webm', '.webp', '.png', '.jpg', '.jpeg', '.svg', '.json', '.txt', '.glb', '.stl',
            '.3dm', '.gh', '.ai', '.dxf', '.csv', '.mp3', '.wav', '.gif', '.gltf', '.usdz', '.step', '.stp', '.obj')

CHECK = r"""async (w)=>{
 document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager');
 const step=800;for(let y=0;y<document.body.scrollHeight;y+=step){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}
 await new Promise(r=>setTimeout(r,1200));scrollTo(0,0);
 const W=document.documentElement.clientWidth;
 const brokenImg=[...document.querySelectorAll('img')].filter(i=>i.complete&&i.naturalWidth===0&&i.getAttribute('src')&&getComputedStyle(i).display!=='none').map(i=>i.getAttribute('src').slice(0,140));
 const over=[];document.querySelectorAll('body *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&r.right>W+1){let p=e.parentElement,clip=false;while(p&&p!==document.body){const o=getComputedStyle(p).overflowX;if(o!=='visible'){clip=true;break}p=p.parentElement}if(!clip&&getComputedStyle(e).position!=='fixed')over.push(e.tagName+'.'+String(e.className.baseVal??e.className).slice(0,40)+'@'+Math.round(r.right))}});
 const sw=document.documentElement.scrollWidth;
 const links=[...document.querySelectorAll('a[href]')].map(a=>({href:a.getAttribute('href'),abs:a.href,text:(a.innerText||a.getAttribute('aria-label')||a.querySelector('img')?.alt||'').replace(/\s+/g,' ').trim().slice(0,80)}));
 const empty=[...document.querySelectorAll('a')].filter(a=>!a.getAttribute('href')||a.getAttribute('href')==='#').filter(a=>!a.getAttribute('role')&&!a.onclick&&a.getClientRects().length&&getComputedStyle(a).visibility!=='hidden').map(a=>a.outerHTML.slice(0,120));
 const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);
 const view=document.getElementById('app')?.dataset.view||(document.body.classList.contains('is-404')?'404':document.body.classList.contains('is-case')?'case':'page');
 return {title:document.title,view,h:document.body.scrollHeight,sw,brokenImg,over:over.slice(0,6),links,empty:empty.slice(0,6),ids}}"""

def key(abs_url):
    """Canonical page key: path + route-like fragment. Hash routes are pages on / (#/...) and /full/ (#id)."""
    pu = up.urlparse(abs_url)
    path = pu.path if pu.path.endswith('/') or pu.path.endswith('.html') else pu.path + '/'
    if path.endswith('/index.html'): path = path[:-10]
    frag = pu.fragment
    if path == '/' and frag.startswith('/'): return B.rstrip('/') + path + '#' + frag
    if path == '/full/' and frag: return B.rstrip('/') + path + '#' + frag
    return B.rstrip('/') + path

def visit(ctx, url, w):
    pg = ctx.new_page(); errs = []; bad = []
    pg.on('pageerror', lambda e: errs.append('JS ' + str(e)[:200]))
    pg.on('console', lambda m: m.type == 'error' and not m.text.startswith('Failed to load resource') and errs.append(m.text[:200]))
    pg.on('response', lambda r: r.status >= 400 and r.url.startswith(B) and not r.url.endswith('/favicon.ico') and bad.append(f'{r.status} {r.url}'))
    pg.on('requestfailed', lambda r: r.url.startswith(B) and not r.url.endswith(('.mp4', '.webm')) and bad.append('FAIL ' + r.url))
    try:
        pg.goto(url, wait_until='load', timeout=45000); pg.wait_for_timeout(900)
        d = pg.evaluate(CHECK, w)
    except Exception as e:
        d = {'crash': str(e)[:200], 'links': [], 'ids': [], 'view': '?'}
    d['errs'] = errs; d['bad'] = sorted(set(bad)); pg.close(); return d

res = {'pages': {}, 'problems': []}
def prob(kind, where, what): res['problems'].append([kind, where, what])

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--autoplay-policy=no-user-gesture-required'])
    ctxs = {w: b.new_context(viewport={'width': w, 'height': 900}) for w in (1440, 390)}
    if '--offline' in sys.argv:   # sandbox with no internet: fail other sites fast instead of waiting on them
        for c in ctxs.values(): c.route(re.compile(r'^https?://(?!localhost)'), lambda r: r.abort())
    queue = [B, B + 'full/']; seen = set(); files = {}; hashlinks = []
    while queue:
        u = queue.pop(0)
        if u in seen: continue
        seen.add(u)
        out = {w: visit(ctxs[w], u, w) for w in (1440, 390)}
        res['pages'][u] = out
        print(len(seen), u.replace(B, '/'), out[1440].get('view'), len(out[1440].get('links', [])), file=sys.stderr)
        for L in out[1440].get('links', []) + out[390].get('links', []):
            x = L['abs']
            if not x.startswith(B):
                if not x.startswith(('http://', 'https://', 'mailto:', 'tel:', 'javascript:', 'blob:', 'data:')): prob('odd link', u, L['href'])
                continue
            pu = up.urlparse(x)
            last = pu.path.rsplit('/', 1)[-1]
            if pu.path.lower().endswith(FILE_EXT) or '/games/' in pu.path or ('.' in last and not last.endswith('.html')):
                files.setdefault(B.rstrip('/') + pu.path, (u, L['text'])); continue
            if pu.fragment: hashlinks.append((u, L['text'], L['href'], x))
            k = key(x)
            if QUICK and '#' in k: continue
            if k not in seen and k not in queue: queue.append(k)
    # hash links: does the target render something, or name an id that exists there?
    for u, text, href, x in hashlinks:
        pu = up.urlparse(x); frag = pu.fragment
        if frag in ('', 'top', 'content', '/'): continue
        tk = key(x)
        d = res['pages'].get(tk, {}).get(1440)
        if d is None: continue   # --quick: route not crawled
        if d.get('view') == '404': prob('hash lands on 404', u, f'{href} "{text}"'); continue
        if '#' in tk and d.get('view') in ('project', 'case'): continue
        if '#' in tk and pu.path in ('/',) : continue          # home sections #/about, #/work, #/contact
        ids = d.get('ids', [])
        if frag in ids or frag.lstrip('/') in ids: continue
        if '#' in tk and d.get('view') == 'home' and pu.path.startswith('/full'):
            prob('hash lands nowhere', u, f'{href} "{text}" -> full portfolio home, no #{frag}')
        elif '#' not in tk:
            prob('anchor missing', u, f'{href} "{text}" (no id="{frag}" on {tk.replace(B, "/")})')
    for f, (src, text) in files.items():
        try: st = urllib.request.urlopen(urllib.request.Request(f, method='HEAD')).status
        except Exception as e: st = getattr(e, 'code', str(e))
        if st != 200: prob('missing file', src, f'{f.replace(B, "/")} ({st}) label="{text}"')
    for u, o in res['pages'].items():
        for w in (1440, 390):
            d = o[w]
            if d.get('crash'): prob('crash', u, f'{w}: ' + d['crash'])
            for k, lab in (('errs', 'JS error'), ('bad', 'HTTP error'), ('brokenImg', 'broken image'), ('empty', 'note: placeholder link')):
                for v in d.get(k, []): prob(lab, u, f'{w}: {v}')
            if w == 390 and d.get('sw', 0) > 391: prob('mobile overflow', u, f'scrollWidth {d["sw"]} {d.get("over", [])[:3]}')
    b.close()

seen_p = set(); uniq = []
for x in res['problems']:
    t = tuple(x)
    if t not in seen_p: seen_p.add(t); uniq.append(x)
res['problems'] = uniq
json.dump(res, open('/tmp/site_audit.json', 'w'), indent=1, default=list)
from collections import Counter
for x in uniq: print(' | '.join(map(str, x)).replace(B, '/')[:260])
real = [x for x in uniq if not x[0].startswith('note')]
print(len(res['pages']), 'pages;', len(real), 'issues;', len(uniq) - len(real), 'notes', dict(Counter(x[0] for x in uniq)))
