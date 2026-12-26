"""The Dino-Fly's shapes: the green dragon Twinsen rides, alone and with him, as meshes with bone weights.

  py dinofly.py [PART ...]     # writes art/dinofly.npz, dinofly_rider.npz and dinofly_wizard.npz

Bodies 167, 166 (Twinsen in the blue tunic) and 168 (the wizard's robe, hat and beard). The dragon
is the same in the three; its groups have the same numbers. At rest it stands along z, head at +z,
feet at 0. Sections were read off the 1997 mesh. The wings bend with the weights of 1997's own
triangles, so their outline is 1997's in every pose. blender/figure.py thins, paints and exports.
"""
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.path import Path
from scipy.optimize import nnls
from scipy.spatial import Delaunay
from skimage.measure import marching_cubes

import twinsen as T
from figure import ROOT, ball, blend, cut, join, loft, mirror, rigid, ring, sides, step, tube

GROUPS = 30
V = np.array


# ---------------------------------------------------------------- the dragon
# z, y centre, half width, half height
TRUNK = V([(-2086, 780, 5, 5), (-1850, 795, 42, 48), (-1600, 812, 84, 94), (-1180, 880, 152, 184), (-820, 955, 245, 318),
           (-500, 965, 348, 422), (-200, 955, 402, 450), (0, 950, 402, 450), (200, 985, 342, 418), (330, 1035, 262, 362),
           (440, 1085, 170, 250)], float)
NECK = [(0, 1170, 230, 200), (0, 1300, 480, 150), (0, 1512, 775, 100), (0, 1655, 1030, 94), (0, 1640, 1200, 110)]
SPINE = [(0, 960, 60, 0), (0, 1300, 500, 0), (0, 1500, 800, 0), (0, 1660, 1040, 0)]


def trunk(p):
    z = np.clip(p[..., 2], TRUNK[0, 0], TRUNK[-1, 0])
    yc, rx, ry = np.moveaxis(PchipInterpolator(TRUNK[:, 0], TRUNK[:, 1:])(z), -1, 0)
    v = (p[..., 1] - yc) / ry
    rx = rx * (1 - .38 * step(v, 0, 1))                       # narrow at the top, heavy below
    side = (np.sqrt((p[..., 0] / rx) ** 2 + v ** 2) - 1) * np.minimum(rx, ry)
    return cut(side, -np.maximum(TRUNK[0, 0] - p[..., 2], p[..., 2] - TRUNK[-1, 0]), 10)


def leg(p):
    q = mirror(p)
    return tube(q, [(268, 800, -370, 176), (285, 610, -470, 142), (268, 440, -600, 92), (256, 350, -600, 72),
                    (250, 230, -520, 56), (246, 120, -450, 58)])[0]


TOES = [((225, 58, -350), (145, 44, -150), 38), ((242, 60, -340), (240, 46, -110), 42), ((258, 58, -350), (338, 44, -150), 38),
        ((242, 60, -430), (240, 40, -545), 36)]


def foot(p):
    q = mirror(p)
    d = join(ball(q, (242, 62, -400), (74, 62, 105)), tube(q, [(246, 150, -460, 55), (243, 70, -400, 60)])[0], 30)
    for a, b, r in TOES:
        d = join(d, tube(q, [(*a, r + 6), (*(V(a) + V(b)) / 2 + (0, 14, 0), r - 1), (*b, r)])[0], 22)
    return cut(d, q[..., 1] - 3, 10)


def claw(p):
    q, d = mirror(p), 1e9
    for a, b, r in TOES:
        w = (V(b, float) - a) / np.linalg.norm(V(b, float) - a)
        b = V(b, float)
        d = np.minimum(d, tube(q, [(*(b + w * 8 + (0, 8, 0)), r * .74), (*(b + w * 50 + (0, 2, 0)), r * .52), (*(b + w * 92 + (0, -30, 0)), 4)])[0])
    return cut(d, q[..., 1] - 2, 5)


# The head's own axes: x, u up and w along the muzzle, which hangs 40 degrees.
AT, UP, ON = V([0, 1560., 1310]), V([0, .766, .643]), V([0, -.643, .766])


def local(p):
    q = p - AT
    return np.stack([q[..., 0], q @ UP, q @ ON], -1)


def world(x, u, w):
    return AT + (x, 0, 0) + u * UP + w * ON


# w, u centre, half width, half height
SKULL = V([(-285, 4, 74, 70), (-180, 14, 140, 122), (-50, -8, 180, 176), (110, -24, 192, 178), (240, -36, 182, 156),
           (340, -36, 170, 140), (440, -28, 166, 130), (520, -28, 136, 104), (560, -30, 96, 72)], float)
