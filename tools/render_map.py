#!/usr/bin/env python3
"""Render a .map text file to PNG (GM and player versions). Needs Pillow.
Usage: python tools/render_map.py maps/goblin-prison.map
Writes <name>.gm.png and <name>.player.png next to the source.
Draws at 2x and downsamples for smooth edges."""
import sys, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

U = 96            # drawing tile size (2x supersample)
OUT_S = 48        # final tile size
TOP, BOT = 150, 300

FLOOR = {'.': (201, 194, 178), ',': (170, 144, 106), '~': (96, 142, 170), '_': (40, 78, 54)}
ROCK = (30, 28, 26)
WALL = (12, 10, 9)
WOOD = (122, 84, 48)
WOOD_D = (74, 48, 26)
WOOD_L = (160, 116, 70)
STEEL = (170, 176, 184)
FURN = set('TbhBKcosrPFCSAtH$RpG*xl')
MERGE = set('TbhBKcRpSH$')


def font(size, bold=False):
    for n in (["georgiab.ttf", "arialbd.ttf"] if bold else ["georgia.ttf", "arial.ttf"]) + ["DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def parse(path):
    meta, grid, sections, cur = {}, [], {}, None
    for raw in open(path, encoding='utf-8'):
        line = raw.rstrip('\n')
        if cur == 'grid':
            if line.strip() == 'end':
                cur = None
            else:
                grid.append(line)
            continue
        if cur:
            if line.strip() == 'end':
                cur = None
            elif line.strip() and not line.startswith('#'):
                sections[cur].append([x.strip() for x in line.split('|')])
            continue
        if not line.strip() or line.startswith('#'):
            continue
        if line.strip() == 'grid:':
            cur = 'grid'
        elif line.strip().endswith(':') and line.strip()[:-1] in ('rooms', 'pins', 'decor', 'tokens'):
            cur = line.strip()[:-1]
            sections[cur] = []
        elif ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    return meta, grid, sections


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


# ---------------------------------------------------------------- furniture
# Each fn(d, box, rng, sh): box=(x0,y0,x1,y1) in px. sh=True => draw plain silhouette for shadow pass.

def rr(d, b, r, fill, outline=None, w=1):
    d.rounded_rectangle(b, radius=r, fill=fill, outline=outline, width=w)


def f_table(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return rr(d, b, 8, (0, 0, 0, 255))
    rr(d, b, 8, WOOD_D)
    rr(d, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), 6, WOOD, WOOD_D, 2)
    horiz = (x1 - x0) >= (y1 - y0)
    n = max(2, int((y1 - y0 if horiz else x1 - x0) // 22))
    for i in range(1, n):
        if horiz:
            y = y0 + 4 + (y1 - y0 - 8) * i / n
            d.line([x0 + 8, y, x1 - 8, y], fill=shade(WOOD, .78), width=2)
        else:
            x = x0 + 4 + (x1 - x0 - 8) * i / n
            d.line([x, y0 + 8, x, y1 - 8], fill=shade(WOOD, .78), width=2)
    area = ((x1 - x0) * (y1 - y0)) / (U * U)
    props = int(area * 1.2)
    for _ in range(props):
        px = rng.uniform(x0 + 20, x1 - 20); py = rng.uniform(y0 + 20, y1 - 20)
        k = rng.choice(['mug', 'plate', 'bone', 'candle'])
        if k == 'mug':
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(205, 170, 110), outline=WOOD_D, width=2)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(90, 55, 20))
        elif k == 'plate':
            d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=(220, 215, 200), outline=(110, 100, 90), width=2)
            d.ellipse([px - 5, py - 4, px + 4, py + 5], fill=(140, 70, 50))
        elif k == 'bone':
            d.line([px - 11, py + 3, px + 11, py - 3], fill=(235, 230, 215), width=5)
            d.ellipse([px - 14, py - 1, px - 8, py + 7], fill=(235, 230, 215)); d.ellipse([px + 8, py - 7, px + 14, py + 1], fill=(235, 230, 215))
        else:
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(240, 235, 210), outline=(120, 110, 90))
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 180, 40))


def f_bench(d, b, rng, sh):
    x0, y0, x1, y1 = b
    horiz = (x1 - x0) >= (y1 - y0)
    if horiz:
        m = (y1 - y0) * 0.28; b2 = (x0 + 6, y0 + m, x1 - 6, y1 - m)
    else:
        m = (x1 - x0) * 0.28; b2 = (x0 + m, y0 + 6, x1 - m, y1 - 6)
    if sh:
        return rr(d, b2, 6, (0, 0, 0, 255))
    rr(d, b2, 6, WOOD_L, WOOD_D, 3)
    if horiz:
        d.line([b2[0] + 6, (b2[1] + b2[3]) / 2, b2[2] - 6, (b2[1] + b2[3]) / 2], fill=shade(WOOD_L, .8), width=2)
    else:
        d.line([(b2[0] + b2[2]) / 2, b2[1] + 6, (b2[0] + b2[2]) / 2, b2[3] - 6], fill=shade(WOOD_L, .8), width=2)


