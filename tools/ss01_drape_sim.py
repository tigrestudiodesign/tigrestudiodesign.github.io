"""SS01-B draped: 65 parts of SS01_MESH_STEPS.3dm (step 05), each a rigid compound of its own boxes, dropped on a sphere in Bullet. 1 unit = 1 mm x 0.1."""
import pybullet as p,json,sys,time
P=json.load(open('parts.json'));R=float(sys.argv[1]);T=float(sys.argv[2]);out=sys.argv[3];S=.1
p.connect(p.DIRECT);p.setGravity(0,0,-10);dt=1/1200;p.setPhysicsEngineParameter(fixedTimeStep=dt,numSolverIterations=250,contactSlop=0.0005,enableConeFriction=1,erp=.1,contactERP=.1)
sp=p.createMultiBody(0,p.createCollisionShape(p.GEOM_SPHERE,radius=R),basePosition=(0,0,0));fl=p.createMultiBody(0,p.createCollisionShape(p.GEOM_PLANE),basePosition=(0,0,-R*float(sys.argv[4])))
B=[]
for q in P:
    b=q['b'];c=[sum((x[0][a]+x[1][a])/2 for x in b)/len(b) for a in range(3)]
    c=[(min(x[0][a] for x in b)+max(x[1][a] for x in b))/2 for a in range(3)]
    he=[[ (x[1][a]-x[0][a])/2*S for a in range(3)] for x in b];ps=[[((x[1][a]+x[0][a])/2-c[a])*S for a in range(3)] for x in b]
    sh=p.createCollisionShapeArray([p.GEOM_BOX]*len(b),halfExtents=he,collisionFramePositions=ps)
    i=p.createMultiBody(1 if q['t']=='ring' else .5,sh,basePosition=[c[0]*S,c[1]*S,c[2]*S+R+.05]);B.append((i,c))
    p.changeDynamics(i,-1,lateralFriction=.35,restitution=0,linearDamping=.4,angularDamping=.6,collisionMargin=.002,contactProcessingThreshold=0)
for b in(sp,fl): p.changeDynamics(b,-1,lateralFriction=.5)
t0=time.time()
n=int(T/dt)
for k in range(n):
    p.stepSimulation()
    if k%(n//12)==0:
        z=[p.getBasePositionAndOrientation(i)[0] for i,_ in B];print(k,round(time.time()-t0),'z %.2f %.2f r %.2f'%(min(a[2] for a in z),max(a[2] for a in z),max((a[0]**2+a[1]**2)**.5 for a in z)),flush=True)
        json.dump([{'c':c,'p':p.getBasePositionAndOrientation(i)[0],'q':p.getBasePositionAndOrientation(i)[1]} for i,c in B],open(out,'w'))
json.dump([{'c':c,'p':p.getBasePositionAndOrientation(i)[0],'q':p.getBasePositionAndOrientation(i)[1]} for i,c in B],open(out,'w'))
d=[c[8] for c in p.getContactPoints()];print('contacts',len(d),'deepest mm %.3f'%(min(d)*10),'over 0.1mm:',sum(x<-.01 for x in d))
v=max(sum(a*a for a in p.getBaseVelocity(i)[0])**.5 for i,_ in B);print('max speed',round(v,4))
