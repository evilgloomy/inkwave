"""Chloe outfit A — authored quad cages (pure numpy, kid space: +Y up, +Z front, +X her left).

Every mesh is built as explicit vertex rings + quads (loops placed where the art has its edges and the rig bends:
shoulders, elbows, wrists, hips, knees, ankles, neck, around the eyes / mouth), so the result is a real edge-loop
topology, not a surface extracted from a field. The approved v3 shapes (tools/hifi/chloe.py) are used only the way a
sculpt is used for retopology: each ring is placed by casting rays onto that reference, and the subdivided mesh is
conformed to it (tools/hifi/chloe_asset.py). Pieces share vertices where they join, so the body is one watertight
manifold: torso + neck + head + ears, arms + mitten paws, legs, tail.

Mesh = dict(v=(n,3) float, f=list of index tuples (quads, a few tris), tag=(n,) region name)."""
import math
import numpy as np
import chloe as C
import chloe_soft  # noqa: F401 — v4b soft shapes patched into chloe's fields

V = C.V
TAU = 2 * math.pi


# ------------------------------------------------------------------------------------------------ helpers
def raycast(f, O, D, tmax=0.45, n=120, it=24):
    """First exit of rays O + tD (O inside f < 0) from the surface f = 0. Vectorised; O, D (m, 3)."""
    O = np.asarray(O, float); D = np.asarray(D, float)
    D = D / np.linalg.norm(D, axis=-1, keepdims=True)
    t = np.linspace(0, tmax, n)
    P = O[:, None, :] + t[None, :, None] * D[:, None, :]
    val = f(P.reshape(-1, 3)).reshape(len(O), n)
    out = val > 0
    i1 = np.where(out.any(1), out.argmax(1), n - 1)
    lo = t[np.maximum(i1 - 1, 0)]; hi = t[i1]
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        o = f(O + mid[:, None] * D) > 0
        hi = np.where(o, mid, hi); lo = np.where(o, lo, mid)
    return O + (0.5 * (lo + hi))[:, None] * D


def project(f, P, it=10, h=1e-4, step=1.0):
    """Newton-project points onto f = 0 along the numeric gradient (vectorised)."""
    P = np.array(P, float)
    E = np.eye(3) * h
    for _ in range(it):
        d = f(P)
        g = np.stack([(f(P + e) - f(P - e)) / (2 * h) for e in E], -1)
        gg = np.maximum((g * g).sum(-1, keepdims=True), 1e-9)
        P = P - step * d[:, None] * g / gg
    return P


def frame_from(t, ref=(0, 0, 1.0)):
    t = t / np.linalg.norm(t); a = np.cross(ref, t)
    if np.linalg.norm(a) < 1e-6: a = np.cross((1.0, 0, 0), t)
    a /= np.linalg.norm(a); b = np.cross(t, a)
    return a, b


class Builder:
    def __init__(self):
        self.v = []; self.f = []; self.tag = []; self.seams = []

    def seam_loop(self, L, closed=True):
        n = len(L)
        for k in range(n if closed else n - 1): self.seams.append((int(L[k]), int(L[(k + 1) % n])))

    def seam_col(self, rings, k):
        for a, b in zip(rings[:-1], rings[1:]): self.seams.append((int(a[k]), int(b[k])))

    def add(self, P, tag):
        P = np.atleast_2d(np.asarray(P, float)); i0 = len(self.v)
        self.v.extend(P.tolist()); self.tag.extend([tag] * len(P))
        return np.arange(i0, i0 + len(P))

    def quad(self, a, b, c, d): self.f.append((int(a), int(b), int(c), int(d)))

    def band(self, A, B, closed=True):
        """Quads between two index rings of equal length."""
        n = len(A)
        for k in range(n if closed else n - 1):
            k1 = (k + 1) % n
            self.quad(A[k], A[k1], B[k1], B[k])

    def grid_cap(self, ring, interior_fn, w, h, tag):
        """Close a ring of 2(w+h) indices with a w × h quad grid. ring runs round the patch boundary starting at
        grid corner (0, 0) along +u. interior_fn(u, v) → 3D point for interior grid nodes (u in 0..w, v in 0..h)."""
        assert len(ring) == 2 * (w + h), (len(ring), w, h)
        G = -np.ones((w + 1, h + 1), int)
        k = 0
        for u in range(w): G[u, 0] = ring[k]; k += 1
        for v in range(h): G[w, v] = ring[k]; k += 1
        for u in range(w, 0, -1): G[u, h] = ring[k]; k += 1
        for v in range(h, 0, -1): G[0, v] = ring[k]; k += 1
        for u in range(1, w):
            for v in range(1, h):
                G[u, v] = self.add(interior_fn(u, v, G), tag)[0]
        for u in range(w):
            for v in range(h):
                self.quad(G[u, v], G[u + 1, v], G[u + 1, v + 1], G[u, v + 1])
        return G

    def mesh(self):
        """Compact (drop vertices no face uses) and return the mesh."""
        used = sorted({i for f in self.f for i in f}); remap = -np.ones(len(self.v), int); remap[used] = np.arange(len(used))
        seams = [(int(remap[a]), int(remap[b])) for a, b in self.seams if remap[a] >= 0 and remap[b] >= 0]
        return dict(v=np.array(self.v)[used], f=[tuple(int(remap[i]) for i in f) for f in self.f], tag=np.array(self.tag)[used],
                    remap=remap, seams=seams)


