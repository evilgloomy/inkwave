// Simulated-gamepad test: drives the real game in headless Chrome with fake standard-mapping pads and checks that the
// menus, the controller screen, glyph families, the on-screen keyboard, in-match bindings, rumble and hot-plug all
// work without a mouse or keyboard. Needs the dev server (npm run serve).
//   node tools/pad-test.mjs [port]          → prints one line per check, exits 1 on any failure
import puppeteer from 'puppeteer-core';
import { chromePath, gpuArgs } from './chrome.mjs';

const PORT = process.argv[2] || '8490';
const SHOTS = process.env.SHOTS || '';   // a directory: screenshots of the key screens (e.g. SHOTS=shots/pad)
const shot = async (page, name) => { if (!SHOTS) return; const { mkdirSync } = await import('node:fs'); mkdirSync(SHOTS, { recursive: true }); await page.screenshot({ path: `${SHOTS}/${name}.png` }); };
const BASE = `http://localhost:${PORT}/`;
const XBOX = 'Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 0b13)';
const DS = 'DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)';
const GEN = 'USB Gamepad (STANDARD GAMEPAD Vendor: 0079 Product: 0011)';

// Installed before any game script: a fake navigator.getGamepads() plus window.__pad to drive it. tap() holds a
// button until the game has polled it twice (the game loop can run at 1-2 fps under software GL), then releases.
const FAKE = `(() => {
  const pads = [];
  const mk = (id, index) => ({ id, index, connected: true, mapping: 'standard', timestamp: 0, axes: [0, 0, 0, 0],
    buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })),
    vibrationActuator: { type: 'dual-rumble', playEffect: (t, p) => { (window.__rumbleLog ||= []).push({ t, ...p }); return Promise.resolve('complete'); } } });
  Object.defineProperty(Navigator.prototype, 'getGamepads', { configurable: true, value: () => { const a = [null, null, null, null]; for (const p of pads) a[p.index] = p; return a; } });
  const fire = (type, gp) => { const e = new Event(type); Object.defineProperty(e, 'gamepad', { value: gp }); window.dispatchEvent(e); };
  const frames = (n) => new Promise((res) => { const G = () => window.__G; const t0 = G() ? G().time : 0; let seen = 0, last = t0;
    const tick = () => { const t = G() ? G().time : 0; if (t !== last) { last = t; seen++; } if (seen >= n) res(); else setTimeout(tick, 16); }; tick(); });
  const get = (i) => pads.find((p) => p.index === i);
  window.__pad = {
    frames,
    connect(id, index = 0) { const p = mk(id, index); pads.push(p); fire('gamepadconnected', p); return true; },
    disconnect(index = 0) { const k = pads.findIndex((p) => p.index === index); if (k < 0) return false; const [p] = pads.splice(k, 1); p.connected = false; fire('gamepaddisconnected', p); return true; },
    set(b, on, index = 0) { const p = get(index); p.buttons[b] = { pressed: !!on, touched: !!on, value: on ? 1 : 0 }; p.timestamp++; },
    axis(a, v, index = 0) { const p = get(index); p.axes[a] = v; p.timestamp++; },
    async tap(b, index = 0) { this.set(b, true, index); await frames(2); this.set(b, false, index); await frames(2); },
  };
})();`;

