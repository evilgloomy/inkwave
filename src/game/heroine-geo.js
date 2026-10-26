// INKWAVE — heroine bodies: procedural, skinned to the shared kid rig (character-geo.js BONE_NAMES), painted for a flat
// 2D cel look. Everything one heroine wears is ONE skinned geometry (one toon draw) plus the subset that gets an
// inverted-hull outline (one line draw). Built per (hero, outfit, LOD tier), cached and shared by every kid.
//
// Vertex attributes (read by heroine-mats.js):
//   position, normal, skinIndex, skinWeight — as usual (bind pose = rig rest pose, identity bone orientations)
//   aBase  vec3  base paint colour (linear)
//   aMark  vec4  rgb = second paint colour, w = signed distance (m) to the paint border, > 0 = inside the mark.
//                The fragment shader cuts it crisp (no blurry vertex-colour borders), optionally with an ink line.
//   aTeam  vec3  x = base takes the team ink, y = mark takes the team ink, z = draw an ink line along the mark border
//   aEye   vec3  eye-local uv (−1…1) + kind (0 = not an eye, 1 = eye): iris, pupil, highlights are drawn per pixel
//
// Coordinates: kid space, metres, +Y up, +Z = the kid's front, +X = the kid's LEFT. Gameplay never reads any of this.
import * as THREE from 'three';
import { BONE_INDEX, REST, TAIL_N } from './character-geo.js';

const V3 = THREE.Vector3;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const TAU = Math.PI * 2;
const _c = new THREE.Color();
/** sRGB hex → linear rgb triple (the toon shader works in linear like the rest of three). */
export function lin(hex) { _c.set(hex); return [_c.r, _c.g, _c.b]; }
const TEAM = 'team';
// a paint record: { c: base hex | 'team', m: mark hex | 'team', d: signed distance, line: bool }
const P = (c, m = null, d = -1, line = false) => ({ c, m: m || c, d, line });

// ------------------------------------------------------------------------------------------------
// Mesh builder
// ------------------------------------------------------------------------------------------------
class MeshB {
  constructor(q) {
    this.q = q;            // detail multiplier (hero 1, game ~0.7, far ~0.4)
    this.pos = []; this.nrm = []; this.base = []; this.mark = []; this.team = []; this.eye = []; this.si = []; this.sw = [];
    this.idx = []; this.lineIdx = [];
    this.n = 0;
  }
  seg(n, min = 3) { return Math.max(min, Math.round(n * this.q)); }
  /** Add one piece: verts [{p, w:[[bone,w]…], paint, eye?}], tris (local indices), flags. Normals: smooth, welded. */
  piece(verts, tris, { outline = true, flip = false, normals = null } = {}) {
    const o = this.n, nv = verts.length;
    for (const v of verts) if (!Number.isFinite(v.p.x + v.p.y + v.p.z)) throw new Error('[heroine-geo] NaN vertex');
    // normals: area-weighted face normals, then averaged across coincident vertices (seams, poles)
    const N = normals || (() => {
      const acc = new Float32Array(nv * 3);
      const a = new V3(), b = new V3(), c = new V3(), e1 = new V3(), e2 = new V3();
      for (let i = 0; i < tris.length; i += 3) {
        const i0 = tris[i], i1 = tris[i + 1], i2 = tris[i + 2];
        a.copy(verts[i0].p); b.copy(verts[i1].p); c.copy(verts[i2].p);
        e1.subVectors(b, a); e2.subVectors(c, a); e1.cross(e2);
        for (const k of [i0, i1, i2]) { acc[k * 3] += e1.x; acc[k * 3 + 1] += e1.y; acc[k * 3 + 2] += e1.z; }
      }
      const key = new Map();
      for (let i = 0; i < nv; i++) {
        const p = verts[i].p, k = `${Math.round(p.x * 2e4)},${Math.round(p.y * 2e4)},${Math.round(p.z * 2e4)}`;
        let L = key.get(k); if (!L) key.set(k, (L = [])); L.push(i);
      }
      const out = new Float32Array(nv * 3);
      for (const L of key.values()) {
        let x = 0, y = 0, z = 0; for (const i of L) { x += acc[i * 3]; y += acc[i * 3 + 1]; z += acc[i * 3 + 2]; }
        const l = Math.hypot(x, y, z) || 1; for (const i of L) { out[i * 3] = x / l; out[i * 3 + 1] = y / l; out[i * 3 + 2] = z / l; }
      }
      return out;
    })();
    for (let i = 0; i < nv; i++) {
      const v = verts[i];
      this.pos.push(v.p.x, v.p.y, v.p.z);
      const s = flip ? -1 : 1;
      this.nrm.push(N[i * 3] * s, N[i * 3 + 1] * s, N[i * 3 + 2] * s);
      const pt = v.paint;
      const bt = pt.c === TEAM, mt = pt.m === TEAM;
      const bc = bt ? [1, 1, 1] : lin(pt.c), mc = mt ? [1, 1, 1] : lin(pt.m);
      this.base.push(bc[0], bc[1], bc[2]);
      this.mark.push(mc[0], mc[1], mc[2], clamp(pt.d, -0.2, 0.2));
      this.team.push(bt ? 1 : 0, mt ? 1 : 0, pt.line ? 1 : 0);
      const e = v.eye; this.eye.push(e ? e[0] : 0, e ? e[1] : 0, e ? 1 : 0);
      // top-4 skin weights, normalised
      const w = (v.w || [['hips', 1]]).filter((x) => x[1] > 1e-4).sort((p, q) => q[1] - p[1]).slice(0, 4);
      let sum = 0; for (const x of w) sum += x[1];
      for (let k = 0; k < 4; k++) {
        const x = w[k];
        if (x) {
          const bi = BONE_INDEX[x[0]];
          if (bi === undefined) throw new Error('[heroine-geo] unknown bone ' + x[0]);
          this.si.push(bi); this.sw.push(x[1] / sum);
        } else { this.si.push(0); this.sw.push(0); }
      }
    }
    for (let i = 0; i < tris.length; i += 3) {
      const a = tris[i] + o, b = flip ? tris[i + 2] + o : tris[i + 1] + o, c = flip ? tris[i + 1] + o : tris[i + 2] + o;
      this.idx.push(a, b, c); if (outline) this.lineIdx.push(a, b, c);
    }
    this.n += nv;
  }
  /** Grid piece: f(i/nu, j/nv) for i in 0..nu (wrapU → the last column repeats the first), j in 0..nv. */
  grid(nu, nv, f, opt = {}) {
    const verts = [], tris = [];
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) verts.push(f(opt.wrapU && i === nu ? 0 : i / nu, j / nv, i, j));
    const W = nu + 1;
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
      const a = j * W + i, b = a + 1, c = a + W, d = c + 1;
      tris.push(a, c, b, b, c, d);
    }
    this.piece(verts, tris, opt);
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    // shading normals: the head's are bent up + forward so a high sun lights the whole face (anime-style flat face
    // light, like the sheets); the ink-line hull keeps the true normals so its width stays even
    const sn = Float32Array.from(this.nrm);
    for (let i = 0; i < this.n; i++) {
      const y = this.pos[i * 3 + 1], k = sstep(0.985, 1.06, y) * 0.7;
      if (k <= 0) continue;
      const nx = sn[i * 3], ny = sn[i * 3 + 1] + k * 0.75, nz = sn[i * 3 + 2] + k * 0.3, l = Math.hypot(nx, ny, nz) || 1;
      sn[i * 3] = nx / l; sn[i * 3 + 1] = ny / l; sn[i * 3 + 2] = nz / l;
    }
    g.setAttribute('normal', new THREE.Float32BufferAttribute(sn, 3));
    g.setAttribute('aBase', new THREE.Float32BufferAttribute(this.base, 3));
    g.setAttribute('aMark', new THREE.Float32BufferAttribute(this.mark, 4));
    g.setAttribute('aTeam', new THREE.Float32BufferAttribute(this.team, 3));
    g.setAttribute('aEye', new THREE.Float32BufferAttribute(this.eye, 3));
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.si, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(this.sw, 4));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    const l = new THREE.BufferGeometry();
    l.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    for (const k of ['position', 'skinIndex', 'skinWeight']) l.setAttribute(k, g.getAttribute(k));
    l.setIndex(this.lineIdx); l.boundingSphere = g.boundingSphere;
    return { body: g, line: l, tris: this.idx.length / 3, lineTris: this.lineIdx.length / 3 };
  }
}

// ------------------------------------------------------------------------------------------------
// Skin weights
// ------------------------------------------------------------------------------------------------
const W1 = (b) => [[b, 1]];
const Wmix = (a, b, t) => (t <= 0 ? W1(a) : t >= 1 ? W1(b) : [[a, 1 - t], [b, t]]);
/** Blend along a bone chain: chain = [[bone, startPoint], …, [null, endPoint]]. Smooth across each joint (±bw). */
function chainW(p, chain, bw = 0.03) {
  let best = 0, bd = Infinity, bs = 0; const L = [0];
  for (let i = 0; i < chain.length - 1; i++) L.push(L[i] + chain[i][1].distanceTo(chain[i + 1][1]));
  const ab = new V3(), ap = new V3();
  for (let i = 0; i < chain.length - 1; i++) {
    const A = chain[i][1], B = chain[i + 1][1];
    ab.subVectors(B, A); ap.subVectors(p, A);
    const len2 = ab.lengthSq() || 1e-9, t = clamp(ap.dot(ab) / len2, 0, 1);
    const d = ap.addScaledVector(ab, -t).length();
    if (d < bd - 1e-9) { bd = d; best = i; bs = L[i] + t * Math.sqrt(len2); }
  }
  const out = new Map(); const add = (b, w) => { if (b) out.set(b, (out.get(b) || 0) + w); };
  // blend with the neighbour across the nearest joint
  let w0 = 1;
  if (best > 0 && bs - L[best] < bw) { const t = 0.5 + 0.5 * (bs - L[best]) / bw; add(chain[best - 1][0], 1 - sstep(0, 1, t)); w0 = sstep(0, 1, t); }
  if (best < chain.length - 2 && L[best + 1] - bs < bw && chain[best + 1][0]) { const t = 0.5 + 0.5 * (L[best + 1] - bs) / bw; const k = sstep(0, 1, t); add(chain[best + 1][0], w0 * (1 - k)); w0 *= k; }
  add(chain[best][0], w0);
  return [...out.entries()];
}
// _RH: a heroine's own rest (heroRest) while her builder runs, so a per-hero arm rest moves the procedural arms too
let _RH = null;
const R = (n) => (_RH?.[n] ?? REST[n]).clone();

// ------------------------------------------------------------------------------------------------
// Primitives
// ------------------------------------------------------------------------------------------------
/** Closed blob around c in the basis (ax, ay, az) (radii folded into the axes); shape(d) scales the radius per direction.
 *  paint(p, d, u, v) / w(p, d) per vertex. u = azimuth 0…1 (0 = +az side), v = 0 (top, +ay) … 1 (bottom). */
function blob(B, { c, ax, ay, az, shape = null, nu = 24, nv = 16, paint, w, eye = null, outline = true, surf = null }) {
  const NU = B.seg(nu, 6), NV = B.seg(nv, 4);
  const d = new V3();
  B.grid(NU, NV, (u, v) => {
    const th = u * TAU, ph = v * Math.PI;
    d.set(Math.sin(ph) * Math.sin(th), Math.cos(ph), Math.sin(ph) * Math.cos(th));
    const p = surf ? surf(d.clone()) : (() => { const s = shape ? shape(d) : 1; return c.clone().addScaledVector(ax, d.x * s).addScaledVector(ay, d.y * s).addScaledVector(az, d.z * s); })();
    return { p, paint: paint(p, d.clone(), u, v), w: typeof w === 'function' ? w(p, d) : w, eye: eye ? eye(p, d) : null };
  }, { wrapU: true, outline });
}

/** Swept tube through pts (Catmull-Rom resampled), radii r[i] = number | [rSide, rUp]; caps = round ends.
 *  up = reference vector for the elliptic section; paint(p, s, a) with s = 0…1 along, a = angle; w(p, s). */
function tube(B, { pts, r, nu = 12, ns = 16, up = new V3(0, 0, 1), caps = [true, true], paint, w, outline = true, capK = 1 }) {
  const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
  const NS = B.seg(ns, 2), NU = B.seg(nu, 4);
  if (r.length === 1) r = [r[0], r[0]];
  const rad = (s) => {
    const x = s * (r.length - 1), i = Math.min(r.length - 2, Math.floor(x)), t = x - i;
    const a = r[i], b = r[i + 1];
    const A = Array.isArray(a) ? a : [a, a], Bb = Array.isArray(b) ? b : [b, b];
    return [lerp(A[0], Bb[0], t), lerp(A[1], Bb[1], t)];
  };
  // rings along the curve with parallel-transported frames; extra rings for the caps
  const rings = [];
  const C0 = caps[0] ? B.seg(4, 2) : 0, C1 = caps[1] ? B.seg(4, 2) : 0;
  let T = curve.getTangentAt(0).normalize();
  let N = up.clone().addScaledVector(T, -up.dot(T)); if (N.lengthSq() < 1e-6) N.set(1, 0, 0).addScaledVector(T, -T.x); N.normalize();
  const frames = [];
  for (let k = 0; k <= NS; k++) {
    const s = k / NS, Tk = curve.getTangentAt(s).normalize();
    const q = new THREE.Quaternion().setFromUnitVectors(T, Tk); N.applyQuaternion(q).addScaledVector(Tk, -N.dot(Tk)).normalize(); T = Tk;
    frames.push({ s, p: curve.getPointAt(s), T: Tk.clone(), N: N.clone(), Bn: new V3().crossVectors(Tk, N).normalize() });
  }
  for (let k = C0; k >= 1; k--) { const f = frames[0], a = (k / C0) * Math.PI / 2; rings.push({ ...f, p: f.p.clone().addScaledVector(f.T, -Math.sin(a) * rad(0)[0] * capK), k: Math.cos(a), s: 0 }); }
  for (const f of frames) rings.push({ ...f, k: 1 });
  for (let k = 1; k <= C1; k++) { const f = frames[frames.length - 1], a = (k / C1) * Math.PI / 2; rings.push({ ...f, p: f.p.clone().addScaledVector(f.T, Math.sin(a) * rad(1)[0] * capK), k: Math.cos(a), s: 1 }); }
  B.grid(NU, rings.length - 1, (u, v, i, j) => {
    const g = rings[j], a = u * TAU, rr = rad(g.s), kk = Math.max(g.k, 1e-3) * (g.k < 0.02 ? 0 : 1);
    const p = g.p.clone().addScaledVector(g.Bn, Math.cos(a) * rr[0] * kk).addScaledVector(g.N, Math.sin(a) * rr[1] * kk);
    return { p, paint: paint(p, g.s, a, g), w: typeof w === 'function' ? w(p, g.s) : w };
  }, { wrapU: true, outline });
}

