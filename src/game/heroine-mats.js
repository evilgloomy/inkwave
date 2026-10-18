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
    vec3 iris = mix(uIris2, uIris, smoothstep(-0.8, 0.7, e.y));
    float pup = 1.0 - smoothstep(uEyeP.x - fe, uEyeP.x + fe, rg);
    vec3 ec = mix(iris, uEyeInk, pup);
    float hl = 1.0 - smoothstep(0.22 - fe, 0.22 + fe, length(e - vec2(-0.3, 0.36)));
    hl = max(hl, 1.0 - smoothstep(0.11 - fe, 0.11 + fe, length(e - vec2(0.3, -0.3))));
    ec = mix(ec, vec3(1.0), hl);
    float rim = smoothstep(0.84 - fe, 0.84 + fe, r);
    c = mix(ec, uEyeInk, rim);
    iwEyeGlow = (1.0 - rim) * (1.0 - pup) * (1.0 - hl) * uEyeP.y;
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
  // cel fill: pull the shaded colour toward the flat base colour at (a bit above) the light level actually reaching
  // it, so fills read like the sheets' flat paint without lighting the heroine up on a dusk stage
  float iwLit = dot(outgoingLight, vec3(0.3333)) / (dot(diffuseColor.rgb, vec3(0.3333)) + 0.002);
  outgoingLight = mix(outgoingLight, diffuseColor.rgb * clamp(iwLit * 1.3, 0.0, 1.04), 0.5);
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
  m.customProgramCacheKey = () => 'iw-toon-2';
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
