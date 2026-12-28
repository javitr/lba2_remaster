"""What the house's rooms share: walls and their moulding, floors, furniture, the bake.

Built on house_kit.py, in the same grid: x and z in bricks, y in layers of half a
brick. Each room's script lays these out and models what only it has.
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import game_camera as gc
from house_kit import P, add, box, cushion, frame, lathe, rgb, rod, scene, sheet, smooth_profile, solid

tau = math.tau


def options(room_paths=False):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--crop", type=int, nargs=4)
    ap.add_argument("--save")
    ap.add_argument("--sprite", type=int, help="a sprite actor of the room alone, in the room's light")
    ap.add_argument("--grm", type=int, help="the room after the game puts in this piece of grid (SET_GRM)")
    ap.add_argument("--light", action="store_true", help="only what lights the characters, beside a finished bake")
    ap.add_argument("--probes", action="store_true", help="with --light: not the picture without the key again")
    if room_paths:
        ap.add_argument("--paths", action="store_true", help="only the hidden paths")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if room_paths and a.paths and (a.sprite is not None or a.grm is not None or a.light or a.probes):
        ap.error("--paths requires a room picture")
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    return a


# ------------------------------------------------------------------- shell
def quarter(start, high, low, run=2, n=24):
    """The curve a wall's top follows from high to low, going up in x or z."""
    return [(start + run * (1 - math.cos(t)), high - (high - low) * math.sin(t)) for t in (i / n * math.pi / 2 for i in range(n + 1))]


def columns(u0, u1, y0, y1, top):
    """The part of a rectangle under a polyline, as runs of (u, height)."""
    if top is None:
        return [[(u0, y1), (u1, y1)]]

    def at(u):
        for (p, q), (r, s) in zip(top, top[1:]):
            if p <= u <= r and r > p:
                return q + (s - q) * (u - p) / (r - p)
        return top[0][1] if u <= top[0][0] else top[-1][1]
    us = sorted({u0, u1, *(p for p, _ in top if u0 < p < u1)})
    runs, run = [], []
    for u in us:
        h = min(y1, at(u))
        if h > y0 + 1e-4:
            run.append((u, h))
        else:
            if run:                                    # down to where the curve leaves the band
                p, q = run[-1]
                h = at(u)
                run.append((p + (u - p) * (at(p) - y0) / max(1e-6, at(p) - h), y0 + 1e-3))
                runs.append(run)
            run = []
    if len(run) > 1:
        runs.append(run)
    return runs


def cut(rect, hole):
    (u0, y0, u1, y1), (a0, b0, a1, b1) = rect, hole
    if a0 >= u1 or a1 <= u0 or b0 >= y1 or b1 <= y0:
        return [rect]
    parts = [(u0, y0, a0, y1), (a1, y0, u1, y1), (max(u0, a0), y0, min(u1, a1), b0), (max(u0, a0), b1, min(u1, a1), y1)]
    return [r for r in parts if r[2] - r[0] > 1e-4 and r[3] - r[1] > 1e-4]


def bands(base):
    """The papered wall from its floor: skirting, dado, rail, paper, frieze."""
    return [(base + p, base + q, mat, proud) for p, q, mat, proud in (
        (0, .45, "trim", .07), (.45, .5, "line", .078), (.5, 2.71, "dado", 0), (2.71, 2.76, "line", .068),
        (2.76, 3.05, "trim", .06), (3.05, 7.03, "upper", 0), (7.03, 7.08, "line", .05), (7.08, 8.02, "trim", .035))]


