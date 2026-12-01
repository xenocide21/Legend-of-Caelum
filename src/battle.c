// Legend of Caelum - battle engine (v0.3). Lives in its own ROM bank with its data (battle_data.c).
// Turn-based, Final Fantasy style: everyone picks a command, then actions resolve in speed order.
// Screen: rows 0-1 message bar, rows 2-12 field (enemies left as BG art, party right as sprites),
// row 13 rule, rows 14-17 party panel. Popup menus are drawn over the field and restored after.
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "gen/battle_data.h"
#include "game.h"

#define VWAIT() while (STAT_REG & STATF_BUSY)
#define UIA 0x8F                 // UI text: BG palette 7, VRAM bank 1, drawn above sprites
#define EN_TILE0 BT_BG_NTILES    // enemy art follows the backdrop in VRAM
#define SPR_PARTY 0              // battle sprite tiles in VRAM bank 1
#define SPR_DIGIT 112
#define SPR_CURSOR 132

// ---------------------------------------------------------------- data
#define EL_FIRE 1
#define EL_ICE 2
#define EL_STORM 4
#define EL_HOLY 8
typedef struct { uint8_t level; uint16_t hp; uint8_t atk, def, mdef, spd, weak; uint16_t xp, gp; uint8_t skill_pct; } EnemyDef;
static char nbuf[13];
static const char *btname(const uint8_t *t, uint16_t i) { bank_read(BATTLE_DATA_BANK, nbuf, t + i * 13u, 13); return nbuf; }   // names live in the gfx bank
#define ename(e, sk) btname(bt_names, (uint16_t)(e) * 2 + (sk))
#define abname(i) btname(bt_abn, (i))
#ifdef TEST_AUTO
extern uint16_t test_hpx, test_atkx;
#endif
static EnemyDef edc;
static uint16_t sc16(uint16_t v, uint16_t m) { uint32_t r = (uint32_t)v * m; r >>= 8; return r > 65535u ? 65535u : (uint16_t)r; }
static uint8_t sc8(uint8_t v, uint16_t m) { uint32_t r = (uint32_t)v * m; r >>= 8; return r > 255u ? 255u : (uint8_t)r; }
// enemy base stats live in the data bank; every area (and scripted fight) scales them by its own natural-level multipliers (bt_ms)
static const EnemyDef *edg(uint8_t i) {
    uint16_t m[6]; uint8_t r = fight_ms != 0xFF ? fight_ms : i >= 22 ? 58 + i - 22 : cur_map;
    bank_read(BATTLE_DATA_BANK, (uint8_t *)&edc, bt_ed + (uint16_t)i * 13, 13);
    bank_read(BATTLE_DATA_BANK, (uint8_t *)m, bt_ms + (uint16_t)r * 14, 12);
    edc.hp = sc16(edc.hp, m[0]); edc.atk = sc8(edc.atk, m[1]); edc.def = sc8(edc.def, m[2]); edc.mdef = sc8(edc.mdef, m[3]);
    edc.xp = sc16(edc.xp, m[4]); edc.gp = sc16(edc.gp, m[5]);
    if (cur_map >= 48 && cur_map < 56) {              // Citadel: each shadow guardian has its own tuning on top of its area (1/16 units: hp, atk)
        static const uint8_t SHX[6][2] = { { 19, 18 }, { 18, 17 }, { 16, 16 }, { 12, 14 }, { 15, 15 }, { 16, 16 } };
        uint8_t q = i == 6 ? 0 : i == 7 ? 1 : i == 8 ? 2 : i == 13 ? 3 : i == 18 ? 4 : i == 21 ? 5 : 6;
        if (q < 6) { edc.hp = sc16(edc.hp, (uint16_t)SHX[q][0] << 4); edc.atk = sc8(edc.atk, (uint16_t)SHX[q][1] << 4); }
    }
    bank_read(BATTLE_DATA_BANK, &edc.level, bt_ms + (uint16_t)r * 14 + 12, 1);
#ifdef TEST_AUTO
    if (test_hpx) { uint32_t hv = (uint32_t)edc.hp * test_hpx / 100u; uint16_t av = (uint16_t)edc.atk * test_atkx / 100u; edc.hp = hv > 65535u ? 65535u : (uint16_t)hv; edc.atk = av > 255u ? 255u : (uint8_t)av; }
#endif
    return &edc;
}
#define E_WIGHT 6
#define E_GOLEM 7

#define AB_PHYS 0
#define AB_PHYS2 1
#define AB_PIN 2
#define AB_MAGIC 3
#define AB_SLEEP 4
#define AB_HEAL 5
#define AB_PROTECT 6
#define AB_RAISE 7
#define AB_PROVOKE 8
#define AB_STEAL 9
#define AB_DRAIN 10
#define AB_ALLM 11      // magic on every foe (capstones)
#define AB_ECL 12       // like AB_ALLM, but the caster pays a quarter of max HP
#define AB_REVALL 13    // revive and fully heal the whole party
#define T_ENEMY 0
#define T_ENEMIES 1
#define T_ALLY 2
#define T_ALLIES 3
#define T_SELF 4
typedef struct { uint8_t cost, kind, power, elem, tgt; } Ability;
static Ability abc;
static const Ability *abget(uint8_t i) { bank_read(BATTLE_DATA_BANK, (uint8_t *)&abc, bt_abs + (uint16_t)i * 5, 5); return &abc; }   // stats live in the gfx bank
static const uint8_t CLS_AB0[8] = { 0, 3, 6, 10, 14, 17, 20, 24 };
static const uint8_t CLS_ABN[8] = { 3, 3, 4, 4, 3, 3, 4, 3 };
static const uint8_t CAP_ID[8] = { 0, 0, 29, 28, 0, 0, 30, 27 };     // secret capstone per class (learned bit = CLS_ABN)
static const uint8_t CLS_PAL[8] = { 0, 1, 2, 3, 1, 0, 1, 2 };     // battle sprite palette per class (Corvin shares Wren's)
static const char * const ITEM_NAME[NITEMS] = { "Potion", "Ether", "Phoenix Dn" };
// level at which each class ability is learned (0 = only from a tome)
// level-up growth: hp min, hp max, mp min, mp max, % chance of +2 for str, def, mag, spd

