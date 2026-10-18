// Dump the heroine rig (bone names in order, parents, rest positions in kid space) for the Blender authoring scripts.
// usage: node tools/hifi/dump-rig.mjs chloe > tools/hifi/rig-chloe.json
import { BONE_NAMES, BONE_PARENT, getRestPositions } from '../../src/game/character-geo.js';
import { heroRest } from '../../src/game/heroine-geo.js';
const hero = process.argv[2] || 'chloe';
const rest = { ...getRestPositions({}) };
for (const [n, p] of Object.entries(heroRest(hero))) rest[n] = p;
const out = { hero, bones: BONE_NAMES.map((n) => ({ name: n, parent: BONE_PARENT[n] || null, rest: [rest[n].x, rest[n].y, rest[n].z].map((v) => +v.toFixed(5)) })) };
process.stdout.write(JSON.stringify(out, null, 1));
