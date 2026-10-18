// INKWAVE — screen-space ink lines for the hi-fi heroines (silhouette + crease lines at the sheets' line weight).
//
// Characters register their hi-fi body meshes here (registerHeroMesh). After the scene is drawn into an HDR target,
// inkHeroLines():
//   1. redraws only those meshes (the ones visible in that scene) with one override material into a float target:
//      view-space normal (rgb) and window depth (a) — one extra skinned draw per visible hi-fi kid, no scene walk;
//   2. draws one full-screen pass straight onto the HDR target (alpha-blended ink, no ping-pong): an 8-tap test
//      for (a) the kid's own silhouette, (b) depth steps between her parts (sleeve over body, arm over skirt, ear
//      over head) and (c) normal creases (pleat folds, collar, cuffs). Lines are drawn on the nearer surface
//      only, at a constant world width (the sheets' ~4 mm at 1.45 m), clamped to 0.75…3.5 px.
//      Each line fragment writes the kid's own depth and is depth-tested against the target's depth buffer, so
//      walls, ink and other kids in front of her hide her lines (no depth texture needed on any pipeline).
// Works on the game composer (as a Pass, src/core/renderer.js), the showcase / menus (called on its HDR target)
// and the character lab. The inverted-hull line (heroine-mats.js) stays as the outer contour and as the line on
// tiers / pipelines without this pass; the procedural far LOD is not on the layer.
import * as THREE from 'three';
import { Pass } from 'three/addons/postprocessing/Pass.js';

const _cc = new THREE.Color(), _dbs = new THREE.Vector2();
const HEROES = new Set();
export function registerHeroMesh(m) { HEROES.add(m); }
export function unregisterHeroMesh(m) { HEROES.delete(m); }

const ndMat = new THREE.ShaderMaterial({
  vertexShader: /* glsl */`
    #include <common>
    #include <skinning_pars_vertex>
    varying vec3 vN;
    void main() {
      #include <beginnormal_vertex>
      #include <skinbase_vertex>
      #include <skinnormal_vertex>
      #include <defaultnormal_vertex>
      #include <begin_vertex>
      #include <skinning_vertex>
      #include <project_vertex>
      vN = normalize(transformedNormal);
    }`,
  fragmentShader: /* glsl */`
    varying vec3 vN;
    void main() { gl_FragColor = vec4(normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0), gl_FragCoord.z); }`,
  side: THREE.DoubleSide,
});

