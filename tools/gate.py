"""Release gate for the self-improving loop. Compares the working tree with the live site (origin/main) and
fails when a change breaks a page, loses content, or ships without a restore point.

Usage: python3 tools/gate.py ROUTE [ROUTE ...] [--out DIR] [--allow-removed PATH ...]
  ROUTE = site path as a visitor sees it, e.g. "cabina-01/"  "full/#sy-5000"  "#/work/talus"
Writes DIR/<route>-{before,after}-{1440,390}-{n}.jpg (first screen + 5 stops) and DIR/gate.json. Exit 1 = do not push.

Checks: 1 restore point: a pushed branch backup/* whose commit is origin/main's tip or a recent ancestor (<= 24 h old)
        2 nothing lost: no tracked file deleted, CNAME intact, page text (folded sections included) and image count not down by more than 8 %
        3 page health at 1440 and 390: no new JS errors, no failed local requests, no broken images, no sideways scroll
        4 the product shows: share of the first screen covered by images/canvas (reported; the checker judges it)"""
import sys, os, re, json, subprocess, time, socket, atexit, shutil, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
a = sys.argv[1:]; out = '/tmp/gate'; allow = set(); routes = []
i = 0
while i < len(a):
    if a[i] == '--out': out = a[i + 1]; i += 2
    elif a[i] == '--allow-removed': allow |= set(a[i + 1:]); break
    else: routes.append(a[i]); i += 1
if not routes: sys.exit(__doc__)
os.makedirs(out, exist_ok=True)
git = lambda *x: subprocess.run(['git', *x], capture_output=True, text=True)
fail, notes = [], []

# 1 restore point
now = time.time(); ok = None
for l in git('ls-remote', '--heads', 'origin', 'backup/*').stdout.split('\n'):
    if not l: continue
    sha, ref = l.split('\t'); name = ref[11:]
    if git('cat-file', '-e', sha).returncode: git('fetch', '--depth=1', 'origin', name)
    if git('merge-base', '--is-ancestor', sha, 'origin/main').returncode: continue
    later = git('rev-list', '--format=%ct', '--reverse', sha + '..origin/main').stdout.split('\n')
    times = [int(t) for t in later if t.isdigit()]
    if not times or now - times[0] < 86400: ok = name
if ok: notes.append('restore point: ' + ok)
else: fail.append('no backup/* branch covers the live version from the last 24 h: run  git push origin origin/main:refs/heads/backup/before-latest')

# 2 nothing lost
gone = [f for f in git('diff', '--name-only', '--diff-filter=D', '-M', 'origin/main').stdout.split('\n') if f and f not in allow]
if gone: fail.append('files removed: ' + ', '.join(gone[:10]))
try: cn = open('CNAME').read().strip()
except FileNotFoundError: cn = ''
if cn != 'tigrestudio.co': fail.append('CNAME changed')

