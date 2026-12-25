"""The island's street furniture, after the bodies of CITABAU.OBL: one function a piece, art/isle/models/NAME.npz.

    blender -b --factory-startup -P isle_street.py -- [NAME...]

Boxes and places are the original's (the collisions are), details are new. The numbers in the comments are the bodies'.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bmesh
import numpy as np
from mathutils import Vector
from isle_kit import GLOW, M, REPEAT, SWAY, Kit as Base

TEAL, LILAC, PALE, RED, PEACH, GOLD = (47, 147, 155), (146, 138, 160), (186, 184, 172), (210, 78, 72), (255, 176, 130), (226, 172, 74)
WOOD, WHITE, STEEL = (222, 210, 190), (255, 255, 255), (112, 148, 160)


# ------------------------------------------------------------------------------------------------ shapes

class Kit(Base):
    """A kit where a long bar whose only corners are buried in its neighbours can still be told how open it is."""
    def __init__(self, *a):
        super().__init__(*a)
        self.least = []

    def occlusion(self, *a, **kw):
        out = super().occlusion(*a, **kw)
        for i, j, v in self.least:
            out[i:j] = np.maximum(out[i:j], v)
        return out


def emit(k, bm, mat, tint, grain=(0, 1, 0), smooth=50, scale=1.0, flags=0, sway=0, wear=0.0, shift=None, least=0):
    """A bmesh with the texture's upright laid along `grain`. wear lightens the small faces: paint rubbed off the edges."""
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=.01, edges=bm.edges[:])
    bm.normal_update()
    limit, size, g = math.cos(math.radians(smooth)), REPEAT.get(mat, 1) * M * scale, Vector(grain).normalized()
    shift = k.rng.uniform(0, 1, 2) if shift is None else shift
    big = max((f.calc_area() for f in bm.faces), default=1)
    P, N, U, C, idx = [], [], [], [], []
    for f in bm.faces:
        n = f.normal
        side = g.cross(n)
        if side.length < .3:
            side = Vector((1, 0, 0)) if abs(n.x) < .8 else Vector((0, 0, 1))
        side = (side - n * side.dot(n)).normalized()
        down, i0 = n.cross(side), len(P)
        c = np.array(tint, float)
        if wear and f.calc_area() < big * .3:
            c = c + (np.array((235, 225, 208)) - c) * wear * k.rng.uniform(.4, 1.2)
        for v in f.verts:
            s = Vector()
            for h in v.link_faces:
                if h.normal.dot(n) >= limit:
                    s += h.normal * h.calc_area()
            P.append(v.co[:]); N.append((s.normalized() if s.length else n)[:]); C.append(c)
            U.append((v.co.dot(side) / size + shift[0], v.co.dot(down) / size + shift[1]))
        idx += [(i0, i0 + i, i0 + i + 1) for i in range(1, len(f.verts) - 1)]
    s = [sway(p) for p in P] if callable(sway) else sway
    k._add(P, N, U, np.clip(C, 0, 255), mat, flags, s, idx)
    if least:
        end = sum(map(len, k.pos))
        k.least.append((end - len(P), end, least))
    bm.free()


def skin(k, rings, mat, tint, caps=(True, True), closed=False, **kw):
    """Rings of as many points each, joined."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rows[0])
    for a, b in list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else []):
        for i in range(n):
            bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    if not closed:
        for on, r in zip(caps, (rows[0], rows[-1])):
            if on:
                bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    emit(k, bm, mat, tint, **kw)


def rect(w, h, c=6):
    a, b = w / 2, h / 2
    c = min(c, a * .8, b * .8)
    return [(a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b)]


def circ(r, n=8, flat=1.0):
    return [(r * math.cos(2 * math.pi * (i + .5) / n), r * flat * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]


def sweep(k, path, secs, mat, tint, up=(0, 1, 0), closed=False, **kw):
    """A section [(across, up)], or one for each point, carried along a path."""
    path = [np.array(p, float) for p in path]
    secs = secs if isinstance(secs[0], list) else [secs] * len(path)
    rings, n = [], len(path)
    for i, (p, s) in enumerate(zip(path, secs)):
        d = path[(i + 1) % n] - path[i - 1] if closed else path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        side = np.cross(up, d)
        side /= np.linalg.norm(side)
        v = np.cross(d, side)
        rings.append([p + side * a + v * b for a, b in s])
    kw.setdefault("grain", path[-1] - path[0] if not closed else (0, 1, 0))
    skin(k, rings, mat, tint, closed=closed, **kw)


def beam(k, a, b, w, h, mat, tint, c=8, ends=True, up=(0, 1, 0), **kw):
    """A timber from a to b, w across and h high, with soft edges."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    if ends:
        s = rect(w - 1.4 * c, h - 1.4 * c, c * .6)
        sweep(k, [a, a + d * c, b - d * c, b], [s, rect(w, h, c), rect(w, h, c), s], mat, tint, up=up, **kw)
    else:
        sweep(k, [a, b], rect(w, h, c), mat, tint, up=up, **kw)


def stack(k, at, levels, mat, tint, n=0, c=8, bottom=False, turn=0, **kw):
    """Levels (half width, half depth, height) one above the other: square with cut corners, or n-sided."""
    rings = []
    for hx, hz, y in levels:
        pts = rect(2 * hx, 2 * hz, c) if not n else [(hx * math.cos(2 * math.pi * i / n + turn), hz * math.sin(2 * math.pi * i / n + turn)) for i in range(n)]
        rings.append([(at[0] + x, at[1] + y, at[2] + z) for x, z in pts])
    kw.setdefault("smooth", 38 if not n else 44)
    skin(k, rings, mat, tint, caps=(bottom, True), **kw)


