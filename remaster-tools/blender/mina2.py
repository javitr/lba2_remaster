"""Room 10, the great mine. Blender -- --out DIR [--grm 0, after the fall of rocks] [--sprite N] [--light]."""
import math
import random
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, frame, lathe, paint, rod, scene, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from cave_parts import sweep
from mine_parts import (bank, brazier, dais, fan, frieze, grate, guard, idol, lamp,
                        panel, piston, post, railway, repeat, spike, stalactites, stanchion, trestle, trim)

WINDOW = (-1536, -320, 1552, 1544)
a = options()
FALLEN = a.grm == 0
random.seed(10)
sin, cos, pi = math.sin, math.cos, math.pi
M.update(silver=paint("silver", "9CC7CB", .29, .61, .14, coat=.35, dirt=.18),
         relief=paint("relief", "D6E6E0", .24, .69, .08, coat=.4),
         timber=wood("timber", "38200D", "64401B", "AA763B"),
         stripe=paint("stripe", "D9A450", .62, bump=.45, dirt=.45))


# 8, 11-15, 75. Cut out the two shafts and keep the lower track under the east landing.
for x, y, z, end, far in (
        (1, 15, 1, 30, 4), (1, 15, 4, 11, 6), (6, 15, 6, 11, 8), (11, 15, 4, 12, 5),
        (1, 13, 7, 6, 39), (1, 13, 39, 8, 44), (12, 9, 5, 30, 9),
        (7, 9, 9, 30, 18), (7, 9, 18, 9, 22), (19, 9, 18, 30, 22),
        (7, 9, 22, 30, 29), (20, 9, 29, 30, 30), (19, 9, 30, 40, 35),
        (35, 9, 27, 40, 30), (20, 9, 35, 34, 39), (17, 9, 39, 34, 40),
        (9, 9, 39, 14, 40), (9, 9, 40, 34, 41), (9, 9, 41, 40, 44),
        (22, 9, 44, 40, 51), (1, 9, 52, 15, 62), (0, 9, 55, 1, 60),
        (35, 5, 10, 47, 15), (36, 5, 15, 47, 16), (36, 5, 16, 56, 20),
        (35, 5, 20, 56, 26), (41, 5, 26, 56, 36), (35, 5, 36, 56, 41),
        (41, 5, 41, 56, 43), (51, 9, 1, 63, 10), (47, 9, 10, 63, 15),
        (60, 1, 12, 63, 16), (57, 1, 16, 63, 44), (41, 9, 44, 63, 52),
        (36, 9, 52, 63, 63), (32, 1, 1, 33, 6), (18, 9, 18, 19, 20),
        (19, 9, 38, 20, 39), (50, 9, 1, 51, 2), (9, 9, 18, 10, 19)):
    repeat(plate, x, y, z, "bedrock", 0, -1, 0, end-x, 0, far-z, "shale", .008)

# The floor runs on behind the ragged edge of the west shaft.
for u, v, w, d in ((9, 18, 10, .55), (9, 18, .55, 5)):
    repeat(plate, u, 9, v, "lip", 0, -1, 0, w, 0, d, "shale", .008)

# 31-36, 73-74, 77-81. Ribs below the ledges, the outer cut and isolated rock teeth.
for bounds in (
        (0, 15, 0, 30, 6, 1), (0, 15, 1, 1, 6, 6), (0, 13, 7, 1, 6, 38),
        (1, 13, 6, 5, 2, 1), (31, 3, 0, 1, 6, 6), (32, 1, 0, 1, 6, 7),
        (50, 9, 0, 13, 6, 1), (30, 7, 5, 1, 2, 24), (10, 7, 18, 9, 2, 1),
        (9, 7, 18, 1, 2, 5), (18, 9, 11, 1, 6, 7), (19, 9, 23, 1, 6, 6),
        (7, 3, 30, 9, 6, 1), (7, 3, 31, 1, 6, 6), (1, 7, 44, 22, 2, 1),
        (0, 9, 51, 3, 6, 1), (0, 9, 52, 1, 6, 3), (0, 9, 60, 1, 6, 3),
        (0, 0, 63, 17, 6, 1), (16, 0, 52, 1, 6, 11), (17, 0, 52, 19, 6, 1)):
    bank(*bounds)
