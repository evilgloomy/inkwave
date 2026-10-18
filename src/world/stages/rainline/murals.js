// Rainline Junction — stage decals for the mural atlas (see src/world/murals.js; region R = 2048 x 1008 px).
// Painted floor markings only (under the ink). The neon + holograms are signage.js boards (emissive), not murals.
//   4  helipad: the H in its circle + edge lights' paint ring, on the helipad top (9 x 10 m)
//   5  Rain Plaza: drain grates, puddle sheen and the painted channel lines on the sunk plaza (20 x 22 m)
//   6  undercity street: lane lines + kerb hatching (strip row repeating along the 54 m street, face 6 m deep)
import { MURAL } from './layout.js';
export { MURAL };

export function drawMurals(g, R) {
  const X0 = R.x, Y0 = R.y;
  const out = [];
  const font = (px) => `800 ${px}px Rubik, "Arial Black", sans-serif`;
  // ---- 4: helipad (512 x 568 px = 9 x 10 m, ~57 px/m)
  {
    const x = X0, y = Y0, w = 512, h = 568, cx = x + w / 2, cy = y + h / 2;
    g.strokeStyle = 'rgba(214,206,190,0.8)'; g.lineWidth = 16;
    g.beginPath(); g.arc(cx, cy, 200, 0, Math.PI * 2); g.stroke();
    g.fillStyle = 'rgba(214,206,190,0.8)';
    g.fillRect(cx - 110, cy - 130, 44, 260); g.fillRect(cx + 66, cy - 130, 44, 260); g.fillRect(cx - 66, cy - 22, 132, 44);
    g.strokeStyle = 'rgba(200,170,90,0.6)'; g.lineWidth = 10; g.setLineDash([30, 22]); g.strokeRect(x + 24, y + 24, w - 48, h - 48); g.setLineDash([]);
    out.push({ id: MURAL.helipad, x, y, w, h, m: [9, 10], fx: [0.6, 1] });
  }
  // ---- 5: Rain Plaza (720 x 792 = 20 x 22 m, 36 px/m)
  {
    const x = X0 + 528, y = Y0, w = 720, h = 792;
    let seed = 5; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    // puddles: soft lighter blue-grey pools (the wet sheen)
    for (let i = 0; i < 16; i++) {
      const px = x + 40 + rnd() * (w - 80), py = y + 40 + rnd() * (h - 80), r = 30 + rnd() * 70;
      const gr = g.createRadialGradient(px, py, 0, px, py, r); gr.addColorStop(0, 'rgba(120,140,160,0.45)'); gr.addColorStop(1, 'rgba(120,140,160,0)');
      g.fillStyle = gr; g.beginPath(); g.ellipse(px, py, r, r * (0.5 + rnd() * 0.4), rnd() * 3, 0, Math.PI * 2); g.fill();
    }
    // channel lines + drain grates down the middle
    g.fillStyle = 'rgba(48,54,62,0.7)'; g.fillRect(x + w / 2 - 6, y, 12, h);
    for (let k = 0; k < 6; k++) {
      const gy = y + 60 + k * 130;
      g.fillStyle = 'rgba(40,44,50,0.85)'; g.fillRect(x + w / 2 - 30, gy, 60, 40);
      g.fillStyle = 'rgba(110,116,124,0.8)'; for (let j = 0; j < 6; j++) g.fillRect(x + w / 2 - 26, gy + 4 + j * 6, 52, 2);
    }
    out.push({ id: MURAL.plaza, x, y, w, h, m: [20, 22], fx: [0.7, 1] });
  }
  // ---- 6: undercity street (2048 x 228 strip; the face is 6 m deep → repeats every 9 face depths = 54 m)
  {
    const x = X0, y = Y0 + 800, w = 2048, h = 200;
    g.fillStyle = 'rgba(214,200,150,0.6)';
    for (let k = 0; k < w; k += 120) g.fillRect(x + k, y + h - 34, 64, 8);       // dashed lane line near the centre line
    g.fillStyle = 'rgba(190,190,190,0.45)'; g.fillRect(x, y + 10, w, 6);        // kerb line
    g.font = font(40); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = 'rgba(214,200,150,0.55)';
    for (let k = 300; k < w; k += 1000) g.fillText('SLOW', x + k, y + 100);
    out.push({ id: MURAL.street, x, y, w, h, place: [0, -9, 0, 0], fx: [0.6, 1] });
  }
  return out;
}