def wall(side, c, u0, u1, layers, top=None, holes=(), ends=(0, 0)):
    """A wall's face: side "x" looks to +x and stands at x = c, "z" to +z at z = c.
    ends: 1 where the wall stops and what stands proud turns the corner."""
    for y0, y1, mat, proud in layers:
        rects = [(u0 - proud * ends[0], y0, u1 + proud * ends[1], y1)]
        for h in holes:
            rects = [r for q in rects for r in cut(q, h)]
        for u, v, uu, vv in rects:
            at = (lambda s, y, d: P(c + d, y, s)) if side == "x" else (lambda s, y, d: P(s, y, c + d))
            runs = columns(u, uu, v, vv, top)
            if not runs:
                continue
            bm = bmesh.new()
            for run in runs:
                F = [(bm.verts.new(at(s, v, proud)), bm.verts.new(at(s, y, proud))) for s, y in run]
                for p, q in zip(F, F[1:]):
                    bm.faces.new((p[0], q[0], q[1], p[1]))
            if proud:                                  # its edges, back into the wall
                back = {}
                for e in [e for e in bm.edges if e.is_boundary]:
                    for p in e.verts:
                        if p not in back:
                            d = Vector((-.3, 0, 0)) if side == "x" else Vector((0, .3, 0))
                            back[p] = bm.verts.new(p.co + d)
                    bm.faces.new((e.verts[0], e.verts[1], back[e.verts[1]], back[e.verts[0]]))
            uv = bm.loops.layers.uv.verify()
            for f in bm.faces:
                for l in f.loops:
                    p = l.vert.co
                    l[uv].uv = (-p.y if side == "x" else p.x, p.z)
            add(f"wall_{mat}", bm, mat, bevel=.012 if proud and top is None else 0, carve=False)


def dress(mat, y0, y1):
    return [(y0, y1, mat, 0)]


# The moulding every wall ends in: a section across the wall, (across, height), the same on both sides.
half = [(-.5, 0.0), (-.5, .06)]
half += smooth_profile([(-.515, .1), (-.53, .2), (-.49, .33), (-.42, .4)], 5)
half += [(-.405, .35), (-.375, .37)]
half += smooth_profile([(-.365, .47), (-.3, .53), (-.24, .62), (-.2, .76), (-.15, .84)], 6)
half += [(-.13, .79), (-.105, .81)]
half += smooth_profile([(-.095, .92), (-.05, .985), (0, 1.0)], 6)
SECTION = half + [(-s, h) for s, h in reversed(half[:-1])]


def moulding(side, c, path, start=None, end=None):
    """Sweep the section along a wall whose middle is at c. path is (along, y) of its foot.
    An end is None (runs into something), "cap", or +1 / -1 for a mitre."""
    n = len(path)
    rings, foot = [], []
    for i, (u, y) in enumerate(path):
        if start == "cap" and 0 < i < n - 1 and math.hypot(u - path[0][0], (y - path[0][1]) / 2) < .52:
            continue                                   # the cap reaches this far in
        foot.append((u, y))
        p, q = path[max(0, i - 1)], path[min(n - 1, i + 1)]
        t = Vector((q[0] - p[0], (q[1] - p[1]) / 2)).normalized()
        up = Vector((-t.y, t.x))                       # in bricks
        ring = []
        for s, h in SECTION:
            along = 0
            for tag, here, way in ((start, i == 0, -1), (end, i == n - 1, 1)):
                if here and tag == "cap":
                    along = way * (abs(s) - .5)
                elif here and tag:
                    along = tag * s
            ring.append((u + t.x * along + up.x * h / 2, y + (t.y * along + up.y * h / 2) * 2, c + s))
        rings.append(ring)
    path, n = foot, len(foot)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    at = (lambda u, y, s: P(u, y, s)) if side == "z" else (lambda u, y, s: P(s, y, u))
    V = [[bm.verts.new(at(*p)) for p in ring] for ring in rings]
    k, run = random.uniform(0, 40), [0.0]
    for p, q in zip(path, path[1:]):
        run.append(run[-1] + math.hypot(q[0] - p[0], (q[1] - p[1]) / 2))
    arc = [0.0]
    for p, q in zip(SECTION, SECTION[1:]):
        arc.append(arc[-1] + math.hypot(q[0] - p[0], (q[1] - p[1]) / 2))
    for i in range(n - 1):
        for j in range(len(SECTION) - 1):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l, (g, m) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (run[g] + k, arc[m] + k)
    m = len(SECTION)
    for tag, ring in ((start, V[0]), (end, V[-1])):
        if tag == "cap":                               # the section again, across the end
            for j in range(m // 2):
                pts = dict.fromkeys((ring[j], ring[j + 1], ring[m - 2 - j], ring[m - 1 - j]))     # three at the crown
                f = bm.faces.new(list(pts))
                for l in f.loops:
                    j0 = ring.index(l.vert)
                    l[uv].uv = (SECTION[j0][0] + k, arc[min(j0, m - 1 - j0)] + k)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = add("moulding", bm, "moulding", smooth=False)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(38))


