// SHIBA SPLASH map branding dressing (2026-12-13): visual-only boards, bunting and hanging banners added to every stage.
// Nothing here is a collider, a paint face or a nav node: the meshes live in the decor group only, so layouts,
// collision, spawns, turf grid and sightlines at play height are unchanged (everything hangs well above head height:
// spawn boards ≥ 4.8 m over the pads, bunting ≥ 7 m, banner bottoms ≥ 5 m).
//   · a double-sided SHIBA SPLASH board with the stage's Shiba name over each spawn pad (assets/skins/shiba/signs/<id>.png)
//   · a large camera-facing landmark name board high above the arena centre (bottom ≥ 14 m)
//   · paw bunting along all four arena edges, just inside the boundary
//   · tall SHIBA SPLASH banners (paw + wordmark, stage accent colour) hanging from the side edges
import * as THREE from 'three';

const CH = '#2e2b2a', CREAM = '#f6ead6', ORANGE = '#d9853b', SAKURA = '#e9b7c0', TEAL = '#7fb9c4';
const ACCENT = { tidewater: '#d9853b', kelpline: '#2f7a8c', halyard: '#346ea0', saltpan: '#c48c3c', crossmarket: '#be3c3c',
  lockgate: '#3c6e50', terraces: '#d66e78', harbour: '#28786e', rainline: '#785abe', cargo: '#284678' };
const loader = new THREE.TextureLoader();
const cache = new Map();
function tex(url) {
  if (!cache.has(url)) { const t = loader.load(url); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; cache.set(url, t); }
  return cache.get(url);
}
function paw(g, cx, cy, s, col) {
  g.fillStyle = col;
  g.beginPath(); g.ellipse(cx, cy + 0.25 * s, 0.55 * s, 0.42 * s, 0, 0, Math.PI * 2); g.fill();
  for (const [dx, dy, r] of [[-0.62, -0.3, 0.2], [-0.24, -0.62, 0.21], [0.24, -0.62, 0.21], [0.62, -0.3, 0.2]]) { g.beginPath(); g.arc(cx + dx * s, cy + dy * s, r * s, 0, Math.PI * 2); g.fill(); }
}

function pawTexture() {
  const key = 'paw-bunting';
  if (cache.has(key)) return cache.get(key);
  const c = document.createElement('canvas'); c.width = 1024; c.height = 128;
  const g = c.getContext('2d');
  const cols = [ORANGE, SAKURA, TEAL, CREAM];
  const n = 16, w = c.width / n;
  for (let i = 0; i < n; i++) {
    const x0 = i * w;
    g.fillStyle = cols[i % cols.length];
    g.beginPath(); g.moveTo(x0 + 2, 0); g.lineTo(x0 + w - 2, 0); g.lineTo(x0 + w - 2, 78); g.lineTo(x0 + w / 2, 124); g.lineTo(x0 + 2, 78); g.closePath(); g.fill();
    g.strokeStyle = CH; g.lineWidth = 4; g.stroke();
    paw(g, x0 + w / 2, 42, 30, CH);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping;
  cache.set(key, t); return t;
}

/** tall hanging banner: accent cloth, cream paw, SHIBA / SPLASH stacked, cream hem */
function bannerTexture(stageId) {
  const key = 'banner-' + stageId;
  if (cache.has(key)) return cache.get(key);
  const c = document.createElement('canvas'); c.width = 256; c.height = 640;
  const g = c.getContext('2d');
  const acc = ACCENT[stageId] || ORANGE;
  g.fillStyle = CH; g.fillRect(0, 0, 256, 640);
  g.fillStyle = acc; g.fillRect(8, 8, 240, 624);
  g.strokeStyle = CREAM; g.lineWidth = 6; g.strokeRect(22, 22, 212, 596);
  paw(g, 128, 150, 110, CREAM);
  g.fillStyle = CREAM; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = '900 64px Titan One, "Arial Black", sans-serif';
  g.fillText('SHIBA', 128, 330);
  g.fillText('SPLASH', 128, 410);
  g.font = '700 26px Rubik, Arial, sans-serif';
  g.fillText('SHIBA INU COMPANY', 128, 480);
  paw(g, 128, 555, 44, CREAM);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  cache.set(key, t); return t;
}

function board(out, signTex, frameMat, w, h, pos, rotY) {
  const g = new THREE.Group();
  g.position.copy(pos); g.rotation.y = rotY;
  const mat = new THREE.MeshStandardMaterial({ map: signTex, roughness: 0.7, metalness: 0 });
  const frame = new THREE.Mesh(new THREE.BoxGeometry(w + 0.4, h + 0.4, 0.16), frameMat);
  const a = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); a.position.z = 0.09;
  const b = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); b.position.z = -0.09; b.rotation.y = Math.PI;
  for (const m of [frame, a, b]) { m.castShadow = false; m.receiveShadow = false; g.add(m); }
  out.add(g);
  return g;
}

