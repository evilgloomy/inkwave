// Shiba expansion arsenal — procedural held models, part animation and loadout / HUD icons for the six Phase 2 weapons
// (Hydrant Hose, Zoomie Disc, Pointer Burst, Fetch Launcher, Squeaky Mallet, Suds Wand). Designs follow the Phase 1
// concept sheet (concepts/expansion/sheet_2_weapons.png): dog-toy shapes in the brand palette, team ink on the parts
// that hold paint. Weapon space as in character-weapons.js: grip axis through the origin, +Z forward, +Y up,
// character's right = -X. Each builder returns the same shape as the built-in builders.
import * as THREE from 'three';
import { registerWeaponModel, GEO_KIT } from '../character-weapons.js';
import { superEllipsoid, lathe, smoothProfile, sweep } from '../character-geo.js';
import { WEAPON_ICONS } from '../../ui/ui-icons.js';

const { Parts, C, M, latheZ, torus, at, rbox, orient, screw, deformG, hring, pistolGrip, GRIP_PISTOL, TRIGGER_PIVOT, part } = GEO_KIT;
const V3 = THREE.Vector3;
// brand + concept colours (charcoal, cream, orange, sakura, teal; hydrant red, brass, toy blue, sunny yellow, mint, wood)
const K = {
  char: '#2e2b2a', cream: '#f6ead6', orange: '#d9853b', sakura: '#e9b7c0', teal: '#7fb9c4', red: '#cf3b2c', brass: '#c9a24a',
  blue: '#3f6fb6', yellow: '#f2c230', mint: '#9fdcc4', pink: '#ef8fa6', wood: '#b9824f', canvas: '#e6d8bb', white: '#f7f4ee',
};
const tube = (pts, r, radial = 10, seg = 24) => sweep(pts.map((p) => new V3(p[0], p[1], p[2])), { seg, radial, capSteps: 2, radius: typeof r === 'function' ? r : () => r }).geo;
const ball = (r, ws = 14, hs = 10) => superEllipsoid(r, r, r, 1, 1, ws, hs);

