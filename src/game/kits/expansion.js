// Shiba expansion arsenal (Phase 2) — the six new main weapons' trigger logic, their own world objects, bot hooks and
// online ghosts. Tuning: config.js WEAPONS.{hose,disc,pointer,fetch,mallet,wand}; models + icons: expansion-models.js;
// sounds: expansion-sfx.js; pose families: character.js (ANIM_OF).
//
//   hose     Hydrant Hose — hold for a continuous jet: a G.projectiles round every `tick` whose reach and speed ramp up
//            over `rampUp` (rampMin → full), ink drains per second. (Rounds go through Projectiles, so they paint, hit
//            shields / the boss and replicate online exactly like a shooter's.)
//   pointer  Pointer Burst — a press fires a 3-pellet burst `burstGap` apart, then `cooldown`. Ink per burst.
//   disc     Zoomie Disc — a level-flying frisbee (kit object) that ricochets off `ricochets` walls (less damage after a
//            bounce), paints a trail and a splat at each bounce / where it lands.
//   fetch    Fetch Launcher — a lobbed ball (kit object) aimed to land on the crosshair (clamped to minRange … range,
//            apex ≤ `apex` m); it bounces `bounces` times, a landing ring shows where it will burst, then splashes
//            after `fuse` (direct hits splash at once). Never one-shots.
//   mallet   Squeaky Mallet — tap = a bonk in a frontal cone (reach × arc); hold `slamCharge` = a ground slam: heavy
//            damage at the head, a shockwave around it and a paw-print splat (pad + four toes).
//   wand     Suds Wand — drifting bubbles (kit objects, max `maxBubbles` per kid, oldest pops first) that pop on any foe
//            who touches them (area damage), pop by themselves after `life`, and can be shot down (`bubbleHp`).
import * as THREE from 'three';
import { G, emit, clamp, lerp } from '../../core/ctx.js';
import { WEAPONS, PLAYER } from '../../config.js';
import { Physics, Hit } from '../physics.js';
import { MAIN_KITS, netRec } from './registry.js';
import { MELEE, LONG } from '../bots.js';
import './expansion-models.js';
import './expansion-sfx.js';

const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _dir = new THREE.Vector3(), _m0 = new THREE.Vector3();
const _hit = new Hit(), _hit2 = new Hit(), _res = { t: 0, dist: 0 }, _hb = new THREE.Vector3();
const _mat = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _c = new THREE.Color();
const r2 = (x) => Math.round(x * 100) / 100;

function hitBase(e) { return _hb.set(e.pos.x, e.pos.y + (e.smoothY || 0), e.pos.z); }
function near(p, d) { const c = G.camera; return !!c && c.position.distanceToSquared(p) < d * d; }
function hear(a) { return a.isLocal || a._nearCamera?.(); }
function credit(owner, area) { if (!(area > 0) || !owner) return; if (owner.specialActive) owner.addTurfNoSpecial(area); else owner.addTurf(area); }
function rumble(a, s, w, ms) { if (a && a.isLocal && !a.isBot) G.input?.rumble?.(s, w, ms); }
function kitOf(r, init) { return r.kit || (r.kit = init()); }
/** paint a splat on whatever is under p (within `down` m), credit the owner (ghost objects are muted by netm) */
function paintBelow(owner, team, p, radius, down = 3.5, opts) {
  const g = G.physics.raycast(_v3.copy(p).setY(p.y + 0.3), DOWN, down, _hit2, true);
  if (!g.hit) return 0;
  const area = G.paint.splat(_v3.copy(g.point).addScaledVector(g.normal, 0.1), radius, team, { seed: Math.random(), ...(opts || {}) });
  credit(owner, area);
  return area;
}
/** area damage around c: falloff max → min over r, line of sight; specials + boss too. ghost = visual only */
function areaDamage(owner, team, c, r, max, min, wid, ghost, skip) {
  if (ghost) return;
  for (const e of G.actors) {
    if (e.team === team || !e.alive || e === skip) continue;
    _v.copy(e.pos); _v.y += 0.7;
    const d = _v.distanceTo(c);
    if (d > r + 0.3) continue;
    if (!G.physics.los(c, _v)) continue;
    G.projectiles.applyHit(owner, e, lerp(max, min, clamp(d / r, 0, 1)), wid);
  }
  G.specials?.areaHit(c, r, min, team, owner);
  G.boss?.splash(owner, c, r, max, min, wid);
}
/** first enemy whose body the segment prev → pos passes within `rad` of; null if none */
function segActor(prev, pos, team, rad) {
  for (const e of G.actors) {
    if (e.team === team || !e.alive) continue;
    const h = e.hitH || (e.form === 'squid' ? PLAYER.squidHeight : PLAYER.height), hr = e.hitR || PLAYER.radius;
    if (Math.abs(e.pos.x - pos.x) > 3 + hr || Math.abs(e.pos.z - pos.z) > 3 + hr) continue;
    Physics.segmentCapsuleDist(prev, pos, hitBase(e), hr, h, _res);
    if (_res.dist < hr * 0.95 + rad) return e;
  }
  return null;
}
/** a world object of ours connecting with the boss (or a crablet): returns true when it hit */
function segBoss(o, prev, pos, rad, dmg, wid) {
  if (!G.boss) return false;
  const bh = G.boss.segHit(prev, pos, rad);
  if (!bh) return false;
  if (!o.ghost && dmg > 0) G.boss.hit(o.owner, dmg, bh.target, wid, bh.point.clone());
  return true;
}
function withMute(o, fn) {
  const nm = o.ghost ? G.netm : null;
  if (nm) nm.mute++;
  try { return fn(); } finally { if (nm) nm.mute--; }
}