const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${info ? '  — ' + info : ''}`); };

const browser = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs(['--window-size=1280,720']), defaultViewport: { width: 1280, height: 720 } });
const kill = () => { try { browser.process()?.kill('SIGKILL'); } catch { /* gone */ } };
process.on('exit', kill);
setTimeout(() => { console.log('pad-test WATCHDOG'); kill(); process.exit(2); }, 15 * 60 * 1000).unref();
const errors = [];

async function open(q) {
  const page = await browser.newPage();
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/404|Failed to fetch|preload/.test(m.text())) errors.push(m.text()); });
  await page.evaluateOnNewDocument(FAKE);
  await page.evaluateOnNewDocument(() => { try { localStorage.removeItem('inkwave.padBindings'); } catch { /* */ } });
  await page.goto(BASE + q, { waitUntil: 'load', timeout: 180000 });
  return page;
}
const ev = (page, fn, ...a) => page.evaluate(fn, ...a);
const focusId = (page) => ev(page, () => window.__G.menus._focus?.dataset?.id || null);
const tap = (page, b, i = 0) => ev(page, (b, i) => window.__pad.tap(b, i), b, i);
// D-pad: 12 up 13 down 14 left 15 right. Walk toward a focus id, trying each direction in turn.
async function navTo(page, id, dirs = [13, 12, 15, 14], max = 10) {
  if (await focusId(page) === id) return true;
  for (const d of dirs) {
    let prev = null;
    for (let k = 0; k < max; k++) {
      await tap(page, d);
      const f = await focusId(page);
      if (f === id) return true;
      if (f === prev) break;
      prev = f;
    }
  }
  return (await focusId(page)) === id;
}

try {
  // ------------------------------------------------------------------ menus
  const page = await open('?skipTitle&news=0');
  await page.waitForFunction(() => window.__G?.menus?.current === 'main' && window.__G.menus._focus, { timeout: 240000, polling: 200 });
  await ev(page, (id) => window.__pad.connect(id, 0), XBOX);
  check('toast on connect', await ev(page, () => /Controller connected/.test(document.querySelector('.iw-toasts')?.textContent || '')));
  await tap(page, 13);
  check('pad marks the menus as pad-driven (is-pad prompts)', await ev(page, () => window.__G.menus.el.classList.contains('is-pad')));
  check('Xbox family detected', await ev(page, () => window.__G.input._family === 'xbox'));
  const f0 = await focusId(page); await tap(page, 13); const f1 = await focusId(page);
  check('D-pad down moves focus', f0 && f1 && f0 !== f1, `${f0} → ${f1}`);
  await ev(page, () => window.__pad.axis(1, -1)); await ev(page, () => window.__pad.frames(3)); await ev(page, () => window.__pad.axis(1, 0)); await ev(page, () => window.__pad.frames(2));
  check('left stick moves focus too', (await focusId(page)) !== f1, `${f1} → ${await focusId(page)}`);
  check('reach SETTINGS by D-pad', await navTo(page, 'settings'));
  await tap(page, 0);
  check('A opens settings', await ev(page, () => window.__G.menus.current === 'settings'));
  const t0 = await ev(page, () => window.__G.menus._settingsTab || 0); await tap(page, 5); const t1 = await ev(page, () => window.__G.menus._settingsTab);
  check('RB switches settings tab', t1 === t0 + 1, `${t0} → ${t1}`);
  await tap(page, 4);
  check('LB switches back', (await ev(page, () => window.__G.menus._settingsTab)) === t0);
  check('reach Controller link', await navTo(page, 'set-_controller', [13, 12]));
  await tap(page, 0);
  check('A opens the controller screen', await ev(page, () => window.__G.menus.current === 'controller'));
  await shot(page, 'controller-xbox');
  check('connected pad listed', await ev(page, () => /Xbox Wireless Controller/.test(document.querySelector('.iw-padscr__status')?.textContent || '')));
  // remap Shoot to RB: Sub must take RT (swap), saved to localStorage
  check('focus starts on the first binding', (await focusId(page)) === 'pad-bind-fire');
  await tap(page, 0);
  check('A arms capture', await ev(page, () => !!document.querySelector('.iw-row.is-capture')));
  await ev(page, () => window.__pad.frames(1));
  await tap(page, 5);
  const saved = await ev(page, () => JSON.parse(localStorage.getItem('inkwave.padBindings') || 'null'));
  check('remap Shoot → RB saved', saved && saved.fire[0] === 5 && saved.sub[0] === 7, JSON.stringify(saved));
  check('capture ended', await ev(page, () => !document.querySelector('.iw-row.is-capture') && !window.__G.menus.padCapture));
  check('binding glyph shows RB', await ev(page, () => document.querySelector('[data-id="pad-bind-fire"] .iw-padscr__bind [data-pb]')?.dataset.pb === 'RB'));
  // capture + Start cancels
  await tap(page, 0); await ev(page, () => window.__pad.frames(1)); await tap(page, 9);
  check('Start cancels a capture', await ev(page, () => !window.__G.menus.padCapture && JSON.parse(localStorage.getItem('inkwave.padBindings')).fire[0] === 5));
  // glyph family switching: a DualSense picks up
  await ev(page, (id) => window.__pad.connect(id, 1), DS);
  await tap(page, 13, 1);
  check('PlayStation family detected from the second pad', await ev(page, () => window.__G.input._family === 'ps' && window.__G.input.pad.index === 1));
  check('glyphs redrawn as PlayStation shapes', await ev(page, () => document.querySelectorAll('.iw-pad--ps').length > 0 && !document.querySelector('.iw-prompts .iw-pad--face:not(.iw-pad--ps):not(.iw-pad--gen)')));
  await shot(page, 'controller-ps');
  check('R1 label on the PS layout', await ev(page, () => document.querySelector('[data-id="pad-bind-fire"] .iw-padscr__bind')?.textContent.includes('R1')));
  check('second pad drives the menus', (await focusId(page)) !== 'pad-bind-fire');
  await tap(page, 12, 0);
  check('back on the Xbox pad → Xbox glyphs', await ev(page, () => window.__G.input._family === 'xbox' && !document.querySelector('.iw-prompts .iw-pad--ps')));
  await ev(page, () => window.__G.menus.api.setSettings({ padPrompts: 'generic' }));
  check('prompt override: generic', await ev(page, () => document.querySelectorAll('.iw-pad--gen').length > 0));
  await ev(page, () => window.__G.menus.api.setSettings({ padPrompts: 'auto' }));
  // reset
  check('reach RESET BUTTONS', await navTo(page, 'pad-reset', [13, 15, 14, 12], 14));
  await tap(page, 0);
  check('reset restores defaults', await ev(page, () => { const b = JSON.parse(localStorage.getItem('inkwave.padBindings')); return b.fire[0] === 7 && b.sub[0] === 5 && b.special.join() === '3,11'; }));
  // rumble path
  await ev(page, () => { window.__rumbleLog = []; window.__G.input.rumble(0.5, 0.5, 100); });
  check('rumble reaches vibrationActuator', await ev(page, () => window.__rumbleLog.length === 1 && window.__rumbleLog[0].t === 'dual-rumble'));
  await ev(page, () => { window.__rumbleLog = []; window.__G.menus.api.setSettings({ rumble: 0 }); window.__G.input.rumble(0.5, 0.5, 100); });
  check('vibration OFF sends nothing', await ev(page, () => window.__rumbleLog.length === 0));
  await ev(page, () => window.__G.menus.api.setSettings({ rumble: 1 }));
  // back out: B twice → main
  await tap(page, 1);
  check('B goes back to settings', await ev(page, () => window.__G.menus.current === 'settings'));
  await tap(page, 1);
  check('B goes back to main', await ev(page, () => window.__G.menus.current === 'main'));
  // on-screen keyboard (the NAME field in the locker)
  check('reach LOCKER', await navTo(page, 'locker'));
  await tap(page, 0);
  await page.waitForFunction(() => window.__G.menus.current === 'locker', { timeout: 30000 }).catch(() => {});
  check('locker open', await ev(page, () => window.__G.menus.current === 'locker'));
  const nameBefore = await ev(page, () => document.querySelector('.iw-name__input')?.value);
  check('reach NAME', await navTo(page, 'name', [12, 15, 14, 13], 10));
  await tap(page, 0);
  check('A on NAME opens the on-screen keyboard', await ev(page, () => !!document.querySelector('.iw-modal__card.is-osk')));
  await tap(page, 0);
  const typed = await ev(page, () => document.querySelector('.iw-osk__field')?.textContent);
  await shot(page, 'osk');
  check('A types the focused key', typed && typed.endsWith('Q'), typed);
  await tap(page, 2);
  check('X deletes', (await ev(page, () => document.querySelector('.iw-osk__field')?.textContent)) === nameBefore);
  await tap(page, 0); await tap(page, 1);
  check('B cancels without renaming', await ev(page, (n) => !document.querySelector('.iw-modal__card.is-osk') && document.querySelector('.iw-name__input').value === n, nameBefore));
  await page.close();

  // ------------------------------------------------------------------ in a match
  const m = await open('?autostart=60&news=0');
  await m.waitForFunction(() => window.__inkwave?.match?.state === 'playing' && window.__inkwave.match.local, { timeout: 300000, polling: 300 });
  await ev(m, (id) => window.__pad.connect(id, 0), XBOX);
  await ev(m, () => { window.__pad.set(7, true); return window.__pad.frames(2); });
  check('RT held → shoot intent', await ev(m, () => window.__inkwave.match.local.intent.fire === true));
  await ev(m, () => { window.__pad.set(7, false); window.__pad.set(6, true); return window.__pad.frames(2); });
  check('LT held → swim intent', await ev(m, () => window.__inkwave.match.local.intent.squid === true && window.__inkwave.match.local.intent.fire === false));
  await ev(m, () => { window.__pad.set(6, false); return window.__pad.frames(2); });
  check('HUD prompt wording follows the pad', await ev(m, () => { const p = window.__inkwave.match && (window.__inkwave.hud?.promptEl?.innerHTML || ''); return !/SHIFT|Press F/.test(p); }));
  await ev(m, () => window.__pad.tap(9));
  check('Start pauses', await ev(m, () => window.__inkwave.match.paused && window.__G.menus.current === 'pause'));
  await ev(m, () => window.__pad.tap(9));
  check('Start resumes', await ev(m, () => !window.__inkwave.match.paused && !window.__G.menus.current));
  await ev(m, () => { window.__pad.set(7, true); return window.__pad.frames(1); });
  await ev(m, () => window.__pad.disconnect(0));
  await ev(m, () => window.__pad.frames(1));
  check('unplugging the pad pauses the round', await ev(m, () => window.__inkwave.match.paused && window.__G.menus.current === 'pause'));
  await shot(m, 'padlost');
  check('reconnect prompt shown', await ev(m, () => !!document.querySelector('.iw-modal.is-padlost')));
  await ev(m, (id) => window.__pad.connect(id, 0), XBOX);
  await ev(m, () => window.__pad.frames(1));
  check('reconnecting closes the prompt (still paused)', await ev(m, () => !document.querySelector('.iw-modal.is-padlost:not(.is-leaving)') && window.__inkwave.match.paused));
  await ev(m, () => window.__pad.tap(9));
  check('Start resumes after reconnect', await ev(m, () => !window.__inkwave.match.paused));
  await m.close();
} catch (e) {
  check('harness', false, e.message);
}
check('no page errors', errors.length === 0, errors.slice(0, 3).join(' | '));
const bad = results.filter((r) => !r.ok).length;
console.log(`\npad-test: ${results.length - bad}/${results.length} passed`);
await Promise.race([browser.close().catch(() => {}), new Promise((r) => setTimeout(r, 4000))]);
kill();
process.exit(bad ? 1 : 0);
