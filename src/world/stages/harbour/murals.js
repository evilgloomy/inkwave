// Harbour Steps — stage decals for the mural atlas (see src/world/murals.js; region R = 2048 x 1008 px).
// Drawn in code, Latin numerals only (every Chinese character on this stage is a pre-baked sign texture — signage.js).
//   4  tram track: the grooved rail set in the asphalt, down the middle of each half of the tram street (strip row,
//      repeats along the 56 m street)
//   5  tram side: jade lower body, cream window band, route number (13 x 3.2 m)
//   6  tram end: windscreen, destination box, headlamp (2.6 x 3.2 m)
//   7  minibus side: cream body, jade roof band, windows, wheel arches (6.4 x 2.3 m)
//   8  minibus end (2.4 x 2.3 m)
//   9  shopfronts: roller shutters (some half up), pillars, fascia band — strip row along every tong lau ground storey
import { MURAL } from './layout.js';
export { MURAL };

export function drawMurals(g, R) {
  const X0 = R.x, Y0 = R.y;
  const JADE = '#5f8a74', JADE_D = '#3f6152', CREAM = '#ece4d2', GLASS = '#46555c', IRON = '#4f5a5a', DARK = '#2c3236',
    STEEL = '#9aa0a2', RED = '#a5655c', SHUT = '#a9aaa4', SHUT_D = '#8d8f8b';
  const out = [];
  const font = (px) => `800 ${px}px Rubik, "Arial Black", sans-serif`;
  const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); };

  // ---- 4: the track (2048 x 64, a strip: the face is 1.06 m tall → repeats every 32 face heights)
  {
    const y = Y0, h = 64;
    g.fillStyle = 'rgba(120,118,112,0.55)'; g.fillRect(X0, y + 20, 2048, 24);   // the concrete track slab
    g.fillStyle = 'rgba(70,72,74,0.9)'; g.fillRect(X0, y + 28, 2048, 8);        // the rail head's groove
    g.fillStyle = 'rgba(190,192,190,0.9)'; g.fillRect(X0, y + 26, 2048, 2); g.fillRect(X0, y + 36, 2048, 2);
    for (let x = 0; x < 2048; x += 128) { g.fillStyle = 'rgba(80,80,80,0.35)'; g.fillRect(X0 + x, y + 20, 3, 24); }
    out.push({ id: MURAL.track, x: X0, y, w: 2048, h, place: [0, -32, 0, 0], fx: [0.6, 1] });
  }
  // ---- 5: tram side (1248 x 308 px = 13 x 3.2 m, 96 px/m; y up the face from the street at -0.2)
  {
    const x = X0, y = Y0 + 72, w = 1248, h = 308, m = 96;
    const Y = (v) => y + h - v * m;   // face metres → px
    g.fillStyle = JADE; g.fillRect(x, Y(1.4), w, 1.4 * m);
    g.fillStyle = CREAM; g.fillRect(x, Y(3.2), w, 1.8 * m);
    g.fillStyle = JADE_D; g.fillRect(x, Y(1.48), w, 0.08 * m); g.fillRect(x, Y(0.28), w, 0.28 * m);
    // two decks of windows
    for (const [y0, y1] of [[1.62, 2.28], [2.42, 3.0]]) {
      for (let i = 0; i < 9; i++) {
        const wx = x + 0.55 * m + i * 1.34 * m;
        g.fillStyle = GLASS; rr(wx, Y(y1), 1.06 * m, (y1 - y0) * m, 6); g.fill();
        g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(wx + 6, Y(y1) + 6, 0.3 * m, (y1 - y0) * m - 12);
      }
    }
    // doors at the ends of the lower deck, the route number on the jade panel
    for (const dx of [0.2, 12.0]) { g.fillStyle = JADE_D; g.fillRect(x + dx * m, Y(2.28), 0.8 * m, 2.0 * m); g.fillStyle = GLASS; g.fillRect(x + (dx + 0.1) * m, Y(2.18), 0.6 * m, 0.9 * m); }
    g.fillStyle = CREAM; g.font = font(78); g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('88', x + w / 2, Y(0.85));
    g.fillStyle = CREAM; g.fillRect(x + 2.0 * m, Y(0.95), 3.2 * m, 0.16 * m); g.fillRect(x + 7.8 * m, Y(0.95), 3.2 * m, 0.16 * m);
    out.push({ id: MURAL.tramSide, x, y, w, h, m: [13, 3.2], fx: [0.5, 1] });
  }
  // ---- 6: tram end (250 x 308 = 2.6 x 3.2 m)
  {
    const x = X0 + 1264, y = Y0 + 72, w = 250, h = 308, m = 96;
    const Y = (v) => y + h - v * m;
    g.fillStyle = JADE; g.fillRect(x, Y(1.4), w, 1.4 * m);
    g.fillStyle = CREAM; g.fillRect(x, Y(3.2), w, 1.8 * m);
    g.fillStyle = GLASS; rr(x + 0.25 * m, Y(2.3), 2.1 * m, 0.7 * m, 8); g.fill();
    g.fillStyle = DARK; g.fillRect(x + 0.35 * m, Y(3.08), 1.9 * m, 0.42 * m);
    g.fillStyle = '#f0c76a'; g.font = font(30); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('88  ⇄', x + w / 2, Y(2.87));
    g.fillStyle = '#f6eed6'; g.beginPath(); g.arc(x + w / 2, Y(0.75), 0.16 * m, 0, Math.PI * 2); g.fill();
    g.fillStyle = JADE_D; g.fillRect(x, Y(0.28), w, 0.28 * m);
    out.push({ id: MURAL.tramEnd, x, y, w, h, m: [2.6, 3.2], fx: [0.5, 1] });
  }
  // ---- 7: minibus side (614 x 221 = 6.4 x 2.3 m)
  {
    const x = X0, y = Y0 + 392, w = 614, h = 221, m = 96;
    const Y = (v) => y + h - v * m;
    g.fillStyle = CREAM; g.fillRect(x, y, w, h);
    g.fillStyle = JADE; g.fillRect(x, Y(2.3), w, 0.34 * m);
    g.fillStyle = JADE_D; g.fillRect(x, Y(0.95), w, 0.08 * m);
    for (let i = 0; i < 5; i++) { g.fillStyle = GLASS; rr(x + (0.5 + i * 1.12) * m, Y(1.86), 0.95 * m, 0.7 * m, 6); g.fill(); }
    for (const cx of [1.15, 5.25]) {
      g.fillStyle = DARK; g.beginPath(); g.arc(x + cx * m, Y(0), 0.42 * m, Math.PI, 0); g.fill();
      g.fillStyle = '#26292b'; g.beginPath(); g.arc(x + cx * m, Y(0), 0.34 * m, Math.PI, 0); g.fill();
      g.fillStyle = STEEL; g.beginPath(); g.arc(x + cx * m, Y(0), 0.14 * m, Math.PI, 0); g.fill();
    }
    g.fillStyle = JADE_D; g.font = font(40); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('16', x + w / 2, Y(0.55));
    out.push({ id: MURAL.busSide, x, y, w, h, m: [6.4, 2.3], fx: [0.5, 1] });
  }
  // ---- 8: minibus end (230 x 221 = 2.4 x 2.3 m)
  {
    const x = X0 + 630, y = Y0 + 392, w = 230, h = 221, m = 96;
    const Y = (v) => y + h - v * m;
    g.fillStyle = CREAM; g.fillRect(x, y, w, h);
    g.fillStyle = JADE; g.fillRect(x, Y(2.3), w, 0.34 * m);
    g.fillStyle = GLASS; rr(x + 0.2 * m, Y(1.9), 2.0 * m, 0.8 * m, 10); g.fill();
    g.fillStyle = '#f6eed6'; for (const cx of [0.35, 2.05]) { g.beginPath(); g.arc(x + cx * m, Y(0.7), 0.12 * m, 0, Math.PI * 2); g.fill(); }
    g.fillStyle = DARK; g.fillRect(x + 0.7 * m, Y(0.5), 1.0 * m, 0.22 * m);
    out.push({ id: MURAL.busEnd, x, y, w, h, m: [2.4, 2.3], fx: [0.5, 1] });
  }
  // ---- 9: shopfronts (2048 x 256 strip, face height 3.2 m → 80 px/m, repeats every 8 face heights = 25.6 m)
  {
    const x = X0, y = Y0 + 640, w = 2048, h = 256, m = 80;
    const Y = (v) => y + h - v * m;
    let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const bay = 3.2 * m;
    for (let i = 0; i < 8; i++) {
      const bx = x + i * bay;
      g.fillStyle = 'rgba(201,189,169,0.9)'; g.fillRect(bx, y, 0.3 * m, h);                       // pillar
      g.fillStyle = 'rgba(165,101,92,0.55)'; g.fillRect(bx + 0.3 * m, Y(3.2), bay - 0.3 * m, 0.5 * m); // fascia band
      const open = rnd();
      const sx = bx + 0.45 * m, sw = bay - 0.6 * m, top = Y(2.6);
      if (open < 0.35) {
        // shutter half up: a dark shop interior with shelves below it
        const cut = 0.9 + rnd() * 0.6;
        g.fillStyle = 'rgba(52,58,60,0.92)'; g.fillRect(sx, Y(2.6 - cut), sw, (2.6 - cut) * m);
        g.fillStyle = 'rgba(110,138,98,0.5)'; for (let k = 0; k < 3; k++) g.fillRect(sx + 6, Y(0.5 + k * 0.5), sw - 12, 6);
        g.fillStyle = SHUT; g.fillRect(sx, top, sw, cut * m);
        for (let k = 0; k < cut * m; k += 7) { g.fillStyle = SHUT_D; g.fillRect(sx, top + k, sw, 2); }
      } else {
        g.fillStyle = open < 0.7 ? SHUT : '#9fa79e'; g.fillRect(sx, top, sw, 2.6 * m);
        for (let k = 0; k < 2.6 * m; k += 7) { g.fillStyle = SHUT_D; g.fillRect(sx, top + k, sw, 2); }
        g.fillStyle = IRON; g.fillRect(sx + sw / 2 - 10, Y(0.12), 20, 8);   // padlock hasp
      }
    }
    out.push({ id: MURAL.shops, x, y, w, h, place: [0, -8, 0, 0], fx: [0.7, 1] });
  }
  void RED;
  return out;
}