// ---------------------------------------------------------------------------------------------- Hydrant Hose
// Red fire-nozzle body on a pistol grip, brass coupling at the back, brass valve wheel on top, rubber-sleeved brass
// barrel (the left hand's grip, spinner-style hip brace) ending in a fluted brass nozzle with a team-ink jet ring. A
// canvas hose leaves the rear coupling and curls down behind the kid's hip.
function buildHose() {
  const P = new Parts(), I = new Parts(), T = new Parts(), VALVE = new Parts();
  pistolGrip(P, { T, baseCol: K.red });
  const y = 0.066;
  P.add(at(latheZ(smoothProfile([[0, -0.062], [0.026, -0.06], [0.034, -0.04], [0.036, 0.02], [0.033, 0.09], [0.024, 0.13], [0.018, 0.14], [0, 0.14]], 14), 20), 0, y, 0), K.red, M.gloss);
  for (const z of [-0.035, 0.1]) P.add(at(torus(0.0345, 0.0032, 5, 22), 0, y, z), K.char, M.satin);
  I.add(at(torus(0.0362, 0.004, 5, 22), 0, y, 0.035));                          // team band (the tank)
  // rear coupling: brass, knurled ribs
  P.add(at(latheZ([[0, -0.098], [0.024, -0.098], [0.03, -0.09], [0.03, -0.062], [0, -0.062]], 18), 0, y, 0), K.brass, M.metal);
  for (let k = 0; k < 3; k++) P.add(at(torus(0.0305, 0.0022, 4, 18), 0, y, -0.088 + k * 0.011), K.brass, M.metal);
  // valve wheel on a stem (turns while the jet runs)
  P.add(at(lathe([[0, 0], [0.006, 0], [0.006, 0.03], [0, 0.03]], 8), 0, y + 0.028, 0.02), K.brass, M.metal);
  const wheel = torus(0.024, 0.0042, 5, 22); wheel.rotateX(Math.PI / 2); VALVE.add(at(wheel, 0, y + 0.06, 0.02), K.brass, M.metal);
  for (let k = 0; k < 4; k++) { const sp = superEllipsoid(0.0035, 0.0028, 0.022, 0.8, 0.8, 6, 4); sp.rotateY(k * Math.PI / 4 * 2 + Math.PI / 4); VALVE.add(at(sp, 0, y + 0.06, 0.02), K.brass, M.metal); }
  VALVE.add(at(superEllipsoid(0.008, 0.006, 0.008, 1, 1, 10, 6), 0, y + 0.062, 0.02), K.red, M.gloss);
  // barrel: brass tube in a rubber sleeve (left hand), fluted nozzle, team jet ring + dark orifice
  P.add(at(latheZ([[0, 0.13], [0.0118, 0.13], [0.0118, 0.33], [0, 0.33]], 14), 0, y, 0), K.brass, M.metal);
  P.add(at(latheZ(smoothProfile([[0, 0.168], [0.0128, 0.17], [0.0142, 0.18], [0.0138, 0.22], [0.0142, 0.255], [0.0128, 0.265], [0, 0.266]], 10), 14), 0, y, 0), K.char, M.rubber);
  for (const z of [0.172, 0.264]) P.add(at(torus(0.0136, 0.0018, 4, 14), 0, y, z), K.char, M.satin);
  // hip-brace fore handle under the barrel (the left hand, spinner-style): rubber bar on two brass brackets
  P.add(at(latheZ(smoothProfile([[0, 0.16], [0.0118, 0.162], [0.0138, 0.172], [0.0134, 0.21], [0.0138, 0.24], [0.0118, 0.25], [0, 0.252]], 10), 14), 0, -0.012, 0), K.char, M.rubber);
  for (const z of [0.165, 0.247]) P.add(at(rbox(0.012, 0.08, 0.012, 0.5), 0, 0.027, z), K.brass, M.metal);
  P.add(at(latheZ(smoothProfile([[0, 0.3], [0.019, 0.3], [0.022, 0.32], [0.019, 0.36], [0.0135, 0.39], [0, 0.392]], 12), 18, null), 0, y, 0), K.brass, M.metal);
  for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; const f = superEllipsoid(0.0028, 0.0028, 0.03, 0.7, 0.7, 5, 5); P.add(at(f, Math.cos(a) * 0.019, y + Math.sin(a) * 0.019, 0.345), K.brass, M.metal); }
  I.add(at(torus(0.0118, 0.0032, 5, 16), 0, y, 0.392));
  P.add(at(latheZ([[0, 0.389], [0.0085, 0.389], [0.0085, 0.394], [0, 0.394]], 10), 0, y, 0), K.char, M.gloss);
  // canvas hose: corrugated, out of the coupling, down behind the hip
  const hose = tube([[0, y, -0.096], [0, y - 0.008, -0.14], [0.01, y - 0.06, -0.19], [0.03, y - 0.16, -0.19], [0.045, y - 0.25, -0.14], [0.055, y - 0.31, -0.07]], (t) => 0.0175 * (1 + 0.06 * Math.sin(t * 90)), 10, 40);
  P.add(hose, K.canvas, M.satin);
  P.add(at(latheZ([[0, -0.012], [0.021, -0.012], [0.021, 0.012], [0, 0.012]], 12), 0.055, y - 0.31, -0.07), K.brass, M.metal);
  return {
    kind: 'hose', body: P.build(), ink: I.build(),
    parts: { trigger: part(T, TRIGGER_PIVOT), valve: part(VALVE, new V3(0, y + 0.06, 0.02)) },
    muzzle: new V3(0, y, 0.395),
    gripR: GRIP_PISTOL,
    gripL: { pos: new V3(0, -0.012, 0.205), handZ: new V3(0, 0, 1), handY: new V3(0.75, -0.62, -0.1) },
    twirl: new V3(0, 0.03, 0.05),
  };
}
function animateHose(w, st) {
  const v = w.parts?.valve; if (!v) return;
  const R = st.runner, on = R ? (R.kit?.on ? 1 : 0) : (st.firing ? 1 : 0);
  w.hoseSpin = (w.hoseSpin || 0) + (st.dt || 0) * on * 9;
  v.rotation.y = w.hoseSpin;
  const tr = w.parts.trigger; if (tr) tr.rotation.x = on * 0.35;
}

