"""Shared helpers for the expansion concept sheets (PIL only). Brand palette + fonts."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CHAR, CREAM, ORANGE, SAKURA, TEAL = '#2e2b2a', '#f6ead6', '#d9853b', '#e9b7c0', '#7fb9c4'
def font(kind='titan', size=40):
    f = 'TitanOne-latin.woff2' if kind == 'titan' else 'Rubik-latin.woff2'
    return ImageFont.truetype(os.path.join(ROOT, 'assets/fonts', f), size)
def fit(im, w, h, mode='cover'):
    iw, ih = im.size
    s = max(w / iw, h / ih) if mode == 'cover' else min(w / iw, h / ih)
    im = im.resize((max(1, round(iw * s)), max(1, round(ih * s))), Image.LANCZOS)
    if mode == 'cover':
        l, t = (im.width - w) // 2, (im.height - h) // 2
        im = im.crop((l, t, l + w, t + h))
    return im
def rounded(im, r=24):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    out = Image.new('RGBA', im.size); out.paste(im.convert('RGBA'), (0, 0), m); return out
def shadowed(canvas, im, xy, r=24, blur=10, off=6):
    im = rounded(im, r)
    sh = Image.new('RGBA', (im.width + blur * 4, im.height + blur * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh); d.rounded_rectangle((blur * 2, blur * 2, blur * 2 + im.width, blur * 2 + im.height), r, fill=(46, 43, 42, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh, (xy[0] - blur * 2 + off, xy[1] - blur * 2 + off)); canvas.alpha_composite(im, xy)
def header(canvas, title, sub=None, h=120):
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, canvas.width, h), fill=CHAR)
    d.text((40, h // 2 - (12 if sub else 0)), title, font=font('titan', 54), fill=CREAM, anchor='lm')
    if sub: d.text((42, h - 22), sub, font=font('rubik', 24), fill=SAKURA, anchor='lm')
    d.rectangle((0, h, canvas.width, h + 8), fill=ORANGE)
def label(canvas, xy, text, size=28, fill=CHAR, kind='titan', anchor='la'):
    ImageDraw.Draw(canvas).text(xy, text, font=font(kind, size), fill=fill, anchor=anchor)
def wrap(text, f, width, d=None):
    d = d or ImageDraw.Draw(Image.new('RGB', (1, 1)))
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
