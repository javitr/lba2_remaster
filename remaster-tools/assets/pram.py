"""The pram Zoé pushes at the end of the game, for zoe.py: bodies 203 and 204, in their own units.

1997 left out every face its fixed cameras could not see, the far wheel among them; this one is whole.
Both sides and both ends are nearly the same, so most fields are folded about the middle.
"""
import numpy as np

from figure import ball, cut, join, loft, rigid, tube

MID = np.array((595, 0, -94))
AXLE, REACH, TRACK = -13, 203.5, 229            # height, how far fore and aft, how far to the side
FOLD = np.array((595, 369, -153))               # where the hood turns


def fold(p, ends=True):
    q = p - MID
    return np.stack([np.abs(q[..., 0]), q[..., 1], np.abs(q[..., 2]) if ends else q[..., 2]], -1)


def box(p, y0, y1, inset=0):
    """The tub, or the space inside it."""
    i = inset
    rows = [(y0, 0, 32, 112 - i, 212 - i), (150, 0, 22, 138 - i, 256 - i), (200, 0, 8, 155 - i, 304 - i), (274, 0, 0, 166 - i, 344 - i), (y1, 0, 0, 170 - i, 350 - i)]
    return loft(p - MID, rows, 24 if not i else 10, 4.5)


def tub(p):
    return cut(box(p, 126, 358), np.maximum(box(p, 126, 420, 11), 286 - p[..., 1]), 5)


def rail(p):
    """Metal along the top edge and a thin line under it."""
    q = np.abs(p - MID)
    out = 1e9
    for y, a, b, r in ((358, 166, 346, 7.5), (250, 164, 335, 4)):
        n = ((q[..., 0] / a) ** 4.5 + (q[..., 2] / b) ** 4.5 + 1e-12) ** (1 / 4.5)
        slope = np.hypot((q[..., 0] / a / n) ** 3.5 / a, (q[..., 2] / b / n) ** 3.5 / b)
        out = np.minimum(out, np.hypot((n - 1) / np.maximum(slope, 1e-6), p[..., 1] - y) - r)
    return out


def bedding(p):
    """A quilt tucked over a mattress, and a pillow under the hood."""
    q = p - MID
    puff = 5 * np.abs(np.sin(q[..., 0] / 27) * np.sin(q[..., 2] / 27)) ** .5
    quilt = ball(q, (0, 304, 88), (184, 46, 262)) - puff
    quilt = np.maximum(quilt, box(p, 126, 420, 13))
    quilt = np.maximum(quilt, 280 - p[..., 1])
    pillow = ball(q, (0, 318, -210), (112, 34, 72))
    return join(quilt, np.maximum(pillow, 280 - p[..., 1]), 6)


def hood(p):
    """A quarter of a drum over the head, its cloth slack between five hoops."""
    q = p - FOLD
    y, z = q[..., 1], -q[..., 2]
    turn = np.arctan2(z, y)                                             # 0 over the edge, a right angle at the foot
    slack = .5 - .5 * np.cos(16 * turn)
    size = np.hypot(y / 313, z / 291)
    d = cut((size - 1) * 291 + 9 * slack, 168 - 4 * slack - np.abs(q[..., 0]), 56)
    d = np.maximum(d, -(d + 7))
    return cut(cut(d, z, 3), y + 12, 3)


def hoops(p):
    """The rim round the opening, and a bent stay on each side."""
    q = p - FOLD
    q = np.stack([np.abs(q[..., 0]), q[..., 1], q[..., 2]], -1)
    rim = tube(q, [(165, -4, 3, 6.5), (165, 140, 3, 6.5), (163, 256, 3, 6.5), (146, 298, 3, 6.5), (108, 309, 3, 6.5), (0, 310, 3, 6.5)])[0]
    stay = tube(q, [(176, 116, -26, 5), (181, 143, -48, 5), (181, 118, -74, 5), (181, 56, -76, 5), (181, 16, -94, 5), (181, -24, -110, 5),
                    (181, -42, -144, 5), (181, -24, -173, 5), (174, 0, -170, 5)])[0]
    return np.minimum(rim, np.minimum(stay, np.minimum(ball(q, (176, 116, -26), 9), ball(q, (174, 0, -170), 9))))


