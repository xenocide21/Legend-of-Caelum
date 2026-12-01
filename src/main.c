// Legend of Caelum - v0.2
// Isometric engine + actors: wandering mobs, NPCs with dialog, chests, close-range level plates,
// touch-to-battle (normal / preemptive / back attack) with a placeholder battle screen.
// GBC only, double speed. Maps are 32x16 px diamonds composed from 4x2-cell chunks.
//
// NOTE: this SDCC drops the high byte of "(uint16_t)byte << k". Use "* const" or shift a 16-bit variable.
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "game.h"
#ifdef TEST_PROF
static void prof(uint8_t k) { volatile uint8_t *pp = (volatile uint8_t *)0xDF00; pp[k << 1] = rLY; pp[(k << 1) + 1] = (uint8_t)sys_time; }
#define PROF(k) prof(k)
#else
#define PROF(k)
#endif

#define DIR_NE 0
#define DIR_SE 1
#define DIR_SW 2
#define DIR_NW 3

#define STEP_FRAMES 8

static const int8_t DU[4] = { 0, 1, 0, -1 };
static const int8_t DV[4] = { 1, 0, -1, 0 };
static const int8_t PDX[4] = { 2, 2, -2, -2 };
static const int8_t PDY[4] = { -1, 1, 1, -1 };

// ---------------------------------------------------------------- current map
MapDesc M;
uint8_t cur_map;
static uint8_t n, nlog;
static uint16_t n8;                  // n * 8
static uint16_t map_w, map_h;        // pixels
static int16_t cells_w, cells_h;     // 8x8 cells

static uint16_t cam_x, cam_y;
int16_t cam_cx, cam_cy;

// hero
uint8_t hu, hv, hdir;
static uint8_t hmoving, hframe, hparity;
static uint16_t hx, hy;              // foot pixel (diamond centre)
uint16_t gp;
uint8_t chest_flags[16];
uint16_t play_min;
uint8_t play_sec, play_frm;
uint8_t last_slot = 0xFF;
uint8_t load_map_id, load_u, load_v, load_dir;
uint8_t immune;
uint16_t race_t;                   // steed race: frames left

uint8_t keys, pressed;
static uint8_t prev_keys;
uint8_t banner_timer;
#ifdef TEST_HPX
uint16_t test_hpx = TEST_HPX, test_atkx = TEST_ATKX;
#endif
uint8_t fight_ms = 0xFF;      // battle stat row override (arena tiers); 0xFF = use the current map
uint16_t pal_bg[32];
uint16_t pal_obj[32];

// ---------------------------------------------------------------- party
Hero party[NPARTY];
uint8_t party_n = 1;
uint8_t story[16];
uint8_t inv[NBAG];
uint8_t battle_joined;
#define hero_level (party[0].lvl)

void heal_party(void) {
    uint8_t i;
    for (i = 0; i < NPARTY; i++) { party[i].ko = 0; party[i].hp = party[i].hpmax; party[i].mp = party[i].mpmax; }
}

// checkpoint (taken on every map entry; save points arrive in v0.4)
typedef struct { Hero party[NPARTY]; uint8_t inv[NBAG]; uint16_t gp; uint8_t chest_flags[16]; uint8_t map, u, v, dir, pn, story[16], sail, shm, shu, shv; } Checkpoint;
static Checkpoint ckpt;

// ---------------------------------------------------------------- actors
#define MAXA 16
Actor A[MAXA];
uint8_t na;
uint8_t battle_boss;
uint8_t mounted;
uint8_t sailing, flying, ship_map = 0xFF, ship_u, ship_v;      // aboard the Gull's Wager / where it is moored
#define CALM (immune || mounted)          // monsters leave you alone while you ride
const ActorType *TY;
static ActorType types_ram[7];
Event events_ram[15];
char map_name[18];
static uint8_t plate_actor = 0xFF;
uint8_t plate_loaded = 0xFF;
uint8_t hud_actor = 0xFF;

// ---------------------------------------------------------------- random
volatile uint16_t loop_count;   // diagnostics: main-loop passes (compare with sys_time)
static uint16_t rs = 0xACE1;
uint8_t rnd(void) {
    rs ^= rs << 7; rs ^= rs >> 9; rs ^= rs << 8;
    return (uint8_t)rs;
}

static uint8_t absd(int16_t a) { return a < 0 ? -a : a; }

// ---------------------------------------------------------------- VRAM helpers
#define VWAIT() while (STAT_REG & STATF_BUSY)

static uint8_t c_tile, c_attr, c_occ;

// map cells come in chunks of 4x2. The last chunk's location is remembered so neighbouring cells skip the lookup.
static int16_t cc_gx = -1, cc_gy = -1;
static const uint8_t *cc_dp;
static uint8_t cc_db;
static void chunk_look(int16_t gx, int16_t gy) {         // caller saves/restores the ROM bank
    uint16_t ci = (uint16_t)gy, chunk, base;
    const uint8_t *p;
    ci <<= nlog;
    ci += (uint16_t)gx;
    ci <<= 1;
    SWITCH_ROM(M.cmap_bank);
    p = M.cmap + ci;
    chunk = p[0] | ((uint16_t)p[1] << 8);
    cc_db = M.dict_bank + (uint8_t)(chunk >> 9);
    chunk &= 511;
    base = chunk << 4; base += chunk << 3;               // * 24
    cc_dp = M.dict + base;
    cc_gx = gx; cc_gy = gy;
}
static void fetch_cell(int16_t cx, int16_t cy) {
    int16_t gx = cx >> 2, gy = cy >> 1;
    uint8_t keep = CURRENT_BANK, o;
    const uint8_t *d;
    if (cx < 0 || cy < 0 || cx >= cells_w || cy >= cells_h) { c_tile = 0; c_attr = 0; c_occ = 0; return; }
    if (gx != cc_gx || gy != cc_gy) chunk_look(gx, gy);
    SWITCH_ROM(cc_db);
    o = (((uint8_t)cy & 1) << 2) | ((uint8_t)cx & 3);
    d = cc_dp + o + o + o;                                // * 3
    c_tile = d[0]; c_attr = d[1]; c_occ = d[2];
    SWITCH_ROM(keep);
}

