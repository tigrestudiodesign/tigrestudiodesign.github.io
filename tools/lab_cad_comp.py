"""usage: python3 comp.py <dir> <accent> <no> [still.png k]  -> <dir>/x.mp4 + poster.jpg"""
import sys,json,subprocess,numpy as np,cv2,OpenEXR,cairocffi as cairo
D,AC=sys.argv[1:3];M=json.load(open(D+'/meta.json'));W,H=M['W'],M['H'];XL,XR,YB,YT=M['rect'];pm=M['pm'];G=[]
def srgb(a):return np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-6,None)**(1/2.4)-.055)
for i,g in enumerate(M['groups']):
    ch=OpenEXR.File(f'{D}/g{i}.exr').parts[0].channels;ks=list(ch);
    c=[k for k in ks if 'Combined' in k][0];z=[k for k in ks if k.endswith('Depth.Z') or k.endswith('.Z')or 'Depth' in k][0]
    px=ch[c].pixels.astype('f4');Z=ch[z].pixels.astype('f4');Z=Z if Z.ndim==2 else Z[...,0];a=np.clip(px[...,3],0,1)
    L_=np.clip(px[...,:3],0,None)/np.maximum(a,.02)[...,None]*2**M.get('expo',0);L_=np.where(L_<.55,L_,.55+.45*(1-np.exp(-(L_-.55)/.45)));rgb=srgb(L_).clip(0,1)*a[...,None];G.append(dict(rgb=rgb,a=a,z=(lambda q:np.where(a>.5,q,np.where(a>.004,cv2.erode(q,np.ones((5,5),'u1')),1e9)))(np.where(a>.5,Z*100,1e9).astype('f4')),g=g))   # premultiplied
import os
V=np.array(M['V']);
if os.path.exists(D+'.over'):
    for i,(dx,dy,dz,*pf) in json.load(open(D+'.over')).items():d=np.array([dx,dy,dz]);M['groups'][int(i)]['d']=[float(d@np.array(M[k])) for k in 'RUV'];g_=M['groups'][int(i)];g_['pin']=[g_['x0']+g_['w']/pm-1,g_['y1']-g_['h']/pm*pf[0]] if pf else g_['pin']
def fit_(e):
    x0=min(g['x0']+g['d'][0]*e for g in M['groups']);x1=max(g['x0']+g['w']/pm+g['d'][0]*e for g in M['groups']);y1=max(g['y1']+g['d'][1]*e for g in M['groups']);y0=min(g['y1']-g['h']/pm+g['d'][1]*e for g in M['groups'])
    return [(x0+x1)/2,(y0+y1)/2,max((x1-x0)/(XR-XL),(y1-y0)/(YT-YB)*W/H)]
M['A'],M['B']=fit_(0),fit_(1);SUF=os.environ.get('SUF','')
hexc=lambda h:[int(h[i:i+2],16)/255 for i in(1,3,5)]
def frame(k):
    e=k*k*(3-2*k);f=[M['A'][j]+(M['B'][j]-M['A'][j])*e for j in range(3)]
    s=W/f[2]                                   # px/mm in the picture
    mid_=(XL+XR)/2;mid_=.5+(mid_-.5)*np.clip(e*1.6,0,1);cx=f[0]+(.5-mid_)*f[2];cy=f[1]+(.5-(YB+YT)/2)*f[2]*H/W
    CW,CH=int(f[2]*pm),int(f[2]*H/W*pm);sc=min(1,1.9*W/CW);
    col=np.zeros((CH,CW,3),'f4');al=np.zeros((CH,CW),'f4');zb=np.full((CH,CW),1e9,'f4');ox,oy=cx-f[2]/2,cy+f[2]*H/W/2
    for q in G:
        g=q['g'];X=int(round((g['x0']+g['d'][0]*e-ox)*pm));Y=int(round((oy-g['y1']-g['d'][1]*e)*pm));h,w=q['a'].shape
        x0,y0,x1,y1=max(X,0),max(Y,0),min(X+w,CW),min(Y+h,CH)
        if x1<=x0 or y1<=y0:continue
        S=np.s_[y0-Y:y1-Y,x0-X:x1-X];T=np.s_[y0:y1,x0:x1];z=q['z'][S]-g['d'][2]*e;a=q['a'][S];r=q['rgb'][S]
        fr=(z<zb[T])[...,None];A=a[...,None];ov=r+col[T]*(1-A);B=al[T][...,None];un=col[T]+r*(1-B)
        col[T]=np.where(fr,ov,un);al[T]=np.where(fr[...,0],a+al[T]*(1-a),al[T]+a*(1-al[T]));zb[T]=np.minimum(zb[T],z)
    # soft contact shade from depth
    w4,h4=CW//4,CH//4;zz=np.where(zb>1e8,np.nan,zb);far=np.nanmax(zz);zs=cv2.resize(np.nan_to_num(zz,nan=far+400),(w4,h4),interpolation=cv2.INTER_AREA);ao=0
    for sg,wt in((3,.5),(9,.5)):
        d=zs-cv2.GaussianBlur(np.minimum(zs,zs.max()),(0,0),sg*pm/3);ao=ao+wt*np.clip(d/22,0,1)
    ao=np.where(cv2.resize((zb<1e8).astype('f4'),(w4,h4),interpolation=cv2.INTER_AREA)>.05,ao,0)*(cv2.resize((zb<1e8).astype('f4'),(w4,h4),interpolation=cv2.INTER_AREA)>.98)
    ao=cv2.resize(cv2.GaussianBlur(cv2.dilate(ao.astype('f4'),np.ones((3,3),'u1')),(0,0),1.1),(CW,CH),interpolation=cv2.INTER_CUBIC);col*=(1-.62*np.clip(ao,0,1))[...,None]
    im=cv2.resize(col,(W,H),interpolation=cv2.INTER_AREA);aa=cv2.resize(al,(W,H),interpolation=cv2.INTER_AREA)
    pins=[((g['pin'][0]+g['d'][0]*e-ox)*s,(oy-g['pin'][1]-g['d'][1]*e)*s) for g in M['groups']]
    return im,aa,pins
