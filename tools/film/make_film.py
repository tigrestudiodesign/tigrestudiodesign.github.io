"""Tigre Studio project films: one storyboard JSON -> narrated, captioned MP4 in the house style of the
UNIT 1024 films (Robot Perforation): ink/paper cards, TIGRE STUDIO top left, chapter label top right,
heavy ALL-CAPS headline, micro-type footer, the same synthetic British English voice (Kokoro bf_emma),
a quiet generated ambient score ducked under the narration, and WebVTT captions.

Every picture in a film is a render or drawing of the project's own geometry (stills from the page or
frame sequences rendered for the film). No generated imagery.

usage: python3 tools/film/make_film.py STORYBOARD.json OUTDIR
needs: pip kokoro-onnx soundfile fonttools brotli; kokoro-v1.0.onnx + voices-v1.0.bin in $KOKORO_DIR
       (github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0); ffmpeg.
writes OUTDIR/film.mp4 (1280x720, H.264 + AAC), film.jpg (poster), film.vtt, film_voice.wav, script.txt

storyboard: {"project": "...", "repo": "/abs/repo", "footer": "...", "voice": "bf_emma", "speed": 0.95,
  "scenes": [{"label": "01 · WHY", "theme": "dark"|"light", "line": "narration", "head": "HEADLINE",
              "sub": "small mono line", "img": "path rel. to repo" | ["a.webp","b.webp"] (crossfade),
              "caps": ["SIGNAL","CAÑA","PAPEL"] (one per crossfade image), "frames": "/abs/glob_*.png",
              "layout": "right"|"full"|"type"|"title"|"end", "move": "in"|"out"|"left"|"none",
              "head_top": true (full layout: headline at the top, so a poster frame keeps it clear of the controls),
              "bullets": ["..."], "hold": 1.0}]}
"""
import sys, os, json, glob, math, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SB = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
REPO = SB.get('repo', os.getcwd()); W, H, FPS = 1280, 720, 24
INK, PAPER, HOT, DIM, DIMD = (11, 11, 12), (242, 238, 230), (255, 90, 31), (120, 116, 108), (150, 146, 138)
FD = os.environ.get('FILM_FONTS', '/tmp/ff')


def font_files():
    os.makedirs(FD, exist_ok=True)
    from fontTools.ttLib import TTFont
    for src, dst in [('fonts/InterDisplay-Black.woff2', 'InterDisplay-Black.ttf'), ('fonts/InterDisplay-Bold.woff2', 'InterDisplay-Bold.ttf'),
                     ('fonts/JetBrainsMono-400.woff2', 'JBM-400.ttf'), ('fonts/JetBrainsMono-700.woff2', 'JBM-700.ttf'),
                     ('fonts/ts/inter-latin-500-normal.woff2', 'Inter-500.ttf')]:
        if not os.path.exists(f'{FD}/{dst}'):
            t = TTFont(f'{REPO}/{src}'); t.flavor = None; t.save(f'{FD}/{dst}')


font_files()
F = lambda n, s: ImageFont.truetype(f'{FD}/{n}.ttf', s)
HEAD, HEADB, MONO, MONOB, BODY = 'InterDisplay-Black', 'InterDisplay-Bold', 'JBM-400', 'JBM-700', 'Inter-500'

# ---------------------------------------------------------------- voice
KD = os.environ.get('KOKORO_DIR', '/tmp/kok')
from kokoro_onnx import Kokoro
import soundfile as sf
kok = Kokoro(f'{KD}/kokoro-v1.0.onnx', f'{KD}/voices-v1.0.bin')
SR = 24000; voice = SB.get('voice', 'bf_emma'); speed = SB.get('speed', 0.95)
PAD_IN, PAD_OUT = 0.7, 0.9
clips, durs = [], []
for sc in SB['scenes']:
    if sc.get('line'):
        a, sr = kok.create(sc['line'], voice=voice, speed=speed, lang='en-gb'); assert sr == SR
        a = a.astype(np.float32)
    else:
        a = np.zeros(0, np.float32)
    clips.append(a)
    d = max(sc.get('min', 3.0), len(a) / SR + PAD_IN + PAD_OUT) + sc.get('hold', 0)
    durs.append(d)