// ================================================================================================ shared rendering
// one InstancedMesh per look; colours per instance (team ink). Rebuilt lazily (G.scene appears after boot).
const MAX = 160;
let R = null;
function ensureRender() {
  if (R || !G.scene) return R;
  const ink = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.22, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.1 });
  const cream = new THREE.MeshStandardMaterial({ color: 0xf6ead6, roughness: 0.45, metalness: 0 });
  const bub = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, metalness: 0, transparent: true, opacity: 0.42, clearcoat: 1, depthWrite: false, iridescence: 0.8, iridescenceIOR: 1.3 });
  const ring = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.75, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
  const mk = (g, mat, shadow = true) => {
    const m = new THREE.InstancedMesh(g, mat, MAX);
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    m.setColorAt(0, _c.set(0xffffff));
    m.frustumCulled = false; m.count = 0; m.castShadow = shadow; G.scene.add(m);
    return m;
  };
  const discG = new THREE.LatheGeometry([[0, 0.035], [0.17, 0.03], [0.21, 0.012], [0.22, -0.01], [0.2, -0.022], [0, -0.016]].map(([x, y]) => new THREE.Vector2(x, y)), 24);
  const pawG = new THREE.CylinderGeometry(0.075, 0.075, 0.012, 14); pawG.translate(0, 0.036, 0);
  const ringG = new THREE.RingGeometry(0.86, 1, 40); ringG.rotateX(-Math.PI / 2);
  R = {
    disc: mk(discG, ink), discPaw: mk(pawG, cream),
    ball: mk(new THREE.SphereGeometry(1, 16, 12), ink),
    bubble: mk(new THREE.SphereGeometry(1, 20, 14), bub, false), bubbleCore: mk(new THREE.SphereGeometry(1, 10, 8), ink, false),
    ring: mk(ringG, ring, false),
  };
  return R;
}
function setInst(m, i, pos, quat, sx, sy, sz, col) {
  _mat.compose(pos, quat, _s.set(sx, sy, sz)); m.setMatrixAt(i, _mat); if (col) m.setColorAt(i, col);
}
function flush(...ms) { for (const m of ms) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; } }

// ================================================================================================ world objects
const OBJ = [];   // { kind 'disc'|'ball'|'bubble', owner, team, pos, prev, vel, age, ghost, … }
function spawn(o) {
  o.pos = o.pos.clone(); o.prev = o.pos.clone(); o.vel = o.vel.clone(); o.age = 0;
  OBJ.push(o); return o;
}
function kill(i) { OBJ[i] = OBJ[OBJ.length - 1]; OBJ.pop(); }

// ---- disc
function stepDisc(o, dt) {
  const W = WEAPONS.disc;
  o.prev.copy(o.pos);
  if (o.dist > o.reach) { o.vel.y -= 24 * dt; }
  o.pos.addScaledVector(o.vel, dt);
  o.dist += o.vel.length() * dt; o.spin += dt * 26;
  const dmg = o.bounced ? W.damageBounce : W.damageDirect;
  const e = segActor(o.prev, o.pos, o.team, W.hitR);
  if (e) {
    if (!o.ghost) G.projectiles.applyHit(o.owner, e, dmg, 'disc');
    G.fx?.burst(o.pos, _v2.copy(o.vel).normalize().negate(), o.owner.color, { count: 8, speed: 3.5, size: 0.08 });
    paintBelow(o.owner, o.team, o.pos, W.endSplat);
    emit('weapon:impact', { pos: o.pos.clone(), normal: UP.clone(), team: o.team, kind: 'shot', radius: 0.5, victim: e });
    return true;
  }
  if (G.subs?.blockShot(o.prev, o.pos, o.team, dmg) || G.specials?.shotHit(o.prev, o.pos, o.team, dmg, o.owner)) return true;
  if (segBoss(o, o.prev, o.pos, W.hitR, dmg, 'disc')) { G.fx?.burst(o.pos, UP, o.owner.color, { count: 8, speed: 3, size: 0.08 }); return true; }
  const h = G.physics.segment(o.prev, o.pos, _hit, true);
  if (h.hit) {
    const wall = Math.abs(h.normal.y) < 0.55;
    const sp = _v.copy(h.point).addScaledVector(h.normal, 0.12);
    credit(o.owner, G.paint.splat(sp, wall && o.bounces > 0 ? W.bounceSplat : W.endSplat, o.team, { seed: Math.random() }));
    if (wall && o.bounces > 0) {
      o.bounces--; o.bounced = true;
      const vn = o.vel.dot(h.normal); o.vel.addScaledVector(h.normal, -2 * vn); o.vel.y = Math.min(o.vel.y, 0.5) * 0.3;
      o.pos.copy(h.point).addScaledVector(h.normal, 0.15);
      o.reach = o.dist + Math.max(4, (o.reach - o.dist) * 0.7 + 3);
      if (near(o.pos, 30)) G.audio?.play('disc_bounce', { pos: o.pos, volume: 0.6 });
      G.fx?.burst(h.point, h.normal, o.owner.color, { count: 6, speed: 3, size: 0.07, paint: false });
      return false;
    }
    G.fx?.burst(h.point, h.normal, o.owner.color, { count: 7, speed: 3, size: 0.07, paint: false });
    if (near(h.point, 25)) G.audio?.play('splat_small', { pos: h.point, volume: 0.5 });
    return true;
  }
  // a paint trail under the flight
  o.trail += o.vel.length() * dt;
  if (o.trail > W.trailEvery) { o.trail = 0; paintBelow(o.owner, o.team, o.pos, W.trailRadius * (0.8 + Math.random() * 0.4), 4); }
  return o.age > 4 || o.pos.y < PLAYER.waterY - 1.5;
}

