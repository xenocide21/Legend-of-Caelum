// Legend of Caelum - actor AI (banked): wandering, chasing and bumping into the hero.
#include <gb/gb.h>
#include <stdint.h>
#include <string.h>
#include "gen/assets.h"
#include "gen/battle_data.h"
#include "game.h"
#ifdef TEST_RESULT      // playtest bot: record the FIRST battle only (result, frames, party HP, first enemy id, enemy count)
#define TR_BEGIN(e, n) if (*(volatile uint8_t *)0xDB50 == 0) { *(volatile uint16_t *)0xDB52 = sys_time; *(volatile uint8_t *)0xDB5B = (e); *(volatile uint8_t *)0xDB5C = (n); }
#define TR_END(r) if (*(volatile uint8_t *)0xDB50 == 0) { uint8_t q, kos = 0; uint16_t hs = 0, hm = 0; for (q = 0; q < party_n; q++) { hs += party[q].hp; hm += party[q].hpmax; kos += party[q].ko; } *(volatile uint16_t *)0xDB56 = hs; *(volatile uint16_t *)0xDB58 = hm; *(volatile uint8_t *)0xDB5A = kos; *(volatile uint16_t *)0xDB54 = sys_time; *(volatile uint8_t *)0xDB50 = (r) + 1; }
#else
#define TR_BEGIN(e, n)
#define TR_END(r)
#endif

#define DIR_NE 0
#define DIR_SE 1
#define DIR_SW 2
#define DIR_NW 3
static const int8_t DU[4] = { 0, 1, 0, -1 };
static const int8_t DV[4] = { 1, 0, -1, 0 };
static const int8_t PDX[4] = { 2, 2, -2, -2 };
static const int8_t PDY[4] = { -1, 1, 1, -1 };
#define CALM (immune || mounted)
static uint8_t absd(int16_t a) { return a < 0 ? -a : a; }

// ---------------------------------------------------------------- actor AI
// returns 0 blocked, 1 moving, 2 bumped the hero
uint8_t actor_try(uint8_t i, uint8_t d) BANKED {
    Actor *a = &A[i];
    uint8_t s = TY[a->type].size, x, y;
    int16_t nu = (int16_t)a->u + DU[d], nv = (int16_t)a->v + DV[d];
    a->dir = d;
    for (x = 0; x < s; x++)
        for (y = 0; y < s; y++) {
            int16_t u = nu + x, v = nv + y;
            if (u < 0 || v < 0 || u >= M.n || v >= M.n) return 0;
            if (u == hu && v == hv) return 2;
            if (map_cell(u, v)) return 0;
            if (actor_at(u, v, i) != 0xFF) return 0;
        }
    a->u = nu; a->v = nv; a->moving = 1; a->frame = 0;
    return 1;
}

void actor_move(Actor *a) BANKED {
    const ActorType *t = &TY[a->type];
    uint8_t steps;
    if (t->speed) { a->px += PDX[a->dir]; a->py += PDY[a->dir]; steps = 8; }
    else { a->px += PDX[a->dir] >> 1; if (a->frame & 1) a->py += PDY[a->dir]; steps = 16; }
    if (++a->frame >= steps) { a->moving = 0; actor_snap(a); }
}

static uint8_t toward(int16_t du, int16_t dv, uint8_t alt) {
    uint8_t first_u = absd(du) >= absd(dv);
    if (alt) first_u = !first_u;
    if (first_u) return du > 0 ? DIR_SE : DIR_NW;
    return dv > 0 ? DIR_NE : DIR_SW;
}

static void dbox(const char *s) { strcpy(dtxt, s); dialog_box(dtxt); }   // literals live in this bank; the UI bank cannot read them

// every superboss has its own theme (songs 25..28 follow enemy ids 25..28: Green Knight, Kraken, Ancient Wyrm, Black Moon)
static uint8_t boss_song(uint8_t e) { return e >= 25 && e <= 28 ? e : SONG_BOSS; }

