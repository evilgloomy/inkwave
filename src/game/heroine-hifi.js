// INKWAVE — hi-fi heroine meshes (Blender-authored assets → assets/characters/<hero>/<hero>_<A|B>[_game].glb).
// Authored, textured assets (tools/hifi/chloe_asset.py): UV-mapped meshes + a cel base-colour map and a mask map
// (R team, G forced shadow, B patent) next to the GLB; the hi-fi toon material samples both per pixel (aEye.y = 1).
// Older vertex-painted GLBs (tools/hifi/build.py: aBase / aMark / aTeam + aPat) still load through the same path.
// Both are skinned to the shared heroine rig by bone NAME, so the procedural animation drives them unchanged.
// They replace the procedural body on the hero + game LOD tiers once loaded; the far tier (and any heroine / outfit
// without a GLB, or a failed load) keeps the procedural model. The tank comes from the procedural kit (heroTankGeo).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { BONE_INDEX } from './character-geo.js';
import { heroTankGeo } from './heroine-geo.js';

/** heroine → outfit indices that have hi-fi meshes */
export const HIFI = { chloe: [0], momo: [0], honey: [0], bluebell: [0], dumpling: [0], patch: [0], mochi: [0], pip: [0] };
const LETTER = ['A', 'B'];
const BASE = new URL('../../assets/characters/', import.meta.url).href;
// Shiba expansion outfits (Phase 2): new cel texture sets (<hero>_X<n>_base / _mask.png, tools/expansion/outfits.py)
// on the locked A meshes — same tris, same face. heroOutfit index → texture key; the meshes come from outfit 0.
export const OUTFIT_VARIANTS = {
  chloe: { 2: 'X1', 3: 'X2' }, momo: { 1: 'X1', 2: 'X2' }, bluebell: { 1: 'X1', 2: 'X2' }, dumpling: { 1: 'X1', 2: 'X2' },
  patch: { 1: 'X1', 2: 'X2' }, mochi: { 1: 'X1', 2: 'X2' }, honey: { 1: 'X1', 2: 'X2' }, pip: { 1: 'X1', 2: 'X2' },
};
for (const [hero, V] of Object.entries(OUTFIT_VARIANTS)) for (const o of Object.keys(V)) HIFI[hero].push(+o);
/** the outfit whose meshes / procedural build an outfit uses (a texture variant → its base outfit 0) */
export const baseOutfit = (hero, o) => (OUTFIT_VARIANTS[hero]?.[o] ? 0 : o);
const assetUrl = (hero, o, file) => {
  const v = OUTFIT_VARIANTS[hero]?.[o];
  if (v && /_(base|mask)\.png$/.test(file)) return `${BASE}${hero}/${hero}_${v}${file}`;
  return `${BASE}${hero}/${hero}_${LETTER[baseOutfit(hero, o)]}${file}`;
};
const _maps = new Map();    // `${hero}|${outfit}` → { base, mask: THREE.Texture, data: { base, mask: ImageData } }

/** The cel base-colour + mask textures of an authored heroine asset (stable objects; filled in when loaded). */
export function hifiMaps(hero, outfit) {
  const k = `${hero}|${outfit}`;
  if (!_maps.has(k)) {
    const mk = () => { const t = new THREE.Texture(); t.flipY = false; t.anisotropy = 8; t.colorSpace = THREE.NoColorSpace; return t; };
    _maps.set(k, { base: mk(), mask: mk(), data: null });
  }
  return _maps.get(k);
}

async function loadImage(url) {
  const img = new Image(); img.src = url; await img.decode();
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
  return { canvas: cv, data: g.getImageData(0, 0, cv.width, cv.height) };
}

async function loadMaps(hero, o) {
  const M = hifiMaps(hero, o);
  const [b, m] = await Promise.all([loadImage(assetUrl(hero, o, '_base.png')), loadImage(assetUrl(hero, o, '_mask.png'))]);
  M.base.image = b.canvas; M.base.needsUpdate = true; M.mask.image = m.canvas; M.mask.needsUpdate = true;
  M.data = { base: b.data, mask: m.data };
  return M;
}

