// Shiba expansion arsenal sounds (kits/expansion.js plays them). Same format as audio.js's def() calls: build(v, pitch)
// for one-shots, loop(v, pitch) → { pitch(q, now) } for loops. All synthesized here (no samples, nothing licensed).
//   hose_valve    1-shot brass valve squeak + the hose stiffening as the jet comes on
//   hose_jet      loop   pressurised water hiss + gurgle; pitch 0.5 (ramping) … 1 (full pressure)
//   disc_throw    1-shot spring twang + a whirring frisbee whoosh
//   disc_bounce   1-shot plastic rim clack off a wall
//   pointer_pew   1-shot one pellet: a short bright "pew" (played three times per burst, pitch stepping up)
//   fetch_thoomp  1-shot the ball launcher's air thump + a rubber-ball squeak
//   fetch_boing   1-shot rubber ball bouncing
//   fetch_tick    1-shot fuse tick before the splash
//   mallet_swing  1-shot a whoosh + a squeaky-toy honk on the bonk
//   mallet_squeak loop   the wind-up: the toy's squeaker stretching, pitch rises with the charge
//   mallet_ready  1-shot fully wound: a double squeak
//   mallet_slam   1-shot a big soft thud + the squeaker + a ground splash
//   wand_blow     1-shot a breathy puff + a few soapy plips
//   wand_pop      1-shot one bubble popping (soft click + droplets)
import { SFX } from '../../audio/audio.js';
import { pts, sweep } from '../../audio/music.js';

const def = (name, o) => { SFX[name] = o; };

def('hose_valve', {
  gain: 0.32, max: 2, jitter: 0.04, reverb: 0.08,
  build(v, p) {
    v.tone({ type: 'sawtooth', f: 900 * p, f1: 1350 * p, sw: 0.12, a: 0.005, d: 0.14, peak: 0.16 });
    v.tone({ type: 'triangle', f: 1800 * p, f1: 2500 * p, sw: 0.1, a: 0.004, d: 0.1, peak: 0.08 });
    v.nz({ t: 0.06, f: 2400, q: 0.8, a: 0.03, d: 0.18, peak: 0.35 });
    v.tone({ t: 0.05, f: 70 * p, f1: 52 * p, a: 0.004, d: 0.12, peak: 0.4 });
  },
});

def('hose_jet', {
  gain: 0.34, max: 3, jitter: 0, reverb: 0.05, oneShot: 0.8,
  loop(v, p) {
    const T = v.t;
    const hiss = v.gain(0.42, v.out), hbp = v.filter('bandpass', 2600 * p, 0.7, hiss);
    v.noise('white', T, null, hbp);
    const rum = v.gain(0.3, v.out), rlp = v.filter('lowpass', 380 * p, 1.4, rum);
    v.noise('pink', T, null, rlp);
    const gur = v.gain(0.0, v.out), glp = v.filter('bandpass', 520, 3, gur);
    v.noise('pink', T, null, glp);
    const lf = v.lfo(7.5, 0.25, gur.gain, T, null, 'triangle');
    return {
      pitch(q, now) {
        const k = 0.05;
        hbp.frequency.setTargetAtTime(1500 + 1600 * q, now, k); rlp.frequency.setTargetAtTime(220 + 260 * q, now, k);
        hiss.gain.setTargetAtTime(0.25 + 0.25 * q, now, k); lf.osc.frequency.setTargetAtTime(5 + 6 * q, now, k);
      },
    };
  },
});

def('disc_throw', {
  gain: 0.46, max: 4, jitter: 0.05, reverb: 0.1,
  build(v, p) {
    const T = v.t;
    const tw = v.gain(0, v.out); pts(tw.gain, T, [[0, 0], [0.004, 0.5], [0.12, 0]]);
    const o = v.osc('triangle', 260 * p, T, T + 0.14, tw); sweep(o.frequency, T, 300 * p, 180 * p, 0.12);
    const wh = v.gain(0, v.out), bp = v.filter('bandpass', 900 * p, 2.2, wh);
    pts(wh.gain, T, [[0, 0], [0.04, 0.5], [0.3, 0]]);
    v.noise('white', T, T + 0.32, bp); sweep(bp.frequency, T, 700 * p, 1700 * p, 0.28);
    v.lfo(32, 0.35, wh.gain, T, T + 0.3, 'sine');
  },
});

def('disc_bounce', {
  gain: 0.4, max: 4, jitter: 0.06, reverb: 0.12,
  build(v, p) {
    v.tone({ type: 'square', f: 640 * p, f1: 420 * p, sw: 0.03, a: 0.0006, d: 0.05, peak: 0.18 });
    v.nz({ f: 3000 * p, q: 3, a: 0.0004, d: 0.02, peak: 0.45 });
    v.tone({ f: 1250 * p, a: 0.0008, d: 0.08, peak: 0.12 });
  },
});

def('pointer_pew', {
  gain: 0.36, max: 6, jitter: 0.03, reverb: 0.06, minGap: 0.03,
  build(v, p) {
    v.tone({ type: 'square', f: 1500 * p, f1: 520 * p, sw: 0.06, a: 0.0008, d: 0.07, peak: 0.16 });
    v.tone({ f: 2900 * p, f1: 1100 * p, sw: 0.05, a: 0.0006, d: 0.05, peak: 0.1 });
    v.nz({ f: 4200, q: 1.2, a: 0.0005, d: 0.02, peak: 0.25 });
    v.tone({ f: 140 * p, f1: 80 * p, a: 0.001, d: 0.05, peak: 0.3 });
  },
});