def coons(G, u, v, P):
    """Bilinear-blended (Coons) interior point of a grid from its boundary nodes (P = vertex array)."""
    w, h = G.shape[0] - 1, G.shape[1] - 1
    s, t = u / w, v / h
    L, R, B, T = P[G[0, v]], P[G[w, v]], P[G[u, 0]], P[G[u, h]]
    c00, c10, c01, c11 = P[G[0, 0]], P[G[w, 0]], P[G[0, h]], P[G[w, h]]
    return (1 - s) * L + s * R + (1 - t) * B + t * T - ((1 - s) * (1 - t) * c00 + s * (1 - t) * c10 + (1 - s) * t * c01 + s * t * c11)


def tube(B, loop, path, sdf, tag, n_seg=None, cap=None, twist_ref=(0, 0, 1.0), blend=2, radius=None, rings_out=None):
    """Sweep a tube from an existing index loop along path (list of points, path[0] ≈ loop centroid).
    Each new ring keeps the loop's angular layout (transported frame) and its radii come from ray casts onto `sdf`
    (or a fixed `radius`). The first `blend` rings ease from the loop's own shape. Returns the last ring."""
    P = np.array(B.v)
    L = P[loop]; c0 = L.mean(0)
    path = [c0] + [np.asarray(p, float) for p in path]
    t0 = path[1] - path[0]
    a, b = frame_from(t0, twist_ref)
    rel = L - c0
    ang = np.arctan2(rel @ b, rel @ a)
    prev = loop; tg_prev = t0 / np.linalg.norm(t0)
    if rings_out is not None: rings_out.append(list(loop))
    for i in range(1, len(path)):
        c = path[i]
        tg = (path[min(i + 1, len(path) - 1)] - path[i - 1]); tg /= np.linalg.norm(tg)
        # parallel transport of (a, b) from tg_prev to tg
        ax = np.cross(tg_prev, tg); s = np.linalg.norm(ax)
        if s > 1e-8:
            ax /= s; th = math.atan2(s, tg_prev @ tg)
            def rot(x): return x * math.cos(th) + np.cross(ax, x) * math.sin(th) + ax * (ax @ x) * (1 - math.cos(th))
            a, b = rot(a), rot(b)
        tg_prev = tg
        D = np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b
        if radius is not None:
            r = radius(i) if callable(radius) else radius
            Q = c + D * r
        else:
            Q = raycast(sdf, np.tile(c, (len(D), 1)), D, tmax=0.2)
        if i <= blend:   # ease out of the loop's own shape
            k = i / (blend + 1)
            Lr = np.linalg.norm(rel, axis=1, keepdims=True)
            Q = (1 - k) * (c + D * Lr) + k * Q
        R = B.add(Q, tag)
        B.band(prev, R)
        prev = R
        if rings_out is not None: rings_out.append(list(R))
    if cap == 'grid8':                     # n/4 × n/4 Coons cap (8 → 2 × 2, 16 → 4 × 4)
        assert len(prev) % 4 == 0
        end = path[-1] + (path[-1] - path[-2]) / max(np.linalg.norm(path[-1] - path[-2]), 1e-9) * 0.01
        Pc = np.array(B.v)
        def ifn(u, v, G):
            Pc2 = np.array(B.v)
            q = coons(G, u, v, Pc2)
            if sdf is not None:
                dirn = q - path[-1]; dirn /= np.linalg.norm(dirn)
                q = raycast(sdf, path[-1][None], dirn[None], tmax=0.2)[0]
            return q
        B.grid_cap(list(prev), ifn, len(prev) // 4, len(prev) // 4, tag)
    return prev


# ------------------------------------------------------------------------------------------------ references
def body_ref(P):
    return C.smin(C.torso_core(P, neck=True), C.leg_sdf(P), 0.02)


# v4c: the arm root tucks 1.4 cm lower into the torso (it poked above the cardigan shoulder). A heroine with bare fur
# arms (heroines/<hero>.py) sets fuller ARM_REF_R.
# arm tube path of the cage (her left; mirrored), shoulder hole → into the paw (a heroine module may replace it)
ARM_PATH = [V(0.145, 0.885, -0.014), V(0.158, 0.84, -0.016), V(0.165, 0.785, -0.019), V(0.17, 0.736, -0.022),
            V(0.174, 0.69, -0.02), V(0.178, 0.64, -0.016), V(0.182, 0.592, -0.011), V(0.184, 0.56, -0.007),
            V(0.186, 0.53, -0.002), V(0.188, 0.5, 0.0), V(0.188, 0.474, 0.0)]
ARM_REF_PTS = [V(0.118, 0.876, -0.012), V(0.15, 0.85, -0.016), V(0.17, 0.736, -0.022), V(0.178, 0.64, -0.016), V(0.183, 0.572, -0.01)]
ARM_REF_R = [0.03, 0.027, 0.025, 0.024, 0.024]


def arm_ref(s):
    pts = [p * V(s, 1, 1) for p in ARM_REF_PTS]
    R = list(ARM_REF_R)
    def f(P):
        d = C.chain(P, pts, R, 0.02)
        return C.smin(d, paw_ref(P, s), 0.02)
    return f


def paw_ref(P, s):
    # v4c: a rounder, plumper mitten (wider + deeper, a soft round thumb)
    q = C.round_cone(P, V(0.183 * s, 0.585, -0.01), V(0.186 * s, 0.545, -0.004), 0.029, 0.032)
    q = C.smin(q, C.ellipsoid(P, (0.188 * s, 0.498, 0.0), (0.04, 0.049, 0.044)), 0.028)
    q = C.smin(q, C.ellipsoid(P, (0.172 * s, 0.522, 0.034), (0.016, 0.021, 0.016)), 0.012)
    return q


def head_v4(P):
    """v3 head (chloe.head_sdf, front view approved) re-profiled in depth only, to the round-2 side view: the forehead
    slopes back above the eyes, the muzzle comes forward to a soft nose point (y ≈ 1.075) with the mouth notch under
    it, and the back of the skull is fuller and rounder. x / y extents are unchanged, so the front silhouette is too."""
    y, z = P[..., 1], P[..., 2]
    d = C.head_sdf(P)
    # fuller, rounder back of the skull (low-back mass of the sheet's side view)
    d = C.smin(d, C.ellipsoid(P, (0.0, 1.165, -0.01), (0.15, 0.155, 0.175)), 0.03)
    # rounder dome: crown carried over toward the back (sheet side view; x stays inside the front silhouette)
    d = C.smin(d, C.ellipsoid(P, (0.0, 1.165, -0.03), (0.12, 0.155, 0.145)), 0.03)
    # forehead: the front may not pass an ellipse (y, z) centred at (1.19, 0), semi-axes 0.14 (y) and 0.19 (z) above
    # the brow; under it the plane z = 0.19 (the muzzle is added after this cut)
    t = np.clip((y - 1.19) / 0.14, 0.0, 0.999)
    zf = np.maximum(0.19 * np.sqrt(1 - t * t), 0.095)        # eye height keeps v3's face depth in front of the eyes
    d = C.smax(d, z - zf, 0.03)
    # muzzle: the nose point, and the mouth notch under it to a rounded chin
    d = C.smin(d, C.ellipsoid(P, (0.0, 1.077, 0.147), (0.055, 0.034, 0.064)), 0.03)
    d = C.smin(d, C.ellipsoid(P, (0.0, 1.04, 0.115), (0.065, 0.03, 0.07)), 0.025)
    return d


def head_ref(P):
    return head_v4(P)


def ear_solid(P, s):
    """v3 ear without its inner cup (ray casts need a solid; the conform step carves the cup)."""
    x, y, z = P[..., 0] * s, P[..., 1], P[..., 2]
    t = np.clip((y - 1.27) / (C.EAR_T[1] - 1.27), 0, 1)
    zb = C.EAR_Z[0] * (1 - t) ** 0.85 - 0.004 + C.EAR_DZ
    zf = C.ear_zfront(y)
    return C.smax(C.ear_front2d(x, y), np.maximum(z - zf, zb - z), 0.01)


def boundary_loop(faces):
    """Ordered boundary vertex loop of a face set (single loop)."""
    from collections import Counter
    E = Counter(); nxt = {}
    for f in faces:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            E[(min(a, b), max(a, b))] += 1
    for f in faces:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            if E[(min(a, b), max(a, b))] == 1: nxt[a] = b
    start = next(iter(nxt)); L = [start]
    while True:
        b = nxt[L[-1]]
        if b == start: break
        L.append(b)
        assert len(L) <= len(nxt), 'boundary is not a single loop'
    assert len(L) == len(nxt), ('boundary has several loops', len(L), len(nxt))
    return L


def add_ear(B, s, n_rings=6):
    """Cut the head faces the ear stands on and sweep their boundary up to the tip (fractional-height rings)."""
    P = np.array(B.v)
    fs = [i for i, f in enumerate(B.f) if B.tag[f[0]] == 'head' and ear_solid(P[list(f)].mean(0)[None], s)[0] < -0.004
          and P[list(f)].mean(0)[1] > 1.2]
    faces = [B.f[i] for i in fs]
    loop = boundary_loop(faces)
    B.f = [f for i, f in enumerate(B.f) if i not in set(fs)]
    base = P[loop]
    # slice centroids of the ear by height (solid ear)
    ys = np.linspace(1.2, C.EAR_T[1], 60)
    gx, gz = np.meshgrid(np.linspace(0, 0.3, 90) * s, np.linspace(-0.12, 0.16, 80))
    cen = []
    for y in ys:
        Q = np.stack([gx.ravel(), np.full(gx.size, y), gz.ravel()], -1)
        m = ear_solid(Q, s) < 0
        cen.append(Q[m].mean(0) if m.any() else np.array([np.nan] * 3))
    cen = np.array(cen)
    ok = ~np.isnan(cen[:, 0]); ys, cen = ys[ok], cen[ok]
    def c_at(y): return np.array([np.interp(y, ys, cen[:, k]) for k in range(3)])
    tip_y = C.EAR_T[1] - 0.006
    bc = base.mean(0)
    ang = np.arctan2(base[:, 2] - bc[2], (base[:, 0] - bc[0]) * s)
    prev = loop; rr = [list(loop)]
    for k in range(1, n_rings + 1):
        t = k / (n_rings + 0.6)
        Q = []
        for j, pb in enumerate(base):
            y = pb[1] + (tip_y - pb[1]) * t ** 0.9
            c = c_at(y); d = np.array([math.cos(ang[j]) * s, 0.0, math.sin(ang[j])])
            Q.append(raycast(lambda X: ear_solid(X, s), c[None], d[None], tmax=0.25)[0])
        R = B.add(np.array(Q), 'ear')
        B.band(prev, R); prev = R; rr.append(list(R))
    tip = B.add(c_at(tip_y) + V(0, 0.004, 0), 'ear')[0]
    n = len(prev)
    for k in range(n): B.f.append((int(prev[k]), int(prev[(k + 1) % n]), int(tip)))
    kb = int(np.argmin(base[:, 2]))
    B.seam_loop(loop); B.seam_col(rr, kb); B.seams.append((int(prev[kb]), int(tip)))   # ear base + back edge
    return len(loop)


# ------------------------------------------------------------------------------------------------ body cage
NT = 32                                      # torso / neck / head ring resolution
T_Y = [0.63, 0.67, 0.71, 0.755, 0.80, 0.845, 0.865, 0.885, 0.905, 0.925, 0.955, 0.985, 1.015]
ARM_ROWS = (5, 9)                            # torso rings bounding the arm hole (0.845 … 0.925)
ARM_COLS = (6, 10)                           # around θ = 90° (j 6 … 10): a 16-vertex arm loop
TAIL_ROWS = (0, 2)                           # 0.63 … 0.71 at the back (j 15 … 17)
TAIL_COLS = (15, 17)
TAIL_STEP = 0.028                            # tail tube ring spacing (a heroine module may densify it)
HEAD_C = np.array([0.0, 1.17, 0.012])
TAIL_LEAD = [V(0.0, 0.655, -0.095), V(0.0, 0.615, -0.098)]    # tail tube: out of the root hole before C.TAIL
HEAD_NT = None      # per-hero head ring resolution (None → NT; m·NT: the neck band fans 1 → m, a quad + m − 1 tris)
H_LAT = [-60, -50, -40, -31, -22, -14, -6, 2, 10, 18, 26, 35, 44, 53, 62]     # head latitude rings (deg) from HEAD_C


def torso_rings(B):
    rings = []
    for y in T_Y:
        zc = 0.004 if y < 0.95 else -0.008
        th = TAU * np.arange(NT) / NT
        D = np.stack([np.sin(th), np.zeros(NT), np.cos(th)], -1)
        O = np.tile(V(0, y, zc), (NT, 1))
        Q = raycast(body_ref, O, D, tmax=0.3)
        rings.append(B.add(Q, 'torso' if y < 0.97 else 'neck'))
    for i in range(len(rings) - 1):
        for k in range(NT):
            k1 = (k + 1) % NT
            hole = False
            for s, j0 in ((1, ARM_COLS[0]), (-1, NT - ARM_COLS[1])):
                if ARM_ROWS[0] <= i < ARM_ROWS[1] and j0 <= k < j0 + (ARM_COLS[1] - ARM_COLS[0]): hole = True
            if TAIL_ROWS[0] <= i < TAIL_ROWS[1] and TAIL_COLS[0] <= k < TAIL_COLS[1]: hole = True
            if not hole: B.quad(rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k])
    return rings