// ---- fetch ball
function burstBall(o) {
  const W = WEAPONS.fetch, c = o.pos.clone();
  G.fx?.explosion(c, o.owner.color, W.splashRadius);
  G.audio?.play('blaster_boom', { pos: c, volume: 0.6, pitch: 1.15 });
  paintBelow(o.owner, o.team, c, W.splashPaint, 3.5);
  emit('weapon:impact', { pos: c.clone(), normal: UP.clone(), team: o.team, kind: 'blast', radius: W.splashRadius });
  areaDamage(o.owner, o.team, c, W.splashRadius, W.damageCentre, W.damageEdge, 'fetch', o.ghost, null);
}
function stepBall(o, dt) {
  const W = WEAPONS.fetch;
  o.prev.copy(o.pos);
  if (o.rest) {
    o.fuse -= dt;
    if (o.fuse < o.nextTick) { o.nextTick -= 0.12; if (near(o.pos, 20)) G.audio?.play('fetch_tick', { pos: o.pos, volume: 0.5, pitch: 1 + (W.fuse - o.fuse) }); }
    if (o.fuse <= 0) { burstBall(o); return true; }
    return false;
  }
  o.vel.y -= o.g * dt;
  o.pos.addScaledVector(o.vel, dt);
  if (o.fuse < 99) {
    o.fuse -= dt;
    if (o.fuse <= 0) { burstBall(o); return true; }
  }
  const e = segActor(o.prev, o.pos, o.team, W.ballR);
  if (e) {
    _v.copy(o.prev).lerp(o.pos, _res.t); o.pos.copy(_v);
    burstBall(o); return true;
  }
  if (G.subs?.blockShot(o.prev, o.pos, o.team, W.damageCentre) || G.specials?.shotHit(o.prev, o.pos, o.team, W.damageCentre, o.owner)) { burstBall(o); return true; }
  if (G.boss && G.boss.segHit(o.prev, o.pos, W.ballR)) { burstBall(o); return true; }
  const h = G.physics.segment(o.prev, o.pos, _hit, true);
  if (h.hit) {
    o.pos.copy(h.point).addScaledVector(h.normal, W.ballR + 0.02);
    if (near(o.pos, 30)) G.audio?.play('fetch_boing', { pos: o.pos, volume: 0.55, pitch: o.bounces > 0 ? 1 : 1.25 });
    if (o.bounces > 0) {
      o.bounces--;
      const vn = o.vel.dot(h.normal); o.vel.addScaledVector(h.normal, -1.5 * vn).multiplyScalar(0.55);
      if (o.vel.y < 1.5 && h.normal.y > 0.5) o.vel.y = Math.max(o.vel.y, 2.2);
      if (o.fuse >= 99) { o.fuse = W.fuse + 0.25; o.mark = h.normal.y > 0.5; o.markAt = h.point.clone(); }
      credit(o.owner, G.paint.splat(_v.copy(h.point).addScaledVector(h.normal, 0.1), 0.6, o.team, { seed: Math.random() }));
      return false;
    }
    o.rest = true; o.vel.set(0, 0, 0); if (o.fuse >= 99) o.fuse = W.fuse; o.nextTick = o.fuse;
    o.markAt = h.point.clone(); o.mark = h.normal.y > 0.5;
    return false;
  }
  return o.age > 6 || o.pos.y < PLAYER.waterY - 1.5;
}

// ---- bubble
function popBubble(o, harmless) {
  const W = WEAPONS.wand;
  if (near(o.pos, 30)) G.audio?.play('wand_pop', { pos: o.pos, volume: 0.6 });
  G.fx?.burst(o.pos, UP, o.owner.color, { count: 10, speed: 3, size: 0.07 });
  G.fx?.ring?.(o.pos, UP, o.owner.color, { radius: W.popRadius, life: 0.3, snap: false });
  paintBelow(o.owner, o.team, o.pos, W.popPaint, 3);
  if (!harmless) areaDamage(o.owner, o.team, o.pos.clone(), W.popRadius, W.popDamage, W.popDamage * 0.6, 'wand', o.ghost, null);
  emit('weapon:impact', { pos: o.pos.clone(), normal: UP.clone(), team: o.team, kind: 'blast', radius: W.popRadius });
}
function stepBubble(o, dt) {
  const W = WEAPONS.wand;
  o.prev.copy(o.pos);
  // launch speed bleeds into a slow drift along the throw with a gentle bob
  const k = 1 - Math.min(1, dt * 2.2);
  o.vel.x = lerp(o.drift.x, o.vel.x, k); o.vel.z = lerp(o.drift.z, o.vel.z, k);
  o.vel.y = lerp(Math.sin(o.age * 3 + o.seed * 6) * 0.35 + 0.08, o.vel.y, k);
  o.pos.addScaledVector(o.vel, dt);
  const h = G.physics.segment(o.prev, _v.copy(o.pos).addScaledVector(o.vel, 0.0001), _hit, true);
  if (h.hit) { o.pos.copy(h.point).addScaledVector(h.normal, W.bubbleR); const vn = o.vel.dot(h.normal); if (vn < 0) o.vel.addScaledVector(h.normal, -vn); o.drift.addScaledVector(h.normal, -o.drift.dot(h.normal)); }
  if (segActor(o.prev, o.pos, o.team, W.bubbleR)) { popBubble(o, false); return true; }
  if (o.age > o.life || o.hp <= 0) { popBubble(o, o.hp <= 0); return true; }
  return o.pos.y < PLAYER.waterY - 1;
}