for x, y, z, h in ((1, 13, 7, 9), (1, 9, 44, 13), (63, 9, 1, 6),
                   (1, 9, 52, 6), (1, 9, 55, 6), (1, 9, 60, 6), (1, 9, 62, 6)):
    repeat(bank, x, y, z, 0, 0, 0, 1, h, 1)
for x, z, h in ((50, 1, 6), (20, 8, 6), (20, 12, 6), (12, 13, 6), (22, 13, 4)):
    repeat(bank, x-.88, 9, z-.88, 0, 0, 0, 1.76, h, 1.76)
for x, y, z in ((21, 9, 5), (5, 15, 6), (24, 9, 13), (27, 9, 24), (24, 9, 30)):
    repeat(bank, x+.12, y, z+.2, 0, 0, 0, 1.76, 1.93, 1.59)
def rubble(x, y, z):
    for u, v, r in ((.1, .5, .84), (.9, .2, .92), (.7, 1, .65)):
        bank(x+u, y, z+v, r, r*.86, r)


rubble(21, 9, 7)
if FALLEN:      # those on the rails go down between the sleepers
    for x, y, z in ((9, 9, 17), (23, 9, 18), (18, 9.7, 19), (21, 9, 24), (12, 9, 22), (14, 9, 23)):
        repeat(bank, x+.12, y, z+.2, 0, 0, 0, 1.76, 1.93, 1.59)
    for x, y, z in ((14, 9, 17), (10, 9, 22), (14, 9, 22), (21, 9.7, 21), (20, 9, 24)):
        rubble(x, y, z)
for x, y, z in ((51, 9, 1), (23, 9, 5), (7, 9, 9), (1, 13, 40), (41, 9, 44)):
    repeat(stalactites, x, y, z)  # 30, the five pairs of white cocoons

# 9-10, 21-22, 26-29, 39, 103. The volutes sit between pairs of chevrons.
frieze(12, 9, 4, 18, 0, (3, 9, 15))
frieze(6, 8, 9, 29, 1, (3, 9, 15, 21))
frieze(3, 10, 51, 12, 0, ())
frieze(16, 4, 51, 20, 0, ())
frieze(35, 5, 35, 5, 0, ())
frieze(40, 5, 26, 9, 1, ())

# 37-38, 71, 82, 101-102. A run is split at the vertical courses.
for x, y, z, length, h, turn, count in (
        (7, 9, 8, 5, 5, 0, 1), (11, 9, 5, 3, 5, 1, 1), (30, 8, 0, 5, 7, 1, 1),
        (59, 9, 1, 4, 4, 0, 1), (63, 0, 0, 3, 8, 1, 5), (59, 1, 12, 3, 6, 1, 1),
        (34, 5, 9, 3, 4, 0, 4), (46, 5, 9, 1, 4, 0, 1), (34, 5, 10, 3.2, 4, 1, 5),
        (35, 5, 15, 3, 3, 1, 1), (35, 5, 18, 3, 4, 1, 1), (47, 5, 15, 2.5, 3, 0, 2),
        (55, 5, 15, 2, 3, 0, 1), (57, 1, 15, 2, 8, 0, 1), (56, 1, 16, 3, 5, 1, 9),
        (41, 5, 28, 6, 3, 1, 1), (42, 5, 28, 6, 3, 1, 1),
        (18, 9, 29, 3, 4, 1, 3), (19, 9, 34, 4, 3, 1, 1), (6, 9, 38, 3.25, 4, 0, 4),
        (14, 9, 39, 3, 3, 0, 1), (8, 9, 39, 5, 3, 1, 1), (1, 9, 44, 4, 3, 0, 2),
        (34, 5, 36, 1, 3, 1, 1), (34, 5, 37, 3, 4, 1, 1), (34, 5, 40, 1, 3, 1, 1),
        (40, 5, 41, 2, 3, 1, 1), (15, 5, 52, 11/3, 3, 1, 3),
        (0, 5, 62, 4, 3, 0, 4), (36, 0, 63, 3, 8, 0, 9), (63, 0, 45, 3, 8, 1, 6)):
    for i in range(count):
        repeat(panel, x if turn else x+i*length, y, z+i*length if turn else z, length, h, turn)
