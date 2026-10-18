// Harbour Steps — stage layout (src/world/stages/harbour/). The stage owns every file in this folder:
//   layout.js    level geometry (this file)      props.js    prop pack + placements (set dressing)
//   murals.js    stage decals (mural atlas)       signage     pre-baked sign textures in assets/stages/harbour/signs/
// (No stage texlib surfaces of its own: it uses the shared patterns, tinted flat — the cel look of the design.)
//
// An original harbour-front district in a Hong Kong spirit (design: stages_new/hongkong/DESIGN.md + the top-down).
// Each team spawns on its own ferry pier; the centre is a tram street with one tram standing at the stop.
//   • spawn: the ferry pier deck (2.4) — a broad stone stair straight down onto the waterfront promenade, the
//     pavilion forecourts and a gangway ramp to the pontoon on the hill side
//   • left lane "Market Street": a 10 m street between two rows of tong lau (shophouses): tin stalls as low cover,
//     the green minibus parked at the tram-street end, a shop-awning ledge (2.9) along the outer row (squid / minibus)
//   • centre "Dai Pai Dong Square": open paving with folding tables, a newspaper kiosk and the dai pai dong row
//     (2.3, walkable tin roof), through the covered arcade passage to Market Street
//   • right lane "Hillside": three granite terraces (1.2 / 2.4 / 3.6) up to the Lookout over the tram street; stairs
//     between them, the steep ladder street (stair 0 → 2.4) and a bamboo-scaffold deck at 2.4 over the hill foot lane
//   • mid "Tram Street": asphalt with the tram track down its middle, the tram as hard cover (roof off-limits), a
//     tram-stop island each side
// Heights: -0.2 tram street · 0 promenade / streets / square · 1.2 T1 · 2.3 stall row / minibus · 2.4 spawn, T2,
// scaffold · 2.9 awning ledge · 3.6 Lookout · 12-13 tong lau roofs (off-limits).
// The display name lives in one place: src/config.js MAPS (id 'harbour').
import { PATTERN, B, R } from '../../mapkit.js';

export const K = {
  render: '#e6dccb', shade: '#c9bda9', asphalt: '#8f8a86', flags: '#bdb4a6', granite: '#a9a196', retain: '#b7aa94',
  tramJade: '#6f9480', tramCream: '#ece4d2', tin: '#7f9a88', awning: '#b8837a', sign: '#a5655c', bamboo: '#c4ad80',
  glass: '#46555c', iron: '#4f5a5a', foliage: '#6e8a62', deck: '#d6cbb6', spawn: '#e6dccb', pontoon: '#a99a84',
  kerb: '#c9c1b3', island: '#b5ad9f', kiosk: '#6f8a7d', table: '#c8b48c', crate: '#b59a72', jadeRoof: '#6d8f7e',
};
const NP_ALL = [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0]];
// mural ids (murals.js)
export const MURAL = { track: 4, tramSide: 5, tramEnd: 6, busSide: 7, busEnd: 8, shops: 9 };
const shops = (...n) => n.map((v) => ({ n: v, id: MURAL.shops }));

// tong lau: a ground storey you can ink (shop shutters drawn on it) + the upper storeys, off-limits, never inked
const tonglau = (x0, x1, z0, z1, top, faces, tag) => [
  B(x0, x1, 0, 3.2, z0, z1, { tag: `${tag}-shops`, color: K.render, pattern: PATTERN.render, mural: shops(...faces) }),
  B(x0, x1, 3.2, top, z0, z1, { tag: `${tag}-upper`, color: K.render, pattern: PATTERN.render, noPaint: NP_ALL, roof: true }),
];

