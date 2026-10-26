"""Review sheets for the Chloe v4 asset: art vs Blender (vs engine) at the sheet's scale, ground-aligned.

usage: python3 tools/hifi/compose_v4.py preview <render_dir> <out.png>
Renders are the orthographic outputs of chloe_asset.py (900 px over 1.55 m, centre y 0.74; head frame 0.56 m at 1.2)."""
import sys, os
from PIL import Image, ImageDraw, ImageFont

# per-heroine turnaround reference: image, view panel columns, px per metre (her 1.45 m figure), ground row, bg grey
REFS = {
    'chloe': dict(art='concepts/chloe/round2/chloe_2d_outfit_A_cardigan_skirt.jpg',
                  panels=dict(front=(40, 362), q34=(362, 662), side=(662, 962), back=(962, 1262)), ppm=594 / 1.45, ground=655, bg=233),
    # Momo (Shiba): r2 2D turnaround, 604 px = 1.45 m; her side / 3/4 views face right (renders: az −80 / −25)
    'momo': dict(art='skins/shiba/concepts/r2_2d/A008_momo_2d_turnaround.png',
                 panels=dict(front=(99, 325), q34=(325, 604), side=(604, 913), back=(913, 1160)), ppm=604 / 1.45, ground=655, bg=245,
                 # the same sheet on its 4096 px guide (face close-ups): px/m, ground row, front-view centre column
                 hires=dict(art='skins/shiba/concepts/r2_2d/A008_momo_2d_turnaround_on_guide_4096x1760.png', ppm=996.6, ground=1595, cx=1002)),
    'honey': dict(art='concepts/roster/r2/honey_golden_retriever/honey_golden_retriever_turnaround.png',
                 panels=dict(front=(0, 327), q34=(327, 630), side=(630, 935), back=(935, 1280)),
                 ppm=519 / 1.45, ground=607, bg=216,
                 hires=dict(art='concepts/roster/r2/honey_golden_retriever/honey_golden_retriever_turnaround_on_guide_4096x1760.png',
                            ppm=1015 / 1.45, ground=1595, cx=1002)),
    # Bluebell (Ragdoll): r2 turnaround, 593 px = 1.45 m (ear tips → soles); side view faces right (mirrored in r2)
    'bluebell': dict(art='concepts/roster/r2/bluebell_ragdoll/bluebell_ragdoll_turnaround.png',
                     panels=dict(front=(0, 350), q34=(350, 664), side=(664, 936), back=(936, 1280)),
                     ppm=593 / 1.45, ground=646, bg=237),
    # Dumpling (Scottish Fold): r2 turnaround, 550 px = 1.45 m (bobble clips → soles); side view faces right
    'dumpling': dict(art='concepts/roster/r2/dumpling_scottish_fold/dumpling_scottish_fold_turnaround.png',
                     panels=dict(front=(30, 345), q34=(345, 633), side=(633, 940), back=(940, 1280)),
                     ppm=550 / 1.45, ground=626, bg=238),
    # Patch (Calico): r3 turnaround, 552 px = 1.45 m (ear tips → soles); side / 3/4 views face right (her right side)
    'patch': dict(art='concepts/roster/r3/patch_calico/patch_calico_turnaround.png',
                  panels=dict(front=(0, 312), q34=(312, 605), side=(605, 925), back=(925, 1280)),
                  ppm=552 / 1.45, ground=625, bg=233, white_fur=True),   # white fur ~(237,234,229) on the 232 render grey
    # Mochi (Bichon): r3b turnaround, 579 px = 1.45 m (bow top → soles); side / 3/4 views face right (her right side)
    'mochi': dict(art='concepts/roster/r3b/mochi_bichon/mochi_bichon_turnaround.png',
                  panels=dict(front=(0, 335), q34=(335, 633), side=(633, 920), back=(920, 1280)),
                  ppm=579 / 1.45, ground=639, bg=245, white_fur=True),   # cream-white fur (255,251,242) on the 245 sheet: outlines + fill
    # Pip (Chihuahua): r3 turnaround, 556 px = 1.45 m (ear tips → soles); her 3/4 view faces LEFT (camera on her left,
    # az +35), the side view faces right (az −80)
    'pip': dict(art='concepts/roster/r3/pip_chihuahua/pip_chihuahua_turnaround.png',
                panels=dict(front=(0, 327), q34=(327, 625), side=(625, 932), back=(932, 1280)),
                ppm=556 / 1.45, ground=628, bg=233,
                hires=dict(art='concepts/roster/r3/pip_chihuahua/pip_chihuahua_turnaround_on_guide_4096x1760.png',
                           ppm=997.2, ground=1598, cx=841)),
}
HERO = 'chloe'
ART = PANELS = ART_PPM = ART_GROUND = ART_BG = None
WHITE_FUR = False   # hero's fur renders within the 40-sum / 14-max bg tolerance: model masks also take a 9-sum term (the render bg is exactly flat)