def straight(u0, u1, y):
    return [(u0, y), (u1, y)]


def tiles(cells, top, name="floor"):
    """Loose slabs, one a brick."""
    gap, bm = .034, bmesh.new()
    for i, k in cells:
        h = [random.uniform(-.03, .012) for _ in range(4)]
        x, z = i + random.uniform(-.012, .012), k + random.uniform(-.012, .012)
        c = [(x + gap, z + gap), (x + 1 - gap, z + gap), (x + 1 - gap, z + 1 - gap), (x + gap, z + 1 - gap)]
        T, B = [bm.verts.new(P(p, top + e, q)) for (p, q), e in zip(c, h)], [bm.verts.new(P(p, top - .3, q)) for p, q in c]
        bm.faces.new(T)
        for s in range(4):
            bm.faces.new((T[s], B[s], B[(s + 1) % 4], T[(s + 1) % 4]))
    add(name, bm, "floor", bevel=.022, carve=False)


def grid(x0, z0, x1, z1):
    return [(x, z) for x in range(x0, x1) for z in range(z0, z1)]


def off_wall(x, y, d):
    """A point d in front of the back wall that keeps its place in the picture."""
    return x + d, y + 1.6 * d, 1 + d


def ring(name, at, r, thick, mat, turn=(0, 0, 0), sweep=1.0):
    """A torus, or the first part of one."""
    bm = bmesh.new()
    n, m = 40, 10
    rot = Matrix.Rotation(turn[2], 3, "Z") @ Matrix.Rotation(turn[1], 3, "Y") @ Matrix.Rotation(turn[0], 3, "X")
    c = P(*at)
    V = [[bm.verts.new(c + rot @ Vector(((r + thick * math.cos(q)) * math.cos(p), (r + thick * math.cos(q)) * math.sin(p), thick * math.sin(q))))
          for q in (j / m * tau for j in range(m))] for p in (i / n * tau * sweep for i in range(n + 1))]
    for i in range(n):
        for j in range(m):
            bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % m], V[i][(j + 1) % m]))
    add(name, bm, mat, smooth=True)


# --------------------------------------------------------------- furniture
LAMPS = []


def floor_lamp(x, y, z):
    c = (x + .5, z + .48)
    up = lambda pts: [(r, y + h) for r, h in pts]
    lathe("lamp_foot", c, smooth_profile(up([(.40, 0), (.445, .06), (.43, .18), (.33, .42), (.2, .6), (.135, .7), (.165, .78), (.155, .9), (.12, 1.0), (.1, 1.4), (.082, 2.4), (.075, 3.9)]), 6), "brass")
    lathe("lamp_shade", c, up([(.53, 3.8), (.375, 6.0)]), "shade")
    lathe("lamp_rim", c, smooth_profile(up([(.52, 3.76), (.55, 3.8), (.535, 3.88)]), 5), "brass")
    lathe("lamp_rim", c, smooth_profile(up([(.375, 5.94), (.395, 6.0), (.375, 6.05)]), 5), "brass")
    LAMPS.append(((c[0], y + 5.0, c[1]), 1.0, .17))


def candle(x, y, z):
    c = (x + .5, z + .5)
    up = lambda pts: [(r, y + h) for r, h in pts]
    lathe("candlestick", c, smooth_profile(up([(.22, 0), (.24, .08), (.18, .12), (.06, .2), (.05, .35), (.075, .45), (.04, .6), (.075, .85), (.08, .95), (.05, .97)]), 6), "brass")
    lathe("candle", c, up([(.045, .9), (.043, 1.7), (.03, 1.75), (0, 1.74)]), "wax", 24)
    lathe("flame", c, smooth_profile(up([(0, 1.76), (.022, 1.84), (.024, 1.92), (.0, 2.16)]), 6), "flame", 16)
    LAMPS.append(((c[0], y + 2.3, c[1]), .045, .04))


