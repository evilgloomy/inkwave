"""Patch (Calico) — outfit A 'Denim & Tulle', over the 93-bone hi-fi rig (HERO=patch tools/hifi/chloe_asset.py).

Measured off concepts/roster/r3/patch_calico/patch_calico_turnaround.png (1280×720, bg 233; 552 px = 1.45 m ear tips →
soles → 380.7 px/m, ground row 625; leg centres front 178.5, 3/4 478, side 780, back 1092 px):
  head  round: ±0.20 (1.17 … 1.30), soft cheek tufts ±0.227 (1.13), chin 1.035, crown 1.378 between the ears; side
        z −0.152 … +0.20 (1.20), lower face / cheeks forward to +0.229 (1.11)
  ears  tall upright triangles, tips (±0.19, 1.455), outer edge near vertical at |x| 0.214, inner base (±0.065, 1.37);
        side: front edge +0.10 (1.40), back −0.05; grey inner ears
  calico  white base; ORANGE over her right ear and the right crown, down to just over her right eye and round the
        right side / back of the head (front lower edge 1.25 over the eye, 1.185 at the side); BLACK over her left ear
        and the left crown (lower edge 1.33 → 1.24 at the left cheek, lower round the back, 1.18); a white blaze up the
        middle of the forehead
  face  big green eyes (±0.083, 1.167; 0.055 × 0.087), small pink-grey nose 1.12, ω mouth 1.088
  body  white tee under a cropped light-wash denim jacket (hem 0.69, long sleeves, rolled cuffs 0.66 … 0.71, collar),
        mint tiered tulle skirt 0.725 → ruffled hem 0.475 (±0.28 @ 0.58; side −0.21 … +0.25), white knee socks to
        0.30 over white legs, white high-top sneakers to 0.21 with mint laces and grey soles; grey flower clip at her
        right ear base; dark grey pack straps over the shoulders
  arm   shoulder (0.17, 0.925) → wrist (0.245, 0.66) → white paw to 0.55 (a 0.27 m arm: gripSlide 0.08)
  tail  white tail with orange / black bands and a black tip, from under the skirt's back down and out to her RIGHT,
        curling up at the tip (front x −0.36 @ 0.40, side z −0.37)
  pack  grey horizontal canister on the back (±0.15, 0.72 … 0.90; side z −0.23 … −0.08), round dark window
Team colour (colourway sheet): flower clip petals, jacket collar, rolled cuffs. Each is its own piece (geometry, not a
paint region), so the engine's per-vertex team sampling cannot bleed onto fur or denim. Inner ears stay fixed grey (the
sheet's team slot there bled over whole ears on Bluebell), tail tip natural black.
Her side / 3/4 views face right (camera on her right side: the flower + orange side): review renders use az −80 / −25."""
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

# ------------------------------------------------------------------------------------------------ palette
ORANGE = '#fbf8f3'     # white fur (the name ORANGE is what quickview reads as the fur colour)
FUR = ORANGE
GINGER = '#e8913f'     # calico orange (sheet lit 232,145,64)
GINGER_D = '#d27f33'
BLACKF = '#3a393d'     # calico black (sheet 55,54,58)
INNER_EAR = '#a4a3aa'
NOSE_C = '#c79a9c'
TEAM_GREY = '#a3a4aa'  # flower petals, collar, cuffs: the sheet's neutral team slot (grey)
FLOWER_MID = '#57585e'
DENIM = '#86acd3'; DENIM_D = '#6a90bb'; STITCH = '#d9c7a4'; BTN_C = '#b9a27a'
TEE_C = '#fbfbf8'
MINT = '#b9e5d2'; MINT_D = '#98cdb7'; MINT_L = '#d4f1e4'
SOCK_C = '#f7f7f4'; SOCK_D = '#dcdcd8'
SHOE_C = '#f6f6f3'; SHOE_D = '#d8d8d4'; SOLE_C = '#a7a9ae'; LACE_C = '#5fb995'
STRAP_C = '#55585e'
TANK_BODY = '#a6a9ad'; TANK_RIM = '#6d7177'; TANK_WIN = '#3d4046'

C.FUR = FUR; C.INNER = INNER_EAR
C.BLOUSE = DENIM; C.SKIRT = MINT; C.SOCK = SOCK_C; C.SHOE = SHOE_C; C.SOLE = SOLE_C

