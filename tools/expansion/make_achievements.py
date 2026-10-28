"""Section 4: crop the 40 generated badge motifs, frame them as brand badges, build icon sheet + achievement table."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw, ImageChops, ImageFilter
import numpy as np
R = os.path.join(S.ROOT, 'concepts/expansion'); RAW = R + '/_raw'; OUT = R + '/achievements'; os.makedirs(OUT + '/badges', exist_ok=True)
D = json.load(open(os.path.join(os.path.dirname(__file__), 'achievements.json')))
def segments(im, n=5):
    a = np.asarray(im.convert('RGB')).astype(int); bg = np.median(a[:20].reshape(-1, 3), 0)
    m = (np.abs(a - bg).sum(2) > 40)
    cols = m.sum(0) > 2; segs = []; x = 0; W = len(cols)
    while x < W:
        if cols[x]:
            s = x
            while x < W and cols[x]: x += 1
            segs.append([s, x])
        x += 1
    # merge segments separated by small gaps until n remain
    while len(segs) > n:
        gaps = [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]; i = int(np.argmin(gaps))
        segs[i] = [segs[i][0], segs[i + 1][1]]; del segs[i + 1]
    out = []
    for s, e in segs:
        rows = np.where(m[:, s:e].sum(1) > 0)[0]; out.append((s, rows.min(), e, rows.max() + 1))
    return out, m
def badge(icon, col, size=320):
    b = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.ellipse((6, 10, size - 6, size - 2), fill=(46, 43, 42, 70))
    d.ellipse((4, 4, size - 8, size - 8), fill=col); d.ellipse((22, 22, size - 26, size - 26), fill=S.CREAM)
    for k in range(12):  # little paw-dot rim
        import math; t = k / 12 * 2 * math.pi; cx, cy = size / 2 - 2 + math.cos(t) * (size / 2 - 15), size / 2 - 2 + math.sin(t) * (size / 2 - 15)
        d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=S.CREAM)
    ic = icon.copy(); ic.thumbnail((int(size * .64), int(size * .64)), Image.LANCZOS)
    b.alpha_composite(ic, ((size - 4 - ic.width) // 2, (size - 4 - ic.height) // 2)); return b
badges = {}
for c in D['categories']:
    im = Image.open(f"{RAW}/icons_{c['id']}.jpg").convert('RGB'); segs, m = segments(im)
    assert len(segs) == 5, (c['id'], len(segs))
    for it, (x0, y0, x1, y1) in zip(c['items'], segs):
        pad = 6; box = (max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))
        crop = im.crop(box).convert('RGBA')
        mm = Image.fromarray((m[box[1]:box[3], box[0]:box[2]] * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1))
        crop.putalpha(mm); crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
        b = badge(crop, c['colour']); b.save(f"{OUT}/badges/ach_{it['id']}.png"); badges[it['id']] = b
# icon sheet: 8 rows x 5
cw, ch = 440, 400; sh = Image.new('RGBA', (300 + 5 * cw + 40, 160 + 8 * ch + 20), S.CREAM)
S.header(sh, 'ACHIEVEMENT BADGES (40)', '8 categories x 5 - motif art generated, frames drawn in the brand palette (ring colour = category)')
for r, c in enumerate(D['categories']):
    y = 160 + r * ch; d = ImageDraw.Draw(sh)
    d.rounded_rectangle((30, y + 30, 270, y + 90), 30, fill=c['colour']); d.text((150, y + 60), c['name'], font=S.font('titan', 26), fill=S.CREAM if c['id'] in ('mastery', 'secret', 'first') else S.CHAR, anchor='mm')
    for k, it in enumerate(c['items']):
        x = 300 + k * cw; sh.alpha_composite(badges[it['id']].resize((280, 280), Image.LANCZOS), (x + 80, y + 10))
        d.text((x + 220, y + 305), it['name'], font=S.font('titan', 30), fill=S.CHAR, anchor='ma')
        for j, l in enumerate(S.wrap(it['cond'], S.font('rubik', 19), 400, d)[:2]): d.text((x + 220, y + 345 + j * 22), l, font=S.font('rubik', 19), fill=S.CHAR, anchor='ma')
sh.convert('RGB').save(OUT + '/achievement_badges_sheet.png')
# table page
rows = [(c, it) for c in D['categories'] for it in c['items']]
t = Image.new('RGBA', (3000, 200 + len(rows) * 74 + 260), S.CREAM); d = ImageDraw.Draw(t)
S.header(t, 'ACHIEVEMENTS - CONDITIONS, REWARDS, TRACKING', "green dot = trackable from today's events/stats; orange = needs the new hook listed")
X = [40, 150, 480, 1180, 1620, 2400]; y = 160
for x, h in zip(X, ['', 'NAME', 'CONDITION', 'REWARD', 'TRACKED FROM', 'NEW HOOK NEEDED']): d.text((x, y), h, font=S.font('titan', 24), fill=S.CHAR)
y = 205; f = S.font('rubik', 20)
for i, (c, it) in enumerate(rows):
    if i % 2 == 0: d.rectangle((30, y - 4, 2970, y + 70), fill='#efe0c6')
    t.alpha_composite(badges[it['id']].resize((66, 66), Image.LANCZOS), (X[0] + 10, y))
    d.text((X[1], y + 6), it['name'], font=S.font('titan', 24), fill=S.CHAR); d.text((X[1], y + 38), c['name'], font=S.font('rubik', 18), fill=c['colour'] if c['id'] != 'mastery' else '#6a6260')
    for col, txt, w in [(2, it['cond'], 680), (3, it['reward'], 420), (4, it['track'], 760), (5, it['new'] or '-', 580)]:
        for j, l in enumerate(S.wrap(txt, f, w, d)[:3]): d.text((X[col], y + 2 + j * 22), l, font=f, fill=S.CHAR)
    d.ellipse((X[5] - 26, y + 26, X[5] - 12, y + 40), fill='#d9853b' if it['new'] else '#6aa35a')
    y += 74
n_new = sum(1 for _, it in rows if it['new'])
y += 20
for l in [f"{len(rows) - n_new} of {len(rows)} achievements are trackable today from existing emit() events, actor.stats, match results, MATCH_TAGS/computeAwards and the profile.",
          f"{n_new} need small hooks: profile:style event, charger charge fraction on splats, brolly:block, profile.inventory, stage id + online flag on the result, profile.winStreak, a clock-tower trigger volume, a coverage snapshot at match:oneminute.",
          "Proposed tracker: src/game/achievements.js subscribes to the event bus, filters actor.isLocal && !actor.isBot, and writes progress to a new localStorage key 'inkwave.achievements' (append-only ids)."]:
    for ll in S.wrap(l, S.font('rubik', 23), 2900, d): d.text((40, y), ll, font=S.font('rubik', 23), fill=S.CHAR); y += 32
t = t.crop((0, 0, 3000, y + 30)); t.convert('RGB').save(OUT + '/achievements_table.png')
s4 = Image.open(OUT + '/achievement_badges_sheet.png'); s4.save(R + '/sheet_4_achievements.png')
print('ok', len(badges), n_new)
