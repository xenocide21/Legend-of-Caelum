#!/bin/bash
# Smoke test of the REAL ROM (no debug start). Run this before shipping a build.
# New Game must open on the Brightwater plaza: a screen dominated by brown stone, not forest green.
ROM=${1:-caelum.gbc}
RUN=${MGRUN:-/home/claude/tools/mgrun}
rm -f /tmp/smoke.sav
printf '90 -\n5 T\n80 -\n5 T\n260 -\nshot smoke\n' > /tmp/smoke.txt
$RUN "$ROM" /tmp/smoke.txt /tmp/ /tmp/smoke.sav > /dev/null 2>&1
python3 - <<'PY'
from PIL import Image
im = Image.open('/tmp/smoke.ppm').convert('RGB').crop((0, 0, 160, 112))     # map area above the banner
px = list(im.getdata())
brown = sum(1 for r, g, b in px if r > g + 8 and r > b + 20) / len(px)
ok = brown > 0.25
print('SMOKE', ('PASS' if ok else 'FAIL') + f': {brown:.0%} of the first screen is plaza stone (needs > 25%); screenshot /tmp/smoke.ppm')
raise SystemExit(0 if ok else 1)
PY