# ------------------------------------------------------------------------------------------------ head (analytic dome)
HEAD_C = V(0.0, 1.20, 0.02)
HEAD_TOP, HEAD_BOT = 1.379, 1.03
_HR = np.array([   # y, half-width (front), front z, back z  (sheet rows; ears separate)
    (1.03, 0.07, 0.10, -0.042), (1.04, 0.11, 0.160, -0.056), (1.05, 0.131, 0.188, -0.074), (1.06, 0.151, 0.200, -0.089),
    (1.08, 0.176, 0.213, -0.110), (1.10, 0.204, 0.222, -0.126), (1.12, 0.216, 0.224, -0.137), (1.13, 0.222, 0.218, -0.142),
    (1.145, 0.214, 0.208, -0.146), (1.165, 0.202, 0.199, -0.150), (1.20, 0.198, 0.197, -0.152), (1.24, 0.199, 0.195, -0.147),
    (1.27, 0.204, 0.186, -0.137), (1.30, 0.206, 0.170, -0.122), (1.32, 0.204, 0.153, -0.108), (1.34, 0.192, 0.132, -0.091),
    (1.355, 0.168, 0.110, -0.077), (1.366, 0.135, 0.090, -0.064), (1.373, 0.098, 0.068, -0.050), (1.377, 0.06, 0.045, -0.034),
    (HEAD_TOP, 0.012, 0.01, -0.008)])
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


CHEEK_TUFTS = [(1.15, 0.212, 0.022), (1.128, 0.228, 0.024), (1.105, 0.214, 0.02)]    # y, tip |x|, base r


def head_sdf(P):
    d = _head_rows(P)
    d = smin(d, ellipsoid(P, (0.0, 1.118, 0.196), (0.03, 0.022, 0.02)), 0.012)        # small nose / muzzle bump
    d = smin(d, ellipsoid(P, (0.0, 1.05, 0.03), (0.07, 0.03, 0.07)), 0.02)            # throat over the neck
    for s in (1, -1):
        for y_, xt, r0 in CHEEK_TUFTS:       # soft cheek fluff (front: ±0.227 @ 1.13)
            d = smin(d, round_cone(P, V(0.17 * s, y_ + 0.008, 0.0), V(xt * s, y_ - 0.01, -0.01), r0, 0.006), 0.012)
    return d


# ------------------------------------------------------------------------------------------------ ears (tall pyramids)
C.EAR_A = (0.06, 1.355)    # inner base (sunk into the crown)
C.EAR_B = (0.224, 1.305)   # outer base: the outer edge runs up near-vertical (|x| 0.214)
C.EAR_T = (0.197, 1.458)   # tip
C.EAR_R = 0.006
_EY = [1.30, 1.35, 1.40, 1.43, 1.458]
_EZF = [0.07, 0.07, 0.06, 0.04, 0.012]        # ear front face (side: front edge +0.10 @ 1.40 → tip over z ≈ 0)
_EZB = [-0.03, -0.03, -0.022, -0.012, -0.004]  # back face


def ear_zfront(y): return np.interp(y, _EY, _EZF)