// ---------------------------------------------------------------- state
typedef struct { uint8_t def, alive, x, y, w, h, sleep, stun; uint16_t hp; } Foe;
static Foe F[4];
static uint8_t th;                 // backdrop theme of this battle
static uint8_t shadow;             // Eclipse Citadel: shadow bosses are tougher
static uint8_t nf;
static uint8_t stolen;            // foes already picked clean (bit k)
#define C_NONE 0
#define C_ATTACK 1
#define C_SKILL 2
#define C_DEFEND 3
#define C_ITEM 4
#define C_ROW 5
#define C_RUN 6
typedef struct { uint8_t cmd, arg, target; } Act;
static Act act[NPARTY];
static uint8_t defending[NPARTY], cmd_cur[NPARTY], ab_cur[NPARTY];
static int8_t hoff[NPARTY], hshake[NPARTY];
static uint8_t hframe_[NPARTY];
static uint8_t protect, provoke, active, ran_away;
static uint8_t fld_t[220], fld_a[220];
static char mbuf[24];
static uint8_t mlen;

// ---------------------------------------------------------------- low level
static void bset(uint8_t x, uint8_t y, uint8_t t, uint8_t a) {
    uint16_t o = y; o *= 32u; o += x;
    uint8_t *p = (uint8_t *)(0x9800u + o);
    VBK_REG = 0; VWAIT(); *p = t;
    VBK_REG = 1; VWAIT(); *p = a;
    VBK_REG = 0;
}
static void bchar(uint8_t x, uint8_t y, char c) { bset(x, y, FONT_BASE + font_map[(uint8_t)c & 127], UIA); }
static void btext(uint8_t x, uint8_t y, const char *s) { while (*s) bchar(x++, y, *s++); }
static void bfill(uint8_t x, uint8_t y, uint8_t w, char c) { while (w--) bchar(x++, y, c); }
static void bnum(uint8_t x, uint8_t y, uint16_t v, uint8_t w) {       // right aligned
    char b[6]; uint8_t i = 5;
    b[5] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v && i);
    while (5 - i < w) b[--i] = ' ';
    btext(x, y, b + i);
}
static void wait(uint8_t f) { while (f--) vsync(); }
// message bar
static void mclear(void) { mlen = 0; mbuf[0] = 0; }
static void mcat(const char *s) { while (*s && mlen < 20) mbuf[mlen++] = *s++; mbuf[mlen] = 0; }
static void mnum(uint16_t v) {
    char b[6]; uint8_t i = 5;
    b[5] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v);
    mcat(b + i);
}
static void mshow(void) {
    bfill(0, 0, 20, ' ');
    btext((20 - mlen) >> 1, 0, mbuf);
}
static void msg(const char *s) { mclear(); mcat(s); mshow(); }
static void msg_wait(const char *s, uint8_t f) { msg(s); wait(f); }

// ---------------------------------------------------------------- field
static void draw_field_rect(uint8_t x0, uint8_t y0, uint8_t w, uint8_t h) {   // screen coords, rows 2..12
    uint8_t x, y;
    for (y = y0; y < y0 + h; y++)
        for (x = x0; x < x0 + w; x++) {
            uint8_t k = (y - 2) * 20 + x;
            bset(x, y, fld_t[k], fld_a[k]);
        }
}

static void place_foes(uint8_t n, const uint8_t *eids) {
    uint8_t used[2] = { 0, 0 }, colx[2] = { 1, 6 }, k, c, x, y, tb = 0;
    nf = 0; battle_joined = 0;
    for (k = 0; k < n && nf < 4; k++) {
        uint8_t e = eids[k], w = bt_en_dim[e * 2], h = bt_en_dim[e * 2 + 1];
        if (w > 5) {
            if (nf) continue;
            F[nf].x = 1; F[nf].y = 13 - h; used[0] = used[1] = 8;
        } else {
            c = used[0] <= used[1] ? 0 : 1;
            if (used[c] + h > 8) c ^= 1;
            if (used[c] + h > 8) continue;
            F[nf].x = colx[c]; F[nf].y = 13 - used[c] - h; used[c] += h;
        }
        F[nf].def = e; F[nf].w = w; F[nf].h = h; F[nf].alive = 1; F[nf].hp = edg(e)->hp;
        F[nf].sleep = 0; F[nf].stun = 0;
        for (y = 0; y < h; y++)
            for (x = 0; x < w; x++) {
                uint8_t i = (F[nf].y + y - 2) * 20 + F[nf].x + x;
                fld_t[i] = EN_TILE0 + tb + y * w + x;
                fld_a[i] = 3 + nf;
            }
        { uint8_t j; for (j = 0; j < 4; j++) pal_bg[(3 + nf) * 4 + j] = bt_en_pal[e * 4 + j]; pal_bg[(3 + nf) * 4] = bt_floor[th]; }
        bank_bkg_data(BATTLE_EN_BANK, EN_TILE0 + tb, w * h, bt_en_tiles + (uint16_t)bt_en_off[e] * 16u);
        tb += w * h;
        battle_joined |= 1 << k;
        nf++;
    }
}

static void hide_sprites(uint8_t from, uint8_t to);
static void draw_panel(void) {
    uint8_t i;
    for (i = 0; i < party_n; i++) {
        Hero *h = &party[i];
        uint8_t y = 14 + i;
        bchar(0, y, (i == active) ? '>' : ' ');
        bfill(1, y, 8, ' ');
        btext(1, y, h->name);
        bnum(9, y, h->hp, 3); bchar(12, y, '/'); bnum(13, y, h->hpmax, 3);
        bchar(16, y, ' ');
        bnum(17, y, h->mp, 3);
    }
}

