"""Opening story cards: 160x96 painted art + baked 5x7-font text, quantised to 7 art palettes + 1 text palette."""
import math, numpy as np
from PIL import Image

W, H = 160, 144
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
yy, xx = np.mgrid[0:96, 0:160]
THR = BAYER[yy % 4, xx % 4]
TXTPAL = [(8, 10, 32), (245, 245, 255), (248, 200, 64), (120, 130, 170)]

def sky(stops, y0=0, y1=96):
    img = np.zeros((96, 160, 3), np.uint8)
    n = len(stops) - 1
    for y in range(96):
        f = min(max((y - y0) / (y1 - y0), 0), 1) * n
        lo = min(int(f), n - 1); fr = f - lo
        for x in range(160):
            img[y, x] = stops[lo + (1 if fr > THR[y, x] else 0)]
    return img

def hills(img, col, base, amp, ph, f1=19.0, f2=7.3):
    for x in range(160):
        h = base + amp * math.sin(x / f1 + ph) + amp * .5 * math.sin(x / f2 + ph * 2)
        img[int(h):, x] = col

def disc(img, cx, cy, r, col):
    d = np.hypot(xx + .5 - cx, yy + .5 - cy); img[d < r] = col; return d

def halo(img, cx, cy, r0, r1, col):
    d = np.hypot(xx + .5 - cx, yy + .5 - cy)
    m = (d >= r0) & (d < r1) & (THR < (r1 - d) / (r1 - r0)); img[m] = col

def rect(img, x0, y0, x1, y1, col): img[y0:y1, x0:x1] = col

def castle(img, x, base, col, s=1):
    rect(img, x, base - 18 * s, x + 24 * s, base + 4, col)
    for tx in (x - 4 * s, x + 22 * s): rect(img, tx, base - 26 * s, tx + 7 * s, base + 4, col)
    rect(img, x + 9 * s, base - 32 * s, x + 15 * s, base - 16 * s, col)
    for bx in range(x - 4 * s, x + 29 * s, 3): rect(img, bx, base - 29 * s, bx + 2, base - 26 * s, col)

def pines(img, col, base, seed, n=22):
    r = np.random.RandomState(seed)
    for _ in range(n):
        px = r.randint(0, 160); h = r.randint(10, 22); w = h // 3 + 2
        for k in range(h):
            half = max(1, int(w * (k + 1) / h))
            y = base - h + k
            if 0 <= y < 96: img[y, max(0, px - half):min(160, px + half + 1)] = col
        img[base - 2:base + 3, max(0, px - 1):px + 2] = col

