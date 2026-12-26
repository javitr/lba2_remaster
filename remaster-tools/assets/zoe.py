"""Zoé's shapes: smooth solids on the 1997 skeleton, as meshes with bone weights.

  py zoe.py     # writes art/zoe.npz, zoe_umbrella.npz and zoe_pram.npz
  py zoe.py zoe_pram       # only that one

Body 26 at rest, in its own units: y up, z forward, feet at 0, crown near 1232.
She expects a child, wears a red one-piece with straps that cross behind, green
slippers and one fair lock in a green band. Sections were read off the 1997 mesh;
face, hair and earrings follow the game's own portraits. See twinsen.py.
Body 27, whom we meet outdoors, is the same Zoé with a forearm up and an umbrella in that hand.
Bodies 203 and 204, at the end of the game, have the child in a pram, a short dress and bare legs. Their
origin is half way up instead of at the feet, so everything of hers is made as for body 26 and lowered.
"""
import sys
from functools import partial

import numpy as np

import pram
from figure import ball, blend, cut, join, loft, make, mirror, rigid, ring, sides, step, tube

LOWER = np.array((0, 166.5, 0))
GROUPS = 23             # with the umbrella two more: 23 its stick, 24 its cloth

ARM = [(112, 952, -62, 34), (142, 903, -65, 31), (156, 832, -68, 27), (165, 745, -68, 22.5), (183, 666, -67, 19.5), (199, 600, -66, 15.5)]
# The arm that holds the umbrella, and where the stick stands in its hand.
HELD = [(112, 952, -62, 34), (142, 903, -65, 31), (156, 832, -68, 27), (164, 768, -67, 23.5), (160, 737, -42, 22), (153, 726, 5, 19), (147, 719, 66, 15.5)]
STICK = np.array((133, 0, 99))
# Three solids that meet round at the lock's joints, as Twinsen's.
HAIR = [(0, 1196, -76, 20), (0, 1214, -100, 22), (0, 1230, -128, 42), (0, 1239, -167, 59)]
LOCK = [(0, 1239, -167, 57), (0, 1229, -204, 54), (0, 1205, -233, 45)]
TIP = [(0, 1205, -233, 43), (0, 1165, -254, 35), (0, 1118, -262, 20), (0, 1078, -252, 9), (0, 1056, -238, 2)]


# ---------------------------------------------------------------- the figure
def trunk(p, child=True):
    q = mirror(p)
    d = loft(p, [(455, 0, 6, 122, 98), (500, 0, 8, 148, 112), (545, 0, 6, 155, 117), (600, 0, 0, 142, 112), (655, 0, -10, 117, 98),
                 (710, 0, -20, 95, 85), (760, 0, -26, 84, 75), (810, 0, -28, 94, 74), (865, 0, -30, 113, 74), (915, 0, -38, 119, 68),
                 (960, 0, -48, 110, 58), (995, 0, -54, 78, 47), (1022, 0, -54, 44, 38)], 16, 2.15)
    if child:
        d = join(d, ball(p, (0, 632, 62), (112, 118, 106)), 62)
    return join(d, ball(q, (47, 852, 38), (46, 45, 43)), 26)


def neck(p):
    return tube(p, [(0, 975, -50, 34), (0, 1030, -44, 29), (0, 1085, -30, 30)])[0]


def arms(p, held=False):
    if held:
        return np.minimum(tube(p * (-1, 1, 1), ARM)[0], tube(p, HELD)[0])
    return tube(mirror(p), ARM)[0]


def skin(p, held=False, child=True):
    d = join(cut(trunk(p, child), p[..., 1] - 735, 4), arms(p, held), 30)
    d = join(d, neck(p), 34)
    return cut(d, 1024 - p[..., 1], 4)        # the head brings the rest of the neck


def leg(p):
    return loft(mirror(p), [(34, 84, -14, 37, 44), (70, 83, -12, 38, 45), (150, 80, 0, 45, 56), (267, 78, 10, 54, 70),
                            (360, 78, 10, 62, 82), (450, 77, 8, 68, 93), (545, 72, 6, 64, 92)], 8, 2.1)