def turned(k, at, levels, mat, tint, n=16, **kw):
    stack(k, at, [(r, r, y) for r, y in levels], mat, tint, n=n, **kw)


def ball(k, at, r, mat, tint, n=12, rows=6, squash=1.0, **kw):
    a = np.linspace(-math.pi / 2, math.pi / 2, rows + 1)
    lv = [(max(r * math.cos(t), r * .04), r * squash * math.sin(t)) for t in a]
    turned(k, at, lv, mat, tint, n=n, smooth=80, **kw)


def plate(k, outline, z0, z1, mat, tint, c=5, axis="z", grain=(0, 1, 0), **kw):
    """An outline [(x, y)] as thick as z0..z1; with axis "x" it is [(z, y)] and x0..x1."""
    bm = bmesh.new()
    put = (lambda a, b, t: (a, b, t)) if axis == "z" else (lambda a, b, t: (t, b, a))
    f = bm.faces.new([bm.verts.new(put(a, b, z0)) for a, b in outline])
    for v in bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co = put(*(v.co.x if axis == "z" else v.co.z, v.co.y), z1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if c:
        flat = [e for e in bm.edges if len(e.link_faces) == 2 and any(len(q.verts) == len(outline) for q in e.link_faces)]
        bmesh.ops.bevel(bm, geom=flat, offset=c, segments=1, affect="EDGES", profile=.5)
    emit(k, bm, mat, tint, grain=grain, **kw)


def curve(points, n):
    """A smooth line of n points through a few (Catmull-Rom)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(points) - 1, n):
        i = min(int(t), len(points) - 2)
        u, (a, b, c, d) = t - i, p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def scroll(k, points, r0, r1, mat, tint, n=6, sides=6, flat=1.0, **kw):
    """A tapering bent rod."""
    path = curve(points, n)
    radii = np.linspace(r0, r1, n)
    d = path[-1] - path[0]
    up = (1, 0, 0) if abs(d[0]) < .3 * np.linalg.norm(d) else (0, 0, 1)
    sweep(k, path, [circ(r, sides, flat) for r in radii], mat, tint, up=up, smooth=70, **kw)


def cloth(k, grid, mat, tint, thick=5, sway=0, **kw):
    """Rows of points as a cloth seen from both sides; tint is one colour or a colour for each strip between rows."""
    g = np.array(grid, float)
    du, dv = np.gradient(g, axis=1), np.gradient(g, axis=0)
    nrm = np.cross(du, dv)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-9)
    for s in (1, -1):
        q, n, m = g + nrm * s * thick / 2, nrm * s, g.shape[1]
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.mean(0), axis=0), axis=1))]
        v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.mean(1), axis=0), axis=1))]
        size = REPEAT.get(mat, 1) * M
        for r in range(len(g) - 1):
            c = tint if np.ndim(tint) == 1 else tint[r]
            P, N = np.concatenate([q[r], q[r + 1]]), np.concatenate([n[r], n[r + 1]])
            U = [(a / size, b / size) for b in v[r:r + 2] for a in u]
            idx = [t for i in range(m - 1) for t in (((i, i + 1, m + i + 1), (i, m + i + 1, m + i)) if s > 0 else ((i, m + i + 1, i + 1), (i, m + i, m + i + 1)))]
            k._add(P, N, U, c, mat, SWAY if sway else 0, [sway(p) for p in P] if sway else 0, idx)


def strip(k, g, side, tint, flags, sway):
    """Two rows of points filled, facing +z or -z: paint on a cloth."""
    P, m = np.concatenate(g), len(g[0])
    idx = [t for i in range(m - 1) for t in ((i, m + i, m + i + 1), (i, m + i + 1, i + 1))]
    k._add(P, np.tile((0, 0, side), (len(P), 1)), np.zeros((len(P), 2)), tint, "plain", flags, [sway(p) for p in P], idx if side > 0 else [t[::-1] for t in idx])


def ring_path(at, r, n, axis="z", squash=1.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    if axis == "z":
        return [(at[0] + r * math.cos(t), at[1] + r * squash * math.sin(t), at[2]) for t in a]
    return [(at[0] + r * math.cos(t), at[1], at[2] + r * squash * math.sin(t)) for t in a]


# ------------------------------------------------------------------------------------------------ pieces

def bin():
    """36: a litter bin, teal, with a lilac collar in eight petals and a teal lid."""
    k, at = Kit("bin", "5883bdef76d2"), (170, 0, 0)
    turned(k, at, [(166, 0), (180, 12), (180, 34), (164, 46), (168, 232), (150, 275)], "plain", TEAL, n=16)
    n, rings = 16, []
    for r, y, a in ((158, 226, .10), (204, 262, .11), (200, 288, .08), (150, 334, .03), (104, 368, 0), (92, 384, 0)):
        rings.append([(170 + math.cos(t) * r * (1 + a * math.cos(8 * t)), y - 150 * a * math.cos(8 * t), math.sin(t) * r * (1 + a * math.cos(8 * t)))
                      for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    skin(k, rings, "plain", LILAC, caps=(False, False), smooth=60)
    turned(k, at, [(96, 376), (160, 418), (182, 434), (180, 450), (140, 492), (70, 522), (30, 530), (34, 542), (20, 550)], "plain", (52, 160, 170), n=16)
    return k


def _post(k, z0, z1):
    zc, h = (z0 + z1) / 2, (z1 - z0) / 2
    stack(k, (-28, 0, zc), [(h, h, 0), (h + 1, h + 1, 30), (h - 5, h - 5, 60), (h - 6, h - 6, 700), (h, h, 715), (h, h, 772), (h - 14, h - 14, 786), (10, 10, 936), (4, 4, 944)],
          "plain", PALE, c=12, wear=.35)


def _fence(name, key, rails):
    k = Kit(name, key)
    _post(k, *((-55, 111) if rails else (-111, 55)))
    if rails:
        for y, dip in ((166, -5), (610, 5)):
            sweep(k, [(40, y, 28), (300, y + dip, 28), (600, y - dip, 28), (889, y, 28)], [rect(110, h, 11) for h in (106, 102, 104, 106)], "plain", (178, 177, 166), wear=.3, caps=(False, True))
            for z in (-32, 88):                                 # the pegs that hold it, through the post
                ball(k, (-28, y, z + (z > 0) * 21 - (z < 0) * 21), 17, "plain", (140, 136, 124), n=6, rows=3)
    return k


def fence():
    """83: a post and two rails, 1 m to the next one."""
    return _fence("fence", "6c4f566cf71c", True)


def fence_end():
    """84: the last post."""
    return _fence("fence_end", "509b1a99d0e1", False)


def wall_low():
    """35: a balustrade: white lattice in a stone frame that sags to a carved medallion."""
    k, stone, white = Kit("wall_low", "f5903f04888e"), (236, 234, 226), (206, 200, 184)
    top = lambda x: 850 + 100 * (1 - math.cos(math.pi * min(abs(x + 100) / 1700, 1))) / 2 - 2 * (abs(x + 100) < 250)
    for x in (-1850, 1650):
        stack(k, (x, 0, 0), [(52, 104, 0), (52, 104, 70), (46, 94, 84), (46, 94, 940), (52, 104, 952), (48, 92, 1003)], "marble", stone, c=10)
        turned(k, (x, 0, 0), [(46, 1000), (36, 1026)], "marble", stone, n=10)
        ball(k, (x, 1105, 0), 92, "marble", stone, n=10, rows=5)
    sweep(k, [(-1810, 50, 0), (1610, 50, 0)], rect(196, 100, 14), "marble", stone, caps=(False, False), least=.7)
    sweep(k, [(x, top(x) - 2, 0) for x in np.linspace(-1810, 1610, 13)], [(98, -18), (98, 26), (70, 46), (-70, 46), (-98, 26), (-98, -18), (-70, -48), (70, -48)], "marble", stone, caps=(False, False), smooth=40)
    for a, b in ((-1840, -275), (75, 1640)):                   # the lattice, two layers of slats across each other
        for s in (1, -1):
            for x0 in np.arange(a - 900, b + 900, 172) + 40:
                p = []
                for t in np.linspace(0, 1, 40):
                    x, y = x0 + s * t * 860 + (0 if s > 0 else 430), 90 + t * 860
                    if a <= x <= b and y < top(x) - 14:
                        p.append((x, y))
                if len(p) > 3:
                    z = 11 * s
                    d = np.array((1, s)) / 2 ** .5 * 20
                    q = [np.array(p[0]), np.array(p[-1])]
                    skin(k, [[(e[0] + d[1] * u, e[1] - d[0] * u, z + v) for u, v in ((-1, -9), (1, -9), (1, 9), (-1, 9))] for e in q], "plain", white, caps=(False, False), least=.85)
    plate(k, [(-288, 90), (88, 90), (132, 400), (184, 810), (-384, 810), (-332, 400)], -58, 58, "marble", (226, 222, 212), c=12)
    for s in (1, -1):
        z = 60 * s
        sweep(k, ring_path((-100, 560, z), 158, 12), circ(19, 3), "marble", stone, up=(0, 0, 1), closed=True, smooth=80)
        for i in range(6):
            t = i * math.pi / 3 + .52
            c, d = np.array((math.cos(t), math.sin(t))), np.array((-math.sin(t), math.cos(t)))
            ring = [np.array((-100, 560)) + c * u + d * v for u, v in ((30, 0), (84, 38), (134, 0), (84, -38))]
            skin(k, [[(*p, 56 * s) for p in ring], [(*(p * .55 + (np.array((-100, 560)) + c * 82) * .45), 82 * s) for p in ring]], "marble", stone, caps=(False, True), smooth=70)
        ball(k, (-100, 560, z), 34, "marble", stone, n=8, rows=4)
        for m in (1, -1):                                       # two scrolls under the flower
            path = curve([(-100, 170, z), (-100 + m * 70, 165, z), (-100 + m * 125, 225, z), (-100 + m * 90, 300, z), (-100 + m * 45, 268, z), (-100 + m * 72, 236, z)], 7)
            sweep(k, path, [circ(r, 3) for r in np.linspace(22, 10, 7)], "marble", stone, up=(0, 0, 1), smooth=80)
    return k


def trestle():
    """55: one end of a barbed wire barrier: two timbers crossed and lashed, a steel roller in the fork for the wire."""
    k = Kit("trestle", "f284abd1ab76")
    for s, z, w in ((1, 17, 82), (-1, 17, 74)):
        x = lambda y: s * (-250 + 500 * min(y, 833) / 833)
        rings = []
        for y, hw in ((0, 80), (18, 84), (416, 80), (806, 84), (833, 76)):
            c = 11 if 0 < y < 833 else 16
            rings.append([(x(y) + u, y + (6 * s if y > 800 else 0), z + v) for u, v in rect(2 * hw, 2 * w, c)])
        skin(k, rings, "planks", WOOD if s > 0 else (196, 176, 158), grain=(s * 500, 833, 0), caps=(False, True))
        for y in (120, 712):                                    # a brass strap on each arm
            sweep(k, [(x(y - 13), y - 13, z), (x(y + 13), y + 13, z)], rect(172, 2 * w + 12, 12), "plain", GOLD, up=(1, 0, 0), smooth=30)
    for i, y in enumerate((372, 402, 432, 462)):                # the lashing
        a, d = 104 + abs(y - 416) * .75, 94
        tilt = 9 * (-1) ** i
        path = [(-a, y - tilt, -d + 30), (-a + 22, y - tilt, -d + 17 - 11), (a - 22, y + tilt, -d + 17 - 11), (a, y + tilt, -d + 40), (a, y + tilt, d - 6), (a - 22, y - tilt, d + 14), (-a + 22, y + tilt, d + 14), (-a, y, d - 6)]
        sweep(k, path, circ(17, 4), "plain", (212, 170, 96), closed=True, smooth=80)
    sweep(k, [(0, 632, -72), (0, 632, -60), (0, 632, 94), (0, 632, 106)], [circ(48, 10), circ(62, 10), circ(62, 10), circ(48, 10)], "plain", STEEL, smooth=40)
    return k


def coil():
    """56: a roll of barbed wire, stretched between two trestles."""
    k, steel = Kit("coil", "a108c2a6700f"), (222, 227, 230)
    at = lambda t: np.array((-792 + 1584 * t, 479 + 209 * math.cos(2 * math.pi * 4 * t), 209 * math.sin(2 * math.pi * 4 * t)))
    n = 76
    path = [at(t) + k.rng.uniform(-3, 3, 3) for t in np.linspace(0, 1, n + 1)]
    sweep(k, path, circ(16, 4), "plain", steel, up=(1, .1, .05), smooth=100)
    for i in range(2, n, 3):
        p, d = path[i], path[i + 1] - path[i - 1]
        d /= np.linalg.norm(d)
        a = np.cross(d, k.rng.normal(size=3))
        a /= np.linalg.norm(a)
        for v in (a, np.cross(d, a)):
            e, f = np.cross(d, v) * 7, d * 7
            q = p + d * 6
            skin(k, [[q - v * 46 + e * s + f * c for s, c in ((0, .2), (.2, 0), (0, -.2))], [q + e * s + f * c for s, c in ((0, 1), (1, -.5), (-1, -.5))],
                     [q + v * 46 + e * s + f * c for s, c in ((0, .2), (.2, 0), (0, -.2))]], "plain", (232, 236, 238), caps=(False, False), smooth=80)
    return k


def lamp():
    """34 and the storm island's 26: a cast iron street lamp; four leaves hold a globe."""
    k, iron = Kit("lamp", "cd15fa156db1", "74094338298d"), (166, 150, 145)
    stack(k, (0, 0, 0), [(277, 337, 0), (277, 337, 20), (262, 318, 30), (172, 176, 62), (218, 220, 92), (222, 225, 146), (206, 208, 158), (84, 84, 206), (70, 70, 226)], "plain", iron, c=22)
    turned(k, (0, 0, 0), [(68, 220), (88, 246), (64, 290), (60, 700), (58, 1080), (80, 1100), (80, 1118), (56, 1140), (52, 1860), (80, 1884), (80, 1902), (58, 1930), (108, 2030), (62, 2110),
                          (90, 2190), (178, 2240), (170, 2264)], "plain", iron, n=8, wear=.15)
    for i in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[i]
        put = lambda r, y: (c * r, y, s * r)
        spine = curve([put(56, 2020), put(196, 2060), put(292, 2196), put(384, 2310), put(436, 2440), put(438, 2536), put(486, 2580), put(546, 2546)], 9)
        w = [(84, 70), (100, 80), (124, 92), (142, 98), (140, 90), (116, 72), (90, 54), (58, 36), (16, 12)]
        sweep(k, spine, [circ(a / 2, 6, b / a) for a, b in w], "plain", iron, up=(-s, 0, c), smooth=75)
        scroll(k, [put(420, 2380), put(486, 2392), put(548, 2446), put(540, 2492)], 38, 8, "plain", iron, n=4, sides=5)       # the leaf's side curl
        ball(k, put(196, 1988), 30, "plain", iron, n=6, rows=3)
        scroll(k, [put(56, 1960), put(130, 1950), put(196, 1988)], 20, 16, "plain", iron, n=3, sides=5)
    a = np.linspace(-1.2, math.pi / 2, 9)
    turned(k, (0, 2510, 0), [(max(278 * math.cos(t), 6), 278 * math.sin(t)) for t in a], "plain", (255, 234, 192), n=16, smooth=80, flags=GLOW)
    return k


def chain():
    """80: two marble bollards and the green rail between them."""
    k = Kit("chain", "8b34bc1ba001")
    for s in (-1, 1):
        stack(k, (1076.5 * s, 0, -154), [(226, 226, 0), (230, 230, 10), (230, 230, 38), (218, 218, 48), (150, 150, 146), (142, 142, 158), (92, 92, 164), (78, 78, 186), (76, 76, 276), (92, 92, 298), (142, 142, 304), (152, 152, 314),
                                         (222, 222, 428), (230, 230, 440), (230, 230, 468), (214, 214, 478), (92, 92, 528), (70, 70, 538)], "marble", WHITE, c=16, turn=0)
        sweep(k, [(s * 1002, 230, -154), (s * 978, 230, -154), (s * 962, 230, -154)], [circ(62, 10), circ(62, 10), circ(50, 10)], "plain", (52, 118, 100), smooth=40)
    sweep(k, curve([(-985, 230, -154), (-500, 225, -152), (0, 223, -155), (500, 226, -154), (985, 230, -154)], 7), circ(41, 10), "plain", (59, 150, 125), smooth=60, caps=(False, False))
    return k


def sign():
    """11: a signpost: planks cut to an arrow, with a carved plaque on both sides."""
    k = Kit("sign", "0118fd9b3fe4")
    stack(k, (0, 0, 0), [(106, 50, 0), (100, 46, 200), (98, 46, 700), (102, 48, 1190), (84, 36, 1240)], "planks", (200, 188, 168), c=14, smooth=50)
    brown = (232, 218, 192)
    for y0, y1, xa, xb, r in ((598, 768, -372, 376, .012), (774, 950, -378, 545, -.006), (956, 1132, -366, 370, .010)):
        plate(k, [(x, y + x * r) for x, y in ((xa, y0 + 8), (xa + 12, y0), (xb - 8, y0 + 3), (xb, y0 + 14), (xb - 4, y1 - 10), (xb - 14, y1), (xa + 14, y1 - 4), (xa + 3, y1 - 14))], -54, 54, "planks", np.array(brown) * k.rng.uniform(.9, 1.05), c=9, grain=(1, 0, 0))
    plate(k, [(536, 658), (552, 650), (752, 852), (754, 872), (554, 1078), (538, 1070)], -52, 52, "planks", brown, c=9, grain=(0, 1, 0))
    for s in (1, -1):
        out = [(-108, 650), (108, 650), (268, 704), (268, 1024), (108, 1079), (-108, 1079), (-268, 1024), (-268, 704)]
        plate(k, out, 50 * s, 61 * s, "plain", (160, 122, 88), c=4)
        plate(k, [(x * .93, 864 + (y - 864) * .92) for x, y in out], 58 * s, 65 * s, "plain", (232, 228, 214), c=3)
        lines = [[(-190, 790), (-120, 815), (-50, 785), (20, 812), (90, 786), (190, 806)], [(-150, 740), (-70, 760), (10, 735), (90, 757), (150, 738)],      # water, a hill and the sun
                 [(-200, 850), (-110, 890), (-30, 985), (50, 900), (120, 935), (200, 850)]]
        for q in lines:
            sweep(k, [(x, y, 65 * s) for x, y in curve(q, 9)], [(5, 0), (0, 4), (-5, 0), (0, -4)] if s > 0 else [(5, 0), (0, 4), (-5, 0), (0, -4)], "plain", (128, 104, 84), up=(0, 0, 1), smooth=80, caps=(False, False))
        sweep(k, ring_path((120, 1000, 65 * s), 26, 8), circ(5, 4), "plain", (128, 104, 84), up=(0, 0, 1), closed=True)
        for x, y in ((-335, 690), (-335, 865), (-335, 1040), (332, 690), (332, 1040)):
            ball(k, (x, y, 55 * s), 13, "iron", (150, 150, 155), n=6, rows=3)
    return k


def frame():
    """5, 20 and 8: a notice stand: a blank white cloth on a wooden rail between two wrought iron ends."""
    k = Kit("frame", "b751b42550d2", "430532096383")
    for s in (-1, 1):
        x = 390.5 * s
        put = lambda z, y: (x, y, z)
        stack(k, (x, 0, 0), [(21, 26, 0), (21, 26, 210), (18, 20, 234), (18, 20, 594), (25, 30, 610), (25, 30, 680), (17, 18, 712), (28, 32, 738), (4, 4, 802)], "plain", LILAC, c=7, bottom=True, smooth=45)
        for d in (-1, 1):                                       # leaves cut from thick plate: a foot below, a fleuron above
            foot = [(14, 24), (82, 60), (164, 38), (288, 0), (262, 36), (212, 78), (204, 118), (184, 148), (162, 114), (124, 104), (120, 158), (102, 208), (72, 160), (14, 148)]
            head = [(14, 618), (70, 634), (122, 640), (204, 616), (204, 646), (176, 682), (138, 696), (144, 740), (98, 722), (66, 698), (14, 706)]
            for o in (foot, head):
                plate(k, [(d * z, y) for z, y in o][::d], x - 17, x + 17, "plain", LILAC, c=6, axis="x", wear=.1)
    beam(k, (-384, 644, 0), (384, 638, 0), 44, 46, "planks", (255, 236, 200), c=9, least=.8)
    wave = lambda x, y: 9 * math.sin(x / 74 + 1) * (617 - y) / 535 + 5 * math.sin(x / 41)
    hang = lambda p: 110 * max(0, (600 - p[1]) / 520) ** 1.2
    xs = np.linspace(-240, 240, 11)
    rows = [600, 585, 480, 350, 220, 112, 96]
    edge = (176, 170, 190)
    cloth(k, [[(x * (1 + .02 * (600 - y) / 500), y + 5 * math.cos(x / 120 * math.pi) * (y > 580) - 4 * math.sin(x / 90) * (y < 120), wave(x, y)) for x in xs] for y in rows], "plain",
          [edge] + [(238, 236, 230)] * 4 + [edge], sway=hang)
    for x in np.linspace(-224, 224, 5):                         # rings round the rail
        sweep(k, [(x, 618 + 42 * math.sin(t), 38 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 8)[:-1]], circ(6, 3), "plain", GOLD, up=(1, 0, 0), closed=True, smooth=80)
    for i, y in enumerate((520, 476, 432, 344, 300, 256, 212)):  # a notice nobody can read, painted on both sides
        w = (110, 175, 150, 180, 165, 180, 90)[i]
        for side in (1, -1):
            g = [[(x, y + h + 5 * math.sin(x / 23 + i * 2), wave(x, y) + 5.5 * side) for x in np.linspace(-w, w, 6)] for h in (6, -6)]
            strip(k, g, side, (196, 192, 206), SWAY, hang)
    return k


def box():
    """37: a stone pedestal with a stepped white cap."""
    k, grey, white = Kit("box", "6c7f31eccec4"), (206, 196, 190), WHITE
    stack(k, (0, 0, 0), [(286, 238, 0), (287, 239, 70), (276, 228, 84), (268, 220, 96)], "marble", grey, c=14)
    stack(k, (0, 0, 0), [(266, 218, 90), (266, 218, 150), (266, 218, 550), (266, 218, 604)], "marble", grey, c=20)
    stack(k, (0, 0, 0), [(268, 220, 596), (287, 239, 616), (287, 239, 652)], "marble", grey, c=14)
    for s in (-1, 1):                                           # a raised panel on each side
        plate(k, [(-190, 160), (190, 160), (190, 540), (-190, 540)], s * 210, s * 232, "marble", (222, 212, 206), c=12)
        plate(k, [(-146, 160), (146, 160), (146, 540), (-146, 540)], s * 258, s * 280, "marble", (222, 212, 206), c=12, axis="x")
    stack(k, (0, 0, 0), [(300, 252, 640), (333, 285, 654), (335, 287, 668), (335, 287, 730), (326, 278, 743), (290, 242, 746), (287, 239, 760), (285, 237, 788), (240, 146, 862), (196, 100, 866), (192, 96, 876), (190, 94, 908), (146, 50, 956), (138, 42, 959)],
          "marble", white, c=14)
    return k


def _slat(k, y0, y1, z0, z1, lean=0, shade=1.0):
    y, z = (y0 + y1) / 2, (z0 + z1) / 2
    e = k.rng.uniform(-3, 3, 2)
    beam(k, (-779, y + e[0], z), (779, y + e[1], z), z1 - z0, y1 - y0, "plain", np.array(RED) * shade, c=13, up=(0, math.cos(lean), math.sin(lean)), wear=.28)
    for x in (-389, 389):                                       # a bolt over each foot
        ball(k, (x, y + (y1 - y0) / 2 * math.cos(lean), z), 14, "plain", (120, 116, 112), n=6, rows=2, squash=.4) if y < 262 and z > -200 else ball(k, (x, y, z1 - 2), 14, "plain", (120, 116, 112), n=6, rows=4)


def bench_low():
    """81: a bench's seat, three red slats on two stone feet. With 82 behind it, it has a back."""
    k = Kit("bench_low", "66a525147218")
    for y0, y1, z0, z1, s in ((133, 257, 64, 129, 1), (194, 259, -64, 0, .95), (194, 259, -194, -129, 1.03)):
        _slat(k, y0, y1, z0, z1, shade=s)
    for x in (-389, 389):
        plate(k, [(129, 0), (129, 40), (84, 66), (52, 104), (64, 194), (-196, 194), (-256, 152), (-259, 44), (-196, 0)], x - 64, x + 64, "marble", (196, 194, 186), c=14, axis="x")
    return k


def bench():
    """82: the back that stands behind 81: four red slats on two bent iron arms."""
    k = Kit("bench", "7ca161c6a6cb")
    for y0, y1, z0, z1, s, l in ((196, 322, -322, -261, 1, -.08), (363, 428, -387, -326, .95, -.14), (493, 558, -389, -330, 1.03, -.14), (599, 725, -452, -391, 1, -.16)):
        _slat(k, y0, y1, z0, z1, l, s)
    for x in (-389, 389):
        path = curve([(x, 100, -270), (x, 96, -390), (x, 168, -500), (x, 300, -580), (x, 440, -596), (x, 556, -560), (x, 640, -462)], 12)
        w = [(126, 130)] * 2 + [(122, 96)] * 6 + [(112, 84), (100, 70), (88, 54), (76, 34)]
        sweep(k, path, [[(q, p) for p, q in rect(a, b, 14)] for a, b in w], "marble", (196, 194, 186), up=(1, 0, 0), smooth=55)
        for y0, z0, y1, z1 in ((250, -548, 262, -318), (440, -580, 460, -384)):
            beam(k, (x, y0, z0), (x, y1, z1), 60, 34, "plain", (150, 148, 140), c=8, ends=False, least=.55)
    return k


def brazier():
    """42: a basket of peach staves in a teal hoop; eight of them open like petals."""
    k = Kit("brazier", "12874af6bc15")
    rings = [[(r * math.cos(a), y, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)] for r, y in ((160, 440), (150, 420), (146, 130), (10, 128))]
    bm = bmesh.new()                                            # the inside, seen from above
    rows = [[bm.verts.new(p) for p in r] for r in rings]
    for a, b in zip(rows, rows[1:]):
        for i in range(16):
            bm.faces.new((a[i], a[(i + 1) % 16], b[(i + 1) % 16], b[i]))
    bm.normal_update()
    if next(iter(bm.faces)).normal.dot(Vector(rings[0][0]) - Vector((0, 440, 0))) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    emit(k, bm, "plain", (176, 108, 78), smooth=60)
    for i in range(16):
        a = 2 * math.pi * (i + .5) / 16
        o, t = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        petal, shade = i % 2 == 0, k.rng.uniform(.9, 1.06)
        lv = [(174, 0, 34), (186, 200, 38), (182, 392, 36)]
        lv += [(186, 462, 40), (232, 540, 47), (284, 588 + k.rng.uniform(-8, 4), 50)] if petal else [(180, 440 + k.rng.uniform(-6, 6), 32)]
        th, r = 13, []
        for j, (rad, y, w) in enumerate(lv):
            dn = np.array((0, 1, 0)) * (.35 if petal and j >= 3 else 0)
            r.append([o * (rad + u * th) - dn * u * th + t * v * w + (0, y, 0) for u, v in ((1, -.82), (1, .82), (.2, 1), (-1, .9), (-1, -.9), (.2, -1))])
        skin(k, r, "plain", np.array(PEACH) * shade, caps=(False, True), smooth=48, wear=.12)
    sweep(k, ring_path((0, 405, 0), 199, 16, "y"), rect(14, 46, 5), "plain", TEAL, closed=True, smooth=60)
    sweep(k, ring_path((0, 60, 0), 195, 16, "y"), rect(14, 32, 4), "plain", TEAL, closed=True, smooth=60)
    return k


def table():
    """57: a long table under a pale cloth with a hem in yellow stripes."""
    k, n = Kit("table", "cff6330a07a1"), 64
    base = []
    for hx, hz, c in ((1000, 666, 40), (1054, 722, 120)):       # the same number of points on the board's outline and on the hem's
        a = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / n
        e = 16 if c < 60 else 8
        base.append(np.stack([hx * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / e), hz * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / e)], 1))
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / n
    corner = np.exp(-((np.abs(np.cos(a)) - .83) / .13) ** 2)
    fold = .55 * np.sin(a * 17) + .45 * np.sin(a * 11 + 1.3) + corner * 1.2 * np.cos((np.abs(np.arctan2(np.sin(a), np.cos(a))) - .59) * 14)
    def ring(y):
        d = max(0, (715 - y) / 715)
        out = base[0] + (base[1] - base[0]) * d ** .8
        nrm = out / np.linalg.norm(out, axis=1, keepdims=True)
        out = out + nrm * (fold * 34 * d ** .7)[:, None]
        low = (18 + 13 * np.sin(a * 5 + .6)) * d ** 2
        return [(np.clip(x, -1106, 1066), y + l, z) for (x, z), l in zip(out, low)]
    cloth_, sway = (188, 189, 180), lambda p: 45 * max(0, 1 - p[1] / 733) ** 2
    top = [[(x * s, h, z * s) for (x, z) in base[0]] for s, h in ((.004, 731), (.975, 733), (.997, 726))]
    skin(k, top + [ring(y) for y in (700, 480, 142)], "plain", cloth_, caps=(False, False), smooth=62)
    for y1, y0, c in ((142, 118, GOLD), (118, 88, (246, 226, 168)), (88, 62, GOLD), (62, 34, (246, 226, 168)), (34, 4, (232, 184, 92))):
        skin(k, [ring(y1), ring(y0)], "plain", c, caps=(False, False), smooth=62, flags=SWAY, sway=sway)
    return k


