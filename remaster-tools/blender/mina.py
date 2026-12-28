"""Room 11, the temple mine. Run in Blender with -- --out DIR [--sprite N]."""
import math
import random
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, frame, lathe, paint, rod, scene, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from mine_parts import (bank, brazier, dais, fan, frieze, grate, guard, idol, lamp, panel, piston,
                        post, railway, repeat, spike, stalactites, stanchion, trestle, trim)

WINDOW = (-1544, -360, 1536, 1232)
a = options()
random.seed(11)

# 8, 11-15. The four raised beds end exactly at the breaks of grade.
for x, y, z, end, far in (
        (1, 12, 1, 34, 20), (34, 12, 9, 38, 20), (34, 16, 1, 38, 9), (38, 16, 1, 64, 6),
        (11, 12, 20, 14, 22), (10, 8, 22, 15, 29), (10, 8, 20, 11, 22), (14, 8, 20, 15, 22),
        (1, 12, 29, 4, 52), (4, 8, 29, 16, 33), (4, 8, 33, 13, 52), (1, 8, 52, 13, 61),
        (1, 8, 61, 5, 64), (16, 2, 29, 27, 34), (38, 1, 13, 59, 20), (39, 1, 20, 59, 35),
        (39, 1, 35, 44, 38), (40, 4, 40, 44, 46), (31, 4, 46, 44, 58)):
    plate("bedrock", x, y-1, z, end, y, far, "shale", .008)

for x, y, z, turn in ((34, 12, 9, 0), (11, 8, 22, 0), (1, 8, 52, 0), (4, 8, 29, 1)):
    with frame(x, y, z, turn, 3):
        solid("incline", [(0, -1, 0), (0, 4, 0), (0, 0, 4), (0, -1, 4)],
              [(3, -1, 0), (3, 4, 0), (3, 0, 4), (3, -1, 4)], "shale", bevel=.008, carve=False)

# 31-36, 77-81. Continuous banks, then their round end ribs and taller pinnacles.
for bounds in (
        (0, 18, 0, 34, 6, 1), (0, 18, 1, 1, 6, 19), (5, 12, 5, 7, 6, 1), (5, 12, 5, 1, 6, 2),
        (14, 12, 5, 7, 6, 1), (26, 12, 6, 1, 6, 4), (25, 15, 6, 1, 2, 3), (21, 12, 9, 6, 6, 1),
        (7, 12, 12, 11, 6, 1), (7, 12, 12, 1, 6, 5), (0, 8, 20, 11, 6, 1),
        (15, 8, 20, 21, 6, 1), (10, 5, 19, 6, 6, 1), (9, 6, 21, 1, 6, 8),
        (11, 1, 33, 6, 6, 1), (16, 2, 28, 10, 6, 1), (16, 0, 33, 11, 2, 1),
        (26, 0, 28, 1, 2, 6), (12, 6, 32, 1, 2, 29), (4, 6, 60, 9, 2, 1),
        (4, 6, 61, 1, 2, 3), (0, 6, 63, 5, 2, 1), (37, 14, 5, 26, 2, 1),
        (37, 14, 5, 1, 2, 6), (38, 10, 6, 26, 6, 1), (38, 10, 6, 1, 6, 6),
        (63, 11, 2, 1, 5, 4), (38, 12, 12, 21, 6, 1), (38, 8, 19, 1, 6, 26),
        (29, 8, 44, 10, 6, 1), (29, 8, 45, 1, 6, 12), (39, 4, 39, 1, 6, 7),
        (30, 4, 45, 10, 6, 1), (30, 4, 46, 1, 6, 11), (29, 2, 57, 15, 2, 1)):
    bank(*bounds)
