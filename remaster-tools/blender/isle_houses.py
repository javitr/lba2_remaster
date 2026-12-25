"""Houses of Citadel island for the real-time renderer, and the parts other islands can build with.

  blender -b --factory-startup -P isle_houses.py -- [NAME...]

A Wall is an upright face: along it runs `w` (the world's x or z), `y` goes up and `d` comes out of it.
Everything is in game units (see isle_kit.py). Walls keep the original's planes, with relief up to 30.
"""
import math
import sys
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from isle_kit import GLOW, LEAF, M, REPEAT, Kit, clear

Y = np.array([0, 1.0, 0])
ROWS = dict(slates=[30, 114, 221, 329, 435, 542, 648, 755, 862, 968], shingles=[126 + 128 * i for i in range(8)])    # where the courses end in the texture, of 1024
WOOD, DARK, OAK, GOLD = (255, 236, 220), (176, 142, 122), (205, 148, 112), (236, 176, 74)
RUBBLE, ASHLAR, STONE, GREY = (228, 226, 232), (238, 236, 240), (244, 243, 246), (196, 190, 188)
FIELD, SLATE = (212, 200, 180), (212, 255, 214)                        # corner stones of a rubble wall, roofs
CREAM, STRAW, TEAL, WHITE = (255, 240, 200), (232, 170, 84), (150, 206, 232), (250, 252, 255)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


class House(Kit):
    """A Kit whose occlusion looks through what covers a vertex: a wall behind a corner stone or a roof under its ridge stays as light
    as the part beside it that shows. Needs surfaces that face outwards, as all here do."""

    def occlusion(self, rays=40, reach=900, floor=True):
        P, N, idx = np.concatenate(self.pos), np.concatenate(self.nrm), np.concatenate(self.idx).reshape(-1, 3)
        flags = np.concatenate(self.flags)
        tris = [tuple(map(int, t)) for t in idx[flags[idx[:, 0]] & LEAF == 0]]
        pts = [Vector(p) for p in P]
        if floor and P[:, 1].min() < 50:
            n = len(pts)
            pts += [Vector((x, -2, z)) for x, z in ((-2e4, -2e4), (-2e4, 2e4), (2e4, 2e4), (2e4, -2e4))]
            tris += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        tree = BVHTree.FromPolygons(pts, tris)
        i = np.arange(rays) + .5
        y, a = 1 - 2 * i / rays, i * 2.39996
        dirs = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1)
        out, seen = np.ones(len(P)), {}
        for j, (p, n) in enumerate(zip(P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9))):
            key = (*np.round(p).astype(int), *np.round(n * 4).astype(int))
            if key not in seen:
                w, o, total, light = dirs @ n, Vector(p + n * 6), 0.0, 0.0
                for d, c in zip(dirs[w > .05], w[w > .05]):
                    v, at, left = Vector(d), o, reach
                    for _ in range(5):
                        hit, normal, _, far = tree.ray_cast(at, v, left)
                        if hit is None or normal.dot(v) < 0:
                            break
                        at, left = hit + v * .5, left - far - .5
                    far = None if hit is None or left <= 0 else reach - left + far
                    total += c
                    light += c * (1 if far is None else min(far / reach, 1) ** .7)
                seen[key] = light / total
            out[j] = seen[key]
        return np.where(flags & (LEAF | GLOW) > 0, 1, out)


# ------------------------------------------------------------------ surfaces
def poly(k, P, N, mat, tint=WHITE, U=None, scale=1.0, shift=(0, 0), flags=0):
    """A flat convex polygon. N: one normal or one a corner; U as Kit.mesh lays it unless given."""
    P = np.asarray(P, float)
    N = np.broadcast_to(np.asarray(N, float), P.shape)
    n = unit(N.mean(0))
    if U is None:
        side = np.cross(Y, n)
        side = unit(side) if np.linalg.norm(side) > .2 else np.array([1.0, 0, 0])
        down = np.cross(n, side)
        down = -down if down[1] > 0 else down
        size = REPEAT.get(mat, 1) * M * scale
        U = np.c_[P @ side / size + shift[0], P @ down / size + shift[1]]
    area = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))
    order = range(len(P)) if area @ n >= 0 else range(len(P))[::-1]
    order = list(order)
    k._add(P, N, U, tint, mat, flags, 0, [(order[0], order[i], order[i + 1]) for i in range(1, len(P) - 1)])


def grain(k, across, along):
    """Texture coordinates that keep a piece of wood inside one plank of the picture. across 0..1, along in units."""
    c = k.rng.integers(6)
    return np.c_[(c + .1 + .8 * np.asarray(across, float)) / 6, np.asarray(along, float) / (REPEAT["planks"] * M) + k.rng.uniform()]


def shade(k, tint, by=.07):
    return np.clip(np.array(tint) * k.rng.uniform(1 - by, 1 + by), 0, 255)


def rect(b0, b1, a0, a1, c=0):
    """A section for sweep, its corners cut by c."""
    if not c:
        return [(b0, a0), (b1, a0), (b1, a1), (b0, a1)]
    return [(b0 + c, a0), (b1 - c, a0), (b1, a0 + c), (b1, a1 - c), (b1 - c, a1), (b0 + c, a1), (b0, a1 - c), (b0, a0 + c)]


def sweep(k, path, A, section, mat, tint=WHITE, closed=False, open=False, caps=True, scale=1.0, step=900, by=.05):
    """A section [(b, a)] along a path, with mitred corners: a along A, b along direction x A. open leaves its last side out."""
    path, A = [np.asarray(p, float) for p in path], unit(A)
    if step and not closed:
        fine = [path[0]]
        for p, q in zip(path, path[1:]):
            n = max(1, round(np.linalg.norm(q - p) / step))
            fine += [p + (q - p) * i / n for i in range(1, n + 1)]
        path = fine
    n = len(path)
    segs = [(i, (i + 1) % n) for i in range(n if closed else n - 1)]
    out = [unit(np.cross(path[j] - path[i], A)) for i, j in segs]
    B = []
    for i in range(n):
        a, b = (out[i - 1], out[i]) if closed or 0 < i < n - 1 else (out[min(i, len(out) - 1)],) * 2 if i == 0 else (out[-1],) * 2
        B.append((a + b) / max(1 + a @ b, .3))
    S = np.asarray(section, float)
    mid, m = S.mean(0), len(S)
    ring = [np.array([p + s[0] * b + s[1] * A for s in S]) for p, b in zip(path, B)]
    width = np.linalg.norm(np.roll(S, -1, 0) - S, axis=1)
    size = REPEAT.get(mat, 1) * M * scale
    tone, run = shade(k, tint, by), k.rng.uniform(0, 500)
    for (i, j), o in zip(segs, out):
        long = np.linalg.norm(path[j] - path[i])
        for e in range(m - bool(open)):
            f = (e + 1) % m
            t = S[f] - S[e]
            nb = np.array([t[1], -t[0]])
            if nb @ ((S[e] + S[f]) / 2 - mid) < 0:
                nb = -nb
            normal = unit(nb[0] * o + nb[1] * A)
            w = min(width[e] / 170, 1)
            U = grain(k, [0, w, w, 0], [run, run, run + long, run + long]) if mat == "planks" else \
                np.array([(0, run), (width[e], run), (width[e], run + long), (0, run + long)]) / size
            U = U[:, ::-1] if mat == "ashlar" else U                    # its courses follow the path
            poly(k, [ring[i][e], ring[i][f], ring[j][f], ring[j][e]], normal, mat, tone, U)
        run += long
    if caps and not closed:
        for r, d in ((ring[0], path[0] - path[1]), (ring[-1], path[-1] - path[-2])):
            U = grain(k, (S[:, 0] - S[:, 0].min()) / max(np.ptp(S[:, 0]), 171), S[:, 1]) if mat == "planks" else S / size
            poly(k, r, unit(d), mat, tone * .9, U)


def clip(P, n, at):
    """What lies of a convex polygon where p.n <= at."""
    out = []
    for p, q in zip(P, np.roll(P, -1, 0)):
        a, b = p @ n - at, q @ n - at
        if a <= 0:
            out.append(p)
        if a * b < 0:
            out.append(p + (q - p) * a / (a - b))
    return np.array(out)


def boarded(k, P, along, width=170, thick=34, mat="planks", tint=WOOD, seam=None, gap=8, by=.09, over=0, other=None):
    """Boards laid on a flat convex polygon, running `along`: a roof's slope or a floor. seam: the colour under the gaps; other: a
    second colour that some boards lean to."""
    P = np.asarray(P, float)
    n = unit(sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)))
    n = -n if n[1] < 0 else n
    along = unit(np.asarray(along, float) - n * (n @ np.asarray(along, float)))
    across = np.cross(n, along)
    poly(k, P, n, "plain", seam if seam is not None else np.array(tint) * .3)
    lo, hi = (P @ across).min(), (P @ across).max()
    count = max(1, round((hi - lo) / width))
    w = (hi - lo) / count
    for i in range(count):
        a, b = lo + w * i + gap / 2, lo + w * (i + 1) - gap / 2
        Q = clip(clip(P, across, b), -across, -a)
        if len(Q) < 3:
            continue
        up, tone = n * (thick + k.rng.uniform(-7, 7)), shade(k, tint if other is None else np.array(tint) + (np.array(other) - tint) * k.rng.uniform(0, .5) ** 1.5, by)
        l = Q @ along
        Q = Q + np.outer(np.where(l < l.min() + 2, -over, 0), along)
        l = Q @ along
        U = grain(k, (Q @ across - a) / max(b - a, 1), l) if mat == "planks" else np.c_[Q @ across, l] / (REPEAT.get(mat, 1) * M)
        poly(k, Q + up, n, mat, tone, U)
        c = Q.mean(0)
        for j in range(len(Q)):
            p, q = Q[j], Q[(j + 1) % len(Q)]
            if np.linalg.norm(q - p) < 5:
                continue
            o = unit(np.cross(q - p, n))
            o = -o if o @ (p - c) < 0 else o
            poly(k, [p, q, q + up, p + up], o, mat, tone * .8, U[[j, (j + 1) % len(Q)]][[0, 1, 1, 0]])


