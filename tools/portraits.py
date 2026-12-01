"""24x24 hero portraits (3x3 tiles, 4 colours each). Index 0 = backdrop, 1 = skin, 2 = hair/hat, 3 = dark (outline, clothes)."""
import numpy as np

def canvas(): return np.zeros((24, 24), np.uint8)

def ell(c, cx, cy, rx, ry, v):
    for y in range(24):
        for x in range(24):
            if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1: c[y, x] = v

def rect(c, x0, y0, x1, y1, v): c[y0:y1 + 1, x0:x1 + 1] = v

def head(c, hair_top=True):
    ell(c, 12, 11, 6.6, 7.4, 3)          # outline
    ell(c, 12, 11, 5.6, 6.5, 1)          # face
    rect(c, 10, 17, 13, 19, 1)           # neck
    ell(c, 12, 27, 11.5, 8.5, 3)         # shoulders in dark clothing
    ell(c, 12, 27, 10.5, 7.5, 3)
    rect(c, 10, 18, 13, 19, 1)

def face(c, eye=3, mouth=3, blush=False):
    for x in (9, 14):
        c[11, x] = eye; c[12, x] = eye
    c[15, 11] = mouth; c[15, 12] = mouth

def caelum():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 7.2, 5.2, 2); rect(c, 5, 8, 7, 12, 2); rect(c, 17, 8, 18, 12, 2)   # swept blond hair
    rect(c, 8, 8, 16, 9, 1); c[7, 8:11] = 2; c[8, 8:10] = 2; c[8, 14:16] = 2           # fringe
    face(c); c[20, 9:15] = 2; c[21, 9:15] = 2                                          # gold collar
    pal = [(48, 72, 128), (255, 214, 170), (248, 200, 64), (24, 32, 88)]
    return c, pal

def wren():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 8.2, 7.4, 3)                                                         # hood
    ell(c, 12, 12, 5.4, 6.0, 1); rect(c, 7, 6, 17, 8, 3); rect(c, 8, 8, 16, 9, 2)      # face opening, hood edge, fringe
    rect(c, 6, 9, 7, 17, 3); rect(c, 17, 9, 18, 17, 3)
    c[9, 8] = 2; c[9, 15] = 2; c[10, 7] = 2; c[10, 16] = 2
    face(c); c[20, 8:16] = 2                                                           # clasp / scarf
    pal = [(64, 104, 56), (240, 196, 150), (150, 90, 40), (20, 52, 32)]
    return c, pal

def elexa():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 10, 7.4, 8.4, 3)                                                        # long dark hair behind
    ell(c, 12, 11, 5.6, 6.5, 1); rect(c, 7, 7, 17, 8, 3); c[8, 9:12] = 1; c[8, 12:16] = 3
    # pointed teal hat with brim
    rect(c, 4, 6, 19, 7, 2); rect(c, 7, 4, 16, 5, 2); rect(c, 9, 2, 14, 3, 2); rect(c, 10, 0, 13, 1, 2); c[6, 4] = 3; c[7, 19] = 3
    rect(c, 5, 8, 6, 17, 3); rect(c, 17, 8, 18, 17, 3)
    face(c); c[20, 9:15] = 2
    pal = [(72, 40, 110), (255, 220, 190), (56, 190, 190), (24, 20, 48)]
    return c, pal

def aurelie():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 9, 8.2, 8.2, 2)                                                         # white hood
    rect(c, 5, 10, 7, 21, 2); rect(c, 17, 10, 19, 21, 2)
    ell(c, 12, 12, 5.2, 6.0, 1); rect(c, 7, 6, 17, 8, 2); rect(c, 8, 8, 16, 8, 3)       # face opening
    for (y, x) in [(9, 8), (9, 9), (9, 14), (9, 15), (10, 7), (10, 16)]: c[y, x] = 3   # auburn hair at the sides
    rect(c, 11, 3, 12, 6, 3); rect(c, 10, 4, 13, 5, 3)                                  # holy sigil on the hood
    face(c); rect(c, 8, 20, 15, 21, 2); c[20, 11:13] = 3; c[21, 11:13] = 3
    pal = [(140, 56, 72), (255, 212, 180), (244, 244, 250), (112, 60, 36)]
    return c, pal