void actor_ai(uint8_t i) BANKED {
    Actor *a = &A[i];
    const ActorType *t = &TY[a->type];
    uint8_t r;
    if (!(a->flags & AF_ACTIVE)) return;
    if (a->moving) { actor_move(a); return; }
    if (t->kind >= K_CHEST) return;
    if (a->stun) { a->stun--; return; }
    uint8_t home = absd((int16_t)a->u - a->home_u);
    { uint8_t hv2 = absd((int16_t)a->v - a->home_v); if (hv2 > home) home = hv2; }
    if (t->kind == K_MOB && t->aggro && !CALM && hero_dist(a) <= 3 && home <= a->radius + 4) {
        if (a->timer > 12) a->timer = 12;
        if (a->timer) { a->timer--; return; }
        int16_t du = (int16_t)hu - a->u, dv = (int16_t)hv - a->v;
        if (t->size == 2) { if (du > 0) du--; if (dv > 0) dv--; }
        r = actor_try(i, toward(du, dv, 0));
        if (r == 0 && du && dv) r = actor_try(i, toward(du, dv, 1));
        if (r == 2) { battle(i, (hdir == a->dir) ? BATTLE_BACK : BATTLE_NORMAL); return; }
        a->timer = t->speed ? 2 : 10;
        return;
    }
    if (a->timer) { a->timer--; return; }
    a->timer = 50 + (rnd() & 63);
    if (a->radius == 0) {
        if (t->kind == K_NPC && rnd() < 40) a->dir = rnd() & 3;
        return;
    }
    if (rnd() < 70) return;           // idle a while
    uint8_t d = rnd() & 3;
    if (home >= a->radius) d = toward((int16_t)a->home_u - a->u, (int16_t)a->home_v - a->v, 0);
    r = actor_try(i, d);
    if (r == 2) {
        if (t->kind == K_MOB && !CALM) battle(i, (hdir == a->dir) ? BATTLE_BACK : BATTLE_NORMAL);
        else a->timer = 20;
    }
}


// ---------------------------------------------------------------- battle trigger (moved out of bank 0)
void battle(uint8_t ai, uint8_t mode) BANKED {
    uint8_t g[4], eids[4], ng = 1, i, k, r, boss = (TY[A[ai].type].kind == K_MOB && TY[A[ai].type].enemy >= E_WIGHT && (TY[A[ai].type].enemy == 18 || TY[A[ai].type].enemy == 21 || TY[A[ai].type].enemy == 27 || ((0xE1C0 >> TY[A[ai].type].enemy) & 1)));
    g[0] = ai;
    if (boss) { mode = BATTLE_NORMAL; banner_timer = 0; dialog_id(cur_map == 57 ? 126 : cur_map >= 48 && cur_map <= 55 ? 101 : TY[A[ai].type].enemy == E_HYDRA ? 46 : TY[A[ai].type].enemy == 15 ? 76 : TY[A[ai].type].enemy == 18 ? 84 : TY[A[ai].type].enemy == 21 ? 99 : cur_map == 30 ? 67 : cur_map >= 23 ? 60 : cur_map >= 12 ? 33 : 18); }     // bosses fight alone, no tricks
    if (TY[A[ai].type].enemy == E_HYDRA) { g[1] = g[2] = ai; ng = 3; }                                             // three heads, each its own target
    else if (!boss) for (i = 0; i < na && ng < 4; i++) {
        Actor *a = &A[i];
        if (i == ai || !(a->flags & AF_ACTIVE) || TY[a->type].kind != K_MOB) continue;
        if (absd((int16_t)a->u - A[ai].u) <= 2 && absd((int16_t)a->v - A[ai].v) <= 2) g[ng++] = i;
    }
    battle_boss = boss;
    for (k = 0; k < ng; k++) eids[k] = TY[A[g[k]].type].enemy;
    banner_timer = 0; HIDE_WIN;
    if (mounted && !sailing) set_mount(0);
    music_play(boss ? boss_song(eids[0]) : SONG_BATTLE);
    battle_intro(cam_cx, cam_cy);
    apply_pal(0);
    SHOW_SPRITES;
    TR_BEGIN(eids[0], ng)
    r = battle_run(mode, ng, eids);
    TR_END(r)
    apply_pal(0);
    HIDE_WIN;
    if (r == RESULT_LOST) { game_over(); return; }
    for (k = 0; k < ng; k++) {
        if (!(battle_joined & (1 << k))) continue;
        if (r == RESULT_WIN) A[g[k]].flags &= ~AF_ACTIVE;
        else { A[g[k]].stun = 180; A[g[k]].timer = 0; }
    }
    if (r == RESULT_RAN) immune = 150;
    reload_map_gfx();
    plate_loaded = 0xFF;
    music_for_map(cur_map);
    finish_screen();
    if (boss && r == RESULT_WIN) {
        if (cur_map == 57) { STORY_SET(119); dialog_id(127); }
        else if (cur_map >= 48 && cur_map <= 55) { STORY_SET(94 + cur_map - 48); dialog_id(102); }
        else if (cur_map >= 43) { STORY_SET(ST_MALACHOR); dialog_id(100); }
        else if (cur_map >= 34) { if (TY[A[ai].type].enemy == 15) { STORY_SET(ST_VESPER); dialog_id(77); } else { STORY_SET(ST_FROST); STORY_SET(ST_AIRSHIP); dialog_id(85); } }
        else if (cur_map == 30) { STORY_SET(ST_VAULT); dialog_id(68); dialog_id(69); }
        else if (cur_map >= 23) { STORY_SET(ST_ANKHAR); dialog_id(61); }
        else if (cur_map >= 19) { STORY_SET(ST_HYDRA); dialog_id(47); depart_hero(); }
        else if (cur_map >= 12) { STORY_SET(ST_GOLEM); dialog_id(34); }
        else { STORY_SET(ST_WIGHT); dialog_id(19); }
    }
}


