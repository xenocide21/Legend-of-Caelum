// Legend of Caelum - UI screens that live in a banked code segment (title, dialog box, status, game over).
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "game.h"

#define VWAIT() while (STAT_REG & STATF_BUSY)

// ---------------------------------------------------------------- dialog box
void dialog_box(const char *s) BANKED {
    uint8_t x = 1, y = 1, fast = 0;
    win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' '); win_fill(3, ' '); win_fill(4, ' ');
    move_win(7, 104);
    SHOW_WIN;
    read_keys();
    while (1) {
        char c = *s++;
        if (c == 0) break;
        if (c == '\n') { y += 2; x = 1; continue; }
        if (c == '\f') {
            uint8_t t = 0;
            while (1) {
                vsync(); read_keys(); t++;
                win_char(18, 4, (t & 16) ? '>' : ' ');
                if (pressed & (J_A | J_B)) break;
            }
            win_fill(1, ' '); win_fill(2, ' '); win_fill(3, ' '); win_fill(4, ' ');
            x = 1; y = 1; fast = 0;
            continue;
        }
        win_char(x++, y, c);
        if (!fast) { vsync(); read_keys(); if (pressed & (J_A | J_B)) fast = 1; }
    }
    wait_press(J_A | J_B);
    HIDE_WIN;
}

// ---------------------------------------------------------------- title screen
uint8_t title_screen(void) BANKED {
    uint8_t loaded;
    uint8_t i, t = 0;
    music_play(SONG_TITLE);
    DISPLAY_OFF;
    HIDE_SPRITES; HIDE_WIN;
    VBK_REG = 0;
    bank_bkg_data(TITLE_BANK, 0, TITLE_NTILES, title_tiles);
    VBK_REG = 0; bank_bkg_tiles(TITLE_MAP_BANK, 0, 0, 20, 18, title_map);
    VBK_REG = 1; bank_bkg_tiles(TITLE_MAP_BANK, 0, 0, 20, 18, title_attr);
    VBK_REG = 0;
    SCX_REG = 0; SCY_REG = 0;
    for (i = 0; i < 32; i++) pal_bg[i] = title_pal[i];
    apply_pal(0);
    DISPLAY_ON;
    fade(1);
    while (1) {
        vsync();
        t++; rnd();
        set_bkg_palette_entry(5, 2, (t & 32) ? pal_bg[20] : pal_bg[22]);
        read_keys();
        if (pressed & (J_START | J_A)) break;
    }
    set_bkg_palette_entry(5, 2, pal_bg[22]);
    loaded = title_menu();
    fade(0);
    SHOW_SPRITES;
    return loaded;
}

// ---------------------------------------------------------------- opening story (after New Game)
// returns 1 if the player skipped with START
static uint8_t story_wait(void) {
    uint8_t t = 0;
    while (1) {
        vsync(); read_keys(); t++;
        if (pressed & J_A) return 0;
        if (pressed & J_START) return 1;
    }
}
void intro_scene(void) BANKED {
    uint8_t k, skip = 0;
    music_play(SONG_INTRO);
    for (k = 0; k < NSTORY && !skip; k++) {
        const StoryPage *sp = &story_pages[k];
        uint8_t i;
        DISPLAY_OFF;
        HIDE_SPRITES; HIDE_WIN;
        VBK_REG = 0;
        bank_bkg_data(sp->tbank, 0, sp->nt, sp->tiles);
        bank_bkg_tiles(sp->mbank, 0, 0, 20, 18, sp->meta);
        VBK_REG = 1; bank_bkg_tiles(sp->mbank, 0, 0, 20, 18, sp->meta + 360);
        VBK_REG = 0;
        SCX_REG = 0; SCY_REG = 0;
        for (i = 0; i < 32; i++) pal_bg[i] = story_pal[k][i];
        apply_pal(0);
        DISPLAY_ON;
        fade(1);
        skip = story_wait();
        fade(0);
    }
    SHOW_SPRITES;
}

// ---------------------------------------------------------------- game over screen
void game_over_screen(void) BANKED {
    uint8_t k;
    music_play(SONG_GAMEOVER);
    for (k = 0; k < 18; k++) {
        uint8_t x;
        for (x = 0; x < 20; x++) win_char(x, k, '#');
    }
    win_text(5, 8, "GAME  OVER");
    win_text(2, 11, "Press A to retry");
    move_win(7, 0); SHOW_WIN; HIDE_SPRITES;
    for (k = 0; k < 32; k++) pal_bg[k] = 0;
    pal_bg[30] = 0x6318; pal_bg[31] = 0x1B5F;
    fade(1);
    wait_press(J_A | J_START);
    fade(0);
    HIDE_WIN; SHOW_SPRITES;
}

