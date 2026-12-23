"""CABINA 01 v3_C: rebuild the SIGNAL Texture Lab maps the v3_C scene expects (tex/SIGNAL_*_base.png and _n.png)
from the Texture Lab swatches published in texture-lab/mat (same tiles, 640 px). The 2048 px originals sit in
Drive zips over the 10 MB connector limit, so this is the cloud substitute. Normals come from swatch luminance.
usage: python3 tools/cabina_v3_tex.py <repo> <cab_dir>"""
import sys, os, numpy as np
from PIL import Image, ImageFilter
REPO, CAB = sys.argv[1:3]; T = os.path.join(CAB, 'tex'); os.makedirs(T, exist_ok=True)
SW = {'SEAT_CUSHION_BOLSTER': '02_onda_tejida', 'SEAT_CUSHION_INSERT': '01_campo_perforado', 'SEAT_STRIPE': '08_datos_textil',
      'SEAT_HEADREST': '07_lattice_gradiente', 'SEAT_BACK_SHELL': '06_estructura_grafico', 'DOOR_INSERT': '03_lineas_de_campo',
      'CONSOLE_GRILLE': '04_voronoi_relieve', 'DASH_LOWER_GRAIN_tonal': '05_ripple_anemona', 'CONSOLE_LID': None}
def normal(h, s):
    gy, gx = np.gradient(h); n = np.dstack([-gx * s, gy * s, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8))
for k, src in SW.items():
    if src:
        im = Image.open(os.path.join(REPO, 'texture-lab/mat', src + '_SIGNAL.webp')).convert('RGB').resize((1024, 1024), Image.LANCZOS)
        if k == 'DOOR_INSERT':   # the 640 px swatch draws the field lines one pixel wide: widen them back to the 2048 px weight
            im = im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.6))
        im.save(os.path.join(T, f'SIGNAL_{k}_base.png'))
        h = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.2)), float) / 255
    else:
        rng = np.random.default_rng(7); h = np.asarray(Image.fromarray((rng.random((256, 256)) * 255).astype(np.uint8)).resize((1024, 1024), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2)), float) / 255
    nf = os.path.join(T, f'SIGNAL_{k}_n.png')
    if os.path.exists(nf) and k == 'SEAT_STRIPE': continue   # the original normal map is in the small zip
    normal(h, {'DASH_LOWER_GRAIN_tonal': 16, 'DOOR_INSERT': 8}.get(k, 6) if src else 2).save(nf)
print('ok', sorted(os.listdir(T)))
