// Legend of Caelum - menus (v0.4), banked: item/equipment database, shops, inn, party menu
// (Items / Equip / Status / Row / Save), battery saves (3 slots), New Game / Continue.
// Everything draws on the window layer (font tiles, palette 7, priority over sprites).
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "game.h"

extern const uint32_t mn_xp[100];

#define CF 1
#define CR 2
#define CW 4
#define CC 8
#define CT 16
#define CD 32
#define CU 64
#define CN 128
#define CALL 255

// ---------------------------------------------------------------- database
typedef struct { const char *name; uint8_t slot, atk, def, mag, str, spd, cls; uint16_t price; } EquipDef;
static const EquipDef EQ[EQN] = {
    { "Short Sword", SLOT_WEAPON, 16, 0, 0, 0, 0, CF | CR | CT | CD, 50 },     // 16
    { "Broadsword", SLOT_WEAPON, 28, 0, 0, 0, 0, CF | CD, 180 },        // 17
    { "Hand Axe", SLOT_WEAPON, 24, 0, 0, 2, 0, CF | CD, 140 },        // 18
    { "Dagger", SLOT_WEAPON, 12, 0, 0, 0, 1, CALL, 30 },        // 19
    { "Shortbow", SLOT_WEAPON, 14, 0, 0, 0, 0, CR | CT, 60 },          // 20
    { "Longbow", SLOT_WEAPON, 26, 0, 0, 0, 0, CR, 220 },        // 21
    { "Oak Staff", SLOT_WEAPON, 4, 0, 4, 0, 0, CW | CC | CU | CN, 40 },     // 22
    { "Spark Rod", SLOT_WEAPON, 6, 0, 10, 0, 0, CW | CN, 240 },         // 23
    { "Club", SLOT_WEAPON, 12, 0, 0, 0, 0, CC | CF | CU, 30 },     // 24
    { "Flanged Mace", SLOT_WEAPON, 22, 0, 0, 0, 0, CC | CF | CU, 160 },   // 25
    { "Buckler", SLOT_SHIELD, 0, 4, 0, 0, 0, CF | CC | CD | CU, 40 },     // 26
    { "Iron Shield", SLOT_SHIELD, 0, 8, 0, 0, 0, CF | CC | CD, 150 },    // 27
    { "Leather Cap", SLOT_HEAD, 0, 2, 0, 0, 0, CALL, 30 },          // 28
    { "Iron Helm", SLOT_HEAD, 0, 6, 0, 0, 0, CF | CD, 120 },           // 29
    { "Wizard Hat", SLOT_HEAD, 0, 2, 4, 0, 0, CW | CN, 90 },            // 30
    { "Linen Robe", SLOT_BODY, 0, 4, 0, 0, 0, CALL, 30 },          // 31
    { "Wool Robe", SLOT_BODY, 0, 8, 2, 0, 0, CW | CC | CR | CU | CN, 90 },  // 32
    { "Soft Leather", SLOT_BODY, 0, 8, 0, 0, 0, CF | CR | CC | CT | CD | CU, 60 },  // 33
    { "Hard Leather", SLOT_BODY, 0, 14, 0, 0, 0, CF | CR | CC | CT | CD | CU, 180 }, // 34
    { "Steel Chain", SLOT_BODY, 0, 20, 0, 0, 0, CF | CC | CD, 350 },     // 35
    { "Bronze Plate", SLOT_BODY, 0, 24, 0, 0, 0, CF | CD, 500 },          // 36
    { "Power Ring", SLOT_ACC, 0, 0, 0, 6, 0, CALL, 400 },          // 37
    { "Guard Ring", SLOT_ACC, 0, 6, 0, 0, 0, CALL, 400 },          // 38
    { "Swift Boots", SLOT_ACC, 0, 0, 0, 0, 3, CALL, 500 },          // 39
    { "Whisper", SLOT_WEAPON, 38, 0, 0, 0, 3, CT, 0 },           // 40
    { "Shadowpelt", SLOT_BODY, 0, 26, 0, 0, 2, CT, 0 },             // 41
    { "Mirror Shield", SLOT_SHIELD, 0, 16, 0, 0, 0, CF | CC | CD, 0 },  // 42
    { "Wyrm Lance", SLOT_WEAPON, 36, 0, 0, 0, 2, CD, 0 },           // 43
    { "Heartwood", SLOT_WEAPON, 10, 0, 14, 0, 0, CU, 0 },            // 44
    { "Soulreaver", SLOT_WEAPON, 22, 0, 12, 0, 1, CN, 0 },           // 45
    { "Excalibur", SLOT_WEAPON, 84, 0, 8, 4, 0, CF, 0 },           // 46
    { "Starfall Bow", SLOT_WEAPON, 52, 0, 0, 0, 3, CR, 0 },           // 47
    { "Aeons Staff", SLOT_WEAPON, 12, 0, 32, 0, 0, CW, 0 },           // 48
    { "Dawnbringer", SLOT_WEAPON, 40, 0, 12, 0, 0, CC, 0 },           // 49
    { "Wyrmscale", SLOT_BODY, 0, 40, 0, 4, 0, CD, 0 },             // 50
    { "Archmage Vst", SLOT_BODY, 0, 24, 20, 0, 0, CW | CN, 0 },       // 51
    { "Sunforged Pl", SLOT_BODY, 0, 48, 0, 0, 0, CF | CD | CC, 0 },   // 52
    { "Gale Bow", SLOT_WEAPON, 38, 0, 0, 0, 3, CR | CT, 0 },      // 53
    { "Titan Cleaver", SLOT_WEAPON, 56, 0, 0, 6, 0, CF | CD, 0 },      // 54
    { "Aegis", SLOT_SHIELD, 0, 28, 0, 0, 0, CF | CC | CD, 0 }, // 55
    { "Lucky Charm", SLOT_ACC, 0, 0, 0, 0, 4, CALL, 0 },             // 56
    { "Moonweave", SLOT_BODY, 0, 22, 16, 0, 0, CW | CC | CU | CN, 0 },  // 57
};
static const char * const CONS_NAME[3] = { "Potion", "Ether", "Phoenix Dn" };
static const uint16_t CONS_PRICE[3] = { 20, 150, 300 };
static const char * const CONS_INFO[3] = { "Heals 25% HP", "Restores 20% MP", "Revives a fallen ally" };
static const char * const TOME_NAME[8] = { "Ice Tome", "Spark Tome", "Protect Tome", "Raise Tome", "Nova Tome", "Dawn Tome", "Wild Tome", "Dusk Tome" };
static const uint16_t TOME_PRICE[8] = { 300, 450, 500, 900, 4000, 4000, 4000, 4000 };
static const uint8_t TOME_CLS[8] = { CLS_WIZARD, CLS_WIZARD, CLS_CLERIC, CLS_CLERIC, CLS_WIZARD, CLS_CLERIC, CLS_DRUID, CLS_NECRO };
static const uint8_t TOME_BIT[8] = { 1, 2, 2, 3, 4, 4, 4, 3 };
static const char * const CLS_NAME[8] = { "Fighter", "Ranger", "Wizard", "Cleric", "Thief", "Dragoon", "Druid", "Necro" };
static const char * const SLOT_NAME[5] = { "Wpn", "Shd", "Hed", "Bdy", "Acc" };
static const char * const AB_NAME[8][5] = {
    { "Power Strike", "Cleave", "Provoke", 0 },
    { "Twin Shot", "Pin Shot", "Volley", 0 },
    { "Fire", "Ice", "Spark", "Sleep", "Supernova" },
    { "Cure", "Smite", "Protect", "Raise", "Resurrection" },
    { "Backstab", "Steal", "Twin Blades", 0 },
    { "Jump", "Impale", "Lance Rush", 0 },
    { "Thorns", "Mend", "Entangle", "Bear Form", "Wild Wrath" },
    { "Drain", "Reanimate", "Hex", "Eclipse" },
};