// ---------------------------------------------------------------------------------------------- Zoomie Disc
// Charcoal launcher cradle on a pistol grip: a coil spring arm, a spare-disc stack in a cream magazine underneath, and
// the loaded disc (team ink, cream paw print) riding the cradle on top. The loaded disc hides for a beat after a throw.
function buildDisc() {
  const P = new Parts(), I = new Parts(), T = new Parts(), DISC = new Parts(), DI = new Parts();
  pistolGrip(P, { T, baseCol: K.orange });
  const y = 0.07;
  // frame: a flat charcoal body with an orange spine, a cradle plate on top
  P.add(at(rbox(0.05, 0.04, 0.17, 0.35), 0, y, 0.04), K.char, M.satin);
  P.add(at(rbox(0.012, 0.012, 0.15, 0.5), 0, y + 0.022, 0.035), K.orange, M.gloss);
  P.add(at(lathe([[0, 0], [0.072, 0], [0.074, 0.006], [0.07, 0.01], [0, 0.01]], 26), 0, y + 0.024, 0.11), K.char, M.gloss);
  // coil spring arm at the back of the cradle
  const coil = []; for (let k = 0; k <= 40; k++) { const a = k / 40 * Math.PI * 10; coil.push([Math.cos(a) * 0.012, y + 0.02 + Math.sin(a) * 0.012, -0.03 + k / 40 * 0.07]); }
  P.add(tube(coil, 0.0022, 5, 120), C.metal, M.metal);
  P.add(at(rbox(0.03, 0.03, 0.016, 0.4), 0, y + 0.032, 0.046), K.orange, M.gloss);   // pusher
  // spare-disc magazine (stack of discs) under the nose, cream cartridge, front grip for the left hand
  P.add(at(rbox(0.044, 0.07, 0.05, 0.4), 0, y - 0.05, 0.1), K.cream, M.gloss);
  for (let k = 0; k < 4; k++) I.add(at(lathe([[0, 0], [0.026, 0], [0.026, 0.006], [0, 0.006]], 18), 0, y - 0.08 + k * 0.012, 0.1));
  P.add(at(superEllipsoid(0.0124, 0.03, 0.0105, 0.5, 0.55, 8, 6), 0, y - 0.11, 0.1), C.rubber, M.rubber);
  // the loaded disc: team ink rim + dome, cream paw print on top
  DI.add(at(lathe(smoothProfile([[0, 0.012], [0.05, 0.011], [0.064, 0.006], [0.066, 0.0], [0.06, -0.004], [0, -0.003]], 10), 28), 0, y + 0.038, 0.11));
  const paw = (x, z, r) => DISC.add(at(superEllipsoid(r, 0.0014, r * 1.1, 1, 1, 10, 4), x, y + 0.0505, 0.11 + z), K.cream, M.print);
  paw(0, -0.008, 0.016); for (const [x, z] of [[-0.02, 0.014], [-0.007, 0.024], [0.007, 0.024], [0.02, 0.014]]) paw(x, z, 0.0065);
  return {
    kind: 'disc', body: P.build(), ink: I.build(),
    parts: { trigger: part(T, TRIGGER_PIVOT), disc: part(DISC, new V3(0, y + 0.04, 0.11)), discInk: part(DI, new V3(0, y + 0.04, 0.11), 'ink') },
    muzzle: new V3(0, y + 0.04, 0.18),
    gripR: GRIP_PISTOL,
    gripL: { pos: new V3(0, y - 0.11, 0.1), handZ: new V3(0, 1, -0.12), handY: new V3(0.45, -0.05, -1) },
    twirl: new V3(0, 0.03, 0.05),
  };
}
function animateDisc(w, st) {
  const p = w.parts; if (!p?.disc) return;
  const s = st.sinceShoot ?? 9, k = s < 0.08 ? 0 : s < 0.32 ? (s - 0.08) / 0.24 : 1;
  const sc = Math.max(0.001, k);
  for (const q of [p.disc, p.discInk]) { q.scale.setScalar(sc); q.rotation.y = (st.t || 0) * 2 * (1 - k); }
  if (p.trigger) p.trigger.rotation.x = s < 0.1 ? 0.35 : 0;
}

