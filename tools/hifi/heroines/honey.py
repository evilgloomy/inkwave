"""Honey (Golden Retriever) — outfit A 'Varsity & Plaid', over Chloe's body / 93-bone rig (HERO=honey chloe_asset.py).

Measured off concepts/roster/r2/honey_golden_retriever/honey_golden_retriever_turnaround.png (1280×720, bg 216; front
panel centre 176.5 px, side legs centre 796.5 px; 519 px = 1.45 m → 357.9 px/m; ground row 607):
  head  crown 1.42 (+ a three-point forelock tuft to 1.445), chin 0.965; skull ±0.195 between the ears; side: forehead
        +0.22 (1.25), stop +0.21 (1.135), nose tip +0.285 (1.105), jaw back to +0.10 (0.97)
  ears  floppy feathered leaves hanging beside the skull: front x ±0.19 … ±0.33 (1.15), from 1.36 down to 1.0;
        side z −0.24 … +0.02 — modelled inside the head field (the shared upright-ear extrusion is switched off)
  face  big brown eyes (±0.10, 1.16), nose 1.08, small smile 1.03, blush (±0.16, 1.09), thin brows (±0.08, 1.25),
        cream muzzle oval (0, 1.04) 0.095 × 0.065 + cream chin / throat
  body  open forest-green varsity bomber (cream sleeves; grey rib collar, cuffs 0.565…0.60 and hem 0.535…0.57 = TEAM)
        over a cream chest ruff; red-brown tartan wrap skirt 0.71 → 0.40 (±0.215, side +0.19 / −0.17) with a hanging
        wrap flap on her left; cream crew socks 0.085…0.215; brown loafers with cream soles
  arm   long arm hanging out at the jacket side: shoulder (0.17, 0.925) → wrist (0.265, 0.56) → paw bottom 0.45
  tail  feathered plume from under the jacket hem, down to 0.375 and back to z −0.41, the grey (TEAM) tip pointing up
        at the back (0.52…0.66), a little to her left (side + 3/4 views; the back view's low tip disagrees)
  bow   grey (TEAM) ribbon on her RIGHT ear (front: x −0.18 … −0.30, 1.20 … 1.38) — the README says left; the art and
        the engine spec (earRoot 'R') agree on right
  tank  a flat grey D-pack on the jacket back (x ±0.10, y 0.69…0.84) with a TEAM window (the engine keeps its own tank)
Team colour (concept spec): ribbon, jacket rib collar / cuffs / hem, tank window, tail tip.
Her side / 3/4 views face right (camera on her right side): review renders use az −25 / −80."""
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
# base colours ≈ sheet colour + ~10 (the engine's Neutral tone map shows them as the sheet's flat colours, cf. Momo)
ORANGE = '#f9c46c'     # golden fur (sheet 242,187,94); the name ORANGE is what quickview reads as the fur colour
CREAM = '#ffecbf'      # muzzle / chin / chest ruff (sheet 254,228,179)
TEAM_GREY = '#b9ada1'  # ribbon, rib collar / cuffs / hem stripes, tank window, tail tip (sheet 178,164,151)
RIB = '#bdb4aa'; RIB_K = '#a1988d'; RIB_S = '#8c8378'   # v2 heather knit rib, its knit lines, team stripes (default)
JACKET = '#3c5a41'; JACKET_D = '#30493a'     # forest green (sheet 52,77,56)
SLEEVE = '#fbeed4'; SLEEVE_D = '#e6d6b6'     # cream sleeves (sheet 244,229,198)
TARTAN = '#7c3628'; TARTAN_D = '#5c241b'; TARTAN_C = '#e9d6bb'; TARTAN_T = '#b0806a'   # red-brown / dark / cream / tan
SOCK_C = '#fdf0d4'
SHOE_C = '#7a573a'; SHOE_D = '#5e412b'; SOLE_C = '#f0dcba'
TANK_BODY = '#7a756c'; TANK_RIM = '#5a564f'
BROW = '#8a5a2a'

C.FUR = ORANGE; C.INNER = ORANGE
C.CARD = JACKET; C.BLOUSE = CREAM; C.SKIRT = TARTAN; C.SOCK = SOCK_C; C.SHOE = SHOE_C; C.SOLE = SOLE_C

# ------------------------------------------------------------------------------------------------ head
HEAD_C = V(0.0, 1.2, 0.0)
# v2 ear: a thick hanging lock that hugs the skull (top tucked in under the crown), widest at the eye line, ending in
# soft fur clumps along the bottom and back edge (sheet front: outer edge ±0.25 @ 1.32 → ±0.33 @ 1.15 → ±0.26 @ 1.02;
# side: back edge −0.18 … −0.23, bottom 0.98 … 1.0)
EAR_PTS = [V(0.185, 1.33, -0.09), V(0.218, 1.24, -0.088), V(0.252, 1.155, -0.085), V(0.24, 1.07, -0.072), V(0.22, 1.025, -0.062)]
EAR_RS = [0.05, 0.072, 0.075, 0.056, 0.036]
EAR_K = 1.35                    # ear cross-section: width (z) / thickness (x)
EAR_C = EAR_PTS[2]              # (paint / docs)
EAR_ZC = -0.086


