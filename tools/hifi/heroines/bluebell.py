"""Bluebell (Ragdoll) — outfit A, over the 93-bone hi-fi rig (HERO=bluebell tools/hifi/chloe_asset.py).

Measured off concepts/roster/r2/bluebell_ragdoll/bluebell_ragdoll_turnaround.png (1280×720; 593 px = 1.45 m → 409 px/m,
ground row 646; front centre 193.5 px, side 835 px) and her r2 README row:
  head  crown 1.385, chin 1.05; wide fluffy cheeks with spiky tufts to ±0.21 (1.10…1.22); side: back of the head −0.19,
        forehead +0.13 (1.30), short muzzle, nose +0.17 (1.13); neck ruff spikes at the back (−0.20 @ 1.12)
  ears  tall upright triangles, tip (±0.20, 1.445), outer edge near vertical at |x| 0.20–0.215, inner base (±0.07, 1.36);
        seal-brown backs, grey (team) inner ears with cream furnishings at the inner base
  face  blue eyes (±0.083, 1.19), seal mask from a point between the eyes (1.235) over the muzzle (±0.055 @ 1.13, to 1.09),
        small dark nose (1.14), ω mouth on the mask (1.105), pink blush (±0.122, 1.135), dark brow dots (±0.065, 1.262)
  body  cream ruffle-collar blouse with long puff sleeves (±0.248 @ 0.68) and frilled cuffs (0.61), seal paws; high-waisted
        dusty-blue wide-leg culottes 0.815 → 0.29 (A-line ±0.10 → ±0.22, side +0.10…+0.14 / −0.10…−0.14) with light
        piping at the hem and pocket openings; frilly cream socks; cream ballet flats; round white backpack tank with a
        grey round window; grey pearl-and-bow clip on her LEFT ear
  tail  long plush seal-brown tail from the culottes' back (0.62) down and back to her left, tip (side) z −0.33 @ 0.42
Team colour (README): bow clip, culotte piping (hem and pockets), tank window, inner ears.
r2 mirrored her side view (it shows her left side, facing right); review renders use her right side (az −80): she is
symmetric there apart from the bow (on the far ear) and the tail's small sideways swing."""
import math
import numpy as np
import chloe as C
import chloe_model as CM
import chloe_soft as CS
import chloe_clothes as CC
import chloe_paint as CP
from chloe import V, ellipsoid, smin, smax, chain, round_cone, sstep, nrm

TAU = 2 * np.pi

# ------------------------------------------------------------------------------------------------ palette
ORANGE = '#f7efe3'     # cream fur (the name ORANGE is what quickview reads as the fur colour); spec #f3e9da
FUR = ORANGE
POINT = '#5a4a42'      # seal-brown points (spec #5a4436; sheet lit 93,80,72)
POINT_L = '#6e5d54'
CREAM = '#fffaf2'      # ear furnishings / chest fluff highlights
INNER_EAR = '#9a9298'
TEAM_GREY = '#8e9098'  # bow, piping, tank window, inner ears: the sheet's neutral team slot
BLOUSE = '#fbf4e9'; LACE = '#cdbb9f'; BTN = '#8f939b'
CUL = '#6783a6'; CUL_D = '#55709a'; PIPE = '#c3cad6'
SOCK_C = '#fdf7ee'; SOCK_D = '#e8dfd0'
SHOE_C = '#f4ede2'; SOLE_C = '#6a5c52'
STRAP_C = '#c9ccd2'
TANK_BODY = '#e9e9ea'; TANK_RIM = '#7d8188'
BROW = '#4a3d36'

C.FUR = FUR; C.INNER = TEAM_GREY
C.BLOUSE = BLOUSE; C.SKIRT = CUL; C.SOCK = SOCK_C; C.SHOE = SHOE_C; C.SOLE = SOLE_C

# ------------------------------------------------------------------------------------------------ head (v3: analytic dome)
# v3: a smooth rounded head built from the sheet's per-row profiles (front half-width, side front / back), not a visual
# hull (v2's hull read as a flat-sided, flat-topped column). Rows are superellipses (near-ellipses) whose extents follow
# monotone splines; the crown is a dome under the ears; the short muzzle, cheek-ruff spikes and the back-of-head ruff
# are their own volumes. Ears are tall pyramids (front triangle × tapering side profile), cupped, with cream tufts.
from scipy.interpolate import PchipInterpolator as _Pchip
HEAD_C = V(0.0, 1.22, 0.0)
HEAD_TOP, HEAD_BOT = 1.386, 1.045
_HR = np.array([   # y, half-width (front), front z, back z  (sheet; cheek spikes / muzzle / ruff added separately)
    (1.045, 0.060, 0.050, -0.045), (1.06, 0.088, 0.085, -0.07), (1.075, 0.118, 0.108, -0.10), (1.09, 0.148, 0.122, -0.128),
    (1.105, 0.170, 0.132, -0.150), (1.12, 0.184, 0.138, -0.163), (1.15, 0.190, 0.142, -0.172), (1.18, 0.187, 0.145, -0.173),
    (1.22, 0.189, 0.144, -0.171), (1.26, 0.195, 0.138, -0.164), (1.30, 0.192, 0.118, -0.146), (1.33, 0.172, 0.098, -0.123),
    (1.355, 0.135, 0.075, -0.096), (1.371, 0.092, 0.052, -0.068), (1.381, 0.055, 0.032, -0.042), (HEAD_TOP, 0.012, 0.008, -0.01)])