function tickObjects(dt) {
  for (let i = OBJ.length - 1; i >= 0; i--) {
    const o = OBJ[i];
    o.age += dt;
    const done = withMute(o, () => (o.kind === 'disc' ? stepDisc(o, dt) : o.kind === 'ball' ? stepBall(o, dt) : stepBubble(o, dt)));
    if (done) kill(i);
  }
  drawObjects();
}
function drawObjects() {
  const r = ensureRender(); if (!r) return;
  let nd = 0, nb = 0, nu = 0, nr = 0;
  for (const o of OBJ) {
    const col = _c.copy(o.owner.color || _c.set(0xffffff));
    if (o.kind === 'disc' && nd < MAX) {
      _q.setFromAxisAngle(UP, o.spin);
      setInst(r.disc, nd, o.pos, _q, 1, 1, 1, col); setInst(r.discPaw, nd, o.pos, _q, 1, 1, 1, null); nd++;
    } else if (o.kind === 'ball' && nb < MAX) {
      const R0 = WEAPONS.fetch.ballR, pulse = o.fuse < 99 ? 1 + 0.18 * Math.max(0, Math.sin(o.age * 30)) : 1;
      _q.identity(); setInst(r.ball, nb, o.pos, _q, R0 * pulse, R0 * pulse, R0 * pulse, col); nb++;
      if (o.mark && o.markAt && nr < MAX) {
        const W = WEAPONS.fetch, f = clamp(1 - o.fuse / (W.fuse + 0.25), 0, 1), rr = W.splashRadius * (0.55 + 0.45 * f);
        setInst(r.ring, nr, _v.copy(o.markAt).setY(o.markAt.y + 0.06), _q, rr, 1, rr, col); nr++;
      }
    } else if (o.kind === 'bubble' && nu < MAX) {
      const W = WEAPONS.wand, s = W.bubbleR * Math.min(1, 0.4 + o.age * 3) * (1 + 0.05 * Math.sin(o.age * 9 + o.seed * 10));
      _q.identity();
      setInst(r.bubble, nu, o.pos, _q, s, s * 0.96, s, _v2.set(1, 1, 1) && _c.set(0xffffff).lerp(o.owner.color, 0.35));
      setInst(r.bubbleCore, nu, o.pos, _q, s * 0.28, s * 0.28, s * 0.28, _c.copy(o.owner.color)); nu++;
    }
  }
  r.disc.count = nd; r.discPaw.count = nd; r.ball.count = nb; r.bubble.count = nu; r.bubbleCore.count = nu; r.ring.count = nr;
  flush(r.disc, r.discPaw, r.ball, r.bubble, r.bubbleCore, r.ring);
}
function clearObjects() { OBJ.length = 0; if (R) for (const k in R) R[k].count = 0; }

// shared muzzle + aim
function muzzleAim(a, m, dir) {
  G.projectiles._muzzle(a, m);
  G.projectiles._aimFrom(a, m, dir);
  return m;
}

// ================================================================================================ Hydrant Hose
function hoseUpdate(runner, dt, inp, w) {
  const a = runner.a, k = kitOf(runner, () => ({ on: false, held: 0, tick: 0, loop: null }));
  if (inp.fire && a.ink > 0.5) {
    if (!k.on) {
      k.on = true; k.held = 0; k.tick = 0;
      if (hear(a)) {
        G.audio?.play('hose_valve', { pos: a.isLocal ? undefined : a.pos, volume: a.isLocal ? 0.55 : 0.35 });
        k.loop = G.audio?.loop('hose_jet', { pos: a.isLocal ? undefined : a.pos, volume: a.isLocal ? 0.5 : 0.32, pitch: 0.5 });
      }
    }
    k.held += dt;
    const ramp = clamp(k.held / w.rampUp, 0, 1), f = lerp(w.rampMin, 1, ramp);
    k.loop?.set({ pitch: 0.5 + 0.5 * ramp, pos: a.isLocal ? undefined : a.pos });
    a.ink = Math.max(0, a.ink - w.inkPerSecond * dt);
    a.lastFire = 0; a.fireFacing = 0.5; runner.firingT = 0.2;
    k.tick -= dt;
    let guard = 0;
    while (k.tick <= 0 && guard++ < 3) {
      k.tick += w.tick;
      const m = muzzleAim(a, _m0, _dir);
      const speed = w.projSpeed * f, range = w.range * f, straight = (range / speed) * 0.85;
      G.projectiles._ballistic(m, _dir, a.aimPoint, speed, straight, 30, 0.6, range);
      G.projectiles._spread(_dir, w.spread);
      G.projectiles.fireCustom(a, m, _dir, {
        type: 'shot', speed, damage: w.damage, straight, range, radius: w.impactRadius, size: 0.13, trailEvery: w.trailEvery, trailRadius: w.trailRadius,
        grav: 30, drag: 0.6, weaponId: 'hose', life: straight + 0.5, look: { vis: 0.1, tail0: 1.1, tailK: 1.6, wob: 0.05, wobF: 30, nose: 0.2, sats: 2 },
      });
      a.character.trigger('stream');
      if (hear(a) && Math.random() < 0.5) G.fx?.muzzle(m, _dir, a.color, 'shooter');
      emit('weapon:fire', { actor: a, weapon: 'hose', muzzle: m.clone(), dir: _dir.clone() });
    }
    if (runner.rumbleT <= 0) { runner.rumbleT = 0.12; rumble(a, 0.02, 0.12, 60); }
  } else if (k.on) {
    if (inp.fire) runner._empty();
    k.on = false; k.loop?.stop(0.12); k.loop = null;
  }
}
MAIN_KITS.hose = {
  update: hoseUpdate,
  reset(runner) { runner.kit?.loop?.stop(0.05); runner.kit = null; },
  firingPose(runner) { return !!runner.kit?.on; },
  moveSpeed(runner, w) { return runner.kit?.on ? w.moveSpeedFiring : 0; },
  spreadDeg(runner, w) { return w.spread; },
  bot: { paintPitch: -0.2 },
};