def f_shelf(d, b, rng, sh):
    x0, y0, x1, y1 = b
    b2 = (x0 + 4, y0 + 8, x1 - 4, y1 - 24) if (x1 - x0) >= (y1 - y0) else (x0 + 8, y0 + 4, x1 - 24, y1 - 4)
    if sh:
        return rr(d, b2, 4, (0, 0, 0, 255))
    rr(d, b2, 4, WOOD_D, (30, 18, 8), 2)
    horiz = (x1 - x0) >= (y1 - y0)
    n = int(((x1 - x0) if horiz else (y1 - y0)) // 30)
    cols = [(150, 60, 50), (90, 130, 80), (200, 170, 80), (120, 90, 150), (200, 200, 190), (170, 110, 60)]
    for i in range(n):
        t = (i + 0.5) / n
        px = x0 + 4 + (x1 - x0 - 8) * t if horiz else (b2[0] + b2[2]) / 2
        py = (b2[1] + b2[3]) / 2 if horiz else y0 + 4 + (y1 - y0 - 8) * t
        k = rng.choice(['jar', 'jar', 'sack', 'bottle'])
        if k == 'sack':
            d.ellipse([px - 11, py - 10, px + 11, py + 10], fill=(190, 165, 110), outline=(100, 80, 40), width=2)
        else:
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=rng.choice(cols), outline=(30, 20, 10), width=2)
            d.ellipse([px - 3, py - 5, px + 1, py - 1], fill=(255, 255, 255, 140))


def f_straw(d, b, rng, sh):
    x0, y0, x1, y1 = b
    b2 = (x0 + 6, y0 + 6, x1 - 6, y1 - 6)
    if sh:
        return rr(d, b2, 16, (0, 0, 0, 255))
    rr(d, b2, 16, (205, 170, 80), (130, 100, 40), 3)
    for _ in range(int((x1 - x0) * (y1 - y0) / 55)):
        px = rng.uniform(b2[0] + 6, b2[2] - 6); py = rng.uniform(b2[1] + 6, b2[3] - 6)
        a = rng.uniform(0, 6.28)
        import math
        dx, dy = math.cos(a) * 9, math.sin(a) * 9
        d.line([px - dx, py - dy, px + dx, py + dy], fill=rng.choice([(235, 205, 110), (170, 135, 55), (220, 185, 90)]), width=2)


def f_bunk(d, b, rng, sh):
    x0, y0, x1, y1 = b
    b2 = (x0 + 4, y0 + 6, x1 - 4, y1 - 6)
    if sh:
        return rr(d, b2, 6, (0, 0, 0, 255))
    rr(d, b2, 6, WOOD_D, (30, 18, 8), 2)
    m = (b2[0] + 8, b2[1] + 8, b2[2] - 8, b2[3] - 8)
    rr(d, m, 5, (222, 212, 184))
    horiz = (x1 - x0) >= (y1 - y0)
    col = rng.choice([(150, 50, 50), (60, 90, 140), (80, 110, 70)])
    if horiz:
        d.rectangle([m[0] + (m[2] - m[0]) * .3, m[1], m[2], m[3]], fill=col, outline=shade(col, .6), width=2)
        rr(d, (m[0] + 4, m[1] + 6, m[0] + 34, m[3] - 6), 8, (240, 236, 222), (150, 145, 130), 2)
    else:
        d.rectangle([m[0], m[1] + (m[3] - m[1]) * .3, m[2], m[3]], fill=col, outline=shade(col, .6), width=2)
        rr(d, (m[0] + 6, m[1] + 4, m[2] - 6, m[1] + 34), 8, (240, 236, 222), (150, 145, 130), 2)


def f_crate(d, b, rng, sh):
    x0, y0, x1, y1 = b
    b2 = (x0 + 10, y0 + 10, x1 - 10, y1 - 10)
    if sh:
        return d.rectangle(b2, fill=(0, 0, 0, 255))
    d.rectangle(b2, fill=WOOD, outline=WOOD_D, width=4)
    d.rectangle((b2[0] + 8, b2[1] + 8, b2[2] - 8, b2[3] - 8), outline=WOOD_D, width=3)
    d.line([b2[0] + 8, b2[1] + 8, b2[2] - 8, b2[3] - 8], fill=WOOD_D, width=3)
    d.line([b2[0] + 8, b2[3] - 8, b2[2] - 8, b2[1] + 8], fill=WOOD_D, width=3)
    for cx, cy in ((b2[0] + 5, b2[1] + 5), (b2[2] - 5, b2[1] + 5), (b2[0] + 5, b2[3] - 5), (b2[2] - 5, b2[3] - 5)):
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(40, 30, 20))


