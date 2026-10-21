"""Dumpling (Scottish Fold) — outfit A 'Corduroy Shortalls', over the 93-bone hi-fi rig (HERO=dumpling chloe_asset.py).

Measured off concepts/roster/r2/dumpling_scottish_fold/dumpling_scottish_fold_turnaround.png (1280×720, bg 238;
550 px = 1.45 m incl. the bobble clips → 379.3 px/m, ground row 626; leg centres front 168.5, 3/4 467.5, side 781.5,
back 1088.5 px) and her r2 README row:
  head  very round: ±0.232 wide at the eyes (1.20), crown 1.445, chin 1.055; side z −0.19 … +0.205, short muzzle to +0.24
        (nose 1.16); small folded ears lying forward over the crown corners (front: out to ±0.245, folded tips ~1.31)
  face  big copper eyes (±0.106, 1.219, ~0.047 round), small grey-brown nose 1.159, ω mouth 1.113 on a cream muzzle oval
        (0, 1.123) 0.09 × 0.07; tabby brow dots (±0.068, 1.31), three forehead stripes over the crown, cheek bands
  body  cream ribbed turtleneck (roll 0.98 … 1.065, long sleeves to 0.555) under mustard corduroy shortalls: bib
        0.775 … 0.93 with a pocket (team trim outline), straps over the shoulders, brass buttons, shorts 0.785 → cuffed
        hem 0.385 (±0.215, side ±0.15); grey / cream striped knee socks; chunky brown penny loafers
  arm   long arm (= Honey's cage): shoulder (0.17, 0.925) → paw bottom 0.47, grey fur paws
  tail  striped grey tail from the shorts' back (0.53) down and out to her LEFT (front x 0.40 @ 0.30), light-grey tip
  pack  grey pill pack (back: ±0.085, 0.70 … 0.90) with a dark window (team)
Team colour (README): bobble clips, bib-pocket trim outline, tank window, tail tip. The trim is its own thin strip
(geometry, not paint) and the clips are whole pieces, so the engine's per-vertex team sampling cannot bleed.
Her side / 3/4 views face right (camera on her right side): review renders use az −80 / +25 (3/4 checked both ways)."""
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
ORANGE = '#cfcdcb'     # silver-grey tabby fur (sheet lit 206,202,199; spec #a7abb2); ORANGE = quickview's fur colour
FUR = ORANGE
STRIPE = '#8c8c8f'     # tabby stripes (sheet 134,134,134)
MUZZLE = '#fbf3e4'     # cream muzzle / chin (sheet 249,241,225)
TEAM_GREY = '#b2b2b8'  # bobble clips, pocket trim, tank window, tail tip: the sheet's neutral team slot (178,178,184)
TAIL_TIP_C = '#dcdce0'
TURTLE = '#f8eed9'; TURTLE_D = '#e3d6bc'
MUST = '#d6a453'; MUST_D = '#b98a3c'; MUST_L = '#e2b468'
BRASS = '#8a6a3a'
SOCK_C = '#fbf3e3'; SOCK_G = '#b4afad'; SOCK_D = '#e6dccb'
SHOE_C = '#62493b'; SHOE_D = '#4a362b'; SOLE_C = '#3a2a22'
TANK_BODY = '#cccbc7'; TANK_RIM = '#8d8c89'; TANK_WIN = '#5c5b5b'
BROW = '#8a8a8e'; WHISK = '#6a6a6e'

C.FUR = FUR; C.INNER = FUR
C.BLOUSE = TURTLE; C.SKIRT = MUST; C.SOCK = SOCK_C; C.SHOE = SHOE_C; C.SOLE = SOLE_C

# ------------------------------------------------------------------------------------------------ head (analytic dome)
# a smooth very round head from the sheet's per-row profiles (front half-width, side front / back z): superellipse rows,
# monotone splines; a domed crown (side: the back of the head curves round from the crown down to the nape — no column),
# the short muzzle and chin as their own volumes; the folded ears are flaps lying on the crown corners (in the head field)
HEAD_C = V(0.0, 1.235, 0.0)
HEAD_TOP, HEAD_BOT = 1.445, 1.045
_HR = np.array([   # y, half-width, front z, back z
    (1.045, 0.075, 0.075, -0.07), (1.06, 0.118, 0.118, -0.095), (1.08, 0.16, 0.152, -0.118), (1.10, 0.19, 0.175, -0.138),
    (1.12, 0.207, 0.19, -0.155), (1.14, 0.218, 0.197, -0.168), (1.17, 0.228, 0.201, -0.18), (1.20, 0.232, 0.204, -0.187),
    (1.24, 0.229, 0.205, -0.19), (1.28, 0.222, 0.2, -0.186), (1.32, 0.21, 0.19, -0.175), (1.36, 0.192, 0.172, -0.155),
    (1.39, 0.17, 0.146, -0.13), (1.415, 0.142, 0.112, -0.1), (1.43, 0.11, 0.08, -0.074), (1.44, 0.07, 0.048, -0.045),
    (HEAD_TOP, 0.02, 0.014, -0.014)])
