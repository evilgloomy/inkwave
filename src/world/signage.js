// Stage signage: pre-baked sign textures (PNG, Chinese / neon lettering baked in — no web fonts) on thin boards placed
// by the stage layout. Pure dressing: no collision, no ink (signs hang on noPaint upper walls or over heads).
//
//   layout.signArt = { key: 'assets/stages/<id>/signs/<file>.png', … }
//   layout.signs   = [{ art, at: [x, y, z], w, h, ry, blade?, frame?, glow?, flicker?, mirror? }, …]
//     at      centre of the board (m);  w × h  its size (m);  ry  the way its face looks (radians about +Y, 0 = +Z)
//     blade   a projecting double-sided board (both faces readable), else a flat board facing ry
//     arm     (blade) local-x offset of the wall it hangs from: bracket arms at its top + bottom
//     frame   board-edge colour (hex) or false for a bare plane (holograms)
//     glow    emissive / neon strength (0 = painted board). Scaled up by the night factor (setNight) and pushed past
//             1 so it blooms; a glowing sign is unlit by the sun (MeshBasic), so it reads as light, not paint
//     holo    see-through hologram (additive, double-sided, no frame)
//   Entries are mirrored (x, z) → (-x, -z), ry + π, like the layout's half list, unless mirror: false.
import * as THREE from 'three';

const loader = new THREE.TextureLoader();
const texCache = new Map();
function tex(url) {
  let t = texCache.get(url);
  if (!t) {
    t = loader.load(url, undefined, undefined, () => console.warn('[inkwave] sign texture missing', url));
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    texCache.set(url, t);
  }
  return t;
}

export function buildSignage(group, layout) {
  const list = layout && layout.signs;
  if (!list || !list.length) return null;
  const art = layout.signArt || {};
  const all = [];
  for (const s of list) {
    all.push(s);
    if (s.mirror !== false) all.push({ ...s, at: [-s.at[0], s.at[1], -s.at[2]], ry: (s.ry || 0) + Math.PI });
  }
  const mats = new Map();   // one material per (texture, kind)
  const glowing = [];
  const matFor = (s) => {
    const url = art[s.art] || s.art;
    const k = `${url}|${s.glow || 0}|${s.holo ? 1 : 0}`;
    let m = mats.get(k);
    if (m) return m;
    const map = tex(url);
    if (s.glow || s.holo) {
      m = new THREE.MeshBasicMaterial({ map, transparent: true, alphaTest: s.holo ? 0 : 0.35, side: s.holo ? THREE.DoubleSide : THREE.FrontSide, depthWrite: !s.holo, blending: s.holo ? THREE.AdditiveBlending : THREE.NormalBlending, fog: true });
      m.userData.glow = s.glow || 1; m.userData.holo = !!s.holo;
      glowing.push(m);
    } else {
      m = new THREE.MeshStandardMaterial({ map, transparent: false, alphaTest: 0.35, roughness: 0.78, metalness: 0 });
    }
    mats.set(k, m);
    return m;
  };
  const frameMats = new Map();
  const frameMat = (c) => { let m = frameMats.get(c); if (!m) { m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, metalness: 0.3 }); frameMats.set(c, m); } return m; };
  const plane = new THREE.PlaneGeometry(1, 1);
  const flipped = plane.clone(); flipped.rotateY(Math.PI);   // the blade's back face (turned round: reads left-to-right too)
  const box = new THREE.BoxGeometry(1, 1, 1);
  const root = new THREE.Group(); root.name = 'signage';
  for (const s of all) {
    const g = new THREE.Group();
    g.position.set(...s.at); g.rotation.y = s.ry || 0;
    const m = matFor(s);
    const th = s.blade ? 0.08 : 0.05;
    const front = new THREE.Mesh(plane, m); front.scale.set(s.w, s.h, 1); front.position.z = th / 2 + 0.004;
    g.add(front);
    if (s.blade) { const back = new THREE.Mesh(flipped, m); back.scale.set(s.w, s.h, 1); back.position.z = -th / 2 - 0.004; g.add(back); }
    if (s.frame !== false && !s.holo) {
      const fr = new THREE.Mesh(box, frameMat(s.frame || '#3a3430'));
      fr.scale.set(s.w + 0.06, s.h + 0.06, th); fr.castShadow = true; fr.receiveShadow = true;
      g.add(fr);
      if (s.arm) {   // a blade's bracket arms back to the wall (s.arm = the wall's offset along the board's local x)
        for (const y of [s.h / 2 + 0.07, -s.h / 2 - 0.07]) {
          const arm = new THREE.Mesh(box, frameMat('#2e3134'));
          arm.scale.set(Math.abs(s.arm), 0.05, 0.05); arm.position.set(s.arm / 2, y, 0);
          g.add(arm);
        }
      }
    }
    front.renderOrder = s.holo ? 2 : 0;
    root.add(g);
  }
  group.add(root);
  const out = {
    group: root,
    // k: environment night factor 0 (day) … 1 (night). Neon / holo glow: readable by day, blooming at night
    setNight(k = 0) {
      for (const m of glowing) {
        const gl = m.userData.glow;
        const v = m.userData.holo ? (0.55 + 0.75 * k) * gl : (0.85 + (gl - 0.85) * (0.35 + 0.65 * k)) ;
        m.color.setScalar(Math.max(0.6, v));
      }
    },
  };
  out.setNight(0);
  return out;
}