// ---------------------------------------------------------------- sprites
static uint8_t hero_x(uint8_t i) { return (party[i].row ? 142 : 122) + i * 2 + hoff[i] + hshake[i]; }
static uint8_t hero_y(uint8_t i) { return 48 + i * 18; }

static void draw_party(void) {
    uint8_t ii, i, slot = 0, c, r, L;
    for (ii = 0; ii < party_n; ii++) {
        i = party_n - 1 - ii;           // front-most (lowest on screen) first: CGB draws low OAM on top
        Hero *h = &party[i];
        int16_t left = hero_x(i) - 8, top = hero_y(i) - 27 + (h->ko ? 4 : 0);
        uint8_t f = h->ko ? 0 : hframe_[i];
        if (i == 0) {                 // Caelum: hero tiles in bank 0, front view, flipped to face left
            for (L = 0; L < 2; L++)
                for (c = 0; c < 2; c++)
                    for (r = 0; r < 2; r++) {
                        uint8_t blk = (((f << 1) | L) << 2) | (c << 1) | r;
                        set_sprite_tile(slot, blk << 1);
                        set_sprite_prop(slot, (h->ko ? 6 : L) | S_FLIPX);
                        move_sprite(slot, left + ((1 - c) << 3) + 8, top + (r << 4) + 16);
                        slot++;
                    }
        } else {
            uint8_t base = SPR_PARTY + (h->cls - 1) * 16 + f * 8;
            for (c = 0; c < 2; c++)
                for (r = 0; r < 2; r++) {
                    set_sprite_tile(slot, base + (((c << 1) | r) << 1));
                    set_sprite_prop(slot, (h->ko ? 6 : (2 + CLS_PAL[h->cls])) | 8 | S_FLIPX);
                    move_sprite(slot, left + ((1 - c) << 3) + 8, top + (r << 4) + 16);
                    slot++;
                }
        }
    }
    hide_sprites(slot, 16);
}

static void hide_sprites(uint8_t from, uint8_t to) { while (from < to) move_sprite(from++, 0, 0); }

// damage / heal numbers (sprites 20-23)
static void show_number(uint8_t cx, uint8_t cy, uint16_t v, uint8_t heal) {
    char b[6]; uint8_t i = 5, nd, k, t;
    b[5] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v);
    nd = 5 - i;
    for (t = 0; t < 28; t++) {
        uint8_t y = cy - (t < 12 ? t : 12);
        for (k = 0; k < nd; k++) {
            set_sprite_tile(20 + k, SPR_DIGIT + ((b[i + k] - '0') << 1));
            set_sprite_prop(20 + k, (heal ? 7 : 2) | 8);
            move_sprite(20 + k, cx - nd * 3 + k * 6 + 8, y + 16);
        }
        draw_party();
        vsync();
    }
    hide_sprites(20, 24);
}

static void flash_bg_pal(uint8_t p, uint16_t col, uint8_t times) {
    uint16_t tmp[4]; uint8_t k;
    tmp[0] = pal_bg[p * 4];                  // keep the ground colour: only the creature flashes
    for (k = 1; k < 4; k++) tmp[k] = col;
    while (times--) {
        vsync(); set_bkg_palette(p, 1, tmp); wait(3);
        vsync(); set_bkg_palette(p, 1, &pal_bg[p * 4]); wait(3);
    }
}

// ---------------------------------------------------------------- menus
// Command grid sits in the sky strip (rows 2-5, never over enemies); lists open at the right (cols 4-19, rows 2-6).
static void box(uint8_t x0, uint8_t y0, uint8_t w, uint8_t h) {
    uint8_t y;
    bfill(x0, y0, w, '=');
    for (y = y0 + 1; y < y0 + h; y++) bfill(x0, y, w, ' ');
}
static void close_box(uint8_t x0, uint8_t y0, uint8_t w, uint8_t h) { draw_field_rect(x0, y0, w, h); }

// vertical list: n entries at (x0, y0 + k)
static uint8_t menu_loop(uint8_t n, uint8_t *cur, uint8_t x0, uint8_t y0) {
    uint8_t c = *cur;
    if (c >= n) c = 0;
    while (1) {
        uint8_t k;
        for (k = 0; k < n; k++) bchar(x0, y0 + k, k == c ? '>' : ' ');
        vsync(); read_keys(); UI_SFX();
        if (pressed & J_UP) c = c ? c - 1 : n - 1;
        if (pressed & J_DOWN) c = (c + 1 == n) ? 0 : c + 1;
        if (pressed & J_A) { *cur = c; return c; }
        if (pressed & J_B) { *cur = c; return 0xFF; }
    }
}

// 2 columns x 3 rows command grid. index: col * 3 + row
static uint8_t grid_loop(uint8_t *cur) {
    uint8_t c = *cur;
    while (1) {
        uint8_t k;
        for (k = 0; k < 6; k++) bchar((k / 3) * 7, 3 + k % 3, k == c ? '>' : ' ');
        vsync(); read_keys(); UI_SFX();
        if (pressed & J_UP) c = (c % 3) ? c - 1 : c + 2;
        if (pressed & J_DOWN) c = (c % 3 == 2) ? c - 2 : c + 1;
        if (pressed & (J_LEFT | J_RIGHT)) c = (c + 3) % 6;
        if (pressed & J_A) { *cur = c; return c; }
        if (pressed & J_B) { *cur = c; return 0xFF; }
    }
}

static void cursor_at(uint8_t x, uint8_t y) {
    set_sprite_tile(39, SPR_CURSOR);
    set_sprite_prop(39, 2 | 8);
    move_sprite(39, x + 8, y + 16);
}

static uint8_t first_alive_foe(void) {
    uint8_t k;
    for (k = 0; k < nf; k++) if (F[k].alive) return k;
    return 0xFF;
}