static inline uint8_t *bgaddr(int16_t cx, int16_t cy) {
    uint16_t a = (uint16_t)cy & 31;
    a <<= 5;
    return (uint8_t *)(0x9800u + a + ((uint16_t)cx & 31));
}

// walk-behind bookkeeping: one bit per BG-map cell (32x32 wrapping): pr_old = marked last pass, pr_now = marked this pass
static uint8_t pr_mark[1024];            // pass number in which the cell last hid someone (0 = never / redrawn)
static uint8_t occ_cell[1024];           // c_occ of every cell currently in the BG map (filled by put_cell)
static uint8_t gen = 2;
static void put_cell(int16_t cx, int16_t cy, uint8_t safe) {
    uint8_t *a = bgaddr(cx, cy);
    uint16_t bi = (uint16_t)cy & 31;
    bi <<= 5; bi |= (uint16_t)cx & 31;
    pr_mark[bi] = 0;
    fetch_cell(cx, cy);
    occ_cell[bi] = c_occ;
    if (safe) {
        VBK_REG = 0; VWAIT(); *a = c_tile;
        VBK_REG = 1; VWAIT(); *a = c_attr;
    } else {
        VBK_REG = 0; *a = c_tile;
        VBK_REG = 1; *a = c_attr;
    }
    VBK_REG = 0;
}

// Fetch a run of n cells along a row (horiz) or column from ROM with one bank switch per chunk, then write them to the BG map.
static uint8_t line_t[24], line_a[24], line_o[24];
static void fetch_line(int16_t cx, int16_t cy, uint8_t n, uint8_t horiz) {
    uint8_t keep = CURRENT_BANK, k = 0;
    while (k < n) {
        int16_t x = horiz ? cx + k : cx, y = horiz ? cy : cy + k;
        const uint8_t *d;
        uint8_t run, step, ux, uy;
        if (x < 0 || y < 0 || x >= cells_w || y >= cells_h) { line_t[k] = 0; line_a[k] = 0; line_o[k] = 0; k++; continue; }
        if ((x >> 2) != cc_gx || (y >> 1) != cc_gy) chunk_look(x >> 2, y >> 1);
        SWITCH_ROM(cc_db);
        ux = (uint8_t)x & 3; uy = (uint8_t)y & 1;
        if (horiz) { run = 4 - ux; step = 3; }
        else { run = uy ? 1 : 2; step = 12; }
        d = cc_dp + ((uy << 2) | ux) * 3;
        if (run > n - k) run = n - k;
        while (run--) { line_t[k] = d[0]; line_a[k] = d[1]; line_o[k] = d[2]; k++; d += step; }
    }
    SWITCH_ROM(keep);
}
static void put_line(uint16_t bi, uint8_t n, uint8_t horiz) {      // bi = BG-map index of the first cell
    uint8_t k;
    for (k = 0; k < n; k++) {
        uint8_t *a = (uint8_t *)(0x9800u + bi);
        pr_mark[bi] = 0; occ_cell[bi] = line_o[k];
        VBK_REG = 0; VWAIT(); *a = line_t[k];
        VBK_REG = 1; VWAIT(); *a = line_a[k];
        if (horiz) bi = (bi & 0x3E0) | ((bi + 1) & 31);
        else bi = (bi + 32) & 1023;
    }
    VBK_REG = 0;
}
static void draw_column(int16_t cx) {
    uint16_t bi = (uint16_t)(cam_cy - 1) & 31;
    bi <<= 5; bi |= (uint16_t)cx & 31;
    fetch_line(cx, cam_cy - 1, 21, 0);
    put_line(bi, 21, 0);
}
static void draw_row(int16_t cy) {
    uint16_t bi = (uint16_t)cy & 31;
    bi <<= 5; bi |= (uint16_t)(cam_cx - 1) & 31;
    fetch_line(cam_cx - 1, cy, 23, 1);
    put_line(bi, 23, 1);
}
static void draw_screen(void) {      // palettes are black while this runs; LCD stays on (no white flash)
    int16_t x, y;
    for (y = cam_cy - 1; y <= cam_cy + 19; y++)
        for (x = cam_cx - 1; x <= cam_cx + 21; x++) put_cell(x, y, 1);
}

// ---------------------------------------------------------------- palettes / fades
static uint16_t scale(uint16_t c, uint8_t lvl) {
    uint8_t r = ((c & 31) * lvl) >> 3, g = (((c >> 5) & 31) * lvl) >> 3, b = (((c >> 10) & 31) * lvl) >> 3;
    uint16_t o = b; o <<= 5; o |= g; o <<= 5; o |= r;
    return o;
}
void apply_pal(uint8_t lvl) {     // lvl 0..8
    uint16_t tmp[32];
    uint8_t i;
    for (i = 0; i < 32; i++) tmp[i] = scale(pal_bg[i], lvl);
    set_bkg_palette(0, 8, tmp);
    for (i = 0; i < 32; i++) tmp[i] = scale(pal_obj[i], lvl);
    set_sprite_palette(0, 8, tmp);
}
void apply_white(void) {
    uint16_t tmp[32]; uint8_t i;
    for (i = 0; i < 32; i++) tmp[i] = 0x7FFF;
    set_bkg_palette(0, 8, tmp);
}
void fade(uint8_t in) {
    uint8_t l;
    for (l = 0; l <= 8; l++) { vsync(); apply_pal(in ? l : 8 - l); vsync(); }
}