_HF = _Pchip(_HR[:, 0], _HR[:, 1:], axis=0)
HEAD_N = 2.25


def _head_rows(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    yc = np.clip(y, HEAD_BOT, HEAD_TOP)
    A = _HF(yc); a = np.maximum(A[..., 0], 0.006); zf = np.maximum(A[..., 1], 0.006); zb = np.minimum(A[..., 2], -0.006)
    c = np.where(z > 0, zf, -zb)
    r = ((np.abs(x) / a) ** HEAD_N + (np.abs(z) / c) ** HEAD_N) ** (1 / HEAD_N)
    d = (r - 1) * np.minimum(a, c)
    return np.maximum(d, np.maximum(y - HEAD_TOP, HEAD_BOT - y))


# folded ear: a soft rounded-triangle flap lying on the crown corner, folded forward and down (sheet front: from the
# crown (±0.14, 1.43) out to the folded tip (±0.235, 1.315); side: z −0.07 … +0.06, the fold edge at the back)
EAR_C = (0.195, 1.38, -0.005)
_eu = nrm(V(0.55, -0.75, 0.3))                    # fold → tip (out, down, forward)
_en = nrm(V(0.7, 0.68, 0.1)); _en = nrm(_en - _eu * (_en @ _eu))     # out of the skull
_ew = np.cross(_en, _eu)
EAR_RAD = (0.08, 0.07, 0.024)                   # along the tip, across, thickness


def ear_flap(P, s):
    Q = P * V(s, 1, 1) - V(*EAR_C)
    u, w, n = Q @ _eu, Q @ _ew, Q @ _en
    # rounded triangle: wide at the fold (u < 0), narrowing to a round tip (u > 0)
    wr = EAR_RAD[1] * (1 - 0.45 * sstep(-0.03, 0.05, u))
    e = np.sqrt((u / EAR_RAD[0]) ** 2 + (w / wr) ** 2 + (n / EAR_RAD[2]) ** 2)
    return (e - 1) * EAR_RAD[2]


def head_sdf(P):
    d = _head_rows(P)
    d = smin(d, ellipsoid(P, (0.0, 1.142, 0.168), (0.085, 0.058, 0.07)), 0.03)       # short muzzle → +0.238 @ 1.15
    d = smin(d, ellipsoid(P, (0.0, 1.085, 0.13), (0.07, 0.035, 0.06)), 0.025)        # chin
    for s in (1, -1):
        d = smin(d, ear_bridge(P, s), 0.02)
        d = smin(d, ear_flap(P, s), EAR_K)
    return d


EAR_K = 0.012


def ear_bridge(P, s):
    """Fill under the flap (between it and the skull) so the head stays star-shaped from HEAD_C: the head cage casts
    rays from the centre, and a flap that overhangs the skull would lose its outer half."""
    Q = P * V(s, 1, 1) - (V(*EAR_C) - _en * 0.022)
    u, w, n = Q @ _eu, Q @ _ew, Q @ _en
    return (np.sqrt((u / (EAR_RAD[0] * 0.8)) ** 2 + (w / (EAR_RAD[1] * 0.75)) ** 2 + (n / 0.03) ** 2) - 1) * 0.03


def _empty(P, s=1): return np.full(P.shape[:-1], 1.0)


# ------------------------------------------------------------------------------------------------ arms (= Honey's long arm)
ARM_REF_R = [0.043, 0.039, 0.036, 0.033, 0.032]
ARM_PTS = [V(0.15, 0.905, -0.03), V(0.19, 0.83, -0.035), V(0.225, 0.75, -0.035), V(0.25, 0.66, -0.025), V(0.262, 0.575, -0.012)]
ARM_REF_PTS = [V(0.14, 0.88, -0.03)] + ARM_PTS[1:]
ARM_PATH = [V(0.165, 0.885, -0.032), V(0.185, 0.84, -0.034), V(0.205, 0.795, -0.035), V(0.222, 0.75, -0.035),
            V(0.237, 0.705, -0.031), V(0.25, 0.66, -0.025), V(0.258, 0.615, -0.018), V(0.264, 0.57, -0.01),
            V(0.268, 0.52, -0.004), V(0.27, 0.48, -0.002)]
ARM_REST = dict(uArm=(0.17, 0.925, -0.03), fArm=(0.235, 0.745, -0.035), hand=(0.265, 0.56, -0.01))   # = heroine-geo DUMPLING.armRest


def paw_ref(P, s):
    q = round_cone(P, V(0.262 * s, 0.575, -0.012), V(0.268 * s, 0.535, -0.004), 0.032, 0.035)
    q = smin(q, ellipsoid(P, (0.271 * s, 0.505, 0.0), (0.034, 0.04, 0.042)), 0.022)      # round grey mitten (bottom 0.465)
    q = smin(q, ellipsoid(P, (0.255 * s, 0.517, 0.033), (0.013, 0.016, 0.013)), 0.01)     # thumb
    return q


# ------------------------------------------------------------------------------------------------ legs (Momo v3 / Chloe v4d tube)
LEG_Y = [0.07, 0.10, 0.13, 0.16, 0.20, 0.24, 0.28, 0.32, 0.36, 0.40, 0.45, 0.50, 0.57, 0.67]
LEG_R = [0.034, 0.037, 0.041, 0.046, 0.052, 0.056, 0.059, 0.061, 0.064, 0.068, 0.071, 0.072, 0.071, 0.07]   # slim ankle, soft calf
LEG_X = ([0.07, 0.20, 0.28, 0.34, 0.40, 0.50, 0.67], [0.108, 0.107, 0.105, 0.102, 0.097, 0.09, 0.082])
LEG_Z = ([0.07, 0.24, 0.30, 0.40, 0.67], [0.0, 0.002, -0.004, -0.004, 0.0])
LEG_KZ = ([0.07, 0.16, 0.24, 0.30, 0.40, 0.67], [0.95, 1.0, 1.05, 1.05, 1.0, 0.92])    # sheet side: full socked calves
SOCK_OFF = 0.006; SOCK_TOP = 0.43
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.07, 0.071, 0.063, 0.057, 0.036]
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None: _leg_r = _Pchip(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    bump = 0.003 * np.exp(-((y - 0.26) / 0.04) ** 2)                      # soft calf swell
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.1, 0.06, 0.08))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - SOCK_OFF
    return smax(d, np.maximum(P[..., 1] - SOCK_TOP, 0.075 - P[..., 1]), 0.002)