def seat():
    """64: a square grating of blue steel flat on the ground."""
    k, steel = Kit("seat", "041167e87df4"), (96, 138, 148)
    for s in (-1, 1):
        beam(k, (-546, -6, s * 524), (546, -6, s * 524), 44, 32, "plain", steel, c=6, ends=False, least=.72)
        beam(k, (s * 524, -6, -504), (s * 524, -6, 504), 44, 32, "plain", steel, c=6, ends=False, least=.72)
        for t in (-1, 1):
            ball(k, (s * 524, 9, t * 524), 13, "plain", (150, 180, 186), n=6, rows=2, squash=.4)
    for i in range(11):
        c = -504 + 1008 * (i + 1) / 12
        beam(k, (c, -8, -504), (c, -8, 504), 24, 24, "plain", steel, c=5, ends=False, least=.72, caps=(False, False))
        beam(k, (-504, -14, c), (504, -14, c), 24, 24, "plain", steel, c=5, ends=False, least=.72, caps=(False, False))
    return k


def _star(k, at, r, n, face, tint=GOLD, points=5, spin=0.0, crescent=False):
    """A gold patch on a cloth, a little proud of it on the side `n` looks to."""
    at, n = np.array(at, float), np.array(n, float) / np.linalg.norm(n)
    side = np.cross((0, 1, 0), n)
    side /= np.linalg.norm(side)
    up = np.cross(n, side)
    if crescent:
        a = np.linspace(-2.2, 2.2, 7)
        o = [(-math.cos(t) * r, math.sin(t) * r) for t in a] + [(-math.cos(t) * r * .72 + r * .30, math.sin(t) * r * .78) for t in a[::-1][1:-1]]
    else:
        o = [((r if i % 2 == 0 else r * .45) * math.sin(math.pi * i / points), (r if i % 2 == 0 else r * .45) * math.cos(math.pi * i / points)) for i in range(2 * points)]
    o = [(x * math.cos(spin) - y * math.sin(spin), x * math.sin(spin) + y * math.cos(spin)) for x, y in o]
    P = np.array([at + n * 7 + side * x + up * y for x, y in o])
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in P])
    f.normal_update()
    if f.normal.dot(Vector(n)) < 0:
        f.normal_flip()
    emit(k, bm, "plain", tint, flags=face[0], sway=face[1])


