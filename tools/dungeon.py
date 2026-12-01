"""Hollowroot Barrow (v0.5b): three floors of cut-away isometric dungeon.

Floors are carved from rectangles (rooms + corridors) on a 32x32 diamond grid. Every blocked cell next to
floor becomes a stone cube prop: TALL (22 px) if it faces the viewer (floor on its SW or SE side), LOW (7 px)
if the floor is only behind it, so low walls never hide the hero. Everything else stays black void.
"""
import numpy as np
import build_assets as BA
from build_assets import MapDef, Canvas, centre, T_VOID, T_DSTONE, T_DSTAIR, T_RAILU, T_RAILV, T_PLATE, T_HOOK

N = 32
DFLOOR = [(20, 20, 36), (52, 52, 76), (76, 76, 104), (108, 108, 136)]
WALLP = [DFLOOR[2], (12, 12, 24), (104, 104, 144), (140, 140, 176)]       # 0 ground, 1 dark, 2 lit face, 3 top
FFLOOR = [(14, 26, 24), (36, 70, 62), (66, 108, 90), (112, 152, 124)]            # Mirelight Fen Temple: mossy teal stone
FWALLP = [FFLOOR[2], (8, 18, 18), (92, 134, 112), (138, 176, 142)]
MFLOOR = [(24, 16, 12), (72, 52, 38), (106, 80, 56), (150, 116, 80)]            # Sunken Bell Mines: brown rock
MWALLP = [MFLOOR[2], (14, 9, 7), (128, 98, 68), (170, 136, 96)]
TFLOOR = [(40, 28, 12), (140, 108, 56), (204, 164, 84), (244, 216, 140)]        # Tomb of the Sand King: sandstone
TWALLP = [TFLOOR[2], (24, 16, 6), (180, 140, 68), (236, 204, 124)]
IFLOOR = [(16, 28, 48), (56, 84, 124), (96, 132, 172), (152, 188, 220)]          # Frostspire Citadel: blue-grey frost stone
IWALLP = [IFLOOR[2], (8, 14, 28), (128, 164, 204), (214, 236, 250)]
ICEF = [(40, 80, 140), (120, 180, 230), (176, 220, 248), (240, 252, 255)]        # sliding ice
SFLOOR = [(48, 52, 92), (136, 144, 196), (200, 208, 236), (244, 246, 255)]         # Sanctum of Winds: pale marble
SWALLP = [SFLOOR[2], (20, 22, 52), (176, 184, 226), (232, 238, 255)]
CFLOOR = [(12, 8, 24), (40, 28, 64), (72, 52, 104), (120, 88, 152)]            # Eclipse Citadel: black-violet stone
CWALLP = [CFLOOR[2], (6, 4, 14), (100, 72, 140), (160, 120, 190)]
TALL, LOW = 22, 7

