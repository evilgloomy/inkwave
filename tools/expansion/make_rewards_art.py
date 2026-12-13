"""Part A (feedback round 2): REWARDS hub art. Slices the generated sticker sheets in concepts/expansion/_raw2 into
alpha icons, builds procedural badge frames, nameplates and weapon-wrap swatches, outfit portraits (engine renders,
tools/expansion/render_portraits.json) and the hub backgrounds. Output: assets/ui/rewards/ (+ manifest.json)."""
import os, re, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from scipy import ndimage
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW = ROOT + '/concepts/expansion/_raw2'; OUT = ROOT + '/assets/ui/rewards'
PORT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/scratch/p3/port'   # 512×640 front-cam lab renders <hero>_<outfit>.png
for d in ['icons', 'stickers', 'emotes', 'frames', 'wraps', 'outfits', 'art']: os.makedirs(f'{OUT}/{d}', exist_ok=True)

def mask_of(a, bg, thr=20):
    m = np.abs(a - bg).sum(2) > thr
    m = ndimage.binary_closing(m, iterations=2); m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m); sizes = ndimage.sum(m, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool); keep[1:] = sizes > 60
    return keep[lab]
def segments(path, n):
    im = Image.open(path).convert('RGB'); a = np.asarray(im).astype(int)
    bg = np.median(np.concatenate([a[:16].reshape(-1, 3), a[-16:].reshape(-1, 3)]), 0)
    m = mask_of(a, bg); cols = m.sum(0) > 1; segs = []; x = 0; W = len(cols)
    while x < W:
        if cols[x]:
            s = x
            while x < W and cols[x]: x += 1
            segs.append([s, x])
        x += 1
    while len(segs) > n:
        gaps = [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]; i = int(np.argmin(gaps))
        segs[i] = [segs[i][0], segs[i + 1][1]]; del segs[i + 1]
    assert len(segs) == n, (path, len(segs))
    out = []
    for s, e in segs:
        rows = np.where(m[:, s:e].sum(1) > 0)[0]; y0, y1 = rows.min(), rows.max() + 1
        p = 4; box = (max(0, s - p), max(0, y0 - p), min(im.width, e + p), min(im.height, y1 + p))
        c = im.crop(box).convert('RGBA')
        mm = Image.fromarray((m[box[1]:box[3], box[0]:box[2]] * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
        c.putalpha(mm); out.append(c)
    return out
def square(im, size=256, pad=0.06):
    im = im.copy(); s = int(size * (1 - 2 * pad)); im.thumbnail((s, s), Image.LANCZOS)
    if max(im.size) < s:   # upscale small crops
        k = s / max(im.size); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    c = Image.new('RGBA', (size, size), (0, 0, 0, 0)); c.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2)); return c
man = {'icons': {}, 'stickers': {}, 'emotes': {}, 'frames': {}, 'wraps': {}, 'outfits': {}, 'art': {}}
def save(kind, name, im, size=256):
    p = f'{OUT}/{kind}/{name}.png'; square(im, size).save(p, optimize=True); man[kind][name] = f'assets/ui/rewards/{kind}/{name}.png'
SHEETS = [
    ('icons_treats', 'icons', ['treat_1', 'treat_s', 'treat_m', 'treat_l', 'treat_sack']),
    ('icons_kinds1', 'icons', ['xp', 'title', 'frame', 'emote', 'wrap']),
    ('icons_kinds2', 'icons', ['sticker', 'outfit', 'skin', 'gift_day7', 'chest_day28']),
    ('icons_chal1', 'icons', ['ch_win', 'ch_turf', 'ch_splat', 'ch_move', 'ch_zone']),
    ('icons_chal2', 'icons', ['ch_boss', 'ch_hero', 'ch_class', 'ch_time', 'ch_weekly']),
    ('icons_tabs', 'icons', ['tab_daily', 'tab_challenges', 'tab_pass', 'tab_store', 'tab_collection', 'tab_badges']),
    ('icons_ui', 'icons', ['lock', 'claimed', 'sparkle', 'lantern', 'crown']),
    ('icons_emotes', 'emotes', ['tail_wag', 'paw_wave', 'zoomie_spin', 'lantern_bow', 'happy_hop']),
    ('stickers_1', 'stickers', ['mirror_paw', 'whisker_wink', 'happy_tail', 'hop_hop', 'life_ring']),
    ('stickers_2', 'stickers', ['moon_biscuit', 'paw_hello', 'sleepy_shiba', 'bone_toss', 'splash_cat']),
    ('stickers_3', 'stickers', ['tail_wag', 'sakura_paw', 'puddle_pup', 'zoomies', 'biscuit_stack']),
    ('stickers_4', 'stickers', ['ink_paw', 'boop_nose', 'sunny_bay', 'lantern_pup', 'paper_fish']),
    ('stickers_5', 'stickers', ['firework_pop', 'snow_shiba', 'cocoa_cup', 'mitten_paw', 'box_pup']),
    ('stage_stickers_1', 'stickers', ['stage_tidewater', 'stage_kelpline', 'stage_halyard', 'stage_saltpan', 'stage_crossmarket']),
    ('stage_stickers_2', 'stickers', ['stage_lockgate', 'stage_terraces', 'stage_harbour', 'stage_rainline', '_unused']),
    ('stage_sticker_cargo', 'stickers', ['stage_cargo']),
]
for f, kind, names in SHEETS:
    for name, im in zip(names, segments(f'{RAW}/{f}.jpg', len(names))):
        if not name.startswith('_'): save(kind, name, im)
