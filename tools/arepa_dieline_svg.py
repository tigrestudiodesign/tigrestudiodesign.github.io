"""Arepa.AI flat dielines (bag tube + cup wrap) as inline SVG, 1 user unit = 1 mm.
Dimensions come from tools/arepa_still_render.py:
  bag(): BW, BD, BH = .15, .09, .26 ; two fold flaps 2 * .019 = 38 mm tall ; seal plane .07 at BH - .024
  cup(): Hc, R1, R2 = .118, .031, .045
Allowances NOT in the model (glue laps, bottom flaps, bleed) are marked TARGET in the drawing.
usage: python3 tools/arepa_dieline_svg.py > out.html   (prints two <svg> elements)
"""
import math

BW, BD, BH = 150, 90, 260          # bag body, mm (script)
FOLD = 38                          # each top fold flap, mm (script: scale .019 * 2)
SEAL_D, SEAL_DZ = 70, 24           # seal dia, centre below the top edge (script)
HC, R1, R2 = 118, 31, 45           # cup height, base and rim radius (script)
LAP, BOT, BLEED, CLAP = 20, 60, 3, 10   # TARGET allowances: side seam lap, bottom flap (D/2 + 15), bleed, cup seam lap

ACC = '#FF5A1F'


def f(x): return f'{x:.1f}'.rstrip('0').rstrip('.')


def dim_h(x1, x2, y, label, tick=6):
    return (f'<path class="dm" d="M{f(x1)} {f(y)}H{f(x2)}M{f(x1)} {f(y-tick)}v{2*tick}M{f(x2)} {f(y-tick)}v{2*tick}"/>'
            f'<text x="{f((x1+x2)/2)}" y="{f(y-5)}" text-anchor="middle">{label}</text>')


def dim_v(x, y1, y2, label, tick=6, side=-1):
    tx = x + side * 8
    return (f'<path class="dm" d="M{f(x)} {f(y1)}V{f(y2)}M{f(x-tick)} {f(y1)}h{2*tick}M{f(x-tick)} {f(y2)}h{2*tick}"/>'
            f'<text x="{f(tx)}" y="{f((y1+y2)/2)}" text-anchor="middle" transform="rotate(-90 {f(tx)} {f((y1+y2)/2)})">{label}</text>')