/** Lathe about a vertical axis through (cx, cz): prof = [[y, r], …] top → bottom; elliptic (sx, sz); rmod(θ, y, t) radius
 *  factor (pleats, flare). θ = 0 at the front (+Z), +θ toward +X. paint(p, θ, y, t); w(p, θ, t). */
function lathe(B, { cx = 0, cz = 0, prof, sx = 1, sz = 1, nu = 28, rmod = null, paint, w, outline = true, sub = 1 }) {
  const NU = B.seg(nu, 8);
  const pr = []; // resample the profile (linear) for smooth silhouettes
  for (let i = 0; i < prof.length - 1; i++) for (let k = 0; k < sub; k++) { const t = k / sub; pr.push([lerp(prof[i][0], prof[i + 1][0], t), lerp(prof[i][1], prof[i + 1][1], t)]); }
  pr.push(prof[prof.length - 1]);
  B.grid(NU, pr.length - 1, (u, v, i, j) => {
    const th = u * TAU, [y, r0] = pr[j], t = j / (pr.length - 1);
    const r = r0 * (rmod ? rmod(th, y, t) : 1);
    const p = new V3(cx + Math.sin(th) * r * sx, y, cz + Math.cos(th) * r * sz);
    return { p, paint: paint(p, th, y, t), w: typeof w === 'function' ? w(p, th, t) : w };
  }, { wrapU: true, outline });
}

/** Loft for ears / bow loops: a section ellipse (half-width wid(s), half-thickness thk(s)) swept from root to tip along
 *  frame (side, fwd, axis). paint(p, s, a, lateral01). */
function loft(B, { root, axis, side, fwd, len, wid, thk, bend = null, nu = 12, ns = 8, paint, w, outline = true }) {
  const NS = B.seg(ns, 3), NU = B.seg(nu, 6);
  const rings = NS + 1;
  B.grid(NU, rings, (u, v, i, j) => {
    const s = Math.min(1, j / NS), a = u * TAU;
    const tip = j > NS - 1 && j === rings ? 1 : 0;
    const c = root.clone().addScaledVector(axis, len * s);
    if (bend) c.addScaledVector(fwd, bend(s));
    const k = j === rings ? 0 : 1;
    const ww = wid(s) * k, tt = thk(s) * k;
    const p = c.addScaledVector(side, Math.cos(a) * ww).addScaledVector(fwd, Math.sin(a) * tt);
    return { p, paint: paint(p, s, a, Math.cos(a)), w: typeof w === 'function' ? w(p, s) : w, tip };
  }, { wrapU: true, outline });
}

// ------------------------------------------------------------------------------------------------
// Head: an analytic surface (so decals, eyes and ears sit exactly on it)
// ------------------------------------------------------------------------------------------------
/** Direction from head azimuth / elevation (az 0 = front, + toward the kid's left; el + up). */
const dirAE = (az, el) => new V3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
const angDist = (a, b) => Math.acos(clamp(a.dot(b), -1, 1));
const FACE_DIR = new V3(0, -0.12, 1).normalize();
function makeHead(H) {
  const c = H.c;
  const surf = (d0) => {
    const d = d0.clone().normalize();
    const ry = d.y < 0 && H.ryLo ? lerp(H.ry, H.ryLo, sstep(0, -0.6, d.z < 0 ? d.y : d.y * 0.4)) : H.ry;
    let r = 1 / Math.sqrt((d.x / H.rx) ** 2 + (d.y / ry) ** 2 + (d.z / H.rz) ** 2);
    // fluffy cheeks: the lower sides bulge out (a cel cat / dog head reads wider at the cheeks than at the crown)
    if (H.cheek) r *= 1 + H.cheek * sstep(0.25, -0.45, d.y) * sstep(0.1, 0.8, Math.abs(d.x)) * sstep(-0.6, 0.2, d.z);
    // flat-ish crown
    if (H.crown) r *= 1 - H.crown * sstep(0.7, 1, d.y);
    // muzzle / snout bump
    if (H.muzzle) {
      const M = H.muzzle, md = dirAE(0, M.el), a = angDist(d, md);
      r += M.len * Math.exp(-((a / M.w) ** 2)) * (d.y < Math.sin(M.el) ? 1 : 1 - M.top * sstep(0, 0.25, d.y - Math.sin(M.el)));
    }
    if (H.fluff) {
      const F = H.fluff, az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));
      const face = sstep(F.face || 0.75, (F.face || 0.75) + 0.35, angDist(d, F.fc || FACE_DIR));
      const bump = Math.abs(Math.sin(az * F.n)) * Math.abs(Math.cos(el * F.n * 0.9)) ;
      r += face * (F.base + F.amp * Math.sqrt(bump));
    }
    return c.clone().addScaledVector(d, r);
  };
  const tmp1 = new V3(), tmp2 = new V3();
  const normal = (d0) => {
    const d = d0.clone().normalize();
    const t1 = tmp1.set(0, 1, 0).cross(d); if (t1.lengthSq() < 1e-6) t1.set(1, 0, 0); t1.normalize();
    const t2 = tmp2.crossVectors(d, t1).normalize();
    const e = 0.004;
    const a = surf(d.clone().addScaledVector(t1, e)), b = surf(d.clone().addScaledVector(t1, -e));
    const cc = surf(d.clone().addScaledVector(t2, e)), dd = surf(d.clone().addScaledVector(t2, -e));
    return new V3().crossVectors(cc.sub(dd), a.sub(b)).normalize().multiplyScalar(-1).negate().multiplyScalar(1);
  };
  // orient: the normal must point away from the centre
  const nrm = (d) => { const n = normal(d); if (n.dot(d) < 0) n.negate(); return n; };
  /** Point on the surface at tangent offset (x, y) (metres) from the surface point of direction d0, lifted by off. */
  const frame = (d0) => {
    const n = nrm(d0);
    const t1 = new V3(0, 1, 0).cross(n); if (t1.lengthSq() < 1e-6) t1.set(1, 0, 0); t1.normalize(); // → +X (kid's left)
    const t2 = new V3().crossVectors(n, t1).normalize();                                          // → up
    return { o: surf(d0), n, t1, t2 };
  };
  const onSurf = (F, x, y, off) => {
    const q = F.o.clone().addScaledVector(F.t1, x).addScaledVector(F.t2, y).sub(c);
    const d = q.normalize();
    return surf(d).addScaledVector(nrm(d), off);
  };
  return { H, c, surf, nrm, frame, onSurf };
}
/** A decal on the head: a star-shaped outline (fn(a) → [x, y] tangent metres, a = 0…2π) lifted by off, K rings. */
function headDecal(B, HD, { at, outline: shape, off = 0.0025, K = 3, nu = 14, paint, w = W1('head'), eye = null, outlineHull = false }) {
  const F = HD.frame(at);
  const NU = B.seg(nu, 8), KK = B.seg(K, 2);
  B.grid(NU, KK, (u, v) => {
    const a = u * TAU, [x, y] = shape(a), t = v;
    const p = HD.onSurf(F, x * t, y * t, off);
    return { p, paint: paint(p, x * t, y * t, t), w: typeof w === 'function' ? w(p) : w, eye: eye ? eye(x * t, y * t, t) : null };
  }, { wrapU: true, outline: outlineHull, normals: null });
}
/** A stroke (line) decal on the head: polyline pts [[x,y]…] in the tangent frame of `at`, width wd. */
function headStroke(B, HD, { at, pts, wd = 0.004, off = 0.003, col = '#14100c', w = W1('head'), ns = 10 }) {
  const F = HD.frame(at);
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, y]) => new V3(x, y, 0)));
  const NS = B.seg(ns, 3);
  const verts = [], tris = [];
  for (let k = 0; k <= NS; k++) {
    const s = k / NS, p = curve.getPointAt(s), t = curve.getTangentAt(s);
    const nx = -t.y, ny = t.x, taper = 0.55 + 0.45 * Math.sin(Math.PI * s);
    for (const side of [-1, 1]) {
      const q = HD.onSurf(F, p.x + nx * side * wd * 0.5 * taper, p.y + ny * side * wd * 0.5 * taper, off);
      verts.push({ p: q, paint: P(col), w });
    }
  }
  for (let k = 0; k < NS; k++) { const a = k * 2; tris.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  const n = F.n; const normals = new Float32Array(verts.length * 3); for (let i = 0; i < verts.length; i++) normals.set([n.x, n.y, n.z], i * 3);
  B.piece(verts, tris, { outline: false, normals });
}

// ------------------------------------------------------------------------------------------------
// Shared body parts
// ------------------------------------------------------------------------------------------------
const TORSO_CHAIN = () => [['hips', new V3(0, 0.6, 0)], ['spine', R('spine')], ['chest', R('chest')], ['neck', R('neck')], ['head', R('head')], [null, new V3(0, 1.2, 0)]];
/** Torso: one lathe from the waist to the neck. fit = { prof, paint(p, θ, y) }. Shoulders follow the clavicles. */
function torso(B, { prof, paint, sz = 0.74, cz = -0.012, nu = 30 }) {
  const ch = TORSO_CHAIN();
  lathe(B, {
    cx: 0, cz, prof, sx: 1, sz, nu, sub: 2, paint,
    w: (p) => {
      const base = chainW(p, ch, 0.05);
      const sh = sstep(0.05, 0.11, Math.abs(p.x)) * sstep(0.86, 0.93, p.y);
      if (sh <= 0) return base;
      const clav = p.x > 0 ? 'clavL' : 'clavR';
      return [...base.map(([b, w]) => [b, w * (1 - sh * 0.7)]), [clav, sh * 0.7]];
    },
  });
}
/** Arm (one side): shoulder → elbow → wrist tube + mitten paw. sleeve paint fn(p, s). */
function arm(B, sd, { r = [0.036, 0.031, 0.028, 0.026], paint, paw, pawR = [0.031, 0.04, 0.036] }) {
  const sx = sd === 'L' ? 1 : -1;
  const sh = new V3(0.122 * sx, 0.935, -0.014), el = R('fArm' + sd), wr = R('hand' + sd).add(new V3(0, 0.012, 0));
  const ch = [['clav' + sd, new V3(0.06 * sx, 0.95, -0.012)], ['uArm' + sd, R('uArm' + sd)], ['fArm' + sd, el], ['hand' + sd, R('hand' + sd)], [null, R('hand' + sd).add(new V3(0, -0.05, 0))]];
  tube(B, {
    pts: [sh, R('uArm' + sd).add(new V3(0.004 * sx, -0.04, 0)), el.clone(), wr], r, nu: 12, ns: 14, up: new V3(0, 0, 1),
    paint: (p, s) => paint(p, s), w: (p) => chainW(p, ch, 0.035),
  });
  // paw (mitten around the power-grip fist; the weapon handle runs through it)
  const H = R('hand' + sd);
  blob(B, {
    c: H.clone().add(new V3(-0.012 * sx, -0.038, 0.004)), ax: new V3(pawR[0], 0, 0), ay: new V3(0, pawR[1], 0), az: new V3(0, 0, pawR[2]), nu: 14, nv: 10,
    paint: () => paw, w: W1('hand' + sd),
  });
  // thumb nub
  blob(B, {
    c: H.clone().add(new V3(-0.022 * sx, -0.03, 0.03)), ax: new V3(0.012, 0, 0), ay: new V3(0, 0.016, 0), az: new V3(0, 0, 0.012), nu: 8, nv: 6,
    paint: () => paw, w: [['hand' + sd, 0.5], [`hand${sd}_thumb1`, 0.5]], outline: false,
  });
}
/** Leg (one side): hip → knee → ankle tube (paint by height) + a shoe. */
function leg(B, sd, { r = [0.056, 0.046, 0.039, 0.032], paint, shoe }) {
  const sx = sd === 'L' ? 1 : -1;
  const top = new V3(0.068 * sx, 0.655, 0.0), kn = R('shin' + sd), an = R('foot' + sd).add(new V3(0, 0.0, 0));
  const ch = [['hips', new V3(0.07 * sx, 0.74, 0)], ['thigh' + sd, R('thigh' + sd)], ['shin' + sd, kn], ['foot' + sd, an], [null, an.clone().add(new V3(0, -0.05, 0.02))]];
  tube(B, {
    pts: [top, R('thigh' + sd).add(new V3(0, -0.12, 0.004)), kn.clone(), an.clone().add(new V3(0, 0.01, 0))], r, nu: 12, ns: 16, up: new V3(0, 0, 1), caps: [true, true],
    paint: (p, s) => paint(p, s), w: (p) => chainW(p, ch, 0.04),
  });
  shoe(B, sd);
}
/** Shoe: rounded slipper box from heel to toe; style = { upper, sole, strap?, laces?, toecap? }. */
function shoe(B, sd, st) {
  const sx = sd === 'L' ? 1 : -1, F = R('foot' + sd);
  const c = new V3(F.x, 0.042, 0.032);
  const hl = st.h || 0.044;
  blob(B, {
    c, ax: new V3(0.043 * (st.wid || 1), 0, 0), ay: new V3(0, hl, 0), az: new V3(0, 0, 0.09 * (st.len || 1)), nu: 20, nv: 12,
    shape: (d) => {
      // boxy toe, flat sole, low heel counter
      let s = 1 + 0.12 * Math.max(0, d.z) * (1 - Math.abs(d.y));
      if (d.y < -0.2) s *= 1 - 0.25 * (d.y + 0.2) * (d.y + 0.2) * 0; // keep round
      return s;
    },
    surf: null,
    paint: (p, d) => {
      const y = p.y;
      // sole band
      const sole = 0.016 + (st.soleH || 0) - y;
      if (sole > -0.002 || y < 0.004) return P(st.upper, st.sole, sole, true);
      if (st.strap) { const zz = p.z - (F.z + 0.045); const band = 0.012 - Math.abs(zz); if (band > -0.003 && d.y > 0.2) return P(st.upper, st.strap, band, true); }
      if (st.toecap) { const tz = p.z - (F.z + 0.105); if (tz > -0.004) return P(st.upper, st.toecap, tz, true); }
      if (st.laces) { const zz = p.z - (F.z + 0.06), band = Math.min(0.03 - Math.abs(zz), 0.016 - Math.abs(p.x - F.x)); if (d.y > 0.35) return P(st.upper, st.laces, band, true); }
      if (st.opening && d.y > 0.55 && p.z < F.z + 0.03) return P(st.upper, st.opening, (d.y - 0.75) * 0.1, true);
      return P(st.upper);
    },
    w: (p) => { const t = sstep(F.z + 0.04, F.z + 0.08, p.z); return Wmix('foot' + sd, 'toe' + sd, t); },
  });
  // flatten the sole onto the ground: done by the blob's shape — the bottom is at c.y − hl ≈ 0
}