_HF = _Pchip(_HR[:, 0], _HR[:, 1:], axis=0)
HEAD_N = 2.15


def _head_rows(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    yc = np.clip(y, HEAD_BOT, HEAD_TOP)
    A = _HF(yc); a = np.maximum(A[..., 0], 0.006); zf = np.maximum(A[..., 1], 0.006); zb = np.minimum(A[..., 2], -0.006)
    c = np.where(z > 0, zf, -zb)
    r = ((np.abs(x) / a) ** HEAD_N + (np.abs(z) / c) ** HEAD_N) ** (1 / HEAD_N)
    d = (r - 1) * np.minimum(a, c)
    return np.maximum(d, np.maximum(y - HEAD_TOP, HEAD_BOT - y))


CHEEK_SPIKES = [(1.208, 0.204, 0.028), (1.165, 0.214, 0.03), (1.125, 0.202, 0.028), (1.092, 0.18, 0.024)]   # y, tip |x|, base r
RUFF_SPIKES = [(0.0, 1.15, -0.212, 0.034), (0.07, 1.145, -0.205, 0.032), (0.0, 1.10, -0.185, 0.03), (0.08, 1.095, -0.18, 0.028), (0.13, 1.08, -0.13, 0.026)]


def head_sdf(P):
    d = _head_rows(P)
    d = smin(d, ellipsoid(P, (0.0, 1.132, 0.112), (0.064, 0.046, 0.064)), 0.025)     # short rounded muzzle → +0.175
    d = smin(d, ellipsoid(P, (0.0, 1.09, 0.085), (0.052, 0.03, 0.05)), 0.02)          # chin
    d = smin(d, ellipsoid(P, (0.0, 1.058, 0.015), (0.082, 0.038, 0.068)), 0.025)        # throat fluff over the neck
    for s in (1, -1):
        for y_, xt, r0 in CHEEK_SPIKES:       # cheek ruff: spiky tufts flaring out at the bottom of the face
            d = smin(d, round_cone(P, V(0.15 * s, y_ + 0.012, -0.005), V(xt * s, y_ - 0.012, -0.015), r0, 0.004), 0.01)
        for x_, y_, zt, r0 in RUFF_SPIKES:    # back-of-head ruff spikes (side view)
            if x_ == 0 and s < 0: continue
            d = smin(d, round_cone(P, V(x_ * s, y_ + 0.012, zt + 0.06), V(x_ * 1.2 * s, y_ - 0.012, zt), r0, 0.004), 0.01)
    d = smin(d, round_cone(P, V(-0.01, 1.372, 0.02), V(-0.028, 1.398, 0.03), 0.018, 0.004), 0.01)   # crown tuft
    d = smin(d, ear_tufts(P), 0.006)
    return d


def ear_tufts(P):
    """Cream ear furnishings: soft tufts rising from the inner-ear base up the cup."""
    d = np.full(P.shape[:-1], 1.0)
    for s in (1, -1):
        for a, b, r0 in (((0.085, 1.355, 0.03), (0.118, 1.405, 0.032), 0.016), ((0.13, 1.33, 0.035), (0.155, 1.385, 0.03), 0.014),
                         ((0.1, 1.35, 0.034), (0.1, 1.392, 0.036), 0.012)):
            d = np.minimum(d, round_cone(P, V(a[0] * s, a[1], a[2]), V(b[0] * s, b[1], b[2]), r0, 0.003))
    return d


# ------------------------------------------------------------------------------------------------ ears (tall pyramids)
C.EAR_A = (0.03, 1.36)     # inner base (sunk into the crown)
C.EAR_B = (0.21, 1.262)    # outer base: the outer edge runs up near-vertical (x 0.207 … 0.20)
C.EAR_T = (0.194, 1.458)    # sharp tip
C.EAR_R = 0.006
_EY = [1.26, 1.33, 1.40, 1.43, 1.458]
_EZF = [0.085, 0.064, 0.04, 0.022, 0.003]       # ear front face (side profile: one tall ear, tip over z ≈ 0)
_EZB = [-0.085, -0.06, -0.038, -0.02, -0.003]  # back face


def ear_zfront(y): return np.interp(y, _EY, _EZF)


def ear_solid(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    return smax(C.ear_front2d(x, y), np.maximum(z - ear_zfront(y), np.interp(y, _EY, _EZB) - z), 0.005)


def ear_sdf_side(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    cav = smax(C.ear_front2d(x, y, 0.014), ear_zfront(y) - 0.02 - z, 0.005)     # the inner-ear cup
    d = smax(ear_solid(P, s), -cav, 0.004)
    return smin(d, ear_tufts(P * V(s, 1, 1) * V(s, 1, 1)), 0.005)      # cream furnishings stand in the cup


# ------------------------------------------------------------------------------------------------ arms (Momo's short arms) / legs
ARM_REF_R = [0.041, 0.037, 0.033, 0.0305, 0.030]    # v3: tapered: full upper arm (sheet side 0.079 deep) → slim wrist
# v2: her own short arm (= heroine-geo.js MOMO.armRest: uArm (0.146, 0.946, −0.004), fArm (0.176, 0.79, 0), hand
# (0.2, 0.655, 0.014)). Sheet front: arm centre x 0.158 @ 0.83 → paw 0.19…0.24 @ 0.59, bottom 0.57; side: hanging at
# mid-depth, the paw a little forward
# v3: the arm hangs a little forward (sheet side: arm centre z 0.013 @ 0.80, 0.024 @ 0.68, paw 0.04 — v2's sat 1.5–2 cm
# back, leaving a slab of tee behind it side-on): +dz(y), 0 at the shoulder (= heroine-geo MOMO.armRest, rig re-dumped)
ARM_DZ = ([0.55, 0.70, 0.80, 0.905], [0.02, 0.02, 0.015, 0.0])


def _adz(p): return p + V(0.0, 0.0, float(np.interp(p[1], *ARM_DZ)))


ARM_PTS = [V(0.126, 0.905, -0.006), V(0.152, 0.84, -0.003), V(0.174, 0.776, 0.0), V(0.189, 0.712, 0.006), V(0.199, 0.66, 0.012)]
ARM_PTS = [_adz(p) for p in ARM_PTS]
ARM_REF_PTS = [_adz(V(0.118, 0.876, -0.006))] + ARM_PTS[1:]
ARM_PATH = [V(0.145, 0.885, -0.008), V(0.156, 0.84, -0.004), V(0.167, 0.79, -0.001), V(0.177, 0.745, 0.002),
            V(0.187, 0.70, 0.006), V(0.196, 0.665, 0.011), V(0.204, 0.635, 0.017), V(0.21, 0.61, 0.022), V(0.213, 0.59, 0.024),
            V(0.214, 0.58, 0.024)]
ARM_PATH = [_adz(p) for p in ARM_PATH]


def paw_ref(P, s):
    q = C.round_cone(P, V(0.199 * s, 0.668, 0.032), V(0.206 * s, 0.632, 0.04), 0.0305, 0.033)
    # v3: a round mitten, deeper than wide (sheet side: 0.082 deep, a little forward of the wrist)
    q = C.smin(q, C.ellipsoid(P, (0.212 * s, 0.607, 0.044), (0.0305, 0.038, 0.041)), 0.022)
    q = C.smin(q, C.ellipsoid(P, (0.198 * s, 0.62, 0.07), (0.012, 0.016, 0.012)), 0.01)        # thumb
    return q


LEG_Y = [0.07, 0.10, 0.13, 0.17, 0.21, 0.25, 0.29, 0.33, 0.37, 0.42, 0.47, 0.52, 0.57, 0.62, 0.67]
LEG_R = [0.032, 0.033, 0.035, 0.0395, 0.0445, 0.0505, 0.051, 0.048, 0.0505, 0.0575, 0.0635, 0.068, 0.07, 0.071, 0.07]  # calf bulge, soft knee dip, full thigh
LEG_X = ([0.07, 0.20, 0.30, 0.40, 0.44, 0.50, 0.60, 0.67], [0.091, 0.0905, 0.088, 0.0845, 0.0835, 0.084, 0.079, 0.072])
LEG_Z = ([0.07, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.67], [-0.001, -0.0015, -0.003, 0.001, 0.014, 0.02, 0.022, 0.02])   # thighs lean forward
LEG_KZ = ([0.07, 0.14, 0.20, 0.26, 0.32, 0.40, 0.48, 0.67], [0.62, 0.64, 0.68, 0.73, 0.88, 0.91, 0.86, 0.86])   # sheet side: slim socked calves, round knee / thigh
SOCK_OFF = 0.0055
# cage path / sock ring centres follow the tube axis (hip, knee, ankle)
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.07, 0.066, 0.051, 0.047, 0.034]          # (the chain equivalents, for anything still reading CS.LEG_RS)
SOCK_TOP = 0.322; STRIPE = (0.272, 0.288)
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None:
        from scipy.interpolate import PchipInterpolator
        _leg_r = PchipInterpolator(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    return (np.hypot(dx, dz) - _leg_r(y)) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.075))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - SOCK_OFF
    return smax(d, np.maximum(P[..., 1] - SOCK_TOP, 0.075 - P[..., 1]), 0.002)



# ------------------------------------------------------------------------------------------------ tail (long plush)
TAIL = [V(0.0, 0.70, -0.10), V(0.0, 0.63, -0.135), V(-0.004, 0.55, -0.162), V(-0.012, 0.48, -0.19), V(-0.04, 0.425, -0.228),
        V(-0.075, 0.385, -0.27)]
TAIL_R = [0.024, 0.033, 0.04, 0.044, 0.044, 0.038]
TAIL_TIP = V(-0.10, 0.398, -0.322)
TAIL_REST = TAIL + [V(-0.092, 0.392, -0.305)]     # = heroine-geo BLUEBELL.tail (rig tail bones)


def tail_sdf(P):
    """v3 (sheet back + side): long plush tail hanging from under the pack (0.70) straight down, then curling back and
    to her right to a fluffy tip (0.36 … 0.40); full through the middle, slim at the root, spiky fur at the tip."""
    d = chain(P, TAIL, TAIL_R, 0.03)
    d = smin(d, round_cone(P, TAIL[5], TAIL_TIP, 0.038, 0.012), 0.022)
    for dv, r0 in ((V(-0.03, 0.022, -0.03), 0.014), (V(-0.012, -0.03, -0.035), 0.013), (V(-0.04, -0.004, -0.012), 0.012)):
        d = smin(d, round_cone(P, TAIL_TIP + V(0.012, 0.0, 0.02), TAIL_TIP + dv, r0, 0.003), 0.01)    # tip fur spikes
    return d


# ------------------------------------------------------------------------------------------------ blouse
# rows (y, half-width x, front z, back z): tucked into the high culottes (0.815), a soft round chest, shoulders sloping
# from the ruffle collar into the sleeves (sheet: ±0.13 @ 1.0, ±0.15 @ 0.96, ±0.165 @ 0.92 incl. sleeve caps)
TEE_ROWS = [(0.775, 0.092, 0.092, -0.088), (0.80, 0.097, 0.097, -0.092), (0.83, 0.108, 0.106, -0.098),
            (0.855, 0.118, 0.112, -0.103), (0.875, 0.127, 0.116, -0.105), (0.895, 0.138, 0.118, -0.104),
            (0.915, 0.149, 0.117, -0.101), (0.935, 0.153, 0.112, -0.096), (0.952, 0.148, 0.105, -0.090),
            (0.966, 0.135, 0.097, -0.083), (0.978, 0.118, 0.088, -0.075), (0.988, 0.099, 0.078, -0.066),
            (0.996, 0.079, 0.066, -0.058), (1.002, 0.062, 0.056, -0.053), (1.006, 0.053, 0.05, -0.050)]
_TY = np.array([r[0] for r in TEE_ROWS])
TEE_K = 2.2


def tee_axes(y):
    return [np.interp(y, _TY, [r[k] for r in TEE_ROWS]) for k in (1, 2, 3)]


def tee_sdf(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax, zf, zb = tee_axes(y)
    zc = (zf + zb) / 2; az = (zf - zb) / 2
    r = (np.abs(x / ax) ** TEE_K + np.abs((z - zc) / az) ** TEE_K) ** (1 / TEE_K)
    return np.maximum((r - 1) * np.minimum(ax, az), np.maximum(_TY[0] - y, y - _TY[-1]))


def _tee_point(y, th, out=0.0):
    ax, zf, zb = tee_axes(y); zc = (zf + zb) / 2; az = (zf - zb) / 2
    c, s_ = np.cos(th), np.sin(th)
    ex = np.sign(s_) * np.abs(s_) ** (2 / TEE_K); ez = np.sign(c) * np.abs(c) ** (2 / TEE_K)
    n = np.stack([ex / ax, np.zeros(np.shape(th)), ez / az], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    p = np.stack([ex * ax, np.broadcast_to(y, np.shape(th)) * 1.0, zc + ez * az], -1)
    return p + n * np.asarray(out)[..., None] if np.ndim(out) else p + n * out


def tee(nu=56, nrow=26):
    from scipy.interpolate import PchipInterpolator
    th = np.linspace(0, TAU, nu, endpoint=False)
    T = np.array(TEE_ROWS); f = PchipInterpolator(T[:, 0], T[:, 1:], axis=0)
    ys = T[0, 0] + (T[-1, 0] - T[0, 0]) * (1 - np.cos(np.linspace(0, np.pi, nrow))) / 2
    rows = []
    for y in ys:
        ax, zf, zb = f(y); zc = (zf + zb) / 2; az = (zf - zb) / 2
        c, s_ = np.cos(th), np.sin(th)
        ex = np.sign(s_) * np.abs(s_) ** (2 / TEE_K); ez = np.sign(c) * np.abs(c) ** (2 / TEE_K)
        rows.append(np.stack([ex * ax, np.full(nu, y), zc + ez * az], -1))
    return CC.piece('blouse', np.array(rows), close_u=True, thick=0.003, mat='blouse')


def ruffle_collar(nu=54):
    """Peter-Pan ruffle collar lying on the shoulders (sheet front: ±0.13 @ 1.0 → scalloped edge 0.965), split at the
    front centre."""
    th = np.linspace(0.11, TAU - 0.11, nu)
    rows = []
    for k, t in enumerate(np.linspace(0, 1, 5)):
        y = 1.007 - 0.04 * t ** 0.8
        sc = 0.012 * np.abs(np.cos(th * 9)) * t ** 2                  # scalloped / ruffled outer edge
        p = _tee_point(y, th, 0.004 + 0.008 * t)
        p[..., 1] = y - sc
        rows.append(p)
    return CC.piece('collar', np.array(rows), thick=0.0025, mat='blouse')


SLEEVE_R = [0.05, 0.066, 0.072, 0.058]     # long puff sleeve: slim cap, full puff (±0.248 @ 0.70), gathered at the wrist
SLEEVE_END = 0.612                          # frill end (sheet: cuff ruffle 0.60 … 0.64, seal paws below)


def sleeve(s, nu=24):
    A = [C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.3] + list(C.ARM[s])
    path = CC.resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -SLEEVE_END)
    L = seg[min(iend, len(seg) - 1)]
    stations = list(np.linspace(0, L - 0.04, 15)) + [L - 0.032, L - 0.026, L - 0.018, L - 0.01, L - 0.004, L]
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for st in stations:
        c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
        i = min(np.searchsorted(seg, st), len(path) - 1)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a, b = CC.frame_from(tg, (0, 0, 1.0))
        if s < 0: a = -a
        t = min(st / max(L - 0.04, 1e-6), 1.0)
        r = np.interp(t, [0, 0.3, 0.7, 1.0], SLEEVE_R)
        g = sstep(L - 0.04, L - 0.03, st)                       # gathered band at the wrist (0.04)
        fr = sstep(L - 0.026, L, st)                            # then the frill flares out
        r = r * (1 - g) + 0.041 * g + 0.017 * fr
        rr = r + 0.003 * fr * np.cos(th * 10)
        D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
        rows.append(c + D * rr[:, None])
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='blouse')


# ------------------------------------------------------------------------------------------------ culottes
SK_TOP, SK_HEM = 0.815, 0.29
SK_N = 16


def cul_R(y, th):
    """A-line wide-leg culottes: ±0.10 waist → ±0.22 hem (sheet front), flatter side-on (+0.10…0.14 deep), a front
    and back centre crease (the split legs) and a soft rolled hem."""
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.102 + 0.135 * t - 0.012 * sstep(0.8, 1.0, t)
    az = 0.101 + 0.037 * t
    kz = az / R
    cre = 0.0045 * sstep(0.15, 0.45, t) * (np.exp(-(np.sin(th) / 0.05) ** 2))     # centre creases (front / back)
    R = R - cre - 0.004 * sstep(0.97, 1.0, t)
    zc = 0.0
    return R, kz, zc, t


CROTCH = 0.635               # yoke → legs (the inseam opens below)


def cul_out(y):
    """Outer half-width (front view) and depth of the culottes at y (sheet front ±0.10 waist → ±0.22 hem; side
    +0.10 … +0.14 with a soft hip / seat round, v2)."""
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.102 + 0.135 * t - 0.012 * sstep(0.8, 1.0, t) - 0.004 * sstep(0.97, 1.0, t)
    az = 0.101 + 0.037 * t + 0.011 * np.sin(np.pi * np.clip(t * 1.25, 0, 1)) - 0.004 * sstep(0.97, 1.0, t)
    return R, az


def culottes(nu=48):
    """Waist yoke (0.815 → the crotch), its bottom tucked in under the two legs."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for y in (0.815, 0.805, 0.795, 0.78, 0.755, 0.725, 0.695, 0.665, CROTCH + 0.008, CROTCH - 0.006, CROTCH - 0.02):
        R, az = cul_out(y); k = 1 - 0.14 * sstep(CROTCH + 0.008, CROTCH - 0.02, y)
        rows.append(np.stack([np.sin(th) * R * k, np.full(nu, y), np.cos(th) * az * k], -1))
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.0045, mat='skirt')


CUL_K = 2.0


def cul_leg(s, nu=32):
    """One wide trouser leg: from inside the yoke (0.70) to the hem; inner edge at the inseam (gap 0.6 → 2.6 cm),
    outer edge = the culottes' outline; superelliptic section (rounder side-on than v1's skirt)."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    c_, s_ = np.cos(th), np.sin(th)
    ex = np.sign(s_) * np.abs(s_) ** (2 / CUL_K); ez = np.sign(c_) * np.abs(c_) ** (2 / CUL_K)
    ys = [0.70, 0.672, CROTCH + 0.012, CROTCH - 0.005, 0.59, 0.54, 0.49, 0.44, 0.39, 0.35, 0.318, 0.303, 0.294, SK_HEM]
    rows = []
    for y in ys:
        R, az = cul_out(y)
        t = np.clip((CROTCH - y) / (CROTCH - SK_HEM), 0, 1)
        inner = -0.008 + 0.032 * sstep(0.12, 1.0, t)
        out_ = R + 0.002 * sstep(CROTCH + 0.012, CROTCH - 0.005, y) - 0.007 * sstep(CROTCH + 0.012, 0.70, y)
        cx = (out_ + inner) / 2; rx = (out_ - inner) / 2
        rz = az * (0.98 - 0.06 * sstep(CROTCH + 0.012, 0.70, y))
        yy = y + 0.014 * ((1 - ex) / 2) ** 1.5 * sstep(0.36, SK_HEM, y)     # soft curved hem: rises toward the inseam
        rows.append(np.stack([s * (cx + ex * rx), yy, ez * rz], -1))
    return CC.piece('cul' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.0045, mat='skirt')


