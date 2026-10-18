"""Chloe outfit A — hand-built cel texture maps, painted per texel from the bind-pose surface (pure numpy).

raster(): rasterises UV triangles → per-texel bind position, normal and part/region ids.
paint(): flat cel colours + drawn details (rib bands, button band, pleat folds, team stripe, sock fold, placket edges,
inner ears, button holes), the team mask (R), forced-shadow mask (G: insides of garments, folds) and patent mask (B)."""
import math
import numpy as np
import chloe as C

TEAM_BLUE = '#2e52c1'      # round-2 sheet: tail ribbon, skirt stripe, straps, tank ink
BOW_PINK = '#f5919c'       # round-2 sheet: head bow
PLEAT_LINE = '#e5838f'
RIB_LINE = '#e3cfa3'
CARD_EDGE = '#e8d5ab'
PLACKET_LINE = '#dcdce2'
SOCK_LINE = '#e2e0d6'
TANK_GLASS = '#cfd9e0'; TANK_CAP = '#5d6670'
PARTS = ['body', 'cardigan', 'cbtn', 'blouse', 'bbtn', 'skirt', 'sock', 'shoe', 'sole', 'hbow', 'tbow', 'strap', 'tank', 'whisk']
REGIONS = ['torso', 'neck', 'legs', 'armL', 'armR', 'tail', 'head', 'earL', 'earR']


