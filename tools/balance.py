"""Balance model (v1.1): hero power curve -> enemy stat curve -> per-area multiplier table.

Heroes level on a fixed XP table. Enemies are defined by a *base row* (role constants at reference level L0) and every map has a
natural level NL[map]; the battle code multiplies the base row by MS[map] = curve(NL) / curve(L0). Scripted/super bosses and arena tiers
use pseudo rows (58+). Everything here is data: change a number, rebuild, rerun the playtest bot (tools/playtest).
"""
import math

# ---- party model -----------------------------------------------------------------------------------------------------------------
GROW = {  # class: hp min/max, mp min/max, % chance of +2 for str, def, mag, spd (from bt_grow)
    'fighter': (9, 12, 1, 2, 70, 60, 10, 40), 'ranger': (7, 9, 1, 2, 50, 40, 20, 70),
    'wizard': (4, 6, 3, 4, 10, 20, 80, 40), 'cleric': (6, 8, 3, 4, 30, 40, 70, 30)}
START = {  # hp, mp, str, def, mag, spd, start weapon atk (doubled gear table), row (0 front)
    'fighter': (40, 10, 12, 8, 2, 7, 16, 0), 'ranger': (32, 10, 10, 6, 3, 10, 14, 1),
    'wizard': (22, 20, 4, 4, 12, 8, 4, 1), 'cleric': (28, 18, 7, 7, 10, 6, 12, 0)}
ARM_SHARE = {'fighter': 1.0, 'ranger': 0.75, 'wizard': 0.45, 'cleric': 0.8}          # how much of the party's armour budget each class can wear
GEAR = [  # level, weapon bonus over the starting weapon, armour total, magic bonus: what a party that does the shops and quests has
    (1, 0, 0, 0), (8, 8, 10, 0), (14, 14, 20, 2), (20, 20, 30, 4), (27, 26, 40, 6), (34, 34, 52, 8), (40, 42, 64, 12),
    (46, 50, 78, 16), (52, 60, 92, 20), (60, 72, 110, 24), (75, 90, 130, 30)]

def interp(tab, L):
    for a, b in zip(tab, tab[1:]):
        if a[0] <= L <= b[0]:
            f = (L - a[0]) / (b[0] - a[0])
            return [a[i] + (b[i] - a[i]) * f for i in range(1, len(a))]
    return list(tab[-1][1:])

def hero(cls, L, gear=True):
    g = GROW[cls]; s = START[cls]; n = L - 1
    hp = s[0] + n * (g[0] + g[1]) / 2
    st = s[2] + n * (1 + g[4] / 100); df = s[3] + n * (1 + g[5] / 100); mg = s[4] + n * (1 + g[6] / 100)
    w, a, m = interp(GEAR, L) if gear else (0, 0, 0)
    return dict(hp=hp, str=st, df=df + a * ARM_SHARE[cls], mag=mg + m * (1.0 if cls in ('wizard', 'cleric') else 0.2),
                atk=st + s[6] + (w if cls in ('fighter', 'ranger') else w * 0.4), row=s[7])

def team(L):
    """who is in the party when the story has brought you to about level L (Caelum alone, then Wren, Elexa, Aurelie)."""
    t = ['fighter']
    if L >= 4: t.append('ranger')
    if L >= 7: t.append('wizard')
    if L >= 10: t.append('cleric')
    return t

def party_damage(L, edef, emdef):
    """expected damage per round the bot party does to ONE foe (skills every round, cleric heals ~20% of rounds)."""
    d = 0
    for k in team(L):
        h = hero(k, L); phys = max(1, 1.5 * h['atk'] - edef)
        if k == 'fighter': d += 1.5 * phys * 1.03
        elif k == 'ranger': d += 1.4 * phys * 1.03
        elif k == 'wizard': d += max(1, 16 + 2 * h['mag'] - emdef / 2)
        else: d += 0.8 * max(1, 18 + 2 * h['mag'] - emdef / 2)
    return d

def party_hp(L):
    return sum(hero(k, L)['hp'] for k in team(L))

def foe_hit(atk, L, ranged=False):
    """average damage of one foe attack against a random hero (back row halves melee)."""
    tot = 0
    for k in team(L):
        h = hero(k, L); d = max(1, 2 * atk - h['df'])
        if h['row'] and not ranged: d /= 2
        tot += d
    return tot / len(team(L))

# ---- generic enemy curves (what a "level L" regular mob is) --------------------------------------------------------------------------
def mob_def(L): return 0.22 * 1.5 * hero('fighter', L)['atk']
def mob_mdef(L): return 0.7 * mob_def(L)
MOB_HP_FACTOR = 1.0        # a mob dies to ~0.9 party rounds of focused damage
MOB_HIT_PCT = 0.12         # one mob attack hurts an average hero for this share of its HP (at its natural level)