MOUTH = [(0, -74, 575), (60, -72, 562), (118, -66, 520), (158, -62, 440), (178, -66, 330), (190, -62, 220), (194, -30, 130), (192, -8, 104)]
EYE, EYE_R = world(122, 112, -22), 66
LOOK = V([.30, .02, .95]) / np.linalg.norm([.30, .02, .95])


def skull(p):
    q = local(p)
    w = np.clip(q[..., 2], SKULL[0, 0], SKULL[-1, 0])
    c, rx, ru = np.moveaxis(PchipInterpolator(SKULL[:, 0], SKULL[:, 1:])(w), -1, 0)
    a, b = np.abs(q[..., 0]) / rx, np.abs(q[..., 1] - c) / ru
    side = ((a ** 2.3 + b ** 2.3) ** (1 / 2.3) - 1) * np.minimum(rx, ru)
    d = cut(side, -np.maximum(SKULL[0, 0] - q[..., 2], q[..., 2] - SKULL[-1, 0]), 60)
    m = mirror(q)
    d = join(d, ball(m, (112, 96, -30), (78, 74, 104)), 40)                # brow
    d = join(d, ball(m, (70, 84, 470), (56, 44, 66)), 44)                  # nostrils
    d = cut(d, ball(m, (92, 104, 512), (17, 24, 32)), 14)
    rows = [(x + 6, u, w, 9 if i else 9) for i, (x, u, w) in enumerate(MOUTH)]
    return cut(d, tube(m, rows, steps=3)[0], 12)


def body(p):
    d = join(trunk(p), tube(p, NECK)[0], 150)
    return join(d, ball(mirror(p), (318, 1090, -60), (92, 74, 150)), 60)   # shoulder of the wing


def hide(p):
    d = join(body(p), leg(p), 90)
    d = join(d, foot(p), 30)
    return join(d, skull(p), 60)


def eye(p):
    return ball(mirror(p), EYE, EYE_R)


def lid(p):
    """A shell over the eye, open where it looks; the upper lid comes further down."""
    q = mirror(p) - EYE
    n = q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-6)
    up = V([0, 1, 0]) - LOOK * LOOK[1]
    front, high = n @ LOOK, n @ (up / np.linalg.norm(up))
    edge = front - .12 - .42 * step(high, -.1, .8)
    return cut(np.linalg.norm(q, axis=-1) - EYE_R - 11, -np.maximum(edge * EYE_R, EYE_R - 12 - np.linalg.norm(q, axis=-1)), 9)


def horn(p):
    return tube(mirror(p), [(92, 1730, 1190, 40), (122, 1795, 1185, 29), (146, 1852, 1165, 15), (152, 1888, 1138, 4)])[0]


# ---------------------------------------------------------------- wings
SHOULDER, WRIST, ELBOW, KNUCKLE = (330, -40), (800, 285), (1120, 165), (1400, 192)
TIPS = [(620, -405), (920, -512), (1300, -432), (1655, -520)]


FINGERS = [[(*SHOULDER, 54), (560, 140, 40), (*WRIST, 32), (*ELBOW, 25), (*KNUCKLE, 21), (1580, -150, 15), (*TIPS[3], 7)],
           [(*WRIST, 24), (720, -40, 17), (*TIPS[0], 7)], [(*WRIST, 24), (885, -80, 18), (*TIPS[1], 7)],
           [(*KNUCKLE, 20), (1372, -120, 15), (*TIPS[2], 6)]]


def bent(rows, n=9):
    k = np.arange(len(rows))
    return PchipInterpolator(k, V(rows, float))(np.linspace(0, k[-1], k[-1] * n + 1))


