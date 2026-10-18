// INKWAVE — hi-fi heroine meshes (Blender-authored, tools/hifi/build.py → assets/characters/<hero>_<A|B>[_game].glb).
// The GLBs carry the same per-vertex paint layout heroine-geo.js builds procedurally (aBase / aMark / aTeam + aPat
// patterns) and are skinned to the shared heroine rig by bone NAME, so the procedural animation drives them unchanged.
// They replace the procedural body on the hero + game LOD tiers once loaded; the far tier (and any heroine / outfit
// without a GLB, or a failed load) keeps the procedural model. The tank comes from the procedural kit (heroTankGeo).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { BONE_INDEX } from './character-geo.js';
import { heroTankGeo } from './heroine-geo.js';

/** heroine → outfit indices that have hi-fi meshes */
export const HIFI = { chloe: [0] };
const LETTER = ['A', 'B'];
const BASE = new URL('../../assets/characters/', import.meta.url).href;
const _geo = new Map();     // `${hero}|${outfit}|hero|game` → { body, line, face }
let _loading = null;

// parts shaded as head (flat face light, drawn terminator, no cast shadow) — heroine-mats.js reads aEye.x. The blouse,
// collar and its buttons sit under the chin: the sheets keep them clean white, not in the head's cast shadow
const HEAD_PARTS = /^(head|ear[LR]|hbow|whiskers|blouse|collar|bbtn)/;
// ink line width per part (× the global width): thin on the knife pleats so the hull never shows in the valleys
const LINE_K = [[/^whiskers/, 0]];   // even weight everywhere, as inked on the sheets
const lineK = (n) => { for (const [re, k] of LINE_K) if (re.test(n)) return k; return 1; };

/** Hi-fi geometry for a heroine / outfit / LOD tier, or null (not authored, not loaded yet, or far tier). */
export function getHifiGeo(hero, outfit, tier) {
  if (tier === 'far') return null;
  return _geo.get(`${hero}|${outfit}|${tier === 'hero' ? 'hero' : 'game'}`) || null;
}

/** Load every authored GLB (once). Resolves when done; failures are logged and leave the procedural model in place. */
export function preloadHifi() {
  if (_loading) return _loading;
  const loader = new GLTFLoader();
  const jobs = [];
  for (const [hero, outfits] of Object.entries(HIFI)) for (const o of outfits) for (const tier of ['hero', 'game']) {
    const url = `${BASE}${hero}_${LETTER[o]}${tier === 'game' ? '_game' : ''}.glb`;
    jobs.push(loader.loadAsync(url).then((g) => { _geo.set(`${hero}|${o}|${tier}`, convert(g, hero, o, tier)); })
      .catch((e) => console.warn('[hifi] could not load', url, e?.message || e)));
  }
  _loading = Promise.all(jobs);
  return _loading;
}

const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

function convert(gltf, hero, outfit, tier) {
  const body = { pos: [], nrm: [], base: [], mark: [], team: [], eye: [], pat: [], lw: [], si: [], sw: [], idx: [], lineIdx: [], n: 0 };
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
    const pn = HEAD_PARTS.test(o.name) ? o.name : (o.parent?.name || o.name);
    const isHead = HEAD_PARTS.test(pn), lk = lineK(o.name) * lineK(pn);
    const off = body.n, cnt = A.position.count;
    for (let i = 0; i < cnt; i++) {
      body.pos.push(A.position.getX(i), A.position.getY(i), A.position.getZ(i));
      body.nrm.push(A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i));
      body.base.push(A._base.getX(i), A._base.getY(i), A._base.getZ(i));
      body.mark.push(A._mark.getX(i), A._mark.getY(i), A._mark.getZ(i), A._mark.getW(i));
      body.team.push(A._team.getX(i), A._team.getY(i), A._team.getZ(i));
      body.eye.push(isHead ? 1 : 0, 0, 0);
      body.pat.push(A._pat.getX(i), A._pat.getY(i), A._pat.getZ(i), A._pat.getW(i));
      body.sw.push(A.skinWeight.getX(i), A.skinWeight.getY(i), A.skinWeight.getZ(i), A.skinWeight.getW(i));
      body.lw.push(lk);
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
  const T = heroTankGeo(hero, outfit, tier);
  appendGeo(body, T.body, true, TANK_OFFSET[hero]);
  return { ...finish(body, T, hero), face, tris: body.idx.length / 3 };
}

// the sheets carry the tank lower on the back than the shared rig's tank bone (mesh offset only; the bone, and so the
// ink-level / spray anchors, stay put)
const TANK_OFFSET = { chloe: [0, -0.1, 0.02] };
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
    B.eye.push(0, 0, 0); B.pat.push(0, 0, 0, 0); B.lw.push(1);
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
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(B.si, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(B.sw, 4));
  g.setIndex(B.idx); g.computeBoundingSphere();
  // ink line: per-vertex line colour = the art's dark ink, tinted a little by the material it outlines (dark brown on
  // cream, deep rose on pink, near-black on fur); team-coloured parts get a darkened team tint in the shader (w = 1)
  const lc = new Float32Array(B.n * 4);
  for (let i = 0; i < B.n; i++) {
    // near-black on fur, a dark brown on cream / white cloth, a dark rose-brown on pink (linear rgb)
    const r = B.base[i * 3], gg = B.base[i * 3 + 1], b = B.base[i * 3 + 2];
    lc[i * 4] = 0.003 + r * 0.026; lc[i * 4 + 1] = 0.0028 + gg * 0.017; lc[i * 4 + 2] = 0.0026 + b * 0.011;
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