def wall_block(m, u, v, h):
    W = m.wallp
    cx, cy = centre(u, v, N)
    cv = Canvas(cx - 16, cy - 8 - h - 1, 32, 16 + h + 2)
    L = lambda p: (p[0] - cv.x0, p[1] - cv.y0)
    top = cv.mask([L((cx - 16, cy - h)), L((cx, cy - 8 - h)), L((cx + 15, cy - h)), L((cx, cy + 8 - h))])
    left = cv.mask([L((cx - 16, cy - h)), L((cx, cy + 8 - h)), L((cx, cy + 8)), L((cx - 16, cy))])
    right = cv.mask([L((cx, cy + 8 - h)), L((cx + 15, cy - h)), L((cx + 15, cy)), L((cx, cy + 8))])
    xs, ys = cv.grid()
    cv.put(left, W[2]); cv.put(right, W[1]); cv.put(top, W[3])
    brick = ((ys + cv.y0 - cy) % 7) == 0                       # mortar rows
    cv.put(left & brick, W[1])
    cv.put(left & (((xs + ((ys + cv.y0 - cy) // 7) * 5) % 8) == 0), W[1])
    cv.put(right & (((xs + ys) % 2) == 0), W[2])
    cv.put(right & brick, W[1])
    cv.put(top & (((xs + ys) % 3) == 0), W[2])
    for f in (left, right, top):
        cv.put(cv.outline_of(f), W[1])
    m.prop(cy, cv, [W])

class Dungeon(MapDef):
    def __init__(s, name, rects, stairs, area='dungeon', rails=(), marks=()):
        super().__init__(name, area, N, T_VOID, 4)
        s.wallp = MWALLP if area == 'mine' else FWALLP if area == 'fen' else TWALLP if area == 'tomb' else IWALLP if area == 'frost' else SWALLP if area == 'sanct' else CWALLP if area == 'citadel' else WALLP
        s.terr[:] = T_VOID
        s.floor = np.zeros((N, N), bool)
        for (u0, v0, u1, v1) in rects:
            s.floor[u0:u1 + 1, v0:v1 + 1] = True
        for u in range(N):
            for v in range(N):
                if s.floor[u, v]: s.T(u, v, T_DSTONE)
                else: s.solid(u, v)
        for (u, v) in stairs:
            s.T(u, v, T_DSTAIR)
        for (u, v, t) in marks: s.T(u, v, t)
        for (u, v, d) in rails:
            if s.floor[u, v]: s.T(u, v, T_RAILU if d == 'u' else T_RAILV)
        s.build_walls()

    def fl(s, u, v):
        return 0 <= u < N and 0 <= v < N and s.floor[u, v]

    def build_walls(s):
        for u in range(N):
            for v in range(N):
                if s.floor[u, v]: continue
                near = any(s.fl(u + a, v + b) for a in (-1, 0, 1) for b in (-1, 0, 1))
                if not near: continue
                front = (s.fl(u + 1, v) or s.fl(u, v - 1) or s.fl(u + 1, v - 1)) and not (s.fl(u - 1, v) or s.fl(u, v + 1))
                wall_block(s, u, v, TALL if front else LOW)

    def stairs_event(s, tiles, ev):
        eid = s.event(tiles[0][0], tiles[0][1], ev)
        for (u, v) in tiles[1:]:
            s.logic[u, v] = (s.logic[u, v] & 0x0F) | (eid << 4)

def warp(map_id, u, v, d): return {'type': 'warp', 'map': map_id, 'u': u, 'v': v, 'dir': d}

def mobs(m, spec):
    for typ, u, v, rad in spec: m.spawn(typ, u, v, radius=rad)

MINE_OW = (30, 47)
TEMPLE_OW = (22, 49)
FROST_OW = (32, 61)           # Frostlands: where the ship arrives from the Sunsea Isles
TOMB_OW = (50, 27)            # Sunsea Isles: tile in front of the pyramid
KESH_OW = (38, 33)            # Sunsea Isles: tile in front of the oasis town
BARROW_OW = (40, 37)          # overworld tile in front of the barrow mound

def floor1():
    rects = [(12, 2, 19, 8),            # entrance hall
             (15, 9, 16, 12),           # corridor north
             (10, 13, 21, 20),          # key room
             (20, 5, 23, 6),            # corridor east
             (24, 2, 28, 9),            # map room
             (15, 21, 15, 24),          # 1-wide corridor with the locked door
             (11, 25, 20, 29)]          # stair room
    m = Dungeon('HOLLOWROOT B1', rects, [(15, 2), (16, 2), (15, 29), (16, 29)])
    m.stairs_event([(15, 2), (16, 2)], warp(1, BARROW_OW[0], BARROW_OW[1], 2))
    m.stairs_event([(15, 29), (16, 29)], warp(8, 15, 3, 0))
    m.start = (15, 3, 0)
    m.spawn("door", 15, 22, data=64, radius=0, near=False)
    m.spawn('chest', 11, 19, data=4, radius=0, near=False)        # small key
    m.spawn('chest', 27, 8, data=5, radius=0, near=False)         # dungeon map
    m.spawn('chest', 27, 3, data=6, radius=0, near=False)         # potions
    mobs(m, [('skeleton', 13, 16, 2), ('skeleton', 18, 17, 2), ('bat', 15, 14, 3), ('bat', 25, 5, 2)])
    return m

def floor2():
    rects = [(12, 2, 19, 8),            # arrival hall
             (8, 5, 11, 5),             # corridor west
             (3, 2, 7, 9),              # compass room
             (15, 9, 16, 12),           # corridor north
             (8, 13, 23, 21),           # great hall
             (15, 22, 15, 25),          # 1-wide corridor with the locked door
             (11, 26, 20, 29)]          # stair room
    m = Dungeon('HOLLOWROOT B2', rects, [(15, 2), (16, 2), (15, 29), (16, 29)])
    m.stairs_event([(15, 2), (16, 2)], warp(7, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(9, 15, 3, 0))
    m.start = (15, 3, 0)
    m.spawn("door", 15, 23, data=65, radius=0, near=False)
    m.spawn('chest', 4, 8, data=7, radius=0, near=False)          # compass
    m.spawn('chest', 4, 3, data=9, radius=0, near=False)          # ethers
    m.spawn('chest', 22, 20, data=8, radius=0, near=False)        # small key
    m.spawn('crystal', 15, 17, data=0, radius=0, near=False)      # rest point
    mobs(m, [('bat', 14, 6, 3), ('bat', 18, 5, 3), ('skeleton', 5, 6, 1), ('skeleton', 11, 15, 2),
             ('skeleton', 19, 19, 2), ('bat', 12, 19, 3)])
    return m

def floor3():
    rects = [(12, 2, 19, 8),            # arrival hall
             (20, 5, 23, 6),            # corridor east
             (24, 2, 29, 9),            # boss key room
             (8, 5, 11, 5),             # corridor west
             (3, 3, 7, 9),              # treasure room
             (15, 9, 15, 14),           # 1-wide corridor to the boss door
             (8, 15, 23, 28)]           # boss hall
    m = Dungeon('HOLLOWROOT B3', rects, [(15, 2), (16, 2)])
    m.stairs_event([(15, 2), (16, 2)], warp(8, 15, 28, 2))
    m.start = (15, 3, 0)
    m.spawn("bdoor", 15, 12, data=72, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)       # rest point
    m.spawn('chest', 28, 8, data=10, radius=0, near=False)        # boss key
    m.spawn('chest', 4, 8, data=11, radius=0, near=False)         # iron shield
    m.spawn('chest', 15, 27, data=12, radius=0, near=False)       # boss treasure
    m.spawn('wight', 14, 21, radius=0, near=False)
    mobs(m, [('skeleton', 26, 4, 2), ('skeleton', 27, 7, 2), ('skeleton', 5, 5, 1), ('skeleton', 17, 6, 2)])
    return m
