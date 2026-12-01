#!/usr/bin/env python3
"""Legend of Caelum - music compiler. Songs are written as bars of '<note>:<ticks>' tokens (16 ticks = 1 bar of 4/4),
turned into per-channel byte streams for src/music.c:
  note byte (index 0 = C2, 0x7F = rest) + duration | 0x80 inst | 0x81 cnt off16 (call pattern) | 0x82 ret | 0x84 off16 (loop) | 0xFF end
Channels: 0 = pulse lead, 1 = pulse harmony, 2 = wave bass, 3 = noise drums."""
import os, re

NOTE_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def midi(name):
    m = re.fullmatch(r'([A-G])([#b]?)(\d)', name)
    pc = NOTE_PC[m.group(1)] + (1 if m.group(2) == '#' else -1 if m.group(2) == 'b' else 0)
    return 12 * (int(m.group(3)) + 1) + pc

def idx(name): return midi(name) - 36

# ---------------------------------------------------------------- instruments (index = slot used by 0x80 / drum notes)
# kind: 0 pulse (r1 = duty<<6, env = NRx2), 1 wave (env = NR32 volume code, extra = wave index), 2 noise (env = NR42, extra = NR43)
DRUMS = {'k': 0, 's': 1, 'h': 2, 'o': 3, 'c': 4, 't': 5}
INSTS = [
    # --- noise drums (slots 0..7: note number == slot)
    ('kick',  2, 0, 0xB1, 0x75, 0), ('snare', 2, 0, 0x91, 0x43, 0), ('hat', 2, 0, 0x51, 0x11, 0),
    ('ohat',  2, 0, 0x62, 0x12, 0), ('crash', 2, 0, 0xA4, 0x31, 0), ('tom', 2, 0, 0x93, 0x64, 0),
    ('d6', 2, 0, 0, 0, 0), ('d7', 2, 0, 0, 0, 0),
    # --- melodic
    ('lead',  0, 0x80, 0xA7, 0, 0), ('arp',  0, 0x40, 0x72, 0, 3), ('bell', 0, 0x80, 0xA4, 0, 0),
    ('pad',   0, 0x00, 0x65, 0, 0), ('brass', 0, 0xC0, 0xB5, 0, 0), ('pluck', 0, 0x40, 0x92, 0, 0),
    ('bass',  1, 0, 0x20, 0, 0), ('bass2', 1, 0, 0x40, 1, 5), ('softarp', 0, 0x00, 0x52, 0, 4),
]
INST_ID = {n: i for i, (n, *_r) in enumerate(INSTS)}