starts = np.concatenate([[0], np.cumsum(durs)[:-1]]); TOTAL = float(sum(durs)); NFR = int(math.ceil(TOTAL * FPS))
voice_track = np.zeros(int(TOTAL * SR) + SR, np.float32); cues = []
for sc, a, t0 in zip(SB['scenes'], clips, starts):
    if len(a):
        i = int((t0 + PAD_IN) * SR); voice_track[i:i + len(a)] += a
        cues.append((t0 + PAD_IN, t0 + PAD_IN + len(a) / SR, sc.get('cap', sc['line'])))  # cap: caption text when the spoken line spells a name out
voice_track /= max(1e-6, np.abs(voice_track).max()) / 0.85

# ---------------------------------------------------------------- score: soft pad + low pulse, ducked under the voice
t = np.arange(len(voice_track)) / SR
chords = [(110.0, 164.81, 220.0, 277.18), (98.0, 146.83, 196.0, 246.94), (87.31, 130.81, 174.61, 220.0), (98.0, 146.83, 196.0, 293.66)]
pad = np.zeros_like(t); seg = 8.0
for k, ch in enumerate(chords * int(TOTAL // (seg * 4) + 2)):
    a0 = k * seg; m = (t >= a0 - 2) & (t < a0 + seg + 2)
    if not m.any():
        continue
    env = np.clip((t[m] - (a0 - 2)) / 2, 0, 1) * np.clip(((a0 + seg + 2) - t[m]) / 2, 0, 1)
    for f in ch:
        pad[m] += env * (np.sin(2 * np.pi * f * t[m]) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t[m])) / len(ch)
pulse = np.sin(2 * np.pi * 55 * t) * np.exp(-((t % 2.0) / 0.35)) * 0.5
score = 0.6 * pad + 0.4 * pulse
lp = np.exp(-2 * np.pi * 900 / SR); y = np.zeros_like(score); acc = 0.0
for i in range(0, len(score)):  # one-pole low-pass, keeps it soft
    acc = (1 - lp) * score[i] + lp * acc; y[i] = acc
score = y / max(1e-6, np.abs(y).max())
envv = np.convolve(np.abs(voice_track), np.ones(int(0.25 * SR)) / int(0.25 * SR), 'same')
duck = 1 - 0.65 * np.clip(envv / 0.08, 0, 1)
fade = np.clip(t / 2.0, 0, 1) * np.clip((TOTAL - t) / 2.5, 0, 1)
mix = voice_track + 0.16 * score * duck * fade
mix /= max(1.0, np.abs(mix).max() / 0.95)
sf.write(f'{OUT}/film_audio.wav', mix, SR); sf.write(f'{OUT}/film_voice.wav', voice_track, SR)


def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60); return f'{int(h):02d}:{int(m):02d}:{s:06.3f}'


with open(f'{OUT}/film.vtt', 'w') as f:
    f.write('WEBVTT\n\n')
    for i, (a, b, l) in enumerate(cues, 1):
        f.write(f'{i}\n{ts(a)} --> {ts(b)}\n{l}\n\n')
open(f'{OUT}/script.txt', 'w').write('\n'.join(f'[{ts(a)}] {l}' for a, b, l in cues) + '\n')

# ---------------------------------------------------------------- pictures
cache = {}


def load(p):
    if p not in cache:
        cache[p] = Image.open(p if p.startswith('/') else f'{REPO}/{p}').convert('RGB')
    return cache[p]


def ease(u): return u * u * (3 - 2 * u)