def courses(k, S, mat, cols=6, scale=1.0, lap=26, pitch=230, tint=WHITE, by=.05):
    """Slates, shingles or lapped boards over a surface S(u, t), from its eave t=0 to its ridge t=1. Every row of the picture is a
    row of the model. planks: boards of `pitch` along the eave, in `cols` pieces with staggered ends."""
    T = np.linspace(0, 1, 97)
    mid = np.array([S(.5, t) for t in T])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]
    at = lambda q: float(np.interp(q, s, T))
    wide = np.linalg.norm(np.array([S((i + 1) / 24, .02) - S(i / 24, .02) for i in range(24)]), axis=1).sum()
    size, rows = REPEAT.get(mat, 1) * M * scale, ROWS.get(mat)

    def point(u, t):
        e = 1e-3
        du = S(min(u + e, 1), min(max(t, 0), .97)) - S(max(u - e, 0), min(max(t, 0), .97))
        dt = S(u, min(t + e, 1)) - S(u, max(t - e, 0))
        n = unit(np.cross(du, dt))
        return S(u, t), -n if n[1] < -.02 else n, unit(dt)

    q, j, flip = 0.0, 0, None
    while q < s[-1] - 4:
        if rows:
            low = rows[-1 - j % len(rows)]
            high = rows[-2 - j % len(rows)] if j % len(rows) < len(rows) - 1 else rows[-1] - 1024
            h = (low - high) / 1024 * size
        else:
            h = s[-1] / round(s[-1] / pitch)
        q1 = min(q + h, s[-1])
        cut = np.linspace(0, 1, cols + 1)
        if not rows:
            cut[1:-1] += k.rng.uniform(-.35, .35, cols - 1) / cols
        low_d = lap * k.rng.uniform(.85, 1.15, cols + 1)
        for c in range(cols):
            tone = shade(k, tint, by if rows else .1)
            a, b, e, f = point(cut[c], at(q)), point(cut[c + 1], at(q)), point(cut[c + 1], at(q1)), point(cut[c], at(q1))
            pa, pb = a[0] + a[1] * low_d[c], b[0] + b[1] * low_d[c + 1]
            pe, pf = e[0] + e[1] * 4, f[0] + f[1] * 4
            if rows:
                span = np.linalg.norm(np.array([S(cut[c], at(q)) - S(.5, at(q)), S(cut[c + 1], at(q)) - S(.5, at(q))]), axis=1)
                x0, x1 = (cut[c] - .5) * wide / size, (cut[c + 1] - .5) * wide / size
                r = 1 if wide < 1 else np.linalg.norm(pf - pe) / max(np.linalg.norm(pb - pa), 1)
                m = (x0 + x1) / 2
                U = [(x0, low / 1024), (x1, low / 1024), (m + (x1 - m) * r, (low - (q1 - q) / size * 1024) / 1024), (m + (x0 - m) * r, (low - (q1 - q) / size * 1024) / 1024)]
            else:
                U = grain(k, [0, 0, 1, 1], [cut[c] * wide, cut[c + 1] * wide, cut[c + 1] * wide, cut[c] * wide])
            if np.linalg.norm(pe - pf) < 2:
                poly(k, [pa, pb, pe], [a[1], b[1], e[1]], mat, tone, np.array(U)[:3])
            else:
                poly(k, [pa, pb, pe, pf], [a[1], b[1], e[1], f[1]], mat, tone, np.array(U))
            U = np.array(U)[[0, 1, 1, 0]] + np.array([(0, 0), (0, 0), (0, .012), (0, .012)])
            poly(k, [pa, pb, b[0] - b[1] * 4, a[0] - a[1] * 4], [-a[2], -b[2], -b[2], -a[2]], mat, tone * .62, U)
        q, j = q1, j + 1


def ruled(a, b, c, d):
    """The surface between an eave a-b and a ridge d-c, for courses."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    return lambda u, t: (a + (b - a) * u) * (1 - t) + (d + (c - d) * u) * t


def along(line, soft=.18):
    """A polyline as a function of 0..1 over its length, its corners a little rounded."""
    L = np.asarray(line, float)
    if soft:
        out = [L[0]]
        for a, b, c in zip(L, L[1:], L[2:]):
            for t in (0, .5, 1):
                p, q = b + (a - b) * soft, b + (c - b) * soft
                out.append(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t)
        L = np.array(out + [L[-1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))] 
    s /= s[-1]
    f = lambda t: np.array([np.interp(t, s, L[:, i]) for i in range(L.shape[1])])
    f.points = L
    return f


# --------------------------------------------------------------------- walls
BIG = dict(ashlar=1.5)                                  # ashlar shows larger stones, as in 1997


class Wall:
    """An upright face. side: "+z", "-z", "+x", "-x" with `at` where it stands and w in world coordinates; or two points (x, z), left and
    right as seen from outside, and then w runs from the first. lean: how much it draws back a unit of height."""

    def __init__(self, k, side, at=0, lean=0):
        self.k, self.lean, self.sign = k, lean, 1
        if isinstance(side, str):
            self.N = np.array([(side[1] == "x") * 1.0, 0, side[1] == "z"]) * (1 if side[0] == "+" else -1)
            self.R = np.cross(Y, self.N)
            self.O, self.sign = np.abs(self.N) * at, 1 if self.R.sum() > 0 else -1
        else:
            p, q = (np.array([v[0], 0, v[1]], float) for v in (side, at))
            self.O, self.R = p, unit(q - p)
            self.N = np.cross(self.R, Y)

    def p(self, w, y, d=0):
        return self.O + self.R * w * self.sign + Y * y + self.N * (d - self.lean * y)

    def pts(self, line, d=0):
        return [self.p(w, y, d) for w, y in line]

    def span(self, w0, w1):
        """Two w's, the left one first."""
        return (w0, w1) if (w1 - w0) * self.sign > 0 else (w1, w0)

    def panel(self, outline, mat, tint=WHITE, holes=(), d=0, step=700, scale=None, shift=(0, 0)):
        """The wall itself, cut into pieces so its shading can vary, with square holes (w0, w1, y0, y1)."""
        scale = scale or BIG.get(mat, 1)
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((w, y, 0)) for w, y in outline])
        W, H = np.array(outline, float).T
        cuts = [{h[0] for h in holes} | {h[1] for h in holes}, {h[2] for h in holes} | {h[3] for h in holes}]
        for axis, v in enumerate((W, H)):
            line = sorted({v.min(), v.max()} | {c for c in cuts[axis] if v.min() < c < v.max()})
            for a, b in zip(line, line[1:]):
                n = max(1, round((b - a) / step))
                line = line + [a + (b - a) * i / n for i in range(1, n)]
            no = Vector((axis == 0, axis == 1, 0))
            for c in line:
                if v.min() + 1 < c < v.max() - 1:
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=no * c, plane_no=no)
        for f in bm.faces[:]:
            c = f.calc_center_median()
            if any(min(h[:2]) < c.x < max(h[:2]) and h[2] < c.y < h[3] for h in holes):
                continue
            poly(self.k, [self.p(v.co.x, v.co.y, d) for v in f.verts], unit(self.N + Y * self.lean), mat, tint, scale=scale, shift=shift)
        bm.free()

    def quad(self, w0, w1, y0, y1, d, mat, tint, **kw):
        poly(self.k, self.pts([(w0, y0), (w1, y0), (w1, y1), (w0, y1)], d), self.N, mat, tint, **kw)

    def block(self, outline, d0, d1, mat, tint=WHITE, bevel=12, by=.06):
        """A convex slab standing out of the wall with a round edge; it has no back."""
        P = np.array(outline, float)
        c, n = P.mean(0), len(P)
        E = np.roll(P, -1, 0) - P
        O = np.c_[E[:, 1], -E[:, 0]] / np.linalg.norm(E, axis=1)[:, None]
        O *= np.sign(((P - c) * O).sum(1))[:, None]
        B = [(O[i - 1] + O[i]) / max(1 + O[i - 1] @ O[i], .4) for i in range(n)]
        inner = [P[i] - B[i] * bevel for i in range(n)]
        tone, shift = shade(self.k, tint, by), self.k.rng.uniform(0, 1, 2)
        flat = lambda v: self.R * v[0] * self.sign
        poly(self.k, self.pts(inner, d1), self.N, mat, tone, shift=shift)
        for i in range(n):
            j = (i + 1) % n
            o = unit(flat(O[i]) + Y * O[i][1])
            soft = unit(o + self.N * .9)
            poly(self.k, self.pts([P[i], P[j]], d1 - bevel) + self.pts([inner[j], inner[i]], d1), [soft, soft, unit(self.N + o * .3), unit(self.N + o * .3)], mat, tone, shift=shift)
            poly(self.k, self.pts([P[i], P[j]], d0) + self.pts([P[j], P[i]], d1 - bevel), [o, o, soft, soft], mat, tone * .94, shift=shift)

    def slab(self, w0, w1, y0, y1, d0, d1, mat, tint=WHITE, bevel=12, by=.06):
        self.block([(w0, y0), (w1, y0), (w1, y1), (w0, y1)], d0, d1, mat, tint, bevel, by)

    def run(self, line, section, mat, tint=WHITE, d=0, **kw):
        """A section along a line on the wall. A line going right (or round against the clock) has b downwards (or outwards)."""
        sweep(self.k, self.pts(line, d), self.N, section, mat, tint, **kw)

    def loop(self, w0, w1, y0, y1):
        a, b = self.span(w0, w1)
        return [(a, y0), (b, y0), (b, y1), (a, y1)]


def beam(wall, line, width=160, out=28, tint=DARK, mat="planks", back=0):
    """A timber let into the wall along a line, `width` across."""
    wall.run(line, [(-width / 2, back), (-width / 2, out - 8), (-width / 2 + 8, out), (width / 2 - 8, out), (width / 2, out - 8), (width / 2, back)], mat, tint, open=True)


def quoins(k, corner, y0, y1, a=None, b=None, tall=300, long=330, short=200, out=24, tint=STONE):
    """Corner stones, long and short by turns. a, b: (wall, w of the corner, which way w goes into the wall)."""
    n = max(1, round((y1 - y0) / tall))
    h = (y1 - y0) / n
    for i in range(n):
        for side, (wall, w, way) in enumerate(s for s in (a, b) if s):
            size = (long if (i + side) % 2 else short) * k.rng.uniform(.94, 1.06)
            over = out if a and b else 0
            wall.slab(w - way * over, w + way * size, y0 + h * i + 4, y0 + h * (i + 1) - 4, 0, out, "marble", tint, 16, .08)


def cornice(k, path, y0, y1, inside=300, out=45, mat="plaster", tint=TEAL, closed=False, **kw):
    """The moulded edge of a flat roof, along the top of its walls (x, z), outside on the left hand of someone walking it."""
    h = y1 - y0
    s = [(0, 0), (out * .55, h * .1), (out * .55, h * .3), (out, h * .45), (out, h - 18), (out - 14, h), (-inside, h), (-inside, h - 45)]
    sweep(k, [(x, y0, z) for x, z in path], Y, s, mat, tint, closed=closed, open=True, **kw)


def band(k, path, y0, y1, out=30, mat="marble", tint=STONE, closed=False):
    """A plain stone course round the walls, under a roof."""
    h = y1 - y0
    sweep(k, [(x, y0, z) for x, z in path], Y, [(0, 0), (out * .6, 14), (out * .6, h * .4), (out, h * .55), (out, h - 14), (out - 14, h), (0, h)], mat, tint, closed=closed, open=True)


def coping(k, path, width, high=70, lap=24, mat="marble", tint=GREY, stones=520):
    """Cap stones along the middle of a wall's top (x, y, z)."""
    path = [np.asarray(p, float) for p in path]
    for p, q in zip(path, path[1:]):
        n = max(1, round(np.linalg.norm(q - p) / stones))
        side = unit(np.cross(q - p, Y))
        up = np.cross(side, unit(q - p))
        for i in range(n):
            a, b = p + (q - p) * i / n, p + (q - p) * (i + 1) / n
            g = unit(q - p) * 3
            w = width / 2 + lap
            sweep(k, [a + g, b - g], up, [(-w, -6), (-w, high * .7), (-w + 22, high), (w - 22, high), (w, high * .7), (w, -6)], mat, tint, step=0, by=.07)


def eave(k, line, x0, x1, face, wide=70, high=60, mat="planks", tint=DARK, back=20):
    """The edge of a roof at a gable: a board along the roof's line [(z, y)] at x0..x1. face: which way is out, +1 or -1 in x."""
    a, b = (x0, x1) if face > 0 else (x1, x0)
    pts = [np.array([a, y, z]) for z, y in line]
    sweep(k, pts, (face, 0, 0), [(-high, -back), (-high, wide - 10), (-high + 10, wide), (8, wide), (18, wide - 10), (18, -back)], mat, tint, step=0)


# ------------------------------------------------------------ doors, windows
def curl(kind, turn=7.2, n=22):
    """The line of an S or a C scroll with rolled ends, in the unit square."""
    s = np.linspace(-1, 1, 600)
    a = turn * np.abs(s) ** 2.6 * (1 if kind == "S" else np.sign(s))
    p = np.cumsum(np.c_[np.cos(a), np.sin(a)], 0)
    c, d = (math.cos(.95), math.sin(.95)) if kind == "S" else (1, 0)
    p = p @ np.array([[c, d], [-d, c]])
    q = np.r_[0, np.cumsum(np.abs(np.diff(a)) + 6 / 600)]                    # more points where it turns
    p = np.c_[np.interp(np.linspace(0, q[-1], n), q, p[:, 0]), np.interp(np.linspace(0, q[-1], n), q, p[:, 1])]
    return (p - p.min(0)) / np.ptp(p, 0)