/** Nearest texel of an ImageData at glTF uv (origin top-left) → [r, g, b, a] 0..1. */
function texel(D, u, v) {
  const x = Math.min(D.width - 1, Math.max(0, Math.floor(u * D.width))), y = Math.min(D.height - 1, Math.max(0, Math.floor(v * D.height)));
  const i = (y * D.width + x) * 4; return [D.data[i] / 255, D.data[i + 1] / 255, D.data[i + 2] / 255, D.data[i + 3] / 255];
}
const srgbToLin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const _geo = new Map();     // `${hero}|${outfit}|hero|game` → { body, line, face }
let _loading = null;

// parts shaded as head (flat face light, drawn terminator, no cast shadow) — heroine-mats.js reads aEye.x. The blouse,
// collar and its buttons sit under the chin: the sheets keep them clean white, not in the head's cast shadow
const HEAD_PARTS = /^(head|ear[LR]|hbow|whiskers|blouse|collar|bbtn)/;
// ink line width per part (× the global width): thin on the knife pleats so the hull never shows in the valleys
const LINE_K = [[/^whiskers/, 0]];   // even weight everywhere, as inked on the sheets
const lineK = (n) => { for (const [re, k] of LINE_K) if (re.test(n)) return k; return 1; };
// per-hero head ink (vertices skinned to the head): a heavier, darker outline round Mochi's scalloped fluff cloud, as
// inked on her sheet. Heroines without an entry are unchanged
const HEAD_INK = { mochi: { w: 1.6, dark: 0.55 } };

/** Hi-fi geometry for a heroine / outfit / LOD tier, or null (not authored, not loaded yet, or far tier). */
export function getHifiGeo(hero, outfit, tier) {
  if (tier === 'far') return null;
  const t = tier === 'hero' ? 'hero' : 'game', k = `${hero}|${outfit}|${t}`;
  let g = _geo.get(k);
  // an expansion outfit converts on first use (its maps preload in the background; the parsed GLB is shared with outfit 0)
  if (!g && OUTFIT_VARIANTS[hero]?.[outfit]) {
    const src = _gltf.get(`${hero}|${t}`), M = hifiMaps(hero, outfit);
    if (src && M.data) { try { g = convert(src, hero, outfit, t, M); _geo.set(k, g); } catch (e) { console.warn('[hifi] outfit convert failed', hero, outfit, e?.message || e); _geo.set(k, null); } }
  }
  return g || null;
}
let _variantsReady = 0;
/** how many expansion outfit texture sets are loaded (tests / the locker wait on it) */
export const variantsReady = () => _variantsReady;
const _gltf = new Map();    // `${hero}|hero|game` → the parsed outfit-0 GLB (expansion outfits re-skin it)

/** Load every authored GLB (once). Resolves when done; failures are logged and leave the procedural model in place. */
export function preloadHifi() {
  if (_loading) return _loading;
  const loader = new GLTFLoader();
  const jobs = [];
  for (const [hero, outfits] of Object.entries(HIFI)) for (const o of outfits) {
    if (OUTFIT_VARIANTS[hero]?.[o]) continue;   // expansion outfits: maps after the base set (below), meshes on first use
    const maps = loadMaps(hero, o).catch((e) => { console.warn('[hifi] could not load maps for', hero, e?.message || e); return null; });
    for (const tier of ['hero', 'game']) {
      const url = assetUrl(hero, o, tier === 'game' ? '_game.glb' : '.glb');
      jobs.push(Promise.all([loader.loadAsync(url), maps]).then(([g, M]) => { if (o === 0) _gltf.set(`${hero}|${tier}`, g); _geo.set(`${hero}|${o}|${tier}`, convert(g, hero, o, tier, M)); })
        .catch((e) => console.warn('[hifi] could not load', url, e?.message || e)));
    }
  }
  _loading = Promise.all(jobs);
  // the expansion outfits' texture sets, in the background once the base set is in
  _loading.then(() => {
    for (const [hero, V] of Object.entries(OUTFIT_VARIANTS)) for (const o of Object.keys(V)) {
      loadMaps(hero, +o).then(() => { _variantsReady++; }).catch((e) => console.warn('[hifi] could not load outfit maps', hero, o, e?.message || e));
    }
  });
  return _loading;
}

