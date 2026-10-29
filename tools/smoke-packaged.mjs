// usage: tools/smoke-packaged.sh (needs xvfb-run, node >= 20 with --experimental-websocket; builds in dist/desktop/linux-unpacked)
// Packaged Linux build smoke (SHIBA SPLASH expansion p2): boot, REWARDS tabs, store, F2P engine, 6 new weapons in matches.
import fs from 'fs';
const port = process.argv[2] || 9333, OUT = (process.env.OUT || '/tmp/inkwave-smoke') + '/';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let pages = [];
for (let i = 0; i < 90; i++) { try { pages = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).filter((p) => p.type === 'page'); if (pages.length) break; } catch (e) {} await sleep(1000); }
if (!pages.length) { console.log('NO PAGE'); process.exit(1); }
const ws = new WebSocket(pages[0].webSocketDebuggerUrl); let id = 0; const pend = {}; const errs = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend[d.id]) { pend[d.id](d); delete pend[d.id]; }
  if (d.method === 'Runtime.exceptionThrown') errs.push('EXC ' + (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text));
  if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') errs.push('ERR ' + d.params.args.map((a) => a.value || a.description).join(' '));
  if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') errs.push('LOG ' + d.params.entry.text + ' ' + (d.params.entry.url || '')); };
await new Promise((r) => (ws.onopen = r));
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => { const r = await Promise.race([send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }), sleep(30000).then(() => null)]);
  if (r && r.result && r.result.exceptionDetails) errs.push('EVAL ' + (r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text));
  return r && r.result && r.result.result ? r.result.result.value : undefined; };
const shot = async (n) => { const s = await send('Page.captureScreenshot', { format: 'png' }); if (s.result) fs.writeFileSync(OUT + n, Buffer.from(s.result.data, 'base64')); };
const log = (...a) => console.log(...a);
await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
await send('Page.navigate', { url: 'app://inkwave/index.html?quality=low&autopilot' }); await sleep(3000); errs.length = 0;
log('url', 'app://inkwave/index.html?quality=low&autopilot', '| version', await ev("navigator.userAgent.match(/Electron\\/[\\d.]+/)?.[0]"));
let ok = false;
for (let i = 0; i < 150; i++) { if (await ev("!!(window.__inkwave && __inkwave.menus && __inkwave.menus.current)")) { ok = true; break; } await sleep(1000); }
log('boot', ok, await ev("__inkwave.menus.current"), 'bootMs', await ev("__inkwave.bootMs"));
await ev("localStorage.setItem('inkwave.news','mp-expansion-1');1");
log('f2p', await ev("(async()=>{const P=(await import('./src/game/progress.js')).Progress;const F=await import('./src/game/f2p.js');const A=await import('./src/game/achievements.js');const r=F.storeRotation();return JSON.stringify({treats:P.treats,season:F.SEASON.name,tiers:F.PASS.free.length+'/'+F.PASS.prem.length,daily:F.challenges().daily.map(c=>c.id),store:r.daily.map(d=>d.kind+':'+d.id+'@'+d.price),featured:r.featured.map(d=>d.id+'@'+d.price),achievements:A.ACHIEVEMENTS.length})})()"));
// store purchase + clock guard, on a throwaway wallet
log('store-buy', await ev("(async()=>{const P=(await import('./src/game/progress.js')).Progress;const F=await import('./src/game/f2p.js');P.addTreats(1000,'smoke');const s=F.storeRotation().daily[0];const a=F.buy(s);const b=F.buy(s);return JSON.stringify({first:a,again:b,treats:P.treats,owned:P.owns(s.kind,s.id)})})()"));
log('clock-guard', await ev("(async()=>{const P=(await import('./src/game/progress.js')).Progress;const F=await import('./src/game/f2p.js');const now=Date.now();P.setNow(now-3*864e5);const w=F.loginStatus().why;P.setNow(now);P._now=undefined;return 'rewound->'+w+' | restored->'+(F.loginStatus().why||'ok')})()"));
for (const t of ['daily', 'challenges', 'pass', 'store', 'collection', 'badges']) {
  await ev(`__inkwave.menus._rewardsTab='${t}';__inkwave.menus.show('main');__inkwave.menus._go('rewards');1`); await sleep(2500);
  log('tab', t, await ev("__inkwave.menus.current+' body='+(document.querySelector('.iw-rw__body')?.children.length||0)+' active='+(document.querySelector('.iw-rw__tabs .is-active, .iw-rw__tabs [aria-selected=\"true\"]')?.textContent||'').trim()"));
  await shot(`linux_rewards_${t}.png`);
}
await ev("__inkwave.menus.show('main');1"); await sleep(1500); await shot('linux_main.png');
const W = ['pointer', 'hose', 'disc', 'fetch', 'mallet', 'wand'];
const res = {};
for (const w of W) {
  await ev(`__inkwave.profile.level=20;__inkwave.profile.weapon='${w}';__inkwave.menus.show('main');__inkwave.api.startMatch({mode:'turf'});1`);
  let playing = false; await sleep(2500); await ev("__inkwave.debug.freeze();1");
  for (let i = 0; i < 40 && !playing; i++) { await ev("__inkwave.debug.step(1000);1"); playing = !!(await ev("__inkwave.match && __inkwave.match.state==='playing'")); }
  await ev("__inkwave.debug.step(12000);1");
  const r = await ev("JSON.stringify({state:__inkwave.match.state,local:__inkwave.match.local&&(__inkwave.match.local.weapon?.id||__inkwave.match.local.weaponId||__inkwave.match.local.loadout?.weapon),turf:Math.round(__inkwave.match.local?.stats.turf||0),bots:__inkwave.match.actors.map(a=>a.weapon?.id||'?').join(',')})");
  res[w] = { playing, r }; log('weapon', w, playing, r);
  if (w === 'mallet') await shot('linux_match_mallet.png');
  await ev("__inkwave.debug.endMatch(0.4);__inkwave.debug.step(1500);__inkwave.debug.unfreeze();1"); await sleep(2500);
}
log('after-matches', await ev("(async()=>{const P=(await import('./src/game/progress.js')).Progress;return JSON.stringify({state:__inkwave.match&&__inkwave.match.state,treats:P.treats,matchesToday:P.day().matches,achDone:Object.values(P.data.achievements||{}).filter(a=>a.done).length})})()"));
await shot('linux_results.png');
const IGN = /portrait read/;   // pre-existing (INKWAVE 1.0): showcase GPU read-back is unsupported under swiftshader
const real = errs.filter((e) => !IGN.test(e));
log('console errors (ignoring known swiftshader portrait read-back):', JSON.stringify(real.slice(0, 15)), '| ignored:', errs.length - real.length);
const allW = W.every((w) => res[w].playing && res[w].r && res[w].r.includes(`"local":"${w}"`));
log(ok && allW && !real.length ? 'LINUX SMOKE OK' : `LINUX SMOKE FAIL (boot=${ok} weapons=${allW} errors=${real.length})`);
process.exit(0);