for z, d in ((15, 3), (22, 5), (30, 2), (36, 4)):
    repeat(panel, 1, 13, z, d, 3, 1)
    repeat(trim, 1, 16, z, 1, 1, d)

# 83-84, 104-107. Flat coping under each railing, including the two gate lintels.
for x, y, z, w, d in (
        (12, 14, 4, 18, 1), (11, 14, 5, 1, 3), (6, 14, 8, 6, 1), (6, 13, 9, 1, 29),
        (6, 13, 38, 13, 1), (18, 13, 29, 1, 9), (19, 12, 34, 1, 4), (14, 12, 39, 3, 1),
        (8, 12, 39, 1, 5), (1, 12, 44, 8, 1), (7, 8, 29, 13, 1), (6, 8, 30, 1, 8),
        (3, 15, 51, 12, 1), (3, 9, 51, 38, 1), (0, 8, 62, 16, 1), (15, 8, 52, 1, 10),
        (34, 9, 9, 16, 1), (50, 9, 2, 1, 8), (34, 9, 10, 1, 16), (35, 8, 15, 1, 3),
        (35, 9, 18, 1, 3), (39, 5, 15, 8, 1), (47, 8, 15, 5, 1), (55, 8, 15, 2, 1),
        (59, 8, 15, 5, 1), (63, 8, 0, 1, 15), (63, 0, 15, 1, 29), (56, 6, 16, 1, 27),
        (50, 5, 16, 1, 4), (40, 5, 20, 5, 1), (49, 5, 26, 1, 10), (30, 10, 29, 5, 1),
        (34, 10, 26, 1, 3), (35, 10, 26, 5, 1), (40, 10, 26, 1, 10), (35, 10, 35, 5, 1),
        (34, 8, 35, 1, 2), (34, 8, 40, 1, 1), (40, 8, 41, 1, 2), (40, 9, 43, 17, 1),
        (40, 9, 44, 1, 7), (63, 8, 44, 1, 20), (36, 8, 63, 27, 1), (63, 0, 63, 1, 1)):
    repeat(trim, x, y, z, w, 1, d)
for x, z, w, d in ((30, 29, 5, 1), (34, 26, 1, 3), (35, 26, 5, 1)):
    repeat(plate, x, 9, z, "parapet", 0, 0, 0, w, 1, d, "porphyry")

# 20, 44-45, 47-48. Scuffed flagstones with broken corners and four inset wheels.
def flag(w, d, mat):
    edge = [(0, .08), (.06, 0), (w, 0), (w, d-.28), (w-.17, d-.21), (w-.27, d), (0, d)]
    solid("flag", *[[(x, y, z) for x, z in edge] for y in (-.08, .016)], mat, bevel=.009, carve=False)


def mosaic(wheel):
    for i, mat in enumerate(("edge", "shale", "carving", "edge", "porphyry")):
        s = .095*i
        plate("inlay", s, -.07, s, 3-s, .012+i*.004, 3-s, mat, .006)
    if wheel:
        for i in range(12):
            t = i*pi/6
            rod("spoke", (1.5+.25*cos(t), .04, 1.5+.25*sin(t)),
                (1.5+.87*cos(t+.28), .04, 1.5+.87*sin(t+.28)), .055, "carving")
        for r in (.27, .83, .98):
            lathe("rim", (1.5, 1.5), [(r-.055, .03), (r, .09), (r+.055, .03)], "carving", 48)


for x, z, w, d in ((13, 5, 3, 3), (23, 8, 2, 3), (23, 11, 3, 2), (13, 13, 3, 3),
                   (7, 14, 1, 2), (7, 19, 1, 3), (7, 22, 2, 3), (20, 35, 3, 3),
                   (20, 38, 3, 3), (30, 47, 3, 3), (49, 51, 5, 5)):
    repeat(flag, x, 9, z, w, d, "porphyry")
for x, z, w, d in ((12, 7, 2, 3), (21, 7, 3, 3), (25, 8, 3, 3), (10, 12, 3, 1),
                   (7, 13, 3, 3), (7, 16, 3, 3), (10, 16, 3, 2), (8, 19, 1, 3),
                   (8, 22, 2, 3), (9, 18, 1, 1), (9, 25, 1, 1), (16, 17, 1, 1),
                   (13, 41, 1, 1), (30, 40, 3, 3), (26, 44, 3, 3), (26, 47, 3, 3)):
    repeat(flag, x, 9.02, z, w, d, "worn")