// ---------------------------------------------------------------- actors of a freshly loaded map (moved out of bank 0)
void spawn_actors(void) BANKED {
    uint8_t i;
    Spawn sp;
    const Spawn *s = &sp;
    na = M.nspawn;
    for (i = 0; i < na; i++) {
        bank_read(META_BANK, (uint8_t *)&sp, (const uint8_t *)&M.spawns[i], sizeof(Spawn));
        Actor *a = &A[i];
        memset(a, 0, sizeof(Actor));
        a->type = s->type; a->u = a->home_u = s->u; a->v = a->home_v = s->v;
        a->dir = s->dir; a->data = s->data; a->radius = s->radius;
        a->flags = AF_ACTIVE;
#ifdef TEST_NOMOBS
        if (TY[a->type].kind == K_MOB && (TY[a->type].enemy < E_WIGHT || TY[a->type].enemy == 11 || TY[a->type].enemy == 12)) a->flags = 0;
#endif
        a->timer = rnd() & 63;
        if (TY[a->type].kind == K_NPC && s->data == 254) {        // the moored ship: only where we left it
            if (ship_map == cur_map && !sailing) { a->u = a->home_u = ship_u; a->v = a->home_v = ship_v; } else a->flags = 0;
        }
        if (cur_map == 57) { if (TY[a->type].enemy == 27 && STORY_GET(119)) a->flags = 0; }
        else if (cur_map >= 48 && cur_map <= 55) { if (TY[a->type].kind == K_MOB && TY[a->type].enemy >= E_WIGHT && STORY_GET(94 + cur_map - 48)) a->flags = 0; }
        else if ((TY[a->type].enemy == E_WIGHT && STORY_GET(ST_WIGHT)) || (TY[a->type].enemy == E_GOLEM && STORY_GET(ST_GOLEM)) || (TY[a->type].enemy == E_HYDRA && STORY_GET(ST_HYDRA)) || (TY[a->type].enemy == E_ANKHAR && STORY_GET(ST_ANKHAR)) || (TY[a->type].enemy == E_GMASTER && STORY_GET(ST_VAULT)) || (TY[a->type].enemy == 15 && STORY_GET(ST_VESPER)) || (TY[a->type].enemy == 18 && STORY_GET(ST_FROST)) || (TY[a->type].enemy == 21 && STORY_GET(ST_MALACHOR))) a->flags = 0;
        if (TY[a->type].kind == K_DOOR && (chest_flags[s->data >> 3] & (1 << (s->data & 7)))) a->flags = 0;
        if (TY[a->type].kind == K_NPC && TY[a->type].enemy != 255 && STORY_GET(TY[a->type].enemy)) a->flags = 0;
        if (TY[a->type].kind == K_CHEST && (chest_flags[s->data >> 3] & (1 << (s->data & 7)))) a->flags |= AF_OPEN;
        actor_snap(a);
    }
}

