"""Chloe outfit A — garment and accessory meshes as authored quad grids (pure numpy, kid space).

Each builder returns a list of pieces dict(name, v, f, thick, mat): `thick` > 0 → Blender gives the sheet that
thickness with Solidify (closed shell, rim at every opening); 0 → already a closed solid. Shapes follow the approved
v3 references in chloe.py (retopology onto them by ray casts), with rows placed on the drawn seams: cardigan hem rib,
cuff ribs, the skirt's team stripe, sock fold, the shoe strap."""
import math
import numpy as np
import chloe as C
import chloe_soft
from chloe_model import raycast, project, frame_from, TAU

V = C.V


def grid_faces(nv, nu, close_u=False, off=0):
    F = []
    for i in range(nv - 1):
        for j in range(nu if close_u else nu - 1):
            j1 = (j + 1) % nu
            F.append((off + i * nu + j, off + i * nu + j1, off + (i + 1) * nu + j1, off + (i + 1) * nu + j))
    return F


def piece(name, G, close_u=False, thick=0.0, mat=None):
    G = np.asarray(G, float); nv, nu = G.shape[:2]
    return dict(name=name, v=G.reshape(-1, 3), f=grid_faces(nv, nu, close_u), thick=thick, mat=mat or name)


def resample(poly, n, closed=False):
    P = np.asarray(poly, float)
    if closed: P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n + (1 if closed else 0))
    out = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], -1)
    return out[:-1] if closed else out


def ring_cast(f, c, n, th0=0.0, th1=TAU, endpoint=False, tmax=0.35):
    th = np.linspace(th0, th1, n, endpoint=endpoint)
    D = np.stack([np.sin(th), np.zeros(n), np.cos(th)], -1)
    return raycast(f, np.tile(np.asarray(c, float), (n, 1)), D, tmax=tmax)


# ------------------------------------------------------------------------------------------------ cardigan
def open_w(y):
    # V-neck above; v4c: the fronts also fall open toward the hem (sheet: the blouse shows between rounded corners)
    return 0.026 + 0.03 * C.sstep(0.76, 0.97, y) + 0.014 * C.sstep(0.74, C.HEM_Y, y)


def cardigan_body(nu=56):
    """Open-front cardigan body: rows from the hem up over the shoulders to the neckline; each row is re-spaced so its
    ends sit exactly on the drawn front edges (open_w)."""
    f = C.card_core
    ys = [C.HEM_Y, 0.664, 0.682, 0.70, 0.72, 0.745, 0.775, 0.805, 0.835, 0.865, 0.89]
    th = np.linspace(0.12, TAU - 0.12, 241)
    D = np.stack([np.sin(th), np.zeros_like(th), np.cos(th)], -1)
    rows = [raycast(f, np.tile(V(0, y, 0.004), (len(th), 1)), D, tmax=0.35) for y in ys]
    # shoulder / yoke rows: from a pivot, rays rising toward the neck line (radius 0.064 around the neck)
    piv = V(0, 0.89, -0.006)
    def hit(el):
        Dd = np.stack([np.cos(el) * np.sin(th), np.sin(el), np.cos(el) * np.cos(th)], -1)
        return raycast(f, np.tile(piv, (len(th), 1)), Dd, tmax=0.35)
    lo = np.zeros_like(th); hi = np.full_like(th, 1.45)
    for _ in range(26):
        mid = 0.5 * (lo + hi); Q = hit(mid)
        inside = np.hypot(Q[:, 0], Q[:, 2] * 0.9) < 0.064
        hi = np.where(inside, mid, hi); lo = np.where(inside, lo, mid)
    for k in (0.3, 0.55, 0.78, 1.0):
        rows.append(hit(lo * k))
    out = []
    for R in rows:
        y = R[:, 1]; front = R[:, 2] > 0.0
        ok = ~(front & (np.abs(R[:, 0]) < open_w(y)))
        idx = np.nonzero(ok)[0]
        seg = R[idx[0]:idx[-1] + 1]
        out.append(resample(seg, nu))
    G = np.array(out)
    G = round_hem_corners(G, f, lift=0.042, reach=7, top=0.75)
    return piece('cardigan', G, thick=0.009, mat='cardigan')