static const char *item_name(uint8_t id) {
    if (id < 3) return CONS_NAME[id];
    if (id >= IT_TOME0 && id < IT_TOME0 + 8) return TOME_NAME[id - IT_TOME0];
    if (id >= IT_EQ0 && id < IT_EQ0 + EQN) return EQ[id - IT_EQ0].name;
    return "?";
}
static uint16_t item_price(uint8_t id) {
    if (id < 3) return CONS_PRICE[id];
    if (id >= IT_TOME0 && id < IT_TOME0 + 8) return TOME_PRICE[id - IT_TOME0];
    return EQ[id - IT_EQ0].price;
}
static uint8_t can_equip(Hero *h, uint8_t id) { return (EQ[id - IT_EQ0].cls >> h->cls) & 1; }

static void recalc(Hero *h) {
    uint8_t s;
    h->wpn = h->arm = h->xstr = h->xmag = h->xspd = 0;
    for (s = 0; s < 5; s++) {
        uint8_t id = h->eq[s];
        if (id == NO_ITEM) continue;
        const EquipDef *e = &EQ[id - IT_EQ0];
        h->wpn += e->atk; h->arm += e->def; h->xstr += e->str; h->xmag += e->mag; h->xspd += e->spd;
    }
}
static uint16_t atk_of(Hero *h) { return h->str + h->xstr + h->wpn; }
static uint16_t def_of(Hero *h) { return h->def + h->arm; }

// strings in this bank can't be read from other banks: copy to RAM before handing them over
static char dbuf[64];
static void say(const char *s) { strcpy(dbuf, s); dialog_box(dbuf); }

// ---------------------------------------------------------------- drawing helpers
static void clr(void) { uint8_t y; for (y = 0; y < 18; y++) win_fill(y, ' '); }
static void open_full(void) { clr(); win_fill(0, '='); move_win(7, 0); SHOW_WIN; }
static void numr(uint8_t x, uint8_t y, uint16_t v, uint8_t w) {
    char b[6]; uint8_t i = 5;
    b[5] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v && i);
    while (5 - i < w) b[--i] = ' ';
    win_text(x, y, b + i);
}
static void msgline(const char *s) { win_fill(17, ' '); win_text(1, 17, s); }
static void wait_ab(void) { wait_press(J_A | J_B); }
static void pad(uint8_t x, uint8_t y, uint8_t w) { while (w--) win_char(x++, y, ' '); }

// vertical cursor list at column x; returns index or 0xFF on B
static uint8_t cursor_list(uint8_t x, uint8_t y0, uint8_t step, uint8_t n, uint8_t *cur) {
    uint8_t c = *cur;
    if (c >= n) c = 0;
    while (1) {
        uint8_t k;
        for (k = 0; k < n; k++) win_char(x, y0 + k * step, k == c ? '>' : ' ');
        vsync(); read_keys(); UI_SFX();
        if (pressed & J_UP) c = c ? c - 1 : n - 1;
        if (pressed & J_DOWN) c = (c + 1 == n) ? 0 : c + 1;
        if (pressed & J_A) { *cur = c; return c; }
        if (pressed & J_B) { *cur = c; return 0xFF; }
    }
}

// scrolling list: draw(idx, y) for each visible row, info(idx) on every move
typedef void (*RowFn)(uint8_t idx, uint8_t y);
static uint8_t scroll_list(uint8_t n, uint8_t y0, uint8_t vis, RowFn draw, RowFn info, uint8_t *cur) {
    uint8_t c = *cur, top = 0, redraw = 1, k;
    if (c >= n) c = 0;
    while (1) {
        if (c < top) { top = c; redraw = 1; }
        if (c >= top + vis) { top = c - vis + 1; redraw = 1; }
        if (redraw) {
            for (k = 0; k < vis; k++) {
                win_fill(y0 + k, ' ');
                if (top + k < n) draw(top + k, y0 + k);
            }
            win_char(19, y0, top ? '-' : ' ');
            win_char(19, y0 + vis - 1, (top + vis < n) ? '-' : ' ');
            redraw = 0;
        }
        for (k = 0; k < vis; k++) win_char(0, y0 + k, (top + k == c) ? '>' : ' ');
        if (info) info(c, 0);
        while (1) {
            vsync(); read_keys();
            if (pressed & (J_UP | J_DOWN | J_A | J_B)) break;
        }
        if (pressed & J_UP) c = c ? c - 1 : n - 1;
        if (pressed & J_DOWN) c = (c + 1 == n) ? 0 : c + 1;
        if (pressed & J_A) { *cur = c; return c; }
        if (pressed & J_B) { *cur = c; return 0xFF; }
    }
}

static uint8_t yes_no(uint8_t y) {
    uint8_t c = 0;
    win_text(2, y, "Yes"); win_text(8, y, "No");
    while (1) {
        win_char(1, y, c == 0 ? '>' : ' '); win_char(7, y, c == 1 ? '>' : ' ');
        vsync(); read_keys();
        if (pressed & (J_LEFT | J_RIGHT | J_UP | J_DOWN)) c ^= 1;
        if (pressed & J_A) return c == 0;
        if (pressed & J_B) return 0;
    }
}