def uncovered(p):
    """Below 0 where the one-piece reaches: a low front between two straps that meet behind."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    slope = .8                                                          # near enough a distance
    low = y - np.interp(x, [0, 30, 62, 84, 98, 112], [884, 892, 922, 972, 1030, 1060])
    hole = np.minimum(x - np.interp(y, [860, 885, 930, 980, 1020], [136, 121, 112, 113, 118]), y - 862)
    front = np.maximum(low, hole) * slope
    back = y - np.interp(x, [0, 26, 52, 78, 104, 128], [946, 858, 790, 778, 812, 862])
    strap = np.abs(y - np.interp(x, [0, 60, 105, 118], [925, 966, 1012, 1030])) - 24
    behind = np.minimum(back, strap) * slope
    t = step(z, -62, -34)
    return front * t + behind * (1 - t)


def suit(p):
    d = join(trunk(p), cut(arms(p), p[..., 1] - 885, 8), 30) - 4         # as the skin swells at the shoulder
    d = cut(d, -uncovered(p), 5)
    d = join(d, leg(p), 24)
    d = join(d, ring(p, (0, 762, -26), 82, 4, squash=.92), 14)           # gathered at the waist
    return join(d, ring(mirror(p), (84, 44, -14), 35, 5, squash=1.2), 8)


def shoe(p):
    q = mirror(p) - (82, 0, 0)
    q = np.stack([q[..., 0] - q[..., 2] * .10, q[..., 1], q[..., 2]], -1)
    d = join(ball(q, (0, 24, -26), (35, 27, 42)), ball(q, (0, 18, 72), (37, 25, 62)), 46)
    d = cut(d, ball(q, (0, 64, 8), (24, 28, 46)), 8)
    return cut(d, q[..., 1] - 2, 6)


EYE = (35, 1150, 26)
MOUTH = (0, 1082)


def skull(p):
    """An egg with the narrow end down and forward."""
    return join(ball(p, (0, 1158, -38), (69, 74, 84)), ball(p, (0, 1095, 2), (56, 55, 58)), 62)


def lids(p):
    q = mirror(p)
    x, y, z = EYE
    above = q[..., 1] - (y + 25) - (q[..., 0] - x) * .05 + (q[..., 0] - x) ** 2 * .005
    return cut(ball(q, (x, y + 1, z), (36.5, 39, 36)), above, 5)


def lips(p):
    a = np.linspace(0, 2 * np.pi, 13)
    x, y = 15 * np.cos(a), np.where(np.sin(a) > 0, 6, 8.5) * np.sin(a)
    return tube(p, np.stack([x, MOUTH[1] + y + x * x * .008, 58 - x * x * .02 + y * .22, 4 + 0 * a], 1), steps=2)[0]


def head(p):
    q = mirror(p)
    d = join(skull(p), neck(p), 22)
    d = join(d, ball(q, (68, 1124, -40), (10, 19, 15), -12), 7)          # ears
    d = cut(d, ball(q, (78, 1125, -36), (6, 11, 7), -12), 4)
    d = join(d, lids(p), 5)
    d = join(d, ball(p, (0, 1113, 66), (10, 12, 12)), 5)                 # nose
    d = join(d, lips(p), 5)
    return cut(d, ball(p, (0, MOUTH[1] - 1, 62), (13, 6.5, 12)), 3)


def eye(p):
    return ball(mirror(p), EYE, (32, 35, 31.5))


def hand(p):
    q = mirror(p)
    d = join(tube(q, [(196, 612, -66, 16.4), (203, 578, -66, 16)])[0], ball(q, (207, 554, -65), (15, 25, 25)), 14)
    for z, y, r in ((-84, 505, 8.5), (-66, 497, 9.5), (-48, 505, 8.5)):
        d = join(d, tube(q, [(209, 546, z * .8 - 13, r + 1), (212, 523, z, r), (205, y, z + 1, r - 2)])[0], 6)
    return join(d, tube(q, [(200, 566, -45, 9.5), (194, 545, -31, 9), (191, 527, -29, 7)])[0], 7)


def fist(p):
    """Closed round the stick: the palm outside, three fingers in front, the thumb behind them."""
    x, _, z = STICK
    d = join(tube(p, [(147, 719, 50, 16), (147, 718, 72, 16)])[0], ball(p, (x + 15, 717, z - 13), (14, 27, 21)), 12)
    for y in (735, 717, 699):
        turn = np.radians((60, 100, 150, 200, 250, 290))            # from the outer side, round the front
        way = np.stack([x + 16 * np.sin(turn), 0 * turn + y, z - 17 * np.cos(turn), (9.5, 9.5, 9.5, 9, 8.5, 7.5)], 1)
        d = join(d, tube(p, way, steps=4)[0], 4)
    return join(d, tube(p, [(x + 8, 738, z - 24, 9.5), (x - 9, 745, z - 14, 8.5), (x - 15, 747, z + 5, 7)])[0], 6)


def hands(p):
    return np.where(p[..., 0] < 0, hand(p), fist(p))


# ---------------------------------------------------------------- the umbrella
def spokes(p):
    """From the stick outwards, the height, and how far from a rib: 0 on one, 1 half way to the next."""
    q = p - STICK
    turn = np.arctan2(q[..., 2], q[..., 0])
    return np.hypot(q[..., 0], q[..., 2]), p[..., 1], .5 - .5 * np.cos(8 * turn), turn


def dome(r, slack):
    """The cloth's height: 1997's three rings of points, rounded, and slack between the ribs."""
    return np.interp(r, *DOME) - 11 * slack * (r / 270) ** 1.5


def _dome():
    r = np.linspace(0, 300, 61)
    return r, 1297 - 132 * (r / 272) ** 1.75


DOME = _dome()


def canopy(p):
    r, y, slack, _ = spokes(p)
    d = (np.abs(y - dome(r, slack)) - 4.2) * .76                       # near enough a distance on the slope
    return cut(d, 272 - 22 * slack - r, 2)


def ribs(p):
    """Eight rods under the cloth, and eight that hold them up from the stick."""
    r, y, _, turn = spokes(p)
    turn = (turn + np.pi / 8) % (np.pi / 4) - np.pi / 8                 # all eight as one
    q = np.stack([r * np.cos(turn), y, r * np.sin(turn)], -1)
    way = np.linspace(4, 266, 9)
    rod = tube(q, np.stack([way, dome(way, 0) - 7, 0 * way, 0 * way + 3.8], 1), steps=2)[0]
    return np.minimum(rod, tube(q, [(4, 1160, 0, 2.8), (75, 1207, 0, 2.8), (146, dome(146, 0) - 8, 0, 2.8)], steps=2)[0])


def stick(p):
    x, _, z = STICK
    d = tube(p, [(x, 660, z, 6), (x, 960, z, 6), (x, 1290, z, 6)], steps=2)[0]
    d = np.minimum(d, tube(p, [(x, 1286, z, 7), (x, 1300, z, 6), (x, 1318, z, 3)], steps=3)[0])
    return join(d, tube(p, [(x, 1148, z, 10), (x, 1170, z, 10)], steps=2)[0], 2)


def handle(p):
    x, _, z = STICK
    return tube(p, [(x, 770, z, 8), (x, 700, z, 8), (x, 640, z, 8.5), (x, 616, z + 9, 8.5), (x, 606, z + 27, 8.5),
                    (x, 616, z + 45, 8.5), (x, 632, z + 50, 8)])[0]


def hair(p):
    return tube(p, HAIR)[0]


def lock(p):
    return tube(p, LOCK)[0]


def tip(p):
    return tube(p, TIP)[0]


def band(p):
    return ring(p, (0, 1212, -98), 24, 9.5, (0, .60, -.80))


def earring(p):
    return ring(mirror(p), (75, 1091, -47), 13, 3.6, (1, 0, 0))


def on_skin(points, off):
    """Points moved onto the skin, off above it."""
    q = np.array(points, float)
    f = lambda v: join(skin(v), neck(v), 10)
    for _ in range(30):
        g = np.stack([f(q + np.eye(3)[k]) - f(q - np.eye(3)[k]) for k in range(3)], -1)
        q -= (f(q) - off)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6) * 1.4
    return q


CORD = None


def cord(p):
    global CORD
    if CORD is None:
        way = [(0, 1026, -92), (30, 1022, -66), (46, 1004, -28), (38, 976, 14), (18, 950, 36), (0, 940, 42)]
        way = way + [(-x, y, z) for x, y, z in reversed(way[:-1])]
        CORD = on_skin(way, 1.5)
    d = tube(p, np.hstack([CORD, np.full((len(CORD), 1), 4.0)]), steps=6)[0]
    drop = CORD[5] + (0, -13, 2)
    return join(d, ball(p, drop, (11, 14, 7)), 3)


# ---------------------------------------------------------------- the short dress
SKIRT = [(398, 0, 0, 152, 97), (470, 0, -4, 150, 98), (545, 0, -8, 146, 98), (600, 0, -12, 134, 96), (655, 0, -20, 114, 86), (710, 0, -25, 94, 75), (760, 0, -26, 86, 74)]


def bare(p):
    """uncovered() with an open back: only two thin straps cross it, from the shoulders to the waist."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    low = y - np.interp(x, [0, 30, 62, 84, 98, 112], [884, 892, 922, 972, 1030, 1060])
    hole = np.minimum(x - np.interp(y, [860, 885, 930, 980, 1020], [136, 121, 112, 113, 118]), y - 862)
    front = np.maximum(low, hole)
    back = y - np.interp(x, [0, 40, 85, 110, 130], [776, 786, 822, 858, 866])
    strap = np.maximum(np.abs(x - np.interp(y, [790, 900, 1020], [46, 74, 101])) - 8, 780 - y)
    t = step(z, -62, -34)
    return (front * t + np.minimum(back, strap) * (1 - t)) * .8


