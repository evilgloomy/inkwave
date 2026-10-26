"""Silhouette contour roundness: how much of the body outline is near-straight, art vs toon renders.

usage: HERO=momo python3 tools/hifi/contour_metric.py <render dir> [<render dir> …] [--png out.png] [--regions out.png]
Masks come from silhouette_toon (sheet scale, ground + leg aligned; art = the r2 turnaround panel). The outer contour
is traced sub-pixel on a lightly blurred mask, resampled every 2.5 mm, and its tangent angle smoothed along the arc
(σ = 1 cm). Curvature κ is the turn over a 3 cm window / 3 cm. Reported for the body band y 0.05…1.0 m (no head):
  straight%  share of contour length with |κ| < 3 rad/m (radius > 33 cm: reads as a straight edge at sheet size)
  run        longest near-straight stretch (cm)
  mean|κ|    mean absolute curvature (rad/m)
  box%       share that is near-straight AND within 6° of vertical / horizontal — parallel columns, flat shoulders, flat
             hems: what reads as "boxes" (the sheet's straight edges are slanted: tapers, sloped shoulders, A-line)
The same numbers per garment region (per hero: Momo tee / skort / legs+socks / arms; Chloe cardigan / skirt / legs+socks; by flat colour). Lower = rounder. The --png overlay paints straight stretches red on each contour; --regions draws the garment-region contours over each
image (red = box, orange = straight but slanted, green = curved)."""
import sys, os, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import silhouette_toon as ST
import compose_v4 as CV

STEP = 0.0025; SIG = 0.015; WIN = 0.04; K0 = 2.5; Y0, Y1 = 0.05, 1.0
# garment regions by flat colour (sheet scale): name → (class, y band[, |x − centre| limit]); contour points within 1 cm
# of a band cut are not counted (artificial edges). Legs = fur + socks between the shoe tops and the skirt hem.
HERO = os.environ.get('HERO', 'chloe')
REGIONS_BY = dict(
    momo=dict(tee=('cream', 0.70, 0.995), skort=('char', 0.45, 0.80), legs=('legsock', 0.10, 0.55), arms=('orange', 0.58, 0.88)),
    # Chloe: black fur legs + white knee socks, pink skirt (+ blue stripe), cream cardigan (its sleeves = the arms). The
    # black tail hangs at leg height: legs are kept within 0.15 m of the body centre
    chloe=dict(cardigan=('card', 0.60, 0.995), skirt=('skirt', 0.44, 0.74), legs=('legsock', 0.10, 0.55, 0.15)),
    # Honey: green bomber + cream sleeves, red-brown tartan skirt, golden fur legs + cream crew socks (the plume tail
    # hangs at hem height behind her: legs kept within 0.18 m of the body centre)
    honey=dict(jacket=('jacket', 0.53, 0.99), skirt=('skirt', 0.38, 0.72), legs=('legsock', 0.08, 0.42, 0.18)),
    # Bluebell: cream blouse (+ puff sleeves), dusty-blue culottes, cream frilly socks (seal tail hangs beside the hem:
    # legs kept within 0.15 m of the centre)
    bluebell=dict(blouse=('cream', 0.82, 0.99), skirt=('skirt', 0.32, 0.80), legs=('legsock', 0.06, 0.28, 0.15)),
    # Dumpling: cream turtleneck (+ sleeves), mustard shortalls, grey / cream striped knee socks (the tail sweeps out to
    # her left at sock height: legs kept within 0.18 m of the centre)
    dumpling=dict(top=('cream', 0.80, 0.99), skirt=('skirt', 0.39, 0.78), legs=('legsock', 0.10, 0.38, 0.18)),
    # Patch: denim jacket (+ sleeves), mint tiered tulle skirt, white legs + knee socks (the calico tail curls out to her
    # right at 0.35 … 0.45: legs kept within 0.17 m of the centre)
    patch=dict(jacket=('denim', 0.68, 0.99), skirt=('skirt', 0.46, 0.74), legs=('legsock', 0.08, 0.46, 0.17)),
    # Mochi: powder-blue sleeveless romper (top / shorts), white fur legs + white ankle socks (the pompom tail sits
    # on the seat: legs kept within 0.16 m of the centre)
    mochi=dict(top=('blue', 0.68, 0.99), skirt=('blue', 0.47, 0.70), legs=('legsock', 0.08, 0.47, 0.16)),
    # Pip: lilac knit dress (bodice + puff sleeves; A-line skirt + grey hem band), fawn legs + cream leg warmers between
    # the boot tops and the hem (the curled tail sits at 0.46 … 0.64 behind her: legs kept within 0.15 m of the centre)
    pip=dict(top=('lilac', 0.72, 0.95), skirt=('dress', 0.37, 0.74, 0.3), legs=('legsock', 0.16, 0.37, 0.15)))
