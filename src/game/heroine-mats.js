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
