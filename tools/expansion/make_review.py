"""Section 6: expansion_review.png contact sheet (highlights of every section)."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw
R = os.path.join(S.ROOT, 'concepts/expansion'); O = lambda p: Image.open(os.path.join(R, p))
c = Image.new('RGBA', (3200, 3420), S.CREAM); d = ImageDraw.Draw(c)
S.header(c, 'SHIBA SPLASH - EXPANSION PHASE 1 REVIEW', 'concept art | 6 new weapons | 16 outfits + 2 stage skins | 40 achievements | F2P + daily login (design only, no game code changed)', h=140)
S.shadowed(c, S.fit(O('keyart/keyart_1600x900.png'), 1900, 1069), (40, 180)); S.label(c, (40, 1262), '1  Key art (all 8 heroines)', 30)
S.shadowed(c, S.fit(O('keyart/hero_banner_2048x683.png'), 1180, 393), (1980, 180)); S.label(c, (1980, 585), '1  Hero banner', 26)
for i, n in enumerate(['shiba_bay', 'shibaos_market', 'lockgate']):
    S.shadowed(c, S.fit(O(f'keyart/stage_mood_{n}_1600x900.png'), 1180, 200), (1980, 630 + i * 215))
S.label(c, (1980, 1262), '1  Stage moods: Shiba Bay / ShibaOS Market / Lockgate', 26)
S.shadowed(c, S.fit(O('sheet_2_weapons.png'), 1560, int(1560 * 1220 / 2400)), (40, 1320)); S.label(c, (40, 2120), '2  Hydrant Hose, Zoomie Disc, Pointer Burst, Fetch Launcher, Squeaky Mallet, Suds Wand', 28)
lu = O('skins/outfits_lineup_16.png'); S.shadowed(c, S.fit(lu, 1560, int(1560 * lu.height / lu.width)), (1640, 1320)); S.label(c, (1640, 1320 + int(1560 * lu.height / lu.width) + 12), '3  16 outfits (grey = team slot)', 28)
S.shadowed(c, S.fit(O('skins/stageskin_festival_night_1600x900.png'), 760, 428), (1640, 2190)); S.shadowed(c, S.fit(O('skins/stageskin_snow_day_1600x900.png'), 760, 428), (2440, 2190))
S.label(c, (1640, 2632), '3  Stage skins: Lantern Festival Night / Snow Day', 26)
ab = O('achievements/achievement_badges_sheet.png'); S.shadowed(c, S.fit(ab.crop((0, 150, ab.width, 150 + 3 * 400)), 1560, 560, 'contain'), (40, 2180))
S.label(c, (40, 2752), '4  40 achievement badges (8 categories)', 28)
f = O('sheet_5_f2p.png'); S.shadowed(c, S.fit(f.crop((0, 140, f.width, 880)), 1300, 400), (40, 2830)); S.shadowed(c, S.fit(f.crop((0, 1590, f.width, f.height)), 1780, 172), (1380, 2830)); S.label(c, (40, 3250), '5  Treats (earn-only), 7/28-day login, Paw Pass, cosmetic-only store', 28)
c = c.crop((0, 0, 3200, 3310)); c.convert('RGB').save(R + '/expansion_review.png'); print('ok')
