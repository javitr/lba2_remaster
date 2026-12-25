"""The island's plants, after the 1997 bodies of CITABAU.OBL. Same boxes, trunks and colours.

  blender -b --factory-startup -P isle_plants.py -- [NAME...] [preview]     models to art/isle/models, previews to runs/isle-plants
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from isle_kit import ART, CUTOUT, LEAF, ROOT, SWAY, Kit, render

OUT = ROOT / "remaster-work/runs/isle-plants"
V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)
UP = V(0, 1, 0)
BARK = (198, 208, 200)


def curve(points, n):
    """n points along a smooth line through `points`."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for s in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(s)
        t, (a, b, c, d) = s - i, p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def sheet(k, grid, mat, tint, sway=0, uv=None, flags=0, normal=None):
    """A grid of points [along][across] as one smooth skin, seen from the side its (along x across) looks to."""
    g = np.asarray(grid, float)
    a, b = g.shape[:2]
    if normal is None:
        n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
        n[-1] = n[-2] if a > 1 else n[-1]               # a point has no surface of its own
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    else:
        n = np.broadcast_to(normal, g.shape)
    if uv is None:
        uv = np.stack(np.meshgrid(np.linspace(0, .3, b), np.linspace(0, .6, a)), -1)
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    q = (i * b + j).ravel()
    idx = np.stack([q, q + 1, q + b + 1, q, q + b + 1, q + b], 1)
    sway = np.broadcast_to(np.reshape(sway, (-1, 1)), (a, b)).ravel()
    k._add(g, n, uv, np.broadcast_to(tint, g.shape).reshape(-1, 3), mat, flags | (SWAY if sway.any() else 0), sway, idx)


def trunk(k, path, radii, mat="bark", roots=(), n=14, tint=(255, 255, 255), rough=.05, size=512):
    """A trunk whose foot spreads into roots: (angle, how far out, how wide)."""
    rings, a = [], np.linspace(0, 2 * np.pi, n, endpoint=False)
    y0 = path[0][1]
    for p, r in zip(path, radii):
        out = np.full(n, float(r)) * (1 + rough * np.sin(a * 5 + p[1] * .004) + k.rng.uniform(-rough, rough, n) * .5)
        for at, far, wide in roots:
            d = np.abs((a - at + np.pi) % (2 * np.pi) - np.pi)
            out += far * np.exp(-(d / wide) ** 2) * math.exp(-max(p[1] - y0, 0) / 95)
        rings.append(np.stack([p[0] + out * np.cos(a), np.full(n, p[1]), p[2] + out * np.sin(a)], 1))
    k._rings(rings, mat, tint, 2, size, caps=False)


def lobes(ring, at, far, y, radii, phase=0, wild=.08, rng=None):
    """`ring` balls of leaves round an upright through `at`."""
    out = []
    for i in range(ring):
        a = phase + 2 * np.pi * i / ring + rng.uniform(-wild, wild)
        s = rng.uniform(1 - wild, 1 + wild)
        out.append((V(at[0] + far * math.cos(a), y + rng.uniform(-wild, wild) * radii[1], at[1] + far * math.sin(a)), V(*radii) * s))
    return out