/** Tail: a tube along the tail bone chain + optional tip paint. pts: rest shape (first TAIL_N points = bones). */
function tailTube(B, { pts, r, paint, nu = 10, ns = 22 }) {
  const ch = []; for (let i = 0; i < TAIL_N; i++) ch.push(['tail' + i, pts[i]]); ch.push([null, pts[pts.length - 1]]);
  tube(B, { pts, r, nu, ns, up: new V3(1, 0, 0), paint: (p, s, a) => paint(p, s, a), w: (p) => chainW(p, ch, 0.03) });
}

/** Capsule backpack: shell caps / rails on the tank bone (the glass + team ink fill are character.js' rigid props). */
function tank(B, { body = '#b9bec6', trim = '#7d838c', straps = '#3a3a40', strapTeam = false, capTeam = false, noStraps = false }) {
  const T = R('tank'), tilt = -0.1;
  const q = new THREE.Quaternion().setFromAxisAngle(new V3(1, 0, 0), tilt);
  const X = (x, y, z) => new V3(x, y, z).applyQuaternion(q).add(T);
  const capC = capTeam ? TEAM : body;
  // caps: short rounded cylinders above / below the glass (glass: r 0.068, half-height 0.098)
  for (const s of [1, -1]) {
    const prof = s > 0 ? [[0.096, 0.074], [0.112, 0.075], [0.124, 0.066], [0.13, 0.04], [0.131, 0.0]] : [[-0.096, 0.074], [-0.112, 0.075], [-0.122, 0.064], [-0.126, 0.0]];
    const verts = []; const NU = B.seg(20, 8);
    B.grid(NU, prof.length - 1, (u, v, i, j) => {
      const th = u * TAU, [y, r] = prof[j];
      const p = X(Math.sin(th) * r, y, Math.cos(th) * r);
      const band = 0.004 - Math.abs(Math.abs(y) - 0.104);
      return { p, paint: P(capC, trim, band, true), w: W1('tank') };
    }, { wrapU: true, flip: s < 0 });
    void verts;
  }
  // nozzle + valve on top
  tube(B, { pts: [X(0, 0.125, 0), X(0, 0.145, 0), X(0, 0.155, 0.004)], r: [0.018, 0.018, 0.016], nu: 10, ns: 3, paint: () => P(trim), w: W1('tank') });
  // two side rails
  for (const s of [1, -1]) tube(B, { pts: [X(0.074 * s, -0.1, -0.02), X(0.078 * s, 0, -0.022), X(0.074 * s, 0.1, -0.02)], r: [0.008, 0.008, 0.008], nu: 6, ns: 4, paint: () => P(capC), w: W1('tank') });
  // back plate (against the back)
  blob(B, { c: X(0, 0, 0.066), ax: new V3(0.058, 0, 0), ay: new V3(0, 0.1, 0).applyQuaternion(q), az: new V3(0, 0, 0.012).applyQuaternion(q), nu: 12, nv: 8, paint: () => P(capC), w: W1('tank') });
  // shoulder straps: over the shoulder, down the front, under the arm back to the tank (hi-fi meshes model their own)
  for (const s of noStraps ? [] : [1, -1]) {
    const pts = [X(0.05 * s, 0.09, 0.05), new V3(0.075 * s, 0.985, -0.06), new V3(0.083 * s, 0.975, 0.03), new V3(0.09 * s, 0.9, 0.088), new V3(0.1 * s, 0.8, 0.084),
      new V3(0.118 * s, 0.77, 0.02), new V3(0.112 * s, 0.77, -0.06), X(0.06 * s, -0.09, 0.05)];
    tube(B, { pts, r: [[0.014, 0.004]], nu: 6, ns: 18, up: new V3(0, 1, 0), caps: [false, false], paint: () => P(strapTeam ? TEAM : straps),
      w: (p) => (p.z < -0.07 ? [['tank', 0.5], ['chest', 0.5]] : p.y > 0.86 ? [['chest', 0.7], [s > 0 ? 'clavL' : 'clavR', 0.3]] : [['chest', 0.6], ['spine', 0.4]]) });
  }
}

// ------------------------------------------------------------------------------------------------
// Face kit
// ------------------------------------------------------------------------------------------------
/** Two eyes on the head (skinned to eyeL / eyeR: their Y scale is the blink). Drawn per pixel by the toon shader. */
function eyes(B, HD, { az = 0.4, el = 0.12, rx = 0.042, ry = 0.046, tilt = 0 }) {
  rx *= EYE_K; ry *= EYE_K;   // the sheets draw big eyes: one global scale over the per-heroine specs
  for (const sd of ['L', 'R']) {
    const s = sd === 'L' ? 1 : -1;
    headDecal(B, HD, {
      at: dirAE(az * s, el), off: 0.0032, K: 4, nu: 22,
      outline: (a) => [Math.cos(a) * rx, Math.sin(a) * ry],
      paint: () => P('#1a1410'), w: [['eye' + sd, 1]],
      eye: (x, y) => [x / rx, y / ry],
    });
    void tilt;
  }
}
/** Soft blush ovals. */
function blush(B, HD, { az = 0.62, el = -0.12, rx = 0.03, ry = 0.018, col = '#f19aa5' }) {
  for (const s of [1, -1]) headDecal(B, HD, { at: dirAE(az * s, el), off: 0.0024, K: 2, nu: 14, outline: (a) => [Math.cos(a) * rx, Math.sin(a) * ry], paint: () => P(col) });
}
/** Ear: a rounded triangle (cat) / thick wedge (dog) on the ear bone; inner = inner-ear paint (hex | 'team'). */
function ear(B, HD, sd, E) {
  const s = sd === 'L' ? 1 : -1;
  const d = dirAE(E.az * s, E.el), root = HD.surf(d).addScaledVector(HD.nrm(d), -E.sink);
  const axis = new V3(E.tipX * s, E.tipY, E.tipZ).normalize();
  const fwd0 = new V3(Math.sin(E.yaw * s), 0, Math.cos(E.yaw * s));
  const side = new V3().crossVectors(axis, fwd0).normalize().multiplyScalar(-s); // toward the outside... sign fixed below
  if (side.x * s < 0) side.negate();
  const fwd = new V3().crossVectors(side, axis).normalize(); if (fwd.z < 0) fwd.negate();
  loft(B, {
    root, axis, side, fwd, len: E.len, nu: 14, ns: 9,
    wid: (t) => E.w * Math.pow(1 - t, E.pw || 0.85) * (1 - 0.15 * t) + 0.003,
    thk: (t) => E.t * (1 - 0.7 * t) + 0.002,
    bend: (t) => (E.cup || 0) * t * t,
    paint: (p, t, a, lat) => {
      // front face inside a smaller triangle = inner ear
      const front = Math.sin(a);
      const inW = E.w * Math.pow(1 - t, E.pw || 0.85) * (E.inW || 0.62);
      const d = Math.min(front - 0.25, (inW - Math.abs(lat) * E.w * Math.pow(1 - t, E.pw || 0.85)) * 3, 0.86 - t, t - 0.08) * 0.02;
      return P(E['fur' + sd] || E.fur, E.inner, d, false);
    },
    w: (p, t) => Wmix('head', 'ear' + sd, sstep(0.0, 0.25, t)),
  });
}
/** Ear root positions (bone rest) for a heroine's ear spec. */
function earRoot(HD, E, sd) { const s = sd === 'L' ? 1 : -1; const d = dirAE(E.az * s, E.el); return HD.surf(d).addScaledVector(HD.nrm(d), -E.sink); }

/** A ribbon bow: two loops + knot (+ tails). at = centre, nrm = facing, upv = up; size scale. */
function bow(B, { at, nrm, upv = new V3(0, 1, 0), size = 1, col = TEAM, knot = null, w = W1('head'), tails = true, roll = 0 }) {
  const n = nrm.clone().normalize();
  let side = new V3().crossVectors(upv, n).normalize(); const up = new V3().crossVectors(n, side).normalize();
  if (roll) { const q = new THREE.Quaternion().setFromAxisAngle(n, roll); side.applyQuaternion(q); up.applyQuaternion(q); }
  const k = size;
  for (const s of [1, -1]) {
    const c = at.clone().addScaledVector(side, s * 0.03 * k).addScaledVector(up, 0.004 * k);
    blob(B, { c, ax: side.clone().multiplyScalar(0.03 * k), ay: up.clone().multiplyScalar(0.022 * k), az: n.clone().multiplyScalar(0.011 * k), nu: 14, nv: 8,
      shape: (d) => 1 - 0.35 * Math.max(0, -d.x * s) * (1 - Math.abs(d.y)), // pinched toward the knot
      paint: (p, d) => P(col, '#1a1410', -0.01), w });
    if (tails) {
      const t0 = at.clone().addScaledVector(side, s * 0.006 * k).addScaledVector(n, 0.002);
      tube(B, { pts: [t0, t0.clone().addScaledVector(side, s * 0.014 * k).addScaledVector(up, -0.025 * k), t0.clone().addScaledVector(side, s * 0.022 * k).addScaledVector(up, -0.045 * k)],
        r: [[0.009 * k, 0.003 * k], [0.008 * k, 0.003 * k]], nu: 6, ns: 4, up: n, paint: () => P(col), w });
    }
  }
  blob(B, { c: at.clone().addScaledVector(n, 0.004 * k), ax: side.clone().multiplyScalar(0.011 * k), ay: up.clone().multiplyScalar(0.013 * k), az: n.clone().multiplyScalar(0.009 * k), nu: 10, nv: 6, paint: () => P(knot || col), w });
}

// ------------------------------------------------------------------------------------------------
// Garment helpers
// ------------------------------------------------------------------------------------------------
/** Skirt lathe from the waist down: pleats = count (0 = soft folds), flare; trim band (hex | team) near the hem. */
function skirt(B, { top = 0.715, hem = 0.47, rTop = 0.112, rHem = 0.19, pleats = 16, pleatK = 0.07, col, trim = null, trimY = 0.018, trimW = 0.006, sz = 0.84, cz = -0.01, line = false, belt = null }) {
  const n = 8;
  const prof = []; for (let i = 0; i <= n; i++) { const t = i / n; prof.push([lerp(top, hem, t), lerp(rTop, rHem, Math.pow(t, 0.75))]); }
  lathe(B, {
    cz, prof, sx: 1, sz, nu: pleats ? pleats * 4 : 40, sub: 2,
    rmod: (th, y, t) => {
      if (!pleats) return 1 + 0.035 * t * Math.sin(th * 9) * Math.sin(th * 9);
      const x = (th / TAU) * pleats, f = x - Math.floor(x);
      return 1 + pleatK * Math.pow(t, 0.8) * (f < 0.5 ? f * 2 : 2 - f * 2) - pleatK * 0.5 * Math.pow(t, 0.8);
    },
    paint: (p, th, y) => {
      if (belt && y > top - belt.h) return P(belt.col, belt.col2 || belt.col, -1);
      if (trim) { const d = trimW - Math.abs(y - (hem + trimY)); return P(col, trim, d, line); }
      return P(col);
    },
    w: (p, th, t) => {
      const k = sstep(0.0, 1.0, t);
      const front = Math.cos(th);
      const hem = front > 0 ? 'hemF' : 'hemB';
      const sideK = Math.abs(Math.sin(th));
      const thigh = p.x > 0 ? 'thighL' : 'thighR';
      return [['hips', 1 - 0.55 * k], [hem, 0.4 * k * Math.abs(front)], [thigh, 0.4 * k * sideK * 0.6], ['spine', 0.0001]];
    },
  });
}
/** Pelvis filler inside the skirt (seen from low cameras). */
function pelvis(B, col) {
  blob(B, { c: new V3(0, 0.655, -0.008), ax: new V3(0.108, 0, 0), ay: new V3(0, 0.075, 0), az: new V3(0, 0, 0.082), nu: 16, nv: 10, paint: () => P(col), w: (p) => chainW(p, [['hips', new V3(0, 0.55, 0)], ['spine', R('spine')], [null, new V3(0, 0.8, 0)]], 0.04), outline: false });
}
/** Round flat collar flaps (Peter Pan) at the neckline front. */
function collar(B, { col = '#fbf8f1', y = 0.975, r = 0.035, spread = 0.032, z = 0.062, sharp = false }) {
  for (const s of [1, -1]) {
    const c = new V3(spread * s, y, z);
    blob(B, { c, ax: new V3(r, 0, 0), ay: new V3(0, r * 0.62, -r * 0.2), az: new V3(0, 0.003, 0.009), nu: 14, nv: 6,
      shape: sharp ? (d) => 1 + 0.25 * Math.max(0, -d.y) * Math.max(0, d.x * s) : null, paint: () => P(col), w: [['chest', 0.6], ['neck', 0.4]] });
  }
}

// ------------------------------------------------------------------------------------------------
// Heroines
// ------------------------------------------------------------------------------------------------
const HEAD_C = new V3(0, 1.214, 0.012);
const EYE_K = 1.2;
const INK = '#17120e';