// ---------------------------------------------------------------------------------------------- Pointer Burst
// A pointer dog's head in cream plastic: long snout (the barrel, dark nose = muzzle), floppy toy-blue ears, a blue
// collar with a tag, three team-ink pellets queued in a window along the brow, a stubby tail at the back.
function buildPointer() {
  const P = new Parts(), I = new Parts(), T = new Parts(), PEL = new Parts();
  pistolGrip(P, { T, baseCol: K.blue });
  const y = 0.078;
  P.add(at(superEllipsoid(0.031, 0.04, 0.075, 0.6, 0.7, 16, 12, (q) => { if (q.z < -0.03) q.y *= 1 - 0.25 * (-0.03 - q.z) / 0.045; }), 0, y, 0.0), K.white, M.gloss);
  P.add(at(superEllipsoid(0.022, 0.025, 0.07, 0.55, 0.7, 14, 10, (q) => { q.y += (q.z > 0 ? -0.15 : 0) * q.z; }), 0, y - 0.004, 0.105), K.white, M.gloss);
  P.add(at(superEllipsoid(0.0165, 0.013, 0.012, 0.8, 0.8, 12, 8), 0, y - 0.012, 0.172), K.char, M.gloss);   // nose
  P.add(at(latheZ([[0, 0.172], [0.0068, 0.172], [0.0068, 0.186], [0, 0.186]], 10), 0, y - 0.012, 0), C.lens, M.gloss);
  for (const sx of [1, -1]) {
    const ear = superEllipsoid(0.006, 0.042, 0.024, 0.7, 0.8, 8, 10, (q) => { q.z += 0.25 * (q.y + 0.042) ** 2 * 10 * 0; q.x += 0.12 * (0.042 - q.y) * 0.5 * sx; });
    ear.rotateZ(sx * 0.18); ear.rotateX(0.2); P.add(at(ear, sx * 0.035, y - 0.004, -0.02), K.blue, M.satin);
    P.add(at(superEllipsoid(0.007, 0.008, 0.007, 1, 1, 10, 6), sx * 0.024, y + 0.018, 0.045), K.char, M.gloss);          // eyes
    P.add(at(superEllipsoid(0.0024, 0.0024, 0.0024, 1, 1, 6, 4), sx * 0.0285, y + 0.021, 0.049), K.white, M.gloss);
    screw(P, new V3(sx * 0.03, y - 0.02, -0.03), new V3(sx, 0, 0), 0.0026);
  }
  // brow window with three queued pellets (team ink)
  P.add(at(rbox(0.024, 0.016, 0.07, 0.5), 0, y + 0.036, -0.004), K.char, M.gloss);
  for (let k = 0; k < 3; k++) PEL.add(at(ball(0.0085, 10, 8), 0, y + 0.043, -0.026 + k * 0.022));
  // collar + tag, tail
  P.add(at(deformG(torus(0.034, 0.0055, 5, 24), (v) => { v.y *= 1.2; }), 0, y, -0.052), K.blue, M.gloss);
  P.add(at(superEllipsoid(0.01, 0.012, 0.0025, 1, 1, 10, 6), 0, y - 0.045, -0.05), K.yellow, M.metal);
  P.add(orient(lathe(smoothProfile([[0.007, 0], [0.006, 0.02], [0.004, 0.035], [0, 0.038]], 6), 8), new V3(0, 0.6, -1), new V3(0, y + 0.02, -0.07)), K.blue, M.satin);
  // vertical front grip for the left hand
  P.add(at(superEllipsoid(0.0124, 0.026, 0.0105, 0.5, 0.55, 8, 6), 0, y - 0.05, 0.085), C.rubber, M.rubber);
  return {
    kind: 'pointer', body: P.build(), ink: I.build(),
    parts: { trigger: part(T, TRIGGER_PIVOT), pellets: part(PEL, new V3(0, y + 0.043, -0.004), 'ink') },
    muzzle: new V3(0, y - 0.012, 0.19),
    gripR: GRIP_PISTOL,
    gripL: { pos: new V3(0, y - 0.05, 0.085), handZ: new V3(0, 1, -0.12), handY: new V3(0.45, -0.05, -1) },
    twirl: new V3(0, 0.03, 0.04),
  };
}
function animatePointer(w, st) {
  const p = w.parts; if (!p?.pellets) return;
  const s = st.sinceShoot ?? 9;
  p.pellets.position.z = (w.def.parts.pellets.pivot.z) + (s < 0.2 ? -0.01 * (1 - s / 0.2) : 0);
  if (p.trigger) p.trigger.rotation.x = s < 0.08 ? 0.35 : 0;
}

