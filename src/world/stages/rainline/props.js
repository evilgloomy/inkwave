// Rainline Junction — stage prop pack + placements (owner: the rainline stage; see layout.js).
// register(D, H): builders prefixed 'rainline_'. PLACEMENTS: the half list (mirrored unless mirror: false).
// Cover is level geometry (inkable); props are dressing. Emissive parts use the kit's 'glow' material (unlit, colour
// × glow > 1 blooms; PropKit.setNight scales it with the night factor) — neon accents only, small and saturated.
import { K, CATWALK } from './layout.js';

const P = Math.PI, HP = P / 2;

export function register(D, H) {
  H.stagePalette?.('rainline', K);
  const NEON = { cyan: '#1ee6ff', pink: '#ff2eaa', amber: '#ffaa14', lime: '#96ff3c', violet: '#aa5aff' };
  const NEONS = Object.values(NEON);

  // megastructure face: panel seams, window strips (a few lit), pipe runs, a neon edge line now and then. Faces +Z;
  // origin = the face's bottom-centre
  function megaFace(B, w, y0, y1, o = {}) {
    const floor = 3.2;
    for (let y = y0; y + 0.6 < y1; y += floor) {
      B.box('paint', K.megaLt, w, 0.14, 0.12, 0, y, 0.06);
      const n = Math.max(1, Math.floor(w / 1.6));
      for (let i = 0; i < n; i++) {
        const x = -w / 2 + (w / n) * (i + 0.5), r = B.r();
        if (r < 0.62) {
          const lit = B.r() < 0.28;
          B.box(lit ? 'glow' : 'metal~ns', lit ? (B.r() < 0.5 ? '#ffd9a0' : '#9fd8ff') : K.glass, (w / n) * 0.7, 1.1, 0.03, x, y + 1.3, 0.04, lit ? { glow: 1.3 } : {});
        } else if (r < 0.75) {
          B.box('paint', K.ac, 0.8, 0.55, 0.45, x, y + 0.9, 0.24, { r: 0.03 });
          B.cyl('metal~ns', K.cable, 0.18, 0.02, x, y + 0.9, 0.47, { rx: HP, seg: 12 });
        }
      }
    }
    for (const px of [-w / 2 + 0.6, w / 2 - 0.9]) B.cyl('metal', K.cable, 0.09, y1 - y0, px, (y0 + y1) / 2, 0.15, { seg: 8 });
    if (o.neon) B.box('glow', o.neon, w, 0.06, 0.06, 0, y0 + 0.2, 0.08, { glow: 2.4 });
  }

  D.rainline_megaface = {
    desc: 'Megablock face dressing: floor bands, window strips (some lit, glowing at night), AC boxes, downpipes, an optional neon edge line. Faces +Z; pos = face bottom-centre.',
    params: { w: 'm', y0: 'm (3.4)', y1: 'top m', neon: 'neon edge colour' }, variants: 4, mount: 'wall',
    build(B, o) { megaFace(B, o.w ?? 10, o.y0 ?? 3.4, o.y1 ?? 16, o); },
  };

  D.rainline_tower = {
    desc: 'A tower outside the arena (skyline): dark body, lit window strips, a rooftop aviation light and antenna mast. Faces +Z.',
    params: { w: 'm', h: 'm', d: 'm' }, variants: 6, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 12, h = o.h ?? 40, d = o.d ?? 10;
      B.box('paint', o.color ?? '#4a4e58', w, h + 3, d, 0, h / 2 - 1.5, -d / 2, { r: 0.05 });
      B.push(0, 0, 0); megaFace(B, w, 3.4, h, { neon: B.r() < 0.5 ? NEONS[(B.r() * NEONS.length) | 0] : null }); B.pop();
      B.cyl('metal~ns', K.cable, 0.08, 6, w * 0.25, h + 3, -d / 2, { seg: 6 });
      B.sph('glow', '#ff3a3a', 0.18, w * 0.25, h + 6.1, -d / 2, { ws: 8, hs: 6, glow: 3 });
    },
  };

  D.rainline_rail = {
    desc: 'Steel safety railing along local +X: posts every 1.5 m, top + mid rails, a thin cyan LED strip under the top rail.',
    params: { length: 'm', led: 'bool' }, variants: 1, mount: 'ground',
    build(B, o) {
      const L = o.length ?? 10, n = Math.max(1, Math.round(L / 1.5));
      for (let i = 0; i <= n; i++) B.box('metal', K.panel, 0.06, 1.1, 0.06, (i * L) / n, 0.55, 0);
      B.box('metal', K.panel, L, 0.06, 0.08, L / 2, 1.08, 0, { r: 0.012 });
      B.box('metal', K.panel, L, 0.035, 0.035, L / 2, 0.55, 0, { r: 0.01 });
      if (o.led !== false) B.box('glow', NEON.cyan, L, 0.02, 0.02, L / 2, 1.02, 0.045, { glow: 2.2 });
    },
  };

  D.rainline_canopy = {
    desc: 'Skyway Station canopy over the platform: slim steel columns, a shallow roof slab at 6.6 m with a cyan light line along both edges, hanging LED tubes.',
    params: { w: 'm (24)', d: 'm (5.6)' }, variants: 1, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 24, d = o.d ?? 5.6, hY = 3.4;
      for (const x of [-w / 2 + 1, -w / 6, w / 6, w / 2 - 1]) { B.box('metal', K.beam, 0.22, hY, 0.22, x, hY / 2, 0); B.col(x - 0.11, 0, -0.11, x + 0.11, hY, 0.11); }
      B.box('paint', K.mega, w, 0.3, d, 0, hY + 0.15, 0, { r: 0.05 });
      for (const s of [-1, 1]) B.box('glow', NEON.cyan, w, 0.06, 0.06, 0, hY - 0.02, s * (d / 2 - 0.05), { glow: 2.6 });
      for (let i = 0; i < 6; i++) B.box('glow', '#e8f4ff', 1.6, 0.06, 0.06, -w / 2 + 2 + i * (w - 4) / 5, hY - 0.35, 0, { glow: 1.8 });
    },
  };

  D.rainline_liftframe = {
    desc: 'Glass lift-shaft frame: steel corner posts + floor rings over the (level) glass shaft, a cyan light band at the top, a lift car silhouette behind the glass.',
    params: { h: 'm (12)' }, variants: 1, mount: 'ground',
    build(B, o) {
      const h = o.h ?? 12, w = 2.04, d = 7.04;
      for (const x of [-w / 2, w / 2]) for (const z of [-d / 2, d / 2]) B.box('metal', K.beam, 0.12, h, 0.12, x, h / 2, z);
      for (let y = 3; y < h; y += 3) { B.box('metal~ns', K.beam, w, 0.1, 0.06, 0, y, d / 2); B.box('metal~ns', K.beam, w, 0.1, 0.06, 0, y, -d / 2); B.box('metal~ns', K.beam, 0.06, 0.1, d, w / 2, y, 0); B.box('metal~ns', K.beam, 0.06, 0.1, d, -w / 2, y, 0); }
      B.box('glow', NEON.cyan, w + 0.1, 0.12, d + 0.1, 0, h - 0.1, 0, { glow: 2.2 });
    },
  };

  D.rainline_kiosk = {
    desc: 'Noodle kiosk dressing on its (level) box: a counter lip, a pink lantern string and a steam hood on the roof edge, noren cloth over the serving hatch.',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      B.box('wood', '#6a4e40', 4.0, 0.08, 0.5, 0, 1.05, 1.75);
      for (let i = 0; i < 5; i++) B.sph('glow', i % 2 ? NEON.pink : NEON.amber, 0.12, -1.6 + i * 0.8, 2.0, 1.62, { ws: 8, hs: 6, glow: 2.2 });
      for (let i = 0; i < 4; i++) B.box('foliage', '#3a3f6a', 0.9, 0.55, 0.02, -1.4 + i * 0.93, 1.65, 1.52);
      B.box('metal', K.panel, 1.2, 0.5, 1.0, 1.2, 2.45, -0.5);
      B.cyl('metal', K.cable, 0.15, 1.2, 1.2, 3.3, -0.5, { seg: 10 });
    },
  };

  D.rainline_cables = {
    desc: 'A sagging bundle of cables slung across the alley at ≥ 5 m (decor only), with a pink pennant string.',
    params: { length: 'm', sag: 'm' }, variants: 3, mount: 'wall',
    build(B, o) {
      const L = o.length ?? 7, sag = o.sag ?? 0.6;
      for (let k = 0; k < 3; k++) {
        const pts = []; for (let i = 0; i <= 10; i++) { const t = i / 10; pts.push([t * L, -sag * 4 * t * (1 - t) - k * 0.12, k * 0.08]); }
        B.tube('metal~ns', K.cable, pts, 0.03, { radial: 4 });
      }
      if (B.r() < 0.6) for (let i = 1; i < 7; i++) { const t = i / 7; B.box('glow', NEONS[i % NEONS.length], 0.12, 0.12, 0.02, t * L, -sag * 4 * t * (1 - t) - 0.2, 0, { glow: 1.8 }); }
    },
  };

  D.rainline_helilights = {
    desc: 'Helipad edge lights: low amber pucks round the pad perimeter (flush, no collision).',
    params: { w: 'm', d: 'm' }, variants: 1, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 9, d = o.d ?? 10;
      for (let i = 0; i <= 6; i++) for (const s of [-1, 1]) { B.cyl('glow', NEON.amber, 0.08, 0.04, -w / 2 + 0.4 + (i * (w - 0.8)) / 6, 0.02, s * (d / 2 - 0.4), { seg: 8, glow: 2.6 }); B.cyl('glow', NEON.lime, 0.08, 0.04, s * (w / 2 - 0.4), 0.02, -d / 2 + 0.4 + (i * (d - 0.8)) / 6, { seg: 8, glow: 2.4 }); }
    },
  };

  D.rainline_lamp = {
    desc: 'Undercity light column: a slim dark post with a vertical cyan / pink LED strip and a downlight head.',
    params: { color: 'strip colour' }, variants: 2, mount: 'ground',
    build(B, o) {
      B.box('metal', K.cable, 0.18, 4.2, 0.18, 0, 2.1, 0);
      B.box('glow', o.color ?? NEON.cyan, 0.04, 3.2, 0.04, 0, 2.2, 0.1, { glow: 2.6 });
      B.box('metal', K.cable, 0.5, 0.12, 0.3, 0.16, 4.25, 0);
      B.box('glow', '#e8f4ff', 0.36, 0.03, 0.2, 0.16, 4.18, 0, { glow: 2.0 });
      B.col(-0.09, 0, -0.09, 0.09, 4.2, 0.09);
      B.blob(0.6, 0.6);
    },
  };

  D.rainline_catwalkrail = {
    desc: 'Cable-catwalk railings: posts + top rails along both sides of the sloped catwalk, LED strips under the rails. Built in world space from the layout CATWALK.',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      const { lo, hi, w, len } = CATWALK, ux = (hi[0] - lo[0]) / len, uz = (hi[2] - lo[2]) / len, nx = -uz, nz = ux;
      for (const s of [-1, 1]) {
        const ox = nx * s * (w / 2 + 0.06), oz = nz * s * (w / 2 + 0.06);
        const n = Math.round(len / 1.4);
        for (let i = 0; i <= n; i++) {
          const t = 0.06 + (i / n) * 0.88, y = lo[1] + (hi[1] - lo[1]) * t;
          B.box('metal', K.panel, 0.05, 1.1, 0.05, lo[0] + (hi[0] - lo[0]) * t + ox, y + 0.55, lo[2] + (hi[2] - lo[2]) * t + oz);
        }
        const a = [lo[0] + (hi[0] - lo[0]) * 0.06 + ox, lo[1] + (hi[1] - lo[1]) * 0.06 + 1.1, lo[2] + (hi[2] - lo[2]) * 0.06 + oz];
        const b = [lo[0] + (hi[0] - lo[0]) * 0.94 + ox, lo[1] + (hi[1] - lo[1]) * 0.94 + 1.1, lo[2] + (hi[2] - lo[2]) * 0.94 + oz];
        B.tube('metal', K.panel, [a, b], 0.03, { radial: 6 });
        B.tube('glow', NEON.pink, [[a[0], a[1] - 0.08, a[2]], [b[0], b[1] - 0.08, b[2]]], 0.012, { radial: 4, glow: 2.4 });
      }
    },
  };

  D.rainline_guiderail = {
    desc: 'Maglev guideway trim along local +X: the coil rails on the beam top and a cyan running light down each side.',
    params: { length: 'm' }, variants: 1, mount: 'ground',
    build(B, o) {
      const L = o.length ?? 13;
      for (const s of [-0.7, 0.7]) B.box('metal', K.panel, L, 0.25, 0.3, L / 2, 0.12, s);
      for (const s of [-1.23, 1.23]) B.box('glow', NEON.cyan, L, 0.05, 0.03, L / 2, -0.6, s, { glow: 2.0 });
    },
  };
}