def scroll(wall, kind, w0, w1, y0, y1, r, d, tint=GOLD, turn=7.2, flip=False, n=22, eyes=True):
    """A scroll of gilt relief that fills a box; w0 > w1 or flip mirror it."""
    c = curl(kind, turn, n)
    if flip:
        c[:, 1] = 1 - c[:, 1]
    path = [wall.p(w0 + (w1 - w0) * u, y0 + (y1 - y0) * v, d) for u, v in c]
    t = np.linspace(-1, 1, n)
    wall.k.tube(path, r * (1.25 - .6 * np.abs(t) ** 1.5), "plain", tint, n=4)
    for u, v in (c[1], c[-2]) if eyes else ():
        boss(wall, w0 + (w1 - w0) * u, y0 + (y1 - y0) * v, r * 1.5, d, tint)


def boss(wall, w, y, r, d, tint=GOLD, n=6, mat="plain"):
    ring = [(w + r * math.cos(a), y + r * math.sin(a)) for a in np.arange(n) * 2 * math.pi / n]
    wall.block(ring, d - r * .3, d + r * .75, mat, tint, r * .55, 0)


def ring(wall, w, y, r, thick=20, d=30, tint=(255, 255, 255), mat="iron"):
    """A ring that hangs from a plate: to tie a boat, or to knock with."""
    k, n = wall.k, 16
    a = np.linspace(0, 2 * np.pi, n + 1)
    lean = .18 * r
    k.tube([wall.p(w + r * math.sin(t), y - r + r * math.cos(t), d + lean * (.4 - .4 * math.cos(t))) for t in a], [thick] * (n + 1), mat, tint, n=6)
    boss(wall, w, y + thick, thick * 2.1, 6, tint, 8, mat)
    k.tube([wall.p(w, y + thick * .5, 0), wall.p(w, y + thick * .9, d + thick), wall.p(w, y - thick * .4, d + thick * 1.6)], [thick * .8, thick * .8, thick * .5], mat, tint, n=5)


def moulding(wall, w0, w1, y0, y1, wide, d0, d1, tint=GOLD, mat="plain"):
    wall.run(wall.loop(w0, w1, y0, y1), [(-wide, d0), (-wide * .7, d1), (-wide * .3, d1), (0, d0)], mat, tint, closed=True, open=True, by=0)


def carved_door(wall, w0, w1, y0, y1, tint=OAK, deep=26):
    """The island's house door: two carved panels in a dark frame. It needs a hole of its size in the wall."""
    k = wall.k
    a, b = wall.span(w0, w1)
    s, W, H = (1 if b > a else -1), abs(b - a), y1 - y0
    f = W * .075
    wall.run([(b, y0), (b, y1), (a, y1), (a, y0)], [(-f, -deep - 50), (-f, 12), (-f * .75, 26), (-f * .2, 26), (0, 14), (0, -deep - 50)], "planks", DARK, open=True, step=0)
    x = lambda t: a + s * (f + (W - 2 * f) * t)                     # across the leaf, 0..1
    v = lambda t: y0 + (H - f) * t
    L = W - 2 * f
    for i in range(4):                                              # the leaf, four boards
        poly(k, wall.pts([(x(i / 4), y0), (x((i + 1) / 4), y0), (x((i + 1) / 4), v(1)), (x(i / 4), v(1))], -deep), wall.N, "planks", shade(k, tint),
             grain(k, [0, 1, 1, 0], [H, H, 0, 0]))
    g = L * .035
    for lo, hi in ((.47, .965), (.055, .345)):
        moulding(wall, x(.06), x(.94), v(lo), v(hi), g, -deep, -deep + 24)
        wall.slab(x(.12), x(.88), v(lo) + L * .07, v(hi) - L * .07, -deep, -deep + 16, "planks", np.array(tint) * 1.08, 26, 0)
    wall.slab(x(.0), x(1), v(.365), v(.45), -deep, -deep + 26, "planks", tint, 12)
    for t in (.39, .425):
        wall.slab(x(.03), x(.97), v(t) - 5, v(t) + 5, -deep + 24, -deep + 33, "plain", GOLD, 4)
    d, r = -deep + 20, L * .022
    for m in (1, -1):
        c = lambda t: x(.5 + m * t)
        scroll(wall, "S", c(.045), c(.33), v(.60), v(.92), r * 1.15, d)
        scroll(wall, "C", c(.05), c(.33), v(.51), v(.61), r * .9, d, n=20)
        scroll(wall, "S", c(.05), c(.34), v(.11), v(.30), r, d, flip=True)
        wall.block([(c(.0), v(.70)), (c(.045), v(.77)), (c(0), v(.90))], d - 14, d + 14, "plain", GOLD, 6, 0)
    boss(wall, x(.5), v(.66), L * .05, d, GOLD, 8)
    boss(wall, x(.5), v(.20), L * .04, d, GOLD, 8)
    ring(wall, x(.87), v(.44), L * .045, L * .011, -deep + 38, GOLD, "plain")


def glass(wall, w0, w1, y0, y1, d, low=(92, 196, 168), high=(46, 138, 120), flags=0):
    """A pane, lighter below, with a slanting shine."""
    P = [(w0, y0), (w1, y0), (w1, y1), (w0, y1)]
    j = wall.k.rng.uniform(.92, 1.08)
    poly(wall.k, wall.pts(P, d), wall.N, "plain", np.clip(np.array([low, low, high, high]) * j, 0, 255), flags=flags)
    x, y = (lambda t: w0 + (w1 - w0) * t), (lambda t: y0 + (y1 - y0) * t)
    shine = np.clip(np.array(low) * 1.12 + 12, 0, 255)
    for t, w in ((.42, .1), (.6, .04)):
        poly(wall.k, wall.pts([(x(t - .3), y(.12)), (x(t - .3 + w), y(.12)), (x(t + w), y(.88)), (x(t), y(.88))], d + 1.5), wall.N, "plain", shine, flags=flags)


def window(wall, w0, w1, y0, y1, nx=2, ny=2, wide=None, frame=GOLD, deep=30):
    """A gilt frame with sea-green panes. It needs a hole of its size in the wall."""
    a, b = wall.span(w0, w1)
    W, H = abs(b - a), y1 - y0
    f = wide or min(W, H) * .075
    wall.run(wall.loop(w0, w1, y0, y1), [(-f, -deep - 6), (-f, 8), (-f * .7, 24), (-f * .25, 24), (0, 10), (0, -deep - 6)], "plain", frame, closed=True, open=True)
    x, y = (lambda i: a + (b - a) * i / nx), (lambda i: y0 + H * i / ny)
    for i in range(nx):
        for j in range(ny):
            glass(wall, x(i), x(i + 1), y(j), y(j + 1), -deep)
    bar = [(-f * .32, -deep), (-f * .2, -deep + 26), (f * .2, -deep + 26), (f * .32, -deep)]
    for i in range(1, nx):
        wall.run([(x(i), y0 + f), (x(i), y1 - f)], bar, "plain", np.array(frame) * .9, open=True, caps=False, step=0)
    for j in range(1, ny):
        wall.run([(a + (b - a) * f / W, y(j)), (b - (b - a) * f / W, y(j))], bar, "plain", np.array(frame) * .9, open=True, caps=False, step=0)


def arch(wall, w0, w1, y0, y1, thick, rise, legs=3, stones=7, out=28, tint=STONE):
    """Dressed stones round an opening: two legs and a round head; between head and opening a plain grey stone."""
    c, half, spring = (w0 + w1) / 2, abs(w1 - w0) / 2, y1 - rise
    for m in (1, -1):
        for i in range(legs):
            h = (spring - y0) / legs
            t = thick * (1.0 if i % 2 else .94)
            wall.slab(c + m * (half - t), c + m * half, y0 + h * i + 4, y0 + h * (i + 1) - 4, 0, out, "marble", tint, 20, .07)
    at = lambda a, g: (c + (half - g) * math.cos(a), spring + (rise - g) * math.sin(a))
    ang = np.linspace(0, math.pi, stones + 1)
    for i in range(stones):
        a, b, g = ang[i] + .012, ang[i + 1] - .012, -14 if i == stones // 2 else 0
        m = (a + b) / 2
        wall.block([at(a, thick), at(a, g), at(m, g), at(b, g), at(b, thick), ], 0, out + (6 if g else 0), "marble", tint, 18, .07)
    poly(wall.k, wall.pts([at(a, thick * .6) for a in np.linspace(0, math.pi, 13)], 5), wall.N, "marble", GREY)


def arched_window(wall, w0, w1, y0, y1):
    """The town's window: a gilt frame in a stone arch. Returns the hole to leave in the wall."""
    W, H, c = abs(w1 - w0), y1 - y0, (w0 + w1) / 2
    arch(wall, w0, w1, y0, y1, W * .165, H * .4)
    g = (c - W * .315, c + W * .315, y0 + H * .12, y0 + H * .64)
    window(wall, *g, nx=2, ny=2)
    wall.slab(c - W * .345, c + W * .345, y0, y0 + H * .115, 0, 30, "marble", STONE, 16)
    return g


def shop_door(wall, w0, w1, y0, y1, sign=None):
    """A shop's door in a stone arch: dark glass with the shop's sign over a carved bronze panel. Returns the hole to leave."""
    k, W, H, c = wall.k, abs(w1 - w0), y1 - y0, (w0 + w1) / 2
    arch(wall, w0, w1, y0, y1, W * .165, H * .25, legs=5)
    h0, h1, top = c - W * .325, c + W * .325, y0 + H * .765
    a, b = wall.span(h0, h1)
    f, s = W * .045, wall.sign
    wall.run([(b, y0), (b, top), (a, top), (a, y0)], [(-f, -60), (-f, 10), (-f * .7, 24), (-f * .3, 24), (0, 12), (0, -60)], "planks", OAK, open=True, step=0)
    x = lambda t: a + (b - a) * (f / abs(b - a) + (1 - 2 * f / abs(b - a)) * t)
    mid, w = y0 + H * .37, W * .55
    glass(wall, x(0), x(1), mid, top - f, -36, (64, 96, 104), (30, 52, 62))
    moulding(wall, x(0), x(1), mid, top - f, f * .5, -36, -6, OAK, "planks")
    wall.slab(x(0), x(1), mid - H * .03, mid + H * .008, -36, 6, "planks", OAK)
    wall.quad(x(0), x(1), y0, mid, -30, "planks", (196, 146, 108))
    moulding(wall, x(.05), x(.95), y0 + H * .035, mid - H * .045, f * .4, -30, -8)
    lo, hi = y0 + H * .06, mid - H * .065
    for m in (1, -1):
        q = lambda t: x(.5 + m * t)
        for y2, y3, fl in ((lo + (hi - lo) * .53, hi, False), (lo, lo + (hi - lo) * .47, True)):
            scroll(wall, "S", q(.03), q(.38), y2, y3, w * .013, -20, (214, 150, 60), flip=fl, n=17, eyes=False)
    boss(wall, x(.5), (lo + hi) / 2, w * .045, -22, GOLD, 8)
    boss(wall, x(.93), mid + H * .03, w * .025, 0, GOLD, 8)
    if sign:
        sign(wall, c, (mid + top - f) / 2, min(w * .8, (top - f - mid) * .85))
    return (h0, h1, y0, top)


# --------------------------------------------------------------------- signs
def spin(wall, w, y, profile, mat, tint, d, n=12):
    """[(radius, height)] turned about an upright on the wall; only a round half stands out."""
    o = wall.p(w, y, d)
    wall.k.lathe(tuple(o), profile, mat, tint, n)