// ---------------------------------------------------------------- new game
static const Hero start[NPARTY] = {
    { "Caelum",  CLS_FIGHTER, 1, 0, 0, 40, 40, 10, 10, 12, 8, 2, 7,  0, 0, 0, 0, 0, { 16, NO_ITEM, 28, 33, NO_ITEM }, 1, 0 },
    { "Wren",    CLS_RANGER,  1, 1, 0, 32, 32, 10, 10, 10, 6, 3, 10, 0, 0, 0, 0, 0, { 20, NO_ITEM, 28, 33, NO_ITEM }, 1, 0 },
    { "Elexa",   CLS_WIZARD,  1, 1, 0, 22, 22, 20, 20, 4, 4, 12, 8,  0, 0, 0, 0, 0, { 22, NO_ITEM, NO_ITEM, 31, NO_ITEM }, 1, 0 },
    { "Aurelie", CLS_CLERIC,  1, 0, 0, 28, 28, 18, 18, 7, 7, 10, 6,  0, 0, 0, 0, 0, { 24, 26, NO_ITEM, 31, NO_ITEM }, 1, 0 },
    { "Corvin",  CLS_THIEF,   1, 0, 0, 30, 30, 8, 8, 9, 6, 3, 13,  0, 0, 0, 0, 0, { 19, NO_ITEM, 28, 33, NO_ITEM }, 1, 0 },
    { "Ysolde",  CLS_DRAGOON, 1, 0, 0, 38, 38, 9, 9, 11, 8, 2, 8,  0, 0, 0, 0, 0, { 16, NO_ITEM, 28, 33, NO_ITEM }, 1, 0 },
    { "Bramble", CLS_DRUID,   1, 0, 0, 30, 30, 14, 14, 8, 6, 9, 6,  0, 0, 0, 0, 0, { 24, NO_ITEM, NO_ITEM, 31, NO_ITEM }, 1, 0 },
    { "Vesper",  CLS_NECRO,   1, 1, 0, 24, 24, 18, 18, 4, 4, 12, 9,  0, 0, 0, 0, 0, { 19, NO_ITEM, NO_ITEM, 31, NO_ITEM }, 1, 0 },
};

void recruit(uint8_t cls) BANKED {
    uint8_t k = party_n;
    Hero t;
    while (k < NPARTY && party[k].cls != cls) k++;
    if (k == NPARTY) return;
    if (party_n >= 4) { hero_catchup(k, party[0].lvl); recalc(&party[k]); party[k].hp = party[k].hpmax; party[k].mp = party[k].mpmax; return; }     // party is full: waits in reserve
    if (k != party_n) {                              // keep the party in the order heroes joined
        memcpy(&t, &party[party_n], sizeof(Hero));
        memcpy(&party[party_n], &party[k], sizeof(Hero));
        memcpy(&party[k], &t, sizeof(Hero));
    }
    hero_catchup(party_n, party[0].lvl);
    recalc(&party[party_n]);
    party[party_n].hp = party[party_n].hpmax; party[party_n].mp = party[party_n].mpmax;
    party_n++;
}

void dismiss(uint8_t cls) BANKED {                  // a hero leaves the active party but keeps their stats (reserve)
    uint8_t k;
    Hero t;
    for (k = 0; k < party_n && party[k].cls != cls; k++) ;
    if (k == party_n) return;
    memcpy(&t, &party[k], sizeof(Hero));
    for (; k + 1 < party_n; k++) memcpy(&party[k], &party[k + 1], sizeof(Hero));
    memcpy(&party[party_n - 1], &t, sizeof(Hero));
    party_n--;
}

// compulsory event after the Fen Hydra: Wren or Elexa is called away until you have freed Corvin and visit an inn
void depart_hero(void) BANKED {
    uint8_t cls = ((play_sec ^ rnd()) & 1) ? CLS_RANGER : CLS_WIZARD, k, in = 0, other;
    other = cls == CLS_RANGER ? CLS_WIZARD : CLS_RANGER;
    for (k = 0; k < party_n; k++) if (party[k].cls == cls) in = 1;
    if (!in) {
        cls = other;
        for (k = 0; k < party_n; k++) if (party[k].cls == cls) in = 1;
        if (!in) return;                                   // neither is with us
    }
    dialog_id(cls == CLS_RANGER ? 48 : 49);
    dismiss(cls);
    STORY_SET(ST_DEPART);
    if (cls == CLS_WIZARD) STORY_SET(ST_GONE_ELEXA);
}

// compulsory event at the Frozen Grove: one DPS / support hero (Ranger, Wizard, Thief or Dragoon) goes off on an errand
// and waits at an inn once Bramble has been found (story bit 79 = gone, bits 80-82 = their class, 83 = returned)
void depart_hero2(void) BANKED {
    uint8_t k, cls = 0xFF;
    for (k = party_n; k > 1; k--) {                       // last such hero in the party order (Caelum and the Cleric stay)
        uint8_t c = party[k - 1].cls;
        if (c == CLS_RANGER || c == CLS_WIZARD || c == CLS_THIEF || c == CLS_DRAGOON) { cls = c; break; }
    }
    if (cls == 0xFF) return;
    strcpy(dbuf, party[k - 1].name); strcat(dbuf, ": Go on ahead.\nSomething in these\fwoods needs looking\ninto. Find me at an\finn once you have him.");
    dialog_box(dbuf);
    dismiss(cls);
    story[10] = (story[10] & 0xF8) | cls;
    STORY_SET(79);
}

void new_game(void) BANKED {
    uint8_t i;
    memcpy(party, start, sizeof(party));
    party_n = 1; memset(story, 0, 16);
    for (i = 0; i < NPARTY; i++) recalc(&party[i]);
    memset(inv, 0, NBAG);
    inv[IT_POTION] = 3; inv[IT_PHOENIX] = 1;
    gp = 50;
    memset(chest_flags, 0, 16);
    sailing = 0; flying = 0; mounted = 0; ship_map = 0xFF;
    play_min = 0; play_sec = 0;
    last_slot = 0xFF;
}