// ---------------------------------------------------------------- the Gull's Wager (sailing)
void ship_land(void) BANKED {                 // step ashore: the ship stays moored on the water tile we are leaving
    uint8_t i;
    ship_map = cur_map; ship_u = hu; ship_v = hv;
    set_mount(0);
    for (i = 0; i < na; i++)
        if (TY[A[i].type].kind == K_NPC && A[i].data == 254) {
            A[i].u = A[i].home_u = hu; A[i].v = A[i].home_v = hv; A[i].flags = AF_ACTIVE; actor_snap(&A[i]);
        }
    draw_all(); update_prio();
}

void ship_board(uint8_t ai) BANKED {          // press A on the moored ship
    uint8_t u = A[ai].u, v = A[ai].v;
    fade(0);
    set_mount(2);                             // sailing first, so the reloaded map doesn't draw the moored ship
    load_map(cur_map, u, v, hdir);
}

void ship_start(uint8_t map, uint8_t u, uint8_t v, uint8_t dir) BANKED {     // the captain hands over the ship
    STORY_SET(ST_SHIP);
    dialog_id(52);
    fade(0);
    set_mount(2);
    load_map(map, u, v, dir);
}

static uint8_t sea_steps, sea_next = 14;
static uint16_t scene_gp;
// one scripted or random fight against `n` foes of one kind (boss: no running away)
static uint8_t fight(uint8_t enemy, uint8_t n, uint8_t boss) {
    uint8_t eids[3], k, r;
    for (k = 0; k < n; k++) eids[k] = enemy;
    battle_boss = boss; banner_timer = 0; HIDE_WIN;
    load_hero_gfx(0);                          // the battle draws Caelum from the ordinary hero tiles
    music_play(boss ? boss_song(enemy) : SONG_BATTLE);
    battle_intro(cam_cx, cam_cy);
    apply_pal(0);
    SHOW_SPRITES;
    TR_BEGIN(eids[0], n)
    r = battle_run(BATTLE_NORMAL, n, eids);
    TR_END(r)
    apply_pal(0);
    HIDE_WIN;
    if (r == RESULT_LOST) { game_over(); return 0; }
    reload_map_gfx();
    plate_loaded = 0xFF;
    if (sailing) load_hero_gfx(2);
    music_for_map(cur_map);
    finish_screen();
    return 1;
}
static void sea_fight(void) { if (STORY_GET(ST_FROST) && (rnd() & 15) == 0) { dialog_id(128); fight(26, 1, 1); dialog_id(129); return; } fight(E_SEA, 1 + ((rnd() & 3) == 0) + ((rnd() & 7) == 0), 0); }

