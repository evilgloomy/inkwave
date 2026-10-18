// Rainline Junction — stage layout (src/world/stages/rainline/). The stage owns every file in this folder:
//   layout.js    level geometry (this file)      props.js    prop pack + placements (set dressing)
//   murals.js    stage decals (mural atlas)       signage     neon / hologram textures in assets/stages/rainline/signs/
// (No stage texlib surfaces of its own: shared patterns, tinted flat.)
//
// An original rain-slick undercity under a maglev line (design: stages_new/cyberpunk/DESIGN.md + the top-down), lit by
// the `night` environment preset. Each team spawns on its lift-lobby roof deck; the Skyway Station platform spans
// the middle over the undercity street.
//   • spawn: the lift-lobby roof deck (4.0) between two glass lift shafts (decor lifts; roofs off-limits), a long
//     stair down to the Concourse (0), open drops off the deck sides
//   • right lane "Vending Alley": a 7 m alley between the west megablock and the billboard block, vending banks
//     (1.9) along both walls, the noodle kiosk (2.2, walkable roof) pinching it to 3 m
//   • centre "Rain Plaza": sunk 1.2 below the rim, steps down from the Concourse side, a planter bench + drain tower
//     as cover, a ramp up to the undercity street
//   • left lane "Rooftop Run": Rooftop A (2.4, AC-unit cover), the helipad (4.0, side zone), the 1.6 m cable catwalk
//     from the helipad down onto the platform (4.0 → 3.2); the service yard (0) beneath
//   • mid "Skyway Station": the platform (3.2) on inkable pillars, 2.6 m over the undercity street; the guideway
//     beams off-limits out to the bounds; reached by the skyway stair, the catwalk or a swim up a pillar
// Heights: -1.2 plaza · -0.4 bench · 0 concourse / alley / streets · 1.9 vending · 2.2 kiosk · 2.4 Rooftop A ·
// 3.2 platform · 3.6 AC (A) · 4.0 spawn decks, helipad · 5.2 AC (helipad) · 9 lift shafts / 16 megablocks (off-limits).
// The display name lives in one place: src/config.js MAPS (id 'rainline').
import { PATTERN, B, R, O } from '../../mapkit.js';

// scenery palette: every non-emissive colour ≤ 45 % HSL saturation (art bible E4); floors kept at L 38-60
export const K = {
  mega: '#7c818c', megaLt: '#9a9da4', slate: '#808a96', skyway: '#b3aea6', tar: '#8a847b', panel: '#80878e',
  cable: '#3e3f44', vend: '#5c6066', glass: '#3c4a52', puddle: '#5d6f7d', concourse: '#989ca4', alley: '#888d96',
  kiosk: '#6d5f58', bench: '#6f7a6c', drain: '#646a70', street: '#7e8189', deck: '#a8a49c', ac: '#8a8f94',
  helipad: '#8c867e', catwalk: '#6a7076', stair: '#85827d', beam: '#55595f',
};
const NP_ALL = [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0]];
export const MURAL = { helipad: 4, plaza: 5, street: 6 };

// a megablock: an inkable ground storey + the off-limits mass above it
const mega = (x0, x1, z0, z1, top, tag) => [
  B(x0, x1, -3, 3.2, z0, z1, { tag: `${tag}-base`, color: K.mega, pattern: PATTERN.metalpanel }),
  B(x0, x1, 3.2, top, z0, z1, { tag: `${tag}-upper`, color: K.mega, pattern: PATTERN.concrete, noPaint: NP_ALL, roof: true }),
];
// catwalk geometry (low end on the platform corner, high end on the helipad)
const CW = { lo: [13.2, 3.2, -2.2], hi: [19.5, 4.0, -10.2], w: 1.6 };
const cwLen = Math.hypot(CW.hi[0] - CW.lo[0], CW.hi[2] - CW.lo[2]);
const cwDeg = (Math.atan2(-(CW.hi[2] - CW.lo[2]), CW.hi[0] - CW.lo[0]) * 180) / Math.PI;
const cwRail = (side) => {
  const ux = (CW.hi[0] - CW.lo[0]) / cwLen, uz = (CW.hi[2] - CW.lo[2]) / cwLen, nx = -uz, nz = ux;
  const off = side * (CW.w / 2 + 0.06);
  return O((CW.lo[0] + CW.hi[0]) / 2 + nx * off, (CW.lo[2] + CW.hi[2]) / 2 + nz * off, cwLen - 1.2, 0.08, 3.2, 5.1, cwDeg, { rail: true });
};
export const CATWALK = { ...CW, len: cwLen, deg: cwDeg };

