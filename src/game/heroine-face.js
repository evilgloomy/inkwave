// INKWAVE — hi-fi heroine faces: a 4096² atlas (mipmapped, anisotropic) drawn once per heroine with canvas 2D, matched
// to her design sheet. 2 columns × 4 rows of 2048×1024 cells (5120 px/m); every cell maps the head's face shell UV (x −0.2…0.2 m, y 1.0…1.2 m kid space
// by default — a heroine's spec may move the window up with win.y0, e.g. Momo's taller head: y 1.05…1.25;
// planar front projection — tools/hifi/build.py face_decal). heroine-mats.js makeHifiFaceMaterial composites:
//   0 eye frame (rim, upper lid, lashes, fixed highlights)   1 eye interior mask   2 iris + pupil (slides with gaze)
//   3 closed eyes (blink)                                    4 happy closed ^ ^ (victory / big smile)
//   5 nose + resting ω mouth                                 6 nose + open mouth   7 blush
import * as THREE from 'three';

const X0 = -0.2, CW = 2048, CH = 1024, PPM = CW / 0.4;

/** Per-heroine face design (metres, kid space; her left eye = +x, mirrored for the right). */
export const FACE_SPEC = {
  chloe: {
    // measured off the round-2 front view (tools/hifi/headmatch.py): eye disc incl. rim 0.089 × 0.097 m at ±0.107, y 1.138
    eye: { x: 0.107, y: 1.139, rx: 0.046, ry: 0.0505 },
    iris: ['#c98a1c', '#f2c14e'], irisRing: '#a86b12', irisLite: '#f9d77c',
    pupil: { dx: -0.016, dy: -0.007, rx: 0.0205, ry: 0.035, c: '#060606' },
    hl: [{ dx: -0.01, dy: 0.024, r: 0.0095 }, { dx: 0.009, dy: -0.021, r: 0.0036 }],   // pupil-relative, same light side on both eyes
    rim: '#070707', rimW: 0.0042, lidW: 0.0085, lashes: 2,
    closed: '#d9a33a', closedW: 0.0042,
    nose: { y: 1.077, w: 0.035, h: 0.021, c: '#030303', lite: '#6a6a70' },
    mouth: { y: 1.04, w: 0.075, dip: 0.015, c: '#030303', lw: 0.0038, lite: 'rgba(130,130,138,0.6)' },
    blush: { x: 0.146, y: 1.073, rx: 0.0235, ry: 0.015, c: '#f08d9b', hatch: '#d86476' },
  },
  momo: {
    // Momo (Shiba), measured off skins/shiba/concepts/r2_2d/A008_momo_2d_turnaround.png (front, 416.6 px/m): eyes at
    // big black nose, an open smile with a pink tongue as her resting mouth
    // v2, re-measured on the 4096 px guide sheet (996.6 px/m): eye outline x 0.046…0.120, y 1.158…1.235; the iris
    // (x 0.049…0.097, y 1.163…1.230) is a deep warm brown set toward the nose with the white showing outside it, a
    // big highlight up on its nose side, a thin dark outline (a little heavier along the top lid), no ring
    win: { y0: 1.05 },
    eye: { x: 0.083, y: 1.197, rx: 0.035, ry: 0.039 },
    happy: { x: 0.077, y: 1.2, rx: 0.033, ry: 0.037 },
    sclera: '#ffffff', iris: ['#2c1f15', '#3f2b1d'], irisLite: '#6e4d33', irisR: [0.72, 0.86], irisDx: -0.012, irisRing: null, pupilGlow: false,
    pupil: { dx: -0.011, dy: 0.001, rx: 0.013, ry: 0.019, c: '#1c120b' },
    hl: [{ dx: -0.002, dy: 0.0125, r: 0.0078 }], hlMirror: true,
    rim: '#2b1c12', rimW: 0.0024, lidW: 0.0046, lashes: 0,
    closed: '#3b2414', closedW: 0.0042,
    nose: { y: 1.146, w: 0.06, h: 0.042, c: '#0b0b0c', lite: '#56565c', round: true },
    mouth: { y: 1.108, w: 0.108, dip: 0.012, open: 0.037, cheer: 1.3, c: '#2b1c12', lw: 0.0032, rest: 'open', inside: '#7f4536', tongue: '#f29385' },
    blush: { x: 0.125, y: 1.148, rx: 0.025, ry: 0.0135, c: '#f6a7ab', hatch: '#e7828c' },
  },
  honey: {
    // Honey (Golden Retriever), measured off concepts/roster/r2/honey_golden_retriever/honey_golden_retriever_turnaround.png
    // (front, 357.9 px/m, ground 607, centre 176.5): big brown eyes (±0.10, 1.16), a small dark nose at 1.08, a small
    // smile at 1.03, soft pink blush (±0.16, 1.09), cream muzzle under 1.10
    win: { y0: 1.005 },
    eye: { x: 0.10, y: 1.158, rx: 0.038, ry: 0.046 },
    happy: { x: 0.095, y: 1.162, rx: 0.036, ry: 0.045 },
    sclera: '#fffaf2', iris: ['#2e180c', '#5a3420'], irisLite: '#7a4a2a', irisR: [0.66, 0.82], irisDx: -0.006, irisRing: null, pupilGlow: false,
    pupil: { dx: -0.006, dy: 0.001, rx: 0.014, ry: 0.02, c: '#1a100c' },
    hl: [{ dx: -0.004, dy: 0.014, r: 0.008 }], hlMirror: true,
    rim: '#4a2e14', rimW: 0.0026, lidW: 0.0044, lashes: 0,
    closed: '#4a2e14', closedW: 0.0042,
    nose: { y: 1.08, w: 0.042, h: 0.028, c: '#1a120e', lite: '#4a3a30', round: true },
    mouth: { y: 1.03, w: 0.072, dip: 0.008, open: 0.0, cheer: 1.1, c: '#2a1a10', lw: 0.003, rest: 'smile' },
    blush: { x: 0.16, y: 1.09, rx: 0.028, ry: 0.016, c: '#f2a07e', hatch: '#e09070' },
  },  bluebell: {
    // Bluebell (Ragdoll), measured off concepts/roster/r2/bluebell_ragdoll/bluebell_ragdoll_turnaround.png (front,
    // 409 px/m, ground 646, centre 193.5): big sapphire eyes (±0.083, 1.19) on the cream between the seal mask's edges,
    // small dark nose at 1.14 and an ω mouth at 1.106 on the mask, pink blush (±0.122, 1.135)
    win: { y0: 1.06 },
    eye: { x: 0.083, y: 1.19, rx: 0.045, ry: 0.043 },
    happy: { x: 0.08, y: 1.193, rx: 0.042, ry: 0.042 },
    sclera: '#fffaf2', iris: ['#1f3f78', '#4f86c6'], irisLite: '#8fc0ef', irisR: [0.68, 0.84], irisDx: -0.008, irisRing: '#16284a', pupilGlow: false,
    pupil: { dx: -0.008, dy: 0.0, rx: 0.014, ry: 0.019, c: '#141826' },
    hl: [{ dx: -0.006, dy: 0.016, r: 0.009 }], hlMirror: true,
    rim: '#2e2420', rimW: 0.0026, lidW: 0.0046, lashes: 0,
    closed: '#2e2420', closedW: 0.0042,
    nose: { y: 1.14, w: 0.04, h: 0.02, c: '#241a16', lite: '#4a3a32', round: true },
    mouth: { y: 1.106, w: 0.066, dip: 0.007, open: 0.0, cheer: 1.0, c: '#241a16', lw: 0.003, rest: 'smile' },
    blush: { x: 0.122, y: 1.135, rx: 0.023, ry: 0.015, c: '#f2a3a8', hatch: '#e08e94' },
  },
  dumpling: {
    // Dumpling (Scottish Fold), measured off concepts/roster/r2/dumpling_scottish_fold/dumpling_scottish_fold_turnaround.png
    // (front, 379.3 px/m, ground 626, centre 168.5): big round copper eyes (±0.106, 1.219) with large dark pupils and a
    // white highlight up on the outer side, a small grey-brown nose at 1.159, an ω mouth at 1.113 on the cream muzzle;
    // the sheet shows no blush (a faint warm grey keeps the cell)
    win: { y0: 1.08 },
    eye: { x: 0.106, y: 1.219, rx: 0.05, ry: 0.05 },
    happy: { x: 0.102, y: 1.222, rx: 0.047, ry: 0.046 },
    sclera: '#fffaf2', iris: ['#a95a1e', '#d98a3e'], irisLite: '#f0b070', irisR: [0.76, 0.9], irisDx: -0.006, irisRing: '#6a3812', pupilGlow: false,
    pupil: { dx: -0.006, dy: 0.0, rx: 0.021, ry: 0.029, c: '#141010' },
    hl: [{ dx: 0.008, dy: 0.016, r: 0.009 }], hlMirror: true,
    rim: '#2a2220', rimW: 0.003, lidW: 0.0075, lashes: 0,
    closed: '#2a2220', closedW: 0.0042,
    nose: { y: 1.159, w: 0.044, h: 0.022, c: '#5a4e4c', lite: '#8a7e7c', round: true },
    mouth: { y: 1.113, w: 0.078, dip: 0.008, open: 0.0, cheer: 1.0, c: '#3a3534', lw: 0.0028, rest: 'smile' },
    blush: { x: 0.15, y: 1.15, rx: 0.022, ry: 0.013, c: 'rgba(214,190,190,0.35)', hatch: 'rgba(200,176,176,0.3)' },
  },
  patch: {
    // Patch (Calico), measured off concepts/roster/r3/patch_calico/patch_calico_turnaround.png (front, 380.7 px/m,
    // ground 625, centre 178.5): big green eyes (±0.083, 1.167; iris 0.055 × 0.087) with large dark pupils, two
    // highlights and short lash flicks at the outer corners, a small pink-grey nose at 1.12, an ω mouth at 1.088
    win: { y0: 1.04 },
    eye: { x: 0.083, y: 1.167, rx: 0.036, ry: 0.046 },
    happy: { x: 0.081, y: 1.17, rx: 0.034, ry: 0.04 },
    sclera: '#fffdf8', iris: ['#2f7a3a', '#62b86a'], irisLite: '#9bd99a', irisR: [0.8, 0.92], irisDx: -0.004, irisRing: '#1f4a26', pupilGlow: false,
    pupil: { dx: -0.004, dy: 0.0, rx: 0.014, ry: 0.024, c: '#121412' },
    hl: [{ dx: 0.006, dy: 0.018, r: 0.008 }, { dx: -0.01, dy: -0.016, r: 0.004 }], hlMirror: true,
    rim: '#1f1d1f', rimW: 0.0028, lidW: 0.007, lashes: 2,
    closed: '#1f1d1f', closedW: 0.0042,
    nose: { y: 1.121, w: 0.03, h: 0.016, c: '#b88a8e', lite: '#d8aeb0', round: true },
    mouth: { y: 1.088, w: 0.058, dip: 0.007, open: 0.0, cheer: 1.0, c: '#2c2626', lw: 0.0026, rest: 'smile' },
    blush: { x: 0.135, y: 1.115, rx: 0.02, ry: 0.012, c: 'rgba(242,170,175,0.35)', hatch: 'rgba(224,150,156,0.3)' },
  },
  mochi: {
    // Mochi (Bichon), measured off concepts/roster/r3b/mochi_bichon/mochi_bichon_turnaround.png (front, 399.3 px/m,
    // ground 639, centre 189): big glossy black eyes (±0.073, 1.136; 0.043 × 0.053) with white highlights, a round
    // black nose at 1.101, an open smile with a pink tongue (1.035 … 1.075), pink blush (±0.112, 1.097)
    win: { y0: 1.0 },
    eye: { x: 0.074, y: 1.136, rx: 0.0255, ry: 0.0305 },
    happy: { x: 0.074, y: 1.14, rx: 0.026, ry: 0.028 },
    sclera: '#161213', iris: ['#161213', '#2a2224'], irisLite: '#3a3234', irisR: [0.98, 1.0], irisDx: 0, irisRing: null, pupilGlow: false,
    pupil: { dx: 0, dy: 0, rx: 0.013, ry: 0.018, c: '#0a0808' },
    hl: [{ dx: 0.008, dy: 0.013, r: 0.0075 }, { dx: -0.008, dy: -0.012, r: 0.0035 }], hlMirror: true,
    rim: '#0f0c0c', rimW: 0.0026, lidW: 0.004, lashes: 0,
    closed: '#1a1414', closedW: 0.0042,
    nose: { y: 1.101, w: 0.05, h: 0.034, c: '#141112', lite: '#5a5658', round: true },
    mouth: { y: 1.074, w: 0.084, dip: 0.01, open: 0.038, cheer: 1.25, c: '#2a1a16', lw: 0.003, rest: 'open', inside: '#8a4a42', tongue: '#f2a49a' },
    blush: { x: 0.112, y: 1.097, rx: 0.021, ry: 0.012, c: '#f9b9b0', hatch: '#ef9e96' },
  },
  pip: {
    // Pip (Chihuahua), measured off concepts/roster/r3/pip_chihuahua/pip_chihuahua_turnaround_on_guide_4096x1760.png
    // (front, 997 px/m, ground 1598, centre 841): big dark eyes (±0.0955, 1.133; 0.085 × 0.080) — a dark grey iris set
    // toward the nose with a white crescent outside it, a big black pupil, one white highlight up on the nose side, a
    // heavy black upper lid; a big round black nose at 1.077 (0.064 × 0.046), a wide ω mouth at 1.03 on the cream
    // muzzle; no blush on the sheet (a faint warm tint keeps the cell)
    win: { y0: 1.0 },
    eye: { x: 0.0955, y: 1.133, rx: 0.0425, ry: 0.04 },
    happy: { x: 0.094, y: 1.136, rx: 0.04, ry: 0.037 },
    sclera: '#ffffff', iris: ['#252527', '#36363a'], irisLite: '#56565c', irisR: [0.74, 0.94], irisDx: -0.0085, irisRing: null, pupilGlow: false,
    pupil: { dx: -0.0075, dy: 0.0035, rx: 0.0225, ry: 0.028, c: '#0b0b0c' },
    hl: [{ dx: -0.007, dy: 0.0115, r: 0.0085 }], hlMirror: true,
    rim: '#141414', rimW: 0.003, lidW: 0.0085, lashes: 1,
    closed: '#2a2420', closedW: 0.0045,
    nose: { y: 1.077, w: 0.064, h: 0.046, c: '#232325', lite: '#55555a', round: true },
    mouth: { y: 1.03, w: 0.118, dip: 0.009, open: 0.0, cheer: 1.0, c: '#2a2420', lw: 0.003, rest: 'smile' },
    blush: { x: 0.14, y: 1.07, rx: 0.022, ry: 0.012, c: 'rgba(240,172,150,0.28)', hatch: 'rgba(226,150,130,0.25)' },
  },

};