def chair(x, y, z, turn):
    """Seen from its seat it looks to +z before the turn."""
    with frame(x, y, z, turn):
        w0, w1, b, f = .04, .97, .1, .97
        for w in (w0, w1 - .11):
            pr = [(b + .04, 0), (b + .15, 0), (b + .13, 1.5), (b + .05, 4.05), (b - .05, 4.05), (b + .02, 1.5)]
            solid("chair_post", [(w, h, d) for d, h in pr], [(w + .11, h, d) for d, h in pr], "wood", 2, .016)
            box("chair_leg", w, 0, f - .13, w + .11, 1.3, f - .02, "wood", .016)
            box("chair_side", w + .025, .85, b + .1, w + .085, 1.0, f - .08, "wood", .01)
        for h, t in ((1.95, .27), (2.55, .3), (3.15, .3), (3.7, .27)):
            d = b + .085 - (h - 1.5) * .032
            box("chair_slat", w0 + .07, h - t / 2, d - .025, w1 - .07, h + t / 2, d + .03, "wood", .014)
        box("chair_apron", w0 + .01, 1.12, b + .03, w1 - .01, 1.38, f - .02, "wood", .02, 0)
        for t in (1, -.4):
            g = cushion((w0 + w1) / 2, 1.42, b + .46, .95, .88, .2)
            sheet("chair_seat", lambda u, v: g(u, v, t), 30, 30, "teal", 1, 1, 0)


def cabinet(x, y, z, turn, width, h=3.0):
    """Arched doors to +z, one a brick."""
    with frame(x, y, z, turn, width):
        w = width
        box("cab_body", .1, .1, .05, w - .1, h - .25, .8, "wood", .02, 2)
        box("cab_top", .02, h - .26, .02, w - .02, h, .93, "wood", .03)
        box("cab_foot", .06, 0, .03, w - .06, .24, .86, "wood", .02)
        n = max(1, round(width * 1.16)) if width < 4 else round(width)
        room = (w - .28) / n
        for k in range(n):
            q, r = .14 + k * room + room * .07, room * .86
            ar = [(q, .42), (q + r, .42), (q + r, 1.9)] + [(q + r / 2 + r / 2 * math.cos(t), 1.9 + .45 * math.sin(t)) for t in (i / 12 * math.pi for i in range(1, 12))] + [(q, 1.9)]
            solid("cab_door", [(p, s, .79) for p, s in ar], [(p, s, .85) for p, s in ar], "wood", 2, .014, carve=False)
            inn = [(q + r / 2 + (p - q - r / 2) * .74, 1.4 + (s - 1.4) * .78) for p, s in ar]
            solid("cab_panel", [(p, s, .82) for p, s in inn], [(p, s, .872) for p, s in inn], "door", 2, .012, carve=False)
            c = P(q + (r - .05 if k % 2 == 0 else .05), 1.6, .88)
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.032, matrix=Matrix.Translation(c))
            add("cab_knob", bm, "iron", smooth=True)