for x, z in ((25, 21), (10, 25), (24, 35), (33, 44)):
    repeat(mosaic, x, 9, z, True)
repeat(mosaic, 56, 9, 6, False)
for x, z, w, d in ((10, 13, 3, 3), (13, 16, 3, 2), (7, 25, 2, 2), (22, 41, 3, 3)):
    for i, m in enumerate(("carving", "edge", "shale", "worn")):
        s = .12*i
        repeat(plate, x, 9, z, "border", s, -.1, s, w-s, .02+i*.006, d-s, m, .006)
repeat(dais, 41, 8, 28, 2, 1, 6, False)
repeat(flag, 41, 9, 28, 2, 6, "porphyry")
repeat(dais, 50, 9, 52, 3, 1, 3)

# 1-7, 16, 18-19, 46. Ironwork on the cut edges and below the ramp.
for x, y, z, turn, n in (
        (50, 10, 3, 1, 6), (11, 15, 5, 1, 3), (56, 7, 16, 1, 3), (56, 7, 40, 1, 3),
        (40, 10, 44, 1, 7), (12, 15, 4, 0, 18), (7, 15, 8, 0, 4), (44, 10, 9, 0, 6),
        (40, 6, 15, 0, 6), (41, 6, 20, 0, 3), (24, 9, 29, 0, 6), (41, 10, 43, 0, 15),
        (16, 10, 51, 0, 24)):
    repeat(grate, x, y, z, turn, n)
for x, y, z, turn, n in (
        (47, 9, 15, 0, 4), (35, 11, 26, 0, 5), (31, 11, 29, 0, 4), (36, 11, 35, 0, 4),
        (7, 14, 38, 0, 11), (34, 10, 13, 1, 10), (50, 6, 16, 1, 4), (56, 7, 22, 1, 15),
        (34, 11, 27, 1, 2), (40, 11, 27, 1, 8), (49, 6, 27, 1, 8), (18, 14, 29, 1, 9)):
    repeat(grate, x, y, z, turn, n, True)
for x, y, z, rev in ((41, 10, 9, True), (35, 10, 9, False), (3, 16, 51, True),
                     (6, 16, 51, False), (9, 16, 51, True), (12, 16, 51, False)):
    repeat(fan, x, y, z, 0, rev)
for z in range(9, 39, 3):
    repeat(fan, 6, 14, z, 1, z%6 == 3)
for x, y, z, rev in ((56, 9, 12, True), (60, 9, 12, True), (34, 10, 23, True), (56, 7, 37, True),
                     (34, 10, 10, False), (56, 7, 19, False)):
    repeat(fan, x, y, z, 1, rev)
for x, y, z, h in (
        (30, 15, 0, 8), (30, 15, 4, 8), (1, 15, 6, 8), (5, 15, 6, 8), (56, 9, 15, 8),
        (59, 1, 15, 7), (60, 9, 15, 8), (63, 1, 15, 7), (19, 9, 29, 9), (23, 9, 29, 9),
        (40, 5, 36, 8), (40, 5, 40, 8), (8, 13, 39, 8), (8, 13, 43, 8), (56, 5, 43, 4),
        (15, 10, 51, 7), (0, 9, 55, 8), (0, 9, 59, 8)):
    repeat(stanchion, x, y, z, h)
for z, h in ((17, 6), (21, 2), (40, 4)):
    with frame(57, 1, z, 1, 1):
        trestle(h)
for x, y, z in (
        (50, 10, 2), (11, 15, 4), (6, 15, 8), (11, 15, 8), (34, 10, 9), (50, 10, 9),
        (39, 6, 15), (46, 6, 15), (40, 6, 20), (44, 6, 20), (34, 11, 26), (49, 6, 26),
        (30, 11, 29), (49, 6, 35), (18, 14, 38), (40, 10, 43), (56, 10, 43), (63, 1, 44),
        (40, 10, 51), (2, 9, 52), (2, 9, 62), (63, 1, 63)):
    repeat(post, x, y, z)