def _ear_axes(y):
    ys = [p[1] for p in EAR_PTS][::-1]
    return (np.interp(y, ys, [p[0] for p in EAR_PTS][::-1]), np.interp(y, ys, EAR_RS[::-1]),
            np.interp(y, ys, [p[2] for p in EAR_PTS][::-1]))


def _ear(P, s):
    """Floppy feathered ear: an elliptic-section lock (thick, not a card) plus fur clumps that scallop its bottom
    and back edge and wave its outer edge."""
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    Q = np.stack([x, y, EAR_ZC + (z - EAR_ZC) / EAR_K], -1)
    pts = [V(p[0], p[1], EAR_ZC + (p[2] - EAR_ZC) / EAR_K) for p in EAR_PTS]
    d = chain(Q, pts, EAR_RS, 0.02) * np.sqrt(EAR_K) ** 0.5
    Pm = np.stack([x, y, z], -1)
    # bottom scallops: four drooping clumps (the sheet's wavy lower edge)
    for zz, xx, yb in ((-0.122, 0.228, 0.994), (-0.09, 0.232, 0.984), (-0.056, 0.23, 0.987), (-0.024, 0.222, 0.997)):
        d = smin(d, round_cone(Pm, V(xx, yb + 0.045, zz), V(xx, yb + 0.017, zz - 0.006), 0.022, 0.017), 0.008)
    # back edge clumps (side view: feathered back edge)
    for yy, zz, r in ((1.21, -0.174, 0.022), (1.135, -0.18, 0.025), (1.075, -0.165, 0.023), (1.035, -0.135, 0.02)):
        xx = _ear_axes(yy)[0]
        d = smin(d, round_cone(Pm, V(xx, yy + 0.03, zz + 0.012), V(xx, yy - 0.012, zz - 0.004), r * 0.7, r), 0.008)
    # outer-edge waves (front view)
    for yy in (1.235, 1.165, 1.10):
        xx, rr, zz = _ear_axes(yy)
        d = smin(d, ellipsoid(Pm, (xx + rr - 0.014, yy, -0.09), (0.022, 0.032, 0.06)), 0.008)
    # lock grooves: soft vertical strands across the lower half
    d = d + 0.0018 * np.sin(z * 95 + x * 30) * sstep(1.2, 1.08, y)
    return d


def head_sdf(P):
    d = ellipsoid(P, (0.0, 1.235, 0.015), (0.195, 0.185, 0.205))            # skull: crown 1.42, forehead +0.22
    d = smin(d, ellipsoid(P, (0.0, 1.30, 0.05), (0.17, 0.12, 0.17)), 0.04)     # full domed crown (front +0.20 @ 1.35)
    d = smin(d, ellipsoid(P, (0.0, 1.24, -0.045), (0.16, 0.14, 0.15)), 0.04)   # back of the head (v2: −0.195, no mushroom)
    d = smin(d, ellipsoid(P, (0.0, 1.10, 0.035), (0.175, 0.11, 0.16)), 0.05)  # full lower face / jowls under the ears
    d = smin(d, ellipsoid(P, (0.0, 1.077, 0.19), (0.088, 0.055, 0.097)), 0.04)   # muzzle: nose tip +0.285 @ 1.10
    d = smin(d, ellipsoid(P, (0.0, 1.005, 0.11), (0.085, 0.04, 0.075)), 0.035)   # chin (0.965)
    # crown tufts + forelock: spiky points at the crown (1.40 … 1.45) and a hooked lock falling onto the forehead
    for a, b, r0, r1 in ((V(-0.012, 1.41, 0.07), V(-0.04, 1.452, 0.062), 0.02, 0.004),
                         (V(0.03, 1.405, 0.06), V(0.05, 1.44, 0.07), 0.018, 0.004),
                         (V(0.06, 1.395, 0.12), V(0.11, 1.43, 0.12), 0.016, 0.004),
                         (V(0.0, 1.415, 0.12), V(0.012, 1.37, 0.195), 0.017, 0.012),
                         (V(0.012, 1.37, 0.195), V(0.0, 1.315, 0.222), 0.012, 0.005)):
        d = smin(d, round_cone(P, a, b, r0, r1), 0.012)
    d = smin(d, round_cone(P, V(0.0, 1.39, -0.10), V(-0.02, 1.405, -0.16), 0.02, 0.004), 0.012)    # back-of-crown tuft
    for s in (1, -1):
        # temple tufts (sheet front: points at ±0.18 … 0.20, 1.37 … 1.39)
        d = smin(d, round_cone(P, V(0.12 * s, 1.355, 0.04), V(0.19 * s, 1.392, 0.03), 0.026, 0.005), 0.014)
        # cheek tufts under the ear's inner edge (sheet: little spikes at ±0.17, 1.02 … 1.06)
        for dz, dy in ((0.07, 0.0), (0.035, 0.01)):
            d = smin(d, round_cone(P, V(0.15 * s, 1.06 + dy, dz), V(0.192 * s, 1.018 + dy, dz + 0.01), 0.022, 0.004), 0.01)
        # the leaf lies against the face (sheet: no gap): a bridge mass fills skull → ear, so the head stays star-shaped
        d = smin(d, ellipsoid(P, (0.165 * s, 1.18, -0.075), (0.07, 0.16, 0.095)), 0.03)
        d = smin(d, _ear(P, s), 0.012)
    return d


def _empty(P, s=1): return np.full(P.shape[:-1], 1.0)