def parasol():
    """76: a rosette of pleated cloth, blue with gold moons and stars round a red heart: the palace wears them between its swags."""
    k = Kit("parasol", "1d2cd72eb701")
    blue, n = (62, 148, 200), 48
    a = np.linspace(0, 2 * math.pi, n + 1)
    tilt = lambda x, y, z: (x, y, z + .17 * y)
    def rows(spec, lobes, ph=0.0):
        return [[tilt(-4 + math.cos(t) * r * (1 + w * math.cos(lobes * t + ph)), math.sin(t) * r * (1 + w * math.cos(lobes * t + ph)), z + d * math.cos(2 * lobes * t + 2 * ph)) for t in a] for r, z, d, w in spec]
    cloth(k, rows([(70, 6, 3, 0), (150, -2, 13, 0), (212, -4, 19, .05), (240, 0, 21, .07), (252, 2, 21, .075)], 8), "plain", [(46, 120, 176), blue, (78, 164, 212), GOLD], thick=4)
    cloth(k, rows([(34, -26, 2, 0), (96, -30, 9, .03), (134, -20, 13, .06)], 6, .5), "plain", [(196, 58, 62), (232, 118, 122)], thick=4)
    skin(k, [[tilt(-4 + r * math.cos(t), r * math.sin(t), z) for t in a[:-1:4]] for r, z in ((46, -24), (44, -36), (26, -45), (4, -48))], "plain", (244, 230, 190), caps=(False, True), smooth=80)
    for i, t in enumerate(np.arange(8) * math.pi / 4 + math.pi / 8):
        p = tilt(-4 + 182 * math.cos(t), 182 * math.sin(t), -20)
        _star(k, p, 34 if i % 2 == 0 else 24, (0, .17, -1), (0, 0), crescent=i % 4 == 0, spin=.3 * i, tint=GOLD if i % 2 == 0 else (150, 236, 236))
    return k