# 86-97. Share the standard at every corner.
standards = set()
for x, y, z, turn, spans in (
        (63, 9, 2, 1, (4, 5, 4)), (30, 9, 5, 1, (3, 3, 3, 3, 3, 5, 3)), (61, 9, 15, 0, (2,)),
        (9, 9, 18, 0, (2,)*4), (9, 9, 18, 1, (2, 2)), (9, 9, 22, 0, (2,)*5), (7, 9, 29, 0, (3, 3, 3, 2)),
        (35, 9, 41, 0, (5,)), (40, 9, 41, 1, (1,)), (9, 9, 44, 0, (3, 3, 3, 4)),
        (60, 9, 44, 0, (3,)), (2, 13, 44, 0, (3, 3)), (22, 9, 44, 1, (3, 3)),
        (63, 9, 44, 1, (4, 3, 3, 3, 3, 3)), (15, 9, 52, 1, (3,)), (36, 9, 52, 1, (3,)),
        (15, 9, 55, 0, (3,)*7), (15, 9, 58, 0, (3,)*7), (15, 9, 58, 1, (2, 2)),
        (36, 9, 58, 1, (2, 3)), (3, 9, 62, 0, (3,)*4), (36, 9, 63, 0, (3,)*9)):
    if FALLEN and x == 9 and z in (18, 22):      # the rail round the west shaft
        continue
    for span in spans:
        standards.add((x, y, z))
        repeat(guard, x+.5, y, z+.5, turn, span, False)
        x, z = (x, z+span) if turn else (x+span, z)
    standards.add((x, y, z))
for x, y, z in sorted(standards):
    repeat(guard, x+.5, y, z+.5, 0, 0)

# 70. Two boards per brick. Bolts follow the two stringers on the long span.
def board(length, variant):
    end = .48-.007*variant
    plate("plank", .015, -.19, 0, end, 0, length, "sleeper", .014)
    for z in (.52, length-.52):
        bead((.24+.012*variant, -.005, z), .039, "strap", .4)


for i in range(40):
    repeat(board, 16+i*.5, 9, 55, 4, i%3)
for z in (55.52, 58.48):
    repeat(plate, 16, 9, z, "stringer", 0, -.54, -.09, 20, -.18, .09, "sleeper")
for i in range(8):
    repeat(board, 37+i*.5, 10, 52, 11, i%3)
for z in (56, 57):
    for i in range(2):
        repeat(plate, 36+i*.5, 9, z, "step", .012, -.18, 0, .49, .5+i*.5, 1, "sleeper")
for x, y, z, w, d in ((52, 5, 16, 3, 4), (57, 1, 16, 3, 8), (57, 1, 36, 3, 8),
                      (43, 5, 11, 4, 3), (35, 5, 37, 4, 3), (9, 9, 40, 4, 3)):
    for i in range(2*max(w, d)):
        u, v = (0, i*.5) if w == 3 else (i*.5, 0)
        repeat(plate, x+u, y, z+v, "drain", 0, -.08, 0, 3 if w == 3 else .47,
               .018, .47 if w == 3 else 3, "pit", .006)


# 72. Splayed feet, buffer pads and splintered, hazard-striped crosspieces.
def buffer():
    for x in (.46, 2.54):
        for z in (.1, 1.89):
            solid("leg", *[[(u, 0, z-.087), (u, 0, z+.087), (u, 3.27, 1.09), (u, 3.27, .91)]
                            for u in (x-.087, x+.087)], "timber", 2, .015, carve=False)
    for z in (.24, 1.7):
        plate("stop", .42, .42, z, 2.58, 1.13, z+.14, "sleeper")
    for x in (.8, 2.2):
        rod("pad", (x, .8, .25), (x, .8, .09), .24, "strap")
    for y in (2.65, 6.1):
        outline = [(.15, y), (2.91, y), (2.8, y+.22), (2.96, y+.32), (2.82, y+.36),
                   (2.93, y+.78), (.11, y+.78), (.2, y+.54), (.06, y+.34)]
        solid("split_beam", *[[(u, h, z) for u, h in outline] for z in (.88, 1.11)],
              "timber", bevel=.013, carve=False)
        for i in range(4):
            u = .23+.66*i
            solid("warning", *[[(u, y+.76, z), (u+.3, y+.76, z), (u+.62, y+.02, z),
                                (u+.32, y+.02, z)] for z in (1.107, 1.12)], "stripe", bevel=.004)
    for s in (-1, 1):
        x, z = 1.5-s, 1.13 if s == 1 else .68
        solid("cross", *[[(u, h, v) for u, h in ((x-.2, 2.62), (x+.2, 2.62),
              (x+2*s+.2, 6.88), (x+2*s-.2, 6.88))] for v in (z, z+.18)], "timber", bevel=.021)
        for h in (3, 6.5):
            bead((x+s*(h-2.62)/2.13, h, 1.32), .075, "steel")
    bead((1.5, 4.75, 1.32), .1, "web")


