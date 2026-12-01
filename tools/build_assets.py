#!/usr/bin/env python3
"""Legend of Caelum - asset builder (v0.1).

Draws every map (isometric 32x16 diamonds, the Elexa floor geometry), props,
the hero sprite, the font and the title screen, then converts them to GBC data:

  map image -> 8x8 cells -> per-cell palette pick -> deduped 2bpp tiles (with flips)
            -> 4x2-cell chunks (tile, attr, occ) -> chunk dictionary + chunk map
  plus a logic grid (1 byte per diamond: bit0 solid, high nibble event id)

Outputs C sources into src/gen/ (one file per ROM bank) and preview PNGs.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'src', 'gen'); PREV = os.path.join(ROOT, 'preview')
os.makedirs(GEN, exist_ok=True); os.makedirs(PREV, exist_ok=True)

import balance as BAL
VERSION = 'V1.1B'          # shown on the title screen: bump with every drop

# ============================================================== helpers
def c15(c):
    r, g, b = (round(v * 31 / 255) for v in c)
    return r | g << 5 | b << 10

def vhash(*arrs):
    a0 = np.asarray(arrs[0])
    v = np.full(a0.shape, 2166136261, np.uint64)
    for a in arrs:
        a = np.asarray(a).astype(np.int64) & 0xffffffff
        v = ((v ^ a.astype(np.uint64)) * np.uint64(16777619)) & np.uint64(0xffffffff)
    v ^= v >> np.uint64(13)
    v = (v * np.uint64(1274126177)) & np.uint64(0xffffffff)
    v ^= v >> np.uint64(16)
    return (v & np.uint64(0xffffff)).astype(np.float64) / float(1 << 24)

def shash(*a):
    return float(vhash(*[np.array([x]) for x in a])[0])

def value_noise(n, scale, seed):
    """smooth noise on an n x n grid, values 0..1"""
    g = int(n / scale) + 3
    rnd = vhash(np.arange(g)[:, None] + 0 * np.arange(g)[None, :], np.arange(g)[None, :] + 0 * np.arange(g)[:, None], seed)
    out = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            x, y = i / scale, j / scale
            x0, y0 = int(x), int(y); fx, fy = x - x0, y - y0
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
            a = rnd[x0, y0] * (1 - fx) + rnd[x0 + 1, y0] * fx
            b = rnd[x0, y0 + 1] * (1 - fx) + rnd[x0 + 1, y0 + 1] * fx
            out[i, j] = a * (1 - fy) + b * fy
    return out

def tile2bpp(t):
    out = bytearray()
    for row in t:
        lo = hi = 0
        for x, v in enumerate(row):
            lo |= (int(v) & 1) << (7 - x); hi |= ((int(v) >> 1) & 1) << (7 - x)
        out += bytes([lo, hi])
    return bytes(out)

def carray(name, data, per=16):
    s = f'const uint8_t {name}[{len(data)}] = {{\n'
    for i in range(0, len(data), per):
        s += '  ' + ','.join(f'0x{b:02X}' for b in data[i:i + per]) + ',\n'
    return s + '};\n'

# ============================================================== palettes
GRASS = [(24, 64, 40), (48, 120, 56), (96, 168, 72), (232, 216, 104)]
WATER = [(16, 40, 104), (40, 88, 176), (96, 152, 224), (216, 240, 248)]
STONE = [(66, 49, 33), (115, 90, 66), (148, 123, 99), (176, 150, 118)]         # Elexa floor
PATH = [(96, 64, 40), (152, 112, 72), (192, 152, 104), GRASS[1]]
SANDG = [(160, 128, 72), (208, 176, 112), (240, 216, 160), GRASS[1]]
SKYB = [(24, 32, 96), (56, 84, 176), (120, 156, 230), (236, 244, 255)]
SNOW = [(120, 136, 168), (200, 216, 236), (232, 242, 250), (255, 255, 255)]
SNOWP = [(104, 96, 96), (160, 144, 128), (200, 184, 160), (255, 255, 255)]
SANDW = [(208, 176, 112), (240, 216, 160), WATER[1], WATER[2]]
SHORE = [GRASS[0], GRASS[1], WATER[1], WATER[2]]
TREE = [GRASS[1], (16, 40, 32), (32, 96, 56), (88, 160, 80)]
MOUNT = [GRASS[1], (56, 48, 56), (136, 128, 120), (232, 232, 240)]
HOUSE = [GRASS[1], (64, 32, 24), (184, 64, 48), (232, 208, 152)]
BARN = [GRASS[1], (64, 32, 24), (120, 88, 64), (184, 64, 48)]       # brown roof, red walls (also fence wood)
UI = [(0, 0, 0), (24, 32, 88), (255, 255, 255), (248, 200, 48)]

# ============================================================== geometry
# diamond (u,v): centre X = 16(u+v)+16, Y = 8(u-v)+8n. u -> SE, v -> NE.
def lat(U, V, n):  # lattice corner point
    return (16.0 * (U + V), 8.0 * (U - V) + 8.0 * n)

def centre(u, v, n):
    return (16 * (u + v) + 16, 8 * (u - v) + 8 * n)

# ============================================================== terrain textures (return palette indices)
T_GRASS, T_STONE, T_PATH, T_WATER, T_SAND, T_FLOWERS, T_WOOD, T_RUG, T_VOID, T_MAT, T_DSTONE, T_DSTAIR, T_RAILU, T_RAILV, T_PLATE, T_HOOK, T_ICE = range(17)

VARIANTS = True
def tex(terr, lu, lv, U, V):
    var = ((U * 7 + V * 13) & 1) if VARIANTS else (U * 0)
    n = vhash(lu, lv, var + terr * 4)
    if terr == T_DSTAIR:   # steps: bands along u
        band = (lu // 4) % 2
        idx = np.where(band == 1, 3, 2)
        idx = np.where((lu % 4) == 0, 0, idx)
        idx = np.where((lu < 1) | (lv < 1) | (lu > 30) | (lv > 30), 0, idx)
        return idx
    if terr in (T_PLATE, T_HOOK):    # a floor plate (switch) or a brass hook ring set in the stone
        base = np.where(n < .7, 1, np.where(n < .9, 2, 0))
        r = np.hypot(lu - 15.5, lv - 15.5)
        if terr == T_PLATE:
            idx = np.where((abs(lu - 15.5) < 9) & (abs(lv - 15.5) < 9), 2, base)
            idx = np.where((abs(lu - 15.5) < 9) & (abs(lv - 15.5) < 9) & ((abs(lu - 15.5) > 7) | (abs(lv - 15.5) > 7)), 0, idx)
            idx = np.where((abs(lu - 15.5) < 4) & (abs(lv - 15.5) < 4), 3, idx)
        else:
            idx = np.where((r > 5) & (r < 9), 3, base)
            idx = np.where((r > 9) & (r < 10.5), 0, idx)
            idx = np.where(r < 3, 0, idx)
        return np.where((lu < 1) | (lv < 1), 0, idx)
    if terr in (T_RAILU, T_RAILV):   # mine track: two rails with wooden sleepers across, on the cave floor
        a, b = (lv, lu) if terr == T_RAILU else (lu, lv)         # a = across the track, b = along it
        idx = np.where(n < .7, 1, np.where(n < .9, 2, 0))
        idx = np.where(((b % 8) < 2) & (a > 5) & (a < 26), 2, idx)         # sleepers
        idx = np.where(((b % 8) == 0) & (a > 5) & (a < 26), 0, idx)
        idx = np.where(((a >= 9) & (a <= 10)) | ((a >= 21) & (a <= 22)), 3, idx)   # the rails
        idx = np.where(((a == 11) | (a == 23)) & (idx != 3), 0, idx)
        idx = np.where((lu < 1) | (lv < 1), 0, idx)
        return idx
    if terr in (T_STONE, T_DSTONE, T_ICE):   # Elexa's floor, verbatim rules
        base = (U ^ V) & 1
        idx = np.where(base == 1, np.where(n < .75, 2, np.where(n < .88, 3, 1)),
                       np.where(n < .55, 2, np.where(n < .85, 1, 3)))
        idx = np.where((lu > 29) | (lv > 29), 1, idx)
        idx = np.where((lu < 4) | (lv < 4), np.where(n < .6, 3, 2), idx)
        idx = np.where((lu < 2) | (lv < 2), 0, idx)
        return idx
    if terr in (T_GRASS, T_FLOWERS):
        fl = .985 if terr == T_GRASS else .90
        idx = np.where(n < .62, 1, np.where(n < .86, 2, np.where(n < fl, 0, 3)))
        idx = np.where((lu > 29) | (lv > 29), np.where(n < .55, 0, 1), idx)
        idx = np.where((lu < 3) | (lv < 3), np.where(n < .7, 2, 1), idx)
        idx = np.where((lu < 1) | (lv < 1), 0, idx)
        return idx
    if terr == T_PATH:   # palette PATH / SANDG layout: dk, mid, light
        idx = np.where(n < .70, 1, np.where(n < .86, 2, 0))
        idx = np.where((lu < 1) | (lv < 1), np.where(n < .5, 0, 1), idx)
        idx = np.where(((lu < 3) | (lv < 3)) & (idx == 1) & (n < .3), 2, idx)
        return idx
    if terr == T_SAND:
        idx = np.where(n < .72, 1, np.where(n < .9, 2, 0))
        idx = np.where((lu < 1) | (lv < 1), np.where(n < .4, 0, 1), idx)
        return idx
    if terr == T_WOOD:   # planks run along u; seams every 8 px of lv, staggered butt joints
        st = vhash(lu // 7, lv // 2, var + 99)            # grain streaks run along each plank
        idx = np.where(st < .82, 1, 2)
        idx = np.where(n > .992, 0, idx)
        idx = np.where((lv % 8) == 0, 0, idx)
        idx = np.where(((lv % 8) == 1), 2, idx)
        idx = np.where(((lu + (lv // 8) * 11) % 32) == 0, 0, idx)
        return idx
    if terr in (T_RUG, T_MAT):
        idx = np.where(n < .85, 1, 0)
        idx = np.where((lu < 3) | (lv < 3) | (lu > 28) | (lv > 28), 2, idx)
        idx = np.where((lu == 0) | (lv == 0) | (lu == 31) | (lv == 31), 0, idx)
        if terr == T_MAT: idx = np.where((idx == 1) & (((lu + lv) % 4) == 0), 3, idx)
        return idx
    if terr == T_VOID:
        return np.zeros(lu.shape, np.int64)
    if terr == T_WATER:
        d = (lu - lv) % 16               # horizontal bands
        s = (lu + lv + var * 11) % 32
        idx = np.full(lu.shape, 1)
        idx = np.where((d == 0) & (s < 9), 2, idx)
        idx = np.where((d == 1) & (s > 1) & (s < 7), 3, idx)
        idx = np.where(((lu == 0) | (lv == 0)) & (n < .5), 0, idx)
        return idx
    raise ValueError(terr)

# which RGB colours a terrain uses, per area
def terr_colors(area, terr):
    import interiors as IN
    import dungeon as DG
    if terr == T_ICE: return DG.ICEF
    if area == 'sky' and terr == T_WATER: return SKYB
    if area in ('snow', 'snowtown') and terr in (T_SAND, T_GRASS, T_FLOWERS): return SNOW
    if area in ('snow', 'snowtown') and terr == T_PATH: return SNOWP
    if terr in (T_DSTONE, T_DSTAIR, T_RAILU, T_RAILV, T_PLATE, T_HOOK): return DG.MFLOOR if area == 'mine' else DG.FFLOOR if area == 'fen' else DG.TFLOOR if area == 'tomb' else DG.IFLOOR if area == 'frost' else DG.SFLOOR if area == 'sanct' else DG.CFLOOR if area == 'citadel' else DG.DFLOOR
    if terr == T_WOOD: return IN.WOOD
    if terr in (T_RUG, T_MAT): return IN.RUG
    if terr == T_VOID: return IN.VOID
    if terr == T_STONE: return STONE
    if terr in (T_GRASS, T_FLOWERS): return GRASS
    if terr == T_WATER: return WATER
    if terr == T_PATH: return PATH if area in ('town', 'forest', 'ranch', 'snowtown') else SANDG
    if terr == T_SAND: return SANDG
    raise ValueError

# ============================================================== prop drawing
class Canvas:
    def __init__(s, x0, y0, w, h):
        s.x0, s.y0, s.w, s.h = int(x0), int(y0), int(w), int(h)
        s.rgb = np.zeros((s.h, s.w, 3), np.uint8); s.a = np.zeros((s.h, s.w), bool)
    def L(s, p, up=0): return (p[0] - s.x0, p[1] - s.y0 - up)
    def mask(s, pts):
        im = Image.new('L', (s.w, s.h), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
        return np.array(im) > 0
    def ellipse_mask(s, cx, cy, rx, ry):
        ys, xs = np.mgrid[0:s.h, 0:s.w]
        return ((xs + .5 - cx) / rx) ** 2 + ((ys + .5 - cy) / ry) ** 2 <= 1
    def put(s, m, col):
        s.rgb[m] = col; s.a |= m
    def outline_of(s, m):
        e = np.zeros_like(m)
        e[1:, :] |= ~m[:-1, :]; e[:-1, :] |= ~m[1:, :]; e[:, 1:] |= ~m[:, :-1]; e[:, :-1] |= ~m[:, 1:]
        e[0, :] = e[-1, :] = True; e[:, 0] = e[:, -1] = True
        return m & e
    def grid(s):
        ys, xs = np.mgrid[0:s.h, 0:s.w]; return xs, ys

def draw_house(cv, Wc, N, E, S, wallH, roofH, pal, door=True, windows=True, timber=True):
    _, dk, red, cream = pal
    xs, ys = cv.grid()
    L = cv.L
    lw = cv.mask([L(Wc), L(S), L(S, wallH), L(Wc, wallH)])
    rw = cv.mask([L(S), L(E), L(E, wallH), L(S, wallH)])
    cv.put(lw, cream); cv.put(rw, cream)
    sx = L(S)[0]
    if timber:
        cv.put(rw & ((xs - int(sx)) % 4 == 2), dk)
    else:
        cv.put(rw & (((xs + ys) % 2) == 0) & ((xs - int(sx)) % 3 == 0), dk)
    cv.put(cv.outline_of(lw), dk); cv.put(cv.outline_of(rw), dk)
    wl = math.hypot(S[0] - Wc[0], S[1] - Wc[1])
    def onwall(a, b, t, h):   # point on wall a->b at fraction t, height h
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - h)
    if door:
        c0 = onwall(Wc, S, .5 - 3.5 / (wl / 1.118), 0); c1 = onwall(Wc, S, .5 + 3.5 / (wl / 1.118), 0)
        dh = min(11, wallH - 4)
        cv.put(cv.mask([L(c0), L(c1), L(c1, dh), L(c0, dh)]), dk)
    if windows and wallH >= 14:
        for t in (.2, .8) if wl > 40 else ((.18,) if door else (.5,)):
            a = onwall(Wc, S, t - .06, wallH * .45); b = onwall(Wc, S, t + .06, wallH * .45)
            m = cv.mask([L(a), L(b), L(b, 5), L(a, 5)]); cv.put(m, dk)
        a = onwall(S, E, .42, wallH * .45); b = onwall(S, E, .58, wallH * .45)
        cv.put(cv.mask([L(a), L(b), L(b, 5), L(a, 5)]), dk)
    # roof (gable, ridge along W->S)
    up = wallH + roofH
    A = ((Wc[0] + N[0]) / 2, (Wc[1] + N[1]) / 2); B = ((S[0] + E[0]) / 2, (S[1] + E[1]) / 2)
    back = cv.mask([L(A, up), L(B, up), L(E, wallH), L(N, wallH)])
    cv.put(back, dk); cv.put(back & ((xs + ys) % 2 == 0), red)
    gable = cv.mask([L(S, wallH), L(E, wallH), L(B, up)])
    cv.put(gable, cream); cv.put(cv.outline_of(gable), dk)
    Wp = (Wc[0] - 2, Wc[1] + 1); Sp = (S[0] + 1, S[1] + 2)
    front = cv.mask([L(Wp, wallH), L(Sp, wallH), L((B[0] + 1, B[1]), up), L((A[0] - 1, A[1]), up)])
    cv.put(front, red)
    cv.put(front & (((2 * ys - xs) % 5) == 0), dk)
    cv.put(cv.outline_of(front), dk)

def make_house(u0, v0, w, d, wallH, roofH, n, pal=HOUSE, **kw):
    Wc, N, E, S = lat(u0, v0, n), lat(u0, v0 + d, n), lat(u0 + w, v0 + d, n), lat(u0 + w, v0, n)
    top = min(p[1] for p in (Wc, N, E, S)) - wallH - roofH - 3
    cv = Canvas(Wc[0] - 4, top, E[0] - Wc[0] + 9, S[1] - top + 3)
    draw_house(cv, Wc, N, E, S, wallH, roofH, pal, **kw)
    return cv

def make_chapel(u0, v0, n):
    cv0 = make_house(u0, v0, 3, 3, 26, 20, n, windows=True)
    # bell tower on the south diamond, in front
    tu, tv = u0 + 2, v0
    Wc, N, E, S = lat(tu, tv, n), lat(tu, tv + 1, n), lat(tu + 1, tv + 1, n), lat(tu + 1, tv, n)
    wallH, roofH = 50, 18
    top = min(cv0.y0, N[1] - wallH - roofH - 4)
    cv = Canvas(cv0.x0, top, cv0.w, cv0.y0 + cv0.h - top)
    oy = cv0.y0 - top
    cv.rgb[oy:oy + cv0.h] = cv0.rgb; cv.a[oy:oy + cv0.h] = cv0.a
    _, dk, red, cream = HOUSE
    xs, ys = cv.grid(); L = cv.L
    lw = cv.mask([L(Wc), L(S), L(S, wallH), L(Wc, wallH)]); rw = cv.mask([L(S), L(E), L(E, wallH), L(S, wallH)])
    cv.put(lw, cream); cv.put(rw, cream); cv.put(rw & ((xs + ys) % 2 == 0), dk)
    cv.put(cv.outline_of(lw), dk); cv.put(cv.outline_of(rw), dk)
    # door + bell opening on the front face
    m = ((Wc[0] + S[0]) / 2, (Wc[1] + S[1]) / 2)
    cv.put(cv.mask([L((m[0] - 4, m[1] - 2)), L((m[0] + 4, m[1] + 2)), L((m[0] + 4, m[1] + 2), 13), L((m[0] - 4, m[1] - 2), 13)]), dk)
    cv.put(cv.mask([L((m[0] - 3, m[1] - 1.5), wallH - 8), L((m[0] + 3, m[1] + 1.5), wallH - 8),
                    L((m[0] + 3, m[1] + 1.5), wallH - 17), L((m[0] - 3, m[1] - 1.5), wallH - 17)]), dk)
    # pyramid roof
    C = ((Wc[0] + E[0]) / 2, (Wc[1] + E[1]) / 2)
    apex = L(C, wallH + roofH)
    f1 = cv.mask([L((Wc[0] - 2, Wc[1] + 1), wallH), L((S[0], S[1] + 2), wallH), apex])
    f2 = cv.mask([L((S[0], S[1] + 2), wallH), L((E[0] + 2, E[1] + 1), wallH), apex])
    cv.put(f1, red); cv.put(f1 & (((2 * ys - xs) % 5) == 0), dk)
    cv.put(f2, dk); cv.put(f2 & ((xs + ys) % 2 == 0), red)
    cv.put(cv.outline_of(f1 | f2), dk)
    ax, ay = apex
    cv.put(cv.mask([(ax - .5, ay - 7), (ax + 1.5, ay - 7), (ax + 1.5, ay + 1), (ax - .5, ay + 1)]), dk)
    cv.put(cv.mask([(ax - 2.5, ay - 5), (ax + 3.5, ay - 5), (ax + 3.5, ay - 3), (ax - 2.5, ay - 3)]), dk)
    return cv

def make_tree(cx, cy, small=False, var=0):
    pal = TREE; _, dk, leaf, lt = pal
    if small:
        cv = Canvas(cx - 9, cy - 22, 18, 25)
        blobs = [(0, -12, 6.5), (-3.5, -8, 4.5), (3.5, -8, 4.5)]
        trunk = (cx - 1, cy - 4, 2, 5)
    else:
        cv = Canvas(cx - 13, cy - 34, 26, 37)
        blobs = [(0, -20, 9.5), (-6, -14, 6.5), (6, -14, 6.5), (0, -12, 7)]
        trunk = (cx - 2, cy - 8, 4, 9)
    if var:
        blobs = [(bx + (1 if var == 1 else -1), by - var, r) for bx, by, r in blobs]
    xs, ys = cv.grid()
    tx, ty, tw, th = trunk
    tm = (xs + cv.x0 >= tx) & (xs + cv.x0 < tx + tw) & (ys + cv.y0 >= ty) & (ys + cv.y0 < ty + th)
    cv.put(tm, dk)
    m = np.zeros((cv.h, cv.w), bool)
    for bx, by, r in blobs:
        m |= cv.ellipse_mask(cx + bx - cv.x0, cy + by - cv.y0, r, r * .92)
    cv.put(m, leaf)
    bx, by, r = blobs[0]
    rx = xs + .5 - (cx + bx - cv.x0); ry = ys + .5 - (cy + by - cv.y0)
    hl = m & (rx + ry < -r * .55) & (((xs + ys) % 2 == 0) | (rx + ry < -r * .9))
    cv.put(hl, lt)
    for bx2, by2, r2 in blobs[1:]:
        rx2 = xs + .5 - (cx + bx2 - cv.x0); ry2 = ys + .5 - (cy + by2 - cv.y0)
        cv.put(m & (rx2 * rx2 + ry2 * ry2 < (r2 * .5) ** 2) & (rx2 + ry2 < 0) & ((xs + ys) % 2 == 0), lt)
    sh = m & (ys + cv.y0 > cy + blobs[0][1] + r * .35) & ((xs + ys) % 2 == 0)
    cv.put(sh, dk)
    cv.put(cv.outline_of(m), dk)
    return cv

def make_mountain(cx, cy, var):
    _, dk, grey, snow = MOUNT
    hgt = 24 + int(var * 7); px = cx + int((var - .5) * 6)
    cv = Canvas(cx - 18, cy - hgt - 3, 36, hgt + 8)
    L = lambda p: (p[0] - cv.x0, p[1] - cv.y0)
    peak = (px, cy - hgt); lb = (cx - 16, cy + 4); rb = (cx + 16, cy + 4); bc = (cx + 2, cy + 6)
    whole = cv.mask([L(peak), L(rb), L(bc), L(lb)])
    left = cv.mask([L(peak), L(bc), L(lb)])
    xs, ys = cv.grid()
    cv.put(whole, grey)
    right = whole & ~left
    cv.put(right & ((xs + ys) % 2 == 0), dk)
    snowline = cy - hgt + 9 + ((xs * 3) % 4)
    cv.put(whole & (ys + cv.y0 < snowline), snow)
    cv.put(right & (ys + cv.y0 < snowline) & ((xs + ys) % 2 == 0), grey)
    # rock strata on the lit side
    cv.put(left & (ys + cv.y0 >= snowline + 2) & (((ys * 2 + xs) % 9) == 0), dk)
    cv.put(cv.outline_of(whole), dk)
    return cv

def make_village_icon(cx, cy, n):
    cv = Canvas(cx - 20, cy - 30, 40, 38)
    for (ox, oy, s, wh, rh) in ((0, -9, .42, 8, 7), (-8, -1, .5, 9, 8), (8, 1, .5, 9, 8)):
        bx, by = cx + ox, cy + oy
        Wc = (bx - 16 * s, by); N = (bx, by - 8 * s); E = (bx + 16 * s, by); S = (bx, by + 8 * s)
        draw_house(cv, Wc, N, E, S, wh, rh, HOUSE, door=False, windows=False, timber=False)
    return cv

def make_tower_icon(cx, cy):
    _, dk, grey, white = MOUNT
    cv = Canvas(cx - 12, cy - 46, 24, 52)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    body = (abs(xs + .5 - X) <= 6) & (ys + .5 >= Y - 36) & (ys + .5 <= Y) | cv.ellipse_mask(X, Y, 6, 3)
    cv.put(body, grey)
    cv.put(body & (xs + .5 - X > 1), dk)
    cv.put(body & (xs + .5 - X < -2) & (ys % 3 == 0), white)
    for wy in (6, 16, 26):                                             # glass slits
        cv.put((abs(xs - X) <= 1) & (ys >= Y - wy - 3) & (ys <= Y - wy), white)
    roof = cv.mask([(X - 8, Y - 36), (X + 8, Y - 36), (X, Y - 52 + 6)])
    cv.put(roof, white); cv.put(roof & (xs > X), grey)
    cv.put(cv.outline_of(body | roof), dk)
    return cv

def make_fence(cx, cy, along_u):
    _, dk, rail, _ = BARN
    cv = Canvas(cx - 16, cy - 20, 32, 30)
    L = lambda p: (p[0] - cv.x0, p[1] - cv.y0)
    if along_u: a, b = (cx - 14, cy - 7), (cx + 14, cy + 7)
    else: a, b = (cx - 14, cy + 7), (cx + 14, cy - 7)
    from PIL import Image as _I, ImageDraw as _D
    for h in (6, 11):
        im = _I.new('L', (cv.w, cv.h), 0); _D.Draw(im).line([L((a[0], a[1] - h)), L((b[0], b[1] - h))], fill=255, width=2)
        cv.put(np.array(im) > 0, rail)
    xs, ys = cv.grid()
    for t in (0, .5, 1):
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        cv.put((abs(xs + .5 - (px - cv.x0)) <= 1) & (ys + .5 >= py - cv.y0 - 14) & (ys + .5 <= py - cv.y0 + 1), dk)
    return cv

def make_barrow_icon(cx, cy):
    _, dk, grey, snow = MOUNT
    cv = Canvas(cx - 17, cy - 22, 34, 28)
    xs, ys = cv.grid()
    mound = cv.ellipse_mask(cx - cv.x0, cy + 2 - cv.y0, 15, 18) & (ys + cv.y0 <= cy + 3)
    cv.put(mound, TREE[2])          # grassy mound (tree palette colours)
    rx = xs + .5 - (cx - cv.x0); ry = ys + .5 - (cy + 2 - cv.y0)
    cv.put(mound & (rx + ry < -12) & ((xs + ys) % 2 == 0), TREE[3])
    cv.put(mound & (rx > 6) & ((xs + ys) % 2 == 0), TREE[1])
    cv.put(cv.outline_of(mound), TREE[1])
    # stone doorway
    door = (xs + cv.x0 >= cx - 6) & (xs + cv.x0 < cx + 6) & (ys + cv.y0 >= cy - 9) & (ys + cv.y0 <= cy + 3)
    cv.put(door, TREE[1])
    inner = (xs + cv.x0 >= cx - 4) & (xs + cv.x0 < cx + 4) & (ys + cv.y0 >= cy - 7) & (ys + cv.y0 <= cy + 3)
    cv.put(inner, (0, 0, 0))
    return cv

def make_mine_icon(cx, cy):
    _, dk, grey, snow = MOUNT
    cv = Canvas(cx - 17, cy - 24, 34, 30)
    xs, ys = cv.grid()
    mound = cv.ellipse_mask(cx - cv.x0, cy + 2 - cv.y0, 15, 20) & (ys + cv.y0 <= cy + 3)
    cv.put(mound, grey)
    rx = xs + .5 - (cx - cv.x0); ry = ys + .5 - (cy + 2 - cv.y0)
    cv.put(mound & (rx + ry < -12) & ((xs + ys) % 2 == 0), snow)
    cv.put(mound & (rx > 5) & ((xs + ys) % 2 == 0), dk)
    cv.put(cv.outline_of(mound), dk)
    door = (xs + cv.x0 >= cx - 7) & (xs + cv.x0 < cx + 7) & (ys + cv.y0 >= cy - 10) & (ys + cv.y0 <= cy + 3)
    cv.put(door, dk)                                               # timber frame
    inner = (xs + cv.x0 >= cx - 5) & (xs + cv.x0 < cx + 5) & (ys + cv.y0 >= cy - 8) & (ys + cv.y0 <= cy + 3)
    cv.put(inner, (0, 0, 0))
    cv.put((ys + cv.y0 == cy - 11) & (xs + cv.x0 >= cx - 8) & (xs + cv.x0 < cx + 8), dk)
    cv.put((ys + cv.y0 == cy + 3) & (xs + cv.x0 >= cx - 3) & (xs + cv.x0 < cx + 3) & (xs % 2 == 0), snow)   # rail ties
    return cv

def make_abbey_icon(cx, cy):
    _, dk, red, cream = HOUSE
    cv = Canvas(cx - 18, cy - 34, 36, 40)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    hall = (abs(xs + .5 - X + 6) <= 11) & (ys + .5 >= Y - 12) & (ys + .5 <= Y + 1)
    cv.put(hall, cream); cv.put(hall & (xs + .5 - X + 6 > 3), dk)
    roof = cv.mask([(X - 20, Y - 12), (X + 8, Y - 12), (X - 6, Y - 22)])
    cv.put(roof, red); cv.put(roof & (xs > X - 6), dk)
    tower = (abs(xs + .5 - X - 9) <= 5) & (ys + .5 >= Y - 26) & (ys + .5 <= Y + 1)
    cv.put(tower, cream); cv.put(tower & (xs + .5 - X - 9 > 1), dk)
    spire = cv.mask([(X + 3, Y - 26), (X + 15, Y - 26), (X + 9, Y - 36)])
    cv.put(spire, red)
    cv.put((abs(xs + .5 - X - 9) <= 1) & (ys + .5 >= Y - 24) & (ys + .5 <= Y - 20), dk)      # bell slot
    cv.put((abs(xs + .5 - X + 6) <= 2) & (ys + .5 >= Y - 7) & (ys + .5 <= Y + 1), dk)         # door
    cv.put(cv.outline_of(hall | tower), dk)
    return cv

def make_well(cx, cy):
    _, dk, mid, lt = STONE
    cv = Canvas(cx - 14, cy - 18, 28, 26)
    xs, ys = cv.grid()
    X = lambda v: v - cv.x0; Y = lambda v: v - cv.y0
    body = cv.ellipse_mask(X(cx), Y(cy), 11, 6) | ((abs(xs + .5 - X(cx)) <= 11) & (ys + .5 >= Y(cy - 6)) & (ys + .5 <= Y(cy)))
    top = cv.ellipse_mask(X(cx), Y(cy - 6), 11, 6)
    cv.put(body, mid); cv.put(body & (((xs // 3 + ys // 3) % 2) == 0) & ((xs % 3) == 0), dk)
    cv.put(top, lt)
    cv.put(cv.ellipse_mask(X(cx), Y(cy - 6), 7.5, 3.8), dk)
    cv.put(cv.ellipse_mask(X(cx), Y(cy - 5), 5.5, 2.2) & (ys % 2 == 0), mid)
    cv.put(cv.outline_of(body | top), dk)
    # posts and little roof
    for px in (cx - 9, cx + 8):
        cv.put((xs == X(px)) & (ys >= Y(cy - 17)) & (ys <= Y(cy - 6)), dk)
    cv.put((ys >= Y(cy - 18)) & (ys <= Y(cy - 16)) & (xs >= X(cx - 11)) & (xs <= X(cx + 10)), dk)
    return cv

def make_crystal(cx, cy):
    dk, blue, lt, white = WATER
    cv = Canvas(cx - 12, cy - 36, 24, 40)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    ped = cv.ellipse_mask(X, Y, 9, 4) | ((abs(xs + .5 - X) <= 6) & (ys + .5 >= Y - 5) & (ys + .5 <= Y))
    cv.put(ped, STONE[2]); cv.put(cv.ellipse_mask(X, Y - 5, 6, 2.5), STONE[3]); cv.put(cv.outline_of(ped), STONE[0])
    gem = cv.mask([(X, Y - 34), (X + 7, Y - 21), (X, Y - 9), (X - 7, Y - 21)])
    cv.put(gem, blue)
    cv.put(gem & (xs < X), lt)
    cv.put(cv.mask([(X - 1, Y - 31), (X - 4, Y - 21), (X - 1, Y - 16)]), white)
    cv.put(cv.outline_of(gem), dk)
    return cv

# scene ops (all arguments are stored +1 so that no byte is 0; see scene_run() in main.c)
def SC_TEXT(i): return [1, i + 1]
def SC_FACE(a, d): return [2, a + 1, d + 1]
def SC_MOVE(a, d, n): return [3, a + 1, d + 1, n + 1]
def SC_WAIT(n): return [4, n + 1]
def SC_JOIN(h): return [5, h + 1]
def SC_REMOVE(a): return [6, a + 1]
def SC_FLAG(b): return [7, b + 1]
def SC_TAKEGP(): return [8]
def SC_FIGHT(e): return [9, e + 1]
def SC_GIVEGP(): return [10]
def SC_DEPART2(): return [11]
def SC_HEAL(): return [12]
def SC_ENDING(): return [13]
def SC_GIVEITEM(i): return [14, i + 1]

# ============================================================== map container
class MapDef:
    def __init__(s, name, area, n, void_terr, ext):
        s.name, s.area, s.n, s.void, s.E = name, area, n, void_terr, ext
        N = n + 2 * ext
        s.terr = np.full((N, N), void_terr, np.int64)      # extended terrain [u+E, v+E]
        s.terr[ext:ext + n, ext:ext + n] = T_GRASS
        s.logic = np.zeros((n, n), np.uint8)
        s.props = []          # (base_y, x, canvas, palette list)
        s.events = []         # dicts
        s.spawns = []         # (type, u, v, dir, data, radius)
        s.ground_painter = None
        s.start = (0, 0, 1)
    def free(s, u, v, size=1):
        for du in range(size):
            for dv in range(size):
                uu, vv = u + du, v + dv
                if not (0 <= uu < s.n and 0 <= vv < s.n) or s.logic[uu, vv]: return False
                if s.get(uu, vv) == T_WATER: return False
                for t, su, sv, *_ in s.spawns:
                    if abs(su - uu) <= 1 and abs(sv - vv) <= 1: return False
        return True
    def spawn(s, typ, u, v, data=0, radius=3, dir=1, size=1, near=True):
        if near:
            for r in range(0, 12):
                cand = [(u + a, v + b) for a in range(-r, r + 1) for b in range(-r, r + 1) if max(abs(a), abs(b)) == r]
                ok = [c for c in cand if s.free(c[0], c[1], size)]
                if ok: u, v = ok[0]; break
            else: raise SystemExit(f'no room for {typ} near {u},{v}')
        else:
            assert s.free(u, v, size), (typ, u, v)
        s.spawns.append((typ, u, v, dir, data, radius))
    def T(s, u, v, t): s.terr[u + s.E, v + s.E] = t
    def get(s, u, v): return s.terr[u + s.E, v + s.E]
    def solid(s, u, v):
        if 0 <= u < s.n and 0 <= v < s.n: s.logic[u, v] |= 1
    def prop(s, base_y, cv, pals):
        s.props.append((base_y, cv.x0, cv, pals))
    def scene(s, tiles, flag, ops, pre=None, need=None):
        """story scene fired when the hero steps on any of `tiles` while story flag `flag` is unset"""
        ev = {'type': 'scene', 'flag': flag, 'ops': bytes(ops)}
        if pre is not None: ev['pre'] = pre
        if need is not None: ev['need'] = need      # class that must be in the ACTIVE party, else the scene stays silent
        eid = s.event(tiles[0][0], tiles[0][1], ev)
        for (u, v) in tiles[1:]:
            s.logic[u, v] = (s.logic[u, v] & 0x0F) | (eid << 4)
    def event(s, u, v, ev):
        s.events.append(ev); eid = len(s.events)
        assert eid < 16
        s.logic[u, v] = (s.logic[u, v] & 0x0F) | (eid << 4)
        return eid

# ---------------------------------------------------------------- Brightwater (town)
def build_town():
    n = 32
    m = MapDef('BRIGHTWATER', 'town', n, T_GRASS, 10)
    rng = lambda *a: shash(*a, 77)
    E = m.E
    # plaza with a dirt ring
    for u in range(10, 22):
        for v in range(10, 22):
            m.T(u, v, T_PATH)
    for u in range(11, 21):
        for v in range(11, 21):
            m.T(u, v, T_STONE)
    # road to the south-west exit
    for v in range(0, 10):
        for u in (15, 16):
            m.T(u, v, T_PATH)
    # pond (east)
    for u in range(n):
        for v in range(n):
            if ((u - 24.5) / 3.6) ** 2 + ((v - 23.5) / 3.2) ** 2 < 1:
                m.T(u, v, T_WATER); m.solid(u, v)
    # flower beds
    for u, v in ((9, 23), (10, 23), (9, 24), (23, 9), (23, 8), (24, 9), (5, 16), (5, 17), (26, 15), (26, 16)):
        m.T(u, v, T_FLOWERS)
    houses = [(6, 12), (6, 17), (23, 12), (12, 5), (19, 5), (17, 23)]
    for (u0, v0) in houses:
        for v in range(v0 - 1, v0 - 4, -1):           # door path towards the plaza ring / road
            pass
        m.T(u0, v0 - 1, T_PATH); m.T(u0 + 1, v0 - 1, T_PATH)
    # paths from doors to the plaza
    for u in range(6, 10): m.T(u, 11, T_PATH); m.T(u, 16, T_PATH)
    for u in range(22, 25): m.T(u, 11, T_PATH)
    for v in range(4, 10): m.T(13, v, T_PATH) if v == 4 else None
    for u in range(13, 15): m.T(u, 4, T_PATH)
    for u in range(17, 20): m.T(u, 4, T_PATH)
    for v in range(20, 23): m.T(17, v, T_PATH); m.T(18, v, T_PATH)
    # props: houses
    for (u0, v0) in houses:
        cv = make_house(u0, v0, 2, 2, 20, 14, n)
        m.prop(centre(u0 + 1, v0, n)[1], cv, [HOUSE])
        for du in range(2):
            for dv in range(2): m.solid(u0 + du, v0 + dv)
    # chapel (north)
    cu, cvv = 10, 22
    cv = make_chapel(cu, cvv, n)
    m.prop(centre(cu + 2, cvv, n)[1], cv, [HOUSE])
    for du in range(3):
        for dv in range(3): m.solid(cu + du, cvv + dv)
    for v in range(20, 22): m.T(12, v, T_PATH); m.T(13, v, T_PATH)
    # well in the plaza
    wu, wv = 15, 16
    cx, cy = centre(wu, wv, n)
    m.prop(cy, make_well(cx, cy), [STONE]); m.solid(wu, wv)
    # trees: border ring (inside the map) + forest outside the map edge
    occupied = set()
    for (u0, v0) in houses:
        for du in range(-1, 3):
            for dv in range(-1, 3): occupied.add((u0 + du, v0 + dv))
    for du in range(-1, 4):
        for dv in range(-1, 4): occupied.add((cu + du, cvv + dv))
    for u in range(-E, n + E):
        for v in range(-E, n + E):
            inside = 0 <= u < n and 0 <= v < n
            edge = min(u, v, n - 1 - u, n - 1 - v)
            if inside:
                if edge >= 2 and not (edge == 2 and rng(u, v) < .35): continue
                if 13 <= u <= 18 and v <= 2: continue          # exit gap
                if m.get(u, v) != T_GRASS or (u, v) in occupied: continue
            else:
                if 13 <= u <= 18 and v < 0 and v > -3: continue
            cx, cy = centre(u, v, n)
            if cx < -30 or cx > 32 * n + 30 or cy < -10 or cy > 16 * n + 40: continue
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE])
            if inside: m.solid(u, v)
    # a few trees around the plaza
    for (u, v) in ((8, 20), (21, 7), (25, 19), (4, 22), (21, 26), (27, 10)):
        cx, cy = centre(u, v, n)
        m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 5) * 3)), [TREE]); m.solid(u, v)
    # exit to the overworld
    ev = {'type': 'warp', 'map': 1, 'dest': 'village_exit'}
    eid = m.event(15, 0, ev)
    m.logic[16, 0] = (m.logic[16, 0] & 0x0F) | (eid << 4)
    # doors: bump the house wall where the door is
    m.doors = {}
    for name, (u0, v0), mid in (('inn', (6, 12), 2), ('smithy', (6, 17), 3), ('store', (23, 12), 4)):
        eid = m.event(u0, v0, {'type': 'warp', 'map': mid, 'dest': 'room'})
        m.logic[u0 + 1, v0] = (m.logic[u0 + 1, v0] & 0x0F) | (eid << 4)
        m.doors[name] = (u0, v0 - 1)
    eid = m.event(12, 22, {'type': 'warp', 'map': 5, 'dest': 'room'})
    m.doors['chapel'] = (12, 21)
    lk = m.event(12, 5, {'type': 'sign', 'text': 'Locked.'})
    for (u0, v0) in ((12, 5), (19, 5), (17, 23)):
        for du in (0, 1): m.logic[u0 + du, v0] = (m.logic[u0 + du, v0] & 0x0F) | (lk << 4)

    m.start = (15, 13, 1)
    m.spawn('man', 17, 4, data=0, radius=0, dir=2, near=False)  # Tomas, beside the south road
    m.spawn('woman', 14, 15, data=1, radius=1, dir=1)     # Mara, at the well
    m.spawn('elder', 14, 19, data=2, radius=0, dir=2)     # Aldous
    m.spawn('man', 21, 21, data=4, radius=0, dir=0)       # Garth, by the pond
    m.spawn('child', 18, 14, data=5, radius=3, dir=1)     # Pip
    m.spawn('chest', 27, 27, data=107, radius=0)           # the singing well
    m.spawn('chest', 20, 7, data=0, radius=0, near=False) # behind Old Hessa's house
    m.spawn('crystal', 18, 18, data=0, radius=0, near=False)   # save crystal in the plaza
    hint_npc(m, 10, 22, 145)
    return m

# ---------------------------------------------------------------- Meadowmere (ranch town, map 10)
def build_meadowmere():
    n = 32
    m = MapDef('MEADOWMERE', 'ranch', n, T_GRASS, 10)
    rng = lambda *a: shash(*a, 55)
    for v in range(0, 22):
        for u in (15, 16): m.T(u, v, T_PATH)
    for u in range(11, 21):
        for v in range(13, 19): m.T(u, v, T_PATH)
    for (u, v) in ((6, 22), (7, 22), (6, 23), (23, 22), (24, 23), (9, 25)): m.T(u, v, T_FLOWERS)
    for u in range(3, 8):                                                  # a small pond
        for v in range(23, 27):
            if ((u - 5) / 2.6) ** 2 + ((v - 24.5) / 2.2) ** 2 < 1: m.T(u, v, T_WATER); m.solid(u, v)
    houses = [(8, 9), (8, 17), (22, 11)]
    for (u0, v0) in houses:
        m.prop(centre(u0 + 1, v0, n)[1], make_house(u0, v0, 2, 2, 20, 14, n), [HOUSE])
        for du in range(2):
            for dv in range(2): m.solid(u0 + du, v0 + dv)
        m.T(u0, v0 - 1, T_PATH); m.T(u0 + 1, v0 - 1, T_PATH)
    lk = m.event(8, 9, {'type': 'sign', 'text': 'Locked.'})
    for (u0, v0) in houses:
        for du in (0, 1): m.logic[u0 + du, v0] = (m.logic[u0 + du, v0] & 0x0F) | (lk << 4)
    # the big barn (3x3) at the back of the paddock side
    bu, bv = 21, 20
    m.prop(centre(bu + 2, bv, n)[1], make_house(bu, bv, 3, 3, 26, 18, n, pal=BARN, timber=False), [BARN])
    for du in range(3):
        for dv in range(3): m.solid(bu + du, bv + dv)
    # paddock: u 21..28, v 3..9, rail fence all round except a gap at (21,6)
    for u in range(21, 29):
        for v in range(3, 10):
            if u in (21, 28) or v in (3, 9):
                if (u, v) == (21, 6) or (u, v) == (21, 7): continue
                cx, cy = centre(u, v, n)
                m.prop(cy, make_fence(cx, cy, along_u=(v in (3, 9))), [BARN]); m.solid(u, v)
    # trees: border + a few around
    occ = {(u0 + a, v0 + b) for (u0, v0) in houses for a in range(-1, 3) for b in range(-1, 3)}
    occ |= {(bu + a, bv + b) for a in range(-1, 4) for b in range(-1, 4)}
    for u in range(-m.E, n + m.E):
        for v in range(-m.E, n + m.E):
            inside = 0 <= u < n and 0 <= v < n
            edge = min(u, v, n - 1 - u, n - 1 - v)
            if inside:
                if edge >= 2 and not (edge == 2 and rng(u, v) < .35): continue
                if 14 <= u <= 17 and v <= 2: continue
                if m.get(u, v) != T_GRASS or (u, v) in occ or m.logic[u, v]: continue
            else:
                if 14 <= u <= 17 and -3 < v < 0: continue
            cx, cy = centre(u, v, n)
            if cx < -30 or cx > 32 * n + 30 or cy < -10 or cy > 16 * n + 40: continue
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE])
            if inside: m.solid(u, v)
    eid = m.event(15, 0, {'type': 'warp', 'map': 1, 'u': 0, 'v': 0, 'dir': 1, 'dest': 'meadow_exit'})
    m.logic[16, 0] = (m.logic[16, 0] & 0x0F) | (eid << 4)
    m.start = (15, 1, 0)
    m.spawn('man', 20, 6, data=65, radius=0, dir=1, near=False)         # Hob the rancher (gives Comet)
    m.spawn('horse', 24, 6, data=30, radius=0, dir=3, near=False, size=1)  # Comet, in the paddock
    m.spawn('woman', 14, 15, data=27, radius=1, dir=1)                   # Dara
    m.spawn('man', 12, 22, data=29, radius=0, dir=0, near=False)
    m.spawn('chest', 27, 24, data=13, radius=0, near=False)              # behind the barn
    m.spawn('crystal', 17, 12, data=0, radius=0, near=False)
    S = free_near(m, 6, 27); F = free_near(m, 27, 12)
    m.event(S[0], S[1], {'type': 'racestart'}); m.event(F[0], F[1], {'type': 'racefinish'})
    ux, vx = free_near(m, S[0] + 1, S[1] - 1); m.spawn('man', ux, vx, data=150, radius=0, dir=1, near=False)      # the race master
    secret_tome(m, 123, 149, 12)
    hint_npc(m, 18, 12, 146, 'man')
    return m

# ---------------------------------------------------------------- Thornwood (forest area, map 6)
def build_thornwood():
    n = 32
    m = MapDef('THORNWOOD', 'forest', n, T_GRASS, 10)
    rng = lambda *a: shash(*a, 91)
    path = set()
    for v in range(0, 24):
        cu = 15 + (round(2 * math.sin(v / 3.0)) if v < 10 else 0)       # winds at first, straight into the camp
        path |= {(cu, v), (cu + 1, v)}
    for u in range(11, 21):                                              # the hunter's camp
        for v in range(18, 25): path.add((u, v))
    for u in range(21, 27): path |= {(u, 21), (u, 22)}                   # a side path to a nook
    for u in range(24, 29):
        for v in range(19, 24): path.add((u, v))
    for (u, v) in path: m.T(u, v, T_PATH)
    # exit back to the overworld, at the south end of the path
    eid = m.event(15, 0, {'type': 'warp', 'map': 1, 'dest': 'grove_exit'})
    m.logic[16, 0] = (m.logic[16, 0] & 0x0F) | (eid << 4)
    m.start = (15, 1, 1)
    for (uu, vv) in ((15, 1), (16, 1)): m.logic[uu, vv] &= 0xF0          # the arrival tile must never be solid
    # Wren waits in the camp; the trigger row is across the path before it
    m.spawn('wren', 16, 20, data=14, radius=0, dir=2, near=False)
    wren = len(m.spawns) - 1
    ops = (SC_MOVE(wren, 2, 2) + SC_TEXT(10) + SC_TEXT(11) + SC_TEXT(12) + SC_JOIN(1) + SC_REMOVE(wren) + SC_TEXT(13) + SC_FLAG(0))
    m.scene([(15, 16), (16, 16)], 0, ops)
    for (u, v) in ((14, 10), (17, 13), (21, 23)): m.spawn('slime', u, v, radius=2, near=False)
    m.spawn('chest', 27, 21, data=3, radius=0, near=False)
    occupied = set(path) | {(s_[1], s_[2]) for s_ in m.spawns}
    for u in range(-m.E, n + m.E):
        for v in range(-m.E, n + m.E):
            inside = 0 <= u < n and 0 <= v < n
            if (u, v) in occupied or (inside and (u, v) in path): continue
            if inside and rng(u, v, 1) < .22 and min(u, v, n - 1 - u, n - 1 - v) > 1: continue     # a few clearings between trees
            if inside and (u - 1, v + 1) in path: continue    # a tall tree right in front of a path tile would hide the hero
            cx, cy = centre(u, v, n)
            if cx < -30 or cx > 32 * n + 30 or cy < -10 or cy > 16 * n + 40: continue
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE])
            if inside: m.solid(u, v)
    secret_tome(m, 124, 150, 13)
    return m

# ---------------------------------------------------------------- Vale of Aldren (overworld)
def build_overworld():
    n = 64
    m = MapDef('VALE OF ALDREN', 'world', n, T_WATER, 6)
    E = m.E
    nz = value_noise(n, 7.0, 11); nz2 = value_noise(n, 5.0, 23); nz3 = value_noise(n, 4.0, 37)
    land = np.zeros((n, n), bool)
    for u in range(n):
        for v in range(n):
            d = math.hypot(u - 31.5, v - 31.5) / 31.5
            land[u, v] = d + (nz[u, v] - .5) * .6 < .93
            if math.hypot(u - 41, v - 22) < 3.6 + nz2[u, v] * 1.5: land[u, v] = False   # lake
    village = (22, 30); barrow = (40, 38); grove = (15, 29); meadow = (37, 26); tower = (26, 22); mine = (30, 48); abbey = (33, 20); gate = (56, 32)
    road = []
    def line(a, b):
        (u0, v0), (u1, v1) = a, b
        u, v = u0, v0
        pts = [(u, v)]
        while (u, v) != (u1, v1):
            if abs(u1 - u) >= abs(v1 - v): u += 1 if u1 > u else -1
            else: v += 1 if v1 > v else -1
            pts.append((u, v))
        return pts
    road = line((village[0], village[1] - 1), (30, 28)) + line((30, 28), (33, 36)) + line((33, 36), (barrow[0], barrow[1] - 1))
    road += line((30, 28), (30, 44))      # a branch north-east, to the future castle
    road += line((30, 44), (mine[0], mine[1] - 1))     # on to the Sunken Bell Mines
    road += line((30, 28), (abbey[0], abbey[1] + 1))    # north-east to Saint Ivo's Abbey
    road += line((33, 36), (gate[0] - 1, gate[1]))      # east to the Saltmarch tunnel
    road += line((village[0] - 1, village[1] - 1), (grove[0] + 1, grove[1]))      # west road to Thornwood
    road += line((30, 28), (meadow[0] - 1, meadow[1]))                              # east road to Meadowmere
    road += line((30, 28), (tower[0], tower[1] + 1))                                # north road to the Tower of Glass
    kind = np.zeros((n, n), np.int64)     # 0 grass 1 forest 2 mountain
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); continue
            if nz3[u, v] > .60: kind[u, v] = 1
            if (v - u) > 15 + (nz[u, v] - .5) * 16 and nz2[u, v] > .38: kind[u, v] = 2
    # forest around the barrow
    for u in range(n):
        for v in range(n):
            if land[u, v] and math.hypot(u - barrow[0], v - barrow[1]) < 5.5 and kind[u, v] == 0: kind[u, v] = 1
    for (u, v) in road:
        land[u, v] = True; kind[u, v] = 0
    for (cu, cv_) in (village, barrow, grove, meadow, tower, mine, abbey, gate):
        for du in range(-1, 2):
            for dv in range(-2, 2):
                if 0 <= cu + du < n and 0 <= cv_ + dv < n: kind[cu + du, cv_ + dv] = 0; land[cu + du, cv_ + dv] = True
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4; continue
            coast = any(not land[u + a, v + b] if 0 <= u + a < n and 0 <= v + b < n else True
                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            m.T(u, v, T_SAND if coast and kind[u, v] != 2 else T_GRASS)
            if coast: kind[u, v] = 0 if kind[u, v] == 1 else kind[u, v]
    for (u, v) in road: m.T(u, v, T_PATH)
    for u in range(n):
        for v in range(n):
            if not land[u, v]: continue
            cx, cy = centre(u, v, n)
            if kind[u, v] == 1:
                m.prop(cy, make_tree(cx, cy, small=True, var=0), [TREE]); m.logic[u, v] |= 2        # bit 1: forest (horses can't enter)
            elif kind[u, v] == 2:
                m.prop(cy, make_mountain(cx, cy, (u + v) % 2 * .8), [MOUNT]); m.solid(u, v)
    cx, cy = centre(*village, n)
    m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(village[0], village[1], {'type': 'warp', 'map': 0, 'dest': 'town_entry'})
    cx, cy = centre(*barrow, n)
    m.prop(cy, make_barrow_icon(cx, cy), [TREE])
    m.solid(*barrow)
    m.event(barrow[0], barrow[1], {'type': 'gate', 'flag': 0, 'map': 7, 'u': 15, 'v': 3, 'dir': 0, 'text': 'NOT WITHOUT WREN'})
    cx, cy = centre(*mine, n)
    m.prop(cy, make_mine_icon(cx, cy), [MOUNT])
    m.solid(*mine)
    m.event(mine[0], mine[1], {'type': 'gate', 'flag': 7, 'map': 12, 'u': 15, 'v': 3, 'dir': 0, 'text': 'SEE THE ABBEY FIRST'})
    m.mine = mine
    cx, cy = centre(*gate, n)
    m.prop(cy, make_mine_icon(cx, cy), [MOUNT])
    m.solid(*gate)
    m.event(gate[0], gate[1], {'type': 'gate', 'flag': 22, 'map': 17, 'dest': 'coast_in', 'text': 'RUBBLE BLOCKS ROAD'})
    m.gate = gate
    m.abbey = abbey
    cx, cy = centre(*abbey, n)
    m.prop(cy, make_abbey_icon(cx, cy), [HOUSE])
    m.event(abbey[0], abbey[1], {'type': 'gate', 'flag': 5, 'map': 16, 'dest': 'room', 'text': 'SEE THE TOWER FIRST'})
    m.village = village
    m.meadow = meadow; m.tower = tower
    for (pos, dest, icon, pal) in ((meadow, 10, make_village_icon, [HOUSE]), (tower, 11, None, [MOUNT])):
        cx, cy = centre(*pos, n)
        m.prop(cy, (icon(cx, cy, n) if icon else make_tower_icon(cx, cy)), pal)
        if dest == 11: m.event(pos[0], pos[1], {'type': 'gate', 'flag': 4, 'map': 11, 'dest': 'room', 'text': 'THE TOWER IS SEALED'})
        else: m.event(pos[0], pos[1], {'type': 'warp', 'map': dest, 'dest': 'room'})
    m.grove = grove
    cx, cy = centre(*grove, n)                 # two tall trees flank the road: the way into Thornwood
    m.prop(cy, make_tree(cx - 11, cy - 2, var=1), [TREE]); m.prop(cy, make_tree(cx + 11, cy - 2, var=2), [TREE])
    m.event(grove[0], grove[1], {'type': 'warp', 'map': 6, 'dest': 'thorn_in'})
    m.start = (village[0], village[1] - 1, 2)
    for (u, v) in ((20, 26), (25, 24), (18, 32), (26, 33)): m.spawn('slime', u, v, radius=3)
    for (u, v) in ((28, 31), (32, 34), (35, 30)): m.spawn('wolf', u, v, radius=4)
    for (u, v) in ((37, 41), (43, 39)): m.spawn('goblin', u, v, radius=3)
    m.spawn('troll', 26, 42, radius=3, size=2)
    m.spawn('chest', 44, 35, data=1, radius=0)
    # a chest on the most remote bit of land (needs the ship one day)
    far = max(((u, v) for u in range(n) for v in range(n) if land[u, v] and not m.logic[u, v]),
              key=lambda c: math.hypot(c[0] - 31.5, c[1] - 31.5))
    m.spawn('chest', far[0], far[1], data=2, radius=0, near=False)
    tool_nook(m, 1, (14, 46), 20, 'A CRACKED ROCK WALL', 94)
    return m

SHIP = [WATER[1], (40, 24, 16), (128, 84, 48), (240, 232, 208)]

def make_ship(cx, cy):
    """A moored caravel seen from the SW: hull, two masts, furled sails."""
    _, dk, hull, sail = SHIP
    cv = Canvas(cx - 30, cy - 52, 60, 62)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    deck = cv.mask([(X - 28, Y - 12), (X + 4, Y - 28), (X + 28, Y - 12), (X - 4, Y + 4)])
    cv.put(deck, hull)
    hullside = cv.mask([(X - 28, Y - 12), (X - 4, Y + 4), (X - 8, Y + 10), (X - 24, Y + 2)])
    cv.put(hullside, dk); cv.put(hullside & (ys % 4 == 0), hull)
    hull2 = cv.mask([(X - 4, Y + 4), (X + 28, Y - 12), (X + 24, Y - 4), (X - 8, Y + 10)])
    cv.put(hull2, hull); cv.put(hull2 & (ys % 4 == 0), dk)
    cv.put(cv.outline_of(deck | hullside | hull2), dk)
    for mx, my, h in ((X - 6, Y - 12, 36), (X + 10, Y - 18, 30)):
        cv.put((abs(xs + .5 - mx) <= 1) & (ys + .5 >= my - h) & (ys + .5 <= my), dk)
        sl = cv.mask([(mx - 11, my - h + 4), (mx + 11, my - h + 4), (mx + 9, my - h + 20), (mx - 9, my - h + 20)])
        cv.put(sl, sail); cv.put(sl & (xs + .5 > mx), (200, 196, 176)); cv.put(cv.outline_of(sl), dk)
    return cv

def make_temple_icon(cx, cy):
    _, dk, grey, white = MOUNT
    cv = Canvas(cx - 20, cy - 34, 40, 40)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    base = (abs(xs + .5 - X) <= 17) & (ys + .5 >= Y - 4) & (ys + .5 <= Y + 3)
    cv.put(base, grey); cv.put(cv.outline_of(base), dk)
    for px in (-13, -4, 5, 13):
        col = (abs(xs + .5 - X - px) <= 2) & (ys + .5 >= Y - 22) & (ys + .5 <= Y - 4)
        cv.put(col, white); cv.put(col & (xs + .5 - X - px > 0), grey); cv.put(cv.outline_of(col), dk)
    roof = cv.mask([(X - 19, Y - 22), (X + 19, Y - 22), (X, Y - 34)])
    cv.put(roof, grey); cv.put(roof & (xs > X), dk); cv.put(cv.outline_of(roof), dk)
    cv.put((abs(xs + .5 - X + 0) <= 3) & (ys + .5 >= Y - 14) & (ys + .5 <= Y - 4), (0, 0, 0))
    return cv

def build_halloway():
    n = 32
    m = MapDef('PORT HALLOWAY', 'town', n, T_WATER, 10)
    rng = lambda *a: shash(*a, 91)
    sea = lambda u, v: u >= 25 + (1 if (v * 7) % 5 == 0 else 0)
    for u in range(n):
        for v in range(n):
            if sea(u, v): m.T(u, v, T_WATER); m.solid(u, v)
            else: m.T(u, v, T_GRASS)
    for u in range(0, 16):
        for v in (14, 15): m.T(u, v, T_PATH)
    for u in range(7, 19):
        for v in range(10, 20): m.T(u, v, T_STONE)
    for u in range(19, 26):
        for v in (12, 13): m.T(u, v, T_PATH)                      # the jetty
    for v in range(4, 28):
        for u in (16, 17): m.T(u, v, T_PATH)
    houses = [(4, 6), (4, 20), (11, 4), (11, 24), (21, 5), (21, 20)]
    for (u0, v0) in houses:
        m.prop(centre(u0 + 1, v0, n)[1], make_house(u0, v0, 2, 2, 20, 14, n), [HOUSE])
        for du in range(2):
            for dv in range(2): m.solid(u0 + du, v0 + dv)
        m.T(u0, v0 - 1, T_PATH); m.T(u0 + 1, v0 - 1, T_PATH)
    lk = m.event(4, 6, {'type': 'sign', 'text': 'Locked.'})
    for (u0, v0) in houses[:-1]:
        for du in (0, 1): m.logic[u0 + du, v0] = (m.logic[u0 + du, v0] & 0x0F) | (lk << 4)
    jl = m.event(21, 20, {'type': 'scene', 'flag': 58, 'pre': 23, 'ops': bytes(SC_TEXT(53) + SC_TEXT(54) + SC_JOIN(4) + SC_FLAG(58) + SC_TEXT(55))})
    for du in (0, 1): m.logic[21 + du, 20] = (m.logic[21 + du, 20] & 0x0F) | (jl << 4)
    m.event(24, 12, {'type': 'ship', 'flag': 23, 'text': 'THE SHIP IS LAID UP'})
    m.scene([(8, 14), (8, 15)], 61, SC_TEXT(56) + SC_TAKEGP() + SC_TEXT(57) + SC_FIGHT(10) + SC_TEXT(58) + SC_GIVEGP() + SC_FLAG(61))
    # the moored ship, off the end of the jetty
    cx, cy = centre(26, 11, n)
    m.prop(cy + 8, make_ship(cx, cy), [SHIP])
    for du in (0, 1):
        for dv in (0, 1, 2): m.solid(26 + du, 10 + dv)
    occ = {(u0 + a, v0 + b) for (u0, v0) in houses for a in range(-1, 3) for b in range(-1, 3)}
    for u in range(-m.E, n + m.E):
        for v in range(-m.E, n + m.E):
            inside = 0 <= u < n and 0 <= v < n
            if u >= 22: continue
            edge = min(u, v, n - 1 - v)
            if inside:
                if edge >= 2 and not (edge == 2 and rng(u, v) < .3): continue
                if m.get(u, v) != T_GRASS or (u, v) in occ or m.logic[u, v]: continue
                if u <= 3 and 13 <= v <= 16: continue
            else:
                if u < 4 and 13 <= v <= 16: continue
            cx, cy = centre(u, v, n)
            if cx < -30 or cy < -10 or cy > 16 * n + 40: continue
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE])
            if inside: m.solid(u, v)
    eid = m.event(0, 14, {'type': 'warp', 'map': 17, 'u': 0, 'v': 0, 'dir': 0, 'dest': 'port_exit'})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    m.start = (1, 14, 1)
    m.spawn('woman', 9, 12, data=100, radius=0, dir=1, near=False)     # general goods
    m.spawn('man', 15, 12, data=101, radius=0, dir=1, near=False)      # smith's stall
    m.spawn('elder', 12, 18, data=110, radius=0, dir=1, near=False)    # innkeeper
    m.spawn('man', 14, 16, data=39, radius=1, dir=1)                   # a greeter
    m.spawn('child', 20, 14, data=42, radius=1, dir=1)
    m.spawn('crystal', 13, 14, data=0, radius=0, near=False)
    m.spawn('chest', 23, 10, data=31, radius=0, near=False)
    m.spawn('chest', 22, 26, data=122, radius=0)                # under the pier
    u1, v1 = free_near(m, 22, 11); m.spawn('child', u1, v1, data=151, radius=0, dir=1, near=False)      # the angler on the jetty
    u2, v2 = free_near(m, 10, 17); m.spawn('man', u2, v2, data=152, radius=0, dir=1, near=False)        # the arena master
    hint_npc(m, 15, 15, 148, 'man')
    return m

def build_saltmarch():
    n = 64
    m = MapDef('SALTMARCH COAST', 'world', n, T_WATER, 6)
    nz = value_noise(n, 7.0, 51); nz2 = value_noise(n, 5.0, 63); nz3 = value_noise(n, 4.0, 77)
    land = np.zeros((n, n), bool)
    for u in range(n):
        for v in range(n):
            edge = 36 + (nz[u, v] - .5) * 16 + 5 * math.sin(v / 9.0)
            land[u, v] = u < edge and v > 1 and v < n - 2
            if math.hypot(u - 36, v - 40) < 5.5 + nz2[u, v] * 2: land[u, v] = False       # a sheltered bay
    tunnel = (3, 32); port = (29, 30); temple = (22, 50)
    islet = [(47, 12), (48, 12), (47, 13), (48, 13)]
    for (u, v) in islet: land[u, v] = True
    def line(a, b):
        (u0, v0), (u1, v1) = a, b
        u, v = u0, v0; pts = [(u, v)]
        while (u, v) != (u1, v1):
            if abs(u1 - u) >= abs(v1 - v): u += 1 if u1 > u else -1
            else: v += 1 if v1 > v else -1
            pts.append((u, v))
        return pts
    road = line((tunnel[0] + 1, tunnel[1]), (port[0] - 1, port[1])) + line((24, 30), (22, 49))
    kind = np.zeros((n, n), np.int64)
    for u in range(n):
        for v in range(n):
            if nz3[u, v] > .58: kind[u, v] = 1
            if u + abs(v - 12) < 22 and nz2[u, v] > .4: kind[u, v] = 2
    for (u, v) in road: land[u, v] = True; kind[u, v] = 0
    for (cu, cv_) in (tunnel, port, temple):
        for du in range(-1, 2):
            for dv in range(-2, 2):
                if 0 <= cu + du < n and 0 <= cv_ + dv < n: kind[cu + du, cv_ + dv] = 0; land[cu + du, cv_ + dv] = True
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4; continue
            coast = any(not land[u + a, v + b] if 0 <= u + a < n and 0 <= v + b < n else True for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            m.T(u, v, T_SAND if (coast or u > 31) and kind[u, v] != 2 else T_GRASS)
            if coast and kind[u, v] == 1: kind[u, v] = 0
    for (u, v) in road: m.T(u, v, T_PATH)
    for u in range(n):
        for v in range(n):
            if not land[u, v]: continue
            cx, cy = centre(u, v, n)
            if kind[u, v] == 1:
                m.prop(cy, make_tree(cx, cy, small=True, var=0), [TREE]); m.logic[u, v] |= 2
            elif kind[u, v] == 2:
                m.prop(cy, make_mountain(cx, cy, (u + v) % 2 * .8), [MOUNT]); m.solid(u, v)
    cx, cy = centre(*tunnel, n); m.prop(cy, make_mine_icon(cx, cy), [MOUNT]); m.solid(*tunnel)
    m.event(tunnel[0], tunnel[1], {'type': 'warp', 'map': 1, 'dest': 'gate_exit'})
    cx, cy = centre(*port, n); m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(port[0], port[1], {'type': 'warp', 'map': 18, 'dest': 'port_in'})
    cx, cy = centre(*temple, n); m.prop(cy, make_temple_icon(cx, cy), [MOUNT]); m.solid(*temple)
    m.event(temple[0], temple[1], {'type': 'warp', 'map': 19, 'u': 15, 'v': 3, 'dir': 0})
    eid = m.event(63, 32, {'type': 'gate', 'flag': 60, 'map': 28, 'u': 1, 'v': 32, 'dir': 1, 'text': 'THE OPEN SEA'})      # sail east to the Sunsea Isles
    for v in range(20, 45): m.logic[63, v] = (m.logic[63, v] & 0x0F) | (eid << 4)
    eid = m.event(20, 63, {'type': 'gate', 'flag': 109, 'map': 56, 'u': 16, 'v': 2, 'dir': 0, 'text': 'THE FOG IS TOO THICK'})      # the Lantern lets the ship through to Mistmere
    for u in range(10, 40): m.logic[u, 63] = (m.logic[u, 63] & 0x0F) | (eid << 4)
    dock = next(((u, port[1]) for u in range(port[0] + 1, n) if not land[u, port[1]]), (n - 3, port[1]))
    m.dock = dock
    m.spawns.append(('ship', dock[0], dock[1], 1, 254, 0))
    m.tunnel = tunnel; m.port = port
    m.start = (tunnel[0] + 1, tunnel[1], 1)
    for (u, v) in ((10, 26), (14, 36), (18, 28)): m.spawn('slime', u, v, radius=3)
    for (u, v) in ((12, 40), (20, 34)): m.spawn('wolf', u, v, radius=4)
    for (u, v) in ((16, 44), (26, 24)): m.spawn('goblin', u, v, radius=3)
    m.spawn('chest', 8, 12, data=29, radius=0)
    m.spawn('chest', islet[0][0], islet[0][1], data=30, radius=0, near=False)      # on a sandbar: needs the ship one day
    return m

def make_pyramid_icon(cx, cy):
    _, dk, mid, lt = SANDG[0], SANDG[0], SANDG[1], SANDG[2]
    dk = (112, 80, 40)
    cv = Canvas(cx - 20, cy - 34, 40, 40)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    tri = cv.mask([(X - 19, Y + 2), (X + 19, Y + 2), (X, Y - 32)])
    cv.put(tri, lt); cv.put(tri & (xs > X), mid)
    for k in range(5, 34, 6):                                   # stepped courses
        cv.put(tri & (ys + .5 >= Y + 2 - k) & (ys + .5 < Y + 3 - k), dk)
    cv.put(cv.outline_of(tri), dk)
    cv.put((abs(xs + .5 - X) <= 3) & (ys + .5 >= Y - 8) & (ys + .5 <= Y + 2), (0, 0, 0))
    return cv

def build_sunsea():
    """Sunsea Isles (v0.6g): open sea with a desert island (Oasis of Kesh, the Tomb of the Sand King) and a few islets.
    The only way in is by ship from the east edge of the Saltmarch coast; the ship stays moored where you step ashore."""
    import dungeon as DG
    n = 64
    m = MapDef('SUNSEA ISLES', 'world', n, T_WATER, 6)
    nz = value_noise(n, 6.0, 101); nz2 = value_noise(n, 5.0, 113); nz3 = value_noise(n, 4.0, 127)
    land = np.zeros((n, n), bool)
    for u in range(n):
        for v in range(n):
            d = math.hypot(u - 44, v - 30) / 15.0
            land[u, v] = d + (nz[u, v] - .5) * .55 < 1.0
    for (cu, cv_, r) in ((16, 12, 3.2), (14, 52, 4.0), (30, 56, 2.6), (58, 8, 3.0), (58, 54, 3.4)):
        for u in range(n):
            for v in range(n):
                if math.hypot(u - cu, v - cv_) < r + (nz2[u, v] - .5) * 2: land[u, v] = True
    kesh = (DG.KESH_OW[0], DG.KESH_OW[1] + 1); tomb = (DG.TOMB_OW[0], DG.TOMB_OW[1] - 1)
    def line(a, b):
        (u0, v0), (u1, v1) = a, b
        u, v = u0, v0; pts = [(u, v)]
        while (u, v) != (u1, v1):
            if abs(u1 - u) >= abs(v1 - v): u += 1 if u1 > u else -1
            else: v += 1 if v1 > v else -1
            pts.append((u, v))
        return pts
    road = line((kesh[0] + 1, kesh[1] - 1), (tomb[0] - 1, tomb[1] + 1)) + line((tomb[0] - 1, tomb[1] + 1), (tomb[0], tomb[1] + 1))
    kind = np.zeros((n, n), np.int64)
    for u in range(n):
        for v in range(n):
            if nz3[u, v] > .60: kind[u, v] = 1
            if nz2[u, v] > .72 and nz[u, v] > .5: kind[u, v] = 2
    for (u, v) in road: land[u, v] = True; kind[u, v] = 0
    for (cu, cv_) in (kesh, tomb):
        for du in range(-1, 2):
            for dv in range(-2, 3):
                if 0 <= cu + du < n and 0 <= cv_ + dv < n: kind[cu + du, cv_ + dv] = 0; land[cu + du, cv_ + dv] = True
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4; continue
            m.T(u, v, T_SAND)
    for (u, v) in road: m.T(u, v, T_PATH)
    for u in range(n):
        for v in range(n):
            if not land[u, v]: continue
            cx, cy = centre(u, v, n)
            if kind[u, v] == 1:
                m.prop(cy, make_tree(cx, cy, small=True, var=0), [TREE]); m.logic[u, v] |= 2
            elif kind[u, v] == 2:
                m.prop(cy, make_mountain(cx, cy, (u + v) % 2 * .8), [MOUNT]); m.solid(u, v)
    cx, cy = centre(*kesh, n); m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(kesh[0], kesh[1], {'type': 'warp', 'map': 29, 'u': 1, 'v': 14, 'dir': 1})
    cx, cy = centre(*tomb, n); m.prop(cy, make_pyramid_icon(cx, cy), [SANDW]); m.solid(*tomb)
    m.event(tomb[0], tomb[1], {'type': 'warp', 'map': 23, 'u': 15, 'v': 3, 'dir': 0})
    eid = m.event(0, 32, {'type': 'warp', 'map': 17, 'u': 62, 'v': 32, 'dir': 3})
    for v in range(20, 45): m.logic[0, v] = (m.logic[0, v] & 0x0F) | (eid << 4)
    eid = m.event(32, 0, {'type': 'gate', 'flag': 60, 'map': 31, 'u': 32, 'v': 61, 'dir': 2, 'text': 'THE OPEN SEA'})      # sail north to the Frostlands
    for u in range(20, 45): m.logic[u, 0] = (m.logic[u, 0] & 0x0F) | (eid << 4)
    m.spawns.append(('ship', 2, 32, 1, 254, 0))
    m.start = (1, 32, 1)
    for (u, v) in ((40, 26), (46, 36), (36, 28)): m.spawn('scarab', u, v, radius=3)
    for (u, v) in ((43, 30), (52, 31)): m.spawn('mummy', u, v, radius=3)
    for (u, v) in ((38, 38), (48, 22)): m.spawn('scarab', u, v, radius=3)
    m.spawn('chest', 16, 12, data=55, radius=0, near=False)          # islet cache
    tool_nook(m, 28, (54, 40), 33, 'A SUN BEAM BLOCKS WAY', 95)
    return m

def build_kesh():
    """Oasis of Kesh (v0.6g): a desert port town. Shops, an inn, rumours, and the Thieves' Guild warehouse (Corvin's quest)."""
    import dungeon as DG
    n = 32
    m = MapDef('OASIS OF KESH', 'town', n, T_SAND, 10)
    rng = lambda *a: shash(*a, 53)
    for u in range(n):
        for v in range(n): m.T(u, v, T_SAND)
    for u in range(0, 16):
        for v in (14, 15): m.T(u, v, T_PATH)
    for u in range(7, 19):
        for v in range(10, 20): m.T(u, v, T_STONE)
    for v in range(4, 28):
        for u in (16, 17): m.T(u, v, T_PATH)
    for u in range(21, 28):                                            # the oasis pool
        for v in range(11, 18):
            if (u - 24) ** 2 + (v - 14) ** 2 * 1.3 < 12:
                m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4
    houses = [(4, 6), (4, 20), (11, 4), (11, 24), (21, 4), (24, 22)]
    for (u0, v0) in houses:
        m.prop(centre(u0 + 1, v0, n)[1], make_house(u0, v0, 2, 2, 20, 14, n), [HOUSE])
        for du in range(2):
            for dv in range(2): m.solid(u0 + du, v0 + dv)
        m.T(u0, v0 - 1, T_PATH); m.T(u0 + 1, v0 - 1, T_PATH)
    lk = m.event(4, 6, {'type': 'sign', 'text': 'Locked.'})
    for (u0, v0) in houses[:-1]:
        for du in (0, 1): m.logic[u0 + du, v0] = (m.logic[u0 + du, v0] & 0x0F) | (lk << 4)
    # Corvin's quest: the old salt warehouse. Stepping up to it with Corvin freed starts the scene; then the door opens.
    m.scene([(24, 20), (25, 20), (23, 21), (24, 21), (25, 21), (26, 21)], 62, SC_TEXT(66) + SC_FLAG(62), pre=58, need=4)
    m.event(24, 22, {'type': 'gate', 'flag': 62, 'map': 30, 'u': 15, 'v': 3, 'dir': 0, 'text': 'BOLTED FROM INSIDE'})
    gl = m.logic[24, 22] >> 4
    m.logic[25, 22] = (m.logic[25, 22] & 0x0F) | (gl << 4)
    # the way back to the Sunsea map
    eid = m.event(0, 14, {'type': 'warp', 'map': 28, 'u': DG.KESH_OW[0], 'v': DG.KESH_OW[1], 'dir': 3})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    occ = {(u0 + a, v0 + b) for (u0, v0) in houses for a in range(-1, 3) for b in range(-1, 3)}
    for u in range(n):
        for v in range(n):
            if m.get(u, v) != T_SAND or (u, v) in occ or m.logic[u, v] or rng(u, v) > .13: continue
            if 7 <= u <= 18 and 10 <= v <= 19: continue
            if v in (14, 15) or u in (16, 17) or (u <= 3 and 12 <= v <= 17): continue
            if min(u, v, n - 1 - u, n - 1 - v) < 1: continue
            cx, cy = centre(u, v, n)
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE]); m.solid(u, v)
    m.start = (1, 14, 1)
    m.spawn('woman', 9, 12, data=100, radius=0, dir=1, near=False)     # general goods
    m.spawn('man', 15, 12, data=101, radius=0, dir=1, near=False)      # smith's stall
    m.spawn('elder', 12, 18, data=110, radius=0, dir=1, near=False)    # innkeeper
    m.spawn('elder', 12, 11, data=59, radius=0, dir=1, near=False)     # the elder (the Tomb)
    m.spawn('child', 19, 14, data=63, radius=1, dir=1)                 # the warehouse rumour
    m.spawn('man', 14, 17, data=64, radius=1, dir=1)                   # a guard
    m.spawn('woman', 18, 18, data=130, radius=1, dir=1)
    m.spawn('crystal', 13, 14, data=0, radius=0, near=False)
    m.spawn('chest', 22, 9, data=54, radius=0, near=False)
    m.spawn('chest', 26, 25, data=106, radius=0)               # the Lantern, behind the stalls
    m.spawn('chest', 27, 6, data=108, radius=0)                # hidden behind a barrel
    m.scene([(8, 17), (8, 18)], 112, SC_TEXT(114) + SC_FIGHT(13) + SC_TEXT(115) + SC_GIVEITEM(47) + SC_FLAG(112), pre=34, need=1)
    secret_tome(m, 126, 152, 15)
    return m

def build_frostlands():
    """Frostlands (v0.7c): a snowbound continent reached by ship from the north edge of the Sunsea Isles.
    Hearthholm (town), Wyrmcrest (village, Ysolde) and the Frostspire Citadel (Dungeon 5)."""
    import dungeon as DG
    n = 64
    m = MapDef('FROSTLANDS', 'snow', n, T_WATER, 6)
    nz = value_noise(n, 6.0, 141); nz2 = value_noise(n, 5.0, 153); nz3 = value_noise(n, 4.0, 167)
    land = np.zeros((n, n), bool)
    for u in range(n):
        for v in range(n):
            d = math.hypot((u - 32) / 27.0, (v - 32) / 25.0)
            land[u, v] = d + (nz[u, v] - .5) * .5 < 1.0
    hearth = (22, 44); wyrm = (44, 22); spire = (30, 10); grove = (46, 46)
    def line(a, b):
        (u0, v0), (u1, v1) = a, b
        u, v = u0, v0; pts = [(u, v)]
        while (u, v) != (u1, v1):
            if abs(u1 - u) >= abs(v1 - v): u += 1 if u1 > u else -1
            else: v += 1 if v1 > v else -1
            pts.append((u, v))
        return pts
    road = line((32, 57), (hearth[0] + 1, hearth[1] + 1)) + line((hearth[0] + 1, hearth[1] + 1), (hearth[0] + 1, hearth[1])) \
        + line((32, 57), (32, 30)) + line((32, 30), (wyrm[0] - 1, wyrm[1])) + line((32, 30), (spire[0], spire[1] + 1)) + line((32, 48), (grove[0] - 1, grove[1]))
    kind = np.zeros((n, n), np.int64)
    for u in range(n):
        for v in range(n):
            if nz3[u, v] > .55: kind[u, v] = 1
            if (u + (n - v)) > 70 + (nz[u, v] - .5) * 14 and nz2[u, v] > .35: kind[u, v] = 2      # the Wyrmcrest Peaks, north-east
    for (u, v) in road: land[u, v] = True; kind[u, v] = 0
    for (cu, cv_) in (hearth, wyrm, spire, grove):
        for du in range(-1, 2):
            for dv in range(-2, 3):
                if 0 <= cu + du < n and 0 <= cv_ + dv < n: kind[cu + du, cv_ + dv] = 0; land[cu + du, cv_ + dv] = True
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4; continue
            m.T(u, v, T_SAND)
    for (u, v) in road: m.T(u, v, T_PATH)
    for u in range(n):
        for v in range(n):
            if not land[u, v]: continue
            cx, cy = centre(u, v, n)
            if kind[u, v] == 1:
                m.prop(cy, make_tree(cx, cy, small=True, var=0), [TREE]); m.logic[u, v] |= 2
            elif kind[u, v] == 2:
                m.prop(cy, make_mountain(cx, cy, (u + v) % 2 * .8), [MOUNT]); m.solid(u, v)
    cx, cy = centre(*hearth, n); m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(hearth[0], hearth[1], {'type': 'warp', 'map': 32, 'u': 1, 'v': 14, 'dir': 1})
    cx, cy = centre(*wyrm, n); m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(wyrm[0], wyrm[1], {'type': 'warp', 'map': 33, 'u': 1, 'v': 14, 'dir': 1})
    cx, cy = centre(*spire, n); m.prop(cy, make_tower_icon(cx, cy), [MOUNT]); m.solid(*spire)
    m.event(spire[0], spire[1], {'type': 'gate', 'flag': 37, 'map': 34, 'u': 15, 'v': 3, 'dir': 0, 'text': 'SEE WYRMCREST FIRST'})
    cx, cy = centre(*grove, n)                      # two tall frosted trees flank the way into the Frozen Grove
    m.prop(cy, make_tree(cx - 11, cy - 2, var=1), [TREE]); m.prop(cy, make_tree(cx + 11, cy - 2, var=2), [TREE])
    m.event(grove[0], grove[1], {'type': 'gate', 'flag': 37, 'map': 40, 'u': 1, 'v': 14, 'dir': 1, 'text': 'SEE WYRMCREST FIRST'})
    m.grove = grove
    eid = m.event(32, 63, {'type': 'warp', 'map': 28, 'u': 32, 'v': 2, 'dir': 2})
    for u in range(20, 45): m.logic[u, 63] = (m.logic[u, 63] & 0x0F) | (eid << 4)
    eid = m.event(32, 0, {'type': 'skygate', 'map': 41, 'u': 32, 'v': 60, 'dir': 2, 'text': 'ONLY THE SKYLARK FLIES'})      # fly north into Skyreach
    for u in range(20, 45): m.logic[u, 0] = (m.logic[u, 0] & 0x0F) | (eid << 4)
    m.spawns.append(('ship', 32, 61, 1, 254, 0))
    m.start = (32, 61, 2)
    m.hearth = hearth; m.wyrm = wyrm
    for (u, v) in ((28, 50), (36, 46), (30, 38), (40, 34)): m.spawn('snowwolf', u, v, radius=3)
    for (u, v) in ((26, 28), (38, 28), (34, 16)): m.spawn('icebat', u, v, radius=3)
    m.spawn('chest', 12, 40, data=78, radius=0, near=False) if m.free(12, 40, 1) else None
    tool_nook(m, 31, (36, 52), 76, 'A BLOCK OF ICE', 103)
    return m

def _snow_town(name, extra_npcs):
    n = 32
    m = MapDef(name, 'snowtown', n, T_SAND, 10)
    rng = lambda *a: shash(*a, 67)
    for u in range(n):
        for v in range(n): m.T(u, v, T_SAND)
    for u in range(0, 16):
        for v in (14, 15): m.T(u, v, T_PATH)
    for u in range(7, 19):
        for v in range(10, 20): m.T(u, v, T_STONE)
    for v in range(4, 28):
        for u in (16, 17): m.T(u, v, T_PATH)
    houses = [(4, 6), (4, 20), (11, 4), (11, 24), (21, 5), (22, 21)]
    for (u0, v0) in houses:
        m.prop(centre(u0 + 1, v0, n)[1], make_house(u0, v0, 2, 2, 20, 14, n), [HOUSE])
        for du in range(2):
            for dv in range(2): m.solid(u0 + du, v0 + dv)
        m.T(u0, v0 - 1, T_PATH); m.T(u0 + 1, v0 - 1, T_PATH)
    lk = m.event(4, 6, {'type': 'sign', 'text': 'Locked.'})
    for (u0, v0) in houses:
        for du in (0, 1): m.logic[u0 + du, v0] = (m.logic[u0 + du, v0] & 0x0F) | (lk << 4)
    occ = {(u0 + a, v0 + b) for (u0, v0) in houses for a in range(-1, 3) for b in range(-1, 3)}
    for u in range(n):
        for v in range(n):
            if m.get(u, v) != T_SAND or (u, v) in occ or m.logic[u, v] or rng(u, v) > .12: continue
            if 7 <= u <= 18 and 10 <= v <= 19: continue
            if v in (14, 15) or u in (16, 17) or (u <= 3 and 12 <= v <= 17): continue
            if min(u, v, n - 1 - u, n - 1 - v) < 1: continue
            cx, cy = centre(u, v, n)
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE]); m.solid(u, v)
    m.start = (1, 14, 1)
    m.spawn('crystal', 13, 14, data=0, radius=0, near=False)
    for (typ, u, v, data, rad) in extra_npcs: m.spawn(typ, u, v, data=data, radius=rad, dir=1, near=(rad > 0))
    return m

def build_hearthholm():
    import dungeon as DG
    m = _snow_town('HEARTHHOLM', [('woman', 9, 12, 100, 0), ('man', 15, 12, 101, 0), ('elder', 12, 18, 110, 0), ('elder', 12, 11, 86, 0),
                                   ('child', 19, 14, 88, 1), ('man', 14, 17, 131, 1), ('woman', 18, 18, 90, 1)])
    eid = m.event(0, 14, {'type': 'warp', 'map': 31, 'u': 23, 'v': 44, 'dir': 3})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    m.spawn('chest', 22, 12, data=79, radius=0, near=False)
    m.spawn('chest', 27, 24, data=109, radius=0)                # under the bridge
    ug, vg = free_near(m, 14, 12); m.spawn('man', ug, vg, data=153, radius=0, dir=1, near=False)         # a Runestones gambler
    m.scene([(8, 17), (8, 18)], 113, SC_TEXT(116) + SC_FIGHT(7) + SC_TEXT(117) + SC_GIVEITEM(48) + SC_GIVEITEM(51) + SC_FLAG(113), pre=34, need=2)
    hint_npc(m, 10, 10, 147)
    return m

def build_wyrmcrest():
    m = _snow_town('WYRMCREST', [('elder', 12, 18, 110, 0), ('man', 15, 12, 133, 0), ('man', 14, 17, 134, 1), ('elder', 12, 11, 93, 0)])
    eid = m.event(0, 14, {'type': 'warp', 'map': 31, 'u': 43, 'v': 22, 'dir': 3})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    # Ysolde waits by the well; she joins once the Sand King is down (Act II)
    m.spawn('ysolde', 12, 13, data=79, radius=0, dir=3)
    ys = len(m.spawns) - 1
    m.scene([(9, 14), (9, 15), (10, 14), (10, 15)], 37, SC_TEXT(79) + SC_TEXT(80) + SC_JOIN(5) + SC_REMOVE(ys) + SC_TEXT(81) + SC_FLAG(37), pre=34)
    m.scene([(8, 17), (8, 18)], 115, SC_TEXT(120) + SC_GIVEITEM(43) + SC_TEXT(121) + SC_FLAG(115), pre=37, need=5)
    eid = m.event(31, 14, {'type': 'warp', 'map': 57, 'u': 15, 'v': 3, 'dir': 0})      # the last road north: the Ancient Wyrm's mountain
    m.logic[31, 15] = (m.logic[31, 15] & 0x0F) | (eid << 4)
    return m

def build_frozengrove():
    """The Frozen Grove (v0.7c): an old forest sealed in ice. Fight along the winding path to Bramble in the clearing."""
    n = 32
    m = MapDef('FROZEN GROVE', 'snowtown', n, T_SAND, 10)
    rng = lambda *a: shash(*a, 79)
    for u in range(n):
        for v in range(n): m.T(u, v, T_SAND)
    # a winding path: west gate (0,14) -> bends -> the clearing in the east
    pts = [(0, 14), (6, 14), (6, 8), (12, 8), (12, 20), (18, 20), (18, 11), (25, 11)]
    path = set()
    for (a, b) in zip(pts, pts[1:]):
        (u0, v0), (u1, v1) = a, b
        u, v = u0, v0
        while True:
            for du in (0, 1):
                for dv in (0, 1):
                    if 0 <= u + du < n and 0 <= v + dv < n: path.add((u + du, v + dv))
            if (u, v) == (u1, v1): break
            if u != u1: u += 1 if u1 > u else -1
            else: v += 1 if v1 > v else -1
    clearing = {(u, v) for u in range(24, 30) for v in range(8, 15)}
    path |= clearing
    for (u, v) in path: m.T(u, v, T_PATH)
    eid = m.event(0, 14, {'type': 'warp', 'map': 31, 'u': 45, 'v': 46, 'dir': 3})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    for u in range(-m.E, n + m.E):
        for v in range(-m.E, n + m.E):
            inside = 0 <= u < n and 0 <= v < n
            if (u, v) in path or (inside and m.logic[u, v]): continue
            if inside and rng(u, v) < .08: continue
            if not inside and u < 4 and 12 <= v <= 17: continue
            cx, cy = centre(u, v, n)
            if cx < -30 or cy < -10 or cy > 16 * n + 40: continue
            m.prop(cy, make_tree(cx, cy, var=int(rng(u, v, 3) * 3)), [TREE])
            if inside: m.solid(u, v)
    m.start = (1, 14, 1)
    # entering the grove: one of the party senses something and goes off alone (compulsory event)
    m.scene([(2, 14), (2, 15), (3, 14), (3, 15)], 84, SC_TEXT(94) + SC_DEPART2() + SC_FLAG(84))
    m.spawn('bramble', 27, 11, data=71, radius=0, dir=3, near=False)
    br = len(m.spawns) - 1
    m.scene([(24, 10), (24, 11), (24, 12)], 36, SC_TEXT(71) + SC_TEXT(72) + SC_TEXT(73) + SC_JOIN(6) + SC_REMOVE(br) + SC_TEXT(74) + SC_FLAG(36), pre=37)
    for (u, v) in ((6, 11), (9, 8), (12, 14), (15, 20), (18, 15), (21, 11), (22, 11)): m.spawn('snowwolf' if (u + v) % 2 else 'icebat', u, v, radius=2)
    m.spawn('crystal', 12, 12, data=0, radius=0)
    m.spawn('chest', 15, 21, data=78, radius=0) if False else None
    secret_tome(m, 125, 151, 14)
    return m

def tool_nook(m, mapid, hint, flag, text, chest_id):
    """A hidden 2x2 nook ringed by mountains on an overworld map: a field tool opens the seal (a gate event on the ring), the chest waits inside,
    and a return tile leads back out. Used for the Lake Pearls."""
    hu, hv = hint
    best = None
    for r in range(0, 40):
        for du in range(-r, r + 1):
            for dv in range(-r, r + 1):
                if max(abs(du), abs(dv)) != r: continue
                u, v = hu + du, hv + dv
                if all(0 <= u + a < m.n and 0 <= v + b < m.n and m.free(u + a, v + b, 1) and m.get(u + a, v + b) in (T_GRASS, T_SAND) for a in range(-2, 4) for b in range(-1, 3)):
                    best = (u, v); break
            if best: break
        if best: break
    assert best, ('no room for a nook', m.name)
    u, v = best
    m.spawn('chest', u + 1, v, data=chest_id, radius=0, near=False)
    for a in range(-1, 3):
        for b in range(-1, 3):
            if 0 <= a <= 1 and 0 <= b <= 1: continue
            cu, cv_ = u + a, v + b
            cx, cy = centre(cu, cv_, m.n); m.prop(cy, make_mountain(cx, cy, (cu + cv_) % 2 * .8), [MOUNT]); m.solid(cu, cv_)
    m.event(u - 1, v, {'type': 'gate', 'flag': flag, 'map': mapid, 'u': u, 'v': v, 'dir': 1, 'text': text})
    m.event(u, v + 1, {'type': 'warp', 'map': mapid, 'u': u - 2, 'v': v, 'dir': 3})

def free_near(m, u, v):
    for r in range(0, 20):
        for du in range(-r, r + 1):
            for dv in range(-r, r + 1):
                if max(abs(du), abs(dv)) == r and 0 <= u + du < m.n and 0 <= v + dv < m.n and m.free(u + du, v + dv, 1) and m.get(u + du, v + dv) in (T_GRASS, T_SAND, T_PATH, T_STONE):
                    return (u + du, v + dv)
    raise SystemExit(('no free tile near', m.name, u, v))

def secret_tome(m, flag, dlg, item):
    """hidden capstone tome: story scene on the reachable tile farthest from the map's start"""
    from collections import deque
    su, sv = m.start[0], m.start[1]
    dist = {(su, sv): 0}; q = deque([(su, sv)])
    while q:
        u, v = q.popleft()
        for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = u + du, v + dv
            if (a, b) in dist or not (0 <= a < m.n and 0 <= b < m.n): continue
            if m.logic[a, b] or m.get(a, b) == T_WATER: continue
            dist[(a, b)] = dist[(u, v)] + 1; q.append((a, b))
    cands = sorted(((d, k) for k, d in dist.items() if m.free(k[0], k[1], 1)), reverse=True)
    u, v = cands[0][1]
    m.scene([(u, v)], flag, SC_TEXT(dlg) + SC_GIVEITEM(item) + SC_FLAG(flag))
    return (u, v)