static uint8_t pick_enemy(void) {
    uint8_t c = first_alive_foe();
    while (1) {
        cursor_at(F[c].x * 8 + F[c].w * 8 - 2, F[c].y * 8 + F[c].h * 4 - 4);
        draw_party();
        vsync(); read_keys(); UI_SFX();
        if (pressed & (J_DOWN | J_RIGHT)) { do { c = (c + 1) % nf; } while (!F[c].alive); }
        if (pressed & (J_UP | J_LEFT)) { do { c = c ? c - 1 : nf - 1; } while (!F[c].alive); }
        if (pressed & J_A) { hide_sprites(39, 40); return c; }
        if (pressed & J_B) { hide_sprites(39, 40); return 0xFF; }
    }
}

static uint8_t pick_ally(uint8_t start, uint8_t want_ko) {
    uint8_t c = start;
    while (1) {
        cursor_at(hero_x(c) - 20, hero_y(c) - 14);
        draw_party();
        vsync(); read_keys(); UI_SFX();
        if (pressed & (J_DOWN | J_RIGHT)) c = (c + 1 == party_n) ? 0 : c + 1;
        if (pressed & (J_UP | J_LEFT)) c = c ? c - 1 : party_n - 1;
        if (pressed & J_A) {
            if (party[c].ko == want_ko) { hide_sprites(39, 40); return c; }
        }
        if (pressed & J_B) { hide_sprites(39, 40); return 0xFF; }
    }
}

#define CMD_W 14
static uint8_t choose(uint8_t i) {
    Hero *h = &party[i];
    uint8_t sel, t, k;
    active = i; draw_panel();
#ifdef TEST_AUTO
    {
        uint8_t kk, low = 0xFF, a0 = CLS_AB0[h->cls];
        act[i].cmd = C_ATTACK; act[i].target = 0;
        for (kk = 0; kk < party_n; kk++) if (!party[kk].ko && (uint16_t)party[kk].hp * 3 < party[kk].hpmax) low = kk;
        if (TEST_AUTO > 1 && CAP_ID[h->cls] && (h->learned & (1 << CLS_ABN[h->cls])) && h->mp >= 99) { act[i].cmd = C_SKILL; act[i].arg = CAP_ID[h->cls]; return 1; }
        if (h->cls == CLS_CLERIC && low != 0xFF && h->mp >= 5) { act[i].cmd = C_SKILL; act[i].arg = a0; act[i].target = low; return 1; }
        if (h->cls == CLS_WIZARD) { uint8_t ab = (h->learned & 4) ? a0 + 2 : a0; if (h->mp >= 6) { act[i].cmd = C_SKILL; act[i].arg = ab; return 1; } }
        if (h->cls == CLS_DRUID && h->mp >= 5) { act[i].cmd = C_SKILL; act[i].arg = a0; return 1; }
        if (h->cls == CLS_NECRO && h->mp >= 6) { act[i].cmd = C_SKILL; act[i].arg = a0; return 1; }
        if (h->cls == CLS_CLERIC && h->mp >= 6 && (h->learned & 2)) { act[i].cmd = C_SKILL; act[i].arg = a0 + 1; return 1; }
        if ((h->cls == CLS_FIGHTER || h->cls == CLS_THIEF || h->cls == CLS_DRAGOON || h->cls == CLS_RANGER) && h->mp >= 8) { act[i].cmd = C_SKILL; act[i].arg = a0; return 1; }
        return 1;
    }
#endif
#ifdef TEST_AUTOCAP
    if (CAP_ID[h->cls] && (h->learned & (1 << CLS_ABN[h->cls])) && h->mp >= 99) { act[i].cmd = C_SKILL; act[i].arg = CAP_ID[h->cls]; act[i].target = 0; return 1; }
    act[i].cmd = C_ATTACK; act[i].target = 0; return 1;
#endif
    while (1) {
        box(0, 2, CMD_W, 4);
        btext(1, 3, "Attack"); btext(1, 4, IS_CASTER(h->cls) ? "Magic" : "Skill"); btext(1, 5, "Row");
        btext(8, 3, "Defend"); btext(8, 4, "Item"); btext(8, 5, "Run");
        t = grid_loop(&cmd_cur[i]);
        close_box(0, 2, CMD_W, 4);
        if (t == 0xFF) return 0;
        sel = (t == 0) ? 0 : (t == 1) ? 1 : (t == 2) ? 4 : (t == 3) ? 2 : (t == 4) ? 3 : 5;   // -> attack, skill, defend, item, row, run
        if (sel == 0) {
            t = pick_enemy();
            if (t == 0xFF) continue;
            act[i].cmd = C_ATTACK; act[i].target = t; return 1;
        }
        if (sel == 1) {
            uint8_t a0 = CLS_AB0[h->cls], an = 0, known[5];
            for (k = 0; k < CLS_ABN[h->cls]; k++) if (h->learned & (1 << k)) known[an++] = a0 + k;
            if (CAP_ID[h->cls] && (h->learned & (1 << CLS_ABN[h->cls]))) known[an++] = CAP_ID[h->cls];
            box(4, 2, 16, an > 4 ? 6 : 5);
            btext(5, 2, IS_CASTER(h->cls) ? "MP" : "SP"); bnum(8, 2, h->mp, 3);
            for (k = 0; k < an; k++) { btext(5, 3 + k, abname(known[k])); bnum(17, 3 + k, abget(known[k])->cost, 2); }
            t = menu_loop(an, &ab_cur[i], 4, 3);
            close_box(4, 2, 16, an > 4 ? 6 : 5);
            if (t == 0xFF) continue;
            const Ability *ab = abget(known[t]);
            if (h->mp < ab->cost) { msg_wait(IS_CASTER(h->cls) ? "Not enough MP!" : "Not enough SP!", 40); msg(""); continue; }
            act[i].cmd = C_SKILL; act[i].arg = known[t]; act[i].target = 0;
            if (ab->tgt == T_ENEMY) { k = pick_enemy(); if (k == 0xFF) continue; act[i].target = k; }
            else if (ab->tgt == T_ALLY) { k = pick_ally(i, ab->kind == AB_RAISE); if (k == 0xFF) continue; act[i].target = k; }
            return 1;
        }
        if (sel == 2) { act[i].cmd = C_DEFEND; return 1; }
        if (sel == 3) {
            static uint8_t icur;
            box(4, 2, 16, 4);
            for (k = 0; k < NITEMS; k++) { btext(5, 3 + k, ITEM_NAME[k]); bchar(16, 3 + k, 'x'); bnum(17, 3 + k, inv[k], 2); }
            t = menu_loop(NITEMS, &icur, 4, 3);
            close_box(4, 2, 16, 4);
            if (t == 0xFF) continue;
            if (!inv[t]) { msg_wait("None left!", 40); msg(""); continue; }
            k = pick_ally(i, t == IT_PHOENIX);
            if (k == 0xFF) continue;
            act[i].cmd = C_ITEM; act[i].arg = t; act[i].target = k; return 1;
        }
        if (sel == 4) { act[i].cmd = C_ROW; return 1; }
        act[i].cmd = C_RUN; return 1;
    }
}