REGIONS = REGIONS_BY.get(HERO, REGIONS_BY['momo'])
CENTRE_CLASS = dict(chloe='skirt', honey='skirt', bluebell='skirt', dumpling='skirt', patch='skirt', mochi='blue', pip='lilac').get(HERO, 'char')


def classes(im):
    A = np.asarray(im).astype(int); R, G, B = A[..., 0], A[..., 1], A[..., 2]
    mx, mn = A.max(2), A.min(2)
    if HERO == 'chloe':
        dark = (mx < 80) & (mx - mn < 25)
        # the flat sheet / render background (232–233 grey) passes a 'white' test: background = flat grey connected to
        # the border, socks = white that is not background
        flat = (np.abs(A - 232.5) <= 4.5).all(2)
        lab, _ = ndi.label(flat); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bg = np.isin(lab, edge[edge > 0])
        sock = (mn > 200) & (R - B < 35) & ~bg
        skirt = ((R > 150) & (R - G > 60) & (R - B > 45)) | ((B > R + 40) & (B > 120))
        card = (R > 200) & (G > 170) & (R - B >= 30) & (R - B < 100)
        return dict(dark=dark, sock=sock, skirt=skirt, card=card, legsock=dark | sock, char=skirt)
    if HERO == 'honey':
        green = (G > R + 8) & (G > B + 4) & (mx < 140)
        sleeve = (R > 225) & (G > 205) & (R - B >= 28) & (R - B < 62) & (mx - mn > 20)
        skirt = ((R > 80) & (R - G > 35) & (R - B > 45) & (mx < 215) & (G < 150)) | ((R > 200) & (R - B > 25) & (R - B < 75) & (G > 185) & (G < 225) & (mn < 200) & False)
        fur = (R > 200) & (R - B > 95) & (G > 140) & (G < 215)
        sock = (R > 225) & (G > 210) & (R - B >= 30) & (R - B < 70)
        return dict(jacket=green | sleeve, skirt=skirt, legsock=fur | sock, char=skirt)
    if HERO == 'dumpling':
        skirt = (R > 150) & (R - B > 70) & (G > 100) & (G < R - 20)
        cream = (mn > 190) & (R - B >= 5) & (R - B < 45)
        grey = (mx - mn < 16) & (mx > 140) & (mx < 215)
        return dict(skirt=skirt, cream=cream, legsock=cream | grey, char=skirt)
    if HERO == 'patch':
        denim = (B > R + 25) & (B > 140) & (G > R + 5)
        skirt = (G > R + 18) & (G > B + 4) & (G > 170)
        flat = (np.abs(A - 233) <= 5).all(2)
        lab, _ = ndi.label(flat); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bg = np.isin(lab, edge[edge > 0])
        white = (mn > 205) & (mx - mn < 22) & ~bg
        return dict(denim=denim, skirt=skirt, legsock=white, char=skirt)
    if HERO == 'mochi':
        blue = (B > R + 25) & (B > 150) & (G > R + 10)
        flat = (np.abs(A - (245 if A[2, 2, 0] > 240 else 232)) <= 4).all(2)
        lab, _ = ndi.label(flat); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bg = np.isin(lab, edge[edge > 0])
        white = (mn > 200) & (mx - mn < 26) & ~bg
        return dict(blue=blue, legsock=white, char=blue)
    if HERO == 'pip':
        lilac = (B > G + 15) & (R > G + 3) & (B > 150)
        grey = (mx - mn < 18) & (mx > 110) & (mx < 212)
        flat = (np.abs(A - 232.5) <= 4.5).all(2)
        lab, _ = ndi.label(flat); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bg = np.isin(lab, edge[edge > 0])
        fawn = (R - B > 55) & (R > 170) & (G > 130)
        cream = (mn > 185) & (R - B >= 14) & (R - B < 55) & ~bg
        return dict(lilac=lilac, dress=lilac | grey, legsock=fawn | cream, char=lilac)
    if HERO == 'bluebell':
        skirt = (B > R + 25) & (B > 110)
        cream = (mn > 195) & (R - B >= 5) & (R - B < 45)
        return dict(skirt=skirt, cream=cream, legsock=cream, char=skirt)
    orange = (R > 150) & (R - B > 80) & (G > 70) & (G < R - 30)
    char = (mx < 125) & (mx - mn < 30)
    cream = (mn > 135) & (R - B >= 9) & (R - B < 80) & ~orange
    return dict(orange=orange, char=char, cream=cream, legsock=orange | cream)


