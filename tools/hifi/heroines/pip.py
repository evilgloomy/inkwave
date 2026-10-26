"""Pip (Chihuahua, she/her) — outfit A 'Lilac Knit', over the 93-bone hi-fi rig (HERO=pip tools/hifi/chloe_asset.py).

Measured off concepts/roster/r3/pip_chihuahua/pip_chihuahua_turnaround.png (1280×720, bg 233; 556 px = 1.45 m ear tips →
soles → 383.4 px/m, ground row 628; leg centres front 174.5, 3/4 466, side 784, back 1082.5 px):
  head  big dome: ±0.173 (1.10 … 1.18), cheek tufts ±0.185 (1.08), chin ~1.0, crown 1.322 between the ears; side
        z −0.158 … +0.172 (1.17), short muzzle to a black nose at +0.24 (1.09)
  ears  huge upright leaf-shaped ears, tips (±0.242, 1.446); outer edge near vertical at |x| 0.259 (1.34 … 1.42) curving
        down to the cheek (±0.20 @ 1.18); inner edge straight from the crown (±0.07, 1.32) to the tip; side: they lean
        back a little (front edge z ≈ 0 @ 1.31 → tip −0.04), the back edge on the back of the skull; grey inner (TEAM)
  face  big dark eyes (±0.093, 1.13; 0.082 × 0.078) with a white highlight, cream brow dots, a big black nose 1.077,
        an ω mouth 1.03 on the cream muzzle
  body  lilac ribbed knit dress: bodice to the waist seam 0.72 with a wide grey square neckline (0.85 … 0.947, ±0.12),
        puff sleeves (±0.22 @ 0.81) with TEAM cuffs 0.73 … 0.766, an A-line skirt flaring to ±0.212 at the hem 0.375
        with a TEAM hem band 0.375 … 0.432 (side z −0.20 … +0.175); fawn legs, cream slouchy leg warmers 0.165 … 0.30,
        chunky charcoal ankle boots to 0.165 with an instep strap
  arm   shoulder (0.155, 0.925) → elbow 0.755 → wrist (0.203, 0.585) → cream paw to 0.505
  tail  fawn curled tail out of the dress back at 0.53, down to 0.47 and curling up behind her (tip z −0.29, 0.62),
        a little to her left; cream underside and tip
  pack  grey upright capsule on the back (±0.082, 0.665 … 0.92; side z −0.24 … −0.10), round dark window, small cap
Team colour (colourway sheet): inner ears, star clip, sleeve cuffs, hem band. Cuffs, hem band and star are their own pieces;
the inner ears are painted on the ear (the mask is sampled per pixel), inset from the fawn rim.
Her 3/4 view faces LEFT (camera on her left side: the star side, az +35); the side view faces right (camera on her right,
az −80; the sheet draws the star on that near ear too — it is on her left ear in front + 3/4, which wins)."""
import math, os
import numpy as np
import chloe as C
import chloe_model as CM
import chloe_soft as CS
import chloe_clothes as CC
import chloe_paint as CP
from chloe import V, ellipsoid, smin, smax, chain, round_cone, sstep, nrm
from scipy.interpolate import PchipInterpolator as _Pchip

TAU = 2 * np.pi

# ------------------------------------------------------------------------------------------------ palette (sheet lit tones)
ORANGE = '#dab185'     # fawn fur (quickview reads ORANGE as the fur colour)
FUR = ORANGE
CREAM = '#f8e8d2'
INNER_EAR = '#ada9a6'  # inner ears: fixed warm grey sampled off the sheet (not a team slot)
NOSE_C = '#2e2e30'
TEAM_GREY = '#9a98a0'  # star, cuffs, hem band
BAND_C = '#929193'     # square neckline band (neutral grey, not team)
LILAC = '#beadcd'; LILAC_D = '#a593b8'; LILAC_L = '#cbbdd8'
SOCK_C = '#f8e9d6'; SOCK_D = '#e2cfb6'
BOOT_C = '#4b4b4d'; BOOT_D = '#3a3a3c'; SOLE_C = '#353537'; STRAP_C = '#5c5c60'; BUCKLE_C = '#7a7a80'
TANK_BODY = '#c4c5c8'; TANK_RIM = '#8d8f94'; TANK_WIN = '#6a6c71'

C.FUR = FUR; C.INNER = INNER_EAR
C.BLOUSE = LILAC; C.SKIRT = LILAC; C.SOCK = SOCK_C; C.SHOE = BOOT_C; C.SOLE = SOLE_C

# ------------------------------------------------------------------------------------------------ head (analytic dome)
HEAD_C = V(0.0, 1.16, 0.0)
HEAD_TOP, HEAD_BOT = 1.326, 0.985
_HR = np.array([   # y, half-width (front), front z, back z  (sheet rows; ears + muzzle separate)
    (0.985, 0.07, 0.06, -0.065), (1.0, 0.092, 0.098, -0.084), (1.02, 0.122, 0.124, -0.104), (1.04, 0.149, 0.140, -0.121),
    (1.06, 0.167, 0.149, -0.136), (1.08, 0.176, 0.156, -0.146), (1.10, 0.177, 0.161, -0.153), (1.13, 0.175, 0.166, -0.157),
    (1.16, 0.172, 0.168, -0.158), (1.19, 0.168, 0.167, -0.155), (1.22, 0.161, 0.159, -0.149), (1.25, 0.151, 0.143, -0.139),
    (1.27, 0.141, 0.127, -0.129), (1.29, 0.127, 0.106, -0.114), (1.305, 0.11, 0.086, -0.097), (1.315, 0.09, 0.067, -0.079),
    (1.322, 0.060, 0.044, -0.052), (HEAD_TOP, 0.012, 0.009, -0.01)])
_HF = _Pchip(_HR[:, 0], _HR[:, 1:], axis=0)
HEAD_N = 2.2