// ---------------------------------------------------------------- bank-safe loaders (callable from banked code)
void bank_read(uint8_t bank, uint8_t *dst, const uint8_t *src, uint8_t n) {
    uint8_t keep = CURRENT_BANK;
    SWITCH_ROM(bank); memcpy(dst, src, n); SWITCH_ROM(keep);
}
void bank_bkg_data(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *d) {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(bank);
    while (n) {
        uint8_t k = n;
        if (first < 128 && first + k > 128) k = 128 - first;
        set_bkg_data(first, k, d);
        first += k; n -= k; d += (uint16_t)k * 16u;
    }
    SWITCH_ROM(save);
}
void bank_sprite_data(uint8_t bank, uint8_t first, uint8_t n, const uint8_t *d) {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(bank); if (n) set_sprite_data(first, n, d); SWITCH_ROM(save);
}
void bank_bkg_tiles(uint8_t bank, uint8_t x, uint8_t y, uint8_t w, uint8_t h, const uint8_t *d) {
    uint8_t save = CURRENT_BANK;
    SWITCH_ROM(bank); set_bkg_tiles(x, y, w, h, d); SWITCH_ROM(save);
}

// ---------------------------------------------------------------- input
void read_keys(void) {
    prev_keys = keys; keys = joypad(); pressed = keys & ~prev_keys;
}
void wait_press(uint8_t mask) {
    while (1) { vsync(); read_keys(); if (pressed & mask) return; }
}

// ---------------------------------------------------------------- text (window layer)
void win_char(uint8_t x, uint8_t y, char ch) {
    uint16_t o = y; o <<= 5; o += x;
    uint8_t *a = (uint8_t *)(0x9C00u + o);
    uint8_t g = FONT_BASE + font_map[(uint8_t)ch & 127];
    VBK_REG = 0; VWAIT(); *a = g;
    VBK_REG = 1; VWAIT(); *a = 0x8F;          // palette 7, VRAM bank 1, above sprites
    VBK_REG = 0;
}
void win_text(uint8_t x, uint8_t y, const char *s) {
    while (*s) { win_char(x++, y, *s++); }
}
void win_fill(uint8_t y, char c) {
    uint8_t i;
    for (i = 0; i < 20; i++) win_char(i, y, c);
}
void num_text(uint8_t x, uint8_t y, uint16_t v) {
    char b[6]; uint8_t i = 5;
    b[5] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v);
    win_text(x, y, b + i);
}

void show_banner(const char *s) {
    uint8_t len = strlen(s);
    win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' ');
    win_text((20 - len) >> 1, 1, s);
    move_win(7, 120);
    SHOW_WIN;
    banner_timer = 150;
    hud_actor = 0xFE;
}

// ---------------------------------------------------------------- map logic
uint8_t logic_at(uint8_t u, uint8_t v) {
    uint16_t i = u; i <<= nlog; i += v;
    uint8_t keep = CURRENT_BANK, r;
    SWITCH_ROM(M.logic_bank);
    r = M.logic[i];
    SWITCH_ROM(keep);
    return r;
}

uint8_t actor_at(int16_t u, int16_t v, uint8_t except) {
    uint8_t i;
    for (i = 0; i < na; i++) {
        Actor *a = &A[i];
        if (!(a->flags & AF_ACTIVE) || i == except) continue;
        uint8_t s = TY[a->type].size;
        if ((uint16_t)(u - a->u) < s && (uint16_t)(v - a->v) < s) return i;
    }
    return 0xFF;
}

// for banked code: a map cell's logic byte (bit 0 solid, high nibble event id), bank restored
uint8_t map_cell(uint8_t u, uint8_t v) { return logic_at(u, v); }

void actor_snap(Actor *a) {
    uint16_t x = a->u; x += a->v; x *= 16u; x += 16u * TY[a->type].size;
    a->px = x;
    a->py = (int16_t)((int16_t)a->u - (int16_t)a->v) * 8 + n8;
}

// distance (in diamonds) from the hero to an actor's footprint
uint8_t hero_dist(Actor *a) {
    int16_t du = (int16_t)hu - a->u, dv = (int16_t)hv - a->v;
    if (TY[a->type].size == 2) { if (du > 0) du--; if (dv > 0) dv--; }
    uint8_t x = absd(du), y = absd(dv);
    return x > y ? x : y;
}

// ---------------------------------------------------------------- sprites
static uint8_t oam_next;
static void spr(int16_t x, int16_t y, uint8_t tile, uint8_t prop) {   // x, y = screen top-left
    if (oam_next >= 40) return;
    if (x <= -8 || x >= 160 || y <= -16 || y >= 144) return;
    set_sprite_tile(oam_next, tile);
    set_sprite_prop(oam_next, prop);
    move_sprite(oam_next, x + 8, y + 16);
    oam_next++;
}