for x, z in ((26, 5), (36, 27)) + (((20, 28),) if FALLEN else ()):
    repeat(buffer, x, 9, z)

# 50-55, 57-59, 61, 63-67. Tangent points on the straight route delimit each switch.
# High gallery, central loop and the two buffer stops. The last descending
# cell at x=45 is clipped at the bottom of the grid. The isolated remnants
# of 51 at (47,26) and 52 at (23,52) have no connecting rail in the picture.
railway([(46, 0, 2.5), (31, 15, 2.5), (3.5, 15, 2.5), (3.5, 15, 7), (3.5, 13, 9),
         (3.5, 13, 41.5), (9, 13, 41.5), (13, 9, 41.5), (25.5, 9, 41.5),
         (25.5, 9, 47.5), (31.5, 9, 47.5), (31.5, 9, 32.5), (37.5, 9, 32.5), (37.5, 9, 29)])
if FALLEN:
    railway([(23, 9, 41.5), (21.5, 9, 41.5), (21.5, 9, 30)], [(20, 23, 40, 43)])
    railway([(21.5, 9, 28), (21.5, 9, 26)])
    railway([(21.5, 9, 24), (21.5, 9, 16.5), (27.5, 9, 16.5), (27.5, 9, 7)])
else:
    railway([(23, 9, 41.5), (21.5, 9, 41.5), (21.5, 9, 16.5), (27.5, 9, 16.5),
             (27.5, 9, 7)], [(20, 23, 40, 43)])
railway([(10, 0, 20.5), (19, 9, 20.5), (21.5, 9, 20.5), (21.5, 9, 22)], [(20, 23, 19, 22)])

# East maze, across the diagonal view of the shaft.
railway([(31.5, 9, 40), (31.5, 9, 38.5), (35, 9, 38.5), (39, 5, 38.5),
         (53.5, 5, 38.5), (53.5, 5, 20), (53.5, 9, 16), (53.5, 9, 3.5),
         (61.5, 9, 3.5), (61.5, 9, 10.5), (58.5, 9, 10.5), (58.5, 9, 16),
         (58.5, 1, 24), (58.5, 1, 36), (58.5, 9, 44)], [(30, 33, 37, 40)])
railway([(58.5, 9, 44), (58.5, 9, 60.5),
         (41.5, 9, 60.5), (41.5, 9, 53.5), (44.5, 9, 53.5), (44.5, 9, 46.5), (46, 9, 46.5)])
railway([(46, 9, 46.5), (58.5, 9, 46.5), (58.5, 9, 48)], [(57, 60, 45, 48)])
railway([(61.5, 1, 12), (61.5, 1, 29.5), (58.5, 1, 29.5), (58.5, 1, 31)], [(57, 60, 28, 31)])
railway([(43, 5, 38.5), (44.5, 5, 38.5), (44.5, 5, 23.5), (37.5, 5, 23.5),
         (37.5, 5, 12.5), (43, 5, 12.5), (47, 9, 12.5), (53.5, 9, 12.5),
         (53.5, 9, 14)], [(43, 46, 37, 40), (52, 55, 11, 14)])
railway([(37.5, 5, 16), (37.5, 5, 17.5), (47.5, 5, 17.5), (47.5, 5, 22.5),
         (53.5, 5, 22.5), (53.5, 5, 24)], [(36, 39, 16, 19), (52, 55, 21, 24)])
for x, y, z in ((57, 9, 7), (19, 9, 18), (51, 5, 24), (33, 9, 36), (23, 9, 39)):
    repeat(piston, x, y, z)