def mob_hp(L): return MOB_HP_FACTOR * party_damage(L, mob_def(L), mob_mdef(L))
def solve_atk(L, target):
    lo, hi = 1, 400
    for _ in range(40):
        mid = (lo + hi) / 2
        if foe_hit(mid, L) < target: lo = mid
        else: hi = mid
    return lo
def mob_atk(L):
    avg_hp = party_hp(L) / len(team(L))
    return solve_atk(L, MOB_HIT_PCT * avg_hp)

# xp: average fight (group of ~2.2 mobs) should be worth 1/F(L) of the next level
def xp_table(): return [0] + [int(10 * (L - 1) ** 2.4 + 4 * (L - 1)) for L in range(1, 100)]
def fights_per_level(L): return 3 if L < 10 else 5 if L < 25 else 6 if L < 40 else 8
def mob_xp(L):
    xt = xp_table(); nxt = xt[min(99, L + 1)] - xt[L]
    return max(2, nxt / fights_per_level(L) / 2.2)
def mob_gp(L): return 4 + L * 1.6

CURVE = {'hp': mob_hp, 'atk': mob_atk, 'def': mob_def, 'mdef': mob_mdef, 'xp': mob_xp, 'gp': mob_gp}
L0 = 20

# ---- enemies: id -> (role factors vs generic mob at the same level: hp, atk, def, mdef, xp, gp), spd, weak, pct (skill chance) ----------
# hp factor for bosses ~ rounds-to-kill / MOB_HP_FACTOR; atk factor: boss hit vs mob hit
ENEMY = {
    0: ('slime',      (0.8, 0.8, 0.6, 0.6, 0.8, 0.8), 3, 1, 0),
    1: ('wolf',       (0.9, 1.0, 0.9, 0.9, 0.9, 0.9), 12, 1, 0),
    2: ('goblin',     (1.0, 1.0, 1.0, 1.0, 1.0, 1.0), 7, 4, 25),
    3: ('troll',      (4.0, 1.25, 1.2, 1.0, 4.0, 3.0), 5, 1, 30),
    4: ('skeleton',   (1.0, 1.0, 1.0, 1.0, 1.0, 1.0), 6, 9, 20),
    5: ('bat',        (0.6, 0.8, 0.7, 0.9, 0.7, 0.7), 15, 4, 0),
    6: ('wight',      (8.8, 1.24, 1.2, 1.2, 20.0, 8.0), 8, 9, 40),
    7: ('golem',      (10.4, 1.17, 1.5, 0.8, 20.0, 8.0), 5, 4, 35),
    8: ('hydra',      (4.3, 1.33, 1.1, 1.0, 8.0, 3.0), 7, 1, 30),       # per head, three heads
    9: ('seaserpent', (1.6, 1.1, 1.0, 1.0, 1.6, 1.6), 9, 1, 30),
    10: ('corvin',    (9.0, 1.3, 1.1, 1.1, 7.0, 0.0), 11, 4, 30),
    11: ('mummy',     (1.3, 1.1, 1.1, 1.1, 1.2, 1.2), 5, 9, 25),
    12: ('scarab',    (0.8, 0.9, 1.2, 0.9, 0.9, 0.9), 14, 4, 0),
    13: ('ankhar',    (14.5, 1.6, 1.2, 1.1, 22.0, 8.0), 7, 8, 40),
    14: ('guildmaster', (13.2, 1.7, 1.1, 1.1, 18.0, 0.0), 12, 4, 30),
    15: ('vesper',    (13.8, 1.54, 1.1, 1.4, 22.0, 0.0), 11, 8, 35),
    16: ('snowwolf',  (1.1, 1.1, 1.0, 1.0, 1.1, 1.1), 16, 1, 0),
    17: ('icebat',    (0.8, 0.9, 0.8, 1.0, 0.8, 0.8), 17, 1, 0),
    18: ('frostwyrm', (13.1, 1.46, 1.3, 1.3, 24.0, 0.0), 9, 1, 35),
    19: ('harpy',     (1.0, 1.1, 0.8, 1.0, 1.0, 1.0), 16, 1, 0),
    20: ('cultist',   (1.2, 1.1, 1.0, 1.3, 1.2, 1.2), 9, 8, 25),
    21: ('malachor',  (12.0, 1.44, 1.3, 1.4, 26.0, 0.0), 12, 8, 40),
    22: ('nocthar1',  (14.0, 1.52, 1.3, 1.4, 30.0, 0.0), 12, 8, 40),
    23: ('nocthar2',  (12.4, 1.40, 1.3, 1.5, 34.0, 0.0), 13, 8, 45),
    24: ('nocthar3',  (14.4, 1.46, 1.4, 1.6, 40.0, 0.0), 14, 8, 50),
    25: ('greenknight', (30.0, 1.66, 1.6, 1.4, 52.0, 9.0), 11, 1, 45),
    26: ('kraken',    (22.5, 1.52, 1.5, 1.4, 44.0, 8.0), 10, 4, 40),
    27: ('ancientwyrm', (27.5, 1.62, 1.6, 1.5, 48.0, 8.0), 10, 2, 55),
    28: ('morrow',    (41.0, 1.62, 1.65, 1.65, 70.0, 12.0), 13, 8, 60),
}