// OAM x = screen x + 8, OAM y = screen y + 16. 8-bit wrap-around hides anything fully off-screen, so no per-cell checks.
static void draw_hero(void) {
    uint8_t back = (hdir == DIR_NE || hdir == DIR_NW);
    uint8_t flip = (hdir == DIR_SW || hdir == DIR_NW);
    uint8_t anim = 0, f, L, c, r, tile, x0, y0, x;
    if (hmoving && hframe < 4) anim = hparity ? 2 : 1;
    if (mounted) {                                              // Caelum on Comet: 4x3 sprites, head cells in hero palette 0, the rest chest palette 3
        uint8_t fm = back ? 2 : 0, prop;
        if (hmoving && hframe < 4) fm++;
        tile = 0;
        while (fm--) tile += 24;
        x0 = (uint8_t)((int16_t)hx - (int16_t)cam_x - 8);
        y0 = (uint8_t)((int16_t)hy - 28 - (int16_t)cam_y);
        for (c = 0; c < 4; c++) {
            x = x0 + ((flip ? 3 - c : c) << 3);
            for (r = 0; r < 3; r++, tile += 2) {
                if (oam_next >= 40) return;
                prop = (r == 0 && (c == 1 || c == 2)) ? 0 : 3;
                if (flip) prop |= S_FLIPX;
                shadow_OAM[oam_next].y = y0 + (r << 4);
                shadow_OAM[oam_next].x = x;
                shadow_OAM[oam_next].tile = tile;
                shadow_OAM[oam_next].prop = prop;
                oam_next++;
            }
        }
        return;
    }
    f = (back ? 3 : 0) + anim;
    x0 = (uint8_t)((int16_t)hx - (int16_t)cam_x);
    y0 = (uint8_t)((int16_t)hy - 11 - (int16_t)cam_y);        // top (hy - 27) + 16
    for (L = 0; L < 2; L++) {
        tile = (f << 4) | (L << 3);
        for (c = 0; c < 2; c++) {
            x = x0 + ((flip ? 1 - c : c) << 3);
            for (r = 0; r < 2; r++, tile += 2) {
                if (oam_next >= 40) return;
                shadow_OAM[oam_next].y = y0 + (r << 4);
                shadow_OAM[oam_next].x = x;
                shadow_OAM[oam_next].tile = tile;
                shadow_OAM[oam_next].prop = L | (flip ? S_FLIPX : 0);
                oam_next++;
            }
        }
    }
}

static int16_t actor_top(Actor *a) {
    const ActorType *t = &TY[a->type];
    return (int16_t)a->py + 3 - (t->sh << 4) - (int16_t)cam_y + (t->kind == K_DOOR ? 5 : 0);
}

static void draw_actor(Actor *a) {
    const ActorType *t = &TY[a->type];
    uint8_t kind = t->kind, sw = t->sw, sh = t->sh, prop = t->attr;
    uint8_t f, flip = 0, c, r, tile, x0, y0, x;
    if (kind == K_CHEST) f = (a->flags & AF_OPEN) ? 1 : 0;
    else if (kind >= K_CRYSTAL) f = 0;
    else {
        uint8_t back = (a->dir == DIR_NE || a->dir == DIR_NW);
        uint8_t half = t->speed ? 4 : 8;
        flip = (a->dir == DIR_SW || a->dir == DIR_NW);
        f = (back ? 2 : 0) + ((a->moving && a->frame < half) ? 1 : 0);
    }
    tile = t->tile0;
    if (f) { uint8_t per = (uint8_t)(sw * sh); per <<= 1; while (f--) tile += per; }    // tiles per frame = sw * sh * 2
    x0 = (uint8_t)((int16_t)a->px - (int16_t)cam_x - (sw << 2) + 8);
    y0 = (uint8_t)(actor_top(a) + 16);
    if (flip) prop |= S_FLIPX;
    for (c = 0; c < sw; c++) {
        x = x0 + ((flip ? sw - 1 - c : c) << 3);
        for (r = 0; r < sh; r++, tile += 2) {
            if (oam_next >= 40) return;
            shadow_OAM[oam_next].y = y0 + (r << 4);
            shadow_OAM[oam_next].x = x;
            shadow_OAM[oam_next].tile = tile;
            shadow_OAM[oam_next].prop = prop;
            oam_next++;
        }
    }
}

static uint8_t on_screen(uint16_t px, uint16_t py) {
    int16_t x = (int16_t)px - (int16_t)cam_x, y = (int16_t)py - (int16_t)cam_y;
    return x > -24 && x < 184 && y > -4 && y < 180;
}

static uint8_t dl_who[MAXA + 1];
static uint8_t dl_n;
void draw_all(void) {
    uint8_t i, j;
    uint16_t ys[MAXA + 1];
    dl_n = 0;
    // collect: hero = 0xFF
    dl_who[dl_n] = 0xFF; ys[dl_n] = hy; dl_n++;
    for (i = 0; i < na; i++) {
        Actor *a = &A[i];
        if ((a->flags & AF_ACTIVE) && on_screen(a->px, a->py)) {
            dl_who[dl_n] = i; ys[dl_n] = a->py + (TY[a->type].size == 2 ? 8 : 0); dl_n++;
        }
    }
    PROF(8);
    // insertion sort: front-most (largest y) first -> lowest OAM index -> drawn on top
    for (i = 1; i < dl_n; i++) {
        uint16_t y = ys[i]; uint8_t w = dl_who[i];
        j = i;
        while (j > 0 && ys[j - 1] < y) { ys[j] = ys[j - 1]; dl_who[j] = dl_who[j - 1]; j--; }
        ys[j] = y; dl_who[j] = w;
    }
    PROF(9);
    oam_next = 0;
    // level plate (always on top)
    if (plate_actor != 0xFF && (A[plate_actor].flags & AF_ACTIVE)) {
        Actor *a = &A[plate_actor];
        int16_t x = (int16_t)a->px - (int16_t)cam_x - 8;
        // plates sit just above the art (art starts a few rows into the sprite box)
        int16_t y = actor_top(a) + ((TY[a->type].sh == 1) ? -5 : (TY[a->type].sw == 4) ? -2 : 0);
        spr(x, y, PLATE_TILE, 2);
        spr(x + 8, y, PLATE_TILE + 2, 2);
    }
    PROF(10);
    for (i = 0; i < dl_n; i++) {
        if (dl_who[i] == 0xFF) draw_hero();
        else draw_actor(&A[dl_who[i]]);
    }
    PROF(11);
    for (i = oam_next; i < 40; i++) move_sprite(i, 0, 0);
}

// ---------------------------------------------------------------- walk-behind (BG priority)
#define MAXP 64
static uint16_t pbi[MAXP], nbi[MAXP];     // BG-map cell indexes marked last pass / this pass
static uint8_t pn, nn;

