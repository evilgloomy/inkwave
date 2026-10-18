"""Head + face match: engine head close-ups (FRAME=head tools/hifi/apose.mjs) vs the round-2 turnaround heads.
usage: python3 tools/hifi/headmatch.py <dir> <headprefix> <bodyprefix> [views=front,q34,side]
  <headprefix>_<view>[_key].png  FRAME=head renders (x −0.3…0.3, y 0.95…1.55 m), any px/m
  <bodyprefix>_<view>_key.png    full-frame renders at 1000 px/m (only for the leg-centroid alignment, as silhouette.py)
Both are placed in metres (ground line + leg centroid, art 594 px = 1.45 m). Prints the head silhouette IoU (above the
chin line y 1.0, whiskers opened away) and face landmarks (eye disc incl. rim, pupil, highlights, nose, mouth, blush)
for art and engine with the error; writes <headprefix>_headcmp.png (art | engine | overlay per view)."""
import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
ART = 'concepts/chloe/round2/chloe_2d_outfit_A_cardigan_skirt.jpg'
PANELS = {'front': (40, 362), 'q34': (362, 662), 'side': (662, 962)}
APPM = 594 / 1.45
X0, X1, Y0, Y1 = -0.3, 0.3, 0.95, 1.55       # head window (m)
GP = 1000                                    # common grid px/m
d, hp, bp = sys.argv[1], sys.argv[2], sys.argv[3]
views = (sys.argv[4] if len(sys.argv) > 4 else 'front,q34,side').split(',')
art = np.asarray(Image.open(ART).convert('RGB')).astype(int)

def art_place(v):
    x0, x1 = PANELS[v.split('_')[0]]; a = art[:, x0:x1]
    m = ndi.binary_fill_holes(ndi.binary_closing(np.abs(a - 233).sum(2) > 40))
    lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz > 30)[0])
    g = np.nonzero(m.any(1))[0].max() + 1
    r0, r1 = int(g - 0.20 * APPM), int(g - 0.10 * APPM); cx = np.nonzero(m[r0:r1])[1].mean()
    # metres → art pixel: col = x0 + cx + x*APPM, row = g - y*APPM
    return a, m, lambda x, y: (cx + x * APPM, g - y * APPM)

def eng_place(v):
    b = np.asarray(Image.open(f'{d}/{bp}_{v}_key.png').convert('RGB')).astype(int)
    bm = np.abs(b - [255, 0, 255]).sum(2) > 150
    r0, r1 = int(1550 - 0.20 * 1000), int(1550 - 0.10 * 1000); cxm = np.nonzero(bm[r0:r1])[1].mean() / 1000 - 0.5   # leg centroid (m)
    im = np.asarray(Image.open(f'{d}/{hp}_{v}.png').convert('RGB')).astype(int)
    k = np.asarray(Image.open(f'{d}/{hp}_{v}_key.png').convert('RGB')).astype(int)
    m = ndi.binary_fill_holes(np.abs(k - [255, 0, 255]).sum(2) > 150)
    ppm = im.shape[1] / (X1 - X0)
    return im, m, lambda x, y: ((x + cxm - X0) * ppm, (Y1 - y) * ppm), ppm

def to_grid(m, f, ppm_src):
    """Resample a mask onto the common grid (x X0…X1, y Y0…Y1 at GP px/m) through the metres→pixel map f."""
    W, H = int((X1 - X0) * GP), int((Y1 - Y0) * GP)
    xs = X0 + (np.arange(W) + 0.5) / GP; ys = Y1 - (np.arange(H) + 0.5) / GP
    c, _ = f(xs, 0 * xs); _, r = f(0 * ys, ys)
    c = np.clip(np.round(c).astype(int), 0, m.shape[1] - 1); r = np.clip(np.round(r).astype(int), 0, m.shape[0] - 1)
    return m[r[:, None], c[None, :]]