# ------------------------------------------------------------------------------------------------ arms
ARM_REF_R = [0.043, 0.039, 0.036, 0.033, 0.032]
ARM_PTS = [V(0.15, 0.905, -0.03), V(0.19, 0.83, -0.035), V(0.225, 0.75, -0.035), V(0.25, 0.66, -0.025), V(0.262, 0.575, -0.012)]
ARM_REF_PTS = [V(0.14, 0.88, -0.03)] + ARM_PTS[1:]
ARM_PATH = [V(0.165, 0.885, -0.032), V(0.185, 0.84, -0.034), V(0.205, 0.795, -0.035), V(0.222, 0.75, -0.035),
            V(0.237, 0.705, -0.031), V(0.25, 0.66, -0.025), V(0.258, 0.615, -0.018), V(0.264, 0.57, -0.01),
            V(0.268, 0.52, -0.004), V(0.27, 0.48, -0.002)]
ARM_REST = dict(uArm=(0.17, 0.925, -0.03), fArm=(0.235, 0.745, -0.035), hand=(0.265, 0.56, -0.01))   # = heroine-geo HONEY.armRest


def paw_ref(P, s):
    q = round_cone(P, V(0.262 * s, 0.575, -0.012), V(0.268 * s, 0.53, -0.004), 0.032, 0.035)
    q = smin(q, ellipsoid(P, (0.272 * s, 0.497, 0.0), (0.034, 0.045, 0.042)), 0.022)     # round mitten paw (bottom 0.45)
    q = smin(q, ellipsoid(P, (0.255 * s, 0.51, 0.033), (0.013, 0.017, 0.013)), 0.01)      # thumb
    return q


# ------------------------------------------------------------------------------------------------ legs (Momo v3 / Chloe v4d tube)
LEG_Y = [0.07, 0.10, 0.13, 0.16, 0.20, 0.24, 0.28, 0.32, 0.36, 0.40, 0.45, 0.50, 0.57, 0.67]
LEG_R = [0.03, 0.032, 0.036, 0.043, 0.052, 0.0575, 0.06, 0.062, 0.066, 0.07, 0.072, 0.072, 0.071, 0.07]
LEG_X = ([0.07, 0.20, 0.28, 0.34, 0.40, 0.50, 0.67], [0.105, 0.104, 0.099, 0.092, 0.083, 0.078, 0.075])   # sheet: the gap closes upward (curved inner edges)
LEG_Z = ([0.07, 0.24, 0.30, 0.40, 0.67], [0.0, 0.004, -0.018, -0.014, 0.0])
LEG_KZ = ([0.07, 0.16, 0.24, 0.30, 0.40, 0.67], [0.72, 0.78, 0.85, 0.92, 0.92, 0.88])
SOCK_OFF = 0.006; SOCK_TOP = 0.215
LEG = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}
LEG_PTS = {s_: [V(np.interp(y, *LEG_X) * s_, y, np.interp(y, *LEG_Z)) for y in (0.668, 0.501, 0.347, 0.243, 0.1)] for s_ in (1, -1)}
LEG_RS = [0.07, 0.069, 0.0625, 0.0575, 0.032]
_leg_r = None


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None:
        from scipy.interpolate import PchipInterpolator
        _leg_r = PchipInterpolator(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    bump = 0.003 * np.exp(-((y - 0.25) / 0.035) ** 2) + 0.003 * np.exp(-((y - 0.38) / 0.045) ** 2)   # calf swell, thigh
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.095, 0.06, 0.078))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    y = P[..., 1]
    off = SOCK_OFF + 0.004 * sstep(SOCK_TOP - 0.016, SOCK_TOP - 0.006, y)          # rolled crew top
    off = off + 0.0015 * np.sin(y * 260) * sstep(0.13, 0.17, y) * sstep(SOCK_TOP - 0.01, SOCK_TOP - 0.03, y)   # slouch
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - off
    return smax(d, np.maximum(y - SOCK_TOP, 0.075 - y), 0.002)


# ------------------------------------------------------------------------------------------------ tail
# v2: a full plume that sweeps out to her left, down and up to the tip (sheet side: tip z −0.42 @ 0.67, underside 0.42;
# 3/4: the plume shows right of the skirt up to the tip), round in section (volume from every angle), with pointed
# feather locks along the outer edge of the curl and a flame tip
TAIL = [V(0.0, 0.55, -0.12), V(0.08, 0.48, -0.20), V(0.18, 0.45, -0.30), V(0.215, 0.51, -0.37), V(0.165, 0.60, -0.372), V(0.12, 0.655, -0.33)]
TAIL_R = [0.04, 0.062, 0.08, 0.08, 0.07, 0.05]
TAIL_TIP = V(0.106, 0.69, -0.318)              # flame tip (the cage path runs on to it)
TAIL_REST = TAIL + [V(0.11, 0.678, -0.323)]     # = heroine-geo HONEY.tail (rig tail bones)
# the plume curls round this point (a J: down and out to her left, up and back in to the tip); feather side = away from it
TAIL_CC = V(0.13, 0.56, -0.29)
_te1 = nrm(TAIL[1] - TAIL_CC); _tn = nrm(np.cross(TAIL[1] - TAIL_CC, TAIL[3] - TAIL_CC)); _te2 = np.cross(_tn, _te1)