for x, y, z, h in ((34, 16, 1, 8), (11, 12, 5, 10), (26, 12, 8, 10), (7, 12, 16, 9),
                   (1, 12, 19, 13), (10, 6, 21, 12), (37, 12, 21, 6), (15, 8, 26, 6),
                   (10, 8, 27, 7), (9, 8, 28, 10), (10, 8, 28, 9), (15, 8, 28, 6),
                   (30, 10, 45, 10), (30, 10, 50, 6), (29, 14, 53, 5), (29, 4, 56, 10),
                   (44, 1, 58, 6)):
    repeat(bank, x, y, z, 0, 0, 0, 1, h, 1)
for x, z, h in ((17, 13, 1), (9, 15, 1), (24, 15, 2.5), (16, 14, 2)):
    bank(x+.16, 12, z+.28, 1.65, h, 1.4)
    bank(x, 12, z+.7, .85, .62, .8)
repeat(stalactites, 8, 12, 13)

# 9, 10, 21, 22, 26-29, 39, 103. The upper course includes the coping.
frieze(1, 12, 0, 32, 0, (1, 7, 15, 23, 30))
frieze(0, 12, 1, 18, 1, (0, 5, 11, 16))
frieze(34, 16, 0, 30, 0, (0, 5, 11, 17, 23))
frieze(1, 12, 28, 8, 0, (0, 3, 6))
frieze(0, 12, 29, 34, 1, (0, 3, 8, 13, 19, 26, 29))
for x, y, z, w, d in ((0, 17, 0, 34, 1), (0, 17, 1, 1, 18), (34, 21, 0, 30, 1),
                      (0, 17, 28, 9, 1), (0, 17, 29, 1, 34), (33, 16, 1, 1, 12),
                      (43, 0, 34, 19, 1), (58, 0, 13, 1, 21), (58, 0, 35, 1, 3),
                      (43, 0, 35, 1, 5), (39, 1, 20, 9, 1), (39, 1, 29, 9, 1), (47, 1, 21, 1, 8)):
    repeat(trim, x, y, z, w, 2 if y == 0 else 1, d)

# 37, 38, 71, 82, 83, 84, 101, 102, 104-107, 154.
for x, y, z, length, h, turn, count in (
        (38, 1, 12, 3, 11, 0, 7), (37, 1, 13, 3.5, 11, 1, 2), (38, 1, 20, 2.5, 7, 1, 8),
        (43, 0, 40, 3, 4, 1, 6), (0, 8, 51, 3, 4, 1, 4), (4, 8, 28, 5, 4, 0, 1),
        (4, 8, 32, 3.5, 4, 1, 4), (33, 12, 1, 3, 4, 1, 4), (15, 2, 26, 3, 6, 1, 2),
        (13, 2, 32, 3, 6, 0, 1)):
    for i in range(count):
        repeat(panel, x if turn else x+i*length, y, z+i*length if turn else z, length, h, turn)
repeat(panel, 58, 2, 11, 2, 10, 1)
repeat(panel, 4, 8, 29, 3, 3, 1)
for z in (0, 28):
    repeat(panel, 0, 12, z, 1, 5, 0)
repeat(trim, 33, 12, 0, 1, 6, 1)
repeat(trim, 13, 7, 29, 3, 1, 3)
for inset, mat in ((0, "carving"), (.21, "edge"), (.28, "shale"), (.49, "worn")):
    plate("border", 38+inset, 3.9, 53+inset, 41-inset, 4.01+inset*.06, 56-inset, mat, .006)
for z in (29.92, 31.08):
    rod("ladder", (16.1, 2, z), (16.1, 8, z), .045, "rust")
    for y in (2.4, 4.65, 7.6):
        rod("lug", (15.94, y, z), (16.17, y, z), .062, "strap")
for i in range(7):
    rod("rung", (16.12, 2.46+i*.86, 29.8), (16.12, 2.46+i*.86, 31.2), .046, "rust")

