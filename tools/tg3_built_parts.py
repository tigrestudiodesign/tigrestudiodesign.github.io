"""TG-3: per-body STLs + parts.json for tools/tg3_cad_render.py, straight from the CAD command's --built --fine export.
Replaces tools/tg3_split_stl.py for renders: splitting one welded assembly STL gave touching faces to the wrong body
(the plate's underside went to the neck collar, so the plate rendered hollow and the collar grew a thin lip).

usage: python3 tools/tg3_built_parts.py built.json OUT_DIR
"""
import sys, os, re, json, base64, struct
import numpy as np

src, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
d = json.load(open(src))


def role(b):
    if re.match(r'plate$|ring_mark|adapter_mark|f\d_clevis', b): return 'amber'
    if b == 'light': return 'light'
    if re.match(r'seal|palm$|gland|f\d_pad', b): return 'black'
    if re.search(r'bolt|screw|lock_ring|f\d_pin|f\d_clip|f\d_low|f\d_foot', b): return 'steel'
    return 'graphite'


parts = []
for b in d['bodies']:
    s = d['shapes'][b['shape']]
    P = np.frombuffer(base64.b64decode(s['positions']), '<f4').reshape(-1, 3).astype(np.float64)
    I = np.frombuffer(base64.b64decode(s['indices']), '<u4').reshape(-1, 3)
    M = np.array(b['matrix'], float).reshape(4, 4).T          # column-major 4x4
    P = P @ M[:3, :3].T + M[:3, 3]
    tri = P[I]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    name = b['id'].split('#', 1)[1]
    fn = re.sub(r'[^A-Za-z0-9_]', '_', name) + '.stl'
    rec = np.zeros(len(tri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); rec['n'] = n; rec['v'] = tri
    with open(os.path.join(out, fn), 'wb') as f:
        f.write(b'\0' * 80); f.write(struct.pack('<I', len(tri))); f.write(rec.tobytes())
    parts.append({'body': name.replace('[', '').replace(']', ''), 'file': fn, 'role': role(name),
                  'min': P.min(0).round(3).tolist(), 'max': P.max(0).round(3).tolist()})
json.dump({'parts': parts}, open(os.path.join(out, 'parts.json'), 'w'), indent=1)
print('bodies', len(parts))