# ------------------------------------------------------------------------------------------------ tail (striped, to her left)
TAIL = [V(0.0, 0.53, -0.12), V(0.02, 0.46, -0.18), V(0.06, 0.395, -0.235), V(0.125, 0.34, -0.28), V(0.205, 0.308, -0.3),
        V(0.285, 0.297, -0.29)]
TAIL_R = [0.022, 0.029, 0.032, 0.034, 0.035, 0.035]
TAIL_TIP = V(0.36, 0.305, -0.262)
TAIL_REST = TAIL + [V(0.345, 0.303, -0.268)]     # = heroine-geo DUMPLING.tail (rig tail bones)


def tail_sdf(P):
    """Even, round striped tail (no lumps): root under the shorts' back, sweeping down, back and out to her left to a
    round light-grey tip (sheet front x 0.40 @ 0.30, side z −0.36)."""
    d = chain(P, TAIL_ROOT + TAIL, [0.017, 0.019] + TAIL_R, 0.03)
    return smin(d, round_cone(P, TAIL[5], TAIL_TIP, 0.035, 0.03), 0.02)


# the cage's tail tube leaves the torso hole (0.63 … 0.71, back) and runs down inside the shorts to TAIL[0]: the tube's
# rings are ray-cast from path points, which must lie inside the tail field (v1a's started outside it: thin, lumpy
# rings and a collapsed UV island, so the stripes never showed)
TAIL_ROOT = [V(0.0, 0.645, -0.118), V(0.0, 0.6, -0.12)]     # back + down out of the hole (v1b's ran forward into it: inside-out tube)


def tail_s(P):
    """Arc length along the tail chain (+ tip) of the nearest segment point (paint: rings / tip)."""
    pts = TAIL + [TAIL_TIP]
    seg = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])])])
    best = np.full(P.shape[:-1], 1e9); sv = np.zeros(P.shape[:-1])
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        dd = np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)
        m = dd < best; best = np.where(m, dd, best); sv = np.where(m, seg[i] + t * np.linalg.norm(ab), sv)
    return sv, seg[-1]


