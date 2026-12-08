"""TALUS HP-03 spec elevation: the midsole profile from the model (bottom, footbed, rim, haunch sweep, rail, arch window, lattice zone)
with dimension lines, crop marks and callout boxes, spec-sheet style. usage: python3 tools/talus_elev.py <out.png> [dark]"""
import sys, os, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import talus_lab as T
OUT = sys.argv[1]; DK = len(sys.argv) > 2
BG, INK, MUT, HOT, LAT = ('#0B0B0C', '#F2EEE6', '#8A867E', '#FF5A1F', '#2A2A2C') if DK else ('#E9E8E5', '#111214', '#6E6A63', '#FF5A1F', '#CFCCC6')
plt.rcParams['font.family'] = 'DejaVu Sans Mono'
x = np.linspace(-3, 272, 600)
zt = T.zt(x); zb2 = T.zb(x); T.ZB_LIFT = T.HP03_LIFT; zb = T.zb(x); T.ZB_LIFT = None
rim = zt + T.cup_h(x); st = zt - zb
u = np.clip((168 - x) / 138, 0, 1); hb = zb + (.19 + .76 * u ** 1.5 + .12 * np.clip((x - 215) / 60, 0, 1) ** 2) * st
r0, r1 = zb + .84 * st, zb + .95 * st
fig = plt.figure(figsize=(16, 8), dpi=150); fig.patch.set_facecolor(BG); ax = fig.add_axes([.04, .1, .92, .78]); ax.set_facecolor(BG)
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-48, 318); ax.set_ylim(-46, 92)
# lattice zone (gyroid-like dots) between haunch and rail
rng = np.random.default_rng(3); px, pz = rng.uniform(0, 272, 9000), rng.uniform(0, 60, 9000)
ok = (pz > np.interp(px, x, hb) + .6) & (pz < np.interp(px, x, r0) - .6)
k = 2 * np.pi / 13.37; g = np.sin(k * px) * np.cos(k * pz) + np.cos(k * pz) * np.sin(k * px * .5)
ax.scatter(px[ok & (np.abs(g) < .45)], pz[ok & (np.abs(g) < .45)], s=2.2, color=MUT, lw=0, alpha=.8)
ax.fill_between(x, zb, hb, color=LAT, lw=0); ax.fill_between(x, r0, r1, color=LAT, lw=0); ax.fill_between(x, r1, rim, color=LAT, lw=0, alpha=.6)
ax.plot(x, zb2, color=MUT, lw=.9, ls=(0, (4, 3))); ax.text(232, 3, 'HP-02 BOTTOM', color=MUT, fontsize=7.5, ha='center', rotation=22)
for y, w in ((zb, 1.8), (hb, 1.4), (rim, 1.4), (zt, .8)): ax.plot(x, y, color=INK, lw=w)
for lv in (.36, .62):
    m = (x < 140) & (lv + .05 < (hb - zb) / st); ax.plot(x[m], (zb + lv * st)[m], color=INK, lw=.6, alpha=.6)
aw = (x > 98) & (x < 134); ax.plot(x[aw], zb[aw] + 4.5, color=HOT, lw=1.2, ls=(0, (2, 2)))
ax.axhline(2, color=INK, lw=.8); ax.text(-46, 3.2, 'GROUND', color=MUT, fontsize=8)
def dim_v(xx, a, b, lab, side=1, c=INK):
    ax.annotate('', (xx, a), (xx, b), arrowprops=dict(arrowstyle='<|-|>', color=c, lw=1, mutation_scale=9))
    ax.text(xx + side * 3, (a + b) / 2, lab, color=c, fontsize=10, va='center', ha='left' if side > 0 else 'right', weight='bold')
def dim_h(a, b, yy, lab, c=INK):
    ax.annotate('', (a, yy), (b, yy), arrowprops=dict(arrowstyle='<|-|>', color=c, lw=1, mutation_scale=9))
    ax.text((a + b) / 2, yy - 5.5, lab, color=c, fontsize=10, ha='center', weight='bold')
hx, fx = 45, 200
dim_v(hx - 20, float(np.interp(hx, x, zb)), float(np.interp(hx, x, zt)), '34', -1)
ax.plot([hx - 22, hx], [np.interp(hx, x, zt)] * 2, color=INK, lw=.5); ax.plot([hx - 22, hx], [np.interp(hx, x, zb)] * 2, color=INK, lw=.5)
dim_v(fx, float(np.interp(fx, x, zb)), float(np.interp(fx, x, zt)), '26', 1, HOT)
dim_v(268, 2, float(np.interp(268, x, zb)), f'{float(np.interp(268, x, zb)) - 2:.0f} TOE SPRING', 1)
ax.plot([150, 150], [2, 42], color=HOT, lw=.8, ls=(0, (6, 4))); ax.text(151.5, 44, 'APEX 55 %', color=HOT, fontsize=9)
dim_h(-3, 272, -22, '272 MM · W8')
dim_h(98, 134, 13, 'ARCH WINDOW', HOT) if False else None
# callout boxes
def call(xy, txt, sub, at):
    ax.annotate('', xy, at, arrowprops=dict(arrowstyle='-', color=INK, lw=.7))
    ax.text(at[0], at[1], f' {txt} ', color=BG, fontsize=8.5, weight='bold', bbox=dict(boxstyle='square,pad=.35', fc=INK, ec=INK), va='center')
    ax.text(at[0], at[1] - 6, sub, color=MUT, fontsize=7.5, va='center')
call((20, float(np.interp(20, x, hb)) - 6), 'HEEL HAUNCH', 'solid skin 1.6 mm · 2 v9 lines', (-44, 70))
call((110, float(np.interp(110, x, (hb + r0) / 2))), 'OPEN GYROID', '13.4 mm cell · walls graded by stride', (70, 80))
call((175, float(np.interp(175, x, (zb + hb) / 2))), 'TOE BLADE', '19 % of stack at the ball', (205, 76))
call((116, float(np.interp(116, x, zb)) + 4.5), 'ARCH WINDOW', 'carrier + 6 mm cut where she never loads', (60, -36))
call((240, float(np.interp(240, x, r1))), 'RAIL', 'one band under the rim', (250, 62))
# crop marks + header
for cx, cy, m in ((-46, 90, 'v'), (316, 90, 'v'), (-46, -44, '^'), (316, -44, '^')): ax.plot(cx, cy, marker=m, color=INK, ms=7)
fig.text(.04, .93, 'TALUS HP-03 · MIDSOLE ELEVATION · LATERAL', color=INK, fontsize=14, weight='bold')
fig.text(.96, .93, 'STACK 34 / 26 · DROP 8 · 319 G', color=INK, fontsize=11, ha='right')
fig.text(.04, .05, 'From the model: bottom with the HP-03 lift, footbed, rim, haunch sweep, rail. Dashed: HP-02 bottom. Dimensions in mm.', color=MUT, fontsize=8.5)
fig.text(.96, .05, 'tigre / talus / hp-03 / elevation', color=MUT, fontsize=9, ha='right')
fig.savefig(OUT, facecolor=BG); print('ok', OUT)