def foliage(k, balls, mat, count, size, middle, tint=(255, 255, 255), sway=(70, 150), dark=.45, inside=.2):
    """Leaf cards over the outside of a heap of balls, tips out and down, dark in the folds and beneath."""
    C, R = np.array([b[0] for b in balls]), np.array([b[1] for b in balls])
    area = np.prod(R, 1) ** (2 / 3)
    glow = k.rng.uniform(.93, 1.06, len(balls))
    low, high = (C - R)[:, 1].min(), (C + R)[:, 1].max()
    for b, share in enumerate(area / area.sum()):
        m = int(round(count * share * 1.5))
        for i in range(m):
            y = 1 - 2 * (i + .5) / m
            a, r = i * 2.39996 + b, math.sqrt(1 - y * y)
            d = V(math.cos(a) * r, y, math.sin(a) * r)
            deep = i % max(2, round(1 / inside)) == 0
            loose = not deep and i % 9 == 4 and y > -.5                    # a sprig that stands out, so the edge is not clipped round
            p = C[b] + d * R[b] * (.72 if deep else k.rng.uniform(1.12, 1.24) if loose else k.rng.uniform(.88, 1.07))
            near = np.linalg.norm((p - C) / R, axis=1)
            near[b] = 9
            if near.min() < (.6 if deep else .86):
                continue
            n = unit(d / R[b])
            fold = np.clip((near.min() - .8) / .55, 0, 1)
            beneath = .5 + .5 * n[1]
            shade = (1 - dark) + dark * (.5 * fold + .5 * beneath ** .7)
            shade *= (.82 + .18 * (p[1] - low) / (high - low)) * (.55 if deep else 1) * k.rng.uniform(.94, 1.06) * glow[b]
            hue = 1 + k.rng.uniform(-.06, .06) * V(1.4, 0, -.6)
            face = unit(n + k.rng.uniform(-.7, .7, 3))
            hang = unit(n * .5 - UP * .7 + k.rng.normal(size=3) * .55)
            up = unit(hang - face * hang.dot(face))
            s = size * k.rng.uniform(.78, 1.2) * (.5 if loose else 1)
            mass = unit((p - middle) / V(1, .8, 1))
            k.card(p - up * s * .5, up * s, np.cross(up, face) * s, mat, cell=(i % 2, 0, 1 - i % 2, 1), normal=n * .6 + mass * .45 + UP * .15,
                   tint=np.clip(V(*tint) * shade * hue, 0, 255), sway=sway)


def core(k, at, profile, tint):
    """The dark behind the leaves."""
    k.lathe(at, profile, "plain", tint, n=9)


def blade(k, path, widths, fold, thick, tint, edge, mat="plain", sway=0, side=None, tip=None, lite=False):
    """A thick leaf along a path, folded down its middle, with a paler edge. fold is the depth of the valley, a share of the width."""
    path = np.asarray(path, float)
    m, T = len(path), np.gradient(path, axis=0)
    top, under, tt, tu = [], [], [], []
    for i in range(m):
        t = unit(T[i])
        s = unit(np.cross(t, UP) if side is None else side)
        o = unit(np.cross(s, t))                                      # the leaf's upper side
        w, h = widths[i] / 2, thick * min(1, widths[i] / max(widths) * 1.5)
        at = lambda x, y: path[i] + s * x * w + o * y
        top.append([at(-1, fold * w), at(-.82, fold * w * .8), at(-.4, fold * w * .22), at(0, 0), at(.4, fold * w * .22), at(.82, fold * w * .8), at(1, fold * w)])
        under.append([at(1, fold * w), at(.45, fold * w * .1 - h), at(0, -h * 1.5), at(-.45, fold * w * .1 - h), at(-1, fold * w)])
        f = i / (m - 1)
        c = V(*tint) * (.74 + .28 * min(1, f * 1.6))
        e = V(*edge) * (.8 + .2 * min(1, f * 1.6))
        if tip is not None and i >= m - 2:
            c, e = (V(*tip) + c * 7) / 8 if i == m - 2 else V(*tip), e if i == m - 2 else V(*tip)
        tt.append([e, e * .5 + c * .5, c, c * .93, c, e * .5 + c * .5, e])
        tu.append([e * .85, c * .8, c * .75, c * .8, e * .85])
    s = np.linspace(0, 1, m) ** 1.5 * sway
    if lite:                                                              # one skin, seen from both sides
        return sheet(k, np.array(top)[:, [0, 2, 3, 4, 6]], mat, np.array(tt)[:, [0, 2, 3, 4, 6]].clip(0, 255), s, flags=LEAF)
    sheet(k, top, mat, np.array(tt).clip(0, 255), s)
    sheet(k, under, mat, np.array(tu).clip(0, 255), s)


