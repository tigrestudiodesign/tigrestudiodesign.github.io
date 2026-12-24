from hilo_core import *
import json,pickle,csv,os
from PIL import Image,ImageDraw
SITE='/home/claude/tigrestudiodesign.github.io/hilo'; os.makedirs(SITE+'/img',exist_ok=True); os.makedirs(SITE+'/files',exist_ok=True)
run=json.load(open('out/run.json')) if 0 else None
R=json.load(open('out/run.json')); MO=['NET','LINK','HEEL','LOCK','STRIKE','TOE','MARK','COLLAR']
# viewer data: int16 xyz (0.05 mm), int8 normal, uint8 module, per size
meta=[]; blob=b''
for z in (6,7,8,9,10,11,12,13):
    d=pickle.load(open(f'out/s{z}.pkl','rb')); P,N,M=d['P'],d['N'],d['M']; ch=np.r_[True,M[1:]!=M[:-1]]; keep=np.zeros(len(P),bool); keep[::2]=True; keep|=ch; keep[-1]=True
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; keep|=np.r_[False,(T[1:]*T[:-1]).sum(1)<.9]
    p=P[keep]; a=np.round(p*20).astype('<i2'); n=np.round(N[keep]*127).astype('i1'); m=np.array([MO.index(x) for x in M[keep]],'u1'); r=[q for q in R['sizes'] if q['size']==z][0]
    meta.append(dict(size=z,n=len(p),o=len(blob),K=r['K'],gap=r['gap'],st=r['gap_stretch'],L=r['L'],g=r['g'],t=r['t'])); b=a.tobytes()+n.tobytes()+m.tobytes(); b+=b'\0'*((4-len(b)%4)%4); blob+=b
open(SITE+'/files/thread.bin','wb').write(blob); json.dump(dict(mods=MO,sizes=meta),open(SITE+'/files/thread.json','w')); print('blob',len(blob))
# drawings
ORG='#E8480C'; INK='#0B0B0C'; GR='#B9B2A6'
def draw(P,N,M,hi=None,w=1500,h=620,k=4.6,view='lat',lw=5):
    im=Image.new('RGB',(w,h),'#F2EEE6'); g=ImageDraw.Draw(im); s=-1 if view=='lat' else 1; X=(-P[:,1] if view=='lat' else P[:,1]); f=N[:,0]*s>-.02; x=w/2+(X+(143 if view=='lat' else -143))*k; y=h-60-P[:,2]*k; ok=f[1:]&f[:-1]; same=M[1:]==M[:-1]
    for pas in (0,1):
        for i in np.where(ok&same)[0]:
            q=hi is None or M[i]==hi
            if q!=bool(pas): continue
            g.line([x[i],y[i],x[i+1],y[i+1]],fill=(INK if hi is None else ORG) if q else GR,width=lw if q else 2)
    return im
d=pickle.load(open('out/s9.pkl','rb')); P,N,M=d['P'],d['N'],d['M']
for m in ('NET','HEEL','LOCK','STRIKE','TOE','COLLAR','MARK'): draw(P,N,M,m,view='med' if m=='STRIKE' else 'lat').resize((750,310),Image.LANCZOS).save(f'{SITE}/img/m_{m.lower()}.webp',quality=90)
S=shell(9); MODELS={'boot':BOOT,'indoor':dict(NET=dict(gap=5.0,lean=.13),STRIKE=dict(gap=3.2),TOE=dict(gap=2.2),HEEL=dict(half=.105,v0=.04,v1=.80,gap=3.0),COLLAR=dict(turns_mm=1.9,depth_mm=11),MARK=dict(size=27,gap=1.45)),'run':dict(NET=dict(gap=7.6,lean=.17),HEEL=dict(half=.12,v0=.04,v1=.80,gap=2.6),LOCK=dict(n=4,strands=5,gap=2.2),COLLAR=dict(turns_mm=1.9,depth_mm=14),MARK=dict(size=27,gap=1.45))}
mm={}
for k,r in MODELS.items():
    mods,i=build(S,r); p,n,m=lay(S,mods); L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()/1000; mm[k]=dict(L=round(L,1),g=round(L*R['gm'],1),K=i['net']['K'],mods=list(r)); draw(p,n,m,lw=4).resize((750,310),Image.LANCZOS).save(f'{SITE}/img/model_{k}.webp',quality=90)