A0=hexc(AC)
def deco(im,aa,pins,k):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);c=cairo.Context(sf);c.set_source_rgb(0,0,0);c.paint();u=W/860
    c.set_source_rgb(.105,.105,.105);c.set_line_width(u)
    for i in range(-60,120):
        x=i*40*u;c.move_to(x,0);c.line_to(x+H*1.732,H);c.move_to(x+400*u,0);c.line_to(x+400*u-H*1.732,H)
    c.stroke()
    b=np.ndarray((H,W,4),'u1',sf.get_data(),strides=(H and sf.get_stride(),4,1));bg=b[...,:3].astype('f4')/255;v=im[...,::-1]+bg*(1-aa[...,None]);b[...,:3]=(np.clip(v,0,1)*255).astype('u1');sf.mark_dirty()
    c.set_source_rgb(*A0);c.set_line_width(2*u)
    for x,y,sx,sy in((8,8,1,1),(852,8,-1,1),(8,672,1,-1),(852,672,-1,-1)):c.move_to(x*u,(y+22*sy)*u);c.line_to(x*u,y*u);c.line_to((x+22*sx)*u,y*u)
    c.stroke()
    t=np.clip(k*2.4-1.2,0,1)
    if t>0:
        ix=[i for i,l in enumerate(M['labels']) if l];num={i:j+1 for j,i in enumerate(ix)};X=.70*W;ys=[p[1] for p in pins];order=sorted(ix,key=lambda i:ys[i]);yy={};last=-1e9
        for i in order:y=max(ys[i],last+44*u);yy[i]=y;last=y
        over=max(0,last-(H-46*u))
        for i in yy:yy[i]-=over
        for i,(p,l) in enumerate(zip(pins,M['labels'])):
            if not l:continue
            y=yy[i];c.set_source_rgba(*A0,t);c.set_line_width(1.2*u);c.move_to(p[0]+3*u,p[1]);c.line_to(X-26*u,y);c.line_to(X-6*u,y);c.stroke();c.arc(p[0],p[1],3.2*u,0,7);c.fill()
            c.rectangle(X-4*u,y-10*u,24*u,20*u);c.fill();c.select_font_face('DejaVu Sans Mono',0,1);c.set_font_size(12*u);c.set_source_rgba(0,0,0,t);c.move_to(X+.8*u,y+4.4*u);c.show_text('%02d'%num[i])
            c.select_font_face('Inter Display',0,1);c.set_font_size(15*u);c.set_source_rgba(1,1,1,t);c.move_to(X+28*u,y+(5.2*u if not l[1] else 0));c.show_text(l[0])
            if l[1]:c.select_font_face('JetBrains Mono',0,0);c.set_font_size(8.6*u);c.set_source_rgba(.72,.72,.7,t);c.move_to(X+28*u,y+13*u);c.show_text(l[1])
    sf.flush();return np.array(b[...,:3])
def make(k):return deco(*frame(k),k)
if os.environ.get('LIB'):raise SystemExit
if len(sys.argv)>4:cv2.imwrite(sys.argv[3],make(float(sys.argv[4])));sys.exit()
N=60;p=subprocess.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -c:v libx264 -preset slow -crf 22 -g 4 -pix_fmt yuv420p -movflags +faststart {D}/x{SUF}.mp4',shell=True,stdin=subprocess.PIPE)
for i in range(N):
    f=make(i/(N-1));p.stdin.write(f.tobytes())
p.stdin.close();p.wait();cv2.imwrite(D+f'/poster{SUF}.jpg',f,[1,88])
