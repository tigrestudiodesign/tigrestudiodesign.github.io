import numpy as np
from PIL import Image
R='/home/claude/tigrestudiodesign.github.io/lattice-textiles/img/'
def knee(a):
    a=a.astype(float); k=224.0; top=244.0; m=a>k
    a[m]=k+(top-k)*(1-np.exp(-(a[m]-k)/(top-k))); return np.clip(a,0,255).astype('uint8')
def save(a,out):
    im=Image.fromarray(a); im.save(out,'WEBP',quality=88,method=6)
    import os; print(out,im.size,'white',int((a.min(2)>=250).sum()),'max',a.max(),os.path.getsize(out)//1024,'KB')
W=['SIGNAL','GLACIER','OXIDE']
for w in W: save(knee(np.asarray(Image.open(f'/tmp/lab07/card_{w}.png').convert('RGB'))),R+f'r07_v3_{w.lower()}.webp')
tiles=[knee(np.asarray(Image.open(f'/tmp/lab07/tile_{w}.png').convert('RGB'))) for w in W]
gap=np.full((654,8,3),11,np.uint8)
row=np.concatenate([tiles[0],gap,tiles[1],gap,tiles[2]],1); save(row,R+'r07_v3.webp')