def lifebuoy(wall, w, y, s):
    k, r = wall.k, s * .37
    for i in range(8):
        a = np.linspace(i * math.pi / 4 - (.27 if i % 2 else .52) + .39, i * math.pi / 4 + (.27 if i % 2 else .52) + .39, 4)
        k.tube([wall.p(w + r * math.cos(t), y + r * math.sin(t), 6) for t in a], [s * (.115 if i % 2 else .098)] * 4, "plain", (54, 110, 122) if i % 2 else (246, 246, 240), n=8)


def cocktail(wall, w, y, s):
    k, d = wall.k, 10
    b = y - s * .5
    spin(wall, w, b, [(s * .16, 0), (s * .15, s * .03), (s * .03, s * .07), (s * .025, s * .22), (s * .1, s * .28)], "plain", (110, 170, 176), d)
    spin(wall, w, b, [(s * .1, s * .28), (s * .17, s * .38), (s * .2, s * .52), (s * .19, s * .66)], "plain", (226, 150, 44), d)
    boss(wall, w - s * .17, b + s * .68, s * .1, d + s * .1, (232, 74, 56), 8)
    boss(wall, w - s * .17, b + s * .68, s * .05, d + s * .17, (250, 226, 150), 8)
    k.tube([wall.p(w + s * .04, b + s * .5, d + 10), wall.p(w + s * .27, b + s * .98, d + 10)], [s * .018] * 2, "plain", (236, 92, 84), n=5)
    for a in (-.9, -.35, .2, .7):
        p, q = np.array([w - s * .04, b + s * .66]), np.array([math.sin(a), math.cos(a)]) * s * .34
        o = np.array([q[1], -q[0]]) * .16
        wall.block([p, p + q * .5 + o, p + q, p + q * .5 - o], d - 6, d + 12, "plain", (62, 132, 74), 5, .12)


def crate(wall, w, y, s):
    """A provisions box, seen from its corner."""
    q = s * .27
    m = Matrix.Translation(Vector(wall.p(w, y, 0))) @ Matrix.Rotation(.5, 4, Vector(wall.R)) @ Matrix.Rotation(math.pi / 4, 4, "Y")
    wall.k.box((-q, -q, -q), (q, q, q), "planks", (232, 150, 104), 0, matrix=m, scale=.4)
    for a in (-1, 1):
        for b in (-1, 1):
            for lo, hi in (((-q, a * q, b * q), (q, a * q, b * q)), ((a * q, -q, b * q), (a * q, q, b * q)), ((a * q, b * q, -q), (a * q, b * q, q))):
                e = s * .032
                wall.k.box(np.array(lo) - e, np.array(hi) + e, "plain", (120, 130, 140), 0, matrix=m)


def flasks(wall, w, y, s):
    """The chemist's: a steel flask and a round green one."""
    b = y - s * .46
    spin(wall, w - s * .13, b, [(s * .12, 0), (s * .18, s * .1), (s * .19, s * .4), (s * .13, s * .58), (s * .06, s * .64), (s * .06, s * .72)], "plain", (156, 152, 156), 0)
    spin(wall, w - s * .13, b, [(s * .1, s * .72), (s * .11, s * .8), (s * .06, s * .9)], "plain", (206, 206, 212), 0)
    spin(wall, w + s * .2, b, [(s * .1, 0), (s * .17, s * .08), (s * .17, s * .18), (s * .06, s * .3)], "plain", (112, 146, 66), 18)
    spin(wall, w + s * .2, b, [(s * .055, s * .3), (s * .05, s * .5), (s * .075, s * .53)], "plain", (120, 200, 210), 18)
    wall.k.tube([wall.p(w + s * .19, b + s * .2, 40), wall.p(w + s * .28, b + s * .62, 40)], [s * .028] * 2, "plain", (226, 62, 58), n=5)


def outfitter(wall, w, y, s):
    """A dark bottle of air and a green can."""
    b, left = y - s * .45, w - wall.sign * s * .2
    spin(wall, left, b, [(s * .13, 0), (s * .16, s * .05), (s * .16, s * .6), (s * .09, s * .74), (s * .05, s * .76), (s * .05, s * .84)], "plain", (74, 74, 84), 0)
    spin(wall, left, b, [(s * .175, s * .2), (s * .175, s * .26)], "plain", (190, 190, 196), 0)
    a = wall.sign * s
    c = (92, 138, 84)
    for q0, q1, y0, y1, d in ((.0, .38, .0, .52, 34), (.06, .32, .56, .63, 26), (.06, .11, .5, .6, 26), (.27, .32, .5, .6, 26)):
        wall.slab(w + a * q0, w + a * q1, b + s * y0, b + s * y1, -30, d, "plain", c, 9, 0)
    for u, v in (((.05, .06), (.33, .46)), ((.33, .06), (.05, .46))):
        wall.run([(w + a * u[0], b + s * u[1]), (w + a * v[0], b + s * v[1])], [(-7, 34), (-7, 42), (7, 42), (7, 34)], "plain", (64, 102, 62), open=True, step=0)


def parchment(wall, w0, w1, y0, y1):
    """The inn's board: a scroll with a house drawn on it."""
    k, W, H, s = wall.k, abs(w1 - w0), y1 - y0, wall.sign
    x = lambda t: wall.span(w0, w1)[0] + s * W * t
    v = lambda t: y0 + H * t
    skin, ink, red = (250, 214, 142), (112, 66, 38), (206, 96, 60)
    line = [(x(.02), v(.05)), (x(.5), v(0)), (x(.97), v(.06)), (x(1), v(.5)), (x(.96), v(.95)), (x(.5), v(1)), (x(.03), v(.94)), (x(.0), v(.5))]
    wall.block(line, 6, 30, "plaster", skin, 10, 0)
    for t in (.0, 1):
        k.tube([wall.p(x(t), v(-.06), 34), wall.p(x(t), v(1.06), 34)], [H * .07] * 2, "plaster", (240, 190, 116), n=8)
        for e in (-.08, 1.08):
            boss(wall, x(t), v(e), H * .06, 34, red, 8)
    ln = lambda pts, r=.018: wall.run([(x(a), v(b)) for a, b in pts], [(-H * r, 28), (-H * r, 40), (H * r, 40), (H * r, 28)], "plain", ink, open=True, step=0)
    ln([(.24, .2), (.76, .2)]); ln([(.3, .2), (.3, .52)]); ln([(.7, .2), (.7, .52)])
    ln([(.2, .48), (.34, .78), (.66, .78), (.8, .48), (.2, .48)]); ln([(.58, .78), (.58, .92), (.65, .92), (.65, .78)])
    wall.slab(x(.45), x(.55), v(.2), v(.42), 28, 40, "plain", ink, 3)
    for t in (.36, .6):
        wall.slab(x(t), x(t + .05), v(.3), v(.42), 28, 40, "plain", red, 3)


def lettering(wall, text, w0, w1, y0, y1, d=8, deep=16, tint=(246, 178, 74)):
    """Words in gilt relief, fitted into a box."""
    import bpy
    cu = bpy.data.curves.new("t", "FONT")
    f = Path("C:/Windows/Fonts/segoescb.ttf")
    if f.exists():
        cu.font = bpy.data.fonts.load(str(f))
    cu.body, cu.resolution_u, cu.extrude = text, 1, .5
    o = bpy.data.objects.new("t", cu)
    me = o.to_mesh()
    P = np.array([v.co[:] for v in me.vertices])
    lo, hi = P.min(0), P.max(0)
    a, b = wall.span(w0, w1)
    q = min(abs(b - a) / (hi[0] - lo[0]), (y1 - y0) / (hi[1] - lo[1]))
    mid = (lo + hi) / 2
    bm = bmesh.new()
    V = [bm.verts.new(wall.p((a + b) / 2 + wall.sign * (p[0] - mid[0]) * q, (y0 + y1) / 2 + (p[1] - mid[1]) * q, d + (p[2] + .5) * deep)) for p in P]
    for t in me.polygons:
        if abs(t.normal.z) < .5 or t.normal.z > 0:
            try:
                bm.faces.new([V[i] for i in t.vertices])
            except ValueError:
                pass
    o.to_mesh_clear()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=(y1 - y0) * .022)
    wall.k.mesh(bm, "plain", tint)


# -------------------------------------------------------- green, trellis, etc.
def ivy(wall, w0, w1, y1, drop, rows=1, d=34, tint=(255, 255, 255), wide=600):
    """Ivy that hangs down a wall from y1, or climbs it in several rows."""
    k = wall.k
    for r in range(rows):
        n = max(1, round(abs(w1 - w0) / wide * 1.3))
        for i in range(n):
            w = w0 + (w1 - w0) * (i + .5) / n + k.rng.uniform(-.12, .12) * wide
            h = drop * k.rng.uniform(.85, 1.15)
            top = y1 - (y1 - drop * .8) * r / max(rows, 1) + k.rng.uniform(-40, 40)
            size = wide * k.rng.uniform(.9, 1.15)
            k.card(wall.p(w, max(top - h, 0), d + 6 * i % 20 - 14), Y * min(h, top) + wall.N * 26, wall.R * size, "ivy", normal=wall.N + Y * .5,
                   tint=np.array(tint) * k.rng.uniform(.82, 1), sway=(70, 0))


def bloom(wall, w, y, size, d=86, colour=(236, 92, 96), leaf=(96, 170, 96)):
    """A big flower with its leaves, flat on the wall."""
    for i in range(6):
        a = i * math.pi / 3 + .3
        u, o = np.array([math.cos(a), math.sin(a)]) * size, np.array([-math.sin(a), math.cos(a)]) * size * .22
        p = np.array([w, y])
        wall.block([p + u * .2, p + u * .7 - o, p + u, p + u * .7 + o], d - 26, d - 10, "plain", leaf, 8, .14)
    boss(wall, w, y, size * .42, d - 10, colour, 8)
    boss(wall, w, y, size * .17, d + size * .2, (250, 206, 92), 6)


def trellis(wall, w0, w1, y0, y1, pitch=300, lath=34, tint=(214, 158, 112), mat="planks", d=10, frame=True, thick=16):
    """A lattice of crossed laths."""
    a, b = sorted((w0, w1))
    W, H = b - a, y1 - y0
    for way in (1, -1):
        for i in range(math.ceil((W + H) / pitch)):
            q = (i + .5) * pitch - H                                   # where the lath meets the bottom
            t0, t1 = max(0, -q), min(H, W - q)
            if t1 - t0 < 40:
                continue
            e = lambda t: ((a + q + t) if way > 0 else (b - q - t), y0 + t)
            z = d + (thick if way < 0 else 0)
            wall.run([e(t0), e(t1)], [(-lath / 2, z), (-lath / 2, z + thick), (lath / 2, z + thick), (lath / 2, z)], mat, tint, open=True, caps=False, step=1200)
    if frame:
        wall.run(wall.loop(a, b, y0, y1), [(-lath * 1.3, d - 4), (-lath * 1.3, d + thick * 2 + 6), (0, d + thick * 2 + 6), (0, d - 4)], mat, tint, closed=True, open=True)


def loophole(wall, c, y0, y1, half, tint=STONE):
    """A cross-shaped slit between dressed stones."""
    h, s = y1 - y0, half * .3
    dark = (78, 84, 100)
    wall.quad(c - s, c + s, y0 + h * .08, y1 - h * .08, 4, "plain", dark)
    wall.quad(c - half * .72, c + half * .72, y0 + h * .5 - s, y0 + h * .5 + s, 4, "plain", dark)
    for m in (1, -1):
        w = lambda t: c + m * half * t
        for a, b, y2, y3 in ((.3, .95, .08, .36), (.3, .8, .64, .92), (.72, 1.12, .37, .63), (0, .55, -.05, .07), (0, .55, .93, 1.05)):
            wall.slab(w(a), w(b), y0 + h * y2, y0 + h * y3, 0, 26, "marble", tint, 14, .08)