# Flags 44, 47, 48, 75. Cut and missing corners in the worn pavement.
for x, y, z, w, d, mat in (
        (49, 1, 17, 3, 3, "porphyry"), (48, 1, 20, 3, 3, "worn"), (51, 1, 21, 3, 2, "worn"),
        (50, 1, 23, 3, 2, "porphyry"), (53, 1, 23, 3, 3, "porphyry"), (52, 1, 26, 3, 3, "worn"),
        (48, 1, 27, 3, 3, "worn"), (51, 1, 30, 3, 3, "worn"), (53, 1, 29, 3, 1, "worn"),
        (5, 8, 32, 3, 5, "worn"), (5, 8, 41, 3, 5, "worn"), (36, 4, 46, 3, 2, "porphyry"),
        (38, 4, 48, 3, 3, "worn"), (36, 4, 51, 3, 3, "worn"), (33, 4, 53, 3, 3, "worn"),
        (36, 4, 54, 3, 3, "worn")):
    corners = [(0, 0), (w, 0), (w, d-1), (w-1, d-1), (w-1, d), (0, d)] if d > 1 else [(0, 0), (w, 0), (w, d), (0, d)]
    solid("flag", *[[(x+u, y+h, z+v) for u, v in corners] for h in (-.11, .025)], mat, bevel=.012, carve=False)
for x in range(39, 47):
    for z in range(21, 29):
        repeat(plate, x, 1, z, "checker", .014, -.1, .014, .986, .04, .986, "porphyry" if (x+z)%2 == 0 else "shale")

# 45, 46, 68. Stepped offering tables and five seated figures.
for x, y, z, w, h, d in ((5, 8, 37, 3, 4, 4), (4, 8, 46, 3, 4, 9), (4, 12, 46, 2, 4, 5),
                         (33, 4, 48, 5, 1, 5), (34, 5, 49, 3, 1, 3)):
    repeat(dais, x, y, z, w, h, d)
for x, y, z in ((39, 2, 22), (39, 3, 24), (39, 2, 26), (5, 10, 34), (5, 10, 42)):
    repeat(dais, x, 1 if x == 39 else 8, z, 2, y-1 if x == 39 else 2, 2, False)
    repeat(idol, x, y, z)
repeat(dais, 41, 1, 24, 1, 1, 2, False)
for x, y, z in ((33, 12, 12), (58, 2, 13), (39, 2, 20), (58, 2, 20), (58, 2, 27), (39, 2, 29),
                (4, 12, 32), (43, 2, 34), (58, 2, 34), (43, 4, 40), (4, 12, 45), (29, 4, 57),
                (36, 4, 57), (43, 4, 57)):
    repeat(post, x, y, z)

# 2-7, 18-19, 86-97. Iron webs, spike runs and the two copper handrails.
for x, y, z, turn, n in ((58, 2, 14, 1, 6), (58, 2, 21, 1, 6), (58, 2, 28, 1, 6),
                         (4, 12, 33, 1, 12), (43, 2, 35, 1, 5), (43, 4, 41, 1, 16),
                         (17, 2, 33, 0, 9), (44, 2, 34, 0, 14), (30, 4, 57, 0, 6),
                         (37, 4, 57, 0, 6), (1, 8, 63, 0, 3)):
    repeat(grate, x, y, z, turn, n)
for x, y, z, turn, n in ((40, 2, 20, 0, 8), (40, 2, 29, 0, 8), (47, 2, 21, 1, 8), (33, 17, 2, 1, 10)):
    repeat(grate, x, y, z, turn, n, True)
for x, y, z, turn, reverse in ((16, 8, 28, 0, False), (59, 2, 34, 0, False),
                               (9, 12, 21, 1, False), (9, 12, 24, 1, True), (58, 2, 35, 1, True)):
    repeat(fan, x, y, z, turn, reverse)
for x, y, z, h in ((63, 11, 1, 13), (63, 11, 5, 13), (10, 8, 26, 8), (14, 8, 26, 8),
                   (26, 2, 28, 8), (26, 2, 33, 8), (0, 6, 63, 14), (4, 6, 63, 10)):
    repeat(stanchion, x, y, z, h)