def('fetch_thoomp', {
  gain: 0.55, max: 3, jitter: 0.04, reverb: 0.12,
  build(v, p) {
    v.tone({ f: 120 * p, f1: 48 * p, sw: 0.12, a: 0.002, d: 0.16, peak: 0.8 });
    v.nz({ ft: 'lowpass', f: 900, a: 0.002, d: 0.12, peak: 0.5 });
    v.tone({ t: 0.03, type: 'triangle', f: 700 * p, f1: 1150 * p, sw: 0.08, a: 0.006, d: 0.1, peak: 0.12 });
  },
});

def('fetch_boing', {
  gain: 0.4, max: 4, jitter: 0.08, reverb: 0.12,
  build(v, p) {
    v.tone({ type: 'triangle', f: 210 * p, f1: 420 * p, sw: 0.12, a: 0.001, d: 0.18, peak: 0.4 });
    v.tone({ f: 90 * p, f1: 60 * p, a: 0.001, d: 0.06, peak: 0.45 });
  },
});

def('fetch_tick', {
  gain: 0.25, max: 6, jitter: 0, reverb: 0.05, minGap: 0.04,
  build(v, p) { v.tone({ f: 1900 * p, a: 0.0005, d: 0.03, peak: 0.3 }); v.nz({ f: 5000, q: 4, a: 0.0003, d: 0.01, peak: 0.2 }); },
});

def('mallet_swing', {
  gain: 0.5, max: 3, jitter: 0.05, reverb: 0.1,
  build(v, p) {
    const T = v.t;
    const wh = v.gain(0, v.out), bp = v.filter('bandpass', 600, 1.6, wh);
    pts(wh.gain, T, [[0, 0], [0.08, 0.45], [0.2, 0]]);
    v.noise('pink', T, T + 0.22, bp); sweep(bp.frequency, T, 400, 1500, 0.18);
    // the squeaker: a reedy honk that bends up then down
    const hk = v.gain(0, v.out), lp = v.filter('lowpass', 2600, 2, hk);
    pts(hk.gain, T + 0.14, [[0, 0], [0.01, 0.32], [0.12, 0.2], [0.2, 0]]);
    const o = v.osc('sawtooth', 620 * p, T + 0.14, T + 0.36, lp);
    sweep(o.frequency, T + 0.14, 620 * p, 900 * p, 0.06); sweep(o.frequency, T + 0.2, 900 * p, 700 * p, 0.14);
    v.tone({ t: 0.14, f: 95 * p, f1: 60 * p, a: 0.002, d: 0.1, peak: 0.5 });
  },
});

def('mallet_squeak', {
  gain: 0.22, max: 2, jitter: 0, reverb: 0.06, oneShot: 0.6,
  loop(v, p) {
    const T = v.t;
    const g = v.gain(0.3, v.out), lp = v.filter('lowpass', 2400, 3, g);
    const o = v.osc('sawtooth', 500 * p, T, null, lp);
    const vib = v.lfo(11, 14, o.frequency, T, null, 'sine');
    return { pitch(q, now) { o.frequency.setTargetAtTime(420 + 520 * q, now, 0.04); vib.osc.frequency.setTargetAtTime(9 + 8 * q, now, 0.05); g.gain.setTargetAtTime(0.18 + 0.2 * q, now, 0.05); } };
  },
});

def('mallet_ready', {
  gain: 0.3, max: 2, jitter: 0, reverb: 0.12,
  build(v, p) {
    for (const [t, f] of [[0, 980], [0.09, 1240]]) v.tone({ t, type: 'sawtooth', f: f * p, f1: f * 1.15 * p, sw: 0.05, a: 0.003, d: 0.07, peak: 0.16 });
  },
});

def('mallet_slam', {
  gain: 0.7, max: 2, jitter: 0.03, reverb: 0.2,
  build(v, p) {
    v.tone({ f: 85 * p, f1: 36 * p, sw: 0.3, a: 0.002, d: 0.38, peak: 0.95 });
    v.nz({ ft: 'lowpass', f: 700, a: 0.002, d: 0.28, peak: 0.7 });
    v.nz({ t: 0.02, f: 1400, q: 0.7, a: 0.01, d: 0.35, peak: 0.35 });   // the splash
    const T = v.t, hk = v.gain(0, v.out), lp = v.filter('lowpass', 2200, 2, hk);
    pts(hk.gain, T, [[0, 0], [0.01, 0.3], [0.2, 0.18], [0.32, 0]]);
    const o = v.osc('sawtooth', 700 * p, T, T + 0.34, lp); sweep(o.frequency, T, 700 * p, 1050 * p, 0.08); sweep(o.frequency, T + 0.1, 1050 * p, 600 * p, 0.22);
  },
});

def('wand_blow', {
  gain: 0.3, max: 4, jitter: 0.08, reverb: 0.1,
  build(v, p) {
    v.nz({ f: 1100 * p, q: 0.8, a: 0.02, d: 0.16, peak: 0.4 });
    for (let k = 0; k < 3; k++) v.bub(v.t + 0.04 + k * 0.045 + Math.random() * 0.02, (900 + Math.random() * 600) * p, 0.14, 0.03, 1.8);
  },
});

def('wand_pop', {
  gain: 0.38, max: 6, jitter: 0.1, reverb: 0.1, minGap: 0.025,
  build(v, p) {
    v.nz({ f: 2600 * p, q: 1.6, a: 0.0004, d: 0.018, peak: 0.6 });
    v.bub(v.t + 0.004, 1300 * p, 0.25, 0.035, 2.0);
    v.nz({ t: 0.02, ft: 'highpass', f: 3500, a: 0.004, d: 0.1, peak: 0.15 });
  },
});
