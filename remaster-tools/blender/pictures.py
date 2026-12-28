"""The paintings and posters on the rooms' walls, with the subjects that 1997 gave them.

  py pictures.py [--only NAME ...] [--draft]

Portraits are small 3D scenes with the game's own characters; the rest is drawn here. All get the
same brush. They are written to remaster-work/art/look-textures, where the rooms look for them.
"""
import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
TEX = ROOT / "remaster-work/art/look-textures"
SCENES = dict(museo_sitter=(1200, 1500), museo_envoy=(1080, 1200), museo_caretaker=(1125, 1500),
              vecino_profile=(1080, 1200), poster_bu=(900, 1500))


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- drawn pictures

def noise(w, h, size, seed=0, stretch=(1, 1), octaves=4):
    """Smooth noise from 0 to 1; stretch draws it out along x or y."""
    import cv2
    rng = np.random.default_rng(seed)
    out, amount = np.zeros((h, w), "f"), 0
    for o in range(octaves):
        s = size / 2 ** o
        a = rng.random((max(2, int(h / s / stretch[1]) + 2), max(2, int(w / s / stretch[0]) + 2))).astype("f")
        out += cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC) / 2 ** o
        amount += 1 / 2 ** o
    out /= amount
    return (out - out.min()) / np.ptp(out)


def blend(im, mask, colour):
    mask = np.clip(mask, 0, 1)[..., None]
    im[:] = im * (1 - mask) + np.array(colour if not isinstance(colour, str) else rgb(colour), "f") * mask


def poly(im, points, colour, soft=1.2):
    """A polygon in pictures units, 0 to 1 both ways, y down; its edge is soft pixels wide."""
    import cv2
    h, w = im.shape[:2]
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(points) * (w, h) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    blend(im, cv2.GaussianBlur(m, (0, 0), soft) / 255, colour)


def curve(points, n=24):
    """Catmull-Rom through the points."""
    p = np.array(points, "f")
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t
                             + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return np.array(out + [p[-1]])


def stroke(im, points, width, colour, soft=1.2, n=24):
    """A line of the same width through the points; width in parts of the picture's width."""
    import cv2
    h, w = im.shape[:2]
    m = np.zeros((h, w), np.uint8)
    p = np.round(curve(points, n) * (w, h) * 16).astype(np.int32)
    cv2.polylines(m, [p], False, 255, max(1, round(width * w)), cv2.LINE_AA, 4)
    blend(im, cv2.GaussianBlur(m, (0, 0), soft) / 255, colour)