def region_contours(im, view):
    """{region: [contour arrays (m)]} of the garment regions of a sheet-scale image (art panel / to_art_scale render)."""
    K = classes(im); H, W = K['char'].shape
    yy = (CV.ART_GROUND - np.arange(H)[:, None]) / CV.ART_PPM * np.ones((1, W))
    xx = np.ones((H, 1)) * (np.arange(W)[None] - W / 2) / CV.ART_PPM
    out = {}
    cx = _cx(K[CENTRE_CLASS], xx, yy)
    for name, (cl, y0, y1, *xl) in REGIONS.items():
        if name == 'arms' and view != 'front': continue
        m = K[cl] & (yy > y0) & (yy < y1)
        if name == 'arms': m &= np.abs(xx - cx) > 0.12
        if xl: m &= np.abs(xx - cx) < xl[0]
        if name in ('skirt',): m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3))     # pleat ink lines split it
        m = ndi.binary_opening(m, iterations=1)
        lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1))
        cs = []
        for i in np.nonzero(sz > 0.0012 * CV.ART_PPM ** 2)[0]:
            P = contour(lab == i + 1)
            keep = (P[:, 1] > y0 + 0.01) & (P[:, 1] < y1 - 0.01)
            cs.append((P, keep))
        out[name] = cs
    return out


def _cx(char, xx, yy):
    m = char & (yy > 0.55) & (yy < 0.7)
    return xx[m].mean() if m.any() else 0.0


def region_stats(im, view):
    """{region: (straight share, box share)} of the garment-region contours."""
    res = {}
    for name, cs in region_contours(im, view).items():
        L = st = bx = 0
        for P, keep in cs:
            k, ax = curvature(P, True); s_ = keep & (np.abs(k) < K0)
            L += keep.sum(); st += s_.sum(); bx += (s_ & ax).sum()
        res[name] = (st / max(L, 1), bx / max(L, 1))
    return res


def contour(m):
    """Longest outer contour of a mask, in metres (x right, y up from the ground row), resampled every STEP."""
    f = ndi.gaussian_filter(np.pad(m.astype(float), 4), 0.8)
    cs = measure.find_contours(f, 0.5)
    c = max(cs, key=len) - 4
    ppm = CV.ART_PPM
    P = np.stack([c[:, 1] / ppm, (CV.ART_GROUND - c[:, 0]) / ppm], 1)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    ss = np.arange(0, s[-1], STEP)
    return np.stack([np.interp(ss, s, P[:, 0]), np.interp(ss, s, P[:, 1])], 1)


AX = np.deg2rad(6.0)    # 'box' = near-straight AND within 6° of vertical / horizontal (parallel sides, flat hems)


def curvature(P, with_axis=False):
    d = np.gradient(P, axis=0); th = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    th = ndi.gaussian_filter1d(th, SIG / STEP, mode='wrap')
    w = int(round(WIN / STEP / 2))
    k = (np.roll(th, -w) - np.roll(th, w)) / WIN
    if not with_axis: return k
    a = np.mod(th, np.pi / 2); axis = np.minimum(a, np.pi / 2 - a) < AX
    return k, axis


def stats(m):
    P = contour(m); k, ax = curvature(P, True)
    band = (P[:, 1] > Y0) & (P[:, 1] < Y1)
    st = band & (np.abs(k) < K0)
    box = (st & ax).sum() / max(band.sum(), 1)
    # longest straight run (consecutive samples)
    run = best = 0
    for v in st:
        run = run + 1 if v else 0; best = max(best, run)
    return dict(straight=st.sum() / max(band.sum(), 1), box=box, run=best * STEP, kmean=np.abs(k[band]).mean(), P=P, st=st & ax, band=band)


