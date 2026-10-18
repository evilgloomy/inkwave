// Harbour Steps — stage prop pack + placements (owner: the harbour stage; see layout.js).
//
// register(D, H): this stage's builders (types prefixed 'harbour_'), same contract as the other stage packs.
// PLACEMENTS: the half list (mirrored (x, z) → (-x, -z), rotY + π, unless mirror: false).
// Everything here is dressing on top of the level blocks: the cover you fight round is level geometry (inkable), so the
// props carry almost no colliders (lamp posts + tram-stop posts only — slim, un-inkable, like every stage's lamps).
import { K } from './layout.js';

const P = Math.PI, HP = P / 2;

export function register(D, H) {
  H.stagePalette?.('harbour', K);
  const C = {
    frame: '#d9cfbd', glass: K.glass, iron: K.iron, ac: '#c8c9c4', acDk: '#8f948f', tank: '#9fb0b2', laundry: ['#d8c9b0', '#a8b8c4', '#c9a0a0', '#e8e2d4', '#9fb59a'],
    jadeIron: '#55786a', bamboo: K.bamboo, net: '#6e8a62', awning: K.awning, tin: K.tin, roof: K.jadeRoof, cream: K.tramCream,
  };

  // windows / AC units / balconies / laundry on a tenement face (faces +Z; origin at the face's bottom-centre)
  function facade(B, w, y0, y1, o = {}) {
    const bay = o.bay ?? 2.4, floor = o.floor ?? 3.0;
    const nb = Math.max(1, Math.floor(w / bay)), bw = w / nb;
    for (let f = 0, y = y0 + 0.6; y + 1.6 < y1; f++, y += floor) {
      for (let i = 0; i < nb; i++) {
        const x = -w / 2 + bw * (i + 0.5);
        const r = B.r();
        B.box('paint', C.frame, bw * 0.62 + 0.12, 1.5, 0.06, x, y + 0.75, 0.03, { r: 0.01 });
        B.box('metal~ns', C.glass, bw * 0.62, 1.38, 0.02, x, y + 0.75, 0.065, { r: 0.004 });
        // window grille (iron bars) on some, an AC unit under others, a little balcony cage on a few
        if (r < 0.4) for (let k = -2; k <= 2; k++) B.box('metal~ns', C.iron, 0.025, 1.38, 0.025, x + k * bw * 0.13, y + 0.75, 0.1);
        if (r > 0.45 && r < 0.8) {
          B.box('paint', C.ac, 0.7, 0.45, 0.42, x + (B.r() - 0.5) * 0.4, y - 0.05, 0.25, { r: 0.03 });
          B.cyl('metal~ns', C.acDk, 0.15, 0.02, x, y - 0.05, 0.465, { rx: HP, seg: 12 });
        }
        if (r >= 0.8) {
          B.box('metal', C.jadeIron, bw * 0.8, 0.05, 0.7, x, y - 0.02, 0.35);
          for (let k = 0; k <= 6; k++) B.box('metal~ns', C.jadeIron, 0.025, 1.0, 0.025, x - bw * 0.4 + (k * bw * 0.8) / 6, y + 0.5, 0.7);
          B.box('metal', C.jadeIron, bw * 0.8, 0.04, 0.04, x, y + 1.0, 0.7);
        }
        if (B.r() < 0.22) {   // a laundry pole out of the window with a few shirts on it
          B.cyl('wood~ns', C.bamboo, 0.025, 1.6, x, y + 1.45, 0.8, { rx: HP, seg: 6 });
          for (let k = 0; k < 3; k++) B.box('wood~ns', C.laundry[(i + f + k) % C.laundry.length], 0.34, 0.5, 0.02, x + (k - 1) * 0.42, y + 1.18, 0.4 + k * 0.4, { ry: HP });
        }
      }
      B.box('paint', K.shade, w, 0.12, 0.1, 0, y - 0.32, 0.05);   // floor string course
    }
  }

  D.harbour_facade = {
    desc: 'Tong lau upper storeys dressing for one wall face: framed windows (some with iron grilles), AC units, small jade-iron balcony cages, bamboo laundry poles, floor string courses. Faces +Z; pos = the face bottom-centre.',
    params: { w: 'face width m', y0: 'first storey line (3.2)', y1: 'top of wall', bay: 'window bay m (2.4)' }, variants: 4, mount: 'wall',
    build(B, o) { facade(B, o.w ?? 10, o.y0 ?? 3.2, o.y1 ?? 12, o); },
  };

  D.harbour_roof = {
    desc: 'Tenement rooftop clutter: parapet, a water tank on legs, a lift-room box, TV aerials. Origin = roof centre at roof height.',
    params: { w: 'roof x m', d: 'roof z m' }, variants: 4, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 4, d = o.d ?? 10;
      for (const s of [-1, 1]) { B.box('paint', K.shade, w, 0.7, 0.18, 0, 0.35, s * (d / 2 - 0.09)); B.box('paint', K.shade, 0.18, 0.7, d, s * (w / 2 - 0.09), 0.35, 0); }
      const tz = (B.r() - 0.5) * (d - 3);
      for (const a of [[-0.6, -0.6], [0.6, -0.6], [-0.6, 0.6], [0.6, 0.6]]) B.box('metal', C.iron, 0.08, 1.2, 0.08, a[0], 0.6, tz + a[1]);
      B.cyl('paint', C.tank, 0.8, 1.4, 0, 1.9, tz, { seg: 16 });
      B.box('paint', K.render, Math.min(2.4, w - 0.8), 2.2, 2.4, 0, 1.1, -tz * 0.6 + (tz > 0 ? -2 : 2));
      for (let i = 0; i < 2; i++) {
        const ax = (B.r() - 0.5) * (w - 1), az = (B.r() - 0.5) * (d - 1);
        B.cyl('metal~ns', C.iron, 0.02, 2.2, ax, 1.1, az, { seg: 5 });
        for (let k = 0; k < 4; k++) B.cyl('metal~ns', C.iron, 0.012, 0.9 - k * 0.15, ax, 1.6 + k * 0.18, az, { rz: HP, seg: 4 });
      }
    },
  };

  D.harbour_backdrop = {
    desc: 'A whole tenement block standing outside the playable area (skyline): body + windowed front face + rooftop clutter. Faces +Z.',
    params: { w: 'm', h: 'm', d: 'm', color: 'body' }, variants: 6, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 10, h = o.h ?? 18, d = o.d ?? 10;
      B.box('paint', o.color ?? K.render, w, h + 2, d, 0, h / 2 - 1, -d / 2, { r: 0.05 });
      B.push(0, 0, 0); facade(B, w, 3.2, h, { bay: 2.6 }); B.pop();
      B.push(0, h, -d / 2); D.harbour_roof.build(B, { w, d }); B.pop();
    },
  };

  D.harbour_rail = {
    desc: 'Harbour railing along local +X: jade-painted iron posts every 1.5 m, a top rail and two lower rails. Visual for a rail block.',
    params: { length: 'm' }, variants: 1, mount: 'ground',
    build(B, o) {
      const L = o.length ?? 10, n = Math.max(1, Math.round(L / 1.5));
      for (let i = 0; i <= n; i++) B.box('metal', C.jadeIron, 0.06, 1.1, 0.06, (i * L) / n, 0.55, 0);
      for (const y of [1.08, 0.72, 0.36]) B.box('metal', C.jadeIron, L, y > 1 ? 0.06 : 0.035, y > 1 ? 0.07 : 0.035, L / 2, y, 0, { r: 0.012 });
    },
  };

  D.harbour_lamp = {
    desc: 'Harbour street lamp: slim jade post, a crook arm and a warm lantern (glows at dusk). Faces the arm along +X.',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      B.cyl('metal', C.jadeIron, 0.14, 0.4, 0, 0.2, 0, { seg: 12 });
      B.cyl('metal', C.jadeIron, 0.065, 4.6, 0, 2.5, 0, { seg: 10, r2: 0.05 });
      B.tube('metal', C.jadeIron, [[0, 4.6, 0], [0.2, 4.95, 0], [0.6, 5.0, 0], [0.85, 4.85, 0]], 0.035);
      B.box('metal', C.iron, 0.36, 0.12, 0.36, 0.85, 4.8, 0, { r: 0.03 });
      B.box('glow', '#ffdca0', 0.26, 0.32, 0.26, 0.85, 4.58, 0, { glow: 1.6, r: 0.02 });
      B.col(-0.14, 0, -0.14, 0.14, 4.6, 0.14);
      B.blob(0.7, 0.7);
    },
  };

  D.harbour_tramstop = {
    desc: 'Tram-stop shelter on its island: two posts, a curved jade canopy at 2.75 m, a perch rail, a litter bin. Sign board is signage.',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      for (const x of [-3.6, 3.6]) { B.box('metal', C.jadeIron, 0.1, 2.75, 0.1, x, 1.375, -0.45); B.col(x - 0.06, 0, -0.51, x + 0.06, 2.75, -0.39); }
      B.box('metal', C.jadeIron, 8.0, 0.08, 1.6, 0, 2.8, 0, { r: 0.03 });
      B.box('paint', C.cream, 8.0, 0.18, 0.08, 0, 2.7, 0.8);
      B.box('metal', C.iron, 3.0, 0.06, 0.12, 0, 0.75, -0.45);
      B.cyl('metal', C.iron, 0.2, 0.7, 2.6, 0.35, -0.2, { seg: 12 });
    },
  };

  D.harbour_pavilion = {
    desc: 'Pier pavilion top: a jade hipped tile roof with cream eaves and a round clock face on its sea-facing side. Origin = top of the block (2 x 2 m).',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      B.box('paint', C.cream, 2.5, 0.22, 2.5, 0, 0.11, 0);
      B.add('paint', H.latheGeo([[1.75, 0], [1.2, 0.55], [0.3, 1.1], [0, 1.15]], 4), C.roof, 0, 0.22, 0, { ry: P / 4 });
      B.sph('gloss', '#c9a24e', 0.12, 0, 1.45, 0, { ws: 10, hs: 6 });
      B.cyl('paint', C.cream, 0.55, 0.06, 0, -1.2, 1.03, { rx: HP, seg: 24 });
      B.box('paint', '#3a3430', 0.04, 0.4, 0.02, 0, -1.08, 1.07);
      B.box('paint', '#3a3430', 0.3, 0.04, 0.02, 0.12, -1.2, 1.07);
    },
  };

  D.harbour_scaffold = {
    desc: 'Bamboo scaffold round the scaffold deck: a grid of bamboo poles lashed with ledgers, green safety netting on the far side. Origin = deck bottom-left corner; w along +X, d along +Z.',
    params: { w: 'm', d: 'm', h: 'pole height m' }, variants: 1, mount: 'ground',
    build(B, o) {
      const w = o.w ?? 4, d = o.d ?? 4.3, h = o.h ?? 7;
      const xs = [0, w / 2, w], zs = [0, d];
      for (const x of xs) for (const z of zs) B.cyl('wood', C.bamboo, 0.045, h, x, h / 2, z, { seg: 7 });
      for (const y of [1.2, 2.4, 3.6, 4.8, 6.0]) {
        for (const z of zs) B.cyl('wood~ns', C.bamboo, 0.035, w, w / 2, y, z, { rz: HP, seg: 6 });
        for (const x of [0, w]) B.cyl('wood~ns', C.bamboo, 0.035, d, x, y, d / 2, { rx: HP, seg: 6 });
      }
      B.box('foliage', C.net, w, h - 2.6, 0.02, w / 2, 2.6 + (h - 2.6) / 2, d + 0.06, { r: 0 });
    },
  };

  D.harbour_shade = {
    desc: 'Market-stall sunshade: a pole and a square canvas canopy at 2.9 m (above a kid standing on the stall).',
    params: { color: 'canvas' }, variants: 1, mount: 'ground',
    build(B, o) {
      B.cyl('metal~ns', C.iron, 0.03, 2.9, 0, 1.45, 0, { seg: 6 });
      B.add('foliage', H.latheGeo([[1.45, 0], [0.05, 0.32], [0, 0.33]], 4), o.color ?? C.awning, 0, 2.85, 0, { ry: P / 4 });
    },
  };

  D.harbour_stools = {
    desc: 'Three red plastic dai pai dong stools round a table (no collision).',
    params: {}, variants: 3, mount: 'ground',
    build(B) {
      for (let i = 0; i < 3; i++) {
        const a = B.r(0, P * 2), r = 1.2;
        B.cyl('rubber', '#b8665e', 0.17, 0.45, Math.cos(a) * r, 0.225, Math.sin(a) * r, { seg: 10, r2: 0.2 });
      }
    },
  };

  D.harbour_tree = {
    desc: 'Terrace tree (a banyan-ish canopy of foliage puffs on a stout trunk) in a granite planter ring. Trunk collider only.',
    params: { s: 'scale (1)' }, variants: 3, mount: 'ground',
    build(B, o) {
      const s = o.s ?? 1;
      B.cyl('paint', K.retain, 0.75, 0.45, 0, 0.225, 0, { seg: 16 });
      B.cyl('wood', '#7a6650', 0.22 * s, 3.2 * s, 0, 1.6 * s, 0, { seg: 9, r2: 0.16 * s });
      for (let i = 0; i < 7; i++) {
        const a = (i / 7) * P * 2 + B.r(0, 0.6), r = i ? B.r(0.9, 1.5) * s : 0;
        B.add('foliage', H.blobGeo(B.r(0.9, 1.25) * s, 1, i + 3), i % 2 ? '#6e8a62' : '#7d9a6c', Math.cos(a) * r, (3.4 + B.r(-0.3, 0.5)) * s, Math.sin(a) * r);
      }
      B.col(-0.3, 0, -0.3, 0.3, 3 * s, 0.3);
      B.blob(2.4 * s, 2.4 * s);
    },
  };

  // ---- street clutter (dressing only: no colliders, kept against the walls / overhead)
  D.harbour_goods = {
    desc: 'Shop-front goods against a wall (wall at local z=0, goods out to z≈0.6): fruit / veg crates on a low rack, rice sacks + baskets, or hardware (buckets, brooms, a stack of stools); a hanging row of goods under the fascia. No collision.',
    params: { w: 'm (2.6)', kind: 'fruit|dried|hardware' }, variants: 6, mount: 'wall',
    build(B, o) {
      const w = o.w ?? 2.6, kind = o.kind ?? ['fruit', 'dried', 'hardware'][(o.variant ?? 0) % 3];
      const FR = ['#d98a3a', '#c9b24a', '#7f9a55', '#b8564a', '#e0b860'];
      if (kind === 'fruit') {
        B.box('wood', '#8a6a4a', w, 0.06, 0.62, 0, 0.45, 0.32);
        for (const y of [0.18, 0.45]) for (let i = 0; i < Math.floor(w / 0.55); i++) {
          const x = -w / 2 + 0.3 + i * 0.55;
          B.box('wood', '#b59a72', 0.5, 0.2, 0.42, x, y + 0.1, 0.3);
          const c = FR[(i * 3 + (y > 0.3 ? 1 : 0) + (o.variant ?? 0)) % FR.length];
          for (let k = 0; k < 4; k++) B.sph('paint~ns', c, 0.07, x - 0.13 + (k % 2) * 0.24, y + 0.24, 0.22 + ((k >> 1) * 0.16), { ws: 7, hs: 5 });
        }
      } else if (kind === 'dried') {
        for (let i = 0; i < Math.floor(w / 0.6); i++) {
          const x = -w / 2 + 0.3 + i * 0.6;
          B.cyl('foliage', i % 2 ? '#d8c9a8' : '#c4ad80', 0.24, 0.55, x, 0.28, 0.3, { seg: 10, r2: 0.2 });
          B.cyl('wood', '#a3844f', 0.2, 0.18, x, 0.65, 0.3, { seg: 10, r2: 0.24, open: true });
        }
      } else {
        for (let i = 0; i < Math.floor(w / 0.5); i++) {
          const x = -w / 2 + 0.25 + i * 0.5;
          if (i % 3 === 0) { for (let k = 0; k < 4; k++) B.cyl('rubber', '#b8665e', 0.17, 0.08, x, 0.06 + k * 0.1, 0.25, { seg: 10, r2: 0.2 }); }
          else if (i % 3 === 1) B.cyl('metal', i % 2 ? '#7f9aa8' : '#c9b24a', 0.16, 0.32, x, 0.16, 0.25, { seg: 12, r2: 0.13, open: true });
          else { B.cyl('wood~ns', '#c4ad80', 0.015, 1.2, x, 0.6, 0.08, { seg: 5, rx: -0.12 }); B.box('foliage', '#8a7a5a', 0.22, 0.25, 0.06, x, 1.15, 0.16, { rx: -0.12 }); }
        }
      }
      // a hanging row under the fascia: a rail with bags / baskets / dried goods on hooks
      B.cyl('metal~ns', '#4f5a5a', 0.015, w, 0, 2.55, 0.32, { rz: HP, seg: 5 });
      for (let i = 0; i < Math.floor(w / 0.35); i++) {
        const x = -w / 2 + 0.2 + i * 0.35, c = ['#b8837a', '#c4ad80', '#8fa39a', '#d8c9a8', '#a5655c'][(i + (o.variant ?? 0)) % 5];
        B.box('foliage', c, 0.2, 0.3 + B.r(0, 0.2), 0.05, x, 2.3, 0.32);
      }
    },
  };

  D.harbour_laundry = {
    desc: 'Overhead laundry: a line slung across the street (local +X, length L, gentle sag) hung with shirts, towels and sheets; decor only, kept at 6 m+.',
    params: { length: 'm', sag: 'm' }, variants: 4, mount: 'wall',
    build(B, o) {
      const L = o.length ?? 10, sag = o.sag ?? 0.5, n = 16;
      const pts = []; for (let i = 0; i <= n; i++) { const t = i / n; pts.push([t * L, -sag * 4 * t * (1 - t), 0]); }
      B.tube('metal~ns', '#3a3430', pts, 0.012, { radial: 3 });
      for (let i = 1; i < 12; i++) {
        if (B.r() < 0.25) continue;
        const t = i / 12, x = t * L, y = -sag * 4 * t * (1 - t), big = B.r() < 0.3;
        B.box('foliage', C.laundry[(i + (o.variant ?? 0)) % C.laundry.length], big ? 0.8 : 0.42, big ? 1.0 : 0.55, 0.02, x, y - (big ? 0.5 : 0.3), 0, { ry: B.r(-0.2, 0.2) });
      }
    },
  };

  D.harbour_ferry = {
    desc: 'A Star-style harbour ferry moored off the pier (outside the arena): green lower hull, cream upper deck with windows, a funnel. Faces +X.',
    params: {}, variants: 2, mount: 'water',
    build(B) {
      B.box('paint', '#4f7a63', 16, 1.6, 5, 0, 0.2, 0, { r: 0.3 });
      B.box('paint', C.cream, 13, 1.2, 4.4, 0, 1.6, 0, { r: 0.1 });
      B.box('paint', C.cream, 10, 1.1, 4.0, 0, 2.75, 0, { r: 0.1 });
      for (let i = 0; i < 10; i++) for (const s of [-1, 1]) B.box('metal~ns', C.glass, 0.8, 0.55, 0.02, -5.6 + i * 1.25, 1.7, s * 2.21);
      B.box('paint', '#4f7a63', 13.4, 0.12, 4.8, 0, 3.35, 0);
      B.cyl('paint', '#e6dccb', 0.45, 1.3, 2.5, 3.9, 0, { seg: 12 });
      B.cyl('paint', '#3a3430', 0.47, 0.3, 2.5, 4.4, 0, { seg: 12 });
    },
  };

  D.harbour_tramkit = {
    desc: 'Tram roof + running gear dressing: trolley pole and bow, roof boards, headlamps, skirt and wheels (the body is a level block 13 x 2.6 x 3.2).',
    params: {}, variants: 1, mount: 'ground',
    build(B) {
      B.box('paint', '#e2d8c4', 12.6, 0.12, 2.4, 0, 3.26, 0, { r: 0.05 });
      B.box('metal', C.iron, 1.2, 0.25, 0.9, 0, 3.4, 0);
      B.tube('metal~ns', C.iron, [[0, 3.5, 0], [-2.2, 4.6, 0], [-3.6, 5.2, 0]], 0.03);
      B.box('metal~ns', C.iron, 0.12, 0.1, 1.2, -3.6, 5.22, 0);
      for (const x of [-4.2, 4.2]) for (const s of [-1, 1]) B.cyl('metal', '#2c3236', 0.34, 0.12, x, 0.13, s * 1.24, { rx: HP, seg: 14 });
      for (const x of [-6.52, 6.52]) for (const s of [-0.85, 0.85]) B.cyl('glow', '#fff1cf', 0.09, 0.03, x, 0.75, s, { rz: HP, seg: 10, glow: 1.4 });
    },
  };

  D.harbour_wires = {
    desc: 'Tram overhead wire on two jade span poles across the street (pole bases outside the tram street, at the arena edge). Wire along +X.',
    params: { length: 'm' }, variants: 1, mount: 'ground',
    build(B, o) {
      const L = o.length ?? 56;
      B.cyl('metal~ns', '#2c3236', 0.012, L, 0, 5.25, 0, { rz: HP, seg: 4 });
    },
  };
}