def wing():
    """A sheet for each side, joined at the rim: skin 12 thick, fingers standing out of both faces, and hollow
    between the finger tips. Even triangles, because it folds nearly double."""
    lines = [bent(rows) for rows in FINGERS]
    arm = lines[0]
    way = np.gradient(arm[:, :2], axis=0)
    out = np.stack([-way[:, 1], way[:, 0]], 1) / np.linalg.norm(way, axis=1, keepdims=True)
    rim = [arm[:, :2] + out * arm[:, 2:]]
    ends = V([rim[0][-1], (1520, -545), TIPS[2], TIPS[1], TIPS[0], (300, -165)], float)
    for a, b, deep in zip(ends, ends[1:], (4, 52, 66, 44, 22)):
        t = np.linspace(0, 1, max(3, int(np.linalg.norm(b - a) / 34)))[1:, None]
        side = V([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
        side = side if side[1] > 0 else -side
        rim.append(a + (b - a) * t + side * 4 * t * (1 - t) * deep)
    rim = np.concatenate(rim)
    path = Path(np.concatenate([rim, rim[:1]]))

    def away(q):
        """Half thickness at q."""
        high = np.zeros(len(q))
        for line in lines:
            for a, b in zip(line, line[1:]):
                e = (b - a)[:2]
                t = np.clip((q - a[:2]) @ e / (e @ e), 0, 1)
                d = np.linalg.norm(q - a[:2] - t[:, None] * e, axis=1)
                r = a[2] + t * (b[2] - a[2])
                high = np.maximum(high, np.sqrt(np.maximum(r * r - d * d, 0)))
        return np.hypot(high, 6)

    inner = []
    for line in lines:
        way = np.gradient(line[:, :2], axis=0)
        out = np.stack([-way[:, 1], way[:, 0]], 1) / np.linalg.norm(way, axis=1, keepdims=True)
        inner += [line[:, :2] + out * line[:, 2:] * k for k in (0, .8, -.8, -1.15, 1.15)]
    inner = np.concatenate(inner)
    g = np.stack(np.meshgrid(np.arange(300, 1700, 56.), np.arange(-560, 320, 48.), indexing="ij"), -1)
    g[1::2, :, 1] += 24
    some = [q for q in rim]
    for q in np.concatenate([inner, g.reshape(-1, 2)]):
        gap = 16 if len(some) < len(rim) + len(inner) * .8 else 34
        if path.contains_point(q) and np.linalg.norm(V(some) - q, axis=1).min() > gap:
            some.append(q)
    some = V(some)
    tri = Delaunay(some).simplices
    centre = some[tri].mean(1)
    e1, e2 = some[tri[:, 1]] - some[tri[:, 0]], some[tri[:, 2]] - some[tri[:, 0]]
    turn = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    tri = np.where((turn > 0)[:, None], tri[:, ::-1], tri)[path.contains_points(centre) & (np.abs(turn) > 8)]     # +y in the game's axes
    n, m = len(some), len(rim)
    high = away(some)
    high[:m] = 0
    low = np.where(np.arange(n) < m, np.arange(n), np.arange(n) + n - m)       # the rim is shared
    v = np.concatenate([np.stack([some[:, 0], 1100 + high, some[:, 1]], 1), np.stack([some[m:, 0], 1100 - high[m:], some[m:, 1]], 1)])
    f = np.concatenate([tri, low[tri][:, ::-1]])
    both = np.concatenate([v, v * (-1, 1, 1)])
    f = np.concatenate([f, f[:, ::-1] + len(v)])
    print("wing", len(f), "triangles", flush=True)
    return both.astype("f"), f.astype("i4"), wing_bones(both).astype("f"), len(f)


# 1997's triangles of a wing: x, z and group.
PTS = V([(360, 0), (360, -140), (620, -400), (800, 300), (920, -500), (1120, 120), (1300, -400), (1400, 200), (1680, -480), (1520, -560)], float)
OWN = [2, 2, 16, 16, 16, 17, 17, 17, 18, 18]
TRI = [(0, 3, 2), (0, 2, 1), (2, 3, 4), (5, 4, 3), (6, 4, 5), (5, 7, 6), (9, 6, 8), (6, 7, 8)]


def wing_bones(p):
    """Each place shares what the 1997 triangle under it does, evened out a little."""
    total = np.zeros((len(p), 4))
    for dx, dz in [(0, 0)] + [(r * np.cos(a), r * np.sin(a)) for r in (30, 60) for a in np.arange(6) * np.pi / 3]:
        q = np.stack([np.abs(p[:, 0]) + dx, p[:, 2] + dz], -1)
        best, w = np.full(len(p), -1e9), np.zeros((len(p), 4))
        for t in TRI:
            a, b, c = PTS[list(t)]
            k = np.linalg.solve(np.stack([b - a, c - a], 1), (q - a).T).T
            k = np.stack([1 - k.sum(1), k[:, 0], k[:, 1]], 1)
            worst = k.min(1)
            k = np.maximum(k, 0)
            k /= k.sum(1, keepdims=True)
            here = np.zeros((len(p), 4))
            for i, v in enumerate(t):
                here[:, {2: 0, 16: 1, 17: 2, 18: 3}[OWN[v]]] += k[:, i]
            better = worst > best
            best, w = np.where(better, worst, best), np.where(better[:, None], here, w)
        total += w
    total = np.where(total / 13 < .004, 0, total)
    total /= total.sum(1, keepdims=True)
    return blend(p, [(2, total[:, 0]), *sides(p, 16, 19, total[:, 1]), *sides(p, 17, 20, total[:, 2]), *sides(p, 18, 21, total[:, 3])])


# ---------------------------------------------------------------- harness
def shell(d, out, into=8):
    return np.maximum(d - out, -d - into)


def seat(p):
    """A leather shell on the back, down to the wings, with a pommel and a higher cantle."""
    y, z = p[..., 1], p[..., 2]
    half = PchipInterpolator([1000, 1110, 1170, 1260, 1400, 1600], [60, 78, 112, 186, 214, 214])(np.clip(y, 1000, 1600))
    d = body(p)
    pad = cut(shell(d, 22, 12), -np.maximum(np.abs(z + 18) - half, 1118 - y), 10)
    q = mirror(p)
    front = tube(q, [(0, 1478, 172, 24), (62, 1428, 168, 24), (128, 1350, 158, 20), (176, 1290, 150, 14)])[0]
    back = tube(q, [(0, 1500, -232, 28), (80, 1446, -226, 28), (150, 1360, -214, 22), (200, 1280, -200, 14)])[0]
    fill = np.maximum(np.minimum(np.abs(z - 172), np.abs(z + 230)) - 13, np.minimum(front, back) - 60)
    fill = np.maximum(fill, -d - 10)
    peak = np.interp(q[..., 0], [0, 80, 200], [1488, 1420, 1280])
    return join(join(join(pad, front, 20), back, 22), np.maximum(fill, y - peak), 14)


def girth(p):
    return cut(shell(body(p), 9, 16), -np.maximum(np.abs(p[..., 2] - 112) - 27, p[..., 1] - 1190), 9)


def noseband(p):
    q = local(p)
    return q[..., 2] - 362 + .42 * np.abs(q[..., 0])


def cheek(p):
    return (p[..., 1] - 1600) * .727 + (p[..., 2] - 1268) * .687


def bridle(p):
    d = shell(skull(p), 10, 16)
    nose = noseband(p)
    a = np.abs(nose) - 29
    b = np.maximum(np.abs(cheek(p)) - 23, nose)
    return cut(d, -np.minimum(a, b), 9)


def strap(p):
    return np.minimum(girth(p), bridle(p))


def skin_x(field, y, z):
    """How far out the surface is at y, z."""
    x = np.linspace(20, 460, 881)
    d = field(np.stack([x, 0 * x + y, 0 * x + z], -1))
    return float(x[np.flatnonzero(d < 0).max()])


BIT = world(0, -52, 292)
BIT[0] = skin_x(skull, BIT[1], BIT[2]) + 14
LOOP = V([0, 1262, 178.])
LOOP[0] = skin_x(body, 1262, 178) + 26


def metal(p):
    q = mirror(p)
    d = ring(q, BIT, 25, 6.5, (1, 0, .25))
    d = np.minimum(d, ring(q, LOOP, 19, 6, (1, .5, .3)))
    # Buckles lie on the strap: a square outline as deep as the leather.
    for field, y, z, tilt, size in ((body, 905, 112, 0, 36), (skull, 1560, 1312, -.81, 31)):
        a, b = q[..., 1] - y, q[..., 2] - z
        s, c = np.sin(tilt), np.cos(tilt)
        a, b = np.abs(a * c - b * s), np.abs(a * s + b * c)
        out = np.maximum(a - size * .8, b - size)
        edge = np.minimum(np.abs(out) - 7, np.maximum(a - 6, b - size))
        near = np.abs(q[..., 0] - skin_x(field, y, z)) - 60
        d = np.minimum(d, np.maximum(np.maximum(shell(field(p), 18, 0), edge), near))
    for y, z in ((1150, -88), (1150, 52), (1262, -188), (1262, 150)):
        d = np.minimum(d, ball(q, (skin_x(body, y, z) + 21, y, z), 11))
    return d


# ---------------------------------------------------------------- bones of the dragon
def hide_bones(p):
    x, y, z = p.T
    s = tube(p, SPINE, steps=1)[1]
    s = np.where(z > 250, s, 0)
    c = np.where(z > 900, z + (1560 - y).clip(0) * .7 + (y - 1745).clip(0) * .8, 0)
    n7, n6, n5, n4, n3 = step(c, 1115, 1225), step(c, 1045, 1140), step(s, 2.0, 2.9), step(s, 1.0, 1.9), step(z, 110, 430)
    neck = [(7, n7), (6, n6 - n7), (5, (1 - n6) * n5), (4, (1 - n6) * (1 - n5) * n4)]
    rest = (1 - n6) * (1 - n5) * (1 - n4)
    t24, t23, t22 = step(-z, 1500, 1820), step(-z, 1090, 1430), step(-z, 700, 1080)
    tail = [(24, t24), (23, (1 - t24) * t23), (22, (1 - t24) * (1 - t23) * t22)]
    stay = (1 - t24) * (1 - t23) * (1 - t22)
    down = step(-y, -670, -450) * step(trunk(p) - leg(p), -30, 60)
    down = np.maximum(down, y < 440) * (z > -900)
    shin = step(-y, -455, -300)
    toes = y - (z + 420).clip(0) * .6
    flat_ = step(-toes, -190, -95)
    tip = step(z, -300, -215)
    legs = [(8, 1 - shin), (9, shin * (1 - flat_)), (10, shin * flat_ * (1 - tip)), (11, shin * flat_ * tip)]
    out = [(g, w * rest * (1 - down)) for g, w in tail] + neck
    out += [(3, rest * stay * n3 * (1 - down)), (2, rest * stay * (1 - n3) * (1 - down))]
    for g, w in legs:
        out += sides(p, g, g + 4, rest * down * w)
    w = blend(p, out)
    w[np.arange(len(w))[:, None], np.argsort(w, 1)[:, :-4]] = 0
    return w / w.sum(1, keepdims=True)


def claw_bones(p):
    front = 1.0 * (p[:, 2] > -400)
    return blend(p, sides(p, 11, 15, front) + sides(p, 10, 14, 1 - front))


def metal_bones(p):
    """The rings go with what they hang from, whole."""
    head, loop = p[:, 2] > 900, (p[:, 1] > 1000) & (p[:, 2] < 900)
    at = np.where(head[:, None], AT, np.where(loop[:, None], (0, 1200, 0), (300, 905, 112)))
    return hide_bones(np.stack([p[:, 0], at[:, 1], at[:, 2]], -1).astype(float))


# ---------------------------------------------------------------- the rider
OFF = V([0, 1052., -71])                     # Twinsen's own head, moved to where he sits


def as_twinsen(p):
    return p - OFF


def his(field):
    return partial(_his, field)


def _his(field, p):
    return field(p - OFF)


ARM = [(140, 1950, -14, 60), (212, 1850, -20, 58), (268, 1734, -30, 58), (277, 1640, -35, 62), (280, 1562, -36, 70)]


def chest(p):
    return loft(p, [(1622, 0, -28, 136, 126), (1650, 0, -28, 148, 136), (1735, 0, -28, 150, 134), (1850, 0, -16, 156, 118),
                    (1941, 0, -14, 158, 100), (1990, 0, -12, 122, 78), (2030, 0, -6, 66, 56), (2052, 0, -2, 50, 48)], 14, 2.2)


def shirt(p):
    d = join(chest(p), tube(mirror(p), ARM, (1, 1, 1.05))[0], 40)
    d = join(d, ring(p, (0, 1650, -28), 128, 15, squash=.92), 14)
    d = join(d, ring(mirror(p), (280, 1570, -36), 62, 10), 8)
    d = join(d, ring(p, (0, 2044, -3), 46, 11), 12)
    d = cut(d, tube(mirror(p), [(279, 1625, -36, 50), (281, 1520, -36, 60)])[0], 6)
    return cut(d, tube(p, [(0, 2010, -2, 38), (0, 2100, 4, 40)])[0], 6)


def skirt(p):
    """The robe falls to both sides of the saddle."""
    q = mirror(p)
    d = loft(p, [(1400, 0, -30, 190, 160), (1480, 0, -32, 190, 146), (1560, 0, -32, 152, 130), (1625, 0, -30, 132, 120)], 14, 2.2)
    d = join(d, tube(q, [(110, 1540, -28, 112), (222, 1430, -28, 104), (298, 1310, -20, 92), (330, 1200, -12, 86)], (1, 1, 1.15))[0], 60)
    folds = 5 * np.sin(q[..., 2] / 15 + q[..., 1] / 130) * step(1560 - q[..., 1], 0, 200)
    return cut(d + folds, q[..., 1] - 1188 - q[..., 2] * .12, 8)


def sash(p):
    return cut(shell(skirt(p), 13, 14), 19 - np.abs(p[..., 1] - 1604), 12)


def boot(p):
    q = mirror(p)
    d = tube(q, [(306, 1262, -90, 36), (304, 1212, -190, 32), (303, 1180, -262, 34)])[0]
    return join(d, tube(q, [(303, 1186, -262, 33), (304, 1140, -240, 30), (306, 1108, -205, 26)], (1.1, 1, 1))[0], 14)


HAND = V([53, 1006., -101])


def grip(p):
    return T.hand(mirror(p) - HAND)


def necklace(p):
    q, d = mirror(p), chest(p)
    way = V([(0, 1904), (39, 1948), (60, 2004), (44, 2040)], float)
    e = np.full(q.shape[:-1], 1e9)
    for a, b in zip(way, way[1:]):
        w = q[..., :2] - a
        e = np.minimum(e, np.linalg.norm(w - np.clip(w @ (b - a) / ((b - a) @ (b - a)), 0, 1)[..., None] * (b - a), axis=-1))
    chain = np.maximum(np.hypot(e, d - 6) - 8.5, -60 - p[..., 2])
    disc = V([0, 1857, 112])
    r = np.hypot(p[..., 0], p[..., 1] - disc[1])
    plate = np.maximum(r - 47, np.abs(p[..., 2] - disc[2]) - 6)
    return np.minimum(chain, join(plate, ring(p, disc, 46, 8, (0, 0, 1)), 5))


def hat(p):
    """A soft pointed cap that hangs behind, over Twinsen's skull."""
    y, z = p[..., 1], p[..., 2]
    d = join(ball(p, (0, 2226, -26), (90, 96, 98)), tube(p, [(0, 2282, -50, 60), (0, 2276, -128, 44), (0, 2222, -204, 25), (0, 2166, -250, 9)])[0], 40)
    edge = 2274 - .52 * (62 - z)
    d = cut(d, y - edge, 6)
    u = V([0, .887, -.461])
    return join(d, ring(p, (0, 2230, -24), 84, 12, u), 8)


def bobble(p):
    return ball(p, (0, 2152, -262), 20)


def beard(p):
    q = mirror(p)
    d = tube(q, [(80, 2172, -8, 12), (75, 2128, 28, 22), (46, 2090, 66, 30), (0, 2070, 84, 36)])[0]
    d = join(d, tube(p, [(0, 2076, 82, 44), (0, 2030, 118, 30), (0, 1984, 134, 5)], (1.15, 1, 1))[0], 24)
    return join(d, tube(q, [(0, 2139, 100, 9), (30, 2131, 92, 11), (62, 2100, 62, 5)])[0], 5)


def shirt_bones(p):
    q = mirror(p)
    arm = step(chest(p) - tube(q, ARM)[0], -34, 36) * step(q[:, 0], 108, 190)
    fore = step(-p[:, 1], -1790, -1680)
    return blend(p, [(25, 1 - arm), (28, arm * (1 - fore)), (29, arm * fore)])


def head_bones(p):
    up = step(p[:, 1], 2036, 2096)
    return blend(p, [(25, 1 - up), (26, up)])


# ---------------------------------------------------------------- reins
def rein(a, ga, b, gb, bones):
    """A thin strap from a to b. Its two ends move with different groups, so each piece takes the mix of
    groups that keeps it nearest the straight line between them in every keyframe of the character."""
    import cast
    import lba2data as L
    import models as M
    model = M.Body(L.hqr("BODY.HQR").entry(166))
    rest, _ = model.pose()
    pivots = V([rest[g[1]] if i else np.zeros(3) for i, g in enumerate(model.groups)])
    poses = []
    for n in sorted(set(cast.wardrobe(109)[1].values())):
        for _, _, rows in M.animation(n)[0]:
            now, turns = model.pose(rows)
            poses.append((V(turns), V([now[g[1]] if i else np.zeros(3) for i, g in enumerate(model.groups)])))
    mats, moved = V([m for m, _ in poses]), V([t for _, t in poses])
    to = lambda g, p: mats[:, g] @ (p - pivots[g]) + moved[:, g]
    aa, bb, count = to(ga, a), to(gb, b), 26
    t = np.linspace(0, 1, count + 1)
    weights, centres, worst = np.zeros((count + 1, GROUPS)), [], 0
    for i, k in enumerate(t):
        goal = aa * (1 - k) + bb * k
        p = a * (1 - k) + b * k
        line, use = p, list(bones)
        for turn in range(14):
            at = np.stack([to(g, p).ravel() for g in use], 1)
            w, _ = nnls(np.vstack([at, np.full((1, len(use)), 1e5)]), np.append(goal.ravel(), 1e5))
            if (w > .01).sum() > 4 or turn == 0:
                use = [use[j] for j in np.argsort(-w)[:4]]
                continue
            # At rest it may leave the line too: nobody sees that pose.
            w = w / w.sum()
            turned = sum(k_ * mats[:, g] for g, k_ in zip(use, w))
            still = sum(k_ * (moved[:, g] - mats[:, g] @ pivots[g]) for g, k_ in zip(use, w))
            p = np.linalg.lstsq(np.vstack([turned.reshape(-1, 3), np.eye(3) * 6]), np.append((goal - still).ravel(), line * 6), rcond=None)[0]
            p = line + np.clip(p - line, -160, 160) * min(1, 6 * k, 6 * (1 - k))
        w = np.where(w > .01, w, 0)
        weights[i, use] = w / w.sum()
        centres.append(p)
    smooth, centres = weights.copy(), V(centres)
    for _ in range(3):
        smooth[1:-1] = (smooth[:-2] + 2 * smooth[1:-1] + smooth[2:]) / 4
        centres[1:-1] = (centres[:-2] + 2 * centres[1:-1] + centres[2:]) / 4
    order = np.argsort(smooth, 1)[:, :-4]
    smooth[np.arange(count + 1)[:, None], order] = 0
    smooth[0], smooth[-1] = np.eye(GROUPS)[ga], np.eye(GROUPS)[gb]
    smooth /= smooth.sum(1, keepdims=True)
    error = []
    for i, k in enumerate(t):
        got = sum(smooth[i, g] * to(g, centres[i]) for g in np.flatnonzero(smooth[i]))
        error.append(np.linalg.norm(got - aa * (1 - k) - bb * k, axis=1))
    error = V(error).max(0)
    print(f"rein {ga}: off the line by {np.median(error):.0f} at the middle keyframe, {np.percentile(error, 95):.0f} at 95%, {error.max():.0f} at most", flush=True)
    way = (b - a) / np.linalg.norm(b - a)
    out = np.cross(way, (0, 1, 0))
    out /= np.linalg.norm(out)
    high = np.cross(out, way)
    v, f, w = [], [], []
    turn = np.arange(6) * np.pi / 3        # its section
    for side in (1, -1):
        base = len(v)
        for c, row in zip(centres, smooth):
            for s in turn:
                q = c + out * 6 * np.cos(s) + high * 11 * np.sin(s)
                v.append(q * (side, 1, 1))
                w.append(row)
        rim = lambda i, j: base + i * 6 + j % 6
        face = [(rim(i, j), rim(i + 1, j), rim(i + 1, j + 1)) for i in range(count) for j in range(6)]
        face += [(rim(i, j), rim(i + 1, j + 1), rim(i, j + 1)) for i in range(count) for j in range(6)]
        face += [(rim(0, 0), rim(0, j), rim(0, j + 1)) for j in range(1, 5)] + [(rim(count, 0), rim(count, j + 1), rim(count, j)) for j in range(1, 5)]
        x = V(v[base:])
        g = V(face) - base
        if (np.cross(x[g[:, 1]] - x[g[:, 0]], x[g[:, 2]] - x[g[:, 0]]) * (x[g[:, 0]] - x.mean(0))).sum() < 0:
            face = [q[::-1] for q in face]
        f += face
    f = V(f)
    return V(v).astype("f"), f.astype("i4"), V(w).astype("f"), len(f)


# ---------------------------------------------------------------- meshes
def big(field, bones, axes, keep, settle=3):
    """As figure.mesh, for large shapes and steps that change along an axis: far from the surface it looks once in 64."""
    start, n = time.time(), [len(a) for a in axes]
    pick = [np.arange(0, k, 4) for k in n]
    rough = field(np.stack(np.meshgrid(*[a[i] for a, i in zip(axes, pick)], indexing="ij"), -1))
    d = rough.repeat(4, 0).repeat(4, 1).repeat(4, 2)[:n[0], :n[1], :n[2]]
    reach = 2.5 * 4 * max(np.diff(a).max() for a in axes)
    near = np.argwhere(np.abs(d) < reach)
    for some in np.array_split(near, len(near) // 400000 + 1):
        d[tuple(some.T)] = field(np.stack([a[some[:, k]] for k, a in enumerate(axes)], -1))
    w = [round(float(x), 1) for x in (d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min(), d[:, :, 0].min(), d[:, :, -1].min())]
    assert min(w) > 0, f"leaves its box {w}"
    v, f, _, _ = marching_cubes(d, 0)
    v = np.stack([np.interp(v[:, k], np.arange(n[k]), axes[k]) for k in range(3)], -1)
    for _ in range(settle):
        e = .5
        g = np.stack([field(v + e * np.eye(3)[k]) - field(v - e * np.eye(3)[k]) for k in range(3)], -1)
        v -= np.clip(field(v)[:, None], -4, 4) * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6) * (2 * e)
    w = bones(v)
    assert np.isfinite(v).all() and np.isfinite(w).all() and ((w > 0).sum(1) <= 4).all()
    if (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * v[f[:, 0]]).sum() < 0:
        f = f[:, ::-1]
    print(f"{getattr(field, '__name__', 'his')} {len(near)} places {len(f)} triangles {time.time() - start:.0f} s", flush=True)
    return v.astype("f"), f.astype("i4"), w.astype("f"), keep


def uneven(*runs):
    """Places along an axis: (from, to, step) one after another."""
    return np.concatenate([np.arange(a, b, h) for a, b, h in runs] + [[runs[-1][1]]]).astype(float)


HIDE = (uneven((-452, 452, 6.5),), uneven((-12, 1190, 8), (1190, 1890, 5.5)), uneven((-2110, 1080, 9), (1080, 1880, 5.5)))

# name: field, bones, grid step, box, triangles kept
DRAGON = dict(
    claw=(claw, claw_bones, 4, (-440, -6, -690, 440, 90, 10), 700),
    eye=(eye, rigid(7), 5, (-200, 1540, 1180, 200, 1800, 1460), 500),
    lid=(lid, rigid(7), 3.5, (-215, 1530, 1160, 215, 1810, 1480), 900),
    horn=(horn, rigid(7), 4, (-170, 1670, 1110, 170, 1900, 1240), 300),
    saddle=(seat, rigid(2), 5, (-420, 1080, -290, 420, 1540, 230), 1700),
    strap=(strap, hide_bones, 4, (-440, 470, 60, 440, 1850, 1740), 2400),
    metal=(metal, metal_bones, 2.6, (-440, 860, -220, 440, 1620, 1580), 1500),
)
RIDER = dict(
    shirt=(shirt, shirt_bones, 5, (-372, 1535, -180, 372, 2072, 130), 1700),
    skirt=(skirt, rigid(2), 5, (-440, 1160, -220, 440, 1650, 160), 1100),
    sash=(sash, rigid(2), 4, (-275, 1570, -200, 275, 1640, 140), 600),
    boot=(boot, rigid(2), 4, (-350, 1070, -310, 350, 1310, -40), 400),
    grip=(grip, rigid(29), 2.6, (-312, 1434, -92, 312, 1600, 28), 900),
    face=(his(T.head), head_bones, 2.8, (-126, 1942, -131, 126, 2320, 145), 2300),
    look=(his(T.eye), rigid(26), 2.6, (-90, 2170, -1, 90, 2270, 85), 300),
    gold=(necklace, rigid(25), 3, (-80, 1790, -70, 80, 2060, 134), 600),
)
TWINSEN = dict(
    hair=(his(T.hair), rigid(26), 3, (-70, 2212, -231, 70, 2412, -31), 400),
    lock=(his(T.lock), rigid(26), 3, (-60, 2192, -261, 60, 2352, -71), 250),
    tip=(his(T.tip), rigid(27), 3, (-50, 2122, -271, 50, 2302, -151), 250),
    band=(his(T.band), rigid(26), 2.8, (-60, 2252, -147, 60, 2340, -27), 200),
)
WIZARD = dict(
    hat=(hat, rigid(26), 3.2, (-110, 2140, -270, 110, 2360, 90), 700),
    bobble=(bobble, rigid(26), 3.2, (-24, 2128, -286, 24, 2176, -238), 120),
    beard=(beard, rigid(26), 3, (-110, 1970, -30, 110, 2196, 150), 600),
)


def main():
    """Every part once, kept in art/dinofly/parts; with names, only those are made again."""
    import sys
    store, only = ROOT / "remaster-work/art/dinofly/parts", sys.argv[1:]
    store.mkdir(parents=True, exist_ok=True)
    held = V([266, 1492, -22.])
    jobs = {"wing": (wing,), "hide": (big, hide, hide_bones, HIDE, 7800),
            "alone": (rein, LOOP, 2, BIT, 7, (2, 3, 4, 5, 6, 7)),
            "held": (rein, held, 29, BIT, 7, (2, 3, 4, 5, 6, 7, 25, 28, 29))}
    for n, (field, bones, h, box, keep) in {**DRAGON, **RIDER, **TWINSEN, **WIZARD}.items():
        jobs[n] = (big, field, bones, [np.arange(a - 2 * h, b + 3 * h, h) for a, b in zip(box[:3], box[3:])], keep, 0 if n in ("strap", "metal", "sash") else 3)     # sharp edges fold when moved
    bad = []
    with ProcessPoolExecutor(8) as pool:
        running = {n: pool.submit(*job) for n, job in jobs.items() if not only or n in only}
        for n, f in running.items():
            try:
                np.savez(store / f"{n}.npz", **dict(zip("vfwn", f.result())))
            except Exception as e:
                bad.append(f"{n}: {type(e).__name__} {e}")
    if bad:
        raise SystemExit("\n".join(bad))
    for who, names, reins in (("dinofly", ["hide", "wing", *DRAGON], "alone"), ("dinofly_rider", ["hide", "wing", *DRAGON, *RIDER, *TWINSEN], "held"),
                              ("dinofly_wizard", ["hide", "wing", *DRAGON, *RIDER, *WIZARD], "held")):
        out = {}
        for name in names + [reins]:
            d = np.load(store / f"{name}.npz")
            out.update({f"{'rein' if name == reins else name}/{k}": d[k] for k in "vfw"})
            out[f"{'rein' if name == reins else name}/n"] = jobs[name][4] if name not in (reins, "wing") else d["n"]
        np.savez(ROOT / f"remaster-work/art/{who}.npz", **out)
        print(who, sum(int(v) for k, v in out.items() if k.endswith("/n")), "triangles to keep")


if __name__ == "__main__":
    main()