def oil(im, radius=5, relief=.5, seed=0):
    """Kuwahara's filter leaves patches as a flat brush does; then the bristles and the canvas."""
    import cv2
    edge = 3 * radius
    im = cv2.copyMakeBorder(np.clip(im, 0, 255).astype("f"), edge, edge, edge, edge, cv2.BORDER_REFLECT)
    h, w = im.shape[:2]
    k = 2 * radius + 1
    grey = im.mean(2)
    mean, square = cv2.blur(im, (k, k)), cv2.blur(grey * grey, (k, k))
    var = square - cv2.blur(grey, (k, k)) ** 2
    best, out = np.full((h, w), 1e9, "f"), im.copy()
    for a in range(8):
        dx, dy = round(radius * math.cos(a * math.pi / 4)), round(radius * math.sin(a * math.pi / 4))
        v = np.roll(var, (dy, dx), (0, 1))
        at = v < best
        best[at] = v[at]
        out[at] = np.roll(mean, (dy, dx), (0, 1))[at]
    # Bristles follow the shapes: noise drawn out across the slope of the picture.
    g = cv2.GaussianBlur(out.mean(2), (0, 0), 3 * radius)
    along = np.arctan2(cv2.Sobel(g, cv2.CV_32F, 0, 1), cv2.Sobel(g, cv2.CV_32F, 1, 0)) + math.pi / 2
    grain = np.random.default_rng(seed).random((h, w)).astype("f")
    y, x = np.mgrid[:h, :w].astype("f")
    line = sum(cv2.remap(grain, x + t * np.cos(along), y + t * np.sin(along), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
               for t in range(-12, 13, 2)) / 13
    line = (line - cv2.GaussianBlur(line, (0, 0), 6)) * 90 * relief
    weave = 2.2 * relief * (np.sin(x * 1.3) + np.sin(y * 1.3))
    return np.clip(out + (line + weave)[..., None], 0, 255)[edge:-edge, edge:-edge]


def ground(w, h, top, bottom):
    t = np.linspace(0, 1, h, dtype="f")[:, None, None]
    return np.broadcast_to(np.array(rgb(top), "f") * (1 - t) + np.array(rgb(bottom), "f") * t, (h, w, 3)).copy()


def glyphs(im, strokes, at, size, colour, width, soft=1.5):
    for s in strokes:
        stroke(im, [(at[0] + size[0] * x, at[1] + size[1] * y) for x, y in s], width, colour, soft)


def poster_ferry():
    w, h = 1500, 1250
    im = ground(w, h, "2B9BCB", "4DB4D8")
    streaks = noise(1700, 1700, 300, 3, (6, 1))
    import cv2
    streaks = cv2.warpAffine(streaks, cv2.getRotationMatrix2D((850, 850), 24, 1.25), (1700, 1700))[200:200 + h, 100:100 + w]
    blend(im, np.clip((streaks - .52) * 4, 0, .75), "A5DDF0")
    blend(im, np.clip((.42 - streaks) * 4, 0, .5), "1678AC")
    sea = .80
    low = ground(w, h, "145A86", "0C2F57")
    im[int(sea * h):] = low[int(sea * h):]
    # The rocks, lit from the left.
    rocks = [(.50, .815), (.53, .765), (.58, .775), (.62, .735), (.69, .745), (.74, .70), (.80, .715), (.86, .655), (.93, .665),
             (1, .61), (1, .815)]
    poly(im, rocks, "7C3F22")
    n = noise(w, h, 70, 5, (1, 1.6))
    m = np.zeros_like(im)
    poly(m, rocks, (1, 1, 1))
    blend(im, m[..., 0] * np.clip((n - .48) * 5, 0, 1), "C0703A")
    blend(im, m[..., 0] * np.clip((.4 - n) * 5, 0, .9), "4A2A22")
    # The hull from its front quarter: dark, with a white band and a rusty sheer.
    poly(im, [(.035, .69), (.40, .70), (.475, .655), (.445, .815), (.06, .825)], "1B2C3A")
    poly(im, [(.035, .69), (.075, .575), (.46, .585), (.485, .655), (.40, .715), (.06, .715)], "F1EEE6")
    poly(im, [(.40, .585), (.46, .585), (.485, .655), (.40, .715)], "C5CDD0")
    poly(im, [(.05, .66), (.40, .665), (.482, .625), (.482, .645), (.40, .685), (.05, .68)], "B06A32")
    # Decks, bridge and funnel.
    poly(im, [(.10, .58), (.12, .50), (.40, .485), (.44, .58)], "FBF8EF")
    poly(im, [(.37, .487), (.40, .485), (.44, .58), (.39, .58)], "B9C4CA")
    poly(im, [(.185, .505), (.20, .42), (.37, .405), (.40, .49)], "F4F0E4")
    poly(im, [(.34, .41), (.37, .405), (.40, .49), (.36, .492)], "AEBBC2")
    for i in range(9):
        x = .14 + .026 * i
        poly(im, [(x, .53), (x + .016, .53), (x + .016, .552), (x, .552)], "2E4A5C")
    poly(im, [(.21, .432), (.335, .42), (.345, .455), (.207, .467)], "26475C")
    for i in range(5):
        x = .235 + .024 * i
        poly(im, [(x, .425), (x + .004, .425), (x + .006, .466), (x, .466)], "F4F0E4")
    poly(im, [(.245, .412), (.25, .325), (.32, .32), (.328, .405)], "2A3138")
    poly(im, [(.247, .372), (.249, .345), (.322, .341), (.325, .367)], "B4542E")
    stroke(im, [(.29, .32), (.288, .21)], .005, "26333C")
    stroke(im, [(.262, .255), (.318, .25)], .004, "26333C")
    for a, b in (((.29, .22), (.12, .50)), ((.29, .22), (.435, .575))):
        stroke(im, [a, b], .002, "33424B")
    # Bow wave, wake and the light on the water.
    glint = noise(w, h, 60, 9, (7, 1))
    below = (np.arange(h) > sea * h)[:, None]
    blend(im, below * np.clip((glint - .62) * 5, 0, .8), "4E9CC0")
    poly(im, [(.04, .815), (.45, .803), (.52, .828), (.30, .845), (.05, .84)], "E2EEF0", 5)
    im = oil(im, 5, .35, 1)
    teal, edge = "10505C", "BFE6EC"
    word = [[(0, .15), (.07, 0), (.07, 1)],                                             # 1
            [(.30, 0), (.20, .25), (.20, .75), (.30, 1), (.40, .75), (.40, .25), (.30, 0)],    # 0
            [(.62, 0), (.62, 1)], [(.80, 0), (.63, .52)], [(.67, .43), (.83, 1)],               # K
            [(1.09, .40), (.98, .33), (.93, .47), (1.0, .61), (1.09, .73), (1.03, .93), (.92, .87)], [(1.01, .24), (1.01, 1.04)]]  # $
    glyphs(im, word, (.565, .14), (.33, .21), edge, .034)
    glyphs(im, word, (.565, .14), (.33, .21), teal, .025)
    return im


def carton_mark():
    w = h = 1200
    im = ground(w, h, "A9805A", "A27852") + (noise(w, h, 9, 2, (9, 1)) - .5)[..., None] * 16
    im += (noise(w, h, 420, 4) - .5)[..., None] * 20
    ink = np.zeros((h, w, 3), "f")
    b = [(.545, .13), (.70, .10), (.80, .20), (.76, .36), (.60, .43), (.76, .42), (.88, .55), (.84, .74), (.68, .88)]
    for side in (1, -1):
        def at(p):
            return .5 + side * (p[0] - .5), p[1] + (.02 if side < 0 else 0)
        stroke(ink, [at((.545, .10)), at((.545, .92))], .030, (1, 1, 1))
        stroke(ink, [at(p) for p in b], .026, (1, 1, 1))
    stroke(ink, [(.325, .90), (.455, .94)], .026, (1, 1, 1))
    worn = np.clip((noise(w, h, 22, 7) - .27) * 9, .25, 1) * np.clip((noise(w, h, 5, 8) - .2) * 6, .5, 1)
    blend(im, ink[..., 0] * worn * .93, "17120F")
    return im


def paul_seascape():
    import cv2
    w, h = 1600, 1200
    im = ground(w, h, "5F4E68", "8A7A94")
    n = noise(w, h, 260, 1, (4, 1))
    blend(im, np.clip((n - .5) * 4, 0, .85), "A79BB4")
    blend(im, np.clip((.38 - n) * 5, 0, .8), "453B52")
    # Autumn trees on the far bank.
    rng = np.random.default_rng(4)
    poly(im, [(0, .34), (.25, .31), (.5, .33), (.75, .37), (1, .36), (1, .5), (0, .5)], "3C3240", 6)
    for x in np.linspace(-.02, .72, 30):
        r, tall = rng.uniform(.022, .04), rng.uniform(.05, .12)
        y = .40 - rng.uniform(0, .02)
        poly(im, curve([(x - r, y), (x - r * .8, y - tall * .7), (x, y - tall), (x + r * .8, y - tall * .6), (x + r, y)]),
             ("A9651F", "8A4A1C", "C1842C", "6B4326")[rng.integers(4)], 3)
    sea = ground(w, h, "2F6070", "0A1C3C")
    im[int(.40 * h):] = sea[int(.40 * h):]
    n = noise(w, h, 90, 6, (6, 1))
    below = (np.arange(h) > .40 * h)[:, None]
    blend(im, below * np.clip((n - .56) * 5, 0, .85), "4F8A94")
    blend(im, below * np.clip((.42 - n) * 5, 0, .9), "0B2142")
    # Long pale streaks of the wind, sweeping up to the right.
    for a, b, c, k, col in (((.60, .56), (.80, .33), (1.02, .02), .062, "B9B0C6"), ((.63, .58), (.84, .42), (1.02, .20), .040, "D3CCDA"),
                            ((.58, .50), (.74, .28), (.90, -.02), .030, "8D819D"), ((.68, .60), (.86, .50), (1.02, .36), .022, "A79EB6")):
        stroke(im, [a, b, c], k, col, 7)
    # The boat turned to us: a pale round gunwale, its dark inside, one figure in it.
    rim = curve([(.10, .55), (.17, .40), (.33, .33), (.50, .36), (.60, .45), (.63, .56), (.55, .67), (.40, .74), (.25, .78),
                 (.15, .72), (.10, .55)])
    poly(im, rim, "C9C2D3", 2)
    poly(im, curve([(.10, .56), (.13, .72), (.25, .80), (.42, .755), (.57, .68), (.63, .56), (.60, .63), (.40, .70), (.22, .72),
                    (.10, .56)]), "8C82A0", 2)
    inside = curve([(.17, .56), (.22, .44), (.34, .39), (.48, .41), (.56, .48), (.575, .56), (.50, .63), (.36, .68), (.24, .68), (.17, .56)])
    poly(im, inside, "2A1A17", 2)
    poly(im, curve([(.20, .60), (.32, .655), (.52, .60), (.50, .625), (.36, .675), (.24, .675), (.20, .60)]), "7E2F1E", 2)
    poly(im, curve([(.19, .53), (.23, .455), (.30, .42), (.27, .47), (.22, .56), (.19, .53)]), "8E4A22", 2)
    poly(im, [(.47, .53), (.575, .52), (.57, .57), (.48, .585)], "B9B0C6", 2)                         # thwart
    poly(im, curve([(.29, .665), (.28, .55), (.31, .47), (.36, .44), (.42, .46), (.455, .54), (.46, .655), (.38, .675), (.29, .665)]), "0C2226", 2)
    poly(im, curve([(.325, .455), (.318, .40), (.35, .362), (.392, .375), (.405, .42), (.385, .462), (.325, .455)]), "16353A", 2)
    poly(im, curve([(.335, .445), (.335, .41), (.357, .40), (.372, .425), (.36, .452), (.335, .445)]), "B07A56", 2)
    stroke(im, [(.30, .52), (.42, .555), (.585, .50), (.70, .455)], .009, "C08A3C", 1.5)               # oar
    # Foam under the bow.
    poly(im, curve([(0, .86), (.12, .80), (.22, .78), (.40, .80), (.30, .86), (.14, .90), (0, .96), (0, .86)]), "C4C3D2", 7)
    poly(im, curve([(.60, .60), (.68, .57), (.74, .66), (.72, .78), (.66, .72), (.60, .60)]), "B7B4C8", 8)
    for x, y, k in ((.70, .88, .10), (.55, .92, .13), (.86, .70, .05), (.84, .82, .08)):
        stroke(im, [(x - k, y + .012), (x, y), (x + k, y - .012)], .010, "7FB0B8", 4)
    # Broad strokes: push the picture along slow waves first.
    y, x = np.mgrid[:h, :w].astype("f")
    dx, dy = (noise(w, h, 60, 11) - .5) * 34, (noise(w, h, 60, 12) - .5) * 26
    im = cv2.remap(im.astype("f"), x + dx, y + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return oil(im, 9, .9, 2)


def escuela_chalkboard():
    w, h = 1600, 1280
    im = ground(w, h, "191817", "141312") + (noise(w, h, 500, 1, (2, 1)) - .5)[..., None] * 14
    im += np.clip(noise(w, h, 120, 2, (5, 1)) - .62, 0, 1)[..., None] * 45
    chalk = np.zeros((h, w, 3), "f")

    def line(points, k=.0085):
        stroke(chalk, points, k, (1, 1, 1), 1.5)
    # "lba", joined up.
    line([(.225, .725), (.27, .70), (.315, .60), (.330, .535), (.312, .53), (.296, .60), (.290, .69), (.303, .725), (.335, .70),
          (.375, .60), (.388, .54), (.370, .535), (.356, .60), (.350, .70), (.367, .727), (.395, .71), (.402, .665), (.383, .655),
          (.372, .672)])
    line([(.402, .690), (.430, .690)])
    line([(.470, .665), (.445, .655), (.425, .685), (.432, .722), (.455, .722), (.472, .665), (.474, .705), (.488, .728), (.510, .715)])
    # The little figure with its tuft of hair and stars around.
    line([(.640, .555), (.595, .585), (.583, .650), (.605, .715), (.645, .725), (.683, .700), (.692, .640), (.675, .580), (.640, .555)])
    line([(.625, .635), (.627, .650)], .012)
    line([(.655, .632), (.657, .647)], .012)
    line([(.618, .678), (.638, .693), (.663, .676)])
    line([(.640, .555), (.648, .520), (.675, .505), (.705, .512)], .010)
    line([(.638, .725), (.636, .850)])
    line([(.560, .735), (.600, .765), (.638, .772), (.690, .760), (.715, .785)])
    line([(.636, .850), (.600, .890), (.560, .925)])
    line([(.636, .850), (.645, .910), (.655, .965)])
    for x, y in ((.612, .455), (.700, .425), (.555, .565), (.755, .535), (.765, .700)):
        for a in (0, 1, 2):
            c, s = .020 * math.cos(a * math.pi / 3 + .3), .025 * math.sin(a * math.pi / 3 + .3)
            line([(x - c, y - s), (x + c, y + s)], .006)
    dust = np.clip((noise(w, h, 4, 5, octaves=2) - .27) * 5, 0, 1)
    import cv2
    blend(im, cv2.GaussianBlur(chalk[..., 0], (0, 0), 14) * .13, "D8D6CC")
    blend(im, chalk[..., 0] * dust * .85, "DEDCD0")
    return im


def observatorio_chalkboard_2():
    """What the slate shows from the third chapter on: a flying machine. The strokes were read off 1997's slanted picture."""
    import cv2
    w, h = 1610, 1000
    im = ground(w, h, "191817", "141312") + (noise(w, h, 500, 4, (2, 1)) - .5)[..., None] * 14
    im += np.clip(noise(w, h, 120, 9, (5, 1)) - .62, 0, 1)[..., None] * 45
    chalk = np.zeros((h, w, 3), "f")

    def line(points, k=.0055):
        stroke(chalk, [((x - 820) / 662, (y - .5 * (x - 820) + 86) / 526) for x, y in points], k, (1, 1, 1), 1.2, 12)
    line([(945, 262), (900, 268), (862, 280), (856, 310), (880, 350), (930, 382), (990, 415), (1042, 435)])        # nose
    line([(1042, 392), (1042, 435), (1062, 490), (1100, 545), (1160, 580), (1220, 603), (1275, 600), (1300, 575), (1290, 540)])   # belly
    line([(945, 262), (940, 212), (985, 188), (1020, 215), (1050, 250), (1080, 285), (1140, 290), (1200, 315), (1262, 358)])       # canopy and back
    line([(945, 215), (975, 240), (1010, 232)])
    line([(975, 240), (978, 285)])
    line([(1002, 250), (1005, 300), (1025, 335), (1060, 350), (1055, 300), (1020, 258), (1002, 250)])            # windows
    line([(1118, 290), (1118, 365), (1092, 350), (1085, 335)])
    line([(1050, 232), (1100, 170)])                                                                             # aerial
    line([(1092, 172), (1100, 162), (1110, 170), (1101, 180), (1092, 172)])
    for x, y in ((1163, 375), (1225, 408)):                                                                      # portholes
        line([(x - 16, y - 12), (x + 4, y - 16), (x + 18, y + 6), (x + 2, y + 16), (x - 15, y + 4), (x - 16, y - 12)])
    line([(1262, 358), (1268, 295), (1300, 285), (1350, 310), (1388, 350), (1392, 420), (1380, 470), (1330, 445), (1270, 398), (1262, 358)])   # fin
    line([(1310, 430), (1312, 485), (1280, 480)])
    line([(1312, 455), (1375, 492), (1392, 520), (1370, 560)], .008)
    line([(1240, 520), (1265, 548), (1290, 555)], .008)
    line([(1300, 500), (1305, 525)])
    line([(905, 325), (935, 345), (930, 362)])
    rng = np.random.default_rng(5)                                                                               # notes
    for x0, y0, n in ((850, 408, 9), (1335, 655, 6), (1080, 128, 4), (920, 35, 3), (1400, 690, 3)):
        for i in range(n):
            x, y = x0 + 19 * i, y0 + 9.5 * i
            line([(x, y), (x + 4, y - rng.uniform(3, 9)), (x + 8, y + rng.uniform(0, 8)), (x + 13, y + 5)], .003)
    dust = np.clip((noise(w, h, 4, 5, octaves=2) - .27) * 5, 0, 1)
    blend(im, cv2.GaussianBlur(chalk[..., 0], (0, 0), 14) * .13, "D8D6CC")
    blend(im, chalk[..., 0] * dust * .8, "DEDCD0")
    return im


def canal_seal(frame=0):
    """Sendell's sign under the lift of room 17, sprites 190 to 193, read off the 1997 drawing: a black S, heavy where
    it turns, round a dark ball, over two rings and a sheet of pale blue light that trembles from frame to frame."""
    import cv2
    n = 1200
    turn = 2 * np.pi * frame / 4
    a, b, c, d = (noise(n, n, s, k, stretch=(1, 2)) - .5 for s, k in ((330, 5), (330, 6), (120, 7), (120, 8)))
    light = np.clip(.5 + 2.6 * (a * np.cos(turn) + b * np.sin(turn)) + 1.3 * (c * np.cos(turn) + d * np.sin(turn)), 0, 1)
    im = np.empty((n, n, 3), "f")
    im[:] = rgb("A6CDEB")
    blend(im, light * 1.15, "74EEF6")
    blend(im, np.clip((light - .8) * 4, 0, .7), "E4F6FF")
    y, x = np.mgrid[:n, :n].astype("f") / n
    far = np.clip((.62 - x - y) * 3.2, 0, 1)                                 # the far corner lies in the wall's shade
    blend(im, far * .88, "6B675F")

    def on_plate(points):
        """From the 1997 picture, 800 pixels wide, to the plate."""
        return [(((X - 402) / 396 + (Y - 12) / 184) / 2, ((Y - 12) / 184 - (X - 402) / 396) / 2) for X, Y in points]
    r = np.hypot(x - .5, y - .485)

    def ring(outer, inner, colour, soft=300):
        blend(im, np.clip((outer - r) * soft, 0, 1) * np.clip((r - inner) * soft, 0, 1), colour)
    ring(.322, .262, "7B6A66", 60)
    ring(.312, .272, "1B181C")
    s = [(712, 186), (668, 176), (628, 140), (585, 105), (520, 76), (440, 66), (385, 74), (356, 100), (368, 140),
         (412, 186),
         (456, 232), (486, 268), (466, 304), (410, 320), (330, 312), (255, 284), (190, 246), (150, 216), (104, 206)]
    wide = [.012, .055, .062, .052, .05, .08, .115, .135, .13, .2, .13, .135, .115, .08, .05, .052, .062, .055, .012]
    path = curve(on_plate(s), 24)
    w = np.interp(np.linspace(0, len(s) - 1, len(path)), range(len(s)), wide)
    m = np.zeros((n, n), np.uint8)
    for (u, v), k in zip(path, w):
        cv2.circle(m, (round(float(u) * n * 16), round(float(v) * n * 16)), round(float(k) * n * 8), 255, -1, cv2.LINE_AA, 4)
    for horn in ([(186, 132), (104, 206), (200, 262), (215, 180)], [(622, 132), (712, 186), (628, 236), (612, 180)]):
        q = np.round(np.array(on_plate(horn)) * n).astype(np.int32)
        cv2.fillPoly(m, [q], 255, cv2.LINE_AA)
    clear = (r < .385) & (r > .2)                                           # the horns stop at the outer ring
    ball = np.zeros_like(m)
    for (u, v), k in zip(path, w):
        if np.hypot(u - .5, v - .485) < .385:
            cv2.circle(ball, (round(float(u) * n), round(float(v) * n)), round(float(k) * n / 2), 255, -1, cv2.LINE_AA)
    m = np.where(clear, ball, m)
    blend(im, cv2.GaussianBlur(m, (0, 0), 9) / 255. * .55, "4E4347")
    blend(im, cv2.GaussianBlur(m, (0, 0), 1.4) / 255., "1C191E")
    blend(im, np.clip((.2 - r) * 250, 0, 1), "1F1C20")                        # the ball, lit from below
    blend(im, np.clip((.2 - r) * 60, 0, 1) * np.clip((x + y - .99) * 3.4, 0, .75) * (m < 255), "77655F")
    return im


def canal_plate():
    """The blue enamel sign of blocks 141 and 142, with writing too small to read."""
    w, h = 1400, 1000
    im = ground(w, h, "1B5A80", "143F60") + (noise(w, h, 300, 3) - .5)[..., None] * 18
    for k, c in ((.035, "C9DCE4"), (.058, "7FA9BE")):
        q, z = k * h / w, .07
        stroke_path = [(q + z, k), (1 - q - z, k), (1 - q, k + z), (1 - q, 1 - k - z), (1 - q - z, 1 - k), (q + z, 1 - k), (q, 1 - k - z), (q, k + z), (q + z, k)]
        for a, b in zip(stroke_path, stroke_path[1:]):
            stroke(im, [a, b], .006 if k < .05 else .003, c, 1)
    white = "E6EEF0"
    for g in ([[(.33, .16), (.33, .30), (.385, .30)]], [[(.42, .16), (.42, .30), (.465, .30), (.475, .265), (.45, .23), (.42, .23)], [(.42, .16), (.455, .16), (.465, .195), (.45, .23)]],
              [[(.505, .30), (.535, .16), (.565, .30)], [(.515, .255), (.555, .255)]], [[(.62, .16), (.62, .30)]], [[(.655, .16), (.655, .30)]]):
        for line in g:
            for a, b in zip(line, line[1:]):
                stroke(im, [a, b], .012, white, 1)
    rng = np.random.default_rng(7)
    for j in range(4):
        x, y, end = .13, .43 + .125 * j, (.87, .85, .88, .58)[j]
        while x < end:
            for _ in range(rng.integers(3, 8)):
                if x > end:
                    break
                stroke(im, [(x, y), (x + .006, y - rng.uniform(.02, .045)), (x + .012, y + rng.uniform(-.01, .01))], .0045, "BBD3DE", 1, 6)
                x += .017
            x += .02
    return im


def ball(im, cx, cy, r, colour, soft=.02):
    """A sphere's mask, and its coordinates from -1 to 1 for the paint. Radius in the picture's height."""
    h, w = im.shape[:2]
    y, x = np.mgrid[:h, :w].astype("f")
    x, y = (x / h - cx * w / h) / r, (y / h - cy) / r
    d = np.hypot(x, y)
    m = np.clip((1 - d) / soft, 0, 1)
    if colour is not None:
        blend(im, m, colour)
    return m, x, y, d


def escuela_planet():
    import cv2
    w, h = 1600, 1280
    im = ground(w, h, "0B0C10", "101013")
    haze = noise(w, h, 420, 3, (2, 1))
    blend(im, np.clip((haze - .5) * 2, 0, .5), "1C2A34")
    rng = np.random.default_rng(8)
    for _ in range(260):
        x, y, r = rng.random(), rng.random(), rng.uniform(.0006, .0021)
        cv2.circle(im, (int(x * w), int(y * h)), max(1, round(r * h)), rgb(("D8D8E4", "A9C2D8", "D8B9A8")[rng.integers(3)]), -1, cv2.LINE_AA)
    # The planet: a pale teal shell of air round a deep blue sea, with a few lands and clouds.
    m, x, y, d = ball(im, .575, .53, .385, None, .03)
    ring = noise(w, h, 90, 5, (1.6, 1))
    blend(im, np.clip((1.12 - d) / .12, 0, 1) * .45, "3B6670")
    blend(im, m, "6E98A0")
    blend(im, m * np.clip((ring - .5) * 4, 0, .7), "9DBFC2")
    blend(im, m * np.clip((.42 - ring) * 5, 0, .6), "4A7480")
    sea = np.clip((.70 + .20 * (noise(w, h, 150, 6) - .5) * 2 - np.hypot(x - .06, y - .09)) / .05, 0, 1)
    blend(im, sea, "121C4E")
    blend(im, sea * np.clip((noise(w, h, 200, 7) - .55) * 4, 0, .8), "21407A")
    land = noise(w, h, 130, 21)
    blend(im, sea * np.clip((land - .69) * 14, 0, 1), "8FB4B4")
    blend(im, sea * np.clip((noise(w, h, 90, 33) - .77) * 14, 0, 1), "A8735C")
    poly(im, curve([(.44, .77), (.50, .72), (.555, .75), (.56, .80), (.52, .84), (.46, .82), (.44, .77)]), "C08A66", 5)
    blend(im, m * np.clip(.15 + (.62 * x + .55 * y) * .75, 0, .72), "05070F")
    blend(im, m * np.clip((d - .86) / .14, 0, 1) * np.clip(-.3 - .7 * (.6 * x + .8 * y), 0, 1), "C9ECEE")
    for cx, cy in ((.83, .03), (.21, .995)):
        g = ball(im, cx, cy, .16, None, 1)
        blend(im, np.exp(-np.maximum(g[3] - 1, 0) * 3.2) * .55 * (g[3] > .9), "D98A3A")
        s, *_, e = ball(im, cx, cy, .165, "F3B257", .07)
        blend(im, s * np.clip(1.25 - e * 1.1, 0, 1), "FFF0B8")
    return oil(im, 4, .25, 3)


# ---------------------------------------------------------------- portraits

def bust(path):
    """Twinsen's finished head and neck, without the jumper: triangles, normals, colours."""
    sys.path.insert(0, str(HERE.parent))
    import poses
    parts, _ = poses.posed(f"0={ROOT / 'remaster-work/art/twinsen/body_000.glb'},rest,0")
    v, n, _, uv, im = parts[0]
    # The jumper is the only thing below the jaw that is not skin.
    at = np.clip((uv * (im.shape[1], im.shape[0])).astype(int), 0, im.shape[0] - 1)
    c = im[at[:, 1], at[:, 0], :3].astype(float).reshape(-1, 3, 3).mean(1)
    y = v[:, 1].reshape(-1, 3).mean(1)
    keep = np.repeat((y > 1075) | ((y > 960) & (c[:, 0] > c[:, 2] + 45)), 3)
    np.savez(path, v=v[keep], n=n[keep], uv=uv[keep], im=im)


def render(names, out, draft):
    import bpy
    from mathutils import Vector
    head = np.load(Path(out) / "head.npz")

    def linear(h):
        return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in rgb(h)) + (1,)

    def material(h, rough=.6, **more):
        m = bpy.data.materials.new("m")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = linear(h)
        b.inputs["Roughness"].default_value = rough
        for k, value in more.items():
            b.inputs[k.replace("_", " ")].default_value = value
        return m

    def link(me, mat, name="o"):
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        if mat:
            me.materials.append(mat)
        return o

    def flesh(balls, mat, voxel=.03, smooth=6):
        """Balls (x, y, z, radius) and tubes ((x, y, z, r), (x, y, z, r), ...), melted into one skin. y is up, z towards us."""
        import bmesh
        bm = bmesh.new()
        spheres = []
        for b in balls:
            if isinstance(b[0], (tuple, list)):
                p = curve(b, 14)
                spheres += [tuple(q) for q in p]
            else:
                spheres.append(b)
        for x, y, z, r in spheres:
            r = r if isinstance(r, (tuple, list)) else (r, r, r)
            made = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)["verts"]
            for q in made:
                q.co = Vector((x + q.co.x * r[0], -z + q.co.y * r[2], y + q.co.z * r[1]))
        me = bpy.data.meshes.new("flesh")
        bm.to_mesh(me)
        o = link(me, mat)
        r = o.modifiers.new("r", "REMESH")
        r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
        s = o.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = .5, smooth
        return o

    def twinsen(turn, at, size, lean=0):
        """The head: size is a world unit's length here; its jaw's height comes to at."""
        me = bpy.data.meshes.new("head")
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        view = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        a, b = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        view = np.array([[a, -b, 0], [b, a, 0], [0, 0, 1]]) @ view
        v, n = (head["v"] - (0, 1040, 0)) @ view.T * size, head["n"] @ view.T
        me.from_pydata(np.stack([v[:, 0] + at[0], at[2] * 0 - v[:, 2] - at[2], v[:, 1] + at[1]], 1).tolist(), [],
                       np.arange(len(v)).reshape(-1, 3).tolist())
        me.shade_smooth()
        me.normals_split_custom_set(np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1).tolist())
        me.uv_layers.new().data.foreach_set("uv", (head["uv"] * (1, -1) + (0, 1)).astype("f").ravel())
        m = material("FFFFFF", .55)
        t = m.node_tree
        tex = t.nodes.new("ShaderNodeTexImage")
        im = head["im"]
        tex.image = bpy.data.images.new("t", im.shape[1], im.shape[0])
        tex.image.pixels.foreach_set((im[::-1] / 255).astype("f").ravel())
        tex.image.update()
        t.links.new(tex.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])
        link(me, m)

    def medallion(x, y, z, r):
        gold = material("C9952F", .3, Metallic=.8)
        flesh([(x, y, z, (r, r, .25 * r))], gold, .012, 1)
        for i in range(24):
            a = math.tau * i / 24
            flesh([(x + .82 * r * math.cos(a), y + .82 * r * math.sin(a), z + .2 * r, .1 * r)], gold, .008, 0) if i % 3 == 0 else None

    def light(at, energy, size, colour="FFFFFF"):
        la = bpy.data.lights.new("l", "AREA")
        la.energy, la.size, la.color = energy, size, linear(colour)[:3]
        o = bpy.data.objects.new("l", la)
        o.location = (at[0], -at[2], at[1])
        o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(o)

    def tunic(cloth, wide=1.0, turn=0):
        """A wide shawl of a tunic that falls from the shoulders over both arms. Neck at the origin."""
        q = turn
        flesh([(0, -.95, 0, (.80, .95, .52)), (0, -.22, -.02, (.42, .26, .34)),
               ((-.30, -.22, 0, .22), (-.66 * wide, -.48, .05, .30), (-.92 * wide, -1.05, .12, .34), (-.78 * wide, -1.55, .34, .33)),
               ((.30, -.22, 0, .22), (.66 * wide, -.48, .05, .30), (.92 * wide, -1.05, .12, .34), (.78 * wide, -1.55, .34, .33)),
               (0, -1.7, .05, (1.05 * wide, .5, .6))], cloth, .03, 10)
        # Folds: raised cords of cloth from the neck outwards.
        for side in (-1, 1):
            for k in range(4):
                flesh([((side * (.12 + .06 * k) + q, -.20 - .03 * k, .33 - .05 * k, .03), (side * (.24 + .13 * k) + q, -.62, .50 - .06 * k, .045),
                        (side * (.26 + .19 * k) + q, -1.15, .56 - .09 * k, .04))], cloth, .022, 5)

    def cord(z=.0, colour="5A3A1E", drop=-.92, x=0):
        m = material(colour, .6)
        flesh([((x - .25, -.05, .30 + z, .022), (x - .20, -.42, .50 + z, .022), (x - .06, drop + .12, .60 + z, .022), (x, drop, .62 + z, .022),
                (x + .06, drop + .12, .60 + z, .022), (x + .20, -.42, .50 + z, .022), (x + .25, -.05, .30 + z, .022))], m, .012, 1)

    def museo_sitter():
        """The Mona Lisa, with Twinsen: the tunic's two great sleeves, the medallion, the folded hands."""
        tunic(material("0E6E86", .8), 1.02)
        cord(.06)
        medallion(0, -.98, .70, .15)
        twinsen(-9, (0, -.10, .02), .0050)
        skin = material("E9B48C", .55)
        for side in (-1, 1):
            flesh([((side * .62, -1.62, .74, .13), (side * .34, -1.60, .86, .125), (side * .10, -1.58 + .05 * side, .92 + .05 * side, .11))], skin, .018, 4)
            for k in range(4):
                y = -1.49 - .068 * k + .05 * side
                flesh([((side * .10, y, .96 + .06 * side, .042), (side * -.07, y - .01, .99 + .06 * side, .040), (side * -.21, y - .03, .93 + .06 * side, .034))], skin, .012, 2)
        light((-3, 3, 4), 420, 2, "FFE2B8")
        light((3, 1, 3), 60, 3, "A8C8E0")
        return (0, -.02, 3.75), .30

    def vecino_profile():
        """Twinsen turned three quarters to the right."""
        tunic(material("76B3B2", .8), .84)
        cord(.04, "7A4A28", x=.12)
        medallion(.12, -.98, .67, .15)
        twinsen(38, (0, -.10, .02), .0056)
        light((-3, 3, 4), 400, 2, "FFF0DC")
        light((4, 1, 2), 110, 3, "C8D0F0")
        return (.02, .30, 2.55), .4

    def museo_envoy():
        """Sendell: an egg of living glass, small dark eyes set low, on white."""
        rings, seg = [], 96
        # Half widths of the egg from the crown to the pointed chin.
        shape = curve([(0, 1.12), (.28, 1.06), (.53, .80), (.68, .38), (.72, -.04), (.64, -.42), (.46, -.78), (.24, -1.08), (.09, -1.24), (0, -1.28)], 10)
        verts = [(r * math.cos(math.tau * k / seg), .82 * r * math.sin(math.tau * k / seg), y) for r, y in shape for k in range(seg)]
        faces = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(shape) - 1) for k in range(seg)]
        me = bpy.data.meshes.new("egg")
        me.from_pydata(verts, [], faces)
        me.shade_smooth()
        m = material("5E97A8", .16, Coat_Weight=.7)
        t = m.node_tree
        b = t.nodes["Principled BSDF"]
        # Light gathers inside, on the side it comes from, as in blue glass.
        geo, sep, ramp = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeValToRGB")
        sep.operation = "DOT_PRODUCT"
        sep.inputs[1].default_value = Vector((-.50, -.80, .30)).normalized()
        t.links.new(geo.outputs["Normal"], sep.inputs[0])
        t.links.new(sep.outputs["Value"], ramp.inputs[0])
        r = ramp.color_ramp
        r.elements[0].position, r.elements[0].color = .05, linear("2C4A54")
        r.elements[1].position, r.elements[1].color = 1, linear("A9D2EE")
        for p, h in ((.45, "557F88"), (.72, "6FA3B4"), (.88, "7DB6DF")):
            r.elements.new(p).color = linear(h)
        t.links.new(ramp.outputs[0], b.inputs["Base Color"])
        t.links.new(ramp.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .16
        link(me, m)
        for s in (-1, 1):
            flesh([(.12 + s * .27, -.34, .50 - .05 * s, (.125, .115, .09))], material("5E4A66", .3), .012, 2)
            flesh([(.12 + s * .27, -.34, .58 - .05 * s, (.065, .078, .035))], material("0D0A12", .08, Coat_Weight=1), .008, 1)
        light((-3, 3, 3.2), 150, 1.2)
        return (0, -.07, 2.5), .55

    def museo_caretaker():
        """A Groboclone on guard: a great orange elephant's head, trunk to the left, a heavy gun across the belly."""
        orange = material("DE8F4C", .6)
        dark = material("B26B45", .65)
        gun, steel = material("6C6078", .38, Metallic=.35), material("3A3644", .35, Metallic=.5)
        # Trunk of a body, head, trunk swung forward and to the left.
        flesh([(.10, -1.05, 0, (.74, .86, .60)), (.0, -.40, .02, (.50, .38, .42))], dark, .03, 8)
        flesh([(-.06, .52, .22, (.50, .54, .48)), (-.08, .26, .30, (.44, .36, .42)),
               ((-.14, .22, .62, .25), (-.32, -.06, .82, .205), (-.52, -.34, .86, .165), (-.78, -.46, .82, .135), (-1.0, -.36, .80, .115))], orange, .03, 7)
        for k in range(7):      # wrinkles
            q = k / 6
            x, y, r = -.22 - .56 * q, .10 - .56 * min(1, 1.25 * q), .222 - .075 * q
            flesh([(x, y, .80 + .05 * math.sin(math.pi * q), (r * .55, r * .16, r * .98))], dark, .016, 3)
        grey = material("7C6E80", .75)
        for s, x, z in ((1, .72, -.05), (-1, -.66, -.20)):
            flesh([(x, .56, z, (.44, .52, .07)), (x + s * .18, .34, z, (.30, .36, .07))], grey, .025, 8)
            flesh([(x, .54, z + .05, (.30, .37, .05))], material("9A8A92", .8), .025, 8)
        for s in (-1, 1):       # white sloping eyes under a heavy brow, tusks
            flesh([(-.08 + s * .23, .50, .62, (.115, .13, .07))], material("F2EFE4", .3), .012, 2)
            flesh([(-.10 + s * .21, .47, .685, (.034, .045, .025))], material("101010", .2), .008, 0)
            flesh([((-.08 + s * .06, .56, .68, .045), (-.08 + s * .23, .64, .66, .055), (-.08 + s * .38, .72, .54, .04))], dark, .014, 3)
            flesh([((-.10 + s * .25, .10, .66, .06), (-.12 + s * .31, -.12, .80, .045), (-.14 + s * .29, -.28, .92, .012))], material("EFE6CF", .3), .012, 2)
        # The gun: from the lower left hand up over the right shoulder.
        a, b = np.array([-.52, -1.22, .82]), np.array([1.10, .30, .50])

        def along(t, up=0.0):
            p = a + (b - a) * t
            return p[0] - .68 * up, p[1] + .73 * up, p[2]
        flesh([(*along(-.16), .13), (*along(.02), .165), (*along(.24), .19), (*along(.46), .165)] and
              [tuple((*along(t), r) for t, r in ((-.16, .13), (.02, .165), (.24, .19), (.46, .165)))], gun, .022, 3)
        flesh([tuple((*along(t), r) for t, r in ((.46, .10), (.72, .095), (1.02, .095)))], steel, .02, 2)
        flesh([tuple((*along(t), r) for t, r in ((.96, .15), (1.02, .16), (1.10, .15)))], gun, .02, 2)
        flesh([tuple((*along(t, .23), .055) for t in (.10, .28, .44))], steel, .016, 2)
        for t in (.0, .14, .36, .50):
            flesh([tuple((*along(t + d), .20) for d in (-.012, 0, .012))], steel, .018, 1)
        # Arms: one hand under the barrel, one at the grip.
        flesh([((.62, -.46, .14, .23), (.86, -.86, .42, .20), (.72, -.92, .80, .16), (.52, -.62, .92, .15))], orange, .028, 6)
        flesh([((-.56, -.46, .10, .23), (-.90, -.86, .34, .20), (-.80, -1.20, .72, .165), (-.50, -1.22, .98, .15))], orange, .028, 6)
        for k in range(3):
            flesh([((.40 + .10 * k, -.70 + .10 * k, 1.03, .06), (.31 + .10 * k, -.52 + .10 * k, .98, .055))], orange, .016, 3)
            flesh([((-.60 + .11 * k, -1.30 + .08 * k, 1.05, .06), (-.68 + .11 * k, -1.10 + .08 * k, 1.03, .055))], orange, .016, 3)
        flesh([((-.62, -.24, .36, .05), (-.10, -.62, .62, .05), (.46, -1.10, .62, .05), (.80, -1.40, .40, .05))], material("4A3428", .6), .018, 3)
        light((-3.4, 3, 3.6), 470, 1.4, "FFE6B0")
        light((3, 0, 3), 60, 3, "80C8D8")
        return (.02, -.28, 2.95), .22

    def poster_bu():
        """The Temple of Bu: rows of pale columns under a dark ceiling, seen from above one corner."""
        pale, mauve, floor = material("7FC0C0", .5), material("6A5A70", .7), material("4C5F66", .5)
        import bmesh

        def box(x0, y0, z0, x1, y1, z1, mat):
            bm = bmesh.new()
            for q in bmesh.ops.create_cube(bm, size=1)["verts"]:
                q.co = Vector(((x0 + x1) / 2 + q.co.x * (x1 - x0), -(z0 + z1) / 2 + q.co.y * (z1 - z0), (y0 + y1) / 2 + q.co.z * (y1 - y0)))
            me = bpy.data.meshes.new("b")
            bm.to_mesh(me)
            o = link(me, mat)
            o.modifiers.new("b", "BEVEL").width = .02
        for i in range(-9, 12):
            for j in range(-9, 14):
                box(i, -.2, j, i + .97, 0, j + .97, floor if (i + j) % 2 else mauve)
        for i in range(-4, 4):
            for j in (-3, 1):
                x, z = 2 * i + .5, j + .5
                flesh([((x, .1, z, .27), (x, 1.5, z, .24), (x, 2.9, z, .22))], pale, .04, 3)
                box(x - .42, 0, z - .42, x + .42, .22, z + .42, mauve)
                box(x - .36, 2.75, z - .36, x + .36, 3.02, z + .36, pale)
            box(2 * i - .5, 0, -5.4, 2 * i + 1.5, 3.0, -5, mauve if i % 2 else floor)
        box(-9, 3.0, -5.4, 9, 3.35, -2, material("2F5058", .8))
        box(-9, 3.0, .9, 9, 3.3, 2.1, material("2F5058", .8))
        for x, z in ((.2, 3.6), (2.2, 3.0), (3.4, 1.9 + .6)):
            box(x, 0, z, x + .95, .34, z + .55, material("F2EEE2", .5))
        light((-5, 9, 9), 1500, 3, "D8F0F0")
        light((6, 4, 8), 500, 4, "C8A8C0")
        return None, .10

    for name in names:
        w, h = SCENES[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        view, sky = locals()[name]()
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.type = "ORTHO"
        if view:
            cam.location, cam.rotation_euler, cam.data.ortho_scale = (view[0], -12, view[1]), (math.pi / 2, 0, 0), view[2] * max(1, h / w)
            cam.data.ortho_scale = view[2]
        else:
            cam.location = (-9, -13, 11)
            cam.rotation_euler = (Vector((1.3, -2.1, .9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            cam.data.ortho_scale = 9.2
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        back = sc.world.node_tree.nodes["Background"]
        back.inputs[0].default_value, back.inputs[1].default_value = (.75, .85, 1, 1), sky
        r = sc.render
        r.engine, r.film_transparent, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", True, 16 if draft else 96, True
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 50 if draft else 100
        r.filepath = str(Path(out) / (name + ".png"))
        sc.view_settings.view_transform = "Standard"
        bpy.ops.render.render(write_still=True)


def backdrop(name, w, h):
    """What stands behind a portrait."""
    if name == "museo_envoy":
        return ground(w, h, "EDEEE8", "DEDFD8") + (noise(w, h, 200, 2) - .5)[..., None] * 10
    if name == "vecino_profile":
        im = ground(w, h, "B4A9C4", "C9C2CF")
        blend(im, np.clip((noise(w, h, 300, 3) - .5) * 2, 0, .5), "D6D2D8")
        return im
    if name == "poster_bu":
        return ground(w, h, "14262E", "2B4A52")
    if name == "museo_caretaker":
        im = ground(w, h, "35B0B4", "2A9CA6")
        for a, b, col in ((.30, .20, "6F7C90"), (.62, .08, "5AC4CE"), (.05, .09, "4FC0CA")):
            poly(im, [(.25, 1.0), (1, a), (1, a + b), (.45, 1.0)], col, 14)
        return im
    # The Mona Lisa's country: pale evening sky, dark woods, a road and a bridge.
    im = ground(w, h, "8E9C70", "C9A98A")
    blend(im, np.clip((noise(w, h, 300, 4, (2, 1)) - .45) * 3, 0, .8), "D2A58C")
    poly(im, curve([(0, .30), (.12, .22), (.22, .27), (.34, .24), (.66, .20), (.80, .25), (.92, .17), (1, .22)]).tolist() + [(1, 1), (0, 1)], "5D7560", 8)
    poly(im, curve([(0, .36), (.2, .32), (.5, .35), (.8, .30), (1, .34)]).tolist() + [(1, 1), (0, 1)], "24452F", 6)
    blend(im, np.clip((noise(w, h, 90, 6) - .52) * 5, 0, .8) * (np.linspace(0, 1, h) > .36)[:, None], "16301F")
    poly(im, [(0, .66), (1, .66), (1, 1), (0, 1)], "17110D", 24)
    return im


def refectorio_lesson():
    """Two chalked lines under a word in Twinsun's angular script, after room 27's board."""
    w, h = 1600, 1000
    im = ground(w, h, "141113", "0E0C0E") + (noise(w, h, 400, 3, (2, 1)) - .5)[..., None] * 9
    chalk = np.zeros((h, w, 3), "f")

    def line(points, k=.0085):
        stroke(chalk, points, k, (1, 1, 1), 1.5)
    word = [[(0, .35), (.5, .1), (1, 0)], [(.55, 0), (.35, 1)], [(.05, 1), (.6, .55), (1, .9)]], \
        [[(0, .15), (.9, .05), (.45, .5), (.95, .55), (.3, 1)]], \
        [[(.1, 0), (.1, 1)], [(.1, .1), (.8, .05), (.75, .5), (.1, .55)], [(.45, .55), (.95, 1)]], \
        [[(.1, .1), (.05, .85), (.85, .95), (.9, .05)], [(.45, .2), (.5, .9)]], \
        [[(0, .9), (.5, 0), (1, .95)], [(.2, .5), (.85, .45)], [(.5, .5), (.45, 1.1)]], \
        [[(.05, .2), (.9, .2)], [(.1, .55), (.85, .6)], [(.5, 0), (.4, .95), (.95, .95)]], \
        [[(.3, .3), (.35, 1)], [(.75, .1), (.7, .2)]], \
        [[(.5, 0), (.45, .7)], [(0, .35), (1, .3)], [(.05, 1), (.45, .6), (1, 1.05)]]
    for i, glyph in enumerate(word):
        for part in glyph:
            line([(.16+.088*i+.07*x, .235+.17*y+.012*(i % 3)) for x, y in part])
    line([(.23, .545), (.42, .54), (.69, .55)], .007)
    line([(.16, .635), (.50, .64), (.91, .63)], .008)
    dust = np.clip((noise(w, h, 4, 5, octaves=2) - .27) * 5, 0, 1)
    import cv2
    blend(im, cv2.GaussianBlur(chalk[..., 0], (0, 0), 14) * .10, "C9C6BC")
    blend(im, chalk[..., 0] * dust * .75, "CFCBBF")
    return im


def base_screen():
    """The dead tube in room 31's wall: a hazy glint, two slanting reflections and scratches on green glass."""
    import cv2
    w, h = 1250, 1100
    im = ground(w, h, "3A5558", "022E2C")
    y, x = np.mgrid[0:h, 0:w].astype("f") / h
    blend(im, np.clip(1 - np.minimum(x, w / h - x) * 6, 0, 1) * .85, "022A29")
    for k, wide, strong in ((.44, .15, .55), (.68, .05, .35), (.79, .09, .3)):
        d = np.abs(x - (k + .22 * (1 - y))) / wide
        blend(im, np.clip((1 - d) * 5, 0, 1) * strong, "5F8386")
    blend(im, np.clip((noise(w, h, 90, 5, (1, 3)) - .5) * 4, 0, 1) * .3, "17262C")
    rnd = np.random.default_rng(31)
    marks = np.zeros((h, w, 3), "f")
    for _ in range(46):
        a, b, n = rnd.uniform(.60, .97), rnd.uniform(.05, .85), rnd.uniform(.03, .13)
        stroke(marks, [(a, b), (a + rnd.uniform(-.012, .012), b + n)], rnd.uniform(.001, .0022), (1, 1, 1), 1)
    blend(im, marks[..., 0] * .55, "93A8A2")
    marks[:] = 0
    for _ in range(12):
        a, b = rnd.uniform(.04, .16), rnd.uniform(.72, .93)
        stroke(marks, [(a, b), (a, b + rnd.uniform(.01, .04))], .002, (1, 1, 1), 1)
    blend(im, marks[..., 0] * .7, "8A8450")
    glint = np.exp(-((x - .24) ** 2 / .009 + (y - .20) ** 2 / .014))
    blend(im, cv2.GaussianBlur(glint, (0, 0), 9) * .75, "B7A898")
    blend(im, np.exp(-((x - .24) ** 2 + (y - .20) ** 2) / .0009) * .8, "F2EEE2")
    return im


def base2_officer():
    """Room 13's portrait: a stiff little officer in a black hat and a buttoned greatcoat, on sea green."""
    import cv2
    w, h = 960, 1320
    im = ground(w, h, "43937C", "2F7B67")
    blend(im, np.clip((noise(w, h, 260, 3) - .45) * 2, 0, 1) * .25, "26695A")

    def shape(points, colour, soft=2.5):
        poly(im, curve([*points, points[0]]), colour, soft)

    def shade(points, colour, strength, soft):
        m = np.zeros((h, w, 3), "f")
        poly(m, curve([*points, points[0]]), (1, 1, 1), soft)
        blend(im, m[..., 0] * strength, colour)
    shade([(.42, .93), (.72, .9), (.86, .95), (.5, .985)], "1C5244", .7, 26)
    # The far arm, the skirt of the coat, the near arm.
    shape([(.27, .46), (.21, .5), (.22, .62), (.25, .74), (.31, .74), (.32, .55)], "1C1416")
    shape([(.32, .415), (.25, .47), (.29, .62), (.31, .80), (.37, .92), (.50, .955), (.62, .93),
           (.655, .80), (.66, .60), (.71, .47), (.60, .415), (.46, .43)], "2E2226")
    shade([(.33, .46), (.42, .46), (.44, .70), (.47, .92), (.40, .90), (.34, .72)], "57454A", .75, 20)
    shade([(.56, .48), (.68, .50), (.64, .75), (.60, .92), (.54, .93)], "150E11", .8, 18)
    shape([(.62, .43), (.73, .47), (.775, .60), (.765, .745), (.695, .75), (.68, .62)], "241A1D")
    shade([(.655, .47), (.70, .49), (.73, .60), (.725, .72), (.705, .72)], "4B3B3F", .7, 12)
    for x, y in ((.275, .755), (.728, .765)):
        shape([(x - .035, y - .004), (x + .036, y - .008), (x + .028, y + .036), (x - .02, y + .036)], "C99A72")
        stroke(im, [(x - .042, y - .012), (x + .042, y - .016)], .02, "B98A3C", 2)
    stroke(im, [(.462, .45), (.475, .68), (.505, .94)], .006, "140D10", 2)
    for i in range(3):
        for x in (.36, .57):
            u, v = x + .008 * i, .51 + .085 * i
            ball(im, u, v, .0165, "70501F", .2)
            ball(im, u - .004, v - .003, .0115, "CFA04C", .4)
            ball(im, u - .010, v - .007, .004, "F6E0A4", .6)
    # The long pale face, turned a little to his right, over a high collar.
    shape([(.345, .22), (.60, .22), (.60, .33), (.565, .405), (.485, .445), (.41, .415), (.36, .34)], "D9AC84")
    shade([(.52, .25), (.60, .25), (.59, .35), (.54, .42), (.49, .435), (.53, .35)], "8F6348", .8, 12)
    shade([(.37, .25), (.43, .25), (.44, .34), (.42, .385), (.38, .33)], "F1CDA6", .7, 12)
    shape([(.31, .43), (.36, .40), (.47, .455), (.58, .395), (.65, .43), (.60, .475), (.47, .49), (.36, .475)], "181113")
    shade([(.35, .425), (.46, .47), (.58, .425), (.47, .475)], "4A3A3E", .8, 5)
    for x, y in ((.40, .288), (.515, .292)):
        shade([(x - .045, y - .012), (x + .045, y - .012), (x + .03, y + .016), (x - .03, y + .016)], "5B3A2C", .8, 6)
        ball(im, x, y, .0085, "0E0A0A", .3)
        ball(im, x - .004, y - .004, .0024, "E8E0D0", .5)
    stroke(im, [(.445, .275), (.428, .33), (.418, .347), (.448, .354)], .009, "A3714F", 3)
    stroke(im, [(.415, .384), (.45, .378), (.492, .386)], .009, "7A3D31", 2.5)
    # The hat: a tall crown folded back, the brim down over the brow.
    shape([(.30, .185), (.32, .09), (.40, .038), (.50, .045), (.60, .10), (.66, .20), (.60, .245), (.44, .235)], "120E10")
    shade([(.34, .16), (.36, .09), (.42, .06), (.45, .08), (.41, .17)], "493F42", .8, 14)
    shape([(.13, .185), (.22, .19), (.34, .205), (.50, .235), (.66, .24), (.84, .222), (.87, .236), (.72, .276),
           (.54, .278), (.36, .25), (.22, .225)], "0B0809")
    stroke(im, [(.15, .19), (.33, .211), (.51, .242), (.68, .246), (.84, .228)], .007, "5A4D4F", 2.5)
    ball(im, .345, .128, .015, "8E5A2A", .2)
    ball(im, .340, .124, .008, "E3B45E", .5)
    im = cv2.GaussianBlur(im, (0, 0), 1.2)
    return oil(im, 5, .8, 13)


def alcoba2_quilt():
    """Room 79's bedspread: a dark petrol wave with two curling crests on pearl linen, the head of the bed at the left."""
    import cv2
    w, h = 1536, 1024
    im = ground(w, h, "E9E8E1", "D9DAD6")
    blend(im, np.clip((noise(w, h, 150, 3) - .5) * 2, 0, 1) * .35, "BFC9CB")
    rng = np.random.default_rng(79)

    def at(points):
        return [(.09 + .88 * x, .03 + .93 * y) for x, y in points]

    def spray(start, end, lean, count, length, colour):
        """Dry brush strokes combed out of an edge."""
        m = np.zeros((h, w), np.uint8)
        for t in rng.random(count):
            x, y = (a + (b - a) * t for a, b in zip(start, end))
            x, y = x + rng.normal(0, .02), y + rng.normal(0, .02)
            k = length * rng.uniform(.4, 1.1)
            path = curve(at([(x, y), (x + lean[0] * k * .5, y + lean[1] * k * .4), (x + lean[0] * k, y + lean[1] * k)]), 6)
            cv2.polylines(m, [np.round(path * (w, h) * 16).astype(np.int32)], False, 255,
                          max(1, round(rng.uniform(.0015, .005) * w)), cv2.LINE_AA, 4)
        blend(im, cv2.GaussianBlur(m, (0, 0), 1.2) / 255, colour)
    foam = "86B4BA"
    spray((.04, .22), (.33, .55), (.5, .6), 90, .16, foam)
    spray((.06, .66), (.22, .95), (.5, .7), 120, .2, foam)
    spray((.28, .76), (.5, 1), (.5, .7), 60, .14, foam)
    spray((.62, .3), (.86, .7), (.7, .6), 170, .22, foam)
    spray((.64, .75), (.72, 1), (.5, .5), 80, .2, foam)
    body = [(-.02, .36), (.06, .32), (.14, .36), (.24, .49), (.33, .56), (.375, .49), (.31, .38), (.22, .26), (.18, .14),
            (.25, .06), (.45, .02), (.7, .03), (.84, .1), (.91, .2), (.87, .29), (.79, .26), (.73, .15), (.67, .09),
            (.61, .06), (.60, .14), (.64, .18), (.59, .30), (.62, .42), (.73, .54), (.85, .69), (.79, .73), (.70, .70),
            (.65, .80), (.62, .97), (.51, .97), (.38, .86), (.27, .72), (.20, .58), (.15, .47), (.10, .42), (.115, .5),
            (.14, .57), (.10, .66), (.03, .67), (-.03, .58)]
    m = np.zeros((h, w, 3), "f")
    poly(m, curve(at([*body, body[0]])), (1, 1, 1), 2.5)
    m = m[..., 0]
    blend(im, m, "1F4A50")
    blend(im, m * np.clip((noise(w, h, 90, 4) - .48) * 4, 0, 1) * .8, "0C4640")
    blend(im, m * np.clip((noise(w, h, 40, 3) - .55) * 4, 0, 1) * .45, "4A727A")
    spray((.80, .12), (.90, .28), (.8, .6), 60, .12, "1F4A50")
    spray((.62, .42), (.84, .68), (.8, .5), 60, .13, "1F4A50")
    spray((.20, .20), (.36, .48), (.5, .7), 40, .10, "F4F3EC")
    spray((.61, .1), (.74, .22), (.6, .6), 24, .07, "F4F3EC")
    spray((.13, .46), (.30, .78), (.5, .8), 40, .12, "F4F3EC")
    return oil(im, 3, .25, 79)


def palacio_portrait():
    """Room 80's officer over both mantels: a long pale face under a sweeping black bicorne, on dusty blue-grey."""
    w, h = 1024, 1024
    im = ground(w, h, "8FA3AE", "6C8290")
    blend(im, np.clip((noise(w, h, 240, 3) - .45) * 2, 0, 1) * .35, "A9B9BF")

    def shape(points, colour, soft=2.5):
        poly(im, curve([*points, points[0]]), colour, soft)

    def shade(points, colour, strength, soft):
        m = np.zeros((h, w, 3), "f")
        poly(m, curve([*points, points[0]]), (1, 1, 1), soft)
        blend(im, m[..., 0] * strength, colour)
    # Shoulders, chest and the open collar.
    shape([(.08, 1.05), (.11, .86), (.24, .76), (.40, .71), (.60, .71), (.76, .77), (.89, .87), (.92, 1.05)], "26272E")
    shade([(.13, .92), (.24, .80), (.38, .76), (.36, .98), (.20, 1.02)], "4B4E59", .75, 26)
    shade([(.62, .78), (.76, .82), (.86, .94), (.80, 1.03), (.64, 1.02)], "121318", .8, 24)
    shape([(.385, .64), (.50, .68), (.615, .64), (.64, .735), (.51, .785), (.365, .735)], "14141A")
    shade([(.40, .67), (.47, .70), (.47, .76), (.39, .73)], "3C3E48", .8, 9)
    stroke(im, [(.375, .735), (.51, .787), (.635, .737)], .008, "A8843F", 2)
    stroke(im, [(.515, .79), (.525, .90), (.53, 1.04)], .006, "0D0D11", 2)
    for y in (.855, .965):
        ball(im, .475, y, .021, "6E511E", .2)
        ball(im, .470, y - .004, .015, "CFA04C", .4)
        ball(im, .463, y - .009, .005, "F6E0A4", .6)
    for x, y in ((.70, .865), (.70, .90)):
        ball(im, x, y, .019, "7E5E25", .2)
        ball(im, x - .004, y - .004, .013, "DDB257", .4)
    # The face, turned to the viewer's right.
    shape([(.395, .36), (.62, .36), (.625, .48), (.60, .585), (.545, .672), (.49, .665), (.425, .59), (.395, .48)], "DDBB9C")
    shade([(.395, .38), (.45, .40), (.455, .52), (.49, .64), (.44, .60), (.40, .50)], "95705A", .8, 14)
    shade([(.55, .42), (.60, .43), (.60, .52), (.565, .56), (.54, .50)], "F3DAC0", .8, 12)
    shade([(.39, .37), (.63, .37), (.625, .435), (.40, .435)], "4E3A34", .85, 12)
    stroke(im, [(.545, .42), (.572, .50), (.583, .525), (.548, .537)], .010, "A9795E", 3)
    shade([(.548, .43), (.565, .43), (.580, .515), (.558, .515)], "F7E3CC", .8, 5)
    for x in (.475, .585):
        stroke(im, [(x - .026, .452), (x, .446), (x + .024, .453)], .009, "2A1C1A", 3)
    stroke(im, [(.545, .557), (.50, .557), (.455, .578), (.435, .565)], .013, "1B1213", 2.5)
    stroke(im, [(.555, .557), (.585, .560), (.607, .575), (.620, .562)], .012, "1B1213", 2.5)
    stroke(im, [(.505, .590), (.545, .586), (.58, .590)], .009, "8D4A40", 3)
    shade([(.50, .625), (.565, .625), (.545, .655), (.51, .655)], "EFD0B3", .6, 7)
    # The bicorne, tips drooping to both sides.
    shape([(.13, .455), (.17, .36), (.27, .25), (.38, .15), (.51, .105), (.64, .145), (.75, .24), (.85, .345), (.90, .435),
           (.80, .425), (.66, .40), (.51, .39), (.36, .405), (.23, .445)], "121116")
    shade([(.24, .34), (.34, .22), (.46, .15), (.50, .19), (.40, .29), (.29, .38)], "464853", .75, 22)
    stroke(im, [(.15, .447), (.24, .425), (.37, .385), (.51, .37), (.66, .38), (.80, .405), (.885, .428)], .010, "3B3C46", 3)
    ball(im, .555, .255, .030, "6E511E", .2)
    ball(im, .550, .250, .022, "D9AE55", .4)
    ball(im, .541, .242, .008, "FBE9B4", .6)
    return oil(im, 5, .5, 80)


def santuario_edict():
    """Room 93: old parchment with a heading and close lines of an invented angular script."""
    import cv2
    rng = np.random.default_rng(93)
    w, h = 1030, 1000
    im = backdrop_noise(rng, w, h, (203, 192, 172), 16)
    def line(y, x0, x1, size, colour, thick):
        x = x0
        while x < x1:
            for _ in range(rng.integers(3, 9)):
                if x > x1:
                    break
                p = [(x + size*.6*u, y + size*v) for u, v in ((rng.random(), 0), (0, rng.random()), (1, .4+.6*rng.random()), (rng.random(), 1))]
                cv2.polylines(im, [np.int32([(a*16, b*16) for a, b in p])], False, colour, thick, cv2.LINE_AA, 4)
                x += size*.82
            x += size*.7
    line(70, 300, 720, 50, (74, 66, 62), 9)
    for k in range(12):
        line(165+62*k+(k//4)*18, 90 + (260 if k > 7 else 0), 930 - (330 if k == 11 else 40*rng.random()), 32, (92, 84, 78), 6)
    return im


def guarida_silhouette():
    """Room 101: a hunched dark figure with a crooked neck on a grey-green print."""
    import cv2
    rng = np.random.default_rng(101)
    w, h = 800, 1000
    im = backdrop_noise(rng, w, h, (128, 134, 112), 30)
    for _ in range(46):
        x, y = rng.integers(0, w), rng.integers(560, h)
        cv2.line(im, (int(x), int(y)), (int(x+rng.integers(60, 240)), int(y-rng.integers(0, 40))), (168, 172, 148), 5, cv2.LINE_AA)
    body = np.zeros((h, w), "f")
    cv2.ellipse(body, (520, 760), (270, 250), -18, 0, 360, 1, -1, cv2.LINE_AA)
    cv2.polylines(body, [np.int32([(420, 640), (320, 520), (300, 400), (360, 300), (450, 290)])], False, 1, 84, cv2.LINE_AA)
    cv2.ellipse(body, (440, 300), (110, 70), 12, 0, 360, 1, -1, cv2.LINE_AA)
    body = cv2.GaussianBlur(body, (0, 0), 7)[..., None]
    return im*(1-body) + np.float32((38, 38, 34))*body


def backdrop_noise(rng, w, h, colour, amount):
    import cv2
    v = sum(cv2.resize(rng.normal(size=(n, n)).astype("f"), (w, h), interpolation=cv2.INTER_CUBIC)/(1+k) for k, n in enumerate((5, 14, 60, 240)))
    return np.ascontiguousarray(np.float32(colour) + (v*amount*.5)[..., None])


def main():
    import cv2
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out", type=Path, default=TEX)
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    drawn = dict(santuario_edict=santuario_edict, guarida_silhouette=guarida_silhouette, alcoba2_quilt=alcoba2_quilt, palacio_portrait=palacio_portrait, poster_ferry=poster_ferry, carton_mark=carton_mark, paul_seascape=paul_seascape,
                 escuela_chalkboard=escuela_chalkboard, observatorio_chalkboard_2=observatorio_chalkboard_2, refectorio_lesson=refectorio_lesson, **{f"canal_seal_{i}": (lambda i=i: canal_seal(i)) for i in range(4)}, canal_plate=canal_plate, escuela_planet=escuela_planet, base_screen=base_screen, base2_officer=base2_officer)
    names = a.only or [*SCENES, *drawn]
    a.out.mkdir(parents=True, exist_ok=True)

    def save(name, im):
        cv2.imwrite(str(a.out / (name + ".png")), np.clip(im, 0, 255).astype(np.uint8)[..., ::-1])
    for name in names:
        if name in drawn:
            save(name, drawn[name]())
    names = [n for n in names if n in SCENES]
    if not names:
        return
    with tempfile.TemporaryDirectory() as d:
        bust(Path(d) / "head.npz")
        blender = next((ROOT / "remaster-work/deps/blender").glob("*/blender.exe"))
        log = subprocess.run([blender, "-b", "--factory-startup", "-P", HERE, "--", d, str(int(a.draft)), *names],
                             capture_output=True, text=True, errors="replace")
        for name in names:
            im = cv2.imread(str(Path(d) / (name + ".png")), cv2.IMREAD_UNCHANGED)
            if im is None:
                sys.exit(log.stdout[-1500:] + log.stderr[-3000:])
            w, h = SCENES[name]
            im = cv2.resize(im, (w, h), interpolation=cv2.INTER_CUBIC).astype("f")
            m = np.clip(im[..., 3:] / 255, 0, 1)
            im = backdrop(name, w, h) * (1 - m) + im[..., 2::-1] * m
            im = oil(im, 4 if name != "museo_envoy" else 3, .45, len(name))
            if name == "poster_bu":
                letters = [[(0, 0), (0, 1)], [(0, 0), (.25, .03), (.33, .22), (.22, .44), (0, .47)], [(0, .47), (.28, .50), (.38, .73), (.25, .97), (0, 1)],
                           [(.62, 0), (.62, .72), (.72, .97), (.90, .97), (1, .72), (1, 0)]]
                glyphs(im, letters, (.31, .80), (.36, .115), "27323C", .040)
                glyphs(im, letters, (.31, .80), (.36, .115), "E4E6DE", .026)
            save(name, im)


if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules:
        d, draft, *names = sys.argv[sys.argv.index("--") + 1:]
        render(names, d, int(draft))
    else:
        main()
