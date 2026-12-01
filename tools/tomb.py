"""Tomb of the Sand King (v0.6g): five sandstone floors on the Sunsea Isles.
Pressure plates (floor plates, each flips a group of sand blocks), hidden collapsing floor tiles that drop you a
level, the Mirror Shield, beam gates on B4 that only a shield-bearer can cross, and Sand King Ankhar.
Gate ids: boss door 75, sand-block groups 99-103 (a plate flips the bit; bit set = cleared)."""
from dungeon import Dungeon, warp, mobs, TOMB_OW
from build_assets import T_PLATE

MIRROR = 33          # story bit: Mirror Shield found

def tomb(name, rects, stairs, marks=()):
    return Dungeon(name, rects, stairs, area='tomb', marks=marks)

def plate(m, u, v, group):
    m.event(u, v, {'type': 'wlever', 'flag': group, 'off': 'SAND FILLS IN', 'on': 'SAND DRAINS'})

def trapdoors(m, cells, to_map):
    """hidden collapsing sand: step here and you fall to the level below (one shared event id)"""
    eid = m.event(cells[0][0], cells[0][1], warp(to_map, 15, 3, 0))
    for (u, v) in cells[1:]: m.logic[u, v] = (m.logic[u, v] & 0x0F) | (eid << 4)

def floor1():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 16), (1, 13, 4, 20),             # west tunnel and the plate room
             (23, 16, 26, 16), (27, 13, 30, 19),         # east tunnel and the chest room
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = tomb('SANDKING B1', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(28, TOMB_OW[0], TOMB_OW[1], 2))
    m.stairs_event([(15, 29), (16, 29)], warp(24, 15, 3, 0))
    m.start = (15, 3, 0)
    plate(m, 2, 14, 99)
    m.spawn('water', 15, 22, data=99, radius=0, near=False)
    m.spawn('chest', 29, 18, data=43, radius=0, near=False)      # map
    m.spawn('chest', 29, 14, data=44, radius=0, near=False)
    mobs(m, [('scarab', 12, 15, 2), ('scarab', 19, 18, 2), ('mummy', 15, 14, 3), ('scarab', 11, 19, 1), ('mummy', 28, 16, 2)])
    return m

def floor2():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (8, 13, 23, 20),
             (4, 16, 7, 16), (1, 13, 3, 19),             # west: the compass room and its plate
             (24, 16, 26, 16), (27, 13, 30, 19),
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = tomb('SANDKING B2', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(23, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(25, 15, 3, 0))
    m.start = (15, 3, 0)
    plate(m, 2, 14, 100)
    m.spawn('water', 15, 22, data=100, radius=0, near=False)
    # the floor of the great hall is rotten: these cells collapse to B3 (safe path: rows 14 and 19)
    trapdoors(m, [(11, 16), (14, 16), (17, 16), (20, 16), (12, 18), (18, 18)], 25)
    m.event(15, 13, {'type': 'sign', 'text': 'THE SAND SHIFTS HERE'})
    m.spawn('chest', 2, 19, data=45, radius=0, near=False)       # compass
    m.spawn('chest', 29, 18, data=46, radius=0, near=False)
    m.spawn('crystal', 17, 14, data=0, radius=0, near=False)     # rest point
    mobs(m, [('mummy', 10, 14, 2), ('scarab', 21, 19, 2), ('scarab', 9, 19, 1), ('mummy', 28, 15, 1), ('scarab', 13, 27, 2), ('mummy', 18, 27, 2)])
    return m

def floor3():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 16), (1, 13, 4, 20),             # west: the plate room
             (23, 16, 26, 16), (27, 13, 30, 19),         # east (blocked by sand): the Mirror Shield
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = tomb('SANDKING B3', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(24, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(26, 15, 3, 0))
    m.start = (15, 3, 0)
    plate(m, 2, 14, 101)
    m.spawn('water', 25, 16, data=101, radius=0, near=False)
    trapdoors(m, [(12, 17), (19, 17)], 26)                       # more rotten floor: these drop to B4
    m.spawn('chest', 29, 18, data=47, radius=0, near=False)      # MIRROR SHIELD
    m.spawn('chest', 29, 14, data=48, radius=0, near=False)
    mobs(m, [('mummy', 12, 15, 2), ('scarab', 19, 18, 2), ('mummy', 11, 19, 1), ('scarab', 21, 14, 1), ('mummy', 3, 16, 1), ('scarab', 28, 16, 1)])
    return m

def floor4():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12),
             (8, 13, 23, 19),                            # hall A
             (8, 23, 23, 26), (12, 27, 19, 29),          # hall B across the beams, and the stair room
             (4, 16, 7, 16), (1, 13, 3, 19),             # west tunnel and the plate room
             (24, 16, 26, 16), (27, 13, 30, 19)]         # east tunnel (blocked by sand): the boss key
    m = tomb('SANDKING B4', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE), (15, 19, T_PLATE), (15, 23, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(25, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(27, 15, 3, 0))
    m.start = (15, 3, 0)
    plate(m, 2, 14, 102)
    m.event(15, 19, {'type': 'gate', 'flag': MIRROR, 'map': 26, 'u': 15, 'v': 24, 'dir': 2, 'text': 'SUN BEAM BLOCKS WAY'})
    m.event(15, 23, {'type': 'gate', 'flag': MIRROR, 'map': 26, 'u': 15, 'v': 18, 'dir': 0, 'text': 'SUN BEAM BLOCKS WAY'})
    m.spawn('water', 25, 16, data=102, radius=0, near=False)
    m.spawn('chest', 29, 18, data=49, radius=0, near=False)      # boss key
    m.spawn('chest', 29, 14, data=50, radius=0, near=False)
    m.spawn('chest', 2, 19, data=51, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, [('mummy', 10, 15, 2), ('scarab', 20, 17, 2), ('scarab', 14, 6, 2), ('mummy', 10, 25, 2), ('scarab', 21, 24, 2), ('mummy', 16, 25, 2)])
    return m

def floor5():
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = tomb('SANDKING B5', rects, [(15, 2), (16, 2)])
    m.stairs_event([(15, 2), (16, 2)], warp(26, 15, 28, 2))
    m.start = (15, 3, 0)
    m.spawn('bdoor', 15, 12, data=75, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 15, 27, data=53, radius=0, near=False)
    m.spawn('chest', 17, 5, data=52, radius=0, near=False)
    m.spawn('chest', 9, 27, data=54, radius=0, near=False)
    m.spawn('ankhar', 14, 20, radius=0, near=False)
    return m
