"""Per-map SHIBA SPLASH sign boards (visual-only dressing, src/world/shiba-dress.js).
Writes assets/skins/shiba/signs/<stage>.png (1024x384, RGBA) — cream board, paw, map name, SHIBA SPLASH · SHIBA INU COMPANY."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/skins/shiba/signs'; OUT.mkdir(parents=True, exist_ok=True)
FONT = str(ROOT / 'assets/fonts/TitanOne-latin.woff2'); FB = str(ROOT / 'assets/fonts/Rubik-latin.woff2')
NAMES = {'tidewater': 'SHIBA BAY', 'kelpline': 'PAWPRINT PIER', 'halyard': 'TAILWIND MARINA', 'saltpan': 'SALTPAW FLATS',
         'crossmarket': 'SHIBA MARKET', 'lockgate': 'PAWLOCK CANALS', 'terraces': 'HILLPAW HEIGHTS', 'harbour': 'STEPPAW HARBOUR',
         'rainline': 'NIGHTPAW JUNCTION', 'cargo': 'EXPRESS YARD'}
ACCENT = {'tidewater': (217, 133, 59), 'kelpline': (47, 122, 140), 'halyard': (52, 110, 160), 'saltpan': (196, 140, 60),
          'crossmarket': (190, 60, 60), 'lockgate': (60, 110, 80), 'terraces': (214, 110, 120), 'harbour': (40, 120, 110),
          'rainline': (120, 90, 190), 'cargo': (40, 70, 120)}
CH, CREAM = (46, 43, 42), (246, 234, 214)
FOOT = {}

def paw(d, cx, cy, s, col):
    d.ellipse([cx - .55 * s, cy - .15 * s, cx + .55 * s, cy + .7 * s], fill=col)
    for dx, dy, r in [(-.62, -.42, .24), (-.24, -.72, .25), (.24, -.72, .25), (.62, -.42, .24)]:
        d.ellipse([cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s], fill=col)

for sid, name in NAMES.items():
    W, H = 1024, 384
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    acc = ACCENT[sid]
    d.rounded_rectangle([6, 6, W - 7, H - 7], radius=40, fill=CH + (255,))
    d.rounded_rectangle([20, 20, W - 21, H - 21], radius=32, fill=CREAM + (255,), outline=acc + (255,), width=10)
    paw(d, 150, 190, 120, acc)
    # name, fit width
    px = 150
    while px > 40:
        f = ImageFont.truetype(FONT, px); bb = d.textbbox((0, 0), name, font=f)
        if bb[2] - bb[0] <= 700: break
        px -= 4
    tw = bb[2] - bb[0]; x = 270 + (710 - tw) / 2 - bb[0]
    d.text((x + 4, 118 + 5), name, font=f, fill=(0, 0, 0, 60))
    d.text((x, 118), name, font=f, fill=acc + (255,))
    # footer: drawn glyph by glyph with explicit spacing (PIL's RAQM layout drops the spaces of this font),
    # shrunk until it fits the board's inner width, then centred
    def footer(text, size):
        fb = ImageFont.truetype(FB, size)
        try: fb.set_variation_by_axes([800])
        except Exception: pass
        widths = [fb.getlength(' ' if ch == ' ' else ch) for ch in text]
        widths = [w * (1.0 if ch != ' ' else 1.0) for w, ch in zip(widths, text)]
        return fb, widths, sum(widths)
    sub = 'SHIBA SPLASH · SHIBA INU COMPANY'
    size = 40
    fb, widths, total = footer(sub, size)
    while total > 900 and size > 16:
        size -= 1; fb, widths, total = footer(sub, size)
    x = (W - total) / 2
    asc, desc = fb.getmetrics()
    base = 290 + asc * 0.78
    for ch, w in zip(sub, widths):
        if ch != ' ':
            d.text((x, base), ch, font=fb, fill=CH + (255,), anchor='ls')
        x += w
    FOOT[sid] = (size, round(total), sub)
    im.save(OUT / f'{sid}.png', optimize=True)
    print(sid, name, px)
