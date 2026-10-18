// INKWAVE — heroine materials: flat 2D cel look (two-tone toon ramp + cream rim light) and an inverted-hull ink line.
// Paint comes from the heroine-geo.js vertex attributes (aBase / aMark / aTeam / aEye); the team ink is the per-kid
// uTeam uniform, so a team change never rebuilds anything. Hurt splats, hit flash and the LOD dither work like the
// squidkid materials (same uniform bundle from character-mats.js makeCharUniforms()).
import * as THREE from 'three';

let _ramp = null;
/** Two-tone cel ramp (one shadow tone, like the art): NdotL·½+½ below ≈ 0.54 → shadow. */
export function toonRamp() {
  if (_ramp) return _ramp;
  const n = 16, d = new Uint8Array(n * 4);
  // one hard cel step: shadow only past the terminator, in a light tone like the sheets' single cel shadow
  for (let i = 0; i < n; i++) { const v = i < 6 ? 172 : 255; d.set([v, v, v, 255], i * 4); }
  _ramp = new THREE.DataTexture(d, n, 1, THREE.RGBAFormat);
  _ramp.minFilter = _ramp.magFilter = THREE.NearestFilter; _ramp.generateMipmaps = false; _ramp.needsUpdate = true;
  return _ramp;
}

/** Per-kid heroine uniforms, added to the character uniform bundle. look = heroine-geo.js HERO_LOOK entry. */
export function addHeroUniforms(u, look) {
  u.uIris.value.set(look.iris[0]); u.uIris2.value.set(look.iris[1]);
  u.uEyeP = { value: new THREE.Vector4(look.pupil, look.eyeGlow || 0, 0, 0) };
  u.uEyeInk = { value: new THREE.Color(look.ink) };
  u.uRimC = { value: new THREE.Vector4(...new THREE.Color(look.rim[0]).toArray(), look.rim[1]) };
  u.uLineC = { value: new THREE.Color(look.line) };
  return u;
}
// global outline width: world width = k · view depth, clamped (≈ 1.3 px at 900 px tall, 70° fov)
export const LINE_W = { value: new THREE.Vector3(0.0017, 0.0022, 0.012) };