def _head_rows(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    yc = np.clip(y, HEAD_BOT, HEAD_TOP)
    A = _HF(yc); a = np.maximum(A[..., 0], 0.006); zf = np.maximum(A[..., 1], 0.006); zb = np.minimum(A[..., 2], -0.006)
    c = np.where(z > 0, zf, -zb)
    r = ((np.abs(x) / a) ** HEAD_N + (np.abs(z) / c) ** HEAD_N) ** (1 / HEAD_N)
    d = (r - 1) * np.minimum(a, c)
    return np.maximum(d, np.maximum(y - HEAD_TOP, HEAD_BOT - y))


CHEEK_TUFTS = [(1.09, 0.19, 0.018), (1.066, 0.18, 0.015)]    # y, tip |x|, base r


def head_sdf(P):
    d = _head_rows(P)
    d = smin(d, ellipsoid(P, (0.0, 1.077, 0.15), (0.074, 0.048, 0.088)), 0.03)          # short muzzle (side: nose +0.24)
    d = smin(d, ellipsoid(P, (0.0, 1.084, 0.219), (0.033, 0.023, 0.021)), 0.008)        # big nose
    d = smin(d, ellipsoid(P, (0.0, 1.035, 0.115), (0.08, 0.04, 0.088)), 0.03)         # chin / jaw (side +0.20 @ 1.03)
    d = smin(d, ellipsoid(P, (0.0, 1.0, 0.02), (0.08, 0.04, 0.075)), 0.025)             # throat over the neck
    for s in (1, -1):
        for y_, xt, r0 in CHEEK_TUFTS:       # soft cheek fluff
            d = smin(d, round_cone(P, V(0.14 * s, y_ + 0.01, 0.02), V(xt * s, y_ - 0.008, 0.0), r0, 0.005), 0.012)
    return d


# ------------------------------------------------------------------------------------------------ ears (big leaves)
# front-view outline (her left, x > 0), traced off the sheet; the base runs inside the skull
EAR_POLY = np.array([
    (0.247, 1.45), (0.254, 1.435), (0.258, 1.415), (0.2595, 1.39), (0.2595, 1.375), (0.259, 1.35), (0.256, 1.325),
    (0.252, 1.30), (0.246, 1.28), (0.239, 1.26), (0.232, 1.24), (0.225, 1.22), (0.214, 1.20), (0.198, 1.182),
    (0.178, 1.17), (0.15, 1.175), (0.10, 1.245), (0.052, 1.30),
    (0.058, 1.316), (0.076, 1.326), (0.089, 1.34), (0.106, 1.36), (0.126, 1.38), (0.149, 1.40), (0.172, 1.41),
    (0.195, 1.424), (0.215, 1.434), (0.233, 1.443)])
C.EAR_A = (0.075, 1.318)    # inner base
C.EAR_B = (0.19, 1.19)      # outer base
C.EAR_T = (0.247, 1.45)     # tip
C.EAR_R = 0.004
EAR_N = nrm(V(0.417, -0.347, 0.84))           # mean ear facing (her left): front, out and a little down
# the ear is a cone open to the front-out: its mid-surface z runs from the inner edge (leaning back toward the tip, as
# the sheet's side view) across a rounded hollow (deepest mid-width) to the outer edge, which rolls forward (3/4 view:
# the near ear stays close to the head, the far one shows wide)
_OUT = EAR_POLY[:15][::-1]                    # outer edge, bottom → tip
_INN = EAR_POLY[15:]                          # inner edge (base inside the skull) → tip
_OY, _OX = np.r_[_OUT[:, 1]], np.r_[_OUT[:, 0]]
_IY, _IX = np.r_[_INN[:, 1], EAR_POLY[0, 1]], np.r_[_INN[:, 0], EAR_POLY[0, 0]]
EAR_ZI = ([1.17, 1.31, 1.36, 1.40, 1.44, 1.45], [0.0, 0.0, -0.006, -0.02, -0.04, -0.044])     # inner edge z
EAR_ZO = ([1.17, 1.25, 1.31, 1.36, 1.40, 1.44, 1.45], [-0.09, -0.07, -0.052, -0.045, -0.044, -0.042, -0.044])  # outer edge z
EAR_DZ = 0.008        # whole ear a little forward (3/4 match; the side sheet draws the two ears inconsistently)
EAR_KD = 0.45                                 # hollow depth / ear width


def _poly_sdf(px, py, poly):
    """Signed distance to a closed 2D polygon (− inside), vectorised."""
    a = poly; b = np.roll(poly, -1, 0)
    d = np.full(np.shape(px), np.inf); inside = np.zeros(np.shape(px), bool)
    for (ax, ay), (bx, by) in zip(a, b):
        ex, ey = bx - ax, by - ay; wx, wy = px - ax, py - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * t, wy - ey * t))
        c = ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay + 1e-12) + ax)
        inside ^= c
    return np.where(inside, -d, d)


def ear_w(x, y):
    xi = np.interp(y, _IY, _IX); xo = np.interp(y, _OY, _OX)
    return (x - xi) / np.maximum(xo - xi, 0.012), xi, xo


def ear_mid_z(x, y):
    w, xi, xo = ear_w(x, y); wc = np.clip(w, 0, 1)
    zi = np.interp(y, *EAR_ZI) + EAR_DZ; zo = np.interp(y, *EAR_ZO) + EAR_DZ
    return zi + (zo - zi) * wc - EAR_KD * (xo - xi) * 4 * wc * (1 - wc)


def ear_plane_z(x, y):                        # (name kept: the ear's mid-surface)
    return ear_mid_z(x, y)


def _mid_slope(x, y, h=1e-3):
    gx = (ear_mid_z(x + h, y) - ear_mid_z(x - h, y)) / (2 * h); gy = (ear_mid_z(x, y + h) - ear_mid_z(x, y - h)) / (2 * h)
    return 1 / np.sqrt(1 + gx * gx + gy * gy)


def ear_th(y):
    return 0.003 + 0.0075 * np.clip((1.445 - y) / 0.2, 0, 1) ** 0.8      # half thickness: thin toward the tip


def ear_front2d(x, y, inset=0.0):
    return _poly_sdf(x, y, EAR_POLY) + inset


def ear_zfront(y):        # (legacy hook) front face at the ear's mid-width
    return ear_mid_z(0.17, y) + ear_th(y)