def figure(img, cx, base, col, sword=True):
    ell = lambda ex, ey, rx, ry: img.__setitem__(np.hypot(xx + .5 - ex, yy + .5 - ey) < max(rx, ry), col) if False else None
    d = np.hypot(xx + .5 - cx, yy + .5 - (base - 20)); img[d < 3.2] = col          # head
    rect(img, cx - 3, base - 17, cx + 4, base - 6, col)                              # torso
    rect(img, cx - 3, base - 7, cx - 1, base, col); rect(img, cx + 1, base - 7, cx + 3, base, col)   # legs
    for k in range(10): img[base - 17 + k, cx - 4 - k // 2 - 1: cx - 3] = col       # cape
    if sword:
        rect(img, cx + 4, base - 24, cx + 6, base - 17, col)                         # raised arm
        rect(img, cx + 5, base - 42, cx + 6, base - 24, (255, 252, 230))             # blade
        rect(img, cx + 3, base - 25, cx + 8, base - 24, col)                         # guard

def eclipse(img, cx, cy, r, glow=True, crescent=False):
    d = np.hypot(xx + .5 - cx, yy + .5 - cy)
    if glow:
        m = (d >= r) & (d < r + 14) & (THR < (r + 14 - d) / 10); img[m] = (248, 200, 64)
        img[(d >= r) & (d < r + 3)] = (255, 244, 200)
        for k in range(14):
            a = k / 14 * 2 * math.pi + .1
            for t in np.arange(r + 3, r + 12 + (k % 3) * 3, .5):
                px, py = int(cx + math.cos(a) * t), int(cy + math.sin(a) * t)
                if 0 <= px < 160 and 0 <= py < 96: img[py, px] = (255, 232, 140)
    img[d < r] = (10, 6, 18)
    if crescent:
        d2 = np.hypot(xx + .5 - (cx + 3), yy + .5 - (cy - 3))
        img[(d < r) & (d2 >= r - 1)] = (255, 250, 230)

def art(kind):
    if kind == 0:     # the golden age
        img = sky([(255, 196, 92), (255, 224, 140), (255, 244, 204)], 0, 70)
        halo(img, 80, 40, 12, 34, (255, 236, 160)); disc(img, 80, 40, 12, (255, 252, 226))
        hills(img, (132, 176, 84), 66, 5, 0.5); castle(img, 104, 72, (96, 124, 72), 1)
        hills(img, (84, 140, 64), 76, 5, 2.0, 23, 9); hills(img, (50, 104, 52), 88, 4, 4.0, 17, 6)
        for (hx, hy) in ((26, 78), (40, 80), (56, 77)):
            rect(img, hx, hy, hx + 8, hy + 5, (236, 214, 160)); img[hy - 3:hy, hx + 1:hx + 7] = (196, 72, 56)
    elif kind == 1:   # the eclipse
        img = sky([(10, 6, 28), (30, 18, 62), (60, 34, 98)], 0, 80)
        r = np.random.RandomState(4)
        for _ in range(50): img[r.randint(0, 50), r.randint(0, 160)] = (235, 235, 255)
        eclipse(img, 80, 42, 17)
        hills(img, (20, 14, 40), 70, 5, 0.5); castle(img, 104, 76, (10, 6, 22), 1); hills(img, (10, 6, 22), 82, 4, 2.0, 23, 9)
    elif kind == 2:   # shadows on the roads
        img = sky([(26, 6, 16), (66, 18, 28), (120, 44, 36)], 0, 80)
        halo(img, 36, 80, 4, 22, (240, 120, 40)); disc(img, 36, 80, 4, (255, 190, 80))
        hills(img, (24, 10, 22), 66, 5, 0.9); pines(img, (14, 6, 16), 78, 3, 24)
        hills(img, (10, 4, 12), 82, 3, 3.0, 21, 5)
        r = np.random.RandomState(9)
        for _ in range(9):
            ex, ey = r.randint(6, 150), r.randint(76, 92)
            img[ey, ex] = img[ey, ex + 3] = (255, 220, 60)
    elif kind == 3:   # the prophecy
        img = sky([(20, 14, 58), (84, 44, 110), (230, 124, 92)], 0, 74)
        r = np.random.RandomState(2)
        for _ in range(40): img[r.randint(0, 36), r.randint(0, 160)] = (240, 240, 255)
        halo(img, 80, 52, 4, 18, (255, 200, 130)); disc(img, 80, 52, 3, (255, 252, 230))
        hills(img, (40, 28, 70), 74, 4, 0.7); hills(img, (14, 10, 30), 84, 3, 2.5, 25, 8)
        figure(img, 80, 88, (8, 6, 18), sword=False)
        img[44:47, 78:83] = (255, 252, 230)
    else:             # the destiny
        img = sky([(12, 14, 52), (80, 60, 120), (255, 190, 90)], 0, 80)
        eclipse(img, 80, 30, 14, crescent=True)
        hills(img, (60, 36, 70), 74, 4, 0.7); hills(img, (14, 10, 30), 84, 3, 2.5, 25, 8)
        figure(img, 80, 90, (8, 6, 18), sword=True)
    return img

def wrap(s, n=26):
    out, cur = [], ''
    for w in s.split():
        if len(cur) + len(w) + (1 if cur else 0) > n: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + [cur]

PAGES = [
    "Long ago the Sun watched over the Vale of Aldren, and the dead slept soundly in its light.",
    "Then, at high noon, the Sun went black. The Great Eclipse has not lifted since that day.",
    "Wolves stalk the roads. The Barrow dead walk again. Villages bar their doors and pray for dawn.",
    "The elders whisper of a child born under the last sunrise, marked by the sky, who will carry the light home.",
    "That child is CAELUM. Gather allies. Wake the six beacons. Break the Eclipse and bring back the dawn.",
]

def build(tile2bpp, c15, G, TileSet):
    pages = []
    for k, text in enumerate(PAGES):
        full = np.zeros((H, W, 3), np.uint8); full[:] = TXTPAL[0]
        full[:96] = art(k)
        full[97:99, :] = TXTPAL[2]
        lines = wrap(text)
        for li, ln in enumerate(lines):
            x0 = (W - len(ln) * 6) // 2
            for i, ch in enumerate(ln):
                if ch == ' ': continue
                col = TXTPAL[2] if ln.startswith('That child') and 'CAELUM' in ch else TXTPAL[1]
                for gy, row in enumerate(G[ch]):
                    for gx, b in enumerate(row):
                        if b == '1': full[101 + li * 8 + gy, x0 + i * 6 + gx] = col
        # --- palette fitting for the 12 art cell rows
        art_img = full[:96]
        q = Image.fromarray(art_img).quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        qp = np.array(q.getpalette()[:48], np.uint8).reshape(-1, 3)
        qi = np.array(q)
        sets = []
        cell_sets = {}
        for cy in range(12):
            for cx in range(20):
                blk = qi[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].reshape(-1)
                cnt = np.bincount(blk, minlength=16)
                cols = [c for c in np.argsort(-cnt) if cnt[c]][:4]
                cell_sets[(cy, cx)] = frozenset(int(c) for c in cols)
        sets = list({s for s in cell_sets.values()})
        sets = [set(s) for s in sets]
        while len(sets) > 7:
            best = None
            for i in range(len(sets)):
                for j in range(i + 1, len(sets)):
                    u = len(sets[i] | sets[j])
                    cost = (max(u - 4, 0), u)
                    if best is None or cost < best[0]: best = (cost, i, j)
            _, i, j = best
            sets[i] = sets[i] | sets[j]; del sets[j]
        pals = []
        for s in sets:
            c = sorted(s)
            if len(c) > 4: c = c[:4]
            while len(c) < 4: c.append(c[-1])
            pals.append([tuple(int(v) for v in qp[i]) for i in c])
        while len(pals) < 7: pals.append(pals[-1])
        pals.append(TXTPAL)
        P = np.array(pals, float)
        ts = TileSet(512); tmap = []; amap = []; out = np.zeros_like(full); worst = 0
        for cy in range(18):
            for cx in range(20):
                blk = full[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].reshape(-1, 3).astype(float)
                d = ((blk[:, None, None, :] - P[None]) ** 2).sum(-1)
                cand = [7] if cy >= 12 else range(7)
                e, p = min((d[:, p, :].min(1).sum(), p) for p in cand)
                worst = max(worst, e / 64)
                idx = d[:, p, :].argmin(1).reshape(8, 8).astype(np.uint8)
                tid, fx, fy = ts.add(idx)
                tmap.append(tid & 0xFF); amap.append(p | ((tid >> 8) << 3) | (fx << 5) | (fy << 6))
                out[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.array(pals[p], np.uint8)[idx]
        print(f'story {k}: {len(ts.tiles)} tiles, worst cell err {worst:.0f}')
        pages.append((b''.join(tile2bpp(t) for t in ts.tiles), len(ts.tiles), bytes(tmap), bytes(amap),
                      b''.join(c15(c).to_bytes(2, 'little') for p in pals for c in p), out))
    return pages
