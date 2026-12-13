"""Phase 2 stage skins: Lantern Festival Night (Season 1) and Snow Day, as children of the 'shiba' skin.
Visual only (lighting, palette, block tints, names, banner strip) — layouts, colliders, lightmaps untouched.
Writes assets/skins/shiba_lantern/ and assets/skins/shiba_snow/ (skin.json, banner, <stage>/stage-theme.json).
The shiba murals / signs are referenced from the parent folder (no copies)."""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / 'assets' / 'skins'
FONT = str(ROOT / 'assets' / 'fonts' / 'TitanOne-latin.woff2')
BASE_NAMES = {'tidewater': 'Shiba Bay', 'crossmarket': 'Shiba Market', 'lockgate': 'Pawlock Canals', 'terraces': 'Hillpaw Heights',
              'harbour': 'Steppaw Harbour', 'halyard': 'Tailwind Marina', 'kelpline': 'Pawprint Pier',
              'saltpan': 'Saltpaw Flats', 'rainline': 'Nightpaw Junction', 'cargo': 'Express Yard'}
FLOORS = {'herringbone', 'terrazzo', 'setts', 'tramway', 'cobble', 'planks', 'asphalt', 'concrete', 'deck', 'flags'}

LANTERN_LIGHT = {   # festival night: indigo sky, warm lamp pools; hemi + IBL fill kept high so floors stay mid-tone
    'sunAz': 140, 'sunEl': 40, 'sunColor': '#c9c6ee', 'sunIntensity': 3.6, 'skySun': 0.9,
    'hemiSky': '#8e94cc', 'hemiGround': '#a07a6a', 'hemiGroundK': 1.9, 'hemiIntensity': 2.6, 'envK': 1.2,
    'zenith': '#1f2547', 'skyMid': '#2e3360', 'horizon': '#4a3f66', 'ground': '#22253a',
    'horizonGlow': '#ff9a5a', 'horizonGlowK': 0.45, 'glowColor': '#ffd08a', 'glow': [700, 1.2, 4.0, 0.22],
    'sunDisk': '#f1f0ff', 'sunDiskK': 7, 'sunRadius': 1.1,
    'cloudLit': '#5e6090', 'cloudLitK': 0.55, 'cloudShade': '#1c1f36', 'cloud': [0.3, 1.0, 0.7, 0.4],
    'seaDeep': '#0c1428', 'seaShallow': '#1c3050', 'seaCrest': '#6a6fa8', 'foam': '#e8d8cc',
    'seaAmbientK': 0.45, 'sunSpec': 0.8, 'waveStrength': 0.8, 'haze': [1 / 900, 0.9, 200], 'fog': [25, 700], 'night': 1,
    'grade': {'uExposure': 1.42, 'uSat': 1.0, 'uVib': 0.1, 'uContrast': 1.04, 'uLift': 0.035, 'uVignette': 0.3,
              'uShadowTint': [0.92, 0.95, 1.12], 'uHighTint': [1.06, 1.0, 0.92], 'bloom': [0.7, 0.62, 1.2]},
}
SNOW_LIGHT = {      # overcast snow day: soft cool key, bright sky fill, slush mid-grey floors (no pure white)
    'sunColor': '#f4f1ea', 'sunIntensity': 2.5, 'skySun': 2.2,
    'hemiSky': '#d6e0ea', 'hemiGround': '#b9c0c8', 'hemiGroundK': 1.6, 'hemiIntensity': 0.9, 'envK': 0.6,
    'zenith': '#9fb2c4', 'skyMid': '#b9c7d3', 'horizon': '#e1e6ea', 'ground': '#9aa5ae',
    'horizonGlow': '#f4f1ea', 'horizonGlowK': 0.08, 'glowColor': '#f4f1ea',
    'cloudLit': '#f3f5f7', 'cloudLitK': 0.92, 'cloudShade': '#a7b2bd', 'cloud': [0.68, 1.0, 1.0, 0.62],
    'seaDeep': '#3a5566', 'seaShallow': '#5b7f8c', 'seaCrest': '#9fbcc6', 'foam': '#f2f5f7',
    'haze': [1 / 700, 0.9, 220], 'fog': [25, 650], 'night': 0,
    'grade': {'uExposure': 0.92, 'uSat': 0.94, 'uVib': 0.06, 'uContrast': 1.05, 'uLift': 0.01, 'uVignette': 0.18,
              'uShadowTint': [0.94, 0.98, 1.08], 'uHighTint': [1.0, 1.0, 1.01]},
}
SNOW_DUSK = {**SNOW_LIGHT, 'sunColor': '#ffd2b0', 'sunIntensity': 2.8, 'zenith': '#55627e', 'skyMid': '#8a8fa8', 'horizon': '#e4c3b2', 'night': 1}