const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// meshes of an authored asset the engine draws its own way: morph-target face cards (the face shader composites the
// atlas frames instead) and the static tank (the procedural tank animates its ink)
const SKIP = /^(face_|tank)/;

function convert(gltf, hero, outfit, tier, maps) {
  const body = { pos: [], nrm: [], base: [], mark: [], team: [], eye: [], pat: [], lw: [], ld: [], si: [], sw: [], uv: [], idx: [], lineIdx: [], n: 0 };
  const HEAD_B = [BONE_INDEX.head, BONE_INDEX.earL, BONE_INDEX.earR];
  const HI = HEAD_INK[hero];
  let face = null;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry, A = g.attributes;
    const bones = o.skeleton ? o.skeleton.bones.map((b) => BONE_INDEX[b.name]) : null;
    if (bones && bones.some((b) => b === undefined)) console.warn('[hifi] unknown bone in', o.name, o.skeleton.bones.map((b) => b.name).filter((n) => BONE_INDEX[n] === undefined));
    const remap = (dst, src) => { for (let i = 0; i < src.count; i++) for (let k = 0; k < 4; k++) dst.push(bones[src.getComponent(i, k)] ?? 0); };
    if (o.material?.name === 'iw_face') {
      const f = new THREE.BufferGeometry();
      f.setAttribute('position', A.position.clone()); f.setAttribute('normal', A.normal.clone()); f.setAttribute('uv', A.uv.clone());
      const si = []; remap(si, A.skinIndex);
      f.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4)); f.setAttribute('skinWeight', A.skinWeight.clone());
      f.setIndex(g.index.clone()); f.computeBoundingSphere();
      face = f; return;
    }
    if (SKIP.test(o.name)) return;
    const pn = HEAD_PARTS.test(o.name) ? o.name : (o.parent?.name || o.name);
    const isHead = HEAD_PARTS.test(pn), lk = lineK(o.name) * lineK(pn);
    const off = body.n, cnt = A.position.count;
    if (!A._base) {                                     // authored + textured asset
      if (!A.uv || !maps?.data) { console.warn('[hifi] textured mesh without uv / maps:', o.name); return; }
      const si0 = body.si.length; remap(body.si, A.skinIndex);
      for (let i = 0; i < cnt; i++) {
        const u = A.uv.getX(i), v = A.uv.getY(i);
        const b = texel(maps.data.base, u, v), m = texel(maps.data.mask, u, v);
        body.pos.push(A.position.getX(i), A.position.getY(i), A.position.getZ(i));
        body.nrm.push(A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i));
        body.base.push(srgbToLin(b[0]), srgbToLin(b[1]), srgbToLin(b[2]));    // hull line tint (+ fallback colour)
        body.mark.push(0, 0, 0, -1);
        body.team.push(m[0] > 0.5 ? 1 : 0, 0, lk > 0 ? 1 : 0);
        let hw = 0; for (let k = 0; k < 4; k++) if (HEAD_B.includes(body.si[si0 + i * 4 + k])) hw += A.skinWeight.getComponent(i, k);
        body.eye.push(isHead || hw > 0.5 ? 1 : 0, 1, 0);
        body.pat.push(0, 0, m[2] > 0.5 ? 7 : 0, m[2] > 0.5 ? 1 : 0);
        body.sw.push(A.skinWeight.getX(i), A.skinWeight.getY(i), A.skinWeight.getZ(i), A.skinWeight.getW(i));
        body.uv.push(u, v); body.lw.push(HI && hw > 0.5 && lk > 0 ? lk * HI.w : lk); body.ld.push(HI && hw > 0.5 ? HI.dark : 1);
      }
      const ix = g.index.array;
      for (let i = 0; i < ix.length; i += 3) {
        const a = ix[i] + off, b = ix[i + 1] + off, c = ix[i + 2] + off;
        body.idx.push(a, b, c); if (lk > 0) body.lineIdx.push(a, b, c);
      }
      body.n += cnt;
      return;
    }
    for (let i = 0; i < cnt; i++) {
      body.pos.push(A.position.getX(i), A.position.getY(i), A.position.getZ(i));
      body.nrm.push(A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i));
      body.base.push(A._base.getX(i), A._base.getY(i), A._base.getZ(i));
      body.mark.push(A._mark.getX(i), A._mark.getY(i), A._mark.getZ(i), A._mark.getW(i));
      body.team.push(A._team.getX(i), A._team.getY(i), A._team.getZ(i));
      body.eye.push(isHead ? 1 : 0, 0, 0);
      body.pat.push(A._pat.getX(i), A._pat.getY(i), A._pat.getZ(i), A._pat.getW(i));
      body.sw.push(A.skinWeight.getX(i), A.skinWeight.getY(i), A.skinWeight.getZ(i), A.skinWeight.getW(i));
      body.lw.push(lk); body.ld.push(1); body.uv.push(0, 0);
    }
    remap(body.si, A.skinIndex);
    const ix = g.index.array;
    for (let i = 0; i < ix.length; i += 3) {
      const a = ix[i] + off, b = ix[i + 1] + off, c = ix[i + 2] + off;
      body.idx.push(a, b, c);
      if (A._team.getZ(ix[i]) > 0.5) body.lineIdx.push(a, b, c);
    }
    body.n += cnt;
  });
  // procedural tank (caps, rails, nozzle, back plate) — straps are modelled in the GLB
  const T = heroTankGeo(hero, baseOutfit(hero, outfit), tier);
  appendGeo(body, T.body, true, TANK_OFFSET[hero]);
  return { ...finish(body, T, hero), face, tris: body.idx.length / 3 };
}

