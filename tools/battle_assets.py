"""Battle-screen data for v0.3: backdrop, enemy art (BG), party battle sprites, digits, cursor, XP table.
Everything here is written to src/gen/battle_data.c, compiled into the same ROM bank as battle.c.
"""
import os, math
import numpy as np
from PIL import Image
import actors as AC
from build_assets import tile2bpp, c15, vhash, TileSet, PREV

GROUND = (72, 136, 64)
SKY = [(136, 192, 248), (184, 224, 248), (248, 248, 248), (104, 144, 200)]
TREEL = [(136, 192, 248), (24, 64, 40), (40, 104, 56), GROUND]
GRND = [GROUND, (48, 104, 48), (112, 176, 80), (40, 88, 40)]
UI = [(0, 0, 0), (24, 32, 88), (255, 255, 255), (248, 200, 48)]

def backdrop(theme=0):
    W, H = 160, 88
    img = np.zeros((H, W, 3), np.uint8)
    if theme:
        import battle_themes as BTH
        img, pals_t = BTH.PAINTERS[theme]()
        return quantise(img, pals_t, theme)
    yy, xx = np.mgrid[0:H, 0:W]
    img[:] = GROUND
    # sky with a soft band, distant hills
    img[yy < 24] = SKY[0]
    img[(yy < 10) & (((xx + yy) % 2) == 0)] = SKY[1]
    img[yy < 5] = SKY[1]
    for x in range(W):
        h = 15 + 3 * math.sin(x / 13.0) + 2 * math.sin(x / 5.1 + 2)
        img[int(h):24, x] = SKY[3]
    # clouds
    for cx, cy, r in ((30, 6, 6), (40, 7, 5), (110, 4, 5), (118, 6, 6), (126, 5, 4)):
        m = ((xx - cx) / (r * 1.6)) ** 2 + ((yy - cy) / r) ** 2 < 1
        img[m] = SKY[2]
    # treeline (rounded crowns)
    for x in range(-6, W + 6, 7):
        r = 6 + int(vhash(np.array([x]), np.array([3]))[0] * 3)
        cy = 22 - int(vhash(np.array([x]), np.array([5]))[0] * 4)
        m = ((xx - x) ** 2 + (yy - cy) ** 2 < r * r) | ((yy >= cy) & (yy < 26) & (abs(xx - x) < r))
        img[m] = TREEL[2]
        img[m & (((xx - x) + (yy - cy)) > r * .3) & (((xx + yy) % 2) == 0)] = TREEL[1]
    img[(yy >= 24) & (yy < 26)] = TREEL[1]
    # ground tufts
    for k in range(70):
        x = int(vhash(np.array([k]), np.array([7]))[0] * W); y = 30 + int(vhash(np.array([k]), np.array([8]))[0] * 56)
        img[y, x] = GRND[1]; img[y, min(W - 1, x + 2)] = GRND[1]; img[y - 1, x + 1] = GRND[2]
    return quantise(img, [SKY, TREEL, GRND], 0)

LIMIT = 96          # backdrop tiles per theme: the enemy art follows them in VRAM