def cul_R(y, th):
    R, az = cul_out(y); return R, az / R, 0.0, np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)


def _cul_field(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    th = np.arctan2(x, z)
    R, kz, zc, _ = cul_R(np.clip(y, SK_HEM, SK_TOP), th)
    return np.hypot(x, z / kz) - R


# ------------------------------------------------------------------------------------------------ socks / shoes
SOCK_TOP = 0.245


def sock(s, nu=24):
    pts = C.LEG[s]
    ys = [SOCK_TOP, SOCK_TOP - 0.006, 0.23, 0.215, 0.2, 0.185, 0.17, 0.155, 0.14, 0.125, 0.112, 0.1, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.12))
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


def sock_frill(s, y0, nu=30, drop=0.03, flare=0.026, waves=12):
    """Soft lace ruffle round the sock (sheet: frilled tops at 0.245 and a second tier ~0.155): a gathered, fluted
    skirt — pleat waves that deepen toward the scalloped rim, the rim lifting a little between the flutes."""
    pts = C.LEG[s]
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for t in np.linspace(0, 1, 5):
        y = y0 - drop * t ** 0.9 + 0.004 * t ** 2 * (0.5 + 0.5 * np.cos(th * waves))
        cc = pts[1] + (pts[2] - pts[1]) * ((y0 - drop * t - pts[1][1]) / (pts[2][1] - pts[1][1]))
        R0 = CC.ring_cast(sock_sdf, cc, nu, tmax=0.12) - cc
        rr = np.linalg.norm(R0[:, [0, 2]], axis=1)
        f = 1 + (0.003 + flare * t ** 1.3 + 0.007 * t ** 1.2 * np.cos(th * waves)) / np.maximum(rr, 1e-6)
        R0[:, 0] *= f; R0[:, 2] *= f
        q = cc + R0; q[:, 1] = y
        rows.append(q)
    return CC.piece('sockfrill' + ('L' if s > 0 else 'R') + str(int(y0 * 1000)), np.array(rows), close_u=True, thick=0.002, mat='sock')