const VPARS = /* glsl */`
attribute vec3 aBase; attribute vec4 aMark; attribute vec3 aTeam; attribute vec3 aEye;
varying vec3 vBase; varying vec4 vMark; varying vec3 vTeamF; varying vec3 vEye; varying vec3 vBindP;
`;
const VBEGIN = /* glsl */`
vBase = aBase; vMark = aMark; vTeamF = aTeam; vEye = aEye; vBindP = position;
`;
const FPARS = /* glsl */`
uniform vec3 uTeam; uniform vec4 uHurt; uniform float uHurtSeed; uniform vec3 uFlash;
uniform vec3 uIris; uniform vec3 uIris2; uniform vec2 uLook; uniform vec4 uEyeP; uniform vec3 uEyeInk; uniform vec4 uRimC; uniform vec3 uLineC;
varying vec3 vBase; varying vec4 vMark; varying vec3 vTeamF; varying vec3 vEye; varying vec3 vBindP;
float iwHash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float iwNoise(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(iwHash(i), iwHash(i + vec3(1,0,0)), f.x), mix(iwHash(i + vec3(0,1,0)), iwHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(iwHash(i + vec3(0,0,1)), iwHash(i + vec3(1,0,1)), f.x), mix(iwHash(i + vec3(0,1,1)), iwHash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float iwEyeGlow = 0.0;
float iwEyeM = 0.0;
float iwLum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
`;
const FCOLOR = /* glsl */`
{
  vec3 base = mix(vBase, uTeam, vTeamF.x);
  vec3 mk = mix(vMark.rgb, uTeam, vTeamF.y);
  float fw = max(fwidth(vMark.w), 1e-6);
  float inside = clamp(vMark.w / fw + 0.5, 0.0, 1.0);
  vec3 c = mix(base, mk, inside);
  if (vTeamF.z > 0.5) { float ln = 1.0 - clamp(abs(vMark.w) / fw - 0.7, 0.0, 1.0); c = mix(c, uLineC, ln); }
  if (vEye.z > 0.5) {
    // eye drawn per pixel: ink rim · iris gradient · pupil (follows the gaze) · two fixed highlights
    vec2 e = vEye.xy; float r = length(e);
    float fe = max(fwidth(r), 1e-4);
    vec2 g = e - uLook * vec2(0.55, 0.5);
    float rg = length(g);
    // sheet-style iris: deep at the top under the lid, bright toward the bottom, with a light ring round the pupil
    vec3 iris = mix(uIris, uIris2, smoothstep(-0.55, 0.75, e.y));
    iris = mix(iris, min(uIris * 1.35 + 0.06, vec3(1.0)), (1.0 - smoothstep(0.0, 0.18, abs(rg - uEyeP.x - 0.12))) * 0.45);
    float pup = 1.0 - smoothstep(uEyeP.x - fe, uEyeP.x + fe, rg);
    vec3 ec = mix(iris, uEyeInk, pup);
    // one big glossy highlight at the top-left + a small one at the bottom-right (as drawn on every sheet)
    float hl = 1.0 - smoothstep(0.27 - fe, 0.27 + fe, length((e - vec2(-0.27, 0.33)) * vec2(1.0, 0.85)));
    hl = max(hl, 1.0 - smoothstep(0.12 - fe, 0.12 + fe, length(e - vec2(0.3, -0.32))));
    ec = mix(ec, vec3(1.0), hl);
    float rim = smoothstep(0.84 - fe, 0.84 + fe, r);
    c = mix(ec, uEyeInk, rim);
    iwEyeGlow = (1.0 - rim) * (1.0 - pup) * (1.0 - hl) * uEyeP.y;
    iwEyeM = 1.0 - rim;
  }
  // hurt: enemy ink blots (same signal as the squidkid skins)
  if (uHurt.w > 0.001) {
    float n = iwNoise(vBindP * 26.0 + uHurtSeed) * 0.65 + iwNoise(vBindP * 61.0 - uHurtSeed) * 0.35;
    float m = smoothstep(1.0 - uHurt.w * 0.85, 1.02 - uHurt.w * 0.85, n);
    c = mix(c, uHurt.rgb, m);
  }
  diffuseColor.rgb = c;
}
`;
const FOPAQUE = /* glsl */`
{
  // flat 2-tone cel fill. iwRef = the light a surface would get facing every light (scene ambient + hemisphere average
  // + each sun), so it follows the stage (day / dusk) but not the normal. Each pixel snaps to lit or one cel shadow
  // tone from the ratio of what it really receives (incl. shadow maps) to that reference: no soft gradients.
  vec3 iwRef = ambientLightColor;
  #if NUM_DIR_LIGHTS > 0
  for (int i = 0; i < NUM_DIR_LIGHTS; i++) iwRef += directionalLights[i].color;
  #endif
  #if NUM_HEMI_LIGHTS > 0
  for (int i = 0; i < NUM_HEMI_LIGHTS; i++) iwRef += 0.5 * (hemisphereLights[i].skyColor + hemisphereLights[i].groundColor);
  #endif
  iwRef *= RECIPROCAL_PI * 0.85;
  float iwRefL = max(iwLum(iwRef), 1e-3);
  float iwR = iwLum(outgoingLight) / (iwRefL * max(iwLum(diffuseColor.rgb), 0.02));
  float iwW = clamp(fwidth(iwR), 0.01, 0.08);
  float iwLitT = smoothstep(0.46 - iwW, 0.46 + iwW, iwR);
  float iwHead = smoothstep(0.93, 0.985, vBindP.y);   // heads fully flat, bodies mostly
  #if NUM_DIR_LIGHTS > 0
  // heads: one clean drawn terminator from the (face-biased) normal vs the key light; self-shadow speckle from the
  // shadow map would otherwise break the face into ragged patches
  float iwNdl = dot(normal, directionalLights[0].direction);
  float iwNw = max(fwidth(iwNdl), 0.01);
  iwLitT = mix(iwLitT, smoothstep(-0.12 - iwNw, -0.12 + iwNw, iwNdl), iwHead);
  #endif
  vec3 iwFlat = diffuseColor.rgb * iwRef * mix(0.74, 1.0, iwLitT);
  outgoingLight = mix(outgoingLight, iwFlat, mix(0.75, 1.0, iwHead));
  // eyes: painted, not shaded (bright like the sheets) but still dimmed by a dusk stage
  outgoingLight = mix(outgoingLight, diffuseColor.rgb * clamp(iwRefL * 1.08, 0.35, 1.12), iwEyeM);
  // cream rim light on the lit side (cel: one hard step), glowing eyes, hit flash
  vec3 iwV = normalize(vViewPosition);
  float iwF = 1.0 - clamp(dot(normal, iwV), 0.0, 1.0);
  float iwRim = step(0.74, iwF) * uRimC.w;
  outgoingLight = mix(outgoingLight, uRimC.rgb * max(diffuseColor.rgb, vec3(0.35)) * 1.25 + uRimC.rgb * 0.12, iwRim * 0.55);
  outgoingLight += uIris * iwEyeGlow;
  outgoingLight += uFlash;
}
`;