// ---------------------------------------------------------------------------------------------- Fetch Launcher
// Sunny-yellow ball launcher: a fat barrel with a charcoal muzzle ring, a clear hopper on top holding three team-ink
// balls, an orange pump grip underneath for the left hand.
function buildFetch() {
  const P = new Parts(), I = new Parts(), T = new Parts(), BALLS = new Parts();
  pistolGrip(P, { T, baseCol: K.char });
  const y = 0.082;
  P.add(at(latheZ(smoothProfile([[0, -0.09], [0.03, -0.088], [0.04, -0.07], [0.042, 0.05], [0.044, 0.18], [0.047, 0.2], [0, 0.2]], 14), 22), 0, y, 0), K.yellow, M.gloss);
  P.add(at(latheZ([[0.03, 0.198], [0.05, 0.198], [0.052, 0.225], [0.032, 0.225]], 24), 0, y, 0), K.char, M.gloss);
  P.add(at(latheZ([[0, 0.2], [0.033, 0.2], [0.033, 0.205], [0, 0.205]], 18), 0, y, 0), C.lens, M.gloss);
  I.add(at(torus(0.051, 0.004, 5, 24), 0, y, 0.212));
  for (const z of [-0.05, 0.14]) P.add(at(torus(0.0425, 0.0035, 5, 24), 0, y, z), K.char, M.satin);
  // hopper: clear-ish cream dome (gloss) on a charcoal collar, three balls inside
  P.add(at(lathe([[0, 0], [0.02, 0], [0.022, 0.012], [0, 0.012]], 16), 0, y + 0.036, 0.03), K.char, M.satin);
  P.add(at(superEllipsoid(0.034, 0.03, 0.05, 0.75, 0.8, 16, 10), 0, y + 0.072, 0.03), '#e7eef0', M.gloss);
  for (const [dz, dy] of [[-0.022, 0], [0.022, 0], [0, 0.026]]) BALLS.add(at(ball(0.019), 0, y + 0.064 + dy, 0.03 + dz));
  // pump grip under the barrel (orange), charcoal slide rail
  P.add(at(rbox(0.016, 0.012, 0.13, 0.5), 0, y - 0.045, 0.1), K.char, M.satin);
  P.add(at(latheZ(smoothProfile([[0, 0.06], [0.016, 0.062], [0.0185, 0.075], [0.018, 0.12], [0.0185, 0.15], [0.016, 0.16], [0, 0.162]], 10), 14), 0, y - 0.058, 0), K.orange, M.rubber);
  // paw decal on the flank
  for (const sx of [1, -1]) {
    const dot = (yy, zz, r) => P.add(orient(superEllipsoid(r, 0.0012, r, 1, 1, 10, 4), new V3(sx, 0, 0), new V3(sx * 0.0425, y + yy, zz)), K.orange, M.print);
    dot(-0.004, 0.08, 0.011); for (const [yy, zz] of [[0.016, 0.066], [0.02, 0.08], [0.016, 0.094]]) dot(yy, zz, 0.0045);
  }
  return {
    kind: 'fetch', body: P.build(), ink: I.build(),
    parts: { trigger: part(T, TRIGGER_PIVOT), balls: part(BALLS, new V3(0, y + 0.064, 0.03), 'ink') },
    muzzle: new V3(0, y, 0.226),
    gripR: GRIP_PISTOL,
    gripL: { pos: new V3(0, y - 0.058, 0.11), handZ: new V3(0, 0, 1), handY: new V3(0.8, -0.55, -0.1) },
    twirl: new V3(0, 0.03, 0.06),
  };
}
function animateFetch(w, st) {
  const p = w.parts; if (!p?.balls) return;
  const s = st.sinceShoot ?? 9;
  p.balls.position.y = w.def.parts.balls.pivot.y + (s < 0.25 ? 0.012 * Math.sin(s / 0.25 * Math.PI) : 0);
  if (p.trigger) p.trigger.rotation.x = s < 0.1 ? 0.35 : 0;
}

// ---------------------------------------------------------------------------------------------- Squeaky Mallet
// A toy mallet: varnished wooden handle with a rubber grip, a fat sakura-pink barrel head with mint end caps (team-ink
// paw print on each face) and a squeaker vent. Held like a roller (top hand at the end, left hand mid-shaft); the head
// sits at the end of the shaft across the swing plane.
function buildMallet() {
  const P = new Parts(), I = new Parts();
  const L = 0.6;
  P.add(latheZ([[0, -0.07], [0.0112, -0.07], [0.0125, 0.0], [0.0118, L], [0, L]], 12), K.wood, M.gloss);
  P.add(latheZ(smoothProfile([[0, -0.098], [0.0122, -0.096], [0.0148, -0.086], [0.0142, -0.05], [0.0142, 0.03], [0.0152, 0.05], [0.012, 0.058]], 10), 12), K.char, M.rubber);
  P.add(latheZ([[0, -0.104], [0.012, -0.102], [0.015, -0.096], [0, -0.096]], 12), K.mint, M.gloss);
  I.add(at(torus(0.0128, 0.0026, 5, 14), 0, 0, 0.18));
  // head: barrel along Y, centred at the shaft end
  const H = new V3(0, 0, L + 0.07), hr = 0.072, hh = 0.11;
  P.add(at(lathe(smoothProfile([[0, -hh], [hr * 0.86, -hh], [hr * 0.98, -hh * 0.8], [hr, 0], [hr * 0.98, hh * 0.8], [hr * 0.86, hh], [0, hh]], 14), 28), H.x, H.y, H.z), K.pink, M.gloss);
  for (const sy of [1, -1]) {
    P.add(at(lathe(sy > 0 ? [[0, hh - 0.004], [hr * 0.9, hh - 0.004], [hr * 0.92, hh + 0.014], [hr * 0.8, hh + 0.028], [0, hh + 0.03]] : [[0, -hh - 0.03], [hr * 0.8, -hh - 0.028], [hr * 0.92, -hh - 0.014], [hr * 0.9, -hh + 0.004], [0, -hh + 0.004]], 28), H.x, H.y, H.z), K.mint, M.gloss);
    const fy = H.y + sy * (hh + 0.0305);
    I.add(at(superEllipsoid(0.022, 0.002, 0.024, 1, 1, 12, 4), 0, fy, H.z - 0.006));
    for (const [x, z] of [[-0.028, 0.02], [-0.01, 0.034], [0.01, 0.034], [0.028, 0.02]]) I.add(at(superEllipsoid(0.0085, 0.002, 0.0095, 1, 1, 10, 4), x, fy, H.z + z));
  }
  P.add(at(torus(hr + 0.002, 0.005, 5, 28), H.x, H.y + 0.035, H.z), K.cream, M.gloss);
  P.add(at(torus(hr + 0.002, 0.005, 5, 28), H.x, H.y - 0.035, H.z), K.cream, M.gloss);
  P.add(orient(lathe([[0, 0], [0.012, 0], [0.012, 0.006], [0.006, 0.008], [0, 0.008]], 12), new V3(0, 0, 1), new V3(0, 0, H.z + hr - 0.004)), K.char, M.gloss);   // squeaker vent
  P.add(at(latheZ([[0.0, L - 0.03], [0.02, L - 0.028], [0.022, L], [0, L + 0.004]], 14), 0, 0, 0), K.cream, M.gloss);   // shaft collar
  return {
    kind: 'mallet', body: P.build(), ink: I.build(),
    muzzle: H.clone(), drumAt: H.clone(), drumR: hr,
    gripR: { pos: new V3(0, 0, -0.022), handZ: new V3(0, 0, 1), handY: new V3(-0.3, 1, 0) },
    gripL: { pos: new V3(0, 0, 0.2), handZ: new V3(0, 0, 1), handY: new V3(0.5, 1, 0) },
    twirl: new V3(0, 0, 0),
  };
}

