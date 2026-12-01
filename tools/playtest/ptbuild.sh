#!/bin/bash
# ptbuild.sh out.gbc "main flags" "battle flags" -- builds a playtest ROM (compiles ai/battle/menu with test flags; run ./build.sh afterwards to restore)
cd "$(dirname "$0")"
LCC=/home/claude/tools/gbdk/bin/lcc
LAST=$(grep -oP '#define LAST_BANK \K[0-9]+' src/gen/assets.h)
$LCC -Wf-bo$((LAST+2)) -Wf--opt-code-size $3 -DBATTLE_GFX_BANK=$((LAST+3)) -DBATTLE_DATA_BANK=$((LAST+12)) -DBATTLE_EN_BANK=$((LAST+14)) -DBATTLE_BG_BANK=$((LAST+9)) -c -o build/battle.o src/battle.c 2>&1 | grep -i "error"
$LCC -Wf-bo$((LAST+7)) -Wf--opt-code-size -DTEST_RESULT -DBATTLE_DATA_BANK=$((LAST+12)) -c -o build/ai.o src/ai.c 2>&1 | grep -i error
$LCC -Wf-bo$((LAST+5)) -Wf--opt-code-size -c -o build/menu.o src/menu.c 2>&1 | grep -i error
./testbuild.sh "$4" "$1" "$2" 2>&1 | grep -i overflow