def ear_solid(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    return smax(C.ear_front2d(x, y), np.maximum(z - ear_zfront(y), np.interp(y, _EY, _EZB) - z), 0.005)


def ear_sdf_side(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    cav = smax(C.ear_front2d(x, y, 0.016), ear_zfront(y) - 0.018 - z, 0.005)     # the inner-ear cup
    return smax(ear_solid(P, s), -cav, 0.004)


def ear_mark(p, s):
    x, y, z = p[..., 0] * s, p[..., 1], p[..., 2]
    return np.where(z > ear_zfront(y) - 0.03, -C.ear_front2d(x, y, 0.018), -1.0)


# ------------------------------------------------------------------------------------------------ arms (0.30 m) / legs
ARM_REF_R = [0.042, 0.038, 0.035, 0.032, 0.031]
ARM_PTS = [V(0.15, 0.905, -0.025), V(0.168, 0.85, -0.027), V(0.192, 0.79, -0.027), V(0.22, 0.725, -0.02), V(0.245, 0.66, -0.01)]
ARM_REF_PTS = [V(0.14, 0.88, -0.025)] + ARM_PTS[1:]
ARM_PATH = [V(0.16, 0.885, -0.027), V(0.172, 0.85, -0.027), V(0.184, 0.815, -0.027), V(0.197, 0.78, -0.026),
            V(0.21, 0.745, -0.023), V(0.223, 0.71, -0.019), V(0.236, 0.675, -0.013), V(0.247, 0.64, -0.008),
            V(0.256, 0.6, -0.004), V(0.262, 0.56, -0.002)]
ARM_REST = dict(uArm=(0.17, 0.925, -0.025), fArm=(0.21, 0.78, -0.027), hand=(0.262, 0.62, -0.008))   # = heroine-geo PATCH.armRest


def paw_ref(P, s):
    q = round_cone(P, V(0.245 * s, 0.66, -0.01), V(0.254 * s, 0.625, -0.004), 0.031, 0.034)
    q = smin(q, ellipsoid(P, (0.262 * s, 0.595, 0.0), (0.034, 0.042, 0.04)), 0.022)       # round white mitten (bottom 0.553)
    q = smin(q, ellipsoid(P, (0.245 * s, 0.607, 0.032), (0.012, 0.015, 0.012)), 0.01)     # thumb
    return q


LEG_Y = [0.07, 0.10, 0.13, 0.17, 0.21, 0.25, 0.29, 0.33, 0.37, 0.42, 0.47, 0.52, 0.57, 0.62, 0.67]
LEG_R = [0.032, 0.0335, 0.0365, 0.0405, 0.045, 0.0485, 0.0505, 0.0498, 0.0515, 0.0565, 0.0615, 0.066, 0.069, 0.0705, 0.07]  # v2 (Chloe v4d): monotone taper, soft calf  # slim ankle, soft calf, knee dip, full thigh
LEG_X = ([0.07, 0.20, 0.30, 0.40, 0.44, 0.50, 0.60, 0.67], [0.093, 0.0915, 0.0885, 0.0845, 0.082, 0.0795, 0.0765, 0.072])   # v2: curved axis, feet splay
LEG_Z = ([0.07, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.67], [0.0, 0.0, -0.002, 0.001, 0.01, 0.016, 0.018, 0.016])
LEG_KZ = ([0.07, 0.14, 0.20, 0.26, 0.32, 0.40, 0.48, 0.67], [0.70, 0.72, 0.78, 0.85, 0.89, 0.91, 0.89, 0.88])   # v2: slim ankle depth, round calf   # sheet side: round socked calves
SOCK_OFF = 0.0055
SOCK_TOP = 0.30
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.07, 0.066, 0.05, 0.05, 0.036]
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None: _leg_r = _Pchip(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    bump = 0.003 * np.exp(-((y - 0.24) / 0.04) ** 2)                      # soft calf swell
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.092, 0.06, 0.078))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - SOCK_OFF
    return smax(d, np.maximum(P[..., 1] - SOCK_TOP, 0.075 - P[..., 1]), 0.002)


# ------------------------------------------------------------------------------------------------ tail (calico, to her right)
TAIL = [V(0.0, 0.56, -0.13), V(-0.02, 0.49, -0.17), V(-0.05, 0.42, -0.21), V(-0.1, 0.37, -0.25), V(-0.17, 0.342, -0.29),
        V(-0.25, 0.338, -0.33)]
TAIL_R = [0.024, 0.029, 0.032, 0.034, 0.035, 0.035]
TAIL_TIP = V(-0.33, 0.39, -0.37)
TAIL_REST = TAIL + [V(-0.31, 0.375, -0.362)]     # = heroine-geo PATCH.tail (rig tail bones)
TAIL_ROOT = [V(0.0, 0.66, -0.115), V(0.0, 0.615, -0.12)]   # back + down out of the torso hole, inside the tail field


def tail_sdf(P):
    """Even, round calico tail: from under the skirt's back down, back and out to her right, the black tip curling up
    (sheet front x −0.36 @ 0.40)."""
    d = chain(P, TAIL_ROOT + TAIL, [0.018, 0.021] + TAIL_R, 0.03)
    return smin(d, round_cone(P, TAIL[5], TAIL_TIP, 0.035, 0.031), 0.02)


def tail_s(P):
    pts = TAIL + [TAIL_TIP]
    seg = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])])])
    best = np.full(P.shape[:-1], 1e9); sv = np.zeros(P.shape[:-1])
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        dd = np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)
        m = dd < best; best = np.where(m, dd, best); sv = np.where(m, seg[i] + t * np.linalg.norm(ab), sv)
    return sv, seg[-1]


# ------------------------------------------------------------------------------------------------ denim jacket (body + sleeves)
# rows (y, half-width x, front z, back z): cropped hem 0.685 flaring a little over the skirt's waist, soft chest,
# shoulders sloping from the collar into the sleeves (sheet front ±0.16 @ 0.95; side front +0.134 @ 0.90)
TEE_ROWS = [(0.685, 0.182, 0.13, -0.118), (0.70, 0.176, 0.127, -0.115), (0.73, 0.165, 0.124, -0.11), (0.76, 0.158, 0.124, -0.107),
            (0.80, 0.157, 0.128, -0.106), (0.84, 0.161, 0.133, -0.107), (0.875, 0.165, 0.135, -0.107), (0.905, 0.166, 0.132, -0.105),
            (0.93, 0.16, 0.125, -0.10), (0.952, 0.148, 0.115, -0.094), (0.968, 0.132, 0.104, -0.086), (0.981, 0.113, 0.093, -0.077),
            (0.992, 0.093, 0.081, -0.068), (1.0, 0.075, 0.07, -0.061), (1.006, 0.063, 0.062, -0.056)]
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
    return p + n * (np.asarray(out)[..., None] if np.ndim(out) else out)