const HARBOUR = {
  id: 'harbour',
  bounds: { minX: -28, maxX: 28, minZ: -46, maxZ: 46 },
  spawnPads: [[0, 2.4, -43], [0, 2.4, 43]],
  spawnBarrier: 4.0,
  // match intro: opens over the tram stop beside the tram, then sweeps back down the square to your pier
  intro: { from: [9, 9, 7], lookFrom: [0, 2.6, 0], toBack: 3.0 },
  art: { from: [30, 27, -58], look: [-3, 1, -8], fov: 56 },
  single: [
    // the tram at its stop, square across the middle (hard cover; the roof is off-limits)
    B(-6.5, 6.5, -0.2, 3.0, -1.3, 1.3, { tag: 'tram', color: K.tramCream, pattern: PATTERN.metalpanel, roof: true,
      mural: [{ n: [0, 0, 1], id: MURAL.tramSide }, { n: [0, 0, -1], id: MURAL.tramSide }, { n: [1, 0, 0], id: MURAL.tramEnd }, { n: [-1, 0, 0], id: MURAL.tramEnd }] }),
  ],
  half: [
    // ================= ferry pier (spawn): deck, back wall (the FERRY PIER board), pavilions, forecourts, pontoon
    B(-7, 7, -2, 2.2, -46, -40, { tag: 'pier-body', color: K.render, pattern: PATTERN.render }),
    B(-7, 7, 2.2, 2.4, -46, -40, { tag: 'pier-deck', color: K.deck, pattern: PATTERN.stonestep }),
    B(-7, 7, 2.4, 5.6, -46, -45.5, { tag: 'pier-wall', color: K.render, pattern: PATTERN.render, noPaint: NP_ALL, roof: true }),
    ...[[7, 9], [-9, -7]].flatMap(([a, b]) => [
      B(a, b, -2, 0, -44, -40, { tag: 'pier-forecourt', color: K.flags, pattern: PATTERN.pavers }),
      B(a, b, -2, 3.0, -46, -44, { tag: 'pavilion', color: K.render, pattern: PATTERN.render }),
      B(a, b, 3.0, 6.5, -46, -44, { tag: 'pavilion-upper', color: K.render, pattern: PATTERN.render, noPaint: NP_ALL, roof: true }),
    ]),
    B(9, 15, -2, 0, -46, -40, { tag: 'pontoon', color: K.pontoon, pattern: PATTERN.planks }),
    // the broad pier stair (2.4 over 6 m: 21.8°) and its solid foot; the gangway ramp onto the pontoon
    R([0, 0, -34], [0, 2.4, -40], 4, { tag: 'pier-stair', color: K.granite, pattern: PATTERN.stonestep }),
    B(-1.9, 1.9, 0, 1.1, -40, -36.9, { tag: 'pier-stair-foot', color: K.granite, pattern: PATTERN.stonestep }),
    R([14.5, 0, -42], [7, 2.4, -42], 2.4, { tag: 'gangway', color: K.pontoon, pattern: PATTERN.rampboard }),
    B(7.02, 10.5, 0, 1.1, -43.15, -40.85, { tag: 'gangway-foot', color: K.render, pattern: PATTERN.render }),
    // sea railings (collision only; the railing you see is the harbour_rail prop)
    B(-28, -9, 0, 1.1, -40, -39.84, { rail: true }),
    B(15, 28, 0, 1.1, -40, -39.84, { rail: true }),
    B(-9, -8.84, 0, 1.1, -44, -40, { rail: true }),
    B(14.84, 15, 0, 1.1, -46, -40, { rail: true }),
    B(9, 14.84, 0, 1.1, -46, -45.84, { rail: true }),

    // ================= the waterfront promenade (full width)
    B(-28, 28, -2, 0, -40, -34, { tag: 'promenade', color: K.flags, pattern: PATTERN.pavers }),

    // ================= left: Market Street between two tong lau rows
    B(-28, -14, -2, 0, -34, -5, { tag: 'market-street', color: K.flags, pattern: PATTERN.pavers }),
    ...tonglau(-28, -24, -34, -5, 13, [[1, 0, 0], [0, 0, -1]], 'tonglau-w'),
    B(-24, -23, 2.7, 2.9, -30, -12, { tag: 'awning-ledge', color: K.awning, pattern: PATTERN.metalpanel }),
    // tin stalls (low cover), the minibus at the tram-street end
    B(-22.6, -20.6, 0, 1.1, -30.5, -29.3, { tag: 'stall', color: K.tin, pattern: PATTERN.metalpanel }),
    B(-17.4, -15.4, 0, 1.1, -26.5, -25.3, { tag: 'stall', color: K.tin, pattern: PATTERN.metalpanel }),
    B(-22.6, -20.6, 0, 1.1, -21.5, -20.3, { tag: 'stall', color: K.tin, pattern: PATTERN.metalpanel }),
    B(-17.4, -15.4, 0, 1.1, -16.5, -15.3, { tag: 'stall', color: K.tin, pattern: PATTERN.metalpanel }),
    B(-21.8, -19.4, 0, 2.3, -12, -5.6, { tag: 'minibus', color: K.tramCream, pattern: PATTERN.metalpanel,
      mural: [{ n: [1, 0, 0], id: MURAL.busSide }, { n: [-1, 0, 0], id: MURAL.busSide }, { n: [0, 0, 1], id: MURAL.busEnd }, { n: [0, 0, -1], id: MURAL.busEnd }] }),
    // the arcade block: two tong lau with a covered passage between them (a bridge storey over it from 4 m)
    ...tonglau(-14, -9, -34, -23, 12, [[-1, 0, 0], [1, 0, 0], [0, 0, -1], [0, 0, 1]], 'tonglau-arcade-s'),
    ...tonglau(-14, -9, -19.5, -5, 12, [[-1, 0, 0], [1, 0, 0], [0, 0, -1], [0, 0, 1]], 'tonglau-arcade-n'),
    B(-14, -9, -2, 0, -23, -19.5, { tag: 'arcade-floor', color: K.flags, pattern: PATTERN.tiles }),
    B(-14, -9, 4.0, 12, -23, -19.5, { tag: 'arcade-bridge', color: K.shade, pattern: PATTERN.render, noPaint: NP_ALL, roof: true }),
    // floor under the arcade blocks (the blocks stand on it)
    B(-14, -9, -2, 0, -34, -23, { tag: 'arcade-base', color: K.flags, pattern: PATTERN.pavers }),
    B(-14, -9, -2, 0, -19.5, -5, { tag: 'arcade-base', color: K.flags, pattern: PATTERN.pavers }),

    // ================= centre: Dai Pai Dong Square
    B(-9, 9, -2, 0, -34, -5, { tag: 'square', color: K.flags, pattern: PATTERN.pavers }),
    B(-3.5, 3.5, 0, 2.3, -22, -19.5, { tag: 'daipaidong', color: K.tin, pattern: PATTERN.metalpanel }),
    B(3.5, 4.7, 0, 1.1, -22, -20.8, { tag: 'crates', color: K.crate, pattern: PATTERN.wood }),
    B(-6.5, -4.5, 0, 0.8, -14, -12.5, { tag: 'table', color: K.table, pattern: PATTERN.planks }),
    B(4.5, 6.5, 0, 0.8, -27, -25.5, { tag: 'table', color: K.table, pattern: PATTERN.planks }),
    B(5, 7, 0, 2.2, -31.5, -29.5, { tag: 'kiosk', color: K.kiosk, pattern: PATTERN.metalpanel }),

    // ================= right: Hillside terraces
    B(9, 11, -2, 0, -34, -26, { tag: 'hill-foot', color: K.flags, pattern: PATTERN.pavers }),
    B(9, 16, -2, 0, -26, -5, { tag: 'hill-foot', color: K.flags, pattern: PATTERN.pavers }),
    B(16, 21, -2, 0, -8, -5, { tag: 'hill-foot', color: K.flags, pattern: PATTERN.pavers }),
    B(11, 28, -2, 1.2, -34, -26, { tag: 'terrace-1', color: K.granite, pattern: PATTERN.pavers }),
    B(16, 28, -2, 2.4, -26, -15, { tag: 'terrace-2', color: K.granite, pattern: PATTERN.pavers }),
    B(16, 21, -2, 2.4, -15, -8, { tag: 'terrace-2-spur', color: K.granite, pattern: PATTERN.pavers }),
    B(21, 28, -2, 3.6, -15, -5, { tag: 'lookout', color: K.retain, pattern: PATTERN.pavers }),
    R([16, 0, -37], [16, 1.2, -34], 3, { tag: 'terrace-stair', color: K.granite, pattern: PATTERN.stonestep }),
    R([20, 1.2, -29], [20, 2.4, -26], 3, { tag: 'terrace-stair', color: K.granite, pattern: PATTERN.stonestep }),
    R([24.5, 2.4, -18], [24.5, 3.6, -15], 3, { tag: 'terrace-stair', color: K.granite, pattern: PATTERN.stonestep }),
    // the ladder street (2.4 over 5.5 m: 23.6°) and its solid foot; the bamboo-scaffold deck beside it
    R([10.5, 0, -11], [16, 2.4, -11], 2.5, { tag: 'ladder-street', color: K.granite, pattern: PATTERN.stonestep }),
    B(13.3, 16, 0, 1.1, -12.2, -9.8, { tag: 'ladder-street-foot', color: K.retain, pattern: PATTERN.render }),
    B(12, 16, 2.3, 2.4, -9.5, -5.2, { tag: 'scaffold-deck', color: K.bamboo, pattern: PATTERN.planks }),

    // ================= mid: the tram street (track bed down the middle, mirrored half = the far lane) + stop islands
    B(-28, 28, -2, -0.2, -5, -1.06, { tag: 'tram-street', color: K.asphalt, pattern: PATTERN.asphalt }),
    B(-28, 28, -2, -0.2, -1.06, 0, { tag: 'tram-track', color: K.asphalt, pattern: PATTERN.asphalt, mural: [{ n: [0, 1, 0], id: MURAL.track }] }),
    B(-18, -9, -0.2, 0, -4.2, -2.6, { tag: 'tram-island', color: K.island, pattern: PATTERN.pavers }),
  ],
  // pre-baked sign boards (signage.js): Chinese lettering is in the PNGs, never a web font
  signArt: Object.fromEntries(['v_mingkee', 'v_wingheng', 'v_fooklai', 'v_wokee', 'v_sunwah', 'v_kamlung', 'f_goodluck', 'f_hinglung', 'f_taiwah', 'tramstop', 'ferrypier']
    .map((k) => [k, `assets/stages/harbour/signs/${k}.png`])),
  signs: [
    // ferry pier: the big board over the spawn deck, on the back wall
    { art: 'ferrypier', at: [0, 4.3, -45.47], w: 9.6, h: 1.5, ry: 0, frame: '#7a3f36' },
    // shop fascias over the ground storeys (on the noPaint upper walls, just above the inkable shops)
    { art: 'f_goodluck', at: [-23.96, 3.85, -19], w: 5.6, h: 1.05, ry: Math.PI / 2, frame: '#2f4a3d' },
    { art: 'f_hinglung', at: [-14.04, 3.75, -28.5], w: 5.0, h: 0.94, ry: -Math.PI / 2, frame: '#2f4a3d' },
    { art: 'f_taiwah', at: [-8.96, 3.75, -12], w: 5.0, h: 0.94, ry: Math.PI / 2, frame: '#2f4a3d' },
    // vertical blade signs projecting from the upper storeys (both faces readable; bracket arms back to the wall)
    { art: 'v_mingkee', at: [-23.1, 6.4, -27], w: 0.9, h: 3.6, ry: 0, blade: true, arm: -0.9, frame: '#5b2e28' },
    { art: 'v_wingheng', at: [-23.1, 6.9, -15], w: 0.9, h: 3.6, ry: 0, blade: true, arm: -0.9, frame: '#2f3a36' },
    { art: 'v_kamlung', at: [-23.1, 8.6, -8.5], w: 1.0, h: 4.0, ry: 0, blade: true, arm: -0.9, frame: '#7a5a2a' },
    { art: 'v_fooklai', at: [-14.9, 6.6, -31], w: 0.9, h: 3.6, ry: 0, blade: true, arm: 0.9, frame: '#2f3a36' },
    { art: 'v_wokee', at: [-8.1, 6.6, -8], w: 0.9, h: 3.6, ry: 0, blade: true, arm: -0.9, frame: '#5b2e28' },
    { art: 'v_sunwah', at: [-8.1, 7.2, -26], w: 0.9, h: 3.6, ry: 0, blade: true, arm: -0.9, frame: '#2f3a36' },
    // overhead neon sign boxes over Market Street: lit lightboxes with bright neon rims (blades, 5.4 m and up)
    { art: 'v_kamlung', at: [-22.2, 9.6, -21], w: 1.1, h: 4.2, ry: 0, blade: true, arm: -1.8, glow: 1.35, edge: '#ff5a7a', frame: '#3a2a28' },
    { art: 'v_wokee', at: [-15.4, 7.4, -18.8], w: 0.9, h: 3.4, ry: 0, blade: true, arm: 1.4, glow: 1.3, edge: '#ffd27a', frame: '#3a2a28' },
    { art: 'v_fooklai', at: [-22.4, 10.2, -12.5], w: 0.9, h: 3.4, ry: 0, blade: true, arm: -1.6, glow: 1.3, edge: '#7ae8ff', frame: '#2a3236' },
    { art: 'v_sunwah', at: [-15.2, 9.8, -9.0], w: 0.9, h: 3.4, ry: 0, blade: true, arm: 1.2, glow: 1.3, edge: '#9fff8a', frame: '#2a3236' },
    { art: 'v_mingkee', at: [-8.0, 9.2, -16.8], w: 0.9, h: 3.4, ry: 0, blade: true, arm: -1.0, glow: 1.3, edge: '#ff8a5a', frame: '#3a2a28' },
    { art: 'v_wingheng', at: [-21.7, 8.0, -32.4], w: 0.9, h: 3.4, ry: 0, blade: true, arm: -2.3, glow: 1.3, edge: '#ffd27a', frame: '#2a3236' },
    // tram stop plate on its shelter (props.js harbour_tramstop)
    { art: 'tramstop', at: [-13.5, 3.3, -3.4], w: 1.6, h: 0.8, ry: 0, blade: true, frame: '#3a3430' },
  ],
  decor: {
    lamps: [],
    palms: [],
    flags: [[-6.3, 2.4, -44.9], [6.3, 2.4, -44.9]],
  },
};

export const LAYOUT = HARBOUR;