# 68-69. Two facing into the gallery, one facing down the cross passage.
for z in (54, 59):
    repeat(idol, 2, 9, z)
with frame(26, 9, 31, -1, 2, 2):
    idol()


# 49. Silver votive figure. The trailing hem and the knot behind the head
# lean back while the face and both shoes point towards the near wall.
def robe():
    rings = []
    for r, h in smooth_profile([(.68, .47), (.69, .58), (.58, 1.03), (.49, 1.83),
                                (.44, 2.71), (.5, 3.78), (.36, 4.52), (.16, 4.84)], 6):
        row = []
        for i in range(64):
            t = i*pi/32
            fold = max(0, 1-h/3)*(.046*cos(7*t)+.018*sin(11*t))
            row.append(((r+fold)*cos(t), h+.055*sin(3*t), (r+fold)*sin(t)-.21*max(0, 2-h)))
        rings.append(row)
    sweep("robe", rings, "silver")
    for s in (-1, 1):
        x = s*.42
        sweep("slipper", [[(x+r*cos(t), .24+1.04*r*sin(t), z) for t in
              [i*pi/12 for i in range(24)]] for z, r in ((-.23, .12), (.13, .22), (.53, .2), (.74, .04))], "relief")
        sweep("sleeve", [[(s*u+r*cos(t), h, .07+r*sin(t)) for t in
              [i*pi/16 for i in range(32)]] for u, h, r in ((.51, 2.73, .22), (.51, 2.83, .235),
              (.46, 3.74, .204), (.34, 4.32, .19), (.25, 4.54, .12))], "silver")
        bead((s*.52, 2.64, .13), .151, "relief", 1.19)
        hose([(s*.24, 4.57, .215), (s*.19, 4.26, .44), (0, 3.95, .53)], .032, "relief")
    bead((0, 3.89, .53), .092, "relief")
    lathe("neck", (0, 0), [(.18, 4.55), (.14, 4.95), (.22, 5.34)], "silver", 28)
    bead((0, 5.76, 0), .54, "silver", 1.07)
    bead((0, 5.65, .49), .133, "relief")
    for s in (-1, 1):
        bead((s*.26, 5.98, .433), .147, "relief", 1.12)
        bead((s*.28, 5.99, .56), .061, "carving")
        bead((s*.48, 5.77, -.03), .118, "silver", 1.27)
    hose([(.135*cos(t), 5.39-.052*sin(t), .497) for t in [i*pi/12 for i in range(13)]], .017, "carving")
    sweep("topknot", [[(r*cos(t), h+2*r*sin(t), z) for t in [i*pi/16 for i in range(32)]]
          for z, h, r in ((-.28, 6.26, .19), (-.48, 6.36, .14), (-.69, 6.32, .215),
                          (-.92, 6.16, .247), (-1.05, 5.93, .12), (-1.08, 5.74, .02))], "silver")


with frame(51.5, 10, 53.1):
    robe()

# 23, 41, 43. The light beside the first switch has no plume of sparks.
for x, y, z in ((1, 15, 1), (51, 9, 15), (24, 9, 19), (40, 11, 26), (35, 11, 35),
                (40, 11, 35), (49, 9, 51), (53, 9, 51), (49, 9, 55), (53, 9, 55)):
    if FALLEN and (x, z) == (24, 19):      # under a rock
        continue
    if (x, z) == (24, 19):
        before = set(scene.objects)
        with frame(x, y, z):
            brazier()
        for obj in set(scene.objects)-before:
            if obj.data.materials[0] == M["spark"]:
                obj.hide_render = True
    else:
        repeat(brazier, x, y, z)
    LAMPS.append(((x+.5, y+3.24, z+.5), .19, .36))
for x in (5, 11):
    lamp(x, 10, 52, 0)

bpy.context.view_layer.update()
key = light("SUN", "key", (24, 38, 27), "FFEFDF", 1.9, angle=math.radians(20))
aim(key, (12, 5, 21))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD0A0", 125*k, shadow_soft_size=size)
fill("93B0BC", .65)


