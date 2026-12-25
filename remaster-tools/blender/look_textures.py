"""Draw the house's own textures: wallpapers, dado, lampshade metalwork, a book, two portraits,
a letter, a poster and the marks on a carton.

  py look_textures.py OUT_DIR

New artwork in the spirit of the originals. No game data is read.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
S = 2048


def wrap(d, fn, x, y):
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            fn(d, x + ox, y + oy)


def floret(size, turn, fill, eye=None):
    def draw(d, x, y):
        for k in range(4):
            a = turn + k * math.pi / 2
            cx, cy = x + math.cos(a) * size * .55, y + math.sin(a) * size * .55
            pts = []
            for i in range(28):
                t = i / 28 * math.tau
                u, v = math.cos(t) * size * .52, math.sin(t) * size * (.33 + .08 * math.cos(t))
                pts.append((cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)))
            d.polygon(pts, fill=fill)
        if eye:
            r = size * .17
            d.ellipse((x - r, y - r, x + r, y + r), fill=eye)
    return draw


def leaf(length, width, turn, fill):
    def draw(d, x, y):
        pts = []
        for side in (1, -1):
            for i in range(13):
                t = i / 12 if side == 1 else 1 - i / 12
                u, v = t * length, side * width * math.sin(math.pi * t) ** .8
                pts.append((x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)))
        d.polygon(pts, fill=fill)
    return draw


# Greyscale maps: 0 ground, 255 motif. Colours are chosen by each style.
def paper(wobble, name):
    random.seed(7)
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    n = 6                                   # florets per two bricks
    step = S / n
    for i in range(n):
        for j in range(n * 2):
            x = (i + (j % 2) / 2) * step + random.gauss(0, wobble * 14)
            y = j * step / 2 + random.gauss(0, wobble * 14)
            wrap(d, floret(step * .27 * random.gauss(1, wobble * .07), math.pi / 4 + random.gauss(0, wobble * .25), 255, 90), x, y)
    im.filter(ImageFilter.GaussianBlur(1.2)).save(out / name)


def dado(wobble, name):
    random.seed(3)
    im = Image.new("RGB", (S, S), (0, 0, 0))   # R light leaves, G dark leaves, B flowers
    d = ImageDraw.Draw(im)
    for _ in range(420):
        wrap(d, leaf(random.uniform(120, 230), random.uniform(20, 36), random.uniform(0, math.tau), (0, 255, 0)),
             random.uniform(0, S), random.uniform(0, S))
    for _ in range(330):
        wrap(d, leaf(random.uniform(90, 190), random.uniform(13, 26), random.uniform(0, math.tau), (random.randint(90, 230), 0, 0)),
             random.uniform(0, S), random.uniform(0, S))
    for i in range(3):
        for j in range(2):
            x, y = (i + .5 + (j % 2) * .5) * S / 3 + random.uniform(-60, 60), (j + .5) * S / 2 + random.uniform(-110, 110)
            for k in range(9):
                a = k / 9 * math.tau
                wrap(d, leaf(92, 30, a, (0, 0, 255)), x + math.cos(a) * 30, y + math.sin(a) * 30)
            def eye(d, x, y):
                d.ellipse((x - 34, y - 34, x + 34, y + 34), fill=(60, 0, 90))
            wrap(d, eye, x, y)
            for k in range(5):
                a = random.uniform(0, math.tau)
                wrap(d, floret(26, a, (0, 0, 190)), x + math.cos(a) * random.uniform(150, 230), y + math.sin(a) * random.uniform(150, 230))
    im.filter(ImageFilter.GaussianBlur(1.2)).save(out / name)


def filigree():
    """One mirrored panel of scrolls. The shade repeats it around."""
    W, H = 1024, 1400
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)

    def stroke(pts, a, b):
        n = len(pts)
        for i, (x, y) in enumerate(pts):
            r = a + (b - a) * i / n
            for m in (x, W - x):
                d.ellipse((m - r, y - r, m + r, y + r), fill=255)

    def spiral(cx, cy, r0, turns, start, sign, a, b):
        stroke([(cx + r0 * (1 - t) ** .8 * math.cos(start + sign * t * turns * math.tau),
                 cy + r0 * (1 - t) ** .8 * math.sin(start + sign * t * turns * math.tau))
                for t in (i / 900 for i in range(880))], a, b)

    def curve(p, a, b):
        stroke([tuple((1 - t) ** 3 * p[0][k] + 3 * (1 - t) ** 2 * t * p[1][k] + 3 * (1 - t) * t * t * p[2][k] + t ** 3 * p[3][k]
                      for k in (0, 1)) for t in (i / 600 for i in range(601))], a, b)

    spiral(290, 1060, 205, 1.6, 0, 1, 27, 13)
    spiral(300, 520, 165, 1.5, math.pi, 1, 23, 11)
    spiral(190, 200, 105, 1.3, math.pi / 2, -1, 18, 10)
    curve([(495, 1330), (470, 1100), (505, 950), (300, 760)], 27, 19)
    curve([(300, 760), (90, 640), (40, 480), (135, 420)], 19, 15)
    curve([(500, 930), (505, 600), (420, 420), (470, 120)], 22, 13)
    curve([(0, 1290), (120, 1330), (300, 1330), (495, 1285)], 20, 20)
    curve([(0, 830), (60, 780), (90, 700), (30, 600)], 18, 12)
    for x, y, l, w, t in ((500, 760, 190, 52, -2.3), (500, 420, 160, 44, -2.4), (120, 960, 130, 36, -1.9), (380, 300, 130, 36, -1.2)):
        for m in (1, -1):
            cx, a = (x, t) if m == 1 else (W - x, math.pi - t)
            leaf(l, w, a, 255)(d, cx, y)
    d.rectangle((0, 1345, W, H), fill=255)
    d.rectangle((0, 0, W, 48), fill=255)
    im.filter(ImageFilter.GaussianBlur(2)).save(out / "filigree.png")


def stars():
    """Moons, suns and stars for the nursery. 0 ground, 255 gold."""
    random.seed(5)
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)

    def star(r, points, inner, turn):
        def draw(d, x, y):
            d.polygon([(x + math.cos(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else inner),
                        y + math.sin(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else inner)) for k in range(points * 2)], fill=255)
        return draw

    def moon(r, turn):
        def draw(d, x, y):
            a = [(math.cos(t) * r, math.sin(t) * r) for t in (-2.2 + 4.4 * i / 40 for i in range(41))]
            b = [(-r * .35 + math.cos(t) * r * .82, math.sin(t) * r * .82) for t in (1.9 - 3.8 * i / 40 for i in range(41))]
            d.polygon([(x + p * math.cos(turn) - q * math.sin(turn), y + p * math.sin(turn) + q * math.cos(turn)) for p, q in a + b], fill=255)
        return draw

    n = 5
    for i in range(n):
        for j in range(n):
            x, y = (i + .5 * (j % 2) + .3 + random.uniform(-.12, .12)) * S / n, (j + .5 + random.uniform(-.12, .12)) * S / n
            kind = (i + 2 * j) % 5
            if kind in (0, 3):
                wrap(d, moon(random.uniform(88, 108), random.uniform(-.7, .7) + (math.pi if kind else 0)), x, y)
            elif kind == 1:
                wrap(d, star(112, 11, .7, random.random()), x, y)
            else:
                wrap(d, star(random.uniform(70, 86), 5, .45, random.random() * 6), x, y)
            for _ in range(2):
                wrap(d, star(random.uniform(20, 32), 4, .35, random.random()), x + random.uniform(150, 250) * random.choice((-1, 1)), y + random.uniform(-190, 190))
    im.filter(ImageFilter.GaussianBlur(1.5)).save(out / "stars.png")


def page():
    """Two pages of close writing with an initial and a map."""
    random.seed(9)
    W, H = 1024, 720
    im = Image.new("RGB", (W, H), (214, 200, 176))
    d = ImageDraw.Draw(im)
    for side in (0, 1):
        x0 = 60 + side * 500
        for k in range(24):
            y = 60 + k * 25
            if side and 8 <= k < 17:
                continue
            x = x0 + (90 if not side and k < 4 else 0)
            end = x0 + 400 - (random.randint(60, 220) if k % 7 == 6 else 0)
            while x < end:
                w = random.randint(14, 46)
                d.rectangle((x, y, min(x + w, end), y + 9), fill=(104, 86, 74))
                x += w + 10
    d.rectangle((60, 56, 136, 150), fill=(126, 44, 40))
    d.ellipse((620, 270, 900, 470), outline=(70, 104, 116), width=7)
    d.line([(650, 400), (720, 330), (770, 390), (850, 320)], fill=(126, 44, 40), width=6)
    for x in range(W):                         # the fold's shade
        k = abs(x - W / 2) / 60
        if k < 1:
            for y in range(H):
                im.putpixel((x, y), tuple(int(c * (.62 + .38 * k)) for c in im.getpixel((x, y))))
    im.filter(ImageFilter.GaussianBlur(.8)).save(out / "page.png")


def portrait():
    """A small oil of a woman in red with a blond bun, as the frame downstairs always held."""
    k = 4
    W, H = 360 * k, 480 * k
    im = Image.new("RGB", (W, H), (172, 176, 200))
    d = ImageDraw.Draw(im)
    e = lambda x0, y0, x1, y1, c: d.ellipse((x0 * k, y0 * k, x1 * k, y1 * k), fill=c)
    g = lambda pts, c: d.polygon([(x * k, y * k) for x, y in pts], fill=c)
    for r in range(26):                        # light behind the sitter
        e(180 - 230 + r * 7, 190 - 250 + r * 8, 180 + 230 - r * 7, 190 + 250 - r * 8, (150 + r * 2, 154 + r * 2, 180 + r * 2))
    hair, dark, skin, blush, red = (232, 186, 74), (190, 138, 44), (240, 200, 164), (224, 160, 128), (178, 34, 38)
    e(132, 18, 232, 112, dark); e(138, 14, 226, 102, hair)
    g([(150, 96), (212, 96), (204, 122), (158, 122)], dark)
    e(98, 92, 262, 300, dark); e(104, 86, 256, 280, hair)
    g([(154, 270), (206, 270), (214, 352), (146, 352)], blush)
    e(118, 122, 242, 302, skin)
    g([(112, 172), (150, 116), (250, 130), (250, 178), (196, 150)], hair)
    g([(44, 480), (62, 388), (128, 344), (232, 344), (298, 388), (316, 480)], skin)
    g([(92, 480), (104, 392), (132, 352), (146, 354), (180, 404), (214, 354), (228, 352), (256, 392), (268, 480)], red)
    for x in (150, 210):
        e(x - 17, 196, x + 17, 220, (250, 248, 240)); e(x - 8, 198, x + 9, 219, (44, 84, 104)); e(x - 4, 204, x + 5, 214, (16, 20, 28))
        d.arc(((x - 24) * k, 178 * k, (x + 24) * k, 214 * k), 200, 340, fill=dark, width=5 * k)
    d.line([(180 * k, 214 * k), (173 * k, 244 * k), (184 * k, 246 * k)], fill=blush, width=4 * k)
    d.chord((156 * k, 252 * k, 206 * k, 280 * k), 0, 180, fill=(176, 60, 56))
    for x in (134, 226):
        e(x - 16, 228, x + 16, 250, (234, 178, 146))
    im = im.resize((720, 960), Image.LANCZOS)
    random.seed(2)
    px, src = im.load(), im.copy().load()      # short strokes
    for y in range(960):
        for x in range(720):
            px[x, y] = src[min(719, max(0, x + int(4 * math.sin(y * .31 + x * .07)))), min(959, max(0, y + int(3 * math.sin(x * .23))))]
    im.filter(ImageFilter.GaussianBlur(1.2)).save(out / "portrait.png")


def visitor():
    """The hall's painting: a bald blue head, large above and pointed below, on white."""
    W, H = 900, 1150
    y, x = np.mgrid[0:H, 0:W].astype(float)
    img = np.empty((H, W, 3))
    img[:] = (226, 226, 214)
    img -= 26 * np.hypot((x - W / 2) / W, (y - H / 2) / H)[..., None]
    light = np.array((-.5, -.55, .67))

    def solid(u, v, nx, ny, colour, shine=.5):
        """u, v in -1..1 inside the shape; nx, ny its slopes."""
        nonlocal img
        r2 = u * u + v * v
        z = np.sqrt(np.clip(1 - r2, 0, 1))
        n = np.stack((nx, ny, z), -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        lam = np.clip(n @ light, 0, 1)[..., None]
        shade = np.array(colour, float) * (.3 + .85 * lam) + 255 * shine * lam ** 22
        shade += np.array((60, 52, 40)) * (np.clip(-(n @ light), 0, 1)[..., None])
        cover = np.clip((1 - np.sqrt(r2)) * 90, 0, 1)[..., None]
        img = img * (1 - cover) + shade * cover

    blue = (112, 178, 206)
    u, v = (x - 455) / 235, (y - 1130) / 170                          # shoulders and neck
    solid(u, v, u, v, blue, .2)
    u, v = (x - 455) / 74, (y - 985) / 150
    solid(u, v, u, v * .2, blue, .1)
    v = (y - 470) / np.where(y < 470, 440, 490)                       # the head: an egg, cheeks low, chin small
    wide = 325 * (1 - .3 * np.clip(v, 0, 1) ** 1.6) + 30 * np.exp(-((y - 610) / 90) ** 2)
    u = (x - 455) / wide
    solid(u, v, u, v * .8, blue, .55)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    k = 3
    big = im.resize((W * k, H * k), Image.LANCZOS)
    soft = Image.new("L", big.size, 0)
    d = ImageDraw.Draw(soft)
    for cx in (345, 560):                                             # sockets
        d.ellipse([k * v for v in (cx - 72, 572, cx + 72, 700)], fill=170)
    big.paste((38, 66, 92), mask=soft.filter(ImageFilter.GaussianBlur(22 * k)))
    d = ImageDraw.Draw(big)
    e = lambda cx, cy, rx, ry, c: d.ellipse((k * (cx - rx), k * (cy - ry), k * (cx + rx), k * (cy + ry)), fill=c)
    for cx in (345, 560):
        e(cx, 638, 50, 40, (58, 40, 58)); e(cx, 640, 41, 32, (96, 60, 80)); e(cx + 2, 642, 22, 24, (20, 14, 24)); e(cx - 12, 630, 8, 8, (236, 238, 240))
        d.arc([k * v for v in (cx - 58, 588, cx + 58, 690)], 195, 345, fill=(44, 84, 108), width=8 * k)
    for cx in (440, 470):
        e(cx, 752, 6, 9, (40, 74, 96))
    d.arc([k * v for v in (395, 770, 515, 842)], 35, 145, fill=(38, 68, 90), width=7 * k)
    im = big.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    r = np.random.default_rng(4)
    grain = np.asarray(Image.fromarray((r.random((H // 3, W // 14)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(float)
    a *= (1 + (grain / 255 - .5) * .11)[..., None]                     # brush marks
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out / "visitor.png")


def letter():
    """Close handwriting on old paper: what is taped behind the hall's painting. It says nothing readable."""
    random.seed(21)
    k = 2
    W, H = 900, 1100
    im = Image.new("RGB", (W * k, H * k), (228, 218, 200))
    d = ImageDraw.Draw(im)
    ink = (78, 70, 84)
    y = 105
    line = 0
    while y < H - 90:
        x, end = 95 + (60 if line in (1, 9, 17) else 0), W - 95 - (random.randint(180, 420) if line in (0, 8, 16) else random.randint(0, 45))
        while x < end:
            for _ in range(random.randint(2, 9)):                     # letters: loops, stems and tails
                w, h = random.uniform(9, 15), random.uniform(9, 14)
                tall = random.choice((0, 0, 0, 0, 16, 18, -14))
                pts = [(x + w * t + 2.5 * math.sin(t * math.tau), y - (h * math.sin(t * math.pi) ** .7 if not tall else (h + tall) * math.sin(t * math.pi))) for t in (i / 9 for i in range(10))]
                d.line([(px * k, py * k) for px, py in pts], fill=ink, width=int(2.6 * k))
                x += w * .82
                if x > end:
                    break
            x += random.uniform(13, 22)
        y += 38 + (22 if line in (0, 8, 16) else 0)
        line += 1
    a = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(float)
    r = np.random.default_rng(6)
    for n, s in ((7, .1), (40, .05)):                                 # stains and fibres
        a *= 1 + (np.asarray(Image.fromarray((r.random((n, n)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(float)[..., None] / 255 - .5) * s
    for at in (H / 3, 2 * H / 3):                                      # folds
        t = np.abs(np.arange(H) - at)
        a *= (1 - .14 * np.exp(-(t / 5) ** 2))[:, None, None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out / "letter.png")


def poster():
    """The Dino-Fly, saddled and in full stride, as someone fond of it would print it."""
    k = 3
    W, H = 600 * k, 800 * k
    im = Image.new("RGB", (W, H), (238, 234, 222))
    d = ImageDraw.Draw(im)

    def curve(pts, n=14):
        p, o = [pts[-1], *pts, pts[0], pts[1]], []
        for i in range(1, len(p) - 2):
            for t in (j / n for j in range(n)):
                o.append(tuple(k * .5 * (2 * p[i][c] + (p[i + 1][c] - p[i - 1][c]) * t + (2 * p[i - 1][c] - 5 * p[i][c] + 4 * p[i + 1][c] - p[i + 2][c]) * t * t
                                         + (3 * p[i][c] - p[i - 1][c] - 3 * p[i + 1][c] + p[i + 2][c]) * t ** 3) for c in (0, 1)))
        return o
    g = lambda pts, c: d.polygon(curve(pts), fill=c)
    e = lambda x, y, rx, ry, c: d.ellipse(((x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k), fill=c)
    teal, deep, light, belly = (38, 128, 136), (20, 78, 92), (88, 178, 176), (190, 212, 190)
    e(300, 330, 225, 225, (240, 196, 112)); e(300, 330, 200, 200, (246, 214, 142))
    d.rectangle((0, 640 * k, W, H), fill=(206, 198, 214))
    e(330, 668, 190, 22, (160, 150, 176))
    g([(330, 300), (430, 210), (520, 190), (470, 262), (510, 300), (440, 322), (450, 372), (376, 362)], deep)             # far wing
    g([(318, 560), (352, 540), (380, 596), (420, 630), (400, 652), (344, 640)], deep)                                    # far leg
    g([(392, 430), (452, 486), (504, 560), (566, 610), (590, 648), (520, 624), (440, 580), (372, 520)], teal)             # tail
    g([(178, 210), (222, 196), (246, 262), (300, 320), (380, 370), (424, 452), (394, 540), (318, 566), (246, 520), (212, 420), (196, 320)], teal)
    g([(196, 300), (222, 330), (262, 430), (310, 530), (260, 520), (218, 430)], belly)
    g([(90, 176), (118, 140), (170, 128), (226, 150), (240, 200), (206, 232), (150, 224), (104, 214)], teal)              # head
    g([(92, 180), (130, 196), (190, 204), (206, 232), (150, 226), (104, 212)], belly)
    d.line([(x * k, y * k) for x, y in ((98, 190), (136, 202), (184, 204))], fill=deep, width=4 * k)
    e(168, 158, 19, 21, (250, 250, 244)); e(162, 160, 9, 11, (30, 26, 40)); e(108, 170, 5, 4, deep)
    for x, y, r in ((238, 172, 15), (258, 222, 14), (276, 270, 13), (404, 452, 13), (452, 510, 12), (506, 574, 10)):     # crest
        g([(x - r, y + r), (x + r * .4, y - r * 1.5), (x + r, y + r * .8)], light)
    g([(238, 520), (290, 530), (296, 592), (250, 628), (196, 646), (176, 632), (230, 596)], teal)                         # near leg
    for x in (180, 198, 216):
        e(x, 640, 9, 6, belly)
    g([(276, 372), (210, 380), (120, 440), (84, 520), (142, 492), (160, 540), (212, 480), (246, 510), (300, 440)], light)  # near wing
    for a, b in (((276, 392), (96, 508)), ((284, 410), (164, 528)), ((294, 430), (240, 500))):
        d.line([(a[0] * k, a[1] * k), (b[0] * k, b[1] * k)], fill=teal, width=4 * k)
    g([(276, 296), (330, 306), (366, 356), (330, 384), (280, 352)], (150, 74, 40))                                        # saddle
    g([(296, 300), (300, 226), (336, 206), (372, 232), (366, 330), (330, 340)], (86, 150, 204))                           # rider
    g([(330, 326), (356, 330), (338, 398), (312, 404), (308, 390)], (60, 84, 140)); e(312, 402, 20, 10, (160, 58, 40))
    g([(306, 238), (322, 246), (276, 286), (240, 292), (238, 280)], (76, 138, 192)); e(238, 286, 10, 9, (236, 192, 150))
    e(334, 172, 32, 40, (236, 192, 150)); e(320, 168, 9, 12, (250, 250, 246)); e(317, 169, 4, 6, (30, 40, 90)); e(300, 182, 7, 7, (222, 170, 130))
    g([(330, 134), (350, 100), (394, 96), (412, 128), (384, 124), (356, 144)], (96, 50, 26)); e(343, 137, 13, 6, (214, 92, 40))
    d.line([(k * x, k * y) for x, y in ((240, 284), (200, 262), (150, 214))], fill=(120, 60, 36), width=4 * k)
    d.rectangle((14 * k, 14 * k, W - 14 * k, H - 14 * k), outline=deep, width=5 * k)
    im = im.resize((900, 1200), Image.LANCZOS)
    random.seed(3)
    px = im.load()
    for _ in range(60000):                     # worn print
        x, y, f = random.randrange(900), random.randrange(1200), random.uniform(.93, 1.05)
        px[x, y] = tuple(min(255, int(c * f)) for c in px[x, y])
    im.filter(ImageFilter.GaussianBlur(.8)).save(out / "poster.png")


def carton():
    """This way up, fragile, keep dry."""
    k = 4
    im = Image.new("RGB", (384 * k, 128 * k), (52, 36, 26))
    d = ImageDraw.Draw(im)
    ink, card = (52, 36, 26), (186, 138, 92)
    for i in range(3):
        d.rectangle(((8 + i * 126) * k, 8 * k, (124 + i * 126) * k, 120 * k), fill=card)
    g = lambda pts: d.polygon([(x * k, y * k) for x, y in pts], fill=ink)
    r = lambda *b: d.rectangle([v * k for v in b], fill=ink)
    for x in (36, 76):                         # arrows
        g([(x - 8, 54), (x + 10, 24), (x + 28, 54)]); r(x + 4, 52, x + 16, 92)
    r(28, 98, 108, 106)
    g([(166, 24), (218, 24), (212, 60), (198, 70), (198, 94), (214, 104), (170, 104), (186, 94), (186, 70), (172, 60)])
    d.line([(196 * k, 24 * k), (188 * k, 40 * k), (198 * k, 48 * k), (190 * k, 60 * k)], fill=card, width=4 * k)
    d.pieslice((276 * k, 24 * k, 360 * k, 104 * k), 180, 360, fill=ink)
    for x in (290, 318, 346):
        d.ellipse(((x - 14) * k, 56 * k, (x + 14) * k, 74 * k), fill=card)
    r(315, 60, 321, 98); d.arc((315 * k, 88 * k, 337 * k, 108 * k), 0, 180, fill=ink, width=6 * k)
    im.resize((768, 256), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.7)).save(out / "carton.png")


paper(0.25, "paper.png")
paper(1.0, "paper_hand.png")
dado(0.25, "dado.png")
filigree()
stars()
page()
portrait()
visitor()
letter()
poster()
carton()
