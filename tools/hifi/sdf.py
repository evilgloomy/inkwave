"""Signed-distance modelling kit for the hi-fi heroine meshes (kid space: metres, +Y up, +Z = facing, +X = her left).

Every organic part (head, cheek fluff, muzzle, limbs, clothes) is a smooth SDF built from a few primitives and polygonised
with marching cubes, so joins are seamless and silhouettes are clean; Blender then smooths, decimates, weights, paints and
exports it (build.py). Pure numpy: works in Blender's Python and the system one."""
import numpy as np
from skimage.measure import marching_cubes


def _v(a):
    return np.asarray(a, dtype=np.float64)


# ---------------------------------------------------------------- primitives (P: (..., 3) array of points)
def ellipsoid(P, c, r):
    q = (P - _v(c)) / _v(r)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / _v(r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sphere(P, c, r):
    return np.linalg.norm(P - _v(c), axis=-1) - r


def round_cone(P, a, b, ra, rb):
    """Capsule with linearly varying radius between points a (radius ra) and b (rb)."""
    a, b = _v(a), _v(b)
    ba = b - a
    L2 = ba @ ba
    t = np.clip(((P - a) @ ba) / L2, 0.0, 1.0)
    d = np.linalg.norm(P - (a + t[..., None] * ba), axis=-1)
    return d - (ra + (rb - ra) * t)


def chain(P, pts, radii, k=0.0):
    """Tube through pts with per-point radii (smooth-unioned round cones)."""
    d = None
    for i in range(len(pts) - 1):
        s = round_cone(P, pts[i], pts[i + 1], radii[i], radii[i + 1])
        d = s if d is None else (smin(d, s, k) if k > 0 else np.minimum(d, s))
    return d


def box(P, c, h, r=0.0):
    q = np.abs(P - _v(c)) - (_v(h) - r)
    return np.linalg.norm(np.maximum(q, 0.0), axis=-1) + np.minimum(np.max(q, axis=-1), 0.0) - r


def plane(P, n, d):
    n = _v(n) / np.linalg.norm(n)
    return P @ n - d


# ---------------------------------------------------------------- operators
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def shell(d, t):
    return np.abs(d) - t * 0.5


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- polygonise
def mesh(fn, lo, hi, step):
    """Marching cubes of fn(P) over the box lo..hi at `step` metres. Returns (verts (n,3), faces (m,3))."""
    lo, hi = _v(lo), _v(hi)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    xs = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    X, Y, Z = np.meshgrid(*xs, indexing='ij')
    P = np.stack([X, Y, Z], axis=-1)
    D = fn(P).astype(np.float32)
    # pad so every surface closes inside the grid
    D[0, :, :] = D[-1, :, :] = D[:, 0, :] = D[:, -1, :] = D[:, :, 0] = D[:, :, -1] = 1.0
    v, f, _, _ = marching_cubes(D, 0.0, spacing=(step, step, step))
    v += lo
    # skimage winds faces so normals point toward increasing D (outside here → inward); flip to outward
    return v, f[:, ::-1].copy()
