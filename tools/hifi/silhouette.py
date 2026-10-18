"""Silhouette match: engine A-pose (tools/hifi/apose.mjs) vs the round-2 turnaround.
usage: python3 tools/hifi/silhouette.py <dir> <prefix> [--profile]
Masks at the engine scale (1000 px/m); art scaled from its 1.45 m figure (594 px → 409.7 px/m), both aligned on the
ground line and the leg centroid (0.12–0.30 m). Prints IoU per view + a width profile; writes <prefix>_overlay.png."""
import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
from PIL import Image
from scipy import ndimage as ndi
ART = 'concepts/chloe/round2/chloe_2d_outfit_A_cardigan_skirt.jpg'
PANELS = {'front': (40, 362), 'side': (662, 962), 'back': (962, 1262)}
APPM, EPPM, EH, EGROUND = 594 / 1.45, 1000, 1600, 1550
d, prefix = sys.argv[1], sys.argv[2]
art = np.asarray(Image.open(ART).convert('RGB')).astype(int)

def art_mask(v):
    x0, x1 = PANELS[v]
    a = art[:, x0:x1]
    m = np.abs(a - 233).sum(2) > 40
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=1))
    lab, n = ndi.label(m); sizes = ndi.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, 1 + np.nonzero(sizes > 30)[0])
    ground = np.nonzero(m.any(1))[0].max() + 1
    im = Image.fromarray((m * 255).astype(np.uint8))
    s = EPPM / APPM
    im = im.resize((round(im.width * s), round(im.height * s)), Image.BILINEAR)
    return np.asarray(im) > 127, ground * s

def eng_mask(v):
    a = np.asarray(Image.open(f'{d}/{prefix}_{v}_key.png').convert('RGB')).astype(int)
    m = np.abs(a - np.array([255, 0, 255])).sum(2) > 150
    return ndi.binary_fill_holes(m), EGROUND

def leg_cx(m, ground):
    r0, r1 = int(ground - 0.20 * EPPM), int(ground - 0.10 * EPPM)
    ys, xs = np.nonzero(m[r0:r1]); return xs.mean()

def place(m, ground, cx, W=1100, H=1650, G=1580):
    """Shift a mask so the ground sits at row G and the leg centroid at column W/2."""
    out = np.zeros((H, W), bool)
    dy, dx = int(round(G - ground)), int(round(W / 2 - cx))
    ys, xs = np.nonzero(m); ys, xs = ys + dy, xs + dx
    k = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); out[ys[k], xs[k]] = True
    return out

res, resb, tiles = {}, {}, []
for v in PANELS:
    am, ag = art_mask(v); em, eg = eng_mask(v)
    A = place(am, ag, leg_cx(am, ag)); E = place(em, eg, leg_cx(em, eg))
    iou = (A & E).sum() / (A | E).sum(); res[v] = iou
    # body-only masks (whiskers removed by an opening) for the profile + a second IoU
    k = np.ones((9, 9), bool)
    Ab, Eb = ndi.binary_opening(A, k), ndi.binary_opening(E, k)
    resb[v] = (Ab & Eb).sum() / (Ab | Eb).sum()
    t = np.full(A.shape + (3,), 255, np.uint8)
    t[A & ~E] = (230, 60, 60); t[E & ~A] = (40, 170, 230); t[A & E] = (120, 120, 120)
    tiles.append(t)
    if '--profile' in sys.argv:
        print(f'-- {v} body width profile (m, whiskers removed): height  art  engine  diff   extents')
        for h in np.arange(0.05, 1.46, 0.05):
            r = int(1580 - h * EPPM)
            def ext(M):
                xs = np.nonzero(M[r])[0]; return ((xs.min() - 550) / EPPM, (xs.max() - 550) / EPPM) if len(xs) else (0.0, 0.0)
            a, e = ext(Ab), ext(Eb)
            print(f'   {h:4.2f}  {a[1]-a[0]:.3f}  {e[1]-e[0]:.3f}  {(e[1]-e[0])-(a[1]-a[0]):+.3f}   art[{a[0]:+.3f},{a[1]:+.3f}] eng[{e[0]:+.3f},{e[1]:+.3f}]')
    for M, n in ((A, 'art'), (E, 'eng')):
        ys = np.nonzero(M.any(1))[0]; print(f'   {v} {n}: top {(1580 - ys.min()) / EPPM:.3f} m')
Image.fromarray(np.concatenate(tiles, 1)).save(f'{d}/{prefix}_overlay.png')
print('IoU', ' '.join(f'{k} {v:.3f}' for k, v in res.items()), f'mean {np.mean(list(res.values())):.3f}')
print('IoU body (no whiskers)', ' '.join(f'{k} {v:.3f}' for k, v in resb.items()), f'mean {np.mean(list(resb.values())):.3f}')
