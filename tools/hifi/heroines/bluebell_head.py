"""Bluebell's head fitted straight to her r2 turnaround: a symmetric visual hull of the sheet's head silhouettes
(front — her bow-free right half mirrored —, 3/4 at +25° and side at −80°, each also mirrored), turned into a smooth
signed distance field (EDT, light Gaussian). Rows above the collar only; the ears are split off along their base
line (bluebell.py) so the upright-ear system still carves the cup and paints the inner ear.

Coordinates: the sheet's leg-centre column of each panel is the body axis (u = 0); 593 px = 1.45 m, ground row 646.
Blender azimuth convention as the toon renders: u = x·cos(a) + z·sin(a) with a = −azimuth."""
import os, numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', '..', '..', 'concepts', 'roster', 'r2', 'bluebell_ragdoll', 'bluebell_ragdoll_turnaround.png')
G, PPM, BG = 646, 593 / 1.45, 237
PAN = dict(front=(0, 350), q34=(350, 664), side=(664, 936))
LEGC = dict(front=193.5, q34=485, side=835)
AZ = dict(front=0.0, q34=25.0, side=-80.0)
Y_LO = 1.05                       # hull bottom (the chin); the throat fluff below is analytic (bluebell.head_sdf)
H = 0.003
LO = np.array([-0.27, 0.99, -0.27]); HI = np.array([0.27, 1.50, 0.27])
SLACK = dict(front=0.0, q34=float(os.environ.get('BB_SLACK', 0.0)), side=float(os.environ.get('BB_SLACK', 0.0)))   # mask dilation (m): front carves exactly, the 3/4 + side (not exact rotations in the sheet) with slack
SMOOTH = 0.7                      # Gaussian sigma (voxels) on the distance field: rounds facets, keeps the tufts


EAR_Q34_SLACK = 0.02


def _masks(slack_q34=None):
    A = np.asarray(Image.open(ART).convert('RGB')).astype(int)
    out = {}
    for v, (x0, x1) in PAN.items():
        D = np.abs(A[:, x0:x1] - BG)
        m = (D.sum(2) > 40) | (D.max(2) > 14)
        m = ndi.binary_fill_holes(ndi.binary_closing(m, np.ones((5, 5), bool)))
        lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = lab == 1 + np.argmax(sz)
        k = int(round((SLACK[v] if slack_q34 is None or v != 'q34' else slack_q34) * PPM))
        if k: m = ndi.binary_dilation(m, iterations=k)
        out[v] = (m, x0)
    return out


def _sample(M, v, u, y):
    m, x0 = M[v]
    c = np.round(LEGC[v] - x0 + u * PPM).astype(int); r = np.round(G - y * PPM).astype(int)
    ok = (c >= 0) & (c < m.shape[1]) & (r >= 0) & (r < m.shape[0])
    o = np.zeros(np.shape(u), bool); o[ok] = m[r[ok], c[ok]]; return o


EAR_IN = (0.062, 1.372); EAR_OUT = (0.222, 1.272)      # ear base line (sheet front): inner notch → outer cheek


def ear_zone(x, y):
    """> 0 above the ear base line (either side), beyond the inner notch."""
    ax = np.abs(x); (x0, y0), (x1, y1) = EAR_IN, EAR_OUT
    yl = y0 + (ax - x0) * (y1 - y0) / (x1 - x0)
    return np.minimum(y - yl, ax - x0 + 0.01)


def build():
    M = _masks(); M2 = _masks(EAR_Q34_SLACK)
    xs, ys, zs = (np.arange(l, h + 1e-9, H) for l, h in zip(LO, HI))
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    occ = Y >= Y_LO
    ear = ear_zone(X, Y) > 0
    for v, az in AZ.items():
        a = np.radians(-az)
        for sx in (1, -1):                                   # mirror: symmetric head
            u = sx * X * np.cos(a) + Z * np.sin(a)
            if v == 'front':                                  # her right half (no bow) mirrored; the ears as drawn
                u = np.where(ear, X * np.cos(a) + Z * np.sin(a), -np.abs(u))
            ok = _sample(M, v, u, Y)
            # ears: the sheet's 3/4 is no exact rotation (its ears get 2 cm slack), and side-on (−80°) the near and far
            # ear project apart (each ear only has to fit its own projection, not the mirror's)
            if v == 'q34': ok = np.where(ear, _sample(M2, v, u, Y), ok)
            if v == 'side' and sx == -1: ok |= ear
            if v == 'side' and sx == 1: ok = np.where(ear, _sample(M, v, X * np.cos(a) + Z * np.sin(a), Y), ok)
            occ &= ok
    occ = ndi.binary_opening(occ, iterations=1)
    lab, n = ndi.label(occ); sz = ndi.sum(occ, lab, range(1, n + 1)); occ = lab == 1 + np.argmax(sz)
    d = (ndi.distance_transform_edt(~occ) - ndi.distance_transform_edt(occ)) * H
    d = ndi.gaussian_filter(d, SMOOTH)
    return _round(d, X, Y, Z, ear).astype(np.float32)