def hex3(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def raster(tris_uv, tris_p, tris_n, tri_part, tri_reg, size):
    """tris_uv (T, 3, 2) in 0..1 (Blender: v up); returns dict of (size, size) maps (row 0 = top = v 1)."""
    P = np.full((size, size, 3), np.nan, np.float32); N = np.zeros((size, size, 3), np.float32)
    part = np.full((size, size), -1, np.int16); reg = np.full((size, size), -1, np.int16)
    UV = tris_uv * size
    UV[..., 1] = size - UV[..., 1]
    for t in range(len(UV)):
        a, b, c = UV[t]
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
        l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        if not m.any(): continue
        yy = (ys[m] - 0.5).astype(int); xx = (xs[m] - 0.5).astype(int)
        L = np.stack([l0[m], l1[m], l2[m]], -1)
        P[yy, xx] = L @ tris_p[t]; N[yy, xx] = L @ tris_n[t]
        part[yy, xx] = tri_part[t]; reg[yy, xx] = tri_reg[t]
    return dict(P=P, N=N, part=part, reg=reg)


def _line(d, w):
    """Anti-aliased line coverage for a signed distance d (metres) and half width w."""
    return np.clip(1.0 - (np.abs(d) - w) / 0.0006, 0, 1)


def paint(R, team_default=True):
    P, N, part, reg = R['P'], R['N'], R['part'], R['reg']
    H, W = part.shape
    col = np.zeros((H, W, 3)); team = np.zeros((H, W)); shade = np.zeros((H, W)); patent = np.zeros((H, W))
    ok = part >= 0
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    x = np.nan_to_num(x); y = np.nan_to_num(y); z = np.nan_to_num(z)
    nrm = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    def put(mask, c, a=1.0):
        a = np.where(mask, a, 0.0)[..., None] if np.ndim(a) else np.where(mask, a, 0.0)[..., None]
        col[:] = col * (1 - a) + hex3(c) * a
    def is_(name): return part == PARTS.index(name)
    # inside of a garment shell: normal points toward the body axis
    ax = np.stack([np.zeros_like(x), y, np.full_like(x, -0.004)], -1)
    for s in (1, -1):    # sleeves: axis is the arm path
        sl = (part == PARTS.index('cardigan')) & (np.sign(x) == s) & (np.abs(x) > 0.118)
        if sl.any():
            pts = np.array(C.ARM[s]); Q = np.stack([x[sl], y[sl], z[sl]], -1)
            dd = np.linalg.norm(Q[:, None] - pts[None], axis=-1); i = np.argmin(dd, 1)
            ax[sl] = pts[i]
    for s in (1, -1):
        so = ((part == PARTS.index('sock')) | (part == PARTS.index('shoe'))) & (np.sign(x) == s)
        ax[so] = np.stack([np.full(so.sum(), 0.084 * s), y[so], np.full(so.sum(), 0.01)], -1)
    inner = reg == -2          # clothes carry −1 − shell in `reg` (shell 1 = the inside of a solidified garment)

    # ---- body (fur, inner ears)
    b = is_('body')
    put(b, C.FUR)
    for s, rn in ((1, 'earL'), (-1, 'earR')):
        # no per-face region gate (its stair-step boundary showed as a jagged edge at 3/4): the ear's side + the
        # front-facing test below bound the patch smoothly
        e = b & (np.sign(x) == s) & (reg != REGIONS.index('torso'))
        m = C.ear_mark(np.stack([x, y, z], -1), s)
        m = np.minimum(m, (nrm[..., 2] - 0.25) * 0.02)          # the front of the ear only (soft at the rim)
        # only on the ear itself: above its base line (inner base EAR_A → outer base EAR_B) — the head faces cut
        # into the ear region round the base stay fur, as on the sheet
        (ax_, ay_), (bx_, by_) = C.EAR_A, C.EAR_B
        yb = ay_ + (x * s - ax_) * (by_ - ay_) / (bx_ - ax_)
        m = np.minimum(m, (y - yb - 0.05))
        put(e, C.INNER, np.clip(m / 0.0012 + 0.5, 0, 1))
    # ---- cardigan: cream knit; rib hem + cuffs (rib lines), button band lines along the open front, insides in shade
    cd = is_('cardigan')
    put(cd, C.CARD)
    Pk = np.stack([x, y, z], -1)
    sleeve = cd & (np.abs(x) > 0.118) & (C.sleeve_mask(Pk) | (np.abs(x) > 0.13))
    body_c = cd & ~sleeve
    hem = body_c & (y < 0.70)
    th = np.arctan2(x, z)
    rib_u = (th * 0.115) / 0.0065
    rib = 1 - np.clip(np.abs((rib_u % 1.0) - 0.5) / 0.12, 0, 1)
    put(hem, C.CARD_RIB, 0.55)
    put(hem, RIB_LINE, rib * 0.9)
    put(body_c, RIB_LINE, _line(y - 0.70, 0.0011))
    for s in (1, -1):
        a, bb = C.ARM[s][-2], C.ARM[s][-1]; axv = (bb - a) / np.linalg.norm(bb - a)
        side = sleeve & (np.sign(x) == s)
        dcuff = (Pk - bb) @ axv + 0.034
        cuff = side & (dcuff > 0)
        e1, e2 = np.cross(axv, [0, 0, 1.0]), None
        e1 /= np.linalg.norm(e1); e2 = np.cross(axv, e1)
        ang = np.arctan2((Pk - bb) @ e2, (Pk - bb) @ e1)
        cr = 1 - np.clip(np.abs(((ang * 0.04 / 0.006) % 1.0) - 0.5) / 0.12, 0, 1)
        put(cuff, C.CARD_RIB, 0.55); put(cuff, RIB_LINE, cr * 0.9)
        put(side, RIB_LINE, _line(dcuff, 0.0011))
    # button band: a line 9 mm in from each open front edge (front, above the rib)
    fr = body_c & (z > 0.03)
    dband = np.abs(x) - (0.026 + 0.03 * C.sstep(0.76, 0.97, y)) - 0.009
    put(fr, CARD_EDGE, _line(dband, 0.0009))
    shade[cd & inner] = 1.0
    # buttons
    for nm, c0 in (('cbtn', C.BTN_C), ('bbtn', C.BTN_B)):
        bt = is_(nm); put(bt, c0)
    # two thread holes on each cardigan button (dark dots)
    for yb in (0.835, 0.775, 0.715):
        for dx in (-0.0018, 0.0018):
            d = np.hypot(x - (0.05 + dx), y - yb)
            put(is_('cbtn') & (z > 0), '#9c8350', np.clip(1 - (d - 0.0009) / 0.0004, 0, 1))
    # ---- blouse: white; placket edge lines
    bl = is_('blouse'); put(bl, C.BLOUSE)
    put(bl & (z > 0.05) & (y < 0.95), PLACKET_LINE, np.maximum(_line(x - 0.009, 0.0006), _line(x + 0.009, 0.0006)))
    shade[bl & inner] = 1.0
    # ---- skirt: pink; pleat fold lines; team stripe
    sk = is_('skirt'); put(sk, C.SKIRT)
    tht = np.arctan2(x, z / 0.95)
    f = (tht / (2 * np.pi) * 14 + 0.5) % 1.0
    put(sk, PLEAT_LINE, np.clip(1 - np.abs(f - 0.5) / 0.018, 0, 1))
    import chloe_soft
    ys = chloe_soft.skirt_level(x, y, z)                   # v4c: the stripe follows the rounded (dipping) hem rows
    st_a = np.clip(1 - (np.abs(ys - 0.521) - 0.0058) / 0.0006, 0, 1)
    put(sk, TEAM_BLUE, np.where(sk, st_a, 0))
    team[sk] = np.maximum(team[sk], st_a[sk])
    shade[sk & inner] = 1.0
    # ---- socks: white; fold band line + light ribs in the band
    so = is_('sock'); put(so, C.SOCK)
    put(so, SOCK_LINE, _line(y - 0.262, 0.0009))
    band = so & (y > 0.262)
    thl = np.arctan2(x - np.sign(x) * 0.082, z - 0.008)
    put(band, SOCK_LINE, (1 - np.clip(np.abs(((thl * 0.05 / 0.006) % 1.0) - 0.5) / 0.15, 0, 1)) * 0.6)
    shade[so & inner] = 1.0
    # ---- shoes (patent), soles
    sh = is_('shoe'); put(sh, C.SHOE); patent[sh & ~inner] = 1.0
    put(sh & inner, '#1c1c1d')
    put(is_('sole'), C.SOLE)
    # ---- team pieces
    for nm, c0 in (('hbow', BOW_PINK), ('tbow', TEAM_BLUE), ('strap', TEAM_BLUE)):
        m = is_(nm); put(m, c0); team[m] = 1.0
    # bow knot crease: a darker line where the loops enter the knot (bow frame |x_local| ≈ 0.021·scale)
    for nm, O, F, sc in (('hbow', C.HBOW_O, C.HBOW_F, 1.06), ('tbow', C.TBOW_O, C.TBOW_F, 0.95)):
        m = is_(nm)
        if m.any():
            L = (Pk - O) @ np.array(F).T / sc
            k = np.clip(1 - (np.abs(np.abs(L[..., 0]) - 0.022)) / 0.0018, 0, 1) * (np.abs(L[..., 1]) < 0.03)
            shade[m] = np.maximum(shade[m], k[m])
    # ---- tank: glass + caps; the ink window (team) is the middle band
    tk = is_('tank'); tc = 0.848 - 0.1
    put(tk, TANK_GLASS)
    put(tk & (np.abs(y - tc) > 0.06), TANK_CAP)
    win = tk & (np.abs(y - tc) < 0.045)
    put(win, TEAM_BLUE); team[win] = 1.0
    put(is_('whisk'), C.WHISK)
    return dict(col=col, team=team, shade=shade, patent=patent, ok=ok)


def dilate(img, ok, it=8):
    """Pad islands outward (texture bleeding) so mips / filtering never pick up the background."""
    img = img.copy(); ok = ok.copy()
    for _ in range(it):
        acc = np.zeros_like(img, dtype=float); cnt = np.zeros(ok.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sh = np.roll(np.roll(ok, dy, 0), dx, 1); v = np.roll(np.roll(img, dy, 0), dx, 1)
            acc += np.where(sh[..., None] if img.ndim == 3 else sh, v, 0); cnt += sh
        new = (~ok) & (cnt > 0)
        img[new] = (acc[new] / cnt[new][..., None]) if img.ndim == 3 else acc[new] / cnt[new]
        ok = ok | new
    return img