// scene helpers: Corvin picks the party's pocket, is fought and caught, and the guards return the purse
void scene_take_gp(void) BANKED { scene_gp = gp / 4; if (scene_gp < 5 && gp >= 5) scene_gp = 5; gp -= scene_gp; sfx_play(SFX_HURT); }
void scene_give_gp(void) BANKED { gp += scene_gp + 25; scene_gp = 0; sfx_play(SFX_CHEST); }
void scene_fight(uint8_t enemy) BANKED { fight(enemy, 1, 1); }
// ---------------------------------------------------------------- mini-games (v1.0a)
static void fishing(void) {                                 // hold A when the float is in the middle
    uint8_t caught = 0, tries, pos, dir, t, i;
    char b[18];
    for (tries = 0; tries < 5 && caught < 3; tries++) {
        pos = 0; dir = 1; t = 0;
        win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' '); win_fill(3, ' ');
        win_text(2, 1, "Fish:"); win_text(8, 1, "0"); b[0] = '0' + caught; b[1] = 0; win_text(8, 1, b);
        move_win(7, 104); SHOW_WIN;
        while (1) {
            vsync(); read_keys();
            if (++t >= 3) { t = 0; pos += dir; if (pos == 15 || pos == 0) dir = -dir; }
            for (i = 0; i < 16; i++) b[i] = (i == pos) ? '*' : (i >= 6 && i <= 9) ? '=' : '.';
            b[16] = 0; win_text(2, 2, b);
            if (pressed & J_A) break;
        }
        if (pos >= 6 && pos <= 9) { caught++; sfx_play(SFX_CHEST); } else sfx_play(SFX_HURT);
        for (i = 0; i < 20; i++) vsync();
    }
    HIDE_WIN;
    if (caught >= 3) {
        if (!STORY_GET(122)) { STORY_SET(122); inv[56]++; dbox("Three bites! The old\nangler gives you his\fLucky Charm!"); }
        else dbox("A fine catch! He\nsmiles, but the charm\nis already yours.");
    } else dbox("They got away...\nTry again any time!");
}

static void arena(void) {                                   // ten tiers of fights
    static const uint8_t AE[10] = { 2, 1, 4, 5, 3, 11, 16, 19, 20, 6 };
    static const uint8_t AN[10] = { 1, 2, 2, 3, 1, 2, 3, 3, 3, 1 };
    uint8_t t = story[15] & 15, t2;
    char b[40];
    if (t >= 10) { dbox("You are the arena\nchampion of Solmara!"); return; }
    if (t == 0) dialog_id(143);
    strcpy(b, "Tier "); b[5] = '0' + (t + 1) / 10 ? '1' : '0'; b[5] = (t + 1) == 10 ? '1' : ' '; b[6] = (t + 1) == 10 ? '0' : '1' + t; b[7] = 0;
    strcat(b, "\nTo the sand!");
    dialog_box(b);
    fight_ms = 65 + t;
    t2 = fight(AE[t], AN[t], 0);
    fight_ms = 0xFF;
    if (!t2) return;
    story[15] = (story[15] & 0xF0) | (t + 1);
    gp += 150 + t * 100;
    if (t == 4) { inv[55]++; dbox("Tier 5 cleared!\nThe Aegis is yours!"); }
    else if (t == 9) { inv[54]++; dbox("The crowd roars!\nTitan's Cleaver is\fyours, champion!"); }
    else dbox("Victory! Prize money\nand the crowd's cheers.");
}

static void runestones(void) {                              // guess the moon's rune: three wins earn the Moonweave robe
    uint8_t g = 0, r, w = (story[15] >> 4) & 3;
    char b[20];
    if (w >= 3) { dbox("Gambler: The robe is\nyours. I won't take\fanother coin from you."); return; }
    if (gp < 20) { dbox("Gambler: 20 GP a\nhand, friend."); return; }
    dialog_id(144);
    gp -= 20;
    win_fill(0, '='); win_fill(1, ' '); win_fill(2, ' ');
    win_text(1, 1, "Pick a rune (A)");
    move_win(7, 112); SHOW_WIN;
    while (1) {
        vsync(); read_keys();
        if (pressed & J_RIGHT) g = (g + 1) & 3;
        if (pressed & J_LEFT) g = (g + 3) & 3;
        b[0] = ' '; b[1] = g == 0 ? '[' : ' '; b[2] = 'S'; b[3] = g == 0 ? ']' : ' '; b[4] = g == 1 ? '[' : ' '; b[5] = 'M'; b[6] = g == 1 ? ']' : ' ';
        b[7] = g == 2 ? '[' : ' '; b[8] = 'W'; b[9] = g == 2 ? ']' : ' '; b[10] = g == 3 ? '[' : ' '; b[11] = 'N'; b[12] = g == 3 ? ']' : ' '; b[13] = 0;
        win_text(2, 2, b);
        if (pressed & J_A) break;
    }
    HIDE_WIN;
    r = rnd() & 3;
    if (r == g) {
        story[15] = (story[15] & 0xCF) | ((w + 1) << 4);
        if (w + 1 >= 3) { inv[57]++; dbox("The moon's rune!\nThat's three: the\fMoonweave Robe!"); }
        else dbox("The moon's rune!\nA win. Play again?");
    } else dbox("Wrong rune. The\nmoon favours another.");
}

