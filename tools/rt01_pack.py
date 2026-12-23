"""TIGRE RT-01 · CAD export -> web model. Reads one STL per part and places.json (mm, Z up), welds them, and writes
rt-01/data/model.bin.gz (uint16 positions + uint32 indices), plates.bin.gz and model.json.
usage: python3 tools/rt01_pack.py <export_dir> [slug, default rt-01]   (if <export_dir>/rig.json exists its joints go in too; export_dir holds stl/, places.json and the per-plate .3mf files)"""
import sys, json, gzip, os, re, zipfile, struct, glob
import numpy as np, trimesh
SRC = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), sys.argv[2] if len(sys.argv) > 2 else 'rt-01', 'data')
def pack(items, path):
    buf = bytearray(); meta = {}
    for k, v, f in items:
        lo, hi = v.min(0), v.max(0); s = np.maximum(hi-lo, 1e-6)
        q = np.round((v-lo)/s*65535).astype('<u2'); q = np.c_[q, np.zeros(len(q), '<u2')].astype('<u2')
        f = f.astype('<u2' if len(v) < 65536 else '<u4')
        while len(buf) % 4: buf += b'\0'
        a = len(buf); buf += q.tobytes(); b = len(buf); buf += f.tobytes()
        meta[k] = dict(v=[a, len(v)], i=[b, f.size, f.dtype.itemsize], lo=[round(float(x), 4) for x in lo], s=[round(float(x), 4) for x in s])
    raw = bytes(buf); open(path, 'wb').write(gzip.compress(raw, 9, mtime=0)); print(path, len(raw), os.path.getsize(path)); return meta
def weld(m, d=3):
    m = trimesh.Trimesh(m.vertices, m.faces, process=False); m.merge_vertices(digits_vertex=d); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); return m
P = json.load(open(SRC+'/places.json')); keys = list(dict.fromkeys(p['mesh'] for p in P)); it = []
for k in keys:
    m = weld(trimesh.load(f'{SRC}/stl/{k}.stl')); it.append((k, m.vertices, m.faces))
mm = pack(it, OUT+'/model.bin.gz'); pl = []; pi = []
for n, f in enumerate(sorted(glob.glob(SRC+'/*-plate-*.3mf'))):
    z = zipfile.ZipFile(f); t = z.read([x for x in z.namelist() if x.endswith('.model')][0]).decode()
    cols = re.findall(r'<base name="([^"]*)" displaycolor="([^"]*)"', t); objs = re.findall(r'<object id="(\d+)" name="([^"]*)"[^>]*>(.*?)</object>', t, re.S)
    e = dict(name=f'Plate {n+1}', mat='PETG' if 'petg' in f else 'TPU' if 'tpu' in f else 'PLA', parts=[])
    for j, (_, name, body) in enumerate(objs):
        v = np.array([[float(x) for x in q] for q in re.findall(r'<vertex x="([^"]*)" y="([^"]*)" z="([^"]*)"', body)])
        fc = np.array([[int(x) for x in q] for q in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body)])
        m = weld(trimesh.Trimesh(v, fc, process=False)); key = f'p{n}_{j}'; pi.append((key, m.vertices, m.faces)); e['parts'].append([key, name, cols[j][1]])
    pl.append(e)
pm = pack(pi, OUT+'/plates.bin.gz')
rig = SRC+'/rig.json'; rig = dict(rig=json.load(open(rig))) if os.path.exists(rig) else {}
json.dump(dict(unit='mm', **rig, bodies=[dict(b=p['body'], m=p['mesh'], t=p['title'], o=p['o'], x=p['x'], y=p['y'], z=p['z']) for p in P], meshes=mm, plates=pl, plateMeshes=pm), open(OUT+'/model.json', 'w'), separators=(',', ':'))
allv = np.vstack([v for k, v, f in pi]); print('plate extents', allv.min(0), allv.max(0), 'tris', sum(len(f) for _, _, f in it), sum(len(f) for _, _, f in pi))
for e in pl: print(e['name'], e['mat'], [(x[1]) for x in e['parts']])