// ---------------------------------------------------------------------------------------------- Suds Wand
// Teal bubble gun: a rounded body on a pistol grip, an amber paw-shaped bubble ring at the front (four toe-bean rings
// around a big pad ring, team-ink soap film), a soap bottle hanging under the nose (team ink suds; the left hand holds
// its neck) and a little fan pod at the back.
function buildWand() {
  const P = new Parts(), I = new Parts(), T = new Parts(), FAN = new Parts();
  pistolGrip(P, { T, baseCol: K.teal });
  const y = 0.074;
  P.add(at(superEllipsoid(0.031, 0.038, 0.085, 0.55, 0.62, 14, 10, (q) => { if (q.z > 0.04) q.y *= 1 - 0.25 * (q.z - 0.04) / 0.05; }), 0, y, 0.03), K.teal, M.gloss);
  P.add(at(superEllipsoid(0.027, 0.012, 0.08, 0.4, 0.5, 12, 6), 0, y - 0.034, 0.032), K.char, M.satin);
  P.add(at(latheZ(smoothProfile([[0, -0.1], [0.026, -0.098], [0.038, -0.086], [0.04, -0.07], [0.033, -0.05], [0, -0.05]], 8), 20), 0, y, 0), K.cream, M.gloss);
  for (let k = 0; k < 5; k++) { const b = superEllipsoid(0.014, 0.004, 0.002, 0.8, 0.8, 6, 4); b.rotateZ(k * Math.PI * 2 / 5); b.translate(Math.cos(k * Math.PI * 2 / 5) * 0.014, Math.sin(k * Math.PI * 2 / 5) * 0.014, 0); FAN.add(at(b, 0, y, -0.102), K.char, M.satin); }
  P.add(at(superEllipsoid(0.012, 0.012, 0.012, 1, 1, 10, 8), 0, y + 0.034, -0.01), K.cream, M.gloss);            // bubble button
  // nozzle neck + paw ring frame
  P.add(at(latheZ([[0, 0.105], [0.02, 0.105], [0.022, 0.13], [0.016, 0.15], [0, 0.15]], 16), 0, y, 0), K.char, M.gloss);
  const RZ = 0.165, pad = { x: 0, y: y + 0.0, r: 0.05 };
  const ring = (cx, cy, r, tr) => {
    P.add(at(torus(r, tr, 6, 32), cx, cy, RZ), K.yellow, M.gloss);
    I.add(at(deformG(lathe([[0, -0.0012], [r - tr * 0.5, -0.0012], [r - tr * 0.5, 0.0012], [0, 0.0012]], 24), (v) => { const t = v.y; v.y = v.z; v.z = t; }), cx, cy, RZ));
  };
  ring(pad.x, pad.y - 0.01, pad.r, 0.009);
  for (const [dx, dy, r] of [[-0.058, 0.04, 0.019], [-0.022, 0.07, 0.02], [0.022, 0.07, 0.02], [0.058, 0.04, 0.019]]) ring(dx, y + dy, r, 0.007);
  P.add(at(latheZ([[0, 0.148], [0.012, 0.148], [0.012, RZ - 0.006], [0, RZ - 0.006]], 10), 0, y - 0.01 - pad.r + 0.004, 0), K.char, M.satin);
  // soap bottle under the nose: rubber neck (left hand), cream cap, team suds bulb, charcoal foot
  const bt = (g) => { g.rotateX(-0.1); return at(g, 0, 0.0, 0.1); };
  P.add(bt(lathe(smoothProfile([[0, -0.034], [0.0112, -0.0335], [0.0134, -0.027], [0.0128, 0.0], [0.0134, 0.026], [0.0112, 0.032], [0, 0.033]], 10), 12)), C.rubber, M.rubber);
  P.add(bt(lathe([[0, 0.03], [0.016, 0.03], [0.018, 0.035], [0.016, 0.045], [0, 0.046]], 14)), K.char, M.gloss);
  P.add(bt(lathe([[0, -0.032], [0.017, -0.032], [0.019, -0.037], [0.0185, -0.044], [0, -0.044]], 16)), K.cream, M.gloss);
  I.add(bt(lathe(smoothProfile([[0, -0.042], [0.02, -0.045], [0.032, -0.06], [0.036, -0.082], [0.034, -0.104], [0.024, -0.114], [0, -0.116]], 12), 18)));
  P.add(bt(lathe([[0, -0.122], [0.019, -0.122], [0.022, -0.118], [0.021, -0.11], [0, -0.109]], 16)), K.char, M.gloss);
  return {
    kind: 'wand', body: P.build(), ink: I.build(),
    parts: { trigger: part(T, TRIGGER_PIVOT), fan: part(FAN, new V3(0, y, -0.102)) },
    muzzle: new V3(0, y + 0.01, RZ + 0.01),
    gripR: GRIP_PISTOL,
    gripL: { pos: new V3(0, 0.0, 0.1), handZ: new V3(0, 1, -0.1), handY: new V3(0.45, -0.05, -1) },
    twirl: new V3(0, 0.03, 0.03),
  };
}
function animateWand(w, st) {
  const p = w.parts; if (!p?.fan) return;
  const s = st.sinceShoot ?? 9, on = s < 0.5 ? 1 : 0.15;
  w.wandSpin = (w.wandSpin || 0) + (st.dt || 0) * 30 * on;
  p.fan.rotation.z = w.wandSpin;
  if (p.trigger) p.trigger.rotation.x = s < 0.1 ? 0.35 : 0;
}