char dtxt[304];
void dialog_id_box(uint8_t id) BANKED {              // the text lives in its own ROM bank: copy it to RAM first
    const char *p;
    uint8_t bk = id < DLG_SPLIT ? DLG_BANK : DLG2_BANK;
    bank_read(bk, (uint8_t *)&p, (const uint8_t *)(id < DLG_SPLIT ? &dialogs[id] : &dialogs2[id - DLG_SPLIT]), 2);
    bank_read(bk, (uint8_t *)dtxt, (const uint8_t *)p, 255);
    bank_read(bk, (uint8_t *)dtxt + 255, (const uint8_t *)p + 255, 48);
    dtxt[303] = 0;
    dialog_box(dtxt);
}

// ---------------------------------------------------------------- battle intro (flash twice, then shatter to black)
void battle_intro(int16_t cam_cx, int16_t cam_cy) BANKED {
    uint8_t k;
    uint16_t lf = 1, cnt = 0, o;
    uint8_t blk = FONT_BASE + font_map['#'];
    for (k = 0; k < 2; k++) {
        vsync(); apply_white(); vsync(); vsync();
        vsync(); apply_pal(8); vsync(); vsync();
    }
    HIDE_SPRITES;
    do {
        lf = (lf >> 1) ^ ((lf & 1) ? 0x110 : 0);
        if (lf <= 399) {
            uint16_t idx = lf - 1;
            uint8_t cx = idx % 21, cy = idx / 21;
            uint8_t *a;
            o = (uint16_t)(cam_cy + cy) & 31; o <<= 5; o += (uint16_t)(cam_cx + cx) & 31;
            a = (uint8_t *)(0x9800u + o);
            VBK_REG = 0; VWAIT(); *a = blk;
            VBK_REG = 1; VWAIT(); *a = 0x8F;
            VBK_REG = 0;
        }
        if ((++cnt & 31) == 0) vsync();
    } while (lf != 1);
}

// ---------------------------------------------------------------- story scenes
// A scene is a short byte script stored in an event's text field (runs from RAM). All arguments are stored +1 so
// that no byte is 0. Ops: 1 TEXT id | 2 FACE actor dir | 3 MOVE actor dir n | 4 WAIT n(x4 frames)
//                         5 JOIN hero | 6 REMOVE actor | 7 SETFLAG bit
void scene_run(const char *s) BANKED {
    uint8_t a, d, n;
    while (*s) {
        switch (*s++) {
        case 1: dialog_id_box(*s++ - 1); break;
        case 2: a = *s++ - 1; A[a].dir = *s++ - 1; draw_all(); break;
        case 3:
            a = *s++ - 1; d = *s++ - 1; n = *s++ - 1;
            while (n-- && actor_try(a, d) == 1)
                while (A[a].moving) { vsync(); actor_move(&A[a]); draw_all(); update_prio(); }
            break;
        case 4: n = (*s++ - 1) << 2; while (n--) vsync(); break;
        case 5: recruit(*s++ - 1); break;
        case 6: A[*s++ - 1].flags = 0; draw_all(); update_prio(); break;
        case 7: n = *s++ - 1; STORY_SET(n); break;
        case 8: scene_take_gp(); break;
        case 9: scene_fight(*s++ - 1); break;
        case 10: scene_give_gp(); break;
        case 11: depart_hero2(); break;
        case 12: heal_party(); sfx_play(SFX_HEAL); break;
        case 13: ending_roll(); break;
        case 14: inv[*s++ - 1]++; sfx_play(SFX_CHEST); break;
        }
    }
}

// the ending: the sun returns, a few cards of text, then back to the title screen
void ending_roll(void) BANKED {
    uint8_t k;
    music_play(SONG_FANFARE);
    for (k = 105; k <= 108; k++) dialog_id_box(k);
    if (STORY_GET(ST_NGP)) { dialog_id_box(135); scene_fight(28); dialog_id_box(136); }      // the hidden ninth fight (New Game+ only)
    save_clear();
    dialog_id_box(110);
    fade(0);
    reset();
}

// Caelum's walking sprites (tiles 0-95) or Caelum riding Comet (also 96 tiles)
void load_hero_gfx(uint8_t riding) BANKED {
    VBK_REG = 0;
    if (riding == 3) bank_sprite_data(AIR_BANK, 0, 96, airship_tiles);
    else if (riding == 2) bank_sprite_data(SHIP_BANK, 0, 96, ship_tiles);
    else if (riding) bank_sprite_data(MOUNT_BANK, 0, 96, mount_tiles);
    else bank_sprite_data(HERO_BANK, 0, HERO_NTILES, hero_tiles);
}