/** The heroine body material (one per kid; shares programs with every other heroine). */
export function makeToonMaterial(u) {
  const m = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: toonRamp(), side: THREE.DoubleSide, name: 'iw-toon' });
  m.onBeforeCompile = (sh) => {
    for (const k of ['uTeam', 'uHurt', 'uHurtSeed', 'uFlash', 'uIris', 'uIris2', 'uLook', 'uEyeP', 'uEyeInk', 'uRimC', 'uLineC']) sh.uniforms[k] = u[k];
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + VPARS).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VBEGIN);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + FPARS)
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + FCOLOR)
      .replace('#include <opaque_fragment>', FOPAQUE + '\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'iw-toon-4';
  return m;
}

/** Inverted-hull ink line (back faces pushed out along the skinned normal by a depth-scaled width). far = team-tinted
 *  (Chloe spec: a thin team-colour outline keeps a dark heroine readable at range). */
export function makeLineMaterial(u, far = false) {
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.BackSide, name: far ? 'iw-line-far' : 'iw-line' });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uLineW = LINE_W; sh.uniforms.uLineC = u.uLineC; sh.uniforms.uTeam = u.uTeam; sh.uniforms.uFlash = u.uFlash;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uLineW;')
      .replace('#include <skinning_vertex>', `#include <skinning_vertex>
        { vec4 iwMv = modelViewMatrix * vec4(transformed, 1.0);
          float iwW = clamp(uLineW.x * -iwMv.z, uLineW.y, uLineW.z) * ${far ? '1.6' : '1.0'};
          #ifdef USE_SKINNING
            vec3 iwN = normalize(objectNormal);
          #else
            vec3 iwN = normalize(normal);
          #endif
          transformed += iwN * iwW; }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uLineC; uniform vec3 uTeam; uniform vec3 uFlash;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n diffuseColor.rgb = ${far ? 'mix(uLineC, uTeam, 0.75)' : 'uLineC'} + uFlash;`);
  };
  m.customProgramCacheKey = () => (far ? 'iw-line-far-1' : 'iw-line-1');
  return m;
}

