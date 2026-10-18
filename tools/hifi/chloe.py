"""Chloe (black cat), outfit A: cream cardigan over a white blouse, pink pleated skirt with team trim, black legs,
white knee socks, black Mary Janes, team bows on her left ear and her tail. Kid space, measured off the on-guide
lineup (698 px/m) and the turnaround side view (407 px/m)."""
import numpy as np
from sdf import (ellipsoid, sphere, round_cone, chain, box, smin, smax, shell, sstep, plane)

FUR = '#211f19'; INNER = '#4b3d2c'
CARD = '#f3e1b3'; CARD_RIB = '#e6cf98'
BLOUSE = '#fbfaf5'; SKIRT = '#f0909f'; SOCK = '#f8f4ea'; SHOE = '#151313'; SOLE = '#2c2826'
BTN_C = '#d9c18a'; BTN_B = '#dcd7cc'; WHISK = '#2e2a26'; TEAM = 'TEAM'

HEAD_C = np.array([0.0, 1.19, 0.01])


def V(*a):
    return np.array(a, dtype=float)


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def local(P, O, X, Y, Z):
    Q = P - O
    return np.stack([Q @ X, Q @ Y, Q @ Z], axis=-1)


def frame(up, front):
    U = nrm(up); N = nrm(np.asarray(front, float) - (np.dot(front, U)) * U); W = np.cross(U, N)
    return W, U, N


# ---------------------------------------------------------------------------------------------- head
def head_sdf(P):
    d = ellipsoid(P, HEAD_C, (0.2, 0.165, 0.145))
    for s in (1, -1):   # cheek fluff: the wide, soft lower sides of the face
        d = smin(d, ellipsoid(P, (0.1 * s, 1.1, 0.03), (0.12, 0.085, 0.102)), 0.05)
    d = smin(d, ellipsoid(P, (0, 1.045, 0.065), (0.085, 0.05, 0.07)), 0.04)        # chin
    d = smin(d, ellipsoid(P, (0, 1.083, 0.13), (0.056, 0.036, 0.042)), 0.028)      # muzzle
    d = smin(d, ellipsoid(P, (0, 1.088, 0.162), (0.014, 0.009, 0.01)), 0.012)      # nose pad
    return d


# ear frame per side (s = +1 her left)
EAR_H, EAR_B = 0.175, 0.078


def ear_frame(s):
    O = V(0.112 * s, 1.288, 0.004)
    W, U, N = frame((0.33 * s, 1.0, -0.1), (0.42 * s, 0.0, 1.0))
    if s < 0: W = -W            # W points away from the head on both sides
    return O, W, U, N


def tri2d(u, v, b, h, r):
    """Rounded isosceles triangle: base 2b at v=0, apex at v=h (slightly convex sides)."""
    t = np.clip(v / h, 0, 1)
    half = b * (1 - t) ** 0.9 * (1 + 0.12 * np.sin(np.pi * t))
    side = (np.abs(u) - half) * np.cos(np.arctan(b / h))
    return np.maximum(np.maximum(side, -v), v - h) - r


def ear_sdf_side(P, s):
    O, W, U, N = ear_frame(s)
    L = local(P, O, W, U, N); u, v, w = L[..., 0], L[..., 1], L[..., 2]
    d2 = tri2d(u, v, EAR_B, EAR_H, 0.008)
    t = 0.024 - 0.014 * np.clip(v / EAR_H, 0, 1)
    half = np.maximum(EAR_B * (1 - np.clip(v / EAR_H, 0, 1)), 0.012)
    cup = -0.014 * np.clip(1 - (u / half) ** 2, 0, 1) * sstep(0.0, 0.05, v)
    d3 = np.abs(w - cup) - t * 0.5
    return smax(d2, d3, 0.004)


def ear_mark(p, s):
    """Inner-ear region (signed distance, + inside) on the front of the ear."""
    O, W, U, N = ear_frame(s)
    L = local(p, O, W, U, N); u, v, w = L[..., 0], L[..., 1], L[..., 2]
    inner = -tri2d(u, v - 0.03, EAR_B * 0.62, EAR_H * 0.78, 0.0)
    front = w > -0.004
    return np.where(front, inner, -1.0)