def set_hero(h):
    """Point every sheet helper (and silhouette_toon) at a heroine's turnaround reference."""
    global HERO, ART, PANELS, ART_PPM, ART_GROUND, ART_BG, WHITE_FUR
    R = REFS[h]; HERO = h; WHITE_FUR = R.get('white_fur', False); ART, PANELS, ART_PPM, ART_GROUND, ART_BG = R['art'], R['panels'], R['ppm'], R['ground'], R.get('bg', 233)


set_hero(os.environ.get('HERO', 'chloe'))


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/TTF/DejaVuSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def to_art_scale(im, ortho=1.55, cy=0.74, w=320, h=720):
    """Rescale an ortho render to the sheet's px/m and put y = 0 on the sheet's ground row."""
    s = ART_PPM / (im.width / ortho)
    r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    ground = (im.height / 2 + cy * im.width / ortho) * s
    out = Image.new('RGB', (w, h), (233, 233, 233))
    out.paste(r, (round(w / 2 - r.width / 2), round(ART_GROUND - ground)))
    return out


def engine_to_art(im, w=320, h=720):
    """tools/hifi/apose.mjs full frame (1000 px/m, x −0.5…0.5, y −0.05…1.55 m) → the sheet's px/m, ground on its row."""
    ppm = im.width / 1.0; s = ART_PPM / ppm
    r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    ground = (1.55 * ppm) * s
    out = Image.new('RGB', (w, h), (233, 233, 233))
    out.paste(r, (round(w / 2 - r.width / 2), round(ART_GROUND - ground)))
    return out


def art_panel(view, w=320):
    a = Image.open(ART).convert('RGB'); x0, x1 = PANELS[view]
    c = a.crop((x0, 0, x1, 720)); out = Image.new('RGB', (w, 720), (233, 233, 233))
    out.paste(c, (round(w / 2 - c.width / 2), 0)); return out


def crop_pad(im, box, bg):
    """crop() that fills outside the image with the background grey (PIL pads with black, which reads as silhouette)."""
    out = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), bg)
    src = Image.new('L', im.size, 255); m = Image.new('L', out.size, 0); m.paste(src.crop(box), (0, 0))
    return Image.composite(im.crop(box), out, m)


def _head_cx(a, top, bot, x0, x1, bg):
    """Column centre of the head (bbox of the non-background pixels between y 1.03 m and the window top)."""
    import numpy as np
    A = np.asarray(a).astype(int)[int(top):int(bot), x0:x1]
    m = np.abs(A - np.array(bg)).sum(2) > 40
    if WHITE_FUR and tuple(bg) == (232, 232, 232): m |= np.abs(A - np.array(bg)).sum(2) > 9
    cols = np.nonzero(m.any(0))[0]
    return x0 + (cols.min() + cols.max() + 1) / 2 if len(cols) else (x0 + x1) / 2


HEAD_CENTRED = False      # True: head crops centred on each head's own bbox (review sheets with a head IoU)


def art_head(view, size=420):
    """Head crop of the sheet panel: y 0.92 … 1.48 m square around the panel centre (or the head's own centre)."""
    a = Image.open(ART).convert('RGB'); x0, x1 = PANELS[view]; cx = (x0 + x1) / 2
    top = ART_GROUND - 1.48 * ART_PPM; bot = ART_GROUND - 0.92 * ART_PPM; hh = bot - top
    if HEAD_CENTRED: cx = _head_cx(a, top, ART_GROUND - 1.03 * ART_PPM, x0, x1, (ART_BG,) * 3)
    return crop_pad(a, (round(cx - hh / 2), round(top), round(cx + hh / 2), round(bot)), (ART_BG,) * 3).resize((size, size), Image.LANCZOS)


def render_head(path, size=420):
    """Blender head frame (0.56 m centred at 1.2) → same 0.92 … 1.48 window as art_head."""
    im = Image.open(path).convert('RGB'); ppm = im.width / 0.56
    top = im.height / 2 - (1.48 - 1.2) * ppm; bot = im.height / 2 - (0.92 - 1.2) * ppm; hh = bot - top
    cx = im.width / 2
    if HEAD_CENTRED: cx = _head_cx(im, top, im.height / 2 - (1.03 - 1.2) * ppm, 0, im.width, (232, 232, 232))
    return crop_pad(im, (round(cx - hh / 2), round(top), round(cx + hh / 2), round(bot)), (232, 232, 232)).resize((size, size), Image.LANCZOS)