// Everything here runs every frame, so it is written for SDCC: 8-bit cell coords, row pointers computed once per row.
static void prio_box(int16_t x0, int16_t x1, int16_t y0, int16_t y1, uint16_t foot) {
    uint8_t x, y, xa, xb, ya, yb, g1 = gen - 1;
    x0 >>= 3; x1 >>= 3; y0 >>= 3; y1 >>= 3;
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > 254) x1 = 254;
    if (y1 > 126) y1 = 126;
    xa = x0; xb = x1; ya = y0; yb = y1;
    for (y = ya; y <= yb && y < 127; y++) {
        uint16_t row = y & 31, cy8 = y;
        uint8_t *orow, *mrow;
        row <<= 5; cy8 <<= 3;
        orow = occ_cell + row; mrow = pr_mark + row;
        for (x = xa; x <= xb; x++) {
            uint8_t o = orow[x & 31], k;
            if (!o) continue;
            if (foot >= cy8 + o) continue;
            k = x & 31;
            if (mrow[k] == gen) continue;                      // already marked this pass
            if (mrow[k] != g1) {                               // not hiding last pass either: set the priority bit in place
                uint8_t *a = (uint8_t *)(0x9800u + row + k);
                VBK_REG = 1; VWAIT(); *a |= 0x80; VBK_REG = 0;
            }
            mrow[k] = gen;
            if (nn < MAXP) nbi[nn++] = row + k;
        }
    }
}

void update_prio(void) {
    uint8_t i;
    nn = 0;
    if (++gen == 0) { memset(pr_mark, 0, 1024); gen = 2; }
    if (mounted) prio_box((int16_t)hx - 16, (int16_t)hx + 15, (int16_t)hy - 40, (int16_t)hy + 3, hy);
    else prio_box((int16_t)hx - 8, (int16_t)hx + 7, (int16_t)hy - 20, (int16_t)hy + 3, hy);
    for (i = 0; i < dl_n; i++) {
        uint8_t w = dl_who[i];
        if (w == 0xFF) continue;
        Actor *a = &A[w];
        const ActorType *t = &TY[a->type];
        int16_t half = t->sw << 2;
        uint16_t foot = a->py + (t->size == 2 ? 8 : 0);
        prio_box((int16_t)a->px - half, (int16_t)a->px + half - 1, (int16_t)a->py + 3 - (t->sh << 4) + 4, (int16_t)a->py + 3, foot);
    }
    for (i = 0; i < pn; i++) {                                 // hid someone last pass but not now: back to normal
        uint16_t bi = pbi[i];
        if (pr_mark[bi] == (uint8_t)(gen - 1)) {
            uint8_t *a = (uint8_t *)(0x9800u + bi);
            VBK_REG = 1; VWAIT(); *a &= 0x7F; VBK_REG = 0;
        }
    }
    pn = nn;
    for (i = 0; i < nn; i++) pbi[i] = nbi[i];
}

// ---------------------------------------------------------------- camera
static void calc_cam(void) {
    int16_t x = (int16_t)hx - 80, y = (int16_t)hy - 84;
    if (x < 0) x = 0;
    if (y < 0) y = 0;
    if (x > (int16_t)map_w - 160) x = map_w - 160;
    if (y > (int16_t)map_h - 144) y = map_h - 144;
    cam_x = x; cam_y = y;
}

static void scroll_camera(void) {
    int16_t ncx_, ncy_;
    calc_cam();
    ncx_ = cam_x >> 3; ncy_ = cam_y >> 3;
    while (ncy_ > cam_cy) { cam_cy++; draw_row(cam_cy + 19); }
    while (ncy_ < cam_cy) { cam_cy--; draw_row(cam_cy - 1); }
    while (ncx_ > cam_cx) { cam_cx++; draw_column(cam_cx + 21); }
    while (ncx_ < cam_cx) { cam_cx--; draw_column(cam_cx - 1); }
}

// ---------------------------------------------------------------- HUD: nearest mob name + plate
static void load_plate(uint8_t idx) {
    if (plate_loaded == idx) return;
    uint8_t keep = CURRENT_BANK;                 // callers may be banked code (battle() lives in the AI bank): always restore
    uint16_t off = idx; off *= 32u;
    plate_loaded = idx;
    SWITCH_ROM(PLATE_BANK);
    set_sprite_data(PLATE_TILE, 1, plate_tiles + off);
    set_sprite_data(PLATE_TILE + 2, 1, plate_tiles + off + 16);
    SWITCH_ROM(keep);
}

static void update_hud(void) {
    uint8_t i, best = 0xFF, bd = 4;
    for (i = 0; i < na; i++) {
        Actor *a = &A[i];
        if (!(a->flags & AF_ACTIVE) || TY[a->type].kind != K_MOB) continue;
        uint8_t d = hero_dist(a);
        if (d < bd) { bd = d; best = i; }
    }
    plate_actor = best;
    if (best != 0xFF) {
        uint8_t lv = TY[A[best].type].level;
        load_plate(lv >= hero_level + 10 ? 0 : lv);
    }
    if (banner_timer) return;
    if (best != hud_actor) {
        hud_actor = best;
        if (best == 0xFF) { HIDE_WIN; return; }
        win_fill(0, ' ');
        win_text(1, 0, TY[A[best].type].name);
        move_win(7, 136);
        SHOW_WIN;
    }
}

// ---------------------------------------------------------------- map loading
static void set_hero(uint8_t u, uint8_t v, uint8_t dir) {
    hu = u; hv = v; hdir = dir; hmoving = 0;
    uint16_t x = u; x += v; x *= 16u; hx = x + 16;
    hy = ((int16_t)u - (int16_t)v) * 8 + n8;
}


void finish_screen(void) {        // screen is black; redraw and fade in
    pn = 0; memset(pr_mark, 0, 1024); hud_actor = 0xFE;
    SCX_REG = cam_x; SCY_REG = cam_y;
    draw_screen();
    update_hud();
    draw_all();
    apply_pal(0);
    DISPLAY_ON;
    update_prio();
    fade(1);
}