// ================================================================================================ placements
const RT = P / 2;   // a face looking +X
export const PLACEMENTS = [
  // ---- tong lau upper storeys (facades on the faces that look into the arena), roofs
  { type: 'harbour_facade', pos: [-24, 0, -19.5], rotY: RT, w: 29, y0: 4.4, y1: 13, variant: 0 },
  { type: 'harbour_facade', pos: [-26, 0, -34], rotY: P, w: 4, y0: 4.4, y1: 13, variant: 1 },
  { type: 'harbour_facade', pos: [-14, 0, -28.5], rotY: -RT, w: 11, y0: 4.4, y1: 12, variant: 2 },
  { type: 'harbour_facade', pos: [-9, 0, -28.5], rotY: RT, w: 11, y0: 4.4, y1: 12, variant: 3 },
  { type: 'harbour_facade', pos: [-14, 0, -12.25], rotY: -RT, w: 14.5, y0: 4.4, y1: 12, variant: 1 },
  { type: 'harbour_facade', pos: [-9, 0, -12.25], rotY: RT, w: 14.5, y0: 4.4, y1: 12, variant: 2 },
  { type: 'harbour_facade', pos: [-11.5, 0, -34], rotY: P, w: 5, y0: 4.4, y1: 12, variant: 0 },
  { type: 'harbour_facade', pos: [-11.5, 0, -5], rotY: 0, w: 5, y0: 4.4, y1: 12, variant: 3 },
  { type: 'harbour_facade', pos: [-26, 0, -5], rotY: 0, w: 4, y0: 4.4, y1: 13, variant: 2 },
  { type: 'harbour_roof', pos: [-26, 13, -19.5], w: 4, d: 29, variant: 0 },
  { type: 'harbour_roof', pos: [-11.5, 12, -28.5], w: 5, d: 11, variant: 1 },
  { type: 'harbour_roof', pos: [-11.5, 12, -12.25], w: 5, d: 14.5, variant: 2 },
  // ---- the skyline: tenements behind the hillside + a tall block behind the market row (outside the arena)
  { type: 'harbour_backdrop', pos: [33, 3.6, -10], rotY: -RT, w: 14, h: 22, d: 8, variant: 0 },
  { type: 'harbour_backdrop', pos: [33, 1.2, -27], rotY: -RT, w: 16, h: 26, d: 8, variant: 1, color: '#dcd0bd' },
  { type: 'harbour_backdrop', pos: [-33, 0, -20], rotY: RT, w: 30, h: 30, d: 8, variant: 2, color: '#d6cbb8' },
  // ---- ferry pier: pavilion roofs, a ferry alongside each pier (out in the harbour), sea railings
  { type: 'harbour_pavilion', pos: [8, 6.5, -45], rotY: 0 },
  { type: 'harbour_pavilion', pos: [-8, 6.5, -45], rotY: 0 },
  { type: 'harbour_ferry', pos: [-16, -1.6, -50.5], rotY: 0 },
  { type: 'harbour_rail', pos: [-28, 0, -39.92], rotY: 0, length: 19 },
  { type: 'harbour_rail', pos: [15, 0, -39.92], rotY: 0, length: 13 },
  { type: 'harbour_rail', pos: [-8.92, 0, -40], rotY: RT, length: 4 },
  { type: 'harbour_rail', pos: [14.92, 0, -40], rotY: RT, length: 6 },
  { type: 'harbour_rail', pos: [9, 0, -45.92], rotY: 0, length: 6 },
  // ---- lamps along the promenade + up the hill
  { type: 'harbour_lamp', pos: [-20, 0, -38.8], rotY: RT },
  { type: 'harbour_lamp', pos: [22, 0, -38.8], rotY: RT },
  { type: 'harbour_lamp', pos: [-8.6, 0, -33.4], rotY: 0 },
  { type: 'harbour_lamp', pos: [27.3, 3.6, -5.8], rotY: P },
  // ---- Market Street: stall shades, the arcade; the square: stools; the tram stop; the scaffold
  { type: 'harbour_shade', pos: [-21.6, 1.1, -29.9], color: '#b8837a' },
  { type: 'harbour_shade', pos: [-16.4, 1.1, -25.9], color: '#8fa39a' },
  { type: 'harbour_shade', pos: [-21.6, 1.1, -20.9], color: '#c4ad80' },
  { type: 'harbour_shade', pos: [-16.4, 1.1, -15.9], color: '#b8837a' },
  { type: 'harbour_stools', pos: [-5.5, 0, -13.25], variant: 0 },
  { type: 'harbour_stools', pos: [5.5, 0, -26.25], variant: 1 },
  { type: 'harbour_tramstop', pos: [-13.5, 0, -3.4], rotY: 0 },
  { type: 'harbour_scaffold', pos: [12, 0, -9.5], rotY: 0, w: 4, d: 4.3, h: 7.5 },
  // ---- street clutter: shop-front goods along the shop walls (against the walls, no collision)
  { type: 'harbour_goods', pos: [-24, 0, -32.2], rotY: RT, w: 2.4, kind: 'fruit', variant: 0 },
  { type: 'harbour_goods', pos: [-24, 0, -24.6], rotY: RT, w: 2.4, kind: 'dried', variant: 1 },
  { type: 'harbour_goods', pos: [-24, 0, -17.2], rotY: RT, w: 2.6, kind: 'hardware', variant: 2 },
  { type: 'harbour_goods', pos: [-14, 0, -32.0], rotY: -RT, w: 2.4, kind: 'dried', variant: 3 },
  { type: 'harbour_goods', pos: [-14, 0, -26.8], rotY: -RT, w: 1.8, kind: 'fruit', variant: 4 },
  { type: 'harbour_goods', pos: [-14, 0, -12.5], rotY: -RT, w: 2.6, kind: 'hardware', variant: 5 },
  { type: 'harbour_goods', pos: [-9, 0, -31.0], rotY: RT, w: 2.6, kind: 'fruit', variant: 1 },
  { type: 'harbour_goods', pos: [-9, 0, -16.5], rotY: RT, w: 2.4, kind: 'dried', variant: 2 },
  // ---- laundry lines across Market Street and over the arcade passage (6 m and up)
  { type: 'harbour_laundry', pos: [-24, 7.2, -30.5], rotY: 0, length: 10, sag: 0.5, variant: 0 },
  { type: 'harbour_laundry', pos: [-24, 9.6, -22.5], rotY: 0, length: 10, sag: 0.6, variant: 1 },
  { type: 'harbour_laundry', pos: [-24, 7.6, -13.5], rotY: 0, length: 10, sag: 0.4, variant: 2 },
  { type: 'harbour_laundry', pos: [-24, 10.4, -8.2], rotY: 0, length: 10, sag: 0.5, variant: 3 },
  // ---- hillside trees
  { type: 'harbour_tree', pos: [26.2, 1.2, -32.2], variant: 0 },
  { type: 'harbour_tree', pos: [26.6, 2.4, -17.6], variant: 1, s: 0.9 },
  { type: 'harbour_tree', pos: [10.0, 0, -31.8], variant: 2, s: 0.85 },
  // ---- the tram (single, self-symmetric) + its wire
  { type: 'harbour_tramkit', pos: [0, -0.2, 0], rotY: 0, mirror: false },
  { type: 'harbour_wires', pos: [0, 0, 0], rotY: 0, length: 56, mirror: false },
];