def round_hem_corners(G, f, lift=0.03, reach=5, top=0.72):
    """Rounded front corners on the hem (sheet: the open fronts curve up into the hem, no square corner): the lowest
    rows rise near both front edges, falling off over `reach` columns, and are re-cast onto the cardigan surface."""
    nr, nu, _ = G.shape
    j = np.arange(nu); dj = np.minimum(j, nu - 1 - j)
    w = np.clip(1 - dj / reach, 0, 1) ** 2
    for r in range(nr):
        y0 = G[r, 0, 1]
        if y0 >= top: break
        k = 1 - (G[r, :, 1] - C.HEM_Y) / (top - C.HEM_Y)
        ynew = G[r, :, 1] + lift * w * np.clip(k, 0, 1)
        d = G[r] * V(1, 0, 1) - V(0, 0, 0.004); d /= np.linalg.norm(d, axis=1, keepdims=True)
        O = np.stack([np.zeros(nu), ynew, np.full(nu, 0.004)], -1)
        Q = raycast(f, O, d, tmax=0.35)
        # keep the front edges exactly on the drawn opening
        G[r] = Q
    return G


def sleeve(s, nu=24):
    """Set-in sleeve: a tube along the arm from inside the cardigan's shoulder to just past the cuff, with the cuff rib
    band bounded by its own loops (rib lines are painted in the texture)."""
    # v4c: the tube starts 2.4 cm further up toward the neck (its open end used to sit at ARM[0], a ring tilted down the
    # steep arm, leaving the body's shoulder showing as a black notch between the cardigan shoulder and the sleeve cap)
    A0 = C.ARM[s][0] + (C.ARM[s][0] - C.ARM[s][1]) * 0.3
    A = [A0] + list(C.ARM[s]); RR = [C.SLEEVE_R[0]] + list(C.SLEEVE_R)
    f = lambda P: C.chain(P, A, RR, 0.02)
    path = resample(A, 60)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    L = seg[-1]
    stations = list(np.linspace(0, L - 0.05, 9)) + [L - 0.034, L - 0.03, L - 0.012, L + 0.003]
    a, b = frame_from(path[1] - path[0], (0, 1.0, 0))
    rows = []
    prev_t = None
    for st in stations:
        c = np.array([np.interp(st, seg, path[:, k]) for k in range(3)])
        i = min(np.searchsorted(seg, st), len(path) - 1)
        tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a, b = frame_from(tg, (0, 0, 1.0))
        if s < 0: a = -a
        th = np.linspace(0, TAU, nu, endpoint=False)
        D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
        if st > L - 0.001:   # past the cuff: flare a hair so the cuff reads
            Q = c + D * (C.SLEEVE_R[-1] + 0.001)
        else:
            Q = raycast(f, np.tile(c, (nu, 1)), D, tmax=0.12)
        rows.append(Q)
    return piece('sleeve' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.008, mat='cardigan')


def card_buttons():
    out = []
    for i, y in enumerate((0.835, 0.775, 0.715)):
        p = C.project_to(C.card_core, V(0.05, y, 0.12), 0.0)
        out.append(disc('cbtn%d' % i, p, C._grad(C.card_core, p), 0.0065, 0.0035, mat='cbtn'))
    return out


def disc(name, c, n, r, h, nu=12, mat=None):
    """Small button: a flattened closed lozenge (ring rows + centre caps) facing n."""
    a, b = frame_from(np.asarray(n, float))
    n = np.asarray(n, float) / np.linalg.norm(n)
    th = np.linspace(0, TAU, nu, endpoint=False)
    rows = []
    for rr, hh in ((0.0001, -0.0), (0.7, 0.15), (1.0, 0.5), (0.85, 0.95), (0.0001, 1.0)):
        rows.append(c + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * r * rr + n * h * (hh - 0.3))
    G = np.array(rows)
    pc = piece(name, G, close_u=True, mat=mat or name)
    # weld the degenerate first / last rows into poles (closed solid)
    v = pc['v']; nvtx = len(v)
    bot = nvtx; top = nvtx + 1
    v = np.vstack([v, G[0].mean(0), G[-1].mean(0)])
    F = [f for f in pc['f'] if not (f[0] < nu or f[2] >= (len(rows) - 1) * nu)]
    for j in range(nu):
        j1 = (j + 1) % nu
        F.append((bot, nu + j1, nu + j))                         # bottom fan (row 1)
        k = (len(rows) - 2) * nu
        F.append((k + j, k + j1, top))                            # top fan (row n-2)
    keep = sorted({i for f in F for i in f})
    remap = {o: i for i, o in enumerate(keep)}
    pc['v'] = v[keep]; pc['f'] = [tuple(remap[i] for i in f) for f in F]
    return pc