def chimney(k, x, z, y0, y1, wide=360, deep=300, mat="rubble", tint=RUBBLE):
    """A stack with a stone cap and a clay pot."""
    w, d = wide / 2, deep / 2
    k.box((x - w, y0, z - d), (x + w, y1, z + d), mat, tint, 10, 1)
    k.box((x - w - 35, y1, z - d - 35), (x + w + 35, y1 + 70, z + d + 35), "marble", STONE, 16, 1)
    k.lathe((x, y1 + 70, z), [(d * .62, 0), (d * .5, 130), (d * .62, 150), (d * .62, 190), (d * .42, 192), (d * .42, 60)], "plain", (196, 104, 70), 12)


def box_walls(k, x0, x1, z0, z1):
    return Wall(k, "-x", x0), Wall(k, "+x", x1), Wall(k, "-z", z0), Wall(k, "+z", z1)


# ================================================================= the houses
def cream_roof(k, P, down, **kw):
    boarded(k, P, -np.asarray(down, float), 165, 36, "plaster", CREAM, STRAW, 16, .05, other=STRAW, **kw)


def twinsen():
    """Twinsen's house: rubble walls, a pale boarded roof on a dark ridge beam."""
    k = House("house_twinsen", "6b73dada3055", "9e219737fca7")
    W, E, N, S = box_walls(k, -1520, 1520, -1280, 1600)
    side = [(-1280, 0), (1600, 0), (1600, 1920), (-1280, 1920)]
    gable = [(-1520, 0), (1520, 0), (1520, 1920), (160, 2720), (-160, 2720), (-1520, 1920)]
    door, back, left = (-560, 560, 0, 1900), (-1280, -480, 800, 1520), (-240, 560, 720, 1440)
    S.panel(gable, "rubble", RUBBLE, [door])
    N.panel(gable, "rubble", RUBBLE, [back])
    W.panel(side, "rubble", RUBBLE, [left])
    E.panel(side, "rubble", RUBBLE)
    carved_door(S, *door)
    window(N, *back)
    window(W, *left)
    for f in (S, N):
        beam(f, [(-1260, 2000), (1260, 2000)], 150)
        beam(f, [(0, 2076), (0, 2720)], 230)
        for m in (1, -1):
            beam(f, [(m * 760, 2076), (m * 420, 2500)], 110, 22)
    for f, w in ((N, back), (W, left)):
        a, b = sorted(w[:2])
        f.slab(a - 70, b + 70, w[2] - 95, w[2], 0, 30, "marble", STONE, 18)
    for f, g, p, q in ((S, E, (1520, -1), (1600, -1)), (S, W, (-1520, 1), (1600, -1)), (N, E, (1520, -1), (-1280, 1)), (N, W, (-1520, 1), (-1280, 1))):
        quoins(k, None, 0, 1860, (f, *p), (g, *q), 310, 300, 190, 18, FIELD)
    z0, z1 = -1345, 1665
    for m in (1, -1):
        cream_roof(k, [(m * 140, 2716, z0), (m * 1545, 1890, z0), (m * 1545, 1890, z1), (m * 140, 2716, z1)], (m * 1405, -826, 0), over=30)
        for z, f in ((1600, 1), (-1280, -1)):
            sweep(k, [(m * 150, 2712, z), (m * 1535, 1897, z)], (0, 0, f), [(-m * f * 5, 0), (-m * f * 5, 70), (m * f * 62, 70), (m * f * 62, 0)], "plaster", STRAW, step=0)
    sweep(k, [(0, 2710, z0 - 30), (0, 2710, z1 + 30)], Y, [(-165, 0), (-165, 40), (-80, 100), (80, 100), (165, 40), (165, 0)], "planks", DARK)
    ivy(E, 720, 1520, 1400, 800, 4)
    ivy(E, -260, 580, 1200, 760, 3)
    bloom(E, 160, 1010, 95)
    bloom(E, 1080, 1180, 80, colour=(250, 178, 80))
    return [k]


def neighbour():
    """The neighbour's: the same family, longer, with a porch on a post. Four bodies."""
    out = []
    k = House("house_neighbour_east", "94041b54c930", "f39b6ca46298"); out.append(k)
    S, N, E, I = Wall(k, "+z", 3125), Wall(k, "-z", -2187), Wall(k, "+x", 2187), Wall(k, "-x", 0)
    door = (718, 1781, 0, 1860)
    S.panel([(0, 0), (2187, 0), (2187, 1875), (156, 2890), (0, 2890)], "rubble", RUBBLE, [door])
    N.panel([(0, 0), (2187, 0), (2187, 1875), (0, 1875)], "rubble", RUBBLE)
    E.panel([(-2187, 0), (3125, 0), (3125, 1875), (-2187, 1875)], "rubble", RUBBLE)
    I.panel([(625, 0), (3125, 0), (3125, 2812), (625, 2812)], "rubble", RUBBLE)
    carved_door(S, *door)
    beam(S, [(0, 1945), (1930, 1945)], 140)
    beam(S, [(78, 2015), (78, 2900)], 156)
    beam(S, [(980, 2010), (560, 2560)], 110, 22)
    quoins(k, None, 0, 1820, (S, 2187, -1), (E, 3125, -1), 300, 300, 190, 18, FIELD)
    quoins(k, None, 0, 1820, (S, 0, 1), (I, 3125, -1), 300, 300, 190, 18, FIELD)
    quoins(k, None, 0, 1820, (N, 2187, -1), (E, -2187, 1), 300, 300, 190, 18, FIELD)
    trellis(E, 640, 1860, 60, 1800, 330)
    ivy(E, 720, 1780, 1250, 620, 3, 60)
    bloom(E, 1000, 820, 100, 90)
    bloom(E, 1480, 1120, 80, 90, (250, 178, 80))
    roof = lambda k, m, z0, z1: cream_roof(k, [(m * 130, 2962, z1), (m * 2215, 1858, z1), (m * 2215, 1858, z0), (m * 2031, 1955, max(z0, -2187)), (m * 130, 2962, max(z0, -781))] if z0 < -900 else
                                           [(m * 130, 2962, z1), (m * 2215, 1858, z1), (m * 2215, 1858, z0), (m * 130, 2962, z0)], (m * 2085, -1104, 0), over=25)
    hip = lambda k, m: (boarded(k, [(0, 2850, -781), (m * 130, 2850, -781), (m * 2100, 1862, -2215), (0, 1862, -2215)], (0, 988, 1434), 175, 34, "planks", WOOD),
                        sweep(k, [(m * 120, 2935, -760), (m * 2120, 1880, -2215)], Y, [(-80, -60), (-70, 58), (70, 58), (80, -60)], "planks", DARK, step=0),
                        sweep(k, [(m * 2187, 1862, -2200), (0, 1862, -2200)] if m > 0 else [(0, 1862, -2200), (m * 2187, 1862, -2200)], Y, rect(-10, 45, -55, 25), "planks", DARK))
    ridge = lambda k, m, z0, z1: sweep(k, [(0, 2955, z0), (0, 2955, z1)], Y, [(0, 0), (0, 160), (-m * 62, 160), (-m * 165, 50), (-m * 165, 0)], "planks", DARK)
    barge = lambda k, m, z, f: sweep(k, [(m * 140, 2958, z), (m * 2205, 1866, z)], (0, 0, f), [(-m * f * 5, 0), (-m * f * 5, 60), (m * f * 62, 60), (m * f * 62, 0)], "plaster", STRAW, step=0)
    roof(k, 1, -2187, 3185); hip(k, 1); ridge(k, 1, -820, 3215); barge(k, 1, 3125, 1)

    k = House("house_neighbour_west", "31a4d314420d"); out.append(k)
    S, N, W = Wall(k, "+z", 625), Wall(k, "-z", -2187), Wall(k, "-x", -2187)
    win = (-1562, -625, 625, 1406)
    S.panel([(-2187, 0), (0, 0), (0, 2900), (-156, 2900), (-2187, 1875)], "rubble", RUBBLE)
    N.panel([(-2187, 0), (0, 0), (0, 1875), (-2187, 1875)], "rubble", RUBBLE, [win])
    W.panel([(-2187, 0), (625, 0), (625, 1875), (-2187, 1875)], "rubble", RUBBLE)
    window(N, *win)
    N.slab(-1640, -545, 530, 625, 0, 30, "marble", STONE, 18)
    quoins(k, None, 0, 1820, (N, -2187, 1), (W, -2187, 1), 300, 300, 190, 18, FIELD)
    quoins(k, None, 0, 1820, (S, -2187, 1), (W, 625, -1), 300, 300, 190, 18, FIELD)
    roof(k, -1, -2187, 625); hip(k, -1); ridge(k, -1, -820, 625)

    k = House("house_neighbour_porch", "1fc7331adb5e"); out.append(k)
    roof(k, -1, 625, 3185); ridge(k, -1, 625, 3215); barge(k, -1, 3125, 1)
    boarded(k, [(-140, 2790, 625), (-1875, 1870, 625), (-1875, 1870, 3125), (-140, 2790, 3125)], (1735, 920, 0), 190, 6)
    poly(k, [(-140, 2786, 625), (-2187, 1840, 625), (-2187, 1840, 3125), (-140, 2786, 3125)], (.4, -.9, 0), "planks", DARK)
    sweep(k, [(-2010, 1760, 625), (-2010, 1760, 3125)], Y, rect(-90, 90, 0, 130, 14), "planks", DARK)
    sweep(k, [(-1900, 1945, 3040), (0, 1945, 3040)], Y, rect(-65, 65, -70, 70, 12), "planks", DARK)

    k = House("house_neighbour_post", "598ff2eafced"); out.append(k)
    c = (-2031, 2968)
    sweep(k, [(c[0], 90, c[1]), (c[0], 1870, c[1])], (0, 0, 1), rect(-125, 125, -125, 125, 26), "planks", OAK)
    k.box((c[0] - 156, 0, c[1] - 156), (c[0] + 156, 100, c[1] + 156), "marble", GREY, 22, 1)
    k.box((c[0] - 156, 1750, c[1] - 156), (c[0] + 156, 1875, c[1] + 156), "planks", DARK, 18, 1)
    return out


def harbour_rubble():
    """The small harbour house: rubble under a boat-shaped roof of boards."""
    k = House("house_harbour_rubble", "0bf12eef0f59", "3befaf6f3d8a")
    W, E, N, S = box_walls(k, -2000, 2500, -2250, 3000)
    line = [(3000, 2250), (2250, 3250), (1000, 3750), (-250, 3750), (-1500, 3250), (-2250, 2250)]
    door, win = (-1500, -500, 0, 1960), (1000, 2000, 500, 1500)
    N.panel([(-2000, 0), (2500, 0), (2500, 2000), (-2000, 2000)], "rubble", RUBBLE, [door])
    S.panel([(-2000, 0), (2500, 0), (2500, 2000), (-2000, 2000)], "rubble", RUBBLE)
    W.panel([(-2250, 0), (3000, 0), (3000, 2000), (-2250, 2000)], "rubble", RUBBLE)
    E.panel([(-2250, 0), (3000, 0), (3000, 2000), (-2250, 2000)], "rubble", RUBBLE, [win])
    carved_door(N, *door)
    window(E, *win)
    E.slab(910, 2090, 395, 500, 0, 30, "marble", STONE, 18)
    band(k, [(-2000, -2250), (-2000, 3000), (2500, 3000), (2500, -2250)], 2000, 2250, closed=True)
    ring(N, 1450, 850, 210, 34, 40)
    quoins(k, None, 0, 1990, (N, 2500, -1), (E, -2250, 1), 330, 340, 210, 18, FIELD)
    quoins(k, None, 0, 1990, (N, -2000, 1), (W, -2250, 1), 330, 340, 210, 18, FIELD)
    quoins(k, None, 0, 1990, (S, 2500, -1), (E, 3000, -1), 330, 340, 210, 18, FIELD)
    quoins(k, None, 0, 1990, (S, -2000, 1), (W, 3000, -1), 330, 340, 210, 18, FIELD)
    ivy(E, -1950, -1100, 1350, 800, 3)
    barrel(k, line, -2000, 2500, "planks")
    return [k]