void minigame(uint8_t k) BANKED {
    if (k == 0) dialog_id(138);                              // race master (the course itself is in the ranch)
    else if (k == 1) { dialog_id(142); fishing(); }
    else if (k == 2) arena();
    else runestones();
}

void sea_tick(void) BANKED {
    if (++sea_steps < sea_next) return;
    sea_steps = 0; sea_next = 12 + (rnd() & 15);
    sea_fight();
}

// ---------------------------------------------------------------- events and interaction (moved out of bank 0)
static uint8_t party_has(uint8_t cls) {
    uint8_t i;
    for (i = 0; i < party_n; i++) if (party[i].cls == cls) return 1;
    return 0;
}

void run_event(uint8_t eid) BANKED {
    const Event *e = &events_ram[eid - 1];
    if (e->type == 1) {
        sfx_play(SFX_STAIRS);
        fade(0);
        load_map(e->map, e->u, e->v, e->dir);
    } else if (e->type == 2) {
        show_banner(e->text);
    } else if (e->type == 5) {                // minecart station: the track switch (a story flag) picks the destination
        uint8_t du = e->u, dv = e->v;
        if (STORY_GET(e->map)) { du = e->text[0] - 1; dv = e->text[1] - 1; }
        sfx_play(SFX_STAIRS);
        fade(0);
        load_map(cur_map, du, dv, e->dir);
    } else if (e->type == 10) {               // wind current: shoves the hero one more tile the way it blows
        try_move(e->dir);
    } else if (e->type == 11) {               // sky gate: only the Skylark may pass
        if (flying) { sfx_play(SFX_STAIRS); fade(0); load_map(e->map, e->u, e->v, e->dir); }
        else show_banner(e->text);
    } else if (e->type == 12) {               // steed race: start tile
        if (mounted) { race_t = 700; show_banner("GO!"); } else show_banner("RIDE COMET FIRST");
    } else if (e->type == 13) {               // steed race: finish line
        if (race_t) { race_t = 0; if (!STORY_GET(121)) { STORY_SET(121); inv[53]++; sfx_play(SFX_CHEST); dialog_id(140); } else show_banner("WELL RIDDEN"); }
        else show_banner("TOO SLOW");
    } else if (e->type == 8) {                // water lever: bit set = drained; flips every cube in the group
        uint8_t i, b = 1 << (e->map & 7), on;
        chest_flags[e->map >> 3] ^= b;
        on = chest_flags[e->map >> 3] & b;
        for (i = 0; i < na; i++)
            if (TY[A[i].type].kind == K_DOOR && A[i].data == e->map) A[i].flags = on ? 0 : AF_ACTIVE;
        sfx_play(SFX_DOOR); draw_all(); update_prio();
        show_banner(e->text + (on ? 13 : 0));
    } else if (e->type == 7) {                // conditional warp: needs a story flag (text[0] - 1), else shows the banner text[1..]
        if (STORY_GET(e->text[0] - 1)) { sfx_play(SFX_STAIRS); fade(0); load_map(e->map, e->u, e->v, e->dir); }
        else show_banner(e->text + 1);
    } else if (e->type == 6) {                // track switch lever: flips its flag and says where the rails lead now
        story[e->map >> 3] ^= 1 << (e->map & 7);
        sfx_play(SFX_DOOR);
        show_banner(e->text + (STORY_GET(e->map) ? 13 : 0));
    } else if (e->type == 9) {                // the jetty: the Gull's Wager is ours once the Fen Hydra is dead
        if (STORY_GET(e->text[0] - 1)) ship_start(e->map, e->u, e->v, e->dir);
        else show_banner(e->text + 1);
    } else if (e->type == 4) {
        if (STORY_GET(e->map)) return;
        if (e->v && !party_has(e->v - 1)) return;           // quest scenes for one hero only play while that hero is in the active party
        if (e->u == 0xF0 ? (story[13] & 0x1F) != 0x1F : (e->u && !STORY_GET(e->u - 1))) { show_banner(e->u == 0xF0 ? "THE LAKE IS SILENT" : "THE DOOR IS BARRED"); return; }
        banner_timer = 0; scene_run(e->text); hud_actor = 0xFE;
    } else if (e->type == 3) {
        banner_timer = 0;
        dbox("A save crystal hums\nsoftly.");
        save_menu();
        hud_actor = 0xFE;
    }
}

