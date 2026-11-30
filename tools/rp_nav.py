"""Inject the shared ROBOT PERFORATION nav (part switch + self-scrolling section row + side index)
into Part 01 (robot-perforation/index.html) and Part 02 (robot-perforation/soft/index.html).
Usage: python3 tools/rp_nav.py [page ...]   (no args = both pages). Safe to re-run."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rp_shared import shared_section
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'robot-perforation')
P1 = [('sixty', '60 SEC'), ('film', 'FILM'), ('turntable', 'TURNTABLE'), ('vision', 'ROBOT VISION'), ('brief', 'BRAND BRIEF'),
      ('identity', 'THE MARK'), ('system', 'SYSTEM'), ('details', 'DETAILS'), ('onrobot', 'ON THE ROBOT'), ('upclose', 'UP CLOSE'), ('shared', 'ONE SYSTEM'),
      ('onsite', 'ON SITE'), ('inuse', 'IN USE'), ('livery', 'LIVERY'), ('pipeline', 'PIPELINE'), ('set', 'THE SET')]
P2 = [('compare', 'BEFORE / AFTER'), ('sixty', '60 SEC'), ('film', 'FILM'), ('why', 'WHY SOFT'), ('shared', 'ONE SYSTEM'), ('zones', 'ZONES'),
      ('library', 'EXPLORER'), ('upclose', 'UP CLOSE'), ('spin', '360°'), ('process', 'PROCESS')]
V = '2'

def build(part, logo):
    me, other = (P1, P2) if part == 1 else (P2, P1)
    pre_self, pre_other = ('', 'soft/') if part == 1 else ('', '../')
    up = '' if part == 1 else '../'
    def pa(n, cls, label, href):
        cur = ' aria-current="page"' if n == part else ''
        return f'<a class="{cls}" href="{href}"{cur}><b>0{n}</b><span>{label}</span></a>'
    parts = (pa(1, 'p1', 'INDUSTRIAL', up if part == 2 else '#top') + pa(2, 'p2', 'HOME SOFT', 'soft/' if part == 1 else '#top'))
    chips = ''.join(f'<li><a href="#{i}"><span>{k+1:02d}</span>{t}</a></li>' for k, (i, t) in enumerate(me))
    def grp(n, lst, cur):
        href = '#top' if cur else (pre_other if n != part else '')
        title = 'INDUSTRIAL · TEAL / BLACK' if n == 1 else 'HOME SOFT · CONTACT CMF'
        go = 'YOU ARE HERE' if cur else 'OPEN ↗'
        base = '' if cur else pre_other
        items = ''.join(f'<li><a href="{base}#{i}"><span>{k+1:02d}</span>{t}</a></li>' for k, (i, t) in enumerate(lst))
        return (f'<div class="rpn-grp g{n}{" cur" if cur else ""}"><a href="{href}"><b>0{n}</b><span><strong>PART 0{n}</strong>'
                f'<em>{title}</em></span><span class="go">{go}</span></a><ol>{items}</ol></div>')
    groups = grp(1, P1, part == 1) + grp(2, P2, part == 2)
    return (f'<nav class="rpn" aria-label="Robot Perforation" id="top-nav">\n'
            f' <div class="wrap rpn-top">{logo}\n'
            f'  <div class="rpn-parts" role="group" aria-label="Project part">{parts}</div>\n'
            f'  <button type="button" class="rpn-idx" aria-expanded="false" aria-controls="rpn-drawer"><span class="rpn-ham" aria-hidden="true"><span></span><span></span><span></span></span><span class="t">ALL SECTIONS</span><span class="sr" style="position:absolute;left:-999px">Open the section index</span></button>\n'
            f'  <button type="button" class="thm" id="thm" aria-pressed="false" aria-label="Dark mode"><i aria-hidden="true"></i><span>DARK</span></button>\n'
            f' </div>\n'
            f' <div class="rpn-row"><div class="wrap"><span class="rpn-here" aria-hidden="true"><b>00</b> / {len(me):02d}</span>'
            f'<button type="button" class="rpn-arr pv" aria-label="Previous section">←</button>'
            f'<div class="rpn-scroll"><ul class="rpn-chips" aria-label="Sections on this page">{chips}</ul></div>'
            f'<button type="button" class="rpn-arr nx" aria-label="Next section">→</button></div></div>\n'
            f' <i class="rpn-bar" aria-hidden="true"></i>\n'
            f'</nav>\n'
            f'<div class="rpn-scrim" aria-hidden="true"></div>\n'
            f'<aside class="rpn-d" id="rpn-drawer" aria-label="All sections, Part 01 and Part 02">'
            f'<div class="rpn-dh"><span>ROBOT PERFORATION · INDEX</span><button type="button" class="rpn-x" aria-label="Close the index">✕</button></div>'
            f'<div class="rpn-db">{groups}'
            f'<p style="margin:26px 0 0;font-family:var(--mono);font-size:11px;letter-spacing:.1em"><a href="https://tigrestudiodesign.github.io/" style="color:var(--mute)">← TIGRE STUDIO PORTFOLIO</a></p></div></aside>\n')

def run(path, part):
    s = open(path).read()
    m = re.search(r'<nav class="(?:nav|rpn)".*?</nav>\n(?:<div class="rpn-scrim".*?</aside>\n)?(?:<div class="stripe"></div>\n)?', s, re.S)
    assert m, path
    logo = re.search(r'<a class="lg".*?</a>', m.group(0), re.S).group(0)
    s = s[:m.start()] + build(part, logo) + s[m.end():]
    css = ('' if part == 1 else '../') + f'nav.css?v={V}'
    js = ('' if part == 1 else '../') + f'nav.js?v={V}'
    if 'nav.css' not in s:
        s = re.sub(r'(<link rel="stylesheet" href="(?:\.\./)?case\.css[^"]*">)', r'\1\n<link rel="stylesheet" href="' + css + '">', s, count=1)
    if 'nav.js' not in s:
        s = s.replace('</body>', f'<script src="{js}"></script>\n</body>', 1)
    s = re.sub(r'<section class="sec" id="shared">.*?</div></section>\n', '', s, flags=re.S)
    anchor = '<section class="sec" id="onsite">' if part == 1 else '<section class="sec" id="zones">'
    assert anchor in s, anchor
    s = s.replace(anchor, shared_section(part) + anchor, 1)
    pre = '' if part == 1 else '../'
    if 'rp-plus.css' not in s:
        s = s.replace(f'<link rel="stylesheet" href="{pre}nav.css?v={V}">', f'<link rel="stylesheet" href="{pre}nav.css?v={V}">\n<link rel="stylesheet" href="{pre}rp-plus.css?v={V}">', 1)
    if 'rp-plus.js' not in s:
        s = s.replace('</body>', f'<script src="{pre}rp-plus.js?v={V}"></script>\n</body>', 1)
    if 'id="top"' not in s:
        s = s.replace('<body>', '<body id="top">', 1)
    open(path, 'w').write(s)
    print('nav ->', path)

if __name__ == '__main__':
    pages = {1: os.path.join(ROOT, 'index.html'), 2: os.path.join(ROOT, 'soft', 'index.html')}
    want = [int(a) for a in sys.argv[1:]] or [1, 2]
    for p in want: run(pages[p], p)