def _ear_solid_c(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    slab = (np.abs(z - ear_mid_z(x, y)) - ear_th(y)) * _mid_slope(x, y)
    return smax(ear_front2d(x, y), slab, 0.0022)          # crisp rim + tip


def _cup_c(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    zp = ear_mid_z(x, y); th = ear_th(y)
    depth = np.minimum(0.008, th * 0.7)
    return smax(ear_front2d(x, y, 0.017), ((zp + th - depth) - z) * _mid_slope(x, y), 0.005)


def _ear_sdf_side_c(P, s):
    return smax(_ear_solid_c(P, s), -_cup_c(P, s), 0.004)


def _ear_mark_c(p, s):
    """Inner-ear (team) region, + inside: the hollow front, inset from the fawn rim, above the skull."""
    x, y, z = p[..., 0] * s, p[..., 1], p[..., 2]
    front = z > ear_mid_z(x, y) - 0.001
    return np.where(front, -ear_front2d(x, y, 0.015), -1.0)


def _ear_front_n_c(p, s):
    """Front normal of the ear's mid-surface at p (her side s)."""
    x, y = p[..., 0] * s, p[..., 1]; h = 1e-3
    gx = (ear_mid_z(x + h, y) - ear_mid_z(x - h, y)) / (2 * h); gy = (ear_mid_z(x, y + h) - ear_mid_z(x, y - h)) / (2 * h)
    n = np.stack([-gx * s, -gy, np.ones_like(gx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# per-side ear pitch about the root (+ = tip forward): the side sheet draws her far (left) ear ahead of the near one
EAR_PITCH = {1: 0.2, -1: -0.08}   # far (left) ear tips 11° forward, near (right) 5° back (side sheet), front / 3q kept ≥ 0.94
EAR_PIVOT_Y, EAR_PIVOT_Z = 1.30, -0.03
EAR_FILLET = 0.026     # ear ↔ skull blend radius


def _rot(s):
    a = EAR_PITCH[s]; c, n = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -n], [0, n, c]])


def ear_to_canon(P, s):
    if not EAR_PITCH[s]: return P
    o = np.array([0.0, EAR_PIVOT_Y, EAR_PIVOT_Z]); return (np.asarray(P) - o) @ _rot(s) + o      # R^T (P − o) + o


def ear_to_world(P, s):
    if not EAR_PITCH[s]: return P
    o = np.array([0.0, EAR_PIVOT_Y, EAR_PIVOT_Z]); return (np.asarray(P) - o) @ _rot(s).T + o


def ear_solid(P, s): return _ear_solid_c(ear_to_canon(P, s), s)
def _cup(P, s): return _cup_c(ear_to_canon(P, s), s)
def ear_sdf_side(P, s): return _ear_sdf_side_c(ear_to_canon(P, s), s)
def ear_mark(p, s): return _ear_mark_c(ear_to_canon(p, s), s)
def ear_front_n(p, s): return _ear_front_n_c(ear_to_canon(p, s), s) @ _rot(s).T


EAR_YLO = (1.30, 1.15)   # ring start height at the inner (w 0) / outer (w 1) edge
EAR_FOOT = 0.015     # head faces within 2 cm of the ear solid are cut (a footprint wide enough for a smooth ear root)


def add_ear(B, s, n_rings=9, tip_pow=0.8):
    """Pip's ear sweep: cut the head faces the ear stands on, then walk each base-loop vertex up the ear surface at its
    own fraction across the ear (w) and through its thickness (r), to the tip — the slices of the hollow cone are not
    star-shaped round a centroid, so the shared centroid ray sweep cannot mesh it."""
    P = np.array(B.v)
    hf = [i for i, f in enumerate(B.f) if B.tag[f[0]] == 'head' and P[list(f)].mean(0)[1] > 1.17]
    dval = ear_solid(np.array([P[list(B.f[i])].mean(0) for i in hf]), s)
    for foot in (EAR_FOOT, EAR_FOOT - 0.003, EAR_FOOT + 0.003, EAR_FOOT - 0.006, EAR_FOOT + 0.006, EAR_FOOT - 0.009):
        fs = [i for i, d in zip(hf, dval) if d < foot]           # one clean footprint loop (a pitched ear can split it)
        try: loop = CM.boundary_loop([B.f[i] for i in fs]); break
        except AssertionError: continue
    sf = set(fs); B.f = [f for i, f in enumerate(B.f) if i not in sf]
    base = ear_to_canon(P[loop], s)
    xs = base[:, 0] * s; ys = base[:, 1]
    # the footprint is a strip along the skull: split its loop at the inner-most / outer-most vertices into a front
    # and a back chain, and spread each over the full ear width by arc length (w 0 → 1), front r = +1, back r = −1
    wa, _, _ = ear_w(xs, ys)
    n0 = len(loop); i0 = int(np.argmin(wa)); i1 = int(np.argmax(wa))
    idx = np.r_[np.arange(n0), np.arange(n0)]
    ca = list(idx[i0:i0 + ((i1 - i0) % n0) + 1]); cb = list(idx[i1:i1 + ((i0 - i1) % n0) + 1])
    # the footprint loop's vertices sit unevenly on the two sides (the strip hugs the skull), so the rings are spread
    # evenly round the ear section instead: loop position u → angle θ, w = (1 − cos θ)/2 across, r = ± sin θ through
    za = np.mean(base[ca, 2] - ear_mid_z(xs[ca], ys[ca])); zb_ = np.mean(base[cb, 2] - ear_mid_z(xs[cb], ys[cb]))
    th_ = 2 * np.pi * ((np.arange(n0) - i0) % n0) / n0
    w = (1 - np.cos(th_)) / 2; r = np.sin(th_) * (1.0 if za > zb_ else -1.0)
    tip_y = C.EAR_T[1] - 0.006                     # last ring well below the tip: the fan closes to a point, not a flat top
    prev = loop; rr = [list(loop)]
    bl0 = {k: (0.3 if k == 1 else 0.0) for k in range(1, n_rings + 1)}
    for k in range(1, n_rings + 1):
        t = ((k - 1) / (n_rings - 0.5)) ** tip_pow
        ylo = EAR_YLO[0] + (EAR_YLO[1] - EAR_YLO[0]) * w          # the ear's lower edge: inner root → free outer corner
        y = ylo + (tip_y - ylo) * t
        y = ys * bl0[k] + y * (1 - bl0[k])
        wk, xi, xo = ear_w(np.zeros_like(y), y)
        x = xi + w * (xo - xi)
        bl = bl0[k]                                           # ring 1 = the ear's lower edge, then free
        x = xs * bl + x * (1 - bl)
        zb = base[:, 2] * bl + (ear_mid_z(x, y) + r * ear_th(y)) * (1 - bl)
        Q = ear_to_world(np.stack([x * s, y, zb], -1), s)
        R = B.add(Q, 'ear')
        B.band(prev, R); prev = R; rr.append(list(R))
    tx, ty = C.EAR_T
    tip = B.add(ear_to_world(V(tx * s, ty, float(ear_mid_z(np.array([tx]), np.array([ty]))[0])), s), 'ear')[0]
    n = len(prev)
    for k in range(n): B.f.append((int(prev[k]), int(prev[(k + 1) % n]), int(tip)))
    kb = int(np.argmin(base[:, 2]))
    B.seam_loop(loop); B.seam_col(rr, kb); B.seams.append((int(prev[kb]), int(tip)))
    return len(loop)


# ------------------------------------------------------------------------------------------------ neck (thick fur neck)
_torso0 = CS.torso_core


def torso_core(P, neck=True):
    d = _torso0(P, neck)
    if neck:
        d = smin(d, round_cone(P, V(0, 0.945, -0.006), V(0, 1.02, 0.0), 0.07, 0.072), 0.02)
    return d


# ------------------------------------------------------------------------------------------------ arms / legs
ARM_REF_R = [0.040, 0.036, 0.033, 0.031, 0.031]
ARM_PTS = [V(0.135, 0.905, -0.035), V(0.146, 0.83, -0.037), V(0.157, 0.75, -0.037), V(0.17, 0.665, -0.035),
           V(0.182, 0.585, -0.03)]
ARM_REF_PTS = [V(0.13, 0.885, -0.035)] + ARM_PTS[1:]
ARM_PATH = [V(0.145, 0.885, -0.036), V(0.148, 0.845, -0.037), V(0.152, 0.805, -0.037), V(0.156, 0.765, -0.037),
            V(0.161, 0.725, -0.036), V(0.166, 0.685, -0.035), V(0.172, 0.645, -0.034), V(0.177, 0.605, -0.032),
            V(0.183, 0.565, -0.031), V(0.187, 0.528, -0.03), V(0.19, 0.495, -0.029)]   # into the paw (bottom 0.48)
ARM_REST = dict(uArm=(0.15, 0.925, -0.035), fArm=(0.158, 0.745, -0.037), hand=(0.184, 0.56, -0.03))   # = heroine-geo PIP.armRest


def paw_ref(P, s):
    q = round_cone(P, V(0.182 * s, 0.585, -0.03), V(0.187 * s, 0.55, -0.03), 0.031, 0.033)
    q = smin(q, ellipsoid(P, (0.19 * s, 0.52, -0.028), (0.033, 0.04, 0.036)), 0.022)      # round cream mitten (bottom 0.48)
    q = smin(q, ellipsoid(P, (0.175 * s, 0.532, 0.002), (0.012, 0.015, 0.012)), 0.01)     # thumb
    return q


LEG_Y = [0.07, 0.10, 0.13, 0.17, 0.21, 0.25, 0.29, 0.33, 0.37, 0.42, 0.47, 0.52, 0.57, 0.62, 0.67]
LEG_R = [0.034, 0.035, 0.0365, 0.039, 0.042, 0.045, 0.0475, 0.0495, 0.052, 0.0555, 0.059, 0.063, 0.067, 0.069, 0.069]
LEG_X = ([0.07, 0.20, 0.30, 0.37, 0.44, 0.52, 0.60, 0.67], [0.088, 0.0855, 0.0835, 0.082, 0.08, 0.077, 0.074, 0.07])
LEG_Z = ([0.07, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.67], [-0.015, -0.015, -0.015, -0.013, -0.009, -0.002, 0.006, 0.012])   # lower legs 1.5 cm back (sheet side)
LEG_KZ = ([0.07, 0.14, 0.20, 0.26, 0.32, 0.40, 0.48, 0.67], [0.80, 0.82, 0.86, 0.9, 0.92, 0.92, 0.9, 0.88])
SOCK_OFF = 0.0055
SOCK_TOP = 0.30
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.069, 0.062, 0.05, 0.045, 0.035]
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None: _leg_r = _Pchip(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    bump = 0.0025 * np.exp(-((y - 0.25) / 0.04) ** 2) + 0.002 * np.exp(-((y - 0.40) / 0.05) ** 2)   # calf, lower thigh
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.092, 0.06, 0.078))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - SOCK_OFF
    return smax(d, np.maximum(P[..., 1] - SOCK_TOP, 0.075 - P[..., 1]), 0.002)