# ------------------------------------------------------------------------------------------------ blouse
def blouse(nu=40):
    f = lambda P: C.smin(C.torso_core(P, neck=False) - 0.006, C.round_cone(P, (0, 0.92, -0.01), (0, 0.99, -0.004), 0.05, 0.046), 0.02)
    rows = []
    for y in [0.712, 0.74, 0.77, 0.80, 0.83, 0.86, 0.885, 0.91, 0.935, 0.955, 0.972, 0.99]:
        c = V(0, y, 0.004 if y < 0.92 else -0.008)
        rows.append(ring_cast(f, c, nu))
    return piece('blouse', np.array(rows), close_u=True, thick=0.003, mat='blouse')


def placket():
    """Raised 1.8 cm button strip down the centre front (sits 2 mm proud of the blouse)."""
    f = lambda P: C.torso_core(P, neck=False) - 0.0085
    ys = np.linspace(0.73, 0.945, 12)
    xs = np.linspace(-0.009, 0.009, 4)
    G = np.array([[C.project_to(f, V(x, y, 0.12), 0.0) for x in xs] for y in ys])
    return piece('placket', G, thick=0.002, mat='blouse')


def blouse_buttons():
    f = lambda P: C.torso_core(P, neck=False) - 0.0085
    out = []
    for i, y in enumerate((0.915, 0.872, 0.829, 0.786)):
        p = C.project_to(f, V(0, y, 0.09), 0.0)
        out.append(disc('bbtn%d' % i, p + C._grad(f, p) * 0.002, C._grad(f, p), 0.0048, 0.0028, mat='bbtn'))
    return out


def collar():
    """Peter Pan collar: two rounded flaps (sheet: ~6.5 cm out from the centre, ~3.5 cm deep) seated on the neckline."""
    out = []
    for s in (1, -1):
        O = C.project_to(lambda Q: C.torso_core(Q, neck=False) - 0.006, V(0.036 * s, 0.955, 0.08), 0.004)
        W, U, N = C.frame((0.35 * s, 1.0, 0.15), (0.05 * s, 0.3, 1.0))
        # flap outline: ellipse 0.042 × 0.03 clipped at the centre-front tip (x_local·(−s) ≤ 0.036) and its top (y ≥ −0.012)
        rows = []
        nr, nu = 6, 16
        # outline: the ellipse clipped by the centre-front tip line and the neckline, resampled evenly
        th = np.linspace(0, TAU, 400, endpoint=False)
        ex, ey = 0.042 * np.cos(th), 0.03 * np.sin(th)
        ex = np.where(-ex * s > 0.036, -0.036 * s, ex)
        ey = np.maximum(ey, -0.012)
        outl = resample(np.stack([ex, ey, np.zeros_like(ex)], -1), nu, closed=True)
        cen = np.array([0.003 * s, 0.006, 0.0])
        for k in range(nr):
            r = (k + 1) / nr
            q = cen + (outl - cen) * r
            ez = 0.002 + 0.006 * r ** 2     # drape: the rim lifts slightly off the chest
            rows.append(O + np.outer(q[:, 0], W) + np.outer(q[:, 1], U) + np.outer(np.full(nu, ez) - 0.003, N))
        G = np.array(rows)
        pc = piece('collar' + ('L' if s > 0 else 'R'), G, close_u=True, thick=0.0035, mat='blouse')
        # centre fan for the innermost ring
        v = np.vstack([pc['v'], O + np.outer(cen[:1], W)[0] + np.outer(cen[1:2], U)[0] - N * 0.001]); c = len(v) - 1
        pc['f'] += [(c, (j + 1) % nu, j) for j in range(nu)]
        pc['v'] = v
        out.append(pc)
    return out