// ---------------------------------------------------------------- combat maths
static uint16_t randomize(uint16_t d) {     // x 0.875 .. 1.12
    uint32_t v = d; v *= 224u + (rnd() & 63); v >>= 8;
    return v ? (uint16_t)v : 1;
}

static uint16_t phys_dmg(Hero *h, uint8_t fi, uint8_t pct) {
    int16_t atk = h->str + h->xstr + h->wpn;
    int16_t d = atk + (atk >> 1) - edg(F[fi].def)->def;
    uint32_t v;
    if (d < 1) d = 1;
    v = d; v *= pct; v /= 100u;
    if (h->row && h->cls != CLS_RANGER) v >>= 1;
    if (rnd() < 16) v += v >> 1;               // critical
    return randomize(v ? (uint16_t)v : 1);
}

static uint16_t magic_dmg(Hero *h, uint8_t fi, const Ability *ab) {
    int16_t d = ab->power + (h->mag + h->xmag) * 2 - (edg(F[fi].def)->mdef >> 1);
    if (d < 1) d = 1;
    if (edg(F[fi].def)->weak & ab->elem) d <<= 1;
    return randomize(d);
}

static uint16_t foe_dmg(const EnemyDef *e, uint8_t hi, uint8_t ranged) {
    Hero *h = &party[hi];
    int16_t d = e->atk * 2 - (h->def + h->arm);
    if (d < 1) d = 1;
    if (h->row && !ranged) d >>= 1;
    if (defending[hi]) d >>= 1;
    if (protect) d = d * 2 / 3;
    return randomize(d ? d : 1);
}

// ---------------------------------------------------------------- effects
static void step(uint8_t i, uint8_t out) {
    uint8_t k;
    for (k = 0; k < 4; k++) {
        hoff[i] += out ? -3 : 3; hframe_[i] = out ? 1 : 0;
        draw_party(); vsync(); vsync();
    }
    if (!out) { hoff[i] = 0; hframe_[i] = 0; draw_party(); }
}

static void kill_foe(uint8_t k) {
    Foe *f = &F[k];
    uint16_t lf = 1;
    uint8_t n = f->w * f->h, cnt = 0;
    f->alive = 0;
    sfx_play(SFX_DEFEAT);
    // dissolve back to the backdrop
    do {
        lf = (lf >> 1) ^ ((lf & 1) ? 0xB8 : 0);       // 8-bit LFSR, 1..255
        if (lf <= n) {
            uint8_t c = lf - 1, x = f->x + c % f->w, y = f->y + c / f->w;
            uint8_t i = (y - 2) * 20 + x;
            bank_read(BATTLE_BG_BANK, &fld_t[i], bt_bg_map_tab[th] + i, 1); bank_read(BATTLE_BG_BANK, &fld_a[i], bt_bg_attr_tab[th] + i, 1);
            bset(x, y, fld_t[i], fld_a[i]);
            if ((++cnt & 3) == 0) vsync();
        }
    } while (lf != 1);
}

static void hit_foe(uint8_t k, uint16_t d, uint16_t flash) {
    Foe *f = &F[k];
    if (d < f->hp) sfx_play(SFX_HIT);
    flash_bg_pal(3 + k, flash, 2);
    show_number(f->x * 8 + f->w * 4, f->y * 8 + f->h * 4 - 8, d, 0);
    f->sleep = 0;
    if (d >= f->hp) { f->hp = 0; kill_foe(k); }
    else f->hp -= d;
}

static void hurt_hero(uint8_t i, uint16_t d) {
    Hero *h = &party[i];
    uint8_t k;
    sfx_play(SFX_HURT);
    for (k = 0; k < 8; k++) { hshake[i] = (k & 1) ? 2 : -2; draw_party(); vsync(); }
    hshake[i] = 0;
    show_number(hero_x(i), hero_y(i) - 20, d, 0);
    if (d >= h->hp) {
        h->hp = 0; h->ko = 1;
        draw_party();
        mclear(); mcat(h->name); mcat(" falls!"); mshow(); wait(40);
    } else h->hp -= d;
    draw_panel();
}

static void heal_hero(uint8_t i, uint16_t v) {
    Hero *h = &party[i];
    sfx_play(SFX_HEAL);
    h->hp += v; if (h->hp > h->hpmax) h->hp = h->hpmax;
    show_number(hero_x(i), hero_y(i) - 20, v, 1);
    draw_panel();
}

static uint8_t foes_left(void) { uint8_t k, c = 0; for (k = 0; k < nf; k++) c += F[k].alive; return c; }
static uint8_t heroes_up(void) { uint8_t k, c = 0; for (k = 0; k < party_n; k++) c += !party[k].ko; return c; }