// ---------------------------------------------------------------- hero
// gate cubes: a small key opens the plain ones, the Boss Key the big gate
void open_gate(uint8_t ai) BANKED {
    Actor *a = &A[ai];
    uint8_t cls = a->data >= 96 ? 3 : a->data >= 88 ? 2 : ((a->data >> 3) == 9 ? 1 : 0);        // 0 small-key door, 1 boss door, 2 cracked wall, 3 deep water
    uint8_t boss = (cls == 1), need = cur_map >= 34 ? ST_FIRE : ST_PICK;
    if (cls == 3) { dialog_id(45); return; }
    if (cls == 2 ? STORY_GET(need) : boss ? STORY_GET(ST_BKEY) : dkeys) {
        if (cls == 0) dkeys--;
        chest_flags[a->data >> 3] |= 1 << (a->data & 7);
        a->flags = 0;
        draw_all(); update_prio();
        sfx_play(cls == 2 ? SFX_BREAK : SFX_DOOR);
        dialog_id(cls == 2 ? (cur_map >= 34 ? 83 : 32) : 17);
    } else dialog_id(cls == 2 ? (cur_map >= 34 ? 82 : 31) : boss ? 16 : 15);
}

void interact(void) BANKED {
    int16_t tu = (int16_t)hu + DU[hdir], tv = (int16_t)hv + DV[hdir];
    uint8_t ai = actor_at(tu, tv, 0xFF);
    if (ai == 0xFF) {        // talk across a counter
        ai = actor_at(tu + DU[hdir], tv + DV[hdir], 0xFF);
        if (ai == 0xFF || TY[A[ai].type].kind != K_NPC || !(logic_at(tu, tv) & 1)) return;
    }
    Actor *a = &A[ai];
    const ActorType *t = &TY[a->type];
    if (t->kind == K_NPC) {
        if (a->moving) return;
        a->dir = (hdir + 2) & 3; a->timer = 120;
        draw_all();
        if (a->data >= 100) {
            banner_timer = 0;
            if (a->data < 110) shop(a->data - 100);
            else if (a->data == 110) inn();
            else if (a->data == 112) {              // Hob: Comet is a gift once the Barrow is cleared
                dialog_id(STORY_GET(ST_STEED) ? 26 : STORY_GET(ST_WIGHT) ? 25 : 24);
                if (STORY_GET(ST_WIGHT)) {
                    uint8_t q;
                    STORY_SET(ST_STEED);
                    for (q = 0; q < na; q++) if (TY[A[q].type].kind == K_NPC && TY[A[q].type].enemy == 6) A[q].flags = 0;
                }
            }
            else if (a->data >= 150) minigame(a->data - 150);
            else if (a->data >= 130 && a->data < 149) dialog_id(a->data);
            else if (a->data == 254) ship_board(ai);          // the moored Gull's Wager
            else {                    // Brother Ivo: rest and be healed
                dialog_id(3);
                heal_party();
                vsync(); apply_white(); vsync(); vsync(); vsync(); apply_pal(8);
            }
            hud_actor = 0xFE;
        } else dialog_id(a->data);
    } else if (t->kind == K_DOOR) {
        open_gate(ai);
    } else if (t->kind == K_CRYSTAL) {
        banner_timer = 0;
        if (IN_DUNGEON) { heal_party(); dbox("The crystal's light\nmends your wounds."); }
        else dbox("A save crystal hums\nsoftly.");
        save_menu();
        hud_actor = 0xFE;
    } else if (t->kind == K_CHEST) {
        if (a->flags & AF_OPEN) { dialog_id(DLG_EMPTY_CHEST); return; }
        a->flags |= AF_OPEN;
        chest_flags[a->data >> 3] |= 1 << (a->data & 7);
        {
            Chest ch; uint8_t it;
            ch = chests[a->data];
            gp += ch.gp; it = ch.item;
            if (it >= 0xF0) { if (it == 0xF0) dkeys++; else if (it == 0xF4) STORY_SET(ST_PICK); else if (it == 0xF5) STORY_SET(ST_HOOK); else if (it == 0xF6) STORY_SET(ST_FIRE); else if (it == 0xF7) STORY_SET(ST_WINGS); else if (it >= 0xF8) STORY_SET(104 + it - 0xF8); else STORY_SET(DB + it - 0xF0); }   // small key / map / compass / boss key
            else if (it != 0xFF) { inv[it] += ch.count; if (it == 42) STORY_SET(ST_MIRROR); }
        }
        draw_all();
        sfx_play(SFX_CHEST);
        dialog_id(DLG_CHEST0 + a->data);
    } else {
        battle(ai, (a->dir == hdir) ? BATTLE_PRE : BATTLE_NORMAL);
    }
}



