"""Chloe (black cat), outfit A: cream cardigan over a white blouse, pink pleated skirt with team trim, black legs,
white knee socks, black Mary Janes, team bows on her left ear and her tail. Kid space, measured off the on-guide
lineup (698 px/m) and the turnaround side view (407 px/m)."""
import numpy as np
from sdf import (ellipsoid, sphere, round_cone, chain, box, smin, smax, shell, sstep, plane)

# sheet colours as rendered (lab key light, Neutral tone map, lit gain 1.5): fur 29,30,31 · inner ear 67,55,39 · cream 244,226,194
FUR = '#3b3c3c'; INNER = '#564d44'
CARD = '#fff1d0'; CARD_RIB = '#eedbb2'
BLOUSE = '#ffffff'; SKIRT = '#ffa1ab'; SOCK = '#fffffb'; SHOE = '#313132'; SOLE = '#3c3c3d'
BTN_C = '#d9c18a'; BTN_B = '#dcd7cc'; WHISK = '#111112'; TEAM = 'TEAM'

HEAD_C = np.array([0.0, 1.172, 0.012])
HEAD_WEDGE = (0.212, 0.75)     # z ≤ 0.212 − 0.75|x| (+ smooth)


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
    # sheet (front): crown 1.345, widest 0.43 at ~1.15, broad flat-ish bottom ~0.99; (side): z −0.18 … +0.18 (+0.20 at
    # the cheeks), the back of the skull still at −0.15 by y 1.05
    d = ellipsoid(P, HEAD_C, (0.203, 0.172, 0.178))
    for s in (1, -1):
        d = smin(d, ellipsoid(P, (0.1 * s, 1.245, 0.012), (0.099, 0.095, 0.125)), 0.05)   # full upper corners (ear bases)
        d = smin(d, ellipsoid(P, (0.095 * s, 1.09, 0.055), (0.108, 0.07, 0.13)), 0.05)   # full cheeks, low on the sides
    d = smin(d, ellipsoid(P, (0, 1.06, 0.012), (0.14, 0.075, 0.14)), 0.05)              # under-jaw / back of the jaw
    d = smin(d, ellipsoid(P, (0, 1.07, 0.13), (0.06, 0.04, 0.07)), 0.03)                # soft muzzle
    d = smin(d, ellipsoid(P, (0, 1.035, 0.1), (0.075, 0.045, 0.085)), 0.04)            # full chin (sheet side view)
    # the face front is a rounded wedge: the sheet's side view sets the eyes ~9 cm behind the muzzle and the blush
    # behind them, which only fits eyes + cheeks on angled planes (also what makes the 3/4 far eye foreshorten so)
    x, z = P[..., 0], P[..., 2]
    d = smax(d, (z - HEAD_WEDGE[0]) + HEAD_WEDGE[1] * np.abs(x), 0.05)
    return d


# ears (round-2 front: wide-based upright triangles — outer edge carries the head side up to the tip, inner edge
# runs down to the crown; side: a deep wedge, so the sheet's side + 3/4 views read the ear as a cone, not a card)
EAR_A = (0.03, 1.3)    # inner base (x, y) — her left; mirrored for the right
EAR_B = (0.21, 1.24)    # outer base
EAR_T = (0.183, 1.46)    # tip
EAR_R = 0.022             # tip / corner rounding
EAR_Z = (-0.058, 0.07)    # side wedge: base depth (back, front)
EAR_DZ = 0.03            # whole ear forward (sheet side: tips ahead of the crown centre)