static uint8_t fix_foe(uint8_t t) { return (t < nf && F[t].alive) ? t : first_alive_foe(); }

// ---------------------------------------------------------------- actions
static const uint16_t EL_COL[5] = { 0x7FFF, 0x017F, 0x7F8C, 0x03FF, 0x7FFF };   // none, fire, ice, storm, holy
static uint16_t elem_col(uint8_t e) { return e == EL_FIRE ? EL_COL[1] : e == EL_ICE ? EL_COL[2] : e == EL_STORM ? EL_COL[3] : 0x7FFF; }

static void hero_act(uint8_t i) {
    Hero *h = &party[i];
    Act *a = &act[i];
    uint8_t t, k;
    if (h->ko || ran_away) return;
    switch (a->cmd) {
    case C_ATTACK:
        t = fix_foe(a->target); if (t == 0xFF) return;
        msg(h->name);
        step(i, 1); hit_foe(t, phys_dmg(h, t, 100), 0x7FFF); step(i, 0);
        break;
    case C_SKILL: {
        const Ability *ab = abget(a->arg);
        if (h->mp < ab->cost) { msg_wait("Not enough power!", 30); return; }
        h->mp -= ab->cost; draw_panel();
        msg(abname(a->arg));
        if (ab->kind == AB_MAGIC || ab->kind == AB_SLEEP || ab->kind == AB_ALLM || ab->kind == AB_ECL) sfx_play(SFX_MAGIC);
        step(i, 1);
        switch (ab->kind) {
        case AB_PHYS:
            if (ab->tgt == T_ENEMIES) { for (k = 0; k < nf; k++) if (F[k].alive) hit_foe(k, phys_dmg(h, k, ab->power), 0x7FFF); }
            else { t = fix_foe(a->target); if (t != 0xFF) hit_foe(t, phys_dmg(h, t, ab->power), 0x7FFF); }
            break;
        case AB_PHYS2:
            for (k = 0; k < 2; k++) { t = fix_foe(a->target); if (t != 0xFF) hit_foe(t, phys_dmg(h, t, ab->power), 0x7FFF); }
            break;
        case AB_PIN:
            t = fix_foe(a->target);
            if (t != 0xFF) { hit_foe(t, phys_dmg(h, t, ab->power), 0x7FFF); if (F[t].alive) { F[t].stun = 1; msg_wait("Pinned down!", 30); } }
            break;
        case AB_DRAIN:
            t = fix_foe(a->target);
            if (t != 0xFF) { uint16_t d = magic_dmg(h, t, ab); hit_foe(t, d, 0x6318); heal_hero(i, d >> 1); }
            break;
        case AB_ECL:
            if (h->hp > 1) { uint16_t c = h->hpmax >> 2; if (c >= h->hp) c = h->hp - 1; h->hp -= c; draw_panel(); }
        case AB_ALLM:
            for (k = 0; k < nf; k++) if (F[k].alive) hit_foe(k, magic_dmg(h, k, ab), ab->kind == AB_ECL ? 0x6318 : 0x7FFF);
            break;
        case AB_REVALL:
            for (k = 0; k < party_n; k++) {
                party[k].ko = 0; party[k].hp = 0;
                heal_hero(k, party[k].hpmax);
            }
            break;
        case AB_MAGIC:
            t = fix_foe(a->target);
            if (t != 0xFF) {
                if (edg(F[t].def)->weak & ab->elem) msg("It's weak to that!");
                hit_foe(t, magic_dmg(h, t, ab), elem_col(ab->elem));
            }
            break;
        case AB_SLEEP:
            t = fix_foe(a->target);
            if (t != 0xFF) {
                flash_bg_pal(3 + t, 0x5294, 2);
                if (rnd() < (edg(F[t].def)->level > h->lvl + 8 ? 40 : 180)) { F[t].sleep = 3; msg_wait("It fell asleep!", 40); }
                else msg_wait("Missed!", 30);
            }
            break;
        case AB_HEAL: heal_hero(a->target, randomize(ab->power + (h->mag + h->xmag) * 2)); break;
        case AB_RAISE:
            if (party[a->target].ko) {
                party[a->target].ko = 0; party[a->target].hp = 0;
                heal_hero(a->target, party[a->target].hpmax >> 2);
            } else msg_wait("No effect.", 30);
            break;
        case AB_PROTECT: protect = 1; msg_wait("Party shielded!", 40); break;
        case AB_PROVOKE: provoke = i; msg_wait("Foes glare at you!", 40); break;
        case AB_STEAL:
            t = fix_foe(a->target);
            if (t != 0xFF) {
                if (stolen & (1 << t)) msg_wait("Nothing left to take!", 40);
                else if ((rnd() & 7) == 0) msg_wait("It noticed you!", 40);
                else {
                    stolen |= 1 << t;
                    if (rnd() & 1) { uint16_t g = edg(F[t].def)->gp / 2 + 5; gp += g; mclear(); mcat("Stole "); mnum(g); mcat(" GP!"); mshow(); wait(40); }
                    else { inv[IT_POTION]++; msg_wait("Stole a Potion!", 40); }
                }
            }
            break;
        }
        step(i, 0);
        break;
    }
    case C_DEFEND:
        mclear(); mcat(h->name); mcat(" defends"); mshow(); wait(20);
        break;
    case C_ITEM:
        if (!inv[a->arg]) { msg_wait("None left!", 30); return; }
        inv[a->arg]--;
        msg(ITEM_NAME[a->arg]);
        step(i, 1);
        if (a->arg == IT_POTION) { if (!party[a->target].ko) { uint16_t pv = party[a->target].hpmax >> 2; heal_hero(a->target, pv < 50 ? 50 : pv); } }
        else if (a->arg == IT_ETHER) {
            Hero *o = &party[a->target];
            { uint16_t ev = o->mpmax / 5; if (ev < 20) ev = 20; o->mp += ev; if (o->mp > o->mpmax) o->mp = o->mpmax; show_number(hero_x(a->target), hero_y(a->target) - 20, ev, 1); draw_panel(); }
        } else if (party[a->target].ko) {
            party[a->target].ko = 0; party[a->target].hp = 0; heal_hero(a->target, party[a->target].hpmax >> 2);
        }
        step(i, 0);
        break;
    case C_ROW:
        h->row ^= 1;
        for (k = 0; k < 8; k++) { hoff[i] = h->row ? -20 + k * 3 : 20 - k * 3; hframe_[i] = k & 1; draw_party(); vsync(); vsync(); }
        hoff[i] = 0; hframe_[i] = 0; draw_party();
        mclear(); mcat(h->name); mcat(h->row ? " to back row" : " to front row"); mshow(); wait(30);
        break;
    case C_RUN: {
        if (battle_boss) { msg_wait("Can't escape!", 40); break; }
        uint16_t ps = 0; uint8_t fs = 0, n = 0, pct;
        for (k = 0; k < party_n; k++) if (!party[k].ko) { ps += party[k].spd + party[k].xspd; n++; }
        for (k = 0; k < nf; k++) if (F[k].alive && edg(F[k].def)->spd > fs) fs = edg(F[k].def)->spd;
        ps /= n;
        pct = 50;
        if (ps > fs) pct += (ps - fs) * 4; else pct -= (fs - ps) * 4 > 40 ? 40 : (fs - ps) * 4;
        if (pct > 95) pct = 95;
        if ((rnd() % 100) < pct) { msg_wait("Got away!", 40); ran_away = 1; sfx_play(SFX_ESCAPE); }
        else msg_wait("Couldn't escape!", 40);
        break;
    }
    }
}

