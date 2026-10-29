"""Section 2: per-weapon concept sheets + one-page stat proposal (vs existing WEAPONS stats)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw
R = os.path.join(S.ROOT, 'concepts/expansion'); RAW = R + '/_raw'; OUT = R + '/weapons'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(os.path.dirname(__file__), 'weapons_proposal.json')))['weapons']
EXIST = json.load(open(sys.argv[1]))  # dumped from src/config.js (WEAPON_ORDER)
FILES = {'hose': 'hydrant_hose', 'disc': 'zoomie_disc', 'pointer': 'pointer_burst', 'fetch': 'fetch_launcher', 'mallet': 'squeaky_mallet', 'wand': 'suds_wand'}
# baked-in AI labels to paint out (fractions of the image box)
MASKS = {'hose': [(0, .85, 1, .95)], 'disc': [(0, .03, 1, .12), (.05, .89, .3, .97)]}
SUBN = {'sticky': 'Cling Charge', 'torpedo': 'Tide Torpedo', 'scan': 'Echo Orb', 'mine': 'Lurk Mine', 'beacon': 'Hop Beacon', 'curtain': 'Drip Curtain'}
SPN = {'storm': 'Ink Tempest', 'wail': 'Howl Box', 'barrage': 'Bomb Barrage', 'cheerorb': 'Cheer Orb', 'kraken': 'Undertow', 'bubbler': 'Bubble Guard'}
STATS = ['range', 'damage', 'rate', 'mobility', 'paint']
def art(w):
    im = Image.open(f"{RAW}/weapon_{FILES[w['id']]}.jpg").convert('RGB')
    d = ImageDraw.Draw(im); bg = im.getpixel((8, 8))
    for (a, b, c, e) in MASKS.get(w['id'], []): d.rectangle((a * im.width, b * im.height, c * im.width, e * im.height), fill=bg)
    return im
def bars(c, x, y, st, w=360, col=S.ORANGE, ref=None):
    d = ImageDraw.Draw(c)
    for i, k in enumerate(STATS):
        yy = y + i * 46
        d.text((x, yy + 14), k.upper(), font=S.font('rubik', 22), fill=S.CHAR, anchor='lm')
        d.rounded_rectangle((x + 130, yy, x + 130 + w, yy + 28), 14, fill='#e6d8c0')
        d.rounded_rectangle((x + 130, yy, x + 130 + max(28, w * st[k]), yy + 28), 14, fill=col)
        if ref: rx = x + 130 + w * ref[k]; d.line((rx, yy - 4, rx, yy + 32), fill=S.CHAR, width=3)
shooter = next(e for e in EXIST if e['id'] == 'shooter')['stats']
for w in P:
    c = Image.new('RGBA', (1920, 1500), S.CREAM)
    S.header(c, w['name'].upper(), f"{w['class']} - new weapon proposal - shown with {w['hero'].title()}  |  id '{w['id']}' (append to WEAPON_ORDER)")
    S.shadowed(c, S.fit(art(w), 1840, 1035), (40, 160))
    d = ImageDraw.Draw(c); y0 = 1225
    for i, t in enumerate(['SIDE VIEW', 'IN HAND', 'EFFECT']): S.label(c, (40 + 613 * i + 306, 1232), t, 24, S.ORANGE, anchor='ms')
    bars(c, 40, y0 + 20, w['stats'], ref=shooter); S.label(c, (40, y0 + 255), '| = Spritzer for reference', 18, kind='rubik')
    f = S.font('rubik', 22); yy = y0 + 10
    for line in [w['blurb'], 'Role: ' + w['role'], f"Kit: {SUBN[w['sub']]} + {SPN[w['special']]} ({w['specialCost']} pts)   TTK: {w['ttk']}", 'Counterplay: ' + w['counterplay']]:
        for l in S.wrap(line, f, 1300, d): d.text((580, yy), l, font=f, fill=S.CHAR); yy += 30
        yy += 6
    c.convert('RGB').save(f"{OUT}/weapon_{FILES[w['id']]}_sheet.png")
# one-page stat proposal
c = Image.new('RGBA', (2400, 1700), S.CREAM); d = ImageDraw.Draw(c)
S.header(c, 'NEW WEAPONS - STAT PROPOSAL', 'stats 0-1 as in src/config.js WEAPONS[*].stats; existing 12 in grey, the 6 proposals in orange')
cols = ['WEAPON', 'CLASS'] + [s.upper() for s in STATS] + ['SUB / SPECIAL', 'SP']
xs = [40, 360, 560, 720, 880, 1040, 1200, 1380, 2290]
y = 160
for x, t in zip(xs, cols): d.text((x, y), t, font=S.font('titan', 24), fill=S.CHAR)
rows = [dict(name=e['name'], cls=e['kind'], stats=e['stats'], kit=f"{e['sub']} / {e['special']}", sp=e['specialCost'], new=False) for e in EXIST] + \
       [dict(name=w['name'], cls=w['class'], stats=w['stats'], kit=f"{SUBN[w['sub']]} / {SPN[w['special']]}", sp=w['specialCost'], new=True) for w in P]
y = 205
for r in rows:
    if r['new']: d.rounded_rectangle((30, y - 4, 2370, y + 50), 12, fill='#fbe3c9')
    d.text((xs[0], y + 4), r['name'], font=S.font('titan' if r['new'] else 'rubik', 26), fill=S.CHAR)
    d.text((xs[1], y + 8), r['cls'], font=S.font('rubik', 22), fill=S.CHAR)
    for i, k in enumerate(STATS):
        x = xs[2 + i]; v = r['stats'][k]
        d.rounded_rectangle((x, y + 10, x + 140, y + 32), 11, fill='#e6d8c0')
        d.rounded_rectangle((x, y + 10, x + max(22, 140 * v), y + 32), 11, fill=S.ORANGE if r['new'] else '#9a918a')
        d.text((x + 146, y + 21), f"{v:.2f}".lstrip('0'), font=S.font('rubik', 16), fill=S.CHAR, anchor='lm')
    d.text((xs[7], y + 8), r['kit'], font=S.font('rubik', 22), fill=S.CHAR)
    d.text((xs[8], y + 8), str(r['sp']), font=S.font('rubik', 22), fill=S.CHAR)
    y += 56
y += 20
f = S.font('rubik', 23)
notes = ["Balance anchors: PLAYER.hp 100; Spritzer 36 dmg / 0.1 s (3 hits, ~0.2 s TTK, 12.5 m); Glint Charger 160 full charge one-hit at 27 m; Popper Blaster 125 direct.",
         "Each proposal stays inside the existing envelope: stat totals 2.7-3.25 (existing 2.7-3.53, median 3.08); no new one-hit except the Mallet's 0.6 s telegraphed slam at 3.2 m (Cutlass heavy = 130).",
         "Gaps filled: continuous beam (Hose), wall ricochet (Disc), 12.5-21 m no-charge marksman (Pointer), indirect arc over cover (Fetch Launcher), slow area-slam melee (Mallet), drifting area denial (Wand).",
         "Kits reuse existing SUB_ORDER / SPECIALS only; the three default-unused subs (torpedo, scan, beacon) and specials (storm, wail, barrage, booyah) get a home. Full numbers: tools/expansion/weapons_proposal.json."]
for n in notes:
    for l in S.wrap(n, f, 2320, d): d.text((40, y), l, font=f, fill=S.CHAR); y += 32
    y += 4
c = c.crop((0, 0, 2400, y + 30)); c.convert('RGB').save(f"{OUT}/weapons_stat_proposal.png")
# section sheet
sh = Image.new('RGBA', (2400, 1500), S.CREAM); S.header(sh, 'SECTION 2 - NEW WEAPONS', 'six original paint / dog-toy weapons - concept + stat proposal')
for i, w in enumerate(P):
    x, y = 40 + (i % 3) * 790, 160 + (i // 3) * 520
    S.shadowed(sh, S.fit(art(w), 760, 428), (x, y)); S.label(sh, (x, y + 440), f"{w['name']}  -  {w['class']}", 30)
    S.label(sh, (x, y + 478), f"{SUBN[w['sub']]} + {SPN[w['special']]}", 22, kind='rubik')
sh = sh.crop((0, 0, 2400, 1220)); sh.convert('RGB').save(R + '/sheet_2_weapons.png')
print('ok')
