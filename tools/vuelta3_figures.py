"""VUELTA 03 diagrams: load -> spacing -> spokes, and the 1:1 coil template sheet. python3.11 tools/vuelta3_figures.py MODELDIR OUTDIR"""
import sys, pickle, json, numpy as np, subprocess
from pathlib import Path
SRC, OUT = sys.argv[1:3]; d = pickle.load(open(f'{SRC}/flat.pkl', 'rb')); S = d['stats']; flat = d['flat']
src = open(Path(__file__).with_name('vuelta3_model.py')).read(); i = src.index('def pressure'); exec(src[i:src.index('def ring(')])
pl = lambda p, ox, oy, k=1: ' '.join(f'{ox+x*k:.1f},{oy-y*k:.1f}' for x, y in p)
O, I, G = '#E8480C', '#0B0B0C', '#77716A'
def coil(part, ox, oy, k, w3, w5, tack=1, lash=1):
    s = ''; a, b = (v/2*k for v in S[part]['opening']); s += f'<rect x="{ox-a}" y="{oy-b}" width="{2*a}" height="{2*b}" fill="none" stroke="{I}" stroke-dasharray="7 6" stroke-width="1.6"/>'
    for P, L, p, hs in flat:
        if P != part: continue
        if L == 'TACK' and tack: s += f'<polyline points="{pl(p, ox, oy, k)}" stroke="{G}" stroke-width="2.4"/>'
        elif L == 'LASH POINT' and lash: s += f'<circle cx="{ox+p[0][0]*k:.1f}" cy="{oy-p[0][1]*k:.1f}" r="3.6" fill="{O}"/>'
        elif 'COIL' in L: t = '3-' in L; s += f'<polyline points="{pl(p, ox, oy, k)}" fill="none" stroke="{O if t else I}" stroke-width="{(w3 if t else w5)*k}" stroke-linejoin="round"/>'
    return s
T = lambda x, y, t, z=22, w=800, f='Inter', c=I: f'<text x="{x}" y="{y}" font-family="{f}" font-weight="{w}" font-size="{z}" fill="{c}">{t}</text>'
M = lambda x, y, t, z=16: T(x, y, t, z, 500, 'JetBrains Mono', '#4A453F')
cells = ''; k = .86; ox, oy = 340, 330
for x in np.arange(-348, 348, 12):
    for y in np.arange(-240, 240, 12):
        v = float(pressure('SEAT', x+6, y+6)); c = int(18+225*v); cells += f'<rect x="{ox+x*k:.1f}" y="{oy-(y+12)*k:.1f}" width="{12*k+.4:.2f}" height="{12*k+.4:.2f}" fill="rgb({c},{int(c*.96)},{int(c*.9)})"/>'
g = S['SEAT']['gaps']
logic = f'<svg xmlns="http://www.w3.org/2000/svg" width="2040" height="640" viewBox="0 0 2040 640"><rect width="2040" height="640" fill="#F2EEE6"/>'+T(41, 74, '01  LOAD (ESTIMATE)')+cells+f'<circle cx="{ox-60*k}" cy="{oy-45*k}" r="6" fill="{O}"/><circle cx="{ox+60*k}" cy="{oy-45*k}" r="6" fill="{O}"/>'+M(41, 588, 'Sitting bones ●, thighs. Light = high load.')+T(721, 74, '02  THE LOAD SETS EACH GAP')+coil('SEAT', 1020, 330, k, 16, 27, 0, 0)+M(721, 588, 'Gap ring to ring, mm: '+' · '.join(f'{v:.0f}' for v in g))+T(1401, 74, '03  ONE SPOKE, CORE TO TUBE')+coil('SEAT', 1700, 330, k, 7, 11)+M(1401, 588, f"{S['SEAT']['tacks']} tacks · {S['SEAT']['lash']} lash points on the seat")+'</svg>'
def cap(p): s = S[p]; return f"3-strand 16 mm {s['braid3_m']} m · 5-strand 27 mm {s['braid5_m']} m · {s['rings']} rings"
def cap2(p): s = S[p]; return f"{s['tacks']} tacks · {s['lash']} lash points · {s['open_pct']}% open"
def op(p): s = S[p]['opening']; return f'{int(s[0])} × {int(s[1])}'
tmpl = f'<svg xmlns="http://www.w3.org/2000/svg" width="1940" height="836" viewBox="0 0 1940 836"><rect width="1940" height="836" fill="#F2EEE6"/>'+T(60, 74, f"01  SEAT COIL · 1:1 · OPENING {op('SEAT')}")+coil('SEAT', 495, 408, 1.24, 4, 6)+M(60, 744, cap('SEAT'))+M(60, 770, cap2('SEAT'))+T(1010, 74, f"02  BACK COIL · 1:1 · OPENING {op('BACK')}")+coil('BACK', 1445, 408, 1.24, 4, 6)+M(1010, 744, cap('BACK'))+M(1010, 770, cap2('BACK'))+M(60, 812, 'ORANGE 3-STRAND · INK 5-STRAND · GREY TACK · ● LASH POINT · DASHED = FRAME OPENING', 14)+'</svg>'
from playwright.sync_api import sync_playwright; from PIL import Image
with sync_playwright() as p:
    b = p.chromium.launch(); 
    for n, s, w, h in (('v3_logic', logic, 2040, 640), ('v3_template', tmpl, 1940, 836)):
        pg = b.new_page(viewport={'width': w, 'height': h}); pg.set_content(f'<body style="margin:0">{s}'); pg.wait_for_timeout(300); pg.screenshot(path=f'/tmp/vu/{n}.png'); Image.open(f'/tmp/vu/{n}.png').convert('RGB').save(f'{OUT}/{n}.webp', quality=90)
