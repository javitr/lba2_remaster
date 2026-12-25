"""The stone gnome of the house's secret room, as one smooth solid.

  py gnome.py [--out FILE.npz]

Sulking, arms crossed, his cap fallen back. Game units, y up, looking to +z,
standing on 0. blender/den.py sets it on its plinth.
"""
import argparse
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

from figure import ball, cut, join, mirror, ring, tube

ROOT = Path(__file__).resolve().parents[2]


def gnome(p):
    q = mirror(p)
    d = join(ball(p, (0, 235, 0), (228, 235, 205)), ball(p, (0, 470, -8), (190, 190, 165)), 80)
    d = join(d, ball(q, (105, 40, 95), (82, 52, 135)), 26)                         # shoes
    d = join(d, ring(p, (0, 330, 0), 205, 22, squash=.92), 14)                    # belt
    d = join(d, ball(p, (0, 690, 26), (172, 160, 160)), 40)                       # head
    d = join(d, tube(q, [(168, 560, -10, 74), (232, 440, 30, 70), (190, 372, 150, 62), (60, 420, 214, 54)])[0], 16)    # arms crossed
    d = join(d, tube(p, [(-150, 420, 186, 52), (-20, 440, 236, 52), (120, 470, 214, 50)])[0], 9)
    d = join(d, ball(q, (152, 478, 200), (46, 44, 48)), 10)                        # fists
    beard = join(ball(p, (0, 600, 130), (150, 120, 78)), ball(p, (0, 520, 168), (88, 86, 62)), 50)
    lines = 6 * np.sin(p[..., 0] * .075 + 1.2 * np.sin(p[..., 1] * .02))
    d = join(d, beard + lines, 12)
    d = join(d, tube(q, [(12, 668, 186, 30), (70, 650, 186, 27), (128, 628, 150, 12)])[0], 9)    # moustache
    d = join(d, ball(p, (0, 712, 200), (44, 42, 46)), 12)                          # nose
    d = cut(d, ball(q, (64, 748, 178), (40, 25, 34)), 8)
    d = join(d, ball(q, (62, 744, 150), (31, 27, 30)), 4)                          # eyes
    d = join(d, tube(q, [(14, 762, 192, 21), (70, 786, 180, 25), (124, 800, 132, 14)])[0], 12)   # a frown
    d = join(d, ball(q, (178, 712, 6), (30, 62, 40), -18), 14)                     # ears
    d = join(d, ring(p, (0, 818, 14), 158, 34, (0, 1, -.12)), 18)                 # cap
    cap = tube(p, [(0, 830, 10, 160), (0, 930, -14, 124), (0, 1010, -60, 88), (0, 1056, -130, 60), (0, 1050, -196, 42), (0, 1012, -236, 34)])[0]
    d = join(d, cap + 4 * np.sin(p[..., 1] * .06 + p[..., 0] * .02), 26)
    d = join(d, ball(p, (0, 986, -252), (46, 46, 46)), 12)
    return cut(d, p[..., 1], 6)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/art/gnome.npz")
    a = ap.parse_args()
    h, lo, hi = 7, np.array([-330, -14, -330]), np.array([330, 1130, 330])
    axes = [np.arange(l, u, h) for l, u in zip(lo, hi)]
    g = np.stack(np.meshgrid(*axes, indexing="ij"), -1).astype(float)
    d = np.concatenate([gnome(s) for s in np.array_split(g, 8)])
    v, f, _, _ = marching_cubes(d, 0, spacing=(h, h, h))
    np.savez(a.out, v=(v + lo).astype("f"), f=f[:, ::-1].astype("i"))
    print(len(f), "triangles", v.min(0) + lo, v.max(0) + lo)