const lineMat = new THREE.ShaderMaterial({
  glslVersion: THREE.GLSL3,
  uniforms: {
    tND: { value: null }, uPx: { value: new THREE.Vector2() }, uNF: { value: new THREE.Vector3(0.1, 100, 0) },
    uFocal: { value: 800 }, uWorldW: { value: 0.0042 }, uInk: { value: new THREE.Color(0.012, 0.011, 0.012) },
    uFade: { value: new THREE.Vector2(14, 26) }, uCrease: { value: 0.62 },
  },
  vertexShader: 'out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: /* glsl */`
    precision highp float;
    uniform sampler2D tND; uniform vec2 uPx; uniform vec3 uNF; uniform float uFocal, uWorldW, uCrease;
    uniform vec3 uInk; uniform vec2 uFade;
    in vec2 vUv; out vec4 fragColor;
    float viewZ(float z) {   // window depth → positive view distance (perspective or orthographic)
      if (uNF.z > 0.5) return uNF.x + z * (uNF.y - uNF.x);
      float nd = z * 2.0 - 1.0;
      return 2.0 * uNF.x * uNF.y / (uNF.y + uNF.x - nd * (uNF.y - uNF.x));
    }
    void main() {
      vec4 c = texture(tND, vUv);
      if (c.a <= 0.0) discard;                       // not a hi-fi kid pixel
      float dc = viewZ(c.a);
      float w = clamp(uWorldW * uFocal / (uNF.z > 0.5 ? 1.0 : dc), 0.75, 3.5);
      float fade = 1.0 - smoothstep(uFade.x, uFade.y, dc);
      if (fade <= 0.0) discard;
      float sil = 0.0, dep = 0.0, cre = 0.0;
      vec3 nc = c.rgb;
      for (int i = 0; i < 8; i++) {
        float a = float(i) * 0.7853982;
        vec2 o = vec2(cos(a), sin(a));
        vec4 s = texture(tND, vUv + o * w * uPx);
        if (s.a <= 0.0) { sil = 1.0; continue; }
        float dn = viewZ(s.a);
        if (dn - dc > 0.018 + 0.012 * dc) dep = 1.0;        // the neighbour is a part behind this one
        vec4 s2 = texture(tND, vUv + o * w * 0.5 * uPx);   // creases: half width each side → one line width
        if (s2.a > 0.0 && dot(nc, s2.rgb) < uCrease && abs(viewZ(s2.a) - dc) < 0.03 + 0.012 * dc) cre = 1.0;
      }
      float k = max(max(sil, dep), cre * 0.9) * fade;
      if (k <= 0.0) discard;
      fragColor = vec4(uInk, k);
      gl_FragDepth = c.a - 2e-5;                      // the kid's own depth: occluders keep hiding her lines
    }`,
  transparent: true, depthTest: true, depthWrite: false, depthFunc: THREE.LessEqualDepth,
  blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), lineMat); quad.frustumCulled = false;
const quadScene = new THREE.Scene(); quadScene.add(quad);
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
let ndRT = null;

const _list = [];
/** The registered hi-fi meshes drawn in `scene` this frame (visible all the way up to it). */
function heroesIn(scene) {
  _list.length = 0;
  for (const m of HEROES) {
    let o = m, ok = true;
    while (o) { if (!o.visible) { ok = false; break; } if (o === scene) break; o = o.parent; }
    if (ok && o === scene) _list.push(m);
  }
  return _list;
}

/**
 * Ink the hi-fi heroines in `scene` (as seen by `camera`) onto `target` (the HDR target the scene was just drawn into,
 * with its depth buffer). `scale` < 1 renders the normal/depth target smaller (game tier on weak GPUs).
 */
export function inkHeroLines(renderer, scene, camera, target, { scale = 1, worldW = 0.0042 } = {}) {
  const list = heroesIn(scene);
  if (!list.length) return false;
  // target null = the canvas (its own depth buffer; ink given in display space there, no output pass follows)
  const TW = target ? target.width : renderer.getDrawingBufferSize(_dbs).x, TH = target ? target.height : _dbs.y;
  const W = Math.max(1, Math.round(TW * scale)), H = Math.max(1, Math.round(TH * scale));
  if (!ndRT) ndRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
  else if (ndRT.width !== W || ndRT.height !== H) ndRT.setSize(W, H);
  const prevRT = renderer.getRenderTarget(), prevAuto = renderer.autoClear, prevAlpha = renderer.getClearAlpha();
  renderer.getClearColor(_cc);
  const prevShadow = renderer.shadowMap.autoUpdate;
  // 1. normal + depth of the hi-fi kids only (each mesh drawn as its own root: no scene traversal, no lights)
  renderer.shadowMap.autoUpdate = false;
  renderer.setRenderTarget(ndRT);
  renderer.setClearColor(0x000000, 0); renderer.autoClear = false;
  renderer.clear(true, true, false);
  for (const m of list) {
    const mat = m.material, cb = m.onBeforeRender;
    m.material = ndMat; m.onBeforeRender = THREE.Object3D.prototype.onBeforeRender;
    renderer.render(m, camera);
    m.material = mat; m.onBeforeRender = cb;
  }
  renderer.shadowMap.autoUpdate = prevShadow;
  // 2. lines onto the HDR target, depth-tested against what is in front of her
  const u = lineMat.uniforms, ortho = !!camera.isOrthographicCamera;
  u.tND.value = ndRT.texture; u.uPx.value.set(1 / W, 1 / H);
  u.uNF.value.set(camera.near, camera.far, ortho ? 1 : 0);
  // perspective: focal length in ND-target pixels (w = worldW · f / depth); ortho: pixels per metre (w = worldW · ppm)
  u.uFocal.value = ortho ? H * camera.zoom / (camera.top - camera.bottom) : H * camera.zoom / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
  u.uWorldW.value = worldW;
  if (target) u.uInk.value.setRGB(0.012, 0.011, 0.012); else u.uInk.value.setRGB(0.11, 0.105, 0.11);
  if (ortho) u.uFade.value.set(1e9, 2e9); else u.uFade.value.set(14, 26);
  renderer.setRenderTarget(target);
  renderer.render(quadScene, quadCam);
  u.tND.value = null;
  renderer.setRenderTarget(prevRT); renderer.autoClear = prevAuto; renderer.setClearColor(_cc, prevAlpha);
  return true;
}

/** EffectComposer pass: inks the kids onto the buffer the RenderPass just drew (in place, no swap). */
export class HeroOutlinePass extends Pass {
  constructor(scene, camera, opts = {}) { super(); this.scene = scene; this.camera = camera; this.opts = opts; this.needsSwap = false; }
  render(renderer, writeBuffer, readBuffer) {
    if (this.renderToScreen) return;   // never the last pass here
    inkHeroLines(renderer, this.scene, this.camera, readBuffer, this.opts);
  }
}