static uint8_t pick_target(void) {
    uint8_t k, w = 0, r;
    if (provoke != 0xFF && !party[provoke].ko) return provoke;
    for (k = 0; k < party_n; k++) if (!party[k].ko) w += party[k].row ? 1 : 2;
    r = rnd() % w;
    for (k = 0; k < party_n; k++) {
        if (party[k].ko) continue;
        uint8_t ww = party[k].row ? 1 : 2;
        if (r < ww) return k;
        r -= ww;
    }
    return 0;
}

static void foe_act(uint8_t k) {
    Foe *f = &F[k];
    const EnemyDef *e = edg(f->def);
    uint8_t special, t;
    if (!f->alive || ran_away || !heroes_up()) return;
    if (f->sleep) { f->sleep--; mclear(); mcat(ename(f->def, 0)); mcat(" is asleep"); mshow(); wait(30); return; }
    if (f->stun) { f->stun = 0; mclear(); mcat(ename(f->def, 0)); mcat(" can't move!"); mshow(); wait(30); return; }
    special = e->skill_pct && (rnd() % 100) < e->skill_pct;
    msg(ename(f->def, special));
    flash_bg_pal(3 + k, 0x7FFF, 1);
    if (special && f->def == E_WIGHT) {    // Chill Touch: one hero, hits hard, ignores the back row
        t = pick_target();
        hurt_hero(t, foe_dmg(e, t, 1) * 3 / 2);
    } else if (special && (f->def == 3 || f->def == E_GOLEM)) {   // Club Smash / Quake Stomp: the whole party
        for (t = 0; t < party_n; t++)
            if (!party[t].ko) hurt_hero(t, foe_dmg(e, t, 0) * 3 / 5);
    } else {
        t = pick_target();
        hurt_hero(t, foe_dmg(e, t, special));
    }
}

// ---------------------------------------------------------------- level ups
// ---------------------------------------------------------------- setup
// backdrop per area: 0 meadow/town/world, 1 Thornwood, 2 Hollowroot Barrow, 3 Sunken Bell Mines
static uint8_t theme_of(uint8_t m) { return sailing ? 5 : m == 6 ? 1 : (m >= 7 && m <= 9) ? 2 : (m >= 12 && m <= 15) ? 3 : (m >= 19 && m <= 22) ? 4 : (m >= 23 && m <= 29) ? 6 : m == 30 ? 2 : m >= 56 ? 7 : m >= 48 ? 2 : m >= 31 ? 7 : 0; }
static void setup(uint8_t mode, uint8_t n, const uint8_t *eids) {
    uint8_t i, y;
    HIDE_WIN;
    SCX_REG = 0; SCY_REG = 0;
    hide_sprites(0, 40);
    VBK_REG = 0;
    th = theme_of(cur_map);
    shadow = cur_map >= 48 && cur_map < 56;
    bank_bkg_data(BATTLE_BG_BANK, 0, bt_bg_nt[th], bt_bg_tiles_tab[th]);
    VBK_REG = 1;
    bank_sprite_data(BATTLE_GFX_BANK, SPR_PARTY, 112, bt_party_tiles);
    bank_sprite_data(BATTLE_GFX_BANK, SPR_DIGIT, 20, bt_digit_tiles);
    bank_sprite_data(BATTLE_GFX_BANK, SPR_CURSOR, 2, bt_cursor_tiles);
    VBK_REG = 0;
    bank_read(BATTLE_BG_BANK, fld_t, bt_bg_map_tab[th], 220); bank_read(BATTLE_BG_BANK, fld_a, bt_bg_attr_tab[th], 220);
    for (i = 0; i < 12; i++) pal_bg[i] = bt_bg_pal_tab[th][i];
    for (i = 0; i < 4; i++) pal_bg[28 + i] = ui_pal[i];
    place_foes(n, eids);
    for (i = 0; i < 12; i++) pal_obj[12 + i] = bt_party_pal[i];
    pal_obj[24] = 0x7FFF; pal_obj[25] = 0x1084; pal_obj[26] = 0x3DEF; pal_obj[27] = 0x5AD6;    // KO grey
    pal_obj[28] = 0x7FFF; pal_obj[29] = 0x0000; pal_obj[30] = 0x13E4; pal_obj[31] = 0x7FFF;    // heal green
    bfill(0, 0, 20, ' '); bfill(0, 1, 20, '=');
    draw_field_rect(0, 2, 20, 11);
    bfill(0, 13, 20, '=');
    for (y = 14; y < 18; y++) bfill(0, y, 20, ' ');
    for (i = 0; i < party_n; i++) { hoff[i] = 0; hshake[i] = 0; hframe_[i] = 0; defending[i] = 0; act[i].cmd = C_NONE; }
    stolen = 0; protect = 0; provoke = 0xFF; active = 0xFF; ran_away = 0;
    for (i = 0; i < party_n; i++) if (party[i].eq[0] == 46) protect = 1;      // Excalibur shields the party
    draw_panel();
    draw_party();
    fade(1);
    if (mode == BATTLE_BACK) msg_wait("Back attack!", 60);
    else if (mode == BATTLE_PRE) msg_wait("Preemptive strike!", 60);
    else {
        mclear();
        if (nf == 1) { mcat(ename(F[0].def, 0)); mcat(" appears!"); }
        else { mnum(nf); mcat(" foes appear!"); }
        mshow(); wait(60);
    }
}

