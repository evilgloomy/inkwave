"""v4b soft shapes for the authored Chloe asset (tools/hifi/chloe_asset.py).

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
Widths at the sheet's measured stations (chest 0.236, hem, knee, sock) are kept.
"""
import numpy as np
import chloe as C
from sdf import ellipsoid, round_cone, box, smin, smax, sstep, chain

V = lambda *a: np.array(a, float)


def torso_core(P, neck=True):
    x, y = P[..., 0], P[..., 1]
    # rounded box with a large corner radius: an oval cross-section, same 0.2 × 0.18 extents as v3
    d = box(P, (0, 0.79, 0.004), (0.1, 0.15, 0.09), 0.068)
    d = smin(d, ellipsoid(P, (0, 0.895, 0.0), (0.108, 0.06, 0.088)), 0.04)            # rounded chest
    # sloped, rounded shoulders: steeper slope, wide blend (v3: 0.3 slope, 0.02 blend → square corners)
    d = smax(d, (y - 0.968) + 0.42 * np.maximum(np.abs(x) - 0.028, 0), 0.045)
    if neck:
        d = smin(d, round_cone(P, (0, 0.92, -0.01), (0, 1.03, 0.0), 0.045, 0.042), 0.025)
    return d


def card_core(P):
    """1.6 cm over the torso, looser toward the hem, the sides softly bowed (fullest at y ≈ 0.75)."""
    y = P[..., 1]
    bow = np.exp(-((y - 0.75) / 0.06) ** 2)
    return torso_core(P, neck=False) - 0.016 - 0.012 * sstep(0.86, 0.68, y) - 0.004 * bow


# puffy sleeves: full through the arm, narrowing into the cuff (v3: a straight 0.036–0.039 tube)
SLEEVE_R = [0.04, 0.045, 0.048, 0.046, 0.037]


LEG_PTS = {}
for _s in (1, -1):
    a, b, c = C.LEG[_s]
    LEG_PTS[_s] = [a, a + (b - a) * 0.52, b, b + (c - b) * 0.42, c]
LEG_RS = [0.052, 0.05, 0.043, 0.045, 0.034]     # hip, thigh, knee, calf, ankle


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.075))
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, chain(P, LEG_PTS[k], LEG_RS, 0.03), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = None
    for s in (1, -1):
        pts = LEG_PTS[s][2:]
        q = chain(P, pts, [0.0495, 0.0495, 0.041], 0.025)       # follows the calf, 4–6 mm over the leg
        q = smin(q, chain(P, [V(0.0822 * s, 0.258, 0.0075), V(0.0822 * s, 0.281, 0.0077)], [0.0495, 0.0495]), 0.002)
        q = smax(q, np.maximum(P[..., 1] - 0.281, 0.075 - P[..., 1]), 0.002)
        d = q if d is None else np.minimum(d, q)
    return d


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
    R = 0.109 + (0.19 - 0.109) * (0.82 * (1 - (1 - tf) ** 1.9) + 0.18 * tf ** 3)
    # round panels: each a gentle outward arc between its folds (v3: flat polygon facets)
    pf = ((f + 0.5) % 1.0 - 0.5)                         # −0.5 … 0.5 across a panel, 0 at its middle
    R = R * (1 + 0.006 * np.cos(np.clip(pf / 0.43, -1, 1) * np.pi / 2))
    R = R - (0.002 + 0.009 * t) * fold
    return r, R, t, th


def shoe_body(P, s):
    cx = 0.086 * s
    d = ellipsoid(P, (cx, 0.048, 0.082), (0.055, 0.05, 0.072))         # round toe (plan: an ellipse, not a box)
    d = smin(d, ellipsoid(P, (cx, 0.06, 0.035), (0.052, 0.056, 0.06)), 0.03)   # domed vamp
    d = smin(d, ellipsoid(P, (cx, 0.06, -0.02), (0.048, 0.06, 0.05)), 0.035)   # heel
    return d


def apply():
    C.torso_core = torso_core
    C.card_core = card_core
    C.SLEEVE_R = SLEEVE_R
    C.leg_sdf = leg_sdf
    C.sock_sdf = sock_sdf
    C.skirt_R = skirt_R
    C.shoe_body = shoe_body
    C.SOFT = True


apply()