def f_barrel(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) * 0.38
    if sh:
        return d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(112, 76, 42), outline=(40, 26, 12), width=3)
    for k in (0.8, 0.55):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], outline=(70, 70, 76), width=3)
    for i in range(6):
        import math
        a = i * math.pi / 3
        d.line([cx, cy, cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a)], fill=shade((112, 76, 42), .7), width=1)
    d.ellipse([cx - r * .25, cy - r * .25, cx + r * .25, cy + r * .25], fill=(90, 60, 34))
    d.arc([cx - r * .85, cy - r * .85, cx + r * .85, cy + r * .85], 200, 260, fill=(220, 180, 130), width=3)


def f_stool(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) * 0.25
    if sh:
        return d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WOOD_L, outline=WOOD_D, width=3)
    d.ellipse([cx - r * .5, cy - r * .5, cx + r * .5, cy + r * .5], outline=shade(WOOD_L, .75), width=2)


def f_rat(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if sh:
        return d.ellipse([cx - 14, cy - 8, cx + 14, cy + 8], fill=(0, 0, 0, 255))
    d.line([cx + 12, cy + 2, cx + 28, cy + 10, cx + 34, cy + 2], fill=(190, 150, 150), width=3)
    d.ellipse([cx - 14, cy - 8, cx + 12, cy + 8], fill=(105, 100, 96), outline=(40, 38, 36), width=2)
    d.ellipse([cx - 20, cy - 5, cx - 8, cy + 5], fill=(120, 114, 110), outline=(40, 38, 36), width=2)
    d.ellipse([cx - 14, cy - 9, cx - 9, cy - 4], fill=(180, 140, 140))
    d.ellipse([cx - 18, cy - 2, cx - 15, cy + 1], fill=(0, 0, 0))


def f_pillar(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) * 0.4
    if sh:
        return d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(112, 108, 102), outline=(30, 28, 26), width=4)
    for i in range(1, 6):
        k = 1 - i * .15
        c = 112 + i * 14
        d.ellipse([cx - r * k - i * 1.5, cy - r * k - i * 1.5, cx + r * k - i * 1.5, cy + r * k - i * 1.5], fill=(c, c - 3, c - 8))


def f_fire(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) * 0.4
    if sh:
        return d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(52, 50, 54), outline=(20, 20, 22), width=4)
    d.ellipse([cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8], fill=(150, 45, 20))
    for k, c in ((0.6, (240, 110, 30)), (0.38, (255, 190, 60)), (0.18, (255, 245, 170))):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], fill=c)


def f_cauldron(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) * 0.46
    if sh:
        return d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 255))
    import math
    for i in range(10):  # ring of stones
        a = i * math.pi / 5
        sx, sy = cx + r * .85 * math.cos(a), cy + r * .85 * math.sin(a)
        d.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(110, 106, 100), outline=(30, 28, 26), width=2)
    d.ellipse([cx - r * .75, cy - r * .75, cx + r * .75, cy + r * .75], fill=(230, 100, 30))
    d.ellipse([cx - r * .6, cy - r * .6, cx + r * .6, cy + r * .6], fill=(30, 30, 34), outline=(10, 10, 12), width=3)
    d.ellipse([cx - r * .47, cy - r * .47, cx + r * .47, cy + r * .47], fill=(86, 120, 56))
    for bx, by in ((-8, -6), (7, 5), (-2, 9), (9, -9)):
        d.ellipse([cx + bx - 4, cy + by - 4, cx + bx + 4, cy + by + 4], fill=(150, 190, 90))
    d.arc([cx - r * .6, cy - r * .6, cx + r * .6, cy + r * .6], 200, 260, fill=(110, 110, 120), width=3)


def f_skeleton(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cy = (y0 + y1) / 2
    if sh:
        return d.ellipse([x0 + 4, cy - 22, x1 - 4, cy + 22], fill=(0, 0, 0, 255))
    bone, line = (236, 230, 212), (110, 100, 86)
    d.line([x0 + 60, cy, x1 - 30, cy], fill=bone, width=7)
    n = max(3, int((x1 - x0 - 90) // 24))
    for i in range(n):
        x = x0 + 76 + i * ((x1 - x0 - 150) / max(1, n - 1))
        d.arc([x - 10, cy - 30, x + 10, cy], 180, 360, fill=bone, width=5)
        d.arc([x - 10, cy, x + 10, cy + 30], 0, 180, fill=bone, width=5)
    d.ellipse([x0 + 14, cy - 24, x0 + 62, cy + 22], fill=bone, outline=line, width=2)
    d.ellipse([x0 + 25, cy - 13, x0 + 35, cy - 3], fill=(40, 34, 30)); d.ellipse([x0 + 25, cy + 4, x0 + 35, cy + 14], fill=(40, 34, 30))
    d.line([x0 + 45, cy - 4, x0 + 52, cy + 2], fill=line, width=2)
    d.line([x1 - 30, cy - 6, x1 - 6, cy - 22], fill=bone, width=7); d.line([x1 - 30, cy + 6, x1 - 6, cy + 22], fill=bone, width=7)
    d.line([x0 + 62, cy - 4, x0 + 90, cy - 36], fill=bone, width=5); d.line([x0 + 62, cy + 4, x0 + 90, cy + 36], fill=bone, width=5)


def f_altar(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if sh:
        return d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], fill=(0, 0, 0, 255))
    d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], fill=(70, 64, 78), outline=(20, 18, 24), width=4)
    d.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(120, 104, 160), width=2)
    for i in range(4):
        d.line([x0 + 24 + i * 12, y1 - 24, x0 + 30 + i * 12, y1 - 30], fill=(150, 130, 200), width=2)
    brass, glass = (190, 150, 60), (40, 34, 60)
    d.polygon([(cx - 14, cy - 20), (cx + 14, cy - 20), (cx + 3, cy), (cx + 14, cy + 20), (cx - 14, cy + 20), (cx - 3, cy)], fill=glass, outline=brass)
    d.polygon([(cx - 8, cy + 18), (cx + 8, cy + 18), (cx + 3, cy + 6), (cx - 3, cy + 6)], fill=(220, 190, 110))
    d.rectangle([cx - 17, cy - 24, cx + 17, cy - 19], fill=brass); d.rectangle([cx - 17, cy + 19, cx + 17, cy + 24], fill=brass)