# ordinary monsters: tougher than the generic curve so a group lasts 2-3 rounds and costs real HP (bosses are tuned separately above)
MOB_IDS = (0, 1, 2, 4, 5, 9, 11, 12, 16, 17, 19, 20)
for _i in MOB_IDS:
    _n, _f, _spd, _weak, _pct = ENEMY[_i]
    ENEMY[_i] = (_n, (_f[0] * 2.2, _f[1] * 1.7) + _f[2:], _spd, _weak, _pct)
_n, _f, _spd, _weak, _pct = ENEMY[3]
ENEMY[3] = (_n, (_f[0] * 1.6, _f[1] * 1.5) + _f[2:], _spd, _weak, _pct)

# ---- natural level of every map; pseudo rows for scripted fights; arena tiers --------------------------------------------------------
NL = {0: 3, 1: 4, 6: 5, 7: 6, 8: 7, 9: 9, 10: 10, 11: 10, 12: 10, 13: 11, 14: 13, 15: 15, 16: 12, 17: 14, 18: 16, 19: 16, 20: 17, 21: 19, 22: 21,
      23: 22, 24: 23, 25: 24, 26: 25, 27: 27, 28: 26, 29: 25, 30: 29, 31: 31, 32: 31, 33: 31, 34: 33, 35: 34, 36: 35, 37: 36, 38: 37, 39: 39, 40: 33,
      41: 41, 42: 41, 43: 42, 44: 43, 45: 44, 46: 45, 47: 46, 48: 46, 49: 47, 50: 48, 51: 49, 52: 49, 53: 50, 54: 50, 55: 52, 56: 54, 57: 58}
for k in range(58): NL.setdefault(k, 10)
PSEUDO = {22: 49, 23: 50, 24: 52, 25: 54, 26: 56, 27: 58, 28: 66}            # ids 22..28 ignore the map: they have fixed levels
ARENA = [14, 17, 20, 24, 28, 32, 36, 40, 44, 48]                              # ten arena tiers (pseudo rows 65..74)

def level_of_row(r):
    if r < 58: return NL[r]
    if r < 65: return PSEUDO[22 + r - 58]
    return ARENA[r - 65]
NROWS = 75

def base_rows():
    """EDROWS tuples in the order the battle code reads them: (level, hp, atk, def, mdef, spd, weak, xp, gp, pct)."""
    rows = []
    for i in range(29):
        nm, f, spd, weak, pct = ENEMY[i]
        hp = CURVE['hp'](L0) * f[0]; atk = CURVE['atk'](L0) * f[1]; df = CURVE['def'](L0) * f[2]; md = CURVE['mdef'](L0) * f[3]
        xp = CURVE['xp'](L0) * f[4]; gp = CURVE['gp'](L0) * f[5]
        rows.append((L0, min(65535, round(hp)), min(255, round(atk)), min(255, round(df)), min(255, round(md)), spd, weak, min(65535, round(xp)), min(65535, round(gp)), pct))
    return rows

def ms_table():
    """per-row multipliers, 8.8 fixed point, in the order hp, atk, def, mdef, xp, gp (uint16 each) + level (uint8) + pad."""
    out = []
    for r in range(NROWS):
        L = level_of_row(r)
        row = []
        for k in ('hp', 'atk', 'def', 'mdef', 'xp', 'gp'):
            ratio = CURVE[k](L) / CURVE[k](L0)
            row.append(min(65535, max(1, round(ratio * 256))))
        out.append((row, L))
    return out

if __name__ == '__main__':
    print('L   partyHP  PD1(mob)  mob_hp mob_atk mobdef  hit%  mob_xp  fights/lvl')
    for L in (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 66):
        print(f'{L:2d} {party_hp(L):8.0f} {party_damage(L, mob_def(L), mob_mdef(L)):9.0f} {mob_hp(L):7.0f} {mob_atk(L):7.0f} {mob_def(L):6.0f} {100*foe_hit(mob_atk(L), L)/(party_hp(L)/len(team(L))):5.1f} {mob_xp(L):7.0f}')
    for r in base_rows()[:29]: print(r)
