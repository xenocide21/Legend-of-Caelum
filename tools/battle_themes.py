"""Battle backdrops, one per area theme: 160x88 painted images quantised to three 4-colour palettes."""
import math
import numpy as np
from build_assets import vhash

W, H = 160, 88
yy, xx = np.mgrid[0:H, 0:W]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = BAYER[yy % 4, xx % 4]
def rnd(a, b): return vhash(np.asarray(a), np.asarray(b))

def glow(img, cx, cy, r, col):
    d = np.hypot(xx + .5 - cx, yy + .5 - cy)
    img[(d < r) & (THR < (r - d) / r * 1.1)] = col

def crypt():
    A = [(14, 12, 26), (42, 40, 64), (76, 72, 104), (112, 106, 144)]       # wall stone
    B = [(14, 12, 26), (196, 78, 24), (248, 176, 48), (255, 240, 170)]     # torch
    C = [(20, 18, 34), (42, 40, 62), (66, 62, 90), (100, 94, 126)]         # flagstones
    img = np.zeros((H, W, 3), np.uint8); img[:] = A[0]
    # bricks on the wall (rows 0..38)
    for r in range(0, 40, 8):
        off = 8 if (r // 8) % 2 else 0
        for x in range(-off, W, 16):
            col = A[1] if rnd(np.array([x]), np.array([r]))[0] < .6 else A[2]
            img[r + 1:r + 8, max(0, x + 1):max(0, x + 16)] = col
            img[r + 1, max(0, x + 1):max(0, x + 16)] = A[3] if col is A[2] else A[2]
    # arched alcoves
    for ax in (52, 108):
        m = (np.hypot(xx - ax, (yy - 22) * 1.0) < 12) & (yy < 22) | ((abs(xx - ax) < 12) & (yy >= 22) & (yy < 40))
        img[m] = A[0]
        img[m & (yy > 34) & (THR < .4)] = A[1]
    # torches in brackets
    for tx in (22, 138):
        glow(img, tx, 22, 22, B[1])
        img[26:34, tx - 1:tx + 1] = A[3]; img[24:26, tx - 3:tx + 3] = A[2]
        for k, (dy, hw) in enumerate(((0, 1), (-3, 2), (-6, 2), (-9, 1))):
            img[22 + dy, tx - hw:tx + hw] = B[2] if k < 3 else B[3]
        img[18:21, tx - 1:tx + 1] = B[3]
    # floor: perspective flagstones (rows 40..87)
    img[40:] = C[0]
    for y in range(40, H):
        d = (y - 38) / 50.0
        img[y, :] = C[1] if THR[y, 0] < .5 else C[0]
        if int((y - 40) ** 1.25) % 9 == 0: img[y, :] = C[3]
        step = 12 + int(26 * d)
        for x in range(-20, W + 40, step):
            xo = int((x - 80) * (1 + d * .7) + 80)
            if 0 <= xo < W: img[y, xo] = C[3] if y % 2 else C[2]
    img[38:41] = A[1]
    img[40:41] = A[3]
    # skulls and bone bits on the floor
    for k in range(10):
        x, y = int(rnd(np.array([k]), np.array([4]))[0] * W), 46 + int(rnd(np.array([k]), np.array([5]))[0] * 38)
        img[y, x:x + 3] = C[3]; img[y - 1, x + 1] = C[3]
    return img, [A, B, C]

def mine():
    A = [(18, 10, 8), (58, 40, 30), (98, 72, 50), (142, 108, 74)]          # rock
    B = [(30, 18, 10), (96, 58, 28), (150, 96, 46), (250, 200, 96)]        # timber + lantern
    C = [(26, 16, 12), (66, 46, 32), (100, 76, 52), (176, 170, 160)]       # floor + rails
    img = np.zeros((H, W, 3), np.uint8); img[:] = A[0]
    # rock wall with strata
    for y in range(0, 40):
        for x in range(W):
            n = rnd(np.array([x // 3]), np.array([y // 2 + 40]))[0]
            img[y, x] = A[1] if n < .55 else A[2] if n < .85 else A[3] if n < .93 else A[0]
    for y in range(6, 40, 11): img[y, :][THR[y, :] < .5] = A[0]
    # ore flecks
    for k in range(14):
        x, y = int(rnd(np.array([k]), np.array([9]))[0] * W), 4 + int(rnd(np.array([k]), np.array([10]))[0] * 32)
        img[y, min(x, W - 3)] = B[3]; img[y + 1, min(x, W - 3) + 1] = B[2]
    # timber frames: posts and lintel
    for px in (14, 80, 146):
        img[8:42, px - 3:px + 3] = B[1]; img[8:42, px - 3:px - 2] = B[0]; img[8:42, px + 2:px + 3] = B[2]
    img[6:12, :] = B[1]; img[6:7, :] = B[2]; img[11:12, :] = B[0]
    for px in (47, 113):    # lanterns hang between the frames
        glow(img, px, 20, 16, B[2])
        img[10:15, px] = B[0]; img[15:22, px - 3:px + 3] = B[3]; img[15:16, px - 3:px + 3] = B[0]; img[21:22, px - 3:px + 3] = B[0]
    # floor: packed earth, two rails running left-right in perspective, sleepers
    img[40:] = C[0]
    for y in range(40, H):
        img[y, :] = C[1] if THR[y, 0] < .35 else C[0]
        img[y, ::3][THR[y, ::3] < .3] = C[2]
    for ry, th in ((56, 2), (76, 3)):
        for t in range(th): img[ry + t, :] = C[3]
        for t in range(th): img[ry + th + 1 + t, :] = C[0]
        for sx in range(-4, W, 12 if ry == 56 else 18):
            img[ry - 2:ry + th + 4, max(0, sx):max(0, sx + 4)] = B[1]
    img[38:41] = B[0]
    return img, [A, B, C]

def forest():
    A = [(10, 24, 22), (18, 48, 36), (30, 78, 48), (70, 124, 70)]          # canopy
    B = [(16, 12, 10), (46, 30, 22), (80, 54, 34), (18, 48, 36)]           # trunks
    C = [(24, 42, 30), (18, 32, 24), (50, 78, 44), (96, 120, 60)]          # forest floor
    img = np.zeros((H, W, 3), np.uint8); img[:] = A[0]
    for y in range(0, 36):
        for x in range(W):
            n = rnd(np.array([x // 2]), np.array([y // 2]))[0]
            img[y, x] = A[1] if n < .5 else A[2] if n < .86 else A[3] if (n < .95 and y > 4) else A[0]
    # trunks
    for tx, wd in ((8, 5), (30, 4), (58, 6), (88, 4), (112, 6), (140, 5), (156, 4)):
        img[0:44, tx - wd // 2:tx + wd // 2 + 1] = B[1]
        img[0:44, tx - wd // 2:tx - wd // 2 + 1] = B[0]; img[0:44, tx + wd // 2:tx + wd // 2 + 1] = B[2]
        for y in range(2, 44, 6): img[y, tx - wd // 2 + 1:tx + wd // 2] = B[0]
    # ground
    img[40:] = C[1]
    for y in range(40, H):
        for x in range(W):
            n = rnd(np.array([x // 2]), np.array([y // 2 + 77]))[0]
            img[y, x] = C[0] if n < .6 else C[1] if n < .8 else C[2] if n < .95 else C[3]
    for k in range(30):
        x, y = int(rnd(np.array([k]), np.array([12]))[0] * W), 44 + int(rnd(np.array([k]), np.array([13]))[0] * 40)
        img[y, x:x + 3] = C[3]; img[y - 1, x + 1] = C[2]
    img[38:42] = B[0]
    return img, [A, B, C]

def fen():
    A = [(8, 22, 22), (30, 64, 58), (60, 104, 88), (104, 148, 120)]        # mossy temple wall
    B = [(8, 22, 22), (30, 80, 120), (70, 150, 190), (180, 226, 240)]      # water
    C = [(10, 26, 24), (22, 48, 44), (40, 78, 66), (90, 140, 110)]         # wet flagstones
    img = np.zeros((H, W, 3), np.uint8); img[:] = A[0]
    for r in range(0, 40, 8):
        off = 8 if (r // 8) % 2 else 0
        for x in range(-off, W, 16):
            n = rnd(np.array([x]), np.array([r + 3]))[0]
            col = A[1] if n < .5 else A[2]
            img[r + 1:r + 8, max(0, x + 1):max(0, x + 16)] = col
            img[r + 1, max(0, x + 1):max(0, x + 16)] = A[3] if col is A[2] else A[2]
    for k in range(26):                                                     # moss and drips
        x = int(rnd(np.array([k]), np.array([21]))[0] * W); y = 1 + int(rnd(np.array([k]), np.array([22]))[0] * 36)
        img[y:y + 3, min(x, W - 2):min(x, W - 2) + 2] = A[3]
    for px in (30, 80, 130):                                                # pillars
        img[0:42, px - 4:px + 4] = A[2]; img[0:42, px - 4:px - 3] = A[3]; img[0:42, px + 3:px + 4] = A[0]
        for y in range(4, 42, 8): img[y, px - 4:px + 4] = A[0]
    for y in range(40, H):                                                  # shallow water over the floor
        base = B[1] if (y // 3) % 2 == 0 else B[0]
        img[y, :] = base
        for x in range(W):
            if (x + y * 5) % 17 == 0 or (x * 3 + y) % 29 == 0: img[y, x] = B[2]
    for sx in range(0, W, 40):
        img[44:48, sx:sx + 14] = C[2]; img[44, sx:sx + 14] = C[3]              # stepping stones
        img[70:74, sx + 20:sx + 34] = C[2]; img[70, sx + 20:sx + 34] = C[3]
    img[38:41] = A[1]
    return img, [A, B, C]

def sea():
    A = [(120, 176, 232), (176, 216, 248), (248, 248, 255), (96, 144, 208)]    # sky
    B = [(10, 48, 110), (30, 90, 160), (70, 140, 210), (200, 232, 250)]        # sea
    C = [(60, 36, 20), (120, 76, 40), (168, 116, 64), (30, 90, 160)]           # ship rail
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(40):
        img[y, :] = A[0] if y < 14 else (A[1] if (y + (np.arange(W) % 2)).mean() > 0 and y < 28 else A[1])
    img[:14] = A[0]; img[14:30] = A[1]
    for cx, cy, r in ((24, 8, 7), (36, 10, 6), (110, 6, 6), (122, 9, 7)):
        m = ((xx - cx) / (r * 1.7)) ** 2 + ((yy - cy) / r) ** 2 < 1
        img[m] = A[2]
    img[34:40] = A[3]
    for y in range(40, H):
        base = B[1] if ((y // 4) % 2 == 0) else B[0]
        img[y, :] = base
        for x in range(W):
            if ((x + y * 3) % 23) < 2 or ((x * 2 + y) % 31) == 0: img[y, x] = B[2]
            if ((x + y * 5) % 47) == 0: img[y, x] = B[3]
    img[78:H] = C[1]; img[78, :] = C[2]; img[84:H][(xx[84:H] % 16) < 2] = C[0]
    return img, [A, B, C]

def tomb():
    A = [(40, 26, 10), (150, 112, 52), (214, 170, 84), (252, 224, 140)]        # carved sandstone wall
    B = [(150, 112, 52), (214, 176, 100), (240, 208, 134), (255, 244, 190)]    # sand floor
    C = [(24, 120, 128), (60, 200, 200), (250, 200, 64), (40, 26, 10)]         # turquoise inlay / gold
    img = np.zeros((H, W, 3), np.uint8); img[:] = A[0]
    for r in range(0, 40, 8):
        off = 8 if (r // 8) % 2 else 0
        for x in range(-off, W, 16):
            n = rnd(np.array([x]), np.array([r + 5]))[0]
            col = A[1] if n < .5 else A[2]
            img[r + 1:r + 8, max(0, x + 1):max(0, x + 16)] = col
            img[r + 1, max(0, x + 1):max(0, x + 16)] = A[3] if col is A[2] else A[2]
    for y0 in (12, 26):                                                     # hieroglyph band
        img[y0:y0 + 6, :] = A[0]
        for x in range(2, W - 6, 9):
            k = int(rnd(np.array([x]), np.array([y0]))[0] * 4)
            if k == 0: img[y0 + 1:y0 + 5, x + 1:x + 4] = C[2]
            elif k == 1: img[y0 + 1:y0 + 5, x + 2] = C[1]; img[y0 + 3, x:x + 5] = C[1]
            elif k == 2: img[y0 + 1:y0 + 5, x:x + 2] = C[0]; img[y0 + 4, x:x + 5] = C[0]
            else: img[y0 + 2:y0 + 4, x:x + 5] = C[2]
    for px in (30, 80, 130):                                                # sun pillars
        img[0:42, px - 5:px + 5] = A[2]; img[0:42, px - 5:px - 3] = A[3]; img[0:42, px + 3:px + 5] = A[0]
        img[0:5, px - 5:px + 5] = C[2]
    img[38:41] = A[0]
    for y in range(40, H):                                                  # drifted sand
        base = B[1] if ((y // 4) % 2 == 0) else B[0]
        img[y, :] = base
        for x in range(W):
            if ((x * 3 + y * 7) % 29) < 2: img[y, x] = B[2]
            if ((x + y * 5) % 53) == 0: img[y, x] = B[3]
    return img, [A, B, C]

def frost():
    A = [(90, 120, 170), (150, 186, 222), (226, 240, 252), (60, 84, 130)]      # pale winter sky
    B = [(255, 255, 255), (214, 232, 248), (160, 196, 232), (110, 150, 200)]   # snow
    C = [(40, 60, 96), (80, 110, 150), (200, 224, 244), (30, 44, 70)]          # ice crags / pines
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(40): img[y, :] = A[1] if y > 22 else A[0]
    for cx, cy, r in ((26, 8, 7), (60, 11, 6), (104, 7, 7), (136, 10, 6)):
        m = ((xx - cx) / (r * 1.7)) ** 2 + ((yy - cy) / r) ** 2 < 1
        img[m] = A[2]
    for k, (x0, w, h) in enumerate(((0, 40, 26), (30, 36, 18), (62, 48, 30), (104, 38, 20), (132, 34, 28))):      # distant peaks
        for x in range(x0, min(W, x0 + w)):
            top = 40 - int(h * (1 - abs((x - x0) - w / 2) / (w / 2)))
            img[top:40, x] = C[1]
            img[top:top + 3, x] = C[2]
    img[38:41] = C[0]
    for y in range(40, H):
        img[y, :] = B[0] if (y // 5) % 2 == 0 else B[1]
        for x in range(W):
            if ((x * 3 + y * 5) % 31) < 2: img[y, x] = B[2]
            if ((x + y * 7) % 61) == 0: img[y, x] = B[3]
    return img, [A, B, C]

PAINTERS = {1: forest, 2: crypt, 3: mine, 4: fen, 5: sea, 6: tomb, 7: frost}