def quantise(img, pals, theme):
    P = np.array(pals, float)
    cells = []
    for cy in range(11):
        for cx in range(20):
            blk = img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].reshape(-1, 3).astype(float)
            d = ((blk[:, None, None, :] - P[None]) ** 2).sum(-1)
            e, p = min((d[:, p, :].min(1).sum(), p) for p in range(3))
            cells.append([p, d[:, p, :].argmin(1).reshape(8, 8).astype(np.uint8)])
    # merge near-identical tiles (same palette) until the backdrop fits the tile budget
    def uniq():
        u = {}
        for c in cells: u.setdefault((c[0], c[1].tobytes()), []).append(c)
        return u
    while True:
        u = uniq()
        ts_ = TileSet(256)
        for c in cells: ts_.add(c[1])
        if len(ts_.tiles) <= LIMIT: break
        keys = list(u.keys()); best = None
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                if keys[i][0] != keys[j][0]: continue
                a_ = np.frombuffer(keys[i][1], np.uint8); b_ = np.frombuffer(keys[j][1], np.uint8)
                dist = int((a_ != b_).sum()) - 2 * min(len(u[keys[i]]), len(u[keys[j]]))     # cheap, common ones are kept
                if best is None or dist < best[0]: best = (dist, i, j)
        _, i, j = best
        keep, drop = (keys[i], keys[j]) if len(u[keys[i]]) >= len(u[keys[j]]) else (keys[j], keys[i])
        for c in u[drop]: c[1] = u[keep][0][1].copy()
    ts = TileSet(256); tmap = []; amap = []
    out = np.zeros_like(img)
    for k, (p, idx) in enumerate(cells):
        cy, cx = divmod(k, 20)
        tid, fx, fy = ts.add(idx)
        tmap.append(tid); amap.append(p | (fx << 5) | (fy << 6))
        out[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.array(pals[p], np.uint8)[idx]
    Image.fromarray(out).resize((640, 352), Image.NEAREST).save(os.path.join(PREV, f'battle_bg{theme}.png'))
    return ts.tiles, tmap, amap, pals

def enemy_art(name):
    f = AC.type_frames(name)[0]
    a = np.array([[int(c) if c in '123' else 0 for c in row] for row in f], np.uint8)
    a = a.repeat(2, 0).repeat(2, 1)
    ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    c = np.zeros((H, W), np.uint8)
    c[H - h:, (W - w) // 2:(W - w) // 2 + w] = a
    tiles = []
    for cy in range(H // 8):
        for cx in range(W // 8):
            tiles.append(c[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8])
    pal = [GROUND] + AC.TYPES[name][8]
    return tiles, W // 8, H // 8, pal

DIGITS = {ch: AC.G[ch] if hasattr(AC, 'G') else None for ch in '0123456789'}

def digit_tiles():
    from build_assets import G
    out = bytearray()
    for ch in '0123456789':
        img = np.zeros((8, 8), np.uint8)
        for y, row in enumerate(G[ch]):
            for x, b in enumerate(row):
                if b == '1': img[y, x + 1] = 2
        m = img > 0; o = np.zeros_like(m)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                sh = np.zeros_like(m)
                ys0, ys1 = max(0, dy), 8 + min(0, dy); xs0, xs1 = max(0, dx), 8 + min(0, dx)
                sh[ys0:ys1, xs0:xs1] = m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
                o |= sh
        img[o & ~m] = 1
        out += tile2bpp(img) + tile2bpp(np.zeros((8, 8), np.uint8))
    return bytes(out)

def cursor_tiles():
    rows = ["........",
            "11......",
            "1311....",
            "133311..",
            "1333331.",
            "133311..",
            "1311....",
            "11......"]
    t = np.array([[int(c) if c != '.' else 0 for c in r] for r in rows], np.uint8)
    return tile2bpp(t) + tile2bpp(np.zeros((8, 8), np.uint8))

PARTY_STYLES = [('ranger', [(32, 24, 32), (248, 184, 136), (72, 152, 72)]),
                ('wizard', [(24, 32, 112), (248, 184, 136), (64, 184, 176)]),
                ('cleric', [(72, 48, 32), (248, 184, 136), (240, 232, 208)]),
                ('thief', [(32, 24, 32), (248, 184, 136), (72, 152, 72)]),    # shares the ranger palette
                ('dragoon', [(32, 24, 32), (248, 184, 136), (200, 64, 48)]),
                ('druid', [(32, 24, 32), (248, 184, 136), (88, 140, 64)]),
                ('necro', [(24, 16, 32), (248, 184, 136), (112, 64, 160)])]

def party_tiles():
    out = bytearray()
    for style, _ in PARTY_STYLES:
        fr = AC.humanoid({'thief': 'man', 'dragoon': 'woman', 'druid': 'elder', 'necro': 'necro'}.get(style, style))
        for f in fr[:2]:
            out += AC.grid_tiles(f, 2, 2)
    return bytes(out)

def xp_table():
    return [0] + [int(10 * (L - 1) ** 2.4 + 4 * (L - 1)) for L in range(1, 100)]

def carr(name, data, typ='uint8_t'):
    s = f'const {typ} {name}[{len(data)}] = {{'
    s += ','.join(str(int(x)) for x in data) + '};\n'
    return s

def build(GEN):
    c = ['#include <stdint.h>', '#include "battle_data.h"', '']
    h = ['#pragma once', '#include <stdint.h>', '']
    themes = [backdrop(t) for t in range(8)]
    nmax = max(len(t[0]) for t in themes)
    for k, (bt, bmap, battr, bpals) in enumerate(themes):
        bb = b''.join(tile2bpp(t) for t in bt)
        c.append(carr(f'bt_bg_tiles{k}', bb)); h.append(f'extern const uint8_t bt_bg_tiles{k}[{len(bb)}];')
        c.append(carr(f'bt_bg_map{k}', bmap)); c.append(carr(f'bt_bg_attr{k}', battr))
        h += [f'extern const uint8_t bt_bg_map{k}[220];', f'extern const uint8_t bt_bg_attr{k}[220];']
        c.append(carr(f'bt_bg_pal{k}', [c15(col) for p in bpals for col in p], 'uint16_t'))
    h += [f'#define BT_BG_NTILES {nmax}', 'extern const uint8_t * const bt_bg_tiles_tab[8];']
    c.append('const uint16_t bt_floor[8] = {' + ','.join(str(c15(f)) for f in (GROUND, (18, 32, 24), (20, 18, 34), (26, 16, 12), (14, 30, 28), (30, 90, 140), (150, 112, 52), (255, 255, 255))) + '};')
    h.append('extern const uint16_t bt_floor[8];')
    c.append('const uint8_t * const bt_bg_tiles_tab[8] = {' + ','.join(f'bt_bg_tiles{k}' for k in range(8)) + '};')
    c.append(f'const uint8_t bt_bg_nt[8] = {{' + ','.join(str(len(t[0])) for t in themes) + '};')
    c.append('const uint8_t * const bt_bg_map_tab[8] = {' + ','.join(f'bt_bg_map{k}' for k in range(8)) + '};')
    c.append('const uint8_t * const bt_bg_attr_tab[8] = {' + ','.join(f'bt_bg_attr{k}' for k in range(8)) + '};')
    c.append('const uint16_t * const bt_bg_pal_tab[8] = {' + ','.join(f'bt_bg_pal{k}' for k in range(8)) + '};')
    h += ['extern const uint8_t bt_bg_nt[8];', 'extern const uint8_t * const bt_bg_map_tab[8];', 'extern const uint8_t * const bt_bg_attr_tab[8];',
          'extern const uint16_t * const bt_bg_pal_tab[8];']
    bt = themes[0][0]
    # enemies
    arts = []; offs = []; dims = []; epal = []; SEEN = {}
    for name in ('slime', 'wolf', 'goblin', 'troll', 'skeleton', 'bat', 'wight', 'golem', 'hydrahead', 'seaserpent', 'corvin', 'mummy', 'scarab', 'ankhar', 'guildmaster', 'vesper', 'snowwolf', 'icebat', 'frostwyrm', 'harpy', 'cultist', 'malachor', 'nocthar1', 'nocthar2', 'nocthar3', 'greenknight', 'kraken', 'ancientwyrm', 'morrow'):
        tiles, w, hh, p = enemy_art(name)
        key = (w, hh, b''.join(np.asarray(t).tobytes() for t in tiles))
        if key in SEEN: offs.append(SEEN[key])                 # same art in another palette: share the tiles
        else:
            SEEN[key] = len(arts); offs.append(len(arts)); arts += tiles
        dims += [w, hh]; epal += [c15(col) for col in p]
    ab = b''.join(tile2bpp(t) for t in arts)
    c.append(carr('bt_en_tiles', ab)); h.append(f'extern const uint8_t bt_en_tiles[{len(ab)}];')
    c.append(carr('bt_en_off', offs, 'uint16_t')); c.append(carr('bt_en_dim', dims)); c.append(carr('bt_en_pal', epal, 'uint16_t'))
    ne = len(offs)
    h += [f'extern const uint16_t bt_en_off[{ne}];', f'extern const uint8_t bt_en_dim[{2 * ne}];', f'extern const uint16_t bt_en_pal[{4 * ne}];',
          f'#define BT_EN_NTILES {len(arts)}']
    # party battle sprites, digits, cursor
    pt = party_tiles(); dt = digit_tiles(); ct = cursor_tiles()
    c.append(carr('bt_party_tiles', pt)); c.append(carr('bt_digit_tiles', dt)); c.append(carr('bt_cursor_tiles', ct))
    h += [f'extern const uint8_t bt_party_tiles[{len(pt)}];', f'extern const uint8_t bt_digit_tiles[{len(dt)}];',
          f'extern const uint8_t bt_cursor_tiles[{len(ct)}];']
    ppal = []
    for _, p in PARTY_STYLES[:3]: ppal += [c15((255, 255, 255))] + [c15(x) for x in p]
    c.append(carr('bt_party_pal', ppal, 'uint16_t')); h.append('extern const uint16_t bt_party_pal[12];')
    ENAMES = [['Slime', 'Ooze'], ['Wolf', 'Bite'], ['Goblin', 'Rock Throw'], ['Hill Troll', 'Club Smash'], ['Skeleton', 'Bone Throw'], ['Bat', 'Screech'], ['Barrow Wight', 'Chill Touch'], ['Iron Golem', 'Quake Stomp'], ['Hydra Head', 'Venom Bite'], ['Sea Serpent', 'Tidal Crush'], ['Corvin', 'Low Blow'], ['Mummy', 'Wrap'], ['Scarab', 'Pinch'], ['Sand King', 'Sun Beam'], ['Guildmaster', 'Cut Purse'], ['Vesper', 'Soul Drain'], ['Snow Wolf', 'Bite'], ['Ice Bat', 'Screech'], ['Frost Wyrm', 'Frost Breath'], ['Harpy', 'Screech'], ['Cultist', 'Dark Bolt'], ['Malachor', 'Void Song'], ['Nocthar', 'Hollow Grasp'], ['Nocthar', 'Eclipse Maw'], ['Nocthar', 'Long Eclipse'], ['Green Knight', 'Skull Cleave'], ['Kraken', 'Crushing Coil'], ['Ancient Wyrm', 'Elder Breath'], ['The Black Moon', 'Eclipse']]
    nb = b''.join(x.encode().ljust(13, b'\0') for pr in ENAMES for x in pr)
    c.append(carr('bt_names', nb)); h.append(f'extern const uint8_t bt_names[{len(nb)}];')
    ABN = ['Power Strike', 'Cleave', 'Provoke', 'Twin Shot', 'Pin Shot', 'Volley', 'Fire', 'Ice', 'Spark', 'Sleep', 'Cure', 'Smite', 'Protect', 'Raise', 'Backstab', 'Steal', 'Twin Blades', 'Jump', 'Impale', 'Lance Rush', 'Thorns', 'Mend', 'Entangle', 'Bear Form', 'Drain', 'Reanimate', 'Hex', 'Eclipse', 'Resurrection', 'Supernova', 'Wild Wrath']
    ab = b''.join(x.encode().ljust(13, b'\0') for x in ABN)
    c.append(carr('bt_abn', ab)); h.append(f'extern const uint8_t bt_abn[{len(ab)}];')
    c.append(carr('bt_learn', [1, 4, 2, 0, 1, 3, 6, 0, 1, 0, 0, 4, 1, 3, 0, 0, 1, 2, 6, 0, 1, 3, 6, 0, 1, 2, 4, 7, 1, 4, 7, 0])); h.append('extern const uint8_t bt_learn[32];')
    c.append(carr('bt_grow', [9, 12, 1, 2, 70, 60, 10, 40, 7, 9, 1, 2, 50, 40, 20, 70, 4, 6, 3, 4, 10, 20, 80, 40, 6, 8, 3, 4, 30, 40, 70, 30, 6, 8, 2, 3, 40, 30, 20, 85, 9, 11, 1, 2, 65, 55, 10, 50, 6, 8, 3, 4, 35, 40, 60, 30, 5, 7, 3, 4, 15, 25, 80, 50])); h.append('extern const uint8_t bt_grow[64];')
    c.append(carr('bt_abs', [3, 0, 150, 0, 0, 6, 0, 70, 0, 1, 3, 8, 0, 0, 4, 4, 1, 70, 0, 0, 5, 2, 100, 0, 0, 8, 0, 60, 0, 1, 6, 3, 16, 1, 0, 6, 3, 16, 2, 0, 6, 3, 16, 4, 0, 5, 4, 0, 0, 0, 5, 5, 20, 0, 2, 6, 3, 18, 8, 0, 8, 6, 0, 0, 3, 15, 7, 0, 0, 2, 3, 0, 170, 0, 0, 2, 9, 0, 0, 0, 6, 1, 80, 0, 0, 5, 0, 220, 0, 0, 3, 0, 130, 0, 0, 7, 0, 70, 0, 1, 5, 3, 15, 4, 0, 5, 5, 18, 0, 2, 5, 4, 0, 0, 0, 3, 8, 0, 0, 4, 6, 10, 14, 0, 0, 14, 7, 0, 0, 2, 5, 4, 0, 0, 0, 99, 12, 180, 0, 1, 99, 13, 0, 0, 3, 99, 11, 150, 1, 1, 99, 11, 150, 4, 1])); h.append('extern const uint8_t bt_abs[155];')
    import balance as BAL
    EDROWS = BAL.base_rows()
    edb = []
    for (lv, hp, at, df, md, sp, wk, xp_, gp_, pc) in EDROWS: edb += [lv, hp & 255, hp >> 8, at, df, md, sp, wk, xp_ & 255, xp_ >> 8, gp_ & 255, gp_ >> 8, pc]
    c.append(carr('bt_ed', edb)); h.append(f'extern const uint8_t bt_ed[{len(edb)}];')
    msb = []
    for row, lv in BAL.ms_table():
        for v in row: msb += [v & 255, v >> 8]
        msb += [lv, 0]
    c.append(carr('bt_ms', msb)); h.append(f'extern const uint8_t bt_ms[{len(msb)}];')
    xp = xp_table()
    c.append(carr('bt_xp', xp, 'uint32_t')); h.append('extern const uint32_t bt_xp[100];')
    open(os.path.join(GEN, 'menu_data.c'), 'w').write('#include <stdint.h>\n' + carr('mn_xp', xp, 'uint32_t'))
    c.append(carr('ui_pal', [c15(x) for x in UI], 'uint16_t')); h.append('extern const uint16_t ui_pal[4];')
    # big tile blobs go to their own bank (battle_gfx.c); battle.c loads them through bank-0 helpers
    gfx = ['#include <stdint.h>', '']
    dat2 = ['#include <stdint.h>', '']
    enb = ['#include <stdint.h>', '']
    bgf = ['#include <stdint.h>', '']
    keep = []
    for line in c:
        head = line.split('[')[0]
        if line.startswith('const uint8_t bt_') and any(x in head for x in ('_bg_tiles', '_bg_map', '_bg_attr')) and 'tab' not in head: bgf.append(line)
        elif line.startswith('const uint32_t bt_xp') or line.startswith('const uint8_t bt_names') or line.startswith('const uint8_t bt_abn') or line.startswith('const uint8_t bt_ed') or line.startswith('const uint8_t bt_ms') or line.startswith('const uint8_t bt_abs') or line.startswith('const uint8_t bt_learn') or line.startswith('const uint8_t bt_grow'): dat2.append(line)
        elif line.startswith('const uint8_t bt_en_tiles'): enb.append(line)
        elif line.startswith('const uint8_t bt_') and '_tiles' in head: gfx.append(line)
        else: keep.append(line)
    open(os.path.join(GEN, 'battle_gfx.c'), 'w').write('\n'.join(gfx))
    open(os.path.join(GEN, 'battle_dat.c'), 'w').write('\n'.join(dat2))
    open(os.path.join(GEN, 'battle_en.c'), 'w').write('\n'.join(enb))
    open(os.path.join(GEN, 'battle_bg.c'), 'w').write('\n'.join(bgf))
    open(os.path.join(GEN, 'battle_data.c'), 'w').write('\n'.join(keep))
    open(os.path.join(GEN, 'battle_data.h'), 'w').write('\n'.join(h) + '\n')
    print(f'battle: bg {len(bt)} tiles, enemies {len(arts)} tiles, dims {dims}')