def armchair(x, y, z, turn):
    """Two bentwood arms and a slatted back: looks to +z before the turn."""
    with frame(x, y, z, turn, 2, 2):
        for w in (.08, 1.68):
            # The arm: a wide strip bent from the back post over the front to the floor.
            mid = smooth_profile([(.35, 1.7), (.62, 2.45), (1.05, 2.72), (1.48, 2.35), (1.74, 1.35), (1.8, .05)], 8)
            ringed = []
            for i, (d, h) in enumerate(mid):
                p, q = mid[max(0, i - 1)], mid[min(len(mid) - 1, i + 1)]
                t = Vector((q[0] - p[0], (q[1] - p[1]) / 2)).normalized()
                ringed.append(((d - t.y * .055, h + t.x * .11), (d + t.y * .055, h - t.x * .11)))
            loop = [r[0] for r in ringed] + [r[1] for r in reversed(ringed)]
            bm = bmesh.new()
            uv = bm.loops.layers.uv.verify()
            V = [[bm.verts.new(P(e, h, d)) for e, (d, h) in ((w, r[0]), (w + .24, r[0]), (w + .24, r[1]), (w, r[1]))] for r in ringed]
            k = random.uniform(0, 30)
            for i in range(len(V) - 1):
                for j in range(4):
                    fc = bm.faces.new((V[i][j], V[i][(j + 1) % 4], V[i + 1][(j + 1) % 4], V[i + 1][j]))
                    for l, (g, m) in zip(fc.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                        l[uv].uv = (g * .06 + k, m * .24)
            for ends in (V[0], V[-1]):
                bm.faces.new(ends)
            add("arm", bm, "arm", bevel=.016, carve=False)
            in0, in1 = w + (.05 if w < 1 else .09), w + (.15 if w < 1 else .19)
            side = [(d, h) for d, h in mid if d < 1.72]
            solid("arm_panel", [(in0, .5, 1.72), (in0, .5, .32)] + [(in0, h - .05, d) for d, h in side],
                  [(in1, .5, 1.72), (in1, .5, .32)] + [(in1, h - .05, d) for d, h in side], "teal", 2, 0)
            pr = [(.42, 0), (.6, 0), (.5, 1.6), (.2, 3.9), (.04, 3.9), (.32, 1.6)]
            solid("back_post", [(w + .02, h, d) for d, h in pr], [(w + .2, h, d) for d, h in pr], "arm", 2, .02)
        for h, t in ((3.55, .34), (2.85, .22), (2.2, .22), (1.55, .22)):
            d = .4 - (h - 1.6) * .117
            solid("back_slat", [(.25, h - t / 2, d - .05), (.25, h - t / 2, d + .04), (.25, h + t / 2, d + .01), (.25, h + t / 2, d - .08)],
                  [(1.75, h - t / 2, d - .05), (1.75, h - t / 2, d + .04), (1.75, h + t / 2, d + .01), (1.75, h + t / 2, d - .08)], "arm", 0, .014)
        box("seat_rail", .2, .35, 1.5, 1.8, 1.0, 1.66, "arm", .02, 0)
        box("seat_box", .3, .5, .5, 1.7, 1.2, 1.55, "teal", .03)

        def pad(u, v, top):
            p, q = u * 2 - 1, v * 2 - 1
            e = (max(0, 1 - abs(p) ** 6) * max(0, 1 - abs(q) ** 6)) ** .5
            return 1 + p * .66, 1.35 + top * .34 * e - .04 * top * math.cos(p * 2) * math.cos(q * 2), 1.1 + q * .62

        def back(u, v, top):
            p, q = u * 2 - 1, v * 2 - 1
            e = (max(0, 1 - abs(p) ** 6) * max(0, 1 - abs(q) ** 6)) ** .5
            h = 2.62 + q * 1.12
            tuft = .02 * math.sin(p * 9) * e
            return 1 + p * .68, h, .62 - (h - 1.6) * .117 + top * (.12 * e + tuft)
        for t in (1, -.6):
            sheet("seat_pad", lambda u, v: pad(u, v, t), 36, 36, "teal", 1, 1, 0)
            sheet("back_pad", lambda u, v: back(u, v, t), 36, 36, "teal", 1, 1, 0)


def bowl(x, y, z, r, h):
    lathe("bowl", (x, z), smooth_profile([(r * .4, y), (r * .45, y + h * .15), (r * .8, y + h * .5), (r, y + h), (r * .94, y + h), (r * .7, y + h * .5), (r * .3, y + h * .3), (0, y + h * .28)], 6), "glaze")


LEATHER = ("leather_red", "leather_black", "leather_tan", "leather_red", "leather_black", "leather_tan", "leather_red", "leather_blue")


def book(x, y, w, h, d, mat, lean=0.0):
    """Spine to +z; lean turns it in the shelf's plane, foot kept on the board."""
    def at(p, q, r):
        s, t = math.sin(lean), math.cos(lean)
        return x + p * t + q / 2 * s, y + (q / 2 * t - p * s) * 2 + (w * s * 2 if lean > 0 else 0), 13.08 + r

    def block(p0, q0, r0, p1, q1, r1, m, bevel):
        solid("book", [at(p0, q0, r0), at(p1, q0, r0), at(p1, q0, r1), at(p0, q0, r1)], [at(p0, q1, r0), at(p1, q1, r0), at(p1, q1, r1), at(p0, q1, r1)], m, 2, bevel, carve=False)
    block(0, 0, 0, w, h, d, mat, .012)
    block(w * .12, h - .03, .02, w * .88, h + .012, d - .05, "cream", 0)
    for k in (.16, .3, .72, .86):
        block(-.004, h * k - .025, .1, w + .004, h * k + .025, d + .016, "gold" if k in (.3, .72) else mat, .006)
    if w > .17:
        block(w * .12, h * .44, .1, w * .88, h * .6, d + .01, "cream", .004)


# ------------------------------------------------------------------- light
def light(kind, name, at, colour, power, **kw):
    l = bpy.data.lights.new(name, kind)
    l.color, l.energy = rgb(colour)[:3], power
    for k, v in kw.items():
        setattr(l, k, v)
    x = bpy.data.objects.new(name, l)
    scene.collection.objects.link(x)
    p = P(*at)
    x.location = (p.x, p.y, p.z * gc.HEIGHT_STRETCH)
    return x


def aim(x, at):
    x.rotation_euler = (P(*at) - x.location).to_track_quat("-Z", "Y").to_euler()


def fill(colour, strength):
    """The soft light that comes from everywhere."""
    scene.world = bpy.data.worlds.new("fill")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = rgb(colour), strength


# -------------------------------------------------------------------- bake
CELLS = (64, 25, 64)                    # of the game's grid: 1 m wide, half a metre high
FACES = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0))       # the game's +x -x +y -y +z -z