// ---------------------------------------------------------------- saving (battery RAM, 3 slots)
#define SAVE_MAGIC 0xCAE1
typedef struct {
    uint16_t magic;
    Hero party[4];
    uint8_t pn, story[8];
    uint8_t inv[NBAG];
    uint16_t gp;
    uint8_t chest[4];
    uint8_t map, u, v, dir;
    char mapname[18];
    uint16_t pmin;
    uint8_t psec;
    uint16_t sum;
    uint8_t ver, chest2[12], sum2;      // v0.6: chest/gate flags 32..127 (old saves end at 'sum' and load with ver != 2)
    uint8_t sail, shm, shu, shv;        // v0.6e (ver 3): sailing flag and where the ship is moored
    Hero extra;                         // v0.6e (ver 3): the fifth hero (Corvin)
    Hero extra2[3];                     // v0.7b (ver 4): heroes six to eight (Ysolde, Bramble, Vesper)
    uint8_t story_hi[8];                // v0.7c (ver 4): story bits 64-127
} Save;
typedef char save_fits_a_slot[sizeof(Save) <= 512 ? 1 : -1];
static Save sv;

static uint16_t save_sum(void) {
    const uint8_t *p = (const uint8_t *)&sv;
    uint16_t s = 0x1234, i;
    for (i = 0; i < (uint16_t)((const uint8_t *)&sv.sum - p); i++) s = (s << 1 | s >> 15) + p[i];
    return s;
}
static uint8_t *slot_addr(uint8_t slot) { return (uint8_t *)(0xA000u + (uint16_t)slot * 0x200u); }

static uint8_t read_slot(uint8_t slot) {      // into sv; 1 if valid
    ENABLE_RAM; SWITCH_RAM(0);
    memcpy(&sv, slot_addr(slot), sizeof(Save));
    DISABLE_RAM;
    if (sv.magic != SAVE_MAGIC || sv.sum != save_sum()) return 0;
    {   // v0.6 extension block: absent in saves made before the Sunken Bell Mines
        uint8_t i, s2 = 0x5A;
        for (i = 0; i < 12; i++) s2 += sv.chest2[i];
        if (sv.ver < 2 || sv.ver > 5 || sv.sum2 != s2) {
            memset(sv.chest2, 0, 12); sv.ver = 0;
            sv.chest2[4] = sv.chest[2]; sv.chest2[5] = sv.chest[3];      // old gate bits 16-31 -> ids 64-79
            sv.chest[2] = sv.chest[3] = 0;
        }
    }
    return 1;
}
static void write_slot(uint8_t slot) {
    sv.magic = SAVE_MAGIC;
    memcpy(sv.party, party, 4 * sizeof(Hero));
    sv.pn = party_n; memcpy(sv.story, story, 8);
    memcpy(sv.inv, inv, NBAG);
    sv.gp = gp;
    memcpy(sv.chest, chest_flags, 4); memcpy(sv.chest2, chest_flags + 4, 12);
    memcpy(sv.story_hi, story + 8, 8); sv.ver = 5; memcpy(sv.extra2, &party[5], 3 * sizeof(Hero)); sv.sail = sailing ? 1 : flying ? 2 : 0; sv.shm = ship_map; sv.shu = ship_u; sv.shv = ship_v; memcpy(&sv.extra, &party[4], sizeof(Hero)); { uint8_t i, s2 = 0x5A; for (i = 0; i < 12; i++) s2 += sv.chest2[i]; sv.sum2 = s2; }
    sv.map = cur_map; sv.u = hu; sv.v = hv; sv.dir = hdir;
    memcpy(sv.mapname, map_name, 18);
    sv.pmin = play_min; sv.psec = play_sec;
    sv.sum = save_sum();
    ENABLE_RAM; SWITCH_RAM(0);
    memcpy(slot_addr(slot), &sv, sizeof(Save));
    DISABLE_RAM;
    last_slot = slot;
}
void save_clear(void) BANKED { write_slot(3); }   // the cleared game unlocks New Game+

void ng_plus(void) BANKED {                              // New Game+: keep levels, gear and gold; story and chests start over
    if (!load_slot(3)) return;
    party_n = 1; memset(story, 0, 16); STORY_SET(ST_NGP);
    memset(chest_flags, 0, 16);
    sailing = 0; flying = 0; mounted = 0; ship_map = 0xFF;
    last_slot = 0xFF;
}

uint8_t load_slot(uint8_t slot) BANKED {
    if (!read_slot(slot)) return 0;
    memcpy(party, sv.party, 4 * sizeof(Hero));
    if (sv.ver >= 4) memcpy(&party[5], sv.extra2, 3 * sizeof(Hero));
    else { memcpy(&party[5], &start[5], 3 * sizeof(Hero)); recalc(&party[5]); recalc(&party[6]); recalc(&party[7]); }
    if (sv.ver >= 3) { memcpy(&party[4], &sv.extra, sizeof(Hero)); sailing = sv.sail == 1; flying = sv.sail == 2; mounted = sv.sail != 0; ship_map = sv.shm; ship_u = sv.shu; ship_v = sv.shv; }
    else { memcpy(&party[4], &start[4], sizeof(Hero)); recalc(&party[4]); sailing = 0; flying = 0; mounted = 0; ship_map = 0xFF; }
    party_n = sv.pn; memcpy(story, sv.story, 8); memset(story + 8, 0, 8); if (sv.ver >= 5) memcpy(story + 8, sv.story_hi, 8);
    memcpy(inv, sv.inv, NBAG);
    gp = sv.gp;
    memcpy(chest_flags, sv.chest, 4); memcpy(chest_flags + 4, sv.chest2, 12);
    load_map_id = sv.map; load_u = sv.u; load_v = sv.v; load_dir = sv.dir;
    play_min = sv.pmin; play_sec = sv.psec;
    last_slot = slot;
    return 1;
}

static void time_text(uint8_t x, uint8_t y, uint16_t m, uint8_t s) {
    numr(x, y, m / 60, 2); win_char(x + 2, y, ':');
    m %= 60; win_char(x + 3, y, '0' + m / 10); win_char(x + 4, y, '0' + m % 10);
    (void)s;
}

// draws the 3 slots (rows 3-5, 7-9, 11-13); returns bitmask of valid slots
static uint8_t draw_slots(void) {
    uint8_t s, mask = 0;
    for (s = 0; s < 3; s++) {
        uint8_t y = 3 + s * 4;
        win_fill(y, ' '); win_fill(y + 1, ' '); win_fill(y + 2, ' ');
        win_char(2, y, '1' + s);
        if (read_slot(s)) {
            mask |= 1 << s;
            win_text(4, y, sv.party[0].name);
            win_text(13, y, "Lv"); numr(16, y, sv.party[0].lvl, 2);
            win_text(4, y + 1, sv.mapname);
            win_text(4, y + 2, "Time"); time_text(9, y + 2, sv.pmin, sv.psec);
        } else win_text(4, y, "-- empty --");
    }
    return mask;
}