def bloom(k, at, r, kind, tint, heart=(240, 190, 60), lean=(0, 0), sway=90):
    """A flower's head of real petals: a tulip's cup or a daisy's plate."""
    at, axis = V(*at), unit(V(lean[0], 1, lean[1]))
    x = unit(np.cross(axis, V(0, 0, 1)))
    z = np.cross(x, axis)
    n = 6 if kind == "tulip" else 8
    prof = dict(tulip=[(.12, 0, .26), (.6, .2, .52), (.78, .6, .62), (.72, 1.04, .48), (.56, 1.42, .05)], daisy=[(.12, .1, .14), (.68, .24, .4), (1.06, .06, .12)])[kind]
    for i in range(n):
        a = 2 * np.pi * i / n + .3
        grow = .9 if kind == "tulip" and i % 2 else 1
        o, s = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        g = [[at + r * grow * (o * (f - (.12 if j else 0) * (kind == "tulip")) + axis * h + s * j * w) for j in (-1, 0, 1)] for f, h, w in prof]
        t = [[np.clip(V(*tint) * (.62 + .39 * q / (len(prof) - 1)) * (1 if j else .9) * (1 if i % 2 else .92), 0, 255)] * 1 for q in range(len(prof)) for j in (1, 0, 1)]
        g = np.array(g)
        sheet(k, g[:, ::-1] if kind == "daisy" else g, "plain", np.array(t).reshape(-1, 3, 3), sway, flags=LEAF, normal=None)
    if kind == "daisy":
        a = np.linspace(0, 2 * np.pi, 8)
        g = [[at + r * (axis * h + (x * math.cos(q) - z * math.sin(q)) * f) for q in a] for f, h in ((.3, .16), (.24, .36), (0, .42))]
        sheet(k, g, "plain", heart, sway, flags=LEAF)


def stem(k, a, b, r, tint, sway=90):
    p = curve([a, (V(*a) + V(*b)) / 2 + k.rng.uniform(-8, 8, 3) * (1, 0, 1), b], 4)
    q = np.linspace(0, -2 * np.pi, 6)
    sheet(k, [[c + V(math.cos(t) * r, 0, math.sin(t) * r) for t in q] for c in p], "plain", tint, np.linspace(0, sway, 4), flags=LEAF)


# ---------------------------------------------------------------- the plants

def tree_round():
    """Bodies 0 and 7: three round tiers over a short trunk."""
    k = Kit("tree_round", "a0c78db8dbca")
    x, z = -253, 10
    ys = [-25, 0, 45, 110, 210, 350, 520, 700, 950, 1300]
    trunk(k, [(x + 8 * math.sin(y / 260), y, z - 25 + min(y, 700) * .05) for y in ys], [215, 200, 178, 160, 146, 135, 128, 132, 110, 60],
          roots=[(.3, 105, .32), (1.5, 85, .3), (2.6, 110, .34), (3.7, 80, .28), (4.6, 115, .33), (5.5, 85, .26)], n=24, tint=BARK)
    for i, (a, y) in enumerate([(.2, 560), (1.5, 610), (2.7, 540), (3.9, 600), (5.1, 570)]):
        d = V(math.cos(a), 0, math.sin(a))
        k.tube(curve([V(x, y - 70, z) + d * 70, V(x, y + 70, z) + d * 210, V(x, y + 210, z) + d * 420, V(x, y + 420, z) + d * 600], 6),
               [58, 48, 40, 32, 24, 12], "bark", BARK, n=7, rough=.08)
    core(k, (x, 0, z), [(60, 850), (520, 880), (690, 1080), (540, 1300), (370, 1510), (460, 1690), (330, 1830), (150, 1920), (130, 2000), (30, 2060)], (26, 52, 26))
    r = k.rng
    b = lobes(8, (x, z), 525, 1050, (300, 262, 300), 0, rng=r) + lobes(4, (x, z), 240, 1290, (270, 200, 270), .4, rng=r) \
        + lobes(6, (x, z), 345, 1705, (222, 165, 222), .3, rng=r) + lobes(3, (x, z), 95, 1985, (150, 105, 150), .9, rng=r) + [(V(x, 2030, z), V(125, 100, 125))]
    foliage(k, b, "leaves", 1300, 350, V(x, 1300, z), tint=(236, 255, 236))
    return k