// ================================================================================================ Pointer Burst
function pointerUpdate(runner, dt, inp, w) {
  const a = runner.a, k = kitOf(runner, () => ({ left: 0, gap: 0, n: 0 }));
  if (k.left <= 0 && inp.fire && runner.cooldown <= 0) {
    if (a.ink < w.inkPerBurst) { runner._empty(); runner.cooldown = 0.2; return; }
    a.ink -= w.inkPerBurst; k.left = w.pellets; k.gap = 0; k.n = 0;
  }
  if (k.left > 0) {
    a.fireFacing = 0.5; a.lastFire = 0; runner.firingT = 0.35;
    k.gap -= dt;
    while (k.left > 0 && k.gap <= 0) {
      const m = muzzleAim(a, _m0, _dir);
      G.projectiles._ballistic(m, _dir, a.aimPoint, w.projSpeed, w.straightTime, 28, 0.8, w.range);
      G.projectiles._spread(_dir, a.grounded ? w.spread : w.spread * 2.2);
      G.projectiles.fireCustom(a, m, _dir, {
        type: 'shot', speed: w.projSpeed, damage: w.damage, straight: w.straightTime, range: w.range, radius: w.impactRadius, size: 0.13,
        trailEvery: w.trailEvery, trailRadius: w.trailRadius, grav: 28, drag: 0.8, weaponId: 'pointer', life: 1.0,
        look: { vis: 0.11, tail0: 0.6, tailK: 1.0, wob: 0.02, wobF: 20, nose: 0.4, sats: 1 },
      });
      a.character.trigger('shoot');
      if (hear(a)) { G.audio?.play('pointer_pew', { pos: a.isLocal ? undefined : m, volume: a.isLocal ? 0.55 : 0.4, pitch: 1 + k.n * 0.07 }); G.fx?.muzzle(m, _dir, a.color, 'shooter'); }
      emit('weapon:fire', { actor: a, weapon: 'pointer', muzzle: m.clone(), dir: _dir.clone() });
      if (a.isLocal) emit('recoil', { amount: 0.004 });
      k.left--; k.n++; k.gap += w.burstGap;
      if (k.left <= 0) runner.cooldown = w.cooldown;
    }
    rumble(a, 0.04, 0.12, 40);
  }
}
MAIN_KITS.pointer = {
  update: pointerUpdate,
  reset(runner) { runner.kit = null; },
  busy(runner) { return (runner.kit?.left | 0) > 0; },
  spreadDeg(runner, w) { return runner.a.grounded ? w.spread : w.spread * 2.2; },
  bot: { paintPitch: -0.14 },
};
LONG.pointer = true;

// ================================================================================================ Zoomie Disc
function throwDisc(a, m, vel, ghost = false) {
  const W = WEAPONS.disc;
  spawn({ kind: 'disc', owner: a, team: a.team, pos: m, vel, ghost, dist: 0, reach: W.range, bounces: W.ricochets, bounced: false, spin: Math.random() * 6, trail: -1.5 });
  if (hear(a)) G.audio?.play('disc_throw', { pos: a.isLocal ? undefined : m, volume: a.isLocal ? 0.6 : 0.42 });
}
function discUpdate(runner, dt, inp, w) {
  const a = runner.a;
  if (!inp.fire || runner.cooldown > 0) return;
  if (a.ink < w.inkPerShot) { runner._empty(); runner.cooldown = 0.2; return; }
  a.ink -= w.inkPerShot; a.lastFire = 0; a.fireFacing = 0.5; runner.firingT = 0.35;
  const m = muzzleAim(a, _m0, _dir);
  // the disc skims nearly level: most of the aim pitch is ignored (a little up / down for ledges)
  const hl = Math.hypot(_dir.x, _dir.z) || 1;
  const pitch = clamp(Math.atan2(_dir.y, hl), -0.18, 0.22);
  _v.set(_dir.x / hl * Math.cos(pitch), Math.sin(pitch), _dir.z / hl * Math.cos(pitch)).multiplyScalar(w.projSpeed);
  throwDisc(a, m, _v);
  netRec(a, 'disc', [r2(m.x), r2(m.y), r2(m.z), r2(_v.x), r2(_v.y), r2(_v.z)]);
  a.character.trigger('shoot');
  emit('weapon:fire', { actor: a, weapon: 'disc', muzzle: m.clone(), dir: _v.clone().normalize() });
  rumble(a, 0.12, 0.2, 60);
  runner.cooldown = w.fireInterval;
}
MAIN_KITS.disc = {
  update: discUpdate,
  reset(runner) { runner.kit = null; },
  ghost(a, d) { if (d && d.length >= 6) throwDisc(a, _v.set(d[0], d[1], d[2]), _v2.set(d[3], d[4], d[5]), true); },
  tick: tickObjects,   // (the shared object list: discs, balls and bubbles all step here, once per frame)
  clear: clearObjects,
  spreadDeg() { return 0; },
  bot: { paintPitch: -0.05 },
};