def hint_npc(m, u, v, dlg, kind='woman'):
    ux, vx = free_near(m, u, v); m.spawn(kind, ux, vx, data=dlg, radius=0, dir=1, near=False)

def build_mistmere():
    """Mistmere Isle (v1.0a): not on any map. A fog-ringed island where the Lady of the Lake waits with the stone."""
    n = 32
    m = MapDef('MISTMERE ISLE', 'world', n, T_WATER, 6)
    for u in range(n):
        for v in range(n):
            if math.hypot(u - 16, v - 18) < 7.5:
                m.T(u, v, T_SAND if math.hypot(u - 16, v - 18) > 6.2 else T_GRASS)
            else:
                m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4
    for (u, v) in ((11, 16), (21, 17), (12, 22), (20, 22), (14, 12), (18, 12)):
        cx, cy = centre(u, v, n); m.prop(cy, make_tree(cx, cy, var=1), [TREE]); m.logic[u, v] |= 2
    eid = m.event(16, 0, {'type': 'warp', 'map': 17, 'u': 24, 'v': 61, 'dir': 2})
    for u in range(6, 27): m.logic[u, 0] = (m.logic[u, 0] & 0x0F) | (eid << 4)
    m.spawns.append(('ship', 16, 3, 1, 254, 0))
    m.start = (16, 2, 0)
    m.spawn('lady', 16, 15, data=111, radius=0, dir=1, near=False)
    m.spawn('chest', 14, 19, data=105, radius=0, near=False)
    m.scene([(15, 17), (16, 17), (17, 17)], 110, SC_TEXT(111) + SC_TEXT(112) + SC_FIGHT(25) + SC_TEXT(113) + SC_GIVEITEM(46) + SC_GIVEITEM(52) + SC_FLAG(110), pre=0xEF, need=0)
    return m