def f_totem(d, b, rng, sh):
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    import math
    if sh:
        return d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(0, 0, 0, 255))
    for i in range(5):
        a = i * 2 * math.pi / 5 + .3
        d.line([cx, cy, cx + 30 * math.cos(a), cy + 30 * math.sin(a)], fill=rng.choice([(180, 60, 50), (60, 120, 170), (210, 190, 80)]), width=5)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(232, 226, 206), outline=(70, 60, 50), width=3)
    d.ellipse([cx - 9, cy - 6, cx - 2, cy + 2], fill=(30, 24, 20)); d.ellipse([cx + 2, cy - 6, cx + 9, cy + 2], fill=(30, 24, 20))
    d.line([cx - 5, cy + 8, cx + 5, cy + 8], fill=(60, 50, 40), width=2)


def f_throne(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return rr(d, (x0 + 6, y0 + 6, x1 - 6, y1 - 6), 8, (0, 0, 0, 255))
    rr(d, (x0 + 6, y0 + 6, x1 - 6, y1 - 6), 8, WOOD_D, (20, 12, 6), 3)
    d.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 30], fill=shade(WOOD, 1.1), outline=(20, 12, 6), width=2)
    for i in range(5):
        px = x0 + 20 + i * ((x1 - x0 - 40) / 4)
        d.ellipse([px - 7, y0 + 12, px + 7, y0 + 26], fill=(235, 228, 205), outline=(80, 70, 60), width=1)
    rr(d, (x0 + 22, y0 + 38, x1 - 22, y1 - 14), 10, (118, 98, 80), (50, 40, 30), 3)
    d.rectangle([x0 + 10, y0 + 38, x0 + 20, y1 - 14], fill=WOOD); d.rectangle([x1 - 20, y0 + 38, x1 - 10, y1 - 14], fill=WOOD)
    for _ in range(14):
        px = rng.uniform(x0 + 28, x1 - 28); py = rng.uniform(y0 + 44, y1 - 20)
        d.line([px, py, px + 4, py - 6], fill=(150, 130, 108), width=2)


def f_loot(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return d.ellipse([x0 + 6, y0 + 10, x1 - 6, y1 - 6], fill=(0, 0, 0, 255))
    d.ellipse([x0 + 6, y0 + 10, x1 - 6, y1 - 6], fill=(130, 100, 30))
    for _ in range(int((x1 - x0) * (y1 - y0) / 110)):
        px = rng.uniform(x0 + 16, x1 - 16); py = rng.uniform(y0 + 18, y1 - 14)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=rng.choice([(238, 196, 50), (250, 214, 80), (214, 170, 30)]), outline=(120, 90, 10), width=2)
    for col in ((200, 40, 60), (50, 120, 220), (60, 190, 110)):
        px = rng.uniform(x0 + 20, x1 - 20); py = rng.uniform(y0 + 20, y1 - 20)
        d.polygon([(px, py - 8), (px + 7, py), (px, py + 8), (px - 7, py)], fill=col, outline=(255, 255, 255))


def f_rack(d, b, rng, sh):
    x0, y0, x1, y1 = b
    horiz = (x1 - x0) >= (y1 - y0)
    b2 = (x0 + 10, y0 + 8, x1 - 10, y1 - 8) if horiz else (x0 + 28, y0 + 6, x1 - 8, y1 - 6)
    if sh:
        return d.rectangle(b2, fill=(0, 0, 0, 255))
    d.rectangle(b2, fill=WOOD_D, outline=(20, 12, 6), width=3)
    n = 4 if (y1 - y0) < 150 else 8
    if horiz:
        return
    for i in range(n):
        y = b2[1] + 12 + i * ((b2[3] - b2[1] - 24) / (n - 1))
        k = rng.choice(['sword', 'spear', 'dagger'])
        d.line([b2[0] + 4, y, b2[2] - 4, y], fill=STEEL if k != 'spear' else WOOD_L, width=4 if k != 'dagger' else 3)
        d.line([b2[0] + 4, y - 6, b2[0] + 4, y + 6], fill=(60, 50, 40), width=4)
        if k == 'spear':
            d.polygon([(b2[2] - 4, y - 5), (b2[2] + 8, y), (b2[2] - 4, y + 5)], fill=STEEL)