# ------------------------------------------------------------------------------------------------ turtleneck (body + sleeves)
# rows (y, half-width x, front z, back z): tucked into the shorts (0.785), soft round chest, shoulders sloping from the
# roll into the sleeves (sheet front: ±0.17 @ 0.80 under the arms, the shoulder curve from ±0.10 @ 1.0 down to the arm)
TEE_ROWS = [(0.745, 0.15, 0.118, -0.106), (0.78, 0.155, 0.124, -0.108), (0.83, 0.158, 0.13, -0.11),
            (0.87, 0.157, 0.131, -0.11), (0.90, 0.153, 0.128, -0.108), (0.925, 0.145, 0.122, -0.104),
            (0.945, 0.134, 0.114, -0.099), (0.962, 0.12, 0.104, -0.092), (0.977, 0.103, 0.093, -0.084),
            (0.99, 0.085, 0.082, -0.076), (1.0, 0.07, 0.072, -0.068), (1.008, 0.06, 0.064, -0.062)]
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
    return p + n * out


def tee(nu=56, nrow=24):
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


ROLL = [(0.975, 0.078, 0.072), (0.988, 0.1, 0.094), (1.005, 0.118, 0.11), (1.025, 0.124, 0.116), (1.045, 0.12, 0.112),
        (1.06, 0.108, 0.1), (1.068, 0.092, 0.086)]      # y, half-width, half-depth (sheet front ±0.125 @ 1.03; side −0.095 … +0.123)


def turtle_roll(nu=60):
    """The folded turtleneck roll: a soft ribbed doughnut round the neck, under the chin."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for y, a, b in ROLL:
        rib = 1 + 0.012 * np.cos(th * 26)
        rows.append(np.stack([np.sin(th) * a * rib, np.full(nu, y), 0.012 + np.cos(th) * b * rib], -1))
    return CC.piece('collar', np.array(rows), close_u=True, thick=0.003, mat='blouse')


SLEEVE_R = [0.058, 0.07, 0.07, 0.056]     # long knit sleeve: soft cap, slight fullness, ribbed cuff
SLEEVE_END = 0.555


def sleeve(s, nu=24):
    A = [C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.3] + list(C.ARM[s])
    path = CC.resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -SLEEVE_END)
    L = seg[min(iend, len(seg) - 1)]
    stations = list(np.linspace(0, L - 0.035, 15)) + [L - 0.028, L - 0.02, L - 0.012, L - 0.005, L]
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for st in stations:
        c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
        i = min(np.searchsorted(seg, st), len(path) - 1)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a, b = CC.frame_from(tg, (0, 0, 1.0))
        if s < 0: a = -a
        t = min(st / max(L - 0.035, 1e-6), 1.0)
        r = np.interp(t, [0, 0.3, 0.7, 1.0], SLEEVE_R)
        g = sstep(L - 0.035, L - 0.025, st)                    # ribbed cuff band (sheet: cuff 0.555 … 0.59)
        r = r * (1 - g) + 0.047 * g
        D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
        rows.append(c + D * r)
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='blouse')


# ------------------------------------------------------------------------------------------------ shortalls: shorts
SK_TOP, SK_HEM = 0.785, 0.385
CROTCH = 0.475
CUFF = 0.03


def cul_out(y):
    """Outer half-width (front) and half-depth (side) of the shorts at y: ±0.158 waist → ±0.212 hem (sheet front),
    side ±0.128 → ±0.15 with a soft seat; the turned-up cuff stands out 6 mm."""
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.162 + 0.056 * t ** 0.8
    az = 0.132 + 0.036 * t ** 1.2 + 0.012 * np.sin(np.pi * np.clip(t * 1.2, 0, 1))   # soft seat + A-line flare (side outline slants, never vertical)   # soft seat/tummy + flared hem (side view not boxy)
    cf = 0.006 * sstep(SK_HEM + CUFF + 0.003, SK_HEM + CUFF - 0.002, y)
    return R + cf, az + cf


def culottes(nu=48):
    """Waistband → crotch, its bottom tucked in under the two legs."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for y in (SK_TOP, SK_TOP - 0.01, 0.765, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54, 0.51, CROTCH + 0.008, CROTCH - 0.006, CROTCH - 0.02):
        R, az = cul_out(y); k = 1 - 0.14 * sstep(CROTCH + 0.008, CROTCH - 0.02, y)
        rows.append(np.stack([np.sin(th) * R * k, np.full(nu, y), np.cos(th) * az * k], -1))
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.0045, mat='skirt')


CUL_K = 2.0


