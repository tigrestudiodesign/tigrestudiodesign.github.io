"""b186: linear EXR from tools/jv_cutkit_render.py (JV_EXR=1) -> sRGB with a soft highlight knee, cropped, as webp/png.
Same exposure as the Standard view (2**EXP), sRGB curve, and display values above KNEE eased toward 1.0 so the paper
tricot and foam keep their edge detail instead of clipping. usage: python3 tools/jv_knee.py IN.exr OUT EXP KNEE x0,y0,x1,y1"""
import sys, numpy as np, OpenEXR, Imath
from PIL import Image
f, out, exp, knee, box = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), tuple(map(int, sys.argv[5].split(',')))
e = OpenEXR.InputFile(f); dw = e.header()['dataWindow']; W, H = dw.max.x - dw.min.x + 1, dw.max.y - dw.min.y + 1
ch = [np.frombuffer(e.channel(c, Imath.PixelType(Imath.PixelType.FLOAT)), np.float32).reshape(H, W) for c in 'RGB']
lin = np.clip(np.dstack(ch) * 2 ** exp, 0, None)
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
hi = srgb > knee; r = 1 - knee
srgb = np.where(hi, knee + r * (1 - np.exp(-(srgb - knee) / r)), srgb)
img = Image.fromarray((np.clip(srgb, 0, 1) * 255 + .5).astype(np.uint8)).crop(box)
img.save(out, **({'quality': 90, 'method': 6} if out.endswith('.webp') else {}))
a = np.asarray(img).astype(int); print('clip% of frame', round((a.max(2) >= 250).mean() * 100, 2))
