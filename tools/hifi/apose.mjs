// [ABD=3] node tools/hifi/apose.mjs <outdir> [prefix] [pxPerM=1000] [lod=hero]
// Neutral A-pose (bind pose + 3° upper-arm abduction like the sheet, no weapon), orthographic front / side / back like the round-2 turnaround.
// Writes <prefix>_<view>.png (on the art's grey) and <prefix>_<view>_key.png (magenta key → silhouette masks).
// Frame: x −0.5…0.5 m, y −0.05…1.55 m. Needs the local server on :8490 (character lab).
import puppeteer from 'puppeteer-core';
import { writeFileSync } from 'node:fs';
import { chromePath, gpuArgs } from '../chrome.mjs';
const [out = '/tmp', prefix = 'apose', ppmS = '1000', lod = 'hero'] = process.argv.slice(2);
const ABD = +(process.env.ABD ?? 3);   // upper-arm abduction in degrees (ABD=0: pure bind pose)
const ppm = +ppmS, W = Math.round(ppm * 1.0), H = Math.round(ppm * 1.6);
const b = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs([`--window-size=${W},${H}`]), defaultViewport: { width: W, height: H } });
const p = await b.newPage();
p.on('pageerror', (e) => console.log('PAGEERR', e.message));
await p.goto('http://localhost:8490/tools/character-lab.html?ui=0', { waitUntil: 'load' });
await p.waitForFunction(() => window.lab && window.lab.hero, { timeout: 120000 });
const views = ['front', 'side', 'back'];
for (const v of views) {
  for (const key of [false, true]) {
    const url = await p.evaluate((v, key, W, H, lod, ABD) => {
      const L = window.lab, T = L.THREE, R = L.renderer;
      L.go({ style: { hero: 'chloe', heroOutfit: 0 }, pal: 2, side: 'a', t: 1.2, lod, menu: true, weapon: 'shooter' });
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
      const cam = new T.OrthographicCamera(-0.5, 0.5, 1.55, -0.05, 0.1, 10);
      const d = 2.7;
      if (v === 'front') cam.position.set(0, 0, d); else if (v === 'side') cam.position.set(d, 0, 0); else cam.position.set(0, 0, -d);
      cam.lookAt(0, 0, 0); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      R.setPixelRatio(1); R.setSize(W, H, false);
      const tm = R.toneMapping;
      if (key) R.toneMapping = T.NoToneMapping;
      R.render(L.scene, cam);
      const url = R.domElement.toDataURL('image/png');
      R.toneMapping = tm; L.scene.background = bg0; L.scene.fog = fog0; for (const c of hidden) c.visible = true;
      return url;
    }, v, key, W, H, lod, ABD);
    writeFileSync(`${out}/${prefix}_${v}${key ? '_key' : ''}.png`, Buffer.from(url.split(',')[1], 'base64'));
  }
}
console.log('ok', views.join(' '));
await b.close();