def cul_leg(s, nu=32):
    """One short leg from inside the yoke to the cuffed hem; inner edge at the inseam (a small split)."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    c_, s_ = np.cos(th), np.sin(th)
    ex = np.sign(s_) * np.abs(s_) ** (2 / CUL_K); ez = np.sign(c_) * np.abs(c_) ** (2 / CUL_K)
    ys = [0.56, 0.53, CROTCH + 0.012, CROTCH - 0.005, 0.455, 0.44, SK_HEM + CUFF + 0.004, SK_HEM + CUFF - 0.002,
          SK_HEM + 0.02, SK_HEM + 0.008, SK_HEM]
    rows = []
    for y in ys:
        R, az = cul_out(y)
        t = np.clip((CROTCH - y) / (CROTCH - SK_HEM), 0, 1)
        inner = -0.006 + 0.036 * sstep(0.1, 1.0, t)
        out_ = R + 0.002 * sstep(CROTCH + 0.012, CROTCH - 0.005, y) - 0.007 * sstep(CROTCH + 0.012, 0.56, y)
        cx = (out_ + inner) / 2; rx = (out_ - inner) / 2
        rz = az * (0.98 - 0.06 * sstep(CROTCH + 0.012, 0.56, y))
        yy = y + (0.008 * ((1 - ex) / 2) ** 1.5 + 0.02 * ez ** 2) * sstep(0.42, SK_HEM, y)   # hem rises toward inseam and front/back: curved hem
        rows.append(np.stack([s * (cx + ex * rx), yy, ez * rz], -1))
    return CC.piece('cul' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.0045, mat='skirt')


# ------------------------------------------------------------------------------------------------ shortalls: bib, straps, buttons
BIB_TOP = 0.935


def bib_hw(y): return np.interp(y, [0.77, 0.80, 0.90, BIB_TOP], [0.158, 0.133, 0.112, 0.106])


def _on_tee(p, off):
    return C.project_to(lambda P: tee_sdf(P) - 0.001, p, off)


def bib(nx=17, ny=12):
    """Front bib panel lying on the turtleneck (sheet: 0.775 … 0.935, ±0.10 at the top flaring into the waistband)."""
    rows = []
    for y in np.linspace(0.77, BIB_TOP, ny):
        hw = bib_hw(y)
        rows.append([_on_tee(V(x, y, 0.2), 0.0045) for x in np.linspace(-hw, hw, nx)])
    return CC.piece('strapB', np.array(rows), thick=0.003, mat='skirt')


POCKET = (0.058, 0.80, 0.87)      # half-width, bottom, top


def pocket_trim(n=44):
    """The pocket's team trim outline as its own thin strip (a rounded-rectangle band standing proud of the bib)."""
    hw, y0, y1 = POCKET; r = 0.012
    pts = []
    for k in range(n):
        a = TAU * k / n
        # rounded rectangle via a superellipse
        cx, cy = math.sin(a), math.cos(a)
        px_ = np.sign(cx) * abs(cx) ** 0.25 * (hw - 0.004); py_ = (y0 + y1) / 2 + np.sign(cy) * abs(cy) ** 0.25 * ((y1 - y0) / 2 - 0.004)
        pts.append((px_, py_))
    outer = lambda P: tee_sdf(P) - 0.001
    G = []
    for w in (-0.0035, 0.0035):
        row = []
        for (px_, py_) in pts:
            d = np.array([px_, py_ - (y0 + y1) / 2]); d = d / max(np.linalg.norm(d), 1e-6)
            row.append(C.project_to(outer, V(px_ + d[0] * w, py_ + d[1] * w, 0.2), 0.0085))
        G.append(row + row[:1])
    return CC.piece('strapP', np.array(G), thick=0.002, mat='hbow')


def straps():
    out = []
    outer = lambda P: tee_sdf(P) - 0.001
    for s in (1, -1):
        pts = [V(0.085 * s, BIB_TOP - 0.01, 0.12), V(0.09 * s, 0.985, 0.06), V(0.088 * s, 1.0, -0.01),
               V(0.085 * s, 0.965, -0.08), V(0.075 * s, 0.86, -0.11), V(0.07 * s, 0.775, -0.108)]
        pts = [C.project_to(outer, q0, 0.0045) for q0 in pts]
        path = CC.resample(pts, 20)
        path = np.array([C.project_to(outer, q0, 0.0045) for q0 in path])
        G = []
        for i, p in enumerate(path):
            n = C._grad(outer, p)
            tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
            sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
            G.append([p - sd * 0.012, p, p + sd * 0.012])
        G = np.array(G).transpose(1, 0, 2)
        out.append(CC.piece('strap' + ('L' if s > 0 else 'R'), G, thick=0.003, mat='skirt'))
    return out


def _ball(name, c, r, mat, nu=14, nv=9, flat=1.0):
    rows = []
    for v in np.linspace(0.12, np.pi - 0.12, nv):
        th = np.linspace(0, TAU, nu, endpoint=False)
        rows.append(np.stack([c[0] + np.sin(v) * np.sin(th) * r[0], c[1] + np.cos(v) * r[1] * np.ones(nu),
                              c[2] + np.sin(v) * np.cos(th) * r[2]], -1))
    pc = CC.piece(name, np.array(rows), close_u=True, mat=mat)
    v_ = np.vstack([pc['v'], np.array(c) + V(0, r[1], 0), np.array(c) - V(0, r[1], 0)]); top, bot = len(v_) - 2, len(v_) - 1
    k = (nv - 1) * nu
    pc['f'] += [(top, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, bot) for j in range(nu)]
    pc['v'] = v_
    return pc