// ---------------------------------------------------------------- Chloe (black cat, outfits A / B)
const CHLOE = {
  head: { c: HEAD_C, rx: 0.196, ry: 0.176, rz: 0.168, ryLo: 0.21, cheek: 0.07, crown: 0.04, muzzle: { el: -0.2, len: 0.012, w: 0.32, top: 0.5 } },
  ear: { az: 1.5, el: 0.78, sink: 0.018, tipX: 0.42, tipY: 1, tipZ: -0.05, yaw: 0.25, len: 0.115, w: 0.062, t: 0.016, pw: 1.0, cup: 0.004, fur: '#24231c', inner: '#4b4030' },
  fur: '#24231c',
  tail: [new V3(0, 0.64, -0.085), new V3(0.03, 0.52, -0.16), new V3(0.08, 0.4, -0.21), new V3(0.14, 0.32, -0.235), new V3(0.195, 0.33, -0.235), new V3(0.215, 0.41, -0.22), new V3(0.2, 0.455, -0.205)],
};
function buildChloe(B, outfit) {
  const F = CHLOE.fur, HD = makeHead(CHLOE.head);
  // head (fur), eyes, face
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint: () => P(F), w: W1('head') });
  eyes(B, HD, { az: 0.4, el: 0.1, rx: 0.044, ry: 0.048 });
  blush(B, HD, { az: 0.66, el: -0.13, rx: 0.026, ry: 0.016, col: '#ee8c9a' });
  // nose + "ω" mouth
  const fz = dirAE(0, -0.2);
  headDecal(B, HD, { at: fz, off: 0.003, K: 2, nu: 10, outline: (a) => { const r = 0.011 * (1 - 0.35 * Math.max(0, -Math.sin(a))); return [Math.cos(a) * r * 1.2, Math.sin(a) * r * 0.75 + 0.006]; }, paint: () => P('#0b0907') });
  headStroke(B, HD, { at: fz, pts: [[0, 0.002], [0, -0.012]], wd: 0.0032 });
  for (const s of [1, -1]) headStroke(B, HD, { at: fz, pts: [[0, -0.012], [0.01 * s, -0.02], [0.022 * s, -0.012]], wd: 0.0032 });
  // whiskers: three each side, sprouting from the cheeks past the silhouette
  for (const s of [1, -1]) for (let k = 0; k < 3; k++) {
    const d = dirAE(0.72 * s, -0.1 - 0.07 * k), o = HD.surf(d).addScaledVector(HD.nrm(d), -0.004);
    const dir = new V3(s, 0.16 - 0.16 * k, 0.12).normalize();
    tube(B, { pts: [o, o.clone().addScaledVector(dir, 0.06), o.clone().addScaledVector(dir, 0.12).add(new V3(0, -0.01, 0))], r: [0.0016, 0.0013, 0.0007], nu: 4, ns: 4, caps: [false, false], paint: () => P('#100d0a'), w: W1('head'), outline: false });
  }
  for (const sd of ['L', 'R']) ear(B, HD, sd, CHLOE.ear);
  // neck
  tube(B, { pts: [new V3(0, 0.95, -0.012), new V3(0, 1.02, -0.006), new V3(0, 1.08, 0.0)], r: [0.058, 0.056, 0.06], nu: 12, ns: 3, paint: () => P(F), w: (p) => Wmix('chest', 'neck', sstep(0.96, 1.02, p.y)), outline: false });
  // tail (+ team ribbon near the tip)
  tailTube(B, { pts: CHLOE.tail, r: [0.024, 0.021, 0.019, 0.018, 0.018, 0.019, 0.014], paint: () => P(F) });
  const tp = CHLOE.tail[4], tq = CHLOE.tail[3];
  bow(B, { at: tp.clone().lerp(tq, 0.35).add(new V3(0.0, 0.0, -0.012)), nrm: new V3(0.15, 0, -1), upv: new V3(0.3, 1, 0), size: 0.9, w: W1('tail3'), col: TEAM });

  if (outfit === 0) {
    // ---- A: cream cardigan over a white blouse, pink pleated skirt with a team trim, knee socks, Mary Janes, ear bow
    const CARD = '#f1dcaa', CARD2 = '#dcc286', BLOUSE = '#fbfaf4', SKIRT = '#f08fa0';
    torso(B, {
      prof: [[1.012, 0.056], [1.0, 0.078], [0.982, 0.108], [0.955, 0.124], [0.89, 0.125], [0.82, 0.118], [0.75, 0.113], [0.715, 0.114], [0.69, 0.108], [0.67, 0.098]],
      paint: (p, th, y) => {
        // the open front shows the blouse in a V (cardigan opens wider toward the neck); ribbed hem band
        const ath = Math.abs(Math.atan2(p.x, p.z + 0.012));
        const open = lerp(0.05, 0.36, sstep(0.7, 1.0, y));
        const v = open - ath;
        if (y < 0.69) return P(CARD, CARD2, 0.69 - y - 0.012, true);
        return P(CARD, BLOUSE, v * 0.12, true);
      },
    });
    // blouse buttons + cardigan buttons
    for (const y of [0.9, 0.84, 0.78]) blob(B, { c: new V3(0, y, 0.084), ax: new V3(0.005, 0, 0), ay: new V3(0, 0.005, 0), az: new V3(0, 0, 0.003), nu: 6, nv: 4, paint: () => P('#dcd6c8'), w: W1('chest'), outline: false });
    for (const y of [0.82, 0.75]) blob(B, { c: new V3(0.03, y, 0.083), ax: new V3(0.006, 0, 0), ay: new V3(0, 0.006, 0), az: new V3(0, 0, 0.004), nu: 6, nv: 4, paint: () => P('#c9b27c'), w: W1('spine'), outline: false });
    collar(B, { col: BLOUSE, y: 0.976, r: 0.03, spread: 0.028, z: 0.058, sharp: true });
    for (const sd of ['L', 'R']) arm(B, sd, {
      r: [0.04, 0.036, 0.034, 0.034],
      paint: (p, s) => (s > 0.86 ? P(CARD2) : P(CARD, CARD2, (s - 0.83) * 0.05, true)), paw: P(F),
    });
    skirt(B, { col: SKIRT, trim: TEAM, top: 0.716, hem: 0.485, rTop: 0.124, rHem: 0.225, pleats: 18, trimY: 0.02, trimW: 0.0055 });
    pelvis(B, SKIRT);
    for (const sd of ['L', 'R']) leg(B, sd, {
      paint: (p) => { const y = p.y; if (y < 0.3) return P('#f7f3e9', '#e6dfcf', y - 0.285, true); return P(F, '#f7f3e9', 0.3 - y, true); },
      shoe: (B2, s) => shoe(B2, s, { upper: '#141212', sole: '#2b2726', strap: '#141212', opening: '#f7f3e9' }),
    });
    // team bow at the base of her left ear
    const bd = dirAE(1.0, 0.7);
    bow(B, { at: HD.surf(bd).addScaledVector(HD.nrm(bd), 0.012), nrm: HD.nrm(bd).lerp(new V3(0, 0, 1), 0.5), upv: new V3(-0.3, 1, 0), size: 1.25, col: TEAM, roll: -0.25 });
    tank(B, { body: '#cfd4da', trim: '#8c939c', strapTeam: true });
  } else {
    // ---- B: pink puff-sleeve skater dress, white collar, team waist sash + bow, frilly socks, pink sneakers, headband
    const DRESS = '#f292a2', DRESS2 = '#e27a8c';
    torso(B, {
      prof: [[1.012, 0.056], [1.0, 0.078], [0.982, 0.107], [0.955, 0.122], [0.89, 0.122], [0.82, 0.114], [0.76, 0.108], [0.73, 0.109], [0.705, 0.104], [0.685, 0.095]],
      paint: (p, th, y) => { const d = 0.018 - Math.abs(y - 0.758); return P(DRESS, TEAM, d, true); },
    });
    collar(B, { col: '#fbf8f1', y: 0.976, r: 0.034, spread: 0.03, z: 0.06 });
    // waist bow (team) at the front of the sash
    bow(B, { at: new V3(0, 0.758, 0.095), nrm: new V3(0, 0, 1), size: 1.35, col: TEAM, w: W1('spine') });
    for (const sd of ['L', 'R']) {
      const sx = sd === 'L' ? 1 : -1;
      arm(B, sd, { r: [0.034, 0.03, 0.027, 0.025], paint: () => P(CHLOE.fur), paw: P(CHLOE.fur) });
      // puff sleeve + white frill cuff
      const U = R('uArm' + sd);
      blob(B, { c: U.clone().add(new V3(0.012 * sx, -0.025, 0)), ax: new V3(0.06, 0, 0), ay: new V3(0, 0.052, 0), az: new V3(0, 0, 0.056), nu: 16, nv: 10,
        shape: (d) => 1 + 0.06 * Math.cos(d.x * 14) * (1 - Math.abs(d.y)),
        paint: (p) => P(DRESS, '#fbf8f1', (U.y - 0.068) - p.y, true), w: [['uArm' + sd, 0.75], ['clav' + sd, 0.25]] });
    }
    skirt(B, { col: DRESS, top: 0.728, hem: 0.48, rTop: 0.12, rHem: 0.235, pleats: 0, sz: 0.86, belt: null });
    pelvis(B, DRESS);
    for (const sd of ['L', 'R']) {
      leg(B, sd, {
        paint: (p) => { const y = p.y; if (y < 0.15) return P('#f8f5ee', '#e4dccb', y - 0.135, true); return P(CHLOE.fur, '#f8f5ee', 0.15 - y, true); },
        shoe: (B2, s) => shoe(B2, s, { upper: '#f39aa8', sole: '#f5efe2', soleH: 0.008, laces: '#fbf8f1', toecap: '#f5efe2', h: 0.05 }),
      });
      // frilly sock cuff
      const sx = sd === 'L' ? 1 : -1, A = R('foot' + sd);
      lathe(B, { cx: A.x, cz: A.z + 0.004, prof: [[0.165, 0.036], [0.152, 0.042], [0.14, 0.038]], nu: 20, rmod: (th) => 1 + 0.08 * Math.sin(th * 10), paint: () => P('#f8f5ee'), w: W1('shin' + sd) });
      void sx;
    }
    // headband (pink) over the crown, ear to ear, with the team bow on her left
    const band = [];
    for (let k = 0; k <= 8; k++) { const az = lerp(-1.25, 1.25, k / 8); const d = dirAE(az * 0.95, 1.1 - 0.55 * Math.abs(az) / 1.25).add(new V3(0, 0, 0.12)).normalize(); band.push(HD.surf(d).addScaledVector(HD.nrm(d), 0.004)); }
    tube(B, { pts: band, r: [[0.012, 0.005]], nu: 6, ns: 20, up: new V3(0, 1, 0), paint: () => P('#f39aa8'), w: W1('head') });
    const bd = dirAE(1.0, 0.74);
    bow(B, { at: HD.surf(bd).addScaledVector(HD.nrm(bd), 0.012), nrm: HD.nrm(bd).lerp(new V3(0, 0, 1), 0.4), upv: new V3(-0.3, 1, 0), size: 1.3, col: TEAM, roll: -0.25 });
    tank(B, { body: TEAM, trim: '#f2e7ea', strapTeam: true, capTeam: true });
  }
}

// ---------------------------------------------------------------- Momo (Shiba Inu)
const MOMO = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.004, 0)), rx: 0.184, ry: 0.172, rz: 0.165, ryLo: 0.205, cheek: 0.1, crown: 0.03, muzzle: { el: -0.25, len: 0.06, w: 0.34, top: 0.6 } },
  ear: { az: 1.45, el: 0.8, sink: 0.02, tipX: 0.3, tipY: 1, tipZ: 0.02, yaw: 0.18, len: 0.1, w: 0.058, t: 0.02, pw: 0.9, cup: 0.006, fur: '#f6a55c', inner: TEAM },
  fur: '#f6a55c', cream: '#fff3dc',   // = the hi-fi base colours (tools/hifi/heroines/momo.py ORANGE / CREAM)
  // her own arm rest (r2 sheet: short chibi arms hanging at mid-depth, paw beside the skort, bottom at 0.57): uArm, fArm,
  // hand of her left side (mirrored); the hand's finger bones move with the hand. Same bones, order and parents.
  armRest: { uArm: new V3(0.146, 0.946, -0.004), fArm: new V3(0.176, 0.79, 0.0155), hand: new V3(0.2, 0.655, 0.034) },   // v3: forearm / paw hang a little forward (sheet side)
  gripSlide: 0.08,   // v3: her short arms (0.30 m vs Chloe 0.41) grip long guns up to 8 cm nearer the body (character._gripSlide)
  tail: [new V3(0, 0.66, -0.095), new V3(0.012, 0.62, -0.165), new V3(0.05, 0.6, -0.215), new V3(0.1, 0.625, -0.235), new V3(0.125, 0.68, -0.215), new V3(0.11, 0.72, -0.18), new V3(0.075, 0.725, -0.155)],
};
function buildMomo(B) {
  const F = MOMO.fur, C = MOMO.cream, HD = makeHead(MOMO.head);
  // head: orange with the cream mask (cheeks + muzzle + chin), crisp border
  const mask = (d) => {
    const az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));
    const cheek = 1 - Math.hypot((Math.abs(az) - 0.55) / 0.55, (el + 0.3) / 0.3);
    const muz = 1 - Math.hypot(az / 0.42, (el + 0.36) / 0.36);
    const chin = el < -0.55 && Math.abs(az) < 1.2 ? 1 : -1;
    return Math.max(cheek, muz, chin * 0.3) * 0.05;
  };
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint: (p, d) => P(F, C, mask(d), false), w: W1('head') });
  eyes(B, HD, { az: 0.37, el: 0.13, rx: 0.033, ry: 0.037 });
  blush(B, HD, { az: 0.62, el: -0.1, rx: 0.026, ry: 0.016, col: '#f3a7ad' });
  // brow dots (cream)
  for (const s of [1, -1]) headDecal(B, HD, { at: dirAE(0.3 * s, 0.42), off: 0.0024, K: 2, nu: 12, outline: (a) => [Math.cos(a) * 0.017, Math.sin(a) * 0.011], paint: () => P(C) });
  // nose (on the snout tip) + open smile with a pink tongue
  const tip = HD.surf(dirAE(0, -0.14));
  blob(B, { c: tip.clone().add(new V3(0, 0.0, -0.004)), ax: new V3(0.024, 0, 0), ay: new V3(0, 0.016, 0.002), az: new V3(0, 0, 0.017), nu: 12, nv: 8, paint: () => P('#151110'), w: W1('head'), outline: false });
  const md = dirAE(0, -0.33);
  headDecal(B, HD, { at: md, off: 0.0028, K: 3, nu: 16, outline: (a) => { const s = Math.sin(a); return [Math.cos(a) * 0.032, s > 0 ? s * 0.005 : s * 0.026]; }, paint: () => P('#5a2424'), w: [['head', 0.5], ['jaw', 0.5]] });
  headDecal(B, HD, { at: md, off: 0.0036, K: 2, nu: 12, outline: (a) => [Math.cos(a) * 0.017, -0.015 + Math.sin(a) * 0.01], paint: () => P('#ec7f8e'), w: [['head', 0.4], ['jaw', 0.6]] });
  headStroke(B, HD, { at: dirAE(0, -0.2), pts: [[0, 0.0], [0, -0.016]], wd: 0.003 });
  for (const sd of ['L', 'R']) ear(B, HD, sd, MOMO.ear);
  // charcoal bow clip at her right ear
  const bd = dirAE(-1.0, 0.68);
  bow(B, { at: HD.surf(bd).addScaledVector(HD.nrm(bd), 0.01), nrm: HD.nrm(bd).lerp(new V3(0, 0, 1), 0.45), upv: new V3(0.3, 1, 0), size: 0.95, col: '#43403f', roll: 0.25, tails: false });
  // neck (cream throat)
  tube(B, { pts: [new V3(0, 0.95, -0.012), new V3(0, 1.02, -0.004), new V3(0, 1.08, 0.004)], r: [0.058, 0.056, 0.062], nu: 12, ns: 3, paint: () => P(C), w: (p) => Wmix('chest', 'neck', sstep(0.96, 1.02, p.y)), outline: false });
  // ringer tee: cream with charcoal rib trim at the neck; paw print on her left chest
  const TEE = '#f8f1e3', RIB = '#3f3c3b';
  torso(B, {
    prof: [[1.012, 0.057], [1.0, 0.079], [0.982, 0.109], [0.955, 0.124], [0.89, 0.124], [0.82, 0.118], [0.76, 0.113], [0.725, 0.113], [0.7, 0.106], [0.68, 0.096]],
    paint: (p, th, y) => {
      if (y > 0.99) return P(RIB);
      const d1 = y - 0.98; if (d1 > -0.004) return P(TEE, RIB, d1 + 0.001, true);
      // paw print (pad + four toes) on her left chest
      const px = p.x - 0.052, py = y - 0.88;
      if (p.z > 0.04 && Math.abs(px) < 0.03 && Math.abs(py) < 0.03) {
        let d = 0.0085 - Math.hypot(px / 1.15, (py + 0.004));
        for (const [tx, ty] of [[-0.011, 0.011], [-0.004, 0.016], [0.004, 0.016], [0.011, 0.011]]) d = Math.max(d, 0.0036 - Math.hypot(px - tx, py - ty));
        return P(TEE, RIB, d, false);
      }
      return P(TEE);
    },
  });
  for (const sd of ['L', 'R']) {
    arm(B, sd, { r: [0.04, 0.032, 0.028, 0.026], paint: (p, s) => { if (s < 0.3) return P(TEE, RIB, s - 0.255, false); return P(F, RIB, 0.335 - s, false); }, paw: P(F) });
  }
  skirt(B, { col: '#3e3c3c', top: 0.718, hem: 0.485, rTop: 0.124, rHem: 0.215, pleats: 16, pleatK: 0.075 });
  pelvis(B, '#3e3c3c');
  for (const sd of ['L', 'R']) leg(B, sd, {
    r: [0.056, 0.045, 0.038, 0.031],
    paint: (p) => { const y = p.y; if (y < 0.29) { const st = 0.0045 - Math.min(Math.abs(y - 0.262), Math.abs(y - 0.246)); return P(C, RIB, st, false); } return P(F, C, 0.29 - y, true); },
    shoe: (B2, s) => shoe(B2, s, { upper: '#363434', sole: '#242222', strap: '#363434', opening: C }),
  });
  // fluffy curled tail: orange on top, cream underneath, team-coloured tip
  tailTube(B, {
    pts: MOMO.tail, r: [0.03, 0.045, 0.052, 0.054, 0.05, 0.042, 0.026], nu: 12,
    paint: (p, s, a) => { const tip = s - 0.72; if (tip > -0.01) return P(C, TEAM, tip, false); return P(F, C, Math.sin(a) * 0.02 - 0.004, false); },
  });
  tank(B, { body: '#a6abb2', trim: '#6c7179', straps: '#3f3c3b' });
}