// ================================================================================================ hi-fi heroines
// (heroine-hifi.js meshes). Same paint attributes + aPat (u, v, pattern id, amplitude) for fabric patterns drawn per
// pixel as crisp lines, a flat 2-tone cel (base + one cool shadow tone, hard terminator, no rim / specular except
// patent shoes), and heads flagged by aEye.x (flat face light, one drawn terminator).
const HVPARS = VPARS + 'attribute vec4 aPat; varying vec4 vPat; attribute vec2 aUv; varying vec2 vAUv;\n';
const HVBEGIN = VBEGIN + 'vPat = aPat; vAUv = aUv;\n';
const HFPARS = FPARS + /* glsl */`
varying vec4 vPat; varying vec2 vAUv;
// authored, textured assets (aEye.y = 1): cel base-colour map (sRGB) + mask (R team, G forced shadow, B patent)
uniform sampler2D uBaseMap; uniform sampler2D uMaskMap;
float iwForceShade = 0.0;
// fabric patterns (vPat: u, v in metres along the surface, id, amount). Drawn as crisp thin ink-ish lines like the
// sheets, never as soft texture: 1 rib (hem bands, cuffs), 2 plaid, 4 corduroy wales, 5 tabby stripes.
// 6 = trim band (FCOLOR), 7 = patent leather highlight (FOPAQUE).
float iwLines(float q, float period, float width) {
  float x = q / period; float s = abs(fract(x) - 0.5) * 2.0;           // 1 at the line centre
  float w = max(fwidth(x) * 2.0, 1e-3);
  float k = 1.0 - smoothstep(1.0 - width - w, 1.0 - width + w, 1.0 - s);
  return k * (1.0 - smoothstep(0.25, 0.6, w));                         // fade when the lines would alias
}
float iwPattern(vec4 P) {
  float id = P.z; if (id < 0.5 || id > 5.5) return 0.0;
  vec2 q = P.xy;
  // rib: P.y = signed distance to the rib band's edge (+ inside), cut per pixel
  if (id < 1.5) return iwLines(q.x, 0.0105, 0.16) * clamp(q.y / max(fwidth(q.y), 1e-5) + 0.5, 0.0, 1.0);
  if (id < 2.5) return max(iwLines(q.x, 0.04, 0.12), iwLines(q.y, 0.04, 0.12)) * 0.7 + max(iwLines(q.x + 0.02, 0.04, 0.05), iwLines(q.y + 0.02, 0.04, 0.05)) * 0.3;
  if (id < 4.5) return iwLines(q.x, 0.0065, 0.22);
  return smoothstep(0.35, 0.5, sin(q.y / 0.03 * 6.2832 + sin(q.x * 40.0) * 0.8));
}
`;
const HFCOLOR = FCOLOR.replace('if (vEye.z > 0.5) {', 'if (false) {')
  .replace('if (vTeamF.z > 0.5) {', `if (vPat.z > 5.5 && vPat.z < 6.5) {   // trim band from the bind-pose height: straight + crisp at any density
    float bd = vPat.y - abs(vBindP.y - vPat.x); c = mix(base, mk, clamp(bd / max(fwidth(vBindP.y), 1e-5) + 0.5, 0.0, 1.0));
  }
  if (false) {`)
  .replace('// hurt: enemy ink blots', `
  // pattern lines are a darker, browner version of the cloth (the sheets' inner-line colour)
  { float pt = iwPattern(vPat) * vPat.w; c = mix(c, c * vec3(0.55, 0.47, 0.4), pt); }
  if (vEye.y > 0.5) {   // textured asset: the painted cel map, team colour through the mask, forced shadow tone
    vec4 iwTm = texture2D(uMaskMap, vAUv);
    c = mix(sRGBTransferEOTF(texture2D(uBaseMap, vAUv)).rgb, uTeam, iwTm.r);
    iwForceShade = iwTm.g;
  }
  // hurt: enemy ink blots`);
const HFOPAQUE = /* glsl */`
{
  // fully flat cel, as on the sheets: one base tone + one shadow tone per material, a hard terminator, no rim, no
  // specular. iwRef = light a surface gets facing every light; each pixel snaps lit / shadow from the ratio of what it
  // really receives (incl. cast shadows) to that reference. Heads use one drawn terminator from the face normal.
  vec3 iwRef = ambientLightColor;
  #if NUM_DIR_LIGHTS > 0
  for (int i = 0; i < NUM_DIR_LIGHTS; i++) iwRef += directionalLights[i].color;
  #endif
  #if NUM_HEMI_LIGHTS > 0
  for (int i = 0; i < NUM_HEMI_LIGHTS; i++) iwRef += 0.5 * (hemisphereLights[i].skyColor + hemisphereLights[i].groundColor);
  #endif
  iwRef *= RECIPROCAL_PI * 0.85;
  float iwRefL = max(iwLum(iwRef), 1e-3);
  float iwR = iwLum(outgoingLight) / (iwRefL * max(iwLum(diffuseColor.rgb), 0.02));
  float iwW = clamp(fwidth(iwR) * 0.5, 0.004, 0.03);
  float iwLit = smoothstep(0.5 - iwW, 0.5 + iwW, iwR);
  // every hi-fi part takes the one drawn terminator (as inked): soft PCF cast-shadow patches read as blotches on the
  // flat sheet look, so the shadow maps no longer break the cel (aEye.x stays for the procedural tiers' heads)
  float iwHead = 1.0;
  #if NUM_DIR_LIGHTS > 0
  float iwNdl = dot(normal, directionalLights[0].direction);
  float iwNw = max(fwidth(iwNdl) * 0.5, 0.004);
  // the head's terminator sits further round (the sheets shade only a thin crescent under the chin and the far cheek)
  float iwTh = mix(-0.15, -0.6, smoothstep(0.98, 1.02, vBindP.y));
  iwLit = mix(iwLit, smoothstep(iwTh - iwNw, iwTh + iwNw, iwNdl), iwHead);
  #endif
  iwLit = min(iwLit, 1.0 - iwForceShade);      // painted shade (insides of garments, knot creases)
  // half the light's tint: the stage colour still reads (dusk, neon) but cream stays cream, as on the sheets;
  // lit fabric lands on the sheet colours under the stage key (tools/hifi/chloe.py colours are solved for it)
  vec3 iwL = mix(vec3(iwRefL), iwRef, 0.5) * 1.5;
  // the shadow tone: one step darker and cool (dark fur → cool dark grey, cream → a soft greyed cream)
  vec3 iwShadow = diffuseColor.rgb * iwL * vec3(0.66, 0.68, 0.76);
  outgoingLight = mix(iwShadow, diffuseColor.rgb * iwL, iwLit);
  // patent leather (pattern 7): one small hard highlight, nothing else is glossy
  if (vPat.z > 6.5) {
    vec3 iwV = normalize(vViewPosition);
    #if NUM_DIR_LIGHTS > 0
    vec3 iwH = normalize(directionalLights[0].direction + iwV);
    float iwS = dot(normal, iwH); float iwSw = max(fwidth(iwS), 0.002);
    outgoingLight = mix(outgoingLight, vec3(0.78) * iwRefL * 1.3, smoothstep(0.985 - iwSw, 0.985 + iwSw, iwS) * vPat.w);
    #endif
  }
  outgoingLight += uFlash;
}
`;

