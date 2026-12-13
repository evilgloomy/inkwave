#!/bin/bash
# usage: tools/expansion/geomcheck.sh <out.json> [port]   — dumps every stage's gameplay geometry (see geomdump.js)
cd "$(dirname "$0")/../.."
OUT="$1"; PORT="${2:-8490}"
STEPS=$(mktemp)
IDS="tidewater kelpline halyard saltpan crossmarket lockgate terraces harbour rainline cargo"
{ echo '[{"until":"window.__inkwave && __inkwave.menus && __inkwave.menus.current"},{"wait":1500},{"eval":"window.__geom={};1"}'
  for id in $IDS; do for mode in turf zones; do
    echo ",{\"eval\":\"(async()=>{const m=await import('/tools/expansion/geomdump.js');Object.assign(window.__geom,await m.geomDump(['$mode'],'$id'));return '$id/$mode'})()\",\"log\":\"built\"}"
  done; done
  echo ',{"eval":"\"GEOM>\"+JSON.stringify(window.__geom)","log":"geom"}]'; } > "$STEPS"
CHROME_EXTRA_ARGS="--use-angle=swiftshader --enable-unsafe-swiftshader" node tools/play.mjs "http://localhost:${PORT}/?quality=low&skin=shiba" "$STEPS" --w 640 --h 360 --timeout 120000 > "$OUT.log" 2>&1
python3 - "$OUT" <<'P'
import sys,json,re
t=open(sys.argv[1]+'.log').read(); m=re.search(r'GEOM>(\{.*\})',t)
if not m: print('NO DUMP'); sys.exit(1)
d=json.loads(m.group(1)); json.dump(d,open(sys.argv[1],'w'),indent=0,sort_keys=True); print('dumped',len(d),'stage/modes')
P