def hole_loop(rings, r0, r1, c0, c1):
    """Boundary loop (ordered) of the face block rows r0..r1, columns c0..c1 (vertex indices)."""
    L = [rings[r0][c] for c in range(c0, c1 + 1)]
    L += [rings[r][c1 % NT] for r in range(r0 + 1, r1 + 1)]
    L += [rings[r1][c % NT] for c in range(c1 - 1, c0 - 1, -1)]
    L += [rings[r][c0 % NT] for r in range(r1 - 1, r0, -1)]
    return L


def build_body():
    B = Builder()
    R = torso_rings(B)
    P = lambda: np.array(B.v)
    # ---- legs: the bottom ring splits at the crotch into two 14-loops (front / back centre + a crotch vertex)
    m = B.add(V(0, 0.598, -0.004), 'legs')[0]
    bot = R[0]
    h = NT // 2
    loops = {1: [bot[k] for k in range(0, h + 1)] + [m], -1: [bot[k % NT] for k in range(h, NT + 1)] + [m]}
    for s in (1, -1):
        loop = loops[s][::-1]                      # opposite winding to the torso's bottom band
        ys = [0.565, 0.52, 0.47, 0.42, 0.38, 0.347, 0.315, 0.27, 0.22, 0.17, 0.125, 0.09, 0.07]
        path = []
        for y in ys:
            # leg axis: interpolate the chain
            pts = C.LEG[s]
            if y >= pts[1][1]: t = (y - pts[0][1]) / (pts[1][1] - pts[0][1]); c = pts[0] + (pts[1] - pts[0]) * t
            else: t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
            path.append(c)
        f = lambda Q, s=s: C.leg_sdf(Q, s)
        rr = []
        last = tube(B, loop, path, f, 'legs', blend=2, rings_out=rr)
        B.seam_loop(loop); B.seam_col(rr, loop.index(m))          # crotch loop + inner-leg line
        # close the foot end (inside the shoe) with a 2 × 5 grid
        cen = np.array(B.v)[last].mean(0)
        def ifn(u, v, G, cen=cen):
            q = coons(G, u, v, np.array(B.v)); return q + (cen - q) * 0.0 + V(0, -0.012, 0)
        B.grid_cap(list(last), ifn, NT // 4 - 1, 2, 'legs')
    # ---- arms: from the shoulder holes, set-in at the torso side, down to round mitten paws
    for s in (1, -1):
        c0, c1 = (ARM_COLS[0], ARM_COLS[1]) if s > 0 else (NT - ARM_COLS[1], NT - ARM_COLS[0])
        loop = hole_loop(R, ARM_ROWS[0], ARM_ROWS[1], c0, c1)
        path = [p * V(s, 1, 1) for p in ARM_PATH]
        rr = []
        tube(B, loop, path, arm_ref(s), 'arm', blend=1, cap='grid8', twist_ref=(0, 1.0, 0), rings_out=rr)
        Pn = np.array(B.v)
        B.seam_loop(loop); B.seam_col(rr, int(np.argmin(Pn[loop, 1])))   # shoulder loop + underarm line
    # ---- tail: from the hole low on the back, along the J/S curl, rounded tip
    loop = hole_loop(R, TAIL_ROWS[0], TAIL_ROWS[1], *TAIL_COLS)
    tp = [np.array(p) for p in C.TAIL]
    path = list(TAIL_LEAD) + [tp[1] * 0.5 + tp[0] * 0.5] + tp[1:]
    # resample the curl evenly (~2.5 cm)
    pts = np.array(path); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s_ = np.concatenate([[0], np.cumsum(seg)])
    ss = np.linspace(0, s_[-1], int(s_[-1] / TAIL_STEP) + 1)
    path = [np.array([np.interp(x, s_, pts[:, k]) for k in range(3)]) for x in ss[1:]]
    rr = []
    tube(B, loop, path, C.tail_sdf, 'tail', blend=1, cap='grid8', twist_ref=(1.0, 0, 0), rings_out=rr)
    Pn = np.array(B.v)
    B.seam_loop(loop); B.seam_col(rr, int(np.argmax(Pn[loop, 2])))      # tail root loop + underside line
    # ---- head: latitude rings round HEAD_C, a quad crown cap; neck ring → first head ring
    nh = HEAD_NT or NT
    th = TAU * np.arange(nh) / nh
    H = []
    for lat in H_LAT:
        la = math.radians(lat)
        D = np.stack([np.cos(la) * np.sin(th), np.full(nh, math.sin(la)), np.cos(la) * np.cos(th)], -1)
        Q = raycast(head_ref, np.tile(HEAD_C, (nh, 1)), D, tmax=0.4)
        H.append(B.add(Q, 'head'))
    if nh == NT: B.band(R[-1], H[0])
    else:                                     # 1 → m transition: each neck quad fans into a quad + (m − 1) triangles
        m = nh // NT; assert nh == m * NT and nh % 8 == 0, nh
        Lr, U = R[-1], H[0]
        for k in range(NT):
            a, b = Lr[k], Lr[(k + 1) % NT]; u = [U[(m * k + j) % nh] for j in range(m + 1)]
            B.quad(a, b, u[m], u[m - 1])
            for j in range(m - 1): B.f.append((int(a), int(u[j + 1]), int(u[j])))
    for i in range(len(H) - 1): B.band(H[i], H[i + 1])
    h2 = NT // 2
    B.seam_col(R[TAIL_ROWS[1]:], h2)          # back centre (above the tail root)
    B.seam_loop(R[-1])                        # neck / head: the head is its own (high-density) island
    B.seam_col(H, nh // 2)                         # back of the head, neck → crown
    # crown: the top ring (24) closes with a 6 × 6 grid; start the ring at a grid corner (θ = 45° → j 3) and walk
    top = H[-1]
    ring = [top[(nh // 8 + k) % nh] for k in range(nh)]   # walk toward −θ so the grid's +u runs toward −x at the front-right
    def cap_fn(u, v, G):
        q = coons(G, u, v, np.array(B.v)); d = q - HEAD_C; d /= np.linalg.norm(d)
        c = nh // 8; d = d + V(0, 0.35 * (1 - max(abs(u - c), abs(v - c)) / c), 0); d /= np.linalg.norm(d)
        return raycast(head_ref, HEAD_C[None], d[None], tmax=0.4)[0]
    B.grid_cap(ring, cap_fn, nh // 4, nh // 4, 'head')
    nb = [add_ear(B, s) for s in (1, -1)]
    M = B.mesh()
    M['ear_loop'] = nb
    M['rings'] = dict(torso=R, head=H)
    return M


def check_oriented(M):
    from collections import Counter
    D = Counter()
    for f in M['f']:
        for k in range(len(f)): D[(f[k], f[(k + 1) % len(f)])] += 1
    return sum(1 for c in D.values() if c > 1)


def check_manifold(M):
    from collections import Counter
    E = Counter()
    for f in M['f']:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            E[(min(a, b), max(a, b))] += 1
    bad = {e: c for e, c in E.items() if c != 2}
    return len(E), bad


if __name__ == '__main__':
    import time
    t = time.time()
    M = build_body()
    ne, bad = check_manifold(M)
    ne, bad = check_manifold(M)
    print('chi', len(M['v']) - ne + len(M['f']), 'orientation clashes', check_oriented(M))
    print('verts', len(M['v']), 'faces', len(M['f']), 'edges', ne, 'non-manifold edges', len(bad), f'{time.time() - t:.1f}s')
    if bad: print(list(bad.items())[:12])


# ------------------------------------------------------------------------------------------------ conform
K_J = 0.015          # fillet radius where parts meet


def _u(*fs):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]: d = C.smin(d, g(P), K_J)
        return d
    return f


_torso = lambda P: C.torso_core(P, neck=True)
_legs = lambda P: C.leg_sdf(P)
_head = lambda P: head_v4(P)          # late-bound: a heroine spec module may replace head_v4 / arm_ref / tail_sdf
_armL = lambda P: arm_ref(1)(P)
_armR = lambda P: arm_ref(-1)(P)
_tail = lambda P: C.tail_sdf(P)
_earL = lambda P: C.ear_sdf_side(P, 1)
_earR = lambda P: C.ear_sdf_side(P, -1)
FIELDS = {
    'torso': _u(_torso, _legs, _head),
    'neck': _u(_torso, _head),
    'legs': _u(_legs, _torso),
    'armL': _u(_armL, _torso),
    'armR': _u(_armR, _torso),
    'tail': _u(_tail, _torso, _legs),
    'head': _u(_head, _torso, _earL, _earR),
    'earL': _u(_earL, _head),
    'earR': _u(_earR, _head),
}


def region_key(tag, x):
    if tag == 'arm': return 'armL' if x > 0 else 'armR'
    if tag == 'ear': return 'earL' if x > 0 else 'earR'
    return tag


def conform(Vk, tags, edges, relax=3, lam=0.5):
    """Project subdivided cage vertices (kid space) onto their region's reference surface, then relax tangentially
    (even edge flow) and re-project. tags: per-vertex region key (see FIELDS)."""
    Vk = np.array(Vk, float); tags = np.asarray(tags)
    keys = sorted(set(tags))
    def proj(X):
        X = X.copy()
        for k in keys:
            m = tags == k
            X[m] = project(FIELDS[k], X[m], it=8, step=0.9)
        return X
    Vk = proj(Vk)
    E = np.asarray(edges)
    n = len(Vk)
    deg = np.bincount(E.ravel(), minlength=n).astype(float)
    for _ in range(relax):
        S = np.zeros_like(Vk)
        np.add.at(S, E[:, 0], Vk[E[:, 1]]); np.add.at(S, E[:, 1], Vk[E[:, 0]])
        A = S / np.maximum(deg, 1)[:, None]
        Vk = proj(Vk + lam * (A - Vk))
    return Vk