# Sprite anchors are in world units. The sliding spikes hang below their anchor.
def spikes(n):
    at, window = {
        139: ((10240, 2560, 15104), (-232, 440, -180, 559)),
        140: ((4640, 3584, 20720), (-758, 380, -708, 498)),
    }[n]
    # The second picture extends up the z axis from its far end.
    ox, oy, oz, turn = (.12, -7, -1.5, -1) if n == 140 else (0, -6.1, 0, 0)
    with frame(at[0]/512+ox, at[1]/256+oy, at[2]/512+oz, turn, 1.5, 0):
        for i in range(3):
            x = .25+i*.5
            plate("pale", x-.248, .04, -.12, x+.248, 4.96, .12, "rust", .019)
            spike(x, 4.93, 0, 1.28, .101, "web")
            for y in (1, 4.11):
                side = 1 if n == 139 else -1
                rings = [[(x+r*cos(k*pi/6), y+2*r*sin(k*pi/6), side*z) for k in range(12)]
                         for r, z in ((.108, .117), (.004, .34))]
                solid("thorn", *rings, "steel", bevel=0)
    return at, window


def door_leaf(n):
    at, window = {
        325: ((30720, 512, 7936), (1064, 775, 1113, 898)),
        326: ((31488, 512, 7936), (1100, 780, 1149, 917)),
        327: ((15872, 4096, 1536), (628, 53, 677, 190)),
        328: ((15872, 4096, 768), (665, 50, 713, 173)),
    }[n]
    M.update(port=paint("port", "245169", .21, .22, coat=.65),
             rim=paint("rim", "C89A57", .35, .63, dirt=.29))
    # Work in the same increasing direction as the actor box on both walls.
    def point(u, h, depth):
        return (u, h, depth) if n < 327 else (depth, h, u)

    def arch(u):
        t = 1.5-u if n in (325, 328) else u
        return 4.52+2.84*math.sqrt(max(0, 1-(t/1.5)**2))

    with frame(at[0]/512, at[1]/256, at[2]/512):
        for i in range(5):
            lo, hi = i*.3, (i+1)*.3
            outline = [(lo, .04), (hi, .04)] + [(u, arch(u)) for u in [hi-j*.05 for j in range(7)]]
            solid("oak", *[[point(u, h, v) for u, h in outline] for v in (-.086, .086)],
                  "sleeper" if i%2 else "timber", 2, .014, carve=False)
        for h in (.75, 4.1):
            rod("strap", point(.08, h, -.095), point(1.42, h, -.095), .05, "strap")
        def circle(r, v):
            return [point(.75+r*cos(t), 5.21+2*r*sin(t), v) for t in [j*pi/24 for j in range(48)]]
        solid("glass", circle(.386, .084), circle(.386, .146), "port", bevel=.009)
        for r, v, size in ((.412, .124, .056), (.359, .156, .018)):
            loop = circle(r, v)
            hose(loop+loop[:1], size, "rim")
        for p in circle(.415, .18)[::6]:
            bead(p, .023, "rim")
    return at, window


def mushrooms(n):
    at, window, group = {
        179: ((21648, 2304, 16320), (238, 737, 262, 762), [(0, 0, .224, .19)]),
        177: ((21248, 2304, 14848), (285, 692, 315, 720), [(.08, -.08, .22, 0), (-.12, .13, .14, 0)]),
        178: ((704, 4352, 19712), (-910, 199, -878, 239),
              [(-.22, -.26, .21, .19), (.08, .1, .2, 0), (.09, .39, .13, 0)]),
    }[n]
    M.update(cap=paint("cap", "67391C", .42, bump=.41), stem=paint("stem", "DBB887"))
    with frame(at[0]/512, at[1]/256, at[2]/512):
        for x, z, r, lift in group:
            lathe("stem", (x, z), [(r*.38, 0), (r*.24, r), (r*.37, 2.35*r+lift)], "stem", 20)
            lathe("cap", (x, z), smooth_profile([(q*r, h*r+lift) for q, h in
                  ((0, 2), (1, 2), (.88, 2.63), (.5, 3), (0, 3.16))], 4), "cap", 24)
    return at, window


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    build = spikes if a.sprite in (139, 140) else mushrooms if a.sprite in (177, 178, 179) else door_leaf
    at, window = build(a.sprite)
    for o in room:
        o.visible_camera = False
        if build != mushrooms and o.type != "LIGHT":
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. The floor wheels, warning bands and portholes are geometry.