def buttons():
    out = []
    for s in (1, -1):
        p = _on_tee(V(0.085 * s, BIB_TOP - 0.018, 0.2), 0.0085); n = nrm(C._grad(lambda P: tee_sdf(P), p))
        out.append(_ball('strapK' + ('L' if s > 0 else 'R'), p + n * 0.002, (0.009, 0.009, 0.005), 'cbtn', 10, 6))
        q = V(0.152 * s, 0.765, 0.06)
        out.append(_ball('strapK' + ('l' if s > 0 else 'r'), q, (0.008, 0.008, 0.008), 'cbtn', 10, 6))
    return out


# ------------------------------------------------------------------------------------------------ socks / shoes
def sock(s, nu=26):
    pts = C.LEG[s]
    ys = [SOCK_TOP, 0.41, 0.39, 0.37, 0.35, 0.33, 0.31, 0.29, 0.27, 0.25, 0.23, 0.21, 0.19, 0.17, 0.155, 0.14, 0.125, 0.112, 0.1, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.14))
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


SHOE_SCALE = V(1.3, 1.08, 1.24)        # chunky penny loafers (sheet front x 0.04 … 0.21, side z −0.10 … +0.21)


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.03 * s, 0, 0.008)
            out.append(pc)
    return out


# ------------------------------------------------------------------------------------------------ bobble clips / tank
BOBBLES = [V(0.1 * s, 1.424, -0.01) for s in (1, -1)]
BOBBLE_R = 0.032


def bobbles():
    return [_ball('hbow' + k, c, (BOBBLE_R,) * 3, 'hbow') for k, c in zip('LR', BOBBLES)]


TANK_C = V(0.0, 0.80, -0.158); TANK_HW, TANK_HH, TANK_HD = 0.085, 0.10, 0.048


