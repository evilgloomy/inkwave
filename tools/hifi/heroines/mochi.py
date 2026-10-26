"""Mochi (Bichon Frisé) — outfit A 'Sailor Romper', over the 93-bone hi-fi rig (HERO=mochi chloe_asset.py).

Measured off concepts/roster/r3b/mochi_bichon/mochi_bichon_turnaround.png (1280×720, bg 245; 579 px = 1.45 m incl. the
bow → 399.3 px/m, ground row 639; leg centres front 189, 3/4 477.5, side 771, back 1076 px) and the r3b README:
  head  a big round cloud of cream-white fluff: crown 1.40 (bow to 1.455), widest ±0.285 at 1.15 (the ear fluff hangs
        in it), scalloped chin edge 1.01; side z −0.21 … +0.21, a short muzzle to +0.23 and a black nose tip +0.25
        (1.10). The outline is soft round puffs (~6 cm), the face itself smooth.
  face  big black eyes (±0.073, 1.136; 0.043 × 0.053), black nose (0, 1.101), open smile with a pink tongue (1.035 …
        1.075), pink blush (±0.112, 1.097)
  body  SLIM (≈ Bluebell / Honey): powder-blue sleeveless sailor romper, top ±0.11 @ 0.88 → shorts ±0.165 @ 0.52, hem
        0.49 (side z −0.095 … +0.13); navy sailor collar (front V lapels to 0.86, square back flap to 0.83) with a grey
        TEAM trim stripe; white fur arms hanging to round paws (bottom 0.525); bare fur legs; white ankle socks to 0.215
        with little bows; chunky white sneakers (±0.03 … ±0.19, side −0.09 … +0.195) on powder-blue soles + side stripe
  tail  grey pompom on the seat (0, 0.585, −0.17), ~0.15 m across
  pack  grey vertical capsule tank on the back (0.66 … 0.87) with a dark window
Team colour (colourway sheet): the head bow and the collar trim stripe — each its own piece (mat hbow / tbow), so the
engine's per-vertex team sampling cannot bleed onto the white fur.
Her side / 3/4 views face right (camera on her right side): review renders use az −80 / −35."""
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
ORANGE = '#fffdf7'     # cream-white bichon fur (sheet 255,251,242); ORANGE = quickview's fur colour
FUR = ORANGE
FUR_D = '#eee3d2'      # fluff shading (sheet 239,229,215)
TEAM_GREY = '#a9abb1'  # bow + collar trim: the sheet's neutral team slot
ROMPER = '#a9c4e2'; ROMPER_D = '#8eabcd'   # powder blue (sheet 169,196,226)
NAVY = '#3a4e6e'; NAVY_D = '#2c3d58'       # sailor collar (sheet 53…69, 76…88, 113)
TEE_C = '#fbfbf8'
SOCK_C = '#fbf8f0'; SOCK_D = '#dedbd2'
SHOE_C = '#fcf9f2'; SHOE_D = '#dcdad4'; SOLE_C = '#9ebbdb'; LACE_D = '#bfc2c8'
TAIL_C = '#bbbcbf'; TAIL_D = '#9c9da2'
TANK_BODY = '#c0c1c4'; TANK_RIM = '#8c8f95'; TANK_WIN = '#55585e'
C.FUR = FUR
C.BLOUSE = ROMPER; C.SKIRT = ROMPER; C.SOCK = SOCK_C; C.SHOE = SHOE_C; C.SOLE = SOLE_C


def _empty(P, s=1): return np.full(P.shape[:-1], 1.0)


# ------------------------------------------------------------------------------------------------ head (fluff cloud)
HEAD_C = V(0.0, 1.20, 0.0)
HEAD_TOP, HEAD_BOT = 1.40, 0.995
_HR = np.array([   # y, half-width (front), front z, back z: the cloud's base envelope (the puffs stand ~8 mm proud)
    (0.995, 0.085, 0.12, -0.07), (1.01, 0.122, 0.172, -0.118), (1.03, 0.16, 0.183, -0.132), (1.05, 0.222, 0.19, -0.158),
    (1.07, 0.252, 0.193, -0.18), (1.09, 0.265, 0.195, -0.188), (1.11, 0.272, 0.196, -0.199), (1.13, 0.278, 0.195, -0.203),
    (1.15, 0.279, 0.192, -0.201), (1.17, 0.272, 0.191, -0.195), (1.19, 0.26, 0.194, -0.195), (1.21, 0.254, 0.198, -0.191),
    (1.23, 0.247, 0.203, -0.184), (1.25, 0.233, 0.204, -0.176), (1.27, 0.221, 0.202, -0.171), (1.29, 0.21, 0.197, -0.158),
    (1.31, 0.195, 0.184, -0.143), (1.33, 0.18, 0.17, -0.124), (1.35, 0.16, 0.148, -0.103), (1.37, 0.132, 0.116, -0.074),
    (1.385, 0.098, 0.082, -0.048), (HEAD_TOP, 0.03, 0.022, -0.014)])
