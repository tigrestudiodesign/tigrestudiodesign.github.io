"""Composite the transparent SOFT SYSTEMS EVO make-stack render onto a soft vertical paper-grey gradient and save webp.
python3 tools/softevo_make_comp.py IN.png OUT.webp [top_hex bottom_hex]"""
import sys, numpy as np
from PIL import Image
a=Image.open(sys.argv[1]).convert('RGBA'); W,H=a.size
top=sys.argv[3] if len(sys.argv)>3 else 'C9C6C0'; bot=sys.argv[4] if len(sys.argv)>4 else 'E4E1DB'
h=lambda x:np.array([int(x[i:i+2],16) for i in (0,2,4)],float)
t=np.linspace(0,1,H)[:,None]; t=t*t*(3-2*t)
g=(h(top)*(1-t)+h(bot)*t)[:,None,:].repeat(W,1)
yy,xx=np.mgrid[0:H,0:W]; v=1-0.10*(((xx-W/2)/(W/2))**2+((yy-H*0.55)/(H*0.8))**2)   # gentle vignette
g=g*v[...,None]
bg=Image.fromarray(np.clip(g,0,255).astype('uint8'),'RGB').convert('RGBA')
out=Image.alpha_composite(bg,a).convert('RGB'); out.save(sys.argv[2],'WEBP',quality=88,method=6); print(sys.argv[2],out.size)