void reload_map_gfx(void);
static void take_checkpoint(void);
void set_mount(uint8_t on) { mounted = on != 0; sailing = on == 2; flying = on == 3; load_hero_gfx(on); music_for_map(cur_map); }

void load_map(uint8_t id, uint8_t u, uint8_t v, uint8_t dir) {
    uint8_t keep = CURRENT_BANK;
    if (mounted && id != 1 && id != 17 && id != 28 && id != 31 && id != 41 && id != 56 && id != 10) set_mount(0);
    apply_pal(0);
    HIDE_WIN; banner_timer = 0;
    cur_map = id;
    SWITCH_ROM(META_BANK);
    memcpy(&M, &maps[id], sizeof(MapDesc));
    cc_gx = -1;
    if (u == 0xFF) { u = M.su; v = M.sv; dir = M.sdir; }
    memcpy(types_ram, M.types, sizeof(ActorType) * M.ntypes);
    SWITCH_ROM(EV_BANK); memcpy(events_ram, M.events, sizeof(Event) * M.nevents); SWITCH_ROM(META_BANK);
    strcpy(map_name, M.name);
    TY = types_ram;
    n = M.n;
    nlog = (n == 64) ? 6 : (n == 32) ? 5 : 4;
    n8 = n; n8 *= 8u;
    map_w = n; map_w *= 32u; map_h = map_w >> 1;
    cells_w = map_w >> 3; cells_h = map_h >> 3;
    reload_map_gfx();
    set_hero(u, v, dir);
    spawn_actors();
    plate_actor = 0xFF;
    calc_cam();
    cam_cx = cam_x >> 3; cam_cy = cam_y >> 3;
    finish_screen();
    show_banner(map_name);
    take_checkpoint();
    music_for_map(id);
    SWITCH_ROM(keep);
}

void menu_closed(void) {
    if (M.ntiles > 384) reload_map_gfx();     // portraits borrowed VRAM bank 1 tiles 128-163
    apply_pal(8);
}
void reload_map_gfx(void) {
    uint8_t i, keep = CURRENT_BANK;
    SWITCH_ROM(M.tiles_bank);
    VBK_REG = 0;
    if (M.ntiles > 128) { set_bkg_data(0, 128, M.tiles); set_bkg_data(128, (M.ntiles > 256 ? 256 : M.ntiles) - 128, M.tiles + 128 * 16); }
    else set_bkg_data(0, M.ntiles, M.tiles);
    if (M.ntiles > 256) {
        VBK_REG = 1;
        uint16_t rest = M.ntiles - 256;
        if (rest > 128) { set_bkg_data(0, 128, M.tiles + 256 * 16); set_bkg_data(128, rest - 128, M.tiles + 384 * 16); }
        else set_bkg_data(0, rest, M.tiles + 256 * 16);
        VBK_REG = 0;
    }
    // actor sprite tiles -> VRAM bank 1, tiles 0..127
    SWITCH_ROM(M.spr_bank);
    if (M.nspr) { VBK_REG = 1; set_sprite_data(0, M.nspr, M.spr); VBK_REG = 0; }   // n==0 would load 256 tiles and clobber the font
    SWITCH_ROM(META_BANK);
    for (i = 0; i < 32; i++) pal_bg[i] = M.pal[i];
    for (i = 0; i < 8; i++) pal_obj[i] = hero_pal[i];
    for (i = 0; i < 8; i++) pal_obj[8 + i] = misc_pal[i];
    for (i = 0; i < 4; i++) pal_obj[8 + i] = M.opal[i];         // palette 2: level plates, or the crystal in towns
    for (i = 0; i < 16; i++) pal_obj[16 + i] = M.opal[4 + i];
    SWITCH_ROM(keep);
}

// ---------------------------------------------------------------- UI wrappers (bodies live in ui.c, banked)
static void dialog(const char *str) {
    banner_timer = 0;
    dialog_box(str);
    hud_actor = 0xFE;
}
void dialog_id(uint8_t id) {
    banner_timer = 0;
    dialog_id_box(id);
    hud_actor = 0xFE;
}
static void open_menu(void) {
    banner_timer = 0;
    party_menu(cur_map == 1 || cur_map == 17);
    hud_actor = 0xFE;
}

// ---------------------------------------------------------------- checkpoint / game over
static void take_checkpoint(void) {
    memcpy(ckpt.party, party, sizeof(party));
    memcpy(ckpt.inv, inv, sizeof(inv));
    ckpt.gp = gp;
    memcpy(ckpt.chest_flags, chest_flags, sizeof(chest_flags));
    ckpt.map = cur_map; ckpt.u = hu; ckpt.v = hv; ckpt.dir = hdir;
    ckpt.pn = party_n; memcpy(ckpt.story, story, 16);
    ckpt.sail = sailing ? 1 : flying ? 2 : 0; ckpt.shm = ship_map; ckpt.shu = ship_u; ckpt.shv = ship_v;
}

void game_over(void) {
    game_over_screen();
    if (last_slot != 0xFF && load_slot(last_slot)) { load_map(load_map_id, load_u, load_v, load_dir); if (sailing) set_mount(2); return; }
    memcpy(party, ckpt.party, sizeof(party));
    memcpy(inv, ckpt.inv, sizeof(inv));
    gp = ckpt.gp;
    memcpy(chest_flags, ckpt.chest_flags, sizeof(chest_flags));
    party_n = ckpt.pn; memcpy(story, ckpt.story, 16);
    sailing = ckpt.sail == 1; flying = ckpt.sail == 2; mounted = ckpt.sail != 0; ship_map = ckpt.shm; ship_u = ckpt.shu; ship_v = ckpt.shv;
    load_map(ckpt.map, ckpt.u, ckpt.v, ckpt.dir);
    set_mount(sailing ? 2 : flying ? 3 : 0);
}