// ---------------------------------------------------------------- shared kit for the r2 / r3 / r3b heroines
/** Cat face: small nose + "ω" mouth (+ whiskers). */
function catFace(B, HD, { el = -0.2, nose = '#2a1c18', mouth = '#2a1c18', whisk = '#3a2c26', whiskers = true, size = 1 }) {
  const fz = dirAE(0, el), k = size;
  headDecal(B, HD, { at: fz, off: 0.003, K: 2, nu: 10, outline: (a) => { const r = 0.011 * k * (1 - 0.35 * Math.max(0, -Math.sin(a))); return [Math.cos(a) * r * 1.2, Math.sin(a) * r * 0.75 + 0.006]; }, paint: () => P(nose) });
  headStroke(B, HD, { at: fz, pts: [[0, 0.002], [0, -0.012 * k]], wd: 0.003, col: mouth });
  for (const s of [1, -1]) headStroke(B, HD, { at: fz, pts: [[0, -0.012 * k], [0.01 * s * k, -0.02 * k], [0.022 * s * k, -0.012 * k]], wd: 0.003, col: mouth });
  if (whiskers) for (const s of [1, -1]) for (let i = 0; i < 2; i++) {
    const d = dirAE(0.72 * s, -0.12 - 0.08 * i), o = HD.surf(d).addScaledVector(HD.nrm(d), -0.004);
    const dir = new V3(s, 0.1 - 0.16 * i, 0.12).normalize();
    tube(B, { pts: [o, o.clone().addScaledVector(dir, 0.05), o.clone().addScaledVector(dir, 0.1).add(new V3(0, -0.008, 0))], r: [0.0014, 0.0011, 0.0006], nu: 4, ns: 4, caps: [false, false], paint: () => P(whisk), w: W1('head'), outline: false });
  }
}
/** Dog face: button nose on the snout tip + open smile with a pink tongue (jaw-weighted). */
function dogFace(B, HD, { noseEl = -0.14, mouthEl = -0.33, nose = '#151110', noseK = 1, mouthW = 0.032, open = 0.026, tongue = '#ec7f8e', lip = '#5a2424' }) {
  const tip = HD.surf(dirAE(0, noseEl));
  blob(B, { c: tip.clone().add(new V3(0, 0.0, -0.004)), ax: new V3(0.024 * noseK, 0, 0), ay: new V3(0, 0.016 * noseK, 0.002), az: new V3(0, 0, 0.017 * noseK), nu: 12, nv: 8, paint: () => P(nose), w: W1('head'), outline: false });
  const md = dirAE(0, mouthEl);
  headDecal(B, HD, { at: md, off: 0.0028, K: 3, nu: 16, outline: (a) => { const s = Math.sin(a); return [Math.cos(a) * mouthW, s > 0 ? s * 0.005 : s * open]; }, paint: () => P(lip), w: [['head', 0.5], ['jaw', 0.5]] });
  headDecal(B, HD, { at: md, off: 0.0036, K: 2, nu: 12, outline: (a) => [Math.cos(a) * mouthW * 0.53, -open * 0.58 + Math.sin(a) * open * 0.38], paint: () => P(tongue), w: [['head', 0.4], ['jaw', 0.6]] });
  headStroke(B, HD, { at: dirAE(0, (noseEl + mouthEl) / 2 - 0.01), pts: [[0, 0.0], [0, -0.016]], wd: 0.003, col: nose });
}
/** Neck tube (hidden under the head / collar; colour = throat fur or a turtleneck). */
function neck(B, col, r = [0.058, 0.056, 0.062]) {
  tube(B, { pts: [new V3(0, 0.95, -0.012), new V3(0, 1.02, -0.005), new V3(0, 1.08, 0.002)], r, nu: 12, ns: 3, paint: () => P(col), w: (p) => Wmix('chest', 'neck', sstep(0.96, 1.02, p.y)), outline: false });
}
/** Shorts / culotte legs: a tube round each thigh from the hip to hemY (+ cuff band); the pelvis blob joins them. */
function shortsLegs(B, { col, hemY = 0.5, r = [0.084, 0.08, 0.078], cuff = null, cuffH = 0.022, flare = 0, paint = null }) {
  for (const sd of ['L', 'R']) {
    const sx = sd === 'L' ? 1 : -1, T = R('thigh' + sd), K = R('shin' + sd);
    const t = clamp((T.y - hemY) / Math.max(0.01, T.y - K.y), 0, 1);
    const end = T.clone().lerp(K, t).add(new V3(0.006 * sx, 0, 0.004));
    const rr = r.map((v, i) => v + flare * (i / (r.length - 1)));
    tube(B, {
      pts: [new V3(0.062 * sx, 0.72, -0.006), T.clone().lerp(end, 0.45).add(new V3(0.004 * sx, 0, 0)), end], r: rr, nu: 16, ns: 8, caps: [true, false],
      paint: (p, s, a) => { if (paint) { const q = paint(p, s, a, sd); if (q) return q; } return cuff ? P(col, cuff, p.y - (hemY + cuffH), true) : P(col); },
      w: (p) => chainW(p, [['hips', new V3(0, 0.76, 0)], ['thigh' + sd, T], [null, K]], 0.05),
    });
    // open end disc (seen from below)
    lathe(B, { cx: end.x, cz: end.z, prof: [[end.y + 0.0005, rr[rr.length - 1] * 0.98], [end.y - 0.0005, rr[rr.length - 1] * 0.35]], nu: 16, paint: () => P(cuff || col), w: W1('thigh' + sd), outline: false });
  }
  blob(B, { c: new V3(0, 0.7, -0.008), ax: new V3(0.112, 0, 0), ay: new V3(0, 0.07, 0), az: new V3(0, 0, 0.086), nu: 16, nv: 10, paint: () => P(col), w: (p) => chainW(p, [['hips', new V3(0, 0.55, 0)], ['spine', R('spine')], [null, new V3(0, 0.8, 0)]], 0.04) });
}
/** Flower clip (daisy): n petals + centre, on the head at direction d. */
function flower(B, HD, { at, n = 6, r = 0.026, col = TEAM, mid = '#f7d34a', w = W1('head') }) {
  const F = HD.frame(at), o = F.o.clone().addScaledVector(F.n, 0.012);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU, dir = F.t1.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.t2, Math.sin(a));
    blob(B, { c: o.clone().addScaledVector(dir, r * 0.62), ax: dir.clone().multiplyScalar(r * 0.5), ay: new V3().crossVectors(F.n, dir).multiplyScalar(r * 0.32), az: F.n.clone().multiplyScalar(r * 0.18), nu: 10, nv: 6, paint: () => P(col), w });
  }
  blob(B, { c: o.clone().addScaledVector(F.n, 0.004), ax: F.t1.clone().multiplyScalar(r * 0.36), ay: F.t2.clone().multiplyScalar(r * 0.36), az: F.n.clone().multiplyScalar(r * 0.2), nu: 10, nv: 6, paint: () => P(mid), w });
}
/** Five-point star clip (puffy), at direction `at` on the head. */
function starClip(B, HD, { at, r = 0.03, col = TEAM, w = W1('head') }) {
  const F = HD.frame(at), o = F.o.clone().addScaledVector(F.n, 0.01);
  blob(B, { c: o, ax: F.t1.clone().multiplyScalar(r), ay: F.t2.clone().multiplyScalar(r), az: F.n.clone().multiplyScalar(r * 0.32), nu: 30, nv: 8,
    shape: (d) => { const a = Math.atan2(d.y, d.x) - Math.PI / 2, k = Math.cos(a * 5); const flat = Math.hypot(d.x, d.y); return flat < 0.2 ? 0.75 : 0.56 + 0.44 * Math.pow((k + 1) / 2, 2.2); },
    paint: () => P(col), w });
}
/** Ruffle ring (frilly sock cuff / blouse cuff) around a point, axis = the limb direction. */
function ruffle(B, { c, axis, r = 0.04, h = 0.016, col = '#fbf8f1', waves = 10, w }) {
  const n = axis.clone().normalize(), t1 = new V3(1, 0, 0); if (Math.abs(n.x) > 0.9) t1.set(0, 0, 1);
  const a = new V3().crossVectors(n, t1).normalize(), b = new V3().crossVectors(n, a).normalize();
  const NU = B.seg(waves * 3, 12);
  B.grid(NU, 2, (u, v) => {
    const th = u * TAU, rr = r * (1 + 0.12 * Math.sin(th * waves)) * (1 + 0.25 * v);
    const p = c.clone().addScaledVector(a, Math.cos(th) * rr).addScaledVector(b, Math.sin(th) * rr).addScaledVector(n, -h * v);
    return { p, paint: P(col), w };
  }, { wrapU: true });
}

// ---------------------------------------------------------------- Bluebell (Ragdoll: cream with seal points)
const BLUEBELL = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.008, 0)), rx: 0.19, ry: 0.172, rz: 0.166, ryLo: 0.2, cheek: 0.11, crown: 0.03, muzzle: { el: -0.2, len: 0.018, w: 0.3, top: 0.5 } },
  ear: { az: 1.42, el: 0.78, sink: 0.018, tipX: 0.5, tipY: 1, tipZ: -0.05, yaw: 0.25, len: 0.105, w: 0.064, t: 0.016, pw: 1.0, cup: 0.004, fur: '#5a4436', inner: TEAM, inW: 0.46 },
  fur: '#f3e9da', point: '#5a4436',
  // hi-fi v1 (tools/hifi/heroines/bluebell.py, r2 sheet): Momo-length chibi arms (paw bottom 0.55 under the frilled cuff)
  // and the long plush tail from the culottes' back, down and back to her left (sheet side tip z −0.33 @ 0.42)
  armRest: { uArm: new V3(0.146, 0.946, -0.004), fArm: new V3(0.176, 0.79, 0.0155), hand: new V3(0.2, 0.655, 0.034) },   // = Momo's (same arm cage)
  gripSlide: 0.08,
  tail: [new V3(0, 0.7, -0.1), new V3(0, 0.63, -0.135), new V3(-0.004, 0.55, -0.162), new V3(-0.012, 0.48, -0.19), new V3(-0.04, 0.425, -0.228), new V3(-0.075, 0.385, -0.27), new V3(-0.092, 0.392, -0.305)],
};
function buildBluebell(B) {
  const F = BLUEBELL.fur, PT = BLUEBELL.point, HD = makeHead(BLUEBELL.head);
  // seal-point mask: nose bridge + muzzle in a soft diamond between the eyes
  const mask = (d) => {
    const az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));
    const muz = 1 - Math.hypot(az / 0.27, (el + 0.2) / 0.2);
    const bridge = 1 - Math.hypot(az / (0.07 + 0.08 * sstep(0.2, -0.1, el)), (el - 0.02) / 0.24);
    return Math.max(muz, bridge) * 0.05;
  };
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint: (p, d) => P(F, PT, mask(d), false), w: W1('head') });
  eyes(B, HD, { az: 0.38, el: 0.11, rx: 0.036, ry: 0.041 });
  blush(B, HD, { az: 0.68, el: -0.12, rx: 0.026, ry: 0.016, col: '#f2a3a8' });
  catFace(B, HD, { el: -0.17, nose: '#2b1f19', mouth: '#2b1f19', whiskers: false });
  // cheek fluff tufts
  for (const s of [1, -1]) blob(B, { c: HD.surf(dirAE(1.15 * s, -0.32)), ax: new V3(0.03 * s, -0.01, 0), ay: new V3(0, 0.026, 0), az: new V3(0, 0, 0.03), nu: 10, nv: 6, shape: (d) => 1 + 0.25 * Math.max(0, d.x * s) * Math.max(0, -d.y), paint: () => P(F), w: W1('head') });
  for (const sd of ['L', 'R']) ear(B, HD, sd, BLUEBELL.ear);
  // pearl-and-bow clip at her left ear (team)
  const bd = dirAE(1.05, 0.62);
  bow(B, { at: HD.surf(bd).addScaledVector(HD.nrm(bd), 0.01), nrm: HD.nrm(bd).lerp(new V3(0, 0, 1), 0.5), upv: new V3(-0.3, 1, 0), size: 1.1, col: TEAM, knot: '#f6f1e8', roll: -0.2 });
  neck(B, F);
  // cream ruffle-collar blouse: buttons + lace placket, long puff sleeves with ruffle cuffs
  const BL = '#f7f1e4', BL2 = '#e7dcc6';
  torso(B, {
    prof: [[1.012, 0.056], [1.0, 0.079], [0.982, 0.11], [0.955, 0.126], [0.89, 0.126], [0.82, 0.12], [0.76, 0.114], [0.725, 0.113], [0.7, 0.106], [0.68, 0.096]],
    paint: (p, th, y) => { const plk = 0.012 - Math.abs(p.x); if (p.z > 0 && y < 0.96) return P(BL, BL2, plk, true); return P(BL); },
  });
  for (const y of [0.92, 0.87, 0.82]) blob(B, { c: new V3(0, y, 0.089), ax: new V3(0.0055, 0, 0), ay: new V3(0, 0.0055, 0), az: new V3(0, 0, 0.003), nu: 6, nv: 4, paint: () => P('#9a8c7a'), w: W1('chest'), outline: false });
  collar(B, { col: '#fbf8f1', y: 0.978, r: 0.036, spread: 0.032, z: 0.06 });
  ruffle(B, { c: new V3(0, 0.99, 0.0), axis: new V3(0, 1, 0), r: 0.074, h: 0.014, col: '#fbf8f1', waves: 14, w: [['chest', 0.6], ['neck', 0.4]] });
  for (const sd of ['L', 'R']) {
    const sx = sd === 'L' ? 1 : -1;
    arm(B, sd, { r: [0.044, 0.04, 0.038, 0.034], paint: (p, s) => P(BL, BL2, (s - 0.84) * 0.05, true), paw: P(PT) });
    const H = R('hand' + sd), Fa = R('fArm' + sd);
    ruffle(B, { c: H.clone().add(new V3(0, 0.03, 0)), axis: Fa.clone().sub(H), r: 0.038, h: 0.016, col: '#fbf8f1', waves: 9, w: [['hand' + sd, 0.4], ['fArm' + sd, 0.6]] });
    void sx;
  }
  // dusty-blue wide-leg culottes (high waist) with team piping at the hem + pocket lines
  const CU = '#8fa9c9', CU2 = '#7891b4';
  shortsLegs(B, {
    col: CU, hemY: 0.33, r: [0.098, 0.1, 0.112], flare: 0.012,
    paint: (p, s, a, sd) => {
      const sx = sd === 'L' ? 1 : -1;
      const pip = 0.0045 - Math.abs(p.y - 0.355); if (pip > -0.003) return P(CU, TEAM, pip, true);
      // slanted front pocket opening (team piping)
      const pk = p.z > 0.03 && p.y > 0.6 ? 0.004 - Math.abs((p.x * sx - 0.07) - (p.y - 0.66) * 0.9) : -1;
      if (pk > -0.003 && p.y < 0.71) return P(CU, TEAM, pk, true);
      return P(CU);
    },
  });
  // waistband over the blouse
  lathe(B, { cz: -0.01, prof: [[0.745, 0.114], [0.73, 0.118], [0.7, 0.12]], sz: 0.8, nu: 30, paint: () => P(CU, CU2, -1), w: W1('hips') });
  for (const sd of ['L', 'R']) {
    leg(B, sd, { r: [0.05, 0.042, 0.036, 0.03], paint: (p) => P('#f8f5ee'), shoe: (B2, s) => shoe(B2, s, { upper: '#f3eadb', sole: '#d9cdb8', opening: '#f8f5ee', strap: '#e8dcc6' }) });
    const A = R('foot' + sd);
    lathe(B, { cx: A.x, cz: A.z + 0.004, prof: [[0.16, 0.036], [0.148, 0.043], [0.136, 0.038]], nu: 20, rmod: (th) => 1 + 0.08 * Math.sin(th * 10), paint: () => P('#fbf8f1'), w: W1('shin' + sd) });
  }
  // seal tail: fluffy, dark
  tailTube(B, { pts: BLUEBELL.tail, r: [0.026, 0.032, 0.036, 0.038, 0.036, 0.03, 0.016], nu: 12, paint: () => P(PT) });
  tank(B, { body: '#c4c8ce', trim: '#878d96', straps: '#a7acb4' });
}