# ------------------------------------------------------------------------------------------------ tail (curls up behind)
TAIL = [V(0.0, 0.6, -0.16), V(-0.004, 0.565, -0.2), V(-0.004, 0.53, -0.238), V(0.008, 0.512, -0.27),
        V(0.03, 0.525, -0.293), V(0.052, 0.565, -0.302)]
TAIL_R = [0.025, 0.029, 0.032, 0.034, 0.033, 0.029]
TAIL_TIP = V(0.064, 0.628, -0.292)
TAIL_REST = TAIL + [V(0.062, 0.618, -0.294)]       # = heroine-geo PIP.tail (rig tail bones)
TAIL_ROOT = [V(0.0, 0.655, -0.10), V(0.0, 0.625, -0.128)]


def tail_sdf(P):
    """Round fawn tail: out of the dress back, down and back, curling up behind her, a soft point at the tip."""
    d = chain(P, TAIL_ROOT + TAIL, [0.018, 0.021] + TAIL_R, 0.03)
    return smin(d, round_cone(P, TAIL[5], TAIL_TIP, 0.029, 0.011), 0.02)


def tail_s(P):
    pts = TAIL + [TAIL_TIP]
    seg = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])])])
    best = np.full(P.shape[:-1], 1e9); sv = np.zeros(P.shape[:-1])
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        dd = np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)
        m = dd < best; best = np.where(m, dd, best); sv = np.where(m, seg[i] + t * np.linalg.norm(ab), sv)
    return sv, seg[-1]


# ------------------------------------------------------------------------------------------------ knit dress: bodice
# rows (y, half-width x, front z, back z): waist seam 0.715, soft chest, the top hugging the neck at the shoulders
TEE_ROWS = [(0.705, 0.121, 0.115, -0.114), (0.72, 0.118, 0.113, -0.112), (0.75, 0.118, 0.115, -0.11), (0.79, 0.122, 0.121, -0.108),
            (0.83, 0.127, 0.124, -0.106), (0.87, 0.129, 0.12, -0.104), (0.90, 0.128, 0.11, -0.10), (0.925, 0.124, 0.098, -0.095),
            (0.945, 0.114, 0.088, -0.09), (0.958, 0.098, 0.082, -0.084), (0.966, 0.084, 0.078, -0.08)]
_TY = np.array([r[0] for r in TEE_ROWS])
TEE_K = 2.3


def tee_axes(y):
    return [np.interp(y, _TY, [r[k] for r in TEE_ROWS]) for k in (1, 2, 3)]