def f_planks(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=(0, 0, 0, 255))
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=WOOD, outline=WOOD_D, width=3)
    n = int((y1 - y0) // 30)
    for i in range(1, n + 1):
        y = y0 + i * (y1 - y0) / (n + 1)
        d.line([x0 + 2, y, x1 - 2, y], fill=WOOD_D, width=3)
    for i in range(n + 1):
        y = y0 + (i + .5) * (y1 - y0) / (n + 1)
        for x in (x0 + 12, x1 - 12):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(40, 30, 20))


def f_lever(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d.rectangle([x1 - 22, cy - 22, x1 - 4, cy + 22], fill=(60, 60, 66), outline=(20, 20, 24), width=3)
    d.line([x1 - 13, cy + 14, cx - 14, cy - 18], fill=(150, 154, 160), width=7)
    d.ellipse([cx - 22, cy - 26, cx - 6, cy - 10], fill=(170, 40, 34), outline=(20, 20, 24), width=2)


def f_grate(d, b, rng, sh):
    x0, y0, x1, y1 = b
    if sh:
        return
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(20, 22, 30), outline=(60, 60, 66), width=5)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(150, 170, 210))
    for i in (-14, -5, 5, 14):
        d.line([cx + i, cy - 28, cx + i, cy + 28], fill=(80, 80, 88), width=4)
    d.line([cx - 28, cy, cx + 28, cy], fill=(80, 80, 88), width=4)


DRAW = {'T': f_table, 'b': f_bench, 'h': f_shelf, 'B': f_straw, 'K': f_bunk, 'c': f_crate, 'o': f_barrel,
        's': f_stool, 'x': f_crate, 'r': f_rat, 'P': f_pillar, 'F': f_fire, 'C': f_cauldron, 'S': f_skeleton, 'A': f_altar,
        't': f_totem, 'H': f_throne, '$': f_loot, 'R': f_rack, 'p': f_planks, 'G': f_grate, 'l': f_lever}


def glow(layer, x, y, rad, color, strength=1.0):
    d = ImageDraw.Draw(layer)
    steps = 18
    for i in range(steps):
        t = i / steps
        r = rad * (1 - t)
        a = int(strength * 16)
        d.ellipse([x - r, y - r, x + r, y + r], fill=color + (a,))