def region_png(dirs, out):
    """Garment-region contours over the (faded) art and renders, per view: where the box / straight stretches are."""
    tiles = []
    for v in ST.VIEWS:
        for name in ['art'] + list(dirs):
            im = CV.art_panel(v) if name == 'art' else CV.to_art_scale(Image.open(os.path.join(name, f'toon_{v}.png')).convert('RGB'))
            bg = Image.blend(im.convert('RGB'), Image.new('RGB', im.size, 'white'), 0.6); g = ImageDraw.Draw(bg)
            for reg, cs in region_contours(im, v).items():
                for P, keep in cs:
                    k, ax = curvature(P, True); st = np.abs(k) < K0
                    X = P[:, 0] * CV.ART_PPM; Yp = CV.ART_GROUND - P[:, 1] * CV.ART_PPM
                    for i in range(len(P) - 1):
                        if not keep[i]: continue
                        col = (220, 30, 30) if st[i] and ax[i] else ((240, 150, 0) if st[i] else (30, 160, 60))
                        g.line([(X[i], Yp[i]), (X[i + 1], Yp[i + 1])], fill=col, width=2)
            g.text((6, 6), f"{os.path.basename(name.rstrip('/'))} {v}", fill=(0, 0, 0)); tiles.append(bg.crop((40, 0, bg.size[0] - 40, bg.size[1])))
    W, H = tiles[0].size; sheet = Image.new('RGB', (W * len(tiles), H), 'white')
    for i, t in enumerate(tiles): sheet.paste(t, (i * W, 0))
    sheet.save(out)


def report(dirs, png=None):
    rows = []; tiles = []
    first = True
    for d in dirs:
        M = ST.masks(d)
        for v, (A, E) in M.items():
            for name, m in ((('art', A),) if first else ()) + ((d, E),):
                r = stats(m); rows.append((name, v, r))
                if png:
                    im = Image.new('RGB', (A.shape[1], A.shape[0]), 'white'); g = ImageDraw.Draw(im)
                    P = r['P']; X = P[:, 0] * CV.ART_PPM; Yp = CV.ART_GROUND - P[:, 1] * CV.ART_PPM
                    for i in range(len(P) - 1):
                        col = (220, 40, 40) if r['st'][i] else ((40, 40, 40) if r['band'][i] else (190, 190, 190))
                        g.line([(X[i], Yp[i]), (X[i + 1], Yp[i + 1])], fill=col, width=2)
                    g.text((6, 6), f"{os.path.basename(name.rstrip('/'))} {v}  box {r['box']*100:.0f}%", fill=(0, 0, 0))
                    tiles.append((v, name, im))
        first = False
    for name, v, r in rows:
        im = CV.art_panel(v) if name == 'art' else CV.to_art_scale(Image.open(os.path.join(name, f'toon_{v}.png')).convert('RGB'))
        r['regions'] = region_stats(im, v)
        rg = '  '.join(f'{k} {x[1]*100:3.0f}/{x[0]*100:3.0f}' for k, x in r['regions'].items())
        r['gbox'] = np.mean([x[1] for x in r['regions'].values()])
        print(f"{os.path.basename(name.rstrip('/')):14s} {v:5s}  outline box {r['box']*100:4.1f}% straight {r['straight']*100:4.1f}% mean|k| {r['kmean']:5.2f} | garments box/straight %: {rg} | garment box mean {r['gbox']*100:4.1f}%")
    if png:
        views = list(dict.fromkeys(v for v, _, _ in tiles)); names = list(dict.fromkeys(n for _, n, _ in tiles))
        W, H = tiles[0][2].size
        sheet = Image.new('RGB', (W * len(names) * len(views), H), 'white')
        for v, n, im in tiles: sheet.paste(im, ((views.index(v) * len(names) + names.index(n)) * W, 0))
        sheet.save(png)
    return rows


if __name__ == '__main__':
    a = sys.argv[1:]; png = None
    if '--png' in a: i = a.index('--png'); png = a[i + 1]; a = a[:i] + a[i + 2:]
    if '--regions' in a: i = a.index('--regions'); rp = a[i + 1]; a = a[:i] + a[i + 2:]; region_png(a, rp)
    report(a, png)
