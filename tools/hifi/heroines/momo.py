"""Momo (Shiba) — outfit A, over Chloe's locked v4c body / 93-bone rig (HERO=momo tools/hifi/chloe_asset.py).

Measured off skins/shiba/concepts/r2_2d/A008_momo_2d_turnaround.png (1280×720; front panel x 99…325, centre 201.8 px;
side panel 604…913, centre 756.9 px; 604 px = 1.45 m → 416.6 px/m; ground row 655) and her r2 README:
  head  crown 1.39, chin 1.05; front half-widths 0.188 (1.25), 0.195 (1.19), 0.212 at the cheek tufts (1.15), 0.176
        (1.09), 0.12 (1.05); side: back of the skull −0.132 (1.25) / −0.149 (1.15), face +0.19, nose tip +0.259 (1.17)
  ears  tall upright triangles to 1.465, outer edge near vertical at |x| 0.19, merged into the skull below 1.375; side:
        front edge z ≈ +0.11…0.13, back edge −0.074 (1.35) → tip; grey inner ear (team) with a cream tuft
  face  eyes (±0.077, 1.20), nose 1.12…1.167, open smile + tongue at 1.07…1.09, cream brow dots (±0.08, 1.272), cream
        muzzle / cheeks under the eyes, blush
  body  ringer tee (hem 0.755, short sleeves to 0.86, charcoal collar + cuff rings, paw badge on her left chest),
        charcoal pleated skort 0.75 → 0.535 (hem ±0.195), cream knee socks to 0.32 with a charcoal stripe, charcoal Mary
        Janes, grey bow clip on her RIGHT ear, charcoal straps, grey capsule tank on the back (0.73…0.99)
  tail  a fluffy curled ball behind the skort (side: z −0.30…−0.12, y 0.535…0.745), cream fringe, grey (team) tip
Team colour (user spec): inner ears + tail tip only; the fur stays natural orange / cream.
Her art faces right in the side / 3/4 views (camera on her right side): review renders use az −25 / −80."""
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
ORANGE = '#f6a55c'     # v2: the base that the engine's Neutral tone map shows as the sheet's lit fur (235,153,73)
CREAM = '#fff3dc'      # muzzle / cheeks / brows / tail fringe (sheet 254,239,216; the tone map caps it near 240)
TEAM_GREY = '#99918a'  # inner ears + tail tip: the sheet's neutral team slot (152,143,134)
TEE = '#fbf2e2'
CHAR = '#5a595c'       # sheet charcoal as lit (77,77,79; README #2e2b2a is its shadow): rings, skort, stripe, shoes
CHAR_FOLD = '#434245'
STRAP_C = '#3e3c3d'
BOW = '#5b5b5f'
SOCK_C = '#fbf2e2'
TANK_BODY = '#8e9195'; TANK_GLASS = '#c9cdd1'; TANK_RIM = '#5d6066'

C.FUR = ORANGE; C.INNER = TEAM_GREY
C.BLOUSE = TEE; C.SKIRT = CHAR; C.SOCK = SOCK_C; C.SHOE = CHAR; C.SOLE = '#3a3634'

# ------------------------------------------------------------------------------------------------ head
HEAD_C = V(0.0, 1.215, 0.02)