// ================================================================================================ Fetch Launcher
const BALL_G = 18;
/** launch velocity so the ball lands on `target` with an apex ≤ apexMax above the higher end */
function lobVelocity(from, target, apexMax, out) {
  const dx = target.x - from.x, dz = target.z - from.z, dh = Math.hypot(dx, dz) || 1e-3, dy = target.y - from.y;
  const H = clamp(0.8 + dh * 0.2, 1.2, apexMax) + Math.max(0, dy);
  const vy = Math.sqrt(2 * BALL_G * H);
  const disc = vy * vy - 2 * BALL_G * dy;
  const t = (vy + Math.sqrt(Math.max(0.01, disc))) / BALL_G;
  return out.set(dx / dh * (dh / t), vy, dz / dh * (dh / t));
}
function launchBall(a, m, vel, ghost = false) {
  const W = WEAPONS.fetch;
  spawn({ kind: 'ball', owner: a, team: a.team, pos: m, vel, ghost, g: BALL_G, bounces: W.bounces, fuse: 99, rest: false, nextTick: 0, mark: false, markAt: null });
  if (hear(a)) G.audio?.play('fetch_thoomp', { pos: a.isLocal ? undefined : m, volume: a.isLocal ? 0.6 : 0.42 });
}
function fetchUpdate(runner, dt, inp, w) {
  const a = runner.a;
  if (!inp.fire || runner.cooldown > 0) return;
  if (a.ink < w.inkPerShot) { runner._empty(); runner.cooldown = 0.25; return; }
  a.ink -= w.inkPerShot; a.lastFire = 0; a.fireFacing = 0.6; runner.firingT = 0.45;
  const m = muzzleAim(a, _m0, _dir);
  // target: the crosshair point, clamped to minRange … range along the aim's heading
  _v.copy(a.aimPoint);
  const hx = _v.x - m.x, hz = _v.z - m.z; let hd = Math.hypot(hx, hz);
  const hl = Math.hypot(_dir.x, _dir.z) || 1;
  if (!(hd > 0.01) || _dir.y > 0.6) { _v.set(m.x + _dir.x / hl * w.range, m.y - 1, m.z + _dir.z / hl * w.range); hd = w.range; }
  const want = clamp(hd, w.minRange, w.range);
  if (Math.abs(want - hd) > 0.01) { const s = want / Math.max(0.01, hd); _v.x = m.x + (_v.x - m.x) * s; _v.z = m.z + (_v.z - m.z) * s; if (hd > w.range) _v.y = Math.min(_v.y, m.y); }
  lobVelocity(m, _v, w.apex, _v2);
  launchBall(a, m, _v2);
  netRec(a, 'fetch', [r2(m.x), r2(m.y), r2(m.z), r2(_v2.x), r2(_v2.y), r2(_v2.z)]);
  a.character.trigger('shoot');
  emit('weapon:fire', { actor: a, weapon: 'fetch', muzzle: m.clone(), dir: _v2.clone().normalize() });
  if (a.isLocal) emit('recoil', { amount: 0.01 });
  rumble(a, 0.2, 0.3, 80);
  runner.cooldown = w.fireInterval;
}
MAIN_KITS.fetch = {
  update: fetchUpdate,
  reset(runner) { runner.kit = null; },
  ghost(a, d) { if (d && d.length >= 6) launchBall(a, _v.set(d[0], d[1], d[2]), _v2.set(d[3], d[4], d[5]), true); },
  spreadDeg() { return 0; },
  bot: {
    paintPitch: -0.3,
    // lob over cover: fire when the target is inside the arc's reach (minimum range respected by backing off a bit)
    fight(brain, ctx) {
      const { a, w, dist, move, target } = ctx;
      if (dist < w.minRange * 0.9) { move.set(a.pos.x - target.pos.x, 0, a.pos.z - target.pos.z).normalize(); }
      return dist < w.range * 1.05 && a.weaponRunner.cooldown <= 0;
    },
  },
};
LONG.fetch = true;