registerWeaponModel('hose', buildHose, animateHose);
registerWeaponModel('disc', buildDisc, animateDisc);
registerWeaponModel('pointer', buildPointer, animatePointer);
registerWeaponModel('fetch', buildFetch, animateFetch);
registerWeaponModel('mallet', buildMallet);
registerWeaponModel('wand', buildWand, animateWand);

// ---------------------------------------------------------------------------------------------- icons
// (ui-icons.js kit: 64² box, dark outline, light / dark plastic, team ink = currentColor, white glints)
const O = 'stroke="#15121c" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"';
const svg = (body) => `<svg class="iw-ico " viewBox="0 0 64 64" aria-hidden="true">${body}</svg>`;
WEAPON_ICONS.hose = svg(`<g ${O}>
  <path d="M8 50 Q4 36 14 32" fill="none" stroke-width="9"/><path d="M8 50 Q4 36 14 32" fill="none" stroke="${K.canvas}" stroke-width="4.5"/>
  <rect x="13" y="25" width="22" height="14" rx="6" fill="${K.red}"/>
  <path d="M18 39 L16 52 L23 52 L25 39 Z" fill="#2b2735"/>
  <rect x="34" y="28.5" width="14" height="7" rx="2" fill="${K.brass}"/>
  <path d="M48 27 L55 29.5 L55 34.5 L48 37 Z" fill="${K.brass}"/>
  <ellipse cx="24" cy="21" rx="7" ry="2.6" fill="${K.brass}"/></g>
  <path d="M56 32 Q60 30 62 26 M56 32 L63 32 M56 32 Q60 34 62 38" stroke="currentColor" stroke-width="3.4" fill="none" stroke-linecap="round"/>
  <rect x="17" y="31" width="14" height="3" rx="1.5" fill="currentColor"/><path d="M16 28 L22 28" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>`);