const _atlas = new Map();

/** The face atlas for a heroine: { texture, eyeBox (Vector4 cell-uv centre + radii), lidColor }. */
export function getFaceAtlas(hero) {
  if (_atlas.has(hero)) return _atlas.get(hero);
  const S = FACE_SPEC[hero] || FACE_SPEC.chloe;
  const Y0 = S.win?.y0 ?? 1.0, Y1 = Y0 + 0.2;
  const cv = document.createElement('canvas'); cv.width = CW * 2; cv.height = CH * 4;
  const g = cv.getContext('2d');
  const cell = (i, fn) => { g.save(); g.translate((i % 2) * CW, Math.floor(i / 2) * CH); g.beginPath(); g.rect(0, 0, CW, CH); g.clip(); fn(); g.restore(); };
  const px = (x) => (x - X0) * PPM, py = (y) => (Y1 - y) * PPM, m = (v) => v * PPM;
  const both = (fn) => { fn(1); fn(-1); };
  const E = S.eye;
  const eyePath = (s) => { g.beginPath(); g.ellipse(px(s * E.x), py(E.y), m(E.rx), m(E.ry), 0, 0, Math.PI * 2); };
  g.lineCap = 'round'; g.lineJoin = 'round';

  // 0 frame: thin ink rim, a heavier upper lid arc that tapers out past the outer corner into lashes, highlights
  cell(0, () => both((s) => {
    eyePath(s); g.lineWidth = m(S.rimW); g.strokeStyle = S.rim; g.stroke();
    g.beginPath(); g.ellipse(px(s * E.x), py(E.y), m(E.rx + S.rimW * 0.15), m(E.ry + S.rimW * 0.15), 0, Math.PI * 1.08, Math.PI * 1.92);
    g.lineWidth = m(S.lidW); g.stroke();
    for (let k = 0; k < S.lashes; k++) {   // short lash flicks at the outer top corner
      const a = (s > 0 ? -0.18 : Math.PI + 0.18) + s * 0.32 * k, ox = s * E.x + Math.cos(a) * E.rx * 0.96, oy = E.y + Math.abs(Math.sin(a + (s > 0 ? 0.6 : -0.6))) * E.ry * 0.6;
      g.beginPath(); g.moveTo(px(ox), py(oy)); g.quadraticCurveTo(px(ox + s * 0.011), py(oy + 0.004 + k * 0.004), px(ox + s * 0.018), py(oy + 0.011 + k * 0.006));
      g.lineWidth = m(S.lidW * 0.55); g.stroke();
    }
    for (const [i, h] of S.hl.entries()) {   // highlights sit on the pupil, both toward the same light (viewer's upper left)
      const P = S.pupil;
      const hx = S.hlMirror ? px(s * (E.x + P.dx + h.dx)) : px(s * (E.x + P.dx) + h.dx);   // hlMirror: both toward the nose
      g.beginPath(); g.ellipse(hx, py(E.y + P.dy + h.dy), m(h.r * (i ? 1 : 0.92)), m(h.r), 0, 0, Math.PI * 2);
      g.fillStyle = '#ffffff'; g.fill();
    }
  }));
  // 1 interior mask
  cell(1, () => both((s) => { eyePath(s); g.fillStyle = '#ffffff'; g.fill(); }));
  // 2 iris: vertical gradient (deep under the lid → bright toward the bottom), light ring round the pupil, pupil set
  // slightly toward the nose like the sheets. Drawn oversize so a gaze shift never shows the cell edge.
  cell(2, () => both((s) => {
    const cx = px(s * E.x), cy = py(E.y);
    const gr = g.createLinearGradient(0, cy - m(E.ry), 0, cy + m(E.ry));
    gr.addColorStop(0, S.iris[0]); gr.addColorStop(0.55, S.iris[1]); gr.addColorStop(1, S.irisLite);
    // irisR < 1: a white crescent shows round it ([x, y] factors allowed); irisRing / pupilGlow false: plain iris
    const ir = S.irisR ?? 1.6, irx = Array.isArray(ir) ? ir[0] : ir, iry = Array.isArray(ir) ? ir[1] : ir, icx = px(s * (E.x + (S.irisDx ?? 0)));
    if (S.sclera) { g.beginPath(); g.ellipse(cx, cy, m(E.rx * 1.6), m(E.ry * 1.6), 0, 0, Math.PI * 2); g.fillStyle = S.sclera; g.fill(); }   // eye white (masked by cell 1)
    g.beginPath(); g.ellipse(icx, cy, m(E.rx * irx), m(E.ry * iry), 0, 0, Math.PI * 2); g.fillStyle = gr; g.fill();
    if (S.irisRing) { g.beginPath(); g.ellipse(cx, cy, m(E.rx * 0.97), m(E.ry * 0.97), 0, 0, Math.PI * 2); g.lineWidth = m(0.004); g.strokeStyle = S.irisRing; g.globalAlpha = 0.45; g.stroke(); g.globalAlpha = 1; }
    const P = S.pupil, pcx = px(s * (E.x + P.dx)), pcy = py(E.y + P.dy);
    if (S.pupilGlow !== false) {
      const rg = g.createRadialGradient(pcx, pcy, m(P.rx * 0.9), pcx, pcy, m(P.rx * 1.9));
      rg.addColorStop(0, 'rgba(255,236,170,0.45)'); rg.addColorStop(1, 'rgba(255,236,170,0)');
      g.fillStyle = rg; g.beginPath(); g.ellipse(pcx, pcy, m(P.rx * 1.9), m(P.ry * 1.5), 0, 0, Math.PI * 2); g.fill();
    }
    g.beginPath(); g.ellipse(pcx, pcy, m(P.rx), m(P.ry), 0, 0, Math.PI * 2); g.fillStyle = P.c; g.fill();
  }));
  // 3 closed (blink): a soft downward arc with a lash flick, in the heroine's closed-eye ink (gold on Chloe's fur)
  cell(3, () => both((s) => {
    g.beginPath(); g.moveTo(px(s * (E.x - E.rx * 0.95)), py(E.y - 0.004));
    g.quadraticCurveTo(px(s * E.x), py(E.y - 0.024), px(s * (E.x + E.rx * 0.95)), py(E.y - 0.002));
    g.quadraticCurveTo(px(s * (E.x + E.rx * 1.18)), py(E.y + 0.004), px(s * (E.x + E.rx * 1.3)), py(E.y + 0.012));
    g.lineWidth = m(S.closedW); g.strokeStyle = S.closed; g.stroke();
  }));
  // 4 happy ^ ^
  cell(4, () => both((s) => {   // S.happy pins the ^ ^ to its own eye box (Momo keeps her v1 smile)
    const E = S.happy || S.eye;
    g.beginPath(); g.moveTo(px(s * (E.x - E.rx * 0.92)), py(E.y - 0.012));
    g.quadraticCurveTo(px(s * E.x), py(E.y + 0.03), px(s * (E.x + E.rx * 0.92)), py(E.y - 0.012));
    g.lineWidth = m(S.closedW * 1.25); g.strokeStyle = S.closed; g.stroke();
  }));
  const nose = () => {
    const N = S.nose, y = N.y;
    g.beginPath(); g.moveTo(px(-N.w / 2), py(y + N.h * 0.45));
    if (N.round) {   // soft rounded triangle (Momo's big dog nose): wide domed top, full round bottom
      g.moveTo(px(-N.w / 2), py(y + N.h * 0.2));
      g.bezierCurveTo(px(-N.w / 2), py(y + N.h * 0.62), px(N.w / 2), py(y + N.h * 0.62), px(N.w / 2), py(y + N.h * 0.2));
      g.bezierCurveTo(px(N.w / 2), py(y - N.h * 0.18), px(N.w * 0.2), py(y - N.h * 0.5), px(0), py(y - N.h * 0.5));
      g.bezierCurveTo(px(-N.w * 0.2), py(y - N.h * 0.5), px(-N.w / 2), py(y - N.h * 0.18), px(-N.w / 2), py(y + N.h * 0.2));
    } else {
      g.bezierCurveTo(px(-N.w / 2), py(y + N.h * 0.7), px(N.w / 2), py(y + N.h * 0.7), px(N.w / 2), py(y + N.h * 0.45));
      g.quadraticCurveTo(px(N.w * 0.18), py(y - N.h * 0.35), px(0), py(y - N.h * 0.5));
      g.quadraticCurveTo(px(-N.w * 0.18), py(y - N.h * 0.35), px(-N.w / 2), py(y + N.h * 0.45));
    }
    g.fillStyle = N.c; g.fill(); g.lineWidth = m(0.0012); g.strokeStyle = N.lite; g.stroke();
    g.beginPath(); g.ellipse(px(-N.w * 0.16), py(y + N.h * 0.3), m(N.w * 0.12), m(N.h * 0.12), -0.4, 0, Math.PI * 2); g.fillStyle = 'rgba(255,255,255,0.22)'; g.fill();
    g.beginPath(); g.moveTo(px(0), py(y - N.h * 0.5)); g.lineTo(px(0), py(S.mouth.y + 0.004)); g.lineWidth = m(S.mouth.lw); g.strokeStyle = S.mouth.c; g.stroke();
  };
  // open smile: ω upper lip, a dark open mouth under it with the tongue (Momo's resting mouth; s scales the opening)
  const openSmile = (s) => {
    const M = S.mouth, d = M.dip || 0.012, w = M.w; s *= (M.open ?? 0.026) / 0.026;   // M.open: opening depth
    const mp = () => {
      g.beginPath(); g.moveTo(px(-w * 0.3), py(M.y - d * 0.55));
      g.bezierCurveTo(px(-w * 0.28), py(M.y - d - 0.026 * s), px(w * 0.28), py(M.y - d - 0.026 * s), px(w * 0.3), py(M.y - d * 0.55));
      g.quadraticCurveTo(px(0), py(M.y - d * 0.15), px(-w * 0.3), py(M.y - d * 0.55));
    };
    mp(); g.fillStyle = M.inside; g.fill();
    g.save(); mp(); g.clip(); g.beginPath(); g.ellipse(px(0), py(M.y - d - 0.019 * s), m(w * 0.21), m(0.012 * s), 0, 0, Math.PI * 2); g.fillStyle = M.tongue; g.fill(); g.restore();
    mp(); g.lineWidth = m(M.lw * 0.9); g.strokeStyle = M.c; g.stroke();
    g.beginPath(); g.moveTo(px(-w / 2), py(M.y + 0.004));
    g.quadraticCurveTo(px(-w / 4), py(M.y - d), px(0), py(M.y + 0.003));
    g.quadraticCurveTo(px(w / 4), py(M.y - d), px(w / 2), py(M.y + 0.004));
    g.lineWidth = m(M.lw); g.strokeStyle = M.c; g.stroke();
  };
  // 5 nose + ω mouth
  cell(5, () => {
    if (S.mouth.rest === 'open') { nose(); openSmile(1); return; }
    nose(); const M = S.mouth;
    g.beginPath(); g.moveTo(px(-M.w / 2), py(M.y + 0.005));
    g.quadraticCurveTo(px(-M.w / 4), py(M.y - (M.dip || 0.012)), px(0), py(M.y + 0.004));
    g.quadraticCurveTo(px(M.w / 4), py(M.y - (M.dip || 0.012)), px(M.w / 2), py(M.y + 0.005));
    if (M.lite) { g.lineWidth = m(M.lw * 2.1); g.strokeStyle = M.lite; g.stroke(); }
    g.lineWidth = m(M.lw); g.strokeStyle = M.c; g.stroke();
  });
  // 6 nose + open mouth (cheer, hurt, splat)
  cell(6, () => {
    if (S.mouth.rest === 'open') { nose(); openSmile(S.mouth.cheer ?? 1.6); return; }
    nose(); const M = S.mouth;
    g.beginPath(); g.moveTo(px(-M.w * 0.42), py(M.y + 0.003));
    g.quadraticCurveTo(px(0), py(M.y + 0.008), px(M.w * 0.42), py(M.y + 0.003));
    g.bezierCurveTo(px(M.w * 0.38), py(M.y - 0.026), px(-M.w * 0.38), py(M.y - 0.026), px(-M.w * 0.42), py(M.y + 0.003));
    g.fillStyle = '#5a1620'; g.fill(); g.lineWidth = m(M.lw); g.strokeStyle = M.c; g.stroke();
    g.save(); g.clip(); g.beginPath(); g.ellipse(px(0), py(M.y - 0.019), m(M.w * 0.24), m(0.009), 0, 0, Math.PI * 2); g.fillStyle = '#e8737f'; g.fill(); g.restore();
  });
  // 7 blush: soft pink ovals with three hatch strokes
  cell(7, () => both((s) => {
    const B = S.blush, cx = px(s * B.x), cy = py(B.y);
    g.beginPath(); g.ellipse(cx, cy, m(B.rx), m(B.ry), 0, 0, Math.PI * 2); g.fillStyle = B.c; g.fill();
    g.save(); g.clip(); g.lineWidth = m(0.0022); g.strokeStyle = B.hatch;
    for (let k = -1; k <= 1; k++) { g.beginPath(); g.moveTo(cx + m(k * 0.012 - 0.004), cy + m(0.008)); g.lineTo(cx + m(k * 0.012 + 0.004), cy - m(0.008)); g.stroke(); }
    g.restore();
  }));

  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 16; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter;
  const eyeBox = new THREE.Vector4((E.x - X0) / 0.4, (E.y - Y0) / 0.2, E.rx / 0.4, E.ry / 0.2);
  const A = { texture: tex, eyeBox, lidColor: new THREE.Color(S.closed), canvas: cv };
  _atlas.set(hero, A);
  return A;
}