// ---------------------------------------------------------------- Dumpling (Scottish Fold: silver tabby, folded ears)
const DUMPLING = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.014, 0)), rx: 0.21, ry: 0.198, rz: 0.178, ryLo: 0.214, cheek: 0.1, crown: 0.0, muzzle: { el: -0.2, len: 0.016, w: 0.32, top: 0.5 } },
  ear: { az: 1.0, el: 0.86, sink: 0.012, tipX: 0.55, tipY: 0.35, tipZ: 0.75, yaw: 0.1, len: 0.06, w: 0.06, t: 0.02, pw: 0.6, cup: -0.012, fur: '#a7abb2', inner: '#c6c8cc' },
  fur: '#a7abb2', dark: '#7c8189', pale: '#eceae6',
  // hi-fi v1 (tools/hifi/heroines/dumpling.py, r2 sheet): Honey's long arms (paw bottom 0.47) and the striped tail from
  // the shorts' back, down, back and out to her left (sheet front x 0.40 @ 0.30, side z −0.36) — rig rests
  armRest: { uArm: new V3(0.17, 0.925, -0.03), fArm: new V3(0.235, 0.745, -0.035), hand: new V3(0.265, 0.56, -0.01) },
  tail: [new V3(0, 0.53, -0.12), new V3(0.02, 0.46, -0.18), new V3(0.06, 0.395, -0.235), new V3(0.125, 0.34, -0.28), new V3(0.205, 0.308, -0.3), new V3(0.285, 0.297, -0.29), new V3(0.345, 0.303, -0.268)],
};
function buildDumpling(B) {
  const D = DUMPLING, F = D.fur, HD = makeHead(D.head);
  const paint = (p, d) => {
    const az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));
    const muz = (1 - Math.hypot(az / 0.4, (el + 0.27) / 0.24)) * 0.05;
    if (muz > -0.006) return P(F, D.pale, muz, false);
    // forehead stripes (three, running back over the crown) + side bands
    let st = -1;
    if (el > 0.32) { const k = az / 0.17; const f = Math.abs(k - Math.round(k)); st = (0.2 - f) * 0.06 * sstep(0.32, 0.45, el) * (Math.abs(az) < 0.5 || d.z < 0 ? 1 : 0); }
    if (Math.abs(az) > 1.05 && el < 0.5 && el > -0.35) { const k = el / 0.16; const f = Math.abs(k - Math.round(k)); st = Math.max(st, (0.16 - f) * 0.05); }
    return P(F, D.dark, st, false);
  };
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint, w: W1('head') });
  eyes(B, HD, { az: 0.39, el: 0.1, rx: 0.042, ry: 0.046 });
  blush(B, HD, { az: 0.66, el: -0.14, rx: 0.024, ry: 0.014, col: '#ef9ea6' });
  catFace(B, HD, { el: -0.19, nose: '#2e2422', mouth: '#2e2422', whisk: '#55585e' });
  for (const sd of ['L', 'R']) ear(B, HD, sd, D.ear);
  // two bobble clips (team) on the crown
  for (const s of [1, -1]) { const d = dirAE(0.42 * s, 0.98); blob(B, { c: HD.surf(d).addScaledVector(HD.nrm(d), 0.016), ax: new V3(0.019, 0, 0), ay: new V3(0, 0.019, 0), az: new V3(0, 0, 0.019), nu: 12, nv: 8, paint: () => P(TEAM), w: W1('head') }); }
  // cream turtleneck (neck roll + long sleeves) under mustard corduroy shortalls
  const TN = '#f6eed8', TN2 = '#e5d9bb', MU = '#d9a441', MU2 = '#bd8a2f';
  neck(B, TN, [0.07, 0.07, 0.066]);
  lathe(B, { cz: -0.008, prof: [[1.04, 0.062], [1.02, 0.074], [0.995, 0.08], [0.975, 0.078]], sz: 0.9, nu: 24, rmod: (th, y, t) => 1 + 0.02 * Math.sin(th * 18), paint: (p, th, y) => P(TN, TN2, 0.004 - Math.abs(y - 1.01), false), w: (p) => Wmix('chest', 'neck', sstep(0.98, 1.03, p.y)) });
  torso(B, {
    prof: [[1.012, 0.058], [1.0, 0.08], [0.982, 0.11], [0.955, 0.127], [0.89, 0.128], [0.82, 0.124], [0.76, 0.12], [0.725, 0.12], [0.7, 0.112], [0.68, 0.1]],
    paint: (p, th, y) => {
      const ax = Math.abs(p.x);
      // straps over the shoulders (front + back) with a brass button at the front
      const strap = 0.015 - Math.abs(ax - 0.07);
      const bib = p.z > 0 ? Math.min(0.068 - ax, 0.9 - y) : Math.min(0.06 - ax, 0.84 - y);
      const body = 0.775 - y;
      const m = Math.max(bib, body, y > 0.83 ? strap : -1);
      if (m > -0.004) {
        // bib pocket with a team trim outline
        if (p.z > 0.05 && y > 0.79 && y < 0.875 && ax < 0.05) { const e = Math.min(0.045 - ax, 0.87 - y, y - 0.795); const tr = 0.0035 - Math.abs(e - 0.006); return tr > -0.002 ? P(MU, TEAM, tr, true) : P(MU, MU2, -1); }
        return P(TN, MU, m, true);
      }
      return P(TN);
    },
  });
  for (const s of [1, -1]) for (const [y, z] of [[0.885, 0.092], [0.755, 0.1]]) blob(B, { c: new V3(0.07 * s, y, z), ax: new V3(0.008, 0, 0), ay: new V3(0, 0.008, 0), az: new V3(0, 0, 0.004), nu: 8, nv: 5, paint: () => P('#8a6a3a'), w: W1('chest'), outline: false });
  for (const sd of ['L', 'R']) arm(B, sd, { r: [0.042, 0.038, 0.036, 0.034], paint: (p, s) => P(TN, TN2, (s - 0.86) * 0.05, true), paw: P(F) });
  shortsLegs(B, { col: MU, hemY: 0.49, r: [0.086, 0.084, 0.082], flare: 0.008, cuff: MU2, cuffH: 0.026,
    paint: (p) => { const cord = Math.sin(Math.atan2(p.x, p.z) * 60); return p.y > 0.55 && cord > 0.85 ? P(MU, MU2, 0.001) : null; } });
  // striped knee socks (grey / cream) + brown penny loafers
  for (const sd of ['L', 'R']) leg(B, sd, {
    r: [0.054, 0.045, 0.038, 0.032],
    paint: (p) => { const y = p.y; if (y < 0.47) { const k = (y - 0.04) / 0.042, f = Math.abs(k - Math.round(k)); return P('#f2ede2', '#9a9ea6', 0.25 - f, false); } return P(F); },
    shoe: (B2, s) => shoe(B2, s, { upper: '#6b4430', sole: '#3c271c', strap: '#4f3123', opening: '#f2ede2' }),
  });
  tailTube(B, { pts: D.tail, r: [0.026, 0.028, 0.03, 0.032, 0.032, 0.028, 0.018], nu: 12,
    paint: (p, s) => { const tip = s - 0.86; if (tip > -0.01) return P(F, TEAM, tip, false); const k = s / 0.11, f = Math.abs(k - Math.round(k)); return P(F, D.dark, 0.22 - f, false); } });
  tank(B, { body: '#b6bac1', trim: '#7d838c', straps: '#8e7340' });
}

// ---------------------------------------------------------------- Patch (calico: white, ginger + black patches)
const PATCH = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.004, 0)), rx: 0.186, ry: 0.172, rz: 0.164, ryLo: 0.205, cheek: 0.08, crown: 0.03, muzzle: { el: -0.2, len: 0.014, w: 0.3, top: 0.5 } },
  ear: { az: 1.42, el: 0.8, sink: 0.018, tipX: 0.42, tipY: 1, tipZ: -0.04, yaw: 0.25, len: 0.118, w: 0.064, t: 0.016, pw: 1.0, cup: 0.004, fur: '#fbf7f0', furL: '#2b2a2e', furR: '#d98a3d', inner: TEAM, inW: 0.48 },
  fur: '#fbf7f0', ginger: '#d98a3d', black: '#2b2a2e',
  // hi-fi v1 (tools/hifi/heroines/patch.py, r3 sheet): a 0.27 m arm hanging out to the paw (0.262, 0.595), and the
  // calico tail from under the skirt's back down, back and out to her right, curling up (front x −0.36 @ 0.40) — rig rests
  armRest: { uArm: new V3(0.17, 0.925, -0.025), fArm: new V3(0.21, 0.78, -0.027), hand: new V3(0.262, 0.62, -0.008) },
  gripSlide: 0.11,   // short arms (0.32 m): support paw may grip long guns up to 11 cm nearer the body (v2: slosher aim 9.8 → 6.6 cm)
  tail: [new V3(0, 0.56, -0.13), new V3(-0.02, 0.49, -0.17), new V3(-0.05, 0.42, -0.21), new V3(-0.1, 0.37, -0.25), new V3(-0.17, 0.342, -0.29), new V3(-0.25, 0.338, -0.33), new V3(-0.31, 0.375, -0.362)],
};
function buildPatch(B) {
  const S = PATCH, F = S.fur, HD = makeHead(S.head);
  const paint = (p, d) => {
    const az = -Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));   // mirrored: patches per the sheet's front view
    // ginger: her right side of the crown down over the left eye; black: the right crown / back-right
    const g = Math.min((az - 0.08) * 0.08 + (el - 0.12) * 0.05 + 0.012 * Math.sin(az * 5 + el * 3), (el + 0.05) * 0.06);
    const gk = d.z > -0.2 ? g : Math.min(g, (az - 1.4) * 0.05);
    const b = Math.min((-az - 0.35) * 0.06 + (el - 0.35) * 0.05 + 0.01 * Math.sin(az * 4), (el - 0.15) * 0.06);
    if (gk > -0.006) return P(F, S.ginger, gk, false);
    return P(F, S.black, b, false);
  };
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint, w: W1('head') });
  eyes(B, HD, { az: 0.38, el: 0.1, rx: 0.038, ry: 0.044 });
  blush(B, HD, { az: 0.66, el: -0.13, rx: 0.024, ry: 0.014, col: '#f3a2aa' });
  catFace(B, HD, { el: -0.18, nose: '#e08d95', mouth: '#2c2626', whisk: '#6a6a70' });
  for (const sd of ['L', 'R']) ear(B, HD, sd, S.ear);
  flower(B, HD, { at: dirAE(-0.95, 0.72), r: 0.03, col: TEAM, mid: '#f6d44c' });
  neck(B, F);
  // white top under a cropped light-wash denim jacket (team collar + cuffs)
  const DN = '#8db3d6', DN2 = '#7299c0', TOP = '#fbfaf6';
  torso(B, {
    prof: [[1.012, 0.056], [1.0, 0.079], [0.982, 0.11], [0.955, 0.127], [0.89, 0.127], [0.82, 0.12], [0.76, 0.112], [0.725, 0.111], [0.7, 0.104], [0.68, 0.094]],
    paint: (p, th, y) => {
      const ath = Math.abs(Math.atan2(p.x, p.z + 0.012));
      if (y < 0.79) return P(TOP);
      const open = lerp(0.42, 0.62, sstep(0.86, 1.0, y)), v = open - ath;
      if (v > -0.01) return P(DN, TOP, v * 0.12, true);
      // hem band + chest pocket flaps + yoke seam
      const hem = 0.81 - y; if (hem > -0.004) return P(DN, DN2, hem, true);
      if (p.z > 0.05 && Math.abs(Math.abs(p.x) - 0.075) < 0.026 && Math.abs(y - 0.9) < 0.012) return P(DN, DN2, 0.004, true);
      return P(DN, DN2, 0.002 - Math.abs(y - 0.93), true);
    },
  });
  // jacket collar (team), folded over at the neck
  for (const s of [1, -1]) blob(B, { c: new V3(0.048 * s, 0.975, 0.045), ax: new V3(0.038 * s, -0.012, 0.0), ay: new V3(0, 0.026, -0.012), az: new V3(0.004 * s, 0.006, 0.012), nu: 12, nv: 6, paint: () => P(TEAM), w: [['chest', 0.6], ['neck', 0.4]] });
  for (const sd of ['L', 'R']) { const Hd = R('hand' + sd); arm(B, sd, { r: [0.044, 0.04, 0.037, 0.036], paint: (p, s) => { const c = 0.03 - p.distanceTo(Hd); if (c > -0.004) return P(DN, TEAM, c, true); return P(DN, DN2, 0.002 - Math.abs(s - 0.42), true); }, paw: P(F) }); }
  // tiered mint tulle tutu: three ruffled tiers
  const MT = '#9fd9c4', MT2 = '#86c6af';
  const tiers = [[0.735, 0.61, 0.118, 0.19], [0.66, 0.55, 0.16, 0.225], [0.6, 0.495, 0.19, 0.245]];
  tiers.forEach(([top, hem, rT, rH], i) => {
    const prof = []; for (let k = 0; k <= 6; k++) { const t = k / 6; prof.push([lerp(top, hem, t), lerp(rT, rH, Math.pow(t, 0.7))]); }
    lathe(B, { cz: -0.01, prof, sz: 0.86, nu: 48, sub: 1, rmod: (th, y, t) => 1 + 0.05 * t * Math.sin(th * (13 + i * 2)),
      paint: (p, th, y) => P(MT, MT2, (hem + 0.012) - y, true),
      w: (p, th, t) => { const k = clamp((0.735 - p.y) / 0.24, 0, 1); const front = Math.cos(th); return [['hips', 1 - 0.5 * k], [front > 0 ? 'hemF' : 'hemB', 0.4 * k * Math.abs(front)], [p.x > 0 ? 'thighL' : 'thighR', 0.25 * k * Math.abs(Math.sin(th))], ['spine', 0.0001]]; } });
  });
  pelvis(B, MT);
  for (const sd of ['L', 'R']) leg(B, sd, {
    paint: (p) => P(p.y < 0.3 ? '#fbfaf6' : F, '#e8e6e0', p.y < 0.3 ? 0.3 - p.y - 0.29 : -1),
    shoe: (B2, s) => shoe(B2, s, { upper: '#fbfaf6', sole: '#bfc3c6', soleH: 0.008, laces: MT, toecap: '#eef0f0', h: 0.052 }),
  });
  // high-top collar on each ankle
  for (const sd of ['L', 'R']) { const A = R('foot' + sd); lathe(B, { cx: A.x, cz: A.z + 0.004, prof: [[0.12, 0.038], [0.09, 0.042], [0.07, 0.042]], nu: 18, paint: (p) => P('#fbfaf6', '#bfc3c6', p.y - 0.115, true), w: W1('shin' + sd) }); }
  // ringed tail: white / ginger / black, black tip
  tailTube(B, { pts: S.tail, r: [0.022, 0.022, 0.021, 0.021, 0.021, 0.02, 0.016],
    paint: (p, s) => { if (s > 0.86) return P(S.black); if (s > 0.68) return P(F, S.ginger, 0.86 - s - 0.06); if (s > 0.5) return P(S.black, F, 0.6 - s); return P(F); } });
  tank(B, { body: '#b2b6bd', trim: '#7b8088', straps: '#5d6168' });
}

