"""Node Kit colourway renders: linear EXR -> webp with the Standard (sRGB) transform and a soft highlight knee.
Below the knee the pixels are untouched, so the lit hex of every part reads as in the builder; only values above
it roll off toward white instead of clipping (the lit side of the cream frame, chrome glints).
usage: /usr/bin/python3.11 tools/nodekit_cw_tone.py in.exr out.webp [exposure_stops knee]
"""
import sys
import numpy as np
import bpy
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
EXP = float(sys.argv[3]) if len(sys.argv) > 3 else -2.75
K = float(sys.argv[4]) if len(sys.argv) > 4 else .55
C = float(sys.argv[5]) if len(sys.argv) > 5 else .95   # ceiling (linear): ~249 in sRGB, so nothing clips flat

img = bpy.data.images.load(src)
w, h = img.size
a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3] * (2 ** EXP)
m = a.max(axis=2, keepdims=True)
r = np.where(m > K, K + (C - K) * (1 - np.exp(-(m - K) / (C - K))), m)
a = a * np.where(m > 1e-6, r / np.maximum(m, 1e-6), 1)
a = np.clip(a, 0, 1)
s = np.where(a <= .0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - .055)
im = Image.fromarray((s * 255 + .5).astype(np.uint8))
im.save(out, 'WEBP', quality=88, method=6)
q = np.asarray(im)
print(out, im.size, 'px>=250 %.3f%%' % ((q.max(axis=2) >= 250).mean() * 100))