def head_iou(art_im, model_im, bg_art, bg_model=(232, 232, 232)):
    """Head silhouette IoU of two same-window head crops (0.92…1.48 m), above the collar (y ≥ 1.03 m), best of ±2 cm
    horizontal shifts (head-centred, as headmatch.py)."""
    import numpy as np
    from scipy import ndimage as ndi
    def mk(im, bg, model=False):
        A = np.asarray(im).astype(int); D = np.abs(A - np.array(bg))
        m = (D.sum(2) > 40) | (D.max(2) > 14)      # max-channel term: light cream fur (tone-mapped ~241,229,205) on the grey
        if model and WHITE_FUR: m |= D.sum(2) > 9  # white fur (Patch) on the exactly flat render grey
        if not model and HERO == 'mochi':          # her fluffy head runs past the 0.56 m window: the cut outline can't be
            flat = (D <= 4).all(2)                 # filled, so take everything that isn't border-connected flat sheet
            lab, _ = ndi.label(flat); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
            m |= ~np.isin(lab, edge[edge > 0])
        m = ndi.binary_fill_holes(ndi.binary_closing(m, np.ones((5, 5), bool)))
        lab, n = ndi.label(m)
        if n > 1: sz = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz > 0.02 * sz.max())[0])
        r = int(round((1.48 - 1.03) / 0.56 * m.shape[0])); m[r:] = False
        return m
    A, E = mk(art_im, bg_art), mk(model_im, bg_model, True)
    sh = int(round(0.02 / 0.56 * A.shape[1]))
    return max(((A & np.roll(E, k, 1)).sum() / max((A | np.roll(E, k, 1)).sum(), 1)) for k in range(-sh, sh + 1))


FACE_WIN = (-0.15, 0.15, 1.04, 1.30)     # face close-up window (x0, x1, y0, y1 m), front view
FACE_TILE = (520, 450)


def face_crop(path, kind):
    """Front face close-up at a common metric window: kind 'art' (the hi-res guide sheet), 'toon' (Blender head frame,
    0.56 m centred on y 1.2) or 'engine' (apose.mjs FRAME=head: x ±0.3, y 0.95…1.55)."""
    if kind == 'art':
        R = REFS[HERO]['hires']; im = Image.open(R['art']).convert('RGB'); ppm, gy, cx, bg = R['ppm'], R['ground'], R['cx'], (ART_BG,) * 3
    else:
        im = Image.open(path).convert('RGB'); bg = (232, 232, 232)
        if kind == 'toon': ppm = im.width / 0.56; gy = im.height / 2 + 1.2 * ppm
        elif kind == 'engine_full': ppm = im.width / 1.0; gy = 1.55 * ppm      # apose.mjs full frame (x ±0.5, y −0.05…1.55)
        else: ppm = im.width / 0.6; gy = 1.55 * ppm
        cx = im.width / 2
    x0, x1, y0, y1 = FACE_WIN
    box = (round(cx + x0 * ppm), round(gy - y1 * ppm), round(cx + x1 * ppm), round(gy - y0 * ppm))
    return crop_pad(im, box, bg).resize(FACE_TILE, Image.LANCZOS)


def label(im, text, xy=(8, 6), sz=18, col=(30, 30, 30)):
    ImageDraw.Draw(im).text(xy, text, fill=col, font=font(sz)); return im


def preview(rdir, out, views=('front', 'q34', 'side')):
    W = 320; rows = []
    top = Image.new('RGB', (W * 2 * len(views), 720), (233, 233, 233))
    for i, v in enumerate(views):
        top.paste(label(art_panel(v), f'art {v}'), (i * 2 * W, 0))
        top.paste(label(to_art_scale(Image.open(os.path.join(rdir, f'toon_{v}.png')).convert('RGB')), f'v4 Blender {v}'), (i * 2 * W + W, 0))
    hs = 420
    heads = Image.new('RGB', (len(views) * (2 * hs + 20), hs + 10), (233, 233, 233))
    x = 0
    for v in views:
        heads.paste(label(art_head(v, hs), f'art {v}'), (x, 5)); x += hs + 5
        heads.paste(label(render_head(os.path.join(rdir, f'toonhead_{v}.png'), hs), f'v4 {v}'), (x, 5)); x += hs + 15
    sheet = Image.new('RGB', (max(top.width, x), 720 + hs + 60), (245, 245, 245))
    label(sheet, 'Chloe outfit A — v4 authored asset (preview): art | Blender toon render (EEVEE + Freestyle ink)', (10, 8), 20)
    sheet.paste(top, (0, 40)); sheet.paste(heads, (0, 40 + 720 + 10))
    sheet.save(out); print('wrote', out, sheet.size)


