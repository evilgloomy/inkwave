"""Section 5 visual: login calendars, pass outline, store + anti-grind tables (from economy.json)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__)); import sheetlib as S
from PIL import Image, ImageDraw
R = os.path.join(S.ROOT, 'concepts/expansion'); E = json.load(open(os.path.join(os.path.dirname(__file__), 'economy.json')))
B = R + '/achievements/badges/'
treat = Image.open(B + 'ach_good_dog.png').resize((70, 70), Image.LANCZOS)
c = Image.new('RGBA', (2400, 1880), S.CREAM); d = ImageDraw.Draw(c)
S.header(c, 'SECTION 5 - F2P & DAILY LOGIN', 'Treats = earn-only biscuit currency (never sold, no coins) | cosmetic-only store | no loot boxes / gacha | full doc: tools/expansion/DESIGN.md')
S.label(c, (40, 150), '7-DAY LOOP (missed days pause, never reset)', 30)
for i, r in enumerate(E['login7']):
    x = 40 + i * 330; d.rounded_rectangle((x, 200, x + 310, 400), 22, fill='#fbe3c9' if i < 6 else S.ORANGE)
    d.text((x + 155, 225), f"DAY {r['day']}", font=S.font('titan', 30), fill=S.CHAR, anchor='mt')
    if 'Treats' in r['reward']: c.alpha_composite(treat, (x + 120, 265))
    for j, l in enumerate(S.wrap(r['reward'], S.font('rubik', 22), 280, d)): d.text((x + 155, 345 + j * 24), l, font=S.font('rubik', 22), fill=S.CHAR, anchor='mt')
S.label(c, (40, 430), '28-DAY MONTHLY CALENDAR (cumulative days; milestones at 7 / 14 / 21 / 28)', 30)
for i, r in enumerate(E['login28']):
    x, y = 40 + (i % 7) * 330, 480 + (i // 7) * 100; ms = r.startswith('MILESTONE')
    d.rounded_rectangle((x, y, x + 310, y + 86), 16, fill=S.ORANGE if ms else '#efe0c6')
    d.text((x + 14, y + 10), str(i + 1), font=S.font('titan', 26), fill=S.CHAR)
    for j, l in enumerate(S.wrap(r.replace('MILESTONE: ', ''), S.font('rubik', 20), 240, d)[:3]): d.text((x + 60, y + 12 + j * 22), l, font=S.font('rubik', 20), fill=S.CHAR)
y = 900; S.label(c, (40, y), 'EARN + ANTI-GRIND', 30); y += 50
for r in E['earn']:
    d.text((40, y), r['source'], font=S.font('titan', 22), fill=S.CHAR); d.text((470, y), f"{r['treats']} Treats", font=S.font('rubik', 22), fill=S.CHAR)
    d.text((640, y), f"{r['passXp']} pass XP", font=S.font('rubik', 22), fill=S.CHAR)
    d.text((820, y), S.wrap(r['cap'], S.font('rubik', 20), 400, d)[0], font=S.font('rubik', 20), fill='#6a6260'); y += 40
y += 10
for r in E['players']: d.text((40, y), f"{r['type']}: ~{r['treatsPerDay']} Treats/day, an outfit every ~{r['outfitDays']} days", font=S.font('rubik', 22), fill=S.CHAR); y += 34
x0 = 1260; y = 900; S.label(c, (x0, y), 'TREATS STORE (daily rotation, preview first)', 30); y += 50
for r in E['prices']: d.text((x0, y), r['item'], font=S.font('rubik', 22), fill=S.CHAR); d.text((x0 + 900, y), f"{r['treats']:,}", font=S.font('titan', 22), fill=S.CHAR, anchor='ra'); y += 36
y += 20; S.label(c, (x0, y), 'PAID (direct real-money price, cosmetic only)', 30); y += 50
for r in E['paid']:
    d.text((x0, y), r['sku'], font=S.font('titan', 22), fill=S.CHAR); d.text((x0 + 1100, y), r['price'], font=S.font('rubik', 22), fill=S.CHAR, anchor='ra'); y += 30
    for l in S.wrap(r['contents'], S.font('rubik', 19), 1080, d)[:2]: d.text((x0 + 10, y), l, font=S.font('rubik', 19), fill='#6a6260'); y += 24
    y += 8
y = max(y, 1560) + 10
d.rounded_rectangle((40, y, 2360, y + 230), 24, fill=S.CHAR)
lines = ['PAW PASS: 8-week season, 50 tiers x 3,000 pass XP. Free track 20 rewards (2,000 Treats, 2 outfits...). Premium (US$4.99) 30 cosmetic rewards incl. 8 outfits - no Treats, no gameplay.',
         'Casual players finish in ~6 weeks; buying late unlocks every premium tier already passed; premium outfits return to the store after 2 seasons.',
         'OFFLINE desktop: profile, achievements, login (clock-tamper guard), seeded daily/weekly challenges, Treats store, free track.  ONLINE: purchases + receipt validation, premium entitlement, sync, leaderboards, live events.']
yy = y + 22
for l in lines:
    for ll in S.wrap(l, S.font('rubik', 24), 2280, d): d.text((70, yy), ll, font=S.font('rubik', 24), fill=S.CREAM); yy += 34
c = c.crop((0, 0, 2400, y + 260)); c.convert('RGB').save(R + '/sheet_5_f2p.png'); print('ok', c.size)