// ---------------------------------------------------------------- battle
// ---------------------------------------------------------------- events
// run_event() and interact() live in ai.c (banked) to keep bank 0 free
void try_move(uint8_t dir) {
    int16_t nu = (int16_t)hu + DU[dir], nv = (int16_t)hv + DV[dir];
    hdir = dir;
    if (nu < 0 || nv < 0 || nu >= n || nv >= n) return;
    uint8_t ai = actor_at(nu, nv, 0xFF);
    if (ai != 0xFF) {
        if (TY[A[ai].type].kind == K_MOB && !CALM) battle(ai, (A[ai].dir == dir) ? BATTLE_PRE : BATTLE_NORMAL);
        else if (TY[A[ai].type].kind == K_DOOR) open_gate(ai);
        return;
    }
    uint8_t lg = logic_at(nu, nv);
    if (flying) {                                    // the Skylark soars over everything
    } else if (sailing) {
        if (!(lg & 4)) {                             // not open water: forest and rock stop the ship, plain land is a beach
            if (lg & 3) return;
            ship_land();                             // step ashore; the ship stays moored behind us
        }
    } else {
        if (mounted && (lg & 2)) return;             // too thick for a horse
        if (lg & 1) {
            if (lg >> 4) {
                run_event(lg >> 4);     // doors, signs, save crystals
            }
            return;
        }
    }
    hu = nu; hv = nv; hmoving = 1; hframe = 0;
}

static void step_hero(void) {
    hx += PDX[hdir]; hy += PDY[hdir];
    hframe++;
    if (mounted) { hx += PDX[hdir]; hy += PDY[hdir]; hframe++; }
    if (hframe >= STEP_FRAMES) {
        hmoving = 0; hparity ^= 1;
        uint8_t lg = logic_at(hu, hv);
        if (sailing) sea_tick();                         // sea monsters
        if (lg >> 4) run_event(lg >> 4);
        else if (lg & 8) try_move(hdir);                 // ice: keep sliding until something stops us
    }
}

// ---------------------------------------------------------------- main
static const uint8_t zero16[16] = { 0 };

BANKREF_EXTERN(music_tick)
static void music_vbl(void) {                 // 60 Hz music tick from the VBlank interrupt
    uint8_t b = CURRENT_BANK;
    SWITCH_ROM(BANK(music_tick));
    music_tick();
    SWITCH_ROM(b);
}

