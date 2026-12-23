"""Split the TG-3 assembly STL (one file, exported by the CAD artifact's command with --stl) into one STL per body,
named from the command's body list (/tmp/bodies.txt: '"name": about x a..b, y c..d, z e..f mm ...'), and write
parts.json in the format tools/tg3_cad_render.py reads: {"parts": [{"body", "file", "role", "min", "max"}]}.

usage: python3 tools/tg3_split_stl.py tg3.stl bodies.txt OUT_DIR
"""
import sys, os, re, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

stl, bodies_txt, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
raw = open(stl, 'rb').read()
n = int(np.frombuffer(raw, np.uint32, 1, 80)[0])
rec = np.frombuffer(raw, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
V = rec['v'].reshape(-1, 3)
key = np.round(V * 1000).astype(np.int64)                      # weld at 1 micron
_, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
tri = inv.reshape(-1, 3)
nv = inv.max() + 1
rows = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]]); cols = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
ncomp, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(nv, nv)), directed=False)
tlab = lab[tri[:, 0]]
print('triangles', n, 'components', ncomp)

bodies = []
for line in open(bodies_txt):
    m = re.match(r'"([^"]+)": about x ([-\d.]+)\.\.([-\d.]+), y ([-\d.]+)\.\.([-\d.]+), z ([-\d.]+)\.\.([-\d.]+) mm', line)
    if m:
        bodies.append((m.group(1), np.array([float(m.group(i)) for i in (2, 4, 6)]), np.array([float(m.group(i)) for i in (3, 5, 7)])))

def role(b):
    if re.match(r'plate$|ring_mark|adapter_mark|f\d_clevis', b): return 'amber'
    if b == 'light': return 'light'
    if re.match(r'seal|palm$|gland|f\d_pad', b): return 'black'
    if re.search(r'bolt|screw|lock_ring|f\d_pin|f\d_clip|f\d_low|f\d_foot', b): return 'steel'
    return 'graphite'

groups = {}
merged = []
for c in range(ncomp):
    t = rec[tlab == c]
    pts = t['v'].reshape(-1, 3); lo, hi = pts.min(0), pts.max(0)
    best = min(bodies, key=lambda b: np.abs(b[1] - lo).sum() + np.abs(b[2] - hi).sum())
    err = np.abs(best[1] - lo).sum() + np.abs(best[2] - hi).sum()
    if err > 0.5: merged.append(t)          # touching bodies welded into one shell: split below
    else: groups.setdefault(best[0], []).append((t, err))
# split welded shells triangle by triangle: each goes to the smallest unmatched body box that holds its centroid
free = [b for b in bodies if b[0] not in groups]
vol = lambda b: float(np.prod(b[2] - b[1] + 1e-3))
for t in merged:
    cen = t['v'].mean(1)
    lo_t, hi_t = t['v'].reshape(-1, 3).min(0), t['v'].reshape(-1, 3).max(0)
    cand = sorted([b for b in free if np.all(b[1] >= lo_t - .05) and np.all(b[2] <= hi_t + .05)], key=vol)
    owner = np.full(len(t), -1)
    for i, b in enumerate(cand):
        inside = np.all((cen >= b[1] - .02) & (cen <= b[2] + .02), axis=1) & (owner < 0)
        owner[inside] = i
    for i, b in enumerate(cand):
        sel = t[owner == i]
        if len(sel): groups.setdefault(b[0], []).append((sel, 0.0))
    if (owner < 0).any(): print('unassigned triangles', int((owner < 0).sum()), [b[0] for b in cand])
parts = []
for name, lo, hi in bodies:
    if name not in groups: print('MISSING', name); continue
    t = np.concatenate([g[0] for g in groups[name]])
    fn = re.sub(r'[^A-Za-z0-9_]', '_', name) + '.stl'
    with open(os.path.join(out, fn), 'wb') as f:
        f.write(b'\0' * 80); f.write(np.uint32(len(t)).tobytes()); f.write(t.tobytes())
    parts.append({'body': name.replace('[', '').replace(']', ''), 'file': fn, 'role': role(name), 'min': lo.tolist(), 'max': hi.tolist(),
                  'pieces': len(groups[name]), 'fit_mm': round(max(g[1] for g in groups[name]), 3)})
json.dump({'parts': parts}, open(os.path.join(out, 'parts.json'), 'w'), indent=1)
print('bodies', len(parts), 'worst fit mm', max(p['fit_mm'] for p in parts))