/** Hi-fi heroine body material (one per kid; one program for every hi-fi heroine). */
export function makeHifiToonMaterial(u) {
  const m = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: toonRamp(), side: THREE.FrontSide, name: 'iw-toon-hifi' });
  m.onBeforeCompile = (sh) => {
    for (const k of ['uTeam', 'uHurt', 'uHurtSeed', 'uFlash', 'uIris', 'uIris2', 'uLook', 'uEyeP', 'uEyeInk', 'uRimC', 'uLineC']) sh.uniforms[k] = u[k];
    sh.uniforms.uBaseMap = u.uBaseMap || { value: null }; sh.uniforms.uMaskMap = u.uMaskMap || { value: null };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + HVPARS).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + HVBEGIN);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + HFPARS)
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + HFCOLOR)
      .replace('#include <opaque_fragment>', HFOPAQUE + '\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'iw-toon-hifi-2';
  return m;
}

/** Hi-fi ink line: per-vertex line colour (aLine.rgb) and width scale (|aLine.w|; negative → a darkened team tint). */
export const HIFI_LINE_W = { value: new THREE.Vector3(0.0019, 0.0024, 0.013) };
export function makeHifiLineMaterial(u, far = false) {
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.BackSide, name: 'iw-line-hifi' });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uLineW = HIFI_LINE_W; sh.uniforms.uTeam = u.uTeam; sh.uniforms.uFlash = u.uFlash;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uLineW; attribute vec4 aLine; varying vec4 vLine;')
      .replace('#include <skinning_vertex>', `#include <skinning_vertex>
        vLine = aLine;
        { vec4 iwMv = modelViewMatrix * vec4(transformed, 1.0);
          float iwW = clamp(uLineW.x * -iwMv.z, uLineW.y, uLineW.z) * ${far ? '1.6' : '1.0'} * abs(aLine.w);
          #ifdef USE_SKINNING
            vec3 iwN = normalize(objectNormal);
          #else
            vec3 iwN = normalize(normal);
          #endif
          transformed += iwN * iwW; }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uTeam; uniform vec3 uFlash; varying vec4 vLine;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n diffuseColor.rgb = mix(vLine.rgb, uTeam * 0.22 + 0.004, step(vLine.w, 0.0)) + uFlash;`);
  };
  m.customProgramCacheKey = () => 'iw-line-hifi-1';
  return m;
}

/** Painted face (heroine-face.js atlas) on the head's face shell: eyes with gaze + blink lid, closed / happy eye frames,
 *  mouth frames, blush. Unlit like the sheets, dimmed by the stage light. uHFace = (openL, openR, happy, mouthOpen). */