def dress(p):
    turn = np.arctan2(p[..., 0], p[..., 2])
    d = join(trunk(p, False), cut(arms(p), p[..., 1] - 885, 8), 30) - 4
    d = cut(d, -bare(p), 5)
    fold = 2.5 * np.cos(11 * turn) * step(-p[..., 1], -560, -400)
    d = join(cut(d, p[..., 1] - 735, 2), loft(p, SKIRT, 5, 2.15) - 3 + fold, 12)
    d = join(d, ring(p, (0, 742, -26), 84, 5, squash=.90), 10)            # a narrow belt
    inside = loft(p, [(y - 90 * (y < 400), x, z, a - 9, b - 9) for y, x, z, a, b in SKIRT[:3]], 20, 2.15) + fold
    return cut(d, inside, 4)


def bare_leg(p):
    q = mirror(p)
    d = loft(q, [(34, 81, 8, 21, 24), (60, 80, 9, 20, 24), (95, 79, 6, 25, 30), (165, 78, -2, 34, 40), (215, 77, 4, 34, 38), (268, 76, 11, 35, 39),
                 (330, 76, 12, 41, 45), (420, 74, 8, 45, 52), (490, 72, 2, 50, 58)], 8, 2.1)
    d = join(d, ball(q, (76, 272, 38), (20, 24, 16)), 18)                # the knee
    return join(d, ball(q, (84, 24, 22), (28, 24, 52)), 16)              # the foot, down in its shoe