SHOE_SCALE = V(1.1, 0.82, 0.95)       # low cream ballet flats


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.shoe_strap(s), CC.shoe_button(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.005 * s, 0, 0)
            out.append(pc)
    return out


# ------------------------------------------------------------------------------------------------ bow clip / straps / tank
def ear_mark(p, s):
    """Grey inner ear (+ inside): a smaller triangle in the cup (v1's read too big)."""
    x, y, z = p[..., 0] * s, p[..., 1], p[..., 2]
    return np.where(z > ear_zfront(y) - 0.03, -C.ear_front2d(x, y, 0.02), -1.0)


def _head_and_ears(P): return smin(head_sdf(P), smin(ear_solid(P, 1), ear_solid(P, -1), 0.01), 0.015)


def _surface(f, o, d):
    from chloe_model import raycast
    d = nrm(d); return raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


_bn = nrm(V(0.72, 0.12, 0.68))                      # her LEFT ear: faces out-front
_up = V(0.0, 1.0, 0.0)
_w0 = nrm(np.cross(_up, _bn))
_a = math.radians(18)
_bw = nrm(_w0 * math.cos(_a) + np.cross(_bn, _w0) * math.sin(_a))
HBOW_F = (_bw, np.cross(_bn, _bw), _bn)
HBOW_O = None   # set in apply(): on the skull side under her left ear (sheet front: knot (0.165, 1.25))
HBOW_SCALE = 0.62


