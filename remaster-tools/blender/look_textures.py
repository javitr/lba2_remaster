"""Draw the look test's own textures: wallpaper, dado and lampshade metalwork.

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


paper(0.25, "paper.png")
paper(1.0, "paper_hand.png")
dado(0.25, "dado.png")
filigree()