// ---------------------------------------------------------------- Mochi (Bichon Frise: cloud head, sailor romper)
const MOCHI = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.012, -0.008)), rx: 0.196, ry: 0.186, rz: 0.178, ryLo: 0.2, cheek: 0.1, crown: 0.0, muzzle: { el: -0.24, len: 0.04, w: 0.3, top: 0.6 },
    fluff: { base: 0.026, amp: 0.022, n: 6, face: 0.62 } },
  ear: { az: 1.5, el: 0.5, sink: 0.04, tipX: 1, tipY: -0.4, tipZ: 0, yaw: 0, len: 0.05, w: 0.05, t: 0.02, fur: '#fbf8f2', inner: '#fbf8f2' },
  fur: '#fbf8f2', shade: '#e9e2d4',
  // hi-fi v1 (tools/hifi/heroines/mochi.py, r3b sheet): a slim 0.335 m fur arm hanging to the round paw (0.199, 0.566),
  // and the grey pompom on the seat (0, 0.585, −0.168) — rig rests (the tail bones all sit inside the pompom)
  armRest: { uArm: new V3(0.135, 0.905, -0.02), fArm: new V3(0.158, 0.765, -0.022), hand: new V3(0.196, 0.578, -0.006) },
  gripSlide: 0.11,   // slim short arms: the support paw may grip long guns up to 11 cm nearer the body (as Patch)
  tail: [new V3(0, 0.608, -0.108), new V3(0, 0.602, -0.126), new V3(0, 0.597, -0.144), new V3(0, 0.592, -0.162), new V3(0, 0.588, -0.18), new V3(0, 0.585, -0.196), new V3(0, 0.584, -0.21)],
};
function buildMochi(B) {
  const S = MOCHI, F = S.fur, HD = makeHead(S.head);
  blob(B, { surf: HD.surf, c: HD.c, nu: 52, nv: 32, paint: () => P(F), w: W1('head') });
  eyes(B, HD, { az: 0.3, el: 0.04, rx: 0.03, ry: 0.034 });
  blush(B, HD, { az: 0.56, el: -0.16, rx: 0.026, ry: 0.016, col: '#f4a3ab' });
  dogFace(B, HD, { noseEl: -0.15, mouthEl: -0.32, noseK: 0.85, mouthW: 0.03, open: 0.026 });
  // ribbon bow on the pompom crown (team)
  const bd = dirAE(0.1, 1.2);
  bow(B, { at: HD.surf(bd).addScaledVector(HD.nrm(bd), 0.006), nrm: new V3(0, 0.55, 1), upv: new V3(0, 1, -0.4), size: 1.5, col: TEAM, tails: false });
  neck(B, F);
  // powder-blue sleeveless sailor romper; navy sailor collar with a team trim stripe
  const RB = '#a9cbe8', RB2 = '#8fb3d6', NV = '#2f4a7a';
  torso(B, {
    prof: [[1.012, 0.056], [1.0, 0.078], [0.982, 0.108], [0.955, 0.122], [0.89, 0.121], [0.82, 0.116], [0.76, 0.112], [0.725, 0.112], [0.7, 0.106], [0.68, 0.096]],
    paint: (p, th, y) => {
      const ax = Math.abs(p.x);
      // armholes: fur shows at the shoulders (sleeveless)
      if (ax > 0.1 && y > 0.88) return P(F);
      // collar: back flap (square) + front V lapels down to the chest
      const back = p.z < 0 ? y - 0.9 : -1;
      const v = p.z >= 0 ? (y - 0.97) + ax * 1.15 : -1;  // > 0 above the V line
      const lap = p.z >= 0 && y > 0.86 ? Math.min(v + 0.035, 0.035 - v) : -1;
      const c = Math.max(back, lap);
      if (c > -0.003) { const stripe = 0.0035 - Math.abs(c - 0.01); return stripe > -0.0015 ? P(NV, TEAM, stripe, true) : P(RB, NV, c, true); }
      return P(RB, RB2, 0.0015 - Math.abs(y - 0.735), true);
    },
  });
  for (const sd of ['L', 'R']) arm(B, sd, { r: [0.042, 0.036, 0.034, 0.032], paint: () => P(F), paw: P(F) });
  shortsLegs(B, { col: RB, hemY: 0.58, r: [0.088, 0.086, 0.088], flare: 0.01 });
  for (const sd of ['L', 'R']) {
    leg(B, sd, { r: [0.054, 0.046, 0.039, 0.033], paint: (p) => P(p.y < 0.16 ? '#fdfcf8' : F, '#e9e2d4', p.y < 0.16 ? 0.16 - p.y - 0.15 : -1),
      shoe: (B2, s) => shoe(B2, s, { upper: '#fdfcf8', sole: RB2, soleH: 0.008, laces: '#f3f1ea', toecap: '#eef3f8', h: 0.05 }) });
    // little sock bow at the front of each ankle
    const A = R('foot' + sd);
    bow(B, { at: new V3(A.x, 0.135, A.z + 0.04), nrm: new V3(0, 0, 1), size: 0.5, col: '#fdfcf8', knot: '#e6e1d6', w: W1('shin' + sd), tails: false });
  }
  // pompom tail (team)
  tailTube(B, { pts: S.tail, r: [0.012, 0.014, 0.02, 0.05, 0.062, 0.056, 0.02], nu: 14, paint: (p, s) => P(TEAM) });
  tank(B, { body: '#b7bcc3', trim: '#7d838c', straps: '#9aa0a8' });
}

// ---------------------------------------------------------------- Honey (Golden Retriever: floppy ears, varsity)
const HONEY = {
  head: { c: HEAD_C.clone().add(new V3(0, 0.012, 0)), rx: 0.194, ry: 0.19, rz: 0.172, ryLo: 0.213, cheek: 0.1, crown: 0.0, muzzle: { el: -0.24, len: 0.055, w: 0.33, top: 0.6 },
    fluff: { base: 0.0, amp: 0.012, n: 9, face: 0.95 } },
  ear: { az: 1.22, el: 0.56, sink: 0.004, tipX: 0.5, tipY: -1, tipZ: 0.02, yaw: 0.55, len: 0.22, w: 0.078, t: 0.022, pw: 0.28, cup: -0.016, fur: '#d8994a', inner: '#cf9447' },
  fur: '#e2a957', cream: '#f3d8a4',
  // hi-fi v1 (tools/hifi/heroines/honey.py, r2 sheet): long arms hanging out at the bomber's sides (paw bottom 0.45) and
  // the feathered plume from under the jacket hem, down and back to her left, tip up (side / 3/4 views) — rig rests
  armRest: { uArm: new V3(0.17, 0.925, -0.03), fArm: new V3(0.235, 0.745, -0.035), hand: new V3(0.265, 0.56, -0.01) },
  // v2: a J-curl plume — down and out to her left (x 0.21), up and back in to the tip (sheet side + 3/4 extremes)
  tail: [new V3(0, 0.55, -0.12), new V3(0.08, 0.48, -0.2), new V3(0.18, 0.45, -0.3), new V3(0.215, 0.51, -0.37), new V3(0.165, 0.6, -0.372), new V3(0.12, 0.655, -0.33), new V3(0.11, 0.678, -0.323)],
};
function buildHoney(B) {
  const S = HONEY, F = S.fur, C = S.cream, HD = makeHead(S.head);
  const mask = (d) => { const az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1)); return (1 - Math.hypot(az / 0.44, (el + 0.3) / 0.26)) * 0.05; };
  blob(B, { surf: HD.surf, c: HD.c, nu: 44, nv: 28, paint: (p, d) => P(F, C, mask(d), false), w: W1('head') });
  eyes(B, HD, { az: 0.36, el: 0.1, rx: 0.036, ry: 0.042 });
  blush(B, HD, { az: 0.62, el: -0.11, rx: 0.026, ry: 0.015, col: '#f2a07e' });
  dogFace(B, HD, { noseEl: -0.15, mouthEl: -0.33, mouthW: 0.026, open: 0.018 });
  // forelock tuft
  blob(B, { c: HD.surf(dirAE(0, 0.92)).add(new V3(0, -0.004, 0.012)), ax: new V3(0.05, 0, 0), ay: new V3(0, 0.022, 0.006), az: new V3(0, -0.004, 0.026), nu: 14, nv: 8, shape: (d) => 1 + 0.25 * Math.abs(Math.sin(Math.atan2(d.x, d.z) * 3)), paint: () => P(F), w: W1('head') });
  for (const sd of ['L', 'R']) ear(B, HD, sd, S.ear);
  // ribbon on her left ear (team)
  const er = earRoot(HD, S.ear, 'R');
  bow(B, { at: er.clone().add(new V3(-0.03, 0.01, 0.03)), nrm: new V3(-0.6, 0.1, 1), upv: new V3(0.3, 1, 0), size: 1.15, col: TEAM, w: [['head', 0.5], ['earR', 0.5]], roll: 0.3 });
  neck(B, C);
  // cream tee under a forest-green varsity bomber (cream sleeves; team rib collar, cuffs, hem)
  const GR = '#3f6b4f', GR2 = '#33583f', TEE = '#f6ead0', SL = '#f2e6cc', SL2 = '#ddcfae';
  torso(B, {
    prof: [[1.012, 0.058], [1.0, 0.08], [0.982, 0.112], [0.955, 0.13], [0.89, 0.131], [0.82, 0.126], [0.76, 0.122], [0.73, 0.124], [0.705, 0.118], [0.685, 0.104]],
    paint: (p, th, y) => {
      const ath = Math.abs(Math.atan2(p.x, p.z + 0.012));
      const v = lerp(0.4, 0.6, sstep(0.76, 1.0, y)) - ath;
      if (y < 0.755) return P(GR, TEAM, 0.755 - y - 0.026, true); // rib hem (team)
      if (v > -0.004) return P(GR, TEE, v * 0.12, false);
      // slanted welt pockets
      if (p.z > 0.04 && Math.abs(y - 0.8) < 0.04) { const pk = 0.003 - Math.abs((Math.abs(p.x) - 0.085) - (y - 0.8) * 0.5); if (pk > -0.002) return P(GR, '#e9dfc4', pk, true); }
      return P(GR);
    },
  });
  // rib collar (team) round the neck opening
  lathe(B, { cz: -0.01, prof: [[1.0, 0.07], [0.99, 0.084], [0.975, 0.09]], sz: 0.85, nu: 26, paint: () => P(TEAM), w: [['chest', 0.6], ['neck', 0.4]] });
  for (const sd of ['L', 'R']) { const Hd = R('hand' + sd); arm(B, sd, { r: [0.046, 0.042, 0.04, 0.038], paint: (p, s) => { const c = 0.03 - p.distanceTo(Hd); if (c > -0.004) return P(SL, TEAM, c, true); return P(SL, SL2, 0.0016 - Math.abs(s - 0.06), true); }, paw: P(F) }); }
  // red-brown + cream tartan wrap skirt with the tie at the front
  const TA = '#8f3a2a', TA2 = '#6a2a20', TC = '#efe2c8';
  // tartan wrap skirt (plaid painted per vertex band)
  const tprof = []; for (let k = 0; k <= 26; k++) { const t = k / 26; tprof.push([lerp(0.735, 0.5, t), lerp(0.126, 0.202, Math.pow(t, 0.75))]); }
  const frac = (x) => x - Math.floor(x);
  lathe(B, { cz: -0.01, prof: tprof, sz: 0.86, nu: 96, sub: 1, rmod: (th, y, t) => 1 + 0.03 * t * Math.sin(th * 9) * Math.sin(th * 9),
    paint: (p, th, y) => {
      const fx = frac(th / TAU * 14), fy = frac((y - 0.49) / 0.058);
      const cream = Math.max(0.05 - Math.abs(fx - 0.08), 0.05 - Math.abs(fy - 0.08));
      if (cream > -0.03) return P(TA, TC, cream * 0.04, false);
      const dark = Math.max(0.1 - Math.abs(fx - 0.55), 0.12 - Math.abs(fy - 0.55));
      return P(TA, TA2, dark * 0.04, false);
    },
    w: (p, th, t) => { const k = clamp((0.735 - p.y) / 0.235, 0, 1), front = Math.cos(th); return [['hips', 1 - 0.55 * k], [front > 0 ? 'hemF' : 'hemB', 0.4 * k * Math.abs(front)], [p.x > 0 ? 'thighL' : 'thighR', 0.24 * k * Math.abs(Math.sin(th))], ['spine', 0.0001]]; } });
  // wrap tie at her left hip
  tube(B, { pts: [new V3(0.07, 0.72, 0.11), new V3(0.08, 0.66, 0.13), new V3(0.075, 0.58, 0.14)], r: [[0.012, 0.004], [0.011, 0.004]], nu: 6, ns: 6, up: new V3(0, 0, 1), paint: () => P(TA2), w: [['hips', 0.7], ['hemF', 0.3]] });
  pelvis(B, TA);
  for (const sd of ['L', 'R']) leg(B, sd, {
    r: [0.056, 0.047, 0.04, 0.034],
    paint: (p) => { const y = p.y; if (y < 0.24) return P('#f5ecda', '#e3d7bf', y - 0.225, true); return P(F); },
    shoe: (B2, s) => shoe(B2, s, { upper: '#6e4a33', sole: '#e8dcc4', soleH: 0.004, strap: '#5a3b28', opening: '#f5ecda' }),
  });
  // feathered tail with a team tip
  tailTube(B, { pts: S.tail, r: [0.03, 0.04, 0.046, 0.048, 0.044, 0.036, 0.016], nu: 12,
    paint: (p, s, a) => { const tip = s - 0.78; if (tip > -0.01) return P(F, TEAM, tip, false); return P(F, C, Math.sin(a) * 0.02 - 0.006, false); } });
  tank(B, { body: '#b7bcc3', trim: '#7d838c', straps: '#2e4a37' });
}

