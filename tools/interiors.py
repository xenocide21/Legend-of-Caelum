"""Building interiors (v0.4): Inn, Smithy, General Store, Chapel.

Rooms are cut-away isometric boxes floating over black: wood (or rug) floor diamonds, two back walls
(NW and NE) painted into the ground layer, furniture as props (walk-behind works), an exit mat on the
front-left (SW) edge that warps back outside.
"""
import numpy as np
import build_assets as BA
from build_assets import MapDef, Canvas, lat, centre, T_WOOD, T_RUG, T_VOID, T_MAT

WOOD = [(64, 40, 24), (120, 80, 48), (160, 112, 64), (200, 152, 96)]
WALL = [(48, 32, 24), (120, 80, 48), (224, 200, 152), (248, 232, 200)]
RUG = [(80, 24, 32), (160, 40, 48), (216, 168, 64), (120, 80, 48)]
VOID = [(0, 0, 0), (24, 16, 16), (56, 64, 104), (120, 80, 48)]
FURN = [WOOD[1], (48, 28, 16), (152, 96, 48), (208, 160, 96)]
CLOTH = [WOOD[1], (40, 32, 48), (240, 240, 232), (184, 48, 56)]
METAL = [WOOD[1], (40, 40, 48), (136, 136, 152), (216, 216, 232)]
PALS = [WOOD, WALL, RUG, VOID, FURN, CLOTH, METAL]

N = 16
WALL_H = 44

def box(cv, Wc, N_, E, S, h, pal, top=3, left=2, right=1, out=1):
    """iso box over a footprint; colours are palette indices into pal."""
    L = cv.L
    tp = cv.mask([L(Wc, h), L(S, h), L(E, h), L(N_, h)])
    lf = cv.mask([L(Wc), L(S), L(S, h), L(Wc, h)])
    rt = cv.mask([L(S), L(E), L(E, h), L(S, h)])
    cv.put(lf, pal[left]); cv.put(rt, pal[right]); cv.put(tp, pal[top])
    cv.put(cv.outline_of(lf | rt | tp), pal[out])
    return tp, lf, rt

def prop_canvas(u0, v0, w, d, h, n=N, pad=4):
    Wc, N_, E, S = lat(u0, v0, n), lat(u0, v0 + d, n), lat(u0 + w, v0 + d, n), lat(u0 + w, v0, n)
    top = min(p[1] for p in (Wc, N_, E, S)) - h - pad
    cv = Canvas(Wc[0] - pad, top, E[0] - Wc[0] + 2 * pad, S[1] - top + pad)
    return cv, Wc, N_, E, S

def base_y(u0, v0, w, n=N):
    return centre(u0 + w - 1, v0, n)[1]

# ------------------------------------------------------------------ furniture
def counter(m, u0, v0, w, d):
    cv, Wc, N_, E, S = prop_canvas(u0, v0, w, d, 14)
    tp, lf, rt = box(cv, Wc, N_, E, S, 14, FURN)
    xs, ys = cv.grid()
    cv.put(lf & ((xs + ys) % 6 == 0), FURN[1])
    m.prop(base_y(u0, v0, w), cv, [FURN])
    for a in range(w):
        for b in range(d): m.solid(u0 + a, v0 + b)

