"""Before/after map branding review sheets + contact sheet.
usage: python3 tools/expansion/make_maps_branding_sheet.py <cap_dir> <rewards_dir> [preview_dir]
Writes concepts/maps_branding/<id>_before_after.png and concepts/maps_branding/contact_sheet.png"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'concepts/maps_branding'; OUT.mkdir(parents=True, exist_ok=True)
CAP = Path(sys.argv[1]); REW = Path(sys.argv[2]) if len(sys.argv) > 2 else None
PREV = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / 'assets/stages'
NAMES = [('tidewater', 'Tidewater Plaza', 'Shiba Bay'), ('kelpline', 'Kelpline Terminal', 'Pawprint Pier'),
         ('halyard', 'Halyard Marina', 'Tailwind Marina'), ('saltpan', 'Saltpan Basin', 'Saltpaw Flats'),
         ('crossmarket', 'Crossroads Market / ShibaOS Market', 'Shiba Market'), ('lockgate', 'Lockgate Canals', 'Pawlock Canals'),
         ('terraces', 'Terrace Heights', 'Hillpaw Heights'), ('harbour', 'Harbour Steps', 'Steppaw Harbour'),
         ('rainline', 'Rainline Junction', 'Nightpaw Junction'), ('cargo', 'Cargo Terminal', 'Express Yard')]
FB = '/usr/share/fonts/truetype/sand-box/google/Rubik/Rubik-VariableFont_wght.ttf'
def font(sz, w=700):
    f = ImageFont.truetype(FB, sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
CREAM, CH, ORANGE = (246, 234, 214), (46, 43, 42), (217, 133, 59)

def load(p, size):
    try: return Image.open(p).convert('RGB').resize(size)
    except Exception:
        im = Image.new('RGB', size, (90, 90, 90)); ImageDraw.Draw(im).text((10, 10), 'missing ' + Path(p).name, fill='white', font=font(18)); return im

W, H = 480, 270
def pair_row(sid, old, new):
    row = Image.new('RGB', (W * 4 + 5 * 8, H + 64), CREAM); d = ImageDraw.Draw(row)
    d.text((8, 6), f'{new}', font=font(30, 800), fill=ORANGE)
    d.text((8 + d.textlength(new, font=font(30, 800)) + 16, 14), f'({sid})   was: {old}', font=font(20), fill=CH)
    labels = [('before', 'wide', 'BEFORE · wide'), ('before', 'close', 'BEFORE · close-up'), ('after', 'wide', 'AFTER · wide'), ('after', 'close', 'AFTER · close-up')]
    for i, (tag, view, lab) in enumerate(labels):
        x = 8 + i * (W + 8)
        row.paste(load(CAP / f'{sid}_{tag}_{view}.png', (W, H)), (x, 44))
        d.rectangle([x, 44, x + 150, 66], fill=CH if tag == 'before' else ORANGE)
        d.text((x + 6, 46), lab, font=font(15, 700), fill='white')
    return row

rows = []
for sid, old, new in NAMES:
    r = pair_row(sid, old, new); r.save(OUT / f'{sid}_before_after.png'); rows.append(r)

RW = rows[0].width
rew_tabs = ['daily', 'challenges', 'pass', 'store', 'collection', 'badges']
rew_imgs = [load(REW / f't3_{t}.png', (RW // 3 - 12, int((RW // 3 - 12) * 9 / 16))) for t in rew_tabs] if REW else []
prev_imgs = [load(PREV / f'{sid}-day.webp', (RW // 5 - 10, int((RW // 5 - 10) * 9 / 16))) for sid, _, _ in NAMES]
rh = rew_imgs[0].height if rew_imgs else 0
ph = prev_imgs[0].height
HEAD = 90
total_h = HEAD + sum(r.height + 8 for r in rows) + (60 + 2 * (rh + 30) if rew_imgs else 0) + 60 + 2 * (ph + 30) + 20
sheet = Image.new('RGB', (RW, total_h), CREAM); d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, RW, HEAD - 10], fill=CH)
d.text((20, 12), 'SHIBA SPLASH · map branding — before / after', font=font(40, 800), fill=CREAM)
d.text((20, 58), 'Shiba Inu Company · internal ids unchanged · layout, collision and spawns unchanged', font=font(20), fill=ORANGE)
y = HEAD
for r in rows:
    sheet.paste(r, (0, y)); y += r.height + 8
if rew_imgs:
    d.text((12, y + 8), 'REWARDS tabs', font=font(30, 800), fill=ORANGE); y += 56
    for i, (t, im) in enumerate(zip(rew_tabs, rew_imgs)):
        x = 8 + (i % 3) * (RW // 3); yy = y + (i // 3) * (rh + 30)
        sheet.paste(im, (x, yy)); d.text((x, yy + rh + 2), t.upper(), font=font(20, 700), fill=CH)
    y += 2 * (rh + 30)
d.text((12, y + 8), 'Stage-select previews (assets/stages/*-day.webp)', font=font(30, 800), fill=ORANGE); y += 56
for i, ((sid, _, new), im) in enumerate(zip(NAMES, prev_imgs)):
    x = 6 + (i % 5) * (RW // 5); yy = y + (i // 5) * (ph + 30)
    sheet.paste(im, (x, yy)); d.text((x, yy + ph + 2), f'{new} ({sid})', font=font(18, 700), fill=CH)
sheet.save(OUT / 'contact_sheet.png', optimize=True)
print('wrote', OUT / 'contact_sheet.png', sheet.size)
