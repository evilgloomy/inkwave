"""Phase 2 outfits: in-game colourway / pattern variants of the 8 locked heroine assets.

Reads the locked <hero>_A.glb / _A_game.glb / _A_base.png / _A_mask.png READ-ONLY and writes NEW files only:
  assets/characters/<hero>/<hero>_X<n>_base.png   (the outfit's cel base map, same UV layout)
  assets/characters/<hero>/<hero>_X<n>_mask.png   (team-slot channel R re-assigned per the concept; G/B copied)
The meshes (and so the tri budget and the face) are the locked A meshes, untouched: an outfit is a new texture set on
the same skinned body, picked by heroOutfit (src/game/heroine-hifi.js OUTFIT_VARIANTS).
usage: python3 tools/expansion/outfits.py [hero ...]
"""
import sys, json, numpy as np
from pathlib import Path
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from outfit_uv import mesh_masks

ROOT = Path(__file__).resolve().parents[2]
CH = ROOT / 'assets' / 'characters'
SIZE = 2048

def hx(s): s = s.lstrip('#'); return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)

# outfit specs: mesh → colour | {c, mode, pat}; team: meshes whose texels become the runtime team slot
# (the concept's grey 'team' parts). Patterns: (kind, colour, period px, width px)
SPEC = json.loads((Path(__file__).parent / 'outfits_spec.json').read_text())

def pattern(kind, shape, period, width):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    p, w = period, width
    if kind == 'stripes_h': return ((yy % p) < w).astype(np.float32)
    if kind == 'stripes_v': return ((xx % p) < w).astype(np.float32)
    if kind == 'gingham':
        a = ((yy % p) < w).astype(np.float32); b = ((xx % p) < w).astype(np.float32)
        return np.clip(a * 0.55 + b * 0.55, 0, 1)
    if kind == 'plaid':
        a = ((yy % p) < w).astype(np.float32); b = ((xx % p) < w).astype(np.float32)
        a2 = (((yy + p // 2) % p) < max(2, w // 4)).astype(np.float32); b2 = (((xx + p // 2) % p) < max(2, w // 4)).astype(np.float32)
        return np.clip(a * 0.5 + b * 0.5 + (a2 + b2) * 0.8, 0, 1)
    if kind == 'quilt': return ((yy % p) < w).astype(np.float32)
    if kind == 'dots':
        cy, cx = (yy % p) - p / 2, ((xx + (yy // p % 2) * p // 2) % p) - p / 2
        return ((cx * cx + cy * cy) < w * w).astype(np.float32)
    if kind == 'sakura':   # five-petal blossoms on a staggered grid
        r = w; out = np.zeros(shape, np.float32)
        cy, cx = (yy % p) - p / 2, ((xx + (yy // p % 2) * p // 2) % p) - p / 2
        for k in range(5):
            ang = k * 2 * np.pi / 5 - np.pi / 2
            px, py = np.cos(ang) * r * 0.9, np.sin(ang) * r * 0.9
            out = np.maximum(out, (((cx - px) ** 2 + (cy - py) ** 2) < (r * 0.62) ** 2).astype(np.float32))
        return out
    if kind == 'moons':
        cy, cx = (yy % p) - p / 2, ((xx + (yy // p % 2) * p // 2) % p) - p / 2
        a = (cx * cx + cy * cy) < w * w; b = ((cx - w * 0.45) ** 2 + (cy - w * 0.3) ** 2) < (w * 0.85) ** 2
        return (a & ~b).astype(np.float32)
    raise ValueError(kind)

def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722

def build(hero, key, spec, masks, base, mask):
    out = base.astype(np.float32).copy(); omask = mask.copy()
    team0 = mask[..., 0] > 128
    own = {n: np.asarray(m) > 0 for n, m in masks.items()}
    anyown = np.zeros((SIZE, SIZE), bool)
    for v in own.values(): anyown |= v
    for name, ms in spec['meshes'].items():
        if name not in own: print('  ! no mesh', hero, name); continue
        if isinstance(ms, str): ms = {'c': ms}
        core = own[name]
        dil = np.asarray(Image.fromarray(core.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(7))) > 0
        sel = (core | (dil & ~anyown)) & ~team0
        if not sel.any(): continue
        px = out[sel]
        q = (px // 8).astype(np.int32); keyv = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
        vals, cnt = np.unique(keyv, return_counts=True)
        dk = vals[cnt.argmax()]; D = np.array([dk // 1024, (dk // 32) % 32, dk % 32], np.float32) * 8 + 4
        T = hx(ms['c'])
        mode = ms.get('mode', 'ratio')
        if mode == 'flat':
            k = np.clip(lum(px) / max(1.0, lum(D)), 0.45, 1.15)[:, None]
            new = np.clip(T * k, 0, 255)
        else:
            dist = np.abs(px - D).sum(1)
            near = dist < ms.get('tol', 90)
            ratio = np.clip(px / np.maximum(D, 8), 0.3, 1.25)
            new = px.copy(); new[near] = np.clip(ratio[near] * T, 0, 255)
            if ms.get('accent'): new[~near] = np.clip(lum(px[~near])[:, None] / 255 * hx(ms['accent']) * 1.1, 0, 255)
        if ms.get('pat'):
            kind, pc, per, w = ms['pat']
            P = pattern(kind, (SIZE, SIZE), per, w)[sel][:, None] * ms.get('patA', 1.0)
            shade = np.clip(lum(new) / max(1.0, lum(T)), 0.45, 1.15)[:, None]
            new = new * (1 - P) + np.clip(hx(pc) * shade, 0, 255) * P
        out[sel] = new
    for name in spec.get('team', []):
        if name in own:
            omask[..., 0][own[name]] = 255
    return out.astype(np.uint8), omask

def main(heroes):
    for hero in heroes:
        outs = SPEC.get(hero)
        if not outs: continue
        d = CH / hero
        base = np.asarray(Image.open(d / f'{hero}_A_base.png').convert('RGB'))
        mask = np.asarray(Image.open(d / f'{hero}_A_mask.png').convert('RGB')).copy()
        m1 = mesh_masks(d / f'{hero}_A.glb', SIZE); m2 = mesh_masks(d / f'{hero}_A_game.glb', SIZE)
        masks = {}
        for n, im in m1.items():
            g = m2.get(n + '_game')
            masks[n] = Image.fromarray(np.maximum(np.asarray(im), np.asarray(g))) if g is not None else im
        for key, spec in outs.items():
            b, m = build(hero, key, spec, masks, base, mask)
            Image.fromarray(b).save(d / f'{hero}_{key}_base.png', optimize=True)
            Image.fromarray(m).save(d / f'{hero}_{key}_mask.png', optimize=True)
            print('wrote', hero, key, spec['name'])

if __name__ == '__main__':
    main(sys.argv[1:] or [k for k in SPEC if not k.startswith('_')])