# ------------------------------------------------------------------------------------------------ skirt
# per pleat: panel middle, panel arc, support loop, fold edge (rounded lip), inside the fold, the crisp V bottom, …
PLEAT_F = (0.0, 0.4, 0.43, 0.465, 0.5, 0.535, 0.57, 0.6)


def skirt():
    N = 14
    us = np.array([(k + f) / N for k in range(N) for f in PLEAT_F])     # fraction of the turn (f = pleat phase)
    ys = [0.735, 0.71, 0.685, C.HEM_Y + 0.004, 0.63, 0.6, 0.57, 0.545, 0.521 + 0.0058, 0.521 - 0.0058, 0.507, 0.495, 0.486, 0.478, 0.472, 0.468]
    rows = []
    for y in ys:
        # pleat-phase → θ: skirt_R uses f = (θ/2π·N + 0.5) % 1  ⇒  θ = (k + f − 0.5)·2π/N
        th = (us * N - 0.5) * TAU / N
        r = 0.2
        # v4d: a U hem (chloe_soft.hem_D): the sides lift 3.3 cm (the sheet's curved hem and stripe), dense rows near
        # the hem so the curve reads. Rows under the cardigan stay level.
        yy = y - chloe_soft.skirt_dip(th, y)
        P0 = np.stack([np.sin(th) * r, yy, np.cos(th) * r * 0.95], -1)
        _, R, _, _ = C.skirt_R(P0)
        rows.append(np.stack([np.sin(th) * R, yy, np.cos(th) * R * 0.95], -1))
    return piece('skirt', np.array(rows), close_u=True, thick=0.0045, mat='skirt')


# ------------------------------------------------------------------------------------------------ socks / shoes
def sock(s, nu=24):
    """v4d: rings cast on the sock field all the way up (its proud cuff band included), denser (24 × 20, v4c 16 × 11)."""
    pts = C.LEG[s]
    ys = [0.281, 0.278, 0.272, 0.265, 0.258, 0.25, 0.238, 0.224, 0.21, 0.195, 0.18, 0.165, 0.15, 0.137, 0.125, 0.114,
          0.105, 0.097, 0.09, 0.085]
    rows = []
    for y in ys:
        t = (y - pts[1][1]) / (pts[2][1] - pts[1][1]); c = pts[1] + (pts[2] - pts[1]) * t
        rows.append(ring_cast(C.sock_sdf, c, nu, tmax=0.12))
    return piece('sock' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, thick=0.003, mat='sock')


def shoe(s, nu=28):
    cx = 0.086 * s
    body = lambda P: C.shoe_body(P, s)
    opening = lambda P: C.ellipsoid(P, (cx, 0.13, 0.0), (0.042, 0.055, 0.05))
    rows = [ring_cast(body, V(cx, y, 0.03), nu, tmax=0.2) for y in (0.012, 0.03, 0.047, 0.062)]
    piv = V(cx, 0.068, 0.03)
    th = np.linspace(0, TAU, nu, endpoint=False)
    def hit(el):
        D = np.stack([np.cos(el) * np.sin(th), np.sin(el), np.cos(el) * np.cos(th)], -1)
        return raycast(body, np.tile(piv, (nu, 1)), D, tmax=0.2)
    lo = np.zeros(nu); hi = np.full(nu, 1.5)
    for _ in range(26):
        mid = 0.5 * (lo + hi); Q = hit(mid); inside = opening(Q) < 0
        hi = np.where(inside, mid, hi); lo = np.where(inside, lo, mid)
    for k in (0.35, 0.7, 1.0): rows.append(hit(lo * k))
    G = np.array(rows)
    pc = piece('shoe' + ('L' if s > 0 else 'R'), G, close_u=True, thick=0.003, mat='shoe')
    # flat insole cap over the bottom ring (6 × 6 Coons grid would need 24 → 2·(w+h): w = 8, h = 4)
    pc = cap_ring(pc, 0, nu, 9, 5)
    return pc