base = tempfile.mkdtemp(prefix='gate-'); os.rmdir(base)
r = git('worktree', 'add', '--detach', base, 'origin/main')
if r.returncode: sys.exit('cannot check out the live version: ' + r.stderr)
atexit.register(lambda: git('worktree', 'remove', '--force', base))
def serve(d):
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
    q = subprocess.Popen([sys.executable, '-m', 'http.server', str(p)], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(q.kill); time.sleep(1); return f'http://localhost:{p}/'
SITE = {'before': serve(base), 'after': serve(ROOT)}
MEASURE = r"""async()=>{document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager');
 const vw=innerWidth,vh=innerHeight,g=new Uint8Array(40*40);
 document.querySelectorAll('img,canvas,video,picture').forEach(e=>{if(e.closest('.stripes,nav,header nav')||e.classList.contains('stripes'))return;const r=e.getBoundingClientRect(),s=getComputedStyle(e);
  if(s.visibility==='hidden'||+s.opacity===0||s.position==='fixed'||r.width<80||r.height<80)return;
  for(let y=0;y<40;y++)for(let x=0;x<40;x++){const px=(x+.5)*vw/40,py=(y+.5)*vh/40;if(px>r.left&&px<r.right&&py>r.top&&py<r.bottom)g[y*40+x]=1}});
 for(let y=0;y<document.documentElement.scrollHeight;y+=800){scrollTo(0,y);await new Promise(r=>setTimeout(r,50))}
 await new Promise(r=>setTimeout(r,1000));scrollTo(0,0);await new Promise(r=>setTimeout(r,200));
 return {text:(()=>{const c=document.body.cloneNode(true);c.querySelectorAll('script,style,template,noscript').forEach(e=>e.remove());return c.textContent.replace(/\s+/g,' ').length})(),imgs:new Set([...document.images].filter(i=>!/^(undefined|null|)$/.test(i.getAttribute('src')||'')).map(i=>(i.currentSrc||i.src).replace(/^.*?:\d+/,''))).size,
  broken:[...document.images].filter(i=>i.getAttribute('src')&&i.complete&&!i.naturalWidth&&getComputedStyle(i).display!=='none').map(i=>i.getAttribute('src').slice(0,120)),
  badsrc:[...document.querySelectorAll('img[src="undefined"],img[src="null"],img[src=""]')].length,
  wide:document.documentElement.scrollWidth-document.documentElement.clientWidth,h:document.documentElement.scrollHeight,hero:Math.round(100*g.reduce((a,b)=>a+b,0)/1600)}}"""
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for rt in routes:
        slug = re.sub(r'[^a-z0-9]+', '-', rt.lower()).strip('-') or 'home'
        for w in (1440, 390):
            for side, B in SITE.items():
                pg = b.new_page(viewport={'width': w, 'height': 900 if w > 500 else 844}); err, miss = [], []
                pg.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
                pg.on('pageerror', lambda e: err.append(str(e)[:160]))
                pg.on('response', lambda r: miss.append(r.url.split('/', 3)[-1][:140]) if r.status >= 400 else None)
                try:
                    pg.goto(B + rt, wait_until='domcontentloaded', timeout=60000); pg.wait_for_timeout(2500)
                    m = pg.evaluate(MEASURE)
                    vh = pg.viewport_size['height']
                    for n in range(6):
                        pg.evaluate(f"()=>scrollTo(0,{int(n * max(0, m['h'] - vh) / 5)})"); pg.wait_for_timeout(1500 if n else 300)
                        pg.screenshot(path=f'{out}/{slug}-{side}-{w}-{n}.jpg', type='jpeg', quality=80)
                except Exception as e: m = {'dead': str(e)[:160]}
                m['errors'] = sorted(set(err)); m['missing'] = sorted(set(miss)); res[f'{rt}|{w}|{side}'] = m; pg.close()
            x, y = res[f'{rt}|{w}|before'], res[f'{rt}|{w}|after']; t = f'{rt} @{w}: '
            if 'dead' in y: fail.append(t + 'page did not load: ' + y['dead']); continue
            for k, lab in (('errors', 'JS error'), ('missing', 'failed request'), ('broken', 'broken image')):
                old = x.get(k, [])
                for v in y[k]: (notes if v in old else fail).append(t + lab + (' (already live) ' if v in old else ' ') + v)
            if y['badsrc'] > x.get('badsrc', 0): fail.append(t + 'image with no source')
            if y['wide'] > 1 and y['wide'] > x.get('wide', 0): fail.append(t + f"scrolls sideways by {y['wide']} px")
            if 'dead' not in x:
                for k in ('text', 'imgs'):
                    if y[k] < x[k] * .92: fail.append(t + f"content lost: {k} {x[k]} -> {y[k]}")
            notes.append(t + f"first-screen image cover {x.get('hero')} % -> {y['hero']} %, page height {x.get('h')} -> {y['h']}")
    b.close()
json.dump({'routes': routes, 'pass': not fail, 'fail': fail, 'notes': notes, 'pages': res}, open(out + '/gate.json', 'w'), indent=1)
print('\n'.join('  ' + n for n in notes)); print('\n'.join('FAIL ' + f for f in fail)); print('GATE:', 'FAIL' if fail else 'PASS')
sys.exit(1 if fail else 0)
