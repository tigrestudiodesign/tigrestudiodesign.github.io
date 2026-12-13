import json,numpy as np,mujoco
g=json.load(open('/home/claude/site/repo/talus/geo.json'))
O=np.array(g['outline'])/1000;L=np.array(g['lugs'])
rng=np.random.default_rng(7)
# rough rock slab: smoothed noise, ~3 mm relief, crystal scale ~12 mm
n=400;res=0.002
z=rng.standard_normal((n,n))
import scipy.ndimage as nd
z=nd.gaussian_filter(z,4)+0.35*nd.gaussian_filter(rng.standard_normal((n,n)),1.5)
z=(z-z.min())/(z.max()-z.min())
RELIEF=0.004
def xml(lugs,mu):
    sole=[]
    xsg=np.arange(0.01,0.27,0.02)
    for x in xsg:
        ys=O[np.abs(O[:,0]-x)<0.012][:,1]
        if len(ys)<2: continue
        w=(ys.max()-ys.min())/2;c=(ys.max()+ys.min())/2
        sole.append(f'<geom type="box" pos="{x-0.135:.4f} {c:.4f} 0.009" size="0.0105 {w*0.95:.4f} 0.005" contype="{0 if lugs else 1}" conaffinity="1"/>')
    lg=[]
    if lugs:
        for x,y,w in L:
            s=0.003+0.003*w; h=0.002
            lg.append(f'<geom type="box" pos="{x/1000-0.135:.4f} {y/1000:.4f} {0.004-h/2+0.0:.4f}" size="{s:.4f} {s*0.8:.4f} {h:.4f}"/>')
    return f'''<mujoco><option timestep="0.0005" gravity="0 0 -9.81" cone="elliptic" impratio="10"/>
<asset><hfield name="rock" nrow="{n}" ncol="{n}" size="{n*res/2} {n*res/2} {RELIEF} 0.01"/></asset>
<default><geom friction="{mu} 0.005 0.0001" condim="4" solref="0.004 1"/></default>
<worldbody><body name="slab" pos="0 0 0"><geom type="hfield" hfield="rock"/></body>
<body name="shoe" pos="0 0 {RELIEF+0.006}"><freejoint/><inertial pos="0 0 0.05" mass="61" diaginertia="2 2 1"/>
{''.join(sole)}{''.join(lg)}</body></worldbody></mujoco>'''
def model(lugs,mu):
    m=mujoco.MjModel.from_xml_string(xml(lugs,mu));m.hfield_data[:]=z.ravel();return m
def tilt(lugs,mu):
    m=model(lugs,mu);d=mujoco.MjData(m)
    for _ in range(800): mujoco.mj_step(m,d)   # settle
    x0=d.qpos[0];ang=0.0
    while ang<60:
        ang+=0.02
        a=np.radians(ang);m.opt.gravity[:]=[9.81*np.sin(a),0,-9.81*np.cos(a)]
        mujoco.mj_step(m,d)
        if d.qpos[0]-x0>0.005: return ang
    return ang
def brake(lugs,mu,slope=12,v0=1.2,T=1.0):
    m=model(lugs,mu);d=mujoco.MjData(m);a=np.radians(slope)
    for _ in range(800): mujoco.mj_step(m,d)
    m.opt.gravity[:]=[9.81*np.sin(a),0,-9.81*np.cos(a)]
    d.qvel[0]=v0;x0=d.qpos[0];tr=[]
    for k in range(int(T/m.opt.timestep)):
        mujoco.mj_step(m,d)
        if k%40==0: tr.append(round((d.qpos[0]-x0)*1000,1))
    return round((d.qpos[0]-x0)*1000,1),tr
R={}
for name,mu in [('dry',0.9),('wet',0.45)]:
    for lugs in [True,False]:
        k=f"{name}_{'lugs' if lugs else 'flat'}"
        t=tilt(lugs,mu);s,tr=brake(lugs,mu)
        R[k]=dict(mu=mu,lugs=lugs,tilt=round(t,1),slide=s,trace=tr)
        print(k,'slips at %.1f deg'%t,'brake slide %s mm'%s)
json.dump(R,open('slip.json','w'))
