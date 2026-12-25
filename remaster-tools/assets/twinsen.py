"""Twinsen's shapes: smooth solids on the 1997 skeleton, as meshes with bone weights.

  py twinsen.py [--out FILE.npz]

Body 0 at rest, in its own units: y up, z forward, feet at 0, crown near 1240.
Every part is a distance field, so sleeves grow out of the jersey and ears out of
the head without a seam, and the same distances say how far a joint reaches.
Sections were read off the 1997 mesh; the face follows the game's own portraits.
blender/twinsen.py thins the meshes, paints them and writes the GLB.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes

ROOT = Path(__file__).resolve().parents[2]
GROUPS = 19


# ---------------------------------------------------------------- distances
def join(a, b, k):
    """Union with a fillet about k wide."""
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k / 4


def cut(a, b, k):
    """a without b."""
    return -join(-a, b, k)


def ball(p, c, r, tilt=0):
    """Ellipsoid; tilt turns it about x, its top going forward."""
    q = p - np.array(c, float)
    if tilt:
        s, t = np.sin(np.radians(tilt)), np.cos(np.radians(tilt))
        q = np.stack([q[..., 0], q[..., 1] * t + q[..., 2] * s, q[..., 2] * t - q[..., 1] * s], -1)
    r = np.broadcast_to(np.array(r, float), 3)
    a, b = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / r ** 2, axis=-1)
    return a * (a - 1) / np.maximum(b, 1e-9)


def tube(p, rows, flat=(1, 1, 1), steps=8):
    """A bent, tapering tube through rows of x, y, z, radius. Also how far along each point is."""
    rows = np.array(rows, float)
    n = np.arange(len(rows))
    fine = PchipInterpolator(n, rows)(np.linspace(0, n[-1], n[-1] * steps + 1)) if len(rows) > 2 else rows
    best, along = np.full(p.shape[:-1], 1e9), np.zeros(p.shape[:-1])
    s = np.array(flat, float)
    for i, (a, b) in enumerate(zip(fine, fine[1:])):
        q, ab = (p - a[:3]) / s, (b - a)[:3] / s
        t = np.clip(q @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(q - t[..., None] * ab, axis=-1) - (a[3] + t * (b[3] - a[3]))
        near = d < best
        best, along = np.where(near, d, best), np.where(near, (i + t) / (len(fine) - 1) * n[-1], along)
    return best, along


def loft(p, rows, edge=14, power=2.0):
    """Upright solid through sections of y, x centre, z centre, x radius, z radius."""
    rows = np.array(sorted(rows), float)
    y = p[..., 1]
    x0, z0, rx, rz = np.moveaxis(PchipInterpolator(rows[:, 0], rows[:, 1:])(np.clip(y, rows[0, 0], rows[-1, 0])), -1, 0)
    a, b = np.abs(p[..., 0] - x0) / rx, np.abs(p[..., 2] - z0) / rz
    side = ((a ** power + b ** power) ** (1 / power) - 1) * np.minimum(rx, rz)
    ends = np.maximum(rows[0, 0] - y, y - rows[-1, 0])
    return cut(side, -ends, edge)


def ring(p, c, big, thick, up=(0, 1, 0), squash=1.0):
    """Torus about the axis up; squash makes it narrower front to back."""
    up = np.array(up, float) / np.linalg.norm(up)
    q = (p - np.array(c, float)) / (1, 1, squash)
    h = q @ up
    return np.hypot(np.linalg.norm(q - h[..., None] * up, axis=-1) - big, h) - thick


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mirror(p):
    return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


# ---------------------------------------------------------------- the figure
ARM = [(131, 886, 35, 46), (172, 795, 34, 45), (199, 680, 44, 38), (212, 600, 57, 34), (219, 548, 65, 30)]
# The lock turns up to 136 degrees at its first joint and 75 at its second, which would
# pinch one bending skin flat. So it is three solids, round where they meet at the joints.
HAIR = [(0, 1236, -14, 31), (0, 1270, -30, 41), (0, 1290, -60, 45), (0, 1264, -88, 44), (0, 1244, -82, 42)]
LOCK = [(0, 1262, -89, 43.5), (0, 1234, -115, 40), (0, 1199, -133, 34)]
TIP = [(0, 1199, -133, 34), (0, 1160, -150, 26), (0, 1116, -152, 14), (0, 1084, -142, 3)]


def torso(p):
    return loft(p, [(622, 0, 45, 121, 101), (660, 0, 49, 122, 107), (740, 0, 50, 117, 105), (832, 0, 49, 123, 102),
                    (890, 0, 44, 126, 90), (930, 0, 39, 121, 74), (966, 0, 38, 92, 58), (996, 0, 44, 52, 46)], 16, 2.2)


def sleeve(p):
    return tube(mirror(p), ARM, (1, 1, 1.08))[0]


def jersey(p):
    q = mirror(p)
    d = join(torso(p), sleeve(p), 34)
    # A fold of wool gathers over the elbow, the belt and the cuff.
    d = join(d, ring(p, (0, 638, 46), 108, 15, squash=.88), 12)
    d = join(d, ring(q, (218, 556, 63), 25, 11, (-.1, .95, -.2)), 8)
    d = join(d, ring(p, (0, 990, 45), 48, 13, (0, .97, .22), .92), 14)
    return cut(d, tube(p, [(0, 950, 40, 40), (0, 1040, 58, 40)])[0], 6)


def pelvis(p):
    return loft(p, [(505, 0, 32, 100, 78), (540, 0, 34, 122, 96), (600, 0, 38, 118, 98), (650, 0, 44, 108, 92)], 30, 2.2)


def leg(p):
    return loft(mirror(p), [(38, 83, -24, 50, 68), (70, 83, -22, 48, 65), (140, 81, -9, 44, 58), (240, 79, 8, 47, 62),
                            (330, 77, 20, 51, 68), (430, 71, 27, 57, 80), (560, 63, 33, 58, 92)], 8, 2.1)


def trousers(p):
    d = join(pelvis(p), leg(p), 22)
    q = mirror(p)
    return join(d, ring(q, (83, 56, -23), 45, 9, squash=1.36), 10)


def shoe(p):
    q = mirror(p)
    turn = q - (92, 0, -10)
    q = np.stack([turn[..., 0] - turn[..., 2] * .10, turn[..., 1], turn[..., 2]], -1)
    d = join(ball(q, (0, 28, -26), (38, 34, 48)), ball(q, (0, 24, 78), (43, 36, 68)), 50)
    d = join(d, tube(q, [(0, 44, -14, 27), (0, 58, -12, 22)])[0], 18)
    return cut(d, q[..., 1] - 3, 8)


def sole(p):
    q = mirror(p)
    turn = q - (92, 0, -10)
    x, y, z = turn[..., 0] - turn[..., 2] * .10, turn[..., 1], turn[..., 2]
    q = np.stack([x, y * 0, z], -1)
    flat = join(ball(q, (0, 0, -32), (43, 45, 54)), ball(q, (0, 0, 78), (47, 45, 73)), 50)
    return cut(flat, 8 - np.abs(y - 8), 7)


EYE = (43, 1168, 113)
MOUTH = (0, 1069)


def skull(p):
    """An egg with the narrow end down and forward."""
    return join(ball(p, (0, 1170, 48), (77, 88, 88)), ball(p, (0, 1096, 90), (68, 74, 69)), 70)


def lids(p):
    """Half a shell over each eye, thick at its edge and lower towards the ear."""
    q = mirror(p)
    x, y, z = EYE
    above = q[..., 1] - (y + 20) + (q[..., 0] - x) * .08 + (q[..., 0] - x) ** 2 * .004
    return cut(ball(q, (x, y + 1, z), (41, 43, 39)), above, 6)


def lips(p):
    a = np.linspace(0, 2 * np.pi, 13)
    x, y = 23 * np.cos(a), np.where(np.sin(a) > 0, 9, 14) * np.sin(a)
    return tube(p, np.stack([x, MOUTH[1] + y + x * x * .004, 158 - x * x * .018 + y * .25, 4.5 + 0 * a], 1), steps=2)[0]


def head(p):
    q = mirror(p)
    d = join(skull(p), tube(p, [(0, 940, 40, 38), (0, 1000, 44, 36), (0, 1075, 60, 38)])[0], 24)
    d = join(d, ball(q, (78, 1130, 40), (12, 22, 18), -12), 8)             # ears
    d = cut(d, ball(q, (90, 1131, 45), (7, 13, 9), -12), 5)
    d = join(d, lids(p), 5)
    d = join(d, ball(p, (0, 1117, 171), (16, 21, 19)), 4)                  # nose
    d = join(d, lips(p), 7)
    return cut(d, ball(p, (0, MOUTH[1] - 2, 160), (20, 9.5, 15)), 3)


def eye(p):
    return ball(mirror(p), EYE, (36, 39, 34))


def hand(p):
    """Mitten-like and loosely closed: a palm, three fingers and a thumb, as in the portraits."""
    q = mirror(p)
    d = join(tube(q, [(217, 566, 62, 21), (220, 530, 66, 21)])[0], ball(q, (221, 508, 68), (21, 29, 32)), 16)
    for z, y, r in ((46, 456, 11.5), (68, 448, 12.5), (90, 455, 11.5)):
        d = join(d, tube(q, [(223, 498, z * .8 + 14, r + 1), (224, 474, z, r), (211, y, z + 1, r - 1.5)])[0], 7)
    return join(d, tube(q, [(213, 520, 88, 12), (204, 496, 106, 11.5), (200, 474, 108, 9.5)])[0], 8)


def hair(p):
    return tube(p, HAIR)[0]


def lock(p):
    return tube(p, LOCK)[0]


def tip(p):
    return tube(p, TIP)[0]


def band(p):
    return ring(p, (0, 1244, -16), 33, 10, (0, .90, -.43))


def belt(p):
    return loft(p, [(588, 0, 37, 128, 107), (630, 0, 42, 126, 108)], 8, 2.2)


# ---------------------------------------------------------------- bones
def blend(p, pairs):
    w = np.zeros((len(p), GROUPS))
    for g, v in pairs:
        w[:, g] += v
    return w / w.sum(1, keepdims=True)


def sides(p, right, left, v):
    """Group right on +x and left on -x, with nothing shared."""
    return [(right, v * (p[:, 0] >= 0)), (left, v * (p[:, 0] < 0))]


def waist(p):
    """How much goes with the chest. Trousers, belt and jersey share it, so they bend as one."""
    return step(p[:, 1], 540, 735)


def jersey_bones(p):
    arm = step(torso(p) - sleeve(p), -26, 34) * step(mirror(p)[:, 0], 92, 150)
    fore = step(-p[:, 1], -714, -622)
    low = 1 - waist(p)
    return blend(p, [(3, (1 - arm) * (1 - low)), (2, (1 - arm) * low), *sides(p, 4, 6, arm * (1 - fore)), *sides(p, 5, 7, arm * fore)])


def trousers_bones(p):
    down = step(-p[:, 1], -575, -455)
    shin = step(-p[:, 1], -392, -276)
    half = step(p[:, 0], -14, 14) * (p[:, 1] > 440) + (p[:, 0] >= 0) * (p[:, 1] <= 440)
    out = [(2, (1 - down) * (1 - waist(p))), (3, (1 - down) * waist(p))]
    for a, b, s in ((8, 9, half), (11, 12, 1 - half)):
        out += [(a, down * (1 - shin) * s), (b, down * shin * s)]
    return blend(p, out)


def belt_bones(p):
    return blend(p, [(2, 1 - waist(p)), (3, waist(p))])


def head_bones(p):
    up = step(p[:, 1], 985, 1046)
    return blend(p, [(3, 1 - up), (14, up)])


def rigid(*g):
    return lambda p: blend(p, [(g[0], np.ones(len(p)))] if len(g) == 1 else sides(p, *g, np.ones(len(p))))


# name: field, bones, grid step, box, triangles kept
PARTS = dict(
    jersey=(jersey, jersey_bones, 4, (-280, 520, -100, 280, 1030, 190), 5200),
    trousers=(trousers, trousers_bones, 4, (-164, 10, -150, 164, 670, 170), 3000),
    belt=(belt, belt_bones, 3.5, (-140, 576, -90, 140, 640, 162), 500),
    shoe=(shoe, rigid(10, 13), 3.5, (-160, -4, -110, 160, 116, 160), 1300),
    sole=(sole, rigid(10, 13), 3.5, (-170, -6, -120, 170, 24, 170), 700),
    head=(head, head_bones, 2.6, (-126, 890, -60, 126, 1268, 216), 7500),
    eye=(eye, rigid(14), 2.4, (-90, 1118, 70, 90, 1218, 156), 1000),
    hand=(hand, rigid(5, 7), 2.2, (-256, 430, 14, 256, 594, 126), 2400),
    hair=(hair, rigid(14), 2.8, (-70, 1160, -160, 70, 1360, 40), 1100),
    lock=(lock, rigid(15), 2.8, (-60, 1140, -190, 60, 1300, 0), 700),
    tip=(tip, rigid(16), 2.8, (-50, 1070, -200, 50, 1250, -80), 700),
    band=(band, rigid(14), 2.6, (-60, 1200, -76, 60, 1288, 44), 500),
)


def mesh(name):
    field, bones, h, box, keep = PARTS[name]
    lo, hi = np.array(box[:3], float) - 2 * h, np.array(box[3:], float) + 2 * h
    axes = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]
    d = field(np.stack(np.meshgrid(*axes, indexing="ij"), -1))
    assert min(d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min(), d[:, :, 0].min(), d[:, :, -1].min()) > 0, name + " leaves its box"
    v, f, _, _ = marching_cubes(d, 0, spacing=(h,) * 3)
    v += lo
    for _ in range(3):              # onto the exact surface, so flat steps of the grid do not show
        e = .5
        g = np.stack([field(v + e * np.eye(3)[k]) - field(v - e * np.eye(3)[k]) for k in range(3)], -1)
        v -= np.clip(field(v)[:, None], -h, h) * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6) * (2 * e)
    w = bones(v)
    assert np.isfinite(v).all() and np.isfinite(w).all() and ((w > 0).sum(1) <= 4).all(), name
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (n * v[f[:, 0]]).sum() < 0:  # volume, so outside is outside
        f = f[:, ::-1]
    return v.astype("f"), f.astype("i4"), w.astype("f"), keep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/art/twinsen.npz")
    a = ap.parse_args()
    out = {}
    with ProcessPoolExecutor(8) as pool:
        made = dict(zip(PARTS, pool.map(mesh, PARTS)))
    for name, (v, f, w, keep) in made.items():
        out.update({f"{name}/v": v, f"{name}/f": f, f"{name}/w": w, f"{name}/n": keep})
        print(f"{name:9}{len(f):8} triangles  x {v[:, 0].min():.0f}..{v[:, 0].max():.0f}  y {v[:, 1].min():.0f}..{v[:, 1].max():.0f}  z {v[:, 2].min():.0f}..{v[:, 2].max():.0f}")
    np.savez(a.out, **out)