# ---------------------------------------------------------------------------------------------- torso + clothes
def torso_core(P, neck=True):
    d = ellipsoid(P, (0, 0.875, -0.012), (0.106, 0.095, 0.08))
    d = smin(d, ellipsoid(P, (0, 0.765, -0.006), (0.097, 0.08, 0.077)), 0.04)
    d = smin(d, ellipsoid(P, (0, 0.705, 0.0), (0.108, 0.05, 0.084)), 0.04)
    d = smin(d, ellipsoid(P, (0, 0.935, -0.014), (0.13, 0.042, 0.07)), 0.04)
    if neck:
        d = smin(d, round_cone(P, (0, 0.93, -0.01), (0, 1.06, 0.0), 0.052, 0.05), 0.03)
    return d


# sleeve path: the cap sits a little inside the uArm joint (sheet shoulders are narrower than the rig's shoulder)
ARM = {1: [V(0.132, 0.938, -0.014), V(0.152, 0.84, -0.018), V(0.17, 0.736, -0.022), V(0.179, 0.64, -0.016), V(0.183, 0.578, -0.01)]}
ARM[-1] = [p * V(-1, 1, 1) for p in ARM[1]]
SLEEVE_R = [0.042, 0.046, 0.049, 0.051, 0.045]


HEM_Y = 0.676


def sleeves_d(P, dr=0.0):
    d = None
    for s in (1, -1):
        q = chain(P, ARM[s], [r + dr for r in SLEEVE_R], 0.02)
        d = q if d is None else np.minimum(d, q)
    return d


def sleeve_mask(P):
    """True where a point belongs to a sleeve rather than the cardigan body."""
    return sleeves_d(P) < torso_core(P, neck=False) - 0.016


def cardigan_outer(P, cut=False):
    t = torso_core(P, neck=False) - 0.016
    if cut: t = smax(t, HEM_Y - P[..., 1], 0.003)       # the body hem — the sleeves hang past it to the wrists
    return smin(t, sleeves_d(P), 0.016)


def sleeve_shell_sdf(P):
    """Set-in sleeves: their own mesh (own ink outline against the body, as drawn), open where they enter the body."""
    d = smax(sleeves_d(P), -sleeves_d(P, -0.011), 0.002)
    for s in (1, -1):                                                         # sleeve ends (just past the cuff)
        a, b = ARM[s][-2], ARM[s][-1]; ax = nrm(b - a)
        d = smax(d, ((P - b) @ ax - 0.004) * (np.sign(P[..., 0]) == s) - 1.0 * (np.sign(P[..., 0]) != s), 0.003)
    return smax(d, -(torso_core(P, neck=False) - 0.012), 0.003)


def cardigan_sdf(P):
    """Cardigan body (sleeves are sleeve_shell_sdf)."""
    o = smax(torso_core(P, neck=False) - 0.016, HEM_Y - P[..., 1], 0.003)
    d = smax(o, -(torso_core(P, neck=False) - 0.005), 0.002)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # neck hole + open front: a V that closes at the top button (y 0.80)
    d = smax(d, -(0.062 - np.hypot(x, z + 0.012)) * (y > 0.9) - 1.0 * (y <= 0.9), 0.004)
    open_w = 0.008 + 0.075 * sstep(0.8, 0.985, y)
    cut = np.minimum(open_w - np.abs(x), z - 0.02)
    d = smax(d, cut, 0.003)
    return d


def blouse_sdf(P):
    d = torso_core(P, neck=True) - 0.004
    return smax(d, np.maximum(0.69 - P[..., 1], P[..., 1] - 0.975), 0.003)   # stops under the collar (no turtleneck)