def pump(p):
    return shoe(p - (2, 0, 12))


def waist(p, w):
    """Weights of body 26 for a body with a joint more in the waist, whose groups are numbered otherwise."""
    out = np.zeros_like(w)
    for a, b in {4: 5, 5: 6, 6: 7, 7: 8, 8: 9, 9: 10, 10: 11, 11: 12, 12: 13, 13: 14, 14: 15, 15: 16, 16: 17, 17: 18, 19: 20, 20: 21, 21: 22, 22: 23}.items():
        out[:, b] = w[:, a]
    body, low, high = w[:, 2] + w[:, 3], step(p[:, 1], 622, 705), step(p[:, 1], 705, 790)
    out[:, 2], out[:, 3], out[:, 4] = body * (1 - low), body * (low - high), body * high
    return out


def lowered(f, p):
    return f(p + LOWER)


def renumbered(f, p):
    return waist(p + LOWER, f(p + LOWER))


def dress_bones(p):
    down = step(-p[:, 1], -600, -450)
    right = step(p[:, 0], -30, 30)
    return blend(p, [(2, 1 - down), (8, down * right), (10, down * (1 - right))])


def leg_bones(p):
    shin, foot = step(-p[:, 1], -318, -218), step(-p[:, 1], -74, -40)
    down = step(-p[:, 1], -600, -450)                                   # as the skirt over it
    return blend(p, [(2, 1 - down)] + sides(p, 8, 10, down * (1 - shin)) + sides(p, 9, 11, shin * (1 - foot)) + sides(p, 19, 20, foot))


# ---------------------------------------------------------------- bones
def chest(p):
    """How much goes with the chest rather than the hips."""
    return step(p[:, 1], 628, 772)


def arm_bones(p, body, held=False):
    arm = step(trunk(p) - arms(p, held), -22, 30) * step(np.abs(p[:, 0]), 84, 136)
    fore = step(-p[:, 1], -806, -694)
    palm = step(-p[:, 1], -614, -584)
    if held:                                                            # round the bent elbow
        up = p[:, 0] > 0
        fore = np.where(up, step(p[:, 2] + 68 - (p[:, 1] - 745), -50, 50), fore)
        palm = np.where(up, 0, palm)
    out = [(g, w * (1 - arm)) for g, w in body]
    out += sides(p, 4, 6, arm * (1 - fore)) + sides(p, 5, 7, arm * fore * (1 - palm)) + sides(p, 21, 22, arm * fore * palm)
    return blend(p, out)


def skin_bones(p, held=False):
    up = step(p[:, 1], 1008, 1062)
    return arm_bones(p, [(12, up), (3, chest(p) * (1 - up)), (2, 1 - chest(p))], held)