// the sheets carry the tank lower on the back than the shared rig's tank bone (mesh offset only; the bone, and so the
// ink-level / spray anchors, stay put)
const TANK_OFFSET = { chloe: [0, -0.1, 0.02], momo: [0, 0.012, 0.021], honey: [0, -0.083, 0.03], bluebell: [0, 0, 0], dumpling: [0, -0.06, 0.0], patch: [0, -0.05, 0.0], mochi: [0, -0.11, 0.018], pip: [0, -0.07, 0.007] };   // momo: r2 side view, capsule 0.73…0.99 high on her back; honey: r2 back view, pack 0.69…0.84 on the jacket back
/** Tank mesh offset (kid space) of a heroine's hi-fi tiers — character.js moves the glass + ink fill with it. */
export const tankOffset = (hero) => TANK_OFFSET[hero] || null;
function appendGeo(B, g, line, o = [0, 0, 0]) {
  const A = g.attributes, off = B.n, cnt = A.position.count;
  for (let i = 0; i < cnt; i++) {
    B.pos.push(A.position.getX(i) + o[0], A.position.getY(i) + o[1], A.position.getZ(i) + o[2]);
    B.nrm.push(A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i));
    B.base.push(A.aBase.getX(i), A.aBase.getY(i), A.aBase.getZ(i));
    B.mark.push(A.aMark.getX(i), A.aMark.getY(i), A.aMark.getZ(i), A.aMark.getW(i));
    B.team.push(A.aTeam.getX(i), A.aTeam.getY(i), line ? 1 : 0);
    B.eye.push(0, 0, 0); B.pat.push(0, 0, 0, 0); B.lw.push(1); B.ld.push(1); B.uv.push(0, 0);
    for (let k = 0; k < 4; k++) { B.si.push(A.skinIndex.getComponent(i, k)); B.sw.push(A.skinWeight.getComponent(i, k)); }
  }
  const ix = g.index.array;
  for (let i = 0; i < ix.length; i++) { B.idx.push(ix[i] + off); if (line) B.lineIdx.push(ix[i] + off); }
  B.n += cnt;
}

