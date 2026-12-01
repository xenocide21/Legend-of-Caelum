// Shared game state between the map engine (bank 0) and banked code (battle, UI, menus).
#pragma once
#include <gb/gb.h>
#include <stdint.h>
#include "gen/assets.h"

#define CLS_FIGHTER 0
#define CLS_RANGER 1
#define CLS_WIZARD 2
#define CLS_CLERIC 3
#define CLS_THIEF 4
#define CLS_DRAGOON 5
#define CLS_DRUID 6
#define CLS_NECRO 7
#define IS_CASTER(c) ((c) == CLS_WIZARD || (c) == CLS_CLERIC || (c) == CLS_DRUID || (c) == CLS_NECRO)     // these use MP, everyone else SP

#define SLOT_WEAPON 0
#define SLOT_SHIELD 1
#define SLOT_HEAD 2
#define SLOT_BODY 3
#define SLOT_ACC 4
#define NO_ITEM 0xFF

typedef struct {
    char name[9];
    uint8_t cls, lvl, row, ko;         // row: 0 front, 1 back
    uint16_t hp, hpmax, mp, mpmax;     // mp doubles as SP for Fighter / Ranger
    uint8_t str, def, mag, spd;        // base stats
    uint8_t wpn, arm, xstr, xmag, xspd;// from equipment (recalculated on equip)
    uint8_t eq[5];                     // item ids per slot, NO_ITEM if empty
    uint8_t learned;                   // bit k = k-th ability of the class
    uint32_t xp;
} Hero;

#define NPARTY 8
#define NITEMS 3                       // battle-usable consumables: ids 0..2
#define NBAG 64                        // bag: 0-7 consumables, 8-15 tomes, 16-47 equipment
#define IT_POTION 0
#define IT_ETHER 1
#define IT_PHOENIX 2
#define IT_TOME0 8
#define IT_EQ0 16
#define EQN 42                         // equipment ids 16..57

