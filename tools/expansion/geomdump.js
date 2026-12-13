// Gameplay-geometry fingerprint of every stage (Part B "maps restyle" guard): colliders, flags, spawns, bounds, zones,
// paint faces, nav graph. Run in the game page (tools/expansion/geomcheck.sh); a restyle must leave it byte-identical.
export async function geomDump(modes = ['turf', 'zones'], only = null) {
  const G = (await import('/src/core/ctx.js')).G;
  const { MAPS } = await import('/src/config.js');
  const game = window.__inkwave;
  const r2 = (v) => Math.round(v * 1000) / 1000;
  const out = {};
  for (const map of MAPS) {
    if (only && map.id !== only) continue;
    for (const mode of modes) {
      await game._buildWorld(map, mode);
      const L = G.level;
      const blocks = L.blocks.map((b) => [r2(b.center.x), r2(b.center.y), r2(b.center.z), r2(b.half.x), r2(b.half.y), r2(b.half.z),
        r2(b.axes[0].x), r2(b.axes[0].z), b.solid ? 1 : 0, b.grate ? 1 : 0, b.roof ? 1 : 0, b.rail ? 1 : 0, b.perch ? 1 : 0, b.paint ? 1 : 0, b.noNav ? 1 : 0, b.hidden ? 1 : 0].join(','));
      const nav = G.nav ? (G.nav.nodes || G.nav.points || []).length : -1;
      out[`${map.id}/${mode}`] = {
        layoutHash: L.layoutHash, blocks, faces: L.faces.length,
        spawnPads: L.spawnPads.map((p) => [r2(p.x), r2(p.y), r2(p.z)]), spawnBarrier: L.spawnBarrier, bounds: L.bounds,
        zones: L.layout.zones ? JSON.stringify(L.layout.zones) : null, nav, paintSize: G.paint ? G.paint.size : null,
      };
    }
  }
  return out;
}