def build_summit():
    """Wyrmcrest Summit (v1.0a): the Ancient Wyrm's mountain, a superboss above the last road north of Wyrmcrest."""
    import dungeon as DG
    rects = [(12, 2, 19, 8), (15, 9, 15, 14), (8, 15, 23, 28)]
    m = DG.Dungeon('WYRMCREST SUMMIT', rects, [(15, 2), (16, 2)], area='frost')
    m.stairs_event([(15, 2), (16, 2)], DG.warp(33, 30, 14, 2))
    m.start = (15, 3, 0)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 12, 27, data=110, radius=0, near=False)
    m.spawn('ancientwyrm', 14, 20, radius=0, near=False)
    return m

def build_skyreach():
    """Skyreach (v0.8a): floating islands in the sky, reached only by the Skylark. Aerie monastery and the Sanctum of Winds."""
    n = 64
    m = MapDef('SKYREACH', 'sky', n, T_WATER, 6)
    nz = value_noise(n, 6.0, 181); nz2 = value_noise(n, 5.0, 193)
    land = np.zeros((n, n), bool)
    for u in range(n):
        for v in range(n):
            land[u, v] = math.hypot((u - 32) / 12.0, (v - 30) / 10.5) + (nz[u, v] - .5) * .6 < 1.0
    isl = [(10, 10, 3.2, 83), (52, 12, 3.0, 84), (8, 50, 4.0, 85), (54, 50, 3.4, 86), (32, 53, 3.0, 87)]
    for (cu, cv_, r, _) in isl:
        for u in range(n):
            for v in range(n):
                if math.hypot(u - cu, v - cv_) < r + (nz2[u, v] - .5) * 2: land[u, v] = True
    aerie = (28, 31); sanct = (37, 23); citad = (32, 8)
    for (cu, cv_) in (aerie, sanct, citad):
        for du in range(-1, 2):
            for dv in range(-2, 3): land[cu + du, cv_ + dv] = True
    for u in range(n):
        for v in range(n):
            if not land[u, v]: m.T(u, v, T_WATER); m.solid(u, v); m.logic[u, v] |= 4; continue
            m.T(u, v, T_GRASS)
    for u in range(n):
        for v in range(n):
            if not land[u, v] or any(abs(u - a) <= 1 and abs(v - b) <= 2 for (a, b) in (aerie, sanct, citad)): continue
            if nz2[u, v] > .78:
                cx, cy = centre(u, v, n); m.prop(cy, make_tree(cx, cy, small=True, var=0), [TREE]); m.logic[u, v] |= 2
    cx, cy = centre(*aerie, n); m.prop(cy, make_village_icon(cx, cy, n), [HOUSE])
    m.event(aerie[0], aerie[1], {'type': 'warp', 'map': 42, 'u': 1, 'v': 14, 'dir': 1})
    cx, cy = centre(*citad, n); m.prop(cy, make_tower_icon(cx, cy), [MOUNT]); m.solid(*citad)
    m.event(citad[0], citad[1], {'type': 'gate', 'flag': 93, 'map': 48, 'u': 15, 'v': 3, 'dir': 0, 'text': 'THE SKY IS QUIET HERE'})
    cx, cy = centre(*sanct, n); m.prop(cy, make_temple_icon(cx, cy), [MOUNT]); m.solid(*sanct)
    m.event(sanct[0], sanct[1], {'type': 'warp', 'map': 43, 'u': 15, 'v': 3, 'dir': 0})
    eid = m.event(32, 63, {'type': 'warp', 'map': 31, 'u': 32, 'v': 2, 'dir': 0})
    for u in range(20, 45): m.logic[u, 63] = (m.logic[u, 63] & 0x0F) | (eid << 4)
    m.start = (32, 60, 2)
    m.aerie = aerie; m.sanct = sanct
    for (u, v) in ((26, 27), (33, 30), (30, 34), (35, 27)): m.spawn('harpy', u, v, radius=3)
    for (u, v) in ((31, 26), (34, 33)): m.spawn('cultist', u, v, radius=3)
    for (cu, cv_, r, cid) in isl:
        if m.free(cu, cv_, 1): m.spawn('chest', cu, cv_, data=cid, radius=0, near=False)
    tool_nook(m, 41, (30, 40), 92, 'A GAP OF WIND', 104)
    return m