static uint8_t slot_cur;
void save_menu(void) BANKED {
    uint8_t s, mask;
    open_full();
    win_text(1, 1, "Save to which slot?");
    mask = draw_slots();
    s = cursor_list(1, 3, 4, 3, &slot_cur);
    if (s != 0xFF) {
        uint8_t ok = 1;
        if (mask & (1 << s)) { msgline("Overwrite?"); ok = yes_no(16); win_fill(16, ' '); }
        if (ok) {
            write_slot(s);
            draw_slots();
            msgline("Saved!");
            wait_ab();
        }
    }
    HIDE_WIN;
}

static const uint16_t UI_PAL[4] = { 0x0000, 0x2C83, 0x7FFF, 0x1B5F };
static void title_row(uint8_t i, uint8_t y) { win_text(2, y, i == 0 ? "New Game" : i == 1 ? "Continue" : "New Game+"); }
uint8_t title_menu(void) BANKED {
    uint8_t s, mask = 0, c = 0, cleared;
    set_bkg_palette(7, 1, UI_PAL);       // the title art doesn't use palette 7: borrow it for menus
    for (s = 0; s < 3; s++) if (read_slot(s)) mask |= 1 << s;
    cleared = read_slot(3);
    if (!mask && !cleared) return 0;
    while (1) {
        // small box at the bottom of the title screen
        win_fill(0, ' '); win_fill(1, ' ');
        move_win(7, 128); SHOW_WIN;                         // two rows under the logo; a third entry (New Game+) scrolls
        s = scroll_list(cleared ? 3 : 2, 0, 2, title_row, 0, &c);
        if (s == 0) { HIDE_WIN; return 0; }
        if (s == 2) { HIDE_WIN; return 2; }
        if (s == 1 && mask) {
            open_full();
            win_text(1, 1, "Continue which?");
            draw_slots();
            s = cursor_list(1, 3, 4, 3, &slot_cur);
            if (s != 0xFF && (mask & (1 << s)) && load_slot(s)) { HIDE_WIN; return 1; }
        }
    }
}

// ---------------------------------------------------------------- party menu
// 24x24 portraits live in VRAM bank 1 tiles 128..163 (free space between the actor tiles and the font)
#define PORT_T0 128
static void win_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    uint8_t *a = (uint8_t *)(0x9C00u + ((uint16_t)y << 5) + x);
    VBK_REG = 0; while (STAT_REG & STATF_BUSY) ; *a = tile;
    VBK_REG = 1; while (STAT_REG & STATF_BUSY) ; *a = attr;
    VBK_REG = 0;
}
static void load_portrait(uint8_t slot, uint8_t cls) {
    VBK_REG = 1;
    bank_bkg_data(PORTRAIT_BANK, PORT_T0 + slot * 9, 9, portrait_tiles + (uint16_t)cls * 144u);
    VBK_REG = 0;
    set_bkg_palette(slot, 1, portrait_pal[cls]);
}
static void show_portrait(uint8_t x, uint8_t y, uint8_t slot) {
    uint8_t i, j;
    for (j = 0; j < 3; j++) for (i = 0; i < 3; i++) win_cell(x + i, y + j, PORT_T0 + slot * 9 + j * 3 + i, 0x88 | slot);
}
static void draw_party_panel(void) {
    uint8_t k;
    for (k = 0; k < party_n; k++) {
        Hero *h = &party[k];
        uint8_t y = 2 + k * 3;
        pad(12, y, 8); pad(12, y + 1, 8); pad(12, y + 2, 8);
        show_portrait(9, y, k);
        win_text(12, y, h->name);
        win_char(19, y + 1, h->row ? 'B' : 'F');
        win_char(12, y + 1, 'L'); numr(13, y + 1, h->lvl, 2);
        if (h->ko) win_text(12, y + 2, "KO");
        else { numr(12, y + 2, h->hp, 3); win_char(15, y + 2, '/'); numr(16, y + 2, h->hpmax, 3); }
    }
}
static uint8_t hero_cur;
static uint8_t pick_hero(void) { return cursor_list(8, 2, 3, party_n, &hero_cur); }

static void draw_main(uint8_t can_save) {
    uint8_t k;
    for (k = 0; k < party_n; k++) load_portrait(k, party[k].cls);
    clr(); win_fill(0, '=');
    win_text(1, 2, "Items"); win_text(1, 3, "Equip"); win_text(1, 4, "Status");
    win_text(1, 5, "Row"); win_text(1, 6, can_save ? "Save" : "-----"); win_text(1, 7, "Close");
    draw_party_panel();
    win_text(1, 14, "GP"); numr(4, 14, gp, 5);
    win_text(1, 15, "Time"); time_text(6, 15, play_min, play_sec);
    if (IN_DUNGEON) {
        win_text(1, 16, "Keys"); numr(6, 16, dkeys, 1);
        if (STORY_GET(ST_MAP)) win_text(9, 16, "Map");
        if (STORY_GET(ST_COMPASS)) win_text(13, 16, "Cmp");
        if (STORY_GET(ST_BKEY)) win_text(17, 16, "Bos");
    }
}