def shelf(m, u0, v0, w=1, d=1, h=34, pal=FURN, dots=True):
    cv, Wc, N_, E, S = prop_canvas(u0, v0, w, d, h)
    tp, lf, rt = box(cv, Wc, N_, E, S, h, pal)
    xs, ys = cv.grid()
    shelfline = (lf | rt) & ((ys + 0) % 9 == 0)
    cv.put(shelfline, pal[1])
    if dots:   # goods on the shelves
        g = (lf | rt) & ((ys % 9) >= 3) & ((ys % 9) <= 6) & ((xs % 4) < 2)
        cv.put(g & ((xs // 4 + ys // 9) % 3 == 0), pal[3])
        cv.put(g & ((xs // 4 + ys // 9) % 3 == 1), pal[1])
    m.prop(base_y(u0, v0, w), cv, [pal])
    for a in range(w):
        for b in range(d): m.solid(u0 + a, v0 + b)

def bed(m, u0, v0):
    cv, Wc, N_, E, S = prop_canvas(u0, v0, 2, 1, 12)
    box(cv, Wc, N_, E, S, 6, CLOTH, top=3, left=1, right=1)
    # mattress + blanket
    k = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    tp, lf, rt = box(cv, Wc, N_, E, S, 9, CLOTH, top=2, left=2, right=1)
    a, b = k(Wc, S, .35), k(N_, E, .35)
    blanket = cv.mask([cv.L(a, 9), cv.L(S, 9), cv.L(E, 9), cv.L(b, 9)]) | cv.mask([cv.L(a), cv.L(S), cv.L(S, 9), cv.L(a, 9)])
    cv.put(blanket, CLOTH[3])
    cv.put(cv.outline_of(tp | lf | rt), CLOTH[1])
    # headboard
    hb = cv.mask([cv.L(Wc), cv.L(N_), cv.L(N_, 18), cv.L(Wc, 18)])
    cv.put(hb, FURN[2]); cv.put(cv.outline_of(hb), CLOTH[1])
    m.prop(base_y(u0, v0, 2), cv, [CLOTH])
    m.solid(u0, v0); m.solid(u0 + 1, v0)

def barrel(m, u, v):
    cx, cy = centre(u, v, N)
    cv = Canvas(cx - 10, cy - 24, 20, 28)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    body = (abs(xs + .5 - X) <= 7) & (ys + .5 >= Y - 16) & (ys + .5 <= Y)
    body |= cv.ellipse_mask(X, Y, 7, 3.5)
    top = cv.ellipse_mask(X, Y - 16, 7, 3.5)
    cv.put(body, FURN[2]); cv.put(body & ((xs + .5 - X) > 3), FURN[1])
    cv.put(body & ((ys == int(Y - 12)) | (ys == int(Y - 4))), FURN[1])
    cv.put(top, FURN[3]); cv.put(cv.outline_of(body | top), FURN[1])
    m.prop(cy, cv, [FURN]); m.solid(u, v)

def anvil(m, u, v):
    cx, cy = centre(u, v, N)
    cv = Canvas(cx - 12, cy - 18, 24, 22)
    L = lambda p: (p[0] - cv.x0, p[1] - cv.y0)
    pts = [(cx - 10, cy - 12), (cx + 10, cy - 12), (cx + 6, cy - 7), (cx + 3, cy - 7), (cx + 5, cy), (cx - 5, cy), (cx - 3, cy - 7), (cx - 6, cy - 7)]
    m_ = cv.mask([L(p) for p in pts])
    cv.put(m_, METAL[2]); cv.put(m_ & (cv.grid()[1] < (cy - 10 - cv.y0)), METAL[3])
    cv.put(cv.outline_of(m_), METAL[1])
    m.prop(cy, cv, [METAL]); m.solid(u, v)

def rack(m, u, v):
    """weapon rack: a frame with three blades"""
    cx, cy = centre(u, v, N)
    cv = Canvas(cx - 12, cy - 34, 24, 38)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    frame = ((ys == Y - 4) | (ys == Y - 26)) & (abs(xs - X) <= 10)
    frame |= ((abs(xs - X) == 10) & (ys >= Y - 27) & (ys <= Y))
    cv.put(frame, FURN[1])
    for k, dx in enumerate((-6, 0, 6)):
        blade = (abs(xs - (X + dx)) <= (0 if k == 1 else 1)) & (ys >= Y - 30) & (ys <= Y - 8)
        cv.put(blade, METAL[3]); cv.put((abs(xs - (X + dx)) <= 2) & (ys == Y - 10), METAL[1])
        cv.put((xs == X + dx) & (ys > Y - 10) & (ys <= Y - 5), FURN[2])
    m.prop(cy, cv, [METAL]); m.solid(u, v)

def armor_stand(m, u, v):
    cx, cy = centre(u, v, N)
    cv = Canvas(cx - 10, cy - 34, 20, 38)
    xs, ys = cv.grid()
    X = cx - cv.x0; Y = cy - cv.y0
    pole = (xs == X) & (ys >= Y - 6) & (ys <= Y)
    torso = cv.ellipse_mask(X, Y - 16, 7, 9) & (ys <= Y - 9)
    helm = cv.ellipse_mask(X, Y - 27, 4, 4)
    cv.put(pole, FURN[1]); cv.put(torso, METAL[2]); cv.put(torso & ((xs + ys) % 3 == 0), METAL[3])
    cv.put(helm, METAL[2]); cv.put(cv.outline_of(torso | helm), METAL[1])
    cv.put(cv.ellipse_mask(X, Y, 6, 2.5), FURN[1])
    m.prop(cy, cv, [METAL]); m.solid(u, v)

def pew(m, u0, v0, d=2):
    cv, Wc, N_, E, S = prop_canvas(u0, v0, 1, d, 16)
    box(cv, Wc, N_, E, S, 7, FURN)
    # backrest along the back (NE side) edge
    back = cv.mask([cv.L(N_), cv.L(E), cv.L(E, 15), cv.L(N_, 15)])
    cv.put(back, FURN[2]); cv.put(cv.outline_of(back), FURN[1])
    m.prop(base_y(u0, v0, 1), cv, [FURN])
    for b in range(d): m.solid(u0, v0 + b)

def altar(m, u0, v0, w=1, d=2):
    cv, Wc, N_, E, S = prop_canvas(u0, v0, w, d, 30)
    tp, lf, rt = box(cv, Wc, N_, E, S, 14, CLOTH, top=2, left=2, right=1)
    xs, ys = cv.grid()
    cv.put(lf & (abs((xs - cv.L(Wc)[0]) - 8) <= 2), CLOTH[3])          # red stole
    # candles
    for t in (.3, .7):
        px = Wc[0] + (E[0] - Wc[0]) * t; py = Wc[1] + (E[1] - Wc[1]) * t - 14
        X, Y = px - cv.x0, py - cv.y0
        cv.put((abs(xs - X) <= 0) & (ys >= Y - 7) & (ys <= Y - 1), CLOTH[2])
        cv.put((abs(xs - X) <= 0) & (ys >= Y - 10) & (ys <= Y - 8), CLOTH[3])
    m.prop(base_y(u0, v0, w), cv, [CLOTH])
    for a in range(w):
        for b in range(d): m.solid(u0 + a, v0 + b)

def table(m, u, v):
    cv, Wc, N_, E, S = prop_canvas(u, v, 1, 1, 12)
    tp, lf, rt = box(cv, Wc, N_, E, S, 11, FURN)
    xs, ys = cv.grid()
    # see-through legs: clear the middle of the sides
    hole = (lf | rt) & (ys > cv.L(S, 8)[1] - 6) & (ys < cv.L(S)[1] - 1)
    hole &= ~cv.outline_of(lf | rt)
    cv.a[hole] = False
    m.prop(base_y(u, v, 1), cv, [FURN]); m.solid(u, v)

# ------------------------------------------------------------------ rooms
class Room(MapDef):
    def __init__(s, name, u0, v0, u1, v1, floor=T_WOOD):
        super().__init__(name, 'inside', N, T_VOID, 4)
        s.terr[:] = T_VOID
        s.room = (u0, v0, u1, v1)
        for u in range(N):
            for v in range(N):
                inside = u0 <= u <= u1 and v0 <= v <= v1
                s.T(u, v, floor if inside else T_VOID)
                if not inside: s.logic[u, v] |= 1
        s.ground_painter = s.paint_walls
        s.windows = []

    def paint_walls(s, img):
        u0, v0, u1, v1 = s.room
        H, W, _ = img.shape
        A = lat(u0, v0, N); B = lat(u0, v1 + 1, N); C = lat(u1 + 1, v1 + 1, N)
        cv = Canvas(0, 0, W, H)
        L = cv.L
        left = cv.mask([L(A), L(B), L(B, WALL_H), L(A, WALL_H)])
        right = cv.mask([L(B), L(C), L(C, WALL_H), L(B, WALL_H)])
        xs, ys = cv.grid()
        col = np.zeros((H, W), np.int64) - 1
        col[left] = 2; col[right] = 3
        # timber: posts every 32 px, top beam, baseboard
        posts = (left | right) & (((xs - int(A[0])) % 32) < 2)
        col[posts] = 1
        def band(p, q, lo, hi):
            return cv.mask([L(p, lo), L(q, lo), L(q, hi), L(p, hi)])
        col[band(A, B, 0, 3) | band(B, C, 0, 3)] = 0
        col[band(A, B, WALL_H - 4, WALL_H) | band(B, C, WALL_H - 4, WALL_H)] = 1
        # windows
        for side, t in s.windows:
            p, q = (A, B) if side == 'L' else (B, C)
            a = (p[0] + (q[0] - p[0]) * (t - .07), p[1] + (q[1] - p[1]) * (t - .07))
            b = (p[0] + (q[0] - p[0]) * (t + .07), p[1] + (q[1] - p[1]) * (t + .07))
            w = cv.mask([L(a, 18), L(b, 18), L(b, 32), L(a, 32)])
            fr = cv.outline_of(w)
            col[w] = 0; col[fr] = 1
            # light blue glass in the void palette (index 2 of VOID)
            glass = w & ~fr & (((xs + ys) % 3) != 0)
            img[glass] = VOID[2]
            col[glass] = -1
        sel = col >= 0
        img[sel] = np.array(WALL, np.uint8)[col[sel]]
        # wall-floor seam
        seam = band(A, B, 0, 1) | band(B, C, 0, 1)
        img[seam] = WALL[0]

    def exit_mat(s, u, v, dest_map, du, dv):
        s.T(u, v, T_MAT)
        s.logic[u, v] &= 0xFE
        s.event(u, v, {'type': 'warp', 'map': dest_map, 'u': du, 'v': dv, 'dir': 2})
        s.start = (u, v + 1, 0)


def inn(town_door):
    r = Room('INN', 4, 4, 11, 11)
    r.windows = [('L', .3), ('L', .75), ('R', .5)]
    for v in range(4, 12): r.T(7, v, T_RUG)
    bed(r, 4, 11); bed(r, 9, 11)
    counter(r, 9, 5, 2, 1)
    table(r, 5, 7); barrel(r, 4, 9); barrel(r, 11, 9)
    r.exit_mat(7, 3, 0, *town_door)
    r.spawn('woman', 10, 6, data=110, radius=0, dir=2, near=False)    # innkeeper, behind the counter
    r.spawn('man', 5, 5, data=7, radius=2, dir=1)                     # a traveller
    return r

def smithy(town_door):
    r = Room('SMITHY', 4, 4, 11, 11)
    r.windows = [('L', .5), ('R', .3), ('R', .75)]
    counter(r, 9, 6, 1, 3)
    anvil(r, 6, 9); rack(r, 4, 10); rack(r, 4, 7); armor_stand(r, 6, 11); armor_stand(r, 8, 11)
    barrel(r, 11, 11)
    r.exit_mat(7, 3, 0, *town_door)
    r.spawn('man', 8, 7, data=101, radius=0, dir=1, near=False)       # the smith, behind the counter
    return r

def store(town_door):
    r = Room('GENERAL STORE', 4, 4, 11, 11)
    r.windows = [('R', .5)]
    for v in (6, 8, 10): shelf(r, 4, v)
    for u in (5, 7): shelf(r, u, 11)
    counter(r, 9, 6, 1, 3)
    barrel(r, 6, 6); barrel(r, 11, 11)
    r.exit_mat(7, 3, 0, *town_door)
    r.spawn('woman', 8, 7, data=100, radius=0, dir=1, near=False)     # shopkeeper, behind the counter
    r.spawn('child', 6, 8, data=8, radius=1, dir=1)                   # a kid browsing
    return r

def chapel(town_door):
    r = Room('CHAPEL', 4, 2, 11, 13)
    r.windows = [('L', .2), ('L', .45), ('L', .7), ('R', .3), ('R', .7)]
    for v in range(2, 14): r.T(7, v, T_RUG); r.T(8, v, T_RUG)
    for u in (5, 10):
        for v in (4, 7, 10): pew(r, u, v, 2)
    altar(r, 7, 13, 2, 1)
    r.exit_mat(7, 1, 0, *town_door)
    r.spawn('elder', 9, 12, data=111, radius=0, dir=2, near=False)    # Brother Ivo, by the altar
    r.spawn('woman', 6, 12, data=9, radius=1, dir=2)                  # a sister of the chapel
    return r

def tower(overworld_exit):
    """Tower of Glass: Elexa's study (map 11). Walking up to her plays her recruit scene."""
    from build_assets import SC_TEXT, SC_MOVE, SC_JOIN, SC_REMOVE, SC_FLAG
    r = Room('TOWER OF GLASS', 4, 4, 11, 11)
    r.windows = [('L', .25), ('L', .5), ('L', .75), ('R', .25), ('R', .5), ('R', .75)]
    for v in range(4, 12): r.T(7, v, T_RUG); r.T(8, v, T_RUG)
    for v in (5, 7, 9): shelf(r, 4, v)
    for u in (5, 6): shelf(r, u, 11)
    shelf(r, 11, 5); shelf(r, 11, 7)
    table(r, 10, 9); barrel(r, 11, 11)
    r.exit_mat(7, 3, 1, overworld_exit[0], overworld_exit[1])
    r.spawn('elexa', 8, 9, data=0, radius=0, dir=2, near=False)
    r.scene([(7, 6), (8, 6)], 5, SC_MOVE(0, 2, 2) + SC_TEXT(20) + SC_TEXT(21) + SC_TEXT(22) + SC_JOIN(2) + SC_REMOVE(0) + SC_TEXT(23) + SC_FLAG(5), pre=4)
    return r


def abbey(overworld_exit):
    """Saint Ivo's Abbey (map 16): a long nave with pews; walking up to the altar plays Aurelie's recruit scene."""
    from build_assets import SC_TEXT, SC_MOVE, SC_JOIN, SC_REMOVE, SC_FLAG
    r = Room('SAINT IVO ABBEY', 4, 2, 11, 13)
    r.windows = [('L', .2), ('L', .45), ('L', .7), ('R', .2), ('R', .45), ('R', .7)]
    for v in range(2, 14): r.T(7, v, T_RUG); r.T(8, v, T_RUG)
    for u in (5, 10):
        for v in (4, 7, 10): pew(r, u, v, 2)
    altar(r, 7, 13, 2, 1)
    r.exit_mat(7, 1, 1, overworld_exit[0], overworld_exit[1])
    r.spawn('aurelie', 8, 11, data=36, radius=0, dir=2, near=False)
    r.scene([(7, 8), (8, 8)], 7, SC_MOVE(0, 2, 2) + SC_TEXT(35) + SC_TEXT(36) + SC_TEXT(37) + SC_JOIN(3) + SC_REMOVE(0) + SC_TEXT(38) + SC_FLAG(7), pre=5)
    return r