def tee_sdf(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax, zf, zb = tee_axes(y)
    zc = (zf + zb) / 2; az = (zf - zb) / 2
    r = (np.abs(x / ax) ** TEE_K + np.abs((z - zc) / az) ** TEE_K) ** (1 / TEE_K)
    return np.maximum((r - 1) * np.minimum(ax, az), np.maximum(_TY[0] - y, y - _TY[-1]))


def tee(nu=48, nrow=18):
    th = np.linspace(0, TAU, nu, endpoint=False)
    T = np.array(TEE_ROWS); f = _Pchip(T[:, 0], T[:, 1:], axis=0)
    ys = T[0, 0] + (T[-1, 0] - T[0, 0]) * (1 - np.cos(np.linspace(0, np.pi, nrow))) / 2
    rows = []
    for y in ys:
        ax, zf, zb = f(y); zc = (zf + zb) / 2; az = (zf - zb) / 2
        c, s_ = np.cos(th), np.sin(th)
        ex = np.sign(s_) * np.abs(s_) ** (2 / TEE_K); ez = np.sign(c) * np.abs(c) ** (2 / TEE_K)
        rows.append(np.stack([ex * ax, np.full(nu, y), zc + ez * az], -1))
    return CC.piece('blouse', np.array(rows), close_u=True, thick=0.003, mat='blouse')


SQ_X, SQ_Y = 0.084, 0.85      # the square neckline's inner corner (front)
BAND_W = 0.037


def _band_path():
    """Centre line of the grey square neckline band (her left half, front bottom centre → over the shoulder → back
    centre), on the bodice surface."""
    xm = SQ_X + BAND_W / 2; yb = SQ_Y - BAND_W / 2
    pts = [V(0.0, yb, 0.2), V(xm - 0.03, yb, 0.2), V(xm - 0.008, yb + 0.002, 0.2), V(xm, yb + 0.012, 0.2), V(xm, yb + 0.04, 0.2),
           V(xm, 0.90, 0.2), V(xm, 0.93, 0.15)]
    # over the shoulder: top of the bodice round to the back
    for t in np.linspace(0.1, 1.0, 8):
        a = t * np.pi
        pts.append(V(xm + 0.006 * np.sin(a), 0.955 + 0.004 * np.sin(a), 0.11 * np.cos(a) - 0.0))
    pts += [V(xm - 0.02, 0.935, -0.2), V(xm - 0.06, 0.932, -0.2), V(0.0, 0.932, -0.2)]
    return pts


def collar(nseg=44):
    """Wide grey square neckline band (neutral grey): a flat strip 1.5 mm proud of the bodice, square at the front,
    over the shoulders, straight across the back."""
    outer = lambda P: tee_sdf(P) - 0.0015
    half = _band_path()
    path = []
    for p in half:
        q = p.copy()
        d = nrm(V(q[0], 0, q[2]) - V(0, 0, (TEE_ROWS[0][2] + TEE_ROWS[0][3]) / 2) + V(0, 0, 1e-6))
        o = V(0, q[1], -0.004)
        path.append(CM.raycast(outer, o[None], d[None], tmax=0.4)[0])
    path = CC.resample(path, nseg // 2)
    full = np.vstack([path[::-1] * V(-1, 1, 1), path[1:]])
    G = []
    for i, p in enumerate(full):
        n = C._grad(outer, p)
        tg = full[min(i + 1, len(full) - 1)] - full[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
        w = BAND_W / 2 * (1.0 if p[2] > -0.03 else 0.7)
        G.append([C.project_to(outer, p - sd * w, 0.0015), p + n * 0.0015, C.project_to(outer, p + sd * w, 0.0015)])
    G = np.array(G).transpose(1, 0, 2)
    return CC.piece('collar', G, thick=0.003, mat='strap')


# ------------------------------------------------------------------------------------------------ puff sleeves + cuffs
SLEEVE_R = [0.048, 0.06, 0.065, 0.062, 0.052, 0.047]    # puff: full over the upper arm, gathered into the cuff
SLEEVE_END = 0.766
CUFF_LEN = 0.036


def _arm_path(s):
    A = [C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.35] + list(C.ARM[s])
    path = CC.resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -(SLEEVE_END - CUFF_LEN))
    return path, seg, seg[min(iend, len(seg) - 1)]


def _ring(path, seg, st, s, r, th, kz=1.0):
    c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
    i = min(np.searchsorted(seg, st), len(path) - 1)
    tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
    a, b = CC.frame_from(tg, (0, 0, 1.0))
    if s < 0: a = -a
    D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b * kz
    return c + D * np.asarray(r)[..., None] if np.ndim(r) else c + D * r


def sleeve(s, nu=24):
    path, seg, L = _arm_path(s)
    L0 = L - CUFF_LEN
    stations = list(np.linspace(0, L0 + 0.004, 15))
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for st in stations:
        t = min(st / max(L0, 1e-6), 1.0)
        r = np.interp(t, [0, 0.2, 0.42, 0.66, 0.88, 1.0], SLEEVE_R)
        g = sstep(0.75, 1.0, t) + sstep(0.12, 0.0, t)              # gathers at the cap and the cuff
        r = r * (1 + 0.035 * g * np.cos(th * 9))
        rows.append(_ring(path, seg, st, s, r, th))
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='blouse')


def cuff(s, nu=24):
    """Sleeve cuff band (TEAM) 0.73 … 0.766: a soft fat ring round the puff's gathered end."""
    path, seg, L = _arm_path(s)
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for u, dr in ((0.0, -0.003), (0.08, 0.003), (0.25, 0.006), (0.5, 0.007), (0.75, 0.006), (0.92, 0.003), (1.0, -0.003)):
        st = L - CUFF_LEN + u * CUFF_LEN
        rows.append(_ring(path, seg, st, s, SLEEVE_R[-1] + dr, th))
    return CC.piece('sleeveCuff' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='tbow')


# ------------------------------------------------------------------------------------------------ A-line skirt + hem band
SK_TOP, SK_HEM = 0.725, 0.375
HEM_TOP = 0.432
_SKY = [0.735, 0.725, 0.70, 0.67, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.41, 0.39, 0.375]
_SKR = [0.12, 0.121, 0.135, 0.151, 0.163, 0.178, 0.19, 0.2, 0.207, 0.211, 0.2125, 0.212, 0.209]    # front half-width
_SKF = [0.113, 0.114, 0.121, 0.131, 0.141, 0.153, 0.163, 0.171, 0.177, 0.18, 0.179, 0.175, 0.168]  # front z
_SKB = [-0.112, -0.113, -0.122, -0.133, -0.142, -0.155, -0.168, -0.18, -0.191, -0.198, -0.2, -0.196, -0.188]  # back z
_skf = _Pchip(_SKY[::-1], np.stack([_SKR, _SKF, _SKB], -1)[::-1], axis=0)
SK_K = 2.15


def sk_rows(y):
    y = np.clip(y, _SKY[-1], _SKY[0]); r, f, b = _skf(y).T if np.ndim(y) else _skf(y)
    return r, f, b


def _sk_ring(y, th, dr=0.0, fl=0.0):
    r, f, b = sk_rows(y); zc = (f + b) / 2; a = (f - b) / 2
    c, s_ = np.cos(th), np.sin(th)
    ex = np.sign(s_) * np.abs(s_) ** (2 / SK_K); ez = np.sign(c) * np.abs(c) ** (2 / SK_K)
    k = 1 + fl * np.cos(th * 26)
    return np.stack([ex * (r + dr) * k, np.full(th.shape, y), zc + ez * (a + dr) * k], -1)


def _hem_y(th):
    return SK_HEM + 0.012 * np.sin(th) ** 2 + 0.006 * (np.cos(th) < 0) * np.cos(th) ** 2   # a soft smile: sides / back higher


def skirt(nu=72, nrow=14):
    """A-line knit skirt: gathered softly at the waist seam, rounded bell flare, soft rib flutes toward the hem."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    yh = _hem_y(th) + (HEM_TOP - SK_HEM) - 0.004
    rows = []
    for t in np.linspace(0, 1, nrow):
        y = SK_TOP + (yh - SK_TOP) * (1 - (1 - t) ** 1.15)
        R = _sk_ring(SK_TOP, th) * 0
        for j in range(nu):
            R[j] = _sk_ring(y[j], th[j:j + 1], 0.0, 0.004 * t)[0]
        rows.append(R)
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.003, mat='skirt')


def hem_band(nu=72):
    """TEAM hem band 0.375 … 0.432: a soft rounded band, 2–4 mm proud of the skirt, rounded bottom edge."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    yh = _hem_y(th)
    rows = []
    for u, dr in ((0.0, -0.001), (0.06, 0.0025), (0.3, 0.0035), (0.7, 0.004), (0.9, 0.0035), (0.97, 0.0015), (1.0, -0.003)):
        y = yh + (HEM_TOP - SK_HEM) * (1 - u)
        R = np.array([_sk_ring(y[j], th[j:j + 1], dr)[0] for j in range(nu)])
        rows.append(R)
    return CC.piece('skirtHem', np.array(rows), close_u=True, thick=0.003, mat='tbow')


# ------------------------------------------------------------------------------------------------ leg warmers / boots
WARM_TOP, WARM_BOT = 0.285, 0.15
_WY = [0.15, 0.165, 0.18, 0.2, 0.22, 0.24, 0.257, 0.271, 0.281, 0.287]
_WR = [0.048, 0.054, 0.059, 0.058, 0.061, 0.06, 0.06, 0.057, 0.052, 0.046]     # slouchy barrel, soft bunches     # slouchy, three soft bunches


def warmer(s, nu=22, nrow=16):
    th = np.linspace(0, TAU, nu, endpoint=False)
    ys = np.linspace(WARM_BOT, WARM_TOP, nrow)
    rows = []
    for y in ys:
        c = V(np.interp(y, *LEG_X) * s, y, np.interp(y, *LEG_Z))
        r = np.interp(y, _WY, _WR)
        out = np.clip(np.sin(th) * s, 0, 1)                 # bunch on the outer side (keeps the gap between the legs)
        wob = 1 + (0.03 + 0.05 * out) * np.sin(y * 230 + th * 2) * sstep(0.17, 0.2, y) * sstep(0.3, 0.27, y)
        rx = r * wob; rz = r * 0.95 * wob
        p = np.stack([c[0] + np.sin(th) * rx, np.full(nu, y) - 0.004 * np.cos(th) * (y > 0.29), c[2] + np.cos(th) * rz], -1)
        rows.append(p)
    rows = rows[::-1]
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


SHOE_SCALE = V(1.18, 1.32, 1.02)    # chunky round-toed boot foot (sheet front ±0.075, side −0.06 … +0.15)
BOOT_TOP = 0.165


def boot_shaft(s, nu=24):
    """Ankle-boot shaft: an elliptical tube from the foot up round the ankle to 0.165, its top edge rolled."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    cx = 0.089 * s
    for y, rx, rz, dz in ((0.05, 0.058, 0.084, 0.012), (0.07, 0.058, 0.08, 0.008), (0.09, 0.058, 0.074, 0.004),
                          (0.11, 0.058, 0.07, 0.0), (0.13, 0.058, 0.068, -0.002), (0.15, 0.059, 0.068, -0.003),
                          (BOOT_TOP - 0.004, 0.06, 0.069, -0.003), (BOOT_TOP, 0.056, 0.065, -0.003), (BOOT_TOP - 0.006, 0.05, 0.059, -0.003)):
        rows.append(np.stack([cx + np.sin(th) * rx, np.full(nu, y) + 0.004 * (-np.cos(th)) * (y > 0.14), dz - 0.015 + np.cos(th) * rz], -1))
    return CC.piece('shoeTop' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='shoe')


def boot_strap(s, nu=16):
    """Instep strap across the boot front (y 0.095 … 0.12) with a square buckle on the outer side."""
    cx = 0.089 * s
    th = np.linspace(-1.5, 1.5, nu)
    G = []
    for y in (0.098, 0.106, 0.114, 0.122):
        r = np.interp(y, [0.09, 0.11, 0.13], [0.075, 0.071, 0.069]) + 0.004
        G.append(np.stack([cx + np.sin(th) * r * 0.86, np.full(nu, y) + 0.012 * np.cos(th) ** 2, -0.011 + np.cos(th) * r * 1.08], -1))
    return CC.piece('shoeStrap' + ('L' if s > 0 else 'R'), np.array(G), thick=0.003, mat='sole')


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.004 * s, 0, -0.015)
            out.append(pc)
        out.append(boot_shaft(s))
        out.append(boot_strap(s))
    return out


# ------------------------------------------------------------------------------------------------ star clip / tank
def _head_and_ears(P): return smin(head_sdf(P), smin(ear_solid(P, 1), ear_solid(P, -1), 0.01), 0.015)


_fn = nrm(V(0.34, 0.16, 0.93))       # her LEFT ear base, facing out-front
STAR_R = 0.052
STAR_O = None   # set in apply()


def star(nu=40):
    """Five-point star clip (TEAM) on her left ear base."""
    a, b = CC.frame_from(_fn)
    th = np.linspace(0, TAU, nu, endpoint=False) + np.pi / 2
    k = (np.arange(nu) % (nu // 5)) / (nu // 5)                 # 0..1 per point
    pet = 0.5 + 0.5 * np.abs(1 - 2 * k) ** 1.6                 # points at k = 0, valleys at 0.5
    rows = []
    for rr, hh in ((0.02, 0.008), (0.4, 0.0075), (0.75, 0.0055), (0.93, 0.003), (1.0, 0.0), (0.9, -0.0025), (0.5, -0.0035), (0.02, -0.0035)):
        r = STAR_R * rr * np.where(rr > 0.05, pet, 1.0)
        rows.append(STAR_O + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * r[:, None] + _fn * hh)
    R = np.array(rows)
    # the flat star sits in the concave ear / skull junction: lift each column just clear of the fur (same push for
    # all its rows, so the thickness stays even)
    for _ in range(4):
        d = _head_and_ears(R.reshape(-1, 3)).reshape(R.shape[:2])
        push = np.max(np.maximum(0.0, 0.0025 - d), axis=0)
        R = R + push[None, :, None] * _fn
    return [CC.piece('hbow', R, close_u=True, mat='hbow')]


head_bow = star     # (preview tools)
TANK_C = V(0.0, 0.80, -0.165); TANK_H = 0.125; TANK_RX = 0.082; TANK_RZ = 0.058


def tank(nu=24):
    """Grey upright capsule on the back (sheet back ±0.082, 0.665 … 0.92; side z −0.24 … −0.10)."""
    rows = []
    th = np.linspace(0, TAU, nu, endpoint=False)
    prof = [(-1.0, 0.0), (-0.99, 0.45), (-0.95, 0.75), (-0.87, 0.93), (-0.76, 1.0), (0.45, 1.0), (0.62, 0.96), (0.76, 0.86),
            (0.87, 0.7), (0.95, 0.47), (0.99, 0.22), (1.0, 0.0)]
    for u, f in prof:
        f = max(f, 1e-3)
        rows.append(TANK_C + np.stack([np.sin(th) * TANK_RX * f, np.full(nu, u * TANK_H), np.cos(th) * TANK_RZ * f], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], TANK_C + V(0, -TANK_H, 0), TANK_C + V(0, TANK_H, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    return pc


def tank_cap():
    return CC.disc('tankCap', TANK_C + V(0.0, TANK_H + 0.008, 0.0), V(0, 1, 0), 0.026, 0.03, mat='tank')


def all_pieces():
    P = [tee(), collar(), sleeve(1), sleeve(-1), cuff(1), cuff(-1), skirt(), hem_band(), warmer(1), warmer(-1)]
    P += shoes() + star() + [tank(), tank_cap()]
    return P


# ------------------------------------------------------------------------------------------------ paint
def cream_face(x, y, z):
    """→ cream weight on the head: muzzle, lower cheeks, chin + throat (side: the edge runs from under the eye down
    and back to the neck), the brow dots."""
    ax = np.abs(x)
    yb = 1.093 + 0.012 * np.exp(-((ax - 0.045) / 0.03) ** 2) - 0.06 * sstep(0.13, 0.19, ax)   # under the eyes, wide
    yb = np.minimum(yb, 1.093 + 0.75 * (z - 0.13))           # side: back-down along the jaw to the throat
    m = np.clip((yb - y) / 0.004 + 0.5, 0, 1) * (z > -0.02)
    brow = 1 - ((ax - 0.07) / 0.022) ** 2 - ((y - 1.196) / 0.0145) ** 2
    m = np.maximum(m, np.clip(brow / 0.15, 0, 1) * (z > 0.08))
    return m


def paint(R, team_default=True):
    P, N, part, reg = R['P'], R['N'], R['part'], R['reg']
    H, W = part.shape
    col = np.zeros((H, W, 3)); team = np.zeros((H, W)); shade = np.zeros((H, W)); patent = np.zeros((H, W))
    ok = part >= 0
    x, y, z = (np.nan_to_num(P[..., k]) for k in range(3))
    Pk = np.stack([x, y, z], -1)
    nrm_ = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    hex3 = CP.hex3; RG = CP.REGIONS
    def put(mask, c, a=1.0):
        a = np.where(mask, a, 0.0)[..., None]
        col[:] = col * (1 - a) + hex3(c) * a
    def is_(name): return part == CP.PARTS.index(name)
    def soft(d, w=0.0012): return np.clip(d / w + 0.5, 0, 1)
    inner = reg == -2
    ax_ = np.abs(x)

    # ---- fur: fawn; cream muzzle / cheeks / throat / brow dots, cream paws, tail underside + tip
    b = is_('body'); put(b, FUR)
    head = b & ((reg == RG.index('head')) | (reg == RG.index('neck')))
    put(head, CREAM, cream_face(x, y, z))
    nk = b & (y < 1.0) & (y > 0.8) & (z > 0.0)
    put(nk, CREAM, soft(0.055 - ax_ + 0.02 * sstep(0.95, 0.86, y), 0.004))
    put(head & (z > 0.19), NOSE_C, soft(1 - (x / 0.031) ** 2 - ((y - 1.085) / 0.021) ** 2, 0.15))   # (face decal too)
    for s in (1, -1):
        e = b & (np.sign(x) == s) & (y > 1.16)
        m = ear_mark(Pk, s)
        en = ear_front_n(Pk, s)
        m = np.minimum(m, ((nrm_ * en).sum(-1) - 0.2) * 0.02)
        m = np.minimum(m, _head_rows(Pk) - 0.007)                         # never on the skull or the root blend
        a = soft(m, 0.0012)
        put(e, INNER_EAR, a)                                               # fixed grey, never team (sheet colourways)
    arm = b & ((reg == RG.index('armL')) | (reg == RG.index('armR')))
    pw = 0.541 + 0.008 * np.sin(np.arctan2(x, z + 0.03) * 7)
    put(arm, CREAM, soft(pw - y, 0.003))
    tl = b & (reg == RG.index('tail'))
    sv, L = tail_s(Pk); u = sv / L
    put(tl, CREAM, soft(u - 0.68 + 0.04 * np.sin(np.arctan2(x, y - 0.5) * 6), 0.012))
    under = tl & (z > -0.27) & (u > 0.25)                              # the curl's inner (front) side
    put(under, CREAM, soft((z + 0.27) * 3 - 0.02, 0.01) * 0.0)
    # ---- knit dress: lilac, vertical rib lines, waist seam; the square neckline shows cream chest fur
    te = is_('blouse'); put(te, LILAC)
    bod = te & (tee_sdf(Pk) < 0.005)
    th = np.arctan2(x, z + 0.005)
    put(bod & (y < 0.83) | bod & (z < 0.0), LILAC_D, CP._line(np.sin(th * 26) * 0.012, 0.0011) * 0.75)
    put(bod & (z > 0.02), CREAM, soft(SQ_X + 0.004 - ax_, 0.002) * soft(y - SQ_Y + 0.004, 0.002))
    put(bod, LILAC_D, CP._line(y - 0.717, 0.0013) * 0.8)
    sl = te & ~bod
    for s in (1, -1):
        sm = sl & (np.sign(x) == s)
        a_ = np.arctan2(z + 0.037, (x - s * 0.16) * s)
        put(sm, LILAC_D, CP._line(np.sin(a_ * 9) * 0.01, 0.0011) * 0.7 * (y < 0.92))
    shade[te & inner] = 1.0
    put(is_('strap'), BAND_C)
    # ---- team pieces: cuffs + hem band (tbow), star (hbow)
    tb = is_('tbow'); put(tb, TEAM_GREY); team[tb] = 1.0
    put(tb, '#86848c', CP._line(np.sin(np.arctan2(x, z) * 60) * 0.01, 0.0012) * 0.5 * (y < 0.5))
    hb = is_('hbow'); put(hb, TEAM_GREY); team[hb] = 1.0
    # ---- skirt: lilac, rib lines, waist gather
    sk = is_('skirt'); put(sk, LILAC)
    ths = np.arctan2(x, z + 0.01)
    put(sk, LILAC_D, CP._line(np.sin(ths * 26) * 0.012, 0.0011) * 0.75)
    put(sk & (y > 0.71), LILAC_D, CP._line(y - 0.722, 0.0012) * 0.6)
    shade[sk & inner] = 1.0
    # ---- leg warmers: cream, soft fold lines
    so = is_('sock'); put(so, SOCK_C)
    for yf, k in ((0.272, 0.5), (0.236, 0.45), (0.198, 0.4)):
        put(so, SOCK_D, CP._line(y - yf - 0.006 * np.sin(np.arctan2(x - np.sign(x) * 0.085, z) * 2), 0.0016) * k)
    put(so & inner, SOCK_D); shade[so & inner] = 1.0
    # ---- boots: charcoal, a darker toe seam; strap + soles dark
    sh = is_('shoe'); put(sh, BOOT_C); put(sh & inner, BOOT_D)
    for s in (1, -1):
        fx = x - 0.09 * s
        put(sh & (np.sign(x) == s) & (y < 0.08) & (z > 0.05), BOOT_D, CP._line(np.hypot(fx * 1.1, z - 0.08) - 0.055, 0.0016) * 0.8)
    so_ = is_('sole'); put(so_, SOLE_C)
    st = so_ & (y > 0.09)
    put(st, STRAP_C)
    for s in (1, -1):
        bk = st & (np.sign(x) == s) & (x * s > 0.135)
        put(bk, BUCKLE_C, 0.9)
    # ---- tank (light grey, dark round window on the back)
    tk = is_('tank'); put(tk, TANK_BODY)
    wr = np.hypot(x, y - (TANK_C[1] - 0.015))
    put(tk & (z < TANK_C[2] - 0.03), TANK_RIM, soft(0.05 - wr, 0.002))
    put(tk & (z < TANK_C[2] - 0.03), TANK_WIN, soft(0.042 - wr, 0.002))
    put(tk, TANK_RIM, CP._line(y - (TANK_C[1] + TANK_H * 0.5), 0.0016) * 0.6)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global STAR_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    C.ear_front2d = ear_front2d; C.ear_zfront = ear_zfront; C.ear_sdf_side = ear_sdf_side; CM.ear_solid = ear_solid
    C.ear_mark = ear_mark
    CM.add_ear = add_ear
    # a wider fillet where the ears grow out of the skull (the 1.5 cm default leaves a crease line at the root)
    _hd = lambda P: CM.head_v4(P)
    _tq = lambda P: C.torso_core(P, neck=True)
    def _ears_j(P, k=EAR_FILLET):
        return smin(smin(_hd(P), _tq(P), CM.K_J), smin(ear_sdf_side(P, 1), ear_sdf_side(P, -1), 0.01), k)
    CM.FIELDS['head'] = _ears_j
    CM.FIELDS['earL'] = lambda P: smin(ear_sdf_side(P, 1), _hd(P), EAR_FILLET)
    CM.FIELDS['earR'] = lambda P: smin(ear_sdf_side(P, -1), _hd(P), EAR_FILLET)
    C.torso_core = torso_core
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}
    CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = list(TAIL_ROOT)
    o = _surface(_head_and_ears, V(0.10, 1.285, 0.0), _fn)
    STAR_O = o + _fn * 0.006
    C.HBOW_O = STAR_O; C.HBOW_F = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    # face: atlas window y 1.0 … 1.2 (= src/game/heroine-face.js FACE_SPEC.pip win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.0, y1=1.2, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.093, y=1.13, rx=0.041, ry=0.039)
    C.FACE_MOUTH = dict(x=0.0, y=1.032, rx=0.06, ry=0.02, half_w=0.062, cover=CREAM)
    CP.paint = paint


def _surface(f, o, d):
    d = nrm(d); return CM.raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < WARM_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.012, 0.0)


def asset(G):
    # Blender's recalc picks its reference face by distance from the centre — for Pip that is a slanted face under
    # the foot cap, and it flips the whole (consistently wound, outward) cage. Keep the cage outward by its volume.
    _recalc = G['recalc_normals']
    def recalc_normals(ob):
        _recalc(ob)
        if ob.name != 'body_cage': return
        import bmesh
        bm = bmesh.new(); bm.from_mesh(ob.data)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(ob.data)
        bm.free()
    G['recalc_normals'] = recalc_normals
    G['GROUPS'] = [('blouse', ('blouse', 'collar', 'sleeve')), ('skirt', ('skirt',)), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'sole')), ('hbow', ('hbow',)), ('tank', ('tank',))]
    G['TOPS'] = ('blouse',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=FUR, blouse=LILAC, skirt=LILAC, sock=SOCK_C, shoe=BOOT_C, sole=SOLE_C, hbow=TEAM_GREY,
                        tbow=TEAM_GREY, strap=BAND_C, tank=TANK_BODY)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8)
    G['VIEWS'] = dict(front=0, q34=float(os.environ.get('Q34', 30)), side=-80, back=180)   # 3/4 faces left (camera on her left)
    G['POSE_VIEWS'] = dict(front=0, q34=35, side=-80)
    G['GAME_INSET'] = game_inset
    G['RING_PIECES'] = tuple(G['RING_PIECES']) + ('skirtHem',)
    G['TOON_DISPLAY'] = 'neutral'
    G['TOON_HULL'] = 0.003


apply()