def build_aerie():
    import dungeon as DG
    m = _snow_town('AERIE', [('woman', 9, 12, 100, 0), ('man', 15, 12, 101, 0), ('elder', 12, 18, 110, 0), ('elder', 12, 11, 95, 0),
                              ('man', 19, 14, 96, 1), ('man', 14, 17, 132, 1), ('woman', 18, 18, 98, 1)])
    eid = m.event(0, 14, {'type': 'warp', 'map': 41, 'u': 27, 'v': 31, 'dir': 3})
    m.logic[0, 15] = (m.logic[0, 15] & 0x0F) | (eid << 4)
    m.spawn('chest', 27, 5, data=111, radius=0)                # a bell loft
    m.scene([(8, 17), (8, 18)], 114, SC_TEXT(118) + SC_FIGHT(6) + SC_TEXT(119) + SC_GIVEITEM(49) + SC_FLAG(114), pre=34, need=3)
    m.scene([(8, 12), (8, 13)], 117, SC_TEXT(124) + SC_FIGHT(8) + SC_TEXT(125) + SC_GIVEITEM(45) + SC_FLAG(117), pre=38, need=7)
    return m

def build_vault():
    """The Thieves' Guild vault (v0.6g): Corvin's personal quest, one floor under the Kesh warehouse."""
    import dungeon as DG
    rects = [(12, 2, 19, 8), (15, 9, 16, 12), (9, 13, 22, 19), (15, 20, 16, 23), (11, 24, 20, 29)]
    m = DG.Dungeon('GUILD VAULT', rects, [(15, 2), (16, 2)], area='mine')
    m.stairs_event([(15, 2), (16, 2)], DG.warp(29, 24, 23, 0))
    m.start = (15, 3, 0)
    m.spawn('crystal', 13, 4, data=0, radius=0, near=False)
    m.spawn('chest', 12, 27, data=56, radius=0, near=False)      # Whisper
    m.spawn('chest', 19, 27, data=57, radius=0, near=False)      # 600 GP
    m.spawn('chest', 15, 28, data=58, radius=0, near=False)      # Shadowpelt
    m.spawn('guildmaster', 15, 25, radius=0, near=False)
    DG.mobs(m, [('wolf', 11, 15, 2), ('wolf', 20, 17, 2), ('goblin', 14, 18, 2), ('goblin', 18, 14, 2)])
    return m