_HR[:, 1] += 0.008 * np.interp(_HR[:, 0], [1.0, 1.03, 1.33, 1.39], [0, 1, 1, 0.6])     # proxy pass: sides 8 mm fuller
_HR[:, 2] += np.interp(_HR[:, 0], [1.1, 1.15, 1.2, 1.3, 1.33, 1.38], [0, 0.012, 0.016, 0.016, 0.01, 0])     # forehead fluff 9 mm further forward
_HR[:, 1] -= 0.005; _HR[:, 2] -= 0.004; _HR[:, 3] += 0.005     # v2: prouder puffs stand on a smaller base
_HR[:, 1] += 0.005; _HR[:, 2] += 0.004 + 0.01 * np.interp(_HR[:, 0], [1.2, 1.29, 1.36], [0, 1, 0]); _HR[:, 3] -= 0.006   # v3: shallow puffs → fuller base
_HR[:, 1] -= 0.05 * np.interp(_HR[:, 0], [0.99, 1.04, 1.13, 1.2, 1.24], [0.5, 1, 1, 0.3, 0])   # v3: a narrower core; the ear lobes make the width
_HF = _Pchip(_HR[:, 0], _HR[:, 1:], axis=0)
HEAD_N = 2.3
FACE_N = 1.6     # v1b: the face front is a rounder dome (sheet side: eye 5 cm behind the face front, 10 cm behind the nose)