def tank(nu=28):
    """Grey pill pack (sheet back: ±0.085, 0.70 … 0.90; side z −0.11 … −0.21) with a dark window on its back."""
    c = TANK_C; rows = []
    prof = [(-TANK_HH, 0.0), (-TANK_HH + 0.006, 0.6), (-TANK_HH + 0.02, 0.88), (-TANK_HH + 0.05, 1.0), (TANK_HH - 0.06, 1.0),
            (TANK_HH - 0.025, 0.85), (TANK_HH - 0.008, 0.55), (TANK_HH, 0.0)]
    th = np.linspace(0, TAU, nu, endpoint=False)
    sx = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** 0.6; sz = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.6
    for y, f in prof:
        f = max(f, 1e-3)
        rows.append(c + np.stack([sx * TANK_HW * f, np.full(nu, y), sz * TANK_HD * f], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], c + V(0, -TANK_HH, 0), c + V(0, TANK_HH, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    return pc


def all_pieces():
    P = [tee(), turtle_roll(), sleeve(1), sleeve(-1), culottes(), cul_leg(1), cul_leg(-1), sock(1), sock(-1)]
    P += shoes() + bobbles() + straps() + [bib(), pocket_trim()] + buttons() + [tank()]
    return P


# ------------------------------------------------------------------------------------------------ paint
def paint(R, team_default=True):
    P, N, part, reg = R['P'], R['N'], R['part'], R['reg']
    H, W = part.shape
    col = np.zeros((H, W, 3)); team = np.zeros((H, W)); shade = np.zeros((H, W)); patent = np.zeros((H, W))
    ok = part >= 0
    x, y, z = (np.nan_to_num(P[..., k]) for k in range(3))
    Pk = np.stack([x, y, z], -1)
    hex3 = CP.hex3; RG = CP.REGIONS
    def put(mask, c, a=1.0):
        a = np.where(mask, a, 0.0)[..., None]
        col[:] = col * (1 - a) + hex3(c) * a
    def is_(name): return part == CP.PARTS.index(name)
    def soft(d, w=0.0012): return np.clip(d / w + 0.5, 0, 1)
    inner = reg == -2
    ax_ = np.abs(x)

    # ---- fur: silver-grey tabby
    b = is_('body'); put(b, FUR)
    head = b & ((reg == RG.index('head')) | (reg == RG.index('neck')))
    # cream muzzle oval + chin (front)
    mu = 1 - (x / 0.091) ** 2 - ((y - 1.123) / 0.069) ** 2
    put(head & (z > 0.08), MUZZLE, soft(mu * 0.03, 0.004))
    # forehead stripes: three running up from the brow over the crown and down the back of the head
    on_ear = soft(-np.minimum(ear_flap(Pk, 1), ear_flap(Pk, -1)) + 0.002, 0.002)
    for xc, w0 in ((0.0, 0.011), (0.036, 0.008), (-0.036, 0.008)):
        g = sstep(1.285, 1.33, y) * (z > -0.02)
        g2 = sstep(1.30, 1.36, y) * (z <= -0.02)
        wdt = w0 * (0.4 + 0.6 * sstep(1.29, 1.40, y))
        put(head, STRIPE, soft(wdt - np.abs(x - xc * (1 + 0.6 * sstep(1.36, 1.44, y))), 0.003) * np.maximum(g, g2) * (1 - on_ear))
    for xc in (0.065, -0.065):           # back-of-crown side stripes
        put(head & (z < -0.04), STRIPE, soft(0.008 - np.abs(x - xc), 0.003) * sstep(1.27, 1.34, y) * (1 - on_ear))
    # side / back bands (horizontal tabby rings round the cheeks and the back of the head)
    side = sstep(0.19, 0.215, ax_) * (z < 0.12) + (z < -0.06) * sstep(0.06, 0.12, ax_)
    for yc, w0 in ((1.235, 0.009), (1.175, 0.008), (1.118, 0.007)):
        yy = yc - 0.03 * np.clip(-z / 0.19, 0, 1)
        put(head, STRIPE, soft(w0 - np.abs(y - yy), 0.003) * np.clip(side, 0, 1) * (1 - on_ear))
    # brow dots
    for s in (1, -1):
        e = ((x - 0.068 * s) / 0.008) ** 2 + ((y - 1.31) / 0.014) ** 2
        put(b & (z > 0.1), BROW, soft((1 - e) * 0.006))
    # whiskers: three thin lines each side from the muzzle out over the cheeks
    for s in (1, -1):
        for y0_, dy in ((1.135, 0.012), (1.12, 0.0), (1.105, -0.014)):
            t = np.clip((ax_ - 0.1) / 0.13, 0, 1)
            yl = y0_ + dy * t
            put(head & (np.sign(x) == s) & (ax_ > 0.1) & (ax_ < 0.235) & (z > 0.02), WHISK, CP._line(y - yl, 0.0011) * 0.8)
    # folded ears: fur with a darker fold crease along the base and a stripe down the flap
    for s in (1, -1):
        e = b & (np.sign(x) == s)
        Q = Pk * V(s, 1, 1) - V(*EAR_C); u = Q @ _eu
        fe = ear_flap(Pk, s); hr = np.minimum(_head_rows(Pk), ear_bridge(Pk, s))
        put(e, '#b8b6b5', on_ear * sstep(-0.01, 0.06, u) * 0.75)                      # the flap's drooping half in soft shadow
        put(e, '#5e5e62', CP._line(fe - hr, 0.0024) * (fe < 0.005))                      # flap edge where it meets the skull (sheet: inked)
    # arms: grey paws below the cuff
    # tail: grey with dark tabby rings, light-grey (TEAM) tip
    tl = b & (reg == RG.index('tail'))
    sv, L = tail_s(Pk)
    ring = np.abs(np.sin(np.pi * sv / 0.055))
    put(tl, STRIPE, soft(ring - 0.62, 0.08) * (sv < L - 0.07))
    tip = tl & (sv > L - 0.055)
    put(tip, TAIL_TIP_C)   # grey-white tip as in the art, not team
    # ---- turtleneck: cream, vertical rib lines on the roll and cuffs
    te = is_('blouse'); put(te, TURTLE)
    roll = te & (y > 0.972) & (tee_sdf(Pk) > 0.004)
    thc = np.arctan2(x, z - 0.012)
    put(roll, TURTLE_D, soft(np.cos(thc * 26) - 0.6, 0.15) * 0.6)
    put(roll, TURTLE_D, CP._line(y - 0.99, 0.0015) * 0.7)
    sl = te & (tee_sdf(Pk) > 0.004) & (ax_ > 0.12) & (y < SLEEVE_END + 0.04)
    put(sl, TURTLE_D, CP._line(y - (SLEEVE_END + 0.032), 0.0013))
    shade[te & inner] = 1.0
    # ---- shortalls: mustard corduroy (fine wale lines), waistband, cuff seam, pocket fill, side pockets
    sk = is_('skirt'); put(sk, MUST)
    wale = np.abs(np.sin(np.arctan2(x, z) * 70 + 0.0))
    put(sk & (y < SK_TOP - 0.02), MUST_D, soft(wale - 0.8, 0.06) * 0.75)
    bibm = sk & (y > SK_TOP - 0.012) & (z > 0.05)
    put(bibm, MUST_D, soft(np.abs(np.sin(x * 300)) - 0.86, 0.06) * 0.45)
    put(sk, MUST_D, CP._line(y - SK_TOP + 0.004, 0.0012) * 0.8)         # waist seam
    put(sk, MUST_D, CP._line(y - (SK_HEM + CUFF), 0.0012) * 0.8)        # cuff fold
    put(sk & (z > 0.05) & (y > SK_TOP - 0.06) & (y < SK_TOP - 0.01), MUST_D,
        CP._line(np.abs(x) - (0.06 + 0.5 * (SK_TOP - 0.01 - y)), 0.0012) * 0.8)    # front pocket openings
    for s in (1, -1):    # back patch pockets
        e = np.maximum(np.abs(x - 0.075 * s) - 0.04, np.abs(y - 0.66) - 0.035)
        put(sk & (z < -0.06), MUST_D, CP._line(e, 0.0012) * 0.8)
    shade[sk & inner] = 1.0
    # ---- socks: grey / cream stripes, darker inside
    so = is_('sock'); put(so, SOCK_C)
    k = (y - 0.07) / 0.06; f = np.abs(k - np.round(k))
    put(so, SOCK_G, soft(0.25 - f, 0.03))
    put(so & inner, SOCK_D); shade[so & inner] = 1.0
    # ---- loafers: brown, penny strap line, dark sole
    sh = is_('shoe'); put(sh, SHOE_C); put(sh & inner, SOCK_C)
    put(sh & (y > 0.05) & (z > 0.06), SHOE_D, CP._line(y - 0.085 - 0.15 * (z - 0.06), 0.002) * 0.8)
    put(is_('sole'), SOLE_C)
    # ---- clips / pocket trim (TEAM), brass buttons, pack (grey, TEAM window)
    hb = is_('hbow'); put(hb, TEAM_GREY)   # grey clips as in the art, not team
    put(is_('cbtn'), BRASS)
    put(is_('strap'), MUST)
    tk = is_('tank'); put(tk, TANK_BODY)
    win = tk & (z < TANK_C[2] - 0.03) & (ax_ < 0.052) & (np.abs(y - 0.835) < 0.026)
    put(win, TANK_WIN); team[win] = 1.0
    put(tk & (z < TANK_C[2] - 0.03), TANK_RIM, CP._line(np.maximum(ax_ - 0.056, np.abs(y - 0.835) - 0.03), 0.002) * 0.8)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    # folded ears live in the head field: no upright ear extrusion
    C.ear_sdf_side = _empty; CM.ear_solid = _empty
    CM.add_ear = lambda B, s, n_rings=6: 0
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}
    CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = list(TAIL_ROOT)
    C.HBOW_O = BOBBLES[0]; C.HBOW_F = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    # face: atlas window y 1.08 … 1.28 (= src/game/heroine-face.js FACE_SPEC.dumpling win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.08, y1=1.28, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.106, y=1.219, rx=0.05, ry=0.05)
    C.FACE_MOUTH = dict(x=0.0, y=1.118, rx=0.05, ry=0.022, half_w=0.045, cover=MUZZLE)
    CP.paint = paint


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def skirt_follow(P, t):
    """Split shorts: below the seat each leg follows its own thigh."""
    a = np.minimum(0.98 * sstep(0.0, 0.45, t) ** 0.8, 0.98)
    return a, sstep(-0.02, 0.02, P[:, 0])


def asset(G):
    G['GROUPS'] = [('blouse', ('blouse', 'collar', 'sleeve')), ('skirt', ('skirt', 'cul')), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'sole')), ('hbow', ('hbow',)), ('straps', ('strapL', 'strapR', 'strapB', 'strapP', 'strapK')),
                   ('tank', ('tank',))]
    G['TOPS'] = ('blouse',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=FUR, blouse=TURTLE, skirt=MUST, sock=SOCK_C, shoe=SHOE_C, sole=SOLE_C, hbow=TEAM_GREY,
                        strap=MUST, tank=TANK_BODY, cbtn=BRASS)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8)
    G['VIEWS'] = dict(front=0, q34=float(os.environ.get('Q34', 25)), side=-80, back=180)
    G['POSE_VIEWS'] = dict(front=0, q34=35, side=-80)
    G['GAME_INSET'] = game_inset
    G['SKIRT_FOLLOW'] = skirt_follow
    G['RING_PIECES'] = tuple(G['RING_PIECES']) + ('culL', 'culR')
    G['TUBES'] = tuple(G['TUBES']) + ('cul',)
    G['TOON_DISPLAY'] = 'neutral'


apply()
