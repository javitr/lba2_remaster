"""The stone Dr. FunFrock of the house's secret room, and what the tomato left on him.

  py funfrock.py [--out FILE.npz]

Twinsen's old enemy in his robe: a head as big as the rest, a jaw to match, an
overhanging lip, brows in a V and one tuft of hair. The proportions are the 1997
statue's, the face is his figure's in the game. Game units, y up, looking to +z,
standing on 0. blender/den.py sets him on his plinth.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

from figure import ball, cut, join, loft, mirror, tube

ROOT = Path(__file__).resolve().parents[2]
LOW, HIGH = np.array([-420, -10, -350]), np.array([420, 1330, 430])
EYE = 86, 832, 208
TOMATO = 100, 940                  # where it hit, seen from the front


def robe(p):
    turn = np.arctan2(p[..., 0], p[..., 2])
    folds = 9 * np.sin(turn * 9 + .8 * np.sin(p[..., 1] * .012)) * np.clip((330 - p[..., 1]) / 330, 0, 1)
    d = loft(p, [(0, 0, 0, 238, 226), (60, 0, 4, 258, 246), (200, 0, 14, 268, 262), (340, 0, 14, 258, 256), (480, 0, 0, 236, 218),
                 (600, 0, -20, 205, 172), (700, 0, -30, 140, 130)], 34, 2.1)
    d = join(d, ball(p, (0, 270, 84), (226, 215, 214)), 60) + folds
    middle = 392 + 46 * np.clip(p[..., 2] / 240, 0, 1) * np.clip(1 - np.abs(p[..., 0]) / 240, 0, 1)
    return join(d, cut(d - 14, 22 - np.abs(p[..., 1] - middle), 14), 7)          # a sash, higher in front


def arms(q):
    """Sleeves with the elbows well back, the hands on his belly."""
    d = tube(q, [(165, 610, -36, 92), (272, 520, -84, 98), (300, 410, -40, 94), (272, 340, 80, 84), (238, 318, 160, 78)])[0]
    d = cut(d, ball(q, (222, 308, 206), (58, 62, 46)), 10)
    d = join(d, ball(q, (212, 306, 204), (48, 50, 56)), 6)
    for k in range(4):
        y = 340 - k * 24
        d = join(d, tube(q, [(200, y, 226, 17), (166, y - 4, 262, 17), (128, y - 8, 282 - k * 2, 14)])[0], 6)
    return d


def head(p):
    q = mirror(p)
    d = join(ball(p, (0, 862, -62), (208, 178, 212)), ball(p, (0, 1006, -108), (124, 84, 128)), 90)     # the crown
    d = join(d, loft(p, [(700, 0, 0, 214, 226), (790, 0, 6, 220, 226), (880, 0, 0, 206, 222), (950, 0, -20, 176, 196)], 40, 2.5), 50)
    jaw = loft(p, [(478, 0, 118, 120, 118), (505, 0, 124, 178, 172), (560, 0, 126, 222, 212), (640, 0, 112, 236, 226), (715, 0, 84, 226, 222)], 26, 2.7)
    d = join(d, jaw, 34)
    lip = tube(q, [(0, 716, 318, 41), (84, 710, 300, 40), (160, 694, 232, 34), (208, 672, 148, 20)])[0]
    d = join(d, lip, 14)
    d = cut(d, tube(q, [(0, 661, 350, 15), (92, 655, 338, 15), (168, 642, 298, 13), (206, 624, 262, 9)])[0], 10)      # the mouth, turned down
    d = join(d, tube(q, [(0, 628, 326, 26), (80, 624, 314, 24), (150, 608, 276, 14)])[0], 22)
    d = cut(d, tube(q, [(66, 792, 268, 9), (124, 744, 250, 10), (176, 690, 190, 7)])[0], 16)                         # from the nose to the jaw
    d = cut(d, ball(q, (88, 832, 236), (54, 34, 40)), 14)                                                            # sockets
    d = join(d, ball(q, EYE, 34), 4)
    d = cut(d, ball(q, (EYE[0] - 5, EYE[1] - 4, EYE[2] + 40), (13, 13, 14)), 3)
    d = join(d, tube(q, [(50, 800, 232, 11), (92, 791, 230, 12), (132, 804, 206, 8)])[0], 6)                        # bags under them
    d = join(d, tube(q, [(44, 846, 236, 9), (88, 862, 240, 13), (130, 856, 204, 8)])[0], 5)                          # the lid, half down
    brow = tube(q, [(12, 862, 244, 26), (70, 892, 234, 30), (130, 920, 200, 28), (178, 918, 138, 16)])[0]
    d = join(d, brow, 20)
    d = join(d, tube(p, [(0, 872, 230, 26), (0, 826, 264, 36), (0, 792, 294, 44)])[0], 22)                           # nose, broad at the foot
    d = join(d, ball(q, (42, 780, 258), (32, 28, 46)), 18)
    d = cut(d, ball(q, (24, 756, 284), (14, 12, 18)), 6)
    d = join(d, ball(p, (0, 752, 214), (112, 44, 84)), 24)                                                          # under it
    ear = cut(ball(q, (222, 826, -44), (28, 66, 46), -14), ball(q, (252, 826, -30), (18, 44, 28), -14), 8)
    d = join(d, ear, 10)
    for y, z in ((952, 196), (984, 160)):
        d = cut(d, tube(q, [(0, y - 8, z + 22, 5), (70, y, z + 10, 5), (124, y - 6, z - 26, 3)])[0], 10)             # a frown's furrows
    return d


def tuft(p):
    """One lock tied at the crown, opening into a fan of points."""
    d = tube(p, [(-34, 1098, -138, 13), (0, 1096, -110, 13), (34, 1098, -138, 13), (0, 1098, -168, 13), (-34, 1098, -138, 13)])[0]
    for x, y, z, w in ((0, 1262, -286, 38), (62, 1226, -262, 30), (-64, 1218, -270, 30), (30, 1232, -318, 30), (-34, 1226, -322, 30), (0, 1180, -336, 28)):
        mid = x * .78, 1090 + (y - 1090) * .5, -130 + (z + 130) * .42
        d = join(d, tube(p, [(0, 1070, -126, 22), (*mid, w), (x, y, z, 3)])[0], 7)
    return d


def funfrock(p):
    d = join(robe(p), arms(mirror(p)), 12)
    return cut(join(join(d, head(p), 9), tuft(p), 8), p[..., 1], 6)


def pulp(p, d):
    """A skin of tomato over his brow, run down past the eye."""
    x, y = p[..., 0] - TOMATO[0], p[..., 1] - TOMATO[1]
    t = np.arctan2(y, x)
    blot = np.hypot(x, y) - 62 - 13 * np.sin(5 * t + 1) - 9 * np.sin(9 * t)
    for u, long, w in ((-44, 120, 11), (-14, 205, 13), (20, 92, 10), (46, 150, 9)):
        at = np.clip(-y, 0, long)
        blot = np.minimum(blot, np.hypot(x - u - 5 * np.sin(at * .03), y + at) - w * (.75 + .55 * at / long))
    return np.maximum(np.maximum(d - 9, -d - 6), np.maximum(blot, 60 - p[..., 2]))


def slab(xs, step):
    axes = [xs] + [np.arange(l, u, step) for l, u in zip(LOW[1:], HIGH[1:])]
    p = np.stack(np.meshgrid(*axes, indexing="ij"), -1).astype(float)
    d = funfrock(p)
    return d.astype("f"), pulp(p, d).astype("f")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/art/funfrock.npz")
    ap.add_argument("--step", type=int, default=5, help="10 for a quick look")
    a = ap.parse_args()
    step = a.step
    with ProcessPoolExecutor(12) as pool:
        parts = list(pool.map(partial(slab, step=step), np.array_split(np.arange(LOW[0], HIGH[0], step), 24)))
    out = {}
    for name, k in (("stone", 0), ("pulp", 1)):
        d = np.concatenate([p[k] for p in parts])
        assert min(d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min(), d[:, :, 0].min(), d[:, :, -1].min()) > 0, name + " leaves its box"
        v, f, _, _ = marching_cubes(d, 0, spacing=(step,) * 3)
        out[name + "/v"], out[name + "/f"] = (v + LOW).astype("f"), f[:, ::-1].astype("i")
        print(name, len(f), "triangles", v.min(0) + LOW, v.max(0) + LOW)
        if k == 0:
            i, j = ((np.array(TOMATO) - LOW[:2]) / step).round().astype(int)
            out["tomato"] = np.array([*TOMATO, LOW[2] + step * np.nonzero(d[i, j] < 0)[0].max()], "f")
    out["eye"] = np.array(EYE, "f")
    np.savez(a.out, **out)