def render(path, player):
    meta, grid, sec = parse(path)
    H, W = len(grid), max(len(r) for r in grid)
    grid = [r.ljust(W, '#') for r in grid]
    ch = lambda c, r: grid[r][c] if 0 <= r < H and 0 <= c < W else '#'
    isfloor = lambda c, r: ch(c, r) != '#'
    WIDTH, HEIGHT = W * U, H * U + TOP + BOT
    img = Image.new('RGBA', (WIDTH, HEIGHT), (22, 20, 18, 255))
    d = ImageDraw.Draw(img)

    def box(c, r, pad=0):
        return (c * U + pad, r * U + TOP + pad, (c + 1) * U - pad, (r + 1) * U + TOP - pad)

    def ctr(c, r):
        return (c * U + U / 2, r * U + U / 2 + TOP)

    def floor_under(c, r):
        votes = {}
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = ch(c + dc, r + dr)
            if k in FLOOR:
                votes[k] = votes.get(k, 0) + 1
        return max(votes, key=votes.get) if votes else '.'

    # title
    d.text((28, 20), meta.get('title', ''), font=font(64, True), fill=(236, 228, 206))
    sub = meta.get('subtitle', '') + ('   |   ' if meta.get('subtitle') else '') + meta.get('scale', '')
    d.text((32, 100), sub + ('' if player else '   (GM version)'), font=font(28), fill=(164, 156, 136))

    # rock + floors
    for r in range(H):
        for c in range(W):
            rng = random.Random(c * 1000 + r)
            b = box(c, r)
            k = ch(c, r)
            if k == '#':
                d.rectangle(b, fill=ROCK)
                for _ in range(5):
                    x = rng.uniform(b[0], b[2]); y = rng.uniform(b[1], b[3])
                    d.line([x, y, x + rng.uniform(-14, 14), y + rng.uniform(-14, 14)], fill=(42, 39, 36), width=2)
                continue
            base = k if k in FLOOR else floor_under(c, r)
            col = shade(FLOOR[base], rng.uniform(.94, 1.05))
            d.rectangle(b, fill=col)
            if base == '.':
                d.rectangle(b, outline=shade(col, .78), width=3)
                if rng.random() < .55:   # slab split
                    if rng.random() < .5:
                        x = rng.uniform(b[0] + 25, b[2] - 25); d.line([x, b[1], x, b[3]], fill=shade(col, .84), width=2)
                    else:
                        y = rng.uniform(b[1] + 25, b[3] - 25); d.line([b[0], y, b[2], y], fill=shade(col, .84), width=2)
                for _ in range(rng.randint(2, 6)):
                    x = rng.uniform(b[0] + 6, b[2] - 6); y = rng.uniform(b[1] + 6, b[3] - 6)
                    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=shade(col, .86))
            elif base == ',':
                for _ in range(22):
                    x = rng.uniform(b[0], b[2]); y = rng.uniform(b[1], b[3]); s = rng.uniform(1.5, 4)
                    d.ellipse([x - s, y - s, x + s, y + s], fill=shade(col, rng.choice([.84, 1.1])))
                if rng.random() < .25:
                    x = rng.uniform(b[0] + 12, b[2] - 12); y = rng.uniform(b[1] + 12, b[3] - 12)
                    d.polygon([(x - 9, y), (x, y - 7), (x + 10, y + 1), (x + 2, y + 8)], fill=shade(col, .7), outline=shade(col, .55))
            elif base == '~':
                for _ in range(5):
                    x = rng.uniform(b[0] + 10, b[2] - 30); y = rng.uniform(b[1] + 10, b[3] - 10)
                    d.arc([x, y, x + 24, y + 10], 200, 340, fill=(190, 220, 235), width=2)
            else:
                for _ in range(24):
                    x = rng.uniform(b[0], b[2]); y = rng.uniform(b[1], b[3])
                    d.line([x, y, x + rng.uniform(-3, 3), y - rng.uniform(5, 12)], fill=rng.choice([(58, 104, 70), (30, 60, 40)]), width=2)
            # grid line
            d.rectangle(b, outline=tuple(int(v * .8) for v in col), width=1)

    # wall shadow inside floors
    wl = Image.new('RGBA', img.size, (0, 0, 0, 0)); wd = ImageDraw.Draw(wl)
    for r in range(H):
        for c in range(W):
            if not isfloor(c, r):
                continue
            x0, y0, x1, y1 = box(c, r)
            for i in range(8):
                a = 18; t = i * 3
                if not isfloor(c - 1, r): wd.rectangle([x0, y0, x0 + 24 - t, y1], fill=(0, 0, 0, a))
                if not isfloor(c + 1, r): wd.rectangle([x1 - 24 + t, y0, x1, y1], fill=(0, 0, 0, a))
                if not isfloor(c, r - 1): wd.rectangle([x0, y0, x1, y0 + 24 - t], fill=(0, 0, 0, a))
                if not isfloor(c, r + 1): wd.rectangle([x0, y1 - 24 + t, x1, y1], fill=(0, 0, 0, a))
    img = Image.alpha_composite(img, wl)
    d = ImageDraw.Draw(img)

    # chalk circle
    for row in sec.get('decor', []):
        if row[0] == 'circle':
            cc, rr_ = map(int, row[1].split(',')); rad = float(row[2]) * U; x, y = ctr(cc, rr_)
            import math
            for i in range(0, 360, 6):
                a0, a1 = math.radians(i), math.radians(i + 4)
                d.line([x + rad * math.cos(a0), y + rad * math.sin(a0), x + rad * math.cos(a1), y + rad * math.sin(a1)], fill=(246, 244, 236), width=5)
            for i in range(0, 360, 30):   # runes
                a = math.radians(i + 5); rx, ry = x + (rad - 22) * math.cos(a), y + (rad - 22) * math.sin(a)
                d.line([rx - 6, ry - 6, rx + 6, ry + 6], fill=(240, 238, 228), width=3); d.line([rx + 6, ry - 6, rx - 6, ry + 6], fill=(240, 238, 228), width=2)

    # furniture components
    seen = set(); comps = []
    for r in range(H):
        for c in range(W):
            k = ch(c, r)
            if k in FURN and (c, r) not in seen:
                if k in MERGE:
                    stack = [(c, r)]; tiles = []
                    seen.add((c, r))
                    while stack:
                        a, b_ = stack.pop(); tiles.append((a, b_))
                        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            n = (a + dc, b_ + dr)
                            if n not in seen and ch(*n) == k:
                                seen.add(n); stack.append(n)
                else:
                    seen.add((c, r)); tiles = [(c, r)]
                cs = [t[0] for t in tiles]; rs = [t[1] for t in tiles]
                comps.append((k, min(cs), min(rs), max(cs), max(rs)))

    if player:   # moving creatures (rats) are placed as tokens by the GM; the skeleton is a static prop and stays
        comps = [cp for cp in comps if cp[0] != 'r']

    def cbox(cp):
        k, c0, r0, c1, r1 = cp
        return (c0 * U, r0 * U + TOP, (c1 + 1) * U, (r1 + 1) * U + TOP)

    sl = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
    for cp in comps:
        if cp[0] in DRAW:
            DRAW[cp[0]](sd, cbox(cp), random.Random(1), True)
    sl = sl.filter(ImageFilter.GaussianBlur(7))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 120), (9, 12), sl.split()[3])
    img = Image.alpha_composite(img, shadow)
    d = ImageDraw.Draw(img)
    lights = []
    for cp in comps:
        k = cp[0]
        b = cbox(cp)
        if k in DRAW:
            DRAW[k](d, b, random.Random(cp[1] * 977 + cp[2] * 31), False)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if k in 'FC':
            lights.append((cx, cy, 3.6 * U, (255, 150, 60), 1.6))
        if k == '*':
            lights.append((cx, cy, 2.6 * U, (255, 190, 90), 1.2))
        if k == 'A':
            lights.append((cx, cy, 1.4 * U, (150, 110, 255), 1.2))
    # wall torches (drawn as flame on tile)
    for cp in comps:
        if cp[0] == '*':
            x, y = (cp[1] + .5) * U, (cp[2] + .5) * U + TOP
            d.rectangle([x - 5, y - 4, x + 5, y + 20], fill=WOOD_D)
            d.ellipse([x - 16, y - 28, x + 16, y + 4], fill=(240, 110, 30)); d.ellipse([x - 9, y - 20, x + 9, y], fill=(255, 215, 90))

    # wall outlines
    for r in range(H):
        for c in range(W):
            if not isfloor(c, r):
                continue
            x0, y0, x1, y1 = box(c, r)
            w = 10
            if not isfloor(c - 1, r): d.line([x0, y0 - w // 2, x0, y1 + w // 2], fill=WALL, width=w)
            if not isfloor(c + 1, r): d.line([x1, y0 - w // 2, x1, y1 + w // 2], fill=WALL, width=w)
            if not isfloor(c, r - 1): d.line([x0 - w // 2, y0, x1 + w // 2, y0], fill=WALL, width=w)
            if not isfloor(c, r + 1): d.line([x0 - w // 2, y1, x1 + w // 2, y1], fill=WALL, width=w)

    # doors
    for r in range(H):
        for c in range(W):
            k = ch(c, r)
            if k not in '+=L':
                continue
            b = box(c, r); x, y = ctr(c, r)
            passage_ew = isfloor(c - 1, r) and isfloor(c + 1, r)
            kind = 'L' if (k == 'L' and not player) else ('+' if k == 'L' else k)
            # door slab: thin and running across the passage
            if passage_ew:
                s = (x - 11, b[1] + 6, x + 11, b[3] - 6)
            else:
                s = (b[0] + 6, y - 11, b[2] - 6, y + 11)
            horiz_slab = not passage_ew
            if kind == '=':
                d.rectangle(s, fill=(26, 26, 28), outline=(10, 10, 10), width=3)
                n = 5
                for i in range(n):
                    t = (i + .5) / n
                    if horiz_slab:
                        xx = s[0] + (s[2] - s[0]) * t; d.line([xx, s[1], xx, s[3]], fill=(150, 154, 160), width=5)
                    else:
                        yy = s[1] + (s[3] - s[1]) * t; d.line([s[0], yy, s[2], yy], fill=(150, 154, 160), width=5)
            else:
                col = WOOD if kind == '+' else (118, 62, 46)
                d.rectangle(s, fill=col, outline=(30, 18, 8), width=4)
                n = 4
                for i in range(1, n):
                    t = i / n
                    if horiz_slab:
                        yy = s[1] + (s[3] - s[1]) * t; d.line([s[0], yy, s[2], yy], fill=WOOD_D, width=2)
                    else:
                        xx = s[0] + (s[2] - s[0]) * t; d.line([xx, s[1], xx, s[3]], fill=WOOD_D, width=2)
                hx, hy = (x + 22, y) if passage_ew else (x, y + 22)
                for ox, oy in (((0, -26), (0, 26)) if passage_ew else ((-26, 0), (26, 0))):
                    d.ellipse([x + ox - 4, y + oy - 4, x + ox + 4, y + oy + 4], fill=(40, 40, 44))
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(200, 160, 60), outline=(70, 50, 10), width=1)
                if kind == 'L':
                    d.rectangle([x - 11, y - 8, x + 11, y + 10], fill=(220, 180, 60), outline=(90, 60, 10), width=2)
                    d.arc([x - 8, y - 20, x + 8, y - 2], 180, 360, fill=(170, 170, 176), width=4)

    # lighting
    ll = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for (x, y, rad, col, st) in lights:
        glow(ll, x, y, rad, col, st)
    fm = Image.new('L', img.size, 0); fd = ImageDraw.Draw(fm)
    for r in range(H):
        for c in range(W):
            if isfloor(c, r):
                fd.rectangle(box(c, r), fill=255)
    ll.putalpha(Image.composite(ll.split()[3], Image.new('L', img.size, 0), fm))
    img = Image.alpha_composite(img, ll)
    d = ImageDraw.Draw(img)

    # party start (GM only)
    xs = [(c, r) for r in range(H) for c in range(W) if ch(c, r) == 'X']
    if xs and not player:
        c0 = min(t[0] for t in xs); c1 = max(t[0] for t in xs); r0 = xs[0][1]
        b = (c0 * U + 8, r0 * U + TOP + 14, (c1 + 1) * U - 8, (r0 + 1) * U + TOP - 14)
        for i in range(int(b[0]), int(b[2]), 22):
            d.line([i, b[1], min(i + 12, b[2]), b[1]], fill=(20, 20, 20), width=3); d.line([i, b[3], min(i + 12, b[2]), b[3]], fill=(20, 20, 20), width=3)
        d.line([b[0], b[1], b[0], b[3]], fill=(20, 20, 20), width=3); d.line([b[2], b[1], b[2], b[3]], fill=(20, 20, 20), width=3)
        d.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), 'START', font=font(24, True), fill=(30, 30, 30), anchor='mm')

    # labels (GM)
    if not player:
        fr, fb = font(38, True), font(34, True)
        PROP = {'T': 'table', 'b': 'bench', 'h': 'shelf', 'B': 'bed', 'K': 'bunk', 'c': 'crate', 'o': 'barrel', 's': 'stool',
                'r': 'rat', 'P': 'pillar', 'F': 'firepit', 'C': 'cauldron', 'S': 'skeleton', 'A': 'altar', 't': 'totem',
                'H': 'throne', 'x': 'gear chest', '$': 'loot', 'R': 'rack', 'p': 'planks', 'G': 'grate', 'l': 'lever'}
        fp = font(26, True)
        for cp in comps:
            if cp[0] in PROP:
                b = cbox(cp)
                pinned = any(cp[1] <= int(q[1].split(',')[0]) <= cp[3] and cp[2] <= int(q[1].split(',')[1]) <= cp[4] for q in sec.get('pins', []))
                d.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + (36 if pinned else 0)), PROP[cp[0]], font=fp, fill=(255, 250, 230),
                       anchor='mm', stroke_width=4, stroke_fill=(15, 12, 10))
        for row in sec.get('rooms', []):
            n, pos = row[0], row[1]; c, r = map(int, pos.split(',')); x, y = ctr(c, r)
            d.ellipse([x - 28, y - 28, x + 28, y + 28], fill=(20, 18, 16), outline=(244, 236, 214), width=4)
            d.text((x, y), n, font=fr, fill=(244, 236, 214), anchor='mm')
        for row in sec.get('pins', []):
            l, pos = row[0], row[1]; c, r = map(int, pos.split(',')); x, y = ctr(c, r)
            d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(196, 40, 30), outline=(252, 244, 236), width=4)
            d.text((x, y), l, font=fb, fill=(255, 255, 255), anchor='mm')
        TOK = {'G': (88, 140, 62), 'Gz': (88, 140, 62), 'Gd': (88, 140, 62), 'B': (160, 52, 42), 'N': (120, 70, 150), 'Pip': (200, 190, 150)}
        ft = font(26, True)
        for row in sec.get('tokens', []):
            l, pos = row[0], row[1]; c, r = map(int, pos.split(',')); x, y = ctr(c, r)
            d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=TOK.get(l, (88, 140, 62)), outline=(250, 246, 232), width=4)
            d.text((x, y), l, font=ft, fill=(255, 255, 255), anchor='mm', stroke_width=2, stroke_fill=(20, 20, 20))
        y = H * U + TOP + 22
        rooms = sec.get('rooms', [])
        half = (len(rooms) + 1) // 2
        for i, r in enumerate(rooms):
            col, row = divmod(i, half)
            d.text((32 + col * (WIDTH // 2), y + row * 32), f"{r[0]} {r[2]}: {r[3] if len(r) > 3 else ''}", font=font(22), fill=(170, 162, 142))
        pins = sec.get('pins', [])
        d.text((32, y + half * 32 + 12), 'Pins: ' + '   '.join(f"{p[0]} {p[2]}" for p in pins[:4]), font=font(22), fill=(200, 120, 110))
        d.text((32, y + half * 32 + 44), '         ' + '   '.join(f"{p[0]} {p[2]}" for p in pins[4:]), font=font(22), fill=(200, 120, 110))
        if sec.get('tokens'):
            d.text((32, y + half * 32 + 80), 'Enemy start positions: G goblin warrior, Gz asleep, B Goblin Boss, N Nizzik, Pip dying prisoner (lies on the bed, never moves).', font=font(22), fill=(150, 190, 120))
    if player:
        img = img.crop((0, 0, WIDTH, HEIGHT - BOT + 30)); HEIGHT = img.size[1]
    final = img.convert('RGB').resize((WIDTH * OUT_S // U, HEIGHT * OUT_S // U), Image.LANCZOS)
    return final


if __name__ == '__main__':
    p = sys.argv[1]
    base = os.path.splitext(p)[0]
    render(p, False).save(base + '.gm.png')
    render(p, True).save(base + '.player.png')
    print('wrote', base + '.gm.png', base + '.player.png')