# empty states (bigger)
for name, im in zip(['empty_collection', 'empty_done', 'empty_store'], segments(f'{RAW}/empty_states.jpg', 3)):
    save('art', name, im, 420)

# ---- hub art: season key art, store banner, tileable pattern
def jpg(src, name, w, h, q=84):
    im = Image.open(src).convert('RGB').resize((w, h), Image.LANCZOS); p = f'{OUT}/art/{name}.jpg'; im.save(p, quality=q, optimize=True); man['art'][name] = f'assets/ui/rewards/art/{name}.jpg'
jpg(f'{RAW}/keyart_season1.jpg', 'season1_keyart', 1600, 900)
jpg(f'{RAW}/store_banner.jpg', 'store_banner', 1600, 900)
for sid, f in [('shiba_lantern', 'skin_lantern_shot.png'), ('shiba_snow', 'skin_snow_shot.png')]:   # stage-skin cards (in-game captures, HUD cropped)
    im = Image.open(f'{RAW}/{f}').convert('RGB'); w, hh = im.size; im = im.crop((int(w * .18), int(hh * .16), int(w * .82), int(hh * .78)))
    im.resize((480, 270), Image.LANCZOS).save(f'{OUT}/art/skin_{sid}.jpg', quality=84); man['art'][f'skin_{sid}'] = f'assets/ui/rewards/art/skin_{sid}.jpg'
pt = Image.open(f'{RAW}/pattern.jpg').convert('RGB').resize((512, 512), Image.LANCZOS)
a = np.asarray(pt).astype(float); r = np.roll(np.roll(a, 256, 0), 256, 1)
yy, xx = np.mgrid[0:512, 0:512]; d = np.minimum(np.minimum(xx, 511 - xx), np.minimum(yy, 511 - yy)) / 96.0; m = np.clip(d, 0, 1)[..., None]
Image.fromarray((a * m + r * (1 - m)).astype('uint8')).save(f'{OUT}/art/pattern.jpg', quality=88); man['art']['pattern'] = 'assets/ui/rewards/art/pattern.jpg'