def _tail_polar(P):
    """(in-plane distance from the curl centre, angle round it: 0 at TAIL[1], growing toward the tip)."""
    Q = P - TAIL_CC
    a, b = Q @ _te1, Q @ _te2
    phi = np.arctan2(b, a); phi = np.where(phi < -1.2, phi + TAU, phi)
    return np.hypot(a, b), phi


TAIL_PHI = [float(_tail_polar(t)[1]) for t in TAIL + [TAIL_TIP]]


def tail_sdf(P):
    d = chain(P, TAIL, TAIL_R, 0.03)
    d = smin(d, round_cone(P, TAIL[5], TAIL_TIP, 0.05, 0.008), 0.02)                          # flame tip
    d = smin(d, round_cone(P, V(0.19, 0.585, -0.33), V(0.175, 0.635, -0.305), 0.028, 0.005), 0.015)   # inner lock (sheet side)
    rad, phi = _tail_polar(P)
    f = (phi / TAU * 26) % 1.0
    tooth = 1 - np.abs(2 * f - 1)
    w = sstep(0.14, 0.18, rad) * sstep(TAIL_PHI[1] + 0.25, TAIL_PHI[2], phi)
    return d - 0.015 * tooth ** 1.6 * w


# ------------------------------------------------------------------------------------------------ jacket (open bomber)
# rows (y, half-width x, front z, back z): sloped shoulders from the collar into the sleeve caps, a round body that
# eases out to the rib hem (front ±0.19, side +0.135 / −0.15)
JK_ROWS = [(0.535, 0.178, 0.122, -0.138), (0.548, 0.183, 0.127, -0.142), (0.566, 0.184, 0.128, -0.143),
           (0.58, 0.192, 0.136, -0.151),    # v2: the body puffs out over the rib hem (a step at 0.575)
           (0.62, 0.188, 0.140, -0.153), (0.68, 0.183, 0.144, -0.153), (0.74, 0.179, 0.146, -0.150),
           (0.80, 0.176, 0.144, -0.144), (0.85, 0.171, 0.138, -0.136), (0.885, 0.163, 0.130, -0.128),
           (0.91, 0.150, 0.122, -0.120), (0.935, 0.130, 0.111, -0.110), (0.955, 0.110, 0.098, -0.099),
           (0.97, 0.090, 0.085, -0.088), (0.98, 0.076, 0.075, -0.078), (0.99, 0.066, 0.066, -0.07)]   # rounder side-on
_JY = np.array([r[0] for r in JK_ROWS])
JK_K = 2.2
HEM_RIB = (0.535, 0.573); CUFF_RIB = 0.036; COLLAR_RIB = 0.958


def jk_axes(y): return [np.interp(y, _JY, [r[k] for r in JK_ROWS]) for k in (1, 2, 3)]


