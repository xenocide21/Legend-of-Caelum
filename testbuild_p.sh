#!/bin/bash
# testbuild_p.sh "map,u,v,dir" out.gbc "flags" tag   -- parallel-safe testbuild (own main object)
cd "$(dirname "$0")"
LCC=/home/claude/tools/gbdk/bin/lcc
T=$4
$LCC -Wa-l -Wf--opt-code-size -Wf--max-allocs-per-node10000 -DTEST_START="$1" $3 -c -o build/mt_$T.o src/main.c 2>/dev/null
NB=$(python3 -c "import os;print(os.path.getsize('caelum.gbc')//16384)")
objs=$(ls build/*.o | grep -v '/main.o$' | grep -v '/main_t' | grep -v '/mt_')
$LCC -Wm-yC -Wm-yn"CAELUM" -Wl-yt0x1B -Wl-yo$NB -Wl-ya1 -o "$2" $objs build/mt_$T.o 2>/dev/null
rm -f build/mt_$T.o