def wave_tab():
    tri = [min(i, 31 - i) // 1 for i in range(32)]            # 0..15..0 triangle
    tri = [round(v * 15 / 15) for v in (list(range(16)) + list(range(15, -1, -1)))]
    pulse = [15] * 8 + [0] * 24                                # 25% pulse
    saw = [i // 2 for i in range(32)]
    waves = [tri, pulse, saw]
    out = []
    for w in waves:
        for i in range(0, 32, 2): out.append(w[i] << 4 | w[i + 1])
    return out

# ---------------------------------------------------------------- chords / accompaniment generators
def chord(name):
    m = re.fullmatch(r'([A-G][#b]?)(m|dim|7|sus)?', name)
    root = midi(m.group(1) + '0') - 12 + 12   # pitch class base (octave-agnostic)
    pc = root % 12
    q = m.group(2) or ''
    iv = {'': [0, 4, 7], 'm': [0, 3, 7], 'dim': [0, 3, 6], '7': [0, 4, 7], 'sus': [0, 5, 7]}[q]
    return pc, iv

def note_name(m):
    return ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'][m % 12] + str(m // 12 - 1)

def arp_bar(ch, style, octv=4):
    pc, iv = chord(ch)
    base = 12 * (octv + 1) + pc
    t = [base + i for i in iv]
    r, th, fi = t
    if style == 'up4':       seq = [r, th, fi, th] * 4; d = 1
    elif style == 'wide':    seq = [r, fi, th + 12, fi, r + 12, fi, th + 12, fi]; d = 2
    elif style == 'bounce':  seq = [r, fi, th + 12, fi] * 2; d = 2
    elif style == 'slow':    seq = [r, th, fi, th + 12]; d = 4
    elif style == 'sparkle': seq = [fi, th + 12, r + 12, th + 12] * 2; d = 2
    return ' '.join(f'{note_name(n)}:{d}' for n in seq)

def bass_bar(ch, style, octv=2):
    pc, iv = chord(ch)
    base = 12 * (octv + 1) + pc
    r, th, fi = base, base + iv[1], base + iv[2]
    if style == 'eighth':  seq = [(r, 2)] * 8
    elif style == 'oct':   seq = [(r, 2), (r + 12, 2)] * 4
    elif style == 'walk':  seq = [(r, 4), (fi, 4), (r, 4), (th, 4)]
    elif style == 'half':  seq = [(r, 8), (fi, 8)]
    elif style == 'long':  seq = [(r, 16)]
    elif style == 'drive': seq = [(r, 2), (r, 2), (r + 12, 2), (r, 2)] * 2
    return ' '.join(f'{note_name(n)}:{d}' for n, d in seq)

DRUM_STYLES = {
    'none':   '................',
    'heart':  'k.......k.......',
    'slow':   'k.......s.......',
    'rock':   'k.h.s.h.k.h.s.h.',
    'drive':  'k.hks.h.k.hks.hs',
    'march':  'k.s.k.s.k.s.ksks',
    'boss':   'kkh.skhkkkh.skh.',
    'light':  'k...h...s...h...',
    'doom':   'k..k....s..k....',
    'toll':   'c.......k.......',
}

def drum_bar(style):
    pat = DRUM_STYLES[style].ljust(16, '.')[:16]
    hits = [i for i, c in enumerate(pat) if c != '.']
    toks = []
    if not hits: return 'R:16'
    if hits[0] > 0: toks.append(f'R:{hits[0]}')
    for j, i in enumerate(hits):
        nxt = hits[j + 1] if j + 1 < len(hits) else 16
        toks.append(f'{pat[i]}:{nxt - i}')
    return ' '.join(toks)

# ---------------------------------------------------------------- stream encoder
def encode_bar(text, inst, drums=False):
    out = [0x80, INST_ID[inst]] if inst else []
    total = 0
    for tok in text.split():
        n, d = tok.split(':'); d = int(d); total += d
        if n == 'R': out += [0x7F, d]
        elif drums: out += [DRUMS[n], d]
        else: out += [idx(n), d]
    assert total == 16, f'bar is {total} ticks: {text}'
    return bytes(out)

def encode_track(bars, inst, loop_bar=None, drums=False, loop=True):
    """bars: list of bar strings (or (inst, text)). Identical bars share one pattern body."""
    enc = []
    for b in bars:
        ins, txt = (b if isinstance(b, tuple) else (inst, b))
        enc.append(encode_bar(txt, ins, drums))
    groups = []                                    # (bar bytes, count, first bar index)
    for i, b in enumerate(enc):
        if groups and groups[-1][0] == b and (loop_bar is None or i != loop_bar):
            groups[-1][1] += 1
        else: groups.append([b, 1, i])
    main_len = 4 * len(groups) + (3 if loop else 1)
    bodies, offs, pos = [], {}, main_len
    for b, _, _ in groups:
        if b not in offs:
            offs[b] = pos; bodies.append(b + b'\x82'); pos += len(b) + 1
    stream = bytearray(); loop_off = 0
    for b, cnt, i in groups:
        if i == (loop_bar or 0): loop_off = len(stream)
        stream += bytes([0x81, cnt, offs[b] & 255, offs[b] >> 8])
    stream += bytes([0x84, loop_off & 255, loop_off >> 8]) if loop else b'\xff'
    for bd in bodies: stream += bd
    return bytes(stream)

class Song:
    def __init__(s, name, tickf, chords, lead, lead_inst, arp, arp_inst, bass, bass_inst, drums, loop=True, loop_bar=None):
        n = len(lead)
        assert len(chords) == n, (name, len(chords), n)
        s.name, s.tickf, s.loop = name, tickf, loop
        ch2 = [arp_bar(c, arp) for c in chords] if isinstance(arp, str) else arp
        ch3 = [bass_bar(c, bass) for c in chords] if isinstance(bass, str) else bass
        if isinstance(drums, str): drums = [drum_bar(drums)] * n
        elif drums and not drums[0].count(':'): drums = [drum_bar(d) for d in drums]
        s.streams = [encode_track(lead, lead_inst, loop_bar, False, loop),
                     encode_track(ch2, arp_inst, loop_bar, False, loop),
                     encode_track(ch3, bass_inst, loop_bar, False, loop),
                     encode_track(drums, None, loop_bar, True, loop)]

def split(s): return [b.strip() for b in s.strip().split('|')]

# ================================================================= the songs
def songs():
    S = []
    # 0 TITLE - A minor, slow and ominous
    ch = split('Am|Am|F|F|C|G|Am|E | Dm|Am|F|C|Dm|Am|E|Am')
    S.append(Song('TITLE', 8, ch, split('''A4:6 C5:2 E5:8|C5:4 B4:4 A4:8|F4:6 A4:2 C5:8|A4:4 G4:4 F4:8|G4:6 C5:2 E5:8|D5:4 B4:4 G4:8|A4:4 C5:4 E5:4 A5:4|B4:8 G#4:8
        |D5:6 F5:2 A5:8|G5:4 E5:4 C5:8|A5:6 G5:2 F5:4 E5:4|E5:8 C5:8|D5:4 F5:4 A5:4 D6:4|C6:6 A5:2 E5:8|B5:4 G#5:4 E5:4 G#5:4|A4:12 R:4'''), 'lead',
        'slow', 'softarp', 'long', 'bass', 'heart'))
    # 1 INTRO - D minor, long notes
    ch = split('Dm|Bb|Gm|A|Dm|Bb|A|Dm')
    S.append(Song('INTRO', 10, ch, split('D5:8 F5:8|D5:12 C5:4|Bb4:8 D5:8|C#5:8 E5:8|F5:8 A5:8|G5:12 F5:4|E5:8 C#5:8|D5:16'), 'bell',
        'slow', 'softarp', 'long', 'bass', ['none'] * 8))
    # 2 TOWN - C major, bright
    ch = split('C|Am|F|G|C|Am|Dm|G7|C|G|Am|Em|F|C|Dm|G')
    S.append(Song('TOWN', 6, ch, split('''E5:2 G5:2 E5:2 C5:2 E5:4 G5:4|A4:2 C5:2 E5:2 C5:2 A5:4 E5:4|F5:2 A5:2 F5:2 C5:2 A4:4 C5:4|B4:2 D5:2 G5:2 D5:2 B4:4 G4:4
        |G5:4 E5:2 C5:2 E5:4 G5:4|A5:4 E5:2 C5:2 A4:4 C5:4|D5:2 F5:2 A5:2 F5:2 D5:4 F5:4|G5:2 F5:2 D5:2 B4:2 G4:8
        |E5:2 E5:2 G5:4 E5:4 C5:4|D5:2 D5:2 G5:4 D5:4 B4:4|C5:2 C5:2 E5:4 C5:4 A4:4|B4:2 B4:2 E5:4 B4:4 G4:4
        |A4:2 C5:2 F5:4 A5:4 F5:4|G5:2 E5:2 C5:4 E5:4 G5:4|F5:4 D5:4 A4:4 D5:4|G5:4 B5:4 D6:4 B5:4'''), 'lead',
        'bounce', 'pluck', 'oct', 'bass2', 'light'))
    # 3 WORLD - E minor, heroic travelling theme
    ch = split('Em|C|G|D|Em|C|Am|B|Em|C|G|D|Am|Em|C|B')
    S.append(Song('WORLD', 6, ch, split('''E5:4 G5:4 B5:4 G5:4|E5:4 G5:4 C6:4 G5:4|D5:4 G5:4 B5:6 D6:2|A5:4 F#5:4 D5:8
        |E5:4 G5:4 B5:4 E6:4|D6:4 C6:4 G5:8|A5:4 C6:4 E6:4 C6:4|D#6:4 B5:4 F#5:8
        |G5:6 E5:2 B5:8|G5:6 C6:2 E6:8|D6:6 B5:2 G5:8|F#5:4 A5:4 D6:8
        |C6:6 A5:2 E5:8|G5:4 B5:4 E6:8|E6:4 D6:4 C6:4 G5:4|D#5:4 F#5:4 B5:8'''), 'brass',
        'bounce', 'pluck', 'drive', 'bass2', 'rock'))
    # 4 RANCH - G major, folksy
    ch = split('G|C|G|D|G|Em|C|D|G|C|Am|D|G|Em|C|D')
    S.append(Song('RANCH', 7, ch, split('''B4:4 D5:4 G5:8|E5:4 G5:4 C6:8|B5:4 A5:4 G5:8|F#5:4 A5:4 D5:8
        |G5:2 A5:2 B5:4 D6:8|B5:4 G5:4 E5:8|E5:4 G5:4 E5:4 C5:4|D5:4 F#5:4 A5:8
        |G5:4 B5:4 D6:8|C6:4 G5:4 E5:8|A5:4 C6:4 E6:4 C6:4|A5:4 F#5:4 D5:8
        |B5:4 G5:4 D5:8|E5:4 G5:4 B5:8|C6:4 B5:4 A5:4 G5:4|F#5:8 A5:4 D5:4'''), 'bell',
        'bounce', 'pluck', 'walk', 'bass2', 'none'))
    # 5 FOREST - Thornwood, A minor, eerie
    ch = split('Am|F|Dm|E|Am|F|E|E')
    S.append(Song('FOREST', 8, ch, split('E5:8 A5:4 G5:4|F5:8 C5:8|D5:4 F5:4 A5:8|G#5:8 B5:4 E5:4|C6:4 B5:4 A5:8|A5:4 F5:4 C5:8|B4:4 E5:4 G#5:4 B5:4|G#5:12 R:4'), 'bell',
        'slow', 'softarp', 'half', 'bass', 'heart'))
    # 6 DUNGEON - C minor, slow and cold
    ch = split('Cm|Cm|Ab|Ab|Fm|Cm|G|G')
    S.append(Song('DUNGEON', 9, ch, split('G4:12 R:4|Eb4:8 G4:8|Eb5:12 R:4|C5:8 Ab4:8|F4:8 Ab4:8|G4:6 C5:2 Eb5:8|D5:8 B4:8|B4:12 R:4'), 'bell',
        'wide', 'softarp', 'long', 'bass', 'heart'))
    # 7 TOWER - D dorian, Elexa's theme, glittering
    ch = split('Dm|C|Bb|C|Dm|Gm|A|Dm')
    S.append(Song('TOWER', 7, ch, split('''A5:2 D6:2 F6:2 D6:2 A5:8|G5:2 C6:2 E6:2 C6:2 G5:8|F5:2 Bb5:2 D6:2 Bb5:2 F5:8|G5:2 C6:2 E6:2 G6:2 E6:8
        |F6:4 E6:4 D6:8|D6:4 Bb5:4 G5:8|E6:4 C#6:4 A5:8|D6:8 A5:8'''), 'bell',
        'sparkle', 'softarp', 'half', 'bass', 'none'))
    # 8 BATTLE - E minor, driving
    ch = split('Em|Em|C|D|Em|Em|C|B')
    S.append(Song('BATTLE', 5, ch, split('''E5:2 E5:2 G5:2 E5:2 B5:4 A5:2 G5:2|E5:2 E5:2 G5:2 E5:2 D6:4 B5:4|C5:2 C5:2 E5:2 C5:2 G5:4 E5:2 C5:2|D5:2 D5:2 F#5:2 D5:2 A5:4 F#5:4
        |B5:2 B5:2 E6:2 B5:2 G5:4 B5:4|E6:4 D6:2 B5:2 G5:4 E5:4|C6:2 B5:2 A5:2 G5:2 E5:4 G5:4|F#5:4 D#5:4 B4:4 F#5:4'''), 'brass',
        'up4', 'arp', 'drive', 'bass2', 'drive'))
    # 9 BOSS - A minor, relentless
    ch = split('Am|Am|F|E|Am|Am|Dm|E')
    S.append(Song('BOSS', 5, ch, split('''A5:1 C6:1 A5:1 E5:1 A5:1 C6:1 A5:1 E5:1 A5:2 B5:2 C6:4|A5:1 C6:1 A5:1 E5:1 A5:1 C6:1 A5:1 E5:1 G5:4 E5:4
        |F5:1 A5:1 F5:1 C5:1 F5:1 A5:1 F5:1 C5:1 A5:2 G5:2 F5:4|E5:1 G#5:1 E5:1 B4:1 E5:1 G#5:1 E5:1 B4:1 G#5:4 B5:4
        |C6:4 B5:2 A5:2 E6:8|E6:2 D6:2 C6:2 B5:2 A5:8|D6:4 C6:2 D6:2 F6:8|E6:2 D#6:2 E6:2 G#5:2 B5:8'''), 'brass',
        'up4', 'arp', 'drive', 'bass2', 'boss'))
    # 10 FANFARE - C major, plays once
    ch = split('C|F|G|C')
    S.append(Song('FANFARE', 5, ch, split('C5:2 E5:2 G5:2 C6:6 R:4|A5:2 G5:2 E5:2 G5:4 C6:6|C6:2 B5:2 C6:2 E6:2 G6:8|C6:12 R:4'), 'brass',
        'bounce', 'pluck', 'half', 'bass2', ['none'] * 4, loop=False))
    # 11 GAME OVER - A minor, falls away
    ch = split('Am|F|E|Am')
    S.append(Song('GAMEOVER', 9, ch, split('E5:8 D5:4 C5:4|C5:8 A4:8|B4:8 G#4:8|A4:16'), 'bell',
        'slow', 'softarp', 'long', 'bass', ['none'] * 4, loop=False))
    # 12 MINES - D minor, echoing hammer-and-bell theme for the Sunken Bell Mines
    ch = split('Dm|Dm|Bb|A|Dm|Gm|A|Dm')
    S.append(Song('MINES', 7, ch, split('''D5:4 F5:4 A5:4 F5:4|D5:4 A5:4 G5:8|Bb4:4 D5:4 F5:4 D5:4|A4:4 C#5:4 E5:8
        |D5:2 F5:2 A5:4 D6:4 A5:4|G5:4 Bb5:4 D6:4 Bb5:4|E5:4 A5:4 C#6:4 A5:4|D6:8 A5:4 F5:4'''), 'bell',
        'wide', 'pluck', 'drive', 'bass2', 'march'))
    # 13 ABBEY - F major, slow hymn for Saint Ivo's Abbey
    ch = split('F|C|Dm|Bb|F|C|Bb|F')
    S.append(Song('ABBEY', 9, ch, split('A4:8 C5:8|G4:8 E5:8|D5:8 F5:8|D5:8 Bb4:8|A4:4 C5:4 F5:8|E5:8 G5:8|F5:8 D5:8|F5:16'), 'bell',
        'slow', 'softarp', 'long', 'bass', ['none'] * 8))
    # 14 COAST - A mixolydian, breezy seaside travelling theme
    ch = split('A|G|D|A|A|G|D|E')
    S.append(Song('COAST', 6, ch, split('''E5:4 A5:4 C#6:4 A5:4|D5:4 G5:4 B5:4 G5:4|A5:4 D6:4 F#6:4 D6:4|C#6:4 B5:4 A5:8
        |E5:4 A5:4 C#6:4 E6:4|D6:4 B5:4 G5:8|F#5:4 A5:4 D6:4 A5:4|B5:8 G#5:8'''), 'brass',
        'bounce', 'pluck', 'oct', 'bass2', 'light'))
    # 15 HALLOWAY - G major sea shanty feel for Port Halloway
    ch = split('G|C|G|D|G|C|D|G')
    S.append(Song('HALLOWAY', 6, ch, split('''D5:4 G5:2 A5:2 B5:4 G5:4|E5:4 G5:2 C6:2 B5:4 G5:4|D5:4 G5:2 A5:2 B5:4 D6:4|A5:4 F#5:4 D5:8
        |B5:4 D6:4 G6:4 D6:4|C6:4 E6:4 G6:4 E6:4|D6:4 F#5:4 A5:4 C6:4|B5:8 G5:8'''), 'bell',
        'bounce', 'pluck', 'walk', 'bass2', 'light'))
    # 16 FEN - E phrygian, dripping and slow for the Mirelight Fen Temple
    ch = split('Em|F|Em|Dm|Em|F|Dm|Em')
    S.append(Song('FEN', 8, ch, split('E5:4 R:4 B5:4 G5:4|F5:8 A5:4 C6:4|G5:4 E5:4 B4:8|D5:4 F5:4 A5:8|E5:4 G5:4 B5:4 E6:4|F5:4 A5:4 C6:8|D6:4 A5:4 F5:8|B5:8 E5:8'), 'bell',
        'wide', 'softarp', 'half', 'bass', 'heart'))
    # 17 SEA - D major, rolling sailing theme for the Gull's Wager
    ch = split('D|A|Bm|G|D|A|G|A')
    S.append(Song('SEA', 7, ch, split('''F#5:4 A5:4 D6:4 A5:4|E5:4 A5:4 C#6:4 A5:4|D5:4 F#5:4 B5:8|B5:4 D6:4 G6:8
        |F#5:4 A5:4 D6:4 F#6:4|E6:4 C#6:4 A5:8|D6:4 B5:4 G5:4 B5:4|A5:12 R:4'''), 'brass',
        'bounce', 'pluck', 'walk', 'bass2', 'light'))
    # 18 TOMB - A phrygian dominant, slow and dry for the Tomb of the Sand King
    ch = split('Am|Bb|Am|G|Am|Bb|G|Am')
    S.append(Song('TOMB', 8, ch, split('A5:4 R:4 C#6:4 E6:4|F6:8 D6:4 Bb5:4|C#6:4 A5:4 E5:8|D5:4 G5:4 B5:8|A5:4 C#6:4 E6:4 A6:4|F6:4 D6:4 Bb5:8|G5:4 B5:4 D6:4 G5:4|E5:8 A5:8'), 'bell',
        'wide', 'softarp', 'half', 'bass', 'heart'))
    # 19 DUNES - D phrygian dominant caravan tune for the Sunsea Isles and the Oasis of Kesh
    ch = split('Dm|Eb|Dm|C|Dm|Eb|C|Dm')
    S.append(Song('DUNES', 6, ch, split('D5:4 F#5:2 G5:2 A5:4 Bb5:4|A5:4 G5:4 F#5:8|D5:4 F#5:2 G5:2 A5:4 C6:4|Bb5:4 A5:4 G5:8|F#5:4 A5:4 D6:4 A5:4|G5:4 Bb5:4 Eb6:4 Bb5:4|E5:4 G5:4 C6:4 G5:4|D6:8 A5:8'), 'brass',
        'bounce', 'pluck', 'walk', 'bass2', 'light'))
    # 20 FROST - A minor, wide and glassy for the Frostlands and its towns
    ch = split('Am|F|C|G|Am|F|G|Am')
    S.append(Song('FROST', 8, ch, split('E5:4 A5:4 C6:4 A5:4|F5:4 A5:4 C6:8|E5:4 G5:4 C6:4 E6:4|D6:4 B5:4 G5:8|E5:4 A5:4 C6:4 E6:4|F6:4 C6:4 A5:8|G5:4 B5:4 D6:4 B5:4|A5:12 R:4'), 'bell',
        'wide', 'softarp', 'half', 'bass', 'light'))
    # 21 SPIRE - D minor, slow and ominous for the Frostspire Citadel
    ch = split('Dm|Bb|Gm|A|Dm|Bb|A|Dm')
    S.append(Song('SPIRE', 8, ch, split('D5:4 R:4 F5:4 A5:4|Bb5:8 D6:4 F6:4|G5:4 Bb5:4 D6:8|C#6:4 E6:4 A5:8|D6:4 A5:4 F5:4 D5:4|Bb5:4 D6:4 F6:8|E6:4 C#6:4 A5:4 E5:4|D5:12 R:4'), 'bell',
        'wide', 'softarp', 'half', 'bass', 'heart'))
    # 22 SKY - C lydian, high and airy for Skyreach and the Aerie monastery
    ch = split('C|D|Am|G|C|D|G|C')
    S.append(Song('SKY', 6, ch, split('E6:4 G6:4 B6:4 G6:4|F#6:4 A6:4 D6:8|C6:4 E6:4 A6:4 E6:4|D6:4 G6:4 B6:8|E6:4 G6:4 C7:4 G6:4|F#6:4 A6:4 D7:4 A6:4|B6:4 G6:4 D6:4 G6:4|C6:12 R:4'), 'bell',
        'bounce', 'softarp', 'half', 'bass2', 'light'))
    # 23 SANCTUM - E minor, wind and pulse for the Sanctum of Winds
    ch = split('Em|C|G|D|Em|C|D|Em')
    S.append(Song('SANCTUM', 7, ch, split('E5:4 G5:4 B5:4 E6:4|C6:4 G5:4 E5:8|D6:4 B5:4 G5:8|F#5:4 A5:4 D6:8|E6:4 B5:4 G5:4 B5:4|C6:4 E6:4 G6:8|F#6:4 D6:4 A5:4 F#5:4|E5:12 R:4'), 'brass',
        'wide', 'pluck', 'walk', 'bass2', 'heart'))
    # 24 CITADEL - C# minor, heavy and slow for the Eclipse Citadel
    ch = split('C#m|A|F#m|G#|C#m|A|G#|C#m')
    S.append(Song('CITADEL', 9, ch, split('C#5:4 R:4 E5:4 G#5:4|A5:8 C#6:4 E6:4|F#5:4 A5:4 C#6:8|G#5:4 B#5:4 D#6:8|C#6:4 G#5:4 E5:4 C#5:4|A5:4 C#6:4 E6:8|D#6:4 B#5:4 G#5:4 D#5:4|C#5:12 R:4'), 'brass',
        'wide', 'softarp', 'half', 'bass', 'heart'))
    # 25 GKNIGHT - G minor funeral march: the Green Knight, warden of the Lady's lake (Excalibur)
    ch = split('Gm|Eb|Cm|D|Gm|Eb|D|Gm')
    S.append(Song('GKNIGHT', 7, ch, split('G4:6 Bb4:2 D5:8|Eb5:6 D5:2 Bb4:8|C5:4 Eb5:4 G5:8|F#5:4 A5:4 D5:8|D5:4 G5:4 Bb5:4 D6:4|C6:4 Bb5:4 G5:8|A5:4 F#5:4 D5:4 F#5:4|G5:12 R:4'), 'brass',
        'slow', 'pluck', 'walk', 'bass2', ['toll', 'march', 'march', 'march', 'toll', 'march', 'march', 'boss']))
    # 26 KRAKEN - E minor, the drowned deep: a slow heartbeat and a tritone that will not resolve
    ch = split('Em|F|Em|Bdim|C|F|Bdim|Em')
    S.append(Song('KRAKEN', 7, ch, split('E4:6 F4:2 E4:8|F4:6 G4:2 A4:8|E4:4 G4:4 B4:4 A#4:4|B4:8 F4:8|C5:6 B4:2 G4:8|A4:4 F4:4 C5:8|F4:4 B4:4 D5:4 B4:4|E4:14 R:2'), 'brass',
        'wide', 'softarp', 'long', 'bass', ['toll', 'doom', 'doom', 'doom', 'doom', 'doom', 'doom', 'boss']))
    # 27 WYRM - F minor, the ancient wyrm of Wyrmcrest: huge, slow, unstoppable
    ch = split('Fm|Db|Bbm|C|Fm|Db|C|Fm')
    S.append(Song('WYRM', 6, ch, split('F4:4 F4:2 Ab4:2 C5:8|Db5:6 C5:2 Ab4:8|Bb4:4 Db5:4 F5:8|E5:4 G5:4 C5:8|C5:4 F5:4 Ab5:4 C6:4|Bb5:4 Ab5:4 F5:8|G5:4 E5:4 C5:4 G4:4|F4:12 R:4'), 'brass',
        'up4', 'arp', 'drive', 'bass2', ['toll', 'march', 'march', 'march', 'boss', 'boss', 'boss', 'boss']))
    # 28 MOON - B minor, the Black Moon: relentless, with a diminished chord for the sky going dark
    ch = split('Bm|G|Bm|C|Bm|G|Fdim|F#')
    S.append(Song('MOON', 5, ch, split('''B4:1 D5:1 B4:1 F#4:1 B4:1 D5:1 B4:1 F#4:1 B5:4 A5:4|G4:1 B4:1 G4:1 D4:1 G4:1 B4:1 G4:1 D4:1 G5:4 F#5:4
        |D6:4 C#6:4 B5:8|C6:4 B5:2 C6:2 E6:8|B4:1 D5:1 B4:1 F#4:1 B4:1 D5:1 B4:1 F#4:1 D6:2 C#6:2 B5:4|G5:4 B5:4 D6:4 B5:4
        |F5:2 Ab5:2 B5:2 Ab5:2 F5:8|F#5:4 A#5:4 C#6:8'''), 'brass',
        'up4', 'arp', 'drive', 'bass2', ['toll', 'boss', 'boss', 'boss', 'boss', 'boss', 'doom', 'boss']))
    return S

# ---------------------------------------------------------------- sound effects
# steps: (channel, duty/r1, envelope, start, slide, frames); channel 1 = pulse (start = Hz), 3 = noise (start = NR43)
def hz(f): return max(0, min(2047, round(2048 - 131072 / f)))
SFX = [
    ('CURSOR',  [(1, 0x80, 0x71, hz(1568), 0, 3)]),
    ('SELECT',  [(1, 0x80, 0x82, hz(1175), 0, 3), (1, 0x80, 0x82, hz(1760), 0, 5)]),
    ('BACK',    [(1, 0x80, 0x72, hz(880), 0, 3), (1, 0x80, 0x72, hz(660), 0, 4)]),
    ('HIT',     [(3, 0, 0xD1, 0x45, 0, 4), (3, 0, 0x81, 0x55, 0, 5)]),
    ('BIGHIT',  [(3, 0, 0xF1, 0x35, 0, 5), (3, 0, 0xB2, 0x45, 0, 6), (3, 0, 0x72, 0x65, 0, 8)]),
    ('MAGIC',   [(1, 0x80, 0xA2, hz(500), 22, 16), (1, 0x40, 0x82, hz(1400), -10, 8)]),
    ('HEAL',    [(1, 0x80, 0x93, hz(f), 0, 4) for f in (1047, 1319, 1568, 2093)]),
    ('LEVELUP', [(1, 0x80, 0xA3, hz(f), 0, 4) for f in (523, 659, 784, 1047, 1319, 1568, 2093)]),
    ('DOOR',    [(3, 0, 0xB3, 0x77, 0, 6), (3, 0, 0x93, 0x66, 0, 8)]),
    ('CHEST',   [(1, 0x80, 0xA2, hz(f), 0, 4) for f in (784, 1047, 1319, 1568)]),
    ('BREAK',   [(3, 0, 0xF2, 0x33, 0, 6), (3, 0, 0xC3, 0x55, 0, 5), (3, 0, 0x93, 0x66, 0, 8)]),
    ('STAIRS',  [(1, 0x80, 0x82, hz(f), 0, 4) for f in (784, 659, 523, 392)]),
    ('DEFEAT',  [(3, 0, 0xB2, 0x31, 0, 3), (3, 0, 0xA2, 0x41, 0, 3), (3, 0, 0x82, 0x51, 0, 3), (3, 0, 0x62, 0x61, 0, 4)]),
    ('HURT',    [(3, 0, 0xB1, 0x45, 0, 3), (1, 0x40, 0xA2, hz(300), -12, 8)]),
    ('ESCAPE',  [(1, 0x80, 0x92, hz(1200), -30, 14)]),
]

def sfx_bytes(steps):
    out = bytearray()
    for ch, r1, env, start, slide, frames in steps:
        out += bytes([ch, r1, env, start & 255, start >> 8, slide & 255, frames])
    return bytes(out + b'\xff')

def emit(gen_dir):
    import math
    S = songs()
    h = ['#pragma once', '#include <stdint.h>', 'typedef struct { uint8_t kind, r1, env, extra, gate; } Inst;',
         'typedef struct { uint8_t tickf; const uint8_t *stream[4]; } Song;',
         'extern const uint16_t freq_tab[96];', 'extern const uint8_t * const sfx_tab[];', 'extern const uint8_t wave_tab[48];', 'extern const Inst insts[];', 'extern const Song songs[];']
    for i, s in enumerate(S): h.append(f'#define SONG_{s.name} {i}')
    for i, (nm, _) in enumerate(SFX): h.append(f'#define SFX_{nm} {i}')
    c = ['#include "music_data.h"']
    fr = []
    for k in range(96):
        hz = 440.0 * 2 ** ((36 + k - 69) / 12)
        fr.append(max(0, min(2047, round(2048 - 131072 / hz))))
    c.append('const uint16_t freq_tab[96] = {' + ','.join(map(str, fr)) + '};')
    c.append('const uint8_t wave_tab[48] = {' + ','.join(map(str, wave_tab())) + '};')
    c.append('const Inst insts[] = {' + ','.join('{%d,%d,%d,%d,%d}' % (k, r1, env, ex, g) for (_, k, r1, env, ex, g) in INSTS) + '};')
    tot = 0
    for i, s in enumerate(S):
        for k, st in enumerate(s.streams):
            c.append(f'static const uint8_t s{i}_{k}[{len(st)}] = {{' + ','.join(map(str, st)) + '};'); tot += len(st)
    for i, (nm, st) in enumerate(SFX): c.append(f'static const uint8_t sfx{i}[] = {{' + ','.join(map(str, sfx_bytes(st))) + '};')
    c.append('const uint8_t * const sfx_tab[] = {' + ','.join(f'sfx{i}' for i in range(len(SFX))) + '};')
    c.append('const Song songs[] = {' + ','.join('{%d,{%s}}' % (s.tickf, ','.join(f's{i}_{k}' for k in range(4))) for i, s in enumerate(S)) + '};')
    open(os.path.join(gen_dir, 'music_data.h'), 'w').write('\n'.join(h) + '\n')
    open(os.path.join(gen_dir, 'music_data.c'), 'w').write('\n'.join(c) + '\n')
    print(f'music: {len(S)} songs, {tot} bytes of streams')

if __name__ == '__main__':
    emit(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'gen'))