def barrel(k, line, x0, x1, mat, over=60, cols=3, scale=1.0, tint=WOOD, gables=True):
    """A round roof along x over the line [(z, y)], from the +z eave over the top to the -z one; its gables boarded."""
    f = along(line)
    top = max(range(len(f.points)), key=lambda i: f.points[i][1])
    crest = (f.points[:, 1] > f.points[:, 1].max() - 1).nonzero()[0]
    mid = (f.points[crest[0]] + f.points[crest[-1]]) / 2
    halves = np.r_[f.points[:crest[0] + 1], [mid]], np.r_[f.points[crest[-1]:][::-1], [mid]]
    for m, h in zip((1, -1), halves):
        g = along(h, 0)
        S = lambda u, t, g=g, m=m: np.array([(x0 - over) + (x1 - x0 + 2 * over) * (u if m > 0 else 1 - u), g(t)[1], g(t)[0]])
        courses(k, S, mat, cols, scale, 30, 235, tint)
    ridge = [(x0 - over - 10, mid[1] - 4, mid[0]), (x1 + over + 10, mid[1] - 4, mid[0])]
    sweep(k, ridge, Y, [(-130, 0), (-120, 40), (-50, 62), (50, 62), (120, 40), (130, 0)], "planks" if mat == "planks" else "marble", DARK if mat == "planks" else (150, 150, 176), open=True)
    for x, s in ((x1, 1), (x0, -1)):
        pts = [np.array([x, y, z]) for z, y in f.points]
        sweep(k, pts, (s, 0, 0), [(-s * 6, 0), (-s * 6, over + 4), (s * 75, over + 4), (s * 75, 0)], "planks", DARK, step=0)
        if gables:
            w = Wall(k, "+x" if s > 0 else "-x", x)
            low, high = min(z for z, _ in line), max(z for z, _ in line)
            n = round((high - low) / 210)
            for i in range(n):                                          # upright boards cut to the curve
                a, b = low + (high - low) * i / n, low + (high - low) * (i + 1) / n
                z, y = f.points[::-1, 0], f.points[::-1, 1]
                ya, yb = np.interp((a, b), z, y)
                P = np.array(w.pts([(a + 4, 2230), (b - 4, 2230), (b - 4, yb), (a + 4, ya)], 12 + 6 * (i % 2)))
                poly(k, P, w.N, "planks", shade(k, tint, .1), grain(k, [0, 1, 1, 0], -P[:, 1]))
            w.panel([(z, y) for z, y in f.points], "plain", (60, 40, 30), step=5000)


def harbour_long():
    """The chandler's: a long ashlar house under a round slate roof."""
    k = House("house_harbour_long", "53f89f7385b0")
    W, E, N, S = box_walls(k, -4500, 4500, -2750, 2500)
    line = [(2500, 2250), (1750, 3250), (500, 3750), (-750, 3750), (-2000, 3250), (-2750, 2250)]
    front = [(-4500, 0), (4500, 0), (4500, 2000), (-4500, 2000)]
    N.panel(front, "ashlar", ASHLAR, [shop_door(N, 2000, 3500, 0, 2000, lifebuoy), arched_window(N, -3000, -1750, 500, 1750)], step=900)
    S.panel(front, "ashlar", ASHLAR, [arched_window(S, 500, 1750, 500, 1750), arched_window(S, 2750, 4000, 500, 1750)], step=900)
    f = along(line)
    for w in (W, E):
        w.panel([(-2750, 0), (2500, 0), (2500, 2000), (-2750, 2000)], "ashlar", ASHLAR, step=900)
        w.panel([(z, y) for z, y in f.points], "ashlar", ASHLAR, step=1200)
        beam(w, [(-2560, 2360), (2330, 2360)], 220)
        beam(w, [(-125, 2470), (-125, 3700)], 250)
    band(k, [(-4500, -2750), (-4500, 2500), (4500, 2500), (4500, -2750)], 2000, 2250, closed=True)
    for x in (700, 1550, -3700):
        ring(N, x, 820, 210, 34, 40)
    barrel(k, line, -4500, 4500, "slates", 50, 8, 1.5, SLATE, gables=False)
    return [k]


def tower():
    """The tower by the cliff: a white shaft with stone corners, a gabled porch, a terrace, and a lantern under slates. Seven bodies."""
    out = []
    PL, AS = (WHITE, "plaster"), (ASHLAR, "ashlar")
    white, stone = dict(mat="plaster", tint=(238, 246, 255)), dict(mat="ashlar", tint=ASHLAR)
    k = House("tower_shaft", "cc07f6169747"); out.append(k)
    N, S, top = Wall(k, "-z", -1459), Wall(k, "+z", 702), 4378
    N.panel([(-1729, 0), (1135, 0), (1135, top), (-1729, top)], **white)
    S.panel([(-1243, 0), (1135, 0), (1135, top), (-1243, top)], **white)
    C = Wall(k, (-1513, 486), (-1243, 702))
    C.panel([(0, 0), (346, 0), (346, top), (0, top)], **white)
    W, B = Wall(k, "-x", -1513), Wall(k, "-x", -1729)
    W.panel([(-702, 0), (486, 0), (486, top), (-702, top)], **white)
    B.panel([(-1459, 0), (-702, 0), (-702, top), (-1459, top)], **stone)
    Wall(k, "+z", -702).panel([(-1729, 0), (-1513, 0), (-1513, top), (-1729, top)], **stone)
    quoins(k, None, 0, top, (W, -702, 1), None, 330, 340, 190)
    quoins(k, None, 0, top, (N, -1729, 1), None, 330, 560, 400)
    quoins(k, None, 0, top, (N, 1135, -1), None, 330, 560, 400)
    quoins(k, None, 0, top, (S, 1135, -1), None, 330, 560, 400)
    quoins(k, None, 0, 4000, (S, -1243, 1), None, 330, 300, 170)
    quoins(k, None, 0, 4000, (W, 486, -1), None, 330, 300, 170)
    # corbel under the parapet's corner
    Wall(k, "-x", -1729).panel([(540, 4054), (702, 4054), (702, top), (540, top)], **stone)
    S.panel([(-1729, 4054), (-1027, 4054), (-1027, top), (-1729, top)], d=6, **stone)
    Wall(k, "-z", 540).panel([(-1729, 4054), (-1513, 4054), (-1513, top), (-1729, top)], **stone)
    poly(k, [(-1729, 4054, 540), (-1243, 4054, 540), (-1243, 4054, 702), (-1729, 4054, 702)], (0, -1, 0), "ashlar", GREY)
    S.slab(-1729, -1020, 4010, 4075, 0, 30, "marble", STONE, 14)
    loophole(S, -540, 3405, 4162, 230)
    # the piers and the wall over the porch
    H = Wall(k, "+x", 918)
    H.panel([(-1189, 2700), (486, 2700), (486, top), (-1189, top)], **white)
    quoins(k, None, 2950, top, (H, -1189, 1), None, 330, 330, 190)
    quoins(k, None, 2950, top, (H, 486, -1), None, 330, 330, 190)
    loophole(H, -351, 3240, 4130, 270)
    P1 = Wall(k, "+x", 1135)
    for a, b in ((-1459, -1189), (486, 702)):
        P1.panel([(a, 2800), (b, 2800), (b, top), (a, top)], **stone)
    Wall(k, "+z", -1189).panel([(918, 2700), (1135, 2700), (1135, top), (918, top)], **stone)
    Wall(k, "-z", 486).panel([(918, 2700), (1135, 2700), (1135, top), (918, top)], **stone)
    # the porch
    wing = [(1135, 0), (2378, 0), (2378, 1900), (2108, 2170), (1135, 2880)]
    N.panel(wing, step=500, **stone); S.panel(wing, step=500, **stone)
    F, D = Wall(k, "+x", 2378), Wall(k, "+x", 2108)
    for a, b in ((-1459, -1189), (486, 702)):
        F.panel([(a, 0), (b, 0), (b, 1900), (a, 1900)], **stone)
        c = (a + b) / 2
        coping(k, [(1120, 2905, c), (2108, 2190, c), (2440, 1890, c)], b - a, 62, 16, tint=STONE, stones=330)
    Wall(k, "-z", 486).panel([(2100, 0), (2378, 0), (2378, 1910), (2100, 2150)], **stone)
    Wall(k, "+z", -1189).panel([(2100, 0), (2378, 0), (2378, 1910), (2100, 2150)], **stone)
    for z, s in ((486, "-z"), (-1189, "+z")):
        Wall(k, s, z).panel([(918, 2700), (2108, 1850), (2108, 2170), (1135, 2900), (918, 2900)], step=2000, **stone)
    door = (-972, 216, 0, 1729)
    D.panel([(-1189, 0), (486, 0), (486, 1960), (-1189, 1960)], "ashlar", ASHLAR, [door])
    carved_door(D, *door)
    boarded(k, [(918, 2905, -1189), (2135, 1915, -1189), (2135, 1915, 486), (918, 2905, 486)], (-1217, 990, 0), 240, 40, tint=WOOD, over=40)
    D.slab(-1185, 482, 1735, 1850, 0, 30, "planks", DARK)
    # the terrace's floor and the ledge of the corner
    poly(k, [(-1600, top, -1330), (-216, top, -1330), (-216, top, 560), (-1600, top, 560)], Y, "slab", WHITE)
    poly(k, [(-216, top, -60), (1000, top, -60), (1000, top, 560), (-216, top, 560)], Y, "slab", WHITE)
    poly(k, [(-216, top, -1459), (1135, top, -1459), (1135, top, -54), (-216, top, -54)], Y, "ashlar", GREY)

    k = House("tower_room", "a1956a877d9e", "bd72cb56bf22"); out.append(k)
    W, N, E, S = Wall(k, "-x", -216), Wall(k, "-z", -1459), Wall(k, "+x", 918), Wall(k, "+z", -54)
    door, win = (-1243, -270, top, 6054), (-756, -80, 4864, 5837)
    W.panel([(-1459, top), (-54, top), (-54, 6324), (-1459, 6324)], "ashlar", ASHLAR, [door])
    carved_door(W, *door)
    W.slab(-1300, -210, 6058, 6180, 0, 30, "marble", STONE, 18)
    N.panel([(-216, top), (648, top), (648, 6324), (-216, 6324)], **white)
    C = Wall(k, (918, -1243), (648, -1459))
    C.panel([(0, top), (346, top), (346, 6324), (0, 6324)], **white)
    E.panel([(-1243, top), (-54, top), (-54, 6324), (-1243, 6324)], "plaster", white["tint"], [win])
    window(E, *win, nx=2, ny=2)
    S.panel([(-216, top), (1135, top), (1135, 6324), (-216, 6324)], **stone)
    quoins(k, None, top, 6300, (N, -216, 1), None, 320, 340, 200)
    quoins(k, None, 6054, 6320, (E, -1243, 1), None, 270, 420, 420)
    band(k, [(918, -54), (918, -1243), (648, -1459), (-216, -1459)], 6120, 6324, 28)
    k.box((900, top, -756), (1135, 4850, -54), "ashlar", ASHLAR, 10, 1, scale=1.5)
    k.box((900, 4790, -790), (1160, 4866, -54), "marble", STONE, 18, 1)

    k = House("tower_lantern", "54991e02fbc3", "09ced023dbb9"); out.append(k)
    lantern(k)

    wall = lambda k, a, b, c, d, y1, **kw: k.box((a, top - 10, c), (b, y1, d), "ashlar", ASHLAR, 6, 1, scale=1.5)
    k = House("tower_parapet_north", "648408c2a1b2"); out.append(k)
    wall(k, -1729, -216, -1459, -1297, 4850)
    coping(k, [(-1745, 4850, -1378), (-216, 4850, -1378)], 162)
    k = House("tower_parapet_west", "1fc18658fefc"); out.append(k)
    parapet(k, Wall(k, "-x", -1729), Wall(k, "+x", -1567), [(-1297, top), (540, top), (540, 5010), (-270, 4850), (-1297, 4850)])
    coping(k, [(-1648, 4850, -1310), (-1648, 4850, -270), (-1648, 5010, 548)], 162)
    k = House("tower_parapet_south", "7ff3827452b8"); out.append(k)
    parapet(k, Wall(k, "+z", 702), Wall(k, "-z", 540), [(-1729, top), (1135, top), (1135, 5550), (-1729, 5010)])
    for side, x, y in (("-x", -1729, 5010), ("+x", 1135, 5550)):
        Wall(k, side, x).panel([(540, top), (702, top), (702, y), (540, y)], **stone)
    coping(k, [(-1745, 5007, 621), (1155, 5554, 621)], 162)
    S = Wall(k, "+z", 702)
    S.slab(-1729, 1135, top - 40, top + 45, 0, 30, "marble", STONE, 14)
    k = House("tower_parapet_east", "0849d31f5d0c"); out.append(k)
    k.box((960, top - 10, 200), (1135, 5550, 541), "ashlar", ASHLAR, 6, 1, scale=1.5)
    k.box((918, top - 10, -54), (1135, 6324, 216), "ashlar", ASHLAR, 6, 1, scale=1.5)
    coping(k, [(1048, 5550, 216), (1048, 5550, 560)], 170)
    E = Wall(k, "+x", 1135)
    E.slab(-54, 216, 6120, 6320, 0, 28, "marble", STONE, 16)
    return out