def tree_tall():
    """Bodies 1 and 9: a wide cap over a rounder tier, yellow-green, on a stouter trunk."""
    k = Kit("tree_tall", "af7e177550fd")
    ys = [-25, 0, 45, 120, 240, 420, 650, 900, 1150, 1500, 1900, 2250]
    trunk(k, [(14 * math.sin(y / 300), y, 10 * math.sin(y / 400)) for y in ys], [255, 238, 222, 206, 194, 184, 178, 180, 150, 120, 100, 50],
          roots=[(.6, 105, .3), (1.7, 95, .3), (2.9, 110, .3), (4.1, 90, .28), (5.2, 110, .32)], n=24, tint=BARK)
    for a, y, far, up in [(.4, 900, 420, 400), (1.9, 860, 400, 420), (3.3, 920, 430, 380), (4.8, 880, 400, 400), (1.0, 1800, 520, 330), (3.0, 1780, 520, 340), (5.0, 1820, 520, 320)]:
        d = V(math.cos(a), 0, math.sin(a))
        k.tube(curve([V(0, y - 60, 0) + d * 80, V(0, y + up * .35, 0) + d * far * .45, V(0, y + up, 0) + d * far], 5), [56, 46, 36, 26, 12], "bark", BARK, n=7, rough=.08)
    core(k, (0, 0, 0), [(50, 1110), (400, 1150), (500, 1360), (430, 1600), (220, 1800), (230, 2020), (560, 2160), (500, 2280), (310, 2440), (120, 2600)], (54, 58, 22))
    r = k.rng
    b = lobes(7, (0, 0), 365, 1360, (255, 250, 255), .2, rng=r) + lobes(5, (0, 0), 290, 1640, (245, 165, 245), .6, rng=r) \
        + lobes(9, (0, 0), 545, 2180, (245, 130, 245), 0, rng=r) + lobes(5, (0, 0), 275, 2335, (245, 145, 245), .4, rng=r) \
        + [(V(10, 2500, -5), V(185, 155, 185))]
    foliage(k, b, "leaves2", 1200, 350, V(0, 1750, 0), tint=(255, 252, 232))
    return k


def frond(k, at, a, far, rise, drop, wide, tint, sway=230, steps=8):
    """One palm leaf: an arch from `at` towards angle a, its two halves hanging from the rib."""
    d = V(math.cos(a), 0, math.sin(a))
    s = V(-d[2], 0, d[0])
    t = np.linspace(0, 1, steps + 1)
    path = at + np.outer(t * far - .12 * far * t ** 3, d) + np.outer(rise * np.sin(np.minimum(t * 2.1, np.pi)) - drop * t ** 2.4, UP) + np.outer(k.rng.uniform(-.12, .12) * far * t ** 2, s)
    T = np.gradient(path, axis=0)
    twist = k.rng.uniform(-.25, .25)
    for half in (-1, 1):
        g, uv = [], []
        for p, q, f in zip(path, T, t):
            o = unit(np.cross(s, unit(q)))
            o = o if o[1] > 0 else -o
            w = wide / 2
            c, h = math.cos(twist * f), math.sin(twist * f)
            sx, ox = s * c + o * h, o * c - s * h
            g.append([p, p + half * sx * w * .52 - ox * w * .12, p + half * sx * w * .9 - ox * w * (.42 + .25 * f)])
            uv.append([(.5, 1 - f), (.5 + half * .26, 1 - f), (.5 + half * .5, 1 - f)])
        g, uv = np.array(g), np.array(uv)
        if half < 0:
            g, uv = g[:, ::-1], uv[:, ::-1]
        c = np.broadcast_to((V(*tint) * (.6 + .4 * np.minimum(1, t * 2.5))[:, None])[:, None], g.shape).clip(0, 255)
        n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
        n = n * np.sign(n[..., 1:2] + 1e-9)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        sheet(k, g, "frond", c, t ** 1.3 * sway, uv, CUTOUT | LEAF, n * .75 + UP * .25)
    return path