def lantern_palette(K):
    out = {}
    for k, v in K.items():
        if k in ('lamp', 'yellow'): out[k] = '#ffd08a'
        elif k in ('red', 'coral'): out[k] = '#d9553f'
        elif k in ('coralDk',): out[k] = '#a8402f'
        elif k in ('pink',): out[k] = '#e9b7a8'
    return out
def snow_palette(K):
    out = {}
    for k, v in K.items():
        if k in ('slate', 'lead', 'roof', 'tile', 'tileDk'): out[k] = '#e7ecf0'
        elif k in ('slateDk',): out[k] = '#c9d3db'
        elif k in ('leaf',): out[k] = '#7f978a'
        elif k in ('leafDk',): out[k] = '#62786d'
        elif k in ('leafLt',): out[k] = '#a7bcb0'
        elif k in ('blossom',): out[k] = '#eef2f4'
    return out

def banner(kind, path):
    W, H = 2048, 256
    rnd = random.Random(7 if kind == 'lantern' else 11)
    im = Image.new('RGB', (W, H), '#1f2547' if kind == 'lantern' else '#b9c7d3')
    d = ImageDraw.Draw(im)
    if kind == 'lantern':
        for x in range(0, W, 8): d.line([(x, 0), (x, H)], fill='#232a50' if (x // 8) % 2 else '#1f2547')
        # a sagging string of paper lanterns
        pts = [(x, 30 + 18 * math.sin(math.pi * (x % 512) / 512)) for x in range(0, W + 1, 8)]
        d.line(pts, fill='#3b2f45', width=4)
        for i, x in enumerate(range(40, W, 128)):
            y = 30 + 18 * math.sin(math.pi * (x % 512) / 512)
            c = ['#e8553f', '#ff9a3c', '#f4c64e', '#e8553f'][i % 4]
            d.line([(x, y), (x, y + 18)], fill='#3b2f45', width=3)
            d.rounded_rectangle([x - 26, y + 18, x + 26, y + 92], radius=24, fill=c, outline='#3b1e1e', width=4)
            for k in range(3): d.line([(x - 22, y + 38 + k * 16), (x + 22, y + 38 + k * 16)], fill='#3b1e1e', width=2)
            d.rectangle([x - 12, y + 10, x + 12, y + 20], fill='#3b1e1e'); d.rectangle([x - 12, y + 90, x + 12, y + 100], fill='#3b1e1e')
        glow = im.filter(ImageFilter.GaussianBlur(14)); im = Image.blend(im, glow, 0.35); d = ImageDraw.Draw(im)
        text, col, sh = 'LANTERN FESTIVAL  ·  SHIBA SPLASH', '#ffe3b0', '#3b1e1e'
    else:
        for _ in range(260):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice([2, 3, 3, 4, 5])
            d.ellipse([x - r, y - r, x + r, y + r], fill='#f4f6f8')
        # a little shiba snowman each end
        for cx in (150, W - 150):
            d.ellipse([cx - 60, 110, cx + 60, 230], fill='#f4f6f8', outline='#6b7785', width=5)
            d.ellipse([cx - 42, 40, cx + 42, 124], fill='#f4f6f8', outline='#6b7785', width=5)
            d.polygon([(cx - 40, 62), (cx - 30, 22), (cx - 12, 52)], fill='#e9a25a', outline='#6b4a2e')
            d.polygon([(cx + 40, 62), (cx + 30, 22), (cx + 12, 52)], fill='#e9a25a', outline='#6b4a2e')
            d.ellipse([cx - 18, 70, cx - 8, 80], fill='#2a2a2a'); d.ellipse([cx + 8, 70, cx + 18, 80], fill='#2a2a2a')
            d.ellipse([cx - 6, 88, cx + 6, 98], fill='#2a2a2a')
            d.rectangle([cx - 46, 118, cx + 46, 134], fill='#d9553f')
        text, col, sh = 'SNOW DAY  ·  SHIBA SPLASH', '#ffffff', '#4a5868'
    f = ImageFont.truetype(FONT, 96)
    tw = d.textlength(text, font=f)
    x0, y0 = (W - tw) / 2, (H - 110) / 2 + (40 if kind == 'lantern' else 10)
    for dx, dy in [(-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4), (0, 8)]: d.text((x0 + dx, y0 + dy), text, font=f, fill=sh)
    d.text((x0, y0), text, font=f, fill=col)
    im.save(path, optimize=True)

def make(skin, name, kind, stages, light_day, light_dusk, pal_fn, floor_tint=None, suffix=''):
    out = SK / skin; out.mkdir(parents=True, exist_ok=True)
    parent = json.loads((SK / 'shiba' / 'skin.json').read_text())
    banner(kind, out / 'banner_strip0_2048x256.png')
    man = {'id': skin, 'name': name, 'parent': 'shiba',
           'about': f'{name}: a SHIBA SPLASH seasonal stage skin (Phase 2). Visual only: lighting, palette, block tints, names and the banner strip. Murals, signs and strips 1-3 come from the shiba skin. Free for everyone.',
           'banner': {'file': 'banner_strip0_2048x256.png', 'w': 2048, 'h': 256}, 'stages': stages,
           'strips': {k: {**v, 'file': '../shiba/' + v['file']} for k, v in parent.get('strips', {}).items()}}
    (out / 'skin.json').write_text(json.dumps(man, indent=1))
    for st in stages:
        P = json.loads((SK / 'shiba' / st / 'stage-theme.json').read_text())
        T = {'stage': st, 'displayName': f"{P.get('displayName') or BASE_NAMES[st]} · {suffix}",
             'blurb': (P.get('blurb') or '') + (' Tonight: paper lanterns and festival lights.' if kind == 'lantern' else ' Today: fresh snow and cocoa weather.')}
        for k in ('murals', 'signs'):
            if k in P: T[k] = {i: ({**d, 'file': f'../../shiba/{st}/' + d['file']} if isinstance(d, dict) else f'../../shiba/{st}/' + d) for i, d in P[k].items()}
        if 'bannerFaces' in P: T['bannerFaces'] = P['bannerFaces']
        T['lighting'] = {'day': light_day, 'sunset': light_dusk}
        if 'paletteK' in P: T['paletteK'] = {**P['paletteK'], **pal_fn(P['paletteK'])}
        if 'surfaces' in P:
            T['surfaces'] = dict(P['surfaces'])
            if floor_tint:
                for sname in T['surfaces']:
                    if sname in FLOORS: T['surfaces'][sname] = {'tint': floor_tint}
        (out / st).mkdir(exist_ok=True)
        (out / st / 'stage-theme.json').write_text(json.dumps(T, indent=1))
    print('wrote', skin, stages)

make('shiba_lantern', 'Lantern Festival Night', 'lantern', ['tidewater', 'crossmarket', 'lockgate', 'terraces'],
     LANTERN_LIGHT, LANTERN_LIGHT, lantern_palette, suffix='Lantern Night')
make('shiba_snow', 'Snow Day', 'snow', ['crossmarket', 'harbour', 'halyard', 'kelpline'],
     SNOW_LIGHT, SNOW_DUSK, snow_palette, floor_tint='#9b9fa5', suffix='Snow Day')