def corvin():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 8.0, 7.2, 3)                                                         # dark hood
    ell(c, 12, 12, 5.4, 6.0, 1); rect(c, 7, 6, 17, 8, 3); rect(c, 8, 8, 16, 9, 2)      # face opening, fringe
    rect(c, 6, 9, 7, 17, 3); rect(c, 17, 9, 18, 17, 3)
    rect(c, 6, 13, 17, 15, 3)                                                           # mask over the lower face
    for x in (9, 14): c[11, x] = 3; c[12, x] = 3
    c[11, 8] = 2; c[11, 15] = 2                                                         # sly brows
    rect(c, 8, 20, 15, 20, 2)                                                           # lockpick glint on the collar
    pal = [(70, 40, 56), (238, 188, 150), (210, 180, 70), (24, 20, 30)]
    return c, pal

def ysolde():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 7.6, 5.8, 2); rect(c, 5, 8, 7, 14, 2); rect(c, 17, 8, 18, 14, 2)     # flame-red hair
    rect(c, 8, 8, 16, 9, 1); c[7, 9:13] = 2
    face(c); rect(c, 7, 19, 16, 21, 3); c[19, 7:17] = 2                                 # dragonscale gorget
    pal = [(120, 40, 32), (248, 196, 160), (222, 84, 44), (60, 60, 76)]
    return c, pal

def bramble():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 8.0, 6.4, 2); rect(c, 5, 8, 7, 16, 2); rect(c, 17, 8, 18, 16, 2)     # leafy mane
    rect(c, 8, 8, 16, 9, 1); face(c)
    rect(c, 8, 14, 15, 17, 3); c[13, 9:15] = 3                                          # beard
    c[5, 6] = 3; c[4, 17] = 3; c[6, 18] = 3                                             # leaves in the hair
    pal = [(48, 76, 40), (226, 178, 132), (96, 152, 64), (90, 62, 36)]
    return c, pal

def vesper():
    c = canvas(); rect(c, 0, 0, 23, 23, 0); head(c)
    ell(c, 12, 8, 8.0, 7.0, 3)                                                         # violet hood
    ell(c, 12, 12, 5.4, 6.0, 1); rect(c, 7, 6, 17, 8, 3); rect(c, 8, 8, 16, 10, 2)     # face opening, black fringe
    rect(c, 6, 9, 7, 17, 3); rect(c, 17, 9, 18, 17, 3)
    face(c); c[11, 9] = 3; c[11, 14] = 3                                                # kohl-dark eyes
    rect(c, 9, 20, 14, 20, 3)
    pal = [(40, 24, 56), (236, 220, 214), (24, 16, 28), (136, 80, 184)]
    return c, pal

HEROES = {0: caelum, 1: wren, 2: elexa, 3: aurelie, 4: corvin, 5: ysolde, 6: bramble, 7: vesper}   # keyed by class id

def portrait_data(tile2bpp):
    tiles = bytearray(); pals = []
    for cls in range(8):
        c, pal = HEROES[cls]()
        for ty in range(3):
            for tx in range(3):
                tiles += tile2bpp(c[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8])
        pals.append(pal)
    return bytes(tiles), pals

if __name__ == '__main__':
    from PIL import Image
    im = Image.new('RGB', (24 * 4 * 4, 24 * 4))
    for k in range(4):
        c, pal = HEROES[k]()
        a = np.array([pal[v] for v in c.reshape(-1)], np.uint8).reshape(24, 24, 3)
        im.paste(Image.fromarray(a).resize((96, 96), Image.NEAREST), (96 * k, 0))
    im.save('/tmp/t/portraits.png')
