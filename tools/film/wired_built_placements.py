"""WIRED: placements.json + one STL per CAD shape for tools/wired_cad_render.py / wired_cad_views.py,
straight from the 3D Builds design 'WIRED game kit' (artifact f5bc8625) exported with the CAD command's
--built built.json --fine (old kernel pieces needed). Shapes stay in their own axes; each body's matrix places them.
usage: python3 tools/film/wired_built_placements.py built.json OUT_DIR
"""
import sys, os, re, json, base64, struct
import numpy as np
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
d = json.load(open(src)); done = {}; pl = []
for b in d['bodies']:
    sk = b['shape']
    if sk not in done:
        s = d['shapes'][sk]
        P = np.frombuffer(base64.b64decode(s['positions']), '<f4').reshape(-1, 3)
        I = np.frombuffer(base64.b64decode(s['indices']), '<u4').reshape(-1, 3)
        tri = P[I].astype(np.float64)
        n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
        fn = 's%03d.stl' % len(done)
        rec = np.zeros(len(tri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); rec['n'] = n; rec['v'] = tri
        with open(os.path.join(out, fn), 'wb') as f: f.write(b'\0'*80); f.write(struct.pack('<I', len(tri))); f.write(rec.tobytes())
        done[sk] = fn
    M = np.array(b['matrix'], float).reshape(4, 4).T          # column-major -> rows
    pl.append({'body': b['id'].split('#', 1)[1], 'stl': done[sk], 'material': b.get('material') or '', 'color': b.get('color') or '#888888',
               'title': b['path'][-1] if b.get('path') else '', 'matrix': M.round(6).tolist()})
json.dump(pl, open(os.path.join(out, 'placements.json'), 'w'), indent=0)
print('bodies', len(pl), 'shapes', len(done))