// ---------------------------------------------------------------- levelling (moved out of the full battle bank)
static const uint8_t CLS_ABN[8] = { 3, 3, 4, 4, 3, 3, 4, 3 };
uint8_t lvl_of(uint8_t c, uint8_t k) BANKED { uint8_t v; bank_read(BATTLE_DATA_BANK, &v, bt_learn + c * 4 + k, 1); return v; }
uint32_t xp_at(uint8_t l) BANKED { uint32_t v; bank_read(BATTLE_DATA_BANK, (uint8_t *)&v, (const uint8_t *)&bt_xp[l], 4); return v; }
void level_up(Hero *h) BANKED {
    uint8_t g[8]; bank_read(BATTLE_DATA_BANK, g, bt_grow + h->cls * 8, 8);
    uint8_t v;
    h->lvl++;
    v = g[0] + rnd() % (g[1] - g[0] + 1);
    h->hpmax += v; if (h->hpmax > 999) h->hpmax = 999;
    h->hp += v; if (h->hp > h->hpmax) h->hp = h->hpmax;
    v = g[2] + rnd() % (g[3] - g[2] + 1);
    h->mpmax += v; if (h->mpmax > 999) h->mpmax = 999;
    h->mp += v; if (h->mp > h->mpmax) h->mp = h->mpmax;
#define GROWSTAT(s, pct) { uint8_t inc = 1 + ((rnd() % 100) < (pct)); s = (s + inc > 255) ? 255 : s + inc; }
    GROWSTAT(h->str, g[4]); GROWSTAT(h->def, g[5]); GROWSTAT(h->mag, g[6]); GROWSTAT(h->spd, g[7]);
}

// recruits join at the leader's level, with HP/MP full and the abilities they'd know by then
void hero_catchup(uint8_t i, uint8_t lvl) BANKED {
    Hero *h = &party[i];
    uint8_t k;
    while (h->lvl < lvl) level_up(h);
    h->hp = h->hpmax; h->mp = h->mpmax; h->ko = 0;
    h->xp = xp_at(h->lvl);
    for (k = 0; k < CLS_ABN[h->cls]; k++)
        { uint8_t L = lvl_of(h->cls, k); if (L && L <= h->lvl) h->learned |= 1 << k; }
}