def bar(p):
    q = fold(p, False)
    return tube(q, [(0, 478, 529, 13), (150, 478, 529, 13), (186, 478, 529, 12), (193, 478, 529, 8)], steps=3)[0]


def arms(p):
    q = fold(p, False)
    d = tube(q, [(150, 330, 320, 6.5), (142, 345, 344, 6.5), (124, 366, 368, 6.5), (117, 400, 392, 6.5), (117, 440, 448, 6.5), (117, 478, 529, 6.5)])[0]
    clasp = np.hypot(np.hypot(q[..., 1] - 478, q[..., 2] - 529) - 13, q[..., 0] - 117) - 5
    return np.minimum(d, clasp)


def chassis(p):
    """Two axles, a bar along each side, and a C spring under every corner."""
    q = fold(p)
    axle = tube(q, [(0, AXLE, REACH, 7), (TRACK + 12, AXLE, REACH, 7)], steps=1)[0]
    side = tube(q, [(120, 26, 0, 7), (120, 20, 90, 7), (120, 2, 160, 7), (120, AXLE + 2, REACH, 7.5)])[0]
    spring = tube(q, [(120, AXLE + 2, REACH, 7), (120, 2, 252, 7), (120, 44, 281, 7), (120, 92, 277, 7), (112, 122, 246, 7), (104, 136, 205, 7)])[0]
    return np.minimum(axle, join(side, spring, 8))


def _wheel(p):
    """Radius, angle and how far off its plane a point is, from the nearest wheel's hub."""
    q = fold(p)
    y, z = q[..., 1] - AXLE, q[..., 2] - REACH
    return np.hypot(y, z), np.arctan2(z, y), q[..., 0] - TRACK


def tyre(p):
    r, _, x = _wheel(p)
    return np.hypot(r - 158, x) - 9.5


def spokes(p):
    r, turn, x = _wheel(p)
    turn = (turn + np.pi / 12) % (np.pi / 6) - np.pi / 12
    d = np.maximum(np.hypot(r * np.sin(turn), x) - 3.4, r * np.cos(turn) - 150)
    rim = np.maximum(np.abs(r - 148) - 4.5, np.abs(x) - 7)
    hub = np.hypot(np.maximum(r - 12, 0), np.maximum(np.abs(x) - 13, 0)) - 5
    return np.minimum(np.minimum(d, rim), hub)


def wheel_bones(p):
    """1997 has no far hind wheel. It turns with the near one, on whose axle it is."""
    w = np.zeros((len(p), 30))
    hind, near = p[:, 2] > MID[2], p[:, 0] > MID[0]
    w[np.arange(len(p)), np.where(hind, 27, np.where(near, 28, 29))] = 1
    return w


BODY, FRAME = rigid(25), rigid(26)
LOW, HIGH = AXLE - 172, AXLE + 172
PARTS = dict(
    tub=(tub, BODY, 3.6, (420, 120, -450, 770, 364, 262), 3600),
    rail=(rail, BODY, 2.6, (418, 240, -452, 772, 368, 264), 2600),
    bedding=(bedding, BODY, 3.4, (430, 280, -440, 760, 362, 250), 2200),
    hood=(hood, BODY, 3, (424, 350, -448, 766, 686, -150), 5200),
    hoops=(hoops, BODY, 2.4, (405, 320, -332, 785, 690, -140), 2200),
    bar=(bar, BODY, 3, (395, 462, 418, 795, 494, 452), 500),
    arms=(arms, BODY, 2.4, (436, 320, 216, 754, 498, 456), 1500),
    chassis=(chassis, FRAME, 2.8, (350, -24, -384, 840, 148, 196), 2600),
    tyre_near=(tyre, wheel_bones, 3, (812, LOW, -468, 836, HIGH, 280), 2600),
    tyre_far=(tyre, wheel_bones, 3, (354, LOW, -468, 378, HIGH, 280), 2600),
    spokes_near=(spokes, wheel_bones, 2.2, (800, LOW + 10, -458, 848, HIGH - 10, 270), 3400),
    spokes_far=(spokes, wheel_bones, 2.2, (342, LOW + 10, -458, 390, HIGH - 10, 270), 3400),
)