def parapet(k, outer, inner, outline):
    outer.panel(outline, "ashlar", ASHLAR)
    inner.panel(outline, "ashlar", ASHLAR)


def lantern(k):
    """The gallery and the lamp room, with its bell of slates."""
    edge = [(-1243, -1729), (-1243, 216), (1135, 216), (1135, -1459), (918, -1729)]
    sweep(k, [(x, 6324, z) for x, z in edge], Y, [(-250, 0), (-60, 0), (0, 70), (0, 90), (0, 380), (30, 400), (30, 470), (14, 486), (-190, 486)], "ashlar", ASHLAR, closed=True, open=True, scale=1.5)
    poly(k, [(x, 6480, z) for x, z in edge], Y, "slab", WHITE)
    poly(k, [(x, 6330, z) for x, z in edge], -Y, "ashlar", GREY)
    for i in range(6):                                                       # corbels
        x = -1100 + i * 420
        for z, s in ((216, "+z"), (-1729, "-z")):
            Wall(k, s, z).slab(x - 60, x + 60, 6250, 6345, -160, 18, "marble", STONE, 18)
    # the rail
    x0, x1, z0, z1 = -1081, 972, -1567, 54
    corners = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
    for y, r in ((7027, 24), (6900, 13)):
        sweep(k, [(x, y, z) for x, z in corners], Y, rect(-r, r, -r, r), "iron", closed=True)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for i in range(5):
            p = np.array(a) + (np.array(b) - a) * i / 5
            big = i == 0
            sweep(k, [(p[0], 6800, p[1]), (p[0], 7075 if big else 7010, p[1])], (1, 0, 0), rect(*(-30, 30, -30, 30) if big else (-13, 13, -13, 13)), "iron", step=0)
            if big:
                k.lathe((p[0], 7070, p[1]), [(14, 0), (44, 38), (30, 78), (4, 92)], "plain", GOLD, 8)
    # the lamp room, eight sides
    cx, cz = -108, -756
    P = [(cx + 648 * math.cos(a), cz + 648 * math.sin(a)) for a in np.arange(8) * math.pi / 4]
    for p, q in zip(P, P[1:] + P[:1]):
        w = Wall(k, q, p)
        L = float(np.hypot(p[0] - q[0], p[1] - q[1]))
        w.slab(0, L, 6800, 6900, -20, 14, "planks", OAK, 10)
        for y0, y1 in ((6900, 7300), (7340, 7740)):
            for i in range(2):
                a, b = 30 + (L - 60) * i / 2, 30 + (L - 60) * (i + 1) / 2
                poly(k, w.pts([(a, y0), (b, y0), (b, y1), (a, y1)], -8), w.N, "plain", [(255, 244, 200), (255, 244, 200), (255, 220, 146), (255, 220, 146)], flags=GLOW)
            moulding(w, 30, L - 30, y0, y1, 20, -10, 12)
            w.run([(L / 2, y0), (L / 2, y1)], [(-9, -8), (-9, 6), (9, 6), (9, -8)], "plain", GOLD, open=True, caps=False, step=0)
        w.slab(0, L, 7298, 7342, -10, 12, "planks", OAK, 8)
        k.tube([(p[0], 6800, p[1]), (p[0], 7790, p[1])], [34, 34], "iron", n=6)
    # the bell
    bell = along([(985, 7860), (800, 8105), (500, 8432), (60, 8690)], .3)
    S = lambda u, t: np.array([cx + bell(t)[0] * math.cos(-u * 2 * math.pi), bell(t)[1], cz + bell(t)[0] * math.sin(-u * 2 * math.pi)])
    courses(k, S, "slates", 20, 1.25, 34, tint=SLATE)
    a = np.linspace(0, 2 * np.pi, 21)
    for i in range(20):
        c = [np.array([math.cos(t), 0, math.sin(t)]) for t in (a[i], a[i + 1])]
        o = np.array([cx, 0, cz])
        poly(k, [o + c[0] * 1000 + Y * 7862, o + c[1] * 1000 + Y * 7862, o + c[1] * 560 + Y * 7775, o + c[0] * 560 + Y * 7775], (0, -1, 0), "planks", DARK)
    k.lathe((cx, 8660, cz), [(90, 0), (70, 40), (26, 60), (30, 90), (66, 130), (66, 160), (24, 205), (8, 330)], "plain", GOLD, 10)


def tavern():
    """The inn: a terraced ashlar building with boarded decks, a slate porch and a balcony. Seven bodies."""
    out = []
    lean = 200 / 2000

    def deck(k, x0, x1, z0, z1, nx, nz, odd=0):
        for i in range(nx):
            for j in range(nz):
                a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                boarded(k, [(a, 2120, c), (b, 2120, c), (b, 2120, d), (a, 2120, d)], (1, 0, 0) if (i + j + odd) % 2 else (0, 0, 1), 215, 30)

    edge = lambda k, path: band(k, path, 2000, 2168, 30)
    k = House("tavern_west", "c05bd9f7953d"); out.append(k)
    S, W, N = Wall(k, "+z", 2000, lean), Wall(k, "-x", -5750), Wall(k, "-z", -1300)
    S.panel([(-5750, 0), (-2500, 0), (-2500, 2000), (-5750, 2000)], "ashlar", ASHLAR, step=900)
    W.panel([(-1300, 0), (2000, 0), (1800, 2000), (-1300, 2000)], "ashlar", ASHLAR, step=900)
    N.panel([(-5750, 0), (-2750, 0), (-2750, 2150), (-5750, 2150)], "ashlar", GREY, step=900)
    edge(k, [(-5750, -1300), (-5750, 1800), (-2500, 1800)])
    deck(k, -5750, -2500, -1300, 1800, 2, 2)
    k = House("tavern_door", "0fe1663bf099"); out.append(k)
    S, N, E = Wall(k, "+z", 2000, lean), Wall(k, "-z", -3350), Wall(k, "+x", 400)
    N.panel([(-2500, 0), (400, 0), (400, 2000), (-2500, 2000)], "ashlar", ASHLAR, [shop_door(N, -1750, -250, 0, 1985, outfitter)])
    E.panel([(-3350, 0), (-1300, 0), (-1300, 2000), (-3350, 2000)], "ashlar", ASHLAR)
    S.panel([(-2500, 0), (400, 0), (400, 2000), (-2500, 2000)], "ashlar", ASHLAR, step=900)
    edge(k, [(-2500, 1800), (400, 1800)])
    edge(k, [(400, -1300), (400, -3350), (-2500, -3350)])
    deck(k, -2500, 400, -3350, 1800, 2, 3, 1)
    k = House("tavern_east", "c8f3744d23a6", "f7853df7e09d"); out.append(k)
    S, N, E = Wall(k, "+z", 2000, lean), Wall(k, "-z", -1300), Wall(k, "+x", 2000)
    S.panel([(400, 0), (2000, 0), (2000, 2000), (400, 2000)], "ashlar", ASHLAR)
    N.panel([(400, 0), (2000, 0), (2000, 2000), (400, 2000)], "ashlar", ASHLAR)
    E.panel([(-1300, 0), (2000, 0), (1800, 2000), (-1300, 2000)], "ashlar", ASHLAR)
    edge(k, [(400, 1800), (2000, 1800)])
    edge(k, [(2000, 250), (2000, -1300), (400, -1300)])
    deck(k, 400, 2000, -1300, 1800, 1, 2, 1)
    trellis(N, 900, 1750, 30, 1950, 300)
    ivy(N, 960, 1690, 1300, 640, 3, 60)
    bloom(N, 1380, 620, 120, 90)
    bloom(N, 1240, 960, 85, 90, (250, 178, 80))
    parchment(E, -960, -40, 1030, 1470)
    k = House("tavern_balcony", "746b22dc1eeb"); out.append(k)
    deck(k, 2000, 5000, 250, 1800, 2, 1, 1)
    sweep(k, [(x, 2000, z) for x, z in ((2000, 1800), (5000, 1800), (5000, 250), (2000, 250))], Y, [(-60, 0), (0, 14), (0, 80), (26, 96), (26, 154), (12, 168), (-30, 168)], "marble", STONE, open=True)
    poly(k, [(2000, 2010, 250), (4980, 2010, 250), (4980, 2010, 1780), (2000, 2010, 1780)], -Y, "planks", DARK)
    k = House("tavern_porch", "a762bfb61854"); out.append(k)
    a, b, c, d = (-5790, 2145, -1300), (-2460, 2145, -1300), (-2460, 2145, -4440), (-5790, 2145, -4440)
    p, q = (-4500, 3250, -3000), (-4000, 3250, -3000)
    for f in (ruled(a, b, q, p), ruled(b, c, q, q), ruled(c, d, p, q), ruled(d, a, p, p)):
        courses(k, f, "slates", 3, 1.5, 28, tint=SLATE)
    hipcap = [(-60, -10), (-50, 40), (0, 58), (50, 40), (60, -10)]
    for u, v in ((a, p), (b, q), (c, q), (d, p)):
        sweep(k, [u, v], Y, hipcap, "marble", (150, 150, 176), open=True, step=0)
    sweep(k, [p, q], Y, hipcap, "marble", (150, 150, 176), open=True, step=0)
    band(k, [(-5750, -4400), (-5750, -1300), (-2500, -1300), (-2500, -4400)], 2000, 2150, 24, closed=True)
    poly(k, [(-5750, 2010, -4400), (-2500, 2010, -4400), (-2500, 2010, -1300), (-5750, 2010, -1300)], -Y, "planks", DARK)
    k = House("tavern_side", "2b01007fc792", "f45f06edaa73"); out.append(k)
    E, W, N = Wall(k, "+x", -2500), Wall(k, "-x", -2750), Wall(k, "-z", -4350)
    E.panel([(-4350, 0), (-3350, 0), (-3350, 2000), (-4350, 2000)], "ashlar", ASHLAR)
    W.panel([(-4350, 0), (-1300, 0), (-1300, 2000), (-4350, 2000)], "ashlar", GREY)
    N.panel([(-2750, 0), (-2500, 0), (-2500, 2000), (-2750, 2000)], "ashlar", ASHLAR)
    trellis(E, -4250, -3500, 30, 1960, 300)
    ivy(E, -4180, -3560, 1500, 640, 3, 60)
    bloom(E, -4050, 700, 110, 90)
    bloom(E, -3780, 1430, 95, 90, (250, 178, 80))
    k = House("tavern_rail", "ea9fa9ba2cc4"); out.append(k)
    blue = (58, 168, 178)
    F = Wall(k, "+z", 1725)
    for x in (2075, 3500, 4925):
        sweep(k, [(x, 2150, 1725), (x, 2790, 1725)], (0, 0, 1), rect(-70, 70, -70, 70, 14), "planks", (110, 255, 255), step=0)
        k.box((x - 75, 2150, 1650), (x + 75, 2800, 1800), "plain", blue, 16, 1)
    k.box((2000, 2760, 1645), (5000, 2850, 1805), "plain", blue, 24, 1)
    k.box((2100, 2185, 1690), (4900, 2245, 1760), "plain", blue, 12, 1)
    for a, b in ((2150, 3425), (3575, 4850)):
        trellis(F, a, b, 2245, 2760, 215, 30, (238, 242, 240), "plain", -16, False)
    return out