def ear_frame(s):
    """(origin, W out, U up, N front) for build.py's ear weights: v = height above the ear base."""
    O = V(0.14 * s, 1.28, 0.006)
    W, U, N = frame((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    if s < 0: W = -W
    return O, W, U, N


def sd_tri2(px, py, a, b, c):
    """Signed distance to a 2D triangle (Inigo Quilez)."""
    p = np.stack([px, py], -1); a, b, c = (np.array(q, float) for q in (a, b, c))
    e0, e1, e2 = b - a, c - b, a - c; v0, v1, v2 = p - a, p - b, p - c
    def pq(v, e): return v - e * np.clip((v @ e) / (e @ e), 0, 1)[..., None]
    q0, q1, q2 = pq(v0, e0), pq(v1, e1), pq(v2, e2)
    sg = np.sign(e0[0] * e2[1] - e0[1] * e2[0])
    d0 = np.stack([(q0 ** 2).sum(-1), sg * (v0[..., 0] * e0[1] - v0[..., 1] * e0[0])], -1)
    d1 = np.stack([(q1 ** 2).sum(-1), sg * (v1[..., 0] * e1[1] - v1[..., 1] * e1[0])], -1)
    d2 = np.stack([(q2 ** 2).sum(-1), sg * (v2[..., 0] * e2[1] - v2[..., 1] * e2[0])], -1)
    dd = np.minimum(np.minimum(d0, d1), d2)
    return -np.sqrt(dd[..., 0]) * np.sign(dd[..., 1])


def _shrink(a, b, c, k):
    """Triangle pulled toward its incentre-ish centroid by k (rounding by k afterwards restores the size)."""
    g = (np.array(a) + np.array(b) + np.array(c)) / 3
    return [tuple(np.array(q) + (g - np.array(q)) / np.linalg.norm(g - np.array(q)) * k * 1.6) for q in (a, b, c)]


def ear_front2d(x, y, inset=0.0):
    a, b, c = _shrink(EAR_A, EAR_B, EAR_T, EAR_R + inset)
    return sd_tri2(x, y, a, b, c) - EAR_R


def ear_zfront(y):
    t = np.clip((y - 1.27) / (EAR_T[1] - 1.27), 0, 1)
    return EAR_Z[1] * (1 - t) ** 0.85 + 0.004 + EAR_DZ


def ear_sdf_side(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    t = np.clip((y - 1.27) / (EAR_T[1] - 1.27), 0, 1)
    zb = EAR_Z[0] * (1 - t) ** 0.85 - 0.004 + EAR_DZ
    zf = ear_zfront(y)
    side = np.maximum(z - zf, zb - z)
    d = smax(ear_front2d(x, y), side, 0.01)
    # the inner ear: a shallow cup carved into the front face
    cav = smax(ear_front2d(x, y, 0.014), zf - 0.016 - z, 0.006)
    return smax(d, -cav, 0.005)


def ear_mark(p, s):
    """Inner-ear region (signed distance, + inside) on the front of the ear."""
    x, y, z = p[..., 0] * s, p[..., 1], p[..., 2]
    inner = -ear_front2d(x, y, 0.011)
    return np.where(z > ear_zfront(y) - 0.03, inner, -1.0)


# ---------------------------------------------------------------------------------------------- torso + clothes
def torso_core(P, neck=True):
    # boxy torso (rounded box) + sloped shoulders: sheet cardigan 0.236 wide at the chest, straight sides to the hem
    x, y = P[..., 0], P[..., 1]
    d = box(P, (0, 0.79, 0.004), (0.1, 0.15, 0.09), 0.035)
    d = smin(d, ellipsoid(P, (0, 0.9, 0.0), (0.105, 0.055, 0.085)), 0.03)
    d = smax(d, (y - 0.955) + 0.3 * np.maximum(np.abs(x) - 0.03, 0), 0.02)   # shoulder slope
    if neck:
        d = smin(d, round_cone(P, (0, 0.92, -0.01), (0, 1.03, 0.0), 0.045, 0.042), 0.02)
    return d


# sleeve path: the cap sits a little inside the uArm joint (sheet shoulders are narrower than the rig's shoulder)
ARM = {1: [V(0.126, 0.905, -0.012), V(0.15, 0.83, -0.016), V(0.17, 0.736, -0.022), V(0.178, 0.64, -0.016), V(0.183, 0.572, -0.01)]}
ARM[-1] = [p * V(-1, 1, 1) for p in ARM[1]]
SLEEVE_R = [0.036, 0.035, 0.036, 0.037, 0.039]


def card_core(P):
    """The cardigan's outer surface: 1.6 cm over the torso, hanging looser toward the hem (sheet: roomy, ~0.125 m
    half-width at the hem, not tucked to the body)."""
    y = P[..., 1]
    return torso_core(P, neck=False) - 0.016 - 0.011 * sstep(0.86, 0.68, y)


HEM_Y = 0.657    # sheet: the roomy cardigan hangs to the skirt's waistband line


def sleeves_d(P, dr=0.0):
    d = None
    for s in (1, -1):
        q = chain(P, ARM[s], [r + dr for r in SLEEVE_R], 0.02)
        d = q if d is None else np.minimum(d, q)
    return d


def sleeve_mask(P):
    """True where a point belongs to a sleeve rather than the cardigan body."""
    return sleeves_d(P) < card_core(P)


def cardigan_outer(P, cut=False):
    t = card_core(P)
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
    o = smax(card_core(P), HEM_Y - P[..., 1], 0.003)
    d = smax(o, -(card_core(P) + 0.011), 0.002)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # neck hole + open front: a V that closes at the top button (y 0.80)
    d = smax(d, (0.064 - np.hypot(x, (z + 0.0) * 0.9)) * (y > 0.9) - 1.0 * (y <= 0.9), 0.004)
    open_w = 0.026 + 0.03 * sstep(0.76, 0.97, y)   # open front, near-parallel edges (sheet)
    cut = np.minimum(open_w - np.abs(x), z - 0.02)
    d = smax(d, cut, 0.003)
    return d


def blouse_sdf(P):
    d = torso_core(P, neck=False) - 0.006
    d = smin(d, round_cone(P, (0, 0.92, -0.01), (0, 0.99, -0.004), 0.05, 0.046), 0.02)   # a short, clean neck band
    d = smax(d, np.maximum(0.712 - P[..., 1], P[..., 1] - 0.99), 0.003)   # tucked into the skirt
    # button placket: a raised 1.8 cm strip down the centre front
    pl = smax(d - 0.0022, np.abs(P[..., 0]) - 0.009, 0.0015)
    return smin(d, smax(pl, -P[..., 2], 0.002), 0.001)


def collar_sdf(P):
    d = None
    for s in (1, -1):   # two rounded flaps lying on the cardigan neckline, tips pointing down-out
        # Peter Pan flaps (sheet: ~6.5 cm out from the centre, ~3.5 cm deep), seated on the blouse front
        O = project_to(lambda Q: torso_core(Q, neck=False) - 0.006, V(0.036 * s, 0.955, 0.08), 0.004)
        W, U, N = frame((0.35 * s, 1.0, 0.15), (0.05 * s, 0.3, 1.0))
        L = local(P, O, W, U, N)
        q = ellipsoid(L, (0, 0, 0), (0.042, 0.03, 0.005))
        q = smax(q, -(L[..., 0] * s * -1) - 0.036, 0.003)   # the inner tips meet at the centre front
        q = smax(q, -L[..., 1] - 0.012 - 0.6 * np.abs(L[..., 0]) * 0 , 0.002)
        d = q if d is None else np.minimum(d, q)
    return d


def buttons_sdf(P):
    d = None
    for y in (0.915, 0.872, 0.829, 0.786):   # on the blouse placket (inside the V)
        z = project_to(lambda Q: torso_core(Q, neck=False) - 0.0085, V(0, y, 0.09), 0.0)[2]
        q = ellipsoid(P, (0, y, z), (0.0048, 0.0048, 0.0028)); d = q if d is None else np.minimum(d, q)
    return d


def card_buttons_sdf(P):
    d = None
    for y in (0.835, 0.775, 0.715):   # on her left front edge, as drawn
        z = project_to(card_core, V(0.05, y, 0.12), 0.0)[2]
        q = ellipsoid(P, (0.05, y, z), (0.0065, 0.0065, 0.0035)); d = q if d is None else np.minimum(d, q)
    return d


def skirt_R(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    zc = z / 0.95
    r = np.hypot(x, zc)
    th = np.arctan2(x, zc)
    t = np.clip((0.735 - y) / (0.735 - 0.468), 0, 1)
    # 14 even box pleats: flat faces, a crisp narrow inverted fold between them, depth growing toward the hem
    N = 14
    f = (th / (2 * np.pi) * N + 0.5) % 1.0
    fold = np.clip(1 - np.abs(f - 0.5) / 0.07, 0, 1) ** 1.5             # 0 on the faces, 1 in the fold
    face = np.cos((f - 0.5) * 2 * np.pi * 0.0)                            # faces stay flat
    tf = np.clip((HEM_Y + 0.004 - y) / (HEM_Y + 0.004 - 0.468), 0, 1)   # hidden under the cardigan until its hem
    R = 0.109 + (0.19 - 0.109) * tf ** 1.1   # waistband just outside the tucked-in blouse
    R = R / np.maximum(np.cos(((f + 0.5) % 1.0 - 0.5) * 2 * np.pi / N), 0.9)   # flat panel between folds (polygonal)
    R = R - (0.002 + 0.009 * t) * fold * face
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
        pts = [project_to(card_core, q0, 0.003) for q0 in pts]
        q = chain(P, pts, [0.009] * 6, 0.004)    # thin team bands (v2 read too wide)
        # flatten into a band: intersect with an offset shell of the cardigan outer surface
        o = cardigan_sdf(P) - 0.0005
        q = smax(q, np.abs(o - 0.0035) - 0.0028, 0.0015)
        d = q if d is None else np.minimum(d, q)
    return d


# ---------------------------------------------------------------------------------------------- lower body
LEG = {1: [V(0.07, 0.668, 0.0), V(0.082, 0.347, 0.008), V(0.084, 0.1, 0.004)]}
LEG[-1] = [p * V(-1, 1, 1) for p in LEG[1]]
LEG_R = [0.051, 0.047, 0.036]    # sheet: tights 0.10–0.11 m wide over the knee, socks 0.085–0.09


def leg_sdf(P, s=None):
    d = ellipsoid(P, (0, 0.65, 0.0), (0.088, 0.06, 0.075))     # seat (under the skirt, inside its waist)
    for k in ((1, -1) if s is None else (s,)):
        d = smin(d, chain(P, LEG[k], LEG_R, 0.02), 0.03)
    return smax(d, 0.07 - P[..., 1], 0.004)


def sock_sdf(P):
    d = None
    for s in (1, -1):
        q = chain(P, LEG[s][1:], [0.0495, 0.041], 0.02)        # clear of the tights' ink hull when the knee bends
        band = 0.281 - P[..., 1]                              # sheet: sock tops just below the knee (0.281 m)
        q = smin(q, chain(P, [V(0.0822 * s, 0.258, 0.0075), V(0.0822 * s, 0.281, 0.0077)], [0.0495, 0.0495]), 0.002)
        q = smax(q, np.maximum(-band, 0.075 - P[..., 1]), 0.002)
        d = q if d is None else np.minimum(d, q)
    return d


def shoe_body(P, s):
    cx = 0.086 * s
    d = ellipsoid(P, (cx, 0.05, 0.08), (0.056, 0.052, 0.075))
    d = smin(d, ellipsoid(P, (cx, 0.06, -0.02), (0.048, 0.06, 0.05)), 0.035)
    return d


def shoe_sdf(P):
    d = None
    for s in (1, -1):
        cx = 0.086 * s
        q = shoe_body(P, s)
        q = smax(q, 0.012 - P[..., 1], 0.003)                                                     # sits on the sole
        q = smax(q, -ellipsoid(P, (cx, 0.13, 0.0), (0.042, 0.055, 0.05)), 0.006)               # the opening
        # strap over the instep, button on the outside
        st = smax(np.abs(shoe_body(P, s) + 0.0015) - 0.004, np.abs(P[..., 2] - 0.03) - 0.008, 0.002)
        st = smax(st, 0.064 - P[..., 1], 0.003)
        q = np.minimum(q, st)
        q = np.minimum(q, sphere(P, (cx + 0.05 * s, 0.08, 0.03), 0.006))
        d = q if d is None else np.minimum(d, q)
    return d


def sole_sdf(P):
    d = None
    for s in (1, -1):
        cx = 0.086 * s
        o = shoe_body(P * V(1, 0, 1) + V(0, 0.046, 0), s) - 0.003      # footprint of the shoe (+3 mm)
        q = smax(o, np.abs(P[..., 1] - 0.0085) - 0.0085, 0.002)
        q = smin(q, smax(ellipsoid(P, (cx, 0.014, -0.035), (0.042, 0.024, 0.036)), -P[..., 1], 0.002), 0.004)   # heel
        d = q if d is None else np.minimum(d, q)
    return d


def paw_sdf(P):
    d = None
    for s in (1, -1):
        q = round_cone(P, V(0.183 * s, 0.585, -0.01), V(0.186 * s, 0.545, -0.004), 0.03, 0.032)
        q = smin(q, ellipsoid(P, (0.188 * s, 0.5, 0.0), (0.035, 0.046, 0.039)), 0.025)       # round mitten
        q = smin(q, ellipsoid(P, (0.174 * s, 0.522, 0.03), (0.014, 0.02, 0.014)), 0.01)       # thumb bump
        d = q if d is None else np.minimum(d, q)
    return d


# sheet front / 3/4 / side: the tail drops from under the skirt at the back, hangs down behind the legs, then swings out
# to her left and back in a J and curls up (tip ~0.42 m); 1.5× v2's thickness, close to the rig's tail0…5 chain
TAIL = [V(0, 0.6, -0.075), V(0.004, 0.5, -0.115), V(0.02, 0.43, -0.155), V(0.062, 0.362, -0.21), V(0.13, 0.318, -0.262),
        V(0.2, 0.316, -0.295), V(0.252, 0.345, -0.308), V(0.276, 0.395, -0.302), V(0.27, 0.44, -0.288)]
TAIL_R = [0.042, 0.041, 0.04, 0.039, 0.038, 0.037, 0.036, 0.034, 0.03]


def tail_sdf(P):
    return chain(P, TAIL, TAIL_R, 0.035)


def bow_local(L, scale=1.0, tails=False):
    """A full bow in its local frame (x along the loops, y up, z out): two plump teardrop loops (narrow at the knot,
    round and wide at the ends, as the sheets draw them) pinched into a round knot, optional ribbon tails."""
    L = L / scale
    x, y, z = L[..., 0], L[..., 1], L[..., 2]
    d = None
    for s in (1, -1):
        q = round_cone(L, V(0.012 * s, 0, 0), V(0.068 * s, 0.0, 0.0), 0.016, 0.05)
        q = smax(q, np.abs(z - 0.004 * (1 - (x * s / 0.1) ** 2)) - 0.018, 0.008)     # flattened ribbon, slight cup
        d = q if d is None else smin(d, q, 0.004)
        if tails:
            t = round_cone(L, V(0.008 * s, -0.015, 0.006), V(0.035 * s, -0.075, 0.004), 0.013, 0.017)
            t = smax(t, np.abs(z - 0.006) - 0.006, 0.003)
            d = np.minimum(d, t)
    d = smin(d, ellipsoid(L, V(0, 0, 0.008), V(0.021, 0.026, 0.021)), 0.005)                  # knot
    return d * scale


def _grad(f, p, h=1e-4):
    return nrm([(f((p + e)[None])[0] - f((p - e)[None])[0]) for e in np.eye(3) * h])


# head bow: seated on the skull at the left ear base, tangent to it (its inner loop no longer sinks into the head)
# sheet front: knot at (0.128, 1.296), loops 0.11 × 0.12 m, axis tilted −31° (left loop up on the crown, right loop over
# the ear base); seated on the skull, facing front and a little up
# the sheet side view keeps the bow inside the head outline above the ear base, so it sits on the side-top of the
# skull (z ≈ 0.03) facing out-front-up — fully read in the front, 3/4 and side views
def _bow_seat(x, y, n, off):
    """Knot centre that front-projects to (x, y): march the skull from the front at (x, y) − off·n.xy, push out by off."""
    n = nrm(V(*n)); x0, y0 = x - off * n[0], y - off * n[1]
    z = np.linspace(0.4, -0.2, 1200); P = np.stack([np.full_like(z, x0), np.full_like(z, y0), z], -1)
    i = np.nonzero(head_sdf(P) < 0)[0][0]
    return P[i] + n * off
_bn = nrm(V(0.5, 0.3, 0.8))
_bw = V(np.cos(np.radians(31)), -np.sin(np.radians(31)), 0.0)       # front view: loop axis exactly −31°
_bw = nrm(V(_bw[0], _bw[1], -(_bn[0] * _bw[0] + _bn[1] * _bw[1]) / _bn[2]))
HBOW_F = (_bw, np.cross(_bn, _bw), _bn)
# sheet front puts the knot at (0.128, 1.296), the side view at z ≈ 0.03 — the drawings disagree by ~3 cm; split it
HBOW_O = V(0.14, 1.298, 0.1) + _bn * 0.012
# tail bow: tied on the low point of the curve, facing front, loops across the tail (up-left / down-right as drawn)
_tb = TAIL[5] * 0.45 + TAIL[6] * 0.55
_tt = nrm(TAIL[6] - TAIL[5])
TBOW_O = _tb + V(0, 0, 0.05)
TBOW_F = frame(_tt, (0.0, 0.0, 1.0))


def head_bow_sdf(P):
    W, U, N = HBOW_F
    return bow_local(local(P, HBOW_O, W, U, N), 1.06)


def tail_bow_sdf(P):
    W, U, N = TBOW_F
    return bow_local(local(P, TBOW_O, W, U, N), 0.95, tails=True)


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
    # rib bands: hem (below 0.70) and cuffs (last ~3.4 cm of each sleeve). pat.y carries a *linear* signed distance to
    # the band edge (+ inside): it interpolates exactly over the long decimated triangles, and the shader cuts the ribs
    # there per pixel (a per-vertex on/off amount smeared soft stripes up the flat cardigan panels)
    sleeve = sleeve_mask(p) | (np.abs(x) > 0.125)
    dc = np.full(len(p), -1.0)
    for s in (1, -1):
        a, b = ARM[s][-2], ARM[s][-1]; ax = nrm(b - a)
        dc = np.where(np.sign(x) == s, ((p - b) @ ax) + 0.034, dc)
    v = np.where(sleeve, dc, 0.7 - y)
    u = np.where(sleeve, np.arctan2(x - np.sign(x) * 0.18, z) * 0.05, np.arctan2(x, z) * 0.11)
    return {'base': CARD, 'pat': np.stack([u, v, np.ones(len(p)), np.full(len(p), 0.32)], axis=1)}


def paint_skirt(p, n):
    y = p[:, 1]
    n_ = len(p)   # team trim: drawn per pixel from the bind-pose y (pattern 6) so the band edge stays straight and crisp
    return {'base': SKIRT, 'mark': TEAM, 'd': np.full(n_, -0.01), 'pat': np.stack([np.full(n_, 0.521), np.full(n_, 0.0058), np.full(n_, 6.0), np.zeros(n_)], axis=1)}


def paint_sock(p, n):
    y = p[:, 1]
    return {'base': SOCK}


def paint_shoe(p, n):
    n_ = len(p)   # pattern 7: patent leather — one small hard highlight
    return {'base': SHOE, 'pat': np.stack([np.zeros(n_), np.zeros(n_), np.full(n_, 7.0), np.ones(n_)], axis=1)}


PARTS = [
    # name, sdf, (lo, hi), step, target tris (hero), paint, weights, line
    dict(name='head', sdf=head_sdf, lo=(-0.26, 0.94, -0.21), hi=(0.26, 1.38, 0.22), step=0.0022, tris=6000, paint=flat(FUR), wt='head', face=True),
    dict(name='earL', sdf=lambda P: ear_sdf_side(P, 1), lo=(0.02, 1.2, -0.1), hi=(0.29, 1.5, 0.1), step=0.0014, tris=1100, paint=paint_ear, wt='earL'),
    dict(name='earR', sdf=lambda P: ear_sdf_side(P, -1), lo=(-0.29, 1.2, -0.1), hi=(-0.02, 1.5, 0.1), step=0.0014, tris=1100, paint=paint_ear, wt='earR'),
    dict(name='hbow', sdf=head_bow_sdf, lo=(-0.03, 1.17, -0.08), hi=(0.3, 1.44, 0.2), step=0.0014, tris=1600, paint=flat('#ffffff', True), wt='head'),
    dict(name='blouse', sdf=blouse_sdf, lo=(-0.16, 0.66, -0.12), hi=(0.16, 1.01, 0.12), step=0.0025, tris=1600, paint=flat(BLOUSE), wt='torso'),
    dict(name='collar', sdf=collar_sdf, lo=(-0.1, 0.9, 0.02), hi=(0.1, 1.01, 0.13), step=0.0011, tris=800, paint=flat(BLOUSE), wt='chest'),
    dict(name='bbtn', sdf=buttons_sdf, lo=(-0.01, 0.77, 0.05), hi=(0.01, 0.93, 0.11), step=0.0008, tris=150, paint=flat(BTN_B), wt='torso', line=False),
    dict(name='cardigan', sdf=cardigan_sdf, lo=(-0.17, 0.64, -0.13), hi=(0.17, 1.02, 0.13), step=0.0018, tris=4600, paint=paint_cardigan, wt='cardigan'),
    dict(name='sleeves', sdf=sleeve_shell_sdf, lo=(-0.26, 0.53, -0.09), hi=(0.26, 1.0, 0.07), step=0.0018, tris=3200, paint=paint_cardigan, wt='sleeves'),
    dict(name='cbtn', sdf=card_buttons_sdf, lo=(0.02, 0.69, 0.06), hi=(0.08, 0.86, 0.15), step=0.0008, tris=160, paint=flat(BTN_C), wt='torso', line=False),
    dict(name='straps', sdf=straps_sdf, lo=(-0.13, 0.78, -0.14), hi=(0.13, 1.02, 0.12), step=0.0014, tris=1400, paint=flat('#ffffff', True), wt='straps'),
    dict(name='skirt', sdf=skirt_sdf, lo=(-0.23, 0.45, -0.2), hi=(0.23, 0.75, 0.2), step=0.0016, tris=5500, paint=paint_skirt, wt='skirt'),
    dict(name='legs', sdf=leg_sdf, lo=(-0.16, 0.06, -0.1), hi=(0.16, 0.72, 0.1), step=0.0025, tris=2400, paint=flat(FUR), wt='legs'),
    dict(name='socks', sdf=sock_sdf, lo=(-0.15, 0.06, -0.08), hi=(0.15, 0.32, 0.08), step=0.0018, tris=2200, paint=paint_sock, wt='legs'),
    dict(name='shoes', sdf=shoe_sdf, lo=(-0.16, 0.0, -0.1), hi=(0.16, 0.14, 0.2), step=0.0016, tris=2600, paint=paint_shoe, wt='feet'),
    dict(name='soles', sdf=sole_sdf, lo=(-0.16, -0.004, -0.1), hi=(0.16, 0.04, 0.2), step=0.0016, tris=900, paint=flat(SOLE), wt='feet'),
    dict(name='paws', sdf=paw_sdf, lo=(-0.25, 0.43, -0.06), hi=(0.25, 0.62, 0.07), step=0.0016, tris=1600, paint=flat(FUR), wt='paws'),
    dict(name='tail', sdf=tail_sdf, lo=(-0.06, 0.2, -0.36), hi=(0.33, 0.66, -0.02), step=0.002, tris=1600, paint=flat(FUR), wt='tail'),
    dict(name='tbow', sdf=tail_bow_sdf, lo=(0.1, 0.14, -0.36), hi=(0.38, 0.44, -0.14), step=0.0012, tris=1500, paint=flat('#ffffff', True), wt='tailbow'),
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