// items
static uint8_t ilist[16], in_n, icur;
static void item_row(uint8_t i, uint8_t y) {
    uint8_t id = ilist[i];
    win_text(1, y, item_name(id)); win_char(15, y, 'x'); numr(16, y, inv[id], 2);
}
static void item_info(uint8_t i, uint8_t y) {
    uint8_t id = ilist[i];
    (void)y;
    win_fill(16, ' ');
    if (id < 3) win_text(1, 16, CONS_INFO[id]);
    else { win_text(1, 16, "Teaches a spell"); }
}
static void use_item(uint8_t id, uint8_t t) {
    Hero *h = &party[t];
    uint8_t used = 0;
    if (id == IT_POTION) { if (!h->ko && h->hp < h->hpmax) { uint16_t pv = h->hpmax >> 2; h->hp += pv < 50 ? 50 : pv; if (h->hp > h->hpmax) h->hp = h->hpmax; used = 1; } }
    else if (id == IT_ETHER) { if (!h->ko && h->mp < h->mpmax) { uint16_t ev = h->mpmax / 5; h->mp += ev < 20 ? 20 : ev; if (h->mp > h->mpmax) h->mp = h->mpmax; used = 1; } }
    else if (id == IT_PHOENIX) { if (h->ko) { h->ko = 0; h->hp = h->hpmax >> 2; if (!h->hp) h->hp = 1; used = 1; } }
    else if (id >= IT_TOME0 && id < IT_TOME0 + 8) {
        uint8_t k = id - IT_TOME0;
        if (h->cls == TOME_CLS[k] && !(h->learned & (1 << TOME_BIT[k]))) {
            h->learned |= 1 << TOME_BIT[k]; used = 1;
            msgline("Learned "); win_text(9, 17, AB_NAME[h->cls][TOME_BIT[k]]);
        }
    }
    if (used) { inv[id]--; if (id < 3) msgline("Used."); }
    else msgline("It won't help.");
}
static void items_screen(void) {
    while (1) {
        uint8_t k, sel;
        in_n = 0;
        for (k = 0; k < 16; k++) if (inv[k]) ilist[in_n++] = k;
        open_full();
        win_text(1, 1, "Items");
        if (!in_n) { win_text(1, 3, "Nothing to use."); wait_ab(); return; }
        sel = scroll_list(in_n, 3, 12, item_row, item_info, &icur);
        if (sel == 0xFF) return;
        draw_main(0);
        win_text(1, 9, "Use on?");
        k = pick_hero();
        if (k != 0xFF) { use_item(ilist[sel], k); draw_party_panel(); wait_ab(); }
    }
}

// equipment
static uint8_t eq_hero, eq_slot, cand[40], cand_n, ccur;
static void stats_block(Hero *h, uint8_t y) {
    win_text(1, y, "ATK"); numr(5, y, atk_of(h), 3);
    win_text(10, y, "DEF"); numr(14, y, def_of(h), 3);
    win_text(1, y + 1, "MAG"); numr(5, y + 1, h->mag + h->xmag, 3);
    win_text(10, y + 1, "SPD"); numr(14, y + 1, h->spd + h->xspd, 3);
}
static void draw_equip(Hero *h) {
    uint8_t s;
    open_full();
    win_text(1, 1, h->name); win_text(11, 1, CLS_NAME[h->cls]);
    for (s = 0; s < 5; s++) {
        win_text(1, 3 + s, SLOT_NAME[s]);
        win_text(5, 3 + s, h->eq[s] == NO_ITEM ? "-" : item_name(h->eq[s]));
    }
    stats_block(h, 9);
}
static void cand_row(uint8_t i, uint8_t y) {
    if (cand[i] == NO_ITEM) win_text(1, y, "(remove)");
    else { win_text(1, y, item_name(cand[i])); win_char(15, y, 'x'); numr(16, y, inv[cand[i]], 2); }
}
static void cand_info(uint8_t i, uint8_t y) {
    Hero *h = &party[eq_hero], tmp;
    (void)y;
    memcpy(&tmp, h, sizeof(Hero));
    tmp.eq[eq_slot] = cand[i];
    recalc(&tmp);
    win_fill(16, ' '); win_fill(17, ' ');
    win_text(1, 16, "ATK"); numr(4, 16, atk_of(h), 3); win_char(7, 16, '>'); numr(8, 16, atk_of(&tmp), 3);
    win_text(12, 16, "MAG"); numr(15, 16, h->mag + tmp.xmag, 3);
    win_text(1, 17, "DEF"); numr(4, 17, def_of(h), 3); win_char(7, 17, '>'); numr(8, 17, def_of(&tmp), 3);
    win_text(12, 17, "SPD"); numr(15, 17, h->spd + tmp.xspd, 3);
}
static void equip_screen(uint8_t hi) {
    static uint8_t scur;
    Hero *h = &party[hi];
    eq_hero = hi;
    while (1) {
        uint8_t s, k;
        draw_equip(h);
        s = cursor_list(0, 3, 1, 5, &scur);
        if (s == 0xFF) return;
        eq_slot = s;
        cand_n = 0;
        cand[cand_n++] = NO_ITEM;
        for (k = IT_EQ0; k < IT_EQ0 + EQN; k++)
            if (inv[k] && EQ[k - IT_EQ0].slot == s && can_equip(h, k)) cand[cand_n++] = k;
        clr(); win_fill(0, '=');
        win_text(1, 1, SLOT_NAME[s]); win_text(5, 1, h->eq[s] == NO_ITEM ? "-" : item_name(h->eq[s]));
        ccur = 0;
        k = scroll_list(cand_n, 3, 11, cand_row, cand_info, &ccur);
        if (k == 0xFF) continue;
        if (h->eq[s] != NO_ITEM) inv[h->eq[s]]++;
        h->eq[s] = cand[k];
        if (cand[k] != NO_ITEM) inv[cand[k]]--;
        recalc(h);
    }
}

// status
static void status_screen(uint8_t hi) {
    while (1) {
        Hero *h = &party[hi];
        uint8_t k, y;
        open_full();
        load_portrait(0, h->cls); show_portrait(1, 1, 0);
        win_text(5, 1, h->name); win_text(5, 2, CLS_NAME[h->cls]);
        win_text(5, 3, "Level"); numr(11, 3, h->lvl, 2);
        win_text(1, 6, h->row ? "Back row" : "Front row");
        win_text(1, 4, "HP"); numr(4, 4, h->hp, 3); win_char(7, 4, '/'); numr(8, 4, h->hpmax, 3);
        win_text(12, 4, IS_CASTER(h->cls) ? "MP" : "SP"); numr(15, 4, h->mp, 3);
        win_text(1, 5, "XP"); numr(4, 5, (uint16_t)(h->xp > 65535u ? 65535u : h->xp), 5);
        if (h->lvl < 99) {
            uint32_t nx = mn_xp[h->lvl + 1] - h->xp;
            win_text(10, 5, "Next"); numr(15, 5, (uint16_t)(nx > 65535u ? 65535u : nx), 5);
        }
        win_text(1, 7, "STR"); numr(5, 7, h->str + h->xstr, 3);
        win_text(10, 7, "ATK"); numr(14, 7, atk_of(h), 3);
        win_text(1, 8, "DEF"); numr(5, 8, def_of(h), 3);
        win_text(10, 8, "MAG"); numr(14, 8, h->mag + h->xmag, 3);
        win_text(1, 9, "SPD"); numr(5, 9, h->spd + h->xspd, 3);
        win_text(1, 11, IS_CASTER(h->cls) ? "Spells" : "Skills");
        y = 12;
        for (k = 0; k < 5; k++)
            if (AB_NAME[h->cls][k] && (h->learned & (1 << k))) { win_text(2, y, AB_NAME[h->cls][k]); y++; }
        win_text(1, 17, "<> other hero");
        while (1) {
            vsync(); read_keys();
            if (pressed & (J_A | J_B | J_START)) return;
            if (pressed & J_RIGHT) { hi = (hi + 1 == party_n) ? 0 : hi + 1; break; }
            if (pressed & J_LEFT) { hi = hi ? hi - 1 : party_n - 1; break; }
        }
    }
}