export function makeHifiFaceMaterial(u, atlas) {
  const m = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: toonRamp(), transparent: true, depthWrite: false, name: 'iw-face-hifi',
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  u.uHFace = u.uHFace || { value: new THREE.Vector4(1, 1, 0, 0) };
  u.uFaceTex = { value: atlas.texture };
  u.uEyeBox = { value: atlas.eyeBox };
  u.uLidC = { value: atlas.lidColor };
  u.uMouth2 = u.uMouth2 || { value: new THREE.Vector4() };   // vec4: centre u, v (her left eye; right mirrored), radius u, v (cell uv)
  m.onBeforeCompile = (sh) => {
    for (const k of ['uHFace', 'uFaceTex', 'uEyeBox', 'uLidC', 'uLook', 'uIris', 'uEyeP', 'uMouth2', 'uFlash', 'uHurt']) if (u[k]) sh.uniforms[k] = u[k];
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vFUv;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvFUv = vec2(uv.x, 1.0 - uv.y);');   // glTF stores V flipped
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      uniform vec4 uHFace; uniform sampler2D uFaceTex; uniform vec4 uEyeBox; uniform vec2 uLook; uniform vec3 uIris; uniform vec4 uEyeP; uniform vec4 uMouth2; uniform vec3 uFlash; uniform vec3 uLidC;
      varying vec2 vFUv;
      float iwLum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
      vec4 cell(float c, vec2 uv) { float col = mod(c, 2.0), row = floor(c / 2.0);
        uv = clamp(uv, vec2(0.002), vec2(0.998));
        return texture2D(uFaceTex, vec2((col + uv.x) * 0.5, 1.0 - (row + 1.0 - uv.y) * 0.25)); }
      vec4 over(vec4 a, vec4 b) { float o = b.a + a.a * (1.0 - b.a); return vec4((b.rgb * b.a + a.rgb * a.a * (1.0 - b.a)) / max(o, 1e-4), o); }
      float iwEyeLit = 0.0;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      {
        vec2 uv = vFUv;
        float sideL = step(0.5, uv.x);
        float open = mix(uHFace.y, uHFace.x, sideL);
        vec2 ec = vec2(mix(1.0 - uEyeBox.x, uEyeBox.x, sideL), uEyeBox.y);
        vec2 er = uEyeBox.zw;
        vec4 col = vec4(0.0);
        col = over(col, cell(7.0, uv) * vec4(1.0, 1.0, 1.0, clamp(0.55 + uMouth2.w * 0.6, 0.0, 1.0)));   // blush
        col = over(col, cell(uHFace.w > 0.35 ? 6.0 : 5.0, uv));                                          // nose + mouth
        if (uHFace.z > 0.5) {
          col = over(col, cell(4.0, uv));                                                                 // happy ^ ^
        } else if (open < 0.18) {
          col = over(col, cell(3.0, uv));                                                                 // closed
        } else {
          // the upper lid comes down with the blink; above it the eye is fur
          float lidV = ec.y + er.y * (1.0 - 2.0 * (1.0 - open)) * 1.02;
          float fw = max(fwidth(uv.y), 1e-4);
          float below = 1.0 - smoothstep(lidV - fw, lidV + fw, uv.y);
          float inside = cell(1.0, uv).a * below;
          vec2 gz = uLook * vec2(0.055, 0.05);
          vec4 iris = cell(2.0, uv - gz);
          iwEyeLit = inside * iris.a * smoothstep(0.12, 0.4, iwLum(iris.rgb));   // the pupil stays black
          col = over(col, vec4(iris.rgb, inside * iris.a));
          vec4 fr = cell(0.0, uv); fr.a *= open > 0.97 ? 1.0 : below;
          col = over(col, fr);
          // the lid edge itself while it travels: a thick ink line across the eye
          float dx = (uv.x - ec.x) / (er.x * 1.08);
          float lidLine = (1.0 - smoothstep(0.012 - fw, 0.012 + fw, abs(uv.y - lidV))) * step(abs(dx), 1.0) * step(open, 0.97);
          col = over(col, vec4(uLidC, lidLine));
        }
        diffuseColor = vec4(col.rgb, col.a);
        if (diffuseColor.a < 0.003 || any(isnan(diffuseColor))) discard;   // isnan: degenerate UV derivatives at the shell rim
      }`)
      .replace('#include <opaque_fragment>', `
      {
        vec3 iwRef = ambientLightColor;
        #if NUM_DIR_LIGHTS > 0
        for (int i = 0; i < NUM_DIR_LIGHTS; i++) iwRef += directionalLights[i].color;
        #endif
        #if NUM_HEMI_LIGHTS > 0
        for (int i = 0; i < NUM_HEMI_LIGHTS; i++) iwRef += 0.5 * (hemisphereLights[i].skyColor + hemisphereLights[i].groundColor);
        #endif
        iwRef *= RECIPROCAL_PI * 0.85;
        outgoingLight = diffuseColor.rgb * clamp(iwLum(iwRef) * 1.2, 0.35, 1.2) + uIris * iwEyeLit * uEyeP.y * 0.6 + uFlash;
      }
      #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'iw-face-hifi-1';
  return m;
}