// ================================================================================================ Squeaky Mallet
function malletHit(a, w, slam, ghost = false) {
  const yaw = a.yaw, fx = Math.sin(yaw), fz = Math.cos(yaw);
  const c = _v.set(a.pos.x + fx * (slam ? 1.5 : 1.3), a.pos.y + 0.4, a.pos.z + fz * (slam ? 1.5 : 1.3)).clone();
  const team = a.team, wid = 'mallet';
  const doPaint = (fn) => withMute({ ghost }, fn);
  if (!slam) {
    // bonk: everyone in the frontal cone within reach
    if (!ghost) {
      for (const e of G.actors) {
        if (e.team === team || !e.alive) continue;
        const dx = e.pos.x - a.pos.x, dz = e.pos.z - a.pos.z, d = Math.hypot(dx, dz);
        if (d > w.reach + 0.35 || Math.abs(e.pos.y - a.pos.y) > 2) continue;
        const ang = Math.acos(clamp((dx * fx + dz * fz) / Math.max(0.01, d), -1, 1));
        if (d > 0.6 && ang > w.arc * DEG * 0.5) continue;
        _v2.copy(e.pos); _v2.y += 0.8; _v3.copy(a.pos); _v3.y += 0.9;
        if (!G.physics.los(_v3, _v2)) continue;
        G.projectiles.applyHit(a, e, w.swingDamage, wid);
      }
      G.specials?.areaHit(c, 1.4, w.swingDamage, team, a);
      G.boss?.splash(a, c, 1.6, w.swingDamage, w.swingDamage * 0.6, wid);
    }
    doPaint(() => paintBelow(a, team, c, w.swingPaint, 3, { stretch: _dir.set(fx, 0, fz), stretchAmt: 0.8 }));
    G.fx?.burst(c, UP, a.color, { count: 8, speed: 3.5, size: 0.08 });
    if (hear(a)) G.audio?.play('mallet_swing', { pos: a.isLocal ? undefined : c, volume: a.isLocal ? 0.6 : 0.45 });
    emit('mallet:bonk', { actor: a });
    return;
  }
  // slam: head damage + shockwave + paw print (pad + 4 toes, toes toward the facing)
  if (!ghost) {
    for (const e of G.actors) {
      if (e.team === team || !e.alive) continue;
      _v2.copy(e.pos); _v2.y += 0.6;
      if (_v2.distanceTo(c) <= w.slamRadius + 0.4) G.projectiles.applyHit(a, e, w.slamDamage, wid);
      else if (_v2.distanceTo(c) <= w.shockRadius && G.physics.los(c, _v2) && Math.abs(e.pos.y - a.pos.y) < 2.2) {
        G.projectiles.applyHit(a, e, lerp(w.shockMax, w.shockMin, clamp(_v2.distanceTo(c) / w.shockRadius, 0, 1)), wid);
      }
    }
    G.specials?.areaHit(c, w.shockRadius, w.shockMin, team, a);
    G.boss?.splash(a, c, w.shockRadius, w.slamDamage * 0.6, w.shockMin, wid);
  }
  doPaint(() => {
    paintBelow(a, team, c, w.pawSplat * 0.55, 3);
    const rx = fz, rz = -fx;   // the kid's right
    for (const [side, fwd] of [[-0.9, 0.75], [-0.33, 1.05], [0.33, 1.05], [0.9, 0.75]]) {
      _v2.set(c.x + (fx * fwd + rx * side) * w.pawSplat * 0.62, c.y, c.z + (fz * fwd + rz * side) * w.pawSplat * 0.62);
      paintBelow(a, team, _v2, w.pawSplat * 0.24, 3);
    }
  });
  G.fx?.explosion(c, a.color, w.shockRadius * 0.8);
  G.fx?.ring?.(c, UP, a.color, { radius: w.shockRadius, life: 0.4 });
  if (hear(a)) G.audio?.play('mallet_slam', { pos: a.isLocal ? undefined : c, volume: a.isLocal ? 0.8 : 0.6 });
  emit('shake', { amount: 0.25, pos: c.clone() });
  emit('weapon:impact', { pos: c.clone(), normal: UP.clone(), team, kind: 'blast', radius: w.shockRadius });
  emit('mallet:slam', { actor: a });
}
// the mallet's runner kit (the bot hooks may make it first: same shape either way)
const malletKit = (runner) => kitOf(runner, () => ({ pend: 0, pendSlam: false, ready: false, loop: null, botSlam: false }));
function malletUpdate(runner, dt, inp, w) {
  const a = runner.a, k = malletKit(runner);
  if (k.pend > 0) { k.pend -= dt; if (k.pend <= 0) malletHit(a, w, k.pendSlam); }
  if (inp.fire && runner.cooldown <= 0 && k.pend <= 0) {
    if (!runner.charging) {
      if (a.ink < w.inkPerSwing) { runner._empty(); return; }
      runner.charging = true; runner.chargeT = 0; runner.charge = 0; k.ready = false;
    }
    runner.chargeT += dt;
    runner.charge = clamp(runner.chargeT / w.slamCharge, 0, 1);
    a.fireFacing = 0.5;
    if (runner.chargeT > 0.16 && !k.loop && hear(a)) k.loop = G.audio?.loop('mallet_squeak', { pos: a.isLocal ? undefined : a.pos, volume: a.isLocal ? 0.45 : 0.3, pitch: 0.6 });
    k.loop?.set({ pitch: runner.charge, pos: a.isLocal ? undefined : a.pos });
    if (!k.ready && runner.charge >= 1 && a.ink >= w.inkPerSlam) { k.ready = true; if (hear(a)) G.audio?.play('mallet_ready', { pos: a.isLocal ? undefined : a.pos, volume: 0.5 }); rumble(a, 0.05, 0.25, 50); }
  } else if (runner.charging) {
    runner.charging = false; k.loop?.stop(0.06); k.loop = null;
    const slam = k.ready && a.ink >= w.inkPerSlam;
    a.ink = Math.max(0, a.ink - (slam ? w.inkPerSlam : w.inkPerSwing));
    a.lastFire = 0; runner.firingT = slam ? 0.55 : 0.4;
    a.character.trigger('shoot');
    k.pend = slam ? 0.16 : 0.1; k.pendSlam = slam;
    netRec(a, 'mallet', [slam ? 1 : 0]);
    emit('weapon:fire', { actor: a, weapon: 'mallet', muzzle: a.pos.clone(), dir: a.aimDir.clone() });
    runner.cooldown = slam ? 0.75 : w.swingInterval;
    runner.charge = 0; runner.chargeT = 0; k.ready = false;
    rumble(a, slam ? 0.4 : 0.15, slam ? 0.5 : 0.25, slam ? 160 : 70);
  }
}
MAIN_KITS.mallet = {
  update: malletUpdate,
  reset(runner) { runner.kit?.loop?.stop(0.05); runner.kit = null; },
  ghost(a, d) { setTimeout(() => { if (a.alive !== false) malletHit(a, WEAPONS.mallet, !!(d && d[0]), true); }, d && d[0] ? 160 : 100); },
  busy(runner) { return (runner.kit?.pend || 0) > 0; },
  moveSpeed(runner, w) { return runner.charging ? lerp(PLAYER.runSpeed * 0.85, w.moveSpeedCharging, clamp(runner.chargeT / w.slamCharge, 0, 1)) : runner.firingT > 0 ? w.moveSpeedFiring : 0; },
  spreadDeg() { return 0; },
  bot: {
    melee: true, paintPitch: -0.35,
    fight(brain, ctx) {
      const { a, w, dist } = ctx, wr = a.weaponRunner, k = malletKit(wr);
      if (!wr.charging) { if (wr.cooldown > 0 || (k.pend || 0) > 0 || dist > w.reach + 1.2) return false; k.botSlam = dist < 2.6 && Math.random() < 0.35; return true; }
      return k.botSlam ? wr.charge < 1 : wr.chargeT < 0.05;
    },
    paint(brain, ctx) {
      const { a, needPaint, inkFrac, wantMove } = ctx, wr = a.weaponRunner, k = malletKit(wr);
      if (wr.charging) return k.botSlam ? wr.charge < 1 : wr.chargeT < 0.05;
      if (!(needPaint && inkFrac > 0.15 && wr.cooldown <= 0 && wantMove)) return false;
      k.botSlam = Math.random() < 0.25; return true;
    },
  },
};
MELEE.mallet = true;