def straps():
    out = []
    outer = lambda P: tee_sdf(P) - 0.001
    for s in (1, -1):
        # v2: the sheet's front view shows no straps: each starts just over the shoulder top and runs down the back
        pts = [V(0.112 * s, 0.982, 0.04), V(0.098 * s, 0.996, 0.01), V(0.085 * s, 1.0, -0.025),
               V(0.08 * s, 0.965, -0.085), V(0.065 * s, 0.91, -0.11)]
        pts = [C.project_to(outer, q0, 0.0035) for q0 in pts]
        path = CC.resample(pts, 16)
        path = np.array([C.project_to(outer, q0, 0.0035) for q0 in path])
        G = []
        for i, p in enumerate(path):
            n = C._grad(outer, p)
            tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
            sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
            G.append([p - sd * 0.0075, p, p + sd * 0.0075])
        G = np.array(G).transpose(1, 0, 2)
        out.append(CC.piece('strap' + ('L' if s > 0 else 'R'), G, thick=0.0025, mat='strap'))
    return out


TANK_C = V(0.0, 0.862, -0.168); TANK_H = 0.10; TANK_R = 0.105


def tank(nu=20):
    """Round white backpack (sheet back: ±0.11, 0.76…0.96; side z −0.10…−0.24) with a round grey window on its back."""
    c = TANK_C; h = TANK_H; r = TANK_R
    rows = []
    prof = [(-h, 0.0), (-h + 0.006, 0.55), (-h + 0.02, 0.85), (-h + 0.045, 1.0), (h - 0.045, 1.0), (h - 0.02, 0.85), (h - 0.006, 0.55), (h, 0.0)]
    th = np.linspace(0, TAU, nu, endpoint=False)
    for y, f in prof:
        rr = max(r * f, 1e-4)
        rows.append(c + np.stack([np.sin(th) * rr, np.full(nu, y), np.cos(th) * rr * 0.6], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], c + V(0, -h, 0), c + V(0, h, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    return pc


def all_pieces():
    P = [tee(), ruffle_collar(), sleeve(1), sleeve(-1), culottes(), cul_leg(1), cul_leg(-1), sock(1), sock(-1)]
    for s in (1, -1): P += [sock_frill(s, SOCK_TOP + 0.006), sock_frill(s, SOCK_TOP - 0.024, drop=0.028, flare=0.022, waves=11)]
    P += shoes() + CC.bow('hbow', C.HBOW_O, C.HBOW_F, HBOW_SCALE) + straps() + [tank()]
    return P


# ------------------------------------------------------------------------------------------------ paint
MASK_HW = ([1.085, 1.095, 1.11, 1.13, 1.16, 1.19, 1.215, 1.232], [0.0, 0.032, 0.052, 0.058, 0.052, 0.038, 0.016, 0.0])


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

    # ---- body: cream fur; seal points (ear backs, mask, paws, tail) with soft airbrushed edges
    b = is_('body'); put(b, FUR)
    head = b & ((reg == RG.index('head')) | (reg == RG.index('neck')))
    # mask: a soft point from between the eyes over the muzzle (front only)
    hw = np.interp(y, *MASK_HW)
    mk = soft(hw - ax_, 0.02) * soft(z - 0.06, 0.02) * (y > 1.07) * (y < 1.25)
    put(head, POINT, mk)
    for s in (1, -1):        # brow dots
        e = ((x - 0.065 * s) / 0.016) ** 2 + ((y - 1.262) / 0.0085) ** 2
        put(b & (z > 0.06), BROW, soft((1 - e) * 0.006))
    # ears: seal backs fading into the cream at the base; grey (team) inner ear; cream furnishing tufts
    for s in (1, -1):
        e = b & (np.sign(x) == s) & (reg != RG.index('torso'))
        (ax0, ay0), (bx0, by0) = C.EAR_A, C.EAR_B
        yb = ay0 + (x * s - ax0) * (by0 - ay0) / (bx0 - ax0)
        onear = soft(-ear_solid(Pk, s) + 0.005, 0.003)
        put(e, POINT, soft(y - yb - 0.002, 0.012) * onear)
        m = C.ear_mark(Pk, s)
        m = np.minimum(m, (nrm_[..., 2] - 0.2) * 0.02)
        m = np.minimum(m, y - yb - 0.03)
        a = soft(m) * e
        put(e, INNER_EAR, a)        # v3: fixed grey, not team (per-vertex team in the engine bled over the whole ear)
    put(b, FUR, soft(-ear_tufts(Pk) + 0.002, 0.003))          # cream ear furnishings
    # paws: seal below the cuff frill
    arm = b & ((reg == RG.index('armL')) | (reg == RG.index('armR')))
    put(arm, POINT, soft(0.64 - y, 0.012))
    # tail: seal-brown, lighter plush strokes
    tl = b & (reg == RG.index('tail'))
    put(tl, POINT)
    put(tl, POINT_L, soft(y - 0.6, 0.05) * 0.8)                                       # lighter at the root
    put(tl, POINT_L, 0.35 * soft(np.abs(np.sin(z * 60 - y * 30)) - 0.97, 0.01))     # faint plush sheen strokes
    # ---- blouse: cream, lace placket lines, grey buttons; collar lace edge; cuff frill lace line
    te = is_('blouse'); put(te, BLOUSE)
    fr = te & (z > 0.04) & (y < 0.985) & (y > 0.80)
    for xl in (-0.042, -0.024, 0.024, 0.042):
        put(fr, LACE, CP._line(x - xl, 0.0018))
        put(fr & (np.abs(np.sin((y - 0.8) * 260)) > 0.82), LACE, CP._line(x - xl * 1.25, 0.0022) * 0.9)   # eyelet lace dots
    for yb_ in (0.955, 0.918, 0.881, 0.844):
        dot = 1 - ((x / 0.0075) ** 2 + ((y - yb_) / 0.0075) ** 2)
        put(fr, BTN, soft(dot * 0.004, 0.0008))
    col_m = te & (y > 0.948) & (y < 1.0) & (tee_sdf(Pk) > 0.003)          # the collar (lies over the blouse)
    thc = np.arctan2(x, z)
    edge = 0.967 - 0.012 * np.abs(np.cos(thc * 9))                           # its scalloped lace edge (= the geometry)
    put(col_m, LACE, CP._line(y - edge - 0.004, 0.0016))
    put(col_m & (np.abs(np.cos(thc * 18)) > 0.9), LACE, CP._line(y - edge - 0.011, 0.0022) * 0.9)          # eyelets
    sl = te & (tee_sdf(Pk) > 0.003) & (ax_ > 0.12) & (y < SLEEVE_END + 0.04)
    put(sl, LACE, CP._line(y - (SLEEVE_END + 0.026), 0.0012))
    shade[te & inner] = 1.0
    # ---- culottes: dusty blue; centre creases; waist seam; TEAM piping at the hem and the pocket openings
    sk = is_('skirt'); put(sk, CUL)
    th = np.arctan2(x, z)
    Rk, _ = cul_out(np.clip(y, SK_HEM, SK_TOP)); tk = np.clip((CROTCH - y) / (CROTCH - SK_HEM), 0, 1)
    cxk = (Rk - 0.008 + 0.032 * sstep(0.12, 1.0, tk)) / 2
    put(sk & (y < CROTCH) & (z > 0.03), CUL_D, CP._line(ax_ - cxk, 0.0012) * 0.7)          # pressed front creases
    put(sk & (y < CROTCH + 0.004) & (y > CROTCH - 0.03) & (ax_ < 0.03), CUL_D, 0.5)         # crotch shadow
    put(sk, CUL_D, CP._line(y - 0.785, 0.001) * 0.7)
    pipe = sk & (y > SK_HEM + 0.012) & (y < SK_HEM + 0.022)
    for s in (1, -1):
        xp = 0.064 + 0.072 * np.clip((0.805 - y) / 0.105, 0, 1) ** 0.6
        pipe = pipe | (sk & (z > 0.0) & (np.sign(x) == s) & (y > 0.70) & (y < 0.805) & (np.abs(ax_ - xp) < 0.0035))
    put(pipe, PIPE); team[pipe] = 1.0
    shade[sk & inner] = 1.0
    # ---- socks: cream with lace frill lines
    so = is_('sock'); put(so, SOCK_C)
    put(so & inner, SOCK_D)
    shade[so & inner] = 1.0
    # ---- shoes: cream ballet flats, dark sole edge
    sh = is_('shoe'); put(sh, SHOE_C); put(sh & inner, '#b8ad9e')
    put(is_('sole'), SOLE_C)
    # ---- bow clip (TEAM grey), straps, tank (white, TEAM round window on the back)
    hb = is_('hbow'); put(hb, TEAM_GREY); team[hb] = 1.0
    put(is_('strap'), STRAP_C)
    tk = is_('tank'); put(tk, TANK_BODY)
    wr = np.hypot(x, y - TANK_C[1])
    win = tk & (z < TANK_C[2] - 0.02) & (wr < 0.058)
    put(win, TEAM_GREY); team[win] = 1.0
    put(tk & (z < TANK_C[2] - 0.02), TANK_RIM, CP._line(wr - 0.06, 0.003) * 0.8)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global HBOW_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    C.ear_zfront = ear_zfront; C.ear_sdf_side = ear_sdf_side; CM.ear_solid = ear_solid; C.ear_mark = ear_mark
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}; CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.018
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = [V(0.0, 0.75, -0.06), V(0.0, 0.725, -0.08)]
    C.HBOW_F = HBOW_F
    o = _surface(_head_and_ears, V(0.02, 1.232, 0.0), V(1.0, 0.0, 0.4))
    HBOW_O = o + _bn * 0.012
    C.HBOW_O = HBOW_O
    # face: atlas window y 1.06 … 1.26 (= src/game/heroine-face.js FACE_SPEC.bluebell win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.06, y1=1.26, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.083, y=1.19, rx=0.045, ry=0.043)
    C.FACE_MOUTH = dict(x=0.0, y=1.106, rx=0.05, ry=0.022, half_w=0.045, cover=POINT)
    CP.paint = paint


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def skirt_follow(P, t):
    """Culottes are split trousers: below the seat each leg tube follows its own thigh almost fully (the shared skirt
    blend let raised thighs pass through the front panel in hold / aim stances)."""
    a = np.minimum(0.98 * sstep(0.0, 0.35, t) ** 0.8, 0.98)
    return a, sstep(-0.02, 0.02, P[:, 0])


def asset(G):
    G['GROUPS'] = [('blouse', ('blouse', 'collar', 'sleeve')), ('skirt', ('skirt', 'cul')), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'strap_shoe', 'sbtn', 'sole')), ('hbow', ('hbow',)), ('straps', ('strapL', 'strapR')),
                   ('tank', ('tank',))]
    G['TOPS'] = ('blouse',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=FUR, blouse=BLOUSE, skirt=CUL, sock=SOCK_C, shoe=SHOE_C, sole=SOLE_C, hbow=TEAM_GREY,
                        strap=STRAP_C, tank=TANK_BODY)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8)
    G['VIEWS'] = dict(front=0, q34=float(__import__('os').environ.get('Q34', 25)), side=-80, back=180)   # q34 sign: swept (Q34 env override)
    G['POSE_VIEWS'] = dict(front=0, q34=35, side=-80)
    G['GAME_INSET'] = game_inset
    G['SKIRT_FOLLOW'] = skirt_follow
    G['RING_PIECES'] = tuple(G['RING_PIECES']) + ('culL', 'culR')     # leg tubes: oriented out from their own axis
    G['TUBES'] = tuple(G['TUBES']) + ('cul',)
    G['TOON_DISPLAY'] = 'neutral'


apply()