void party_menu(uint8_t can_save) BANKED {
    static uint8_t mcur;
    uint8_t sel, k;
    while (1) {
        draw_main(can_save);
        move_win(7, 0); SHOW_WIN;
        sel = cursor_list(0, 2, 1, 6, &mcur);
        if (sel == 0xFF || sel == 5) break;
        if (sel == 0) items_screen();
        else if (sel == 1) { k = pick_hero(); if (k != 0xFF) equip_screen(k); }
        else if (sel == 2) { k = pick_hero(); if (k != 0xFF) status_screen(k); }
        else if (sel == 3) {
            while (1) {
                k = pick_hero();
                if (k == 0xFF) break;
                party[k].row ^= 1; draw_party_panel();
            }
        } else if (sel == 4) {
            if (can_save) save_menu();
            else { msgline("Save at a crystal."); wait_ab(); }
        }
    }
    menu_closed();                // give the map its palettes (and any tiles the portraits overwrote) back
    HIDE_WIN;
}

// ---------------------------------------------------------------- shops
static const uint8_t SHOP_STORE[] = { 0, 1, 2, 8, 9, 10, 11, 37, 38 };
static const uint8_t SHOP_SMITH[] = { 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35 };
static const uint8_t *shop_list;
static uint8_t shop_n, scur2;

static void shop_head(const char *name) {
    win_fill(1, ' ');
    win_text(1, 1, name);
    win_text(12, 1, "GP"); numr(14, 1, gp, 5);
}
static void buy_row(uint8_t i, uint8_t y) {
    uint8_t id = shop_list[i];
    win_text(1, y, item_name(id)); numr(14, y, item_price(id), 5);
}
static void equip_info(uint8_t id) {
    uint8_t k;
    win_fill(16, ' ');
    for (k = 0; k < party_n; k++) {
        Hero *h = &party[k];
        uint8_t x = k * 5;
        win_char(x, 16, h->name[0]); win_char(x + 1, 16, h->name[1]);
        if (!can_equip(h, id)) { win_text(x + 2, 16, "--"); continue; }
        {
            Hero tmp; int16_t d;
            memcpy(&tmp, h, sizeof(Hero));
            tmp.eq[EQ[id - IT_EQ0].slot] = id;
            recalc(&tmp);
            d = (EQ[id - IT_EQ0].slot == SLOT_WEAPON) ? (int16_t)atk_of(&tmp) - (int16_t)atk_of(h)
              : (int16_t)def_of(&tmp) - (int16_t)def_of(h) + (int16_t)(tmp.xmag + tmp.xspd + tmp.xstr) - (int16_t)(h->xmag + h->xspd + h->xstr);
            win_char(x + 2, 16, d > 0 ? '+' : d < 0 ? '-' : '=');
            if (d < 0) d = -d;
            if (d) numr(x + 3, 16, d, 2);
        }
    }
}
static void buy_info(uint8_t i, uint8_t y) {
    uint8_t id = shop_list[i];
    (void)y;
    if (id >= IT_EQ0) equip_info(id);
    else { win_fill(16, ' '); win_text(1, 16, id < 3 ? CONS_INFO[id] : "Teaches a spell"); }
    win_fill(17, ' '); win_text(1, 17, "Have"); numr(6, 17, inv[id], 2);
}
static uint8_t sell_ids[NBAG], sell_n;
static void sell_row(uint8_t i, uint8_t y) {
    uint8_t id = sell_ids[i];
    win_text(1, y, item_name(id)); win_char(13, y, 'x'); numr(14, y, inv[id], 2);
    numr(16, y, item_price(id) >> 1, 4);
}
static void sell_info(uint8_t i, uint8_t y) { (void)i; (void)y; }

void shop(uint8_t id) BANKED {
    const char *name = id ? "Smithy" : "General Store";
    static uint8_t top_cur;
    shop_list = id ? SHOP_SMITH : SHOP_STORE;
    shop_n = id ? sizeof(SHOP_SMITH) : sizeof(SHOP_STORE);
    while (1) {
        uint8_t sel;
        open_full(); shop_head(name);
        win_text(2, 3, "Buy"); win_text(2, 4, "Sell"); win_text(2, 5, "Leave");
        msgline(id ? "Need a fine blade?" : "Welcome, welcome!");
        sel = cursor_list(1, 3, 1, 3, &top_cur);
        if (sel == 0xFF || sel == 2) break;
        if (sel == 0) {
            while (1) {
                uint8_t k, it;
                clr(); win_fill(0, '='); shop_head(name);
                k = scroll_list(shop_n, 3, 12, buy_row, buy_info, &scur2);
                if (k == 0xFF) break;
                it = shop_list[k];
                if (gp < item_price(it)) { msgline("Not enough GP."); wait_ab(); continue; }
                if (inv[it] >= 99) { msgline("You can't carry more."); wait_ab(); continue; }
                gp -= item_price(it); inv[it]++;
                msgline("Thank you!"); wait_ab();
            }
        } else {
            static uint8_t sc;
            while (1) {
                uint8_t k, it;
                sell_n = 0;
                for (k = 0; k < NBAG; k++) if (inv[k]) sell_ids[sell_n++] = k;
                clr(); win_fill(0, '='); shop_head(name);
                if (!sell_n) { msgline("Nothing to sell."); wait_ab(); break; }
                k = scroll_list(sell_n, 3, 12, sell_row, sell_info, &sc);
                if (k == 0xFF) break;
                it = sell_ids[k];
                inv[it]--; gp += item_price(it) >> 1;
                if (k >= sell_n - 1 && !inv[it] && sc) sc--;
            }
        }
    }
    HIDE_WIN;
}