def jacket_sdf(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax, zf, zb = jk_axes(y)
    zc = (zf + zb) / 2; az = (zf - zb) / 2
    r = (np.abs(x / ax) ** JK_K + np.abs((z - zc) / az) ** JK_K) ** (1 / JK_K)
    return np.maximum((r - 1) * np.minimum(ax, az), np.maximum(_JY[0] - y, y - _JY[-1]))


def gap_half(y):
    """Half-angle of the open front (rad): a V from the collar (narrow) opening to the hem (the sheet's open bomber)."""
    return np.interp(y, [0.535, 0.70, 0.85, 0.95, 0.99], [0.62, 0.58, 0.42, 0.40, 0.55])


def jacket(nu=56, nrow=26):
    from scipy.interpolate import PchipInterpolator
    T = np.array(JK_ROWS); f = PchipInterpolator(T[:, 0], T[:, 1:], axis=0)
    ys = T[0, 0] + (T[-1, 0] - T[0, 0]) * (1 - np.cos(np.linspace(0, np.pi, nrow))) / 2
    rows = []
    for y in ys:
        ax, zf, zb = f(y); zc = (zf + zb) / 2; az = (zf - zb) / 2
        g = float(gap_half(y))
        th = np.linspace(g, TAU - g, nu)                       # open at the front (θ = 0)
        c, s_ = np.cos(th), np.sin(th)
        ex = np.sign(s_) * np.abs(s_) ** (2 / JK_K); ez = np.sign(c) * np.abs(c) ** (2 / JK_K)
        lift = 0.012 * (1 - np.abs(ex)) ** 2 * np.clip((0.62 - y) / 0.085, 0, 1)   # front corners round up (no box corner)
        rows.append(np.stack([ex * ax, y + lift, zc + ez * az], -1))
    return CC.piece('cardigan', np.array(rows), close_u=False, thick=0.004, mat='cardigan')


def chest(nu=28, nrow=12):
    """Cream chest ruff under the open jacket (sheet: fluffy cream chest + front, down to the skirt waist at 0.70)."""
    th = np.linspace(0, TAU, nu, endpoint=False)
    ys = np.linspace(0.68, 0.985, nrow)
    rows = []
    for y in ys:
        ax, zf, zb = jk_axes(y)
        zc = (zf + zb) / 2; az = (zf - zb) / 2
        ruff = 0.022 * sstep(0.80, 0.90, y) * sstep(0.99, 0.95, y)        # fluffy bulge at the V (side +0.15 … +0.17)
        c, s_ = np.cos(th), np.sin(th)
        k = JK_K; ex = np.sign(s_) * np.abs(s_) ** (2 / k); ez = np.sign(c) * np.abs(c) ** (2 / k)
        R = np.stack([ex * (ax - 0.012), np.full(nu, y), zc + ez * (az - 0.012) + np.clip(c, 0, 1) ** 4 * ruff], -1)
        rows.append(R)
    return CC.piece('blouse', np.array(rows), close_u=True, thick=0.003, mat='blouse')


def _jk_point(y, th, inset=0.0):
    """Point on the jacket's super-ellipse at height y, angle th (0 = front), and its outward xz normal."""
    ax, zf, zb = jk_axes(y); zc = (zf + zb) / 2; az = (zf - zb) / 2
    ax, az = ax - inset, az - inset
    c, s_ = np.cos(th), np.sin(th)
    ex = np.sign(s_) * np.abs(s_) ** (2 / JK_K); ez = np.sign(c) * np.abs(c) ** (2 / JK_K)
    p = np.stack([ex * ax, np.broadcast_to(y, np.shape(th)), zc + ez * az], -1)
    n = np.stack([ex / ax, np.zeros(np.shape(th)), ez / az], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return p, n, az


RIB_W = 0.03            # lapel rib width (sheet: ~3 cm grey band down each front edge to 0.86)
RIB_LAPEL_Y = (0.855, 0.985)


def rib_collar(nu=26):
    """v2 knit rib collar: a stand-up band round the back of the neck plus a raised rib strip down each lapel edge
    (sheet: grey heather rib on the V)."""
    out = []
    g = float(gap_half(0.975))
    ys = np.linspace(0.952, 1.004, 7); th = np.linspace(g - 0.03, TAU - g + 0.03, nu)
    rows = []
    for k, y in enumerate(ys):
        t = k / (len(ys) - 1)
        p, n, _ = _jk_point(min(y, 0.99), th)
        sh = 1 - 1.6 * max(y - 0.99, 0)                  # hugs the neck above the jacket top
        p = p * V(sh, 1, 1); p[..., 1] = y
        rows.append(p + n * (0.003 + 0.006 * np.sin(np.pi * t)))
    out.append(CC.piece('ribneck', np.array(rows), thick=0.003, mat='cbtn'))
    for s_ in (1, -1):
        rows = []
        for y in np.linspace(*RIB_LAPEL_Y, 12):
            gy = float(gap_half(y)); _, _, az = _jk_point(y, 0.0)
            w = RIB_W * np.sqrt(sstep(RIB_LAPEL_Y[0] - 0.002, RIB_LAPEL_Y[0] + 0.02, y)) + 0.004
            t = np.linspace(0, 1, 5)
            th_ = s_ * (gy - 0.012 + t * w / az)
            p, n, _ = _jk_point(y, th_)
            rows.append(p + n * (0.003 + 0.006 * np.sin(np.pi * t)[:, None]))
        out.append(CC.piece('riblapel' + ('L' if s_ > 0 else 'R'), np.array(rows), thick=0.003, mat='cbtn'))
    return out


def _ruff(y): return 0.022 * sstep(0.80, 0.90, y) * sstep(0.99, 0.95, y)


def chest_tuft(nu=16, nv=7):
    """v2 cream fur tuft at the V-neck: five pointed locks over the chest ruff, the middle one lowest (sheet: tips
    0.80 … 0.84 over x ±0.06, standing ~1.2 cm proud; side: a jagged front at z +0.15)."""
    us = np.linspace(-1, 1, nu)
    fl = (us + 1) / 2 * 5; f = fl % 1.0; f[-1] = 1.0
    tooth = 1 - np.abs(2 * f - 1)
    yb = 0.812 + 0.06 * np.abs(us) ** 1.3 - 0.024 * tooth
    rows = []
    for v in np.linspace(0, 1, nv):
        y = 0.975 + (yb - 0.975) * v
        th = us * 0.30
        P = []
        for k in range(nu):
            pk, nk, _ = _jk_point(y[k], th[k], inset=0.012)
            pk = pk + V(0, 0, 1) * (np.cos(th[k]) ** 4 * _ruff(y[k]))
            off = 0.003 + 0.012 * (1 - v) ** 0.8 * (0.55 + 0.45 * np.sin(np.pi * f[k])) * sstep(0.99, 0.955, y[k])
            P.append(pk + nk * off + V(0, 0, 0.004 * v))
        rows.append(P)
    return CC.piece('tuft', np.array(rows), thick=0.003, mat='blouse')


SLEEVE_R = [0.05, 0.057, 0.058, 0.051]          # puffy cream sleeve
SLEEVE_END = 0.565                              # cuff bottom (the rib cuff 0.565 … 0.60 is narrower)


def sleeve(s, nu=24):
    A = [C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.35] + list(C.ARM[s])
    path = CC.resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -SLEEVE_END)
    L = seg[min(iend, len(seg) - 1)]
    stations = list(np.linspace(0, L - 0.04, 17)) + [L - 0.036, L - 0.028, L - 0.016, L - 0.006, L]
    rows = []
    for st in stations:
        c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
        i = min(np.searchsorted(seg, st), len(path) - 1)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a, b = CC.frame_from(tg, (0, 0, 1.0))
        if s < 0: a = -a
        t = min(st / max(L - 0.04, 1e-6), 1.0)
        r = np.interp(t, [0, 0.35, 0.75, 1.0], SLEEVE_R)
        r = r - (r - 0.04) * sstep(L - 0.042, L - 0.034, st)       # rib cuff: a step in to 4 cm
        th = np.linspace(0, TAU, nu, endpoint=False)
        D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
        rows.append(c + D * r)
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.004, mat='cardigan')


