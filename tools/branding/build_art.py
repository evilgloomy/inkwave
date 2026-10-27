"""SHIBA SPLASH brand art: builds every branded PNG the game loads from the concept sources.

Sources: skins/shiba/concepts/r2_2d (logo, icon, key art, decals: round-2 concepts) and skins/shiba/concepts/r3_brand/_raw
(round-3 stage art made with the image tool, 2026-10-27). Everything else is drawn here with PIL in the brand palette.
usage: python3 tools/branding/build_art.py        (writes assets/brand/*, assets/skins/shiba/**, build/icon.*)
Palette: charcoal #2e2b2a, cream #f6ead6, toasted orange #d9853b, sakura #e9b7c0, sky teal #7fb9c4."""
import os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
R2 = f'{ROOT}/skins/shiba/concepts/r2_2d'
R3 = f'{ROOT}/skins/shiba/concepts/r3_brand/_raw'
BRAND = f'{ROOT}/assets/brand'
SKIN = f'{ROOT}/assets/skins/shiba'
FONT = f'{ROOT}/assets/fonts/TitanOne-latin.woff2'
FONTB = f'{ROOT}/assets/fonts/Rubik-latin.woff2'
CH, CREAM, ORANGE, SAKURA, TEAL = (46, 43, 42), (246, 234, 214), (217, 133, 59), (233, 183, 192), (127, 185, 196)
os.makedirs(BRAND, exist_ok=True)
W = []


def save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, optimize=True); W.append((os.path.relpath(path, ROOT), im.size))


def font(px, bold=False):
    f = ImageFont.truetype(FONTB if bold else FONT, px)
    if bold:
        try: f.set_variation_by_axes([800])
        except Exception: pass
    return f


def sticker(src, bg, tol=40, close=28, grow=10, pad=24, crop=None):
    im0 = Image.open(src).convert('RGB')
    if crop: im0 = im0.crop(crop)
    a = np.asarray(im0).astype(float)
    m = np.abs(a - np.array(bg, float)).sum(2) > tol
    lab, n = ndi.label(m); sizes = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sizes > 60)[0])
    st = np.ones((3, 3), bool)
    m = ndi.binary_dilation(ndi.binary_fill_holes(ndi.binary_closing(m, structure=st, iterations=close)), structure=st, iterations=grow)
    al = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    im = im0.convert('RGBA'); im.putalpha(al)
    im = im.crop(im.getbbox()); o = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad)); o.paste(im, (pad, pad))
    return o


def cropd(im, box, dw=1024):
    """Crop with a box measured on the image shown at dw px wide (the tool's preview size)."""
    k = im.width / dw
    return im.crop(tuple(round(v * k) for v in box))