// ---------------------------------------------------------------- inn
// heroes who are waiting (recruited, back from any errand) and not in the active party
static uint8_t reserve_list(uint8_t *out) {
    uint8_t k, n = 0;
    for (k = party_n; k < NPARTY; k++) {
        uint8_t c = party[k].cls;
        uint8_t ok = c == CLS_RANGER ? STORY_GET(ST_WREN) : c == CLS_WIZARD ? STORY_GET(ST_ELEXA) :
                     c == CLS_CLERIC ? STORY_GET(ST_AURELIE) : c == CLS_THIEF ? STORY_GET(ST_CORVIN) :
                     c == CLS_DRAGOON ? STORY_GET(ST_YSOLDE) : c == CLS_DRUID ? STORY_GET(ST_BRAMBLE) : c == CLS_NECRO ? STORY_GET(39) : 0;
        if (ok && STORY_GET(79) && !STORY_GET(83) && c == (story[10] & 7)) ok = 0;
        if (ok && STORY_GET(ST_DEPART) && !STORY_GET(ST_RETURNED) && c == (STORY_GET(ST_GONE_ELEXA) ? CLS_WIZARD : CLS_RANGER)) ok = 0;
        if (ok) out[n++] = k;
    }
    return n;
}

static void swap_rows(uint8_t first, uint8_t n, const uint8_t *idx) {
    uint8_t k;
    for (k = 0; k < n; k++) {
        Hero *h = &party[idx ? idx[k] : first + k];
        win_text(3, 3 + k * 2, h->name); win_text(12, 3 + k * 2, CLS_NAME[h->cls]);
        win_text(3, 4 + k * 2, "L"); numr(4, 4 + k * 2, h->lvl, 2);
    }
}

// at an inn: put reserve heroes into the party (Caelum always stays)
static void party_swap(void) {
    uint8_t res[NPARTY], nr = reserve_list(res), s, r;
    static uint8_t c1, c2;
    Hero t;
    if (!nr) return;
    if (party_n >= 4) {
        open_full(); win_text(1, 1, "Who steps out?");
        swap_rows(1, party_n - 1, 0);
        s = cursor_list(1, 3, 2, party_n - 1, &c1);
        if (s == 0xFF) return;
        s++;
    } else s = party_n;
    open_full(); win_text(1, 1, "Who steps in?");
    swap_rows(0, nr, res);
    r = cursor_list(1, 3, 2, nr, &c2);
    if (r == 0xFF) return;
    memcpy(&t, &party[s], sizeof(Hero));
    memcpy(&party[s], &party[res[r]], sizeof(Hero));
    memcpy(&party[res[r]], &t, sizeof(Hero));
    if (s == party_n) party_n++;
    HIDE_WIN;
    say("The party is set.");
}

uint8_t fly_menu(void) BANKED {                        // the Skylark: fly to any region (0 = stay)
    static uint8_t c;
    static const uint8_t DEST[5] = { 1, 17, 28, 31, 41 };
    uint8_t s;
    win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' '); win_fill(3, ' '); win_fill(4, ' '); win_fill(5, ' ');
    win_text(3, 1, "Vale of Aldren"); win_text(3, 2, "Saltmarch Coast"); win_text(3, 3, "Sunsea Isles"); win_text(3, 4, "Frostlands"); win_text(3, 5, "Skyreach");
    move_win(7, 96); SHOW_WIN;
    s = cursor_list(1, 1, 1, 5, &c);
    HIDE_WIN;
    return s == 0xFF ? 0 : DEST[s];
}

static uint8_t inn_choice(uint8_t has_party) {          // 0 rest, 1 party, 2 leave
    static uint8_t c;
    uint8_t n = has_party ? 3 : 2, s;
    win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' '); win_fill(3, ' '); win_fill(4, ' ');
    win_text(3, 1, "Rest (10 GP)");
    if (has_party) { win_text(3, 2, "Party"); win_text(3, 3, "Leave"); } else win_text(3, 2, "Leave");
    move_win(7, 104); SHOW_WIN;
    s = cursor_list(1, 1, 1, n, &c);
    HIDE_WIN;
    if (s == 0xFF) return 2;
    if (!has_party && s == 1) return 2;
    return s;
}

void inn(void) BANKED {
    uint8_t k, res[NPARTY], c;
    // the hero who was called away is waiting here once Corvin has been freed
    if (STORY_GET(ST_DEPART) && STORY_GET(ST_CORVIN) && !STORY_GET(ST_RETURNED)) {
        c = STORY_GET(ST_GONE_ELEXA) ? CLS_WIZARD : CLS_RANGER;
        dialog_id(c == CLS_WIZARD ? 51 : 50);
        STORY_SET(ST_RETURNED);
        for (k = 0; k < NPARTY; k++) if (party[k].cls == c) {
            hero_catchup(k, party[0].lvl);
            strcpy(dbuf, party[k].name); strcat(dbuf, " is waiting\nin the common room.\fChoose Party here\nto swap them in.");
            dialog_box(dbuf);
        }
    }
    if (STORY_GET(79) && STORY_GET(ST_BRAMBLE) && !STORY_GET(83)) {       // the hero who left at the Frozen Grove is waiting here
        c = story[10] & 7;
        STORY_SET(83);
        for (k = 0; k < NPARTY; k++) if (party[k].cls == c) {
            hero_catchup(k, party[0].lvl);
            strcpy(dbuf, party[k].name); strcat(dbuf, ": You found him!\nI tracked the Choir's\ftrail through the passes.\nThey are gathering.\f"); strcat(dbuf, "Choose Party here\nto swap me back in.");
            dialog_box(dbuf);
        }
    }
    if (STORY_GET(ST_VESPER) && !STORY_GET(39)) {      // Vesper lost her fight, was cast out by the Choir, and finds you at the inn
        STORY_SET(39); dialog_id(78); recruit(CLS_NECRO);
    }
    while (1) {
        c = inn_choice(reserve_list(res) != 0);
        if (c == 2) { say("Come back any time!"); return; }
        if (c == 1) { party_swap(); continue; }
        break;
    }
    if (gp < 10) { say("You're short of\ncoin, dear..."); return; }
    gp -= 10;
    fade(0);
    for (k = 0; k < NPARTY; k++) { party[k].ko = 0; party[k].hp = party[k].hpmax; party[k].mp = party[k].mpmax; }
    for (k = 0; k < 60; k++) vsync();
    fade(1);
    say("Good morning! All\nrested and ready!");
}