WEAPON_ICONS.disc = svg(`<g ${O}>
  <rect x="12" y="30" width="30" height="10" rx="4" fill="#2b2735"/>
  <path d="M19 40 L17 53 L24 53 L26 40 Z" fill="#2b2735"/>
  <ellipse cx="40" cy="26" rx="18" ry="7" fill="currentColor"/></g>
  <ellipse cx="40" cy="25" rx="5" ry="2" fill="#fff" fill-opacity=".9"/>
  <circle cx="33.5" cy="22.5" r="1.6" fill="#fff" fill-opacity=".9"/><circle cx="37" cy="21.2" r="1.6" fill="#fff" fill-opacity=".9"/><circle cx="43" cy="21.2" r="1.6" fill="#fff" fill-opacity=".9"/><circle cx="46.5" cy="22.5" r="1.6" fill="#fff" fill-opacity=".9"/>
  <path d="M6 22 L14 22 M4 27 L13 27" stroke="#15121c" stroke-width="2.4" stroke-linecap="round" opacity=".55"/>`);
WEAPON_ICONS.pointer = svg(`<g ${O}>
  <path d="M10 24 Q10 16 20 16 L34 16 Q42 16 44 22 L56 24 Q60 25 60 30 Q60 35 55 35 L36 36 L28 37 L26 50 L18 50 L19 37 Q10 36 10 28 Z" fill="${K.white}"/>
  <path d="M16 18 Q8 26 14 36 Q20 32 22 20 Z" fill="${K.blue}"/>
  <circle cx="58" cy="29" r="3.4" fill="#2b2735"/></g>
  <circle cx="30" cy="24" r="2.6" fill="#2b2735"/>
  <circle cx="26" cy="12" r="3" fill="currentColor"/><circle cx="34" cy="12" r="3" fill="currentColor"/><circle cx="42" cy="12" r="3" fill="currentColor"/>
  <path d="M20 21 L28 20" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>`);
WEAPON_ICONS.fetch = svg(`<g ${O}>
  <rect x="10" y="28" width="40" height="14" rx="7" fill="${K.yellow}"/>
  <rect x="48" y="26" width="8" height="18" rx="3" fill="#2b2735"/>
  <path d="M16 42 L14 55 L21 55 L24 42 Z" fill="#2b2735"/>
  <rect x="30" y="42" width="16" height="6" rx="3" fill="${K.orange}"/>
  <path d="M22 28 Q22 14 34 14 Q46 14 46 28 Z" fill="#e7eef0"/></g>
  <circle cx="29" cy="23" r="4.2" fill="currentColor"/><circle cx="38" cy="23" r="4.2" fill="currentColor"/><circle cx="33.5" cy="17.5" r="3.8" fill="currentColor"/>
  <path d="M14 32 L26 32" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>`);
WEAPON_ICONS.mallet = svg(`<g ${O}>
  <path d="M30 58 L36 24" stroke-width="9"/><path d="M30 58 L36 24" stroke="${K.wood}" stroke-width="4.5"/>
  <rect x="14" y="8" width="40" height="22" rx="9" transform="rotate(10 34 19)" fill="${K.pink}"/>
  <rect x="10" y="8" width="8" height="22" rx="4" transform="rotate(10 34 19)" fill="${K.mint}"/>
  <rect x="50" y="8" width="8" height="22" rx="4" transform="rotate(10 34 19)" fill="${K.mint}"/></g>
  <circle cx="34" cy="19" r="4" fill="currentColor"/><path d="M22 13 L30 14" stroke="#fff" stroke-opacity=".75" stroke-width="2.2" stroke-linecap="round"/>`);
WEAPON_ICONS.wand = svg(`<g ${O}>
  <rect x="10" y="26" width="28" height="13" rx="6" fill="${K.teal}"/>
  <path d="M16 39 L14 52 L21 52 L23 39 Z" fill="#2b2735"/>
  <path d="M30 39 L30 46 Q30 56 37 56 Q44 56 44 46 L44 39 Z" fill="currentColor"/>
  <circle cx="48" cy="34" r="9" fill="none" stroke="${K.yellow}" stroke-width="4"/>
  <circle cx="40" cy="20" r="3.4" fill="none" stroke="${K.yellow}" stroke-width="2.6"/><circle cx="47" cy="17" r="3.4" fill="none" stroke="${K.yellow}" stroke-width="2.6"/><circle cx="54" cy="17" r="3.4" fill="none" stroke="${K.yellow}" stroke-width="2.6"/><circle cx="60" cy="21" r="3" fill="none" stroke="${K.yellow}" stroke-width="2.4"/></g>
  <circle cx="48" cy="34" r="6" fill="currentColor" fill-opacity=".35"/><path d="M14 30 L24 30" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>`);