def cap_ring(pc, row, nu, w, h, flip=False):
    """Close row `row` of a grid piece with a w × h Coons quad patch (ring must have 2(w + h) = nu verts)."""
    from chloe_model import Builder, coons
    B = Builder(); B.v = pc['v'].tolist(); B.f = list(pc['f']); B.tag = ['x'] * len(B.v)
    ring = [row * nu + j for j in range(nu)]
    if flip: ring = ring[::-1]
    # start the ring at a "corner": pick the vertex with the most negative z (heel) offset by h/2
    V_ = np.array(B.v)
    j0 = int(np.argmin(V_[ring, 2])); ring = ring[j0:] + ring[:j0]
    k = h // 2; ring = ring[-k:] + ring[:-k] if k else ring
    n0 = len(B.f)
    B.grid_cap(ring, lambda u, v, G: coons(G, u, v, np.array(B.v)), w, h, 'x')
    D = set()
    for f in B.f[:n0]:
        for k in range(len(f)): D.add((f[k], f[(k + 1) % len(f)]))
    clash = any((f[k], f[(k + 1) % len(f)]) in D for f in B.f[n0:] for k in range(len(f)))
    if clash: B.f = B.f[:n0] + [tuple(reversed(f)) for f in B.f[n0:]]
    pc['v'] = np.array(B.v); pc['f'] = B.f
    return pc


def shoe_strap(s):
    cx = 0.086 * s
    xs = np.linspace(cx - 0.05, cx + 0.05, 14)
    zs = (0.022, 0.038)
    G = []
    for z in zs:
        row = []
        for x in xs:
            # top of the (uncut) shoe body at (x, z), 1.5 mm proud
            yy = np.linspace(0.16, 0.0, 400); P = np.stack([np.full_like(yy, x), yy, np.full_like(yy, z)], -1)
            d = C.shoe_body(P, s); i = np.nonzero(d < -0.0015)[0]
            row.append(P[i[0]] if len(i) else V(x, 0.064, z))
        G.append(row)
    G = np.array(G)
    G[:, :, 1] = np.maximum(G[:, :, 1], 0.064)
    return piece('strap_shoe' + ('L' if s > 0 else 'R'), G, thick=0.003, mat='shoe')


def shoe_button(s):
    cx = 0.086 * s
    # v4c: on the (bigger, rounder) shoe's outer side, 1 mm proud of its surface
    xs = np.linspace(0.0, 0.1, 1001); P = np.stack([cx + xs * s, np.full_like(xs, 0.078), np.full_like(xs, 0.03)], -1)
    x_out = xs[np.nonzero(C.shoe_body(P, s) > 0)[0][0]]
    p = V(cx + (x_out + 0.001) * s, 0.078, 0.03)
    return disc('sbtn' + ('L' if s > 0 else 'R'), p, V(s, 0.2, 0.1), 0.006, 0.004, mat='shoe')


def sole(s, nu=28):
    cx = 0.086 * s
    # v4c: the sole follows the shoe's own foot line (its outline 2.8 cm up, not the widest ring at 4.6 cm), so it
    # reads as a rounded sole under a round shoe, not a plate sticking out under it
    f = lambda P: C.shoe_body(P * V(1, 0, 1) + V(0, 0.011, 0), s) - 0.0015
    ring = ring_cast(f, V(cx, 0.0, 0.03), nu, tmax=0.2)
    # rounded sole edge: tread → bulge → top, as a soft profile (no prism walls)
    prof = ((0.0, 0.93), (0.003, 0.978), (0.0075, 1.0), (0.0115, 0.985), (0.014, 0.95))   # v4c: thinner, rounder rim
    rows = [(ring * V(1, 0, 1) - V(cx, 0, 0.03)) * V(k, 1, k) + V(cx, y, 0.03) for y, k in prof]
    pc = piece('sole' + ('L' if s > 0 else 'R'), np.array(rows), close_u=True, mat='sole')
    pc = cap_ring(pc, 0, nu, 9, 5)
    pc = cap_ring(pc, len(prof) - 1, nu, 9, 5, flip=True)
    return pc


