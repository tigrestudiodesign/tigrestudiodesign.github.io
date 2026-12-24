"""Composite transparent Cycles frames (shadow catcher) onto the paper gradient: python3 irbis_comp.py frames*.png"""
import sys,glob,numpy as np
from PIL import Image
def bg(w,h):
    y,x=np.mgrid[0:h,0:w]; cx,cy=w*.5,h*.62
    r=np.sqrt(((x-cx)/w)**2+((y-cy)/h*0.8)**2)
    top=np.array([0xC9,0xC7,0xC2]); mid=np.array([0xE6,0xE3,0xDD])
    t=np.clip(r/0.75,0,1)[...,None]; return (mid*(1-t)+top*t)
for f in sys.argv[1:]:
    im=np.asarray(Image.open(f).convert('RGBA')).astype(float)/255
    h,w=im.shape[:2]; B=bg(w,h)/255; a=im[...,3:4]
    o=im[...,:3]*a+B*(1-a)   # premult? Blender saves straight alpha; shadow catcher -> black with alpha
    Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)).save(f.replace('.png','_c.png'))