// ================================================================================================ placements
const RT = HP;
export const PLACEMENTS = [
  // ---- megablock faces (upper storeys) into the alley + the plaza, their concourse ends
  { type: 'rainline_megaface', pos: [-24, 0, -18], rotY: RT, w: 24, y0: 3.4, y1: 16, neon: '#ff2eaa', variant: 0 },
  { type: 'rainline_megaface', pos: [-17, 0, -19], rotY: -RT, w: 22, y0: 3.4, y1: 16, variant: 1 },
  { type: 'rainline_megaface', pos: [-10, 0, -26.5], rotY: RT, w: 7, y0: 3.4, y1: 16, neon: '#1ee6ff', variant: 2 },
  { type: 'rainline_megaface', pos: [-10, 0, -10.5], rotY: RT, w: 5, y0: 3.4, y1: 16, variant: 3 },
  { type: 'rainline_megaface', pos: [-13.5, 0, -30], rotY: P, w: 7, y0: 7.2, y1: 16, variant: 0 },
  { type: 'rainline_megaface', pos: [-25.5, 0, -30], rotY: P, w: 3, y0: 3.4, y1: 16, variant: 1 },
  { type: 'rainline_megaface', pos: [-13.5, 0, -8], rotY: 0, w: 7, y0: 3.4, y1: 16, neon: '#ffaa14', variant: 2 },
  { type: 'rainline_megaface', pos: [-25.5, 0, -6], rotY: 0, w: 3, y0: 3.4, y1: 16, variant: 3 },
  // ---- the skyline: towers behind the rooftops, behind the megablocks and beyond the spawn decks (outside the arena)
  { type: 'rainline_tower', pos: [33, 0, -22], rotY: -RT, w: 18, h: 46, d: 10, variant: 0 },
  { type: 'rainline_tower', pos: [32, 0, -6], rotY: -RT, w: 10, h: 30, d: 8, variant: 1, color: '#525661' },
  { type: 'rainline_tower', pos: [-33, 0, -18], rotY: RT, w: 26, h: 52, d: 10, variant: 2 },
  { type: 'rainline_tower', pos: [-18, -3, -54], rotY: 0, w: 14, h: 36, d: 10, variant: 3 },
  { type: 'rainline_tower', pos: [18, -3, -56], rotY: 0, w: 16, h: 44, d: 10, variant: 4, color: '#474b56' },
  // ---- spawn: lift frames, concourse railings + LED strips
  { type: 'rainline_liftframe', pos: [-9, -3, -42.5], h: 12 },
  { type: 'rainline_liftframe', pos: [9, -3, -42.5], h: 12 },
  { type: 'rainline_rail', pos: [-27, 0, -38.92], rotY: 0, length: 17 },
  { type: 'rainline_rail', pos: [10, 0, -38.92], rotY: 0, length: 17 },
  // ---- Vending Alley: the kiosk, cable bundles overhead
  { type: 'rainline_kiosk', pos: [-22, 2.2, -10.5], rotY: RT },
  { type: 'rainline_cables', pos: [-24, 6.2, -27.5], rotY: 0, length: 7, sag: 0.7, variant: 0 },
  { type: 'rainline_cables', pos: [-24, 6.8, -15.5], rotY: 0, length: 7, sag: 0.5, variant: 1 },
  { type: 'rainline_cables', pos: [-24, 5.8, -7.5], rotY: 0, length: 7, sag: 0.8, variant: 2 },
  // ---- Rooftop Run: helipad lights, catwalk railings
  { type: 'rainline_helilights', pos: [22.5, 4.0, -15], w: 9, d: 10 },
  { type: 'rainline_catwalkrail', pos: [0, 0, 0] },
  // ---- lamps: concourse, plaza rim, undercity street
  { type: 'rainline_lamp', pos: [-12, 0, -31], color: '#1ee6ff' },
  { type: 'rainline_lamp', pos: [12.5, 0, -31], color: '#ff2eaa' },
  { type: 'rainline_lamp', pos: [-20.5, 0, -5.4], color: '#ff2eaa' },
  { type: 'rainline_lamp', pos: [24, 0, -5.4], color: '#1ee6ff' },
  // ---- the station: canopy over the platform (single), the guideway trim each way
  { type: 'rainline_canopy', pos: [0, 3.2, 0], w: 24, d: 5.6, mirror: false },
  { type: 'rainline_guiderail', pos: [14, 4.2, 0], rotY: 0, length: 13 },
];