# ============================================================== map -> GBC data
def render_map(m, pals):
    n, E = m.n, m.E
    W, H = 32 * n, 16 * n
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    Yp = Y - 8 * n
    U = np.floor_divide(X + 2 * Yp, 32); V = np.floor_divide(X - 2 * Yp, 32)
    lu = np.mod(X + 2 * Yp, 32); lv = np.mod(X - 2 * Yp, 32)
    Ui = np.clip(U + E, 0, n + 2 * E - 1); Vi = np.clip(V + E, 0, n + 2 * E - 1)
    TT = m.terr[Ui, Vi]
    img = np.zeros((H, W, 3), np.uint8)
    for t in np.unique(TT):
        sel = TT == t
        idx = tex(int(t), lu[sel], lv[sel], U[sel], V[sel])
        cols = np.array(terr_colors(m.area, int(t)), np.uint8)
        img[sel] = cols[idx]
    if m.ground_painter: m.ground_painter(img)
    pmask = np.zeros((H, W), bool); pbase = np.full((H, W), -1, np.int64)
    for base_y, x0, cv, _ in sorted(m.props, key=lambda p: (p[0], p[1])):
        x0, y0 = cv.x0, cv.y0
        sx0, sy0 = max(0, -x0), max(0, -y0)
        sx1, sy1 = min(cv.w, W - x0), min(cv.h, H - y0)
        if sx1 <= sx0 or sy1 <= sy0: continue
        a = cv.a[sy0:sy1, sx0:sx1]
        tgt = (slice(y0 + sy0, y0 + sy1), slice(x0 + sx0, x0 + sx1))
        img[tgt][a] = cv.rgb[sy0:sy1, sx0:sx1][a]
        pmask[tgt] |= a
        pb = pbase[tgt]; pb[a] = base_y; pbase[tgt] = pb
    return img, pmask, pbase