extern Hero party[NPARTY];
extern uint8_t party_n;                // heroes currently in the party (1..4)
extern uint8_t story[16];               // story flags (bit set = it happened)
#define STORY_GET(b) (story[(b) >> 3] & (1 << ((b) & 7)))
#define STORY_SET(b) (story[(b) >> 3] |= (1 << ((b) & 7)))
#define ST_WREN 0
#define DB (cur_map >= 43 && cur_map <= 47 ? 88 : cur_map >= 34 && cur_map <= 39 ? 72 : cur_map >= 23 && cur_map <= 27 ? 44 : cur_map >= 19 ? 40 : cur_map >= 12 ? 16 : 0)    // dungeons 2 (Mines) and 3 (Fen Temple) keep their own map / compass / boss key / key counter
#define ST_MAP (DB + 1)                // dungeon map / compass / boss key of the dungeon you are in
#define ST_COMPASS (DB + 2)
#define ST_BKEY (DB + 3)
#define ST_DEPART 56                   // Wren or Elexa was called away (compulsory event after the Fen Hydra)
#define ST_GONE_ELEXA 57               // ...and it was Elexa (clear: Wren)
#define ST_CORVIN 58                   // Corvin has been freed
#define ST_RETURNED 59                 // the missing hero explained herself at an inn
#define ST_SHIP 60                     // the Gull's Wager is ours
#define ST_AURELIE 7                   // Aurelie has joined (Saint Ivo's Abbey)
#define ST_PICK 20                     // Pickaxe found
#define ST_HOOK 21                     // Grapple Hook found
#define ST_GOLEM 22
#define ST_HYDRA 23                    // Fen Hydra defeated (Sun Sigil III)                    // Iron Golem defeated (Sun Sigil II)
#define ST_ELEXA 5
#define ST_STEED 6                     // Comet is yours: B mounts/dismounts on the overworld
#define ST_MIRROR 33                   // Mirror Shield found
#define ST_ANKHAR 34                   // Sand King defeated (Sun Sigil IV)
#define ST_VAULT 35                    // Slade defeated (Corvin's quest)
#define ST_BRAMBLE 36                  // Bramble joined (Old Grove)
#define ST_YSOLDE 37
#define ST_VESPER 38                   // Vesper fought and beaten: she waits at an inn
#define ST_FIRE 76                     // Fire Rod found (melts ice blocks)
#define ST_FROST 77                    // Frost Wyrm defeated (Sun Sigil V)
#define ST_AIRSHIP 78                  // the Skylark is ours
#define ST_WINGS 92                    // Wing Boots found (cross wind gaps)
#define ST_MALACHOR 93                 // Hierophant Malachor defeated
#define ST_LANTERN 109                 // the Lantern: lets the ship pass the Mistmere fog
#define ST_EXCAL 110                   // the Lady of the Lake has given Excalibur
#define ST_NGP 120                     // this is a New Game+ run
#define ST_WIGHT 4                     // Barrow Wight defeated (Sun Sigil I)
#define dkeys story[cur_map >= 19 ? 6 : cur_map >= 12 ? 3 : 1]   // small keys held (a counter, not a flag)
#define E_WIGHT 6
#define E_GOLEM 7
#define E_HYDRA 8
#define E_SEA 9
#define E_CORVIN 10
#define E_ANKHAR 13
#define E_GMASTER 14
extern uint8_t inv[NBAG];
extern uint16_t gp;
extern uint8_t chest_flags[16];        // bits 0-63: chests, 64-71 / 80-87 small-key doors, 72 boss door, 88-95 cracked walls
typedef struct { uint8_t type, u, v, dir, moving, frame, timer, stun, flags, data, home_u, home_v, radius; uint16_t px, py; } Actor;
#define AF_ACTIVE 1
#define AF_OPEN 2
extern Actor A[16];
extern uint8_t fight_ms;
extern uint8_t na;
extern const ActorType *TY;
extern MapDesc M;
extern Event events_ram[15];
extern uint16_t pal_bg[32], pal_obj[32];
extern uint8_t keys, pressed;
extern uint8_t battle_joined;
extern uint8_t battle_boss;
extern uint8_t mounted;                // riding Comet (overworld only)
void load_hero_gfx(uint8_t mounted) BANKED;            // 1 during a boss fight: no fleeing          // bit k set = enemy k took part
extern uint8_t cur_map, hu, hv, hdir;
#define IN_DUNGEON ((cur_map >= 7 && cur_map <= 9) || (cur_map >= 12 && cur_map <= 15) || (cur_map >= 19 && cur_map <= 22) || (cur_map >= 23 && cur_map <= 27) || cur_map == 30 || (cur_map >= 34 && cur_map <= 39) || (cur_map >= 43 && cur_map <= 47) || (cur_map >= 48 && cur_map <= 55) || cur_map == 57)     // Barrow B1-B3, Sunken Mines B1-B4
extern char map_name[18];
extern uint16_t play_min;
extern uint8_t play_sec;
extern uint8_t last_slot;              // save slot last saved/loaded, 0xFF none
extern uint8_t load_map_id, load_u, load_v, load_dir;   // filled by load_slot()

void apply_pal(uint8_t lvl);
void load_map(uint8_t id, uint8_t u, uint8_t v, uint8_t dir);
void finish_screen(void); void reload_map_gfx(void); void dialog_id(uint8_t id); void game_over(void);
extern uint8_t plate_loaded, banner_timer;
void menu_closed(void);
#include "gen/music_data.h"
extern uint8_t sailing, flying, ship_map, ship_u, ship_v;
void try_move(uint8_t dir);
void set_mount(uint8_t mode);                          // 0 on foot, 1 Comet, 2 the Gull's Wager
void dismiss(uint8_t cls) BANKED;
void depart_hero(void) BANKED;
void depart_hero2(void) BANKED;
void ship_board(uint8_t ai) BANKED;
void ship_land(void) BANKED;
void ship_start(uint8_t map, uint8_t u, uint8_t v, uint8_t dir) BANKED;
void sea_tick(void) BANKED;
void scene_take_gp(void) BANKED;
void scene_fight(uint8_t enemy) BANKED;
void scene_give_gp(void) BANKED;
void music_play(uint8_t id) BANKED;
void music_stop(void) BANKED;
void sfx_play(uint8_t id) BANKED;
#define UI_SFX() do { if (pressed & (J_UP | J_DOWN | J_LEFT | J_RIGHT)) sfx_play(SFX_CURSOR); else if (pressed & J_A) sfx_play(SFX_SELECT); else if (pressed & J_B) sfx_play(SFX_BACK); } while (0)
void music_for_map(uint8_t map) BANKED;
void music_tick(void);
void fade(uint8_t in);
void read_keys(void);
uint8_t rnd(void);

