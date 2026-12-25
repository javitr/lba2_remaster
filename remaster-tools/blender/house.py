"""Model Twinsen's whole house, room 0, and bake it for the engine.

  blender -b --factory-startup -P house.py -- --out DIR [--samples 256] [--scale 4] [--crop X0 Y0 X1 Y1] [--save FILE]

Every position follows the 1997 grid, which still decides collisions: x and z in
bricks, y in layers of half a brick. The view never turns, so the bake is one
picture of the lit room and the x + z of every pixel. pack_room.py makes the
engine's file of it. --crop, in game pixels from the grid's corner, renders a
part of it to look at.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc
from house_kit import P, add, box, lathe, rod, scene, sheet, smooth_profile, solid
from house_parts import (LAMPS, LEATHER, aim, armchair, bake, bands, book, bowl, cabinet, candle, chair, dress, fill, floor_lamp, grid,
                         light, moulding, off_wall, options, quarter, ring, straight, tiles, wall)

WINDOW = (-416, -216, 704, 608)     # the whole house, in game pixels from the grid's corner

a = options()
tau = math.tau


# ------------------------------------------------------------------- shell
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


curtain("curtain_a", (6.5, 7.93), (6.54, 7.03), (6.52, 7.22), 11.35, 1)
curtain("curtain_b", (8.0, 9.44), (8.94, 9.4), (8.8, 9.42), 11.45, 2)

# --------------------------------------------------------------- furniture
def wall_lamp(y, z):
    c = (5.5, z + .5)
    lathe("sconce_shade", c, [(.295, y + .8), (.205, y + 2.0)], "shade", repeat=4)
    lathe("sconce_rim", c, smooth_profile([(.29, y + .77), (.31, y + .8), (.298, y + .85)], 4), "brass")
    lathe("sconce_cup", c, smooth_profile([(.0, y + .15), (.07, y + .2), (.05, y + .35), (.1, y + .6), (.12, y + .75)], 6), "brass")
    for name, x0, x1, r in (("arm", 5.0, 5.5, .035), ("plate", 5.0, 5.07, .17), ("boss", 5.06, 5.12, .1)):
        rod("sconce_" + name, (x0, y + .2, c[1]), (x1, y + (.3 if name == "arm" else .2), c[1]), r, "brass")
    LAMPS.append(((c[0], y + 1.4, c[1]), .45, .06))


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


# ----------------------------------------------------------- sprite actors
# Each returns where its actor stands at rest, in world units, and its window.
def door_leaf():
    """The bedroom's door, shut. It slides towards +z into the wall; the jambs and lintel cover its rim."""
    x, z0, z1, y0, y1 = 4.86, 5.9, 8.1, 8.02, 14.04
    box("leaf", x - .14, y0, z0, x, y1, z1, "door", .015, 2)
    face = lambda n, za, ya, zb, yb, t, m="wood": box(n, x - .02, ya, za, x + t, yb, zb, m, .018)
    a0, a1, foot, spring, rise = 6.14, 7.74, 8.62, 12.35, .85        # the arched panel
    face("rail", z0, y0, z1, foot - .22, .05, "door")
    face("stile", z0, foot - .24, a0 - .02, y1, .05, "door")
    face("stile", a1 + .02, foot - .24, z1, y1, .05, "door")
    mid, half = (a0 + a1) / 2, (a1 - a0) / 2
    arch = lambda r, k: (mid + (half + r) * math.cos(k), spring + (rise + r * 2) * math.sin(k))
    n = 28
    for i in range(n):                                              # the head above it, cut to the arch
        (p, q), (u, v) = arch(.02, math.pi * i / n), arch(.02, math.pi * (i + 1) / n)
        ring = lambda d: [(d, q, p), (d, y1, p), (d, y1, u), (d, v, u)]
        solid("spandrel", ring(x - .02), ring(x + .05), "door", 1, bevel=0, carve=False)
    path = [(a0, foot), (a0, spring)] + [arch(0, math.pi - math.pi * i / n) for i in range(1, n)] + [(a1, spring), (a1, foot)]
    spots = [path[0], *((a0, foot + (spring - foot) * i / 8) for i in range(1, 8)), *path[1:-1], *((a1, spring - (spring - foot) * i / 8) for i in range(1, 8)), path[-1]]
    spots += [(a1 - (a1 - a0) * i / 8, foot) for i in range(1, 8)]   # and back along the sill
    m = len(spots)

    def round_bar(r, out, lift):                                    # one round bar all along, mitred where it turns
        def at(u, v):
            i = round(u * m) % m
            (p0, q0), (p1, q1), (p2, q2) = spots[i - 1], spots[i], spots[(i + 1) % m]
            na, nb = [((d - b) / 2 / (math.hypot(c - a, (d - b) / 2) or 1), -(c - a) / (math.hypot(c - a, (d - b) / 2) or 1)) for a, b, c, d in ((p0, q0, p1, q1), (p1, q1, p2, q2))]
            nx, ny = na[0] + nb[0], na[1] + nb[1]
            k = 2 / max(.5, nx * nx + ny * ny)
            off = (out + r * math.cos(v * tau)) * k
            return x + .05 + lift + r * math.sin(v * tau), q1 + ny * off * 2, p1 + nx * off
        sheet("bead", at, m, 20, "wood", 14, .12, 0)
    round_bar(.05, 0, .02)
    round_bar(.028, .07, .005)
    round_bar(.028, -.07, .005)
    inner = .19
    for k in range(4):                                              # boards inside, with their joints
        za = a0 + inner + (a1 - a0 - 2 * inner) * k / 4
        zb = a0 + inner + (a1 - a0 - 2 * inner) * (k + 1) / 4
        top = spring + (rise - .3) * math.sqrt(max(0, 1 - (((za + zb) / 2 - mid) / (half - .1)) ** 2))
        box("board", x - .02, foot + .3, za + .008, x + .035, top, zb - .008, "door", .02, 2)
    c = 6.02                                                        # plate, knob and keyhole: they follow the leaf into the wall
    box("plate", x + .05, 10.45, c - .055, x + .07, 11.35, c + .055, "brass", .02, 2, carve=False)
    rod("spindle", (x + .06, 11.05, c), (x + .1, 11.05, c), .022, "brass")
    lathe("knob", (x + .11, c), smooth_profile([(0, 10.94), (.036, 10.965), (.052, 11.05), (.036, 11.135), (0, 11.16)], 6), "brass", 32)
    box("keyhole", x + .068, 10.6, c - .014, x + .074, 10.78, c + .014, "iron", 0, 2, carve=False)
    return (2544, 2144, 3150), (-88, -90, 40, 38)


