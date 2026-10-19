"""Fast shape preview (no Blender): the body cage + garment pieces of a heroine module, flat-coloured per part,
rasterised orthographically (painter's order) in the toon renders' framing (900 px over 1.55 m, centre y 0.74), so
silhouette_toon / contour_metric / compose_v4 read it like a Blender toon render. Shapes only: no face, no shading.

usage: HERO=momo python3 tools/hifi/quickview.py <out dir> [--sub N]
--sub N: N smoothing passes on the cage (Catmull-Clark-like vertex averaging, closer to the subdivided hero surface)."""
import sys, os, importlib, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
HERO = os.environ.get('HERO', 'chloe')
import chloe as C, chloe_model as CM, chloe_clothes as CC  # noqa: E402
HM = importlib.import_module('heroines.' + HERO) if HERO != 'chloe' else None

VIEWS = dict(front=0, q34=-25, side=-80) if HERO in ('momo', 'honey') else dict(front=0, q34=25, side=80)
if HERO == 'honey': VIEWS['q34'] = 20       # her sheet's 3/4 turns the other way from the side view
if os.environ.get('Q34'): VIEWS['q34'] = float(os.environ['Q34'])      # angle sweeps
SIZE, ORTHO, CY = 900, 1.55, 0.74
FUR = getattr(HM, 'ORANGE', '#e9a64a') if HM else '#3a3530'
COL = dict(body=FUR, blouse='#f0e3cd', skirt='#46464a', sock='#f0e3cd', shoe='#3a393b', sole='#2a2a2a', strap='#3a393b',
           tank='#a2a6ab', hbow='#4a4a4e')
if HERO == 'honey':     # green bomber (cream sleeves read as green here), cream ruff, tartan skirt, brown loafers
    COL.update(cardigan='#3c5a41', blouse='#ffecbf', skirt='#7c3628', sock='#fdf0d4', shoe='#7a573a', sole='#f0dcba', hbow='#b9ada1', tank='#7a756c', cbtn='#bdb4aa')
if HERO == 'chloe':     # cream cardigan, white blouse / socks, pink skirt, blue straps / bows, black shoes
    COL.update(cardigan='#f1dfb7', cbtn='#c9a46a', blouse='#f4f4f0', bbtn='#e0e0e0', skirt='#ce6f79', sock='#f1f1ec',
               shoe='#1e1e20', sole='#2a2a2a', strap='#2f55c8', hbow='#2f55c8', tbow='#2f55c8', tank='#c9d4e6', whisk='#3a3530')


def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def smooth(V, F, n):
    """n passes of vertex averaging over face-centroid neighbourhoods (keeps the cage's topology)."""
    V = np.array(V, float)
    for _ in range(n):
        acc = np.zeros_like(V); cnt = np.zeros(len(V))
        for f in F:
            c = V[list(f)].mean(0)
            for i in f: acc[i] += c; cnt[i] += 1
        V = 0.5 * V + 0.5 * acc / np.maximum(cnt, 1)[:, None]
    return V


def items(sub=0):
    M = CM.build_body()
    V = smooth(M['v'], M['f'], sub) if sub else np.asarray(M['v'], float)
    out = [(V, M['f'], hexc(COL['body']))]
    pieces = HM.all_pieces() if HM else CC.all_pieces()
    for p in pieces:
        mat = p.get('mat') or p['name']
        key = next((k for k in COL if mat.startswith(k)), None)
        out.append((np.asarray(p['v'], float), p['f'], hexc(COL.get(key, '#888888'))))
    return out


def render(it, az, ss=2):
    a = np.radians(az); r = np.array([np.cos(a), 0, -np.sin(a)]); n = np.array([np.sin(a), 0, np.cos(a)])
    S = SIZE * ss; ppm = S / ORTHO
    polys = []
    for V, F, col in it:
        X = V @ r; Y = V[:, 1]; D = V @ n
        for f in F:
            f = list(f)
            polys.append((D[f].mean(), [(S / 2 + X[i] * ppm, S / 2 - (Y[i] - CY) * ppm) for i in f], col))
    polys.sort(key=lambda t: t[0])
    im = Image.new('RGB', (S, S), (232, 232, 232)); g = ImageDraw.Draw(im)
    for _, pts, col in polys: g.polygon(pts, fill=col)
    return im.resize((SIZE, SIZE), Image.LANCZOS)


if __name__ == '__main__':
    out = sys.argv[1]; sub = int(sys.argv[sys.argv.index('--sub') + 1]) if '--sub' in sys.argv else 0
    os.makedirs(out, exist_ok=True)
    it = items(sub)
    for v, az in VIEWS.items(): render(it, az).save(os.path.join(out, f'toon_{v}.png'))
    print('wrote', out)
