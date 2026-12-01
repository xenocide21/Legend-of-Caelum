#!/bin/bash
# testbuild.sh "map,u,v,dir" out.gbc  -- ROM that skips straight to a spot (for scripted tests)
cd "$(dirname "$0")"
LCC=/home/claude/tools/gbdk/bin/lcc
$LCC -Wa-l -Wf--opt-code-size -Wf--max-allocs-per-node10000 -DTEST_START="$1" $3 -c -o build/main_t.o src/main.c 2>/dev/null
NB=$(python3 -c "import os;print(os.path.getsize('caelum.gbc')//16384)")
objs=$(ls build/*.o | grep -v '/main.o$')
$LCC -Wm-yC -Wm-yn"CAELUM" -Wl-yt0x1B -Wl-yo$NB -Wl-ya1 -o "$2" $objs 2>/dev/null
rm -f build/main_t.o
