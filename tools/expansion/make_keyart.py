"""Section 1: final key art 1600x900 (+ clean), hero banners, stage mood paintings 1600x900."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw, ImageFilter
R = os.path.join(S.ROOT, 'concepts/expansion'); RAW = R + '/_raw'; K = R + '/keyart'; os.makedirs(K, exist_ok=True)
logo = Image.open(os.path.join(S.ROOT, 'assets/brand/shiba_splash_logo.png')).convert('RGBA')
def withlogo(im, w, xy):
    l = logo.resize((w, round(logo.height * w / logo.width)), Image.LANCZOS)
    im.alpha_composite(l, xy); return im
ka = S.fit(Image.open(RAW + '/keyart_v2.jpg'), 1600, 900).convert('RGBA')
ka.convert('RGB').save(K + '/keyart_1600x900_clean.png')
withlogo(ka.copy(), 500, (36, 14)).convert('RGB').save(K + '/keyart_1600x900.png')
# hero banner: art scaled to banner height on the left, cream extension right, logo right
hb = Image.open(RAW + '/hero_banner_raw.jpg').convert('RGBA')
for (W, H, lw) in [(2048, 683, 620), (1920, 1080, 700)]:
    art = hb.resize((round(hb.width * H / hb.height), H), Image.LANCZOS)
    c = Image.new('RGBA', (W, H), (254, 244, 226, 255)); c.alpha_composite(art, (0, 0))
    # soften the seam
    fade = Image.new('L', (160, H)); [ImageDraw.Draw(fade).line((x, 0, x, H), fill=int(255 * x / 159)) for x in range(160)]
    if art.width < W:
        c.paste(Image.new('RGBA', (160, H), (254, 244, 226, 255)), (art.width - 160, 0), fade)
    ll = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    x = max(art.width - 120, W - lw - 60) if W > art.width else W - lw - 40
    withlogo(c, lw, (min(x, W - lw - 40), (H - ll.height) // 2))
    c.convert('RGB').save(K + f'/hero_banner_{W}x{H}.png')
for n in ['shiba_bay', 'shibaos_market', 'lockgate']:
    S.fit(Image.open(RAW + f'/stage_{n}.jpg'), 1600, 900).convert('RGB').save(K + f'/stage_mood_{n}_1600x900.png')
# section sheet
sh = Image.new('RGBA', (2400, 1620), S.CREAM); S.header(sh, 'SECTION 1 - CONCEPT ART', 'Key art (all 8 heroines) / hero banner / Shiba-branded stage moods')
S.shadowed(sh, S.fit(Image.open(K + '/keyart_1600x900.png'), 1440, 810), (40, 170)); S.label(sh, (40, 990), 'Key art 1600x900', 28)
S.shadowed(sh, S.fit(Image.open(K + '/hero_banner_2048x683.png'), 860, 287), (1510, 170)); S.label(sh, (1510, 470), 'Hero banner 2048x683', 26)
S.shadowed(sh, S.fit(Image.open(K + '/hero_banner_1920x1080.png'), 860, 484), (1510, 520)); S.label(sh, (1510, 1015), 'Hero banner 1920x1080 (store page)', 26)
for i, (n, t) in enumerate([('shiba_bay', 'Shiba Bay (tidewater)'), ('shibaos_market', 'ShibaOS Market (crossmarket)'), ('lockgate', 'Lockgate canal')]):
    S.shadowed(sh, S.fit(Image.open(K + f'/stage_mood_{n}_1600x900.png'), 760, 428), (40 + i * 790, 1060)); S.label(sh, (40 + i * 790, 1500), t, 26)
S.label(sh, (40, 1560), 'Mood paintings only: placeholder shop lettering in the paintings is AI filler and is not final signage.', 24, kind='rubik')
sh.convert('RGB').save(R + '/sheet_1_concept_art.png')
print('ok')