def _head_rows(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    yc = np.clip(y, HEAD_BOT, HEAD_TOP)
    A = _HF(yc); a = np.maximum(A[..., 0], 0.006); zf = np.maximum(A[..., 1], 0.006); zb = np.minimum(A[..., 2], -0.006)
    c = np.where(z > 0, zf, -zb)
    n = np.where(z > 0, HEAD_N - (HEAD_N - FACE_N) * sstep(1.0, 1.06, yc) * sstep(1.3, 1.24, yc), HEAD_N)   # rounder face front
    r = ((np.abs(x) / a) ** n + (np.abs(z) / c) ** n) ** (1 / n)
    d = (r - 1) * np.minimum(a, c)
    return np.maximum(d, np.maximum(y - HEAD_TOP, HEAD_BOT - y))


def face_w(P, N=None):
    """1 on the smooth face (front, y 1.02 … 1.25, |x| < 0.16), 0 on the fluff."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    nz = (z - 0.0) / np.maximum(np.linalg.norm(P - HEAD_C, axis=-1), 1e-6) if N is None else N[..., 2]
    ell = (x / 0.16) ** 2 + ((y - 1.135) / np.where(y > 1.135, 0.135, 0.14)) ** 2     # v3: a round face, not a box
    return sstep(0.25, 0.5, nz) * sstep(1.05, 0.75, ell)


# v3: the face sits back in the fluff as a rounder dome (sheet side view: the eye ~5 cm behind the face front), framed by
# two hanging ear lobes (sheet front: inner edge ±0.155 … ±0.17 from the temple to the jaw, outer edge in the outline
# ±0.27; side: a scalloped oval y 1.02 … 1.23, z −0.15 … +0.05)
FACE_RECESS = 0.03


def _face_recess(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    nz = z / np.maximum(np.linalg.norm(P - HEAD_C, axis=-1), 1e-6)
    w = sstep(0.25, 0.6, nz) * sstep(0.99, 1.05, y) * sstep(1.30, 1.24, y)
    ell = (x / 0.16) ** 2 + ((y - 1.135) / 0.14) ** 2
    return FACE_RECESS * (1 - np.exp(-(x / 0.07) ** 2)) * w * sstep(1.15, 0.55, ell)


LOBE_C = V(0.205, 1.14, -0.025); LOBE_R = V(0.075, 0.112, 0.135)


def lobe_base(P):
    d = None
    for s_ in (1, -1):
        e = ellipsoid(P, LOBE_C * V(s_, 1, 1), LOBE_R)
        d = e if d is None else np.minimum(d, e)
    return d


def _fib(n):
    k = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * k / n); th = np.pi * (1 + 5 ** 0.5) * k
    return np.stack([np.sin(phi) * np.sin(th), np.cos(phi), np.sin(phi) * np.cos(th)], -1)


def _seat(f, O, D, r, proud):
    """Puff centres on the surface f = 0 along rays O + t D, sunk r − proud along the normal."""
    lo = np.zeros(len(D)); hi = np.full(len(D), 0.45)
    for _ in range(32):
        mid = 0.5 * (lo + hi); ins = f(O + D * mid[:, None]) < 0
        lo = np.where(ins, mid, lo); hi = np.where(ins, hi, mid)
    Pp = O + D * lo[:, None]
    e = np.eye(3) * 1e-4
    G = np.stack([(f(Pp + e[i]) - f(Pp - e[i])) for i in range(3)], -1)
    G /= np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-9)
    return Pp, G, Pp - G * (r - proud)[:, None]


PUFF_N, PUFF_RAD, PUFF_PROUD, PUFF_K = 330, 0.04, 0.008, 0.0012     # v3: ~4.5 cm shallow arcs, crisp cusps (art ~3–4 cm, ~5 mm deep)
LOBE_N, LOBE_RAD, LOBE_PROUD = 80, 0.036, 0.008


def _puffs():
    """Fluff puffs: an even (Fibonacci) spread over the base envelope (none on the face, the neck or under the ear
    lobes) + a spread over each ear lobe (only where it stands out of the head)."""
    D = _fib(PUFF_N); D[:, 0] *= 1.25; D /= np.linalg.norm(D, axis=1, keepdims=True)
    r = PUFF_RAD * (1 + 0.08 * np.sin(np.arange(PUFF_N) * 2.3))
    Pp, G, Ch = _seat(_head_rows, HEAD_C, D, r, PUFF_PROUD)
    keep = (face_w(Pp, G) < 0.3) & (Pp[:, 1] > 1.005) & (lobe_base(Pp) > 0.012)
    Ch, rh = Ch[keep], r[keep]
    Cl, rl = [], []
    for s_ in (1, -1):
        Dl = _fib(LOBE_N); c = LOBE_C * V(s_, 1, 1)
        rr = LOBE_RAD * (1 + 0.08 * np.sin(np.arange(LOBE_N) * 1.7 + s_))
        Pq, Gq, Cq = _seat(lambda Q: ellipsoid(Q, c, LOBE_R), c, Dl, rr, LOBE_PROUD)
        k = (_head_rows(Pq) > -0.004) & (Pq[:, 1] > 1.0)
        Cl.append(Cq[k]); rl.append(rr[k])
    return Ch, rh, np.concatenate(Cl), np.concatenate(rl)


PUFF_C, PUFF_R, LPUFF_C, LPUFF_R = _puffs()
from scipy.spatial import cKDTree as _KD
_KDH, _KDL = _KD(PUFF_C), _KD(LPUFF_C)


def _ksdf(P, kd, Cc, Rr, k=PUFF_K, nn=8):
    sh = P.shape[:-1]; Q = P.reshape(-1, 3)
    _, I = kd.query(Q, k=nn)
    d = np.linalg.norm(Q[:, None, :] - Cc[I], axis=-1) - Rr[I]
    m = d.min(1)
    return (m - k * np.log(np.exp(-(d - m[:, None]) / k).sum(1))).reshape(sh)


def puffs_sdf(P): return _ksdf(P, _KDH, PUFF_C, PUFF_R)
def lobe_puffs_sdf(P): return _ksdf(P, _KDL, LPUFF_C, LPUFF_R)


def head_fields(P):
    """(rest of the head, ear lobes) — head_sdf = their union; paint inks the crease where they meet."""
    w = face_w(P)
    base = _head_rows(P) + _face_recess(P)
    dh = smin(base + 0.02 * (1 - w), puffs_sdf(P) + 0.03 * w, 0.003)
    dh = smin(dh, ellipsoid(P, (0.0, 1.088, 0.18), (0.068, 0.05, 0.07)), 0.02)     # muzzle (front +0.25)
    dh = smin(dh, ellipsoid(P, (0.0, 1.106, 0.248), (0.026, 0.018, 0.017)), 0.008)   # black nose tip
    dh = smin(dh, ellipsoid(P, (0.0, 1.135, 0.165), (0.05, 0.055, 0.055)), 0.02)    # v3: the bridge above the muzzle (face front at eye height)
    dh = smin(dh, ellipsoid(P, (0.0, 1.058, 0.158), (0.05, 0.034, 0.052)), 0.02)    # v3: the open-smile jaw under the muzzle
    dh = smin(dh, ellipsoid(P, (0.0, 1.0, 0.0), (0.075, 0.03, 0.07)), 0.02)         # throat over the neck
    dl = smin(lobe_base(P) + 0.02, lobe_puffs_sdf(P), 0.003)
    return dh, dl


def head_sdf(P):
    dh, dl = head_fields(P)
    return smin(dh, dl, 0.004)


# ------------------------------------------------------------------------------------------------ arms (0.335 m) / legs
ARM_REF_R = [0.037, 0.034, 0.032, 0.031, 0.03]
ARM_PTS = [V(0.122, 0.895, -0.02), V(0.138, 0.835, -0.022), V(0.156, 0.765, -0.022), V(0.174, 0.695, -0.017), V(0.188, 0.63, -0.01)]
ARM_REF_PTS = [V(0.112, 0.875, -0.02)] + ARM_PTS[1:]
ARM_PATH = [V(0.128, 0.875, -0.021), V(0.137, 0.84, -0.022), V(0.146, 0.805, -0.022), V(0.155, 0.77, -0.022),
            V(0.164, 0.735, -0.02), V(0.173, 0.70, -0.017), V(0.181, 0.665, -0.013), V(0.188, 0.63, -0.01),
            V(0.194, 0.595, -0.006), V(0.198, 0.555, -0.003)]
ARM_REST = dict(uArm=(0.135, 0.905, -0.02), fArm=(0.158, 0.765, -0.022), hand=(0.196, 0.578, -0.006))   # = heroine-geo MOCHI.armRest


def paw_ref(P, s):
    q = round_cone(P, V(0.188 * s, 0.63, -0.01), V(0.195 * s, 0.598, -0.005), 0.03, 0.032)
    q = smin(q, ellipsoid(P, (0.199 * s, 0.566, 0.0), (0.033, 0.041, 0.037)), 0.02)       # round white paw (bottom 0.525)
    q = smin(q, ellipsoid(P, (0.184 * s, 0.578, 0.03), (0.011, 0.014, 0.011)), 0.01)      # thumb
    return q


LEG_Y = [0.07, 0.10, 0.13, 0.17, 0.21, 0.25, 0.29, 0.33, 0.37, 0.42, 0.47, 0.52, 0.57, 0.62, 0.67]
LEG_R = [0.031, 0.0325, 0.035, 0.0385, 0.042, 0.045, 0.0472, 0.0488, 0.0505, 0.053, 0.0565, 0.0605, 0.064, 0.066, 0.066]  # monotone taper (no straight runs)
LEG_X = ([0.07, 0.20, 0.30, 0.40, 0.44, 0.50, 0.60, 0.67], [0.09, 0.0895, 0.0885, 0.086, 0.0845, 0.082, 0.078, 0.074])   # v2: outer edge tapers in to the ankle
LEG_Z = ([0.07, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.67], [0.0, 0.0, -0.003, 0.0, 0.01, 0.018, 0.02, 0.018])
LEG_KZ = ([0.07, 0.14, 0.20, 0.26, 0.32, 0.40, 0.48, 0.67], [0.80, 0.82, 0.88, 0.95, 1.0, 1.04, 1.04, 1.0])
SOCK_OFF = 0.0055
SOCK_TOP = 0.215
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.066, 0.06, 0.05, 0.046, 0.034]
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None: _leg_r = _Pchip(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    # v3 (Momo v3 / Chloe v4d): a soft calf swell, a slight knee in-curve and a round thigh, each narrow enough that the
    # outer edge keeps turning (the v2 broad swell left 15 cm straight vertical runs)
    bump = (0.008 * np.exp(-((y - 0.295) / 0.042) ** 2) - 0.003 * np.exp(-((y - 0.375) / 0.028) ** 2)
            + 0.007 * np.exp(-((y - 0.445) / 0.035) ** 2))
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.076))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    y = P[..., 1]
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - SOCK_OFF - 0.0035 * sstep(0.186, 0.196, y)   # folded cuff band
    lx = np.interp(np.clip(y, LEG_X[0][0], LEG_X[0][-1]), *LEG_X)
    w_out = np.clip((np.abs(P[..., 0]) - lx) / 0.025 + 0.3, 0, 1)           # outer side only (keeps the ankle gap open)
    d = d - 0.009 * sstep(0.175, 0.125, y) * w_out   # v3: the sock bunches out over the shoe collar (sheet: no straight ankle run)
    return smax(d, np.maximum(y - SOCK_TOP, 0.075 - y), 0.002)


# ------------------------------------------------------------------------------------------------ tail (grey pompom)
POM_C = V(0.0, 0.585, -0.168); POM_R = 0.064
TAIL = [V(0.0, 0.608, -0.108), V(0.0, 0.602, -0.126), V(0.0, 0.597, -0.144), V(0.0, 0.592, -0.162), V(0.0, 0.588, -0.18),
        V(0.0, 0.585, -0.196)]
TAIL_R = [0.03, 0.045, 0.056, 0.06, 0.056, 0.044]
TAIL_TIP = V(0.0, 0.584, -0.214)
TAIL_REST = TAIL + [V(0.0, 0.584, -0.21)]     # = heroine-geo MOCHI.tail (rig tail bones, all inside the pompom)
TAIL_ROOT = [V(0.0, 0.625, -0.07), V(0.0, 0.615, -0.09)]


def _pom_puffs():
    n = 22; k = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * k / n); th = np.pi * (1 + 5 ** 0.5) * k
    D = np.stack([np.sin(phi) * np.sin(th), np.cos(phi), np.sin(phi) * np.cos(th)], -1)
    return POM_C + D * (POM_R - 0.024), np.full(n, 0.03)


POM_PC, POM_PR = _pom_puffs()


def tail_sdf(P):
    """A short stub out of the seat into a round grey pompom of soft puffs."""
    d = chain(P, TAIL_ROOT + TAIL[:2], [0.02, 0.024, 0.026, 0.03], 0.02)
    q = np.linalg.norm(P[..., None, :] - POM_PC, axis=-1) - POM_PR
    m = q.min(-1); pom = m - 0.006 * np.log(np.exp(-(q - m[..., None]) / 0.006).sum(-1))
    pom = smin(pom, np.linalg.norm(P - POM_C, axis=-1) - (POM_R - 0.012), 0.01)
    return smin(d, pom, 0.02)


# ------------------------------------------------------------------------------------------------ romper top (sleeveless)
# rows (y, half-width x, front z, back z): slim chest ±0.11, a soft tummy flaring into the shorts (sheet front ±0.14 @
# 0.66; side front +0.13), narrow strap shoulders so the fur arms come out of the armholes
TEE_ROWS = [(0.655, 0.148, 0.131, -0.104), (0.70, 0.136, 0.127, -0.099), (0.74, 0.127, 0.125, -0.094), (0.78, 0.12, 0.125, -0.092),
            (0.82, 0.115, 0.126, -0.093), (0.86, 0.112, 0.123, -0.097),   # v3: side front / back curve (tummy → chest, lumbar)
            (0.89, 0.111, 0.117, -0.1), (0.92, 0.106, 0.108, -0.097),
            (0.945, 0.098, 0.097, -0.091), (0.965, 0.086, 0.085, -0.081), (0.98, 0.073, 0.073, -0.069), (0.992, 0.061, 0.063, -0.059),
            (1.0, 0.054, 0.057, -0.053)]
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


def tee(nu=48, nrow=20):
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


# sailor collar (painted navy on the romper): front V lapels, outer edge x_out(y) from the shoulder (±0.13, 0.945) to the
# point (0, 0.86); white undershirt between the inner edges x_in(y) (neck ±0.055 @ 0.99 → the point); square back flap
# ±0.122 down to 0.83
def lap_out(y): return np.clip(0.025 + (y - 0.86) * 1.31, 0, 0.14)
def lap_in(y): return np.clip((y - 0.866) / (0.99 - 0.866) * 0.056, 0, 0.06)
FLAP_X, FLAP_Y = 0.122, 0.83


def collar_trim():
    """The collar's grey trim stripe (TEAM), its own thin ribbon ~1.2 cm inside the collar edge: up the right lapel, over
    the shoulder, round the back flap, over the other shoulder and down the left lapel."""
    outer = lambda P: tee_sdf(P) - 0.001
    pts = []
    for s in (-1, 1):
        side = []
        for y in np.linspace(0.878, 0.94, 6):          # front lapel, inset from the outer edge
            side.append(V(s * (lap_out(y) - 0.014), y, 0.12))
        side += [V(s * 0.118, 0.958, 0.07), V(s * 0.115, 0.968, 0.0), V(s * 0.112, 0.955, -0.07)]
        for y in np.linspace(0.93, FLAP_Y + 0.016, 5):  # back flap side edge
            side.append(V(s * (FLAP_X - 0.014), y, -0.12))
        pts.append(side)
    path = pts[0] + [V(x, FLAP_Y + 0.016, -0.12) for x in np.linspace(-(FLAP_X - 0.03), FLAP_X - 0.03, 7)] + pts[1][::-1]
    path = [C.project_to(outer, q0, 0.0) for q0 in path]
    path = CC.resample(path, 90)
    path = np.array([C.project_to(outer, q0, 0.0022) for q0 in path])
    G = []
    for i, p in enumerate(path):
        n = C._grad(outer, p)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
        G.append([p - sd * 0.0032, p, p + sd * 0.0032])
    G = np.array(G).transpose(1, 0, 2)
    return CC.piece('collarTrim', G, thick=0.0015, mat='tbow')


# ------------------------------------------------------------------------------------------------ shorts (romper bottom)
SK_TOP, SK_HEM = 0.70, 0.49
SK_ZC = 0.017


_AF = _Pchip([0.49, 0.53, 0.585, 0.63, 0.66, 0.70], [0.091, 0.108, 0.12, 0.116, 0.113, 0.108])   # v3: tummy at 0.6, front slants in to the hem
_AB = _Pchip([0.49, 0.53, 0.565, 0.62, 0.66, 0.70], [0.1, 0.118, 0.128, 0.122, 0.115, 0.108])                   # v3: a round seat, tucked at the hem


def sk_out(y):
    """Outer half-width / front / back half-depth of the shorts: ±0.128 @ 0.70 → ±0.165 @ 0.52 (sheet front), a soft
    A-line that curves in at the hem; side: a round tummy and seat, both tucking in to the hem (v3: no vertical runs)."""
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.135 + 0.04 * np.sin(np.pi / 2 * np.clip(t / 0.8, 0, 1)) - 0.016 * sstep(0.7, 1.0, t) ** 1.5   # rounder bell, tucks at the hem
    yc = np.clip(y, SK_HEM, SK_TOP)
    return R, _AF(yc), _AB(yc)


def shorts(nu=64):
    th = np.linspace(0, TAU, nu, endpoint=False)
    s2 = np.sin(th) ** 2
    rows = []
    for t in (0.0, 0.03, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.78, 0.85, 0.9, 0.94, 0.97, 0.99, 1.0):
        y0 = SK_TOP - (SK_TOP - SK_HEM) * t
        R, Af, Ab = sk_out(y0)
        xx = np.sin(th) * R
        # v3: a curved hem — the outer sides lift 3 cm (round corners in front, an arched hem in the side / 3/4 views) and
        # ∪∪ leg openings rise to the crotch
        lift = 0.03 * s2 ** 1.5 + 0.016 * np.clip(((np.abs(xx) - 0.085) / 0.085) ** 2, 0, 1) * (np.abs(xx) < 0.085)
        y = y0 + lift * sstep(0.5, 1.0, t)
        zz = SK_ZC + np.cos(th) * np.where(np.cos(th) > 0, Af, Ab)
        rows.append(np.stack([xx, y, zz], -1))
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.004, mat='skirt')


# ------------------------------------------------------------------------------------------------ socks / sneakers
def sock(s, nu=24):
    pts = C.LEG[s]
    ys = [SOCK_TOP, SOCK_TOP - 0.005, 0.20, 0.19, 0.178, 0.165, 0.15, 0.135, 0.12, 0.105, 0.09]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.12))
    rows = np.array(rows)
    for i in range(2):                     # the cuff dips at the front / sides (curved, not a flat ring line)
        d = rows[i] - rows[i].mean(0); nz = d[:, 2] / np.maximum(np.linalg.norm(d[:, [0, 2]], axis=1), 1e-6)
        rows[i, :, 1] -= 0.007 * (1 - nz ** 2) + 0.004 * np.clip(nz, 0, 1)
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


def sock_bows():
    out = []
    for s in (1, -1):
        c = C.LEG[s][1] + (C.LEG[s][2] - C.LEG[s][1]) * ((0.205 - 0.347) / (0.1 - 0.347))
        p = CC.ring_cast(sock_sdf, V(c[0], 0.205, c[2]), 24, tmax=0.12)[0]            # th = 0: the front of the cuff
        n = nrm(V(0.25 * s, 0.1, 1.0)); w = nrm(np.cross(V(0, 1, 0), n)); u = np.cross(n, w)
        out += CC.bow('bbtn', p + n * 0.006, (w, u, n), 0.2)
    return out


SHOE_SCALE = V(1.33, 1.15, 1.22)      # chunky round sneaker (sheet front ±0.03 … ±0.19, side −0.09 … +0.195, top ~0.14)
SOLE_SCALE = V(1.33, 1.6, 1.22)       # thick blue sole
HT_TOP = 0.128


def collar_pad(s, nu=20):
    """The sneaker's padded ankle collar: hugs the sock from the shoe body up to 0.128, the heel a little higher."""
    pts = C.LEG[s]
    rows = []
    for y, dr in ((0.05, 0.047), (0.07, 0.04), (0.09, 0.032), (0.105, 0.026), (0.117, 0.021), (HT_TOP - 0.004, 0.017),
                  (HT_TOP, 0.009), (HT_TOP - 0.004, 0.002)):
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        R0 = CC.ring_cast(sock_sdf, c, nu, tmax=0.12) - c
        rr = np.linalg.norm(R0[:, [0, 2]], axis=1)
        f = 1 + dr / np.maximum(rr, 1e-6)
        fwd = 1 + 0.3 * np.clip(R0[:, 2] / np.maximum(rr, 1e-6), 0, 1) * sstep(0.11, 0.05, y)   # toe-ward fill low down
        q = c + R0 * (f * fwd)[:, None]; q[:, 1] = y
        if y > 0.115:
            nz = R0[:, 2] / np.maximum(rr, 1e-6); q[:, 1] += 0.01 * (-nz) - 0.003
        rows.append(q)
    return CC.piece('shoeTop' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='shoe')


def shoes():
    out = []
    for s in (1, -1):
        for pc, sc in ((CC.shoe(s), SHOE_SCALE), (CC.sole(s), SOLE_SCALE)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * sc + V(0.012 * s, 0, 0.0)
            out.append(pc)
        out.append(collar_pad(s))
    return out


# ------------------------------------------------------------------------------------------------ head bow / tank
def _surface(f, o, d):
    from chloe_model import raycast
    d = nrm(d); return raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


# sheet: the loops span x −0.17 … 0 in the front view (rising ~20° toward her left) and z −0.02 … +0.12 in the side
# view (the front loop higher): the bow lies across her right crown, its loop axis running out-front
_bw = nrm(V(0.17, 0.055, 0.085))
_n0 = nrm(V(-0.35, 0.18, 0.92))   # v2: upright, facing front-right
_bn = nrm(_n0 - (_n0 @ _bw) * _bw)
BOW_F = (_bw, np.cross(_bn, _bw), _bn)
BOW_O = None   # set in apply(): sheet front knot (−0.085, 1.405), side z ≈ +0.04
BOW_SCALE = 1.02


def head_bow():
    return CC.bow('hbow', BOW_O, BOW_F, BOW_SCALE)


TANK_C = V(0.0, 0.765, -0.152); TANK_H = 0.105; TANK_RX = 0.082; TANK_RZ = 0.058


def tank(nu=20):
    """Grey vertical capsule on her back (sheet side 0.66 … 0.87, z −0.21 … −0.10): rows along y."""
    rows = []
    th = np.linspace(0, TAU, nu, endpoint=False)
    prof = [(u, (1 - abs(u) ** 2.6) ** 0.5 * (1 - 0.06 * u)) for u in np.linspace(-1, 1, 12)]   # v1b: egg-round capsule (no straight sides)
    for u, f in prof:
        f = max(f, 1e-3)
        rows.append(TANK_C + np.stack([np.sin(th) * TANK_RX * f, np.full(nu, u * TANK_H), np.cos(th) * TANK_RZ * f], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], TANK_C + V(0, -TANK_H, 0), TANK_C + V(0, TANK_H, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, j, (j + 1) % nu) for j in range(nu)] + [(k + (j + 1) % nu, k + j, t) for j in range(nu)]
    pc['v'] = v
    return pc


def all_pieces():
    P = [tee(), collar_trim(), shorts(), sock(1), sock(-1)]
    P += sock_bows() + shoes() + head_bow() + [tank()]
    return P


# ------------------------------------------------------------------------------------------------ paint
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

    # ---- fur: cream-white everywhere; the pompom tail grey
    b = is_('body'); put(b, FUR)
    head = b & (reg == RG.index('head'))
    put(head & (z > 0.2), '#141112', soft(1 - (x / 0.026) ** 2 - ((y - 1.106) / 0.018) ** 2, 0.15))   # nose (decal draws it too)
    if head.any():
        Q = Pk[head]; Nq = nrm_[head]
        dh, dl = head_fields(Q)
        # ear-lobe crease: the lobe's scalloped outline where it meets the head (dark at the lower / back edge, a lighter
        # line up the inner edge by the face — as inked on the sheet)
        cr = np.clip(1.3 - np.abs(dl - dh) / 0.0032, 0, 1) * (np.minimum(dl, dh) < 0.004)
        dark = 0.72 + 0.25 * sstep(1.16, 1.06, Q[:, 1]) + 0.2 * sstep(-0.02, -0.08, Q[:, 2])
        al = np.zeros(head.shape); al[head] = cr * np.clip(dark, 0, 0.95)
        put(head, '#3b3431', al)
        # undersides of the lobes / chin puffs: the sheet's warm cream shading
        al = np.zeros(head.shape); al[head] = sstep(-0.35, -0.75, Nq[:, 1]) * 0.35 * (face_w(Q, Nq) < 0.3)
        put(head, FUR_D, al)
        # a few inner curl strokes: a small smile arc (◡) on ~10 % of the head puffs, never on the face
        _, I = _KDH.query(Q, k=1); c1 = PUFF_C[I]; r1 = PUFF_R[I]
        ax = c1 - HEAD_C; ax /= np.linalg.norm(ax, axis=1, keepdims=True)
        v = Q - c1; v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
        ang = np.arccos(np.clip((v * ax).sum(1), -1, 1))
        tv = v - ax * (v * ax).sum(1, keepdims=True)                  # direction across the puff
        pick = (np.sin(I * 12.9898) * 43758.5453) % 1.0 < 0.1
        arc = np.clip(1 - np.abs(ang - 0.42) * r1 / 0.0016, 0, 1) * (tv[:, 1] < -0.45 * np.linalg.norm(tv, axis=1)) * pick
        arc *= (face_w(Q, Nq) < 0.1) & (dl > dh + 0.004)
        al = np.zeros(head.shape); al[head] = arc * 0.85
        put(head, '#8f8478', al)
    tl = b & (reg == RG.index('tail'))
    put(tl, TAIL_C)
    put(tl, TAIL_D, soft(-(nrm_[..., 1]) - 0.55, 0.3) * 0.5)
    # ---- romper top: powder blue, navy sailor collar (front lapels + back flap), white V, waist seam
    te = is_('blouse'); put(te, ROMPER)
    fr = te & (z > 0.02); bk = te & (z < -0.02)
    lo, li = lap_out(y), lap_in(y)
    vwhite = fr & (y > 0.862) & (ax_ < li)
    lapel = fr & (y > 0.858) & (ax_ < lo) & ~vwhite
    shoulder = te & (y > 0.948) & ~vwhite
    flap = bk & (ax_ < FLAP_X) & (y > FLAP_Y)
    nav = lapel | shoulder | flap
    put(nav, NAVY); put(vwhite, TEE_C)
    put(fr & (y > 0.856), NAVY_D, CP._line(ax_ - lo, 0.0014) * (ax_ < lo + 0.003) * 0.9)
    put(bk & (y > FLAP_Y - 0.002), NAVY_D, CP._line(np.maximum(ax_ - FLAP_X, FLAP_Y - y), 0.0014) * 0.9)
    put(vwhite, '#dcdcd8', CP._line(ax_ - li, 0.0012) * 0.8)
    put(te & ~nav & ~vwhite, ROMPER_D, CP._line(y - 0.684, 0.0013) * 0.7)
    shade[te & inner] = 1.0
    # ---- shorts: powder blue, a soft centre crease at the front, lighter hem line
    sk = is_('skirt'); put(sk, ROMPER)
    put(sk & (z > 0.05) & (y < 0.56), ROMPER_D, CP._line(x, 0.0012) * 0.55)
    th = np.arctan2(x, z - SK_ZC)
    
    put(sk & (y > SK_TOP - 0.02), ROMPER_D, CP._line(y - 0.684, 0.0013) * 0.7)
    shade[sk & inner] = 1.0
    # ---- team: bow (hbow) + collar trim (tbow)
    tb = is_('tbow'); put(tb, TEAM_GREY); team[tb] = 1.0
    hb = is_('hbow'); put(hb, TEAM_GREY); team[hb] = 1.0
    L = (Pk - BOW_O) @ np.array(BOW_F).T / BOW_SCALE
    k = np.clip(1 - (np.abs(np.abs(L[..., 0]) - 0.022)) / 0.0018, 0, 1) * (np.abs(L[..., 1]) < 0.03)
    shade[hb] = np.maximum(shade[hb], k[hb])
    # ---- socks: white, folded cuff line; white sock bows with a grey edge
    so = is_('sock'); put(so, SOCK_C)
    put(so, SOCK_D, CP._line(y - 0.19, 0.0012) * 0.35)
    put(so & inner, SOCK_D); shade[so & inner] = 1.0
    sb = is_('bbtn'); put(sb, SOCK_C)
    # ---- sneakers: white, grey lace lines up the front, blue side stripe + heel tab; blue soles
    sh = is_('shoe'); put(sh, SHOE_C); put(sh & inner, SHOE_D)
    for s in (1, -1):
        cx = 0.098 * s; fx = x - cx
        m = sh & (np.sign(x) == s)
        lz = m & (nrm_[..., 2] > 0.3) & (y > 0.07) & (y < HT_TOP - 0.006) & (np.abs(fx) < 0.03)
        for kk in range(4):
            put(lz, LACE_D, CP._line(y - (0.08 + kk * 0.014) - 0.25 * np.abs(fx), 0.0016) * 0.9)
        side = m & (s * fx > 0.03) & (y > 0.025) & (y < 0.11)
        sd = (z - 0.03) + (y - 0.06) * 0.9                                 # a slanted stripe on the outer side
        put(side, SOLE_C, soft(0.014 - np.abs(sd), 0.002))
        put(m & (z < -0.06) & (y > 0.03) & (y < 0.1), SOLE_C, soft(0.02 - np.abs(fx), 0.002))   # heel tab
        put(m & (y < 0.07) & (z > 0.07), SHOE_D, CP._line(np.hypot(fx * 1.2, z - 0.115) - 0.06, 0.0015) * 0.7)
    put(is_('sole'), SOLE_C)
    # ---- tank: grey capsule, dark round window on the back, rim bands
    tk = is_('tank'); put(tk, TANK_BODY)
    wr = np.hypot(x / 0.046, (y - 0.77) / 0.036)
    put(tk & (z < TANK_C[2] - 0.03), TANK_RIM, soft(1.18 - wr, 0.03))
    put(tk & (z < TANK_C[2] - 0.03), TANK_WIN, soft(1.0 - wr, 0.03))
    put(tk, TANK_RIM, CP._line(np.abs(y - TANK_C[1]) - 0.075, 0.0018) * 0.7)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global BOW_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    # the ears live in the fluff: no upright ear extrusion, empty ear fields
    C.ear_sdf_side = _empty; CM.ear_solid = _empty
    CM.add_ear = lambda B, s, n_rings=6: 0
    CM.HEAD_NT = 64                                       # v3: a 2× denser head cage for crisp scallops (96 → 62.8k / 24.5k tris, over budget)
    CM.H_LAT = list(np.linspace(-60, 64, 26).round(1))
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}
    CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = list(TAIL_ROOT)
    o = _surface(head_sdf, HEAD_C, V(-0.092, 1.40, 0.05) - HEAD_C)
    BOW_O = o + _bn * 0.012 + V(0.014, -0.006, 0)   # stands up out of the fluff (v3: on the shallower cloud)
    C.HBOW_O = BOW_O; C.HBOW_F = BOW_F
    # face: atlas window y 1.00 … 1.20 (= src/game/heroine-face.js FACE_SPEC.mochi win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.0, y1=1.2, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.074, y=1.136, rx=0.027, ry=0.032)
    C.FACE_MOUTH = dict(x=0.0, y=1.062, rx=0.042, ry=0.026, half_w=0.038, cover=FUR)
    CP.paint = paint


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def asset(G):
    G['GROUPS'] = [('blouse', ('blouse', 'collarTrim')), ('skirt', ('skirt',)), ('socks', ('sock', 'bbtn')),
                   ('shoes', ('shoe', 'sole')), ('hbow', ('hbow',)), ('tank', ('tank',))]
    G['TOPS'] = ('blouse',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=FUR, blouse=ROMPER, skirt=ROMPER, sock=SOCK_C, shoe=SHOE_C, sole=SOLE_C, hbow=TEAM_GREY,
                        tbow=TEAM_GREY, bbtn=SOCK_C, tank=TANK_BODY)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8, bbtn=0.5)
    G['VIEWS'] = dict(front=0, q34=float(os.environ.get('Q34', -35)), side=-80, back=180)   # her art faces right (camera on her right side)
    G['POSE_VIEWS'] = dict(front=0, q34=-35, side=-80)
    G['GAME_INSET'] = game_inset
    G['TOON_DISPLAY'] = 'neutral'
    G['TOON_LINE_K'] = 1.5      # v3: her sheet's ink is ~2× the shared review line
    G['TOON_CREASE'] = False    # v3: silhouettes only — crease ink on the puff cusps scratched the cloud
    G['TOON_HULL'] = 0.0035     # v3: + the engine-style inverted-hull outline (3.5 mm) round the cloud and every part


apply()