def landmarks(im, m, f, ppm):
    """Face landmarks in metres. im RGB int, f metres→pixel."""
    inv = lambda c, r: ((c - f(0, 0)[0]) / ppm, (f(0, 0)[1] - r) / ppm)
    R, G, B = im[..., 0], im[..., 1], im[..., 2]; S = im.sum(2)
    top = int(f(0, 1.0)[1])
    gold = (R > 140) & (G > 85) & (B < 120) & (R - B > 60); gold[top:] = False; gold[:int(f(0, 1.215)[1])] = False   # eyes only (not the bow)
    gold[int(f(0, 1.06)[1]):] = False
    dark = S < 60
    out = {}
    lab, n = ndi.label(gold); sz = ndi.sum(gold, lab, range(1, n + 1))
    eyes = []
    for i in np.argsort(-sz)[:2]:
        g1 = lab == i + 1
        if g1.sum() < 10: continue
        cand = (dark | g1)
        cl, _ = ndi.label(cand); ids = np.unique(cl[g1]); comp = np.isin(cl, ids[ids > 0])
        disc = ndi.binary_fill_holes(comp)
        rr = max(1, int(0.006 * ppm)); disc = ndi.binary_opening(disc, np.ones((2 * rr + 1, 2 * rr + 1), bool))
        # keep the disc's component that holds the gold
        cl2, _ = ndi.label(disc); ids = np.unique(cl2[g1 & disc]); disc = np.isin(cl2, ids[ids > 0])
        ys, xs = np.nonzero(disc)
        if not len(ys): continue
        inner = ndi.binary_erosion(disc, iterations=max(1, int(0.008 * ppm)))
        pup = inner & dark & ~g1; py, px = np.nonzero(pup)
        hl = inner & (im.min(2) > 200); hlab, hn = ndi.label(hl); hs = sorted([(ndi.sum(hl, hlab, j), j) for j in range(1, hn + 1)], reverse=True)
        e = {'c': inv(xs.mean(), ys.mean()), 'w': (xs.max() - xs.min() + 1) / ppm, 'h': (ys.max() - ys.min() + 1) / ppm}
        if len(px): e['pupil'] = inv(px.mean(), py.mean()); e['pw'] = (px.max() - px.min() + 1) / ppm; e['ph'] = (py.max() - py.min() + 1) / ppm
        e['hl'] = []
        for s_, j in hs[:2]:
            yy, xx = np.nonzero(hlab == j); e['hl'].append((inv(xx.mean(), yy.mean()), 2 * np.sqrt(s_ / np.pi) / ppm))
        eyes.append(e)
    eyes.sort(key=lambda e: e['c'][0]); out['eyes'] = eyes
    # nose + mouth: darkest strokes in the muzzle box below the eyes, centred between them
    cxf = np.mean([e['c'][0] for e in eyes]) if len(eyes) == 2 else 0.0
    for key, hw, ya, yb in (('nose', 0.035, 1.1, 1.06), ('mouth', 0.06, 1.058, 1.015)):
        c0, c1 = f(cxf - hw, 0)[0], f(cxf + hw, 0)[0]; r0, r1 = f(0, ya)[1], f(0, yb)[1]
        box = np.zeros_like(dark); box[int(r0):int(r1), int(c0):int(c1)] = True
        ys, xs = np.nonzero((S < 45) & box & m)
        if len(ys) > 3:
            X, Y = inv(xs, ys)
            out[key] = ((X.mean(), Y.mean()), X.max() - X.min(), Y.max() - Y.min())
    pink = (R > 120) & (R - G > 40) & (B > 60) & (B - G > -10); pink[:int(f(0, 1.11)[1])] = False; pink[top:] = False
    bl = []
    ys, xs = np.nonzero(pink)
    if len(ys):
        X, Y = inv(xs, ys)
        for sd in (X < cxf, X >= cxf):     # one blush per side (the sheet's hatching splits it into strokes)
            if sd.sum() < 0.00008 * ppm * ppm: continue
            bl.append(((X[sd].mean(), Y[sd].mean()), X[sd].max() - X[sd].min(), Y[sd].max() - Y[sd].min()))
    out['blush'] = bl
    return out

