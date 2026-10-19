"""v4b / v4c soft shapes for the authored Chloe asset (tools/hifi/chloe_asset.py).

Mary J: "her body is too squared off". The v3 fields in chloe.py were tuned as SDF *renders* (boxy torso, straight
tube sleeves, polygonal skirt panels, straight legs); the authored cages are ray-cast onto them, so they inherit that.
This module re-shapes those fields toward the round-2 sheet's soft, rounded drawing and patches them into `chloe`
on import (the asset pipeline only — tools/hifi/build.py, the v3 SDF build, never imports this):
  torso      round cross-section (large corner radius), sloped + rounded shoulders, a soft waist
  cardigan   drapes looser toward the hem, softly bowed sides
  sleeves    puffy through the upper / fore arm, tapering into the cuff
  skirt      a smooth bell, round panels, folds with rounded lips and a crisp V crease
  legs       thigh and calf curves, slim knee and ankle (socks follow the calf)
  shoes      round-toed Mary Janes (round toe in plan, domed vamp)
v4c (Mary J: "still too boxy"): egg / pear torso of ellipsoids, blousy cardigan flare, balloon
sleeves, convex bell skirt, plump thighs, chunky round shoes.
Widths at the sheet's measured stations (chest 0.236, hem, knee, sock) are kept.
"""
import numpy as np
import chloe as C
from sdf import ellipsoid, round_cone, box, smin, smax, sstep, chain

V = lambda *a: np.array(a, float)


def torso_core(P, neck=True):
    """v4c: an egg / pear chibi torso, no flat planes. Smooth union of a round belly (widest and deepest at y ≈ 0.75,
    pushed slightly forward) and a smaller, rounder chest; every cross-section is an ellipse (v4b: a rounded box,
    ~16 cm of straight vertical side and a flat front). Chest half-width 0.102 (the sheet's 0.236 cardigan chest) kept."""
    x, y = P[..., 0], P[..., 1]
    d = ellipsoid(P, (0, 0.748, 0.006), (0.112, 0.13, 0.098))                          # round belly / pear base
    d = smin(d, ellipsoid(P, (0, 0.878, -0.004), (0.1, 0.088, 0.088)), 0.05)           # rounder, smaller chest
    # soft shoulders falling into the arms: a sloped cap with a wide round blend (no shoulder corner)
    d = smax(d, (y - 0.972) + 0.5 * np.maximum(np.abs(x) - 0.02, 0), 0.06)
    if neck:
        d = smin(d, round_cone(P, (0, 0.92, -0.01), (0, 1.03, 0.0), 0.045, 0.042), 0.025)
    return d


def card_core(P):
    """2 cm over the torso, then a soft blousy flare toward the hem (+2.2 cm), the sides bowed at y ≈ 0.74."""
    y = P[..., 1]
    bow = np.exp(-((y - 0.74) / 0.07) ** 2)
    return torso_core(P, neck=False) - 0.018 - 0.022 * sstep(0.86, 0.66, y) - 0.006 * bow


# v4c balloon sleeves: slim at the shoulder (it slopes straight into the arm, no shoulder-pad corner), fullest over
# the forearm, gathered into the cuff
SLEEVE_R = [0.036, 0.048, 0.059, 0.062, 0.047]


LEG_PTS = {}
for _s in (1, -1):
    a, b, c = C.LEG[_s]
    LEG_PTS[_s] = [a, a + (b - a) * 0.52, b, b + (c - b) * 0.42, c]
LEG_RS = [0.055, 0.056, 0.045, 0.048, 0.035]     # hip, full thigh, soft knee, calf, ankle (v4c: chibi-plump)


def leg_chain_sdf(P, s=None):
    """v4c legs (capsule chain: radii interpolate linearly → straight cone sides). Kept for reference / A-B checks."""
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.075))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, chain(P, LEG_PTS[k], LEG_RS, 0.03), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


# v4d legs (Momo v3's smooth tube, fitted to Chloe's sheet): a monotone-spline radius r(y) (front half-width), a curved
# axis and an elliptical section (depth / width = LEG_KZ). Sheet front (socks incl.): half-width 0.045 @ 0.16 → 0.0525
# calf @ 0.24 → 0.056 @ 0.32 → 0.0595 @ 0.40 → 0.066 @ 0.44, the leg gap closing upward (inner edge 0.041 → 0.007);
# side: the socked calves slim (one leg 0.06 deep @ 0.16, 0.08 @ 0.24), the thighs round
LEG_Y = [0.07, 0.10, 0.13, 0.16, 0.20, 0.24, 0.27, 0.30, 0.33, 0.37, 0.41, 0.45, 0.50, 0.57, 0.67]
LEG_R = [0.033, 0.034, 0.0365, 0.0395, 0.0425, 0.0465, 0.0485, 0.050, 0.0545, 0.0575, 0.0605, 0.066, 0.070, 0.071, 0.070]
LEG_X = ([0.07, 0.20, 0.32, 0.40, 0.44, 0.52, 0.60, 0.67], [0.086, 0.0855, 0.081, 0.076, 0.0735, 0.071, 0.07, 0.07])
LEG_Z = ([0.07, 0.16, 0.24, 0.32, 0.45, 0.67], [0.004, 0.004, 0.006, 0.0, 0.0, 0.0])
LEG_KZ = ([0.07, 0.12, 0.17, 0.21, 0.25, 0.30, 0.36, 0.44, 0.67], [0.66, 0.66, 0.70, 0.78, 0.78, 0.84, 0.87, 0.88, 0.88])
SOCK_OFF, CUFF_OFF, SOCK_TOP, CUFF_Y = 0.005, 0.0075, 0.281, 0.258
_leg_r = None