# ------------------------------------------------------------------------------------------------ tartan wrap skirt
SK_TOP, SK_HEM = 0.71, 0.40
SK_N = 14


def skirt_R(y, th):
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.135 + (0.214 - 0.135) * (0.8 * (1 - (1 - t) ** 2.0) + 0.2 * t ** 2)
    R = R * (1 - 0.035 * sstep(0.43, SK_HEM - 0.004, y))       # hem corners roll in
    f = (th / TAU * SK_N + 0.5) % 1.0
    u = np.clip(1 - np.abs(f - 0.5) / 0.08, 0, 1)
    pf = ((f + 0.5) % 1.0 - 0.5)
    R = R * (1 + 0.006 * np.cos(np.clip(pf / 0.42, -1, 1) * np.pi / 2)) - (0.002 + 0.008 * t) * u * u * sstep(0.0, 0.3, t)
    kz = 0.86; zc = 0.008
    return R, kz, zc, t


def skirt():
    us = np.array([(k + f) / SK_N for k in range(SK_N) for f in CC.PLEAT_F])
    ys = [0.71, 0.695, 0.675, 0.65, 0.62, 0.59, 0.56, 0.53, 0.50, 0.475, 0.455, 0.438, 0.424, 0.413, 0.405, 0.40]
    th = (us * SK_N - 0.5) * TAU / SK_N
    rows = []
    for y in ys:
        tt = np.clip((0.62 - y) / (0.62 - SK_HEM), 0, 1)
        yy = y + 0.02 * np.sin(th) ** 2 * tt ** 2                  # U hem: the sides lift 2 cm
        R, kz, zc, _ = skirt_R(yy, th)
        rows.append(np.stack([np.sin(th) * R, yy, zc + np.cos(th) * R * kz], -1))
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.0045, mat='skirt')


def wrap_flap():
    """The wrap's hanging end on her left front (sheet: x 0.09 … 0.15, 0.62 → a point at 0.34)."""
    outer = lambda P: _skirt_field(P) - 0.004
    ys = np.linspace(0.62, 0.35, 14)
    G = []
    for y in ys:
        w = 0.03 * (1 - sstep(0.40, 0.35, y) * 0.95)
        row = []
        for dx in (-w, 0.0, w):
            q = V(0.12 + dx + (0.62 - y) * 0.04, y, 0.3)
            row.append(C.project_to(outer, q, 0.0))
        G.append(row)
    G = np.array(G).transpose(1, 0, 2)
    return CC.piece('skirtflap', G, thick=0.003, mat='skirt')


def _skirt_field(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    th = np.arctan2(x, (z - 0.008) / 0.86)
    R, kz, zc, _ = skirt_R(np.maximum(y, 0.40), th)
    r = np.hypot(x, (z - zc) / kz)
    return r - R


# ------------------------------------------------------------------------------------------------ socks / shoes
def sock(s, nu=24):
    pts = C.LEG[s]
    ys = [SOCK_TOP, SOCK_TOP - 0.003, SOCK_TOP - 0.008, SOCK_TOP - 0.014, 0.195, 0.185, 0.175, 0.165, 0.155, 0.145,
          0.135, 0.125, 0.115, 0.105, 0.097, 0.09, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.12))
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


SHOE_SCALE = V(1.28, 1.05, 1.24)     # chunky loafers (sheet: front x 0.02 … 0.22, side z −0.13 … +0.20)


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.014 * s, 0, 0.012)
            out.append(pc)
    return out


# ------------------------------------------------------------------------------------------------ ribbon / tank
def _surface(f, o, d):
    from chloe_model import raycast
    d = nrm(d); return raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


_bn = nrm(V(-0.8, 0.15, 0.58))
_up = V(0.0, 1.0, 0.0)
_w0 = nrm(np.cross(_up, _bn))
_a = math.radians(-12)
_bw = nrm(_w0 * math.cos(_a) + np.cross(_bn, _w0) * math.sin(_a))
HBOW_F = (_bw, np.cross(_bn, _bw), _bn)
HBOW_O = None
HBOW_SCALE = 1.15

TANK_C = V(0.0, 0.765, -0.152)


def tank(nu=20, nv=12):
    """Flat grey D-pack on the jacket back (sheet back view: x ±0.10, 0.69 … 0.84, arched top), ~3 cm deep."""
    rows = []
    for j in range(nv + 1):
        v = j / nv
        y = 0.69 + 0.15 * v
        hw = 0.10 * np.sqrt(max(1 - max(v - 0.45, 0) ** 2 / 0.55 ** 2, 0.02))      # arched top
        th = np.linspace(0, TAU, nu, endpoint=False)
        x = np.sin(th) * hw
        depth = 0.016 * (1 - 0.2 * v)
        zb = jk_axes(y)[2] - 0.002
        z = zb - depth * (0.5 + 0.5 * np.cos(th)) * 0 - depth * 0.5 + np.cos(th) * depth * 0.5 * -1
        rows.append(np.stack([x, np.full(nu, y), z], -1))
    pc = CC.piece('tank', np.array(rows), close_u=True, mat='tank')
    return pc


