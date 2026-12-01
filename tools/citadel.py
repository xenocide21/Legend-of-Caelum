"""Eclipse Citadel (v0.9a): eight floors of black-violet stone lowered from the black moon. Floors 1-6 end in a shadow rematch of a
past boss (tougher, no Run) that blocks the 1-wide stair corridor; B4 and B7 hold the only rest crystals; B8 is Nocthar's throne
(three forms, then the ending). Story bits 94-99 mark the shadow bosses defeated; bit 101 = Nocthar defeated."""
from dungeon import Dungeon, warp, mobs
from build_assets import SC_TEXT, SC_FIGHT, SC_FLAG, SC_HEAL, SC_ENDING

def cit(name, rects, stairs):
    return Dungeon(name, rects, stairs, area='citadel')

def base(name, up_dest, down_map, boss, mobspec, crystal=False):
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 20), (5, 16, 8, 16), (1, 13, 4, 20), (23, 16, 26, 16), (27, 13, 30, 19),
             (15, 21, 15, 24), (11, 25, 20, 29)]
    m = cit(name, rects, [(15, 2), (16, 2), (15, 29), (16, 29)])
    m.stairs_event([(15, 2), (16, 2)], up_dest)
    m.stairs_event([(15, 29), (16, 29)], warp(down_map, 15, 3, 0))
    m.start = (15, 3, 0)
    if boss: m.spawn(boss, 15, 23, radius=0, near=False)
    if crystal: m.spawn('crystal', 17, 16, data=0, radius=0, near=False)
    mobs(m, mobspec)
    return m

CULT = [('cultist', 12, 15, 2), ('harpy', 19, 18, 2), ('cultist', 11, 19, 1), ('harpy', 21, 14, 1), ('cultist', 15, 14, 2)]

def floor1():
    m = base('CITADEL B1', warp(41, 32, 10, 2), 49, 'wight', CULT)
    m.spawn('chest', 29, 18, data=123, radius=0, near=False)
    return m

def floor2():
    m = base('CITADEL B2', warp(48, 15, 28, 2), 50, 'golem', CULT)
    m.spawn('chest', 2, 18, data=124, radius=0, near=False)
    return m

def floor3():
    return base('CITADEL B3', warp(49, 15, 28, 2), 51, 'hydra', CULT)

def floor4():
    m = base('CITADEL B4', warp(50, 15, 28, 2), 52, 'ankhar', CULT, crystal=True)      # rest point 1
    m.spawn('chest', 29, 18, data=125, radius=0, near=False)
    return m

def floor5():
    m = base('CITADEL B5', warp(51, 15, 28, 2), 53, 'frostwyrm', CULT)
    m.spawn('chest', 2, 18, data=126, radius=0, near=False)
    return m

def floor6():
    return base('CITADEL B6', warp(52, 15, 28, 2), 54, 'malachor', CULT)

def floor7():
    m = base('CITADEL B7', warp(53, 15, 28, 2), 55, None, [('cultist', 12, 15, 2), ('harpy', 19, 18, 2)], crystal=True)       # rest point 2
    m.spawn('chest', 29, 18, data=127, radius=0, near=False)
    return m

def floor8():
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = cit('CITADEL B8', rects, [(15, 2), (16, 2)])
    m.stairs_event([(15, 2), (16, 2)], warp(54, 15, 28, 2))
    m.start = (15, 3, 0)
    # Nocthar: three forms in a row, the party's light mends them between forms, then the ending
    ops = SC_TEXT(103) + SC_FIGHT(22) + SC_HEAL() + SC_TEXT(104) + SC_FIGHT(23) + SC_HEAL() + SC_TEXT(109) + SC_FIGHT(24) + SC_FLAG(101) + SC_ENDING()
    m.scene([(14, 17), (15, 17), (16, 17)], 101, ops)
    return m