// ---------------------------------------------------------------- main battle loop
uint8_t battle_run(uint8_t mode, uint8_t n, const uint8_t *eids) BANKED {
    uint8_t i, k, first = 1, rows[NPARTY];
    uint8_t order[8], oinit[8], no;
    for (i = 0; i < party_n; i++) rows[i] = party[i].row;
    if (mode == BATTLE_BACK) for (i = 0; i < party_n; i++) party[i].row ^= 1;     // flipped formation!
    setup(mode, n, eids);
    if (mode == BATTLE_BACK) draw_party();

    while (1) {
        uint8_t party_turn = !(first && mode == BATTLE_BACK);
        uint8_t foe_turn = !(first && mode == BATTLE_PRE);
        // --- command input
        for (i = 0; i < party_n; i++) { act[i].cmd = C_NONE; defending[i] = 0; }
        if (party_turn) {
            i = 0;
            msg("");
            while (i < party_n) {
                if (party[i].ko) { i++; continue; }
                if (choose(i)) i++;
                else {
                    uint8_t j = i;
                    while (j > 0) { j--; if (!party[j].ko) { i = j; break; } }
                }
            }
            active = 0xFF; draw_panel();
            for (i = 0; i < party_n; i++) if (act[i].cmd == C_DEFEND) defending[i] = 1;
        }
        // --- turn order by speed (+ a little luck)
        no = 0;
        if (party_turn) for (i = 0; i < party_n; i++) if (!party[i].ko) { order[no] = i; oinit[no] = party[i].spd + party[i].xspd + (rnd() & 7); no++; }
        if (foe_turn) for (k = 0; k < nf; k++) if (F[k].alive) { order[no] = 0x80 | k; oinit[no] = edg(F[k].def)->spd + (rnd() & 7); no++; }
        for (i = 1; i < no; i++) {
            uint8_t o = order[i], v = oinit[i], j = i;
            while (j > 0 && oinit[j - 1] < v) { order[j] = order[j - 1]; oinit[j] = oinit[j - 1]; j--; }
            order[j] = o; oinit[j] = v;
        }
        // --- resolve
        for (i = 0; i < no; i++) {
            if (order[i] & 0x80) foe_act(order[i] & 0x7F);
            else hero_act(order[i]);
            if (ran_away || !foes_left() || !heroes_up()) break;
        }
        first = 0;
        if (ran_away) {
            for (i = 0; i < party_n; i++) party[i].row = rows[i];
            fade(0);
            return RESULT_RAN;
        }
        if (!heroes_up()) {
            for (i = 0; i < party_n; i++) party[i].row = rows[i];
            msg_wait("The party fell...", 120);
            fade(0);
            return RESULT_LOST;
        }
        if (!foes_left()) break;
        msg("");
    }
    // --- victory
    {
        uint16_t xp = 0, g = 0;
        for (k = 0; k < nf; k++) { xp += edg(F[k].def)->xp; g += edg(F[k].def)->gp; }
        for (i = 0; i < party_n; i++) if (party[i].cls == CLS_THIEF && !party[i].ko) { g += g / 4; break; }     // Pilfer: +25% gold
        music_play(SONG_FANFARE); msg_wait("Victory!", 50);
        mclear(); mnum(xp); mcat(" XP, "); mnum(g); mcat(" GP"); mshow();
        gp += g;
        wait(30); while (1) { vsync(); read_keys(); if (pressed & (J_A | J_B)) break; }
        for (i = 0; i < party_n; i++) {
            Hero *h = &party[i];
            if (h->ko) continue;
            h->xp += xp;
            while (h->lvl < 99 && h->xp >= xp_at(h->lvl + 1)) {
                level_up(h);
                sfx_play(SFX_LEVELUP);
                draw_panel();
                mclear(); mcat(h->name); mcat(" is now Lv "); mnum(h->lvl); mcat("!"); mshow();
                wait(20); while (1) { vsync(); read_keys(); if (pressed & (J_A | J_B)) break; }
                for (k = 0; k < CLS_ABN[h->cls]; k++) {
                    uint8_t L = lvl_of(h->cls, k);
                    if (L && L <= h->lvl && !(h->learned & (1 << k))) {
                        h->learned |= 1 << k;
                        mclear(); mcat("Learned "); mcat(abname(CLS_AB0[h->cls] + k)); mcat("!"); mshow();
                        wait(20); while (1) { vsync(); read_keys(); if (pressed & (J_A | J_B)) break; }
                    }
                }
            }
        }
    }
    for (i = 0; i < party_n; i++) party[i].row = rows[i];
    fade(0);
    return RESULT_WIN;
}