#define BATTLE_NORMAL 0
#define BATTLE_PRE 1
#define BATTLE_BACK 2
#define RESULT_WIN 0
#define RESULT_RAN 1
#define RESULT_LOST 2
uint8_t battle_run(uint8_t mode, uint8_t n, const uint8_t *eids) BANKED;
void hero_catchup(uint8_t i, uint8_t lvl) BANKED;
void level_up(Hero *h) BANKED;
uint8_t lvl_of(uint8_t c, uint8_t k) BANKED;
uint32_t xp_at(uint8_t l) BANKED;

// bank-0 helpers usable from banked code
void win_char(uint8_t x, uint8_t y, char ch);
void win_text(uint8_t x, uint8_t y, const char *s);
void win_fill(uint8_t y, char c);
void num_text(uint8_t x, uint8_t y, uint16_t v);
void wait_press(uint8_t mask);
void apply_white(void);
void show_banner(const char *s); void heal_party(void); uint8_t logic_at(uint8_t u, uint8_t v);
void ending_roll(void) BANKED;
uint8_t fly_menu(void) BANKED;
void minigame(uint8_t k) BANKED;
void save_clear(void) BANKED;
void ng_plus(void) BANKED;
extern uint16_t race_t;
void run_event(uint8_t eid) BANKED; void open_gate(uint8_t ai) BANKED;
void interact(void) BANKED;
void bank_read(uint8_t bank, uint8_t *dst, const uint8_t *src, uint8_t n);
void bank_bkg_data(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *d);
void bank_sprite_data(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *d);
void bank_bkg_tiles(uint8_t bank, uint8_t x, uint8_t y, uint8_t w, uint8_t h, const uint8_t *d);

// main.c pieces that banked scene code drives
uint8_t actor_try(uint8_t i, uint8_t d) BANKED;       // ai.c
void actor_move(Actor *a) BANKED;
void actor_ai(uint8_t i) BANKED;
uint8_t actor_at(int16_t u, int16_t v, uint8_t except);
uint8_t hero_dist(Actor *a);
void actor_snap(Actor *a);
void battle(uint8_t ai, uint8_t mode) BANKED;
void spawn_actors(void) BANKED;
extern uint8_t immune;
void draw_all(void);
void update_prio(void);
extern uint8_t hud_actor;

// ui.c (banked)
void scene_run(const char *s) BANKED;
void battle_intro(int16_t cam_cx, int16_t cam_cy) BANKED;
extern int16_t cam_cx, cam_cy;
void dialog_box(const char *s) BANKED;
extern char dtxt[304];
void dialog_id_box(uint8_t id) BANKED;
uint8_t title_screen(void) BANKED;           // returns 1 if a save was loaded
void game_over_screen(void) BANKED;
void intro_scene(void) BANKED;

// dungeon.c (banked)
void dungeon_map(void) BANKED;
uint8_t map_cell(uint8_t u, uint8_t v);    // bank 0 (safe to call from banked code)

// menu.c (banked)
void new_game(void) BANKED;
void recruit(uint8_t cls) BANKED;            // the hero of this class (1 Wren, 2 Elexa, 3 Aurelie) joins; party order = order of recruiting
void party_menu(uint8_t can_save) BANKED;
void shop(uint8_t id) BANKED;
void inn(void) BANKED;
void save_menu(void) BANKED;
uint8_t title_menu(void) BANKED;             // New Game / Continue; 1 = loaded
uint8_t load_slot(uint8_t slot) BANKED;