// ---------------------------------------------------------------- Pip (Chihuahua: huge ears, lilac knit dress)
const PIP = {
  head: { c: HEAD_C.clone().add(new V3(0, -0.006, 0.004)), rx: 0.176, ry: 0.162, rz: 0.158, ryLo: 0.2, cheek: 0.07, crown: 0.0, muzzle: { el: -0.22, len: 0.04, w: 0.28, top: 0.6 } },
  ear: { az: 1.18, el: 0.72, sink: 0.016, tipX: 0.7, tipY: 1, tipZ: -0.08, yaw: 0.3, len: 0.17, w: 0.088, t: 0.016, pw: 1.05, cup: 0.006, fur: '#d9a86c', inner: TEAM, inW: 0.5 },
  fur: '#d9a86c', cream: '#f4e1c1',
  // hi-fi (tools/hifi/heroines/pip.py): curled tail out of the dress back at 0.53, down to 0.47 and up behind her
  // (tip z −0.29, 0.61, a little to her left) — rig rests
  armRest: { uArm: new V3(0.155, 0.925, -0.035), fArm: new V3(0.17, 0.755, -0.037), hand: new V3(0.2, 0.59, -0.03) },
  gripSlide: 0.11,   // short arms (0.34 m to the paw): the support paw may grip long guns up to 11 cm nearer the body
  tail: [new V3(0, 0.585, -0.16), new V3(-0.004, 0.54, -0.197), new V3(-0.006, 0.498, -0.232), new V3(0.006, 0.478, -0.264), new V3(0.03, 0.494, -0.287), new V3(0.054, 0.538, -0.297), new V3(0.066, 0.6, -0.29)],
};
function buildPip(B) {
  const S = PIP, F = S.fur, C = S.cream, HD = makeHead(S.head);
  const mask = (d) => {
    const az = Math.atan2(d.x, d.z), el = Math.asin(clamp(d.y, -1, 1));
    const muz = 1 - Math.hypot(az / 0.36, (el + 0.3) / 0.28);
    const brow = 1 - Math.hypot((Math.abs(az) - 0.36) / 0.09, (el - 0.33) / 0.06);
    return Math.max(muz, brow) * 0.05;
  };
  blob(B, { surf: HD.surf, c: HD.c, nu: 40, nv: 26, paint: (p, d) => P(F, C, mask(d), false), w: W1('head') });
  eyes(B, HD, { az: 0.38, el: 0.08, rx: 0.042, ry: 0.046 });
  blush(B, HD, { az: 0.64, el: -0.14, rx: 0.022, ry: 0.013, col: '#eea08a' });
  dogFace(B, HD, { noseEl: -0.15, mouthEl: -0.31, noseK: 0.8, mouthW: 0.024, open: 0.012, tongue: '#e57d8a' });
  for (const sd of ['L', 'R']) ear(B, HD, sd, S.ear);
  starClip(B, HD, { at: dirAE(0.82, 0.62), r: 0.03 });
  neck(B, C);
  // lilac ribbed knit dress: square neckline (charcoal band), puff sleeves with team cuffs, A-line skirt with team hem
  const LI = '#c7b3e6', LI2 = '#b39dd6', NB = '#7d7686';
  torso(B, {
    prof: [[1.012, 0.056], [1.0, 0.078], [0.982, 0.108], [0.955, 0.123], [0.89, 0.122], [0.82, 0.114], [0.76, 0.108], [0.73, 0.109], [0.705, 0.104], [0.685, 0.095]],
    paint: (p, th, y) => {
      const ax = Math.abs(p.x);
      if (p.z > 0) {
        const sq = Math.min(0.06 - ax, y - 0.925);  // > 0 inside the square opening (shows the cream chest)
        if (sq > -0.012) return sq > 0 ? P(C) : P(LI, NB, sq + 0.012, true);
      }
      if (p.z <= 0 && y > 0.975) return P(LI, NB, y - 0.985, true);
      const rib = Math.sin(Math.atan2(p.x, p.z) * 46); return rib > 0.8 ? P(LI, LI2, 0.0015) : P(LI);
    },
  });
  for (const sd of ['L', 'R']) {
    const sx = sd === 'L' ? 1 : -1;
    arm(B, sd, { r: [0.032, 0.03, 0.027, 0.025], paint: () => P(F), paw: P(C) });
    const U = R('uArm' + sd);
    blob(B, { c: U.clone().add(new V3(0.012 * sx, -0.025, 0)), ax: new V3(0.058, 0, 0), ay: new V3(0, 0.05, 0), az: new V3(0, 0, 0.054), nu: 16, nv: 10,
      shape: (d) => 1 + 0.05 * Math.cos(d.x * 12) * (1 - Math.abs(d.y)), paint: (p) => P(LI, TEAM, (U.y - 0.06) - p.y, true), w: [['uArm' + sd, 0.75], ['clav' + sd, 0.25]] });
  }
  skirt(B, { col: LI, trim: TEAM, top: 0.728, hem: 0.44, rTop: 0.12, rHem: 0.235, pleats: 0, sz: 0.86, trimY: 0.012, trimW: 0.012 });
  pelvis(B, LI);
  for (const sd of ['L', 'R']) {
    leg(B, sd, { r: [0.05, 0.042, 0.035, 0.03], paint: (p) => P(F), shoe: (B2, s) => shoe(B2, s, { upper: '#3f3d42', sole: '#2a292d', soleH: 0.012, strap: '#353338', opening: '#f5ecda', h: 0.056, wid: 1.12 }) });
    // slouchy cream leg warmers
    const A = R('foot' + sd), K = R('shin' + sd);
    tube(B, { pts: [A.clone().add(new V3(0, 0.07, 0.004)), A.clone().lerp(K, 0.35).add(new V3(0, 0, 0.004)), A.clone().lerp(K, 0.62).add(new V3(0, 0, 0.004))], r: [0.044, 0.046, 0.043], nu: 14, ns: 6,
      paint: (p) => { const k = Math.sin(p.y * 260); return k > 0.75 ? P('#f3e8d2', '#e0d2b6', 0.001) : P('#f3e8d2'); }, w: W1('shin' + sd) });
  }
  tailTube(B, { pts: S.tail, r: [0.02, 0.024, 0.026, 0.026, 0.024, 0.02, 0.012], paint: (p, s, a) => P(F, C, Math.sin(a) * 0.02 - 0.004, false) });
  tank(B, { body: '#b7bcc3', trim: '#7d838c', straps: '#6e6876' });
}

// ------------------------------------------------------------------------------------------------
// Public API
// ------------------------------------------------------------------------------------------------
const BUILDERS = { chloe: buildChloe, momo: buildMomo, bluebell: buildBluebell, dumpling: buildDumpling, patch: buildPatch, mochi: buildMochi, honey: buildHoney, pip: buildPip };
const SPECS = { chloe: CHLOE, momo: MOMO, bluebell: BLUEBELL, dumpling: DUMPLING, patch: PATCH, mochi: MOCHI, honey: HONEY, pip: PIP };
/** LOD detail per tier. */
const TIER_Q = { hero: 1, game: 0.72, far: 0.4 };
const _cache = new Map();
/** { body, line, tris, lineTris } for (hero, outfit, tier) — built once, shared. */
export function getHeroineGeo(hero, outfit = 0, tier = 'game') {
  const k = `${hero}|${outfit}|${tier}`;
  let g = _cache.get(k);
  if (!g) {
    const B = new MeshB(TIER_Q[tier] ?? 0.72);
    _RH = SPECS[hero]?.armRest ? Object.fromEntries(Object.entries(heroRest(hero)).filter(([n]) => /^(uArm|fArm|hand)/.test(n))) : null;
    try { (BUILDERS[hero] || buildChloe)(B, outfit); } finally { _RH = null; }
    g = B.build();
    _cache.set(k, g);
  }
  return g;
}
// tank settings per heroine / outfit for the hi-fi meshes (heroine-hifi.js): the same tank as the procedural build
const HIFI_TANK = {
  chloe: [{ body: '#cfd4da', trim: '#8c939c' }, { body: TEAM, trim: '#f2e7ea', capTeam: true }],
  momo: [{ body: '#a2a6ab', trim: '#5d6066' }],     // r2 sheet: grey capsule, charcoal-grey caps
  honey: [{ body: '#7a756c', trim: '#5a564f' }],    // r2 sheet: warm grey pack on the jacket back
  bluebell: [{ body: '#e9e9ea', trim: '#7d8188' }],   // r2 sheet: round white pack, grey window
  dumpling: [{ body: '#cccbc7', trim: '#8d8c89' }],   // r2 sheet: grey pill pack, dark window
  patch: [{ body: '#a6a9ad', trim: '#6d7177' }],      // r3 sheet: grey canister, dark window
  mochi: [{ body: '#c0c1c4', trim: '#8c8f95' }],      // r3b sheet: grey vertical capsule, dark window
  pip: [{ body: '#c4c5c8', trim: '#8d8f94' }],        // r3 sheet: light grey upright capsule, dark round window
};
/** The procedural tank alone (no straps), at a LOD tier — merged into the hi-fi body. */
export function heroTankGeo(hero, outfit = 0, tier = 'game') {
  const k = `tank|${hero}|${outfit}|${tier}`;
  let g = _cache.get(k);
  if (!g) {
    const B = new MeshB(TIER_Q[tier] ?? 0.72);
    tank(B, { ...((HIFI_TANK[hero] || HIFI_TANK.chloe)[outfit] || HIFI_TANK.chloe[0]), noStraps: true });
    g = B.build(); _cache.set(k, g);
  }
  return g;
}
/** Rest-pose overrides for a heroine (ear roots, tail chain). Map name → Vector3 (kid space). */
/** Max support-grip slide (m) for a short-armed heroine (0 = none: the foregrip as authored). */
export function heroGripSlide(hero) { return SPECS[hero]?.gripSlide || 0; }

export function heroRest(hero) {
  const S = SPECS[hero] || CHLOE, HD = makeHead(S.head), out = {};
  out.earL = earRoot(HD, S.ear, 'L'); out.earR = earRoot(HD, S.ear, 'R');
  for (let i = 0; i < TAIL_N; i++) out['tail' + i] = S.tail[i].clone();
  if (S.armRest) for (const [sd, sx] of [['L', 1], ['R', -1]]) {
    const m = (v) => new V3(v.x * sx, v.y, v.z);
    for (const k of ['uArm', 'fArm', 'hand']) out[k + sd] = m(S.armRest[k]);
    const dh = out['hand' + sd].clone().sub(REST['hand' + sd]);
    for (const n of Object.keys(REST)) if (n.startsWith('hand' + sd + '_')) out[n] = REST[n].clone().add(dh);
  }
  return out;
}
/** Per-heroine shading params for heroine-mats.js. */
export const HERO_LOOK = {
  chloe: { iris: ['#f4c24a', '#d98f1c'], pupil: 0.5, ink: '#0e0c09', rim: ['#fff3d8', 0.55], line: '#0e0c09', eyeGlow: 0.35 },
  momo: { iris: ['#6e4d33', '#2c1f15'], pupil: 0.62, ink: '#2a1a12', rim: ['#fff3e0', 0.35], line: '#3a2416', eyeGlow: 0 },
  bluebell: { iris: ['#6aa2dc', '#3a6aa8'], pupil: 0.46, ink: '#2a1f1a', rim: ['#fff8ec', 0.4], line: '#3b2c24', eyeGlow: 0.2 },
  dumpling: { iris: ['#d98a3e', '#a95a1e'], pupil: 0.5, ink: '#2a2220', rim: ['#fbf6ee', 0.35], line: '#3a3534', eyeGlow: 0.15 },
  patch: { iris: ['#79c46f', '#3f8c3c'], pupil: 0.46, ink: '#1f1d1f', rim: ['#fffaf0', 0.4], line: '#2c2a2c', eyeGlow: 0.2 },
  mochi: { iris: ['#2a2222', '#121010'], pupil: 0.7, ink: '#1a1616', rim: ['#ffffff', 0.25], line: '#4a4440', eyeGlow: 0 },
  honey: { iris: ['#5a3420', '#2e180c'], pupil: 0.6, ink: '#2a1a10', rim: ['#fff2d8', 0.4], line: '#4a2e14', eyeGlow: 0 },
  pip: { iris: ['#3a2a22', '#170f0b'], pupil: 0.66, ink: '#22160f', rim: ['#fff4e2', 0.35], line: '#4a321c', eyeGlow: 0 },
};
