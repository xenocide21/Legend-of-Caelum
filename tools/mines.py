"""Sunken Bell Mines (v0.6): four floors of brown rock, mine rails, cracked walls (Pickaxe) and the Iron Golem.
Gate ids (chest_flags bits): small-key doors 64-71 / 80-87, boss door 72, cracked walls 88-95."""
from dungeon import Dungeon, warp, mobs, MINE_OW

def mine(name, rects, stairs, rails=()):
    return Dungeon(name, rects, stairs, area='mine', rails=rails)

def rail_line(u0, v0, u1, v1):
    out = []
    if u0 == u1:
        for v in range(min(v0, v1), max(v0, v1) + 1): out.append((u0, v, 'v'))
    else:
        for u in range(min(u0, u1), max(u0, u1) + 1): out.append((u, v0, 'u'))
    return out

def floor1():
    rects = [(12, 2, 19, 8),             # entrance hall
             (15, 9, 16, 12),            # corridor south
             (9, 13, 22, 20),            # the great cavern
             (5, 16, 8, 16), (1, 12, 4, 21),    # west tunnel and room (small key)
             (23, 16, 26, 16), (27, 12, 30, 21),  # east tunnel and room (map)
             (15, 21, 15, 24),           # tunnel with the locked door
             (11, 25, 20, 29),           # stair room
             (7, 5, 11, 5), (3, 2, 6, 9)]  # tunnel into a walled-off closet
    rails = rail_line(9, 17, 22, 17)
    m = mine('SUNKEN MINES B1', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], rails)
    m.stairs_event([(15, 2), (16, 2)], warp(1, MINE_OW[0], MINE_OW[1], 2))
    m.stairs_event([(15, 29), (16, 29)], warp(13, 15, 3, 0))
    m.start = (15, 3, 0)
    m.spawn('door', 15, 22, data=80, radius=0, near=False)
    m.spawn('crack', 7, 5, data=88, radius=0, near=False)
    m.spawn('chest', 2, 20, data=14, radius=0, near=False)        # small key
    m.spawn('chest', 29, 20, data=15, radius=0, near=False)       # dungeon map
    m.spawn('chest', 4, 3, data=16, radius=0, near=False)         # closet treasure (needs the Pickaxe)
    m.spawn('chest', 21, 14, data=17, radius=0, near=False)
    mobs(m, [('goblin', 12, 15, 2), ('goblin', 19, 19, 2), ('bat', 15, 14, 3), ('goblin', 14, 19, 1), ('bat', 28, 15, 2)])
    return m

def floor2():
    rects = [(12, 2, 19, 8),             # arrival hall
             (15, 9, 16, 12),            # corridor
             (8, 13, 23, 21),            # mine hall
             (4, 16, 7, 16), (1, 13, 3, 20),     # west tunnel (locked) and the Pickaxe room
             (24, 16, 26, 16), (27, 13, 30, 19),  # east tunnel and key room
             (15, 22, 15, 25),           # tunnel with the cracked wall
             (11, 26, 20, 29)]           # stair room
    rails = rail_line(8, 14, 23, 14) + rail_line(8, 20, 23, 20) + rail_line(12, 15, 12, 19)
    m = mine('SUNKEN MINES B2', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], rails)
    m.stairs_event([(15, 2), (16, 2)], warp(12, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(14, 15, 3, 0))
    m.start = (15, 3, 0)
    m.spawn('door', 5, 16, data=81, radius=0, near=False)
    m.spawn('crack', 15, 23, data=89, radius=0, near=False)
    m.spawn('chest', 29, 18, data=18, radius=0, near=False)       # small key
    m.spawn('chest', 2, 19, data=19, radius=0, near=False)        # Pickaxe
    m.spawn('chest', 22, 15, data=20, radius=0, near=False)
    m.spawn('chest', 9, 19, data=21, radius=0, near=False)
    m.spawn('crystal', 17, 17, data=0, radius=0, near=False)      # rest point
    mobs(m, [('skeleton', 10, 16, 2), ('bat', 14, 6, 3), ('skeleton', 20, 19, 2), ('bat', 18, 5, 3), ('skeleton', 28, 15, 1)])
    return m

def floor3():
    rects = [(12, 2, 19, 8),             # arrival hall
             (8, 5, 11, 5), (3, 3, 7, 9),        # compass room
             (20, 5, 23, 5), (24, 2, 29, 9),     # boss key room (behind a cracked wall)
             (15, 9, 16, 12),
             (9, 13, 14, 22),            # west platform (lever, goblins)
             (19, 13, 23, 22),           # east platform, across the chasm (cart only)
             (16, 16, 17, 17),           # a lonely island in the chasm (cart only)
             (21, 23, 21, 26),           # tunnel with the locked door
             (16, 27, 25, 29)]           # stair room
    rails = rail_line(9, 17, 23, 17)
    m = mine('SUNKEN MINES B3', rects, [(15, 2), (16, 2), (20, 29), (21, 29)], rails)
    m.stairs_event([(15, 2), (16, 2)], warp(13, 15, 28, 2))
    m.stairs_event([(20, 29), (21, 29)], warp(15, 15, 3, 0))
    m.start = (15, 3, 0)
    m.spawn('crack', 22, 5, data=90, radius=0, near=False)
    m.spawn('door', 21, 24, data=82, radius=0, near=False)
    m.spawn('chest', 4, 8, data=22, radius=0, near=False)         # compass
    m.spawn('chest', 22, 14, data=23, radius=0, near=False)       # small key (east platform)
    m.spawn('chest', 28, 8, data=24, radius=0, near=False)        # boss key
    m.spawn('chest', 28, 3, data=25, radius=0, near=False)
    m.spawn('chest', 16, 17, data=28, radius=0, near=False)       # island treasure
    # the track: the west cart station goes east, or to the island once the lever is thrown
    NEVER = 63
    m.event(14, 17, {'type': 'cart', 'flag': 32, 'to': (20, 17), 'dir': 1, 'alt': (16, 16)})
    m.event(19, 17, {'type': 'cart', 'flag': NEVER, 'to': (13, 17), 'dir': 3, 'alt': (13, 17)})
    m.event(17, 16, {'type': 'cart', 'flag': NEVER, 'to': (13, 17), 'dir': 3, 'alt': (13, 17)})
    m.event(9, 21, {'type': 'lever', 'flag': 32, 'off': 'TRACK: EAST', 'on': 'TRACK: ISLE'})
    mobs(m, [('goblin', 12, 15, 2), ('skeleton', 11, 20, 2), ('goblin', 21, 15, 2), ('skeleton', 22, 20, 1),
             ('goblin', 5, 6, 1), ('skeleton', 26, 5, 1)])
    return m

def floor4():
    rects = [(12, 2, 19, 8),             # arrival hall with the rest point
             (15, 9, 15, 14),            # tunnel to the boss gate
             (8, 15, 23, 28)]            # the golem's foundry
    rails = rail_line(8, 22, 23, 22)
    m = mine('SUNKEN MINES B4', rects, [(15, 2), (16, 2)], rails)
    m.stairs_event([(15, 2), (16, 2)], warp(14, 20, 28, 2))
    m.start = (15, 3, 0)
    m.spawn('bdoor', 15, 12, data=73, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 15, 27, data=26, radius=0, near=False)       # boss treasure
    m.spawn('chest', 17, 5, data=27, radius=0, near=False)
    m.spawn('golem', 14, 20, radius=0, near=False)
    mobs(m, [('goblin', 10, 17, 1), ('goblin', 21, 17, 1)])
    return m