def bag_svg():
    cols = [('BACK', BW), ('GUSSET', BD), ('FRONT', BW), ('GUSSET', BD)]
    SW = sum(w for _, w in cols) + LAP           # 500
    SH = BOT + BH + 2 * FOLD                     # 396
    mx, my = 46, 40
    o = []
    X = lambda v: mx + v
    Y = lambda v: my + v                          # y measured from the top edge of the tube
    top_fold1, top_fold2, bot_crease = 2 * FOLD - FOLD, 2 * FOLD, 2 * FOLD + BH   # 38, 76, 336
    # glue lap (hatched) at the right edge, and the bottom flap overlap zone
    o.append(f'<rect class="gl" x="{f(X(SW-LAP))}" y="{f(Y(0))}" width="{LAP}" height="{SH}"/>')
    o.append(f'<rect class="gl" x="{f(X(0))}" y="{f(Y(SH-15))}" width="{f(SW-LAP)}" height="15"/>')
    # print zone with bleed on the front panel (body face only)
    fx = BW + BD
    o.append(f'<rect class="bl" x="{f(X(fx-BLEED))}" y="{f(Y(top_fold2-BLEED))}" width="{f(BW+2*BLEED)}" height="{f(BH+2*BLEED)}"/>')
    o.append(f'<text class="pz" x="{f(X(fx+BW/2))}" y="{f(Y(top_fold2+BH*.46))}" text-anchor="middle">ONE-INK PRINT</text>'
             f'<text class="pz s" x="{f(X(fx+BW/2))}" y="{f(Y(top_fold2+BH*.46+16))}" text-anchor="middle">CARIBE · 150 × 260</text>')
    # seal footprint (applied after folding: centre 24 mm below the folded top edge, i.e. over both folds)
    o.append(f'<circle class="sl" cx="{f(X(fx+BW/2))}" cy="{f(Y(top_fold2+SEAL_DZ))}" r="{SEAL_D/2}"/>'
             f'<text class="pz s" x="{f(X(fx+BW/2))}" y="{f(Y(top_fold2+SEAL_DZ+SEAL_D/2+12))}" text-anchor="middle">SEAL Ø 70 · ON THE FOLDS</text>')
    # vertical creases: panel edges (fold) and gusset centre lines (in-fold)
    x = 0; cr = []
    for name, w in cols:
        if name == 'GUSSET': o.append(f'<path class="fd v" d="M{f(X(x+w/2))} {f(Y(0))}V{f(Y(SH))}"/>')   # gusset in-fold (valley)
        x += w
        cr.append(x)
    for c in cr:
        o.append(f'<path class="fd" d="M{f(X(c))} {f(Y(0))}V{f(Y(SH))}"/>')
    # horizontal folds: two top folds, bottom crease
    for yy in (top_fold1, top_fold2, bot_crease):
        o.append(f'<path class="fd" d="M{f(X(0))} {f(Y(yy))}H{f(X(SW))}"/>')
    # cut outline
    o.append(f'<rect class="ct" x="{f(X(0))}" y="{f(Y(0))}" width="{SW}" height="{SH}"/>')
    # panel names
    x = 0
    for name, w in cols:
        o.append(f'<text class="pn" x="{f(X(x+w/2))}" y="{f(Y(BOT/2+bot_crease+4))}" text-anchor="middle">{"BOTTOM FLAP" if name!="GUSSET" else ""}</text>')
        o.append(f'<text class="pn" x="{f(X(x+w/2))}" y="{f(Y(top_fold2+24 if name!="FRONT" else top_fold2+BH-18))}" text-anchor="middle">{name}</text>')
        x += w
    o.append(f'<text class="pn" x="{f(X(SW-LAP/2))}" y="{f(Y(SH/2))}" text-anchor="middle" transform="rotate(-90 {f(X(SW-LAP/2))} {f(Y(SH/2))})">GLUE LAP 20 · TARGET</text>')
    o.append(f'<text class="pn" x="{f(X(BW/2))}" y="{f(Y(FOLD/2+4))}" text-anchor="middle">FOLD 1 · 38</text>'
             f'<text class="pn" x="{f(X(BW/2))}" y="{f(Y(FOLD*1.5+4))}" text-anchor="middle">FOLD 2 · 38</text>')
    # dimensions
    o.append(dim_h(X(0), X(BW), Y(-14), '150'))
    o.append(dim_h(X(BW), X(BW+BD), Y(-14), '90'))
    o.append(dim_h(X(BW+BD), X(2*BW+BD), Y(-14), '150'))
    o.append(dim_h(X(2*BW+BD), X(2*BW+2*BD), Y(-14), '90'))
    o.append(dim_h(X(0), X(SW), Y(SH+20), f'FLAT 500 × {SH} mm'))
    o.append(dim_v(X(-14), Y(top_fold2), Y(bot_crease), '260'))
    o.append(dim_v(X(-14), Y(0), Y(top_fold2), '76'))
    o.append(dim_v(X(-14), Y(bot_crease), Y(SH), '60 T'))
    vw, vh = SW + mx + 16, SH + my + 28
    return (f'<svg class="arx-dl" viewBox="0 0 {f(vw)} {f(vh)}" role="img" aria-label="Flat dieline of the kraft bag tube: back 150, gusset 90, front 150, gusset 90 and a 20 mm glue lap, 500 mm wide; 76 mm of top folds, 260 mm body and a 60 mm bottom flap, 396 mm tall; one-ink print zone with 3 mm bleed on the front; seal footprint over the folds">'
            + ''.join(o) + '</svg>')


