"""Actor art (NPCs, mobs, chest), level plates and dialog text for v0.2.

Every actor sprite is single-palette (3 colours + transparent), built from
8x16 hardware sprites: sw columns x sh rows. Frames per type:
  0 front stand, 1 front walk, 2 back stand, 3 back walk   (chest: 0 closed, 1 open)
"""
import numpy as np
from PIL import Image, ImageDraw

# ------------------------------------------------------------------ hero-derived humanoids
from build_assets import HERO_FRONT, HERO_BACK, LEGS, tile2bpp

SKIRT = {
'stand': ["....KbbbbbbK....",
          "...KbbbbbbbbK...",
          "...KbbbbbbbbK...",
          "....KKKKKKKK....",
          ".....KK..KK....."],
'walkA': ["....KbbbbbbK....",
          "...KbbbbbbbbK...",
          "...KbbbbbbbbK...",
          "....KKKKKKKK....",
          "....KK....KK...."],
'walkB': ["....KbbbbbbK....",
          "...KbbbbbbbbK...",
          "...KbbbbbbbbK...",
          "....KKKKKKKK....",
          "......KK.KK....."],
}

def _grid(rows): return [list(r) for r in rows]

def humanoid(style):
    """returns 4 frames (16x32 char grids) with chars '.', '1', '2', '3'."""
    out = []
    for back, body in ((0, HERO_FRONT), (1, HERO_BACK)):
        for leg in ('stand', 'walkA'):
            b = _grid(body)
            if back:   # no sword on anyone but Caelum
                for y in range(len(b)):
                    for x in range(16):
                        if b[y][x] == 'W': b[y][x] = '.' if y <= 12 else 'D'
                b[12][11] = 'K'; b[11][12] = '.'
            legs = SKIRT[leg] if style in ('woman', 'elder', 'wizard', 'cleric', 'necro') else LEGS[leg]
            if style in ('woman', 'ranger', 'wizard', 'cleric', 'necro'):
                for y in range(6, 13):
                    for x in (2, 13):
                        if b[y][x] in '.K': b[y][x] = 'H'
                    if y >= 8:
                        b[y][1] = 'K' if y < 12 else b[y][1]; b[y][14] = 'K' if y < 12 else b[y][14]
            if style == 'elder' and not back:
                for y in range(10, 14):
                    for x in range(5, 11):
                        if b[y][x] in 'SK' and not (y == 10 and b[y][x] == 'K'): b[y][x] = 'H'
            if style == 'goblin':
                for y in (6, 7):
                    b[y][1] = 'S' if y == 7 else 'K'; b[y][14] = 'S' if y == 7 else 'K'
                b[8][0] = 'K'; b[7][0] = 'K'; b[8][15] = 'K'; b[7][15] = 'K'
            rows = [''.join(r) for r in b] + legs
            if style == 'child':
                rows = rows[:13] + rows[15:]          # shorter torso
            bob = leg != 'stand'
            box = [['.'] * 16 for _ in range(32)]
            off = 32 - 2 - len(rows) + 1
            for y, row in enumerate(rows):
                yy = y + off - (1 if bob and y < 13 else 0)
                for x, ch in enumerate(row):
                    if ch == '.': continue
                    if style == 'goblin': m = {'K': '1', 'S': '2', 'H': '2', 'D': '1', 'b': '3', 'W': '3'}
                    elif style == 'elder': m = {'K': '1', 'S': '2', 'H': '3', 'D': '1', 'b': '3', 'W': '3'}
                    else: m = {'K': '1', 'S': '2', 'H': '1', 'D': '1', 'b': '3', 'W': '3'}
                    box[yy][x] = m[ch]
            if style == 'wizard':     # Elexa's pointed hat, in the outline (navy) colour
                top = off - (1 if bob else 0) + 1
                for x in range(2, 14): box[top + 1][x] = '1'
                for k, (x0, x1) in enumerate([(4, 11), (5, 10), (5, 10), (6, 9), (6, 9), (7, 9), (8, 10), (9, 11)]):
                    yy = top - k
                    if yy < 0: break
                    for x in range(x0, x1 + 1): box[yy][x] = '1'
            out.append(box)
    return out

# ------------------------------------------------------------------ hand-drawn
SLIME = [[
"................",
"................",
"................",
"................",
"................",
"......1111......",
"....11222211....",
"...1222222221...",
"..122322222221..",
"..123322222221..",
".12222122212221.",
".12222122212221.",
".12222222222221.",
".12222222222221.",
"..112222222211..",
"....11111111....",
], [
"................",
"................",
"................",
"................",
"................",
"................",
"................",
".....111111.....",
"...1122222211...",
"..122332222221..",
".1223222222222 1".replace(' ', '2'),
"12222122221222 1".replace(' ', '2'),
"122221222212222 1".replace(' 1', '1')[:16],
"1222222222222221",
".11222222222211.",
"..111111111111..",
]]
WOLF = [[
"................",
"................",
"................",
"................",
"...........1.1..",
"..........12121.",
"11.......122221.",
"121......1212221",
".121111112222231",
"..12222222222111",
"..1222222222221.",
"..1233333222221.",
"..121.121..121..",
"..121.121..121..",
"..11..11...11...",
"................",
], [
"................",
"................",
"................",
"................",
"...........1.1..",
"..........12121.",
"11.......122221.",
"121......1212221",
".121111112222231",
"..12222222222111",
"..1222222222221.",
"..1233333222221.",
".121...121.121..",
".11....121..121.",
"........11...11.",
"................",
]]
TROLL = [
"................................",
"................................",
"................................",
"................................",
"................................",
"................................",
"............1111111.............",
"...........122222221............",
"..........12222222221...........",
"..........12112221121...........",
"..........12222222221...........",
"..........12233333221...........",
"...........122222221............",
"......1111111222221111111.......",
".....12222222222222222222 1.....".replace(' ', '2'),
"....122222222222222222222221....",
"...12222122222222222221222221...",
"...12221122222222222221122221...",
"..1222 1.122222222222221.12221..".replace(' ', '2'),
"..12221.122222222222221.12221.11",
"..12221.122222222222221.1222113 1".replace(' ', '')[:32],
"..12221.133333333333331.122213 31".replace(' ', '')[:32],
"..12221.133333333333331.12221331",
"..1221..133333333333331..123331.",
"..1221..133331111333331..13331..",
"..111...12221....12221..13331...",
"........12221....12221.13331....",
"........12221....1222113331.....",
".......122221....1222213 1......".replace(' ', '')[:32],
".......111111....1111111........",
"................................",
"................................",
]
CHEST = [[
"................",
"................",
"................",
"................",
"...1111111111...",
"..122222222221..",
"..122222222221..",
"..111113311111..",
"..122223322221..",
"..122221122221..",
"..122222222221..",
"..122222222221..",
"..111111111111..",
"................",
"................",
"................",
], [
"................",
"...1111111111...",
"..122222222221..",
"..132222222231..",
"..111111111111..",
"..111111111111..",
"..133111111331..",
"..111111111111..",
"..122222222221..",
"..122222222221..",
"..122222222221..",
"..122222222221..",
"..111111111111..",
"................",
"................",
"................",
]]

CRYSTAL = [
"................",
"................",
"................",
"................",
"................",
"................",
".......11.......",
"......1331......",
".....133321.....",
".....132321.....",
"....13322221....",
"....13322221....",
"...133222221....",
"...132222221....",
"...132222221....",
"....13222221....",
"....13222221....",
".....132221.....",
".....132221.....",
"......1221......",
"......1221......",
".......11.......",
"................",
"....11111111....",
"...1222222221...",
"..122222222221..",
"..111111111111..",
"...1222222221...",
"....11111111....",
"................",
"................",
"................",
]
CRYSTAL_PAL = [(16, 24, 72), (64, 128, 232), (232, 248, 255)]

def crystal_tiles():
    box = [list(r) for r in CRYSTAL]
    return grid_tiles(box, 2, 2)


# ------------------------------------------------------------------ procedural creature art (dungeon)
def _cv(w, h):
    im = Image.new('L', (w, h), 0)
    return im, ImageDraw.Draw(im)

def _finish(im, outline=True):
    a = np.array(im)
    if outline:
        m = a > 0; e = np.zeros_like(m)
        e[1:, :] |= m[:-1, :]; e[:-1, :] |= m[1:, :]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
        a[e & ~m] = 1
    return [''.join('.' if v == 0 else str(v) for v in row) for row in a]

def skeleton_frames():
    out = []
    for walk in (0, 1):
        im, d = _cv(16, 30)
        d.ellipse((4, 0, 11, 7), fill=2)
        d.rectangle((5, 3, 6, 4), fill=1); d.rectangle((9, 3, 10, 4), fill=1)
        d.point((6, 4), fill=3); d.point((9, 4), fill=3)
        d.rectangle((5, 8, 10, 9), fill=2); d.point((6, 9), fill=1); d.point((8, 9), fill=1)
        d.rectangle((7, 10, 8, 19), fill=2)
        for y in (11, 13, 15, 17):
            d.line((4, y, 11, y), fill=2); d.point((5, y + 1), fill=1); d.point((10, y + 1), fill=1)
        d.rectangle((5, 19, 10, 21), fill=2); d.point((7, 21), fill=1)
        lo, ro = (0, 0) if not walk else (-1, 1)
        d.line((6, 22, 6 + lo, 28), fill=2); d.line((9, 22, 9 + ro, 28), fill=2)
        d.rectangle((4 + lo, 28, 7 + lo, 29), fill=2); d.rectangle((8 + ro, 28, 11 + ro, 29), fill=2)
        d.line((4, 11, 2, 19), fill=2); d.line((11, 11, 13, 17), fill=2)
        d.line((14, 19, 14, 7), fill=3); d.line((12, 16, 15, 16), fill=3)
        out.append(_finish(im))
    return out