// ================================================================================================ Suds Wand
function blowBubble(a, m, vel, ghost = false) {
  const W = WEAPONS.wand;
  let mine = 0, oldest = -1, oa = -1;
  for (let i = 0; i < OBJ.length; i++) { const o = OBJ[i]; if (o.kind === 'bubble' && o.owner === a && !o.dead) { mine++; if (o.age > oa) { oa = o.age; oldest = i; } } }
  if (mine >= W.maxBubbles && oldest >= 0) { const o = OBJ[oldest]; withMute(o, () => popBubble(o, false)); kill(oldest); }
  const hl = Math.hypot(vel.x, vel.z) || 1;
  spawn({ kind: 'bubble', owner: a, team: a.team, pos: m, vel, ghost, life: W.life * (0.9 + Math.random() * 0.2), hp: W.bubbleHp, seed: Math.random(),
    drift: new THREE.Vector3(vel.x / hl * W.drift * 0.35, 0, vel.z / hl * W.drift * 0.35) });
}
function wandUpdate(runner, dt, inp, w) {
  const a = runner.a;
  if (!inp.fire || runner.cooldown > 0) return;
  if (a.ink < w.inkPerBubble) { runner._empty(); runner.cooldown = 0.2; return; }
  a.ink -= w.inkPerBubble; a.lastFire = 0; a.fireFacing = 0.5; runner.firingT = 0.35;
  const m = muzzleAim(a, _m0, _dir);
  G.projectiles._spread(_dir, 7);
  _v.copy(_dir).multiplyScalar(w.launchSpeed * (0.85 + Math.random() * 0.3)); _v.y += 0.6;
  blowBubble(a, m, _v);
  netRec(a, 'wand', [r2(m.x), r2(m.y), r2(m.z), r2(_v.x), r2(_v.y), r2(_v.z)]);
  a.character.trigger('shoot');
  if (hear(a)) G.audio?.play('wand_blow', { pos: a.isLocal ? undefined : m, volume: a.isLocal ? 0.5 : 0.35 });
  emit('weapon:fire', { actor: a, weapon: 'wand', muzzle: m.clone(), dir: _dir.clone() });
  runner.cooldown = w.fireInterval;
}
MAIN_KITS.wand = {
  update: wandUpdate,
  reset(runner) { runner.kit = null; },
  ghost(a, d) { if (d && d.length >= 6) blowBubble(a, _v.set(d[0], d[1], d[2]), _v2.set(d[3], d[4], d[5]), true); },
  spreadDeg() { return 7; },
  // enemy shots pop bubbles (they soak the round): the segment prev → pos passing within a bubble's radius
  blockShot(prev, pos, team, dmg) {
    const W = WEAPONS.wand;
    for (const o of OBJ) {
      if (o.kind !== 'bubble' || o.team === team || o.hp <= 0) continue;
      if (Math.abs(o.pos.x - pos.x) > 3 || Math.abs(o.pos.z - pos.z) > 3) continue;
      _v.copy(pos).sub(prev); const L2 = _v.lengthSq();
      const t = L2 > 1e-8 ? clamp(_v2.copy(o.pos).sub(prev).dot(_v) / L2, 0, 1) : 0;
      _v3.copy(prev).addScaledVector(_v, t);
      if (_v3.distanceTo(o.pos) < W.bubbleR + 0.12) { o.hp -= dmg; return true; }
    }
    return false;
  },
  bot: { paintPitch: -0.1 },
};

// debug handle for page tests (tools/play.mjs scripts read the live objects)
export const EXPANSION_DEBUG = { objects: OBJ };
