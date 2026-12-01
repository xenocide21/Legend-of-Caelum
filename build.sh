#!/bin/bash
# Build Legend of Caelum: assets -> C -> caelum.gbc
set -e
cd "$(dirname "$0")"
LCC=${LCC:-/home/claude/tools/gbdk/bin/lcc}
python3 tools/build_assets.py
rm -rf build && mkdir -p build
$LCC -Wa-l -Wf--opt-code-size -Wf--max-allocs-per-node10000 -c -o build/main.o src/main.c
$LCC -c -o build/assets.o src/gen/assets.c
LAST=$(grep -oP '#define LAST_BANK \K[0-9]+' src/gen/assets.h)
for f in src/gen/bank*.c; do
  b=$(basename "$f" .c); b=$((10#${b#bank}))
  $LCC -Wf-bo$b -c -o build/bank$b.o "$f"
done
$LCC -Wf-bo$((LAST+1)) -c -o build/meta.o src/gen/meta.c   # per-map palettes, actors, events, names
BB=$((LAST+2))   # battle engine + its data share one bank
BG=$((LAST+3))   # battle tiles
BGB=$((LAST+9))   # battle backdrops + the XP table (own bank)
BU=$((LAST+4))   # banked UI code (title, dialog, status, game over)
$LCC -Wf-bo$BB -Wf--opt-code-size -DBATTLE_GFX_BANK=$BG -DBATTLE_DATA_BANK=$((LAST+12)) -DBATTLE_EN_BANK=$((LAST+14)) -DBATTLE_BG_BANK=$BGB -c -o build/battle.o src/battle.c
$LCC -Wf-bo$BB -c -o build/battle_data.o src/gen/battle_data.c
$LCC -Wf-bo$BG -c -o build/battle_gfx.o src/gen/battle_gfx.c
$LCC -Wf-bo$((LAST+11)) -c -o build/events.o src/gen/events.c   # event rows (own bank)
BDL=$((LAST+10))   # dialogue text (own bank, copied to RAM when shown)
$LCC -Wf-bo$BU -Wf--opt-code-size -DDLG_BANK=$BDL -DDLG2_BANK=$((LAST+13)) -c -o build/ui.o src/ui.c
$LCC -Wf-bo$BU -c -o build/uipal.o src/gen/uipal.c
$LCC -Wf-bo$BDL -c -o build/dialogs.o src/gen/dialogs.c
$LCC -Wf-bo$((LAST+13)) -c -o build/dialogs2.o src/gen/dialogs2.c    # dialogue text, second half
$LCC -Wf-bo$((LAST+14)) -c -o build/battle_en.o src/gen/battle_en.c    # enemy battle art
$LCC -Wf-bo$((LAST+12)) -c -o build/battle_dat.o src/gen/battle_dat.c   # battle name / stat tables
BM=$((LAST+5))   # banked menus: items, equip, shops, inn, saves
$LCC -Wf-bo$BM -Wf--opt-code-size -c -o build/menu.o src/menu.c
$LCC -Wf-bo$BM -c -o build/menu_data.o src/gen/menu_data.c
BA=$((LAST+7))   # banked actor AI
$LCC -Wf-bo$BA -Wf--opt-code-size -DBATTLE_DATA_BANK=$((LAST+12)) -c -o build/ai.o src/ai.c
BD=$((LAST+6))   # banked dungeon screens (minimap)
$LCC -Wf-bo$BD -Wf--opt-code-size -c -o build/dungeon.o src/dungeon.c
$LCC -Wf-bo$BGB -c -o build/battle_bg.o src/gen/battle_bg.c
BMU=$((LAST+8))   # music driver + songs
$LCC -Wf-bo$BMU -Wf--opt-code-size -c -o build/music.o src/music.c
$LCC -Wf-bo$BMU -c -o build/music_data.o src/gen/music_data.c
NB=2; while [ $NB -le $((LAST+14)) ]; do NB=$((NB*2)); done
$LCC -Wm-yC -Wm-yn"CAELUM" -Wl-yt0x1B -Wl-yo$NB -Wl-ya1 -Wl-m -o caelum.gbc build/*.o
/home/claude/tools/gbdk/bin/romusage caelum.gbc -g 2>/dev/null | head -20 || true
ls -l caelum.gbc