def palm():
    """Body 4: a leaning ringed trunk and a head of arched fronds."""
    k = Kit("palm", "10929b1e4206")
    way = curve([(-60, -30, 0), (60, 260, -8), (240, 640, -30), (430, 1040, -55), (510, 1420, -45), (490, 1810, -20)], 27)
    n, a = 12, np.linspace(0, 2 * np.pi, 12, endpoint=False)
    rings = []
    T = np.gradient(way, axis=0)
    for i, p in enumerate(way):
        f = i / (len(way) - 1)
        d = unit(T[i])
        s = unit(np.cross(d, (0, 0, 1)))
        u = np.cross(s, d)
        r = 112 + 78 * math.exp(-f * 9) - 14 * f + 26 * math.exp(-((f - 1) * 9) ** 2)
        for up, wide in ((0, .93), (.8, 1.1)):                              # each ring is the foot of an old leaf
            c = p + T[i] * up * .98
            w = r * wide * (1 + .025 * np.sin(a * 3 + i * 1.7) + k.rng.uniform(-.02, .02, n))
            rings.append(c + np.outer(np.cos(a) * w, s) + np.outer(np.sin(a) * w, u) + np.outer(np.sin(a * 2 + i) * 5, d))
    k._rings(rings, "palmbark", (255, 246, 232), 2, 512)
    top = way[-1] + (0, 10, 0)
    r = k.rng
    for i in range(9):                                                     # old leaf feet, a rough collar
        q = i * 2.4
        d = V(math.cos(q), 0, math.sin(q))
        blade(k, curve([top + d * 60 - UP * 110, top + d * 135 - UP * 10, top + d * 215 + UP * (55 + 9 * (i % 3))], 4), [105, 78, 52, 14], .35, 14, (150, 122, 70), (176, 150, 92))
    for i in range(11):
        frond(k, top + UP * 20, i * 2 * np.pi / 11 + r.uniform(-.14, .14), r.uniform(1080, 1200), r.uniform(190, 250), r.uniform(560, 760), 600, (228, 255, 222))
    for i in range(8):
        frond(k, top + UP * 45, i * 2 * np.pi / 8 + .35 + r.uniform(-.2, .2), r.uniform(820, 980), r.uniform(290, 360), r.uniform(330, 480), 540, (238, 255, 226))
    for i, q in enumerate((.9, 2.7, 4.0, 5.6)):
        frond(k, top - UP * 40, q, 620 + 60 * (i % 2), 40, 700, 330, (225, 168, 92), sway=160)
    for q, y in ((.4, -95), (1.5, -120), (2.2, -90), (4.4, -110), (5.3, -90)):
        d = V(math.cos(q), 0, math.sin(q)) * 165
        k.lathe(top + d + UP * (y - 62), [(8, 0), (44, 14), (62, 44), (64, 74), (50, 106), (22, 124), (5, 128)], "plain", (112, 78, 44) if y < -95 else (122, 128, 58), n=9)
    return k


def agave():
    """Bodies 6 and 12: a rosette of thick pointed leaves."""
    k = Kit("agave", "c22fdfb6b0db")
    green, pale, thorn = (186, 200, 122), (246, 244, 190), (120, 84, 48)
    # the seven leaves of 1997: where the tip is, how wide
    old = [(-550, 300, 50, 200), (-350, 290, -300, 185), (-50, 400, -400, 200), (250, 300, -250, 180), (300, 262, 0, 175), (55, 270, 350, 190), (-300, 262, 350, 190)]
    new = [(-400, 380, -120, 170), (110, 410, -260, 165), (190, 400, 150, 165), (-140, 410, 240, 165), (-190, 436, -60, 140), (40, 440, 20, 120)]
    for i, (x, y, z, w) in enumerate(old + new):
        tip = V(x, y, z)
        d = tip * (1, 0, 1)
        far = np.linalg.norm(d)
        d, inner = d / far, i >= len(old)
        p = curve([d * 22 + UP * (18 if inner else 0), d * far * .33 + UP * y * (.42 if inner else .25), d * far * .7 + UP * y * (.8 if inner else .55), tip], 9)
        t = np.linspace(0, 1, 9)
        width = w * 1.18 * np.interp(t, [0, .15, .45, .7, .88, 1], [.55, .72, 1, .78, .38, .02])
        c = V(*green) * (1.06 if inner else .96) * k.rng.uniform(.94, 1.05)
        blade(k, p, width, .42, 17, c, pale, tip=thorn, sway=22)
    return k