def cup_svg():
    s = math.hypot(HC, R2 - R1)                  # slant height 118.8
    Ro = R2 * s / (R2 - R1); Ri = R1 * s / (R2 - R1)
    th = 2 * math.pi * R2 / Ro                   # sector angle, rad
    lap = CLAP / Ro                              # seam lap as extra angle at the rim
    a0, a1 = -th / 2, th / 2
    # centre of the arcs above the drawing; sector opens downward
    mx = 64
    span = Ro * math.sin(th / 2 + lap) * 2
    cx = mx + span / 2 + 10; cy = 30 - Ri * math.cos(th / 2 + lap) + 14
    P = lambda r, a: (cx + r * math.sin(a), cy + r * math.cos(a))

    def sector(r_in, r_out, b0, b1, cls):
        p1, p2, p3, p4 = P(r_out, b0), P(r_out, b1), P(r_in, b1), P(r_in, b0)
        lg = 1 if (b1 - b0) > math.pi else 0
        return (f'<path class="{cls}" d="M{f(p1[0])} {f(p1[1])}A{f(r_out)} {f(r_out)} 0 {lg} 0 {f(p2[0])} {f(p2[1])}'
                f'L{f(p3[0])} {f(p3[1])}A{f(r_in)} {f(r_in)} 0 {lg} 1 {f(p4[0])} {f(p4[1])}Z"/>')
    o = []
    o.append(sector(Ri, Ro, a1, a1 + lap, 'gl'))                                              # seam lap (glue)
    o.append(sector(Ri - BLEED, Ro + BLEED, a0 - BLEED / Ro, a1 + lap + BLEED / Ro, 'bl'))    # bleed
    o.append(sector(Ri, Ro, a0, a1 + lap, 'ct'))                                              # cut
    pa, pb = P(Ri, a1), P(Ro, a1)
    o.append(f'<path class="fd" d="M{f(pa[0])} {f(pa[1])}L{f(pb[0])} {f(pb[1])}"/>')          # seam line
    # band boundary: Caribe band is the lower 42 % of the wall (print art), i.e. from the base up 0.42 * slant
    rb = Ri + .42 * s
    q0, q1 = P(rb, a0), P(rb, a1 + lap)
    o.append(f'<path class="fd t" d="M{f(q0[0])} {f(q0[1])}A{f(rb)} {f(rb)} 0 0 0 {f(q1[0])} {f(q1[1])}"/>')
    m = P(Ri + 36, 0); n = P((rb + Ro) / 2, 0)
    o.append(f'<text class="pz" x="{f(m[0])}" y="{f(m[1]+4)}" text-anchor="middle">CARIBE BAND</text>')
    o.append(f'<text class="pz" x="{f(n[0])}" y="{f(n[1]+4)}" text-anchor="middle">MASA · WORDMARK · TINTO.EXE</text>')
    g = P((Ri + Ro) / 2, a1 + lap / 2)
    o.append(f'<text class="pn" x="{f(g[0]+12)}" y="{f(g[1])}" text-anchor="start">LAP 10 T</text>')
    # dims: slant, radii, angle
    r0, r1 = P(Ri, a0), P(Ro, a0)
    o.append(f'<text class="pn" x="{f((r0[0]+r1[0])/2-10)}" y="{f((r0[1]+r1[1])/2)}" text-anchor="end">SLANT {s:.1f}</text>')
    ot = P(Ro + 14, 0); it = P(Ri + 14, 0)
    o.append(f'<text x="{f(ot[0])}" y="{f(ot[1]+6)}" text-anchor="middle">RIM ARC {2*math.pi*R2:.1f} (Ø 90) · R {Ro:.1f}</text>')
    o.append(f'<text class="pn" x="{f(it[0])}" y="{f(it[1])}" text-anchor="middle">BASE ARC {2*math.pi*R1:.1f} (Ø 62) · R {Ri:.1f}</text>')
    o.append(f'<text class="pn" x="{f(cx)}" y="{f(cy+Ri-12)}" text-anchor="middle">ARC {math.degrees(th):.1f}° + LAP</text>')
    ys = [P(r, a)[1] for r in (Ri - BLEED, Ro + BLEED) for a in (a0, a1 + lap, 0)]
    vh = max(ys) + 30
    vw = 2 * cx
    vy = min(ys) - 26
    return (f'<svg class="arx-dl" viewBox="0 {f(vy)} {f(vw)} {f(vh-vy)}" role="img" aria-label="Flat dieline of the 12 oz cup wrap: an arc of {math.degrees(th):.1f} degrees between radius {Ri:.1f} and {Ro:.1f} mm, slant height {s:.1f} mm, plus a 10 mm seam lap and 3 mm bleed; Caribe band on the lower 42 percent">'
            + ''.join(o) + '</svg>'), dict(s=s, Ro=Ro, Ri=Ri, deg=math.degrees(th))


if __name__ == '__main__':
    c, info = cup_svg()
    print(bag_svg()); print(c); print('<!--', info, '-->')