for x, y, z, turn, lengths in ((37, 16, 5, 0, (4, 3, 3, 3, 3, 3, 3, 3)), (37, 16, 5, 1, (5,)),
                              (12, 8, 32, 0, (3,)), (12, 8, 32, 1, (4,)*7),
                              (4, 8, 60, 0, (4, 4)), (4, 8, 60, 1, (3,))):
    for i, length in enumerate(lengths):
        repeat(guard, x+.5, y, z+.5, turn, length, not turn or i > 0)
        x, z = (x, z+length) if turn else (x+length, z)
    if (x, z) in ((62, 5), (37, 10), (15, 32), (12, 60)):
        repeat(guard, x+.5, y, z+.5, 0, 0)

# 17, 24, 25, 70. Two treads per descending cell, level landings between flights.
for x in range(38, 55):
    for offset in (0, .5):
        repeat(plate, x+offset, 1, 13, "drain", .015, -.1, 0, .485, .017, 3, "pit", .006)
for x, y, z, h in ((63, 16, 2, 7), (40, 1, 13, 9), (43, 1, 13, 6), (48, 1, 13, 3)):
    repeat(trestle, x, y, z, h)
for start, top, count in ((38, 12, 4), (44, 8, 4), (50, 4, 3)):
    for i in range(4+count*2):
        height = top-max(0, i-3)*.5
        repeat(plate, start+i*.5, height, 13, "tread", .018, -.16, 0, .482, 0, 3, "sleeper")
for i in range(3):
    repeat(plate, 39, 2+i, 37+i, "step", 0, -.99, .01, 4, 0, .99, "sleeper")

# 50-55, 57, 59, 60, 62-65, 67, 109. Branch endpoints are tangent to the through route.
railway([(28.5, 12, 17), (28.5, 12, 2.5), (2.5, 12, 2.5), (2.5, 12, 18.5), (35.5, 12, 18.5),
         (35.5, 12, 13), (35.5, 16, 9), (35.5, 16, 3.5), (56, 16, 3.5), (64, 24, 3.5)])
railway([(2.5, 12, 10), (2.5, 12, 8.5), (19.5, 12, 8.5), (19.5, 12, 13.5),
         (28.5, 12, 13.5), (28.5, 12, 12)], [(1, 4, 7, 10), (27, 30, 12, 15)])
railway([(28.5, 12, 17), (28.5, 12, 18.5), (27, 12, 18.5)], [(27, 30, 17, 20)])
railway([(11, 12, 18.5), (12.5, 12, 18.5), (12.5, 12, 22), (12.5, 8, 26),
         (12.5, 8, 30.5), (8, 8, 30.5), (4, 12, 30.5), (2.5, 12, 30.5),
         (2.5, 12, 52), (2.5, 8, 56), (2.5, 8, 57.5), (9.5, 8, 57.5),
         (9.5, 8, 30.5), (11, 8, 30.5)], [(11, 14, 17, 20), (8, 11, 29, 32)])
for x, z in ((4, 10), (26, 11), (10, 20)):
    repeat(piston, x, 12, z)

# 23, 41-43. Each shell lights the wall immediately above it.
for x in (36, 42, 48, 54):
    lamp(x, 16, 1, 0)
for x, z in ((41, 22), (42, 24), (41, 26)):
    lamp(x, 1, z, 1)
for x in (33, 37):
    for z in (48, 52):
        repeat(brazier, x, 5, z)
        LAMPS.append(((x+.5, 8.24, z+.5), .19, .36))

bpy.context.view_layer.update()
key = light("SUN", "key", (24, 38, 27), "FFEFDF", 2.1, angle=math.radians(20))
aim(key, (12, 5, 21))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD0A0", 125*k, shadow_soft_size=size)
fill("93B0BC", .75)