def tee(nu=48, nrow=22):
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


def open_w(y):
    """Half-width of the jacket's open front (the white tee shows between its edges)."""
    return 0.034 + 0.012 * sstep(0.86, 0.99, y) + 0.01 * sstep(0.74, 0.69, y)


def collar(nu=50):
    """Spread denim collar (TEAM): lies on the shoulders from the neck, falling open into points at the front
    (sheet: ±0.05 … 0.12, points down to 0.94)."""
    th = np.linspace(0.32, TAU - 0.32, nu)
    rows = []
    for t in np.linspace(0, 1, 6):
        y = 1.012 - 0.05 * t ** 0.85
        p = _tee_point(np.clip(y, _TY[0], _TY[-1]), th, 0.004 + 0.012 * t)
        front = np.clip(np.cos(th), 0, 1) ** 3
        p[..., 1] = y - 0.03 * front * t ** 1.2           # collar points drop at the front
        rows.append(p)
    return CC.piece('collar', np.array(rows), thick=0.003, mat='tbow')


SLEEVE_R = [0.056, 0.062, 0.061, 0.056]     # long denim sleeve: soft cap, straight fall, a little gathered at the cuff
SLEEVE_END = 0.66
CUFF_LEN = 0.05


def _arm_path(s):
    A = [C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.3] + list(C.ARM[s])
    path = CC.resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -SLEEVE_END)
    return path, seg, seg[min(iend, len(seg) - 1)]


def _ring(path, seg, st, s, r, th):
    c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
    i = min(np.searchsorted(seg, st), len(path) - 1)
    tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
    a, b = CC.frame_from(tg, (0, 0, 1.0))
    if s < 0: a = -a
    D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
    return c + D * np.asarray(r)[..., None] if np.ndim(r) else c + D * r


def sleeve(s, nu=24):
    path, seg, L = _arm_path(s)
    stations = list(np.linspace(0, L - CUFF_LEN + 0.006, 16))
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for st in stations:
        t = min(st / max(L - CUFF_LEN, 1e-6), 1.0)
        rows.append(_ring(path, seg, st, s, np.interp(t, [0, 0.3, 0.7, 1.0], SLEEVE_R), th))
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='blouse')


def cuff(s, nu=24):
    """Rolled-up cuff (TEAM): a soft fat band 0.66 … 0.71 round the sleeve end, rounded top and bottom edges."""
    path, seg, L = _arm_path(s)
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for k, (u, dr) in enumerate(((0.0, -0.004), (0.06, 0.004), (0.2, 0.008), (0.5, 0.009), (0.8, 0.008), (0.94, 0.004), (1.0, -0.002))):
        st = L - CUFF_LEN + u * CUFF_LEN
        rows.append(_ring(path, seg, st, s, SLEEVE_R[-1] + dr, th))
    return CC.piece('sleeveCuff' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='tbow')


# ------------------------------------------------------------------------------------------------ tiered tulle skirt
SK_TOP, SK_HEM = 0.725, 0.475
_SKY = [0.735, 0.725, 0.70, 0.68, 0.65, 0.62, 0.58, 0.55, 0.52, 0.50, 0.475]
_SKR = [0.148, 0.152, 0.188, 0.212, 0.24, 0.258, 0.272, 0.272, 0.262, 0.245, 0.215]     # front half-width
_SKZ = [0.118, 0.122, 0.132, 0.142, 0.165, 0.188, 0.202, 0.214, 0.218, 0.205, 0.188]    # half-depth
SK_ZC = 0.012
_skr = _Pchip(_SKY[::-1], _SKR[::-1]); _skz = _Pchip(_SKY[::-1], _SKZ[::-1])


def sk_out(y):
    y = np.clip(y, _SKY[-1], _SKY[0]); return _skr(y), _skz(y)


TIERS = [(0.735, 0.592, 0.025, 18, (0.15, 0.24, 0.12, 0.19)), (0.63, SK_HEM, 0.05, 18, (0.228, 0.262, 0.18, 0.222))]
# (top, hem at the front / back centre, hem rise at the sides, flutes, (R top, R hem, depth top, depth hem)): each tier
# flares from its gathered top to its hem (widest there, a bell, not a balloon); the hem is a "smile" — lowest at the
# front / back centre, higher at the sides (sheet front: sides 0.53, centre 0.475; side view the reverse)


