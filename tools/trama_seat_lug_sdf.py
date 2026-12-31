"""TRAMA seat lug rebuilt as one filleted solid (signed distance field, marching cubes).
Tube axes measured by ray casts on Henry's TRAMA_bici_cuadro_y_ruedas.fbx:
 seat tube OD 38.0, axis through (-73.55, 0, 720) mm, 12.95 deg back; seat post OD 26.4 on the same axis;
 twin top tubes OD 27.2 at y = +-34.55, axis through (-85, y, 742.9), rising 28.2 deg forward, ending at x = -100.8.
usage: python3 seat_lug_sdf.py OUT.npz [voxel_mm]"""
import sys, numpy as np
from skimage.measure import marching_cubes
OUT = sys.argv[1]; VX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
def nz(v): v = np.array(v, float); return v / np.linalg.norm(v)
S0 = np.array([-73.55, 0, 720.0]); A = nz([-0.23, 0, 1.0])      # seat axis (up)
E1 = nz(np.cross([0, 1, 0], A)); E1 = E1 if E1[0] > 0 else -E1  # front, perpendicular to axis
E2 = np.array([0, 1.0, 0])
U = nz([1, 0, 0.536]); NUP = nz(np.cross(U, [0, 1, 0])); NUP = NUP if NUP[2] > 0 else -NUP
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
R_ST, R_POST, R_TT = 19.0, 13.2, 13.6
W = 2.5                      # lug wall over the seat tube
def field(P):
    d = P - S0
    t = d @ A; e1 = d @ E1; e2 = d @ E2
    rho = np.sqrt(np.maximum(e1 * e1 + e2 * e2, 1e-12))
    th = np.arctan2(e2, e1)
    # sleeve: 21.5 mm, necks to 17.0 mm over the post clamp
    R = np.where(t < 50, R_ST + W, R_ST + W - (t - 50) / 18.0 * (R_ST + W - 17.0))
    tlow = -22.0 - 20.0 * np.maximum(0, np.cos(th)) ** 6       # lug point down the front
    sleeve = smax(rho - R, np.maximum(tlow - t, t - 68.0), 1.6)
    lug = sleeve
    for s in (1, -1):
        T0 = np.array([-85.0, s * 34.55, 742.9]); q = (P - T0) @ U
        pr = P - T0 - q[..., None] * U
        r2 = np.sqrt(np.maximum((pr * pr).sum(-1), 1e-12))
        cphi = (pr @ NUP) / r2
        qend = 30.0 + 14.0 * np.maximum(0, cphi) ** 6 + 6.0 * np.maximum(0, -cphi) ** 6
        Rs = (R_TT + 2.4) * np.sqrt(np.clip(1 - (np.maximum(-17.0 - q, 0) / 9.0) ** 2, 0, 1))   # closed by a half-ellipsoid dome behind the tube end
        sock = smax(r2 - Rs, q - qend, 1.6)
        lug = smin(lug, sock, 7.0)
    # clamp ears behind the post (rounded box in t / rear / y)
    rb = -e1
    qe = np.stack([np.abs(t - 58.0) - 8.0, np.abs(rb - 24.5) - 8.5, np.abs(e2) - 8.5], -1)
    ear = np.linalg.norm(np.maximum(qe + 3.0, 0), axis=-1) + np.minimum(qe.max(-1) + 3.0, 0) - 3.0
    lug = smin(lug, ear, 6.0)
    # clamp slit, 2.2 mm, through the rear wall and the ears, from the top down past the tube end
    qs = np.stack([np.abs(e2) - 1.1, np.abs(rb - 26.0) - 15.0, np.abs(t - 62.0) - 16.0], -1)
    slit = np.linalg.norm(np.maximum(qs, 0), axis=-1) + np.minimum(qs.max(-1), 0)
    lug = smax(lug, -slit, 0.25)
    # bolt hole across the ears (5.6 mm) with a 0.5 mm edge break
    hole = np.sqrt((t - 58.0) ** 2 + (rb - 27.0) ** 2) - 2.8
    lug = smax(lug, -hole, 0.6)
    return lug
lo = np.array([-128.0, -56.0, 672.0]); hi = np.array([-36.0, 56.0, 800.0])
n = np.ceil((hi - lo) / VX).astype(int) + 1
xs = lo[0] + np.arange(n[0]) * VX; ys = lo[1] + np.arange(n[1]) * VX; zs = lo[2] + np.arange(n[2]) * VX
F = np.empty((n[0], n[1], n[2]), np.float32)
X, Y = np.meshgrid(xs, ys, indexing='ij')
for k, z in enumerate(zs):
    P = np.stack([X, Y, np.full_like(X, z)], -1)
    F[:, :, k] = field(P)
print('grid', n, 'min', F.min())
v, f, nrm, _ = marching_cubes(F, 0.0, spacing=(VX, VX, VX))
v = v + lo
np.savez(OUT, v=(v / 1000.0).astype(np.float64), f=f.astype(np.int32))
print('verts', len(v), 'faces', len(f))