def _prop_pals():
    import interiors as IN
    import dungeon as DG
    return {id(p) for p in (TREE, MOUNT, HOUSE, BARN, IN.FURN, IN.CLOTH, IN.METAL, DG.WALLP)}

class TileSet:
    def __init__(s, limit):
        s.tiles = []; s.index = {}; s.limit = limit
    def add(s, t):
        k = t.tobytes()
        if k in s.index: return s.index[k]
        tid = len(s.tiles); s.tiles.append(t.copy())
        for fx in (0, 1):
            for fy in (0, 1):
                tt = t
                if fx: tt = tt[:, ::-1]
                if fy: tt = tt[::-1, :]
                kk = np.ascontiguousarray(tt).tobytes()
                if kk not in s.index: s.index[kk] = (tid, fx, fy)
        return s.index[k]

def convert_map(m, pals, tileset_limit=432):
    img, pmask, pbase = render_map(m, pals)
    H, W, _ = img.shape
    P = np.array(pals, np.float64)              # (7,4,3)
    PP = _prop_pals(); is_prop = np.array([id(p) in PP for p in pals])
    ts = TileSet(tileset_limit)
    memo = {}
    ch, cw = H // 8, W // 8
    cells = np.zeros((ch, cw, 3), np.int64)     # tile, attr, occ
    out_img = np.zeros_like(img)
    worst = 0
    for cy in range(ch):
        for cx in range(cw):
            blk = img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
            pm = pmask[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
            key = blk.tobytes() + pm.tobytes()
            if key not in memo:
                b = blk.reshape(-1, 3).astype(np.float64); pmf = pm.reshape(-1)
                d = ((b[:, None, None, :] - P[None]) ** 2).sum(-1)       # (64,7,4)
                best = None
                for p in range(len(pals)):
                    if pmf.any():
                        dp = d[:, p, 1:].min(1); ip = d[:, p, 1:].argmin(1) + 1
                        if is_prop[p]:
                            dg = d[:, p, 0]; ig = np.zeros(64, np.int64)
                        else:
                            dg = d[:, p, :].min(1); ig = d[:, p, :].argmin(1)
                        e = np.where(pmf, dp, dg).sum(); idx = np.where(pmf, ip, ig)
                    else:
                        e = d[:, p, :].min(1).sum(); idx = d[:, p, :].argmin(1)
                    if best is None or e < best[0]: best = (e, p, idx)
                memo[key] = best
            e, p, idx = memo[key]
            worst = max(worst, e / 64)
            t = idx.reshape(8, 8).astype(np.uint8)
            tid, fx, fy = ts.add(t)
            bank = 1 if tid >= 256 else 0
            attr = p | (bank << 3) | (fx << 5) | (fy << 6)
            occ = 0
            if pm.any():
                base = int(pbase[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8][pm].max())
                occ = max(1, min(255, base - cy * 8))
            cells[cy, cx] = (tid & 0xFF, attr, occ)
            out_img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.array(pals[p], np.uint8)[t]
    if len(ts.tiles) > tileset_limit:
        Image.fromarray(out_img).save(os.path.join(PREV, 'fail.png'))
        raise SystemExit(f'{m.name}: {len(ts.tiles)} tiles > {tileset_limit}')
    # chunks of 4x2 cells
    chunks = {}; chunk_list = []; cmap = np.zeros((ch // 2, cw // 4), np.int64)
    for gy in range(ch // 2):
        for gx in range(cw // 4):
            c = cells[gy * 2:gy * 2 + 2, gx * 4:gx * 4 + 4].reshape(-1)
            k = bytes(int(x) for x in c)
            if k not in chunks: chunks[k] = len(chunk_list); chunk_list.append(k)
            cmap[gy, gx] = chunks[k]
    return dict(tiles=ts.tiles, cells=cells, chunks=chunk_list, cmap=cmap, preview=out_img, worst=worst)

# ============================================================== hero sprite (16x24 art in a 16x32 box)
HERO_FRONT = [
"................",
".....KKKKKK.....",
"....KHHHHHHK....",
"...KHHHHHHHHK...",
"..KHHHHHHHHHHK..",
"..KHHHHHHHHHHK..",
"..KHHHKHHHHKHHK.",
"..KHHSSSHHSSSHK.",
"..KHSSSSSSSSSK..",
"...KSSKSSSKSSK..",
"...KSSKSSSKSSK..",
"....KSSSSSSSK...",
".....KKSSSKK....",
"....KWWDDDWWK...",
"...KWWDbbbDWWK..",
"...KSKDbbbDKSK..",
"...KSKDbbbDKSK..",
"...KSKKKWKKKSK..",
"....KKDbbbDKK...",
]
HERO_BACK = [
"................",
".....KKKKKK.....",
"....KHHHHHHK....",
"...KHHHHHHHHK...",
"..KHHHHHHHHHHK..",
"..KHHHHHHHHHHK..",
"..KHHHHHHHHHHK..",
"..KHHHHHHHHHHK..",
"..KHHHHHHHHHHK..",
"...KHHHHHHHHK...",
"...KKHHHHHHKK...",
"....KKSSSSKKW...",
".....KKKKKKWWK..",
"....KWWDDDWWK...",
"...KWWDDDWDWWK..",
"...KSKDDWDDKSK..",
"...KSKDWDDDKSK..",
"...KSKKKKKKKSK..",
"....KKDDDDDKK...",
]
LEGS = {
'stand': [".....KDbbbDK....",
          ".....KDKKKDK....",
          ".....KDK.KDK....",
          ".....KKK.KKK....",
          "....KKKK.KKKK..."],
'walkA': [".....KDbbbDK....",
          "....KDKKKKDK....",
          "....KDK..KKK....",
          "...KKKK.........",
          "...KKK.........."],
'walkB': [".....KDbbbDK....",
          ".....KDKKKKDK...",
          ".....KKK..KDK...",
          ".........KKKK...",
          "..........KKK..."],
}
HERO_A = [(24, 16, 32), (248, 184, 136), (248, 200, 64)]      # outline, skin, hair
HERO_B = [(32, 48, 136), (64, 104, 216), (200, 208, 224)]     # dark blue, blue, silver
CMAP = {'K': (0, 1), 'S': (0, 2), 'H': (0, 3), 'D': (1, 1), 'b': (1, 2), 'W': (1, 3)}

def hero_frames():
    frames = []
    for body in (HERO_FRONT, HERO_BACK):
        for leg in ('stand', 'walkA', 'walkB'):
            bob = 0 if leg == 'stand' else 1
            art = body + LEGS[leg]
            box = [['.'] * 16 for _ in range(32)]
            top = 8 + bob - 0
            for y, row in enumerate(art):
                yy = y + 8 - (1 if bob and y < len(body) else 0)
                for x, ch in enumerate(row):
                    if ch != '.': box[yy][x] = ch
            frames.append(box)
    return frames

def hero_tiles(frames):
    out = bytearray()
    for box in frames:
        for L in (0, 1):
            for c in (0, 1):
                for r in (0, 1):
                    for sub in (0, 1):
                        t = np.zeros((8, 8), np.uint8)
                        for y in range(8):
                            for x in range(8):
                                ch = box[r * 16 + sub * 8 + y][c * 8 + x]
                                if ch in CMAP and CMAP[ch][0] == L: t[y, x] = CMAP[ch][1]
                        out += tile2bpp(t)
    return bytes(out)

# ============================================================== font
G = {
'A': ["01110","10001","10001","11111","10001","10001","10001"],
'B': ["11110","10001","10001","11110","10001","10001","11110"],
'C': ["01110","10001","10000","10000","10000","10001","01110"],
'D': ["11110","10001","10001","10001","10001","10001","11110"],
'E': ["11111","10000","10000","11110","10000","10000","11111"],
'F': ["11111","10000","10000","11110","10000","10000","10000"],
'G': ["01110","10001","10000","10111","10001","10001","01111"],
'H': ["10001","10001","10001","11111","10001","10001","10001"],
'I': ["01110","00100","00100","00100","00100","00100","01110"],
'J': ["00111","00010","00010","00010","00010","10010","01100"],
'K': ["10001","10010","10100","11000","10100","10010","10001"],
'L': ["10000","10000","10000","10000","10000","10000","11111"],
'M': ["10001","11011","10101","10101","10001","10001","10001"],
'N': ["10001","11001","10101","10011","10001","10001","10001"],
'O': ["01110","10001","10001","10001","10001","10001","01110"],
'P': ["11110","10001","10001","11110","10000","10000","10000"],
'Q': ["01110","10001","10001","10001","10101","10010","01101"],
'R': ["11110","10001","10001","11110","10100","10010","10001"],
'S': ["01111","10000","10000","01110","00001","00001","11110"],
'T': ["11111","00100","00100","00100","00100","00100","00100"],
'U': ["10001","10001","10001","10001","10001","10001","01110"],
'V': ["10001","10001","10001","10001","10001","01010","00100"],
'W': ["10001","10001","10001","10101","10101","10101","01010"],
'X': ["10001","10001","01010","00100","01010","10001","10001"],
'Y': ["10001","10001","01010","00100","00100","00100","00100"],
'Z': ["11111","00001","00010","00100","01000","10000","11111"],
'0': ["01110","10011","10101","10101","11001","10001","01110"],
'1': ["00100","01100","00100","00100","00100","00100","01110"],
'2': ["01110","10001","00001","00110","01000","10000","11111"],
'3': ["11110","00001","00001","01110","00001","00001","11110"],
'4': ["00010","00110","01010","10010","11111","00010","00010"],
'5': ["11111","10000","11110","00001","00001","10001","01110"],
'6': ["00110","01000","10000","11110","10001","10001","01110"],
'7': ["11111","00001","00010","00100","01000","01000","01000"],
'8': ["01110","10001","10001","01110","10001","10001","01110"],
'9': ["01110","10001","10001","01111","00001","00010","01100"],
'.': ["00000","00000","00000","00000","00000","01100","01100"],
',': ["00000","00000","00000","00000","01100","00100","01000"],
'!': ["00100","00100","00100","00100","00100","00000","00100"],
'?': ["01110","10001","00001","00110","00100","00000","00100"],
'-': ["00000","00000","00000","11111","00000","00000","00000"],
':': ["00000","01100","01100","00000","01100","01100","00000"],
"'": ["00100","00100","01000","00000","00000","00000","00000"],
'"': ["01010","01010","10100","00000","00000","00000","00000"],
'+': ["00000","00100","00100","11111","00100","00100","00000"],
'/': ["00001","00010","00010","00100","01000","01000","10000"],
'>': ["10000","11000","11100","11110","11100","11000","10000"],
'=': None, '#': None,
' ': ["00000"] * 7,
}
LOWER = {
'a': ["00000","00000","01110","00001","01111","10001","01111"],
'b': ["10000","10000","10110","11001","10001","10001","11110"],
'c': ["00000","00000","01110","10000","10000","10001","01110"],
'd': ["00001","00001","01101","10011","10001","10001","01111"],
'e': ["00000","00000","01110","10001","11111","10000","01110"],
'f': ["00110","01001","01000","11100","01000","01000","01000"],
'g': ["00000","01111","10001","10001","01111","00001","01110"],
'h': ["10000","10000","10110","11001","10001","10001","10001"],
'i': ["00100","00000","01100","00100","00100","00100","01110"],
'j': ["00010","00000","00110","00010","00010","10010","01100"],
'k': ["10000","10000","10010","10100","11000","10100","10010"],
'l': ["01100","00100","00100","00100","00100","00100","01110"],
'm': ["00000","00000","11010","10101","10101","10001","10001"],
'n': ["00000","00000","10110","11001","10001","10001","10001"],
'o': ["00000","00000","01110","10001","10001","10001","01110"],
'p': ["00000","00000","11110","10001","11110","10000","10000"],
'q': ["00000","00000","01101","10011","01111","00001","00001"],
'r': ["00000","00000","10110","11001","10000","10000","10000"],
's': ["00000","00000","01110","10000","01110","00001","11110"],
't': ["01000","01000","11100","01000","01000","01001","00110"],
'u': ["00000","00000","10001","10001","10001","10011","01101"],
'v': ["00000","00000","10001","10001","10001","01010","00100"],
'w': ["00000","00000","10001","10001","10101","10101","01010"],
'x': ["00000","00000","10001","01010","00100","01010","10001"],
'y': ["00000","00000","10001","10001","01111","00001","01110"],
'z': ["00000","00000","11111","00010","00100","01000","11111"],
}
G.update(LOWER)
FCHARS = ' ' + ''.join(k for k in G if k not in (' ',))
FONT_BASE = 176
def font_tiles():
    out = bytearray()
    for ch in FCHARS:
        t = np.ones((8, 8), np.uint8)
        if ch == '=':
            t[3, :] = 3; t[4, :] = 3
        elif ch == '#':
            t[:, :] = 0
        else:
            col = 3 if ch == '>' else 2
            for y, row in enumerate(G[ch]):
                for x, b in enumerate(row):
                    if b == '1': t[y, x + 1] = col
        out += tile2bpp(t)
    assert len(FCHARS) <= 256 - FONT_BASE
    return bytes(out)

# ============================================================== title screen
def build_title():
    W, H = 160, 144
    SKY0 = [(12, 8, 32), (32, 20, 64), (56, 32, 96), (240, 240, 255)]
    SKY1 = [(56, 32, 96), (88, 48, 120), (128, 64, 136), (240, 240, 255)]
    COR = [(56, 32, 96), (8, 4, 16), (248, 200, 64), (255, 248, 224)]
    HILL = [(8, 4, 16), (128, 64, 136), (88, 48, 120), (56, 32, 96)]
    TXT = [(8, 4, 16), (248, 200, 64), (255, 248, 224), (168, 88, 24)]
    PRS = [(8, 4, 16), (8, 4, 16), (255, 248, 224), (248, 200, 64)]
    pals = [SKY0, SKY1, COR, HILL, TXT, PRS, TXT, TXT]
    img = np.zeros((H, W, 3), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = bayer[yy % 4, xx % 4]
    # sky gradient: rows 0-39 SKY0, 40+ SKY1
    for y in range(H):
        for x in range(W):
            if y < 40:
                f = y / 40 * 2
                lo = int(f); fr = f - lo
                c = SKY0[min(2, lo + (1 if fr > thr[y, x] else 0))]
            else:
                f = (y - 40) / 50 * 2
                lo = int(min(f, 2)); fr = min(f, 2) - lo
                c = SKY1[min(2, lo + (1 if fr > thr[y, x] else 0))]
            img[y, x] = c
    # eclipse: halo, corona, black moon
    ex, ey, r = 80, 38, 15
    d = np.hypot(xx + .5 - ex, yy + .5 - ey)
    img[d < r + 16] = SKY0[2]
    ring = (d >= r) & (d < r + 9)
    img[ring & (d < r + 2)] = COR[3]
    img[ring & (d >= r + 2) & (d < r + 5)] = COR[2]
    rays = ring & (d >= r + 5) & (thr < (r + 9 - d) / 5)
    img[rays] = COR[2]
    for k in range(12):   # corona streamers
        a = k / 12 * 2 * math.pi + .13
        for t in np.arange(r + 4, r + 15 + (k % 3) * 2, .5):
            px, py = int(ex + math.cos(a) * t), int(ey + math.sin(a) * t)
            if 0 <= px < W and 0 <= py < H: img[py, px] = COR[2] if t < r + 10 else COR[3] if k % 2 else COR[2]
    img[d < r] = COR[1]
    # crescent glint of the hidden sun
    img[(np.hypot(xx + .5 - (ex - 3), yy + .5 - (ey - 3)) < r) & (d >= r - 1.2) & (d < r)] = COR[3]
    # stars
    for k in range(60):
        sx, sy = int(shash(k, 1) * W), int(shash(k, 2) * 78)
        if math.hypot(sx - ex, sy - ey) > r + 18: img[sy, sx] = SKY0[3] if sy < 40 else SKY1[3]
    # hills + castle silhouette
    hill = np.zeros((H, W), bool)
    for x in range(W):
        h1 = 82 + 6 * math.sin(x / 19.0) + 4 * math.sin(x / 7.3 + 1)
        hill[int(h1):, x] = True
    cxs = 112
    def rect(x0, y0, x1, y1): hill[y0:y1, x0:x1] = True
    rect(cxs, 64, cxs + 26, 86); rect(cxs - 4, 58, cxs + 4, 86); rect(cxs + 22, 58, cxs + 30, 86); rect(cxs + 9, 52, cxs + 17, 66)
    for bx in range(cxs - 4, cxs + 30, 3): hill[56:58, bx:bx + 2] = True
    hill[48:52, cxs + 12:cxs + 14] = True
    img[hill] = HILL[0]
    img[hill & (yy > 86) & False] = HILL[0]
    # lit windows
    for wx_, wy_ in ((cxs + 12, 57), (cxs + 6, 70), (cxs + 18, 70)):
        img[wy_:wy_ + 2, wx_:wx_ + 1] = COR[2]
    # text
    pil = Image.fromarray(img); dr = ImageDraw.Draw(pil)
    fbig = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 22)
    def text_centered(y, s, font, fill, outline=None, shade=None):
        bb = dr.textbbox((0, 0), s, font=font); w = bb[2] - bb[0]
        x = (W - w) // 2 - bb[0]
        if outline:
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    dr.text((x + ox, y + oy), s, font=font, fill=outline)
        if shade: dr.text((x + 1, y + 1), s, font=font, fill=shade)
        dr.text((x, y), s, font=font, fill=fill)
    text_centered(104, 'CAELUM', fbig, TXT[1], outline=TXT[0], shade=TXT[3])
    img = np.array(pil.convert('RGB'))
    # big text: gold top half, dark gold lower rows for a metallic feel
    gold = np.all(img == TXT[1], -1)
    img[gold & (yy >= 116) & (thr < .5)] = TXT[3]
    def small_text(y, s, col):
        x0 = (W - len(s) * 6) // 2
        for i, ch in enumerate(s):
            if ch == ' ': continue
            for gy, row in enumerate(G[ch]):
                for gx, b in enumerate(row):
                    if b == '1': img[y + gy, x0 + i * 6 + gx] = col
    small_text(94, 'LEGEND OF', TXT[2])
    small_text(133, 'PRESS START', PRS[2])
    for i, ch in enumerate(VERSION):
        for gy, row in enumerate(G[ch]):
            for gx, b in enumerate(row):
                if b == '1': img[136 + gy, (156 - len(VERSION) * 6) + i * 6 + gx] = TXT[3]
    # quantise per cell
    P = np.array(pals, float)
    ts = TileSet(512); tmap = []; amap = []; out = np.zeros_like(img); worst = 0
    for cy in range(18):
        for cx in range(20):
            blk = img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].reshape(-1, 3).astype(float)
            d = ((blk[:, None, None, :] - P[None]) ** 2).sum(-1)
            cand = range(8)
            if cy == 16 and 3 <= cx <= 16: cand = [5]      # PRESS START row blinks via palette 5
            elif cy == 16 or cy == 17: cand = [4, 3]
            e, p = min((d[:, p, :].min(1).sum(), p) for p in cand)
            worst = max(worst, e / 64)
            idx = d[:, p, :].argmin(1).reshape(8, 8).astype(np.uint8)
            tid, fx, fy = ts.add(idx)
            tmap.append(tid & 0xFF); amap.append(p | ((tid >> 8) << 3) | (fx << 5) | (fy << 6))
            out[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.array(pals[p], np.uint8)[idx]
    print(f'title {VERSION}: {len(ts.tiles)} tiles, worst cell err {worst:.0f}')
    assert len(ts.tiles) <= 512
    Image.fromarray(out).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(PREV, 'title.png'))
    tiles = b''.join(tile2bpp(t) for t in ts.tiles)
    palb = b''.join(c15(c).to_bytes(2, 'little') for p in pals for c in p)
    return tiles, len(ts.tiles), bytes(tmap), bytes(amap), palb

# ============================================================== output
class Banks:
    def __init__(s, first):
        s.files = {}; s.cur = first; s.used = 0; s.externs = []
    def put(s, name, data, own_bank=False):
        if not len(data): data = b'\0'
        if own_bank or s.used + len(data) > 16000:
            if s.used: s.cur += 1; s.used = 0
        assert len(data) <= 16384, (name, len(data))
        s.files.setdefault(s.cur, []).append(carray(name, data))
        s.used += len(data)
        s.externs.append(f'extern const uint8_t {name}[{len(data)}];')
        b = s.cur
        if own_bank: s.cur += 1; s.used = 0
        return b
    def write(s):
        for b, parts in s.files.items():
            with open(os.path.join(GEN, f'bank{b:02d}.c'), 'w') as f:
                f.write('#include <stdint.h>\n\n' + '\n'.join(parts))
        return s.cur if s.used else s.cur - 1

def main():
    for f in os.listdir(GEN):
        if f.startswith('bank'): os.remove(os.path.join(GEN, f))
    import actors as AC
    B = Banks(1)
    hdr = ['#pragma once', '#include <stdint.h>', '']
    src = ['#include <stdint.h>', '#include "assets.h"', '']
    meta = ['#include <stdint.h>', '#include "assets.h"', '']
    # hero + font
    hb = hero_tiles(hero_frames())
    b_hero = B.put('hero_tiles', hb)
    b_font = B.put('font_tiles', font_tiles())
    import portraits as PT
    ptiles, ppals = PT.portrait_data(tile2bpp)
    b_port = B.put('portrait_tiles', ptiles)
    src.append('const uint16_t portrait_pal[8][4] = {' + ','.join('{' + ','.join(str(c15(c)) for c in pl) + '}' for pl in ppals) + '};')
    hdr += [f'#define PORTRAIT_BANK {b_port}', 'extern const uint16_t portrait_pal[8][4];']
    b_chest = B.put('chest_tiles', AC.chest_tiles() + AC.crystal_tiles())
    b_mount = B.put('mount_tiles', AC.mount_tiles())
    b_ship = B.put('ship_tiles', AC.ship_tiles())
    hdr.append(f'#define MOUNT_BANK {b_mount}')
    hdr.append(f'#define SHIP_BANK {b_ship}')
    b_air = B.put('airship_tiles', AC.airship_tiles())
    hdr.append(f'#define AIR_BANK {b_air}')
    b_plate = B.put('plate_tiles', AC.plate_tiles())
    hdr += [f'#define CHEST_BANK {b_chest}', f'#define PLATE_BANK {b_plate}', '#define PLATE_TILE 96', '#define CHEST_TILE 100']
    gpal = [(255, 255, 255)] + AC.PLATE_PAL + [(255, 255, 255)] + AC.CHEST_PAL
    src.append('const uint16_t misc_pal[8] = {' + ','.join(str(c15(c)) for c in gpal) + '};')
    hdr.append('extern const uint16_t misc_pal[8];')
    DL = ['"' + AC.wrap(t) + '"' for t in AC.DIALOG + [c[3] for c in AC.CHESTS]]
    SPLIT = 80
    open(os.path.join(GEN, 'dialogs.c'), 'w').write('#include <stdint.h>\nconst char * const dialogs[] = {' + ','.join(DL[:SPLIT]) + '};\n')
    open(os.path.join(GEN, 'dialogs2.c'), 'w').write('#include <stdint.h>\nconst char * const dialogs2[] = {' + ','.join(DL[SPLIT:]) + '};\n')
    src.append('const Chest chests[] = {' + ','.join(f'{{{gp}, {it}, {cnt}}}' for gp, it, cnt, t in AC.CHESTS) + '};')
    hdr += [f'#define DLG_CHEST0 {len(AC.DIALOG)}', 'typedef struct { uint16_t gp; uint8_t item, count; } Chest;', 'extern const Chest chests[];',
            'extern const char * const dialogs[]; extern const char * const dialogs2[];', '#define DLG_SPLIT 80   /* separate ROM banks: use dialog_id() */', '#define DLG_EMPTY_CHEST 6']
    hero_pal = [(255, 255, 255)] + HERO_A + [(255, 255, 255)] + HERO_B
    src.append('const uint16_t hero_pal[8] = {' + ','.join(str(c15(c)) for c in hero_pal) + '};')
    hdr += [f'#define HERO_BANK {b_hero}', f'#define HERO_NTILES {len(hb) // 16}',
            f'#define FONT_BANK {b_font}', f'#define FONT_BASE {FONT_BASE}', f'#define FONT_N {len(FCHARS)}',
            'extern const uint16_t hero_pal[8];']
    fmap = [0] * 128
    for i, ch in enumerate(FCHARS): fmap[ord(ch)] = i
    src.append('const uint8_t font_map[128] = {' + ','.join(map(str, fmap)) + '};')
    hdr.append('extern const uint8_t font_map[128];')
    # title
    tt, tn, tm, ta, tp = build_title()
    b_title = B.put('title_tiles', tt, own_bank=True)
    b_tmap = B.put('title_map', tm); B.put('title_attr', ta)
    src.append('const uint16_t title_pal[32] = {' + ','.join(str(int.from_bytes(tp[i:i + 2], 'little')) for i in range(0, 64, 2)) + '};')
    hdr += [f'#define TITLE_BANK {b_title}', f'#define TITLE_NTILES {tn}', f'#define TITLE_MAP_BANK {b_tmap}',
            'extern const uint16_t title_pal[32];']
    import music as MU
    MU.emit(GEN)
    # opening story cards
    import story as ST
    sp = ST.build(tile2bpp, c15, G, TileSet)
    rows = []
    for k, (tl, nt, tm_, ta_, tp_, prev) in enumerate(sp):
        bt = B.put(f'story{k}_tiles', tl)
        bm = B.put(f'story{k}_meta', tm_ + ta_)
        rows.append(f'{{{bt}, {bm}, {nt}, story{k}_tiles, story{k}_meta}}')
        Image.fromarray(prev).resize((640, 576), Image.NEAREST).save(os.path.join(PREV, f'story{k}.png'))
    hdr += ['typedef struct { uint8_t tbank, mbank; uint16_t nt; const uint8_t *tiles, *meta; } StoryPage;', f'#define NSTORY {len(sp)}']
    src.append('const StoryPage story_pages[] = {' + ','.join(rows) + '};')
    hdr.append('extern const StoryPage story_pages[];')
    STORY_PALS = [[int.from_bytes(tp_[i:i + 2], 'little') for i in range(0, 64, 2)] for (_, _, _, _, tp_, _) in sp]
    with open(os.path.join(GEN, 'uipal.c'), 'w') as f:      # compiled into the UI bank next to intro_scene()
        f.write('#include <stdint.h>\n')
        f.write('const uint16_t story_pal[' + str(len(sp)) + '][32] = {' + ','.join('{' + ','.join(map(str, pl)) + '}' for pl in STORY_PALS) + '};\n')
    hdr.append('extern const uint16_t story_pal[][32];   /* UI bank */')
    # maps
    import interiors as IN
    import dungeon as DG
    town = build_town(); world = build_overworld(); thorn = build_thornwood()
    floors = [DG.floor1(), DG.floor2(), DG.floor3()]
    import fen as FN
    ffloors = [FN.floor1(), FN.floor2(), FN.floor3(), FN.floor4()]
    import tomb as TB
    tfloors = [TB.floor1(), TB.floor2(), TB.floor3(), TB.floor4(), TB.floor5()]
    sunsea = build_sunsea(); kesh = build_kesh(); vault = build_vault()
    import frostspire as FS
    frost = build_frostlands(); hearth = build_hearthholm(); wyrmc = build_wyrmcrest(); grove = build_frozengrove()
    import sanctum as SC
    skyr = build_skyreach(); aerie = build_aerie()
    kfloors = [SC.floor1(), SC.floor2(), SC.floor3(), SC.floor4(), SC.floor5()]
    import citadel as CT
    mist = build_mistmere(); summit = build_summit()
    cfloors = [CT.floor1(), CT.floor2(), CT.floor3(), CT.floor4(), CT.floor5(), CT.floor6(), CT.floor7(), CT.floor8()]
    sfloors = [FS.floor1(), FS.floor2(), FS.floor3(), FS.floor4(), FS.floor5(), FS.floor6()]
    import mines as MN
    mfloors = [MN.floor1(), MN.floor2(), MN.floor3(), MN.floor4()]
    meadow = build_meadowmere(); tower = IN.tower((world.tower[0], world.tower[1] + 1)); abbey = IN.abbey((world.abbey[0], world.abbey[1] + 1)); salt = build_saltmarch(); hall = build_halloway()
    rooms = {2: IN.inn(town.doors['inn']), 3: IN.smithy(town.doors['smithy']),
             4: IN.store(town.doors['store']), 5: IN.chapel(town.doors['chapel'])}
    maps = [(town, [STONE, GRASS, PATH, WATER, SHORE, HOUSE, TREE]),
            (world, [GRASS, WATER, SANDG, SANDW, TREE, MOUNT, HOUSE])] + [(rooms[k], IN.PALS) for k in (2, 3, 4, 5)] + [(thorn, [GRASS, PATH, TREE, SANDG, SHORE, WATER, MOUNT])] + [(f, [DG.DFLOOR, DG.WALLP, IN.VOID] + [IN.VOID] * 4) for f in floors] + [(meadow, [GRASS, PATH, WATER, SHORE, TREE, HOUSE, BARN]), (tower, IN.PALS)] + [(f, [DG.MFLOOR, DG.MWALLP, IN.VOID] + [IN.VOID] * 4) for f in mfloors] + [(abbey, IN.PALS), (salt, [GRASS, WATER, SANDG, SANDW, TREE, MOUNT, HOUSE]), (hall, [STONE, GRASS, PATH, WATER, HOUSE, TREE, SHIP])] + [(f, [DG.FFLOOR, DG.FWALLP, IN.VOID] + [IN.VOID] * 4) for f in ffloors] \
            + [(f, [DG.TFLOOR, DG.TWALLP, IN.VOID] + [IN.VOID] * 4) for f in tfloors] \
            + [(sunsea, [GRASS, WATER, SANDG, SANDW, TREE, MOUNT, HOUSE]), (kesh, [SANDG, PATH, STONE, WATER, HOUSE, TREE, SANDW]), (vault, [DG.MFLOOR, DG.MWALLP, IN.VOID] + [IN.VOID] * 4)] \
            + [(frost, [SNOW, WATER, SNOWP, SANDW, TREE, MOUNT, HOUSE]), (hearth, [SNOW, SNOWP, STONE, WATER, HOUSE, TREE, SANDW]), (wyrmc, [SNOW, SNOWP, STONE, WATER, HOUSE, TREE, SANDW])] \
            + [(f, [DG.IFLOOR, DG.IWALLP, IN.VOID, DG.ICEF] + [IN.VOID] * 3) for f in sfloors] \
            + [(grove, [SNOW, SNOWP, STONE, WATER, HOUSE, TREE, SANDW])] \
            + [(skyr, [GRASS, SKYB, SANDG, SANDW, TREE, MOUNT, HOUSE]), (aerie, [SNOW, SNOWP, STONE, WATER, HOUSE, TREE, SANDW])] \
            + [(f, [DG.SFLOOR, DG.SWALLP, IN.VOID] + [IN.VOID] * 4) for f in kfloors] \
            + [(f, [DG.CFLOOR, DG.CWALLP, IN.VOID] + [IN.VOID] * 4) for f in cfloors] \
            + [(mist, [GRASS, WATER, SANDG, SANDW, TREE, MOUNT, HOUSE]), (summit, [DG.IFLOOR, DG.IWALLP, IN.VOID, DG.ICEF] + [IN.VOID] * 3)]
    descs = []
    PALSYM, OPALSYM, PN, ON = {}, {}, {}, {}
    global VARIANTS
    for mi, (m, pals) in enumerate(maps):
        VARIANTS = (m.area == 'town')   # variation costs tiles: the forest and overworld stay plain
        r = convert_map(m, pals)
        nt = len(r['tiles']); nch = len(r['chunks'])
        print(f'{m.name}: {m.n}x{m.n} diamonds, {nt} tiles, {nch} chunks, worst cell err {r["worst"]:.0f}')
        Image.fromarray(r['preview']).save(os.path.join(PREV, f'map{mi}.png'))
        tb = b''.join(tile2bpp(t) for t in r['tiles'])
        b_t = B.put(f'm{mi}_tiles', tb, own_bank=True)
        cm = b''.join(int(x).to_bytes(2, 'little') for x in r['cmap'].reshape(-1))
        b_cm = B.put(f'm{mi}_cmap', cm, own_bank=True)
        dict_banks = []
        allch = b''.join(r['chunks'])
        per = 512 * 24
        for k in range(0, len(allch), per):
            dict_banks.append(B.put(f'm{mi}_dict{k // per}', allch[k:k + per], own_bank=True))
        assert dict_banks == list(range(dict_banks[0], dict_banks[0] + len(dict_banks)))
        b_lg = B.put(f'm{mi}_logic', bytes(m.logic.reshape(-1)))
        pal16 = [c15(c) for p in pals for c in p] + [c15(c) for c in UI]
        kp = tuple(pal16)
        if kp in PALSYM: PN[mi] = PALSYM[kp]
        else:
            PALSYM[kp] = PN[mi] = f'm{mi}_pal'
            meta.append(f'const uint16_t m{mi}_pal[32] = {{' + ','.join(map(str, pal16)) + '};')
        EXTRA = ('chest', 'crystal', 'door', 'bdoor', 'crack', 'water', 'ship')
        tnames = []
        for sp in m.spawns:
            if sp[0] not in EXTRA and sp[0] not in tnames: tnames.append(sp[0])
        assert len(tnames) <= 4, tnames
        spr = b''; trows = []; opal = []
        for k, tn in enumerate(tnames):
            kind, size, sw, sh, lvl, spd, ag, name, pal = AC.TYPES[tn]
            trows.append(f'{{{kind}, {size}, {sw}, {sh}, {len(spr) // 16}, {(4 + k) | 8}, {(BAL.NL[mi] if kind == 1 and lvl != 99 else lvl)}, {spd}, {ag}, {AC.ENEMY_ID.get(tn, AC.HIDE_FLAG.get(tn, 255))}, "{name}"}}')
            spr += AC.type_tiles(tn); opal += [(255, 255, 255)] + pal
        tidx = {tn: k for k, tn in enumerate(tnames)}
        used = {sp[0] for sp in m.spawns}
        nslots = len(tnames)
        for dn, nm in (('door', 'Door'), ('bdoor', 'Boss Door'), ('crack', 'Weak Wall'), ('water', 'Deep Water'), ('ship', 'Gull Wager')):      # gate cubes: 4x3 sprites, VRAM bank 1
            if dn in used:
                tidx[dn] = len(trows)
                if dn in ('crack', 'water'):        # cracked rock / deep water get a free actor palette slot of their own
                    attr = (4 + nslots) | 8; nslots += 1
                    opal += ([(255, 255, 255), (40, 80, 140), (120, 180, 230), (230, 248, 255)] if m.area == 'frost' else [(255, 255, 255), (14, 9, 7), (118, 88, 60), (196, 166, 116)]) if dn == 'crack' else [(255, 255, 255), (96, 64, 24), (190, 148, 72), (244, 224, 160)] if m.area == 'tomb' else [(255, 255, 255), (10, 34, 96), (44, 108, 190), (170, 220, 248)]
                else: attr = 11          # door cubes borrow the chest palette
                kind_, sw_, sh_ = (0, 4, 2) if dn == 'ship' else (4, 4, 3)
                trows.append(f'{{{kind_}, 1, {sw_}, {sh_}, {len(spr) // 16}, {attr}, 0, 0, 0, 255, "{nm}"}}')
                spr += AC.type_tiles(dn)
        assert len(spr) // 16 <= 128, (m.name, len(spr) // 16)
        tidx['chest'] = len(trows); trows.append('{2, 1, 2, 1, 100, 3, 0, 0, 0, 255, "Chest"}')
        tidx['crystal'] = len(trows)
        has_crystal = 'crystal' in used
        if has_crystal and nslots < 4:        # a free actor palette slot holds the crystal colours
            slot = 4 + nslots
            while len(opal) < 4 * nslots: opal.append((0, 0, 0))
            opal += [(255, 255, 255)] + AC.CRYSTAL_PAL
            p2 = [(255, 255, 255)] + AC.PLATE_PAL
        else:                                     # towns: all four slots are people, so the crystal borrows palette 2
            slot = 2
            p2 = [(255, 255, 255)] + (AC.CRYSTAL_PAL if has_crystal else AC.PLATE_PAL)
        trows.append(f'{{3, 1, 2, 2, 108, {slot}, 0, 0, 0, 255, "Crystal"}}')
        while len(opal) < 16: opal.append((0, 0, 0))
        opal = p2 + opal
        meta.append(f'const ActorType m{mi}_types[] = {{' + ','.join(trows) + '};')
        m.ntypes = len(trows)
        assert m.ntypes <= 7, (m.name, m.ntypes)
        meta.append(f'const Spawn m{mi}_spawns[] = {{' + ','.join(
            (f'{{{tidx[t]}, {u}, {v}, {d}, {data}, {rad}}}' for t, u, v, d, data, rad in m.spawns)) + (',' if m.spawns else '{0, 0, 0, 0, 0, 0}') + '};')
        ko = tuple(c15(c) for c in opal)
        if ko in OPALSYM: ON[mi] = OPALSYM[ko]
        else:
            OPALSYM[ko] = ON[mi] = f'm{mi}_opal'
            meta.append(f'const uint16_t m{mi}_opal[20] = {{' + ','.join(str(c15(c)) for c in opal) + '};')
        b_spr = B.put(f'm{mi}_spr', spr)
        m.actor_out = (len(m.spawns), b_spr, len(spr) // 16)
        descs.append((m, mi, b_t, nt, b_cm, dict_banks[0], b_lg))
    # events: resolve warps
    ev_src = []
    for m, mi, *_ in descs:
        rows = []
        for ev in m.events:
            if ev['type'] == 'warp':
                d = ev.get('dest')
                if d == 'village_exit': u, v = world.village; rows.append(f'{{1, 1, {u}, {v - 1}, 2, \"\"}}')
                elif d == 'town_entry': rows.append('{1, 0, 15, 1, 0, ""}')
                elif d == 'thorn_in': rows.append(f'{{1, 6, {thorn.start[0]}, {thorn.start[1]}, 0, ""}}')
                elif d == 'grove_exit': u, v = world.grove; rows.append(f'{{1, 1, {u + 1}, {v}, 1, ""}}')
                elif d == 'meadow_exit': u, v = world.meadow; rows.append(f'{{1, 1, {u - 1}, {v}, 1, ""}}')
                elif d == 'gate_exit': rows.append(f'{{1, 1, {world.gate[0] - 1}, {world.gate[1]}, 3, ""}}')
                elif d == 'port_in': rows.append(f'{{1, 18, {hall.start[0]}, {hall.start[1]}, {hall.start[2]}, ""}}')
                elif d == 'port_exit': rows.append(f'{{1, 17, {salt.port[0] - 1}, {salt.port[1]}, 3, ""}}')
                elif d == 'room':
                    r = {**rooms, 10: meadow, 11: tower, 16: abbey}[ev['map']]; rows.append(f'{{1, {ev["map"]}, {r.start[0]}, {r.start[1]}, 0, \"\"}}')
                else: rows.append(f'{{1, {ev["map"]}, {ev["u"]}, {ev["v"]}, {ev["dir"]}, \"\"}}')
            elif ev['type'] == 'ship':
                rows.append(f'{{9, 17, {salt.dock[0]}, {salt.dock[1]}, 1, "' + ''.join('\\%03o' % b for b in bytes([ev["flag"] + 1]) + ev['text'].encode()) + '"}')
            elif ev['type'] == 'wlever':
                txt = ev['off'].encode().ljust(13, b'\0') + ev['on'].encode()
                assert len(txt) <= 25
                rows.append(f'{{8, {ev["flag"]}, 0, 0, 0, "' + ''.join('\\%03o' % b for b in txt) + '"}')
            elif ev['type'] == 'gate' and ev.get('dest') == 'room':
                r = {**rooms, 10: meadow, 11: tower, 16: abbey}[ev['map']]
                rows.append(f'{{7, {ev["map"]}, {r.start[0]}, {r.start[1]}, 0, "' + ''.join('\\%03o' % b for b in bytes([ev["flag"] + 1]) + ev['text'].encode()) + '"}')
            elif ev['type'] == 'gate' and ev.get('dest') != 'coast_in':
                rows.append(f'{{7, {ev["map"]}, {ev["u"]}, {ev["v"]}, {ev["dir"]}, "' + ''.join('\\%03o' % b for b in bytes([ev["flag"] + 1]) + ev['text'].encode()) + '"}')
            elif ev['type'] == 'gate':
                su, sv, sd = salt.start
                rows.append(f'{{7, 17, {su}, {sv}, {sd}, "' + ''.join('\\%03o' % b for b in bytes([ev["flag"] + 1]) + ev['text'].encode()) + '"}')
            elif ev['type'] == 'cart':
                ax, ay = ev['alt']
                rows.append(f'{{5, {ev["flag"]}, {ev["to"][0]}, {ev["to"][1]}, {ev["dir"]}, "' + ''.join('\\%03o' % b for b in (ax + 1, ay + 1)) + '"}')
            elif ev['type'] == 'lever':
                txt = ev['off'].encode().ljust(13, b'\0') + ev['on'].encode()
                assert len(txt) <= 25
                rows.append(f'{{6, {ev["flag"]}, 0, 0, 0, "' + ''.join('\\%03o' % b for b in txt) + '"}')
            elif ev['type'] == 'racestart': rows.append('{12, 0, 0, 0, 0, ""}')
            elif ev['type'] == 'racefinish': rows.append('{13, 0, 0, 0, 0, ""}')
            elif ev['type'] == 'wind': rows.append(f'{{10, 0, 0, 0, {ev["dir"]}, ""}}')
            elif ev['type'] == 'skygate': rows.append(f'{{11, {ev["map"]}, {ev["u"]}, {ev["v"]}, {ev["dir"]}, "' + ''.join('\\%03o' % b for b in ev['text'].encode()) + '"}')
            elif ev['type'] == 'save': rows.append('{3, 0, 0, 0, 0, ""}')
            elif ev['type'] == 'scene':
                assert len(ev['ops']) <= 25, 'scene script too long'
                rows.append(f'{{4, {ev["flag"]}, {ev.get("pre", -1) + 1}, {ev.get("need", -1) + 1}, 0, "' + ''.join('\\%03o' % b for b in ev['ops']) + '"}')
            else: rows.append(f'{{2, 0, 0, 0, 0, "{ev["text"]}"}}')
        ev_src.append(f'const Event m{mi}_events[{max(1, len(rows))}] = {{' + (','.join(rows) if rows else '{0,0,0,0,0,\"\"}') + '};')
        m.nevents = len(rows)
    hdr += ['typedef struct { uint8_t type, map, u, v, dir; char text[26]; } Event;',
            'typedef struct { uint8_t kind, size, sw, sh, tile0, attr, level, speed, aggro, enemy; char name[12]; } ActorType;',
            'typedef struct { uint8_t type, u, v, dir, data, radius; } Spawn;',
            'typedef struct { uint8_t n; uint8_t tiles_bank; uint16_t ntiles; const uint8_t *tiles;',
            '  uint8_t cmap_bank; const uint8_t *cmap; uint8_t dict_bank; const uint8_t *dict;',
            '  uint8_t logic_bank; const uint8_t *logic; const uint16_t *pal; const Event *events;',
            '  uint8_t su, sv, sdir; const char *name;',
            '  const ActorType *types; uint8_t nspawn; const Spawn *spawns;',
            '  uint8_t spr_bank; const uint8_t *spr; uint8_t nspr; const uint16_t *opal;',
            '  uint8_t ntypes, nevents; } MapDesc;   /* pal, events, name, types, spawns, opal live in META_BANK */',
            '#define K_NPC 0', '#define K_MOB 1', '#define K_CHEST 2', '#define K_CRYSTAL 3', '#define K_DOOR 4',
            f'#define NMAPS {len(descs)}', 'extern const MapDesc maps[NMAPS];']
    open(os.path.join(GEN, 'events.c'), 'w').write('#include <stdint.h>\n#include "assets.h"\n' + '\n'.join(ev_src) + '\n')      # event rows live in their own bank (EV_BANK)
    md = []
    for m, mi, b_t, nt, b_cm, b_d, b_lg in descs:
        meta.append(f'const char m{mi}_name[] = "{m.name}";')
        for nm, ty in ((f'm{mi}_pal', 'uint16_t'), (f'm{mi}_opal', 'uint16_t'), (f'm{mi}_types', 'ActorType'),
                       (f'm{mi}_spawns', 'Spawn'), (f'm{mi}_events', 'Event'), (f'm{mi}_name', 'char')):
            hdr.append(f'extern const {ty} {nm}[];')
        md.append(f'{{{m.n}, {b_t}, {nt}, m{mi}_tiles, {b_cm}, m{mi}_cmap, {b_d}, m{mi}_dict0, {b_lg}, m{mi}_logic, '
                  f'{PN[mi]}, m{mi}_events, {m.start[0]}, {m.start[1]}, {m.start[2]}, m{mi}_name, '
                  f'm{mi}_types, {m.actor_out[0]}, m{mi}_spawns, {m.actor_out[1]}, m{mi}_spr, {m.actor_out[2]}, {ON[mi]}, '
                  f'{m.ntypes}, {m.nevents}}}')
    meta.append('const MapDesc maps[NMAPS] = {\n  ' + ',\n  '.join(md) + '\n};')
    import battle_assets
    battle_assets.build(GEN)
    last = B.write()
    hdr += B.externs + [f'#define LAST_BANK {last}', f'#define META_BANK {last + 1}', f'#define EV_BANK {last + 11}']
    open(os.path.join(GEN, 'assets.h'), 'w').write('\n'.join(hdr) + '\n')
    open(os.path.join(GEN, 'meta.c'), 'w').write('\n'.join(meta) + '\n')
    open(os.path.join(GEN, 'assets.c'), 'w').write('\n'.join(src) + '\n')
    print('banks used: 1..', last)

if __name__ == '__main__':
    main()