def fit(im, w, h, margin=0.03, mode='contain'):
    """Fit into a w×h transparent canvas with a margin (decals clamp at their edges)."""
    im = im.convert('RGBA'); iw, ih = int(w * (1 - 2 * margin)), int(h * (1 - 2 * margin))
    s = min(iw / im.width, ih / im.height) if mode == 'contain' else max(iw / im.width, ih / im.height)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    if mode == 'cover': r = r.crop(((r.width - iw) // 2, (r.height - ih) // 2, (r.width - iw) // 2 + iw, (r.height - ih) // 2 + ih))
    o = Image.new('RGBA', (w, h)); o.alpha_composite(r, ((w - r.width) // 2, (h - r.height) // 2)); return o


def rounded(im, r):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    o = im.convert('RGBA'); o.putalpha(Image.fromarray(np.minimum(np.asarray(o)[..., 3], np.asarray(m)))); return o


def text_c(d, xy, s, f, fill, stroke=0, sfill=None, anchor='mm'):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)


def fit_text(s, maxw, px, bold=False):
    while px > 8:
        f = font(px, bold)
        if f.getbbox(s)[2] <= maxw: return f
        px -= 2
    return font(8, bold)


def paw(d, cx, cy, s, fill):
    """Paw print: main pad + four toe beans, ~s px tall."""
    k = s / 64.0
    d.ellipse((cx - 19 * k, cy - 2 * k, cx + 19 * k, cy + 24 * k), fill=fill)
    for (x, y, rx, ry) in ((-23, -12, 6, 8), (-9, -23, 7, 9), (9, -23, 7, 9), (23, -12, 6, 8)):
        d.ellipse((cx + (x - rx) * k, cy + (y - ry) * k, cx + (x + rx) * k, cy + (y + ry) * k), fill=fill)


def weather(im, amount=0.18, seed=1):
    """Paint wear: speckled alpha loss (ghost signs / old adverts)."""
    a = np.asarray(im.convert('RGBA')).astype(float)
    rng = np.random.default_rng(seed)
    n = ndi.gaussian_filter(rng.random(a.shape[:2]), 2.0); n = (n - n.min()) / (np.ptp(n) + 1e-6)
    a[..., 3] *= np.clip(1 - amount * 2.5 * np.clip(n - 0.45, 0, 1) * 2, 0, 1)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def emblem_shiba(size):
    """Round team emblem (white on alpha) from the r2 decal, for spawn pads / flags."""
    return Image.open(f'{R2}/A110_decal_team_emblem_512_2d.png').convert('RGBA').resize((size, size), Image.LANCZOS)


# ------------------------------------------------------------------------------------------------ brand core
def brand_core():
    logo = sticker(f'{R2}/A001_logo_lockup_colour_2048x1024_2d.png', (255, 248, 232))
    save(logo, f'{BRAND}/shiba_splash_logo.png')
    save(logo.resize((logo.width // 2, logo.height // 2), Image.LANCZOS), f'{BRAND}/shiba_splash_logo_sm.png')
    # app icon 1024: the r2 icon art on a rounded square (Windows / Linux / installer); favicon 64
    ic = Image.open(f'{R2}/A002_app_icon_1024_2d.png').convert('RGBA').resize((1024, 1024), Image.LANCZOS)
    icon = Image.new('RGBA', (1024, 1024)); icon.alpha_composite(rounded(ic.resize((944, 944), Image.LANCZOS), 200), (40, 40))
    save(icon, f'{BRAND}/icon_1024.png')
    save(icon, f'{ROOT}/build/icon.png')
    icon.save(f'{ROOT}/build/icon.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]); W.append(('build/icon.ico', (256, 256)))
    save(icon.resize((64, 64), Image.LANCZOS), f'{BRAND}/favicon_64.png')
    # loading-screen key art (r2 A005) + a soft menu pattern tile + results banner + decals
    ka = Image.open(f'{R2}/A005_key_art_1600x900_2d.png').convert('RGB')
    os.makedirs(BRAND, exist_ok=True); ka.save(f'{BRAND}/key_art_1600x900.jpg', quality=88); W.append(('assets/brand/key_art_1600x900.jpg', ka.size))
    pat = Image.open(f'{R3}/menu_pattern.jpg').convert('RGB')
    # the generated pattern repeats every ~518 px (2 cells): take one period so it tiles, soften toward cream
    tile = pat.crop((242, 242, 242 + 518, 242 + 518)).resize((512, 512), Image.LANCZOS)
    tile = Image.blend(tile, Image.new('RGB', tile.size, CREAM), 0.35)
    tile.save(f'{BRAND}/menu_pattern_512.jpg', quality=86); W.append(('assets/brand/menu_pattern_512.jpg', tile.size))
    rb = sticker(f'{R3}/results_banner.jpg', (253, 248, 236), tol=30, close=18, grow=6)
    save(rb, f'{BRAND}/results_banner.png')
    save(Image.open(f'{R2}/A109_decal_paw_splat_512_2d.png').convert('RGBA'), f'{BRAND}/paw_splat_512.png')
    save(emblem_shiba(512), f'{BRAND}/team_emblem_512.png')


# ------------------------------------------------------------------------------------------------ shared strips 1–3
def strips():
    # strip 1: paw chevrons (dividing walls) — teal band, cream paw arrows, charcoal rules
    s = Image.new('RGBA', (2048, 256)); d = ImageDraw.Draw(s)
    d.rectangle((0, 60, 2048, 200), fill=TEAL + (255,))
    for x in range(0, 2048, 128):
        d.polygon([(x + 20, 80), (x + 70, 80), (x + 110, 130), (x + 70, 180), (x + 20, 180), (x + 60, 130)], fill=CREAM + (255,))
    for x in range(64, 2048, 256): paw(d, x + 10, 128, 44, CH + (255,))
    d.rectangle((0, 60, 2048, 68), fill=CH + (255,)); d.rectangle((0, 192, 2048, 200), fill=CH + (255,))
    save(s, f'{SKIN}/shared/strip_1_paw_chevrons_2048x256.png')
    # strip 2: kiosk shop sign — SHIBA SNACKS, paw scoop icon, scalloped awning
    s = Image.new('RGBA', (2048, 256)); d = ImageDraw.Draw(s)
    for k in range(2):
        ox = k * 1024
        d.rounded_rectangle((ox + 40, 30, ox + 984, 180), 40, fill=SAKURA + (255,))
        d.rounded_rectangle((ox + 54, 44, ox + 970, 166), 30, fill=CREAM + (255,))
        text_c(d, (ox + 590, 108), 'SHIBA SNACKS', font(92), CH)
        d.polygon([(ox + 140, 150), (ox + 110, 90), (ox + 170, 90)], fill=ORANGE + (255,))
        paw(d, ox + 140, 74, 46, SAKURA + (255,))
        for x in range(0, 1024, 64):
            d.pieslice((ox + x + 2, 182, ox + x + 62, 242), 0, 180, fill=(CREAM if (x // 64) % 2 else SAKURA) + (255,))
    save(s, f'{SKIN}/shared/strip_2_shiba_snacks_2048x256.png')
    # strip 3: shipping-line logo for containers — SHIBA LINES, paw roundel
    s = Image.new('RGBA', (2048, 256)); d = ImageDraw.Draw(s)
    c = (251, 245, 232, 235)
    for k in range(2):
        ox = k * 1024
        d.text((ox + 170, 110), 'SHIBA', font=font(110), fill=c, anchor='lm')
        d.text((ox + 180, 190), 'LINES  ~  SEA FREIGHT', font=font(44), fill=c, anchor='lm')
        d.ellipse((ox + 30, 60, ox + 150, 180), outline=c, width=12); paw(d, ox + 90, 118, 70, c)
    save(s, f'{SKIN}/shared/strip_3_shiba_lines_2048x256.png')


# ------------------------------------------------------------------------------------------------ stage murals
def board(w, h, bgc, border, txt, sub=None, fc=CH, emblem=True, radius=None, pad=0.03):
    s = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(s)
    m = int(min(w, h) * pad) + 2; r = radius if radius is not None else int(min(w, h) * 0.18)
    d.rounded_rectangle((m, m, w - m, h - m), r, fill=border + (255,))
    b = max(4, int(min(w, h) * 0.06))
    d.rounded_rectangle((m + b, m + b, w - m - b, h - m - b), max(2, r - b), fill=bgc + (255,))
    x0 = m + b
    if emblem:
        es = int((h - 2 * (m + b)) * 0.8); e = Image.open(f'{R2}/A002_app_icon_1024_2d.png').convert('RGBA').resize((es, es), Image.LANCZOS)
        e = Image.fromarray(np.dstack([np.asarray(e)[..., :3], np.asarray(Image.new('L', (es, es), 0).__class__.__call__ if False else circle_mask(es))]), 'RGBA')
        s.alpha_composite(e, (x0 + int(es * 0.18), (h - es) // 2)); x0 += int(es * 1.36)
    tw = w - m - b - x0 - int(h * 0.12)
    if sub:
        f1 = fit_text(txt, tw, int(h * 0.42)); f2 = fit_text(sub, tw, int(h * 0.2))
        d.text((x0 + tw // 2, int(h * 0.42)), txt, font=f1, fill=fc, anchor='mm')
        d.text((x0 + tw // 2, int(h * 0.75)), sub, font=f2, fill=fc, anchor='mm')
    else:
        d.text((x0 + tw // 2, h // 2), txt, font=fit_text(txt, tw, int(h * 0.55)), fill=fc, anchor='mm')
    return s


def circle_mask(n):
    m = Image.new('L', (n, n), 0); ImageDraw.Draw(m).ellipse((0, 0, n - 1, n - 1), fill=255); return m


def circle_crop(src, box, size):
    im = Image.open(src).convert('RGB').crop(box).resize((size, size), Image.LANCZOS).convert('RGBA')
    im.putalpha(circle_mask(size).filter(ImageFilter.GaussianBlur(1))); return im


def ring_text(d, cx, cy, r, s, f, fill, start=-90):
    """Text along a circle (clockwise), centred on `start` degrees."""
    widths = [f.getlength(ch) for ch in s]; total = sum(widths); ang = start - math.degrees(total / r) / 2
    img = d._image
    for ch, w_ in zip(s, widths):
        a = math.radians(ang + math.degrees(w_ / 2 / r))
        g = Image.new('RGBA', (int(f.size * 1.6), int(f.size * 1.6))); ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, font=f, fill=fill, anchor='mm')
        g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        img.alpha_composite(g, (int(cx + r * math.cos(a) - g.width / 2), int(cy + r * math.sin(a) - g.height / 2)))
        ang += math.degrees(w_ / r)


def container_livery(w, h, name, sub, col):
    s = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(s)
    c = CREAM + (240,)
    d.ellipse((int(h * 0.08), int(h * 0.1), int(h * 0.88), int(h * 0.9)), outline=c, width=max(4, h // 22))
    paw(d, int(h * 0.48), int(h * 0.53), int(h * 0.5), c)
    x0 = int(h * 1.02); tw = w - x0 - int(h * 0.1)
    d.text((x0, int(h * 0.42)), name, font=fit_text(name, tw, int(h * 0.48)), fill=c, anchor='lm')
    d.text((x0 + 4, int(h * 0.8)), sub, font=fit_text(sub, tw, int(h * 0.2)), fill=c, anchor='lm')
    return s


def overlay_emblem(w, h, scale=0.62, alpha=0.82, color=CREAM, splat=True):
    """A big paw-splat or Shiba emblem centred on a ground slab (drawn OVER the stage's own markings)."""
    s = Image.new('RGBA', (w, h)); n = int(min(w, h) * scale)
    src = Image.open(f'{R2}/{"A109_decal_paw_splat_512_2d" if splat else "A110_decal_team_emblem_512_2d"}.png').convert('RGBA').resize((n, n), Image.LANCZOS)
    a = np.asarray(src).astype(float); a[..., :3] = color; a[..., 3] *= alpha
    s.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), ((w - n) // 2, (h - n) // 2)); return s


def murals():
    M = {}   # stage → {id: (image, mode)}
    # --- lockgate (canal warehouses)
    nb = Image.open(f'{R3}/lockgate_04_narrowboat.jpg').convert('RGB')
    w, h = 1392, 228
    s = Image.new('RGBA', (w, h), (22, 58, 40, 255)); d = ImageDraw.Draw(s)
    d.rectangle((6, 6, w - 7, h - 7), outline=SAKURA + (255,), width=10); d.rectangle((22, 22, w - 23, h - 23), outline=(201, 168, 92, 255), width=3)
    oval = cropd(nb, (175, 95, 850, 470)).resize((675, 375)).resize((int(675 * 196 / 375), 196), Image.LANCZOS); s.paste(oval, ((w - oval.width) // 2, 16))
    roses = cropd(nb, (62, 140, 232, 420)).resize((170, 280)).resize((int(170 * 190 / 280), 190), Image.LANCZOS)
    for x in (60, w - 60 - roses.width, 300, w - 300 - roses.width): s.paste(roses if x < w / 2 else roses.transpose(Image.FLIP_LEFT_RIGHT), (x, 19))
    M.setdefault('lockgate', {})[4] = (fit(s, w, h, 0.0), None)
    s = Image.new('RGBA', (1520, 160)); d = ImageDraw.Draw(s)
    d.text((760, 62), 'SHIBA & SONS', font=font(78), fill=(246, 236, 214, 250), anchor='mm')
    d.text((760, 128), 'CANAL CARRIERS  ·  TOYS  ·  TREATS  ·  TENNIS BALLS', font=fit_text('CANAL CARRIERS  ·  TOYS  ·  TREATS  ·  TENNIS BALLS', 1300, 40), fill=(246, 236, 214, 235), anchor='mm')
    M['lockgate'][5] = (weather(s, 0.16, 5), None)
    adv = cropd(Image.open(f'{R3}/lockgate_06_advert.jpg').convert('RGB'), (22, 34, 1002, 540))
    M['lockgate'][6] = (fit(adv, 1016, 374, 0.03), None)
    s = board(1016, 190, CREAM, CH, 'SHIBA CARRYING Co.', 'BONES  ·  BISCUITS  ·  BALLS', emblem=True, radius=18)
    M['lockgate'][7] = (weather(s, 0.22, 7), None)
    # --- saltpan (salt works)
    s = Image.new('RGBA', (1100, 424)); d = ImageDraw.Draw(s)
    d.text((550, 212), 'SHIBA', font=font(330), fill=(250, 246, 238, 235), anchor='mm')
    M.setdefault('saltpan', {})[4] = (weather(s.rotate(180), 0.15, 9), None)
    s = Image.new('RGBA', (1100, 424)); d = ImageDraw.Draw(s)
    d.text((550, 150), 'SHIBA SPLASH', font=font(150), fill=(250, 246, 238, 235), anchor='mm')
    d.text((550, 310), 'SALT  CO.   ·   EST. 1889', font=font(84), fill=(250, 246, 238, 225), anchor='mm')
    paw(d, 110, 300, 110, (250, 246, 238, 225)); paw(d, 990, 300, 110, (250, 246, 238, 225))
    M['saltpan'][5] = (weather(s, 0.15, 11), None)
    s = Image.new('RGBA', (700, 700)); d = ImageDraw.Draw(s)
    d.ellipse((30, 30, 670, 670), outline=(248, 243, 233, 230), width=16); d.ellipse((128, 128, 572, 572), outline=(248, 243, 233, 230), width=10)
    ring_text(d, 350, 350, 255, 'SHIBA SALT WORKS  ·  BRINE PUMP No 1  ·  1889  ·  ', font(52), (248, 243, 233, 235), start=-90)
    for k in range(8):
        a = k * math.pi / 4; L = 210 if k % 2 == 0 else 150
        d.polygon([(350 + math.cos(a) * L, 350 + math.sin(a) * L), (350 + math.cos(a + 0.18) * 60, 350 + math.sin(a + 0.18) * 60), (350, 350), (350 + math.cos(a - 0.18) * 60, 350 + math.sin(a - 0.18) * 60)], fill=(248, 243, 233, 200))
    paw(d, 350, 345, 120, ORANGE + (255,))
    M['saltpan'][7] = (weather(s, 0.12, 13), None)
    # --- terraces (hill village)
    cp = Image.open(f'{R3}/terraces_04_compass_paw.jpg').convert('RGB').crop((112, 92, 916, 896))
    M.setdefault('terraces', {})[4] = (cp.resize((410, 410), Image.LANCZOS).convert('RGBA'), None)
    s = Image.new('RGBA', (1278, 96), (246, 240, 226, 255)); d = ImageDraw.Draw(s)
    for x in range(0, 1278, 96):
        d.rectangle((x, 0, x + 95, 95), outline=(40, 78, 140, 255), width=3)
        if (x // 96) % 3 == 0: d.ellipse((x + 22, 26, x + 74, 70), fill=(240, 205, 60, 255)); d.ellipse((x + 52, 16, x + 70, 32), fill=(80, 140, 70, 255))
    d.rectangle((300, 8, 978, 88), fill=(246, 240, 226, 255)); d.rectangle((300, 8, 978, 88), outline=(40, 78, 140, 255), width=4)
    d.text((639, 48), 'PIAZZETTA SHIBA', font=font(56), fill=(40, 78, 140, 255), anchor='mm')
    M['terraces'][6] = (s, None)
    lim = cropd(Image.open(f'{R3}/terraces_07_limonata.jpg').convert('RGB'), (86, 28, 716, 984), 768)
    M['terraces'][7] = (weather(fit(lim, 260, 300, 0.03), 0.16, 15), None)
    M['terraces'][9] = (fit(circle_crop(f'{R3}/terraces_09_pebble_sun.jpg', (62, 62, 962, 962), 500), 500, 500, 0.02), None)
    # --- halyard (marina ferry): cabin livery + a big paw on the car deck (over the deck markings)
    s = Image.new('RGBA', (1248, 240), (250, 248, 242, 255)); d = ImageDraw.Draw(s)
    d.rectangle((0, 168, 1248, 196), fill=TEAL + (255,)); d.rectangle((0, 200, 1248, 210), fill=SAKURA + (255,))
    e = Image.open(f'{R2}/A002_app_icon_1024_2d.png').convert('RGBA').resize((150, 150), Image.LANCZOS); e.putalpha(circle_mask(150))
    s.alpha_composite(e, (60, 12)); d.text((240, 92), 'SHIBA SPLASH FERRIES', font=fit_text('SHIBA SPLASH FERRIES', 960, 84), fill=CH, anchor='lm')
    M.setdefault('halyard', {})[5] = (s, None)
    s = Image.new('RGBA', (557, 240), (250, 248, 242, 255)); d = ImageDraw.Draw(s)
    d.rectangle((0, 168, 557, 196), fill=TEAL + (255,)); d.rectangle((0, 200, 557, 210), fill=SAKURA + (255,))
    e2 = e.resize((130, 130), Image.LANCZOS); s.alpha_composite(e2, (36, 22)); d.text((190, 88), 'SHIBA', font=font(92), fill=CH, anchor='lm')
    M['halyard'][6] = (s, None)
    M['halyard'][4] = (overlay_emblem(2048, 640, 0.8, 0.78, CREAM, splat=True), 'over')
    # --- kelpline + cargo (container terminals): two liveries + the Landing / base slab emblems (over the markings)
    for st in ('kelpline', 'cargo'):
        M.setdefault(st, {})[9] = (container_livery(600, 150, 'SHIBA LINES', 'PAWS  ACROSS  THE  SEA', CREAM), None)
        M[st][10] = (container_livery(600, 150, 'SHIBA EXPRESS', 'FRESH  TREATS  ·  FAST', CREAM), None)
        M[st][11] = (overlay_emblem(1020, 220, 0.9, 0.7, CREAM, splat=False), 'over')
        M[st][7] = (overlay_emblem(840, 410, 0.7, 0.6, CREAM, splat=True), 'over')
    # --- harbour: SHIBA SPLASH lettering on the tram + minibus liveries (over the code-drawn bodies)
    def paw_icon(n, color):
        src = Image.open(f'{R2}/A109_decal_paw_splat_512_2d.png').convert('RGBA').resize((n, n), Image.LANCZOS)
        a = np.asarray(src).astype(float); a[..., :3] = color; return Image.fromarray(a.astype(np.uint8), 'RGBA')
    hc = (236, 228, 210, 255); hj = (63, 97, 82, 255)
    s = Image.new('RGBA', (1248, 308)); d = ImageDraw.Draw(s)
    for cx in (346, 902):
        d.text((cx + 22, 262), 'SHIBA SPLASH', font=font(38), fill=hc, anchor='mm'); s.alpha_composite(paw_icon(44, hc[:3]), (cx - 178, 240))
    M.setdefault('harbour', {})[5] = (s, 'over')
    s = Image.new('RGBA', (614, 221)); d = ImageDraw.Draw(s)
    d.text((175, 152), 'SHIBA SPLASH', font=font(30), fill=hj, anchor='mm'); s.alpha_composite(paw_icon(46, hj[:3]), (420, 128))
    M['harbour'][7] = (s, 'over')
    # --- rainline: the helipad H becomes a paw splat in its ring
    s = Image.new('RGBA', (512, 568)); d = ImageDraw.Draw(s); paint = (214, 206, 190, 204)
    d.ellipse((256 - 208, 284 - 208, 256 + 208, 284 + 208), outline=paint, width=16)
    s.alpha_composite(paw_icon(300, paint[:3]).point(lambda v: v) , (106, 130))
    for i in range(24, 512 - 24, 52): d.line((i, 24, min(i + 30, 488), 24), fill=(200, 170, 90, 153), width=10); d.line((i, 544, min(i + 30, 488), 544), fill=(200, 170, 90, 153), width=10)
    for j in range(24, 568 - 24, 52): d.line((24, j, 24, min(j + 30, 544)), fill=(200, 170, 90, 153), width=10); d.line((488, j, 488, min(j + 30, 544)), fill=(200, 170, 90, 153), width=10)
    M.setdefault('rainline', {})[4] = (s, None)
    out = {}
    for st, slots in M.items():
        for k, (im, mode) in slots.items():
            fn = f'murals/{st}_mural_{k:02d}_{im.width}x{im.height}.png'
            save(im, f'{SKIN}/{st}/{fn}')
            out.setdefault(st, {})[str(k)] = {'file': fn, 'w': im.width, 'h': im.height, **({'mode': mode} if mode else {})}
    return out


def signs():
    """Replacement sign boards for the two sign-texture stages (layout.signArt keys), same pixel sizes as the originals."""
    S = {}
    hs = cropd(Image.open(f'{R3}/harbour_f_shiba.jpg').convert('RGB'), (22, 196, 1004, 378)).resize((1024, 192), Image.LANCZOS)
    S.setdefault('harbour', {})['f_goodluck'] = hs.convert('RGBA')
    holo = Image.open(f'{R3}/rainline_holo_shiba.jpg').convert('RGB').resize((1024, 512), Image.LANCZOS)
    S.setdefault('rainline', {})['holo_nightbloom'] = holo.convert('RGBA')
    S['rainline']['neon_star'] = Image.open(f'{R3}/rainline_neon_paw.jpg').convert('RGB').resize((512, 512), Image.LANCZOS).convert('RGBA')
    out = {}
    for st, d in S.items():
        for k, im in d.items():
            fn = f'signs/{k}_shiba.png'; save(im, f'{SKIN}/{st}/{fn}'); out.setdefault(st, {})[k] = fn
    return out


if __name__ == '__main__':
    brand_core(); strips(); mu = murals(); sg = signs()
    for n in ('lobby', 'boss'):   # What's-New cards: the upstream renders showed squid kids + INKWAVE banners
        Image.open(f'{R3}/news_{n}_shiba.jpg').convert('RGB').resize((1600, 900), Image.LANCZOS).save(f'{ROOT}/assets/news/{n}.webp', 'WEBP', quality=86, method=6)
    for n in ('shiba_splash_logo', 'shiba_splash_logo_sm', 'results_banner'):   # light web copies for the UI
        Image.open(f'{ROOT}/assets/brand/{n}.png').save(f'{ROOT}/assets/brand/{n}.webp', 'WEBP', quality=88, method=6)
    json.dump({'murals': mu, 'signs': sg}, open(f'{ROOT}/tools/branding/art_manifest.json', 'w'), indent=1)
    for p, s in W: print(f'{s[0]}x{s[1]}  {p}')