def fmt(p): return f'({p[0]:+.3f},{p[1]:.3f})'
tiles = []; ious = {}
for v in views:
    a, am, fa = art_place(v)
    e, em, fe, eppm = eng_place(v)
    A = to_grid(am, fa, APPM); E = to_grid(em, fe, eppm)
    cut = int((Y1 - 1.0) * GP); A[cut:] = False; E[cut:] = False
    k = np.ones((7, 7), bool); A = ndi.binary_opening(A, k); E = ndi.binary_opening(E, k)
    iou_leg = (A & E).sum() / (A | E).sum()
    # head-centred: shift the engine head so the head-mask centroids line up horizontally (the sheet's 3/4 + side
    # stance puts the legs differently under the head); vertical stays absolute (scale + ground)
    dxp = int(round(np.nonzero(A)[1].mean() - np.nonzero(E)[1].mean())); E = np.roll(E, dxp, axis=1); dxm = dxp / GP
    iou = (A & E).sum() / (A | E).sum(); ious[v] = iou
    print(f'== {v}: head IoU {iou:.3f} (head-centred, engine shifted {dxm*1000:+.0f} mm) · {iou_leg:.3f} leg-aligned')
    fe0 = fe; fe = lambda x, y, fe0=fe0, dxm=dxm: fe0(np.asarray(x) - dxm, y)
    La = landmarks(a, am, fa, APPM); Le = landmarks(e, em, fe, eppm)
    for i, (ea, ee) in enumerate(zip(La['eyes'], Le['eyes'])):
        err = np.hypot(ee['c'][0] - ea['c'][0], ee['c'][1] - ea['c'][1])
        print(f'  eye{i}: art {fmt(ea["c"])} {ea["w"]:.3f}×{ea["h"]:.3f}  eng {fmt(ee["c"])} {ee["w"]:.3f}×{ee["h"]:.3f}  Δ {err*1000:.1f} mm  size Δ {(ee["w"]-ea["w"])*1000:+.0f}/{(ee["h"]-ea["h"])*1000:+.0f} mm')
        if 'pupil' in ea and 'pupil' in ee:
            print(f'     pupil: art {fmt(ea["pupil"])} {ea["pw"]:.3f}×{ea["ph"]:.3f}  eng {fmt(ee["pupil"])} {ee["pw"]:.3f}×{ee["ph"]:.3f}')
        print(f'     highlights: art {[(fmt(p), round(r, 3)) for p, r in ea["hl"]]}  eng {[(fmt(p), round(r, 3)) for p, r in ee["hl"]]}')
    if len(La['eyes']) != len(Le['eyes']): print(f'  eyes found: art {len(La["eyes"])} eng {len(Le["eyes"])}')
    for k_ in ('nose', 'mouth'):
        if k_ in La and k_ in Le:
            (pa, wa, ha), (pe, we, he) = La[k_], Le[k_]
            print(f'  {k_}: art {fmt(pa)} {wa:.3f}×{ha:.3f}  eng {fmt(pe)} {we:.3f}×{he:.3f}  Δ {np.hypot(pe[0]-pa[0], pe[1]-pa[1])*1000:.1f} mm')
        else: print(f'  {k_}: art {k_ in La} eng {k_ in Le}')
    print(f'  blush art {[(fmt(p), round(w, 3), round(h, 3)) for p, w, h in La["blush"]]}')
    print(f'  blush eng {[(fmt(p), round(w, 3), round(h, 3)) for p, w, h in Le["blush"]]}')
    # tile: art crop | engine crop | overlay, all at the grid scale (x2 for legibility)
    def crop(im, f, ppm):
        W, H = int((X1 - X0) * GP), int((Y1 - Y0) * GP)
        xs = X0 + (np.arange(W) + 0.5) / GP; ys = Y1 - (np.arange(H) + 0.5) / GP
        c, _ = f(xs, 0 * xs); _, r = f(0 * ys, ys)
        c = np.clip(np.round(c).astype(int), 0, im.shape[1] - 1); r = np.clip(np.round(r).astype(int), 0, im.shape[0] - 1)
        return im[r[:, None], c[None, :]].astype(np.uint8)
    ac = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((a.shape[1] * 4, a.shape[0] * 4), Image.LANCZOS)).astype(int)
    fa4 = lambda x, y: tuple(np.asarray(t) * 4 for t in fa(x, y))
    t1 = crop(ac, fa4, APPM * 4); t2 = crop(e, fe, eppm)
    t3 = np.full(t1.shape, 255, np.uint8); t3[A & ~E] = (230, 60, 60); t3[E & ~A] = (40, 170, 230); t3[A & E] = (150, 150, 150)
    blend = (t1.astype(int) * 0.5 + t2.astype(int) * 0.5).astype(np.uint8)
    tiles.append(np.concatenate([t1, t2, t3, blend], 1))
    print()
print('head IoU', ' '.join(f'{k} {v:.3f}' for k, v in ious.items()), f'mean {np.mean(list(ious.values())):.3f}')
Image.fromarray(np.concatenate(tiles, 0)).save(f'{d}/{hp}_headcmp.png')
