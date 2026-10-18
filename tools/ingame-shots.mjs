// In-engine stage screenshots + a bot sanity run, for stage work (new maps, stage skins).
// Boots a real offline Turf War (bots on both teams, the local player on autopilot), then:
//   1 overview   clean arena from a high 3/4 camera (the layout's `art` camera when it has one)
//   2 player     the local player's own camera after the bots have played a while (player-eye)
//   3 inked      the overview camera again, mid-match with the ink on the floor
// and prints how far every bot walked, turf per actor and console errors — a map that loads with bots that stand
// still fails here (exit 1).
// usage: node tools/ingame-shots.mjs <stage> [--skin base|shiba] [--time day|dusk] [--secs 45] [--out dir]
//                                            [--base http://localhost:8490] [--w 1600 --h 900] [--tag name]
import puppeteer from 'puppeteer-core';
import { chromePath, gpuArgs } from './chrome.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const stage = args[0] || 'tidewater';
const skin = opt('skin', 'base'), time = opt('time', 'day'), secs = +opt('secs', 45);
const OUT = opt('out', 'shots/ingame'), BASE = opt('base', 'http://localhost:8490');
const W = +opt('w', 1600), H = +opt('h', 900);
// quality tier for the run. A box without a GPU (Mesa llvmpipe) renders nothing but the clear colour with MSAA on, so
// the default here is 'low' (no MSAA) with shadows + bloom switched back on; pass --quality high on a real GPU.
const quality = opt('quality', 'low');
const tag = opt('tag', `${stage}-${skin}-${time}`);
// extra clean close-ups: --detail '[{"name":"poster","from":[x,y,z],"look":[x,y,z],"fov":50}, …]'
const detail = JSON.parse(opt('detail', '[]'));
mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs([`--window-size=${W},${H}`]), defaultViewport: { width: W, height: H, deviceScaleFactor: 1 }, protocolTimeout: 900000 });
const kill = () => { try { browser.process()?.kill('SIGKILL'); } catch { /* gone */ } };
process.on('exit', kill);
setTimeout(() => { console.log('ingame-shots WATCHDOG'); kill(); process.exit(2); }, 1500000).unref();
const page = await browser.newPage();
const logs = [];
page.on('console', (m) => { const t = m.type(); if (t === 'error' || t === 'warn' || t === 'warning') logs.push(`[${t}] ${m.text()}`); });
page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
await page.evaluateOnNewDocument((Q) => {
  try { localStorage.setItem('inkwave.settings', JSON.stringify({ quality: Q, qualityChosen: true, shadows: true, shadowsChosen: true, bloom: true, matchLength: 180 })); } catch { /* */ }
}, quality);
const url = `${BASE}/?map=${stage}&skin=${skin}&time=${time}&autostart=180&autopilot&devstage`;
await page.goto(url, { waitUntil: 'load', timeout: 300000 });
await page.waitForFunction('window.__inkwave && __inkwave.match && __inkwave.match.state==="playing" && __inkwave.match.local', { timeout: 600000, polling: 250 });

const res = await page.evaluate(async (P) => {
  const g = window.__inkwave, G = window.__G;
  const V = g.rig.camera.position.constructor;
  g.debug.freeze();
  // no screen FX in the captures (super-jump whiteout, swim streaks, lens ink: they follow the local player)
  if (g.screenfx) { g.screenfx.update = () => { if (g.screenfx.pass) g.screenfx.pass.enabled = false; }; if (g.screenfx.pass) g.screenfx.pass.enabled = false; }
  for (const id of ['ui-root']) { const el = document.getElementById(id); if (el) el.style.visibility = 'hidden'; }
  const grab = () => G.renderer.domElement.toDataURL('image/png');
  const L = G.level, B = L.bounds;
  const art = (g.mapLayout || {}).art || null;
  const layout = (await import('/src/world/maps.js')).MAP_LAYOUTS[g.layoutId];
  const a = layout.art || { from: [B.maxX + 8, 30, B.minZ - 14], look: [0, 0, 0], fov: 58 };
  const prevMode = g.rig.mode;
  const over = () => { const p = new V(...a.from), l = new V(...a.look); g.rig.trauma = 0; g.rig.cinematic(p, p, l, l, 1e6); };
  const out = {};
  // 1 overview (clean)
  over(); G.paint.clear(); g.debug.step(1500); G.projectiles.clear(); G.fx.clear?.(); G.paint.clear(); g.debug.step(34); out.overview = grab();
  out.detail = [];
  const fov0 = G.settings.fov;
  for (const d of P.detail) {
    const p = new V(...d.from), l = new V(...d.look);
    if (d.fov) G.settings.fov = d.fov;
    g.rig.cinematic(p, p, l, l, 1e6); g.debug.step(300); G.paint.clear(); G.projectiles.clear(); g.debug.step(34);
    out.detail.push([d.name, grab()]);
  }
  G.settings.fov = fov0;
  
  // bots play: step the sim in chunks, sampling positions
  g.rig.mode = prevMode;
  const start = G.actors.map((x) => [x.pos.x, x.pos.z]);
  const walked = G.actors.map(() => 0); let last = start.map((p) => p.slice());
  const t0 = performance.now();
  for (let t = 0; t < P.secs; t += 1) {
    g._skipRender = true; for (let i = 0; i < 60; i++) g._frame(1 / 60); g._skipRender = false;
    G.actors.forEach((x, i) => { walked[i] += Math.hypot(x.pos.x - last[i][0], x.pos.z - last[i][1]); last[i] = [x.pos.x, x.pos.z]; });
  }
  const simMs = performance.now() - t0;
  g.rig.mode = prevMode; g.debug.step(200); out.player = grab();
  over(); g.debug.step(300); out.inked = grab();
  const cov = G.paint.coverage?.() || [];
  out.stats = {
    stage: g.layoutId, theme: g.theme, skin: new URLSearchParams(location.search).get('skin'), matchTime: +g.match.time.toFixed(1), simMs: Math.round(simMs),
    coverage: cov.map((c) => +(+c).toFixed(3)), navNodes: G.nav?.nodes?.length,
    actors: G.actors.map((x, i) => ({ team: x.team, bot: !!x.bot, walked: +walked[i].toFixed(1), turf: Math.round(x.stats.turf), alive: x.alive, y: +x.pos.y.toFixed(2) })),
  };
  return out;
}, { secs, detail });

for (const k of ['overview', 'player', 'inked']) writeFileSync(join(OUT, `${tag}-${k}.png`), Buffer.from(res[k].split(',')[1], 'base64'));
for (const [n, d] of res.detail) writeFileSync(join(OUT, `${tag}-${n}.png`), Buffer.from(d.split(',')[1], 'base64'));
const st = res.stats;
const moving = st.actors.filter((a) => a.walked > 15).length;
console.log(JSON.stringify(st));
const errs = logs.filter((l) => !/favicon|preload|GPU stall|ReadPixels|WebGL-|Failed to fetch|404|lightmap/i.test(l));
if (errs.length) console.log('console:\n  ' + errs.slice(0, 25).join('\n  '));
console.log(`${tag}: ${moving}/${st.actors.length} actors moved > 15 m in ${secs} s; shots in ${OUT}/${tag}-{overview,player,inked}.png`);
await browser.close();
process.exit(moving >= st.actors.length - 1 && !errs.some((l) => /pageerror|\[error\]/.test(l)) ? 0 : 1);