def fit(im, bw, bh, z=1.0, px=0.5, py=0.5, cover=False):
    s = (max if cover else min)(bw / im.width, bh / im.height) * z
    r = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    canvas = Image.new('RGB', (bw, bh)); x = int((bw - r.width) * px); y = int((bh - r.height) * py)
    return r, x, y


def wrap(d, text, fnt, maxw):
    words, lines, cur = text.split(), [], ''
    for w_ in words:
        tst = (cur + ' ' + w_).strip()
        if d.textlength(tst, font=fnt) <= maxw:
            cur = tst
        else:
            lines.append(cur); cur = w_
    lines.append(cur); return lines


def chrome(d, sc, dark, idx, n):
    fg = PAPER if dark else INK; dim = DIMD if dark else DIM
    d.text((40, 32), 'TIGRE STUDIO', font=F(MONOB, 13), fill=fg); d.line((40, 52, 64, 52), fill=HOT, width=2)
    lab = sc.get('label', ''); d.text((W - 40 - d.textlength(lab, font=F(MONO, 12)), 33), lab, font=F(MONO, 12), fill=dim)
    foot = SB.get('footer', ''); d.text((40, H - 34), foot, font=F(MONO, 10), fill=dim)
    pg = f'{idx:02d} / {n - 1:02d}'; d.text((W - 40 - d.textlength(pg, font=F(MONO, 11)), H - 35), pg, font=F(MONO, 11), fill=dim)  # 00-based, like the scene labels


def spectrum(base, y, h=6):
    cols = [(46, 92, 255), (120, 60, 220), (220, 40, 120), (255, 90, 31), (255, 176, 0), (255, 90, 31), (220, 40, 120), (120, 60, 220), (46, 92, 255)]
    xs = np.linspace(0, len(cols) - 1, W); arr = np.zeros((h, W, 3), np.uint8)
    for x in range(W):
        i = int(xs[x]); f = xs[x] - i; j = min(i + 1, len(cols) - 1)
        arr[:, x] = [int(cols[i][c] * (1 - f) + cols[j][c] * f) for c in range(3)]
    base.paste(Image.fromarray(arr), (0, y))


def picture(sc, u):
    """the scene's image at progress u (0..1) as (Image, x, y) inside its box"""
    lay = sc.get('layout', 'right'); move = sc.get('move', 'in')
    bw, bh = (W, H) if lay == 'full' else (int(W * 0.60), H - 150)
    z = {'in': 1.0 + 0.07 * ease(u), 'out': 1.07 - 0.07 * ease(u)}.get(move, 1.0)
    px = 0.5 + (0.04 - 0.08 * ease(u) if move == 'left' else 0)
    if sc.get('frames'):
        fr = sorted(glob.glob(sc['frames'])); q = u * (len(fr) - 1); i0 = int(q); i1 = min(len(fr) - 1, i0 + 1)
        im = load(fr[i0]) if i1 == i0 else Image.blend(load(fr[i0]), load(fr[i1]), q - i0)  # blend neighbours: smooth at 8-12 rendered fps
        return fit(im, bw, bh, 1.0, cover=(lay == 'full')), None
    imgs = sc['img'] if isinstance(sc['img'], list) else [sc['img']]
    if len(imgs) == 1:
        return fit(load(imgs[0]), bw, bh, z, px, cover=(lay == 'full')), None
    k = len(imgs); pos = u * k; i = min(k - 1, int(pos)); f = pos - i
    a = fit(load(imgs[i]), bw, bh, 1.0)
    blend = None
    if i + 1 < k and f > 0.78:
        b = fit(load(imgs[i + 1]), bw, bh, 1.0); blend = (b, (f - 0.78) / 0.22)
    return a, (blend, i if (blend is None or blend[1] < 0.5) else i + 1)