def _snout(P):
    """Short rounded muzzle: a lower top above the nose (sheet side view: +0.17 @ 1.18, a clear stop under the eyes), the
    full round underside / nose as v1."""
    c = np.array([0.0, 1.142, 0.185])
    q = P - c
    r = np.stack(np.broadcast_arrays(0.068, np.where(q[..., 1] > 0, 0.04, 0.052), 0.075), -1)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def head_sdf(P):
    d = ellipsoid(P, (0.0, 1.235, 0.0215), (0.188, 0.152, 0.1585))         # round skull: crown 1.387, forehead +0.18
    d = smin(d, ellipsoid(P, (0.0, 1.17, -0.03), (0.15, 0.10, 0.14)), 0.04)  # full round back of the head (−0.17 @ 1.17)
    for s in (1, -1):
        d = smin(d, ellipsoid(P, (0.115 * s, 1.145, 0.05), (0.10, 0.068, 0.11)), 0.035)    # cheeks: widest at 1.15
        # cheek fur tufts (the sheet's two flicks a side at 1.15 / 1.10)
        d = smin(d, round_cone(P, V(0.172 * s, 1.158, 0.03), V(0.214 * s, 1.15, 0.02), 0.03, 0.006), 0.012)
        d = smin(d, round_cone(P, V(0.162 * s, 1.11, 0.05), V(0.198 * s, 1.098, 0.04), 0.026, 0.005), 0.012)
    d = smin(d, ellipsoid(P, (0.0, 1.10, 0.06), (0.12, 0.05, 0.12)), 0.03)    # under-jaw (chin 1.05)
    d = smin(d, ellipsoid(P, (0.0, 1.09, 0.03), (0.165, 0.05, 0.12)), 0.03)   # low cheek fur: ±0.158 @ 1.07, ±0.12 @ 1.05
    d = smin(d, _snout(P), 0.035)                                             # snout: nose tip +0.26 @ 1.15, short top
    d = smin(d, ellipsoid(P, (0.0, 1.012, 0.055), (0.07, 0.028, 0.052)), 0.04)   # throat fluff under the chin (side: +0.1 @ 1.01)
    d = smin(d, ellipsoid(P, (0.0, 1.078, 0.158), (0.064, 0.038, 0.074)), 0.025)  # lower jaw under the smile (+0.2 @ 1.06)
    return d


# ------------------------------------------------------------------------------------------------ ears
C.EAR_A = (0.02, 1.345)     # inner base (runs into the crown)
C.EAR_B = (0.212, 1.29)     # outer base (the head side carries up into the near-vertical outer edge)
C.EAR_T = (0.163, 1.468)    # tip
C.EAR_R = 0.02
# side: the sheet draws both ears offset (near ear z −0.09…0.0, far ear 0.0…+0.13); one physical cone between them
_ZF = ([1.25, 1.33, 1.39, 1.43, 1.47], [0.085, 0.07, 0.056, 0.045, 0.03])          # ear front edge
_ZB = ([1.25, 1.33, 1.39, 1.43, 1.455, 1.475], [-0.1, -0.072, -0.05, -0.03, -0.012, 0.012])   # back edge → tip


def ear_zfront(y): return np.interp(y, *_ZF)
def ear_zback(y): return np.interp(y, *_ZB)


