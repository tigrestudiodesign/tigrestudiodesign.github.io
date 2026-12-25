"""PARAMETRIC KEYPAD: per-body STLs + parts.json for tools/keypad_cad_render.py / kp_hero_light.py, from the CAD command's
--built --fine export of the 3D Builds design 'Teclado paramétrico' (artifact 382d8949; old kernel pieces needed).
Body names keep their copy index (tornillo[0]) because the render scripts' LIFT table matches on them; origin = the body's placement.
usage: python3 tools/film/kp_built_parts.py built.json OUT_DIR
"""
import sys, os, re, json, base64, struct
import numpy as np
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
d = json.load(open(src)); parts = []
for b in d['bodies']:
    s = d['shapes'][b['shape']]
    P = np.frombuffer(base64.b64decode(s['positions']), '<f4').reshape(-1, 3).astype(np.float64)
    I = np.frombuffer(base64.b64decode(s['indices']), '<u4').reshape(-1, 3)
    M = np.array(b['matrix'], float).reshape(4, 4).T
    P = P @ M[:3, :3].T + M[:3, 3]; tri = P[I]
    n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
    name = b['id'].split('#', 1)[1]; fn = re.sub(r'[^A-Za-z0-9_]', '_', name)+'.stl'
    rec = np.zeros(len(tri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); rec['n'] = n; rec['v'] = tri
    with open(os.path.join(out, fn), 'wb') as f: f.write(b'\0'*80); f.write(struct.pack('<I', len(tri))); f.write(rec.tobytes())
    parts.append({'body': name, 'file': fn, 'min': P.min(0).round(3).tolist(), 'max': P.max(0).round(3).tolist(), 'origin': M[:3, 3].round(4).tolist()})
json.dump({'parts': parts}, open(os.path.join(out, 'parts.json'), 'w'), indent=1); print('bodies', len(parts))
