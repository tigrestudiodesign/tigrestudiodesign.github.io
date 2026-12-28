"""Post step for tools/lattice_gradiente_light.py renders: soft highlight knee (224 -> max 244) and webp export (b158)."""
import sys, numpy as np
from PIL import Image
def knee(p, out):
    a = np.asarray(Image.open(p).convert('RGB')).astype(float)
    k = 224.0; top = 244.0
    m = a > k; a[m] = k + (top - k) * (1 - np.exp(-(a[m] - k) / (top - k)))
    a = np.clip(a, 0, 255).astype('uint8'); im = Image.fromarray(a)
    im.save(out, 'WEBP', quality=88, method=6)
    print(out, im.size, 'white', int((a.min(2) >= 250).sum()), 'max', a.max())
R = '/home/claude/tigrestudiodesign.github.io/lattice-textiles/img/'
knee('/tmp/lab07/row.png', R + 'r07_v2.webp')
for w in ('SIGNAL', 'GLACIER', 'OXIDE'): knee(f'/tmp/lab07/card_{w}.png', R + f'r07_v2_{w.lower()}.webp')
