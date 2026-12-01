"""Stitches the five overworld regions into one continuous world picture (not used by the game: the GBC needs separate regions).
Run after build_assets.py (uses preview/map*.png)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
P = os.path.join(os.path.dirname(__file__), '..', 'preview')
OCEAN = (96, 152, 224)
# region -> (preview file, offset in tiles (du, dv) from the Vale of Aldren, name)
REG = {'vale': (1, (0, 0)), 'salt': (17, (57, 0)), 'sunsea': (28, (120, 0)), 'frost': (31, (120, -63)), 'sky': (41, (120, -63))}
def sh(du, dv): return 16 * (du + dv), 8 * (du - dv)
def diamond_mask(w=2048, h=1024, grow=10):
    y, x = np.mgrid[0:h, 0:w]
    return (np.abs(x - w / 2) / (w / 2 + grow) + np.abs(y - h / 2) / (h / 2 + grow / 2)) <= 1.0
M = diamond_mask()
LAND = {
 'vale': [('Brightwater', 22, 30), ('Thornwood', 15, 29), ('Meadowmere', 37, 26), ('Tower of Glass', 26, 22), ("Saint Ivo's Abbey", 33, 20),
          ('Hollowroot Barrow', 40, 38), ('Sunken Bell Mines', 30, 48), ('Saltmarch Tunnel', 56, 32)],
 'salt': [('Port Halloway', 29, 30), ('Mirelight Fen Temple', 22, 50)],
 'sunsea': [('Oasis of Kesh', 38, 34), ('Tomb of the Sand King', 50, 27)],
 'frost': [('Hearthholm', 22, 44), ('Wyrmcrest', 44, 22), ('Frostspire Citadel', 30, 10), ('Frozen Grove', 46, 46)],
 'sky': [('Aerie', 28, 31), ('Sanctum of Winds', 37, 23), ('Eclipse Citadel', 32, 8)],
}
def main(out):
    items = {}
    for k, (n, (du, dv)) in REG.items():
        items[k] = (Image.open(os.path.join(P, f'map{n}.png')).convert('RGB'), sh(du, dv))
    SKY_LIFT = 700
    xs = [o[0] for _, o in items.values()]; ys = [o[1] for _, o in items.values()]
    x0 = -min(xs) + 60; y0 = -min(ys) + SKY_LIFT + 200
    W = max(xs) + 2048 + x0 + 60; H = max(ys) + 1024 + y0 + 260
    # sea with the game's own water texture
    tex = items['vale'][0].crop((0, 0, 96, 64))
    sea = Image.new('RGB', (W, H), OCEAN)
    for yy in range(0, H, 64):
        for xx in range(0, W, 96): sea.paste(tex, (xx, yy))
    # a soft sky gradient behind the floating realm
    d = ImageDraw.Draw(sea)
    for y in range(0, y0 - 4):
        t = max(0, 1 - y / (y0 - 4))
        d.line([(0, y), (W, y)], fill=(int(40 + 60 * (1 - t)), int(60 + 70 * (1 - t)), int(130 + 70 * (1 - t))))
    order = ['vale', 'salt', 'sunsea', 'frost']
    land = {}
    for k in order:
        im, (ox, oy) = items[k]
        pos = (x0 + ox, y0 + oy)
        sea.paste(im, pos, Image.fromarray((M * 255).astype(np.uint8)))
        land[k] = pos
    # Skyreach floats above the Frostlands with a shadow on the snow below
    im, (ox, oy) = items['sky']
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
    sx0, sy0 = items['sunsea'][1]
    cx, cy = x0 + sx0 + 1024, y0 + sy0 - 60
    sd.ellipse((cx - 420, cy - 110, cx + 420, cy + 110), fill=(20, 30, 70, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    sea = Image.alpha_composite(sea.convert('RGBA'), shadow).convert('RGB')
    sky_pos = (x0 + sx0, y0 + sy0 - 1024 - 520)
    a = np.array(im).astype(int)
    water = (a[:, :, 2] > a[:, :, 0] + 40) & (a[:, :, 2] > a[:, :, 1] + 10)          # sky-blue "water" cells
    lm = Image.fromarray(((~water) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    # cloud puffs under the islands
    cl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
    rng = np.random.RandomState(5)
    ys_, xs_ = np.nonzero(np.array(lm)[::24, ::24] > 128)
    for yy, xx in zip(ys_, xs_):
        px_, py_ = sky_pos[0] + xx * 24, sky_pos[1] + yy * 24 + 40
        r = rng.randint(30, 60); cd.ellipse((px_ - r * 2, py_ - r, px_ + r * 2, py_ + r), fill=(240, 244, 255, 70))
    cl = cl.filter(ImageFilter.GaussianBlur(14))
    sea = Image.alpha_composite(sea.convert('RGBA'), cl).convert('RGB')
    sea.paste(im, sky_pos, lm)
    land['sky'] = sky_pos
    d = ImageDraw.Draw(sea)
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); big = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 56)
    except Exception: font = big = ImageFont.load_default()
    def label(text, x, y, f=font, col=(255, 255, 255)):
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)): d.text((x + dx, y + dy), text, font=f, fill=(20, 20, 40), anchor='mm')
        d.text((x, y), text, font=f, fill=col, anchor='mm')
    for k, spots in LAND.items():
        px, py = land[k]
        for (name, u, v) in spots:
            sx = px + 16 * (u + v) + 16; sy = py + 8 * (u - v) + 8 * 64 - 70
            d.ellipse((sx - 7, sy + 62, sx + 7, sy + 76), outline=(255, 230, 90), width=3)
            label(name, sx, sy, font, (255, 244, 170))
    # region titles
    for k, text in (('vale', 'VALE OF ALDREN'), ('salt', 'SALTMARCH COAST'), ('sunsea', 'SUNSEA ISLES'), ('frost', 'FROSTLANDS'), ('sky', 'SKYREACH  (airship only)')):
        px, py = land[k]
        label(text, px + 1024, py + 40 if k != 'sky' else py + 60, big, (255, 255, 255))
    label('LEGEND OF CAELUM  -  WORLD OF SOLMARA', W // 2, 80, big, (255, 236, 120))
    label('Regions are separate maps on the Game Boy Color; this picture joins them where their coasts meet.', W // 2, 150, font, (230, 236, 255))
    sea.save(out)
    print(sea.size)
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/caelum_world_map.png')
