"""Draw the house's own textures: wallpapers, dado, lampshade metalwork, a book and a portrait.

  py look_textures.py OUT_DIR

New artwork in the spirit of the originals. No game data is read.
"""
import math
import random
import sys
from pathlib import Path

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


paper(0.25, "paper.png")
paper(1.0, "paper_hand.png")
dado(0.25, "dado.png")
filigree()
stars()
page()
portrait()