void main(void) {
    uint8_t i;
#ifndef TEST_NOMUSIC
    add_VBL(music_vbl);
#endif
    DISPLAY_OFF;
    cpu_fast();
    SPRITES_8x16;
    SWITCH_ROM(HERO_BANK);
    set_sprite_data(0, HERO_NTILES, hero_tiles);
    SWITCH_ROM(CHEST_BANK);
    set_sprite_data(CHEST_TILE, 16, chest_tiles);      // chest (8) + save crystal (8)
    set_sprite_data(PLATE_TILE + 1, 1, zero16);
    set_sprite_data(PLATE_TILE + 3, 1, zero16);
    SWITCH_ROM(FONT_BANK);
    VBK_REG = 1; set_bkg_data(FONT_BASE, FONT_N, font_tiles); VBK_REG = 0;
    for (i = 0; i < 8; i++) pal_obj[i] = hero_pal[i];
    for (i = 0; i < 8; i++) pal_obj[8 + i] = misc_pal[i];
    SHOW_BKG;
    {   uint8_t tr = title_screen();
    if (tr == 1) { load_map(load_map_id, load_u, load_v, load_dir); if (sailing) set_mount(2); }
    else {
        new_game();
        if (tr == 2) ng_plus();
#if !defined(TEST_START) || defined(TEST_INTRO)
        intro_scene();
#endif
#ifdef TEST_PARTY
        recruit(1); recruit(2); recruit(3); STORY_SET(ST_WREN);
#endif
#ifdef TEST_KEYS
        dkeys = 2; STORY_SET(ST_MAP); STORY_SET(ST_COMPASS); STORY_SET(ST_BKEY);
#endif
#ifdef TEST_ONE
        recruit(1); STORY_SET(ST_WREN);
#endif
#ifdef TEST_TWO
        recruit(1); recruit(2); STORY_SET(ST_WREN); STORY_SET(ST_ELEXA);
#ifdef TEST_XP
        { uint8_t q; for (q = 0; q < party_n; q++) party[q].xp += TEST_XP; }
#endif
#endif
#ifdef TEST_LVL
        { uint8_t q; for (q = 0; q < party_n; q++) hero_catchup(q, TEST_LVL); }
#endif
#ifdef TEST_CAPS
        { uint8_t q; for (q = 0; q < party_n; q++) party[q].learned |= 0x18; }
#endif
#ifdef TEST_WPN
        { uint8_t q; for (q = 0; q < party_n; q++) { party[q].wpn += TEST_WPN; party[q].arm += TEST_ARM; } }
#endif
#ifdef TEST_CORVIN
        recruit(1); recruit(2); recruit(3); STORY_SET(ST_WREN); STORY_SET(ST_ELEXA); STORY_SET(ST_AURELIE); STORY_SET(ST_HYDRA);
        depart_hero(); STORY_SET(ST_CORVIN); recruit(CLS_THIEF);
#endif
#ifdef TEST_ELEXA
        recruit(2); STORY_SET(ST_ELEXA);
#endif
#ifdef TEST_GOLEMDONE
        STORY_SET(ST_GOLEM);
#endif
#ifdef TEST_HOOK
        STORY_SET(ST_HOOK);
#endif
#ifdef TEST_HYDRADONE
        STORY_SET(ST_HYDRA);
#endif
#ifdef TEST_PICK
        STORY_SET(ST_PICK);
#endif
#ifdef TEST_WIGHT
        STORY_SET(ST_WIGHT);
#endif
#ifdef TEST_STEED
        STORY_SET(ST_WIGHT); STORY_SET(ST_STEED);
#endif
#ifdef TEST_STRONG
        for (i = 0; i < 4; i++) hero_catchup(i, 14);
#endif
#ifdef TEST_REC
        { static const uint8_t tr_[] = { TEST_REC }; uint8_t q; for (q = 0; q < sizeof tr_; q++) recruit(tr_[q]); }
#endif
#ifdef TEST_SETF
        { static const uint8_t tf_[] = { TEST_SETF }; uint8_t q; for (q = 0; q < sizeof tf_; q++) STORY_SET(tf_[q]); }
#endif
#ifdef TEST_START
        load_map(TEST_START);
#ifdef TEST_SONG
        music_play(TEST_SONG);
#endif
#ifdef TEST_SHIP
        STORY_SET(ST_SHIP); set_mount(2);
#endif
#ifdef TEST_RETURNED
        STORY_SET(ST_RETURNED);
#endif
#ifdef TEST_INN
        inn();
#endif
#ifdef TEST_SFX
        music_stop(); sfx_play(TEST_SFX);
#endif
#ifdef TEST_LEVER
        STORY_SET(32);
#endif
#ifdef TEST_KEYS2
        dkeys = 3; STORY_SET(ST_MAP); STORY_SET(ST_COMPASS); STORY_SET(ST_BKEY);
#endif
#ifdef TEST_HEROES
        recruit(CLS_DRAGOON); recruit(CLS_DRUID); recruit(CLS_NECRO); STORY_SET(ST_YSOLDE); STORY_SET(ST_BRAMBLE); STORY_SET(39);
#endif
#ifdef TEST_DLG
        dialog_id(TEST_DLG);
#endif
#ifdef TEST_ENDING
        ending_roll();
#endif
#ifdef TEST_PEARLS
        story[13] = 0x1F; STORY_SET(ST_LANTERN);
#endif
#ifdef TEST_FLY
        STORY_SET(ST_AIRSHIP); set_mount(3);
#endif
#ifdef TEST_WINGS
        STORY_SET(ST_WINGS); STORY_SET(89); STORY_SET(90); STORY_SET(91);
#endif
#ifdef TEST_FROSTKEYS
        STORY_SET(73); STORY_SET(74); STORY_SET(75); STORY_SET(ST_FIRE);
#endif
#ifdef TEST_ANKHAR
        STORY_SET(ST_ANKHAR);
#endif
#ifdef TEST_YS
        STORY_SET(ST_YSOLDE);
#endif
#ifdef TEST_VESPERFLAG
        STORY_SET(ST_VESPER);
#endif
#ifdef TEST_CORVINFLAG
        STORY_SET(ST_CORVIN);
#endif
#ifdef TEST_TOMBKEYS
        STORY_SET(45); STORY_SET(46); STORY_SET(47); STORY_SET(ST_MIRROR);
#endif
#ifdef TEST_SF
        scene_fight(TEST_SF);
#endif
#ifdef TEST_FIGHT
        { uint8_t q; for (q = 0; q < na; q++) if (TY[A[q].type].enemy == TEST_FIGHT) { battle(q, 0); break; } }
#endif
#else
        load_map(0, 0xFF, 0, 0);          // 0xFF = use the map's own start position
#endif
    }
    }

    while (1) {
        vsync();
        PROF(0);
        SCX_REG = cam_x; SCY_REG = cam_y;
        read_keys();
        if (banner_timer) { if (--banner_timer == 0) { HIDE_WIN; hud_actor = 0xFE; } }
        if (!hmoving) {
            if (pressed & J_A) interact();
            else if (pressed & J_START) open_menu();
            else if (pressed & J_B) {
                if (STORY_GET(ST_AIRSHIP) && !sailing && (cur_map == 1 || cur_map == 17 || cur_map == 28 || cur_map == 31 || cur_map == 41 || cur_map == 56)) {
                    if (flying) { if (logic_at(hu, hv) & 7) show_banner("NO PLACE TO LAND"); else set_mount(0); }
                    else if (mounted) set_mount(0);
                    else set_mount(3);
                } else if ((cur_map == 1 || cur_map == 17 || cur_map == 10) && STORY_GET(ST_STEED) && !sailing) set_mount(!mounted);
            }
            else if (pressed & J_SELECT) { if (flying) { uint8_t d = fly_menu(); if (d && d != cur_map) { fade(0); load_map(d, 0xFF, 0, 0); } } else if (IN_DUNGEON) { banner_timer = 0; dungeon_map(); hud_actor = 0xFE; } }
            else if (keys & J_UP) try_move(DIR_NE);
            else if (keys & J_RIGHT) try_move(DIR_SE);
            else if (keys & J_DOWN) try_move(DIR_SW);
            else if (keys & J_LEFT) try_move(DIR_NW);
        }
        PROF(1);
        if (hmoving) step_hero();
        PROF(2);
        for (i = 0; i < na; i++) actor_ai(i);
        PROF(3);
#ifdef TEST_CALM
        immune = 200;
#endif
        if (immune) immune--;
        if (race_t) race_t--;
#ifdef TEST_CYCLE
        { static uint8_t cyc, ct; if (++ct >= 140) { ct = 0; fade(0); load_map(cyc, 0xFF, 0, 0); if (++cyc >= NMAPS) cyc = 0; } }
#endif
        scroll_camera();
        PROF(4);
        if (!(loop_count & 3) || banner_timer == 1) update_hud();     // nearest-mob scan is slow: 15 Hz is plenty
        PROF(5);
        draw_all();
        PROF(6);
        update_prio();
        PROF(7);
#ifdef TEST_PROF
        memcpy((void *)0xDF40, (void *)0xDF00, 32);
#endif
        loop_count++;
        if (++play_frm >= 60) { play_frm = 0; if (++play_sec >= 60) { play_sec = 0; if (play_min < 59999u) play_min++; } }
    }
}
