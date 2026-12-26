"""TG-3 hero · tone (Dec 26 2026): scene-linear EXR from tools/tg3_hero_light.py -> sRGB PNG.
Same as Blender's Standard view (exposure EXPO stops, sRGB curve) up to a knee; above it a soft shoulder rolls the
highlights (strip-rim lines, knurl, bar) off toward ~0.96 instead of clipping to white, so the edge lines keep a gradient.
Colours below the knee (the brand amber, graphite, the wall) are untouched.
usage: python3.11 tools/tg3_hero_tone.py in.exr out.png   env EXPO (default -0.9), KNEE (display value, default 0.80)
"""
import sys, os
import numpy as np
import bpy
from PIL import Image
src, out = sys.argv[1:3]
EXPO = float(os.environ.get('EXPO', -.9)); KNEE = float(os.environ.get('KNEE', .80)); TOP = .965
im = bpy.data.images.load(src); w, h = im.size
px = np.empty(w*h*4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1, :, :3] * 2**EXPO
px = np.clip(px, 0, None)
srgb = np.where(px <= .0031308, px*12.92, 1.055*np.power(px, 1/2.4) - .055)
over = srgb > KNEE
span = TOP - KNEE
srgb = np.where(over, KNEE + span*(1 - np.exp(-(srgb-KNEE)/span)), srgb)
Image.fromarray((np.clip(srgb, 0, 1)*255 + .5).astype(np.uint8)).save(out)
print('DONE', out, 'max', srgb.max())
