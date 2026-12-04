"""List project pages a visitor can reach from the homepage or the top menu.
Usage: serve the repo (python3 -m http.server 8791), then: python3 tools/visible_projects.py [port]
Prints one id per line, homepage cases first (in homepage order), then the rest. The daily improvement task picks only from this list.

Dec 4 2026: / is now the Tigre Field home (cases at #/work/<slug>, each may link to a full case study);
the hash-routed portfolio moved to /full/ (pages at full/#<id>, top menu in NAV). Microsites print as their folder (pantera/)."""
import sys
from playwright.sync_api import sync_playwright
port = sys.argv[1] if len(sys.argv) > 1 else '8791'
base = f'http://localhost:{port}/'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page()
    pg.goto(base); pg.wait_for_timeout(1500)
    home = []
    try:
        cases = pg.evaluate("()=>[...document.querySelectorAll('a[href^=\"#/work/\"]')].map(a=>a.getAttribute('href').slice(7))")
        for c in dict.fromkeys(cases):
            pg.goto(base + '#/work/' + c); pg.wait_for_timeout(700)
            link = pg.evaluate("()=>{const a=document.querySelector('#case a.cta');return a?a.getAttribute('href'):''}")
            home.append(f'{c}\t-> {link or "(home case only)"}')
    except Exception as e:
        print('home scan failed:', e, file=sys.stderr)
    # the full portfolio (/full/ if present, else the old hash-routed home)
    fb = base + 'full/'
    pg.goto(fb); pg.wait_for_timeout(1500)
    if not pg.evaluate("()=>typeof NAV!=='undefined'"):
        fb = base; pg.goto(fb); pg.wait_for_timeout(1500)
    nav = pg.evaluate("()=>NAV.map(n=>n[0])")
    seen = set()
    for h in [''] + nav:
        pg.goto(fb + '#' + h); pg.wait_for_timeout(500)
        for a in pg.evaluate("()=>[...document.querySelectorAll('main a[href^=\"#\"]')].map(a=>a.getAttribute('href').slice(1)).filter(Boolean)"):
            seen.add(a)
    sections = set(nav) | {'resume', 'contact'}
    print('# HOMEPAGE CASES (in order)')
    print('\n'.join(home))
    print('# FULL PORTFOLIO PAGES (full/#id)')
    print('\n'.join(sorted(x for x in seen if x not in sections and not x.startswith('/'))))
    b.close()