const RAINLINE = {
  id: 'rainline',
  envBoats: false,
  bounds: { minX: -27, maxX: 27, minZ: -46, maxZ: 46 },
  spawnPads: [[-2, 4.0, -43], [2, 4.0, 43]],
  spawnBarrier: 4.2,
  intro: { from: [7, 8.5, 6], lookFrom: [0, 4.2, 0], toBack: 3.0 },
  art: { from: [30, 32, -60], look: [-3, 0, -2], fov: 55 },
  single: [
    // the Skyway Station platform (self-symmetric), 2.6 m over the undercity street
    B(-14, 14, 2.6, 3.2, -2.6, 2.6, { tag: 'skyway-platform', color: K.skyway, pattern: PATTERN.nonslip }),
  ],
  half: [
    // ================= spawn: lift-lobby roof deck + lift shafts, the long stair (4.0 over 9.2 m: 23.5°) + its foot
    B(-8, 8, -3, 3.8, -46, -39, { tag: 'lobby-body', color: K.mega, pattern: PATTERN.metalpanel }),
    B(-8, 8, 3.8, 4.0, -46, -39, { tag: 'lobby-deck', color: K.deck, pattern: PATTERN.nonslip }),
    B(-10, -8, -3, 9, -46, -39, { tag: 'lift-shaft', color: K.glass, pattern: PATTERN.glasstile, roof: true, noPaint: [[0, 1, 0]] }),
    B(8, 10, -3, 9, -46, -39, { tag: 'lift-shaft', color: K.glass, pattern: PATTERN.glasstile, roof: true, noPaint: [[0, 1, 0]] }),
    R([0, 0, -29.8], [0, 4.0, -39], 4, { tag: 'spawn-stair', color: K.stair, pattern: PATTERN.treads }),
    B(-1.9, 1.9, 0, 1.9, -39, -34.3, { tag: 'spawn-stair-foot', color: K.mega, pattern: PATTERN.metalpanel }),
    B(-1.9, 1.9, 0, 0.9, -34.3, -32, { tag: 'spawn-stair-foot', color: K.mega, pattern: PATTERN.metalpanel }),
    // concourse edge railings over the city drop (collision only; the props draw them)
    B(-27, -10, 0, 1.1, -39, -38.84, { rail: true }),
    B(10, 27, 0, 1.1, -39, -38.84, { rail: true }),

    // ================= the Concourse (street level, full width)
    B(-27, 27, -3, 0, -39, -30, { tag: 'concourse', color: K.concourse, pattern: PATTERN.pavers }),

    // ================= right lane: Vending Alley between the megablocks
    ...mega(-27, -24, -30, -6, 16, 'megablock-w'),
    B(-24, -17, -3, 0, -30, -6, { tag: 'vending-alley', color: K.alley, pattern: PATTERN.tiles }),
    B(-24, -22.8, 0, 1.9, -27, -23, { tag: 'vending-bank', color: K.vend, pattern: PATTERN.metalpanel, noPaint: [[1, 0, 0]] }),
    B(-18.2, -17, 0, 1.9, -21, -17, { tag: 'vending-bank', color: K.vend, pattern: PATTERN.metalpanel, noPaint: [[-1, 0, 0]] }),
    B(-24, -20, 0, 2.2, -12, -9, { tag: 'noodle-kiosk', color: K.kiosk, pattern: PATTERN.metalpanel }),
    ...mega(-17, -10, -30, -8, 16, 'megablock-billboard'),
    B(-17, -10, -3, 0, -8, -6, { tag: 'undercity-corner', color: K.street, pattern: PATTERN.asphalt }),

    // ================= centre: Rain Plaza (sunk 1.2), its rim, steps, cover and the ramp up to the street
    B(-10, 10, -3, 0, -30, -28, { tag: 'plaza-rim', color: K.concourse, pattern: PATTERN.pavers }),
    B(-10, 10, -3, -1.2, -28, -6, { tag: 'rain-plaza', color: K.slate, pattern: PATTERN.glasstile, mural: [{ n: [0, 1, 0], id: MURAL.plaza }] }),
    R([-6, -1.2, -24.5], [-6, 0, -28], 3, { tag: 'plaza-steps', color: K.stair, pattern: PATTERN.stonestep }),
    R([6, -1.2, -24.5], [6, 0, -28], 3, { tag: 'plaza-steps', color: K.stair, pattern: PATTERN.stonestep }),
    B(-4, 4, -1.2, -0.4, -19, -17.5, { tag: 'planter-bench', color: K.bench, pattern: PATTERN.planter }),
    B(-7.5, -5.5, -1.2, 0.2, -12.5, -10, { tag: 'drain-tower', color: K.drain, pattern: PATTERN.metalpanel }),
    R([-8, -1.2, -8.8], [-8, 0, -6], 3, { tag: 'plaza-ramp', color: K.stair, pattern: PATTERN.rampboard }),

    // ================= the undercity street under the skyway (full width; the mirrored half is the far side)
    B(-27, 27, -3, 0, -6, 0, { tag: 'undercity-street', color: K.street, pattern: PATTERN.asphalt, mural: [{ n: [0, 1, 0], id: MURAL.street }] }),
    // platform pillars (inkable: swim up them), every 8 m, off the street's centre line
    ...[-12, -4, 4, 12].map((x) => B(x - 0.4, x + 0.4, 0, 2.6, -2.2, -1.4, { tag: 'skyway-pillar', color: K.megaLt, pattern: PATTERN.concrete })),
    // ticket machines on the platform (cover up top)
    B(-8.6, -7.4, 3.2, 4.6, -0.5, 0.5, { tag: 'ticket-machine', color: K.vend, pattern: PATTERN.metalpanel }),
    // the maglev guideway out to the bounds (off-limits)
    B(14, 27, 2.6, 4.2, -1.2, 1.2, { tag: 'guideway', color: K.beam, pattern: PATTERN.concrete, roof: true, noPaint: [[0, 1, 0]] }),
    // the skyway stair (3.2 over 7.4 m: 23.4°), its solid foot, the landing onto the platform
    R([2.6, 0, -4.2], [10, 3.2, -4.2], 2.4, { tag: 'skyway-stair', color: K.stair, pattern: PATTERN.treads }),
    B(7.0, 10, 0, 1.9, -5.4, -3.0, { tag: 'skyway-stair-foot', color: K.megaLt, pattern: PATTERN.concrete }),
    B(4.7, 7.0, 0, 0.9, -5.4, -3.0, { tag: 'skyway-stair-foot', color: K.megaLt, pattern: PATTERN.concrete }),
    B(10, 12, 2.6, 3.2, -5.4, -2.6, { tag: 'skyway-landing', color: K.skyway, pattern: PATTERN.nonslip }),

    // ================= left lane: Rooftop Run
    B(10, 14, -3, 0, -30, -6, { tag: 'rooftop-foot', color: K.street, pattern: PATTERN.asphalt }),
    B(14, 27, -3, 2.4, -30, -20, { tag: 'rooftop-a', color: K.tar, pattern: PATTERN.rubber }),
    B(14, 18, -3, 0, -20, -6, { tag: 'service-yard', color: K.street, pattern: PATTERN.asphalt }),
    B(18, 27, -3, 0, -10, -6, { tag: 'service-yard', color: K.street, pattern: PATTERN.asphalt }),
    B(18, 27, -3, 4.0, -20, -10, { tag: 'helipad', color: K.helipad, pattern: PATTERN.rubber, mural: [{ n: [0, 1, 0], id: MURAL.helipad }] }),
    // stairs: Concourse → Rooftop A (2.4 over 5.6 m: 23.2°), service yard → Rooftop A, Rooftop A → helipad
    R([22, 0, -35.6], [22, 2.4, -30], 2.6, { tag: 'roof-stair', color: K.stair, pattern: PATTERN.treads }),
    B(20.75, 23.25, 0, 1.1, -32.4, -30, { tag: 'roof-stair-foot', color: K.mega, pattern: PATTERN.metalpanel }),
    R([16, 0, -14.4], [16, 2.4, -20], 2.6, { tag: 'roof-stair', color: K.stair, pattern: PATTERN.treads }),
    B(14.75, 17.25, 0, 1.1, -20, -17.6, { tag: 'roof-stair-foot', color: K.mega, pattern: PATTERN.metalpanel }),
    R([22.5, 2.4, -23.8], [22.5, 4.0, -20], 2.6, { tag: 'roof-stair', color: K.stair, pattern: PATTERN.treads }),
    B(16, 18, 2.4, 3.6, -28, -26.5, { tag: 'ac-unit', color: K.ac, pattern: PATTERN.metalpanel }),
    B(23, 25, 4.0, 5.2, -16, -14.5, { tag: 'ac-unit', color: K.ac, pattern: PATTERN.metalpanel }),
    // the cable catwalk (4.0 → 3.2, 1.6 wide) and its side rails
    R(CW.lo, CW.hi, CW.w, { tag: 'catwalk', color: K.catwalk, pattern: PATTERN.grate, thin: true }),
    cwRail(1), cwRail(-1),
  ],
  // neon + holograms (signage.js): emissive, pushed past 1 at night so they bloom; boards are small accents
  signArt: Object.fromEntries(['holo_nightbloom', 'holo_skylift', 'sign_skyway', 'vend_volt', 'neon_ramen', 'neon_open24', 'neon_denki', 'neon_platform', 'neon_star']
    .map((k) => [k, `assets/stages/rainline/signs/${k}.png`])),
  signs: [
    // holo billboard on the billboard block, facing the plaza (+X face of x -10), up on the off-limits upper wall
    { art: 'holo_nightbloom', at: [-9.85, 7.6, -19], w: 8, h: 4, ry: Math.PI / 2, holo: true, glow: 2.8, halo: '#ff9a40' },
    // SKYLIFT strips on the lift shafts (their arena faces)
    { art: 'holo_skylift', at: [-9, 5.6, -38.9], w: 1.2, h: 4.8, ry: 0, holo: true, glow: 2.6 },
    { art: 'holo_skylift', at: [9, 5.6, -38.9], w: 1.2, h: 4.8, ry: 0, holo: true, glow: 2.6 },
    // station name boards hanging under the platform canopy (both faces readable)
    { art: 'sign_skyway', at: [0, 6.0, -1.9], w: 8, h: 1, ry: 0, blade: true, glow: 2.0, frame: '#2a2d33', edge: '#9ff4ff' },
    // vending fronts along the alley (the banks' faces into the alley)
    ...[-26.1, -24.9, -23.9].map((z) => ({ art: 'vend_volt', at: [-22.77, 0.95, z], w: 0.95, h: 1.7, ry: Math.PI / 2, glow: 1.9, frame: false })),
    ...[-20.0, -18.9, -17.9].map((z) => ({ art: 'vend_volt', at: [-18.23, 0.95, z], w: 0.95, h: 1.7, ry: -Math.PI / 2, glow: 1.9, frame: false })),
    // neon: ramen over the noodle kiosk, 24H + electronics in the alley, PLATFORM over the skyway stair, the bar star
    { art: 'neon_ramen', at: [-23.4, 5.2, -10.5], w: 1.0, h: 3.0, ry: Math.PI / 2, glow: 3.6, frame: false, halo: '#ff2eaa' },
    { art: 'neon_open24', at: [-17.6, 4.6, -24], w: 3.2, h: 0.8, ry: -Math.PI / 2, glow: 3.4, frame: false, halo: '#1ee6ff' },
    { art: 'neon_denki', at: [-23.4, 6.0, -19.5], w: 1.0, h: 3.0, ry: Math.PI / 2, glow: 3.6, frame: false, halo: '#ffaa14' },
    { art: 'neon_platform', at: [12.05, 5.0, -4.0], w: 3.2, h: 0.8, ry: -Math.PI / 2, glow: 3.4, frame: false, halo: '#96ff3c' },
    { art: 'neon_star', at: [-13.5, 5.6, -30.05], w: 2.0, h: 2.0, ry: Math.PI, glow: 3.6, frame: false, halo: '#aa5aff' },
  ],
  // coloured light pools on the floors under the neon, the kiosk, the vending banks, the canopy and the lamps
  pools: [
    { at: [-22.2, 0, -10.5], r: 3.2, color: '#ff2eaa', k: 0.75 },
    { at: [-21.6, 0, -25], r: 2.6, color: '#1ee6ff', k: 0.4 },
    { at: [-19.4, 0, -19], r: 2.6, color: '#1ee6ff', k: 0.4 },
    { at: [-19.5, 0, -24], r: 2.8, color: '#1ee6ff', k: 0.3 },
    { at: [-21.0, 0, -19.5], r: 2.8, color: '#ffaa14', k: 0.45 },
    { at: [-7.5, -1.2, -19], r: 4.2, color: '#ff9a40', k: 0.45 },
    { at: [-13.5, 0, -32], r: 3.0, color: '#aa5aff', k: 0.6 },
    { at: [-6, 3.2, 0], r: 4.0, color: '#1ee6ff', k: 0.35 },
    { at: [10.8, 3.2, -4], r: 2.4, color: '#96ff3c', k: 0.5 },
    { at: [22.5, 4.0, -15], r: 4.5, color: '#ffaa14', k: 0.3 },
    { at: [-12, 0, -31], r: 2.6, color: '#1ee6ff', k: 0.6 },
    { at: [12.5, 0, -31], r: 2.6, color: '#ff2eaa', k: 0.6 },
    { at: [-20.5, 0, -5.4], r: 2.6, color: '#ff2eaa', k: 0.6 },
    { at: [24, 0, -5.4], r: 2.6, color: '#1ee6ff', k: 0.6 },
    { at: [0, 0, -31.5], r: 3.0, color: '#aa5aff', k: 0.4 },
  ],
  decor: {
    lamps: [],
    palms: [],
    flags: [[-7.3, 4.0, -45.4], [7.3, 4.0, -45.4]],
  },
};

export const LAYOUT = RAINLINE;