def door_leaf():
    with frame(26.5, 2, 29):
        for z in (.03, 1.83):
            plate("stile", -.078, .02, z, .078, 7.73, z+.14, "web", .03)
        for y in (.02, 4.12, 7.48):
            plate("crossbar", -.08, y, .06, .08, y+.27, 1.94, "web", .036)
        for i in range(1, 6):
            rod("bar", (0, 4.25, i/3), (0, 7.62, i/3), .042, "strap")
        plate("leaf", -.055, .15, .12, .055, 4.26, 1.88, "web", .028)
        bead((.068, 3.67, 1), .084, "pit")
        plate("keyhole", .055, 3.23, .95, .09, 3.67, 1.05, "pit")
    return (13568, 512, 14848), (-114, 516, -55, 665)


def spikes():
    with frame(12.85, 9.13, 26.6):
        for i in range(3):
            x = .25+i*.5
            plate("pale", x-.249, 0, -.133, x+.249, 4.94, .133, "rust", .019)
            spike(x, 4.9, 0, 1.3, .105, "web")
            for y in (1, 4.11):
                rings = [[(x+r*math.cos(k*math.pi/6), y+2*r*math.sin(k*math.pi/6), z)
                          for k in range(12)] for r, z in ((.108, .12), (.004, .36))]
                solid("thorn", *rings, "steel", bevel=0)
    return (6528, 2304, 13664), (-338, 242, -286, 361)


def medicine():
    M.update(paper=paint("kraft", "BB8D6F"), ink=paint("ink", "2A212B"), cross=paint("cross", "98180D"))
    with frame(3120/512, 12, 19760/512):
        plate("box", -.5, 0, -.5, .5, 2, .5, "paper")
        plate("fold", -.5, 1.998, -.006, .5, 2.007, .006, "ink", 0)
        for w, d in ((.225, .063), (.063, .225)):
            plate("cross", -w, 2.008, -d, w, 2.017, d, "cross", 0)
        for i in range(3):
            x = -.45+i*.31
            plate("stamp", x, .09, .5, x+.25, .6, .506, "ink", 0)
            rod("mark", (x+.06, .22, .51), (x+.19, .22+i*.12, .51), .018, "paper")
        for s in (-1, 1):
            rod("monogram", (.51, .38, .04*s), (.51, 1.7, .04*s), .021, "ink")
            for y in (.72, 1.36):
                hose([(.51, y+.32*math.cos(t), s*(.04+.34*math.sin(t))) for t in
                      [i*math.pi/16 for i in range(17)]], .021, "ink")
    return (3120, 3072, 19760), (-808, 311, -751, 373)


def mushrooms(n):
    M.update(cap=paint("cap", "67391C", .42, bump=.41), stem=paint("stem", "DBB887"))
    at, window, group = {
        177: ((2816, 3072, 27392), (-1167, 509, -1137, 537), [(.08, -.08, .22), (-.12, .13, .14)]),
        178: ((2416, 4096, 23936), (-1028, 353, -996, 393), [(-.22, -.26, .21), (.08, .1, .2), (.09, .39, .13)]),
        176: ((2640, 4096, 25344), (-1080, 391, -1048, 428), [(-.13, -.15, .22), (.19, .13, .2), (-.18, .16, .13)])
    }[n]
    with frame(at[0]/512, at[1]/256, at[2]/512):
        for x, z, r in group:
            lift = .46 if n == 176 and x < 0 and z < 0 else .19 if n == 178 and x < 0 else 0
            lathe("stem", (x, z), [(r*.38, 0), (r*.24, r), (r*.37, 2.35*r+lift)], "stem", 20)
            lathe("cap", (x, z), smooth_profile([(q*r, h*r+lift) for q, h in
                  ((0, 2), (1, 2), (.88, 2.63), (.5, 3), (0, 3.16))], 4), "cap", 24)
    return at, window


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = mushrooms(a.sprite) if a.sprite in (176, 177, 178) else {108: medicine, 139: spikes, 332: door_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (139, 332) and o.type != "LIGHT":
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. All scrolls, tile borders and parcel markings are geometry.
