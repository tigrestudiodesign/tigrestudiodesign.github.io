"""Make make_film.py captions safe at 390 px: split cues longer than MAXC characters in time (at a sentence or
clause break, time shared by length), wrap each cue to two lines of at most WRAP characters, add line:82%.
usage: python3 tools/film/vtt_wrap.py in.vtt out.vtt [MAXC=84] [WRAP=44]"""
import sys, re, textwrap
src, dst = sys.argv[1], sys.argv[2]
MAXC = int(sys.argv[3]) if len(sys.argv) > 3 else 84
WRAP = int(sys.argv[4]) if len(sys.argv) > 4 else 44
def ts(s): h, m, x = s.split(':'); return int(h) * 3600 + int(m) * 60 + float(x)
def fmt(t): return '%02d:%02d:%06.3f' % (int(t // 3600), int(t % 3600 // 60), t % 60)
cues = []
for blk in open(src).read().strip().split('\n\n')[1:]:
    ls = blk.strip().split('\n'); tl = [l for l in ls if '-->' in l][0]
    a, b = [ts(x.strip().split(' ')[0]) for x in tl.split('-->')]
    cues.append((a, b, ' '.join(ls[ls.index(tl) + 1:])))
def split(text):
    if len(text) <= MAXC: return [text]
    best = None
    for pat, w in ((r'[.?!] ', 0.0), (r'[:;] ', 0.15), (r', ', 0.3), (r' ', 0.45)):   # prefer sentence breaks
        for m in re.finditer(pat, text):
            k = m.end(); score = abs(k - len(text) / 2) / len(text) + w
            if min(k, len(text) - k) < 18: continue
            if best is None or score < best[0]: best = (score, k)
    if best is None: return [text]
    return split(text[:best[1]].strip()) + split(text[best[1]:].strip())
out = ['WEBVTT', '']; n = 0
for a, b, text in cues:
    parts = split(text); tot = sum(len(p) for p in parts); t = a
    for p in parts:
        e = t + (b - a) * len(p) / tot; n += 1
        lines = textwrap.wrap(p, WRAP)
        if len(lines) > 2: lines = textwrap.wrap(p, (len(p) + 1) // 2 + 4)
        out += [str(n), '%s --> %s line:82%%' % (fmt(t), fmt(e))] + lines + ['']
        t = e
open(dst, 'w').write('\n'.join(out))
print('cues', n)