def tulip(k, x, z, y, tint, kind):
    """One plant of the flower bed: pointed leaves about a stem, a big head."""
    rng = k.rng
    lean = rng.uniform(-.16, .16, 2)
    for i in range(6):
        a = i * 2.4 + rng.uniform(-.3, .3)
        d = V(math.cos(a), 0, math.sin(a))
        h = rng.uniform(.6, .8) * y * (1 if i < 4 else .7)
        p = curve([V(x, -4, z) + d * 12, V(x, h * .5, z) + d * 34, V(x, h, z) + d * rng.uniform(56, 82)], 6)
        blade(k, p, 44 * np.array([.5, .85, 1, .85, .5, .03]), .5, 4, V(92, 156, 88) * rng.uniform(.88, 1.12), (140, 186, 112), sway=60, lite=True)
    top = V(x + lean[0] * 60, y - 42, z + lean[1] * 60)
    stem(k, (x, 0, z), top, 7, (92, 142, 74))
    bloom(k, top, 58 if kind == "tulip" else 70, kind, tint, lean=lean * 1.6)


def shrubs():
    """Body 33: four flowers of a town flower bed, and the low iron hoop that edges it."""
    k = Kit("shrubs", "9ab361a90ee7")
    tulip(k, 66, 133, 318, (222, 44, 40), "tulip")
    tulip(k, 66, -133, 322, (206, 86, 58), "tulip")
    tulip(k, -133, 0, 318, (250, 196, 84), "tulip")
    tulip(k, -133, 266, 322, (255, 150, 108), "tulip")
    t = np.linspace(0, 1, 15)
    line = curve([(-247, -20, -300), (-238, 40, -300), (-185, 138, -300), (-67, 184, -300), (52, 138, -300), (105, 40, -300), (114, -20, -300)], 15)
    paint = (128, 170, 176)
    for z in (-26, 26):
        k.tube(line + (0, 0, z), [10] * 15, "plain", paint, n=6)
    T = np.gradient(line, axis=0)
    o = np.array([unit(np.cross((0, 0, 1), q)) for q in T])
    for s in (1, -1):
        g = np.stack([line + o * 4 * s + (0, 0, 24 * s), line + o * 4 * s - (0, 0, 24 * s)], 1)
        sheet(k, g, "plain", V(*paint) * .88)
    return k


