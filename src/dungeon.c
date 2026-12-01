// Legend of Caelum - dungeon map screen (v0.5b), banked.
// SELECT in a dungeon: a top-down view of the floor around the hero, drawn with 8x8 window tiles.
//   Dungeon Map  -> floors, walls, stairs and locked gates
//   Compass      -> also unopened chests and the boss
// Banked code must not SWITCH_ROM away from its own bank, so map data is read through map_cell() in bank 0.
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "game.h"

#define VWAIT() while (STAT_REG & STATF_BUSY)
#define DM0 160          // first tile slot, VRAM bank 1 (free in dungeons: maps stay under ~400 tiles)
#define DT_NONE 0
#define DT_WALL 1
#define DT_FLOOR 2
#define DT_STAIRS 3
#define DT_CHEST 4
#define DT_GATE 5
#define DT_BOSS 6
#define DT_HERO 7
#define DT_HERO2 8

// 8x8 tiles, colours: 0 black, 1 navy, 2 white, 3 gold
static const char T_ART[9][65] = {
    "0000000000000000000000000000000000000000000000000000000000000000",
    "1111111111111111111111111111111111111111111111111111111111111111",
    "2222222122222221222222212222222122222221222222212222222111111111",
    "3333333122222221333333312222222133333331222222213333333111111111",
    "2222222122222221223333212233332122333321223333212222222111111111",
    "2222222123333321232222312322223123222231233333212222222111111111",
    "2223222122333221233333312233332122233221222322212222222111111111",
    "2222222122222221222002212220022122200221222222212222222111111111",
    "2222222122222221222332212223322122233221222222212222222111111111",
};

static void load_tile(uint8_t idx, const char *art) {
    uint8_t buf[16], y, x;
    for (y = 0; y < 8; y++) {
        uint8_t lo = 0, hi = 0;
        for (x = 0; x < 8; x++) {
            uint8_t v = art[y * 8 + x] - '0';
            lo |= (v & 1) << (7 - x); hi |= ((v >> 1) & 1) << (7 - x);
        }
        buf[y * 2] = lo; buf[y * 2 + 1] = hi;
    }
    VBK_REG = 1;
    set_bkg_data(DM0 + idx, 1, buf);
    VBK_REG = 0;
}

static void put(uint8_t x, uint8_t y, uint8_t t) {
    uint16_t o = y; o <<= 5; o += x;
    uint8_t *p = (uint8_t *)(0x9C00u + o);
    VBK_REG = 0; VWAIT(); *p = DM0 + t;
    VBK_REG = 1; VWAIT(); *p = 0x8F;
    VBK_REG = 0;
}

static uint8_t g[19][22];       // logic bytes around the hero (0xFF = off the map)
static uint8_t tiles[17][20];

static uint8_t is_floor(uint8_t r, uint8_t c) { return g[r][c] != 0xFF && !(g[r][c] & 1); }

void dungeon_map(void) BANKED {
    uint8_t r, c, i, k, t, has_map = STORY_GET(ST_MAP), has_comp = STORY_GET(ST_COMPASS), blink = 0;
    int16_t cu, cv;
    for (k = 0; k <= DT_HERO2; k++) load_tile(k, T_ART[k]);
    for (r = 0; r < 19; r++)
        for (c = 0; c < 22; c++) {
            cu = (int16_t)hu - 11 + c; cv = (int16_t)hv + 9 - r;
            g[r][c] = (cu < 0 || cv < 0 || cu >= M.n || cv >= M.n) ? 0xFF : map_cell(cu, cv);
        }
    memset(tiles, DT_NONE, sizeof(tiles));
    if (has_map) {
        for (r = 1; r < 18; r++)
            for (c = 1; c < 21; c++) {
                t = DT_NONE;
                if (is_floor(r, c)) {
                    t = DT_FLOOR;
                    if ((g[r][c] >> 4) && events_ram[(g[r][c] >> 4) - 1].type == 1) t = DT_STAIRS;
                } else if (g[r][c] != 0xFF) {
                    for (i = 0; i < 9; i++)
                        if (i != 4 && is_floor(r - 1 + i / 3, c - 1 + i % 3)) { t = DT_WALL; break; }
                }
                tiles[r - 1][c - 1] = t;
            }
        for (i = 0; i < na; i++) {
            Actor *a = &A[i];
            uint8_t kind = TY[a->type].kind;
            int16_t tx = (int16_t)a->u - (int16_t)hu + 10, ty = (int16_t)hv + 8 - (int16_t)a->v;
            if (!(a->flags & AF_ACTIVE) || tx < 0 || tx > 19 || ty < 0 || ty > 16) continue;
            if (kind == K_DOOR) tiles[ty][tx] = DT_GATE;
            else if (has_comp && kind == K_CHEST && !(a->flags & AF_OPEN)) tiles[ty][tx] = DT_CHEST;
            else if (has_comp && kind == K_MOB && TY[a->type].level == 99) tiles[ty][tx] = DT_BOSS;
        }
    }
    for (r = 0; r < 17; r++)
        for (c = 0; c < 20; c++) put(c, r, tiles[r][c]);
    win_fill(17, ' ');
    if (!has_map) win_text(1, 8, "You have no map yet.");
    win_text(0, 17, map_name);
    win_text(14, 17, "Keys"); num_text(19, 17, dkeys);
    HIDE_SPRITES;
    move_win(7, 0); SHOW_WIN;
    read_keys();
    while (1) {
        vsync(); read_keys();
        if (pressed & (J_A | J_B | J_SELECT | J_START)) break;
        if (has_map && (++blink & 15) == 0) put(10, 8, (blink & 16) ? DT_HERO : DT_HERO2);
    }
    HIDE_WIN;
    SHOW_SPRITES;
}
