"""SOFT SYSTEMS film shot, step 1: the SS01-B drape simulation recorded over time (Dec 25 2026). Tigre Studio.
Same Bullet set-up as tools/ss01_drape_sim.py (65 parts of SS01_MESH_STEPS.3dm step 05, each a rigid compound of its own
boxes, dropped on a sphere), but the poses are saved at FN moments so the drop can be rendered frame by frame.
Run in the folder that holds parts.json (from tools/ss01_parts.py).
usage: python3 tools/film/ss01_drape_film.py R T FLOOR OUT.json   env FN (48), EASE (1.6: more frames early, while parts move fast)"""
import pybullet as p, json, sys, os
P = json.load(open('parts.json')); R = float(sys.argv[1]); T = float(sys.argv[2]); out = sys.argv[4]; S = .1
FN = int(os.environ.get('FN', 48)); EASE = float(os.environ.get('EASE', 1.6))
p.connect(p.DIRECT); p.setGravity(0, 0, -10); dt = 1/1200
p.setPhysicsEngineParameter(fixedTimeStep=dt, numSolverIterations=250, contactSlop=0.0005, enableConeFriction=1, erp=.1, contactERP=.1)
sp = p.createMultiBody(0, p.createCollisionShape(p.GEOM_SPHERE, radius=R), basePosition=(0, 0, 0))
fl = p.createMultiBody(0, p.createCollisionShape(p.GEOM_PLANE), basePosition=(0, 0, -R*float(sys.argv[3])))
B = []
for q in P:
    b = q['b']; c = [(min(x[0][a] for x in b)+max(x[1][a] for x in b))/2 for a in range(3)]
    he = [[(x[1][a]-x[0][a])/2*S for a in range(3)] for x in b]; ps = [[((x[1][a]+x[0][a])/2-c[a])*S for a in range(3)] for x in b]
    sh = p.createCollisionShapeArray([p.GEOM_BOX]*len(b), halfExtents=he, collisionFramePositions=ps)
    i = p.createMultiBody(1 if q['t'] == 'ring' else .5, sh, basePosition=[c[0]*S, c[1]*S, c[2]*S+R+.05]); B.append((i, c))
    p.changeDynamics(i, -1, lateralFriction=.35, restitution=0, linearDamping=.4, angularDamping=.6, collisionMargin=.002, contactProcessingThreshold=0)
for b in (sp, fl): p.changeDynamics(b, -1, lateralFriction=.5)
n = int(T/dt); marks = sorted({min(n-1, int(round((k/(FN-1))**EASE*(n-1)))) for k in range(FN)}); want = set(marks); frames = []
snap = lambda: [{'c': c, 'p': p.getBasePositionAndOrientation(i)[0], 'q': p.getBasePositionAndOrientation(i)[1]} for i, c in B]
for k in range(n):
    if k in want: frames.append(snap())
    p.stepSimulation()
while len(frames) < FN: frames.append(snap())
json.dump(frames, open(out, 'w')); json.dump(frames[-1], open(out.replace('.json', '_last.json'), 'w'))
d = [c[8] for c in p.getContactPoints()]; print('frames', len(frames), 'contacts', len(d), 'deepest mm %.3f' % (min(d)*10 if d else 0))