def bat_frames():
    out = []
    for down in (0, 1):
        im, d = _cv(16, 14)
        if not down:
            wl = [(5, 6), (0, 0), (1, 7), (3, 10), (5, 10)]
        else:
            wl = [(5, 7), (0, 10), (2, 13), (4, 11), (5, 10)]
        wr = [(15 - x, y) for x, y in wl]
        for poly in (wl, wr):
            d.polygon(poly, fill=2)
        a = np.array(im)
        for y in range(14):
            for x in range(16):
                if a[y, x] == 2 and (x + y) % 2 == 0 and (x < 5 or x > 10): a[y, x] = 1
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        d.ellipse((6, 5, 9, 11), fill=2)
        d.ellipse((6, 3, 9, 6), fill=2)
        d.point((6, 2), fill=2); d.point((9, 2), fill=2)
        d.point((7, 5), fill=3); d.point((8, 5), fill=3)
        out.append(_finish(im))
    return out

def wight_frames():
    out = []
    for walk in (0, 1):
        im, d = _cv(32, 32)
        d.polygon([(10, 12), (22, 12), (28, 31), (4, 31)], fill=2)
        d.ellipse((9, 1, 23, 15), fill=2)
        d.polygon([(7, 14), (25, 14), (23, 19), (9, 19)], fill=2)
        d.ellipse((12, 5, 20, 13), fill=1)
        d.rectangle((13, 8, 15, 9), fill=3); d.rectangle((17, 8, 19, 9), fill=3)
        d.line((29, 6, 29, 31), fill=1)
        d.polygon([(29, 6), (26, 0), (20, 0), (24, 2), (29, 9)], fill=3)
        d.polygon([(22, 15), (27, 17), (29, 21), (25, 22)], fill=2)
        d.rectangle((27, 19, 30, 21), fill=3)
        for x in range(4 + walk, 29, 4):
            d.polygon([(x, 31), (x + 1, 28), (x + 2, 31)], fill=0)
        a = np.array(im)
        for y in range(16, 32):
            for x in range(10, 28):
                if a[y, x] == 2 and ((x >= 17 and (x + y) % 2 == 0) or (x in (12, 16, 20) and y % 2 == 0)): a[y, x] = 1
        out.append(_finish(Image.fromarray(a)))
    return out


def horse_frames():
    out = []
    for walk in (0, 1):
        im, d = _cv(32, 26)
        d.ellipse((5, 6, 25, 18), fill=2)                                   # body
        d.polygon([(21, 8), (27, 1), (31, 5), (26, 14)], fill=2)            # neck
        d.ellipse((25, 0, 31, 7), fill=2)                                   # head
        d.line((22, 8, 27, 1), fill=3)                                      # mane
        d.polygon([(6, 8), (0, 12), (1, 22), (4, 14)], fill=3)              # tail
        d.rectangle((10, 6, 18, 9), fill=3)                                 # saddle
        for lx, ly in ((7, 0), (11, 0), (20, 0), (24, 0)):
            sh = (1 if walk else 0) * (1 if lx in (11, 20) else -1)
            d.line((lx + sh, 16, lx + sh, 24), fill=2)
        d.point((29, 3), fill=1)
        a = np.array(im)
        for y in range(11, 18):
            for x in range(6, 25):
                if a[y, x] == 2 and (x + y) % 2 == 0: a[y, x] = 1
        out.append(_finish(Image.fromarray(a)))
    return out

def mount_frames():
    """Caelum on Comet, facing right (the engine flips it): front (face) / back (hair) x stand / walk. 32x48 boxes."""
    out = []
    for back in (0, 1):
        for walk in (0, 1):
            im, d = _cv(32, 48)
            # horse
            d.ellipse((6, 27, 27, 39), fill=2)
            d.polygon([(23, 28), (28, 20), (31, 24), (27, 33)], fill=2)
            d.ellipse((26, 19, 31, 27), fill=2)
            d.line((23, 28, 28, 20), fill=3)
            d.polygon([(7, 29), (1, 33), (2, 43), (5, 36)], fill=3)
            for lx in (8, 12, 21, 25):
                sh = (1 if walk else 0) * (1 if lx in (12, 21) else -1)
                d.line((lx + sh, 37, lx + sh, 46), fill=2)
                d.point((lx + sh, 47), fill=1)
            d.point((30, 22), fill=1)
            a = np.array(im)
            for y in range(33, 40):
                for x in range(7, 27):
                    if a[y, x] == 2 and (x + y) % 2 == 0: a[y, x] = 1
            im = Image.fromarray(a); d = ImageDraw.Draw(im)
            # rider: torso in jerkin colours (the cell palette makes these brown/gold), head above in skin/hair colours
            d.polygon([(10, 17), (21, 17), (22, 30), (9, 30)], fill=2)
            d.rectangle((9, 24, 22, 25), fill=3)
            d.rectangle((12, 26, 19, 29), fill=3)                            # saddle blanket
            d.rectangle((13, 13, 18, 17), fill=2)                            # neck
            d.ellipse((10, 2, 21, 14), fill=2)                               # head (skin)
            if back:
                d.ellipse((9, 1, 22, 13), fill=3)                            # hair covers the head
            else:
                d.pieslice((9, 1, 22, 14), 180, 360, fill=3)                 # hair on top
                d.rectangle((10, 5, 11, 12), fill=3); d.rectangle((20, 5, 21, 12), fill=3)
                d.point((13, 8), fill=1); d.point((18, 8), fill=1)           # eyes
            out.append(_finish(Image.fromarray(np.array(im))))
    return out

def ship_frames():
    """The Gull's Wager under sail, facing right (the engine flips it): 32x48 box, nothing above row 16 (that row would take the hero's palette)."""
    out = []
    for back in (0, 1):
        for walk in (0, 1):
            im, d = _cv(32, 48)
            bob = 1 if walk else 0
            # hull (index 2 = timber, 1 = outline/dark planks, 3 = gold trim)
            d.polygon([(1, 31 + bob), (30, 31 + bob), (27, 43 + bob), (6, 43 + bob)], fill=2)
            d.polygon([(1, 31 + bob), (30, 31 + bob), (30, 34 + bob), (1, 34 + bob)], fill=3)
            d.polygon([(27, 43 + bob), (6, 43 + bob), (8, 46), (25, 46)], fill=1)
            d.line((30, 31 + bob, 31, 27 + bob), fill=1); d.rectangle((1, 27 + bob, 2, 31 + bob), fill=3)
            # one mast and a full gold sail with a dark reef band
            d.line((15, 17 + bob, 15, 31 + bob), fill=1)
            d.polygon([(16, 18 + bob), (16, 30 + bob), (26, 30 + bob), (23, 21 + bob)], fill=3)
            d.polygon([(14, 19 + bob), (14, 30 + bob), (6, 30 + bob), (9, 22 + bob)], fill=3)
            d.line((6, 26 + bob, 26, 26 + bob), fill=1)
            a = np.array(im)
            for y in range(36, 43):
                for x in range(6, 27):
                    if a[y, x] == 2 and (x * 2 + y) % 5 == 0: a[y, x] = 1
            out.append(_finish(Image.fromarray(a)))
    return out

def ship_tiles():
    return b''.join(grid_tiles(_pad(f, 32, 48), 4, 3) for f in ship_frames())


def airship_frames():
    """The Skylark: a gold balloon over a timber gondola (32x48, nothing above row 16 so the hero palette stays clear)."""
    out = []
    for back in (0, 1):
        for walk in (0, 1):
            im, d = _cv(32, 48)
            bob = 1 if walk else 0
            d.ellipse((3, 17 + bob, 28, 35 + bob), fill=3)                                  # envelope
            for x in (9, 15, 21): d.line((x, 18 + bob, x - (3 if x < 15 else -3 if x > 15 else 0), 34 + bob), fill=2)
            d.arc((3, 17 + bob, 28, 35 + bob), 0, 360, fill=1)
            d.line((10, 34 + bob, 12, 38 + bob), fill=1); d.line((21, 34 + bob, 19, 38 + bob), fill=1)   # rigging
            d.polygon([(8, 38 + bob), (23, 38 + bob), (21, 45 + bob), (10, 45 + bob)], fill=2)           # gondola
            d.rectangle((8, 38 + bob, 23, 39 + bob), fill=3)
            d.line((10, 42 + bob, 21, 42 + bob), fill=1)
            d.rectangle((25, 40 + bob, 29, 41 + bob), fill=1)                                           # propeller
            d.rectangle((28, 40 + bob, 28, 41 + bob) if walk else (28, 38 + bob, 28, 43 + bob), fill=3)
            out.append(_finish(Image.fromarray(np.array(im))))
    return out

def airship_tiles():
    return b''.join(grid_tiles(_pad(f, 32, 48), 4, 3) for f in airship_frames())

def ship_actor_frame():
    """The parked Gull's Wager as a map actor: 32x32, chest palette (outline / timber / gold)."""
    im, d = _cv(32, 32)
    d.polygon([(1, 18), (30, 18), (26, 28), (6, 28)], fill=2)
    d.polygon([(1, 18), (30, 18), (30, 21), (1, 21)], fill=3)
    d.polygon([(26, 28), (6, 28), (9, 31), (23, 31)], fill=1)
    d.line((15, 2, 15, 18), fill=1); d.line((24, 7, 24, 18), fill=1)
    d.polygon([(16, 4), (16, 17), (22, 17), (22, 8)], fill=3)
    d.polygon([(25, 9), (25, 17), (29, 17), (29, 12)], fill=3)
    a = np.array(im)
    for y in range(23, 28):
        for x in range(6, 26):
            if a[y, x] == 2 and (x * 2 + y) % 5 == 0: a[y, x] = 1
    return _finish(Image.fromarray(a))

def mount_tiles():
    return b''.join(grid_tiles(_pad(f, 32, 48), 4, 3) for f in mount_frames())