HANG = (24.5, 26.12, 6.42, 9.92)                                    # the painting on the hall's wall


def picture_sheet(x0, y0, x1, y1, z, mat):
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(P(x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    uv = bm.loops.layers.uv.verify()
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    add("picture", bm, mat)


def rim(inset, wide, z0, z1, mat, bevel):
    """Four sides of a frame, inset and wide in bricks."""
    x0, x1, y0, y1 = HANG
    x0, x1, y0, y1 = x0 + inset, x1 - inset, y0 + inset * 2, y1 - inset * 2
    for i, r in enumerate(((x0, y0, x1, y0 + wide * 2), (x0, y1 - wide * 2, x1, y1), (x0, y0, x0 + wide, y1), (x1 - wide, y0, x1, y1))):
        box("rim", r[0], r[1], z0, r[2], r[3], z1, mat, bevel, 0 if i < 2 else 2)


def painting_front():
    x0, x1, y0, y1 = HANG
    rim(0, .13, 13.0, 13.12, "gold", .04)
    rim(.11, .13, 13.0, 13.09, "gold", .03)
    rim(.22, .07, 13.0, 13.13, "gold", .03)
    rim(.28, .05, 13.0, 13.07, "gold", .02)
    picture_sheet(x0 + .3, y0 + .6, x1 - .3, y1 - .6, 13.04, "visitor")
    return (12864, 1600, 6656), (264, 292, 328, 420)


def painting_back():
    x0, x1, y0, y1 = HANG
    rim(0, .11, 13.0, 13.11, "gold", .02)
    box("backing", x0 + .08, y0 + .16, 13.0, x1 - .08, y1 - .16, 13.06, "wood", .01, 2)
    lift = lambda u, v: .012 * math.sin(u * 5 + v * 3) + .02 * abs(2 * v - 1) ** 6
    e0, e1, f0, f1 = x0 + .1, x1 - .1, y0 + .22, y1 - .22
    sheet("letter", lambda u, v: (e0 + (e1 - e0) * u, f0 + (f1 - f0) * v, 13.085 + lift(u, v)), 24, 24, "letter", 1, 1, 0)
    for cx, cy, turn in ((e0 + .05, f1 - .1, 1), (e1 - .05, f1 - .1, -1), (e0 + .05, f0 + .1, -1), (e1 - .05, f0 + .1, 1)):   # tape across the corners
        s, t, w = .14, .14 * turn, .045
        ring = lambda z: [(cx - s - w * turn * .7, cy - 2 * t + 2 * w * .7, z), (cx + s - w * turn * .7, cy + 2 * t + 2 * w * .7, z),
                          (cx + s + w * turn * .7, cy + 2 * t - 2 * w * .7, z), (cx - s + w * turn * .7, cy - 2 * t - 2 * w * .7, z)]
        solid("tape", ring(13.12), ring(13.128), "tape", 0, bevel=0, carve=False)
    return (12864, 1600, 6656), (264, 292, 328, 420)


# ------------------------------------------------------------------- light
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
# The study and the entrance have no lamp of their own: a soft warm light, as if it came from the next room.
for at, power in (((3.5, 9.5, 20), 45), ((21, 7.5, 17.5), 45)):
    glow = light("POINT", "glow", at, "FFC890", power, shadow_soft_size=1.2)
    glow.visible_camera = False
moon = light("AREA", "window_light", (8.15, 13.2, 1.6), "8FC2E0", 14, size=2, size_y=1.6, shape="RECTANGLE")
aim(moon, (8.6, 8, 5))
moon.visible_camera = False
fill("8AA2BC", .42)
if a.sprite is None:
    bake(a, WINDOW, STEPS, PROXY)
else:
    # The actors the 1997 game draws as sprites: one alone in the picture, the rest only lights and shades it.
    room = set(scene.objects)
    at, window = {100: door_leaf, 101: painting_front, 102: painting_back}[a.sprite]()
    for o in room:
        o.visible_camera = False
    bake(a, window, at=at)