def tier(k, nu=72):
    """One tulle tier: gathered at its top, flaring to a fluted ruffle hem that lifts at the sides."""
    y0, y1, dh, fl, (Rt, Rh, At, Ah) = TIERS[k]
    th = np.linspace(0, TAU, nu, endpoint=False)
    yh = y1 + dh * np.sin(th) ** 2
    rows = []
    ts = list(np.linspace(0, 0.8, 7)) + [0.88, 0.94, 0.98, 1.0]
    for t in ts:
        e = 1 - (1 - t) ** 1.7
        R = Rt + (Rh - Rt) * e; A = At + (Ah - At) * e
        rf = sstep(0.7, 0.98, t)                          # ruffle band: flutes deepen toward the hem
        bell = 1 + 0.03 * sstep(0.88, 1.0, t)             # the ruffle edge kicks out a little
        wav = 1 + (0.002 + 0.012 * rf) * np.cos(th * fl) / max(R, 0.1)
        y = y0 + (yh - y0) * t + 0.005 * rf * np.cos(th * fl)
        rows.append(np.stack([np.sin(th) * R * wav * bell, y, SK_ZC + np.cos(th) * A * wav * bell], -1))
    return CC.piece('skirt' if k == 1 else 'skirtTop', np.array(rows), close_u=True, thick=0.003, mat='skirt')


def waistband(nu=64):
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for y, dr in ((0.74, -0.002), (0.732, 0.003), (0.72, 0.004), (0.71, 0.0)):
        R, A = sk_out(y)
        rows.append(np.stack([np.sin(th) * (R + dr), np.full(nu, y), SK_ZC + np.cos(th) * (A + dr)], -1))
    return CC.piece('skirtBand', np.array(rows), close_u=True, thick=0.003, mat='skirt')


# ------------------------------------------------------------------------------------------------ socks / high-tops
def sock(s, nu=24):
    pts = C.LEG[s]
    ys = [SOCK_TOP, SOCK_TOP - 0.005, 0.285, 0.265, 0.245, 0.225, 0.205, 0.185, 0.165, 0.145, 0.125, 0.105, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.12))
    rows = np.array(rows)
    for i in range(2):                     # v2: cuff dips at the front / sides (curved, not a flat ring line)
        d = rows[i] - rows[i].mean(0); nz = d[:, 2] / np.maximum(np.linalg.norm(d[:, [0, 2]], axis=1), 1e-6)
        rows[i, :, 1] -= 0.009 * (1 - nz ** 2) + 0.006 * np.clip(nz, 0, 1)
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


SHOE_SCALE = V(1.27, 1.12, 1.1)   # v2: chunkier, rounder sneaker       # white sneaker base (sheet front ±0.068, side −0.074 … +0.163)
HT_TOP = 0.205


def hightop(s, nu=20):
    """The sneaker's high-top collar: a padded tube from the shoe body up round the ankle to 0.205, a little proud of the
    sock, its top edge rolled."""
    pts = C.LEG[s]
    rows = []
    for y, dr in ((0.05, 0.047), (0.07, 0.041), (0.09, 0.034), (0.11, 0.027), (0.13, 0.021), (0.15, 0.0165), (0.17, 0.014),
                  (0.19, 0.0135), (HT_TOP - 0.006, 0.014), (HT_TOP, 0.009), (HT_TOP - 0.004, 0.002)):
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        R0 = CC.ring_cast(sock_sdf, c, nu, tmax=0.12) - c
        rr = np.linalg.norm(R0[:, [0, 2]], axis=1)
        f = 1 + dr / np.maximum(rr, 1e-6)
        fwd = 1 + 0.25 * np.clip(R0[:, 2] / np.maximum(rr, 1e-6), 0, 1) * sstep(0.12, 0.05, y)   # toe-ward fill low down
        q = c + R0 * (f * fwd)[:, None]; q[:, 1] = y
        if y > 0.19:                        # v2: padded collar lifts at the heel, dips over the tongue
            nz = R0[:, 2] / np.maximum(rr, 1e-6); q[:, 1] += 0.012 * (-nz) - 0.004
        rows.append(q)
    return CC.piece('shoeTop' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='shoe')


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.012 * s, 0, 0.006)   # sheet: the feet sit a little splayed (centre ±0.10)
            out.append(pc)
        out.append(hightop(s))
    return out


# ------------------------------------------------------------------------------------------------ flower clip / straps / tank
def _head_and_ears(P): return smin(head_sdf(P), smin(ear_solid(P, 1), ear_solid(P, -1), 0.01), 0.015)


def _surface(f, o, d):
    from chloe_model import raycast
    d = nrm(d); return raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


_fn = nrm(V(-0.62, 0.22, 0.75))                    # her RIGHT ear base, facing out-front
FLOWER_R = 0.042
FLOWER_O = None   # set in apply()