def collar_sdf(P):
    d = None
    for s in (1, -1):   # two rounded flaps lying on the cardigan neckline, tips pointing down-out
        # Peter Pan flaps (sheet: ~6.5 cm out from the centre, ~3.5 cm deep), seated on the blouse front
        O = project_to(lambda Q: torso_core(Q, neck=True) - 0.004, V(0.036 * s, 0.962, 0.07), 0.0035)
        W, U, N = frame((0.5 * s, 1.0, 0.3), (0.12 * s, -0.3, 1.0))
        L = local(P, O, W, U, N)
        q = ellipsoid(L, (0, 0, 0), (0.043, 0.03, 0.0045))
        q = smax(q, -L[..., 1] - 0.012 - 0.6 * np.abs(L[..., 0]) * 0 , 0.002)
        d = q if d is None else np.minimum(d, q)
    return d


def buttons_sdf(P):
    d = None
    for y, z in ((0.93, 0.07), (0.885, 0.078), (0.84, 0.08)):   # blouse (inside the V)
        q = ellipsoid(P, (0, y, z), (0.0045, 0.0045, 0.003)); d = q if d is None else np.minimum(d, q)
    return d


def card_buttons_sdf(P):
    d = None
    for y, z in ((0.785, 0.094), (0.728, 0.095)):
        q = ellipsoid(P, (0.018, y, z), (0.0065, 0.0065, 0.0035)); d = q if d is None else np.minimum(d, q)
    return d


