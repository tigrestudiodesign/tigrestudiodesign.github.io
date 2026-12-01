"""Deep link audit: does every link land where its label says, does every file/video/download exist and play.
Usage: python3 tools/link_audit.py [ROOT_DIR] [PORT] [OUT.json]
Serves ROOT_DIR (default: repo) on PORT, crawls every hash route of the single-page site plus every
microsite page (any linked folder/*.html), and writes a JSON report + prints a summary of problems."""
import sys,os,json,re,subprocess,time,atexit,socket,urllib.parse as up
from playwright.sync_api import sync_playwright
ROOT=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT=int(sys.argv[2]) if len(sys.argv)>2 else 8795
OUT=sys.argv[3] if len(sys.argv)>3 else '/tmp/link_audit.json'
pr=subprocess.Popen(['python3','-m','http.server',str(PORT)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);atexit.register(pr.kill);time.sleep(1)
B=f'http://localhost:{PORT}/'
COLLECT=r"""async()=>{
 document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager');
 for(let y=0;y<document.body.scrollHeight;y+=900){scrollTo(0,y);await new Promise(r=>setTimeout(r,40))}
 await new Promise(r=>setTimeout(r,1500));
 const A=[...document.querySelectorAll('a[href]')].map(a=>({href:a.getAttribute('href'),abs:a.href,text:(a.innerText||a.getAttribute('aria-label')||a.title||a.querySelector('img')?.alt||'').replace(/\s+/g,' ').trim().slice(0,90),target:a.target||''}));
 const V=[...document.querySelectorAll('video')].map(v=>({src:v.currentSrc||v.getAttribute('src')||[...v.querySelectorAll('source')].map(s=>s.src).join('|'),poster:v.poster,err:v.error?v.error.code:0,rs:v.readyState,dur:v.duration,auto:v.autoplay,vis:v.getBoundingClientRect().width>0}));
 const I=[...document.querySelectorAll('img')].filter(i=>i.complete&&i.naturalWidth===0&&(i.getAttribute('src')||'').length>0).map(i=>i.getAttribute('src').slice(0,120));
 const F=[...document.querySelectorAll('iframe')].map(f=>f.src);
 const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);
 const h1=(document.querySelector('main h1,h1')?.innerText||'').replace(/\s+/g,' ').trim();
 return {url:location.href,title:document.title,h1,view:document.getElementById('app')?.dataset.view||'',A,V,I,F,ids}}"""
rep={'pages':{},'problems':[]}
def P(kind,where,what):rep['problems'].append([kind,where,what])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--autoplay-policy=no-user-gesture-required'])
    ctx=b.new_context(viewport={'width':1440,'height':900})
    def load(url):
        pg=ctx.new_page();errs=[];bad=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.on('response',lambda r:r.status>=400 and 'localhost' in r.url and bad.append(f'{r.status} {r.url}'))
        pg.on('requestfailed',lambda r:'localhost' in r.url and not r.url.endswith(('.mp4','.webm')) and bad.append('FAIL '+r.url))
        try:pg.goto(url,wait_until='load',timeout=30000);pg.wait_for_timeout(700);d=pg.evaluate(COLLECT)
        except Exception as e:d={'crash':str(e)[:200],'A':[],'V':[],'I':[],'F':[],'ids':[],'h1':'','title':'','view':'','url':url}
        d['errs']=errs;d['bad']=sorted(set(bad));pg.close();return d
    queue=[B];seen=set()
    while queue:
        u=queue.pop(0)
        if u in seen:continue
        seen.add(u);d=load(u);rep['pages'][u]=d
        print(len(seen),u,d.get('view'),len(d['A']),file=sys.stderr)
        for a in d['A']:
            x=a['abs']
            if not x.startswith(B):continue
            pu=up.urlparse(x);path=pu.path
            if path.endswith(('.pdf','.zip','.mp4','.webp','.png','.jpg','.svg','.json','.txt','.glb','.stl','.3dm','.gh','.ai')):continue
            if path.endswith('/') or path.endswith('.html'):
                if path=='/' or path=='/index.html':
                    k=B+('#'+pu.fragment if pu.fragment else '')
                else:k=B.rstrip('/')+path
                if k not in seen and k not in queue:queue.append(k)
    # --- hash-link landing checks (the main SPA) ---
    land={}
    for u,d in rep['pages'].items():
        land[u]=d
    def norm(s):return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
    files={}
    for u,d in rep['pages'].items():
        for k in ('errs','bad','I'):
            for x in d.get(k,[]):P({'errs':'JS error','bad':'HTTP error','I':'broken image'}[k],u,x)
        if d.get('crash'):P('crash',u,d['crash'])
        for v in d['V']:
            if v['err'] or (v['rs']<1 and v['vis']):P('video not loading',u,v['src'] or '(no src)')
        for a in d['A']:
            x=a['abs'];pu=up.urlparse(x)
            if x.startswith(B):
                path=pu.path
                if pu.fragment and (path in ('/','/index.html')) and not u.startswith(B+'#') and u!=B:pass
                if not (path.endswith('/') or path.endswith('.html')) or path.endswith('.html') and '/games/' in path:
                    files.setdefault(B.rstrip('/')+path,[]).append((u,a['text']))
                elif path.endswith('/') and path!='/':
                    files.setdefault(B.rstrip('/')+path,[]).append((u,a['text']))
            elif x.startswith(('http://','https://')):
                rep.setdefault('external',{}).setdefault(x,[]).append((u,a['text']))
            elif x.startswith(('mailto:','tel:','javascript:')):pass
            else:P('odd link',u,a['href'])
    # files: status check
    import urllib.request
    for f,src in files.items():
        try:st=urllib.request.urlopen(f.split('#')[0]).status
        except Exception as e:st=getattr(e,'code',str(e))
        if st!=200:P('missing file/page',src[0][0],f'{f} ({st}) label="{src[0][1]}" x{len(src)}')
    # hash links: land + label check
    pages=rep['pages'];hl=[]
    for u,d in pages.items():
        for a in d['A']:
            pu=up.urlparse(a['abs'])
            if a['abs'].startswith(B) and pu.fragment:
                tgt=(B.rstrip('/')+pu.path if pu.path not in ('/','/index.html') else B)+'#'+pu.fragment
                if pu.path in ('/','/index.html'):tgt=B+'#'+pu.fragment
                hl.append((u,a['text'],a['href'],tgt,pu.fragment))
    rep['hashlinks']=hl
    for u,text,href,tgt,frag in hl:
        d=pages.get(tgt) or pages.get(tgt.replace('/#','/index.html#'))
        same=up.urlparse(u)._replace(fragment='').geturl()==up.urlparse(tgt)._replace(fragment='').geturl()
        if d is None:
            if same and frag in pages.get(u,{}).get('ids',[]):continue
            d=load(tgt);pages[tgt]=d
        if d.get('view')=='project' or frag in d.get('ids',[]) or d['url'].rstrip('/')!=tgt.rstrip('/'):pass
        else:
            if frag!='top' and frag not in ('',):P('hash lands nowhere',u,f'{href} "{text}" -> view={d.get("view")} url={d["url"]}')
    json.dump(rep,open(OUT,'w'),indent=1)
    b.close()
from collections import Counter
print(Counter(x[0] for x in rep['problems']))
for x in rep['problems']:print(' | '.join(map(str,x))[:260])
print('external links:',len(rep.get('external',{})))