# ---- outfit portraits (green-screen engine renders) → round-cornered alpha cut-outs
HER = ['chloe', 'bluebell', 'dumpling', 'patch', 'mochi', 'honey', 'pip', 'momo']
for f in sorted(os.listdir(PORT)) if os.path.isdir(PORT) else []:
    mt = re.match(r'([a-z]+)_(\d)\.png$', f)
    if not mt: continue
    im = Image.open(f'{PORT}/{f}').convert('RGB'); a = np.asarray(im).astype(int)
    # background = the lab's smooth sky gradient: per-row colour from the frame edges; the ink outline closes the figure
    edge = np.concatenate([a[:, :12], a[:, -12:]], 1); rowbg = np.median(edge, 1)[:, None, :]
    fg = np.abs(a - rowbg).sum(2) > 34
    fg = ndimage.binary_opening(fg, iterations=1); fg = ndimage.binary_fill_holes(ndimage.binary_closing(fg, iterations=2))
    lab_, n_ = ndimage.label(fg)
    if n_: sizes = ndimage.sum(fg, lab_, range(1, n_ + 1)); fg = lab_ == (1 + int(np.argmax(sizes)))
    alpha = (ndimage.binary_erosion(fg, iterations=1) * 255).astype('uint8')
    c = im.convert('RGBA'); c.putalpha(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.7)))
    bb = c.getbbox(); c = c.crop(bb) if bb else c
    name = f'{mt.group(1)}_{mt.group(2)}'; p = f'{OUT}/outfits/{name}.png'
    s = c.copy(); s.thumbnail((300, 360), Image.LANCZOS); cv = Image.new('RGBA', (300, 360), (0, 0, 0, 0)); cv.alpha_composite(s, ((300 - s.width) // 2, 360 - s.height)); cv.save(p, optimize=True)
    man['outfits'][name] = f'assets/ui/rewards/outfits/{name}.png'

# ---- procedural: badge frames (rings with motifs), nameplates, weapon-wrap swatches
src = open(ROOT + '/src/game/cosmetics.js').read()
FC = {k: (a_, b_) for k, a_, b_ in re.findall(r"(\w+): \['(#[0-9a-f]{6})', '(#[0-9a-f]{6})'\]", src)}
def hexc(h, a=255): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)
def paw(d, cx, cy, r, fill):
    d.ellipse((cx - r * .9, cy - r * .2, cx + r * .9, cy + r * 1.1), fill=fill)
    for dx, dy in [(-.95, -.55), (-.35, -1.05), (.35, -1.05), (.95, -.55)]: d.ellipse((cx + dx * r - r * .32, cy + dy * r - r * .38, cx + dx * r + r * .32, cy + dy * r + r * .38), fill=fill)
def icon(name, s):
    im = Image.open(f'{OUT}/icons/{name}.png') if os.path.exists(f'{OUT}/icons/{name}.png') else Image.open(f'{OUT}/stickers/{name}.png'); im = im.copy(); im.thumbnail((s, s), Image.LANCZOS); return im
MOTIF = {'octet': None, 'painter': 'ch_turf', 'top_dog': 'crown', 'lantern': 'lantern', 'sakura': 'sakura_paw', 'biscuit': 'treat_1', 'wave': None, 'star': 'sparkle', 'month_ribbon': None}
S = 256
for fid, (ca, cb) in FC.items():
    im = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); C = S
    d.ellipse((14, 20, 2 * S - 14, 2 * S - 8), fill=(46, 43, 42, 60))
    d.ellipse((10, 10, 2 * S - 10, 2 * S - 10), fill=hexc('#2e2b2a'))
    d.ellipse((18, 18, 2 * S - 18, 2 * S - 18), fill=hexc(ca))
    d.ellipse((58, 58, 2 * S - 58, 2 * S - 58), fill=hexc(cb))
    d.ellipse((76, 76, 2 * S - 76, 2 * S - 76), fill=hexc('#2e2b2a'))
    d.ellipse((82, 82, 2 * S - 82, 2 * S - 82), fill=(0, 0, 0, 0))
    if fid == 'wave':
        for k in range(36): t = k / 36 * 2 * math.pi; rr = C - 38 + 8 * math.sin(k * 2.0); d.ellipse((C + math.cos(t) * rr - 9, C + math.sin(t) * rr - 9, C + math.cos(t) * rr + 9, C + math.sin(t) * rr + 9), fill=hexc(cb))
    nm = 8 if fid in ('octet',) else 6
    mot = MOTIF.get(fid)
    for k in range(nm):
        t = k / nm * 2 * math.pi - math.pi / 2; x = C + math.cos(t) * (C - 38); y = C + math.sin(t) * (C - 38)
        if mot:
            ic = icon(mot, 64); im.alpha_composite(ic, (int(x - ic.width / 2), int(y - ic.height / 2)))
        else:
            d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=hexc('#2e2b2a')); d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=hexc('#fff8ec')); paw(d, x, y + 1, 8, hexc(ca))
    if fid == 'month_ribbon':
        d.polygon([(C - 70, 2 * S - 60), (C - 20, 2 * S - 90), (C - 30, 2 * S - 30)], fill=hexc(ca)); d.polygon([(C + 70, 2 * S - 60), (C + 20, 2 * S - 90), (C + 30, 2 * S - 30)], fill=hexc(ca)); d.ellipse((C - 26, 2 * S - 92, C + 26, 2 * S - 44), fill=hexc(cb))
    if fid == 'top_dog':
        ic = icon('crown', 120); im.alpha_composite(ic, (C - ic.width // 2, 0))
    im = im.resize((S, S), Image.LANCZOS); im.save(f'{OUT}/frames/{fid}.png', optimize=True); man['frames'][fid] = f'assets/ui/rewards/frames/{fid}.png'
# nameplates: heroine portrait chip on a rounded plate in her brand colour
HCOL = {'chloe': '#e9a0b4', 'bluebell': '#8fb5e8', 'dumpling': '#d9b06a', 'patch': '#9fd8c0', 'mochi': '#b7c9f2', 'honey': '#e3b04f', 'pip': '#c4a8e0', 'momo': '#f29a4a'}
for h in HER:
    pl = Image.new('RGBA', (512, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(pl)
    d.rounded_rectangle((4, 10, 508, 156), 40, fill=(46, 43, 42, 70)); d.rounded_rectangle((2, 2, 506, 148), 40, fill=hexc('#2e2b2a'))
    d.rounded_rectangle((8, 8, 500, 142), 34, fill=hexc(HCOL[h])); d.rounded_rectangle((150, 30, 484, 120), 24, fill=hexc('#fff8ec'))
    for k in range(5): paw(d, 200 + k * 62, 80, 13, hexc(HCOL[h], 150))
    pp = f'{OUT}/outfits/{h}_0.png'
    if os.path.exists(pp):
        po = Image.open(pp).crop((40, 0, 260, 200)); po.thumbnail((170, 150), Image.LANCZOS)
        circ = Image.new('L', (136, 136), 0); ImageDraw.Draw(circ).ellipse((0, 0, 135, 135), fill=255)
        chip = Image.new('RGBA', (136, 136), hexc('#fff8ec')); chip.alpha_composite(po, ((136 - po.width) // 2, 4)); chip.putalpha(circ)
        d.ellipse((10, 6, 150, 146), fill=hexc('#2e2b2a')); pl.alpha_composite(chip, (12, 8))
    pl.save(f'{OUT}/frames/nameplate_{h}.png', optimize=True); man['frames'][f'nameplate_{h}'] = f'assets/ui/rewards/frames/nameplate_{h}.png'
# weapon-wrap swatches
def swatch(kind):
    W = 256; im = Image.new('RGBA', (W, W)); d = ImageDraw.Draw(im)
    if kind == 'paws':
        d.rectangle((0, 0, W, W), fill=hexc('#ff9a3c'))
        for i in range(5):
            for j in range(5): paw(d, 26 + i * 52 + (j % 2) * 26, 26 + j * 52, 11, hexc('#fff1dc'))
    elif kind == 'sakura':
        d.rectangle((0, 0, W, W), fill=hexc('#ffe3ea'))
        for i in range(4):
            for j in range(4):
                cx, cy = 32 + i * 64 + (j % 2) * 32, 32 + j * 64
                for k in range(5): t = k / 5 * 2 * math.pi; d.ellipse((cx + math.cos(t) * 12 - 10, cy + math.sin(t) * 12 - 10, cx + math.cos(t) * 12 + 10, cy + math.sin(t) * 12 + 10), fill=hexc('#ff9fb8'))
                d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=hexc('#ffd34a'))
    elif kind == 'lantern':
        d.rectangle((0, 0, W, W), fill=hexc('#e8503a'))
        for y in range(0, W, 22): d.line((0, y, W, y), fill=hexc('#ffc06a'), width=3)
        for x in range(0, W, 64): d.line((x, 0, x, W), fill=hexc('#b8321f'), width=4)
    elif kind == 'snow':
        d.rectangle((0, 0, W, W), fill=hexc('#9cc8f0'))
        for i in range(4):
            for j in range(4):
                cx, cy = 32 + i * 64 + (j % 2) * 32, 32 + j * 64
                for k in range(3): t = k / 3 * math.pi; d.line((cx - math.cos(t) * 16, cy - math.sin(t) * 16, cx + math.cos(t) * 16, cy + math.sin(t) * 16), fill=hexc('#ffffff'), width=4)
    elif kind == 'gingham':
        d.rectangle((0, 0, W, W), fill=hexc('#fff4f6'))
        for x in range(0, W, 32): d.rectangle((x, 0, x + 15, W), fill=hexc('#f7a8bc', 150))
        for y in range(0, W, 32): d.rectangle((0, y, W, y + 15), fill=hexc('#f7a8bc', 150))
    elif kind == 'stripes':
        d.rectangle((0, 0, W, W), fill=hexc('#fff8ec'))
        for k in range(-W, W * 2, 44): d.polygon([(k, 0), (k + 22, 0), (k + 22 - W, W), (k - W, W)], fill=hexc('#ff6f91'))
    m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, W - 1), 44, fill=255)
    o = Image.new('RGBA', (W, W), (0, 0, 0, 0)); o.paste(im, (0, 0), m); ImageDraw.Draw(o).rounded_rectangle((2, 2, W - 3, W - 3), 42, outline=hexc('#2e2b2a'), width=6)
    return o
for w in ['paws', 'sakura', 'lantern', 'snow', 'gingham', 'stripes']:
    swatch(w).save(f'{OUT}/wraps/{w}.png', optimize=True); man['wraps'][w] = f'assets/ui/rewards/wraps/{w}.png'
json.dump(man, open(f'{OUT}/manifest.json', 'w'), indent=1, sort_keys=True)
print({k: len(v) for k, v in man.items()})
