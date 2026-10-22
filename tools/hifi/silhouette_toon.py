"""Silhouette match of the Blender toon renders (chloe_asset.py `toon` stage, ortho 1.55 m, y 0.74 at the centre)
against the round-2 turnaround, front / 3/4 / side.
usage: python3 tools/hifi/silhouette_toon.py <render dir> [--profile] [--png out.png]
Both masks are put at the sheet's scale (594 px = 1.45 m), aligned on the ground line and the leg centroid.
--png: overlay, red = art only, blue = render only, grey = both. IoU 'body' = after a 9 px opening (whiskers / tail tip / thin straps removed)."""
import sys, os, warnings, numpy as np
warnings.filterwarnings('ignore')
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compose_v4 as CV
from compose_v4 import to_art_scale

VIEWS = ('front', 'q34', 'side')


def clean(m):
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=1))
    lab, n = ndi.label(m); sizes = ndi.sum(m, lab, range(1, n + 1))
    return np.isin(lab, 1 + np.nonzero(sizes > 30)[0])


def art_mask(v):
    x0, x1 = CV.PANELS[v]; a = np.asarray(Image.open(CV.ART).convert('RGB')).astype(int)[:720, x0:x1]
    return clean(np.abs(a - CV.ART_BG).sum(2) > 40)


def render_mask(d, v):
    a = np.asarray(to_art_scale(Image.open(os.path.join(d, f'toon_{v}.png')).convert('RGB'), w=420)).astype(int)
    return clean(np.abs(a - 233).sum(2) > (7 if CV.WHITE_FUR else 24))   # white fur (Patch): the render bg is flat 232


def place(m, W=420):
    ys, xs = np.nonzero(m); g = ys.max()
    k = (ys > g - 0.20 * CV.ART_PPM) & (ys < g - 0.04 * CV.ART_PPM); cx = xs[k].mean()
    out = np.zeros((720, W), bool); ys2, xs2 = ys + (CV.ART_GROUND - g), xs + int(round(W / 2 - cx))  # shift rounded once (a per-pixel round ties to even -> stripes)
    ok = (ys2 >= 0) & (ys2 < 720) & (xs2 >= 0) & (xs2 < W); out[ys2[ok], xs2[ok]] = True
    return out


def masks(d):
    return {v: (place(art_mask(v)), place(render_mask(d, v))) for v in VIEWS}


def iou(A, B): return (A & B).sum() / max((A | B).sum(), 1)


def report(d, profile=False, png=None):
    res = {}; tiles = []
    for v, (A, E) in masks(d).items():
        t = np.full(A.shape + (3,), 255, np.uint8)
        t[A & ~E] = (230, 60, 60); t[E & ~A] = (40, 170, 230); t[A & E] = (150, 150, 150); tiles.append(t)
        k = np.ones((9, 9), bool); Ab, Eb = ndi.binary_opening(A, k), ndi.binary_opening(E, k)
        res[v] = (iou(A, E), iou(Ab, Eb))
        if profile:
            print(f'-- {v}: height  art  render  diff (m)   [extents]')
            for h in np.arange(0.1, 1.0, 0.05):
                r = int(round(CV.ART_GROUND - h * CV.ART_PPM))
                def ext(M):
                    xs = np.nonzero(M[r])[0]; return ((xs.min() - 210) / CV.ART_PPM, (xs.max() - 210) / CV.ART_PPM) if len(xs) else (0, 0)
                a, e = ext(Ab), ext(Eb)
                print(f'   {h:4.2f}  {a[1]-a[0]:.3f}  {e[1]-e[0]:.3f}  {(e[1]-e[0])-(a[1]-a[0]):+.3f}  art[{a[0]:+.3f},{a[1]:+.3f}] r[{e[0]:+.3f},{e[1]:+.3f}]')
    if png: Image.fromarray(np.concatenate(tiles, 1)).save(png)
    print(d, 'IoU', ' '.join(f'{v} {a:.3f}' for v, (a, b) in res.items()), f'mean {np.mean([a for a, b in res.values()]):.3f}',
          '| body', ' '.join(f'{v} {b:.3f}' for v, (a, b) in res.items()), f'mean {np.mean([b for a, b in res.values()]):.3f}')
    return res


if __name__ == '__main__':
    report(sys.argv[1], '--profile' in sys.argv, sys.argv[sys.argv.index('--png') + 1] if '--png' in sys.argv else None)
