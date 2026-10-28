"""Section 3: 16-outfit lineup sheet + 2 stage skin themes."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw
R = os.path.join(S.ROOT, 'concepts/expansion'); RAW = R + '/_raw'; OUT = R + '/skins'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(os.path.dirname(__file__), 'skins_proposal.json')))
ORDER = ['chloe', 'bluebell', 'dumpling', 'patch', 'momo', 'mochi', 'honey', 'pip']
# lineup: 8 heroines x 2 outfits in one row of 16 (two rows of 8 for legibility)
W, cellw = 4000, 980; imh = int(cellw * .75); cellh = imh + 150
c = Image.new('RGBA', (W, 170 + 2 * cellh + 10), S.CREAM)
S.header(c, 'SECTION 3 - NEW OUTFITS (16)', '2 per heroine, team-neutral colourways - light grey = runtime team-colour slot (never baked)', h=130)
for i, h in enumerate(ORDER):
    im = Image.open(f'{RAW}/outfits_{h}.jpg').convert('RGB')
    x, y = 30 + (i % 4) * (cellw + 12), 170 + (i // 4) * cellh
    S.shadowed(c, S.fit(im, cellw, int(cellw * .75)), (x, y))
    o = P['outfits'][h]; d = ImageDraw.Draw(c)
    S.label(c, (x + 10, y + int(cellw * .75) + 18), h.title(), 34)
    for j in range(2):
        cx = x + cellw * (0.27 + 0.48 * j)
        d.text((cx, y + int(cellw * .75) + 70), o[j]['name'], font=S.font('titan', 28), fill=S.ORANGE, anchor='ma')
        d.text((cx, y + int(cellw * .75) + 106), 'team: ' + o[j]['teamSlot'], font=S.font('rubik', 22), fill=S.CHAR, anchor='ma')
c.convert('RGB').save(OUT + '/outfits_lineup_16.png')
for h in ORDER: S.fit(Image.open(f'{RAW}/outfits_{h}.jpg'), 1200, 900).convert('RGB').save(f'{OUT}/outfits_{h}.png')
# stage skins
s = Image.new('RGBA', (2400, 1100), S.CREAM); S.header(s, 'SECTION 3 - STAGE SKIN THEMES', 'visual-only skin packs on top of the existing Shiba stages (layouts, lightmaps, gameplay unchanged)')
for i, (f, sk) in enumerate(zip(['festival_night', 'snow_day'], P['stageSkins'])):
    im = Image.open(f'{RAW}/stageskin_{f}.jpg'); x = 40 + i * 1180
    S.fit(im, 1600, 900).convert('RGB').save(f'{OUT}/stageskin_{f}_1600x900.png')
    S.shadowed(s, S.fit(im, 1140, 641), (x, 160)); S.label(s, (x, 820), f"{sk['name']}  ('{sk['id']}')", 32)
    d = ImageDraw.Draw(s); yy = 870; fnt = S.font('rubik', 22)
    for t in ['Stages: ' + ', '.join(sk['stages']), 'Lighting: ' + sk['lighting'], 'Dressing: ' + sk['dressing'], 'Ink: ' + sk['inkRule']]:
        for l in S.wrap(t, fnt, 1130, d): d.text((x, yy), l, font=fnt, fill=S.CHAR); yy += 28
s.convert('RGB').save(OUT + '/stage_skins.png')
# section sheet
lh = int(2320 * c.height / c.width); sh = Image.new('RGBA', (2400, 160 + lh + 40 + 440), S.CREAM); S.header(sh, 'SECTION 3 - SKINS', '16 heroine outfits + 2 stage skin themes')
S.shadowed(sh, S.fit(Image.open(OUT + '/outfits_lineup_16.png'), 2320, int(2320 * c.height / c.width)), (40, 160))
yb = 160 + int(2320 * c.height / c.width) + 40
for i, f in enumerate(['festival_night', 'snow_day']):
    S.shadowed(sh, S.fit(Image.open(f'{OUT}/stageskin_{f}_1600x900.png'), 1140, 400), (40 + i * 1180, yb))
sh.convert('RGB').save(R + '/sheet_3_skins.png')
print('ok', c.size)
