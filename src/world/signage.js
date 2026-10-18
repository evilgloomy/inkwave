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
//     edge    a light-coloured emissive edge strip round the board (hex) — the neon's bright rim
//     halo    a soft additive glow on the wall round the board (hex): a bloom-like wash that reads even without bloom
//   layout.pools = [{ at: [x, y, z], r, color, k? }]: soft additive light pools on the floor (or ry/rx-turned onto
//     a wall) under neon / lamps — coloured accent light that tints the surface and the ink on it without hiding it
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

let _radial = null;
function radialTex() {
  if (_radial) return _radial;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  _radial = new THREE.CanvasTexture(c); _radial.colorSpace = THREE.SRGBColorSpace;
  return _radial;
}
const mirrorAll = (list) => list.flatMap((s) => (s.mirror === false ? [s] : [s, { ...s, at: [-s.at[0], s.at[1], -s.at[2]], ry: (s.ry || 0) + Math.PI }]));

export function buildSignage(group, layout) {
  const list = (layout && layout.signs) || [];
  if (!list.length && !(layout && layout.pools && layout.pools.length)) return null;
  const art = layout.signArt || {};
  const all = mirrorAll(list);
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
  const glowMat = (c, gl) => {
    const k = `edge|${c}|${gl}`; let m = mats.get(k);
    if (!m) { m = new THREE.MeshBasicMaterial({ color: c }); m.userData.glow = gl; m.userData.base = new THREE.Color(c); glowing.push(m); mats.set(k, m); }
    return m;
  };
  const poolMat = (c, kk) => {
    const k = `pool|${c}|${kk}`; let m = mats.get(k);
    if (!m) {
      m = new THREE.MeshBasicMaterial({ map: radialTex(), color: c, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, fog: true });
      m.userData.pool = kk; m.userData.base = new THREE.Color(c); glowing.push(m); mats.set(k, m);
    }
    return m;
  };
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
    if (s.edge) {   // emissive rim strips (top / bottom / sides)
      const em = glowMat(s.edge, (s.glow || 2) * 0.9);
      const t = 0.035, z = th / 2 + 0.012;
      for (const [w, h, x, y] of [[s.w + 0.1, t, 0, s.h / 2 + 0.05], [s.w + 0.1, t, 0, -s.h / 2 - 0.05], [t, s.h + 0.1, s.w / 2 + 0.05, 0], [t, s.h + 0.1, -s.w / 2 - 0.05, 0]]) {
        const e = new THREE.Mesh(box, em); e.scale.set(w, h, t); e.position.set(x, y, z); g.add(e);
      }
    }
    if (s.halo) {   // soft additive wash on the wall round the board
      const hm = poolMat(s.halo, 0.55 * (s.glow || 2) / 2);
      const hp = new THREE.Mesh(plane, hm); hp.scale.set(s.w * 1.9 + 1.2, s.h * 1.9 + 1.2, 1); hp.position.z = 0.002; hp.renderOrder = 1; g.add(hp);
    }
    front.renderOrder = s.holo ? 2 : 0;
    root.add(g);
  }
  // floor light pools
  for (const p of mirrorAll((layout && layout.pools) || [])) {
    const m = new THREE.Mesh(plane, poolMat(p.color, p.k ?? 0.8));
    m.scale.set(p.r * 2, p.r * 2, 1);
    m.position.set(p.at[0], p.at[1] + 0.035, p.at[2]);
    m.rotation.set(p.rx ?? -Math.PI / 2, p.ry ?? 0, 0, 'YXZ');
    m.renderOrder = 1;
    root.add(m);
  }
  group.add(root);
  const out = {
    group: root,
    // k: environment night factor 0 (day) … 1 (night). Neon / holo glow: readable by day, blooming at night
    setNight(k = 0) {
      for (const m of glowing) {
        if (m.userData.pool != null) { m.color.copy(m.userData.base).multiplyScalar(m.userData.pool * (0.25 + 0.75 * k)); continue; }
        if (m.userData.base) { m.color.copy(m.userData.base).multiplyScalar(0.85 + (m.userData.glow - 0.85) * (0.35 + 0.65 * k)); continue; }
        const gl = m.userData.glow;
        const v = m.userData.holo ? (0.55 + 0.75 * k) * gl : (0.85 + (gl - 0.85) * (0.35 + 0.65 * k)) ;
        m.color.setScalar(Math.max(0.6, v));
      }
    },
  };
  out.setNight(0);
  return out;
}