def everything():
    """All the room's surfaces in one search tree. scene.ray_cast asks every object in turn, hours in a room of thousands."""
    deps, bm = bpy.context.evaluated_depsgraph_get(), bmesh.new()
    for o in scene.objects:
        if o.type not in ("MESH", "CURVE") or not o.visible_get():
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def inside(centres):
    """Which points are within something solid: most ways out of them meet a surface from behind."""
    tree, out = everything(), np.zeros(len(centres), bool)
    ways = [Vector(f) for f in FACES]
    for i, c in enumerate(centres):
        behind = 0
        for d in ways:
            _, normal, *_ = tree.ray_cast(c, d)
            behind += normal is not None and normal.dot(d) > 0
        out[i] = behind > 3
    return out


def probes(a, key):
    """What reaches a small white tile in each cell facing each way without the key, and the key's part there."""
    nx, ny, nz = CELLS
    towards = key.rotation_euler.to_matrix() @ Vector((0, 0, 1))
    k, j, i = np.meshgrid(range(nz), range(ny), range(nx), indexing="ij")
    centres = np.stack([i + .5, -(k + .5), (j + .5) / 2 * gc.HEIGHT_STRETCH], -1).reshape(-1, 3)
    solid = inside([Vector(c) for c in centres])
    n, ways = len(centres), [Vector(f) for f in FACES] + [towards]
    W, H = nx * ny, nz * len(ways)
    corners, uv = np.empty((len(ways), n, 4, 3)), np.empty((len(ways), n, 4, 2))
    for w, d in enumerate(ways):
        u = d.orthogonal().normalized()
        v = d.cross(u)
        for c, (p, q) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            corners[w, :, c] = centres + np.array((u * p + v * q) * .02)
            uv[w, :, c, 0] = (np.arange(n) % W + .5 + p * .5) / W
            uv[w, :, c, 1] = (np.arange(n) // W + w * nz + .5 + q * .5) / H
    me = bpy.data.meshes.new("probes")
    count = n * len(ways)
    me.from_pydata(corners.reshape(-1, 3), [], np.arange(count * 4).reshape(-1, 4).tolist())
    me.uv_layers.new().data.foreach_set("uv", uv.reshape(-1).astype(np.float32))
    o = bpy.data.objects.new("probes", me)
    scene.collection.objects.link(o)
    for ray in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + ray, False)
    m = bpy.data.materials.new("probe")
    m.use_nodes = True
    im = bpy.data.images.new("probes", W, H, float_buffer=True, is_data=True)
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image, m.node_tree.nodes.active = im, t
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
    me.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    c, b = scene.cycles, scene.render.bake
    c.use_denoising, b.margin, b.use_pass_color = False, 0, False

    def run(samples, indirect):
        c.samples, b.use_pass_direct, b.use_pass_indirect = samples, True, indirect
        bpy.ops.object.bake(type="DIFFUSE")
        px = np.empty(W * H * 4, np.float32)
        im.pixels.foreach_get(px)
        return px.reshape(len(ways), n, 4)[..., :3].copy()
    others = [x for x in scene.objects if x.type == "LIGHT" and x != key]
    key.hide_render = True
    rest = run(256, True)[:6]
    key.hide_render = False
    for x in others:
        x.hide_render = True
    background = scene.world.node_tree.nodes["Background"].inputs[1]
    background.default_value = 0
    sun = run(64, False)[6]
    d = np.array(towards) * 512
    np.savez_compressed(a.out / "light.npz", rest=rest.reshape(6, nz, ny, nx, 3), sun=sun.reshape(nz, ny, nx, 3),
                        inside=solid.reshape(nz, ny, nx), towards=np.array((d[0], d[2] / gc.HEIGHT_STRETCH, -d[1])))
    print("BAKED light, inside", solid.mean(), "rest", np.percentile(rest, (50, 99, 100)), "sun", np.percentile(sun, (50, 99, 100)))