ENV_N = 2.3            # superellipse exponent of the smooth head rows
ENV_SIG = 0.012        # smoothing of the row extents over height (m): the envelope does not follow the tufts
FIN_IN = 0.014         # tufts: the hull is kept this far inside the envelope's edge, as fins …
CHEEK_Z = (-0.07, 0.06)   # … sideways at the cheeks (front-view spikes) within this depth band
RUFF_X = 0.095            # … and backwards (side-view ruff spikes) within |x| < this


def _round(d, X, Y, Z, ear):
    """The hull's rows are polygons (intersections of a few extrusions): flat facets. Intersect it with a smooth
    superelliptic envelope per row that touches the hull's front / side extents (smoothed over y), then give back the
    hull's spikes as thin tuft fins only at the cheeks (sideways) and the back ruff (backwards)."""
    head = (d < 0) & ~ear
    ys = Y[0, :, 0]; n = len(ys)
    a = np.zeros(n); zf = np.zeros(n); zb = np.zeros(n); ok = np.zeros(n, bool)
    for j in range(n):
        m = head[:, j, :]
        if m.sum() < 20: continue
        xx = X[:, j, :][m]; zz = Z[:, j, :][m]
        a[j], zf[j], zb[j], ok[j] = np.abs(xx).max(), zz.max(), zz.min(), True
    js = np.nonzero(ok)[0]
    k = ENV_SIG / H
    def sm(v):   # smooth over the valid rows, edges held
        w = ndi.gaussian_filter1d(ok.astype(float), k); return np.where(ok, ndi.gaussian_filter1d(v * ok, k) / np.maximum(w, 1e-6), 0)
    a_s, zf_s, zb_s = sm(a), sm(zf), sm(zb)
    for v in (a_s, zf_s, zb_s):
        v[:js[0]] = v[js[0]]; v[js[-1] + 1:] = v[js[-1]]
    A_ = a_s[None, :, None]; ZF = zf_s[None, :, None]; ZB = zb_s[None, :, None]
    c = np.where(Z > 0, np.maximum(ZF, 1e-3), np.maximum(-ZB, 1e-3))
    r = ((np.abs(X) / np.maximum(A_, 1e-3)) ** ENV_N + (np.abs(Z) / c) ** ENV_N) ** (1 / ENV_N)
    env = (r - 1) * np.minimum(A_, c)
    body = np.maximum(d, env)
    cheek = np.maximum.reduce([d, A_ - FIN_IN - np.abs(X), CHEEK_Z[0] - Z, Z - CHEEK_Z[1]])
    ruff = np.maximum.reduce([d, Z - (ZB + FIN_IN), np.abs(X) - RUFF_X])
    out = np.minimum(body, np.minimum(cheek, ruff))
    return np.where(ear, d, out)          # ears (split off by bluebell.py anyway) stay the hull's


def build_ear2d(D):
    """Front outline of the ears (2D signed distance in x, y): the hull's ear-zone voxels projected along z."""
    xs, ys, zs = (np.arange(l, h + 1e-9, H) for l, h in zip(LO, HI))
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    m = ((D < 0) & (ear_zone(X, Y) > 0)[..., None]).any(2)
    m = ndi.binary_opening(m, iterations=1)
    return ((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) * H).astype(np.float32)


_CACHE = os.path.join('/tmp', 'bluebell_head_hull_%d_%s.npz' % (int(os.path.getmtime(__file__) + os.path.getmtime(ART)), SLACK['q34']))
if os.path.exists(_CACHE):
    _z = np.load(_CACHE); D, E2 = _z['D'], _z['E2']
else:
    D = build(); E2 = build_ear2d(D)
    try: np.savez(_CACHE, D=D, E2=E2)
    except OSError: pass
SHAPE = np.array(D.shape)


def ear2d(x, y):
    """Ear front outline distance (m, − inside) at (x, y), as drawn on the sheet (both ears)."""
    gx = (np.asarray(x, float) - LO[0]) / H; gy = (np.asarray(y, float) - LO[1]) / H
    cx = np.clip(gx, 0, E2.shape[0] - 1); cy = np.clip(gy, 0, E2.shape[1] - 1)
    v = ndi.map_coordinates(E2, [cx.ravel(), cy.ravel()], order=1, mode='nearest').reshape(np.shape(cx))
    return v + np.hypot(gx - cx, gy - cy) * H


def hull_sdf(P):
    P = np.asarray(P, float)
    g = (P - LO) / H
    gc = np.clip(g, 0, SHAPE - 1)
    v = ndi.map_coordinates(D, [gc[..., k].ravel() for k in range(3)], order=1, mode='nearest').reshape(P.shape[:-1])
    out = np.linalg.norm((g - gc) * H, axis=-1)            # outside the grid: distance to it, plus the edge value
    return v + out