def ear_sdf_side(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    zf, zb = ear_zfront(y), ear_zback(y)
    d = smax(C.ear_front2d(x, y), np.maximum(z - zf, zb - z), 0.01)
    cav = smax(C.ear_front2d(x, y, 0.016), zf - 0.016 - z, 0.006)          # inner-ear cup in the front face
    return smax(d, -cav, 0.005)


def ear_solid(P, s):
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    return smax(C.ear_front2d(x, y), np.maximum(z - ear_zfront(y), ear_zback(y) - z), 0.01)


# ------------------------------------------------------------------------------------------------ arms / legs / tail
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


# v3 legs (sheet): front width 0.133 thigh → 0.108 knee → 0.11 calf (sock) → 0.088 ankle (sock), the inner edges
# receding (gap 0.04 → 0.10); side depth 0.11 → 0.098 → 0.08 → 0.06, the thighs leaning a little forward. v2's capsule
# chain interpolated its radii linearly (straight cone sides = parallel columns): v3 is a smooth tube: a monotone-spline
# radius r(y) (front half-width), a curved axis (x, z by height) and an elliptical section (depth / width = LEG_KZ)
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


TAIL_BALL = (V(0.03, 0.645, -0.212), V(0.086, 0.105, 0.094))    # side: z −0.31…−0.12, y 0.54…0.75; a little to her left
# the cage tube's path runs THROUGH the ball, front to back, so its rings sweep the ball like latitude rings (a path that
# ends inside the ball collapses the rings → stretched UVs and smeared paint); the field is root chain + ball
TAIL = [V(0.0, 0.63, -0.15), V(0.012, 0.632, -0.17), V(0.022, 0.64, -0.195), V(0.03, 0.645, -0.225), V(0.033, 0.647, -0.255),
        V(0.035, 0.648, -0.28)]
TAIL_R = [0.042, 0.05, 0.06, 0.06, 0.06, 0.06]


def tail_sdf(P):
    return smin(chain(P, TAIL[:3], TAIL_R[:3], 0.035), ellipsoid(P, *TAIL_BALL), 0.03)


# ------------------------------------------------------------------------------------------------ tee (ringer)
# rows (y, half-width x, front z, back z): round chibi chest / belly (side: front +0.155, tank side −0.105), narrow
# enough between the arms (front: arms' inner edge ≈ ±0.136 at the hem)
# v2: the front is a rounded curve (side view: tummy 0.83, chest up to the collar), not a flat slab
# v3 (sheet): no parallel sides: a narrow round belly (front ±0.12, side front 0.141 → chest 0.15), shoulders sloping
# down from the collar into the sleeves (~35°), a domed top side-on, and a curved hem (low at the front / back centre,
# rising 1.4 cm to rounded side corners)
TEE_ROWS = [(0.748, 0.118, 0.137, -0.098), (0.758, 0.121, 0.140, -0.102), (0.775, 0.122, 0.142, -0.105),
            (0.80, 0.119, 0.143, -0.108), (0.83, 0.118, 0.145, -0.110), (0.855, 0.121, 0.148, -0.110),
            (0.875, 0.128, 0.150, -0.108), (0.895, 0.140, 0.150, -0.105), (0.915, 0.152, 0.147, -0.101),
            (0.935, 0.157, 0.140, -0.096), (0.952, 0.151, 0.130, -0.090), (0.966, 0.137, 0.118, -0.083),
            (0.978, 0.119, 0.104, -0.075), (0.988, 0.099, 0.089, -0.066), (0.996, 0.079, 0.073, -0.058),
            (1.002, 0.062, 0.058, -0.053), (1.006, 0.053, 0.052, -0.050)]       # back: a soft curve, not a wall
_TY = np.array([r[0] for r in TEE_ROWS])
HEM_LIFT = 0.014      # v3: the hem's sides sit this much above its front / back centre


TEE_K = 2.2       # superellipse exponent of the tee rows (v3: rounder than v2's 2.4 — no box corners in 3/4)


def tee_axes(y):
    return [np.interp(y, _TY, [r[k] for r in TEE_ROWS]) for k in (1, 2, 3)]


def tee_sdf(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax, zf, zb = tee_axes(y)
    zc = (zf + zb) / 2; az = (zf - zb) / 2
    r = (np.abs(x / ax) ** TEE_K + np.abs((z - zc) / az) ** TEE_K) ** (1 / TEE_K)     # same superellipse as the rows
    d = (r - 1) * np.minimum(ax, az)
    return np.maximum(d, np.maximum(_TY[0] - y, y - _TY[-1]))


def tee(nu=64, nrow=34):
    from scipy.interpolate import PchipInterpolator
    th = np.linspace(0, TAU, nu, endpoint=False)
    T = np.array(TEE_ROWS); f = PchipInterpolator(T[:, 0], T[:, 1:], axis=0)     # smooth, monotone between the rows
    ys = T[0, 0] + (T[-1, 0] - T[0, 0]) * (1 - np.cos(np.linspace(0, np.pi, nrow))) / 2   # denser at hem and collar
    rows = []
    for y in ys:
        ax, zf, zb = f(y)
        zc = (zf + zb) / 2; az = (zf - zb) / 2
        # a squarer superellipse at the belly (the sheet's tee is round, not an egg)
        c, s_ = np.cos(th), np.sin(th)
        k = TEE_K
        ex = np.sign(s_) * np.abs(s_) ** (2 / k); ez = np.sign(c) * np.abs(c) ** (2 / k)
        lift = HEM_LIFT * np.abs(ex) ** 1.6          # curved hem: already +5 mm at x = ±0.06 (sheet), +14 mm at the sides
        w = np.clip((0.79 - y) / (0.79 - T[0, 0]), 0, 1) ** 1.5      # … fading out by 0.79
        rows.append(np.stack([ex * ax, y + lift * w, zc + ez * az], -1))
    return CC.piece('blouse', np.array(rows), close_u=True, thick=0.003, mat='blouse')


SLEEVE_R = [0.046, 0.055, 0.0615, 0.064]    # v3: bell cap sleeves: slim off the sloped shoulder, flaring to the cuff
SLEEVE_END = 0.857          # cuff height (sheet: 0.86)


def short_sleeve(s, nu=40):
    """Short set-in sleeve: from inside the tee's shoulder down the arm to the cuff at y ≈ 0.86 (cuff ring painted)."""
    A0 = C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.3
    A = [A0, C.ARM[s][0], C.ARM[s][1]]
    path = CC.resample(A, 40)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    iend = np.searchsorted(-path[:, 1], -SLEEVE_END)
    L = seg[min(iend, len(seg) - 1)]
    stations = list(np.linspace(0, L - 0.012, 12)) + [L - 0.007, L - 0.003, L]
    rows = []
    for st in stations:
        c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
        i = min(np.searchsorted(seg, st), len(path) - 1)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a, b = CC.frame_from(tg, (0, 0, 1.0))
        if s < 0: a = -a
        t = st / L
        r = np.interp(t, [0, 0.4, 0.85, 1.0], SLEEVE_R) + 0.0015 * sstep(L - 0.006, L, st)    # soft rolled cuff lip
        D = np.cos(th := np.linspace(0, TAU, nu, endpoint=False))[:, None] * a + np.sin(th)[:, None] * b
        rows.append(c + D * r)
    return CC.piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.004, mat='blouse')


# ------------------------------------------------------------------------------------------------ skort
SK_TOP, SK_HEM = 0.75, 0.563      # v3: SK_HEM = the hem at the sides; the front / back centres drop to 0.523 (U hem)
SK_N = 14


def skort_R(y, th):
    """Pleated skort: round waist ring under the tee hem, quick flare, full rounded fall to the hem (±0.195)."""
    t = np.clip((SK_TOP - y) / (SK_TOP - SK_HEM), 0, 1)
    R = 0.124 + (0.196 - 0.124) * (0.82 * (1 - (1 - t) ** 2.1) + 0.18 * t ** 2)
    R = R * (1 - 0.05 * sstep(0.59, SK_HEM - 0.004, y))     # v3: hem corners roll in (front: ±0.193 @ 0.58 → 0.184 @ 0.56)
    f = (th / TAU * SK_N + 0.5) % 1.0
    u = np.clip(1 - np.abs(f - 0.5) / 0.07, 0, 1)
    pf = ((f + 0.5) % 1.0 - 0.5)
    R = R * (1 + 0.006 * np.cos(np.clip(pf / 0.43, -1, 1) * np.pi / 2)) - (0.002 + 0.009 * t) * u * u * sstep(0.0, 0.25, t)
    kz = 0.90 - 0.08 * t                  # v3: depth grows with the flare (sheet side: front 0.139 → 0.175, back −0.095 → −0.135)
    zc = 0.025 - 0.0 * t
    return R, kz, zc, t


def skort():
    us = np.array([(k + f) / SK_N for k in range(SK_N) for f in CC.PLEAT_F])
    # v3: starts at 0.768, tucked under the tee's lifted hem sides (0.762): no fur gap at the waist
    ys = [0.768, 0.758, 0.75, 0.742, 0.735, 0.722, 0.70, 0.685, 0.67, 0.655, 0.64, 0.625, 0.61, 0.598, 0.588, 0.58, 0.574,
          0.568, 0.563]
    rows = []
    th = (us * SK_N - 0.5) * TAU / SK_N
    pf = ((th / TAU * SK_N + 0.5) % 1.0 + 0.5) % 1.0 - 0.5       # −0.5 … 0.5 across a pleat panel, 0 at its middle
    for y in ys:
        tt = np.clip((0.70 - y) / (0.70 - SK_HEM), 0, 1)
        # v3 U hem (sheet front: 0.523 at the centre → 0.559 at x ±0.18 ≈ 0.04·sin²) + scallops: each panel bows down 4.5 mm
        yy = y - (0.04 * np.cos(th) ** 2 + 0.0045 * np.cos(np.clip(pf / 0.5, -1, 1) * np.pi / 2) ** 2) * tt ** 2
        R, kz, zc, _ = skort_R(yy, th)
        rows.append(np.stack([np.sin(th) * R, yy, zc + np.cos(th) * R * kz], -1))
    return CC.piece('skirt', np.array(rows), close_u=True, thick=0.0045, mat='skirt')


def sock(s, nu=24):
    pts = C.LEG[s]
    ys = [SOCK_TOP, SOCK_TOP - 0.005, 0.31, 0.30, 0.288, 0.28, 0.272, 0.26, 0.245, 0.23, 0.215, 0.2, 0.185, 0.17, 0.155,
          0.14, 0.125, 0.112, 0.1, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(CC.ring_cast(sock_sdf, c, nu, tmax=0.12))
    return CC.piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


SHOE_SCALE = V(1.12, 0.95, 0.93)       # v2 slim Mary Janes: side length 0.235, low vamp (v1 1.18 / 1.08 / 1.14 was chunky)


def shoes():
    out = []
    for s in (1, -1):
        for pc in (CC.shoe(s), CC.shoe_strap(s), CC.shoe_button(s), CC.sole(s)):
            o = V(0.086 * s, 0.0, 0.02)
            pc['v'] = o + (pc['v'] - o) * SHOE_SCALE + V(0.005 * s, 0, 0)      # v3: under the ankle (x 0.091)
            out.append(pc)
    return out


# ------------------------------------------------------------------------------------------------ bow clip / straps / tank
def _head_and_ears(P): return smin(head_sdf(P), smin(ear_solid(P, 1), ear_solid(P, -1), 0.01), 0.015)


def _surface(f, o, d):
    from chloe_model import raycast
    d = nrm(d); return raycast(f, np.array([o]), np.array([d]), tmax=0.5)[0]


_bn = nrm(V(-0.72, 0.12, 0.68))                     # faces out-front: full bow in both the front and side views
_up = V(0.0, 1.0, 0.0)
_w0 = nrm(np.cross(_up, _bn))
_a = math.radians(-22)                               # loops tilted, the outer loop lower (front view)
_bw = nrm(_w0 * math.cos(_a) + np.cross(_bn, _w0) * math.sin(_a))
HBOW_F = (_bw, np.cross(_bn, _bw), _bn)
HBOW_O = None   # set in apply() (seated on the skull / ear base under the front-view knot (−0.176, 1.289))
HBOW_SCALE = 0.5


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


TANK_C = V(0.0, 0.862, -0.148); TANK_H = 0.125; TANK_R = 0.062


def tank(nu=16):
    """Grey capsule backpack tank (sheet side view 0.73…0.99, z −0.10…−0.19). The engine keeps its procedural tank."""
    c = TANK_C; h = TANK_H; r = TANK_R
    rows = []
    prof = [(-h, 0.0), (-h + 0.004, 0.6), (-h + 0.014, 0.85), (-h + 0.035, 1.0), (h - 0.035, 1.0), (h - 0.014, 0.85), (h - 0.004, 0.6), (h, 0.0)]
    th = np.linspace(0, TAU, nu, endpoint=False)
    for y, f in prof:
        rr = max(r * f, 1e-4)
        rows.append(c + np.stack([np.sin(th) * rr, np.full(nu, y), np.cos(th) * rr * 0.75], -1))
    pc = CC.piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], c + V(0, -h, 0), c + V(0, h, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    return pc


def all_pieces():
    P = [tee(), short_sleeve(1), short_sleeve(-1), skort(), sock(1), sock(-1)] + shoes()
    P += CC.bow('hbow', C.HBOW_O, C.HBOW_F, HBOW_SCALE) + straps() + [tank()]
    return P


# ------------------------------------------------------------------------------------------------ paint
CREAM_TOP = ([0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.19, 0.21],
             [1.178, 1.175, 1.164, 1.152, 1.152, 1.165, 1.169, 1.172, 1.167, 1.15, 1.135, 1.13])
# side view (az −80: h = 0.985 z + 0.174 x, the near cheek at x ≈ −0.17): the cream's back edge sits at z ≈ +0.03
# behind the cheek (1.08…1.13), forward again under the jaw and down the throat
CREAM_BACK = ([0.96, 0.98, 1.0, 1.02, 1.04, 1.06, 1.08, 1.10, 1.13, 1.15, 1.17],
              [0.11, 0.10, 0.095, 0.07, 0.072, 0.057, 0.038, 0.03, 0.033, 0.052, 0.08])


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
    def soft(d, w=0.0012): return np.clip(d / w + 0.5, 0, 1)        # signed distance (+ inside) → coverage
    inner = reg == -2

    # ---- body: orange fur; cream muzzle / cheeks / throat; cream brow dots
    b = is_('body')
    put(b, ORANGE)
    head = b & ((reg == RG.index('head')) | (reg == RG.index('neck')) | (reg == RG.index('torso')))
    ax_ = np.abs(x)
    # v2, measured on the 4096 px guide sheet. Front: the cream's top edge is a soft wave — up to the nose top at the
    # centre (1.178), down under the eyes (1.152), up again into the cheek puffs beside them (1.172 @ ±0.14), then down
    # the face edge. Side: from the muzzle back over the cheek to z ≈ −0.027 (1.10…1.13), forward again down the throat.
    m_top = np.interp(ax_, CREAM_TOP[0], CREAM_TOP[1]) - y
    m_z = z - np.interp(y, CREAM_BACK[0], CREAM_BACK[1])
    rr = 0.02                                                     # rounded corner where the top edge meets the back edge
    cream = rr - np.hypot(np.maximum(rr - m_top, 0), np.maximum(rr - m_z * 0.5, 0))
    put(head & (y > 0.94), CREAM, soft(cream))
    for s in (1, -1):        # brow dots: (±0.062, 1.268), 0.04 × 0.03
        e = ((x - 0.062 * s) / 0.0195) ** 2 + ((y - 1.268) / 0.0135) ** 2
        put(b & (z > 0.08), CREAM, soft((1 - e) * 0.008))
    # ---- inner ears: team grey (+ team mask); cream tuft at the inner base
    for s, rn in ((1, 'earL'), (-1, 'earR')):
        e = b & (np.sign(x) == s) & (reg != RG.index('torso'))
        m = C.ear_mark(Pk, s)
        m = np.minimum(m, (nrm_[..., 2] - 0.2) * 0.02)
        (ax0, ay0), (bx0, by0) = C.EAR_A, C.EAR_B
        yb = ay0 + (x * s - ax0) * (by0 - ay0) / (bx0 - ax0)
        m = np.minimum(m, y - yb - 0.035)
        a = soft(m) * e
        put(e, TEAM_GREY, a); team[e] = np.maximum(team[e], (a[e] > 0.5).astype(float))
        tuft = 1 - (((x * s - 0.122) / 0.024) ** 2 + ((y - 1.362) / 0.02) ** 2)
        put(e, CREAM, soft(np.minimum(tuft * 0.006, m)))
    # ---- tail: cream underside / outer fringe, team-grey tip on the upper back of the curl
    tl = b & (reg == RG.index('tail'))
    c0, rad = TAIL_BALL
    q = (Pk - c0) / rad
    up_back = q @ nrm(V(0.15, 0.75, -0.65))
    under = -q[..., 1] * 0.8 + q[..., 2] * -0.25
    put(tl, CREAM, soft((under - 0.35) * 0.02, 0.003))
    tip = tl & (up_back > 0.3)
    put(tl, TEAM_GREY, soft((up_back - 0.3) * 0.03, 0.003)); team[tip] = 1.0
    # ---- tee: cream; charcoal collar ring + cuff rings; black paw badge on her left chest
    te = is_('blouse')
    put(te, TEE)
    put(te & (y > 0.982), CHAR, soft(y - 0.984, 0.0008))
    sl = te & (tee_sdf(Pk) > 0.0025) & (np.abs(x) > 0.1)          # sleeve (off the tee body): cuff ring
    put(sl, CHAR, soft(SLEEVE_END + 0.017 - y, 0.0008))
    bd = te & (z > 0.05)
    pc = V(0.072, 0.888)
    def dot(cx, cy, rx, ry): return 1 - (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    pad = dot(pc[0], pc[1] - 0.004, 0.012, 0.0095)
    for dx, dy in ((-0.0125, 0.012), (-0.0045, 0.019), (0.0045, 0.019), (0.0125, 0.012)):
        pad = np.maximum(pad, dot(pc[0] + dx, pc[1] + dy, 0.0045, 0.0055))
    put(bd, CHAR, soft(pad * 0.004, 0.0009))
    shade[te & inner] = 1.0
    # ---- skort: charcoal, darker pleat folds, waistband line
    sk = is_('skirt'); put(sk, CHAR)
    th = np.arctan2(x, z - 0.025)
    f = (th / TAU * SK_N + 0.5) % 1.0
    fold = np.clip(1 - np.abs(f - 0.5) / 0.05, 0, 1) * sstep(0.735, 0.70, y)
    put(sk, CHAR_FOLD, fold * 0.8)
    put(sk, '#4a4644', CP._line(y - 0.728, 0.0008))
    shade[sk & inner] = 1.0
    # ---- socks: cream, charcoal stripe, top fold line
    so = is_('sock'); put(so, SOCK_C)
    put(so, CHAR, soft(np.minimum(y - STRIPE[0], STRIPE[1] - y), 0.0008))
    put(so, '#e4dccd', CP._line(y - (SOCK_TOP - 0.012), 0.0008))
    shade[so & inner] = 1.0
    # ---- shoes (patent charcoal), soles
    sh = is_('shoe'); put(sh, CHAR); patent[sh & ~inner] = 1.0
    put(sh & inner, '#1b1a19')
    put(is_('sole'), C.SOLE)
    # ---- bow clip (grey, not team), straps (charcoal), tank (grey capsule + glass window on the back)
    hb = is_('hbow'); put(hb, BOW)
    if hb.any():
        Wb, Ub, Nb = C.HBOW_F
        L = (Pk - C.HBOW_O) @ np.array([Wb, Ub, Nb]).T / HBOW_SCALE
        k = np.clip(1 - (np.abs(np.abs(L[..., 0]) - 0.022)) / 0.0018, 0, 1) * (np.abs(L[..., 1]) < 0.03)
        shade[hb] = np.maximum(shade[hb], k[hb])
    put(is_('strap'), STRAP_C)
    tk = is_('tank'); put(tk, TANK_BODY)
    gl = tk & (z < TANK_C[2] - 0.02) & (np.abs(y - TANK_C[1]) < TANK_H - 0.03)
    put(gl, TANK_GLASS)
    put(tk & (np.abs(np.abs(y - TANK_C[1]) - (TANK_H - 0.03)) < 0.004), TANK_RIM)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


# ------------------------------------------------------------------------------------------------ apply
def apply():
    global HBOW_O
    C.head_sdf = head_sdf
    C.HEAD_C = HEAD_C; CM.HEAD_C = HEAD_C
    CM.head_v4 = head_sdf
    C.ear_zfront = ear_zfront; C.ear_sdf_side = ear_sdf_side; CM.ear_solid = ear_solid
    CM.ARM_REF_R = ARM_REF_R; CM.paw_ref = paw_ref
    C.ARM = {1: list(ARM_PTS), -1: [p * V(-1, 1, 1) for p in ARM_PTS]}; CM.ARM_REF_PTS = list(ARM_REF_PTS); CM.ARM_PATH = list(ARM_PATH)
    CM.TAIL_COLS = (14, 18); CM.TAIL_STEP = 0.016        # v2: 12 round the tail tube (was 8) and denser rings: a round ball
    CS.LEG_RS = LEG_RS; C.LEG = LEG; CS.LEG_PTS = LEG_PTS; C.leg_sdf = leg_sdf      # v3 elliptical tapered legs
    C.sock_sdf = sock_sdf
    C.TAIL = TAIL; C.TAIL_R = TAIL_R; C.tail_sdf = tail_sdf
    CM.TAIL_LEAD = [V(0.0, 0.665, -0.098), V(0.0, 0.645, -0.122)]
    C.HBOW_F = HBOW_F
    o = _surface(_head_and_ears, V(-0.02, 1.29, -0.005), V(-1.0, 0.0, 0.0))
    HBOW_O = o + _bn * 0.012
    C.HBOW_O = HBOW_O
    # face: atlas window y 1.05…1.25 (src/game/heroine-face.js FACE_SPEC.momo win.y0)
    C.FACE = dict(x0=-0.2, x1=0.2, y0=1.05, y1=1.25, zmin_n=0.18)
    C.FACE_EYE = dict(x=0.083, y=1.197, rx=0.035, ry=0.039)                     # = FACE_SPEC.momo.eye (v2)
    C.FACE_MOUTH = dict(x=0.0, y=1.088, rx=0.066, ry=0.042, half_w=0.062, cover=CREAM)
    CP.paint = paint


def game_inset(P, N, keys):
    """Game LOD body vertices hidden under the face decal (front of the face window) or inside the socks: 3–4 mm in."""
    F = C.FACE
    face = (keys == 'head') & (N[:, 2] > F['zmin_n']) & (P[:, 0] > F['x0']) & (P[:, 0] < F['x1']) & (P[:, 1] > F['y0']) & (P[:, 1] < F['y1'])
    sock = (keys == 'legs') & (P[:, 1] < SOCK_TOP - 0.004) & (P[:, 1] > 0.08)
    return np.where(face, 0.003, 0.0) + np.where(sock, 0.004, 0.0)


def asset(G):
    """chloe_asset.py table overrides (called with its globals once they are defined)."""
    G['GROUPS'] = [('tee', ('blouse', 'sleeve')), ('skirt', ('skirt',)), ('socks', ('sock',)),
                   ('shoes', ('shoe', 'strap_shoe', 'sbtn', 'sole')), ('hbow', ('hbow',)), ('straps', ('strapL', 'strapR')),
                   ('tank', ('tank',))]
    G['TOPS'] = ('tee',)
    G['SKIRT_W'] = (SK_TOP, 0.53)      # weights ramp hips → thighs down to the lowest (front / back) hem
    G['MAT_COL'].update(body=ORANGE, blouse=TEE, skirt=CHAR, sock=SOCK_C, shoe=CHAR, hbow=BOW, strap=CHAR, tank=TANK_BODY)
    G['DENSITY_PART'].update(blouse=1.0, hbow=0.8)
    G['VIEWS'] = dict(front=0, q34=-25, side=-80, back=180)        # her art faces right (camera on her right side)
    G['POSE_VIEWS'] = dict(front=0, q34=-35, side=-80)
    G['GAME_INSET'] = game_inset
    G['TOON_DISPLAY'] = 'neutral'      # v2: review renders through the engine's tone map (base colours as the game shows them)


apply()
