"""Frostspire Citadel (v0.7c): Dungeon 5, six floors of blue frost stone.
Ice (logic bit 3) makes the hero slide until something stops him; ice blocks (the 'crack' cube, data 91-94) melt only
with the Fire Rod found on B3; Vesper is the mid-boss of B4; the Frost Wyrm waits on B6 behind the boss door (data 76).
No small keys; map / compass / boss key use story bits 73-75."""
from dungeon import Dungeon, warp, mobs, FROST_OW
from build_assets import T_ICE

def spire(name, rects, stairs, ice=()):
    m = Dungeon(name, rects, stairs, area='frost')
    for (u0, v0, u1, v1) in ice:
        for u in range(u0, u1 + 1):
            for v in range(v0, v1 + 1):
                if m.floor[u, v]:
                    m.T(u, v, T_ICE); m.logic[u, v] |= 8
    return m

def base(name, down_map, up_map, up_dest, ice, extra=()):
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 16), (1, 13, 4, 20),              # west tunnel (ice) and room
             (23, 16, 26, 16), (27, 13, 30, 19),          # east tunnel (ice) and room
             (15, 21, 15, 24), (11, 25, 20, 29)] + list(extra)
    m = spire(name, rects, [(15, 2), (16, 2), (15, 29), (16, 29)], ice)
    m.stairs_event([(15, 2), (16, 2)], up_dest)
    m.stairs_event([(15, 29), (16, 29)], warp(down_map, 15, 3, 0))
    m.start = (15, 3, 0)
    return m

def floor1():
    m = base('FROSTSPIRE B1', 35, 34, warp(31, 30, 11, 2), [(23, 16, 26, 16), (5, 16, 8, 16)])
    m.spawn('chest', 30, 16, data=59, radius=0, near=False)      # map: slide down the east tunnel and stop at the chest
    m.spawn('chest', 1, 16, data=60, radius=0, near=False)
    mobs(m, [('snowwolf', 12, 15, 2), ('snowwolf', 19, 18, 2), ('icebat', 15, 14, 3), ('icebat', 11, 19, 1)])
    return m

def floor2():
    m = base('FROSTSPIRE B2', 36, 34, warp(34, 15, 28, 2), [(23, 16, 26, 16), (5, 16, 8, 16), (15, 21, 15, 24)])
    m.spawn('chest', 30, 16, data=61, radius=0, near=False)      # compass
    m.spawn('chest', 1, 16, data=62, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, [('snowwolf', 11, 15, 2), ('icebat', 20, 17, 2), ('snowwolf', 12, 19, 1), ('icebat', 21, 14, 2), ('snowwolf', 15, 27, 2)])
    return m

def floor3():
    m = base('FROSTSPIRE B3', 37, 34, warp(35, 15, 28, 2), [(23, 16, 26, 16), (5, 16, 8, 16)])
    m.spawn('chest', 30, 16, data=63, radius=0, near=False)      # FIRE ROD
    m.spawn('chest', 1, 16, data=65, radius=0, near=False)
    m.spawn('crack', 15, 22, data=91, radius=0, near=False)      # an ice block across the south corridor
    mobs(m, [('snowwolf', 12, 15, 2), ('icebat', 19, 18, 2), ('icebat', 11, 19, 1), ('snowwolf', 21, 14, 1)])
    return m

def floor4():
    # the mid-boss floor: the hub is all ice, Vesper waits in the stair room
    m = base('FROSTSPIRE B4', 38, 34, warp(36, 15, 28, 2), [(9, 13, 22, 20), (23, 16, 26, 16), (5, 16, 8, 16)])
    m.spawn('chest', 30, 16, data=69, radius=0, near=False)     # boss key
    m.spawn('chest', 1, 16, data=70, radius=0, near=False)
    m.spawn('crack', 15, 22, data=92, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('vesper', 15, 27, radius=0, near=False)
    mobs(m, [('icebat', 12, 6, 2), ('snowwolf', 18, 6, 2)])
    return m

def floor5():
    m = base('FROSTSPIRE B5', 39, 34, warp(37, 15, 28, 2), [(15, 9, 16, 12), (23, 16, 26, 16), (5, 16, 8, 16), (15, 21, 15, 22)])
    m.spawn('chest', 30, 16, data=71, radius=0, near=False)
    m.spawn('chest', 1, 16, data=72, radius=0, near=False)
    m.spawn('crack', 15, 23, data=93, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, [('snowwolf', 11, 15, 2), ('icebat', 20, 17, 2), ('snowwolf', 12, 19, 1), ('icebat', 21, 14, 2), ('snowwolf', 14, 27, 2), ('icebat', 18, 27, 2)])
    return m

def floor6():
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = spire('FROSTSPIRE B6', rects, [(15, 2), (16, 2)], [(8, 15, 23, 19)])
    m.stairs_event([(15, 2), (16, 2)], warp(38, 15, 28, 2))
    m.start = (15, 3, 0)
    m.spawn('bdoor', 15, 12, data=76, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 17, 5, data=73, radius=0, near=False)
    m.spawn('chest', 9, 27, data=77, radius=0, near=False)
    m.spawn('frostwyrm', 14, 22, radius=0, near=False)
    return m