def skirt_R(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    zc = z / 0.86
    r = np.hypot(x, zc)
    th = np.arctan2(x, zc)
    t = np.clip((0.735 - y) / (0.735 - 0.468), 0, 1)
    N = 24
    f = (th / (2 * np.pi) * N) % 1.0
    pleat = (0.0015 + 0.011 * t ** 1.2) * (f - 0.5) * 2 * (f < 0.86) + (0.0015 + 0.011 * t ** 1.2) * (1 - (f - 0.86) / 0.14 * 2) * (f >= 0.86)
    R = 0.104 + (0.192 - 0.104) * t ** 0.85 + pleat * 0.5
    return r, R, t, th


def skirt_sdf(P):
    r, R, t, th = skirt_R(P)
    y = P[..., 1]
    d = (np.abs(r - R) - 0.0042) * 0.9   # thick enough that decimation never folds the two faces through
    return smax(d, np.maximum(0.468 - y, y - 0.735), 0.002)


def project_to(f, p, off=0.0, it=12, h=1e-4):
    """Slide point p onto the level set f = off along the numeric gradient."""
    p = np.array(p, float)
    for _ in range(it):
        g = np.array([(f((p + e)[None])[0] - f((p - e)[None])[0]) / (2 * h) for e in np.eye(3) * h])
        p = p - (f(p[None])[0] - off) * g / max(np.dot(g, g), 1e-9)
    return p


def straps_sdf(P):
    d = None
    for s in (1, -1):
        # sheet: wide bands at the outer shoulder, down beside the chest into the armpit, back over to the tank
        pts = [V(0.112 * s, 0.83, 0.062), V(0.106 * s, 0.9, 0.08), V(0.1 * s, 0.965, 0.05), V(0.094 * s, 0.995, -0.02), V(0.088 * s, 0.96, -0.095), V(0.07 * s, 0.9, -0.125)]
        pts = [project_to(lambda Q: torso_core(Q, neck=False) - 0.016, q0, 0.003) for q0 in pts]
        q = chain(P, pts, [0.0125] * 6, 0.005)
        # flatten into a band: intersect with an offset shell of the cardigan outer surface
        o = cardigan_sdf(P) - 0.0005
        q = smax(q, np.abs(o - 0.0035) - 0.0028, 0.0015)
        d = q if d is None else np.minimum(d, q)
    return d


# ---------------------------------------------------------------------------------------------- lower body
LEG = {1: [V(0.078, 0.665, 0.0), V(0.08, 0.5, 0.006), V(0.081, 0.347, 0.012), V(0.083, 0.22, 0.002), V(0.084, 0.1, -0.012)]}
LEG[-1] = [p * V(-1, 1, 1) for p in LEG[1]]
LEG_R = [0.058, 0.055, 0.046, 0.049, 0.035]


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.635, 0.0), (0.112, 0.07, 0.085))     # seat (under the skirt)
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, chain(P, LEG[k], LEG_R, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = None
    for s in (1, -1):
        q = chain(P, LEG[s][2:], [r + 0.0045 for r in LEG_R[2:]], 0.02)
        band = 0.288 - P[..., 1]
        q = smin(q, chain(P, [V(0.083 * s, 0.255, 0.003), V(0.083 * s, 0.288, 0.004)], [0.0545, 0.0545]), 0.006)
        q = smax(q, np.maximum(-band, 0.075 - P[..., 1]), 0.002)
        d = q if d is None else np.minimum(d, q)
    return d


def shoe_body(P, s):
    cx = 0.084 * s
    d = ellipsoid(P, (cx, 0.042, 0.078), (0.047, 0.043, 0.068))
    d = smin(d, ellipsoid(P, (cx, 0.05, -0.022), (0.041, 0.05, 0.046)), 0.035)
    return d


def shoe_sdf(P):
    d = None
    for s in (1, -1):
        cx = 0.084 * s
        q = shoe_body(P, s)
        q = smax(q, 0.009 - P[..., 1], 0.003)                                                     # sits on the sole
        q = smax(q, -ellipsoid(P, (cx, 0.115, -0.006), (0.037, 0.05, 0.046)), 0.006)              # the opening
        # strap over the instep, button on the outside
        st = smax(np.abs(shoe_body(P, s) + 0.0015) - 0.0035, np.abs(P[..., 2] - 0.022) - 0.007, 0.002)
        st = smax(st, 0.06 - P[..., 1], 0.003)
        q = np.minimum(q, st)
        q = np.minimum(q, sphere(P, (cx + 0.042 * s, 0.07, 0.022), 0.0055))
        d = q if d is None else np.minimum(d, q)
    return d


def sole_sdf(P):
    d = None
    for s in (1, -1):
        cx = 0.084 * s
        o = shoe_body(P * V(1, 0, 1) + V(0, 0.045, 0), s) - 0.003      # footprint of the shoe (+3 mm)
        q = smax(o, np.abs(P[..., 1] - 0.007) - 0.007, 0.002)
        q = smin(q, smax(ellipsoid(P, (cx, 0.012, -0.03), (0.036, 0.02, 0.034)), -P[..., 1], 0.002), 0.004)   # little heel
        d = q if d is None else np.minimum(d, q)
    return d


def paw_sdf(P):
    d = None
    for s in (1, -1):
        q = round_cone(P, V(0.183 * s, 0.6, -0.01), V(0.188 * s, 0.53, 0.0), 0.03, 0.033)
        q = smin(q, ellipsoid(P, (0.19 * s, 0.508, 0.004), (0.033, 0.043, 0.038)), 0.02)
        q = smin(q, ellipsoid(P, (0.178 * s, 0.522, 0.036), (0.013, 0.019, 0.014)), 0.008)
        d = q if d is None else np.minimum(d, q)
    return d


TAIL = [V(0, 0.64, -0.085), V(0.03, 0.52, -0.16), V(0.08, 0.4, -0.21), V(0.14, 0.32, -0.235), V(0.195, 0.33, -0.235), V(0.215, 0.41, -0.22), V(0.2, 0.455, -0.205)]
TAIL_R = [0.027, 0.023, 0.021, 0.02, 0.02, 0.019, 0.016]


def tail_sdf(P):
    return chain(P, TAIL, TAIL_R, 0.02)


def bow_local(L, scale=1.0):
    L = L / scale
    x, y, z = L[..., 0], L[..., 1], L[..., 2]
    Lf = np.stack([x, y, z * 2.4], axis=-1)
    d = None
    for s in (1, -1):
        q = round_cone(Lf, V(0.012 * s, 0, 0), V(0.062 * s, 0.006, 0), 0.016, 0.042)
        q = smax(q, -(round_cone(Lf, V(0.03 * s, 0.003, 0.03), V(0.07 * s, 0.006, 0.04), 0.004, 0.02)), 0.006)   # pinch
        t = round_cone(Lf, V(0.006 * s, -0.012, 0), V(0.03 * s, -0.062, 0.004), 0.011, 0.014)
        d = q if d is None else np.minimum(d, q)
        d = smin(d, t, 0.004)
    d = smin(d, ellipsoid(L, (0, 0, 0.004), (0.019, 0.023, 0.016)), 0.006)
    return d / 2.4 * scale


HBOW_O = V(0.122, 1.31, 0.078)
HBOW_F = frame((-0.28, 1.0, 0.0), (0.42, 0.3, 1.0))
TBOW_O = TAIL[3] * 0.62 + TAIL[4] * 0.38 + V(0.0, 0.0, -0.016)
TBOW_F = frame((0.25, 1.0, 0.0), (0.2, 0.0, -1.0))


def head_bow_sdf(P):
    W, U, N = HBOW_F
    return bow_local(local(P, HBOW_O, W, U, N), 1.15)


def tail_bow_sdf(P):
    W, U, N = TBOW_F
    return bow_local(local(P, TBOW_O, W, U, N), 0.85)


# ---------------------------------------------------------------------------------------------- parts
def lin(h):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def flat(col, team=False):
    def f(p, n):
        return {'base': col, 'team': team}
    return f


def paint_ear(p, n):
    m = np.maximum(ear_mark(p, 1), ear_mark(p, -1))
    return {'base': FUR, 'mark': INNER, 'd': m}


def paint_cardigan(p, n):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    # rib bands: hem (below 0.70) and cuffs (last ~3.4 cm of each sleeve); knit everywhere else
    cuff = np.zeros(len(p), bool)
    for s in (1, -1):
        a, b = ARM[s][-2], ARM[s][-1]; ax = nrm(b - a)
        cuff |= (((p - b) @ ax) > -0.034) & (np.abs(x) > 0.12)
    band = cuff | ((y < 0.7) & ~sleeve_mask(p))
    u = np.where(cuff, np.arctan2(x - np.sign(x) * 0.18, z) * 0.05, np.arctan2(x, z) * 0.11)
    return {'base': CARD, 'pat': np.stack([u, y, np.where(band, 1.0, 3.0), np.where(band, 0.2, 0.045)], axis=1)}


def paint_skirt(p, n):
    y = p[:, 1]
    n_ = len(p)   # team trim: drawn per pixel from the bind-pose y (pattern 6) so the band edge stays straight and crisp
    return {'base': SKIRT, 'mark': TEAM, 'd': np.full(n_, -0.01), 'pat': np.stack([np.full(n_, 0.521), np.full(n_, 0.0058), np.full(n_, 6.0), np.zeros(n_)], axis=1)}


def paint_sock(p, n):
    y = p[:, 1]
    rib = (y > 0.252)
    return {'base': SOCK, 'pat': np.stack([np.arctan2(p[:, 0] - np.sign(p[:, 0]) * 0.083, p[:, 2]) * 0.055, y, np.where(rib, 1.0, 0.0), np.where(rib, 0.16, 0.0)], axis=1)}


def paint_shoe(p, n):
    return {'base': SHOE}


PARTS = [
    # name, sdf, (lo, hi), step, target tris (hero), paint, weights, line
    dict(name='head', sdf=head_sdf, lo=(-0.26, 0.94, -0.18), hi=(0.26, 1.39, 0.22), step=0.0022, tris=6000, paint=flat(FUR), wt='head', face=True),
    dict(name='earL', sdf=lambda P: ear_sdf_side(P, 1), lo=(0.0, 1.22, -0.1), hi=(0.27, 1.49, 0.1), step=0.0014, tris=1100, paint=paint_ear, wt='earL'),
    dict(name='earR', sdf=lambda P: ear_sdf_side(P, -1), lo=(-0.27, 1.22, -0.1), hi=(0.0, 1.49, 0.1), step=0.0014, tris=1100, paint=paint_ear, wt='earR'),
    dict(name='hbow', sdf=head_bow_sdf, lo=(-0.02, 1.2, -0.04), hi=(0.27, 1.43, 0.18), step=0.0014, tris=1600, paint=flat('#ffffff', True), wt='head'),
    dict(name='blouse', sdf=blouse_sdf, lo=(-0.16, 0.66, -0.12), hi=(0.16, 1.08, 0.12), step=0.0025, tris=1600, paint=flat(BLOUSE), wt='torso'),
    dict(name='collar', sdf=collar_sdf, lo=(-0.09, 0.92, 0.03), hi=(0.09, 1.0, 0.1), step=0.0011, tris=800, paint=flat(BLOUSE), wt='chest'),
    dict(name='bbtn', sdf=buttons_sdf, lo=(-0.01, 0.82, 0.06), hi=(0.01, 0.94, 0.09), step=0.0008, tris=150, paint=flat(BTN_B), wt='torso', line=False),
    dict(name='cardigan', sdf=cardigan_sdf, lo=(-0.17, 0.64, -0.13), hi=(0.17, 1.02, 0.13), step=0.0018, tris=4600, paint=paint_cardigan, wt='cardigan'),
    dict(name='sleeves', sdf=sleeve_shell_sdf, lo=(-0.26, 0.53, -0.09), hi=(0.26, 1.0, 0.07), step=0.0018, tris=3200, paint=paint_cardigan, wt='cardigan'),
    dict(name='cbtn', sdf=card_buttons_sdf, lo=(0.0, 0.71, 0.08), hi=(0.03, 0.8, 0.105), step=0.0008, tris=160, paint=flat(BTN_C), wt='torso', line=False),
    dict(name='straps', sdf=straps_sdf, lo=(-0.13, 0.78, -0.14), hi=(0.13, 1.02, 0.12), step=0.0014, tris=1400, paint=flat('#ffffff', True), wt='straps'),
    dict(name='skirt', sdf=skirt_sdf, lo=(-0.23, 0.45, -0.2), hi=(0.23, 0.75, 0.2), step=0.0016, tris=5500, paint=paint_skirt, wt='skirt'),
    dict(name='legs', sdf=leg_sdf, lo=(-0.16, 0.06, -0.1), hi=(0.16, 0.72, 0.1), step=0.0025, tris=2400, paint=flat(FUR), wt='legs'),
    dict(name='socks', sdf=sock_sdf, lo=(-0.15, 0.06, -0.08), hi=(0.15, 0.3, 0.08), step=0.0018, tris=2200, paint=paint_sock, wt='legs'),
    dict(name='shoes', sdf=shoe_sdf, lo=(-0.15, 0.0, -0.09), hi=(0.15, 0.13, 0.17), step=0.0016, tris=2600, paint=paint_shoe, wt='feet'),
    dict(name='soles', sdf=sole_sdf, lo=(-0.15, -0.004, -0.09), hi=(0.15, 0.03, 0.17), step=0.0016, tris=900, paint=flat(SOLE), wt='feet'),
    dict(name='paws', sdf=paw_sdf, lo=(-0.24, 0.44, -0.06), hi=(0.24, 0.62, 0.07), step=0.0016, tris=1600, paint=flat(FUR), wt='paws'),
    dict(name='tail', sdf=tail_sdf, lo=(-0.05, 0.27, -0.28), hi=(0.26, 0.68, -0.04), step=0.002, tris=1600, paint=flat(FUR), wt='tail'),
    dict(name='tbow', sdf=tail_bow_sdf, lo=(0.06, 0.24, -0.32), hi=(0.27, 0.42, -0.17), step=0.0012, tris=1500, paint=flat('#ffffff', True), wt='tailbow'),
]


def whiskers():
    """Three dark whiskers a side from the cheeks past the silhouette (thin tubes, no ink line)."""
    out = []
    for s in (1, -1):
        for k in range(3):
            o = V(0.15 * s, 1.085 - 0.018 * k, 0.1 - 0.012 * k)
            d = nrm(V(s, 0.2 - 0.2 * k, 0.05))
            pts = [o, o + d * 0.06 + V(0, 0.002, 0), o + d * 0.125 + V(0, -0.006 - 0.004 * k, -0.01)]
            out.append((pts, [0.0018, 0.0014, 0.0006]))
    return out


FACE = dict(x0=-0.2, x1=0.2, y0=1.0, y1=1.2, zmin_n=0.18)
