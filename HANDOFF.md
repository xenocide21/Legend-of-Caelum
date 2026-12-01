# Legend of Caelum: developer handoff notes (as of v0.5b, start-position fix)

Design bible (story, classes, dungeons, roadmap): https://claude.ai/artifact/DeN95coRKkvQ3SJo2Zfarc
## Where we are
v0.5 is being delivered in drops. **Done:** v0.5a (solo start, variable party, scenes, Thornwood, Wren) and **v0.5b (Hollowroot Barrow: 3 floors, small keys, gates, map/compass minimap, rest points, skeleton/bat/Barrow Wight, Sun Sigil I).**
- **v0.5c (next):** the steed (the horse Comet, won at the Meadowmere ranch after Sun Sigil I), Meadowmere town, Elexa's recruit scene (party slot 2; Aurelie is slot 3, recruited later), the first music (hUGEDriver) and any polish.
- Bank 0 has ~560 bytes free. Free more before big engine additions by moving code to banked files (see traps 2-3).

## Toolchain and testing
- GBDK-2020 4.3 at `/home/claude/tools/gbdk` (download the linux64 release if the workspace was reset). Python needs numpy and Pillow.
- `./build.sh` runs the asset tools and produces `caelum.gbc`.
- `./testbuild.sh "map,u,v,dir" out.gbc [-DTEST_PARTY]` makes a ROM that starts at that spot after New Game (a third argument takes defines: `-DTEST_PARTY` = all four heroes recruited, `-DTEST_STRONG` = level 14, `-DTEST_KEYS` = 2 small keys + dungeon map, compass and boss key, `-DTEST_NOMOBS` = no mobs except the boss). It must be built with the same size flags as `build.sh`, which the script now does; if bank 0 is over 16 KB the test ROM shows a blank white screen.
- A test run should wait about 260 frames after `5 T` before sending input (the title menu and map fade take a while). If a previous run left a `.sav` file, delete it or the title screen will show New Game / Continue.
- Headless mGBA runner: `/home/claude/tools/mgrun ROM script outprefix save.sav`.
  - Script lines: `N KEYS` holds keys for N frames (A B S=select T=start U D L R, `-` = none), `shot name` saves a screenshot, `dump addr len seg file` dumps memory.
  - Screenshots are 256x224; crop to (0,0,160,144).
  - To rebuild the runner: `sudo apt-get install libmgba-dev`, then `gcc -O2 mgrun.c -o mgrun -lmgba`.
- Every test run starts at the title screen: send `90 -`, then `5 T`, then wait about 200 frames for the map to fade in before sending input.

## Before you ship any build
Run `./smoke.sh` (the REAL ROM, no `testbuild.sh` start). Debug builds skip New Game's start-position code, which is how v0.5b shipped with a bad start. Also play the real boot path by hand in the emulator for a minute if anything about banking or maps changed. Known perf item: walking in Brightwater runs at about half speed (~16 frames/step instead of 8) because of the many actors on screen.

## Traps (these each cost time)
1. **SDCC bug:** `(uint16_t)byteVar << k` loses the high byte. Use `x = byteVar; x *= 32u;`, or shift a 16-bit variable.
2. **Bank 0 has about 1 KB free.** Put new code in banked files (`ui.c`, `menu.c`, `battle.c`, or a new one compiled with `-Wf-boN` and functions marked `BANKED`). Add the new bank in `build.sh` (banks are numbered from `LAST`).
3. **Banked code can't `SWITCH_ROM` away from its own bank** (it would stop executing its own code); read other banks' data through a bank-0 helper (e.g. `map_cell()` in main.c). Bank-0 helpers that switch banks now restore the bank themselves (`fetch_cell`, `logic_at`), so banked code may call `draw_all`, `update_prio`, `actor_try`, `actor_move` and `map_cell`. Still unsafe from banked code: `load_map`, `reload_map_gfx`, `spawn_actors` (`fetch_cell`, `logic_at`, `load_map`, `reload_map_gfx`, `spawn_actors`). When you return into banked code, the wrong bank is mapped and it crashes.
   - Safe to call from banked code: the `win_*` text helpers, `fade`, `apply_pal`, `read_keys`, `rnd`, and the `bank_bkg_data`/`bank_sprite_data`/`bank_bkg_tiles` loaders (these save and restore the bank).
   - Pattern: banked UI returns a result code, and bank 0 does the map loading.
4. **Const data in one bank can't be read from code running in another bank.** Pass RAM copies instead (`menu.c` `say()` copies strings to `dbuf`). Map metadata lives in META_BANK and gets copied to RAM on load (`types_ram`, `events_ram`, `map_name`).
5. **Tile budget per map:** 432 BG tiles (bank 1 tiles 176-255 hold the font). Brightwater uses 426, so add new art carefully or give each area its own tileset. Each 8x8 cell picks one of 7 palettes, so props are coloured to suit their map's palettes.
6. **Prop palettes** (TREE, MOUNT, HOUSE, FURN, CLOTH, METAL) have colour 0 = the ground colour. Ground pixels in prop cells map to colour 0, which is what makes walk-behind (the BG priority bit) pixel-exact.
7. **Sprite palettes:**

   | Palette | Used for |
   | --- | --- |
   | 0, 1 | Caelum's two layers |
   | 2 | Level plates, or the save crystal in towns (from `opal[0..3]` per map) |
   | 3 | Chest |
   | 4-7 | The map's four actor types |

   Sprite tiles: bank 0 tiles 0-95 = hero, 96-99 = plate, 100-115 = chest and crystal. VRAM bank 1 tiles 0-127 = the current map's actor types (the battle screen overwrites them, then they're reloaded).
