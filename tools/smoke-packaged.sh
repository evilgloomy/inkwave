#!/bin/bash
cd "$(dirname "$0")/.."; OUT=${OUT:-/tmp/inkwave-smoke}; mkdir -p "$OUT"; rm -rf "$OUT/ud"
xvfb-run -a -s "-screen 0 1280x720x24" dist/desktop/linux-unpacked/inkwave --no-sandbox --user-data-dir=$OUT/ud --remote-debugging-port=9333 --use-angle=swiftshader --enable-unsafe-swiftshader --disable-renderer-backgrounding --disable-background-timer-throttling --disable-backgrounding-occluded-windows > "$OUT/app.log" 2>&1 &
APP=$!
timeout 900 node --experimental-websocket tools/smoke-packaged.mjs 9333 > "$OUT/smoke.log" 2>&1
echo "CDP_EXIT=$?" >> "$OUT/smoke.log"
kill $APP 2>/dev/null; sleep 2; pkill -P $APP 2>/dev/null; echo SMOKE_DONE >> "$OUT/smoke.log"
