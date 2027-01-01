"""TG-3 hero · tone (Dec 26 2026): scene-linear EXR from tools/tg3_hero_light.py -> sRGB PNG.
Same as Blender's Standard view (exposure EXPO stops, sRGB curve) up to a knee; above it a soft shoulder rolls the
highlights (strip-rim lines, knurl, bar) off toward ~0.96 instead of clipping to white, so the edge lines keep a gradient.
Colours below the knee (the brand amber, graphite, the wall) are untouched.
usage: python3.11 tools/tg3_hero_tone.py in.exr out.png   env EXPO (default -0.9), KNEE (display value, default 0.80), LUMKNEE=1 keeps hue in highlights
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
span = TOP - KNEE
if os.environ.get('HOTCLIP'):
    # Dec 31 (BASECAMP b250): soft knee on the lit product, but light sources (display value well above 1: the lantern
    # tube, LEDs) clip per channel like Blender's Standard view, so a warm glow stays warm pale yellow instead of being
    # rolled toward neutral white; blend between 1.15 and 1.8 of the brightest channel
    m = srgb.max(2, keepdims=True)
    soft = np.where(srgb > KNEE, KNEE + span*(1 - np.exp(-(srgb-KNEE)/span)), srgb)
    t = np.clip((m - 1.15)/(1.8 - 1.15), 0, 1)
    # HOTEXPO: the light sources are clipped at their own exposure (e.g. the earlier render's), so lifting the product
    # does not also bleach the glow toward white
    ph = px * 2**(float(os.environ.get('HOTEXPO', EXPO)) - EXPO)
    hot = np.clip(np.where(ph <= .0031308, ph*12.92, 1.055*np.power(ph, 1/2.4) - .055), 0, 1)
    srgb = soft*(1-t) + hot*t
elif os.environ.get('LUMKNEE'):
    # Dec 31 (BASECAMP b250): roll off the brightest channel instead of each channel, then scale all three by the same
    # factor, so saturated highlights (a warm lantern glow, orange plates) keep their hue instead of bleaching to white
    m = srgb.max(2, keepdims=True); mk = np.where(m > KNEE, KNEE + span*(1 - np.exp(-(m-KNEE)/span)), m)
    srgb = srgb * np.where(m > 0, mk/np.maximum(m, 1e-6), 1)
else:
    over = srgb > KNEE
    srgb = np.where(over, KNEE + span*(1 - np.exp(-(srgb-KNEE)/span)), srgb)
Image.fromarray((np.clip(srgb, 0, 1)*255 + .5).astype(np.uint8)).save(out)
print('DONE', out, 'max', srgb.max())