def leg_axis(y, s):
    return V(np.interp(y, *LEG_X) * s, y, np.interp(y, *LEG_Z))


def leg_tube(P, s):
    global _leg_r
    if _leg_r is None:
        from scipy.interpolate import PchipInterpolator
        _leg_r = PchipInterpolator(LEG_Y, LEG_R, extrapolate=True)
    y = np.clip(P[..., 1], LEG_Y[0], LEG_Y[-1])
    kz = np.interp(y, *LEG_KZ)
    dx = P[..., 0] - s * np.interp(y, *LEG_X); dz = (P[..., 2] - np.interp(y, *LEG_Z)) / kz
    rad = np.hypot(dx, dz)
    # Momo v3 lesson: 2–2.5 mm calf swell and thigh fullness so the edges curve (not ruler-straight tube sides),
    # weighted to the outer side (the sheet's inner edge already curves with the closing leg gap)
    out = 0.4 + 0.6 * np.clip(s * dx / np.maximum(rad, 1e-6), 0, 1)
    bump = 0.002 * np.exp(-((y - 0.20) / 0.03) ** 2) + 0.0025 * np.exp(-((y - 0.38) / 0.045) ** 2)
    return (rad - _leg_r(y) - bump * out) * np.sqrt(kz)


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.075))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, smax(leg_tube(P, k), P[..., 1] - 0.70, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    """Knee socks: the leg tube + 5 mm, the top band (0.258 … 0.281) a little proud (7.5 mm) like the sheet's cuff."""
    off = SOCK_OFF + (CUFF_OFF - SOCK_OFF) * sstep(CUFF_Y - 0.006, CUFF_Y, P[..., 1])
    d = np.minimum(leg_tube(P, 1), leg_tube(P, -1)) - off
    return smax(d, np.maximum(P[..., 1] - SOCK_TOP, 0.075 - P[..., 1]), 0.002)


def skirt_R(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    zc = z / 0.95
    r = np.hypot(x, zc)
    th = np.arctan2(x, zc)
    t = np.clip((0.735 - y) / (0.735 - 0.468), 0, 1)
    N = 14
    f = (th / (2 * np.pi) * N + 0.5) % 1.0
    # fold: u = 0 at the fold's edges (f 0.43 / 0.57) → 1 at its bottom; u² = a rounded lip, a crisp V at the bottom
    u = np.clip(1 - np.abs(f - 0.5) / 0.07, 0, 1)
    fold = u * u
    tf = np.clip((C.HEM_Y + 0.004 - y) / (C.HEM_Y + 0.004 - 0.468), 0, 1)
    # bell: flares quickly out of the cardigan hem, then falls nearly straight to the hem with a last soft kick
    # v4c: a convex, rounded bell (fast flare under the hem, then a full rounded fall + soft kick; v4b read as a trapezoid)
    R = 0.122 + (0.190 - 0.122) * (0.9 * (1 - (1 - tf) ** 2.6) + 0.1 * tf ** 3)
    # round panels: each a gentle outward arc between its folds (v3: flat polygon facets)
    pf = ((f + 0.5) % 1.0 - 0.5)                         # −0.5 … 0.5 across a panel, 0 at its middle
    R = R * (1 + 0.006 * np.cos(np.clip(pf / 0.43, -1, 1) * np.pi / 2))
    R = R - (0.002 + 0.009 * t) * fold
    return r, R, t, th


HEM_DIP = 0.006
HEM_LIFT = 0.033


def hem_D(th):
    """v4d U hem (Momo v3 lesson): a small drop at the front / back centres and a 3.3 cm sin² lift toward the sides
    (sheet: hem 0.464 at the centre, ~0.50 at x ±0.17), so the hem corners round up instead of a flat box bottom."""
    return HEM_DIP * np.abs(np.cos(th)) ** 1.5 - HEM_LIFT * np.sin(th) ** 2


def skirt_dip(th, y0):
    """How far a skirt row at level y0 drops at angle θ (0 at the front; negative = lifted); fades to 0 under the
    cardigan."""
    return hem_D(th) * np.clip((C.HEM_Y - y0) / (C.HEM_Y - 0.468), 0, 1)


def skirt_level(x, y, z):
    """Inverse of skirt_dip: the row level y0 of a skirt point (paint: the team stripe follows the curved rows)."""
    D = hem_D(np.arctan2(x, z / 0.95)); L = C.HEM_Y - 0.468
    y0 = (y + D * C.HEM_Y / L) / (1 + D / L)
    return np.where(y0 < C.HEM_Y, y0, y)


def shoe_body(P, s):
    """v4c chunky round Mary Jane: a big round toe, a domed vamp and a round heel (plan and side both ellipses)."""
    cx = 0.086 * s
    d = ellipsoid(P, (cx, 0.05, 0.086), (0.059, 0.052, 0.076))         # big round toe
    d = smin(d, ellipsoid(P, (cx, 0.062, 0.035), (0.055, 0.058, 0.062)), 0.03)  # domed vamp
    d = smin(d, ellipsoid(P, (cx, 0.06, -0.02), (0.05, 0.06, 0.052)), 0.035)   # round heel
    return d


def apply():
    C.torso_core = torso_core
    C.card_core = card_core
    C.SLEEVE_R = SLEEVE_R
    C.leg_sdf = leg_sdf
    C.LEG = {s_: [leg_axis(y, s_) for y in (0.668, 0.347, 0.1)] for s_ in (1, -1)}     # v4d: cage / sock rings follow the tube axis
    C.sock_sdf = sock_sdf
    C.skirt_R = skirt_R
    C.shoe_body = shoe_body
    C.SOFT = True


apply()