def hand_bones(p):
    palm = step(-p[:, 1], -614, -584)
    return blend(p, sides(p, 5, 7, 1 - palm) + sides(p, 21, 22, palm))


def hands_bones(p):
    """The fist stays with its forearm: the stick turns about a point inside it."""
    palm = np.where(p[:, 0] > 0, 0, step(-p[:, 1], -614, -584))
    return blend(p, sides(p, 5, 7, 1 - palm) + sides(p, 21, 22, palm))


def suit_bones(p):
    # The belly stays with the hips when a thigh comes up.
    down = step(-p[:, 1], -596, -446) * (1 - step(p[:, 2], 55, 125) * step(p[:, 1], 440, 540))
    shin = step(-p[:, 1], -330, -210)
    half = step(p[:, 0], -14, 14) * (p[:, 1] > 440) + (p[:, 0] >= 0) * (p[:, 1] <= 440)
    top = p[:, 1] > 600
    out = [(2, (1 - down) * (1 - chest(p))), (3, (1 - down) * chest(p))]
    for a, b, s in ((8, 9, half), (10, 11, 1 - half)):
        out += [(a, np.where(top, 0, down * (1 - shin) * s)), (b, np.where(top, 0, down * shin * s))]
    return blend(p, out)


def head_bones(p):
    up = step(p[:, 1], 1008, 1062)
    return blend(p, [(3, 1 - up), (12, up)])


# name: field, bones, grid step, box, triangles kept
PARTS = dict(
    skin=(skin, skin_bones, 3.6, (-222, 580, -140, 222, 1060, 125), 4200),
    suit=(suit, suit_bones, 3.2, (-190, 26, -140, 190, 1060, 190), 8400),
    shoe=(shoe, rigid(19, 20), 3, (-150, -4, -80, 150, 60, 150), 1400),
    head=(head, head_bones, 2.4, (-96, 930, -140, 96, 1246, 92), 6800),
    eye=(eye, rigid(12), 2.2, (-76, 1106, -14, 76, 1194, 66), 1000),
    hand=(hand, hand_bones, 2, (-236, 480, -108, 236, 636, -12), 2400),
    hair=(hair, rigid(13), 2.8, (-70, 1170, -236, 70, 1310, -54), 1000),
    lock=(lock, rigid(14), 2.8, (-70, 1150, -290, 70, 1310, -98), 800),
    tip=(tip, rigid(15), 2.4, (-56, 1046, -300, 56, 1262, -176), 900),
    band=(band, rigid(12), 2.4, (-44, 1172, -132, 44, 1252, -64), 500),
    earring=(earring, rigid(16, 17), 1.3, (-84, 1070, -68, 84, 1112, -26), 500),
    cord=(cord, rigid(3), 1.8, (-70, 900, -120, 70, 1050, 70), 1100),
)

UMBRELLA = PARTS | dict(
    skin=(partial(skin, held=True), partial(skin_bones, held=True), 3.6, (-222, 580, -140, 222, 1060, 125), 4400),
    hand=(hands, hands_bones, 2, (-236, 480, -108, 236, 770, 146), 3000),
    canopy=(canopy, rigid(24), 2.6, (-150, 1140, -184, 416, 1310, 382), 14000),
    ribs=(ribs, rigid(24), 1.8, (-146, 1140, -180, 412, 1304, 378), 6000),
    stick=(stick, rigid(23), 2, (114, 645, 80, 152, 1330, 118), 700),
    handle=(handle, rigid(23), 2, (114, 590, 80, 152, 786, 170), 900),
)



def lower(field, bones, h, box, keep):
    drop = np.tile(LOWER, 2)
    return partial(lowered, field), partial(renumbered, bones), h, tuple(np.array(box) - drop), keep


HERS = PARTS | dict(
    skin=(partial(skin, child=False), skin_bones, *PARTS["skin"][2:]),
    suit=(dress, dress_bones, 3.2, (-190, 384, -140, 190, 1060, 130), 7600),
    leg=(bare_leg, leg_bones, 3, (-146, -4, -76, 146, 532, 86), 3600),
    shoe=(pump, rigid(19, 20), 3, (-152, -4, -68, 152, 60, 162), 1400),
)
PRAM = {n: lower(*part) for n, part in HERS.items()} | pram.PARTS

if __name__ == "__main__":
    only = [sys.argv.pop(1)] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ["zoe", "zoe_umbrella", "zoe_pram"]
    for who, parts, groups in (("zoe", PARTS, GROUPS), ("zoe_umbrella", UMBRELLA, GROUPS + 2), ("zoe_pram", PRAM, 30)):
        if who in only:
            make(who, parts, groups)