def door_frame(boss):
    """A gate block that matches the dungeon's wall cubes: 32x48 box, base diamond centre at row 40."""
    W, H = 32, 48
    def mk(poly):
        im, d = _cv(W, H); d.polygon(poly, fill=255); return np.array(im) > 0
    top = mk([(0, 18), (16, 10), (31, 18), (16, 26)])
    left = mk([(0, 18), (16, 26), (16, 47), (0, 40)])
    right = mk([(16, 26), (31, 18), (31, 40), (16, 47)])
    a = np.zeros((H, W), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    a[top] = 2
    a[top & (((xx + yy) % 4) == 0)] = 3 if boss else 2
    a[left] = 3 if boss else 2
    a[left & (xx % 4 == 0)] = 1                       # plank seams
    a[left & ((yy % 12) == 5) | (left & ((yy % 12) == 6) & (xx % 2 == 0))] = 3 if not boss else 1   # iron bands
    a[right] = 1
    a[right & (((xx + yy) % 2) == 0)] = 2 if not boss else 3
    # lock plate + keyhole on the left face
    cx, cy = 8, 33
    a[(abs(xx - cx) <= 3) & (abs(yy - cy) <= 4) & left] = 3 if not boss else 1
    a[(abs(xx - cx) <= 1) & (abs(yy - cy) <= 1) & left] = 1 if not boss else 3
    a[(xx == cx) & (yy == cy + 2) & left] = 1 if not boss else 3
    m = a > 0; e = np.zeros_like(m)
    e[1:, :] |= m[:-1, :]; e[:-1, :] |= m[1:, :]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
    a[e & ~m] = 1
    # outline the cube's edges (not the open space)
    for poly_mask in (top, left, right):
        pm = poly_mask; ed = np.zeros_like(pm)
        ed[1:, :] |= ~pm[:-1, :]; ed[:-1, :] |= ~pm[1:, :]; ed[:, 1:] |= ~pm[:, :-1]; ed[:, :-1] |= ~pm[:, 1:]
        a[pm & ed] = 1
    return [''.join('.' if v == 0 else str(v) for v in row) for row in a]

def crack_frame():
    """A cracked boulder-wall cube (same box as the door cubes): rock with a dark fissure and ore flecks."""
    W, H = 32, 48
    def mk(poly):
        im, d = _cv(W, H); d.polygon(poly, fill=255); return np.array(im) > 0
    top = mk([(0, 18), (16, 10), (31, 18), (16, 26)])
    left = mk([(0, 18), (16, 26), (16, 47), (0, 40)])
    right = mk([(16, 26), (31, 18), (31, 40), (16, 47)])
    a = np.zeros((H, W), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    a[top] = 2; a[top & (((xx * 3 + yy * 5) % 7) == 0)] = 3
    a[left] = 3; a[left & (((xx * 5 + yy * 3) % 5) < 2)] = 2
    a[right] = 1; a[right & (((xx + yy) % 2) == 0)] = 2
    # fissure down the left face, zig-zagging
    for y in range(22, 46):
        x = 6 + int(4 * abs(((y // 3) % 4) - 2) / 2)
        if left[y, x]: a[y, x] = 1
        if left[y, x + 1] and y % 2: a[y, x + 1] = 1
    for x in range(18, 30):
        y = 20 + (x - 18) // 2 + (x % 3 == 0)
        if top[y, x]: a[y, x] = 1
    m = a > 0; e = np.zeros_like(m)
    e[1:, :] |= m[:-1, :]; e[:-1, :] |= m[1:, :]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
    a[e & ~m] = 1
    for pm in (top, left, right):
        ed = np.zeros_like(pm)
        ed[1:, :] |= ~pm[:-1, :]; ed[:-1, :] |= ~pm[1:, :]; ed[:, 1:] |= ~pm[:, :-1]; ed[:, :-1] |= ~pm[:, 1:]
        a[pm & ed] = 1
    return [''.join('.' if v == 0 else str(v) for v in row) for row in a]

def water_frame():
    """A cube of deep water that fills a passage until a lever drains it (same 32x48 box as the door cubes)."""
    W, H = 32, 48
    def mk(poly):
        im, d = _cv(W, H); d.polygon(poly, fill=255); return np.array(im) > 0
    top = mk([(0, 18), (16, 10), (31, 18), (16, 26)])
    left = mk([(0, 18), (16, 26), (16, 47), (0, 40)])
    right = mk([(16, 26), (31, 18), (31, 40), (16, 47)])
    a = np.zeros((H, W), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    a[top] = 2
    a[top & (((xx + yy * 2) % 7) < 2)] = 3                       # ripples
    a[top & (((xx * 2 - yy) % 11) == 0)] = 3
    a[left] = 2; a[left & ((yy % 6) == 0)] = 1
    a[right] = 1; a[right & ((yy % 6) == 3)] = 2
    for pm in (top, left, right):
        ed = np.zeros_like(pm)
        ed[1:, :] |= ~pm[:-1, :]; ed[:-1, :] |= ~pm[1:, :]; ed[:, 1:] |= ~pm[:, :-1]; ed[:, :-1] |= ~pm[:, 1:]
        a[pm & ed] = 1
    return [''.join('.' if v == 0 else str(v) for v in row) for row in a]

def _head(d, hx, hy, neck=20):
    """one serpent head: S-curved neck, wedge skull with a frill, slit eyes, open jaws with fangs and a tongue."""
    d.line((hx - 2, hy + neck, hx + 1, hy + 12), fill=2, width=5)
    d.line((hx + 1, hy + 12, hx - 1, hy + 8), fill=2, width=5)
    d.polygon([(hx - 7, hy + 6), (hx - 4, hy), (hx - 3, hy + 3), (hx, hy - 1), (hx + 1, hy + 3), (hx + 4, hy + 1), (hx + 4, hy + 6)], fill=3)   # frill
    d.ellipse((hx - 5, hy + 2, hx + 5, hy + 10), fill=2)
    d.polygon([(hx + 2, hy + 4), (hx + 10, hy + 7), (hx + 9, hy + 9), (hx + 1, hy + 9)], fill=2)      # upper jaw
    d.polygon([(hx, hy + 9), (hx + 9, hy + 11), (hx + 8, hy + 13), (hx - 1, hy + 11)], fill=2)       # lower jaw
    d.line((hx + 1, hy + 9, hx + 9, hy + 10), fill=1)
    d.rectangle((hx - 1, hy + 4, hx + 1, hy + 5), fill=3)                                           # slit eye
    d.point((hx + 4, hy + 10), fill=3); d.point((hx + 7, hy + 10), fill=3)                          # fangs
    d.point((hx + 10, hy + 10), fill=3); d.point((hx + 11, hy + 9), fill=3); d.point((hx + 11, hy + 11), fill=3)   # tongue

def hydrahead_frames():
    out = []
    for w in (0, 1):
        im, d = _cv(16, 16)
        _head(d, 7 + w, 0, neck=15)
        a = np.array(im)
        for y in range(10, 15):
            for x in range(3, 13):
                if a[y, x] == 2 and (x + y) % 4 == 0: a[y, x] = 1
        out.append(_finish(Image.fromarray(a)))
    return out

def hydra_frames():
    out = []
    for w in (0, 1):
        im, d = _cv(32, 32)
        d.ellipse((2, 18, 30, 31), fill=2)
        for hx in (6, 16, 26): _head(d, hx, 0 + (2 if hx == 16 else 5) + w)
        a = np.array(im)
        for y in range(18, 32):
            for x in range(2, 30):
                if a[y, x] == 2 and (x * 3 + y) % 5 == 0: a[y, x] = 1
        out.append(_finish(Image.fromarray(a)))
    return out

def golem_frames():
    """Iron Golem: a riveted iron body with a glowing furnace chest. 32x32, two walk frames."""
    out = []
    for walk in (0, 1):
        im, d = _cv(32, 32)
        d.rectangle((9, 20, 14, 31 - walk), fill=2); d.rectangle((18, 20, 23, 30 + walk), fill=2)      # legs
        d.rectangle((7, 29, 15, 31), fill=1); d.rectangle((17, 29, 25, 31), fill=1)                       # feet
        d.rectangle((8, 8, 24, 22), fill=2)                                                               # torso
        d.rectangle((1, 9, 7, 24 + walk), fill=2); d.rectangle((25, 9, 31, 24 - walk), fill=2)            # arms
        d.rectangle((0, 22 + walk, 8, 28 + walk), fill=1); d.rectangle((24, 22 - walk, 32, 28 - walk), fill=1)   # fists
        d.rectangle((11, 0, 21, 8), fill=2)                                                               # head
        d.rectangle((12, 3, 14, 4), fill=3); d.rectangle((18, 3, 20, 4), fill=3)                          # eyes
        d.rectangle((12, 6, 20, 7), fill=1)
        d.rectangle((12, 12, 20, 19), fill=3); d.rectangle((14, 14, 18, 17), fill=2)                      # furnace
        a = np.array(im)
        for (y, x) in ((10, 9), (10, 23), (20, 9), (20, 23), (11, 3), (11, 28), (1, 12), (1, 20)):
            a[y, x] = 1
        for y in range(8, 22):
            if a[y, 8] == 2: a[y, 8] = 1
            if a[y, 24] == 2: a[y, 24] = 1
        for y in range(9, 24):
            for x in (1, 7, 25, 31):
                if a[y, x] == 2: a[y, x] = 1
        out.append(_finish(Image.fromarray(a)))
    return out

def _pad(rows, w, h):
    box = [['.'] * w for _ in range(h)]
    off = h - len(rows)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r[:w]): box[y + off][x] = ch
    return box

def _fix(rows, w):
    return [(r + '.' * w)[:w] for r in rows]

def frames_simple(frames, w, h):
    """pad single-view frames into front/back x stand/walk boxes of h px."""
    out = []
    boxes = []
    for f in frames:
        rows = _fix(f, w)
        box = [['.'] * w for _ in range(h)]
        off = h - len(rows)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r): box[y + off][x] = ch
        boxes.append(box)
    if len(boxes) == 1: boxes = boxes * 2
    return [boxes[0], boxes[1], boxes[0], boxes[1]]

def troll_frames():
    base = _fix(TROLL, 32)
    walk = [r for r in base]
    for y in range(25, 30):     # shuffle feet for the walk frame
        r = walk[y]; walk[y] = '.' + r[:-1] if y % 2 else r[1:] + '.'
    return frames_simple([base, walk], 32, 32)

def grid_tiles(box, sw, sh):
    """8x16 sprite order: column-major (c, r); each 8x16 = top tile then bottom tile."""
    out = bytearray()
    for c in range(sw):
        for r in range(sh):
            for sub in (0, 1):
                t = np.zeros((8, 8), np.uint8)
                for y in range(8):
                    for x in range(8):
                        ch = box[r * 16 + sub * 8 + y][c * 8 + x]
                        if ch in '123': t[y, x] = int(ch)
                out += tile2bpp(t)
    return bytes(out)


def wyrm_frames():
    """Frost Wyrm: a 32x32 winged serpent, head up-left, wings spread, coiled tail ('1' dark, '2' ice, '3' pale)."""
    import numpy as _np
    from PIL import Image as _I, ImageDraw as _D
    out = []
    for fl in (0, 1):
        im = _I.new('L', (32, 32), 0); d = _D.Draw(im) if hasattr(_D, 'Draw') else _D.ImageDraw(im)
        d = _D.Draw(im)
        wy = 2 if fl else 0
        d.polygon([(18, 14), (31, 2 + wy), (28, 12), (31, 16 + wy), (24, 20), (20, 22)], fill=2)       # far wing
        d.polygon([(14, 14), (2, 4 + wy), (6, 13), (1, 17 + wy), (9, 20), (12, 22)], fill=2)           # near wing
        d.ellipse([9, 17, 23, 30], fill=2)                                                               # coiled body
        d.ellipse([13, 22, 20, 28], fill=1)
        d.polygon([(22, 26), (28, 24), (31, 28), (26, 30)], fill=2)                                      # tail tip
        d.polygon([(11, 20), (13, 8), (17, 8), (19, 20)], fill=2)                                        # neck
        d.ellipse([9, 2, 21, 11], fill=2)                                                                # head
        d.polygon([(9, 3), (5, 0), (11, 5)], fill=3); d.polygon([(21, 3), (25, 0), (19, 5)], fill=3)     # horns
        d.rectangle([11, 5, 13, 6], fill=3); d.rectangle([17, 5, 19, 6], fill=3)                         # eyes
        d.rectangle([11, 9, 19, 10], fill=1)                                                             # jaw line
        d.line([(15, 22), (15, 26)], fill=3)
        a = _np.array(im)
        # outline in dark, pale highlights on the top edges
        g = [['.'] * 32 for _ in range(32)]
        for y in range(32):
            for x in range(32):
                v = a[y, x]
                if v == 0: continue
                edge = any(0 <= y + dy < 32 and 0 <= x + dx < 32 and a[y + dy, x + dx] == 0 or not (0 <= y + dy < 32 and 0 <= x + dx < 32) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                g[y][x] = '1' if edge else ('3' if v == 3 else str(v))
        out.append([''.join(r) for r in g])
    return out

# ------------------------------------------------------------------ type definitions
K_NPC, K_MOB, K_CHEST = 0, 1, 2
OUTLINE = (32, 24, 32); SKIN = (248, 184, 136)
TYPES = {
    #           kind   size sw sh  level speed aggro  name           palette (c1,c2,c3)
    'man':    (K_NPC,  1, 2, 2, 0, 0, 0, 'Villager',  [OUTLINE, SKIN, (64, 152, 72)]),
    'woman':  (K_NPC,  1, 2, 2, 0, 0, 0, 'Villager',  [OUTLINE, SKIN, (200, 56, 64)]),
    'elder':  (K_NPC,  1, 2, 2, 0, 0, 0, 'Elder',     [OUTLINE, SKIN, (232, 232, 240)]),
    'horse':  (K_NPC,  1, 4, 2, 0, 0, 0, 'Comet',     [(40, 24, 16), (152, 88, 40), (240, 208, 120)]),
    'elexa':  (K_NPC,  1, 2, 2, 0, 0, 0, 'Elexa',     [(24, 32, 112), SKIN, (64, 184, 176)]),
    'wren':   (K_NPC,  1, 2, 2, 0, 0, 0, 'Wren',      [(32, 24, 32), SKIN, (72, 152, 72)]),
    'child':  (K_NPC,  1, 2, 2, 0, 1, 0, 'Child',     [OUTLINE, SKIN, (72, 120, 232)]),
    'slime':  (K_MOB,  1, 2, 1, 1, 0, 0, 'Slime',     [(16, 56, 32), (88, 200, 88), (216, 248, 200)]),
    'wolf':   (K_MOB,  1, 2, 1, 3, 1, 1, 'Wolf',      [(32, 32, 48), (128, 128, 144), (224, 224, 232)]),
    'goblin': (K_MOB,  1, 2, 2, 5, 0, 1, 'Goblin',    [(32, 24, 24), (120, 168, 64), (136, 88, 48)]),
    'troll':  (K_MOB,  2, 4, 2, 25, 0, 1, 'Hill Troll', [(32, 32, 24), (128, 136, 80), (120, 96, 72)]),
    'skeleton': (K_MOB, 1, 2, 2, 4, 0, 1, 'Skeleton', [(32, 32, 48), (232, 224, 200), (216, 72, 48)]),
    'bat':    (K_MOB,  1, 2, 1, 3, 1, 1, 'Bat',       [(24, 16, 40), (104, 72, 152), (248, 72, 72)]),
    'wight':  (K_MOB,  2, 4, 2, 99, 0, 0, 'Wight', [(24, 16, 40), (96, 88, 136), (200, 232, 255)]),
    'aurelie': (K_NPC, 1, 2, 2, 0, 0, 0, 'Aurelie',  [(72, 48, 32), SKIN, (240, 232, 208)]),
    'hydra':  (K_MOB,  2, 4, 2, 99, 0, 0, 'Fen Hydra', [(16, 40, 32), (72, 150, 90), (240, 220, 80)]),
    'hydrahead': (K_MOB, 1, 2, 2, 99, 0, 0, 'Hydra Head', [(4, 12, 10), (96, 184, 104), (250, 214, 70)]),
    'ship':   (K_NPC,  1, 4, 2, 0, 0, 0, 'Gull\'s Wager', [(32, 24, 32), (152, 96, 48), (248, 200, 64)]),
    'seaserpent': (K_MOB, 1, 2, 2, 99, 0, 0, 'Sea Serpent', [(4, 12, 20), (60, 150, 190), (250, 240, 150)]),
    'corvin': (K_MOB,  1, 2, 2, 99, 0, 0, 'Corvin',  [(32, 24, 32), (248, 184, 136), (72, 152, 72)]),
    'golem':  (K_MOB,  2, 4, 2, 99, 0, 0, 'Iron Golem', [(24, 24, 32), (140, 148, 164), (240, 150, 60)]),
    'bramble': (K_NPC, 1, 2, 2, 0, 0, 0, 'Bramble',  [OUTLINE, SKIN, (88, 140, 64)]),
    'vesper': (K_MOB,  1, 2, 2, 99, 0, 0, 'Vesper',   [(24, 16, 32), (236, 220, 214), (136, 80, 184)]),
    'snowwolf': (K_MOB, 1, 2, 1, 16, 1, 1, 'Snow Wolf', [(40, 56, 88), (216, 232, 248), (120, 168, 232)]),
    'icebat': (K_MOB,  1, 2, 1, 15, 1, 1, 'Ice Bat',   [(16, 32, 72), (120, 200, 240), (255, 255, 255)]),
    'frostwyrm': (K_MOB, 2, 4, 2, 99, 0, 0, 'Frost Wyrm', [(16, 32, 72), (120, 190, 240), (255, 255, 255)]),
    'ysolde': (K_NPC,  1, 2, 2, 0, 0, 0, 'Ysolde',   [(32, 24, 32), SKIN, (200, 64, 48)]),
    'harpy':  (K_MOB,  1, 2, 1, 22, 1, 1, 'Harpy',    [(40, 24, 72), (244, 240, 250), (248, 200, 64)]),
    'cultist': (K_MOB, 1, 2, 2, 24, 0, 1, 'Cultist',  [(16, 8, 24), (232, 200, 180), (96, 40, 120)]),
    'malachor': (K_MOB, 1, 2, 2, 99, 0, 0, 'Malachor', [(16, 8, 24), (232, 200, 180), (176, 24, 40)]),
    'nocthar1': (K_MOB, 2, 4, 2, 99, 0, 0, 'Nocthar', [(8, 4, 16), (88, 56, 136), (240, 200, 80)]),
    'nocthar2': (K_MOB, 2, 4, 2, 99, 0, 0, 'Nocthar', [(8, 4, 16), (120, 32, 80), (250, 120, 60)]),
    'nocthar3': (K_MOB, 2, 4, 2, 99, 0, 0, 'Nocthar', [(0, 0, 8), (200, 200, 232), (255, 255, 255)]),
    'lady':   (K_NPC,  1, 2, 2, 0, 0, 0, 'Lady',     [(24, 48, 112), (240, 232, 224), (120, 200, 255)]),
    'greenknight': (K_MOB, 1, 2, 2, 99, 0, 0, 'Green Knight', [(8, 24, 16), (200, 220, 190), (40, 150, 80)]),
    'kraken': (K_MOB,  2, 4, 2, 99, 0, 0, 'Kraken',   [(24, 8, 40), (140, 70, 170), (250, 200, 240)]),
    'ancientwyrm': (K_MOB, 2, 4, 2, 99, 0, 0, 'Elder Wyrm', [(40, 24, 8), (230, 190, 70), (255, 250, 200)]),
    'morrow': (K_MOB,  2, 4, 2, 99, 0, 0, 'Black Moon', [(0, 0, 8), (60, 60, 100), (240, 240, 255)]),
    'mummy':  (K_MOB,  1, 2, 2, 6, 0, 1, 'Mummy',    [(48, 32, 24), (232, 216, 176), (200, 64, 48)]),
    'scarab': (K_MOB,  1, 2, 1, 5, 1, 1, 'Scarab',   [(8, 24, 32), (40, 160, 168), (248, 200, 64)]),
    'ankhar': (K_MOB,  2, 4, 2, 99, 0, 0, 'Sand King', [(40, 24, 8), (232, 196, 80), (80, 200, 216)]),
    'guildmaster': (K_MOB, 1, 2, 2, 99, 0, 0, 'Guildmaster', [(24, 16, 24), (232, 176, 136), (176, 32, 48)]),
}
CHEST_PAL = [OUTLINE, (168, 104, 48), (248, 200, 64)]
PLATE_PAL = [(0, 0, 0), (255, 255, 255), (232, 48, 48)]

def type_frames(name):
    if name in ('man', 'woman', 'elder', 'child', 'goblin'): return humanoid(name)
    if name == 'aurelie': return humanoid('cleric')
    if name == 'wren': return humanoid('ranger')
    if name == 'elexa': return humanoid('wizard')
    if name == 'horse': return [_pad(f, 32, 32) for f in horse_frames()] * 2
    if name == 'slime': return frames_simple(SLIME, 16, 16)
    if name == 'wolf': return frames_simple(WOLF, 16, 16)
    if name == 'troll': return troll_frames()
    if name == 'skeleton': return [_pad(f, 16, 32) for f in skeleton_frames()] * 2
    if name == 'bat': return [_pad(f, 16, 16) for f in bat_frames()] * 2
    if name == 'wight': return [_pad(f, 32, 32) for f in wight_frames()] * 2
    if name == 'corvin': return humanoid('man')
    if name == 'ship': return [_pad(ship_actor_frame(), 32, 32)] * 4
    if name == 'seaserpent': return [_pad(f, 16, 16) for f in hydrahead_frames()] * 2
    if name == 'hydra': return [_pad(f, 32, 32) for f in hydra_frames()] * 2
    if name == 'hydrahead': return [_pad(f, 16, 16) for f in hydrahead_frames()] * 2
    if name == 'water': return [water_frame()]
    if name == 'golem': return [_pad(f, 32, 32) for f in golem_frames()] * 2
    if name == 'bramble': return humanoid('elder')
    if name == 'vesper': return humanoid('necro')
    if name == 'snowwolf': return frames_simple(WOLF, 16, 16)
    if name == 'icebat': return [_pad(f, 16, 16) for f in bat_frames()] * 2
    if name == 'frostwyrm': return wyrm_frames() * 2
    if name == 'ysolde': return humanoid('woman')
    if name == 'harpy': return [_pad(f, 16, 16) for f in bat_frames()] * 2
    if name == 'cultist': return humanoid('man')
    if name == 'malachor': return humanoid('cleric')
    if name == 'nocthar1': return [_pad(f, 32, 32) for f in wight_frames()] * 2
    if name == 'nocthar2': return [_pad(f, 32, 32) for f in golem_frames()] * 2
    if name == 'nocthar3': return wyrm_frames() * 2
    if name == 'lady': return humanoid('cleric')
    if name == 'greenknight': return humanoid('man')
    if name == 'kraken': return [_pad(f, 32, 32) for f in hydra_frames()] * 2
    if name == 'ancientwyrm': return wyrm_frames() * 2
    if name == 'morrow': return [_pad(f, 32, 32) for f in golem_frames()] * 2
    if name == 'mummy': return [_pad(f, 16, 32) for f in skeleton_frames()] * 2
    if name == 'scarab': return [_pad(f, 16, 16) for f in bat_frames()] * 2
    if name == 'ankhar': return [_pad(f, 32, 32) for f in wight_frames()] * 2
    if name == 'guildmaster': return humanoid('man')
    if name == 'crack': return [crack_frame()]
    if name == 'door': return [door_frame(False)]
    if name == 'bdoor': return [door_frame(True)]
    raise ValueError(name)

DOOR_SIZE = (4, 3)           # sprites wide x high (8x16 each)
def type_tiles(name):
    if name in ('door', 'bdoor', 'crack', 'water'): return grid_tiles(type_frames(name)[0], *DOOR_SIZE)
    kind, size, sw, sh, *_ = TYPES[name]
    return b''.join(grid_tiles(f, sw, sh) for f in type_frames(name))

def chest_tiles():
    return b''.join(grid_tiles(f, 2, 1) for f in frames_simple(CHEST, 16, 16)[:2])

# ------------------------------------------------------------------ level plates
DIG = {
'0': ["111", "101", "101", "101", "111"], '1': ["010", "110", "010", "010", "111"],
'2': ["111", "001", "111", "100", "111"], '3': ["111", "001", "111", "001", "111"],
'4': ["101", "101", "111", "001", "001"], '5': ["111", "100", "111", "001", "111"],
'6': ["111", "100", "111", "101", "111"], '7': ["111", "001", "010", "010", "010"],
'8': ["111", "101", "111", "101", "111"], '9': ["111", "101", "111", "001", "111"],
'L': ["100", "100", "100", "100", "111"],
}
SKULL = ["..111..", ".11111.", "1100011", "1100011", ".11111.", "..1.1..", "..111.."]

def plate_tiles():
    """index 0 = skull, 1..99 = level. Each entry: two 8x8 tiles (left, right) = 32 bytes."""
    out = bytearray()
    for lvl in range(100):
        img = np.zeros((8, 16), np.uint8)
        if lvl == 0:
            for y, r in enumerate(SKULL):
                for x, ch in enumerate(r):
                    if ch == '1': img[y, 4 + x] = 3
                    elif 1 <= x <= 5 and 0 < y < 6: img[y, 4 + x] = 2
            # outline
        else:
            s = 'L' + str(lvl)
            x0 = (16 - (len(s) * 4 - 1)) // 2
            for i, ch in enumerate(s):
                for y, r in enumerate(DIG[ch]):
                    for x, b in enumerate(r):
                        if b == '1': img[1 + y, x0 + i * 4 + x] = 3 if ch == 'L' else 2
        # black outline around everything
        m = img > 0; o = np.zeros_like(m)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o |= np.roll(np.roll(m, dy, 0), dx, 1)
        img[o & ~m] = 1
        for half in (0, 1):
            out += tile2bpp(img[:, half * 8:half * 8 + 8])
    return bytes(out)

# ------------------------------------------------------------------ dialog
def wrap(text, width=18, lines=2):
    """'|' forces a new page. Returns a C string with \\n between lines and \\f between pages."""
    pages = []
    for para in text.split('|'):
        words = para.split(); cur = []; ln = ''
        for w in words:
            if not ln: ln = w
            elif len(ln) + 1 + len(w) <= width: ln += ' ' + w
            else: cur.append(ln); ln = w
        if ln: cur.append(ln)
        for k in range(0, len(cur), lines):
            pages.append('\n'.join(cur[k:k + lines]))
    s = '\f'.join(pages)
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\f', '\\f')

DIALOG = [
    # 0 Tomas
    "Heading out, Caelum? Wolves prowl the east road, so don't go alone.|A hunter camps in Thornwood, on the west road. Find her first.|Walk into a beast to fight it. Hit one from behind and you strike first! And if a skull floats over its head... run.",
    # 1 Mara
    "My grandpa swore the third well in Aldrenhold sings at night.|Silly old man... right?",
    # 2 Aldous
    "Seventeen years old today, Caelum. I remember the night the star fell.|There are things I must tell you about that night. Soon, lad. Soon.",
    # 3 Brother Ivo (heals the party after this)
    "Bless you, child. Kneel a moment and rest...|There. You are all healed. Go with the light.",
    # 4 Garth
    "Fish aren't biting today.|We fishers have an old saying: a blade sleeps where the lake keeps the stone.|Never did figure out what it means.",
    # 5 Pip
    "Bet you can't find the treasure behind Old Hessa's house!|It's the one by the south road. Don't tell her I told you!",
    # 6 empty chest
    "The chest is empty.",
    # 7 inn traveller
    "I came up from Port Halloway. Roads are crawling with wolves now.|They say the Hollowroot Barrow is sealed tight. A lantern lights the way inside, if you can get in.",
    # 8 kid in the store
    "Mama won't buy me a Phoenix Down. She says they're for heroes!",
    # 9 sister of the chapel
    "Brother Ivo can mend any hurt, so long as you still draw breath.|Save your journey at the crystal in the square.",
    # 10-13 Wren's recruit scene, 14 Wren before it
    "Wren: Easy. Don't startle the deer. You're Caelum, from Brightwater, aren't you?",
    "Wren: I watched a star fall on your village, seventeen years ago. I've followed its light ever since. It led me to you.",
    "Wren: The Umbral Choir hunts you now. You'll want a bow at your back. Mine, if you'll have it.",
    "Wren joined your party!",
    "Wren: Come closer. I won't bite.",
    # 15 door, 16 boss door, 17 unlocked, 18 Wight intro, 19 Wight defeated
    "A heavy door, barred by a small lock. It needs a Small Key.",
    "A great gate sealed with a huge lock. Only the Boss Key will open it.",
    "The lock clicks open.",
    "A chill seeps up through the stones...|The Barrow Wight rises from its tomb, eyes burning blue!",
    "The Wight crumbles to dust. Where it stood, a golden disc glows: the first Sun Sigil!|One seal is restored. Five more remain...",
    # 20-23 Elexa's recruit scene
    "Elexa: Visitors never climb this far. You are the boy from Brightwater, aren't you? The one the falling star chose.",
    "Elexa: I have charted the black moon for years. It grows closer each night. The old records say seven stood against it once... and I am meant to be one of them.",
    "Elexa: My staff and my spells are yours, Caelum. Let us see what waits beyond the Vale.",
    "Elexa joined your party!",
    # 24-26 Hob the rancher (before the Wight, the gift, after the gift)
    "Name's Hob. That's Comet in the paddock, the fastest colt in the Vale. He lets only a true hero ride him. Come back when you've done something worth singing about.",
    "A light rose out of the Barrow last night, and Comet hasn't stopped stamping since. He's chosen you, Caelum. Take him!|Press B on the open road to mount up. But mind: horses won't enter forests or dungeons.",
    "Ride safe! Comet hates thick forest, so keep to the roads and meadows.|They say a healer waits at Saint Ivo's Abbey, up the north-east road past the crossroads.",
    # 27 Dara, 28 the kid, 29 the old man, 30 Comet
    "The Tower of Glass? Take the north road from the crossroads. Elexa lives up there with her books and her stars. Never comes down!",
    "Hob's horse bit me once. Don't tell him I said so!",
    "My grandfather always said the old barn keeps more than hay. Look behind it, where the fence ends.",
    "Comet snorts and watches you closely.",
    # 31-34 Sunken Bell Mines
    "The rock here is cracked all through, as if a good blow would split it. You have nothing to hit it with.",
    "You swing the Pickaxe. The cracked wall shatters!",
    "The ground shakes. The Iron Golem lurches to life, furnace-eyes burning orange!",
    "The Golem collapses into scrap. In its furnace glows the second Sun Sigil!|Two seals restored. Four remain...",
    # 35-38 Aurelie's recruit scene at Saint Ivo's Abbey
    "Aurelie: Peace, traveler. You carry the dawn on your hand, don't you? Brother Ivo wrote of a boy the sky marked.",
    "Aurelie: The Choir is breaking the seals. I feel each one crack like a bell. I cannot hide behind these walls while the light fails.",
    "Aurelie: Let me walk with you, Caelum. I will tend your wounds and pray for dawn.",
    "Aurelie joined your party!",
    # 39-44 Port Halloway
    "Welcome to Port Halloway! The Gull's Wager is laid up in the harbor, but her captain has gone missing. No ship leaves until he's found.",
    "The tide's been wrong since the sky went dark. At night the fen water floods the old temple's lower halls.",
    "A smuggler's cache lies on a sandbar off the coast, north of here. You'd need a boat... or wings.",
    "The jailer talks in his sleep. Something about a thief called Corvin who can open any lock in the harbor!",
    "Brother Ivo's bell in Brightwater rings by itself when a seal breaks. It rang twice this winter.",
    "Hob at Meadowmere breeds good horses. Ask him about the old barn: it keeps more than hay.",
    # 45-47 Mirelight Fen Temple
    "Cold, deep water fills the passage. Perhaps a switch somewhere in the temple drains it.",
    "The marsh water heaves. Three serpent heads rise from the mire: the Fen Hydra!",
    "The last head sinks into the muck. In the temple's heart glows the third Sun Sigil!|Three seals restored. Three remain...",
    # 48-49 a hero is called away (compulsory event after the Fen Hydra)
    "Wren: A rider from the Thornwood lodge just caught me on the road. The wolves are hunting in packs, and they're burning our camps. I have to go, Caelum.|Wren: Don't look like that. Find me at any inn when you can. I'll tell you everything. I'm sorry.",
    "Elexa: The black moon moved tonight. Not an inch... a whole hand's breadth. My charts were wrong, and I must see them again before it's too late.|Elexa: I'm going home to the Tower, Caelum. Find me at any inn. I'll tell you what I find. Stay safe.",
    # 50-51 the missing hero explains herself at an inn
    "Wren: You made it! The lodge was overrun, so I tracked the pack's den. They answered to something: a Choir whistle, the kind that carries underground. I burned it out. There were seven bells in the den, Caelum. Seven.",
    "Elexa: Caelum! I redrew the sky from the Tower roof. The black moon doesn't drift: it is being pulled, one seal at a time. The seals are the bells, and the sixth ring is somewhere none of us have looked. I will tell you where when I know.",
    # 52 the Gull's Wager
    "Captain Maro: The Hydra's dead and the fen is draining? Then the harbor's yours, hero. The Gull's Wager is yours too. I never could keep her off the sandbars anyhow!|You can sail the sea. Step ashore on any beach, and press A on the ship to board again.",
    # 53-55 Corvin's jail break
    "A voice behind the door: Psst! Hero! Yes, you, the one who tackled me on the jetty. Nice form. I still owe you a purse and an apology...|The jailer is snoring on his stool. The key hangs a stride away.",
    "Corvin: Name's Corvin. I'd have robbed a sunrise if it held still. But I heard what you did to that Hydra. The sky's falling, isn't it? Count me in, hero. Gold isn't much use under a black sun.",
    "Corvin joined your party!",
    # 56-58 Corvin robs the party in Port Halloway
    "A hooded man slams into you on the jetty road. 'Sorry, friend!' He's gone in a blink. You pat your purse... it is much lighter!",
    "Corvin: Nothing personal, hero! A harbor's a hungry place.|He bolts for the docks, but you're quicker. He spins around, blades out!",
    "Guard: Ha! Caught him red-handed. Half of Halloway's missing purses are his. Your coin, travelers, with the harbor's thanks.|The guards haul the thief off toward the jail, grinning all the way.",
    # 59-65 Oasis of Kesh and the Sand King
    "Kesh elder: Few ships find us. Beneath the dunes lies the Tomb of the Sand King, Ankhar, who bound the fourth Sun Sigil with his own crown. The sand there moves when you step wrong. Watch the plates.",
    "Ankhar: Who wakes the Sand King? A thousand years I held the light... and now a child of the star comes to take it?|The tomb walls rumble. His eyes flare gold!",
    "The Sand King crumbles into dust, and the fourth Sun Sigil rises from his crown, warm as a living ember.|Sun Sigil IV is yours!",
    "Kesh trader: The Coral Bazaar is mostly empty these days. The Choir's ships scare off the caravans. But the sand rats here make fine armor if you can catch one!",
    "Kesh child: A man in a black cloak keeps staring at the old salt warehouse on the east side. My mum says it belongs to the Thieves' Guild. Don't tell anyone I said so!",
    "Kesh guard: Mind the scorpions on the dunes, and the mummies in the tomb. They only wake for strangers. You look like strangers.",
    "Kesh woman: The fourth sigil sleeps under the sand. People who go down rarely come back with their shoes.",
    # 66-69 Corvin's quest
    "Corvin: Hold on. That door. See the knot mark, the three-lace knot? That's the Thieves' Guild. This is the vault I was framed for, hero. They said I emptied it. I never even saw inside.|He picks the lock in half a breath. 'Come on. Let's see who really did.'",
    "Guildmaster Slade: Corvin. You came back to your own funeral. The vault was always empty, boy. I emptied it myself and hung it on you.|Now the sigil-hunter has seen it all too. No loose ends!",
    "Slade crumples. Corvin kneels by the strongbox, hands steady for once.|Corvin: Whisper. My master's blade, and the Shadowpelt he promised me. They were here all along. Thank you, hero. For this, I'd rob a sunrise twice.",
    "Corvin: The Guild is finished here. And I have my name back. Lead on!",
    "The hooded vault door is shut. Nobody's home... or so it seems.",
    # 71-75 Bramble (the Old Grove), 76-78 Vesper
    "A broad man in a coat of moss and bark steps out from between two oaks, a gnarled staff on his shoulder.|Bramble: Easy. I felt the sky cough, little star. The grove has been whispering your name for a week.",
    "Bramble: Something black is eating the roots of the world. The oaks say a boy with a Sun Sigil can stop it. I say a boy needs a big friend who can turn into a bear.|He grins. 'I wasn't joking about the bear.'",
    "Bramble: The grove will keep. The world might not. Lead on, Caelum.",
    "Bramble joined your party!",
    "Bramble: Pack's full? Then I'll wait where there's a hearth and a bed. Find me at an inn.",
    "Vesper: Did you think the Choir would just hand you the Sigil? I am the Seventh Voice, hero. I will sing you into the dark.|She raises a hand, and the dead rise to answer her!",
    "Vesper falls to one knee, her song broken. She does not beg. She only laughs, dryly.|Vesper: Then the Choir was lying. It always lies. ... Go. I'll find you, hero. Not for mercy. For revenge on the ones who sent me.",
    "Vesper: Told you I'd find you. The Choir's cast me out, so I'm yours for now. Do try not to die, hero. I'd hate to lose my revenge to a skeleton.",
    # 79-81 Ysolde (Wyrmcrest), 82-83 ice blocks, 84-85 the Frost Wyrm, 86-93 Frostlands folk
    "A tall woman in scaled armor drops from the rooftop, a long lance in her hands, a wyrmling hissing on her shoulder.|Ysolde: You're the one with the star in his chest. The peaks have been shouting about you for days.",
    "Ysolde: My kin guarded the Wyrmfang Lance for a thousand years, waiting for the Sigils to ring again. I'm done waiting. I leap higher than any wyrm, hero, and I hit harder when I land.|She plants the lance. 'Take me with you.'",
    "Ysolde joined your party! If your party is full, she will wait for you at the nearest inn.",
    "A block of ice seals the passage. Something hot could melt it.",
    "The Fire Rod flares. The ice block hisses into steam and the way is open!",
    "Frost Wyrm: ...WHO... WAKES... THE WINTER?|The great wyrm uncoils from the ice, breath like a blizzard!",
    "The Frost Wyrm shatters into snow, and the fifth Sun Sigil rises from its heart, brighter than the dying sun.|Sun Sigil V is yours! Far above, an engine hum answers: the airship Skylark has been waiting for you.",
    "Hearthholm elder: The Frostspire has stood empty since the first Sigil war. Something stirs in it now. The floors are glass ice. Slide in, and mind what stops you.",
    "Hearthholm trader: Only cloaks sell here. A Fire Rod would fetch ten caravans, and one lies buried in the Spire.",
    "Hearthholm child: A lady in black walks through the Spire ice like air. Dad says she's a Choir witch.",
    "Hearthholm guard: Snow wolves on the road, ice bats in the Spire. They hate fire.",
    "Hearthholm woman: Wyrmcrest lies north. A dragoon there has never lost a duel.",
    "Wyrmcrest hunter: Wyrms come down every winter. Lady Ysolde drives them back with her lance.",
    "Wyrmcrest smith: I forged that lance tip myself, from a real wyrm's tooth.",
    "Wyrmcrest elder: A hero with a star in his heart, and eight to follow him. The old songs say the sixth Sigil is no stone at all.",
    # 94 the Frozen Grove
    "A hush falls over the frozen grove. Far ahead, a staff taps on the ice.|One of your friends stops, head tilted, listening to the wind.",
    # 95-98 Aerie, 99-100 Malachor
    "Aerie elder: Few have walked these clouds since the Sigils were bound. The Sanctum of Winds hangs above us. Its gusts push the careless where they never meant to go.",
    "Aerie monk: Wing Boots lie in the Sanctum, we say. Without them the broken floors are a long fall.",
    "Aerie monk: The Hierophant Malachor came by air three nights ago. He bowed to the Sanctum like a man going home.",
    "Aerie monk: Hold the sky open and the Choir cannot close it. Fly well, little star.",
    "Malachor: At last. The boy with the sixth Sigil in his chest, and so many friends to carry him.|He lifts his hands. The wind answers like a choir!",
    "Malachor sinks to his knees, laughing through a split lip.|Malachor: You still don't see. The sixth Sigil was never in a shrine. It beats in YOUR chest, Caelum. The Choir does not want it broken... it wants you alive when the moon closes. The Citadel awaits.",
    # 101-110 Eclipse Citadel
    "A shadow of a fallen foe peels off the black stones, hungrier and bolder than before!",
    "The shadow dissolves into smoke. Somewhere above, a heavy door grinds open.",
    "Nocthar: Little star. A thousand years I waited for the sixth Sigil to walk to me on its own legs.|The Hollow King rises from his throne, and the light in the room bends toward him.",
    "Nocthar: You burn... but you cannot burn forever! Behold the Long Eclipse!|His body splits like a shell, and something vaster steps out.",
    "The party's bond blazes. Nocthar shatters, and the sun's first light spears through the Citadel windows.",
    "Morrow slides from the sun. Light floods Solmara, and every Sigil bell rings at once. Brightwater's chapel rises from its ashes.",
    "The eight heroes stand together on the balcony of the broken Citadel and watch the world turn gold again.",
    "LEGEND OF CAELUM|A fan game made with love, designed by its creator and built with AI assistance. Thank you for playing!",
    "Nocthar: NO... THE LIGHT... IT WAS NEVER MINE TO TAKE...|His last form lifts the whole Citadel in a final scream.",
    "THE END",
    # 111-135 Excalibur, superbosses, companion quests, rumours
    "A woman of water and light rises beside a stone with a sword sunk to the hilt.|Lady of the Lake: Five pearls, gathered where no tool is idle. You have walked the whole world for them, Caelum.",
    "Lady of the Lake: The blade sleeps for one who can stand against a guard that never fell. Meet the Green Knight, whose skull-plate has turned a thousand heroes away!",
    "The Green Knight crashes to his knees, and the Lady smiles. Caelum's hand closes on the hilt. The stone sighs, and Excalibur comes free in a flare of white.|Excalibur and the Sunforged Plate are yours!",
    "Wren: A hunter's cairn lies here, from a life before this one. I knew its owner, Caelum. I think I WAS her.|A shade of that old hunt steps out of the dunes. 'Prove the bow is yours.'",
    "The shade bows and fades. Wren lifts a bow that glows like falling stars.|Starfall Bow is yours!",
    "Elexa: This frost-glass lamp... I lit it once, in another life. The Staff of Aeons was never lost, only waiting.|The lamp flares, and a spectre of her old master rises!",
    "The spectre smiles and kneels. Elexa takes up a staff that hums with the sky.|The Staff of Aeons and the Archmage Vestments are yours!",
    "Aurelie: These monastery bells... I rang them, long ago. My mace waits where the last bell fell.|A pale guardian rings the bell and rises to test her.",
    "The guardian's bell falls silent. Aurelie lifts the golden mace.|Dawnbringer is yours!",
    "Ysolde: My kin kept a lance that could pierce a dragon's heart. I swore never to lift it again... until now.|She takes the Wyrmfang Lance, steadier than ever.",
    "Ysolde: The Ancient Wyrm sleeps above Wyrmcrest's last road. Its scales make the finest mail in the world.|The Wyrmfang Lance is yours! Seek the Wyrmcrest summit.",
    "Bramble: The roots remember. A heartwood bough fell here the night the world dimmed.|The old grove stirs, and something wooden and furious uncoils.",
    "The treant sinks into the roots. Bramble lifts a staff grown from a living branch.|Heartwood Staff is yours!",
    "Vesper: The Choir buried my scythe here the day they sent me away. I hear it humming under the ice.|A restless wraith of her old cult claws up from the ice.",
    "The wraith dissolves. Vesper hefts the scythe and grins like a blade.|Soulreaver is yours!",
    "The summit shakes. Rock and snow slide away, and the Ancient Wyrm lifts its crowned head.|Ancient Wyrm: ...LITTLE FLAMES... YOU CLIMB TO MY MOUNTAIN...",
    "The Ancient Wyrm folds its wings and bows, its scales dimming to rest. A glittering mail lies in its nest.",
    "Something vast rises beneath the ship. Eight eyes and a hundred arms close around the hull!|The Kraken has come for the Gull's Wager!",
    "The Kraken sinks back into the dark, and the sea goes still.",
    "Kesh woman: They say pearls hide where a tool is needed: a cracked wall, a gap, an ice block, a sun beam. Five in all, and a lake to give them to.",
    "Hearthholm guard: A sailor sold me a lantern oil that burns through fog. Fog west of the Saltmarch coast, he said, hiding an island nobody has mapped.",
    "Aerie monk: The great casters hide one last spell in a book. A single villager always knows where.",
    "Wyrmcrest hunter: The Ancient Wyrm sleeps on the last road north of the village. Fools go to wake it. Wise folk send others.",
    "Wyrmcrest smith: A dragon's knight hoards nothing but grudges. Lady Ysolde carries hers in her lance.",
    "The Black Moon: ...YOU DEFEATED THE HOLLOW KING, AND NOW YOU BRING YOUR WHOLE STORY BACK TO ME?|Morrow's shadow tears loose from the sky: the ninth fight!",
    "The Black Moon splinters into silver dust. The world is quiet, and the stars come out, one by one. THE TRUE END.",
    "The Lantern burns with a steady blue flame. Fog fears it.",
    "Race master: Ride Comet from here to the finish flag before the sand runs out, and the Gale Bow is yours.",
    "GO!",
    "You crossed the line in time! The race master hands over the Gale Bow.",
    "Too slow! The race master shrugs: 'Try again, rider.'",
    "Angler: Hold A when the float dips. Catch three and I'll give you my lucky charm.",
    "Arena master: Ten tiers of glory! Win them all and take Titan's Cleaver and the Aegis.",
    "Gambler: A hand of Runestones for 20 GP? Match the moon.s rune three times and the Moonweave Robe is yours.",
    "Woman: They say a sage hid a tome of falling stars past Meadowmere's farthest fence. Only a wizard could read it.",
    "Sailor: Deep in Thornwood, where the path gives up, a tome of dawn waits. A cleric could raise a whole army with it.",
    "Elder: The Frozen Grove keeps a tome of the wild in its last clearing. Only a druid can hear it.",
    "Old fisher: Beyond Kesh's farthest dune lies a dusk-black tome. Necromancers would pay in blood for it.",
    "A hidden tome!\nThe Nova Tome: a\fwizard can learn\nSupernova from it.",
    "A hidden tome!\nThe Dawn Tome: a\fcleric can learn\nResurrection from it.",
    "A hidden tome!\nThe Wild Tome: a\fdruid can learn\nWrath of the Wild.",
    "A hidden tome!\nThe Dusk Tome: a\fnecromancer can learn\nEclipse from it."
]
ITEMS = ['Potion', 'Ether', 'Phoenix Dn']
CHESTS = [  # (gp, item, count, text)
    (100, 0xFF, 0, "Found 100 GP!"),
    (50, 0, 1, "Found 50 GP and a Potion!"),
    (0, 1, 1, "Found an Ether!"),
    (80, 0, 2, "Found 80 GP and 2 Potions!"),
    (0, 0xF0, 1, "Found a Small Key!"),
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),
    (60, 0, 2, "Found 60 GP and 2 Potions!"),
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."),
    (0, 0xF0, 1, "Found a Small Key!"),
    (0, 1, 2, "Found 2 Ethers!"),
    (0, 0xF3, 1, "Found the Boss Key!"),
    (0, 27, 1, "Found an Iron Shield!"),
    (250, 2, 1, "Found 250 GP and a Phoenix Down!"),
    (150, 0xFF, 0, "Found 150 GP tucked behind the barn!"),
    # Sunken Bell Mines
    (0, 0xF0, 1, "Found a Small Key!"),                                      # 14
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),         # 15
    (300, 2, 1, "Found 300 GP and a Phoenix Down!"),                         # 16
    (40, 0, 2, "Found 40 GP and 2 Potions!"),                                # 17
    (0, 0xF0, 1, "Found a Small Key!"),                                      # 18
    (0, 0xF4, 1, "Found the Pickaxe! Press A on a cracked wall to break it."),   # 19
    (0, 1, 2, "Found 2 Ethers!"),                                            # 20
    (120, 0, 3, "Found 120 GP and 3 Potions!"),                              # 21
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."), # 22
    (0, 0xF0, 1, "Found a Small Key!"),                                      # 23
    (0, 0xF3, 1, "Found the Boss Key!"),                                     # 24
    (200, 1, 1, "Found 200 GP and an Ether!"),                               # 25
    (0, 29, 1, "Found an Iron Helm!"),                                       # 26
    (150, 2, 2, "Found 150 GP and 2 Phoenix Downs!"),                        # 27
    (0, 34, 1, "Found Hard Leather armor on the island!"),                   # 28
    (90, 0, 3, "Found 90 GP and 3 Potions washed up on the shore!"),         # 29
    (400, 2, 2, "Found 400 GP and 2 Phoenix Downs in the smuggler's cache!"), # 30
    (0, 30, 1, "Found a Wizard Hat under the jetty!"),                       # 31
    # Mirelight Fen Temple
    (0, 0xF0, 1, "Found a Small Key!"),                                      # 32
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),         # 33
    (70, 0, 2, "Found 70 GP and 2 Potions!"),                                # 34
    (0, 1, 2, "Found 2 Ethers!"),                                            # 35
    (0, 0xF5, 1, "Found the Grapple Hook! Step on a hook ring to swing across."),   # 36
    (0, 0xF0, 1, "Found a Small Key!"),                                      # 37
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."), # 38
    (0, 0xF3, 1, "Found the Boss Key!"),                                     # 39
    (160, 0, 3, "Found 160 GP and 3 Potions!"),                              # 40
    (0, 25, 1, "Found a Flanged Mace!"),                                     # 41
    (300, 2, 2, "Found 300 GP and 2 Phoenix Downs!"),                        # 42
    # Tomb of the Sand King
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),         # 43
    (80, 0, 3, "Found 80 GP and 3 Potions!"),                                # 44
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."), # 45
    (0, 1, 2, "Found 2 Ethers!"),                                            # 46
    (0, 42, 1, "Found the Mirror Shield! Sun beams can't hurt you now."),    # 47
    (200, 1, 2, "Found 200 GP and 2 Ethers!"),                               # 48
    (0, 0xF3, 1, "Found the Boss Key!"),                                     # 49
    (180, 0, 4, "Found 180 GP and 4 Potions!"),                              # 50
    (0, 2, 2, "Found 2 Phoenix Downs!"),                                     # 51
    (500, 2, 3, "Found 500 GP and 3 Phoenix Downs in the Sand King's hoard!"),   # 52
    (0, 36, 1, "Found Bronze Plate armor!"),                                 # 53
    (120, 1, 2, "Found 120 GP and 2 Ethers!"),                               # 54
    (350, 2, 2, "Found 350 GP and 2 Phoenix Downs washed up on the island!"),   # 55
    (0, 40, 1, "Found Whisper! Corvin's old master carried it."),             # 56
    (600, 0, 0, "Found 600 GP in the strongbox!"),                           # 57
    (0, 41, 1, "Found the Shadowpelt! Soft as night, lighter than air."),    # 58
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),         # 59
    (260, 0, 3, "Found 260 GP and 3 Potions!"),                              # 60
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."), # 61
    (0, 1, 3, "Found 3 Ethers!"),                                            # 62
    (0, 0xF6, 1, "Found the Fire Rod! Press A on an ice block to melt it."), # 63
    (0, 0xFF, 0, ""),                                                        # 64
    (300, 2, 2, "Found 300 GP and 2 Phoenix Downs!"),                        # 65
    (0, 0xFF, 0, ""), (0, 0xFF, 0, ""), (0, 0xFF, 0, ""),                    # 66-68
    (0, 0xF3, 1, "Found the Boss Key!"),                                     # 69
    (380, 1, 2, "Found 380 GP and 2 Ethers!"),                               # 70
    (220, 0, 5, "Found 220 GP and 5 Potions!"),                              # 71
    (0, 2, 3, "Found 3 Phoenix Downs!"),                                     # 72
    (1200, 2, 3, "Found 1200 GP and 3 Phoenix Downs in the Wyrm's hoard!"),  # 73
    (0, 0xFF, 0, ""), (0, 0xFF, 0, ""), (0, 0xFF, 0, ""),                    # 74-76
    (0, 36, 1, "Found Bronze Plate armor!"),                                 # 77
    (180, 1, 2, "Found 180 GP and 2 Ethers in a snowdrift!"),                # 78
    (200, 2, 1, "Found 200 GP and a Phoenix Down!"),                         # 79
    (0, 0xFF, 0, ""), (0, 0xFF, 0, ""), (0, 0xFF, 0, ""),                    # 80-82
    (400, 2, 1, "Found 400 GP and a Phoenix Down on a drifting islet!"),     # 83
    (0, 1, 3, "Found 3 Ethers tucked in the clouds!"),                       # 84
    (250, 0, 5, "Found 250 GP and 5 Potions!"),                              # 85
    (0, 2, 2, "Found 2 Phoenix Downs!"),                                     # 86
    (500, 1, 2, "Found 500 GP and 2 Ethers!"),                               # 87
    (0, 0xFF, 0, ""),                                                        # 88
    (0, 0xFF, 0, ""),                                                        # 89
    (0, 0xFF, 0, ""),                                                        # 90
    (0, 0xFF, 0, ""),                                                        # 91
    (0, 0xFF, 0, ""),                                                        # 92
    (0, 0xFF, 0, ""),                                                        # 93
    (0, 0xFF, 0, ""),                                                        # 94
    (0, 0xFF, 0, ""),                                                        # 95
    (0, 0xFF, 0, ""),                                                        # 96
    (0, 0xFF, 0, ""),                                                        # 97
    (0, 0xFF, 0, ""),                                                        # 98
    (0, 0xFF, 0, ""),                                                        # 99
    (0, 0xFF, 0, ""),                                                        # 100
    (0, 0xFF, 0, ""),                                                        # 101
    (0, 0xFF, 0, ""),                                                        # 102
    (0, 0xFF, 0, ""),                                                        # 103
    (0, 0xFF, 0, ""),                                                        # 104
    (0, 0xFF, 0, ""),                                                        # 105
    (0, 0xFF, 0, ""),                                                        # 106
    (0, 0xFF, 0, ""),                                                        # 107
    (0, 0xFF, 0, ""),                                                        # 108
    (0, 0xFF, 0, ""),                                                        # 109
    (0, 0xFF, 0, ""),                                                        # 110
    (0, 0xFF, 0, ""),                                                        # 111
    (0, 0xF1, 1, "Found the Dungeon Map! Press SELECT to read it."),         # 112
    (420, 0, 4, "Found 420 GP and 4 Potions!"),                              # 113
    (0, 0xF2, 1, "Found the Compass! Chests and the boss show on the map."), # 114
    (0, 1, 3, "Found 3 Ethers!"),                                            # 115
    (0, 0xF7, 1, "Found the Wing Boots! Step onto a gap ring to leap across."),  # 116
    (600, 2, 2, "Found 600 GP and 2 Phoenix Downs!"),                        # 117
    (0, 0xF3, 1, "Found the Boss Key!"),                                     # 118
    (700, 1, 3, "Found 700 GP and 3 Ethers!"),                               # 119
    (2000, 2, 4, "Found 2000 GP and 4 Phoenix Downs in the Hierophant's cache!"),  # 120
    (0, 2, 5, "Found 5 Phoenix Downs!"),                                     # 121
    (0, 0xFF, 0, ""),                                                        # 122 (unused)
    (3000, 2, 5, "Found 3000 GP and 5 Phoenix Downs in a shadow cache!"),    # 123
    (0, 1, 5, "Found 5 Ethers!"),                                            # 124
    (1500, 0, 5, "Found 1500 GP and 5 Potions!"),                            # 125
    (0, 2, 5, "Found 5 Phoenix Downs!"),                                     # 126
    (2500, 1, 5, "Found 2500 GP and 5 Ethers on the Citadel stair!"),        # 127
]
CHEST_FIX = {
    94: (0, 0xF8, 1, "Found a Lake Pearl behind the cracked wall!"),
    95: (0, 0xF9, 1, "Found a Lake Pearl where the sun beam fell!"),
    103: (0, 0xFA, 1, "Found a Lake Pearl in the melted ice!"),
    104: (0, 0xFB, 1, "Found a Lake Pearl past the wind gap!"),
    105: (0, 0xFC, 1, "Found the fifth Lake Pearl on Mistmere Isle!"),
    106: (0, 0xFD, 1, "Found the Lantern! Its flame cuts through fog."),
    107: (150, 1, 2, "Found 150 GP and 2 Ethers at the bottom of the well!"),
    108: (300, 2, 1, "Found 300 GP and a Phoenix Down behind a barrel!"),
    109: (250, 0, 4, "Found 250 GP and 4 Potions under the bridge!"),
    110: (0, 50, 1, "Found Wyrmscale mail in the Ancient Wyrm's nest!"),
    111: (500, 1, 3, "Found 500 GP and 3 Ethers in a bell loft!"),
    122: (400, 2, 2, "Found 400 GP and 2 Phoenix Downs under the pier!"),
}
for _k, _v in CHEST_FIX.items(): CHESTS[_k] = _v
ENEMY_ID = {'slime': 0, 'wolf': 1, 'goblin': 2, 'troll': 3, 'skeleton': 4, 'bat': 5, 'wight': 6, 'golem': 7, 'hydra': 8, 'hydrahead': 8, 'seaserpent': 9, 'corvin': 10, 'mummy': 11, 'scarab': 12, 'ankhar': 13, 'guildmaster': 14, 'vesper': 15, 'snowwolf': 16, 'icebat': 17, 'frostwyrm': 18, 'harpy': 19, 'cultist': 20, 'malachor': 21, 'nocthar1': 22, 'nocthar2': 23, 'nocthar3': 24, 'greenknight': 25, 'kraken': 26, 'ancientwyrm': 27, 'morrow': 28}
HIDE_FLAG = {'wren': 0, 'elexa': 5, 'horse': 6, 'aurelie': 7, 'bramble': 36, 'ysolde': 37}      # NPC types that vanish once this story flag is set (ST_WREN = 0)