def flower(nu=48):
    """Six-petal flower clip (TEAM petals) with a dark round centre (its own piece)."""
    a, b = CC.frame_from(_fn)
    th = np.linspace(0, TAU, nu, endpoint=False)
    pet = 0.55 + 0.45 * np.abs(np.cos(3 * th)) ** 0.7
    rows = []
    for rr, hh in ((0.02, 0.009), (0.35, 0.008), (0.7, 0.006), (0.92, 0.0035), (1.0, 0.0), (0.9, -0.003), (0.5, -0.004), (0.02, -0.004)):
        r = FLOWER_R * rr * np.where(rr > 0.05, pet, 1.0)
        rows.append(FLOWER_O + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * r[:, None] + _fn * hh)
    pc = CC.piece('hbow', np.array(rows), close_u=True, mat='hbow')
    mid = CC.disc('hbowMid', FLOWER_O + _fn * 0.009, _fn, FLOWER_R * 0.3, 0.008, mat='cbtn')
    return [pc, mid]


def straps():
    out = []
    outer = lambda P: tee_sdf(P) - 0.001
    for s in (1, -1):
        pts = [V(0.138 * s, 0.875, 0.1), V(0.128 * s, 0.93, 0.095), V(0.112 * s, 0.98, 0.06), V(0.098 * s, 1.0, 0.01),
               V(0.088 * s, 0.995, -0.03), V(0.082 * s, 0.96, -0.085), V(0.07 * s, 0.9, -0.108)]
        pts = [C.project_to(outer, q0, 0.0045) for q0 in pts]
        path = CC.resample(pts, 18)
        path = np.array([C.project_to(outer, q0, 0.0045) for q0 in path])
        G = []
        for i, p in enumerate(path):
            n = C._grad(outer, p)
            tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
            sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
            G.append([p - sd * 0.009, p, p + sd * 0.009])
        G = np.array(G).transpose(1, 0, 2)
        out.append(CC.piece('strap' + ('L' if s > 0 else 'R'), G, thick=0.003, mat='strap'))
    return out


TANK_C = V(0.0, 0.83, -0.165); TANK_L = 0.15; TANK_RY = 0.092; TANK_RZ = 0.072


def tank(nu=20):
    """Grey horizontal canister (sheet back ±0.15, 0.72 … 0.90; side z −0.23 … −0.09): a capsule along x."""
    rows = []
    th = np.linspace(0, TAU, nu, endpoint=False)
    prof = [(-1.0, 0.0), (-0.985, 0.5), (-0.94, 0.82), (-0.86, 0.97), (-0.75, 1.0), (0.75, 1.0), (0.86, 0.97), (0.94, 0.82), (0.985, 0.5), (1.0, 0.0)]
    for u, f in prof:
        f = max(f, 1e-3)
        rows.append(TANK_C + np.stack([np.full(nu, u * TANK_L), np.cos(th) * TANK_RY * f, np.sin(th) * TANK_RZ * f], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], TANK_C + V(-TANK_L, 0, 0), TANK_C + V(TANK_L, 0, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, j, (j + 1) % nu) for j in range(nu)] + [(k + (j + 1) % nu, k + j, t) for j in range(nu)]
    pc['v'] = v
    return pc


def tank_cap():
    return CC.disc('tankCap', TANK_C + V(0.0, TANK_RY + 0.012, 0.0), V(0, 1, 0), 0.032, 0.03, mat='tank')


def all_pieces():
    P = [tee(), collar(), sleeve(1), sleeve(-1), cuff(1), cuff(-1), tier(0), tier(1), sock(1), sock(-1)]
    P += shoes() + flower() + straps() + [tank(), tank_cap()]
    return P


# ------------------------------------------------------------------------------------------------ paint
# calico patch lower edges by azimuth round the head (deg; 0 = front, −90 her right side, ±180 back)
ORANGE_EDGE = ([-180, -173, -162, -148, -120, -90, -65, -40, -22, -12, -6, -2],
               [1.46, 1.34, 1.275, 1.235, 1.195, 1.185, 1.2, 1.245, 1.29, 1.33, 1.37, 1.46])
BLACK_EDGE = ([2, 5, 10, 22, 45, 70, 95, 125, 150, 166, 174, 180],
              [1.46, 1.40, 1.365, 1.33, 1.285, 1.25, 1.22, 1.19, 1.18, 1.22, 1.30, 1.46])
TAIL_BANDS = [(0.17, 0.33, 'g'), (0.33, 0.49, 'k'), (0.49, 0.59, 'g'), (0.74, 1.01, 'k')]   # (s0, s1) of arc / L: white elsewhere


