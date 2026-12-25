"""Model Twinsen's whole house, room 0, and bake it for the engine.

  blender -b --factory-startup -P house.py -- --out DIR [--samples 256] [--scale 4] [--crop X0 Y0 X1 Y1] [--save FILE]

Every position follows the 1997 grid, which still decides collisions: x and z in
bricks, y in layers of half a brick. The view never turns, so the bake is one
picture of the lit room and the x + z of every pixel. pack_room.py makes the
engine's file of it. --crop, in game pixels from the grid's corner, renders a
part of it to look at.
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

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc
from house_kit import M, P, add, box, cushion, frame, lathe, rgb, rod, scene, sheet, smooth_profile, solid

WINDOW = (-416, -216, 704, 608)     # the whole house, in game pixels from the grid's corner

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--scale", type=int, default=4)
ap.add_argument("--crop", type=int, nargs=4)
ap.add_argument("--save")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT = Path(a.out).resolve()
OUT.mkdir(parents=True, exist_ok=True)
tau = math.tau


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


HIGH, MID, LOW = 16, 11, 6                             # feet of the mouldings
NURSERY, MAIN, HALL = 10, 8, 3                         # floors
c_in = quarter(2, HIGH, MID)
c_south = quarter(6, HIGH, MID)
c_stairs = quarter(13, MID, LOW)
c_east = quarter(14, MID, LOW)
c_front = quarter(16, MID, LOW)
c_door = quarter(25.1, MID, LOW, 1.9)
c_door_left = [(46 - u, y) for u, y in reversed(quarter(23, MID, LOW, 1.7))]

# Outer walls, then the ones between rooms: x = middle for side "x".
moulding("x", 4.5, straight(.5, 20.5, HIGH), 1, -1)
moulding("z", .5, straight(4.5, 28.5, HIGH), 1, -1)
moulding("x", 28.5, straight(.5, 2, HIGH), -1, "cap")
moulding("x", 28.5, c_in + straight(4, 14, MID)[1:], "cap", "cap")
moulding("x", 28.5, c_east + straight(16, 20.5, LOW)[1:], "cap", 1)
moulding("z", 20.5, straight(4.5, 6, HIGH), -1, "cap")
moulding("z", 20.5, c_south + straight(8, 15.5, MID)[1:], "cap", 1)
moulding("z", 20.5, c_front + c_door_left[:-4], "cap", None)
moulding("z", 20.5, straight(23, 25, MID), "cap", "cap")
moulding("z", 20.5, c_door + straight(27, 28.5, LOW)[1:], "cap", 1)
moulding("x", 15.5, straight(.5, 2, HIGH), None, "cap")
moulding("x", 15.5, c_in + straight(4, 6, MID)[1:], "cap", "cap")
moulding("x", 15.5, straight(8, 20.5, MID), "cap", 1)
moulding("z", 12.5, straight(4.5, 6, HIGH), None, "cap")
moulding("z", 12.5, c_south + straight(8, 9.5, MID)[1:], "cap", -1)
moulding("x", 9.5, straight(12.5, 15, MID), -1, "cap")
moulding("x", 12.5, straight(12.5, 15, MID), 1, "cap")
moulding("z", 12.5, straight(12.5, 21, MID), 1, "cap")
moulding("z", 12.5, straight(23, 28.5, MID), "cap", None)
for x in (20.5, 23.5):
    moulding("x", x, c_stairs + straight(15, 16, LOW)[1:], "cap", "cap")

DOOR = (5.81, 7, 8.1, 14.05)
OPENING = (7.02, 11.25, 9.28, 15.0)
wall("x", 5, 1, 12, bands(MAIN), holes=[DOOR])
wall("z", 1, 5, 15, bands(MAIN), holes=[OPENING])
wall("z", 1, 16, 28, bands(MAIN))
wall("x", 16, 1, 6, bands(MAIN), [(1, HIGH), (2, HIGH), *c_in[1:], (6, MID)], ends=(0, 1))
wall("x", 16, 8, 12, bands(MAIN), [(8, MID), (12, MID)], ends=(1, 0))
wall("z", 6, 15, 16, bands(MAIN), [(15, MID), (16, MID)], ends=(1, 1))
# Nursery: half papered.
wall("x", 5, 13, 16.95, dress("stars", 12.9, HIGH + .02))
wall("x", 5, 13, 15.05, dress("stars", NURSERY, 12.9))
wall("x", 4.985, 15.05, 20, dress("plaster", NURSERY, HIGH + .02))
wall("z", 13, 5, 9, dress("stars", NURSERY, HIGH + .02), [(5, HIGH), (6, HIGH), *c_south[1:], (9, MID)])
wall("z", 13, 13, 15, dress("plaster", NURSERY, MID + .02))
wall("x", 13, 12, 15, dress("plaster", MAIN, MID + .02))
for x in (9, 12):
    wall("z", 15, x, x + 1, dress("plaster", NURSERY - .1, MID + .02))
wall("x", 10, 12, 15, dress("stone", MAIN - .2, MID + .02))
# Library, stairs and hall.
wall("x", 16, 13, 20, bands(HALL))
wall("z", 13, 16, 20, bands(HALL))
wall("z", 13, 24, 28, bands(HALL))
for x in (21, 24):
    wall("x", x, 12, 16, bands(HALL), [(12, MID), (13, MID), *c_stairs[1:], (16, LOW)], ends=(0, 1))
    wall("z", 16, x - 1, x, bands(HALL), [(x - 1, LOW), (x, LOW)], ends=(1, 1))
# Outside: fieldstone down into the dark.
stone = lambda y: dress("stone", y, HIGH + .5)
wall("x", 29, 0, 21, stone(-1), [(0, HIGH), (2, HIGH), *c_in[1:], (14, MID), *c_east[1:], (21, LOW)])
FRONT = (23, 2.9, 25, MID)
wall("z", 21, 15, 29, stone(-1), [(15, MID), (16, MID), *c_front[1:], *c_door_left[:-1], (23, MID), (25, MID), *c_door[1:], (29, LOW)], holes=[FRONT])
wall("z", 21, 4, 15, stone(6), [(4, HIGH), (6, HIGH), *c_south[1:], (15, MID)])
for o in list(scene.objects):
    if o.name.startswith("wall_stone"):
        o["fade"], o["side"] = 0.0, 0.0
        if min(v.co.z for v in o.data.vertices) > 2 and max(-v.co.y for v in o.data.vertices) > 20.9:
            o["fade"] = 4.0 * gc.HEIGHT_STRETCH        # the nursery hangs over nothing
        elif max(-v.co.y for v in o.data.vertices) > 20.9 and min(v.co.x for v in o.data.vertices) < 15.1:
            o["side"] = 1.0                            # and joins what stands on the ground
        elif max(v.co.x for v in o.data.vertices) < 28 and max(-v.co.y for v in o.data.vertices) < 20:
            o["fade"] = -8.0                           # indoors
# Cores, so no light passes between two rooms.
for x0, z0, x1, z1, y0, y1 in ((4.1, .1, 4.9, 5.8, 7, HIGH), (4.1, 8.1, 4.9, 20.9, 7, HIGH), (4.1, 5.8, 4.9, 8.2, 14.2, HIGH), (4.1, .1, 7, .6, 7, HIGH), (9.3, .1, 28.9, .6, 7, HIGH),
                               (15.1, .1, 15.7, 2, 0, HIGH), (15.1, 2, 15.7, 5.7, 0, MID), (15.1, 8.3, 15.7, 20.9, 0, MID), (4.1, 12.1, 6, 12.7, 7, HIGH),
                               (6, 12.1, 9.7, 12.7, 7, MID), (12.1, 12.1, 20.9, 12.7, 0, MID), (23.1, 12.1, 28.9, 12.7, 0, MID), (28.1, .1, 28.7, 2, 0, HIGH),
                               (28.1, 2, 28.7, 14, 0, MID), (28.1, 14, 28.7, 20.7, 0, LOW)):
    box("core", x0, y0, z0, x1, y1, z1, "grout", bevel=0)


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


grid = lambda x0, z0, x1, z1: [(x, z) for x in range(x0, x1) for z in range(z0, z1)]
main_floor = [c for c in grid(5, 1, 28, 13) if not (c[0] == 15 and c[1] not in (6, 7)) and not (c[1] == 12 and c[0] not in (10, 11, 21, 22)) and not (c[0] in (21, 22) and c[1] > 10)]
tiles(main_floor + [(4, 6), (4, 7), (3, 6), (3, 7)], MAIN)
tiles([c for c in grid(5, 13, 15, 20) if not (c[1] < 15 and 9 <= c[0] <= 12)], NURSERY)
tiles([c for c in grid(16, 13, 28, 20) if not (c[1] < 16 and 20 <= c[0] <= 23)] + [(23, 20), (24, 20)], HALL)
box("grout", 3, MAIN - .8, 1, 28, MAIN - .07, 11, "grout", bevel=0)
box("grout", 9.5, MAIN - .8, 11, 12.5, MAIN - .07, 13, "grout", bevel=0)
box("grout", 5, MAIN - .8, 11, 21, MAIN - .07, 12.5, "grout", bevel=0)
box("grout", 23, MAIN - .8, 11, 28, MAIN - .07, 12.5, "grout", bevel=0)
box("grout", 5, NURSERY - .8, 15, 15, NURSERY - .07, 20.5, "grout", bevel=0)
box("grout", 5, NURSERY - .8, 13, 9.5, NURSERY - .07, 15, "grout", bevel=0)
box("grout", 12.5, NURSERY - .8, 13, 15, NURSERY - .07, 15, "grout", bevel=0)
box("grout", 16, HALL - .8, 13, 28, HALL - .07, 20.9, "grout", bevel=0)

# Stairs: a tread each half brick, over the 1997 slope. The depth picture keeps the
# slope itself (PROXY), lowered, or the treads would cover the feet that walk on it.
STEPS, PROXY = [], []
for k in range(10):
    y, z = MAIN - .25 - k * .5, 11 + k * .5
    STEPS.append(box("tread", 21.02, y - .3, z, 22.98, y, z + .56, "wood", bevel=.03, axis=0))
    STEPS.append(box("riser", 21.02, y - .6, z, 22.98, y - .28, z + .49, "door", bevel=.0, axis=0))
for k in range(4):
    y, z = MAIN + .25 + k * .5, 13 + k * .5
    STEPS.append(box("tread", 10.02, y - .6, z - .05, 11.98, y, z + .5, "wood", bevel=.03, axis=0))
drop = .45
PROXY.append(solid("slope", [(21, MAIN - drop, 11), (21, HALL - drop, 16), (21, HALL - 1, 16), (21, MAIN - 1, 11)],
                   [(23, MAIN - drop, 11), (23, HALL - drop, 16), (23, HALL - 1, 16), (23, MAIN - 1, 11)], "grout", bevel=0))
PROXY.append(solid("slope", [(10, MAIN - drop, 13), (10, NURSERY - drop, 15), (10, MAIN - 1, 15), (10, MAIN - 1, 13)],
                   [(12, MAIN - drop, 13), (12, NURSERY - drop, 15), (12, MAIN - 1, 15), (12, MAIN - 1, 13)], "grout", bevel=0))

# The bedroom's door: its leaf is an actor of the game, only the frame stands here.
box("jamb", 4.02, 8, 5.76, 5.1, 14.14, 5.9, "wood")         # clear of the leaf, which slides along z = 6
box("jamb", 4.02, 8, 7.97, 5.1, 14.14, 8.2, "wood")
box("lintel", 4.02, 13.92, 5.76, 5.11, 14.2, 8.22, "wood")
wall("z", 5.9, 2.4, 4.05, dress("stone", 5, 13.3))           # the passage behind it
# The front door's frame, and the head the wall carries over it.
box("jamb", 22.8, 3, 20.1, 23.0, MID, 21.06, "door", axis=2)
box("jamb", 25.0, 3, 20.1, 25.1, MID, 21.06, "door", axis=2)
box("frame", 22.86, 2.7, 20.98, 23.05, MID, 21.09, "wood", axis=2)
box("frame", 24.95, 2.7, 20.98, 25.1, MID - .1, 21.09, "wood", axis=2)
box("sill", 22.86, 2.6, 20.85, 25.14, 3.03, 21.1, "wood")
box("head", 23.0, MID - .25, 20.1, 25.0, MID + .02, 20.96, "wood")

# ------------------------------------------------------------------ window
box("sky", 6.8, 11, .35, 9.5, 15.3, .4, "sky", 0)
x0, y0, x1, y1 = OPENING
box("sill", x0 - .14, 11.02, .8, x1 + .14, 11.32, 1.2, "wood")
box("stile", x0, 11.25, .82, x0 + .17, y1, 1.06, "wood")
box("stile", x1 - .17, 11.25, .82, x1, y1, 1.06, "wood")
box("rail", x0, 11.3, .82, x1, 11.62, 1.05, "wood")
box("head", x0, 14.7, .82, x1, y1 + .05, 1.05, "wood")
box("mullion", 8.08, 11.5, .84, 8.21, y1, 1.03, "wood")
box("bar", x0, 13.25, .85, x1, 13.45, 1.01, "wood")
box("catch", 8.11, 13.12, 1.02, 8.18, 13.58, 1.1, "iron", .01, carve=False)


def off_wall(x, y, d):
    """A point d in front of the back wall that keeps its place in the picture."""
    return x + d, y + 1.6 * d, 1 + d


rod("rod", off_wall(6.42, 15.1, .17), off_wall(9.62, 15.1, .17), .028, "iron")
for x in (6.4, 9.64):
    c = off_wall(x, 15.1, .17)
    lathe("finial", (c[0], c[2]), [(0, c[1] - .17), (.06, c[1] - .12), (.085, c[1]), (.06, c[1] + .12), (0, c[1] + .17)], "iron", 24)


def curtain(name, top, tie, bottom, tie_y, seed):
    n = 7
    rnd = random.Random(seed)
    ph = [rnd.uniform(-.5, .5) for _ in range(4)]

    def edge(y, side):
        if y >= tie_y:
            t = max(0, 15.12 - y) / (15.12 - tie_y)
            return top[side] + (tie[side] - top[side]) * (t ** 1.35)
        t = (tie_y - y) / (tie_y - 9.1)
        return tie[side] + (bottom[side] - tie[side]) * min(1, t * 1.6) ** .6

    def at(u, v):
        y = 15.18 - v * (15.18 - 9.1)
        w = edge(y, 1) - edge(y, 0)
        pinch = math.exp(-((y - tie_y) / .35) ** 2)
        amp = min(.075, .085 * (.5 + w * .5)) * (1 - .45 * pinch)
        wave = math.sin(u * n * tau + ph[0] * v * 3) + .3 * math.sin(u * n * 2.3 * tau + ph[1] + v * 4 * ph[2])
        x = edge(y, 0) + w * (u + .012 * math.sin(u * 31 + v * 9))
        hem = .07 * math.sin(u * n * tau + 1) * (v > .97) + .04 * math.sin(u * n * tau) * (v < .03)
        return off_wall(x, y + hem, .17 + amp * wave * .85)

    sheet(name, at, 180, 90, "curtain", 1.5, 3, .012)
    for k in range(5):
        ring("curtain_ring", off_wall(top[0] + (top[1] - top[0]) * (k + .5) / 5, 15.12, .24), .052, .014, "iron", (0, math.pi / 2, 0))
    sheet(name + "_tie", lambda u, v: off_wall(tie[0] - .05 + (tie[1] - tie[0] + .1) * u, tie_y + .14 - .3 * v - .16 * (u if name.endswith("a") else 1 - u),
                                               .17 + .13 * math.sin(math.pi * u)), 24, 4, "teal", 1, .2, .03)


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


curtain("curtain_a", (6.5, 7.93), (6.54, 7.03), (6.52, 7.22), 11.35, 1)
curtain("curtain_b", (8.0, 9.44), (8.94, 9.4), (8.8, 9.42), 11.45, 2)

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


def wall_lamp(y, z):
    c = (5.5, z + .5)
    lathe("sconce_shade", c, [(.295, y + .8), (.205, y + 2.0)], "shade", repeat=4)
    lathe("sconce_rim", c, smooth_profile([(.29, y + .77), (.31, y + .8), (.298, y + .85)], 4), "brass")
    lathe("sconce_cup", c, smooth_profile([(.0, y + .15), (.07, y + .2), (.05, y + .35), (.1, y + .6), (.12, y + .75)], 6), "brass")
    for name, x0, x1, r in (("arm", 5.0, 5.5, .035), ("plate", 5.0, 5.07, .17), ("boss", 5.06, 5.12, .1)):
        rod("sconce_" + name, (x0, y + .2, c[1]), (x1, y + (.3 if name == "arm" else .2), c[1]), r, "brass")
    LAMPS.append(((c[0], y + 1.4, c[1]), .45, .06))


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


for at in ((5, 8, 5), (16, 8, 1), (16, 8, 11), (16, 3, 19)):
    floor_lamp(*at)
wall_lamp(13, 2)
wall_lamp(13, 10)
candle(12, 11, 1)
candle(20, 11, 1)
chair(5, 8, 3, 1)
chair(21, 8, 6, 1)
chair(23, 8, 4, 0)
chair(25, 8, 6, 3)
cabinet(12, 8, 1, 0, 2)
cabinet(5, 8, 9, 1, 3)
cabinet(20, 8, 1, 0, 3)
cabinet(24, 8, 11, 0, 3)
cabinet(16, 3, 13, 0, 4)
armchair(17, 8, 1, 0)
armchair(25, 8, 1, 0)
armchair(16, 3, 16, 1)
armchair(17, 8, 10, 2)
armchair(13, 8, 9, 3)

# Bed.
L, R, Z0, Z1 = 9.2, 11.64, 1.5, 4.55
for x in (L, R - .02):
    pr = [(Z0 + .19, 8), (Z0, 8), (Z0, 9.7), (Z0 - .1, 10.4), (Z0 - .4, 11.95), (Z0 - .2, 12.0), (Z0 + .09, 10.45), (Z0 + .19, 9.7)]
    solid("bed_head_post", [(x, y, z) for z, y in pr], [(x + .2, y, z) for z, y in pr], "bed_wood", 2, .022)
    box("bed_foot_post", x, 8, Z1, x + .2, 11.0, Z1 + .2, "bed_wood", .025)
for y0, y1 in ((11.2, 11.76), (10.5, 10.9)):
    z = lambda y: Z0 + .02 - (y - 10.4) * .193
    solid("bed_head_rail", [(L + .1, y0, z(y0) - .05), (L + .1, y0, z(y0) + .06), (L + .1, y1, z(y1) + .06), (L + .1, y1, z(y1) - .05)],
          [(R + .08, y0, z(y0) - .05), (R + .08, y0, z(y0) + .06), (R + .08, y1, z(y1) + .06), (R + .08, y1, z(y1) - .05)], "bed_wood", 0, .018)
box("bed_head_panel", L + .1, 8.3, Z0 + .03, R + .08, 9.9, Z0 + .12, "bed_wood")
for y0, y1 in ((8.18, 8.98), (9.42, 9.84), (10.26, 10.74)):
    box("bed_foot_rail", L + .1, y0, Z1 + .05, R + .08, y1, Z1 + .15, "bed_wood", .018)
for x in (L + .03, R + .03):
    box("bed_side", x, 8.3, Z0 + .1, x + .11, 9.05, Z1 + .1, "bed_wood")


def spread(u, v):
    """Blanket: flat on top, rolling over both long edges."""
    s = u * 2 - 1
    reach = (R - L) / 2 - .06
    k = min(1, abs(s) / .8)
    over = max(0, (abs(s) - .8) / .2)
    x = (L + R) / 2 + .09 + math.copysign(reach * (.93 * k + .07 * math.sin(over * math.pi / 2)), s)
    y = 9.83 - 1.1 * over ** 1.5 - .06 * k ** 6
    z = Z0 + .15 + v * (Z1 - Z0 - .12)
    fold = .045 * math.sin(z * 2.7 + x * 1.3) * math.sin(x * 3.1 - z * .8) + .018 * math.sin(z * 9 + x * 5)
    crease = .05 * math.sin(z * 11 + 2 * math.sin(z * 3)) * over
    return x + crease * .3 * math.copysign(1, s), y + fold * (1 - over) * 1.6, z


box("mattress", L + .12, 8.4, Z0 + .12, R, 9.6, Z1 + .02, "bed_teal", .05, carve=False)
sheet("blanket", spread, 90, 110, "blanket", 2.4, 3, .03)
for cx, turn in ((9.98, .06), (11.02, -.05)):
    for top in (1, -.35):
        def pillow(u, v):
            p, q = u * 2 - 1, v * 2 - 1
            e = (max(0, 1 - abs(p) ** 3.2) * max(0, 1 - abs(q) ** 3.2)) ** .55
            pinch = 1 - .1 * (1 - abs(p * q)) * (abs(p) ** 4 + abs(q) ** 4) / 2
            X, Z = p * .5 * pinch, q * .42 * pinch
            wr = .035 * math.sin(p * 7 + q * 4) * math.sin(q * 6 - p * 3) * e
            return cx + X * math.cos(turn) - Z * math.sin(turn), 10.12 - q * .26 + top * (.42 * e + wr), 2.02 + Z * math.cos(turn) + X * math.sin(turn)
        sheet("pillow", pillow, 40, 36, "linen", 1, 1, 0)

# Table with a quartered top, the bowl and the open book.
for x in (22.22, 24.52):
    for z in (5.22, 7.52):
        cx, cz = x + (.26 if x > 23 else 0), z + (.26 if z > 6 else 0)
        s, t = (.2 if x > 23 else -.2), (.2 if z > 6 else -.2)
        foot = [(x + s * .4, 8, z + t * .4), (x + .26 + s * .4, 8, z + t * .4), (x + .26 + s * .4, 8, z + .26 + t * .4), (x + s * .4, 8, z + .26 + t * .4)]
        head = [(x - .06, 10.5, z - .06), (x + .32, 10.5, z - .06), (x + .32, 10.5, z + .32), (x - .06, 10.5, z + .32)]
        solid("table_leg", foot, head, "wood", 2, .02)
box("table_apron", 22.24, 10.1, 5.24, 24.76, 10.55, 7.76, "wood", .02)
box("table_edge", 22.06, 10.5, 5.06, 24.94, 10.86, 7.94, "arm", .035, 0)
m, q0, q1 = (23.5, 6.5), .1, .02
corners = [(22.12, 5.12), (24.88, 5.12), (24.88, 7.88), (22.12, 7.88)]
for i in range(4):
    p, q = corners[i], corners[(i + 1) % 4]
    solid("table_top", [(p[0], 10.8, p[1]), (q[0], 10.8, q[1]), (m[0], 10.8, m[1])], [(p[0], 10.95, p[1]), (q[0], 10.95, q[1]), (m[0], 10.95, m[1])], "wood", 1 if i % 2 == 0 else 0, .006, carve=False)


def bowl(x, y, z, r, h):
    lathe("bowl", (x, z), smooth_profile([(r * .4, y), (r * .45, y + h * .15), (r * .8, y + h * .5), (r, y + h), (r * .94, y + h), (r * .7, y + h * .5), (r * .3, y + h * .3), (0, y + h * .28)], 6), "glaze")


bowl(23.35, 10.95, 7.45, .36, .32)
for side in (-1, 1):
    def leaf(u, v):
        # u from the spine out; the block of pages swells near it
        lift = .2 * math.sin(min(1, u * 1.35 + .12) * math.pi) ** .8 + .1
        return 24.02 + .84 * v, 11.0 + lift, 6.92 + side * (.02 + .72 * u)
    o = sheet("page", leaf, 24, 2, "page", 1, 1, 0)
    uv = o.data.uv_layers.active.data
    for d in uv:
        u, v = d.uv
        d.uv = (.5 + side * u * -.5, 1 - v) if False else (.5 - side * u * .5, v)
    box("page_block", 24.03, 10.96, min(6.92, 6.92 + side * .73), 24.85, 11.08, max(6.92, 6.92 + side * .73), "cream", .008, carve=False)
box("book_cover", 23.98, 10.94, 6.14, 24.9, 11.0, 7.7, "leather_blue", .008, carve=False)

# On the sideboard: plates; over it: the portrait.
for k in range(6):
    y = 11 + k * .16
    lathe("plate", (22.42, 1.52), smooth_profile([(.18, y), (.2, y + .03), (.36, y + .16), (.4, y + .2), (.37, y + .22), (.2, y + .08), (0, y + .07)], 4), "glaze")
fx0, fx1, fy0, fy1 = 20.76, 22.26, 11.85, 15.0
for i, (x0, y0, x1, y1) in enumerate(((fx0, fy0, fx1, fy0 + .5), (fx0, fy1 - .5, fx1, fy1), (fx0, fy0, fx0 + .25, fy1), (fx1 - .25, fy0, fx1, fy1))):
    box("frame", x0, y0, 1.0, x1, y1, 1.1, "gold", .03, 0 if i < 2 else 2)
    e, g = (.05, .1) if i < 2 else (.05, .1)
    box("frame_bead", x0 + .07, y0 + .14, 1.08, x1 - .07, y1 - .14, 1.15, "gold", .025, 0 if i < 2 else 2)
bm = bmesh.new()
f = bm.faces.new([bm.verts.new(P(x, y, 1.06)) for x, y in ((fx0 + .2, fy0 + .4), (fx1 - .2, fy0 + .4), (fx1 - .2, fy1 - .4), (fx0 + .2, fy1 - .4))])
uv = bm.loops.layers.uv.verify()
for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[uv].uv = c
add("canvas", bm, "portrait")

# Vase of yellow flowers.
c = (25.5, 11.5)
lathe("vase", c, smooth_profile([(.24, 11), (.26, 11.08), (.12, 11.3), (.1, 11.42), (.28, 11.65), (.44, 12.0), (.5, 12.3), (.46, 12.3), (.36, 12.0), (0, 11.8)], 6), "glaze")
rnd = random.Random(4)
for k in range(46):
    t, r = rnd.uniform(0, tau), rnd.uniform(.1, .62)
    base = Vector((c[0] + r * math.cos(t), 12.3 + rnd.uniform(-.2, .9) - r * .6, c[1] + r * math.sin(t)))
    length, wide, droop = rnd.uniform(.24, .36), rnd.uniform(.07, .11), rnd.uniform(-.25, .3)

    def blade(u, v):
        w = wide * math.sin(math.pi * min(1, u * .95 + .05)) ** .7 * (v * 2 - 1)
        d = length * u
        return base.x + d * math.cos(t) - w * math.sin(t), base.y + .5 * u + droop * u * u - .25 * abs(v * 2 - 1) * -wide, base.z + d * math.sin(t) + w * math.cos(t)
    sheet("leaf", blade, 8, 4, "leaves", 1, 1, 0)
heads = [(0, 13.65, 0)] + [(.3 * math.cos(t), 13.35, .3 * math.sin(t)) for t in (i / 5 * tau + .4 for i in range(5))] + [(.56 * math.cos(t), 12.75, .56 * math.sin(t)) for t in (i / 9 * tau for i in range(9))]
for hx, hy, hz in heads:
    size = rnd.uniform(.15, .19)
    out = Vector((hx * 1.4, 0, hz * 1.4))
    n = (Vector((out.x, -out.z, .55))).normalized()        # Blender axes
    tilt = n.to_track_quat("Z", "Y").to_matrix()
    at = P(c[0] + hx, hy, c[1] + hz)
    bm = bmesh.new()
    for layer, (petals, r, lift) in enumerate(((8, 1.0, .12), (6, .72, .4), (4, .42, .62))):
        for k in range(petals):
            t = k / petals * tau + layer * .4 + rnd.uniform(-.1, .1)
            pts = []
            for i in range(5):
                u = i / 4
                w = .42 * r * math.sin(math.pi * (u * .72 + .16)) * size
                d, h = size * r * u, size * (lift * u ** .7 + .25 * layer)
                pts.append([bm.verts.new(at + tilt @ Vector((d * math.cos(t) - s * w * math.sin(t), d * math.sin(t) + s * w * math.cos(t), h + abs(s) * w * .35))) for s in (-1, 0, 1)])
            for i in range(4):
                for j in range(2):
                    bm.faces.new((pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]))
    add("flower", bm, "petal", smooth=True)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=size * .24, matrix=Matrix.Translation(at + n * size * .5))
    add("heart", bm, "heart", smooth=True)

# Glass jar with brushes on the bedroom cabinet.
c = (5.5, 9.5)
lathe("jar", c, smooth_profile([(.0, 11.02), (.2, 11.02), (.22, 11.1), (.22, 12.0), (.235, 12.08), (.21, 12.08), (.2, 11.9), (0, 11.88)], 4), "glaze", 40)
for dx, dz, lx, lz, m in ((-.05, .06, -.16, .12, "wood"), (.06, .02, .13, .1, "arm"), (.0, -.07, .05, -.17, "wood")):
    rod("brush", (c[0] + dx, 11.9, c[1] + dz), (c[0] + lx, 12.5, c[1] + lz), .018, m)

# Library: cabinet below, two rows of books and the shelf between them.
box("shelf", 16.02, 8.72, 13.0, 20.0, 9.0, 13.86, "wood", .02, 0)
box("shelf_edge", 16.02, 8.7, 13.84, 20.0, 9.02, 13.9, "arm", .015, 0)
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


rnd = random.Random(8)
for y, end in ((6.0, 19.95), (9.0, 17.85)):
    x = 16.06
    while x < end - .1:
        w = min(rnd.uniform(.12, .23), end - x)
        book(x, y, w - .008, rnd.uniform(1.75, 2.35), rnd.uniform(.56, .68), rnd.choice(LEATHER))
        x += w
x = 18.05
for k, lean in enumerate((0, 0, .42, .5, .56, .62)):
    w = (.2, .17, .19, .17, .2, .16)[k]
    book(x, 9.0, w, (2.2, 2.0, 2.1, 1.95, 1.9, 1.7)[k], .62, LEATHER[k], lean)
    x += w / math.cos(lean) + (.02 if k != 1 else .05)

# ----------------------------------------------------------------- nursery
def paper_roll(p, q, r, inside="stars", turns=3):
    """A roll from p to q, its end spiralled."""
    p, q = Vector(p), Vector(q)
    rod("roll", tuple(p), tuple(q), r, "cream")
    along = (q - p).normalized()
    for end, way in ((p, -1), (q, 1)):
        for k in range(turns):
            s = 1 - k / turns
            turn = (0, math.pi / 2, 0) if abs(along.x) > .5 else (math.pi / 2, 0, 0)
            ring("roll_end", tuple(end + along * way * .004), r * s * .93, r * .05, inside if k % 2 == 0 else "cream", turn)


paper_roll((5.17, 13.7, 14.95), (5.17, 13.7, 16.95), .17)
for x, y, z, r in ((6.15, 10.42, 13.72, .21), (6.0, 10.42, 13.3, .21), (6.1, 11.12, 13.5, .2)):
    paper_roll((x, y, z), (x + 2.5, y, z), r)
paper_roll((13.55, 10.5, 13.45), (13.55, 10.5, 15.65), .25)
# A length laid out to dry, still curling at both ends.
sheet("laid", lambda u, v: (12.35 + 1.3 * u, 10.05 + .02 * math.sin(v * 9), 17.45 + 2.5 * v), 12, 30, "stars", 1.3, 2.85, .01)
paper_roll((12.25, 10.3, 17.45), (12.25, 10.3, 19.95), .15)
paper_roll((13.72, 10.32, 17.45), (13.72, 10.32, 19.95), .16)

# Bucket of paste.
c = (5.55, 15.5)
lathe("bucket", c, smooth_profile([(.0, 10.02), (.38, 10.02), (.4, 10.1), (.47, 11.85)], 5) + [(.5, 11.88), (.5, 11.97), (.45, 11.97), (.43, 11.8)], "enamel")
lathe("paste", c, smooth_profile([(.44, 11.8), (.3, 11.92), (.15, 11.86), (0, 11.95)], 5), "paste")
lathe("bucket_band", c, [(.462, 11.45), (.478, 11.47), (.482, 11.55), (.466, 11.57)], "iron")
for t, l in ((.2, .7), (.55, 1.1), (1.0, .5), (1.35, .85), (-.3, .45), (-.75, .75)):           # drips
    rod("drip", (c[0] + .49 * math.cos(t), 11.9, c[1] + .49 * math.sin(t)), (c[0] + .455 * math.cos(t), 11.9 - l, c[1] + .455 * math.sin(t)), .045, "paste")
ring("bucket_handle", (c[0], 11.9, c[1]), .5, .016, "iron", (math.pi / 2 - .35, 0, .6), .5)
rod("stick", (c[0] + .1, 11.8, c[1] + .05), (c[0] + .45, 13.0, c[1] - .25), .028, "wood")
rod("stick", (c[0] - .12, 11.8, c[1] + .1), (c[0] - .32, 12.9, c[1] + .4), .028, "arm")

# Stepladder with the paste tray.
z0, z1 = 18.25, 19.2
top, foot = (5.62, 14.35), (6.95, 10.0)
for z in (z0, z1 - .08):
    pr = [(foot[0] - .13, foot[1]), (foot[0] + .06, foot[1]), (top[0] + .08, top[1]), (top[0] - .11, top[1])]
    solid("ladder_side", [(x, y, z) for x, y in pr], [(x, y, z + .08) for x, y in pr], "door", 2, .012)
    pr = [(5.12, 10), (5.26, 10), (5.5, 14.1), (5.36, 14.1)]
    solid("ladder_leg", [(x, y, z) for x, y in pr], [(x, y, z + .08) for x, y in pr], "door", 2, .012)
    pr = [(5.4, 14.0), (5.53, 14.0), (5.36, 16.1), (5.24, 16.1)]
    solid("ladder_rail", [(x, y, z) for x, y in pr], [(x, y, z + .08) for x, y in pr], "door", 2, .012)
box("ladder_grip", 5.23, 15.92, z0, 5.38, 16.18, z1, "door", .015, 1)
box("ladder_stay", 5.2, 11.4, z0, 5.27, 11.65, z1, "door", .012, 1)
for k in range(6):
    t = (k + .5) / 6
    x, y = foot[0] + (top[0] - foot[0]) * t, foot[1] + (top[1] - foot[1]) * t
    box("ladder_step", x - .2, y - .06, z0 + .03, x + .16, y + .06, z1 - .03, "wood", .015, 1)
box("ladder_top", 5.32, 14.3, z0 - .04, 5.85, 14.45, z1 + .04, "wood", .02, 1)
tray = [(5.36, 18.42), (5.84, 18.42), (5.84, 19.06), (5.36, 19.06)]
box("tray", 5.38, 14.45, 18.44, 5.84, 14.52, 19.04, "glaze", .01, carve=False)
for (x, z), (u, w) in zip(tray, tray[1:] + tray[:1]):
    box("tray_side", min(x, u) - .02, 14.45, min(z, w) - .02, max(x, u) + .02, 14.72, max(z, w) + .02, "glaze", .01, carve=False)
sheet("tray_paste", lambda u, v: (5.4 + .42 * u, 14.56 + .03 * math.sin(u * 9 + v * 7), 18.46 + .56 * v), 16, 16, "paste", 1, 1, 0)
rod("paste_brush", (5.55, 14.7, 18.6), (5.95, 15.25, 18.95), .03, "wood")
box("bristles", 5.42, 14.58, 18.44, 5.62, 14.82, 18.66, "cream", .02)

bpy.context.view_layer.update()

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


key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
moon = light("AREA", "window_light", (8.15, 13.2, 1.6), "8FC2E0", 14, size=2, size_y=1.6, shape="RECTANGLE")
aim(moon, (8.6, 8, 5))
moon.visible_camera = False
scene.world = bpy.data.worlds.new("fill")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = rgb("8AA2BC"), .32

# -------------------------------------------------------------------- bake
x0, y0, x1, y1 = a.crop or WINDOW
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
c.max_bounces, c.sample_clamp_indirect = 8, 4
scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
scene.view_settings.exposure = .85
r.resolution_percentage = 100 * a.scale
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
for o in PROXY:
    o.hide_render = True
r.filepath = str(OUT / "colour.png")
bpy.ops.render.render(write_still=True)
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()))
if a.crop:
    sys.exit()

# Depth: where each pixel's surface stands, one sample, no light needed.
for o in STEPS:
    o.hide_render = True
for o in PROXY:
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
file.base_path, file.format.file_format, file.format.color_depth, file.format.color_mode = str(OUT), "OPEN_EXR", "32", "RGBA"
file.file_slots[0].path = "position"
t.links.new(layers.outputs["Position"], file.inputs[0])
t.links.new(layers.outputs["Alpha"], t.nodes.new("CompositorNodeComposite").inputs[0])
bpy.ops.render.render()
exr = next(OUT.glob("position*.exr"))
im = bpy.data.images.load(str(exr))
px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
im.pixels.foreach_get(px)
px = px.reshape(im.size[1], im.size[0], 4)[::-1]
xz = (px[..., 0] - px[..., 1]) * 512
xz[np.abs(px[..., :3]).max(2) == 0] = np.nan           # nothing there
np.savez_compressed(OUT / "depth.npz", xz=xz.astype(np.float32), window=np.array(WINDOW), scale=a.scale)
exr.unlink()
print("BAKED", xz.shape, "covered", float(np.isfinite(xz).mean()), "x+z", np.nanmin(xz), np.nanmax(xz))