def shop():
    """Luc's shop, and its awnings as a body of their own."""
    k = House("shop_luc", "8997300ee96b", "17313e9bfd58")
    W, E, N, S = box_walls(k, -3000, 3000, -1500, 2500)
    side = [(-1500, 0), (2500, 0), (2500, 2500), (500, 3000), (-1500, 3000)]
    sign = (-1990, -510, 1010, 1990)
    S.panel([(-3000, 0), (3000, 0), (3000, 2500), (-3000, 2500)], "ashlar", ASHLAR, [shop_door(S, 500, 2000, 0, 2000, cocktail), sign])
    N.panel([(-3000, 0), (3000, 0), (3000, 3000), (-3000, 3000)], "ashlar", ASHLAR,
            [arched_window(N, -2000, -1000, 1750, 2750), arched_window(N, 1000, 2000, 1750, 2750)], step=900)
    W.panel(side, "ashlar", ASHLAR, [arched_window(W, 1000, 2000, 1000, 2000)])
    E.panel(side, "ashlar", ASHLAR)
    S.quad(*sign, -30, "plain", (40, 66, 78))
    S.run(S.loop(*sign), [(-75, -36), (-75, 10), (-50, 26), (-18, 26), (0, 12), (0, -36)], "planks", OAK, closed=True, open=True)
    moulding(S, sign[0] + 75, sign[1] - 75, sign[2] + 75, sign[3] - 75, 20, -30, -12)
    lettering(S, "Chez Luc", sign[0] + 150, sign[1] - 150, sign[2] + 150, sign[3] - 170, -30, 22)
    trellis(S, -2950, -2050, 30, 2440, 300)
    ivy(S, -2880, -2120, 1450, 700, 3, 60)
    bloom(S, -2600, 700, 120, 90)
    bloom(S, -2300, 1050, 90, 90, (250, 178, 80))
    for x, f, s in ((3000, E, 1), (-3000, W, -1)):
        beam(f, [(-1500, 2925), (510, 2925), (2500, 2420)], 110, 26)
    roof = lambda P, al: boarded(k, P, al, 250, 40, tint=WOOD, over=30)
    roof([(-3070, 2985, 500), (3070, 2985, 500), (3070, 2463, 2590), (-3070, 2463, 2590)], (0, 522, -2090))
    roof([(-3070, 2985, -1570), (3070, 2985, -1570), (3070, 2985, 500), (-3070, 2985, 500)], (0, 0, 1))
    sweep(k, [(-3080, 3015, 500), (3080, 3015, 500)], Y, [(-90, 0), (-80, 26), (80, 26), (90, 0)], "planks", DARK, open=True)
    quoins(k, None, 0, 2400, (S, 3000, -1), (E, 2500, -1), 330, 340, 210)
    quoins(k, None, 0, 2880, (N, 3000, -1), (E, -1500, 1), 330, 340, 210)
    quoins(k, None, 0, 2880, (N, -3000, 1), (W, -1500, 1), 330, 340, 210)

    a = House("shop_awning", "5caaf593dea4")
    line = np.array([(2500, 2500), (2700, 2450), (2800, 2300), (2850, 2110)], float)          # z, y
    f = along(line, .3)
    pink, pale = (246, 158, 150), (250, 246, 248)
    T = np.linspace(0, 1, 7)
    for x0 in (-2000, 500):
        n = 8
        for i in range(n):
            u, v, t = x0 + 1500 * i / n, x0 + 1500 * (i + 1) / n, pink if i % 2 == 0 else pale
            for p, q in zip(T, T[1:]):
                (z0, y0), (z1, y1) = f(p), f(q)
                e = f(min(q + .02, 1)) - f(max(q - .02, 0)); g = f(min(p + .02, 1)) - f(max(p - .02, 0))
                n0, n1 = unit((0, g[0], -g[1])), unit((0, e[0], -e[1]))
                poly(a, [(u, y0, z0), (v, y0, z0), (v, y1, z1), (u, y1, z1)], [n0, n0, n1, n1], "plaster", t)
                poly(a, [(u, y0 - 12, z0 - 8), (v, y0 - 12, z0 - 8), (v, y1 - 12, z1 - 8), (u, y1 - 12, z1 - 8)], -(n0 + n1) / 2, "plaster", np.array(t) * .7)
            z, y, w = 2850, 2112, v - u
            hang = [(u, y)] + [(u + w * (.5 - .5 * math.cos(b)), y - 30 - 62 * math.sin(b)) for b in np.linspace(0, math.pi, 6)] + [(v, y)]
            for zz, nn in ((z, 1), (z - 8, -1)):
                poly(a, [(x, h, zz) for x, h in hang], (0, 0, nn), "plaster", t)
        for x, s in ((x0, -1), (x0 + 1500, 1)):
            pts = [(x, 2060, 2500)] + [(x, f(t)[1], f(t)[0]) for t in T]
            poly(a, pts, (s, 0, 0), "plaster", pale)
        a.tube([(x0 - 10, 2116, 2846), (x0 + 1510, 2116, 2846)], [16, 16], "plain", OAK, n=6)
    return [k, a]


def flat_roof(k, P, y, tint=(240, 248, 255)):
    """The floor of a flat roof, in pieces."""
    P = np.array(P, float)
    x, z = P.T
    for i in range(3):
        for j in range(3):
            a, b = x.min() + np.ptp(x) * i / 3, x.min() + np.ptp(x) * (i + 1) / 3
            c, d = z.min() + np.ptp(z) * j / 3, z.min() + np.ptp(z) * (j + 1) / 3
            poly(k, [(a, y, c), (b, y, c), (b, y, d), (a, y, d)], Y, "slab", tint)


def town():
    """The street against the rock: flat roofs with pale blue cornices. Two bodies that meet and two houses."""
    out = []
    k = House("town_grocer", "b5e99f1c29f9"); out.append(k)
    W, S = Wall(k, "-x", -2200), Wall(k, "+z", 1650)
    W.panel([(-2500, 0), (1650, 0), (1650, 2000), (-2500, 2000)], "ashlar", ASHLAR, step=900)
    S.panel([(-2200, 0), (900, 0), (900, 2000), (-2200, 2000)], "ashlar", ASHLAR, [shop_door(S, -750, 450, 0, 1985, flasks)])
    quoins(k, None, 0, 1990, (S, -2200, 1), (W, 1650, -1), 330, 340, 210)
    cornice(k, [(900, -2500), (-2200, -2500), (-2200, 1650), (900, 1650)], 2000, 2250)
    flat_roof(k, [(-1950, -2250), (905, 1400)], 2212)
    k = House("town_store", "f30af3d60961"); out.append(k)
    W, S, E = Wall(k, "-x", 900), Wall(k, "+z", 2650), Wall(k, "+x", 5000)
    W.panel([(1650, 0), (2650, 0), (2650, 2000), (1650, 2000)], "ashlar", ASHLAR)
    S.panel([(900, 0), (5000, 0), (5000, 2000), (900, 2000)], "ashlar", ASHLAR, [shop_door(S, 2000, 3200, 0, 1985, crate)], step=900)
    E.panel([(-2500, 0), (2650, 0), (2650, 2000), (-2500, 2000)], "ashlar", ASHLAR, step=900)
    quoins(k, None, 0, 1990, (S, 900, 1), (W, 2650, -1), 330, 340, 210)
    quoins(k, None, 0, 1990, (S, 5000, -1), (E, 2650, -1), 330, 340, 210)
    cornice(k, [(900, 1650), (900, 2650), (5000, 2650), (5000, -2500), (900, -2500)], 2000, 2250)
    flat_roof(k, [(895, -2250), (4750, 2400)], 2212)
    k.box((900, 2100, 1350), (1200, 2249.5, 1660), "plaster", TEAL, 0)
    k = House("town_small", "3b48472423d6"); out.append(k)
    S, door = Wall(k, "+z", 1815), (-342, 689, 0, 2130)
    S.panel([(-1315, 0), (1315, 0), (1815, 2263), (-1815, 2263)], "rubble", RUBBLE, [door])
    carved_door(S, *door)
    S.slab(-420, 767, 2136, 2255, 0, 30, "marble", STONE, 18)
    for a, b, c, d in ((-1815, -1052, -1315, 1815), (1052, 1815, -1315, 1815), (-1052, 1052, 1313, 1815), (-1052, 1052, -1315, -921)):
        poly(k, [(a, 2366, c), (b, 2366, c), (b, 2366, d), (a, 2366, d)], Y, "plaster", TEAL)
    cornice(k, [(-1815, -1315), (-1815, 1815), (1815, 1815), (1815, -1315)], 2263, 2368, 200, 40, closed=True)
    cornice(k, [(-1052, -921), (1052, -921), (1052, 1313), (-1052, 1313)], 2300, 2368, 60, 20, closed=True)
    k = House("town_pyramid", "18623f35f27c", "9bf104f35119"); out.append(k)
    S, E = Wall(k, "+z", 1904), Wall(k, "+x", 2857)
    door, w1, w2 = (476, 1619, 0, 1980), (-285, 380, 714, 1666), (-1190, -523, 714, 1666)
    S.panel([(-1904, 0), (2857, 0), (2857, 2095), (-2380, 2095)], "rubble", RUBBLE, [door, w1, w2])
    E.panel([(-952, 0), (1904, 0), (1904, 2095), (-952, 2095)], "rubble", RUBBLE)
    carved_door(S, *door)
    S.slab(400, 1695, 1986, 2090, 0, 30, "marble", STONE, 18)
    for w in (w1, w2):
        window(S, *w)
        S.slab(w[0] - 60, w[1] + 60, 620, 714, 0, 30, "marble", STONE, 18)
    quoins(k, None, 0, 2080, (S, 2857, -1), (E, 1904, -1), 330, 340, 210, 18, FIELD)
    cornice(k, [(-2380, -952), (-2380, 1904), (2857, 1904), (2857, -952)], 2095, 2619, 476, 60)
    top = (238, 3571, -1428)
    boarded(k, [(-1960, 2590, 1484), (2436, 2590, 1484), top], (0, 980, -2900), 230, 36)
    boarded(k, [(-1960, 2590, -952), (-1960, 2590, 1484), top], (2142, 950, 0), 230, 36)
    boarded(k, [(2436, 2590, 1484), (2436, 2590, -952), top], (-2142, 950, 0), 230, 36)
    for x in (-1960, 2436):
        sweep(k, [(x, 2600, 1484), top], Y, [(-60, 0), (-50, 60), (50, 60), (60, 0)], "planks", DARK, open=True, step=0)
    return out


HOUSES = dict(twinsen=twinsen, neighbour=neighbour, harbour_rubble=harbour_rubble, harbour_long=harbour_long, tower=tower, tavern=tavern, shop=shop, town=town)

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    clear()
    for name in args or HOUSES:
        for k in HOUSES[name]():
            k.save()