def v4b(boxy_dir, soft_dir, out, views=('front', 'q34', 'side')):
    """'Too squared off' review: art | v4 boxy | v4b rounded per view at the sheet's scale, then the head row."""
    W = 320; cols = [('art', None), ('v4 boxy', boxy_dir), ('v4b rounded', soft_dir)]
    top = Image.new('RGB', (W * len(cols) * len(views) + 20 * (len(views) - 1), 720), (233, 233, 233))
    hs = 300
    heads = Image.new('RGB', (top.width, hs + 10), (233, 233, 233))
    for i, v in enumerate(views):
        for j, (name, d) in enumerate(cols):
            x = i * (W * len(cols) + 20) + j * W
            body = art_panel(v) if d is None else to_art_scale(Image.open(os.path.join(d, f'toon_{v}.png')).convert('RGB'))
            top.paste(label(body, f'{name} {v}'), (x, 0))
            hd = art_head(v, hs) if d is None else render_head(os.path.join(d, f'toonhead_{v}.png'), hs)
            heads.paste(label(hd, f'{name}'), (x + (W - hs) // 2, 5))
    sheet = Image.new('RGB', (top.width, 720 + hs + 70), (245, 245, 245))
    label(sheet, 'Chloe outfit A — "too squared off" fix: art | v4 boxy | v4b rounded (Blender toon render, EEVEE + Freestyle ink)', (10, 8), 20)
    sheet.paste(top, (0, 40)); sheet.paste(heads, (0, 40 + 720 + 15))
    sheet.save(out); print('wrote', out, sheet.size)


def review_sheet(cols, out, title, views=('front', 'q34', 'side'), sil=True):
    """art + one column per (name, toon render dir), per view at the sheet's scale; then the head row; then (sil) a
    silhouette row — flat black fills aligned on the ground line + legs, labelled with the body IoU against the art."""
    import numpy as np
    from scipy import ndimage as ndi
    import silhouette_toon as ST
    W = 320; cols = [('art', None)] + list(cols); hs = 300; gap = 20
    width = W * len(cols) * len(views) + gap * (len(views) - 1)
    top = Image.new('RGB', (width, 720), (233, 233, 233))
    heads = Image.new('RGB', (width, hs + 10), (233, 233, 233))
    srow = Image.new('RGB', (width, 640), (255, 255, 255))
    M = {d: ST.masks(d) for _, d in cols if d}
    HIOU = {}
    for i, v in enumerate(views):
        for j, (name, d) in enumerate(cols):
            x = i * (W * len(cols) + gap) + j * W
            body = art_panel(v) if d is None else to_art_scale(Image.open(os.path.join(d, f'toon_{v}.png')).convert('RGB'))
            top.paste(label(body, f'{name} {v}'), (x, 0))
            hd = art_head(v, hs) if d is None else render_head(os.path.join(d, f'toonhead_{v}.png'), hs)
            htxt = f'{name}'
            if d is not None and HEAD_CENTRED:
                HIOU[(name, v)] = head_iou(art_head(v, hs), hd, (ART_BG,) * 3); htxt += f'  head IoU {HIOU[(name, v)]:.3f}'
            heads.paste(label(hd, htxt), (x + (W - hs) // 2, 5))
            if sil:
                A = M[next(dd for _, dd in cols if dd)][v][0]
                m = A if d is None else M[d][v][1]
                im = Image.fromarray(np.where(m, 0, 255).astype(np.uint8)).convert('RGB').crop((50, 120, 370, 720))
                txt = f'{name} {v}'
                if d is not None:
                    k = np.ones((9, 9), bool); Ab, Eb = ndi.binary_opening(A, k), ndi.binary_opening(m, k)
                    txt += f'  IoU {ST.iou(Ab, Eb):.3f}'
                c = Image.new('RGB', (320, 640), (255, 255, 255)); c.paste(im, (0, 36)); srow.paste(label(c, txt, sz=16), (x, 0))
    # face close-up row (hi-res guide art | each Blender column | engine head renders from REVIEW_ENG
    # "name:<prefix>[:full],…", <prefix>_front.png rendered with FRAME=head, or a full-frame render with :full)
    frow = None
    if 'hires' in REFS[HERO]:
        tiles = [('art (4096 px guide)', face_crop(None, 'art'))]
        tiles += [(f'{n} Blender', face_crop(os.path.join(d, 'toonhead_front.png'), 'toon')) for n, d in cols if d]
        for ent in filter(None, os.environ.get('REVIEW_ENG', '').split(',')):
            n, pre, *fl = ent.split(':'); tiles.append((f'{n} engine', face_crop(pre + '_front.png', 'engine_full' if fl else 'engine')))
        FW, FH = FACE_TILE
        frow = Image.new('RGB', (max(width, len(tiles) * (FW + 10)), FH + 10), (233, 233, 233))
        for k, (n, t) in enumerate(tiles): frow.paste(label(t, n + '  face', sz=17), (k * (FW + 10), 5))
        width = max(width, frow.width)
    H = 40 + 720 + 15 + hs + 10 + (20 + 640 if sil else 0) + 10 + (FACE_TILE[1] + 40 if frow else 0)
    sheet = Image.new('RGB', (width, H), (245, 245, 245))
    label(sheet, title, (10, 8), 20)
    sheet.paste(top, (0, 40)); sheet.paste(heads, (0, 40 + 720 + 15))
    if sil: sheet.paste(srow, (0, 40 + 720 + 15 + hs + 10 + 20))
    if frow: sheet.paste(frow, (0, 40 + 720 + 15 + hs + 10 + (20 + 640 if sil else 0) + 30))
    sheet.save(out); print('wrote', out, sheet.size)
    for k, val in HIOU.items(): print('head IoU', k, f'{val:.3f}')


def turnaround(toon_dir, eng_dir, eng_prefix, out, title, name='model', views=('front', 'q34', 'side', 'back'),
               poses=('arms_up', 'squat', 'run')):
    """Final turnaround: rows art | Blender toon | engine (in-game shader) per view, then the deformation poses."""
    W = 320; rows = [('art', lambda v: art_panel(v)),
                     (f'{name} Blender toon', lambda v: to_art_scale(Image.open(os.path.join(toon_dir, f'toon_{v}.png')).convert('RGB'))),
                     (f'{name} in engine', lambda v: engine_to_art(Image.open(os.path.join(eng_dir, f'{eng_prefix}_{v}.png')).convert('RGB')))]
    width = W * len(views) * len(rows)
    top = Image.new('RGB', (width, 720), (233, 233, 233))
    for i, v in enumerate(views):
        for j, (lab, fn) in enumerate(rows):
            top.paste(label(fn(v), f'{lab} {v}'), ((i * len(rows) + j) * W, 0))
    P = 360; pr = Image.new('RGB', (width, P + 10), (233, 233, 233)); x = 0
    for pn in poses:
        for v in ('front', 'q34', 'side'):
            pth = os.path.join(toon_dir, f'pose_{pn}_{v}.png')
            if os.path.exists(pth): pr.paste(label(Image.open(pth).convert('RGB').resize((P, P), Image.LANCZOS), f'{pn} {v}', sz=15), (x, 5)); x += P
    sheet = Image.new('RGB', (width, 40 + 720 + 30 + P + 20), (245, 245, 245))
    label(sheet, title, (10, 8), 20); sheet.paste(top, (0, 40))
    label(sheet, 'deformation check (Blender toon, rigged poses)', (10, 40 + 720 + 6), 18); sheet.paste(pr, (0, 40 + 720 + 30))
    sheet.save(out); print('wrote', out, sheet.size)


if __name__ == '__main__':
    if sys.argv[1] == 'turnaround':
        turnaround(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], name=sys.argv[7] if len(sys.argv) > 7 else 'model')
    if sys.argv[1] == 'v4c':
        review_sheet([('v4b', sys.argv[2]), ('v4c', sys.argv[3])], sys.argv[4],
                     'Chloe outfit A — v4c rounder chibi body: art | v4b | v4c (Blender toon render, EEVEE + Freestyle ink); '
                     'bottom: silhouettes, body IoU vs art')
    if sys.argv[1] == 'preview': preview(sys.argv[2], sys.argv[3])
    if sys.argv[1] == 'v4b': v4b(sys.argv[2], sys.argv[3], sys.argv[4])
    if sys.argv[1] == 'review':
        # HERO=<id> python3 tools/hifi/compose_v4.py review <out.png> <title> <name> <toon_dir> [<name> <toon_dir> …]
        HEAD_CENTRED = True
        a = sys.argv[4:]
        review_sheet([(a[k], a[k + 1]) for k in range(0, len(a), 2)], sys.argv[2], sys.argv[3])
