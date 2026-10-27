"""SHIBA SPLASH branding review sheet: before / after per map + title, logo, icon and in-game shots.
usage: python3 tools/branding/review_sheet.py <before_dir> <after_dir> <out.png>"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
B, A, OUT = sys.argv[1:4]
F = lambda px: ImageFont.truetype(f'{ROOT}/assets/fonts/TitanOne-latin.woff2', px)
CH, CREAM, OR = (46, 43, 42), (246, 234, 214), (217, 133, 59)
TW, TH = 560, 315
STAGES = ['tidewater', 'kelpline', 'halyard', 'saltpan', 'crossmarket', 'lockgate', 'terraces', 'harbour', 'rainline', 'cargo']
DETAIL = {'tidewater': ['mural7', 'mural4'], 'kelpline': ['spawnB'], 'halyard': ['mural6', 'mural5'], 'saltpan': ['spawnA', 'mural7'],
          'crossmarket': ['mural4', 'mural5'], 'lockgate': ['mural6', 'mural5'], 'terraces': ['mural9', 'spawnA'],
          'harbour': ['mural5', 'spawnA'], 'rainline': ['mural4', 'spawnA'], 'cargo': ['spawnA']}
def tile(p, w=TW, h=TH):
    if not p or not os.path.exists(p):
        t = Image.new('RGB', (w, h), (70, 64, 62)); ImageDraw.Draw(t).text((w // 2, h // 2), 'not captured', font=F(24), fill=CREAM, anchor='mm'); return t
    im = Image.open(p).convert('RGB'); r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r + .5), int(im.height * r + .5)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2; return im.crop((x, y, x + w, y + h))
def first(d, st, skin, keys):
    for k in keys:
        p = f'{d}/{st}-{skin}-{k}.png'
        if os.path.exists(p): return p
    return None
rows = []
for st in STAGES:
    rows.append((st, [tile(first(B, st, 'base', ['overview'])), tile(first(A, st, 'shiba', ['overview'])), tile(first(A, st, 'shiba', DETAIL[st]))]))
G, PAD, LBL = 3, 24, 40
W = PAD + 3 * (TW + PAD) + 300
hdr = 360
menu_h = LBL + TH + PAD
H = hdr + LBL + len(rows) * (TH + PAD) + 2 * menu_h + PAD
S = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(S)
logo = Image.open(f'{ROOT}/assets/brand/shiba_splash_logo.png').convert('RGBA'); logo.thumbnail((470, 310))
S.paste(logo, (PAD, 24), logo)
icon = Image.open(f'{ROOT}/assets/brand/icon_1024.png').convert('RGBA').resize((240, 240), Image.LANCZOS); S.paste(icon, (PAD + 500, 50), icon)
d.text((PAD + 790, 70), 'SHIBA SPLASH — branding review', font=F(54), fill=CH)
d.text((PAD + 790, 140), 'Shiba Inu Company  ·  branch feat/shiba-splash  ·  2026-10-27', font=F(28), fill=OR)
d.text((PAD + 790, 190), 'Left: before (upstream / base art)   Middle: after (SHIBA SPLASH skin, now the default)', font=F(22), fill=CH)
d.text((PAD + 790, 225), 'Right: an after close-up (mural / sign / spawn pad + team flag)', font=F(22), fill=CH)
d.text((PAD + 790, 270), 'Logo (left) and 1024 app icon (window, exe, installer)', font=F(22), fill=CH)
y = hdr
for i, t in enumerate(['BEFORE', 'AFTER', 'AFTER — DETAIL']): d.text((PAD + i * (TW + PAD) + TW // 2, y + 18), t, font=F(30), fill=CH, anchor='mm')
y += LBL
for st, tiles in rows:
    for i, t in enumerate(tiles): S.paste(t, (PAD + i * (TW + PAD), y))
    d.text((PAD + 3 * (TW + PAD), y + TH // 2), st.upper(), font=F(32), fill=CH, anchor='lm'); y += TH + PAD
fin = lambda n, alt: f'{A}/fin-{n}.png' if os.path.exists(f'{A}/fin-{n}.png') else f'{A}/{alt}'
def menu_row(title, items):
    global y
    d.text((PAD, y + 18), title, font=F(30), fill=CH, anchor='lm'); y += LBL
    for i, (p, cap) in enumerate(items):
        S.paste(tile(p, TW, TH), (PAD + i * (TW + PAD), y)); d.text((PAD + i * (TW + PAD) + 12, y + TH - 14), cap, font=F(22), fill=CREAM, anchor='ls', stroke_width=3, stroke_fill=CH)
    y += TH + PAD
menu_row('TITLE SCREEN — before / after, and the loading screen', [(f'{B}/menus-01-title.png', 'before: INKWAVE'), (fin('01-title', 'menus-01-title.png'), 'after: SHIBA SPLASH'), (fin('00-loading', 'menus-00-loading.png'), 'loading: key art')])
menu_row('IN-GAME / MENUS — main menu, What\'s-New card, results ribbon', [(fin('02-main', 'nn-02-main.png'), 'main menu'), (f'{A}/menus-02-main.png', "What's New card"), (fin('10-results', 'menus-20-results.png'), 'results')])
S.save(OUT, optimize=True); print(OUT, S.size)
