"""Sanctum of Winds (v0.8a): Dungeon 6, five floors of pale marble on Skyreach.
Wind currents (event type 10, rails show the direction) shove the hero along; tunnels are two lanes wide, one blowing each way.
Wing Boots (B3) let you leap the gaps on B4; Hierophant Malachor waits on B5 behind the boss door (data 78).
No small keys; map / compass / boss key use story bits 89-91, Wing Boots 92."""
from dungeon import Dungeon, warp, mobs
from build_assets import T_HOOK

WINGS = 92

def sanct(name, rects, stairs, rails, marks=()):
    return Dungeon(name, rects, stairs, area='sanct', rails=rails, marks=marks)

def wind(m, cells, d):
    if not hasattr(m, '_wind'): m._wind = {}
    if d not in m._wind: m._wind[d] = m.event(cells[0][0], cells[0][1], {'type': 'wind', 'dir': d})
    for (u, v) in cells: m.logic[u, v] = (m.logic[u, v] & 0x0F) | (m._wind[d] << 4)

def tunnels():
    w_row16 = [(u, 16) for u in range(5, 9)]; w_row17 = [(u, 17) for u in range(5, 9)]
    e_row16 = [(u, 16) for u in range(23, 27)]; e_row17 = [(u, 17) for u in range(23, 27)]
    rails = [(u, v, 'u') for (u, v) in w_row16 + w_row17 + e_row16 + e_row17]
    return rails, (w_row16, w_row17, e_row16, e_row17)

def base(name, up_dest, down_map):
    rails, (w16, w17, e16, e17) = tunnels()
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 17), (1, 13, 4, 20), (23, 16, 26, 17), (27, 13, 30, 19),
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = sanct(name, rects, [(15, 2), (16, 2), (15, 29), (16, 29)], rails)
    m.stairs_event([(15, 2), (16, 2)], up_dest)
    m.stairs_event([(15, 29), (16, 29)], warp(down_map, 15, 3, 0))
    m.start = (15, 3, 0)
    wind(m, w16, 3); wind(m, w17, 1); wind(m, e16, 1); wind(m, e17, 3)       # row 16 blows out to the rooms, row 17 blows back to the hub
    return m

def floor1():
    m = base('SANCTUM B1', warp(41, 37, 22, 2), 44)
    m.spawn('chest', 30, 16, data=112, radius=0, near=False)
    m.spawn('chest', 1, 16, data=113, radius=0, near=False)
    mobs(m, [('harpy', 12, 15, 2), ('cultist', 19, 18, 2), ('harpy', 15, 14, 3), ('harpy', 11, 19, 1)])
    return m

def floor2():
    m = base('SANCTUM B2', warp(43, 15, 28, 2), 45)
    m.spawn('chest', 30, 16, data=114, radius=0, near=False)
    m.spawn('chest', 1, 16, data=115, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, [('cultist', 11, 15, 2), ('harpy', 20, 17, 2), ('cultist', 12, 19, 1), ('harpy', 21, 14, 2), ('harpy', 15, 27, 2)])
    return m

def floor3():
    m = base('SANCTUM B3', warp(44, 15, 28, 2), 46)
    m.spawn('chest', 30, 16, data=116, radius=0, near=False)     # WING BOOTS
    m.spawn('chest', 1, 16, data=117, radius=0, near=False)
    mobs(m, [('cultist', 12, 15, 2), ('harpy', 19, 18, 2), ('cultist', 11, 19, 1), ('harpy', 21, 14, 1)])
    return m

def floor4():
    rails, (w16, w17, e16, e17) = tunnels()
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (8, 13, 23, 19), (8, 23, 23, 26), (12, 27, 19, 29),
             (5, 16, 8, 17), (1, 13, 4, 20), (23, 16, 26, 17), (27, 13, 30, 19)]
    m = sanct('SANCTUM B4', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], rails, [(15, 19, T_HOOK), (15, 23, T_HOOK)])
    m.stairs_event([(15, 2), (16, 2)], warp(45, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(47, 15, 3, 0))
    m.start = (15, 3, 0)
    wind(m, w16, 3); wind(m, w17, 1); wind(m, e16, 1); wind(m, e17, 3)
    m.event(15, 19, {'type': 'gate', 'flag': WINGS, 'map': 46, 'u': 15, 'v': 24, 'dir': 2, 'text': 'NEED WING BOOTS'})
    m.event(15, 23, {'type': 'gate', 'flag': WINGS, 'map': 46, 'u': 15, 'v': 18, 'dir': 0, 'text': 'NEED WING BOOTS'})
    m.spawn('chest', 30, 16, data=118, radius=0, near=False)     # boss key
    m.spawn('chest', 1, 16, data=119, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, [('cultist', 10, 15, 2), ('harpy', 20, 17, 2), ('harpy', 14, 6, 2), ('cultist', 10, 25, 2), ('harpy', 21, 24, 2), ('cultist', 16, 25, 2)])
    return m

def floor5():
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = sanct('SANCTUM B5', rects, [(15, 2), (16, 2)], [])
    m.stairs_event([(15, 2), (16, 2)], warp(46, 15, 28, 2))
    m.start = (15, 3, 0)
    m.spawn('bdoor', 15, 12, data=78, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 17, 5, data=120, radius=0, near=False)
    m.spawn('chest', 9, 27, data=121, radius=0, near=False)
    m.spawn('malachor', 15, 21, radius=0, near=False)
    return m