def hammock():
    """77: a swag of blue cloth with gold moons and stars and a pleated pink border, hung from the palace walls."""
    k, m = Kit("hammock", "f354e70b6c26"), 33
    top = curve([(-782, 341), (-520, 96), (-262, 18), (0, 0), (262, 18), (520, 96), (782, 341)], m)
    mid = curve([(-778, 330), (-580, 30), (-330, -118), (0, -178), (330, -118), (580, 30), (778, 330)], m)
    low = curve([(-776, 318), (-668, -24), (-440, -262), (0, -341), (440, -262), (668, -24), (776, 318)], m)
    s = np.linspace(-1, 1, m)
    depth = lambda y: -.16 * y
    drop = lambda p: 90 * max(0, (300 - p[1]) / 640) ** 1.3 * max(0, 1 - (abs(p[0]) / 790) ** 3)
    def row(t, a, b, amp, pleat=0.0):
        q = a + (b - a) * t
        return [(x, y, float(np.clip(depth(y) + amp * (1 - abs(u) ** 4) + pleat * math.sin(i * math.pi / 2 + .8) * (1 - u ** 8), -66, 72))) for i, ((x, y), u) in enumerate(zip(q, s))]
    folds = [0, 14, -10, 13, -11, 12, -4]
    blue = [row(t, top, mid, f) for t, f in zip((0, .1, .27, .45, .63, .82, 1), folds)]
    cloth(k, blue, "plain", [(40, 108, 166), (58, 142, 196), (46, 122, 180), (74, 160, 210), (50, 130, 186), (66, 150, 202)], sway=drop)
    cloth(k, [row(t, mid, low, 0, p) for t, p in ((0, 3), (.09, 5))], "plain", GOLD, sway=drop)
    cloth(k, [row(t, mid, low, 0, p) for t, p in ((.09, 5), (.55, 11), (.9, 16), (1, 17))], "plain", [(244, 164, 162), (240, 150, 150), (222, 108, 112)], sway=drop)
    for i, (x, y) in enumerate(((-520, 45), (-300, -40), (-90, -92), (130, -80), (330, -30), (535, 60))):
        for side in (1, -1):
            _star(k, (x, y, depth(y) + side * 10), (46, 30)[i % 2], (0, .16 * side, side), (SWAY, drop), crescent=i in (0, 4), spin=.35 * i, tint=GOLD if i % 2 == 0 else (150, 236, 236))
    return k


PIECES = [bin, fence, fence_end, wall_low, trestle, coil, lamp, chain, sign, frame, box, bench_low, bench, brazier, table, seat, parasol, hammock]

if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for f in PIECES:
        if not want or f.__name__ in want:
            f().save()