print(mm); json.dump(mm,open('out/models.json','w'))
# files
with open(SITE+'/files/HILO_FB-01_BOM-by-size.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['item_no','size_us_m','component','qty','unit','net_passes_K','turns_p','thread_length_m','thread_mass_g','cycle_s_estimate','gap_mm','rev','status'])
    for r in R['sizes']:
        c=f"{int(round(r['size']*10)):03d}"
        w.writerow([f'HILO-FB01-UP-{c}',r['size'],'Upper, one thread',1,'pc',r['K'],r['p'],r['L'],r['g'],r['t'],r['gap'],'A','concept']); w.writerow([f'HILO-FB01-SK-{c}',r['size'],'Knit liner with cuff',1,'pc','','','','','','','A','concept']); w.writerow([f'HILO-FB01-PL-{c}',r['size'],'Plate with 11 stud bases',1,'pc','','','','','','','A','concept']); w.writerow([f'HILO-FB01-ST-{c}',r['size'],'Stud tips',11,'pc','','','','','','','A','concept'])
with open(SITE+'/files/HILO_FB-01_M9_robot-path.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['# HILO FB-01 US M9. Units mm. Frame: x medial +, y toe +, z up, origin at heel. Tool axis points from last to nozzle. Tip stand-off 8 mm. Speeds are model values, not machine-tested.']); w.writerow(['n','x','y','z','ax','ay','az','speed_mm_s','module'])
    for i in range(0,len(d['Pg']),2): w.writerow([i//2,*d['Pg'][i].round(2),*d['A'][i].round(4),round(float(d['v'][i])),d['Mg'][i]])
json.dump(dict(model='HILO FB-01',units='mm',base_size='US M9',grade=dict(length_per_size=8.467,ball_girth_per_size=6.35),thread_d=R['D'],recipe=BOOT,models=MODELS),open(SITE+'/files/HILO_recipes.json','w'),indent=1)
import rhino3dm as r3; f=r3.File3dm(); f.Settings.ModelUnitSystem=r3.UnitSystem.Millimeters; LI={}
for n,c in (('LAST',(150,150,150)),('THREAD',(255,85,16)),('TOOL AXES',(80,80,200))): l=r3.Layer(); l.Name=n; l.Color=(*c,255); f.Layers.Add(l); LI[n]=len(f.Layers)-1
def at(n,name): a=r3.ObjectAttributes(); a.LayerIndex=LI[n]; a.Name=name; return a
ch=[0]+list(np.where(M[1:]!=M[:-1])[0]+1)+[len(M)]
for a,b in zip(ch,ch[1:]): f.Objects.AddPolyline(r3.Polyline([r3.Point3d(*map(float,q)) for q in P[a:min(b+1,len(P))]]),at('THREAD',str(M[a])))
for i in range(0,len(d['Pg']),60): q=d['Pg'][i]; e=q+d['A'][i]*20; f.Objects.AddLine(r3.Point3d(*map(float,q)),r3.Point3d(*map(float,e)),at('TOOL AXES','axis'))
me=r3.Mesh(); [me.Vertices.Add(*map(float,v)) for v in S.V]; [me.Faces.AddFace(*map(int,t)) for t in S.F]; me.Normals.ComputeNormals(); f.Objects.AddMesh(me,at('LAST','GARRA FB last, upper area')); f.Write(SITE+'/files/HILO_FB-01_M9.3dm',7)