def all_pieces():
    P = [jacket(), sleeve(1), sleeve(-1), chest(), chest_tuft(), skirt(), wrap_flap(), sock(1), sock(-1)] + shoes() + rib_collar()
    P += CC.bow('hbow', C.HBOW_O, C.HBOW_F, HBOW_SCALE) + [tank()]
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

    # ---- body: golden fur; cream muzzle oval + chin + throat; brows; ear inner-edge line
    b = is_('body'); put(b, ORANGE)
    head = b & ((reg == RG.index('head')) | (reg == RG.index('neck')) | (reg == RG.index('torso')))
    muz = 1 - np.hypot(x / 0.098, (y - 1.045) / 0.07)
    muz = np.maximum(muz, 1 - np.hypot(x / 0.085, (y - 0.99) / 0.05))
    put(head & (z > 0.05) & (y > 0.94), CREAM, soft(muz * 0.02, 0.0015))
    throat = (y < 0.99) & (z > 0.02) & (ax_ < 0.09)
    put(head & throat, CREAM)
    for s in (1, -1):        # thin arched brows (±0.08, 1.25)
        u = (x - 0.08 * s) / 0.03
        arc = 1.25 + 0.008 * (1 - u ** 2)
        line = np.where(np.abs(u) < 1, 0.0024 - np.abs(y - arc), -1.0)     # (outside the arc: not painted)
        put(head & (z > 0.1), BROW, soft(line, 0.0008))
    for s in (1, -1):        # ear leaf: a darker fold line along its front edge, slightly deeper gold
        e = _ear(Pk, s)
        on = b & (e < 0.004) & (head_sdf(Pk) > -0.004)
        put(on, '#f2b85e', 0.5)
    # ---- tail (v2): cream outer edge of the curl (the feathered underside), lighter toward the tip, fur strokes,
    # small TEAM tip
    tl = b & (reg == RG.index('tail'))
    rad, phi = _tail_polar(Pk)
    put(tl, CREAM, soft((rad - 0.168) * 0.02, 0.0025) * sstep(TAIL_PHI[1], TAIL_PHI[2], phi))
    put(tl, CREAM, soft((phi - (TAIL_PHI[5] - 0.25)) * 0.02, 0.004))
    put(tl, '#fff6dd', soft((phi - TAIL_PHI[5]) * 0.02, 0.004) * 0.8)
    stroke = (np.abs(((rad / 0.016) % 1.0) - 0.5) < 0.06) & (phi > TAIL_PHI[1])
    put(tl & stroke, '#e2a957', 0.55 * (rad < 0.168)); put(tl & stroke, '#ead3a2', 0.6 * (rad >= 0.168))
    tipm = tl & (y > 0.676)
    put(tipm, TEAM_GREY, soft((y - 0.676) * 0.05, 0.002)); team[tipm & (y > 0.68)] = 1.0
    # ---- jacket: green body, cream sleeves, TEAM rib collar / cuffs / hem (stripes)
    jk = is_('cardigan')
    off = jacket_sdf(Pk)
    slv = jk & (off > 0.006) & (ax_ > 0.12) & (y < 0.93)
    put(jk, JACKET)
    put(slv, SLEEVE)
    put(slv, SLEEVE_D, CP._line(y - 0.73, 0.0008) * 0.6)
    def knit(m, along, period=0.0055):
        """heather knit rib: fine ridges across the band (`along` runs the band's length, metres)."""
        put(m, RIB_K, (np.abs((along / period) % 1.0 - 0.5) < 0.16) * 0.45)
    def stripes(m, a):
        """two TEAM stripes along the band (a: 0 … 1 across it)."""
        st = m & ((np.abs(a - 0.36) < 0.09) | (np.abs(a - 0.64) < 0.09))
        put(st, RIB_S); team[st] = 1.0
    arc_body = np.arctan2(x, z + 0.005) * 0.16
    def rib(m, y0, y1, along):
        a = soft(np.minimum(y - y0, y1 - y), 0.0008) * m
        put(m, RIB, a); knit(m & (a > 0.5), along)
        stripes(m & (y > y0) & (y < y1), (y - y0) / (y1 - y0))
    rib(jk & ~slv, HEM_RIB[0] - 0.01, HEM_RIB[1], arc_body)
    rib(jk & ~slv, COLLAR_RIB, 1.01, arc_body)
    sx = np.sign(x)
    arc_cuff = np.arctan2(z + 0.008, x - 0.268 * sx) * 0.04
    rib(slv, SLEEVE_END - 0.01, SLEEVE_END + CUFF_RIB, arc_cuff)
    # v2 raised rib collar (stand-up neck band + lapel strips)
    rb = is_('cbtn'); put(rb, RIB)
    nk = rb & (y > 0.952 + 0.004) & (np.abs(np.arctan2(x, z)) > 0.5)
    lap = rb & ~nk
    knit(nk, arc_body); stripes(nk, (y - 0.952) / 0.052)
    gy = gap_half(y); _ax, _zf, _zb = jk_axes(np.clip(y, 0.535, 0.99)); _az = (_zf - _zb) / 2
    across = ((np.abs(np.arctan2(x / _ax, (z - (_zf + _zb) / 2) / _az)) - (gy - 0.012)) * _az) / (RIB_W + 0.004)
    knit(lap, y); stripes(lap, np.clip(across, 0, 1))
    shade[rb & inner] = 1.0
    # open-front edge piping
    put(jk & ~slv, JACKET_D, CP._line(np.abs(np.arctan2(x, z + 0.005)) - (gap_half(y) + 0.03), 0.004) * 0.7)
    shade[jk & inner] = 1.0
    # ---- chest ruff (cream fur)
    put(is_('blouse'), CREAM)
    tf = is_('blouse') & (y < 0.975) & (z > 0.10) & (ax_ < 0.06)       # v2 tuft: soft fur strokes
    put(tf, '#efd5a0', (np.abs(((x + 0.3 * (0.975 - y)) / 0.011) % 1.0 - 0.5) < 0.07) * 0.6 * sstep(0.95, 0.90, y))
    # ---- tartan skirt: red-brown, cream + dark bands per pleat panel and height, tan crossing lines
    sk = is_('skirt'); put(sk, TARTAN)
    th = np.arctan2(x, (z - 0.008) / 0.86)
    fx = (th / TAU * SK_N * 0.5) % 1.0; fy = ((y - 0.40) / 0.075) % 1.0
    dark = (np.abs(fx - 0.5) < 0.18) | (np.abs(fy - 0.5) < 0.16)
    put(sk & dark, TARTAN_D, 0.75)
    cream = (np.abs(fx - 0.08) < 0.035) | (np.abs(fy - 0.08) < 0.03)
    put(sk & cream, TARTAN_C)
    tan = (np.abs(fx - 0.78) < 0.015) | (np.abs(fy - 0.78) < 0.013)
    put(sk & tan, TARTAN_T)
    shade[sk & inner] = 1.0
    # ---- socks: cream, rolled top line; shoes: brown loafer with a darker saddle band; cream soles
    so = is_('sock'); put(so, SOCK_C); put(so, '#e6d9bf', CP._line(y - (SOCK_TOP - 0.012), 0.0008))
    shade[so & inner] = 1.0
    sh = is_('shoe'); put(sh, SHOE_C)
    put(sh & (y > 0.045) & (y < 0.06), SHOE_D, 0.8)
    put(sh & inner, '#3a2a1c')
    put(is_('sole'), SOLE_C)
    # ---- ribbon (TEAM), tank (grey D-pack, TEAM window)
    hb = is_('hbow'); put(hb, TEAM_GREY); team[hb] = 1.0
    tk = is_('tank'); put(tk, TANK_BODY)
    win = tk & (ax_ < 0.065) & (np.abs(y - 0.76) < 0.04)
    put(win, TEAM_GREY); team[win] = 1.0
    put(tk, TANK_RIM, CP._line(np.maximum(ax_ - 0.065, np.abs(y - 0.76) - 0.04), 0.002) * 0.8)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global HBOW_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    # floppy ears live in the head field: no upright ear extrusion, empty ear fields
    C.ear_sdf_side = _empty; CM.ear_solid = _empty
    CM.add_ear = lambda B, s, n_rings=6: 0
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}
    CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL + [TAIL_TIP]; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf     # cage path runs on into the flame tip
    CM.TAIL_LEAD = [V(0.0, 0.62, -0.08), V(0.0, 0.585, -0.10)]
    C.HBOW_F = HBOW_F
    hs = lambda P: head_sdf(P)
    o = _surface(hs, V(-0.05, 1.28, 0.0), V(-1.0, 0.0, 0.5))
    HBOW_O = o + _bn * 0.02
    C.HBOW_O = HBOW_O
    # face: atlas window y 1.005 … 1.205 (= src/game/heroine-face.js FACE_SPEC.honey win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.005, y1=1.205, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.10, y=1.158, rx=0.038, ry=0.046)
    C.FACE_MOUTH = dict(x=0.0, y=1.03, rx=0.055, ry=0.03, half_w=0.05, cover=CREAM)
    CP.paint = paint


def game_inset(P, N, keys):
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def asset(G):
    G['GROUPS'] = [('cardigan', ('cardigan', 'sleeve', 'rib')), ('blouse', ('blouse', 'tuft')), ('skirt', ('skirt',)), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'sole')), ('hbow', ('hbow',)), ('tank', ('tank',))]
    G['TOPS'] = ('cardigan',)
    G['SKIRT_W'] = (SK_TOP, SK_HEM)
    G['MAT_COL'].update(body=ORANGE, cardigan=JACKET, blouse=CREAM, skirt=TARTAN, sock=SOCK_C, shoe=SHOE_C, sole=SOLE_C,
                        hbow=TEAM_GREY, tank=TANK_BODY, cbtn=RIB)
    G['DENSITY_PART'].update(cardigan=1.0, blouse=0.6, hbow=0.9)
    G['VIEWS'] = dict(front=0, q34=20, side=-80, back=180)      # v2: her sheet's 3/4 turns the other way (sweep ±15…45: +20 body 0.84 vs −20 0.72)
    G['POSE_VIEWS'] = dict(front=0, q34=-35, side=-80)
    G['GAME_INSET'] = game_inset
    G['TOON_DISPLAY'] = 'neutral'


apply()