8. **Window text attribute is 0x8F:** palette 7, VRAM bank 1, and the priority bit so text covers sprites. Battle UI uses the same attribute.
10. **`maps[]` lives in the META bank**: never read it from bank-0 code without `SWITCH_ROM(META_BANK)` first (load_map does this; pass `u = 0xFF` to start at the map's own start tile).
10b. **Party size:** `party_n` (1-4) is the number of recruited heroes; `party[]` always holds all four hero slots in recruit order (Caelum, Wren, Elexa, Aurelie). `recruit(i)` (menu.c) brings slot `i` in at the leader's level via `hero_catchup()` (battle.c). Loops over the party use `party_n`, not `NPARTY`. Story flags are the `story[8]` bit array (`STORY_GET/SET`, flag ids in game.h like `ST_WREN`); they are saved and checkpointed.
11. **Scenes:** an event of type 4 (`m.scene(tiles, flag, ops)` in the builder) holds a short byte script in its 25-char text field. Ops (all arguments stored +1 so no byte is 0): 1 TEXT id, 2 FACE actor dir, 3 MOVE actor dir n, 4 WAIT n, 5 JOIN hero, 6 REMOVE actor, 7 SETFLAG bit. Actors are referenced by their spawn index in the map. `scene_run()` in main.c interprets it. An NPC type can vanish once a story flag is set (the builder's `HIDE_FLAG`, stored in `ActorType.enemy`).
12. **Tall trees hide the hero** if one stands on the tile in front of a path tile (`(u+1, v-1)`). Keep those tiles tree-free on narrow paths.
9. **Maps** are drawn in Python (`build_assets.py`, `interiors.py`).
   - `n` must be 16, 32 or 64.
   - Diamond (u,v): u runs to the SE, v to the NE. The D-pad is rotated: Up = NE.
   - Events use 4 bits, so at most 15 per map. Event types: 1 warp, 2 sign, 3 save.
   - Spawn `data` codes: below 100 = dialog index; 100/101 = shop; 110 = inn; 111 = Ivo heal.
   - Map ids: 0 Brightwater, 1 overworld, 2-5 town interiors (inn, smithy, store, chapel), 6 Thornwood, 7-9 Hollowroot Barrow B1-B3. `cur_map >= 7` means "in a dungeon" (SELECT map, crystal heals, keys line in the menu).

13. **Dungeons** (`tools/dungeon.py`): a floor is a list of room/corridor rectangles on a 32x32 grid; walls are generated as stone-cube props (tall if they face the viewer and have no floor behind them, low otherwise). Stairs are 2-tile warp events. Gate cubes are actors (`door`/`bdoor`, kind K_DOOR) whose id is a bit in `chest_flags` (bits 0-15 chests, 16-31 gates; 16-23 take a small key, 24+ the boss key). Chest contents: `chests[]` in actors.py: `(gp, item, count, text)`; item `0xF0` = small key (`dkeys`, which is `story[1]`), `0xF1` map, `0xF2` compass, `0xF3` boss key (story bits `ST_MAP`, `ST_COMPASS`, `ST_BKEY`, which are per dungeon: reuse them for the next dungeon only after resetting them when you enter it). Chest texts are in the dialog table at `DLG_CHEST0 + chest id`.
14. **Dungeon sprite budget:** a map's actor sprites (VRAM bank 1 tiles 0-127) must total <= 128 tiles. A gate cube is 24, skeleton 32, bat 16, Wight 64. B3 therefore has no bats.
15. **Battle art** is loaded per fight (tiles for just the enemies present); each enemy is up to 8 rows tall. Add enemies in `battle_assets.py` (name list), `actors.py` (`TYPES`, `ENEMY_ID`, frames) and the `ED[]` table in `battle.c`.

## Code map
| File | Contents |
| --- | --- |
| `src/main.c` | Bank 0 map engine: streaming, actors/AI, walk-behind, HUD and plates, events, battle transition, checkpoint |
| `src/battle.c` + `gen/battle_data.c` | Battle engine and its tables |
| `gen/battle_gfx.c` | Battle art (its own bank) |
| `src/ui.c` | Title, dialog box, Game Over, battle intro, scene interpreter |
| `src/dungeon.c` | Dungeon minimap (SELECT) |
| `src/menu.c` | Item/equipment database, shops, inn, party menu, saves (battery RAM at 0xA000 + slot*0x200, with a checksum) |
| `tools/build_assets.py` | Maps, tiles, font, title, and the generated C files |
| `tools/actors.py` | NPC/mob art, dialog text, chests |
| `tools/battle_assets.py` | Battle art and the XP table |
| `tools/interiors.py` | The rooms |

## Known polish items
- Smithy armor stands look pale where they overlap the wall (palette limit).
- The ROM is 1 MB because each map uses its own banks; packing them would shrink it.
- Character renaming (8 letters/hyphen) hasn't been built yet.
- Water and crystal shimmer would be a nice touch.
- The dungeon minimap shows a 20x17-cell area around the hero; scrolling it with the D-pad would be nicer. It takes about a second to draw.
- Dungeon `darkness`/brazier puzzle from the design doc isn't built; the Lantern field tool doesn't exist yet.
- Barrow Wight's `Chill Touch` is the only special; a second phase or minions could make it more of a fight.

## v0.5c additions
- Maps: 10 = Meadowmere (ranch town), 11 = Elexa's tower. AI moved to src/ai.c (banked).
- recruit(cls) is by class (order-independent); party order = recruit order.
- Walk-behind uses occ_cell[]/pr_mark[] with gen counter; chunk-pointer cache in fetch_cell.
- Logic bit1 = forest (blocks mounted hero). Steed: ST_STEED(6), B toggles on overworld (map 1), mount tiles in MOUNT_BANK overwrite hero tiles 0-95, mounted movement 2x.
- IN_DUNGEON macro gates keys line, crystal healing, SELECT map.
- Test flags: TEST_PARTY, TEST_STRONG, TEST_KEYS, TEST_NOMOBS, TEST_PROF, TEST_ELEXA, TEST_WIGHT, TEST_STEED. testbuild ROMs still show the title: press A twice in the script.
- Music NOT done yet (planned v0.5d: VBL ISR driver, 4 channels, songs from Python notation).
- ./smoke.sh must pass before every delivery.

## v0.5d additions
- **Portraits**: tools/portraits.py draws 24x24 (3x3 tiles) per class; loaded in VRAM bank 1 tiles 128-163 by menu.c (load_portrait/show_portrait) while the full-screen menu is open, palettes 0-3 borrowed. menu_closed() (main.c) reloads map tiles if the map has >384 tiles (Brightwater) and restores palettes. Status screen shows slot-0 portrait.
- **Opening story**: tools/story.py paints 5 cards (art + baked 5x7-font text, 7 art palettes + 1 text palette). StoryPage table in assets.h; intro_scene() in ui.c, A = next, START = skip. Skipped under TEST_START unless -DTEST_INTRO. smoke.sh presses START to skip it.
- **Music**: tools/music.py compiles songs (bars of "Note:ticks", 16 ticks/bar; chords auto-generate arpeggio + bass; drum step strings) into src/gen/music_data.[ch]; src/music.c is the driver (own ROM bank, built last in build.sh). main.c music_vbl() is the VBlank ISR (switches to the music bank, calls music_tick, restores). API: music_play(id), music_stop(), music_for_map(map). Song ids SONG_* in music_data.h. Hooks: title, intro, load_map, battle start (boss/normal), victory fanfare, game over, battle end.
- Channels: 0 pulse lead, 1 pulse harmony, 2 wave bass, 3 noise drums. NR50=0x66 (0x77 clipped in mGBA).
- Test hooks: TEST_SONG=n plays a song after TEST_START; TEST_FIGHT=enemyid forces a battle; TEST_TWO/TEST_ONE recruit Wren/Elexa; TEST_XP=n gives xp.
- tools/mgrun now records audio: script line `audio file.raw` (s16le stereo 32768 Hz). NOTE: do not call core->loadConfig (it zeroes the audio). Analyse with a FFT.
- Cartridge: header says MBC5+RAM+battery, 1 RAM bank (-Wl-ya1). ROM is 1 MB now; build.sh picks the next power of two (up to 8 MB). For 128 KB SRAM use -Wl-ya16 and bank RAM with SWITCH_RAM.

## v0.6a additions (Sunken Bell Mines, battle themes, sound effects)
- **Maps 12-15 = Sunken Bell Mines B1-B4** (tools/mines.py; entrance on the overworld south of the Barrow road, icon `make_mine_icon`, `MINE_OW`). `IN_DUNGEON` covers maps 7-9 and 12-15. Dungeon 2 keeps its own flags via `DB` (= 16 when cur_map >= 12): `ST_MAP/ST_COMPASS/ST_BKEY` become story bits 17-19 and `dkeys` is `story[3]`; `ST_PICK` = 20 (Pickaxe), `ST_GOLEM` = 22 (Sun Sigil II).
- **Gate ids** (bits in `chest_flags[16]`): chests use ids 0-63 (`chests[]` index), small-key doors 64-71 and 80-87 (Barrow 64/65, Mines 80/81/82), boss doors 72 (Barrow) and 73 (Mines), cracked walls 88-95 (`crack` actor, needs the Pickaxe: chest item 0xF4). `open_gate()` derives the class from the id.
- Mines terrain: `T_RAILU/T_RAILV` floor tiles (rails), area `'mine'` colours `DG.MFLOOR/MWALLP`. The `crack` cube takes a free actor palette slot (builder `nslots`).
- **Iron Golem** = enemy id 7 (`E_GOLEM`, ED[7]); any K_MOB with enemy >= E_WIGHT is a boss (no fleeing, boss music). Quake Stomp hits the whole party. Boss dialogs: 33 intro, 34 defeat; 31/32 are the cracked-wall texts.
- **Save format**: chest/gate flags grew to 128 bits. Saves from <= v0.5d still load (the extension block after `sum` is absent; old gate bits 16-31 migrate to ids 64-79).
- **Battle backdrops**: tools/battle_themes.py paints forest (1), crypt (2) and mine (3); theme 0 is the meadow. `theme_of(cur_map)` in battle.c picks one. Each theme is limited to 96 tiles (enemy art follows in VRAM). Enemy palette colour 0 is the theme floor colour (`bt_floor`). Backdrop map/attr tables live in the gfx bank and are read with `bank_read()`.
- **Sound effects**: `sfx_play(SFX_*)` (music.c). One effect at a time on pulse 2 or noise; the music channel it uses is muted while it plays. Defined in tools/music.py `SFX` (steps: channel, duty, envelope, start Hz/NR43, slide, frames). `UI_SFX()` in menus and battle menus.
- `battle()` moved from main.c to ai.c (bank-0 space). Battle bank is at 97%: move data out before adding more.
- Not built yet from the design bible for dungeon 2: the minecart track switches (rails are decorative for now), Saint Ivo's Abbey scene, the road-to-the-coast unlock.
- New test flags: TEST_PICK, TEST_KEYS2 (keys/map/compass/boss key for the current dungeon after TEST_START), TEST_SFX=n, TEST_SONG=n.

## v0.6b additions (track switches, Saint Ivo's Abbey)
- **New event types**: 5 = minecart station (`map` = story flag bit, `u,v,dir` = destination when the flag is clear, `text[0..1]` = destination + 1 when it is set; flag 63 = never; reloads the same map at the destination via load_map), 6 = track-switch lever (stepping on it flips story bit `map`; `text[0..12]` banner when off, `text[13..]` when on). Builder: `m.event(u, v, {'type': 'cart', 'flag', 'to', 'dir', 'alt'})` and `{'type': 'lever', 'flag', 'off', 'on'}`. Destination tiles must not be event tiles. Lever flag 32 = `story[4]` bit 0 (Mines B3).
- **Mines B3** is now the cart puzzle: west platform, east platform across a chasm, an island with a chest; the lever picks east or island.
- **Saint Ivo's Abbey = map 16** (`interiors.abbey`), overworld tile `abbey` (33,20), icon `make_abbey_icon`, music `SONG_ABBEY`. Walking to the altar plays Aurelie's recruit scene (`ST_AURELIE` = story bit 7, `JOIN(3)`). Hob's gift dialog now points players to the abbey.
- Dialog ids 35-38 = Aurelie scene. Chest 28 = island treasure.
- Test flag `TEST_LEVER` presets the B3 lever. `/tmp/t/state.sh`-style RAM dumps (cur_map, hu/hv, story) are handy: see caelum.map for addresses.
- Next on the roadmap: the road to the Saltmarch Coast (opens after the Golem), Port Halloway, Mirelight Fen Temple, the ship.

## v0.6c additions (Saltmarch Coast, Port Halloway)
- **Map 17 = Saltmarch Coast** (second overworld, 64x64, `build_saltmarch`), **map 18 = Port Halloway** (32x32 harbor town, `build_halloway`). `cur_map == 1 || cur_map == 17` are "overworld" (save from the menu, ride Comet). Music: SONG_COAST, SONG_HALLOWAY.
- **Vale gate**: overworld tile (56,32) (tunnel icon) is event type **7** (conditional warp: `text[0]-1` = story flag, rest = banner): locked until `ST_GOLEM`, then warps to Saltmarch (the tunnel at its west edge). Builder: `{'type': 'gate', 'flag', 'map', 'dest', 'text'}`.
- Port Halloway has outdoor merchants (NPC data 100 general store, 101 smith, 110 inn work anywhere), a moored ship prop (`make_ship`, not usable yet), a barred jail (Corvin is next), rumors (dialogs 39-44) and chests 29-31. The Fen Temple icon (22,50) on the coast is a 'SEALED BY THE TIDE' sign for now.
- Chest 30 sits on a sandbar islet (needs the ship). Rumor 41 points to it.
- Next: Mirelight Fen Temple (dungeon 3, water level puzzle, Grapple Hook, Fen Hydra), Corvin's jail break (needs a Thief class: NPARTY is 4 now, the design wants 8), then the ship.
- Test flags: TEST_GOLEMDONE (Sun Sigil II flag).

## v0.6d additions (Mirelight Fen Temple, dungeon 3)
- **VERSION** constant at the top of tools/build_assets.py is baked into the title screen (V0.6D). Bump it with every drop.
- **Maps 19-22 = Mirelight Fen Temple B1-B4** (tools/fen.py, area 'fen', `DG.FFLOOR/FWALLP`, battle theme 4, music SONG_FEN). Entrance: the temple icon on the Saltmarch Coast (22,50), up stairs return to `TEMPLE_OW`. Dungeon flags: `DB` = 40 for maps >= 19 (map/compass/boss key = story bits 41-43, key counter `story[6]`). `ST_HOOK` 21, `ST_HYDRA` 23.
- **Water**: `water` actors (kind K_DOOR, ids 96-111 = a group, one cube per tunnel) hide when their `chest_flags` bit is set. A floor plate (`T_PLATE`, builder `lever(m,u,v,group)` -> event type **8**) flips the bit and hides/shows every cube of the group live. Interacting with a cube says it needs a switch. Gate-class ids: small-key doors 64-71/80-87, boss doors 72-79, cracked walls 88-95, water 96+.
- **Grapple Hook** (chest item 0xF5 -> `ST_HOOK`): brass hook rings (`T_HOOK`) are event type 7 conditional warps inside the same map ('gate' with `map` = the current map). Without the hook the banner says NEED GRAPPLE HOOK.
- **Fen Hydra** = the 'hydra' map actor (enemy id 8 = `E_HYDRA`) which `battle()` expands into three Hydra Head foes (ED[8], 200 HP each, Venom Bite). Heads are 4x4 tiles so three fit the battle layout.
- **BUG FIXED (the red-screen crash)**: `load_plate()` switched to PLATE_BANK and never switched back. Harmless while its callers lived in bank 0, but `battle()` (now in the AI bank) returned into the wrong bank after any fight (RST 38 -> solid red). Rule: every bank-0 helper that calls SWITCH_ROM must save and restore `CURRENT_BANK`. Found with the new mgrun `regs` / `trace N` commands (single-steps until pc = 0x38 and prints the last pcs and `_current_bank` changes). A solid red/black screen after a fight = look for a leaked bank.
- `spawn_actors()` moved to ai.c (uses `bank_read` for the META bank).
- Test flags: TEST_HOOK (Grapple Hook), TEST_NOMUSIC (no VBlank music).
- Party size stays 4: when Corvin joins (Port Halloway jail break, not built yet) the player picks who goes back to the inn to wait.

## v0.6e additions (the ship, Corvin, the party reserve)
- **Party model**: `NPARTY` is 5 (Caelum, Wren, Elexa, Aurelie, Corvin); `party_n` (max 4) are active, the rest are the reserve. Saves keep `party[4]` and put the fifth hero in the ver-3 extension block (`extra`). **Compulsory departure**: `depart_hero()` (menu.c, called after the Fen Hydra) sends Wren or Elexa away (`dismiss(cls)`; flags `ST_DEPART`, `ST_GONE_ELEXA`). **Corvin's jail break** (Port Halloway jail door, scene event with prerequisite `ST_HYDRA`) frees him (`ST_CORVIN`, `JOIN(4)`). At **any inn** `inn()` plays the absent hero's explanation once (`ST_RETURNED`, dialogs 50/51) and puts them in the reserve; the inn menu is now Rest / Party / Leave. **Party** swaps a reserve hero for an active one (Caelum always stays; if `party_n < 4` it just adds). Use the same pattern for later heroes: add the class, a start row, a flag, a scene with `JOIN`, and the reserve logic works unchanged.
- **Thief class** (`CLS_THIEF` 4): GROW/LEARN_LV/CLS_AB/CLS_PAL rows in battle.c, `CT` equipment bit (`CALL` is 31), `IS_CASTER(cls)` replaces `cls >= CLS_WIZARD`. Abilities Backstab (170%), Steal (`AB_STEAL`: GP or a Potion, once per foe), Twin Blades; passive Pilfer (+25% victory gold while a Thief stands). Battle sprite = `humanoid('man')`, palette shared with Wren. Portrait index 4.
- **Event types**: 4 (scene) gained a prerequisite flag in `u` (stored +1; 0 = none; unmet shows "THE DOOR IS BARRED"); 9 = jetty (conditional start of sailing).
- **The ship (Gull's Wager)**: `sailing` + `mounted` while aboard (set_mount mode 2 loads `ship_tiles` from `SHIP_BANK`), `ship_map/u/v` where it is moored (saved in the ver-3 block and the checkpoint). Logic bit 2 (value 4) marks water; only sailing heroes enter it, plain land is a beach (step ashore = `ship_land()`: the ship stays as an NPC actor with data 254), A on the ship = `ship_board()`. Forest and rock stop the ship. `sea_tick()` (every 12-27 steps) starts a Sea Serpent fight (enemy 9) against the new battle theme 5 (sea). The captain gives the ship at the Halloway jetty once `ST_HYDRA` is set (`ship_start`). Music: SONG_SEA while sailing.
- **Bank layout**: battle backdrops and the XP table moved to a new bank (`BATTLE_BG_BANK` = LAST+9); `bt_en_off` is 16-bit. Bank 0 has ~280 bytes and the battle bank ~180 bytes free: the next big feature must move code out first (candidates: run_event/interact into ai.c, ED[] names).
- Title: V0.6E. Test flags: TEST_CORVIN (everyone recruited, departure done, Corvin joined), TEST_RETURNED, TEST_INN, TEST_SHIP, TEST_HYDRADONE.

## v0.6f additions (story gates, Corvin robbery)
- Gate events (type 7) with flags: Barrow flag 0 (Wren), tower flag 4 (Wight), abbey flag 5 (Elexa), mines flag 7 (Aurelie). Scene `pre` = prerequisite flag+1.
- Scene ops 8 TAKEGP, 9 FIGHT(enemy), 10 GIVEGP; robbery flag 61 at Halloway (8,14)/(8,15); jail scene flag 58.
- Ship sprite has no sailor. Title: V0.6F. Banks tight: bank 0 ~281 B free, battle bank ~134 B free; move code out next.

## v0.6g additions (Tomb of the Sand King, Sunsea Isles, Corvin's quest)
- Maps: 23-27 Tomb B1-B5 (tools/tomb.py, area 'tomb', palettes DG.TFLOOR/TWALLP), 28 Sunsea Isles (world-style 64x64, sail in from Saltmarch east edge u=63 and back from u=0; build_sunsea), 29 Oasis of Kesh (town, build_kesh), 30 Guild Vault (build_vault). `load_map` keeps the mount on map 28 (ship).
- Story bits: ST_MIRROR 33 (set when the Mirror Shield chest, item 42, is opened), ST_ANKHAR 34, ST_VAULT 35, quest-start flag 62 (Kesh warehouse scene, pre = ST_CORVIN). Tomb DB = 44 (map/compass/boss key bits 45-47); the tomb has no small keys.
- Gates: boss door data 75; sand-block groups 99-102 (plates are `wlever` events); trapdoors are hidden shared-id warp events; beam gates are type-7 events needing ST_MIRROR.
- Enemies (ED ids): 11 Mummy, 12 Scarab, 13 Sand King (boss), 14 Guildmaster (boss). Boss test is a bitmask in battle(): 0x61C0 (ids 6,7,8,13,14). Enemy names/skill names now live in the backdrop bank (bt_names, read with ename()). Battle theme 6 = tomb/desert (also maps 28-29 on foot), theme_of checks sailing first.
- Items: EQ[27] now has Whisper (40), Shadowpelt (41), Mirror Shield (42). Chests up to id 58; the chest table moved to the meta bank.
- Space: run_event, open_gate and interact moved out of bank 0 into ai.c (banked): bank 0 now has ~3.5 KB free. ROM grew past 2 MB (LAST_BANK 129+, 4 MB image).
- Test hooks: TEST_CALM (monsters ignore you), TEST_TOMBKEYS (tomb map/compass/boss key + mirror). NOTE: testbuild.sh hides linker warnings; a 'Possible overflow from Bank 0' there means a white screen.
- Known limits: Corvin's quest scene doesn't check that Corvin is in the active party (he may be at an inn); the tomb palette for the sand-block cube reuses the water cube art.

## v0.7a (party-presence checks)
- Scene events carry `need` (class id) in the Event `v` field (0 = none, else class+1); run_event type 4 returns silently unless that class is in party[0..party_n). Use `m.scene(tiles, flag, ops, pre=..., need=CLS_X)`.
- Title: V0.7A. Test hook TEST_CORVINFLAG (ST_CORVIN without recruiting).
- PLAN for the rest of 0.7 (not built yet): Frostlands overworld + Hearthholm + Wyrmcrest village, Dungeon 5 (Frostspire Citadel, Frost Wyrm), heroes Ysolde (Dragoon, Wyrmcrest Peaks), Bramble (Druid, Old Grove), Vesper (Necromancer). Needs NPARTY 8, save v4 (slot 0x400, 8 heroes), 3 new classes (CLS 5-7, equip masks fit a byte), battle sprites/portraits. Vesper: mini-boss fight she LOSES, then she waits at any inn and joins from the reserve (no party member has to leave).

## v0.7b (three new classes)
- NPARTY 8; CLS 5 Dragoon / 6 Druid / 7 Necro; masks CD 32, CU 64, CN 128 (CALL = 255). EQ[30]: Whisper 40, Shadowpelt 41, Mirror Shield 42, Wyrm Lance 43, Heartwood 44, Soulreaver 45. Save ver 4 adds extra2[3].
- Battle: ability names live in the backdrop bank (bt_abn, abname()); AB[27] has new AB_DRAIN (id 10). Battle party sprite tiles now 112 (SPR_DIGIT 112, SPR_CURSOR 132). ED[16]: id 15 Vesper (boss mask 0xE1C0).
- Story bits: ST_BRAMBLE 36, ST_YSOLDE 37, ST_VESPER 38 (beaten), 39 = Vesper joined (set when she finds you at an inn). Bramble scene in Thornwood has pre=ST_YSOLDE (bible order: Ysolde before Bramble). Vesper's fight scene is not placed yet: ops are TEXT(76) FIGHT(15) TEXT(77) FLAG(38); she joins via inn() dialog 78.
- Dialogs 71-78 added. Test hooks: TEST_HEROES, TEST_YS, TEST_VESPERFLAG.
- NEXT: Frostlands (Hearthholm, Wyrmcrest village), Ysolde's recruit in the Wyrmcrest Peaks, Dungeon 5 (Frostspire Citadel), the Vesper ambush location, Drain untested in play.

## v0.7c (Frostlands, Dungeon 5)
- Maps: 31 Frostlands (area 'snow'; arrive by ship from Sunsea v=0 edge at (32,61); back via v=63 edge), 32 Hearthholm, 33 Wyrmcrest (area 'snowtown'), 34-39 Frostspire B1-B6 (tools/frostspire.py, area 'frost'). Spire gate needs ST_YSOLDE (37). Ysolde scene pre = ST_ANKHAR (34).
- Ice: terrain T_ICE + logic bit 3 (value 8); step_hero keeps calling try_move(hdir) while standing on ice with no event. Ice blocks = 'crack' cubes data 91-93, opened with ST_FIRE (76; chest item 0xF6) when cur_map >= 34; dialogs 82/83.
- story[] is now 16 bytes (bits 64-127; Save ver 5 stores story_hi). DB = 72 for maps 34-39 (bits 73-75 map/compass/boss key). ST_FROST 77, ST_AIRSHIP 78 (set when the Frost Wyrm falls; the Skylark itself is NOT built yet). Boss door data 76.
- Enemies 16 Snow Wolf, 17 Ice Bat, 18 Frost Wyrm (boss, special-cased in battle()); Vesper (15) is the B4 mid-boss: win sets ST_VESPER and she joins at an inn (menu.c inn()). Battle theme 7 = frost (maps >= 31). Enemy/ability names and the XP table moved to the GFX bank (BG bank was full).
- Chest ids now go to 120 (59-63, 112-120); 64-111 are padded dummies.
- Test hooks: TEST_FROSTKEYS, TEST_ANKHAR. NEXT: Skyreach + airship (Dungeon 6, Sanctum of Winds), Eclipse Citadel, Bramble's Old Grove placement, side quests, mini-games, rumours, world map screen.

## v0.7d (Ysolde reserve, Frozen Grove, second departure)
- Map 40 FROZEN GROVE (build_frozengrove, area 'snowtown'); Frostlands icon at (46,46), gate flag ST_YSOLDE. Bramble scene lives there (pre ST_YSOLDE); the Thornwood Bramble was removed.
- depart_hero2() (scene op 11, SC_DEPART2): last Ranger/Wizard/Thief/Dragoon in the active party leaves; bit 79 = gone, bits 80-82 = class, 83 = returned (inn() after ST_BRAMBLE), 84 = grove scene fired.
- Chest ids moved back into 64-79 (65,69-73,77-79 are free door bits); the chest table is in bank 0 again (meta bank was full). UI bank (dialogs) is 99% full: shorten text or split the dialog bank next time. TEST NOTE: testbuild hides link warnings; always check overflow.
- Untested: the inn return scene for the hero who leaves, Ysolde joining when the party is full.

## v0.8a (Skyreach, airship, Dungeon 6)
- Flying: `flying` flag + mount mode 3 (set_mount(3)); airship tiles in AIR_BANK; try_move has a flying branch (everything passable); B toggles takeoff / landing on maps 1,17,28,31,41 once ST_AIRSHIP (78) is set; landing needs logic & 7 == 0. Save/checkpoint store sail byte 0/1 sailing/2 flying. load_map keeps the mount on maps 1,17,28,31,41.
- Events: type 10 wind (dir) calls try_move(dir) after each step; type 11 sky gate warps only while flying (Frostlands v=0 edge -> Skyreach (32,60)). Skyreach v=63 edge returns to Frostlands.
- Maps: 41 Skyreach (area 'sky'), 42 Aerie (snowtown palette), 43-47 Sanctum B1-B5 (tools/sanctum.py, area 'sanct'). DB = 88 for maps 43-47 (bits 89-91); ST_WINGS 92 (chest item 0xF7); ST_MALACHOR 93. Boss door data 78. Enemies 19 Harpy, 20 Cultist, 21 Malachor (boss). Songs SKY and SANCTUM.
- Banks: dialogue text in its own bank (DLG_BANK, copied to RAM by dialog_id_box), event rows in EV_BANK (LAST+11), enemy/ability names, XP, growth and learn-level tables in the GFX bank. The chest table is in bank 0 (ai.c reads it directly; an earlier bug read it from the meta bank). Chest ids 83-87, 112-121.
- Test hooks: TEST_FLY, TEST_WINGS. NEXT: Eclipse Citadel (0.9), world map screen, side quests, mini-games, rumours, polish (1.0). Untested: B4 gap gates, landing/taking off with B, Aerie shops.

## v0.9a (Eclipse Citadel)
- Maps 48-55 CITADEL B1-B8 (tools/citadel.py, area 'citadel', palettes DG.CFLOOR/CWALLP); entry: Skyreach islet icon at (32,8), gate needs ST_MALACHOR; B1 up-stairs return to Skyreach (32,10). Battle theme 2 (crypt), song CITADEL.
- Shadow bosses: the normal boss mobs (wight, golem, hydra, ankhar, frostwyrm, malachor) on maps 48-53 standing in the 1-wide stair corridor; battle.c `shadow` (map 48-55) gives +50% HP and +1x ATK in foe damage; defeat sets story bit 94 + (map-48); spawn_actors despawns them by that bit. Dialogs 101/102 are the generic intro/outro.
- Nocthar: B8 scene (flag 101) = TEXT FIGHT(22) HEAL TEXT FIGHT(23) HEAL TEXT FIGHT(24) FLAG ENDING. ED 22-24 (art: wight / golem / wyrm frames recoloured). Scene ops 12 HEAL, 13 ENDING (ui.c ending_roll BANKED: dialogs 105-108, 110, fade, reset()).
- Bank layout: map palettes deduped in meta; ability stats/names, XP, growth and learn tables moved to BATTLE_DATA_BANK (LAST+12); dialogue text split over DLG_BANK and DLG2_BANK (LAST+13, ids >= 80 via DLG_SPLIT); event rows EV_BANK (LAST+11). ROM ~4 MB (LAST_BANK 230).
- Test hooks: TEST_DLG, TEST_ENDING (these run before the main loop and show a blank dialog window: not a reliable test), TEST_FLY, TEST_WINGS.
- Untested: the ending roll end to end (Nocthar's three forms were seen, not beaten); winning needs a strong late-game party.
- NEXT (1.0): world-map screen, dimming overworld palette and its restore at the ending, side quests (companion quests, Excalibur / Lady of the Lake, superbosses), mini-games, rumours, balance and polish.

## v1.0a (content complete, untested)
- Airship destination menu (menu.c fly_menu, SELECT while flying). NBAG 64, EQN 42 (Excalibur 46 ... Moonweave 57). Scene op 14 GIVEITEM; scene `pre=0xEF` means all five pearls (story bits 104-108 = story[13] low 5 bits); chest items 0xF8-0xFC pearls, 0xFD Lantern (bit 109), ST_EXCAL 110. FIXED: chest item codes 0xF6/0xF7 were never applied after run_event/interact moved to ai.c.
- tool_nook(): 2x2 mountain-ringed nooks on overworlds (gate flag = the tool). Pearls: Vale (Pickaxe), Sunsea (Mirror Shield), Frostlands (Fire Rod), Skyreach (Wing Boots), Mistmere Isle (map 56, via the Saltmarch fog gate south edge, needs the Lantern from a Kesh chest). Lady scene: Green Knight (ED 25) then Excalibur + Sunforged Plate.
- Superbosses: Kraken ED 26 (1 in 16 sea fights after ST_FROST), Ancient Wyrm ED 27 at map 57 Wyrmcrest Summit (entry: Wyrmcrest east edge (31,14/15)), Black Moon ED 28 (New Game+ ending).
- Companion quest scenes (need= class): Wren/Kesh, Elexa/Hearthholm, Aurelie+Vesper/Aerie, Ysolde/Wyrmcrest, Bramble/Frozen Grove at (8,17) or the grove path. Flags bits 112-117, Lady 110, Wyrm 119, race 121, fishing 122; story[15] low nibble = arena tier, bits 4-5 = Runestones wins.
- Mini-games in ai.c (race = events 12/13 + race_t countdown on map 10, NPC data 150-153: race master, angler, arena master, gambler). NPC dialog ids 130-134 are rumours (>=100 handled in interact).
- New Game+: ending_roll() saves the cleared game to SRAM slot 3 (save_clear); title_menu shows New Game+ when slot 3 is valid; ng_plus() keeps party/inventory/gold and resets story + chests (ST_NGP). Save format changed: old saves are NOT compatible (fresh start approved).
- Banks: enemy battle art in its own bank (BATTLE_EN_BANK, LAST+14) with shared tiles for recoloured enemies; ED table in the data bank (edg()). LAST_BANK 238 -> highest bank 252 (MBC5 here uses 8-bit bank numbers: keep <= 255!).
- NOT DONE: secret capstone tomes; HUD review (screenshots taken before the window initialises show a yellow strip: test-hook artefact, verify in play); balance of all trials; Excalibur's start-of-fight Protect (not wired).

## v1.0b (bug sweep 1)
- Fixed: maps with 0 actor sprites (Citadel B8) called set_sprite_data(0,0,..) = 256 tiles in GBDK, clobbering the VRAM-bank-1 font (yellow banner/HUD until reboot). Guarded in reload_map_gfx and bank_sprite_data.
- Fixed: optimizer flow warning in open_gate; 'Elder Wyrm' name overflow.
- Verified: all 58 maps load (TEST_CYCLE+TEST_CALM), no crashes/blank maps.
- Rule: never pass n=0 to GBDK set_*_data.

## v1.0c (sweep 2: limits + performance)
- Verified map data within RAM limits: types<=6/7, events<=10/15, spawns<=13/16 actors.
- Profiling (TEST_PROF, dump 0xDF40): busy outdoor maps ran ~1.3 frames/loop. update_hud (nearest-mob scan) throttled to every 4th pass: ~19 scanlines saved on 3 of 4 frames. Remaining cost centres (Vale): actor_ai ~31 lines, draw_all ~35, update_prio ~40.

## v1.0d
- Fixed: dialog_box("literal") called from ai.c (bank BA) showed blank text because the UI bank was mapped while reading a BA-bank string. ai.c now uses dbox() which copies into shared RAM buffer dtxt first (save crystal, fishing, arena, Runestones, gambler). RULE: never pass a string literal from a banked file to another bank's function.
- Tried skipping AI for far actors: no gain in Vale, reverted.

## v1.0e
- Title menu: 2-row scrolling list (window y=128) so the CAELUM logo is no longer covered; New Game+ is the 3rd, scrolled-in entry.
- Verified: ending roll plays through all dialogs and returns to title.

## v1.0f (capstone tomes)
- Capstones (99 MP): Wizard Supernova, Cleric Resurrection (full revive+heal party), Druid Wild Wrath, Necro Eclipse (costs 1/4 max HP). Ability ids 27-30 (bt_abs rows appended; kinds AB_ALLM 11, AB_ECL 12, AB_REVALL 13). Class capstone = CAP_ID[cls]; learned bit = CLS_ABN[cls] (bit 4 casters, bit 3 Necro). Battle skill list holds 5 entries.
- Tome items ids 12-15 (Nova/Dawn/Wild/Dusk Tome), TOME_* arrays in menu.c now 8 entries.
- Hidden spots: secret_tome() in build_assets.py puts a story scene on the reachable tile farthest from the map start: Meadowmere (Nova, flag 123), Thornwood (Dawn, 124), Frozen Grove (Wild, 125), Oasis of Kesh (Dusk, 126). Hint NPCs (NPC data 145-148 -> dialog_id): Brightwater, Meadowmere, Hearthholm, Port Halloway. Dialogs 145-152. interact: data 130-148 -> dialog_id.
- level_up/hero_catchup/xp_at/lvl_of moved from the full battle bank to ai.c (BANKED); battle bank now 94%.
- Test hooks: TEST_LVL=n, TEST_CAPS (learn capstones), TEST_AUTOCAP (compile battle.c with it; auto-casts capstones).

## v1.0g (play test pass)
- Fixed: Thornwood arrival tile was solid (hero spawned inside a blocked tile). Rule: every warp landing and map start must be non-solid; tools/playtest/audit.py checks all warps.
- Playtest bot (tools/playtest, ptbuild.sh): compile battle.c with -DTEST_AUTO=1 (bot: heals, casts, skills, attacks; =2 also casts capstones), ai.c with -DTEST_RESULT (writes result/frames/HP% to 0xDB50..0xDB5A), main with TEST_LVL/TEST_WPN/TEST_ARM/TEST_FIGHT. run.py/matrix*.py drive mgrun and dump results. Run ./build.sh afterwards to restore normal objects.
- Finding: bosses are easy. See boss_matrix_*.log: realistic gear at the natural level wins with 90%+ party HP; Elder Wyrm beatable at Lv28 with no gear. Shadow Malachor (+50%) is the first fight that beat the bot (Lv18, no gear).

## v1.1a: balance pass
- tools/balance.py is the single source of truth: hero growth model -> enemy curves -> `bt_ed` base rows + `bt_ms` per-map multiplier rows (58 maps, 7 pseudo rows for ids 22-28, 10 arena tiers = 75 rows x 14 bytes: six uint16 8.8 multipliers hp/atk/def/mdef/xp/gp + level byte). battle.c edg() scales the base row by the row for the current map (fight_ms overrides it for arena tiers; ids >= 22 always use their own pseudo row), then the Citadel guardians get an extra SHX[6] (hp, atk in 1/16) tweak. Change NL[map] (natural level), the ENEMY role factors, or GEAR in balance.py and rebuild.
- Design targets: final boss (Nocthar III) at hero level ~52, Citadel floors 46-50; mobs give XP so a level costs 3/5/6/8 fights (<10/<25/<40/40+); mobs respawn on re-entry so grinding = leaving and re-entering; bosses tuned so the playtest bot wins at the natural level with recommended gear (about 25-65% party HP left) and loses 4 levels under or with gear of 10 levels under.
- Gear stats in menu.c EQ table doubled (atk, def, mag, str); Potion heals 25% max HP (min 50), Ether restores 20% max MP (min 20).
- Mob type levels shown on plates now come from NL[map].
- Calibration workflow: ptbuild.sh with -DTEST_AUTO=1, tools/playtest/calib.py bisects a hp/atk scalar per boss (TEST_HPX/TEST_ATKX), matrix4.py runs the natural/under-level/poor-gear matrices, mobs.py checks ordinary fights. IMPORTANT harness rule learned the hard way: record only the FIRST battle (TR_BEGIN/TR_END in ai.c) and always pass TEST_CALM, or later random mob fights overwrite the result.
- v1.1b: superbosses retuned above Nocthar III (balance.py ENEMY 25-28: Green Knight/Excalibur 2nd toughest, Kraken, Ancient Wyrm, Black Moon hidden ninth = toughest). Bot (no potions) results: Kraken wins at L64 (natural 56), Wyrm L66 (58), Green Knight L66 (54), Black Moon loses to L82, wins L90 (30%); near-win at L78. Each has its own theme: songs 25-28 (GKNIGHT, KRAKEN, WYRM, MOON) chosen by boss_song() in ai.c (song id == enemy id). New drum styles 'doom', 'toll'. Not listened to in an emulator with audio.
- Boss reachability check (v1.1b): tools in /tmp/bt (boss.py/last.py/chain2.py, session-local; main.c has new test hooks TEST_REC and TEST_SETF). All 14 dungeon/scene bosses start from the real trigger tile or boss tile; Nocthar I-III chain + ending + NG+ Black Moon fight verified; Kraken only checked by reading the code (sea_fight, 1/16 after ST_FROST).