def octagon(r, y, step=1, soft=.0):
    """Points round an eight-sided tub, `step` to a side, corner to corner."""
    c = [V(r * math.cos(math.pi / 8 + i * math.pi / 4), y, r * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(9)]
    return np.array([c[i] + (c[i + 1] - c[i]) * j / step for i in range(8) for j in range(step)])


def planter():
    """Body 49: an eight-sided wooden tub with a painted band, full of flowers."""
    k = Kit("planter", "65ac46e0b052")
    r = k.rng
    rad = lambda y: np.interp(y, [0, 93, 186, 372], [276, 300, 322, 424])
    lv = [0, 12, 93, 186, 285, 372]
    for s in range(8):
        for j in range(3):                                                # three staves to a side, a gap between
            def ring(y, shrink=0):
                a, b = octagon(rad(y) - shrink, y)[s], octagon(rad(y) - shrink, y)[(s + 1) % 8]
                d, u = (b - a), unit(b - a)
                p, q = a + d * j / 3 + u * 2, a + d * (j + 1) / 3 - u * 2
                n = unit((a + b) * (1, 0, 1))
                return [p - n * 34, p - n * 7, p + u * 8, q - u * 8, q - n * 7, q - n * 34]
            c = r.uniform(.84, 1.08)
            k._rings([ring(y, 6 if y == 0 else 0) for y in lv], "planks", V(226, 238, 228) * c, 1, 1024, caps=False)
    def band(y0, y1, out, mat, tint):
        prof = [(y0, -6), (y0 + 3, out - 3), (y0 + 9, out), (y1 - 9, out), (y1 - 3, out - 3), (y1, -6)]
        k._rings([octagon(rad(y) + o, y, 2) for y, o in prof], mat, tint, 8, 512, caps=False)
    band(93, 186, 11, "plain", (232, 176, 82))
    band(84, 97, 14, "iron", (120, 108, 92))
    band(182, 195, 14, "iron", (120, 108, 92))
    for s in range(8):                                                    # rivets of the band
        c = octagon(rad(140) + 11, 140, 8)
        for j in (1, 7):
            p, n = c[s * 8 + j], unit(octagon(1, 0, 8)[s * 8 + 4])
            q = np.linspace(0, 2 * np.pi, 7)
            u = np.cross(UP, n)
            sheet(k, [[p + n * h + (u * math.cos(t) + UP * math.sin(t)) * f for t in q] for f, h in ((10, -1), (8, 5), (0, 8))], "iron", (150, 132, 104))
    prof = [(424, 356), (440, 362), (444, 376), (434, 388), (372, 388), (362, 380), (356, 330)]
    k._rings([octagon(a, b, 2) for a, b in prof], "planks", (228, 236, 224), 8, 1024, caps=False)
    k.lathe((0, 0, 0), [(372, 338), (300, 362), (180, 392), (60, 408), (2, 410)], "soil", (190, 170, 160), n=16)
    b = lobes(6, (0, 0), 215, 425, (125, 92, 125), .2, rng=r) + lobes(3, (0, 0), 85, 500, (125, 88, 125), .5, rng=r)
    foliage(k, b, "leaves", 260, 165, V(0, 330, 0), tint=(225, 245, 215), sway=(40, 90), dark=.4)
    colours = [(226, 52, 48), (255, 250, 240), (240, 120, 140), (226, 52, 48), (252, 200, 90)]
    for i in range(27):
        a, f = i * 2.39996, math.sqrt((i + .5) / 27)
        x, z = 300 * f * math.cos(a), 300 * f * math.sin(a)
        y = 652 - 165 * f * f + r.uniform(-16, 12)
        bloom(k, (x, y, z), r.uniform(42, 54), "daisy", colours[i % 5], heart=(250, 196, 70) if i % 5 != 4 else (150, 84, 40), lean=(x / 420 + r.uniform(-.2, .2), z / 420 + r.uniform(-.2, .2)), sway=85)
    for i in range(7):                                                    # some spill over the rim
        a = i * 2 * np.pi / 7 + .3
        d = V(math.cos(a), 0, math.sin(a))
        k.card(d * 470 + UP * 300, UP * 95 - d * 50, V(-d[2], 0, d[0]) * 150, "ivy", normal=d + UP * .6, sway=(10, 70), tint=(235, 245, 225))
    return k


def bush():
    """A low round bush a metre wide, for any island."""
    k = Kit("bush", "none-bush")
    r = k.rng
    for i in range(6):
        a = i * 1.05
        d = V(math.cos(a), 0, math.sin(a))
        k.tube(curve([d * 14 - UP * 10, d * 60 + UP * 90, d * 130 + UP * 210], 4), [15, 12, 9, 5], "bark", n=5)
    core(k, (0, 0, 0), [(40, 50), (150, 80), (175, 160), (130, 250), (30, 300)], (24, 46, 24))
    b = lobes(6, (0, 0), 112, 168, (108, 112, 108), 0, wild=.14, rng=r) + lobes(3, (0, 0), 70, 262, (125, 105, 125), .5, wild=.14, rng=r)
    foliage(k, b, "leaves", 300, 175, V(0, 120, 0), tint=(228, 244, 214), sway=(20, 90))
    return k


PLANTS = dict(tree_round=tree_round, tree_tall=tree_tall, palm=palm, agave=agave, shrubs=shrubs, planter=planter, bush=bush)

if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [n for n in want if n != "preview"] or list(PLANTS)
    for name in names:
        PLANTS[name]().save()
    if "preview" in want:                                                 # after every model is safe on disk
        OUT.mkdir(parents=True, exist_ok=True)
        for name in names:
            render(ART / "models" / f"{name}.npz", OUT / f"{name}.png")