/** add the branding dressing for stage `stageId` into `group` (decor). Returns the group of added objects. */
export function buildShibaDressing(group, level, stageId) {
  const L = level.layout || {};
  const out = new THREE.Group(); out.name = 'shiba-dressing';
  const pads = level.spawnPads || [];
  const signTex = tex(`assets/skins/shiba/signs/${stageId}.png`);
  const frameMat = new THREE.MeshStandardMaterial({ color: CH, roughness: 0.6 });
  const B = level.bounds || L.bounds;

  // ---- name boards over the spawn pads
  const BW = 9.6, BH = 3.6;
  for (const p of pads) {
    const back = Math.sign(p.z || 1) * 1.6;
    const alongZ = Math.abs(p.z) >= Math.abs(p.x);   // spawns on the z axis → board faces along z
    const pos = alongZ ? new THREE.Vector3(p.x, (p.y || 0) + 6.6, p.z + back) : new THREE.Vector3(p.x + Math.sign(p.x || 1) * 1.6, (p.y || 0) + 6.6, p.z);
    let rotY;
    if (alongZ) rotY = p.z > 0 ? Math.PI : 0; else rotY = p.x > 0 ? -Math.PI / 2 : Math.PI / 2;
    const g = board(out, signTex, frameMat, BW, BH, pos, rotY);
    for (const sx of [-1, 1]) { const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.4, 8), frameMat); post.position.set(sx * (BW / 2 - 0.5), BH / 2 + 1.2, 0); g.add(post); }
  }

  if (B) {
    const cx = (B.minX + B.maxX) / 2, cz = (B.minZ + B.maxZ) / 2;
    const sx = B.maxX - B.minX, sz = B.maxZ - B.minZ;
    const groundY = pads.length ? Math.min(...pads.map((p) => p.y || 0)) : 0;
    // the long axis of the arena; the side edges run parallel to it
    const sidesRunAlongZ = sz >= sx;
    // ---- landmark name board: a large SHIBA SPLASH board with the map name, floating high above the arena centre
    // (bottom ≥ 14 m over the ground, well above play). It is a camera-facing sprite, so it reads from every overview,
    // stage-select and spawn camera whatever the stage rotation (kelpline / cargo are turned 35°).
    {
      const LW = 12, LH = 4.5;
      // hang the board in the upper part of the stage's establishing view: from the arena centre, part of the way toward
      // the layout's art camera (so it sits in front of centre landmarks such as the kelpline / cargo gantry crane)
      const TCAP = { tidewater: 0.1 };
      const ART = { halyard: { from: [-41, 16, -43], look: [-0.55, 6.92, 0.38] } };
      const art = L.art || ART[stageId];
      let px = cx, pz = cz;
      if (art && art.from) {
        const dx = art.from[0] - cx, dz = art.from[2] - cz, dl = Math.hypot(dx, dz) || 1;
        const t = Math.min(TCAP[stageId] ?? 0.42, 18 / dl);
        px = cx + dx * t; pz = cz + dz * t;
      }
      // per-stage height: chosen so the whole board sits inside that stage's wide establishing frame (projection check)
      const LIFT = { crossmarket: 9.6, lockgate: 8.4, tidewater: 10.0 };
      const cyb = groundY + (LIFT[stageId] ?? 13.2);
      const sm = new THREE.SpriteMaterial({ map: signTex, transparent: true, depthWrite: false, fog: false });
      const sp = new THREE.Sprite(sm);
      sp.scale.set(LW, LH, 1);
      sp.position.set(px, cyb, pz);
      sp.name = 'shiba-landmark';
      out.add(sp);
    }

    // ---- paw bunting along all four edges, just inside the boundary
    const bunt = (len, x, z, rotY) => {
      const bt = pawTexture().clone(); bt.needsUpdate = true;
      bt.repeat.set(Math.max(1, Math.round(len / 3.0)), 1);
      const mat = new THREE.MeshBasicMaterial({ map: bt, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide, fog: true });
      const seg = 32, geo = new THREE.PlaneGeometry(len, 1.7, seg, 1);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) { const u = (pos.getX(i) / len + 0.5) * Math.max(2, Math.round(len / 9)); pos.setY(i, pos.getY(i) - 0.4 * Math.abs(Math.sin(u * Math.PI))); }
      geo.computeVertexNormals();
      const m = new THREE.Mesh(geo, mat); m.position.set(x, groundY + 8.4, z); m.rotation.y = rotY; m.name = 'shiba-bunting'; out.add(m);
      const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, len, 6), frameMat);
      rope.rotation.z = Math.PI / 2; rope.rotation.y = rotY; rope.position.set(x, groundY + 9.25, z); out.add(rope);
    };
    const inX = 1.4, inZ = 1.4;
    bunt(sx - 2 * inX, cx, B.minZ + inZ, 0);
    bunt(sx - 2 * inX, cx, B.maxZ - inZ, 0);
    bunt(sz - 2 * inZ, B.minX + inX, cz, Math.PI / 2);
    bunt(sz - 2 * inZ, B.maxX - inX, cz, Math.PI / 2);

    // ---- hanging SHIBA SPLASH banners on the side edges (two per side, spaced along the edge)
    const bMat = new THREE.MeshStandardMaterial({ map: bannerTexture(stageId), roughness: 0.8, side: THREE.DoubleSide });
    const VW = 2.6, VH = 6.2;
    const span = sidesRunAlongZ ? sz : sx;
    for (const s of [-1, 1]) for (const k of [-0.3, 0.3]) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(VW, VH), bMat);
      m.name = 'shiba-banner';
      if (sidesRunAlongZ) { m.position.set(s < 0 ? B.minX + inX : B.maxX - inX, groundY + 9.25 - VH / 2 - 0.1, cz + k * span); m.rotation.y = Math.PI / 2; }
      else { m.position.set(cx + k * span, groundY + 9.25 - VH / 2 - 0.1, s < 0 ? B.minZ + inZ : B.maxZ - inZ); }
      out.add(m);
    }
  }
  group.add(out);
  return out;
}