def bake(a, window, steps=(), proxy=(), at=(0, 0, 0)):
    """The lit picture, then the x + z of every pixel. steps stand only in the first, proxy only in the second.
    at: where a sprite's actor stands, in world units."""
    x0, y0, x1, y1 = a.crop or window
    W, H = x1 - x0, y1 - y0
    cam = gc.make_camera((0, 0, 0), W, H)
    # The grid's corner lands on (-x0, -y0) of the picture.
    cam.data.ortho_scale = max(W, H) / gc.PIXELS_PER_BRICK
    cam.data.sensor_fit = "AUTO"
    cam.data.shift_x, cam.data.shift_y = (W / 2 + x0) / max(W, H), (-y0 - H / 2) / max(W, H)
    r = scene.render
    r.engine, r.film_transparent = "CYCLES", True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.denoiser = "GPU", a.samples, True, "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True                             # minutes a room on the processor, same picture
    c.max_bounces, c.sample_clamp_indirect = 8, 4
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.view_settings.exposure = .85
    r.resolution_percentage = 100 * a.scale
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    for o in proxy:
        o.hide_render = True
    if a.light:
        key = scene.objects["key"]
        key.hide_render = True
        r.filepath = str(a.out / "nokey.png")
        if not a.probes:                                   # only its shadows count, blurred: half the size, few samples
            r.resolution_percentage, c.samples = 50 * a.scale, min(a.samples, 96)
            bpy.ops.render.render(write_still=True)
        return probes(a, key)
    r.filepath = str(a.out / "colour.png")
    bpy.ops.render.render(write_still=True)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()))
    if a.crop:
        return

    # Depth: where each pixel's surface stands, one sample, no light needed.
    for o in steps:
        o.hide_render = True
    for o in proxy:
        o.hide_render = False
    for o in scene.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    c.samples, c.use_denoising, c.max_bounces = 1, False, 0
    bpy.context.view_layer.use_pass_position = True
    scene.use_nodes = True
    t = scene.node_tree
    t.nodes.clear()
    layers, file = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeOutputFile")
    file.base_path, file.format.file_format, file.format.color_depth, file.format.color_mode = str(a.out), "OPEN_EXR", "32", "RGBA"
    file.file_slots[0].path = "position"
    t.links.new(layers.outputs["Position"], file.inputs[0])
    t.links.new(layers.outputs["Alpha"], t.nodes.new("CompositorNodeComposite").inputs[0])
    bpy.ops.render.render()
    exr = next(a.out.glob("position*.exr"))
    im = bpy.data.images.load(str(exr))
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(im.size[1], im.size[0], 4)[::-1]
    xz = (px[..., 0] - px[..., 1]) * 512
    xz[np.abs(px[..., :3]).max(2) == 0] = np.nan           # nothing there
    np.savez_compressed(a.out / "depth.npz", xz=xz.astype(np.float32), window=np.array(window), scale=a.scale, at=np.array(at))
    exr.unlink()
    print("BAKED", xz.shape, "covered", float(np.isfinite(xz).mean()), "x+z", np.nanmin(xz), np.nanmax(xz))
