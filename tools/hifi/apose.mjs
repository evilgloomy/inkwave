// [HERO=chloe] [ABD=3] node tools/hifi/apose.mjs <outdir> [prefix] [pxPerM=1000] [lod=hero]
// Neutral A-pose (bind pose + 3° upper-arm abduction like the sheet, no weapon), orthographic front / side / back like the round-2 turnaround.
// Writes <prefix>_<view>.png (on the art's grey) and <prefix>_<view>_key.png (magenta key → silhouette masks).
// Frame: x −0.5…0.5 m, y −0.05…1.55 m. Needs the local server on :8490 (character lab).
import puppeteer from 'puppeteer-core';
import { writeFileSync } from 'node:fs';
import { chromePath, gpuArgs } from '../chrome.mjs';
const [out = '/tmp', prefix = 'apose', ppmS = '1000', lod = 'hero'] = process.argv.slice(2);
const ABD = +(process.env.ABD ?? 3);   // upper-arm abduction in degrees (ABD=0: pure bind pose)
// LINES=0 skips the screen-space ink lines (src/game/hero-outline.js). FRAME=head: x −0.3…0.3, y 0.95…1.55 m (head close-ups at the same metric framing; FRAME=headwide: x −0.36…0.36, y 0.88…1.6, uncropped ears + muzzle side-on); VIEWS=front,q34:35,side — name[:azimuth°]
// (azimuth from +z toward +x: front 0, side 90, back 180)
const HEAD = process.env.FRAME === 'head', HEADW = process.env.FRAME === 'headwide';
const FR = HEAD ? [-0.3, 0.3, 1.55, 0.95] : HEADW ? [-0.36, 0.36, 1.6, 0.88] : [-0.5, 0.5, 1.55, -0.05];
const ppm = +ppmS, W = Math.round(ppm * (FR[1] - FR[0])), H = Math.round(ppm * (FR[2] - FR[3]));
const b = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs([`--window-size=${W},${H}`]), defaultViewport: { width: W, height: H } });
const p = await b.newPage();
p.on('pageerror', (e) => console.log('PAGEERR', e.message));
await p.goto('http://localhost:8490/tools/character-lab.html?ui=0', { waitUntil: 'load' });
await p.waitForFunction(() => window.lab && window.lab.hero, { timeout: 120000 });
const AZ = { front: 0, side: 90, back: 180 };
const views = (process.env.VIEWS || 'front,side,back').split(',').map((t) => { const [n, a] = t.split(':'); return [n, a !== undefined ? +a : AZ[n]]; });
for (const [v, az] of views) {
  for (const key of [false, true]) {
    const url = await p.evaluate((az, key, W, H, lod, ABD, FR, LINES, HERO) => {
      const L = window.lab, T = L.THREE, R = L.renderer;
      L.go({ style: { hero: HERO, heroOutfit: 0 }, pal: 2, side: 'a', t: 1.2, lod, menu: true, weapon: 'shooter' });
      const h = L.hero;
      h.weapon.pivot.visible = false;
      h.skeleton.pose();                       // bind pose = the rig rest (arms down, legs straight)
      // the turnaround's arms angle out (paws at ±0.25 m): abduct the upper arms 3° — pose only, the mesh is unchanged
      const ab = ABD * Math.PI / 180; h.bones.uArmL.rotation.z += ab; h.bones.uArmR.rotation.z -= ab;
      h.root.updateMatrixWorld(true);
      h.u.uLook.value.set(0, 0);
      if (h.u.uHFace) h.u.uHFace.value.set(1, 1, 0, 0);
      if (h.u.uMouth2) h.u.uMouth2.value.set(0, 0, 0, 0.3);
      const hidden = [];
      for (const c of L.scene.children) if (c !== h.root && !c.isLight && c.visible) { c.visible = false; hidden.push(c); }
      const bg0 = L.scene.background, fog0 = L.scene.fog;
      L.scene.background = new T.Color(key ? '#ff00ff' : '#e9e9e9'); L.scene.fog = null;
      const cam = new T.OrthographicCamera(FR[0], FR[1], FR[2], FR[3], 0.1, 10);
      const d = 2.7;
      const a = az * Math.PI / 180; cam.position.set(Math.sin(a) * d, 0, Math.cos(a) * d);
      cam.lookAt(0, 0, 0); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      R.setPixelRatio(1); R.setSize(W, H, false);
      const tm = R.toneMapping;
      if (key) R.toneMapping = T.NoToneMapping;
      R.render(L.scene, cam);
      if (LINES && !key) L.inkHeroLines(R, L.scene, cam, null);   // screen-space hi-fi ink lines, as in game
      const url = R.domElement.toDataURL('image/png');
      R.toneMapping = tm; L.scene.background = bg0; L.scene.fog = fog0; for (const c of hidden) c.visible = true;
      return url;
    }, az, key, W, H, lod, ABD, FR, process.env.LINES !== "0", process.env.HERO || 'chloe');
    writeFileSync(`${out}/${prefix}_${v}${key ? '_key' : ''}.png`, Buffer.from(url.split(',')[1], 'base64'));
  }
}
console.log('ok', views.map((v) => v.join(':')).join(' '));
await b.close();