def calico(x, y, z):
    """→ (orange weight, black weight) of a head point."""
    phi = np.degrees(np.arctan2(x, z - HEAD_C[2]))
    wob = 0.007 * np.sin(np.radians(phi) * 5 + 0.6) + 0.004 * np.sin(np.radians(phi) * 11)
    yo = np.interp(phi, *ORANGE_EDGE) + wob; yk = np.interp(phi, *BLACK_EDGE) + wob
    o = np.clip((y - yo) / 0.006 + 0.5, 0, 1) * (phi < 0)
    k = np.clip((y - yk) / 0.006 + 0.5, 0, 1) * (phi > 0)
    return o, k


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

    # ---- fur: white with the calico patches on the head and ears
    b = is_('body'); put(b, FUR)
    head = b & (reg == RG.index('head'))
    ears = b & ((reg == RG.index('earL')) | (reg == RG.index('earR')))
    o, k = calico(x, y, z)
    put(head, GINGER, o); put(head, BLACKF, k)
    put(ears & (x < 0), GINGER); put(ears & (x > 0), BLACKF)
    for s in (1, -1):         # ear bases above the skull that the region tags left as head
        put(b & (np.sign(x) == s) & (y > 1.30) & (-ear_solid(Pk, s) > -0.004), GINGER if s < 0 else BLACKF)
        m = C.ear_mark(Pk, s)
        m = np.minimum(m, (nrm_[..., 2] - 0.15) * 0.02)
        put(b & (np.sign(x) == s) & (y > 1.31), INNER_EAR, soft(m, 0.002))          # fixed grey inner ear (not team)
    put(head & (z > 0.15), NOSE_C, soft(1 - (x / 0.016) ** 2 - ((y - 1.121) / 0.009) ** 2, 0.15))   # (face decal draws it too)
    # ---- tail: white with orange / black bands, black tip
    tl = b & (reg == RG.index('tail'))
    sv, L = tail_s(Pk); u = sv / L
    for s0, s1, c in TAIL_BANDS:
        wob = 0.02 * np.sin(np.arctan2(x, y) * 3)
        put(tl, GINGER if c == 'g' else BLACKF, soft(u - s0 + wob, 0.02) * soft(s1 - u + wob, 0.02))
    # ---- denim jacket: open front (white tee), seams, chest pockets with flaps + buttons, hem band
    te = is_('blouse'); put(te, DENIM)
    jk = te & (tee_sdf(Pk) < 0.004)                 # the jacket body (sleeves sit outside the body rows)
    fr = jk & (z > 0.04)
    ow = open_w(y)
    put(fr, TEE_C, soft(ow - ax_, 0.002))
    put(fr, DENIM_D, CP._line(ax_ - ow, 0.0016) * 0.9)
    put(fr, STITCH, CP._line(ax_ - ow - 0.007, 0.0008) * 0.7)
    put(jk, DENIM_D, CP._line(y - 0.715, 0.0014) * 0.8)                                  # waistband seam
    put(jk, STITCH, CP._line(y - 0.709, 0.0008) * 0.6)
    for s in (1, -1):
        xc = 0.09 * s
        flap = np.maximum(np.abs(x - xc) - 0.035, np.abs(y - 0.888) - 0.012)
        put(fr & (np.sign(x) == s), DENIM_D, CP._line(flap, 0.0013))
        pk = np.maximum(np.abs(x - xc) - 0.032, np.abs(y - 0.85) - 0.03)
        put(fr & (np.sign(x) == s) & (y < 0.876), DENIM_D, CP._line(pk, 0.0012) * 0.8)
        put(fr & (np.sign(x) == s), BTN_C, soft(1 - ((x - xc) / 0.006) ** 2 - ((y - 0.882) / 0.006) ** 2, 0.15))
        put(fr & (np.sign(x) == s), DENIM_D, CP._line(np.abs(x - xc * 1.0) - 0.0, 0.0012) * (y < 0.82) * (y > 0.725) * 0.6)  # front panel seams
        for yb in (0.80, 0.755):
            put(fr & (np.sign(x) == s), BTN_C, soft(1 - ((x - (ow + 0.012) * s) / 0.0055) ** 2 - ((y - yb) / 0.0055) ** 2, 0.15))
    put(jk & (z < -0.04), DENIM_D, CP._line(y - 0.93 + 0.08 * (ax_ / 0.16) ** 2, 0.0014) * 0.7)    # back yoke seam
    shade[te & inner] = 1.0
    # ---- team pieces: collar, rolled cuffs (tbow), flower petals (hbow); flower centre (cbtn)
    tb = is_('tbow'); put(tb, TEAM_GREY); team[tb] = 1.0
    hb = is_('hbow'); put(hb, TEAM_GREY); team[hb] = 1.0
    put(is_('cbtn'), FLOWER_MID)
    # ---- tulle skirt: mint, soft vertical gather shading, a lighter ruffle band at each hem
    sk = is_('skirt'); put(sk, MINT)
    th = np.arctan2(x, z - SK_ZC)
    put(sk, MINT_D, soft(np.cos(th * 30) - 0.55, 0.3) * 0.35 * (y < 0.70))
    for y0, y1, dh, fl, _ in TIERS:
        yh = y1 + dh * np.sin(th) ** 2
        put(sk & (y < yh + 0.03) & (y > yh - 0.02), MINT_L, 0.45)                                   # lighter ruffle band
        put(sk, MINT_D, CP._line(y - (yh + 0.03) - 0.004 * np.cos(th * fl), 0.0012) * 0.45)         # its gathered seam
    put(sk & (y > 0.705), MINT_D, CP._line(y - 0.709, 0.0012) * 0.6)
    shade[sk & inner] = 1.0
    # ---- socks: white, a folded top band
    so = is_('sock'); put(so, SOCK_C)
    put(so, SOCK_D, CP._line(y - (SOCK_TOP - 0.018), 0.0012) * 0.35)
    put(so & inner, SOCK_D); shade[so & inner] = 1.0
    # ---- high-tops: white, mint criss-cross laces up the front, toe cap line; grey soles
    sh = is_('shoe'); put(sh, SHOE_C); put(sh & inner, SHOE_D)
    for s in (1, -1):
        cx = 0.088 * s
        fx = x - cx
        lz = sh & (np.sign(x) == s) & (nrm_[..., 2] > 0.35) & (y > 0.075) & (y < HT_TOP - 0.01)
        for kk in range(6):
            yc = 0.085 + kk * 0.02
            for sg in (1, -1):
                put(lz & (np.abs(fx) < 0.026), LACE_C, CP._line(y - yc - sg * fx * 0.55, 0.0018))
        put(sh & (np.sign(x) == s) & (y < 0.07) & (z > 0.06), SHOE_D, CP._line(np.hypot(fx * 1.2, z - 0.095) - 0.05, 0.0015) * 0.8)
        put(sh & (np.sign(x) == s), SHOE_D, CP._line(y - (HT_TOP - 0.012), 0.0012) * 0.35)
    put(is_('sole'), SOLE_C)
    # ---- straps, tank (grey, dark round window on the back, her left end)
    put(is_('strap'), STRAP_C)
    tk = is_('tank'); put(tk, TANK_BODY)
    wr = np.hypot(x - 0.06, y - TANK_C[1])
    put(tk & (z < TANK_C[2] - 0.03), TANK_RIM, soft(0.05 - wr, 0.002))
    put(tk & (z < TANK_C[2] - 0.03), TANK_WIN, soft(0.04 - wr, 0.002))
    put(tk, TANK_RIM, CP._line(np.abs(x) - 0.112, 0.0018) * 0.8)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global FLOWER_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    C.ear_zfront = ear_zfront; C.ear_sdf_side = ear_sdf_side; CM.ear_solid = ear_solid; C.ear_mark = ear_mark
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}
    CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = list(TAIL_ROOT)
    o = _surface(_head_and_ears, V(-0.08, 1.288, 0.02), _fn)
    FLOWER_O = o + _fn * 0.004
    C.HBOW_O = FLOWER_O; C.HBOW_F = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    # face: atlas window y 1.04 … 1.24 (= src/game/heroine-face.js FACE_SPEC.patch win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.04, y1=1.24, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.083, y=1.167, rx=0.036, ry=0.046)
    C.FACE_MOUTH = dict(x=0.0, y=1.088, rx=0.045, ry=0.02, half_w=0.04, cover=FUR)
    CP.paint = paint


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def asset(G):
    G['GROUPS'] = [('blouse', ('blouse', 'collar', 'sleeve')), ('skirt', ('skirt',)), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'sole')), ('hbow', ('hbow',)), ('straps', ('strapL', 'strapR')), ('tank', ('tank',))]
    G['TOPS'] = ('blouse',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=FUR, blouse=DENIM, skirt=MINT, sock=SOCK_C, shoe=SHOE_C, sole=SOLE_C, hbow=TEAM_GREY,
                        tbow=TEAM_GREY, cbtn=FLOWER_MID, strap=STRAP_C, tank=TANK_BODY)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8)
    G['VIEWS'] = dict(front=0, q34=float(os.environ.get('Q34', -35)), side=-80, back=180)   # her art faces right (camera on her right side)
    G['POSE_VIEWS'] = dict(front=0, q34=-35, side=-80)
    G['GAME_INSET'] = game_inset
    G['RING_PIECES'] = tuple(G['RING_PIECES']) + ('skirtTop', 'skirtBand')
    G['TOON_DISPLAY'] = 'neutral'


apply()