def frame(n):
    tt = n / FPS; si = int(np.searchsorted(starts, tt, side='right') - 1); sc = SB['scenes'][si]
    u = (tt - starts[si]) / durs[si]; dark = sc.get('theme', 'light') == 'dark'
    bg = INK if dark else PAPER; fg = PAPER if dark else INK; dim = DIMD if dark else DIM
    im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im); lay = sc.get('layout', 'right')
    # grid backdrop
    gc = (24, 24, 26) if dark else (232, 227, 217)
    for x in range(0, W, 40):
        d.line((x, 0, x, H), fill=gc)
    for y in range(0, H, 40):
        d.line((0, y, W, y), fill=gc)
    a_in = ease(min(1, u * durs[si] / 0.6))  # text fade-in over 0.6 s
    if lay in ('right', 'full') and (sc.get('img') or sc.get('frames')):
        (pic, ex) = picture(sc, u)
        r, x, y = pic
        if lay == 'full':
            im.paste(r, (x, y))
            if sc.get('head'):
                g = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(g)
                for yy in range(H):
                    v = (H * 0.55 - yy) / (H * 0.55) if sc.get('head_top') else (yy - H * 0.45) / (H * 0.55)
                    gd.line((0, yy, W, yy), fill=int(200 * max(0, v)))
                if sc.get('grad_left'):  # keep the type scrim off a product framed right of centre: fade it out from grad_left[0] to [1] (fractions of W)
                    x0, x1 = sc['grad_left']; hx = np.clip((x1 * W - np.arange(W)) / max(1, (x1 - x0) * W), 0, 1)
                    g = Image.fromarray((np.asarray(g, np.float32) * hx[None, :]).astype(np.uint8))
                im.paste(Image.new('RGB', (W, H), INK), (0, 0), g); fg = PAPER; dark = True
        else:
            bx, by = int(W * 0.37), 75
            if ex and ex[0]:
                (rb, xb, yb), f = ex[0]
                tile = Image.new('RGB', (int(W * .60), H - 150), bg); tile.paste(r, (x, y))
                tile2 = Image.new('RGB', tile.size, bg); tile2.paste(rb, (xb, yb))
                im.paste(Image.blend(tile, tile2, f), (bx, by))
            else:
                im.paste(r, (bx + x, by + y))
            if sc.get('caps') and ex:
                cap = sc['caps'][ex[1]]
                d.text((bx + 8, H - 98), cap, font=F(MONOB, 14), fill=HOT)
        d = ImageDraw.Draw(im)
    tl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
    col = lambda c: (*c, int(255 * a_in))
    if lay == 'title':
        spectrum(im, H // 2 + 120)
        td.text((40, 230), sc.get('kicker', ''), font=F(MONO, 16), fill=col(HOT))
        hs = 132
        while hs > 72 and td.textlength(sc['head'], font=F(HEAD, hs)) > W - 80: hs -= 4   # long names shrink to fit the 1280 frame
        td.text((36, 262 + (132 - hs) * .6), sc['head'], font=F(HEAD, hs), fill=col(fg))
        if sc.get('sub'):
            td.text((40, 420), sc['sub'], font=F(MONOB, 18), fill=col(dim))
    elif lay == 'end':
        spectrum(im, H - 80)
        hs = 120
        while hs > 72 and td.textlength(sc['head'], font=F(HEAD, hs)) > W - 120: hs -= 4
        hw = td.textlength(sc['head'], font=F(HEAD, hs)); td.text(((W - hw) / 2, 250 + (120 - hs) * .6), sc['head'], font=F(HEAD, hs), fill=col(fg))
        sw = td.textlength(sc.get('sub', ''), font=F(MONOB, 16)); td.text(((W - sw) / 2, 400), sc.get('sub', ''), font=F(MONOB, 16), fill=col(dim))
    elif lay == 'type':
        lines = wrap(td, sc['head'], F(HEAD, 76), W - 200); y0 = H / 2 - len(lines) * 42
        for i, l in enumerate(lines):
            lw = td.textlength(l, font=F(HEAD, 76)); td.text(((W - lw) / 2, y0 + i * 84), l, font=F(HEAD, 76), fill=col(HOT if i == len(lines) - 1 and sc.get('hot_last') else fg))
        if sc.get('sub'):
            sw = td.textlength(sc['sub'], font=F(MONO, 15)); td.text(((W - sw) / 2, y0 + len(lines) * 84 + 18), sc['sub'], font=F(MONO, 15), fill=col(dim))
    else:
        if lay == 'full':
            hx, hy, mw = 40, (96 if sc.get('head_top') else H - 220), W - 80; hs = 58  # head_top: headline clear of the player's controls
        else:
            hx, hy, mw = 40, 170, int(W * 0.33) - 20; hs = 50
        lines = wrap(td, sc.get('head', ''), F(HEAD, hs), mw)
        for i, l in enumerate(lines):
            td.text((hx, hy + i * (hs + 4)), l, font=F(HEAD, hs), fill=col(fg))
        yb = hy + len(lines) * (hs + 4) + 14
        if sc.get('sub'):
            for l in wrap(td, sc['sub'], F(MONO, 14), mw):
                if lay == 'full':  # over a full-bleed picture: paper type on an ink plate, so the sub reads at 390
                    lw_ = td.textlength(l, font=F(MONOB, 15))
                    td.rectangle((hx - 6, yb - 4, hx + lw_ + 6, yb + 19), fill=(*INK, int(225 * a_in)))
                    td.rectangle((hx - 6, yb - 4, hx - 3, yb + 19), fill=col(HOT))
                    td.text((hx + 2, yb), l, font=F(MONOB, 15), fill=col(PAPER)); yb += 26
                else:
                    td.text((hx, yb), l, font=F(MONO, 14), fill=col(HOT)); yb += 20
            yb += 10
        for b in sc.get('bullets', []):
            td.rectangle((hx, yb + 7, hx + 6, yb + 13), fill=col(HOT))
            for j, l in enumerate(wrap(td, b, F(BODY, 17), mw - 20)):
                td.text((hx + 18, yb), l, font=F(BODY, 17), fill=col(fg)); yb += 24
            yb += 8
    im.paste(tl, (0, 0), tl); d = ImageDraw.Draw(im)
    chrome(d, sc, dark if lay != 'full' or sc.get('head') else sc.get('theme') == 'dark', si, len(SB['scenes']))
    # cross-fade between scenes (0.35 s)
    return im


tmp = f'{OUT}/_v.mp4'
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
prev_last = None; XF = int(0.35 * FPS); poster_done = False
bounds = set(int(s * FPS) for s in starts[1:])
buf = []
for n in range(NFR):
    fr = frame(n)
    # dissolve into each new scene
    near = [b for b in bounds if 0 <= n - b < XF]
    if near and prev_last is not None:
        k = (n - near[0] + 1) / XF; fr = Image.blend(prev_last, fr, k)
    if (n + 1) in bounds:
        prev_last = fr
    p.stdin.write(fr.tobytes())
    si_ = int(np.searchsorted(starts, n / FPS, side='right') - 1)
    if not poster_done and SB['scenes'][si_].get('poster') and n / FPS > starts[si_] + durs[si_] * SB['scenes'][si_].get('poster_at', 0.6):  # poster_at: pick a still moment (frames scenes blend neighbours while moving)
        fr.save(f'{OUT}/film.jpg', quality=88); poster_done = True
if not poster_done:
    fr.save(f'{OUT}/film.jpg', quality=88)
p.stdin.close(); p.wait()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-i', f'{OUT}/film_audio.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k',
                '-shortest', '-movflags', '+faststart', f'{OUT}/film.mp4'], check=True)
os.remove(tmp)
print('FILM', f'{OUT}/film.mp4', round(TOTAL, 1), 's', len(cues), 'lines')