# ------------------------------------------------------------------------------------------------ bows
def bow(name, O, F, scale, tails=False, nu=12):
    """Bow (bow_local's design): two plump teardrop loops (flattened tubes, narrow at the knot, round wide ends), a
    round knot, optional ribbon tails. Built in the bow frame, then placed."""
    W, U, N = F
    out = []
    def place(L): return O + scale * (L[..., 0:1] * W + L[..., 1:2] * U + L[..., 2:3] * N)
    th = np.linspace(0, TAU, nu, endpoint=False)
    for s in (1, -1):
        rows = []
        xs = [0.006, 0.014, 0.03, 0.05, 0.068, 0.088, 0.104, 0.113, 0.117]
        for x in xs:
            # round_cone(0.012 → 0.068, r 0.016 → 0.05) outline, flattened to ±0.018 with a slight cup
            if x <= 0.068: r = 0.016 + (0.05 - 0.016) * (x - 0.012) / 0.056 if x > 0.012 else 0.016
            else: r = math.sqrt(max(0.05 ** 2 - (x - 0.068) ** 2, 0.0))
            r = max(r, 0.004)
            dz = 0.018 * min(1.0, r / 0.02) ** 0.5
            cup = 0.004 * (1 - (x / 0.1) ** 2)
            L = np.stack([np.full(nu, x * s), r * np.cos(th), dz * np.sin(th) + cup], -1)
            rows.append(L)
        G = place(np.array(rows))
        pc = piece('%s_loop%s' % (name, 'L' if s > 0 else 'R'), G, close_u=True, mat=name)
        pc = cap_ring(pc, len(rows) - 1, nu, 4, 2, flip=s < 0)
        pc = cap_ring(pc, 0, nu, 4, 2, flip=s > 0)
        out.append(pc)
        if tails:
            # ribbon tail: flat strip from under the knot, slightly flaring, V-notched end
            a = np.array([0.008 * s, -0.015, 0.006]); b = np.array([0.035 * s, -0.075, 0.004])
            rows = []
            for t in np.linspace(0, 1, 6):
                c = a + (b - a) * t; w = 0.013 + 0.004 * t
                d = np.array([1.0, 0.45 * s, 0]) / np.linalg.norm([1.0, 0.45 * s, 0])
                notch = 0.012 if t == 1 else 0.0
                rows.append([c - d * w + V(0, -notch * 0.0, 0), c, c + d * w])
            G = np.array(rows)
            G[-1, 1] += np.array([0.0, 0.012, 0.0])          # V notch at the end
            out.append(piece('%s_tail%s' % (name, 'L' if s > 0 else 'R'), place(G), thick=0.004 / scale * scale, mat=name))
    # knot: a small quad sphere (6 × 12)
    rows = []
    for k in range(1, 6):
        ph = -math.pi / 2 + math.pi * k / 6
        rows.append(np.stack([0.021 * math.cos(ph) * np.cos(th), 0.026 * math.sin(ph) * np.ones(nu), 0.021 * math.cos(ph) * np.sin(th) + 0.008], -1))
    rows = np.array(rows)
    rows = rows[:, :, [0, 1, 2]]
    G = place(rows)
    pc = piece(name + '_knot', G, close_u=True, mat=name)
    v = np.vstack([pc['v'], place(np.array([0, -0.026, 0.008])), place(np.array([0, 0.026, 0.008]))])
    b, t = len(v) - 2, len(v) - 1
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(4 * nu + j, 4 * nu + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    out.append(pc)
    return out


def head_bow(): return bow('hbow', C.HBOW_O, C.HBOW_F, 1.06)
def tail_bow(): return bow('tbow', C.TBOW_O, C.TBOW_F, 0.95, tails=True)


# ------------------------------------------------------------------------------------------------ straps / tank / whiskers
def straps():
    out = []
    for s in (1, -1):
        pts = [V(0.112 * s, 0.83, 0.062), V(0.106 * s, 0.9, 0.08), V(0.1 * s, 0.965, 0.05), V(0.094 * s, 0.995, -0.02), V(0.088 * s, 0.96, -0.095), V(0.07 * s, 0.9, -0.125)]
        outer = lambda P: C.cardigan_outer(P) - 0.001          # over the sleeve caps too (sheet: bands on the shoulders)
        pts = [C.project_to(outer, q0, 0.0035) for q0 in pts]
        path = resample(pts, 18)
        path = np.array([C.project_to(outer, q0, 0.0035) for q0 in path])
        G = []
        for i, p in enumerate(path):
            n = C._grad(outer, p)
            tg = path[min(i + 1, 17)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
            sd = np.cross(n, tg); sd /= np.linalg.norm(sd)
            G.append([p - sd * 0.009, p, p + sd * 0.009])
        G = np.array(G).transpose(1, 0, 2)
        out.append(piece('strap' + ('L' if s > 0 else 'R'), G, thick=0.0025, mat='strap'))
    return out


def tank(nu=16):
    """Ink tank on the back (the engine keeps its procedural, animated tank; this one is for other tools)."""
    c = V(0, 0.848 - 0.1, -0.176 + 0.02)
    rows = []
    for y, r in ((-0.085, 0.0), (-0.083, 0.04), (-0.075, 0.052), (-0.06, 0.055), (0.06, 0.055), (0.075, 0.052), (0.083, 0.04), (0.085, 0.0)):
        th = np.linspace(0, TAU, nu, endpoint=False)
        rows.append(c + np.stack([np.sin(th) * max(r, 1e-4), np.full(nu, y), np.cos(th) * max(r, 1e-4) * 0.8], -1))
    pc = piece('tank', np.array(rows[1:-1]), close_u=True, mat='tank')
    v = np.vstack([pc['v'], c + V(0, -0.085, 0), c + V(0, 0.085, 0)]); b, t = len(v) - 2, len(v) - 1
    k = (len(rows) - 3) * nu
    pc['f'] += [(b, (j + 1) % nu, j) for j in range(nu)] + [(k + j, k + (j + 1) % nu, t) for j in range(nu)]
    pc['v'] = v
    return pc


def whiskers(nu=6):
    out = []
    for i, (pts, rs) in enumerate(C.whiskers()):
        path = resample([np.asarray(p) for p in pts], 6)
        rr = np.interp(np.linspace(0, 1, 6), [0, 0.5, 1], rs)
        rows = []
        for k, p in enumerate(path):
            tg = path[min(k + 1, 5)] - path[max(k - 1, 0)]
            a, b = frame_from(tg)
            th = np.linspace(0, TAU, nu, endpoint=False)
            rows.append(p + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * rr[k])
        pc = piece('whisker%d' % i, np.array(rows), close_u=True, mat='whisk')
        v = np.vstack([pc['v'], path[-1] + (path[-1] - path[-2]) * 0.2, path[0]]); t, b = len(v) - 2, len(v) - 1
        k = 5 * nu
        pc['f'] += [(k + j, k + (j + 1) % nu, t) for j in range(nu)] + [(b, (j + 1) % nu, j) for j in range(nu)]
        pc['v'] = v
        out.append(pc)
    return out


def all_pieces():
    P = [cardigan_body(), sleeve(1), sleeve(-1)] + card_buttons()
    P += [blouse(), placket()] + blouse_buttons() + collar()
    P += [skirt(), sock(1), sock(-1)]
    for s in (1, -1): P += [shoe(s), shoe_strap(s), shoe_button(s), sole(s)]
    P += head_bow() + tail_bow() + straps() + [tank()] + whiskers()
    return P


if __name__ == '__main__':
    import time
    from chloe_model import check_manifold, check_oriented
    t = time.time()
    for p in all_pieces():
        ne, bad = check_manifold(dict(f=p['f']))
        cl = check_oriented(dict(f=p['f']))
        V_ = p['v']; F_ = p['f']
        area = [np.linalg.norm(np.cross(V_[f[1]] - V_[f[0]], V_[f[2]] - V_[f[0]])) for f in F_]
        print(f"{p['name']:14s} v {len(p['v']):5d} f {len(p['f']):5d} thick {p['thick']:.4f} open-edges {len(bad)} clashes {cl} min-area {min(area):.2e}")
    print(f'{time.time() - t:.1f}s')
