"""Mirelight Fen Temple (v0.6d): four mossy floors, water cubes that plug tunnels until a floor plate drains them,
brass hook rings (Grapple Hook) across a pit, and the Fen Hydra.
Gate ids: small-key doors 66-68, boss door 74, water groups 96-98 (a lever flips the bit; bit set = drained)."""
from dungeon import Dungeon, warp, mobs, TEMPLE_OW
from build_assets import T_PLATE, T_HOOK

HOOK = 21          # story bit: Grapple Hook found

def fen(name, rects, stairs, marks=()):
    return Dungeon(name, rects, stairs, area='fen', marks=marks)

def lever(m, u, v, group):
    m.event(u, v, {'type': 'wlever', 'flag': group, 'off': 'WATER RISES', 'on': 'WATER DRAINS'})

def floor1():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 16), (1, 13, 4, 20),            # west tunnel and the plate room
             (23, 16, 26, 16), (27, 13, 30, 19),        # east tunnel and the chest room
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = fen('MIRELIGHT B1', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(17, TEMPLE_OW[0], TEMPLE_OW[1], 2))
    m.stairs_event([(15, 29), (16, 29)], warp(20, 15, 3, 0))
    m.start = (15, 3, 0)
    lever(m, 2, 14, 96)
    m.spawn('water', 15, 22, data=96, radius=0, near=False)
    m.spawn('door', 15, 24, data=66, radius=0, near=False)
    m.spawn('chest', 29, 18, data=32, radius=0, near=False)      # small key
    m.spawn('chest', 29, 14, data=33, radius=0, near=False)      # map
    m.spawn('chest', 20, 14, data=34, radius=0, near=False)
    mobs(m, [('slime', 12, 15, 2), ('slime', 19, 18, 2), ('bat', 15, 14, 3), ('slime', 11, 19, 1), ('bat', 28, 16, 2)])
    return m

def floor2():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12),
             (8, 13, 23, 19),                           # hall A
             (8, 23, 23, 26), (12, 27, 19, 29),         # hall B across the pit, and the stair room
             (4, 16, 7, 16), (1, 13, 3, 19),            # west tunnel and the plate room
             (24, 16, 26, 16), (27, 13, 30, 19)]        # east tunnel (flooded) and the Grapple Hook room
    m = fen('MIRELIGHT B2', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(2, 14, T_PLATE), (15, 19, T_HOOK), (15, 23, T_HOOK)])
    m.stairs_event([(15, 2), (16, 2)], warp(19, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(21, 15, 3, 0))
    m.start = (15, 3, 0)
    lever(m, 2, 14, 97)
    m.event(15, 19, {'type': 'gate', 'flag': HOOK, 'map': 20, 'u': 15, 'v': 24, 'dir': 2, 'text': 'NEED GRAPPLE HOOK'})
    m.event(15, 23, {'type': 'gate', 'flag': HOOK, 'map': 20, 'u': 15, 'v': 18, 'dir': 0, 'text': 'NEED GRAPPLE HOOK'})
    m.spawn('water', 25, 16, data=97, radius=0, near=False)
    m.spawn('chest', 29, 18, data=36, radius=0, near=False)      # Grapple Hook
    m.spawn('chest', 29, 14, data=35, radius=0, near=False)
    m.spawn('crystal', 17, 16, data=0, radius=0, near=False)     # rest point
    mobs(m, [('slime', 10, 15, 2), ('goblin', 20, 17, 2), ('bat', 14, 6, 3), ('goblin', 10, 25, 2), ('slime', 21, 24, 2), ('bat', 16, 25, 3)])
    return m

def floor3():
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20),
             (5, 16, 8, 16), (1, 13, 4, 20),            # west: compass
             (23, 16, 26, 16), (27, 13, 30, 19),        # east (flooded): boss key
             (20, 5, 23, 5), (24, 2, 29, 8),            # north-east nook with the plate
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = fen('MIRELIGHT B3', rects, [(15, 2), (16, 2), (15, 29), (16, 29)], [(28, 3, T_PLATE)])
    m.stairs_event([(15, 2), (16, 2)], warp(20, 15, 28, 2))
    m.stairs_event([(15, 29), (16, 29)], warp(22, 15, 3, 0))
    m.start = (15, 3, 0)
    lever(m, 28, 3, 98)
    m.spawn('water', 25, 16, data=98, radius=0, near=False)
    m.spawn('door', 15, 23, data=67, radius=0, near=False)
    m.spawn('chest', 11, 19, data=37, radius=0, near=False)      # small key
    m.spawn('chest', 2, 19, data=38, radius=0, near=False)       # compass
    m.spawn('chest', 29, 18, data=39, radius=0, near=False)      # boss key
    m.spawn('chest', 28, 7, data=40, radius=0, near=False)
    mobs(m, [('goblin', 12, 15, 2), ('skeleton', 19, 18, 2), ('goblin', 11, 19, 1), ('skeleton', 21, 14, 1), ('goblin', 5, 15, 1), ('skeleton', 27, 6, 1)])
    return m

def floor4():
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = fen('MIRELIGHT B4', rects, [(15, 2), (16, 2)])
    m.stairs_event([(15, 2), (16, 2)], warp(21, 15, 28, 2))
    m.start = (15, 3, 0)
    m.spawn('bdoor', 15, 12, data=74, radius=0, near=False)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 15, 27, data=41, radius=0, near=False)
    m.spawn('chest', 17, 5, data=42, radius=0, near=False)
    m.spawn('hydra', 14, 20, radius=0, near=False)
    return m