function finish(B) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(B.pos, 3));
  // welded normals (the GLB splits vertices at part seams): the ink-line hull needs one normal per position
  const wn = new Float32Array(B.nrm.length), key = new Map();
  for (let i = 0; i < B.n; i++) {
    const k = `${Math.round(B.pos[i * 3] * 2e4)},${Math.round(B.pos[i * 3 + 1] * 2e4)},${Math.round(B.pos[i * 3 + 2] * 2e4)}`;
    let L = key.get(k); if (!L) key.set(k, (L = [])); L.push(i);
  }
  for (const L of key.values()) {
    let x = 0, y = 0, z = 0; for (const i of L) { x += B.nrm[i * 3]; y += B.nrm[i * 3 + 1]; z += B.nrm[i * 3 + 2]; }
    const l = Math.hypot(x, y, z) || 1; for (const i of L) { wn[i * 3] = x / l; wn[i * 3 + 1] = y / l; wn[i * 3 + 2] = z / l; }
  }
  // shading normals: heads bent up + forward (flat anime face light, as heroine-geo.js does)
  const sn = Float32Array.from(B.nrm);
  for (let i = 0; i < B.n; i++) {
    if (B.eye[i * 3] < 0.5) continue;
    const k = 0.7 * sstep(0.98, 1.06, B.pos[i * 3 + 1]);
    const nx = sn[i * 3], ny = sn[i * 3 + 1] + k * 0.75, nz = sn[i * 3 + 2] + k * 0.3, l = Math.hypot(nx, ny, nz) || 1;
    sn[i * 3] = nx / l; sn[i * 3 + 1] = ny / l; sn[i * 3 + 2] = nz / l;
  }
  g.setAttribute('normal', new THREE.Float32BufferAttribute(sn, 3));
  g.setAttribute('aBase', new THREE.Float32BufferAttribute(B.base, 3));
  g.setAttribute('aMark', new THREE.Float32BufferAttribute(B.mark, 4));
  g.setAttribute('aTeam', new THREE.Float32BufferAttribute(B.team, 3));
  g.setAttribute('aEye', new THREE.Float32BufferAttribute(B.eye, 3));
  g.setAttribute('aPat', new THREE.Float32BufferAttribute(B.pat, 4));
  g.setAttribute('aUv', new THREE.Float32BufferAttribute(B.uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(B.si, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(B.sw, 4));
  g.setIndex(B.idx); g.computeBoundingSphere();
  // ink line: per-vertex line colour = the art's dark ink, tinted a little by the material it outlines (dark brown on
  // cream, deep rose on pink, near-black on fur); team-coloured parts get a darkened team tint in the shader (w = 1)
  const lc = new Float32Array(B.n * 4);
  for (let i = 0; i < B.n; i++) {
    // near-black on fur, a dark brown on cream / white cloth, a dark rose-brown on pink (linear rgb)
    const r = B.base[i * 3], gg = B.base[i * 3 + 1], b = B.base[i * 3 + 2];
    const dk = B.ld[i] ?? 1;
    lc[i * 4] = (0.003 + r * 0.026) * dk; lc[i * 4 + 1] = (0.0028 + gg * 0.017) * dk; lc[i * 4 + 2] = (0.0026 + b * 0.011) * dk;
    lc[i * 4 + 3] = Math.max(B.lw[i], 1e-3) * (B.team[i * 3] > 0.5 ? -1 : 1);
  }
  const l = new THREE.BufferGeometry();
  l.setAttribute('position', g.getAttribute('position'));
  l.setAttribute('normal', new THREE.Float32BufferAttribute(wn, 3));
  l.setAttribute('aLine', new THREE.Float32BufferAttribute(lc, 4));
  for (const k of ['skinIndex', 'skinWeight']) l.setAttribute(k, g.getAttribute(k));
  l.setIndex(B.lineIdx); l.boundingSphere = g.boundingSphere;
  return { body: g, line: l };
}
