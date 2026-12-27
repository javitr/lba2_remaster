"""Room 12. Mine landing ground and camp. Blender -- --out DIR [--sprite N]."""
import random
import sys
from math import cos, sin, pi, tau, sqrt
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, frame, glow, lathe, paint, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import bead, drum, hose, plate
from mine_parts import bank, fan, frieze, grate, idol, lamp, panel, post, repeat, spike, stanchion, trim

WINDOW = (-1136, -368, 1552, 1520)
a = options()
random.seed(12)
M.update(
    deck=paint("deck", "62858B", .44, .32, .22, dirt=.22),
    rim=paint("rim", "B4A499", .39, .38, .32, dirt=.28),
    punch=paint("punch", "766D6B", .49, .36), inset=paint("inset", "4FA5A6", .3, .25),
    signal=paint("signal", "DB5634", .59, dirt=.12), rubber=paint("rubber", "1A1921", .58),
    caution=paint("caution", "FFD88B", .44, dirt=.13), ochre=paint("ochre", "B08034", .65),
    lens=glow("lens", "3FC4DE", .8), cyan=glow("cyan", "2F9C9E", .3),
    enamel=paint("enamel", "85B5BC", .32, .18, coat=.35),
    canvas=paint("canvas", "C9B6A9", .87, bump=.55, dirt=.14),
    linen=paint("linen", "A49184", .83, bump=.4), frame_iron=paint("frame_iron", "635B58", .42, .53),
    plank=wood("plank", "32292B", "594A49", "83706A"), crate_edge=paint("crate_edge", "795E55", .58, .24),
    water=paint("water", "50767D", .26, .21, .45, coat=.45), ember=glow("ember", "FF8032", 1.4), pearl=glow("pearl", "7FD6E6", 1.25))

# 8, 13-15, 20, 121-125. Separate floors above and below the lift shaft.
for x, y, z, end, far in (
        (0, 18, 0, 1, 1), (44, 18, 0, 45, 1), (62, 18, 0, 63, 1),
        (0, 18, 1, 6, 2), (0, 18, 2, 1, 7), (1, 18, 6, 5, 7), (5, 18, 2, 6, 7),
        (6, 18, 3, 7, 7), (7, 18, 4, 19, 7), (39, 18, 4, 44, 7), (42, 18, 7, 44, 14),
        (44, 18, 3, 45, 14), (45, 18, 1, 63, 14), (2, 6, 3, 5, 6), (5, 6, 2, 20, 7),
        (6, 6, 1, 8, 2), (9, 6, 1, 12, 2), (17, 6, 1, 20, 2), (43, 5, 31, 45, 34), (43, 5, 34, 44, 35),
        (31, 3, 45, 35, 46), (35, 3, 48, 37, 49), (30, 3, 50, 31, 51), (36, 3, 60, 37, 62),
        (2, 3, 8, 5, 12), (5, 3, 10, 6, 12), (2, 3, 12, 3, 14), (2, 3, 25, 6, 32),
        (6, 3, 26, 8, 27), (6, 3, 27, 7, 33), (9, 3, 27, 23, 28), (7, 3, 28, 22, 30),
        (7, 3, 30, 8, 51), (6, 3, 36, 7, 40), (6, 3, 42, 7, 46), (24, 3, 28, 25, 47),
        (25, 3, 45, 27, 47), (27, 3, 46, 37, 47), (35, 3, 44, 37, 46), (29, 3, 49, 37, 50),
        (8, 3, 50, 27, 51), (26, 3, 51, 27, 53), (29, 3, 50, 30, 57), (30, 3, 55, 37, 56),
        (27, 3, 59, 37, 60), (37, 3, 39, 43, 63), (43, 3, 40, 44, 63), (44, 3, 42, 50, 63),
        (50, 3, 53, 51, 63), (51, 3, 43, 63, 63), (36, 8, 30, 37, 38), (37, 8, 31, 43, 38),
        (37, 10, 27, 42, 30)):
    plate("bedrock", x, y-1, z, end, y, far, "shale", .006)
plate("shaft", 2, 6, 2, 5, 10, 3, "pit")

# 31-36, 77-81. Join contiguous rock cells with matching base and crown.
for x, y, z, end, top, far in (
        (20, 1, 0, 21, 7, 9), (6, 1, 7, 7, 8, 8), (7, 1, 7, 19, 7, 8), (6, 1, 8, 8, 7, 9),
        (17, 1, 8, 20, 7, 9), (6, 1, 11, 7, 9, 12), (7, 1, 11, 8, 7, 12), (3, 1, 12, 7, 3, 13),
        (3, 1, 13, 4, 3, 15), (1, 1, 14, 2, 9, 15), (2, 1, 14, 3, 3, 15), (0, 1, 15, 2, 7, 16),
        (3, 1, 24, 4, 2, 25), (7, 1, 24, 9, 7, 25), (8, 1, 25, 9, 7, 26), (8, 1, 26, 9, 10, 27),
        (26, 1, 27, 27, 9, 29), (25, 1, 28, 26, 9, 29), (25, 1, 29, 26, 3, 45), (43, 1, 35, 44, 3, 36),
        (43, 1, 36, 44, 9, 40), (63, 1, 41, 64, 7, 42), (63, 1, 42, 64, 3, 64), (30, 1, 50, 35, 3, 51),
        (5, 1, 51, 7, 9, 52), (7, 1, 51, 25, 3, 52), (30, 1, 51, 31, 3, 55), (31, 1, 55, 32, 2, 56),
        (25, 1, 60, 36, 7, 61), (37, 1, 63, 63, 3, 64), (7, 2, 9, 8, 7, 10), (0, 2, 14, 1, 9, 15),
        (7, 2, 27, 8, 9, 28), (0, 2, 32, 2, 13, 33), (2, 2, 32, 6, 8, 33), (35, 2, 50, 37, 3, 51),
        (25, 2, 51, 26, 3, 52), (36, 2, 62, 37, 7, 63), (2, 3, 8, 3, 12, 10), (1, 3, 9, 2, 12, 10),
        (1, 3, 10, 2, 9, 14), (7, 3, 10, 8, 10, 11), (5, 3, 11, 6, 9, 12), (1, 3, 24, 2, 9, 31),
        (2, 3, 25, 4, 9, 26), (4, 3, 25, 5, 7, 26), (6, 3, 27, 7, 9, 28), (8, 3, 27, 9, 7, 28),
        (1, 3, 31, 2, 13, 32), (6, 3, 32, 7, 9, 37), (0, 3, 33, 2, 9, 34), (5, 3, 36, 6, 9, 40),
        (4, 3, 39, 5, 9, 40), (6, 3, 39, 7, 9, 43), (36, 3, 39, 37, 9, 44), (5, 3, 42, 6, 9, 46),
        (35, 3, 42, 36, 7, 43), (45, 3, 42, 63, 9, 43), (50, 3, 43, 51, 9, 54), (31, 3, 44, 34, 9, 45),
        (36, 3, 44, 37, 10, 45), (4, 3, 45, 5, 9, 46), (6, 3, 45, 7, 9, 51), (26, 3, 45, 32, 9, 46),
        (32, 3, 45, 33, 7, 46), (33, 3, 45, 34, 5, 46), (34, 3, 45, 36, 9, 46), (36, 3, 45, 37, 7, 46),
        (26, 3, 52, 27, 9, 53), (49, 3, 53, 50, 9, 54), (25, 3, 59, 26, 9, 60), (36, 3, 60, 37, 9, 62),
        (26, 4, 53, 27, 9, 60), (43, 5, 34, 44, 9, 36), (19, 6, 0, 20, 14, 2), (5, 6, 1, 14, 12, 2),
        (14, 6, 1, 19, 14, 2), (6, 6, 9, 7, 12, 11), (5, 6, 10, 6, 12, 11), (62, 6, 13, 63, 14, 14),
        (7, 6, 25, 8, 12, 27), (6, 6, 26, 7, 12, 27), (35, 6, 43, 36, 12, 45), (34, 6, 44, 35, 12, 45),
        (63, 8, 0, 64, 14, 14), (36, 8, 14, 40, 14, 15), (40, 8, 14, 42, 19, 15), (42, 8, 14, 63, 14, 15),
        (36, 8, 15, 37, 14, 24), (36, 8, 24, 37, 16, 27), (36, 8, 29, 37, 16, 30), (2, 10, 2, 5, 12, 3),
        (36, 10, 27, 37, 16, 29), (35, 10, 29, 36, 16, 30), (1, 16, 2, 5, 18, 3), (1, 16, 3, 2, 18, 6),
        (39, 16, 7, 42, 18, 8), (0, 18, 0, 7, 24, 1), (44, 18, 0, 63, 24, 1), (44, 18, 1, 45, 24, 4),
        (6, 18, 3, 44, 24, 4)):
    repeat(bank, x, y, z, 0, 0, 0, end-x, top-y, far-z)
for x, y, z, h in ((9, 6, 2, 1), (2, 3, 12, 1), (2, 3, 29, 1), (2, 3, 10, 2),
                   (2, 3, 26, 2), (2, 8, 32, 2), (1, 3, 34, 2)):  # 73, 74
    repeat(bank, x, y, z, .24, 0, .19, 1.56, h, 1.35)
    repeat(bank, x, y, z, .03, 0, .7, .82, .64, .75)

# 9, 22, 27, 29, 37-38, 71, 82-84, 98-101, 103-105, 107. Retaining walls.
frieze(37, 2, 14, 26, 0, (0, 5, 11, 13, 19))
for x, y, z, w, h, turn, count in (
        (0, 3, 7, 5, 15, 0, 1), (42, 14, 14, 3, 4, 0, 7), (63, 14, 0, 3, 4, 1, 5),
        (36, 2, 15, 3, 6, 1, 4), (36, 3, 38, 3.5, 5, 0, 2), (42, 5, 27, 4, 5, 1, 1),
        (42, 5, 31, 4, 3, 1, 1), (37, 8, 30, 5, 2, 0, 1), (44, 1, 35, 2, 3.91, 0, 7),
        (58, 1, 35, 5, 4, 0, 1), (63, 1, 14, 3, 4, 1, 7), (63, 1, 35, 1, 4, 1, 1),
        (57, 2, 21, 3, 2.91, 1, 2), (57, 2, 30, 3, 2.91, 1, 2)):
    for i in range(count):
        repeat(panel, x if turn else x+i*w, y, z+i*w if turn else z, w, h, turn)
for x, y, z, w, h, d in ((5, 17, 7, 14, 1, 1), (19, 17, 3, 18, 1, 1), (37, 15, 3, 1, 3, 1),
                         (37, 7, 14, 26, 1, 1), (63, 5, 14, 1, 1, 1), (63, 13, 14, 1, 1, 1)):
    repeat(trim, x, y, z, w, h, d)

# 1-7, 46. Fan hinges face one another across the seam between halves.
for x, y, z in (
        (63, 18, 0), (0, 18, 1), (0, 18, 7), (42, 18, 14), (49, 18, 14), (56, 18, 14),
        (63, 6, 14), (63, 18, 14), (43, 5, 21), (57, 5, 21), (42, 10, 27), (57, 5, 35),
        (63, 5, 35), (63, 3, 42), (63, 3, 49), (63, 3, 56), (37, 3, 63), (50, 3, 63),
        (63, 3, 63)):
    repeat(post, x, y, z)
for x, y, z, turn, n in (
        (63, 5, 15, 1, 20), (6, 18, 1, 1, 2), (63, 18, 1, 1, 13), (0, 18, 2, 1, 5),
        (42, 18, 8, 1, 6), (58, 5, 35, 0, 5), (37, 10, 27, 0, 5), (1, 18, 7, 0, 18),
        (39, 18, 7, 0, 3)):
    repeat(grate, x, y, z, turn, n)
for kind, places in (
        (1, (
             (43, 18, 14), (50, 18, 14), (57, 18, 14), (54, 5, 21), (54, 5, 35), (30, 3, 50),
             (30, 3, 55), (41, 3, 63), (47, 3, 63), (54, 3, 63), (60, 3, 63))),
        (2, (
             (46, 18, 14), (53, 18, 14), (60, 18, 14), (44, 5, 21), (34, 3, 50), (34, 3, 55),
             (38, 3, 63), (44, 3, 63), (51, 3, 63), (57, 3, 63))),
        (3, (
             (57, 5, 32), (63, 3, 46), (63, 3, 53), (63, 3, 60))),
        (4, (
             (43, 5, 22), (57, 5, 22), (42, 10, 28), (36, 8, 36), (63, 3, 43), (63, 3, 50),
             (63, 3, 57)))):
    for x, y, z in places:
        repeat(fan, x, y, z, int(kind > 2), kind in (1, 4))
for x, y, z, h in (
        (5, 1, 7, 16), (26, 3, 46, 8), (33, 3, 50, 8), (26, 3, 51, 8),
        (33, 3, 55, 8), (5, 6, 2, 8), (19, 6, 7, 19), (36, 8, 30, 8),
        (36, 8, 35, 8), (38, 11, 7, 14), (42, 18, 7, 7)):
    repeat(stanchion, x, y, z, h)
for z in (37, 43):  # 68, 69
    repeat(idol, 6, 3, z)
with frame(43, 3, 42, 3, 2, 2):
    idol()


# 20, 44, 47, 48, 75. Inlaid squares, fluted rosettes and the island pavement.
def medallion(spiral):
    for i, mat in enumerate(("carving", "edge", "shale", "edge", "worn")):
        d = (.01, .1, .16, .37, .426)[i]
        plate("inlay", d, -.11, d, 3-d, .008*i+.008, 3-d, mat, .006)
    for i in range(14):
        for x, z in ((.26, .3+i*.18), (2.74, .3+i*.18), (.3+i*.18, .26), (.3+i*.18, 2.74)):
            bead((x, .03, z), .065, "carving", .4)
    if spiral:
        for r in (.29, .72, .89):
            ring("seal", (1.5, .046, 1.5), r, .033, "carving")
        for i in range(12):
            t = i*pi/6
            rod("ray", (1.5+.32*cos(t), .05, 1.5+.32*sin(t)),
                (1.5+.69*cos(t+.28), .05, 1.5+.69*sin(t+.28)), .037, "carving")


for x, y, z in ((4, 3, 28), (38, 8, 33), (58, 3, 48), (37, 10, 27)):
    repeat(medallion, x, y, z, y != 10)
# Equal letters in a connected group describe one slab. Dots mark shale plugs.
paving = (
    "aabcccdddeeefff", "aabcccdddggghhh", ".iijjklllmnn.oo",
    "pppqqqrrr.ssttt", "pppqqqrrrussvvv", "ww.xx.yyyuwwvvv",
    "aaabbbcccdddeee", "aaabbbcccdddeee", "fffggghhhiijjjj",
    "kkklllmnnopppqq", "   rrsmtu.vvv.x", "   rrsmtuwwwwxx",
    "   zzabbcccddde", "ffgggabbhhhiiie", "jjkkkallmmmnnno")
plate("island", 43, 3.94, 21, 58, 4.91, 27, "carving")
plate("island", 43, 3.94, 27, 55, 4.91, 30, "carving")
plate("island", 43, 3.94, 30, 58, 4.91, 35, "carving")
for j, row in enumerate(paving):
    for i, token in enumerate(row):
        if (i == 0 and j >= 13) or token == " " or (12 <= i and 6 <= j < 9) or (i < 3 and 10 <= j < 13):
            continue
        def join(u, v):
            return 0 <= u < 15 and 0 <= v < 15 and paving[v][u] == token and token != "."
        edges = tuple(.001 if join(i+u, j+v) else .043 for u, v in ((-1, 0), (0, -1), (1, 0), (0, 1)))
        l, b, r, t = edges
        repeat(plate, 43+i, 5, 21+j, "flag", l, -.16, b, 1-r, 0, 1-t,
               "shale" if token == "." else "porphyry", .006)

# 111-113. A continuous ripple field, even at the joins under the walkway.
def wave(x, z):
    return x, 2+.032*sin(9*x+3*sin(4*z))+.027*sin(17*x+5*z)+.017*cos(13*z-8*x), z


for x, z, w, d in ((37, 15, 26, 6), (37, 21, 6, 6), (58, 21, 5, 14), (56, 27, 2, 3)):
    sheet("pool", lambda u, v: wave(x+w*u, z+d*(1-v)), w*12, d*12, "water", w, d, .04)


# 119, 120, 145-148. One pressed sheet per brick, with countersunk round holes.
def mesh_tile(fine):
    n = 4 if fine else 3
    bm = bmesh.new()
    for i in range(n):
        for j in range(n):
            def loop(r, y, square=False):
                row = []
                for k in range(16):
                    u, v = cos(k*pi/8), sin(k*pi/8)
                    q = r/max(abs(u), abs(v)) if square else r
                    row.append(bm.verts.new(P((i+.5+q*u)/n, y, (j+.5-q*v)/n)))
                return row
            rings = [loop(.5, 0, True), loop(.423 if fine else .338, 0),
                     loop(.36 if fine else .284, -.04), loop(.35 if fine else .28, -.16)]
            for p, q in zip(rings, rings[1:]):
                for k in range(16):
                    bm.faces.new((p[k-1], p[k], q[k], q[k-1]))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
    add("perforations", bm, "punch" if fine else "deck")
    plate("backing", 0, -.32, 0, 1, -.14 if not fine else -.075, 1, "inset" if fine else "pit", 0)


for x, y, z, end, far in (
        (20, 7, 3, 28, 6), (25, 4, 9, 28, 15), (22, 4, 12, 25, 51), (25, 4, 46, 26, 51),
        (26, 4, 47, 27, 51), (27, 4, 46, 37, 50), (27, 4, 50, 30, 60), (30, 4, 56, 37, 60),
        (37, 4, 43, 43, 63), (57, 3, 27, 58, 30), (9, 4, 31, 21, 50),
        (10, 9, 14, 19, 16), (10, 9, 16, 16, 23), (16, 9, 21, 19, 23)):
    for i in range(x, end):
        for j in range(z, far):
            repeat(mesh_tile, i, y, j, x < 20)


# 133-135, 140-143. Rolled lips along the two sides, four ribs per brick.
def ramp(length, width, along_z):
    def p(x, z, dy):
        return (z, dy-x, x) if along_z else (x, dy-x, z)
    def strip(start, end, left, right, low, high, mat):
        solid("slope", *[[p(u, v, h) for u, h in ((start, low), (end, low), (end, high), (start, high))]
                         for v in (left, right)], mat, bevel=.01, carve=False)
    strip(0, length, 0, width, -.47, -.085, "web")
    for v in (0, width-.067):
        strip(0, length, v, v+.067, -.47, 0, "deck")
    for i in range(length*4):
        strip(i/4+.009, (i+1)/4-.009, .067, width-.067, -.1, 0, "deck")


for x, y, z, length, width, along_z in (
        (17, 9, 17, 5, 3, False), (25, 7, 6, 3, 3, True), (37, 8, 39, 4, 6, True),
        (43, 8, 31, 3, 3, False), (55, 5, 27, 2, 3, False), (43, 4, 44, 1, 19, False)):
    repeat(ramp, x, y, z, length, width, along_z)
for i in range(4):
    repeat(plate, 19+i/4, 7, 2, "sill", .005, -1, 0, .245, 0, 5, "deck")

# 116-118, 123, 129-130, 136-138. The two aprons and the telescoping legs.
for x, y, z, w, d in ((8, 4, 30, 14, 1), (8, 4, 50, 14, 1), (8, 4, 31, 1, 19), (21, 4, 31, 1, 19),
                      (9, 9, 13, 11, 1), (9, 9, 23, 11, 1), (9, 9, 14, 1, 9), (19, 9, 14, 1, 2),
                      (19, 9, 21, 1, 2), (16, 9, 16, 4, 1), (16, 9, 20, 4, 1), (16, 9, 17, 1, 3)):
    repeat(plate, x, y, z, "apron", 0, -.23, 0, w, 0, d, "rim", .04)


def column():
    lathe("hydraulic", (.5, .5), [(.49, 0), (.51, .43), (.51, 3.45), (.41, 5.2), (.32, 6),
          (.32, 8.19), (.43, 8.56), (.48, 8.81)], "rim", 48)
    for y, r in ((3.28, .56), (4.17, .51), (5.06, .46)):
        lathe("seal", (.5, .5), [(r-.12, y), (r, y+.04), (r, y+.35), (r-.14, y+.39)], "rubber", 48)


for x, z in ((19, 13), (19, 16), (9, 20), (19, 20), (9, 23), (19, 23)):
    repeat(column, x, 0, z)


# 150-153. The cross is bare mesh. Clip the disc at the inner edge of the ramp surround.
def stripe(points, y, mat):
    solid("mark", *[[(x, y+h, z) for x, z in points] for h in (.003, .015)], mat, bevel=0, carve=False)


for side in (-1, 1):
    for other in (-1, 1):
        # Quarter circle less two arms of the cross, in local positive coordinates.
        path = [(.61, .61), (1.58, .61), (1.58, 0), (2, 0)]
        path += [(2*cos(i*pi/64), 2*sin(i*pi/64)) for i in range(1, 33)]
        path += [(0, 1.58), (.61, 1.58)]
        if side > 0:
            path = [(.61, .61), (1.5, .61), (1.5, sqrt(1.75))] + [(u, v) for u, v in path[4:] if u < 1.5]
        stripe([(14.5+side*u, 18.5+other*v) for u, v in path], 9, "signal")
for dx, dz in ((-1, 0), (0, -1), (0, 1)):
    stripe([(14.5+dx*u-dz*v, 18.5+dz*u+dx*v) for u, v in ((4.06, 0), (2.85, -1.21), (2.85, 1.21))], 9, "signal")


# 127, 139. Corrugated canopy with diagonal hazard paint on the end sills.
def hazard():
    plate("sill", 0, -.46, 0, 1, 0, 3, "rubber")
    for k in range(3):
        stripe([(0, k+.5), (.5, k), (1, k), (0, k+1)], 0, "ochre")


for x in (19, 38):
    repeat(hazard, x, 18, 4)
plate("canopy", 20, 17.73, 4, 38, 17.87, 8, "pit")
for i in range(90):
    repeat(rod, 20.1+i*.2, 17.91, 4, "rib", (0, 0, 0), (0, 0, 4), .049, "cyan")
    repeat(bead, 20.1+i*.2, 17.91, 8, (0, 0, 0), .053, "steel")

# 115, 170-171.
def cone():
    plate("base", .08, 0, .08, .92, .09, .92, "rubber", .022)
    for i in range(6):
        lathe("band", (.5, .5), [(.285-.033*k, .09+.39*k) for k in (i, i+1)],
              "caution" if i%2 == 0 else "rubber", 32, cap=i == 5)


for x, y, z in (
        (6, 6, 2), (20, 7, 2), (6, 6, 6), (20, 7, 6), (25, 3, 29), (25, 3, 33),
        (44, 5, 35), (47, 5, 35), (50, 5, 35), (53, 5, 35), (25, 3, 37), (25, 3, 41),
        (25, 3, 45), (41, 4, 48), (7, 3, 51), (11, 3, 51), (15, 3, 51), (19, 3, 51),
        (23, 4, 51), (40, 4, 52), (41, 4, 57)):
    repeat(cone, x, y, z)
for x, z, offset in ((29, 4, .21), (30, 35, -.15)):
    for u, v, h in ((.24, .24, 6), (1.74, .24, 5.79), (.23, 1.73, 5.74), (1.75, 1.74, 6), (1+offset, 1, 5.52)):
        repeat(rod, x+u, 0, z+v, "stake", (0, 0, 0), (0, h-2.04, 0), .17, "rubber")
        repeat(spike, x+u, h-2.08, z+v, 0, 0, 0, 2.08, .192, "steel")

# 42-43, 116-117, 131-132. Low inset lights, bollards and large beacons.
def beacon(size):
    r, y = ((.23, .14), (.425, 1.39), (1.17, 1.92))[size]
    if size == 1:
        lathe("foot", (0, 0), [(.42, 0), (.42, .42), (.38, .52), (.28, .62), (.33, 1.13)], "rubber", 40)
        ring("foot_ring", (0, .5, 0), .36, .053, "deck")
    if size == 2:
        lathe("bowl", (0, 0), smooth_profile([(.31, -.12), (.48, .24), (.52, .47), (.95, .89),
              (1.12, 1.26), (1.17, 1.7), (1.16, 1.88)], 4), "rubber", 56)
        ring("bowl_ring", (0, 1.16, 0), 1.07, .054, "deck")
    lathe("reflector", (0, 0), [(r*.64, y-.34*r), (r, y-.18*r), (r, y),
          (r*.85, y+.14*r), (r*.46, y+.46*r)], "steel", 48)
    bead((0, y+.33*r, 0), r*.56, "lens", .89)
    bead((.21*r, y+.93*r, .29*r), r*.16, "pearl", .86)


for size, places in (
        (0, [(i, 9, z) for i in range(10, 19, 2) for z in (13, 23)] + [(9, 9, j) for j in range(14, 23, 2)]),
        (1, [
        (8, 7, 7), (11, 7, 7), (14, 7, 7), (17, 7, 7), (19, 9, 16),
        (19, 9, 20), (57, 5, 26), (9, 3, 27), (12, 3, 27), (15, 3, 27),
        (18, 3, 27), (21, 3, 27), (57, 5, 30), (50, 9, 42), (50, 9, 53)]),
        (2, [(6, 12, 10), (7, 12, 26), (26, 9, 28), (1, 13, 32), (35, 12, 44), (6, 9, 51)])):
    for x, y, z in places:
        # One dome for the two overlapping western 132s (six pixels apart).
        repeat(beacon, x+.5, y, z+.5, size)
        LAMPS.append(((x+.5, y+(.6, 2.38, 3.75)[size], z+.5), (.012, .075, .35)[size], (.16, .37, .82)[size]))
lamp(2, 3, 28, 1)
for i in range(34):
    bead((2.46+random.uniform(-.31, .31), 4.12+i*.11, 29.1+random.uniform(-.28, .28)), .05-i*.001, "spark")

# 144, 155-156. Vertical slats on these cases, unlike the lunar base louvres.
def case(h, d):
    plate("inner", .065, .075, .07, 1.935, h-.075, d-.07, "strap")
    for x in (.02, 1.84):
        for z in (.02, d-.16):
            plate("angle", x, 0, z, x+.14, h, z+.14, "crate_edge")
        for i in range(d*3):
            z = .17+i*(d-.34)/(3*d)
            plate("slat", x, .19, z, x+.14, h-.19, z+(d-.34)/(3*d)-.052, "plank")
    for z in (.02, d-.16):
        for i in range(6):
            x = .17+i*.28
            plate("batten", x, .19, z, x+.217, h-.19, z+.14, "plank")
    for y in (0, h-.24):
        for x in (.018, 1.84):
            plate("rail", x, y, .02, x+.142, y+.24, d-.02, "crate_edge")
            for z in (.15, d-.15):
                bead((x+.14, y+.12, z), .034, "strap")
        for z in (.018, d-.16):
            plate("rail", .16, y, z, 1.84, y+.24, z+.14, "crate_edge")
    for i in range(d*3):
        z = .17+i*(d-.34)/(3*d)
        plate("lid", .16, h-.16, z, 1.84, h, z+(d-.34)/(3*d)-.042, "plank")


for x, y, z, h, d in ((15, 4, 34, 4, 2), (15, 8, 34, 4, 2), (11, 4, 35, 4, 2), (11, 4, 38, 4, 3),
                      (11, 8, 36, 2, 3), (12, 4, 43, 4, 3), (14, 4, 42, 2, 2), (48, 3, 43, 4, 3),
                      (48, 3, 47, 4, 3), (46, 3, 49, 4, 3), (48, 3, 50, 4, 3), (47, 7, 48, 2, 3)):
    repeat(case, x, y, z, h, d)
for x, y, z in ((43, 18, 8), (17, 4, 36), (14, 4, 44)):
    repeat(drum, x, y, z, .5, 0, .5)
for y in (4, 5.8):
    rod("flange", (18, y, 34), (18, y+.18, 34), .955, "plank")
    ring("edge", (18, y+.12, 34), .935, .035, "rust")
    for i in range(-2, 3):
        t = i*.35
        d = sqrt(.94**2-t*t)
        rod("seam", (18+t, y+.18, 34-d), (18+t, y+.18, 34+d), .009, "strap")
rod("core", (18, 4.15, 34), (18, 6, 34), .29, "rust")
hose([(18+.73*cos(t), 4.33+.053*t, 34+.73*sin(t)) for t in (i*pi/24 for i in range(193))], .087, "rubber")


# 157-161, 188. Tubular frames, stretched fabric and rounded bolsters.
def furniture(w, d, h):
    for x in (.09, w-.09):
        for z in (.09, d-.09):
            plate("leg", x-.062, 0, z-.062, x+.062, h-.08, z+.062, "frame_iron")
            plate("shoe", x-.07, 0, z-.07, x+.07, .13, z+.07, "rubber")
        plate("apron", x-.046, h-.38, .09, x+.046, h-.1, d-.09, "frame_iron")
    for z in (.09, d-.09):
        plate("apron", .1, h-.38, z-.045, w-.1, h-.1, z+.045, "frame_iron")
    plate("top", .01, h-.19, .01, w-.01, h, d-.01, "enamel" if h == 3 else "linen", .047)


for x, y, z, w, d, h in ((50, 18, 1, 4, 2, 3), (51, 18, 3, 2, 1, 2), (56, 3, 55, 3, 3, 3),
                        (60, 3, 43, 2, 1, 2), (56, 3, 54, 3, 1, 2), (56, 3, 58, 3, 1, 2),
                        (51, 3, 49, 1, 3, 2), (55, 3, 55, 1, 3, 2), (59, 3, 55, 1, 3, 2)):
    repeat(furniture, x, y, z, w, d, h)


def bed(d):
    for z in (.09, d-.09):
        for x in (.09, 1.91):
            plate("post", x-.06, 0, z-.06, x+.06, 3, z+.06, "frame_iron")
            bead((x, 3, z), .074, "frame_iron", .4)
        plate("end", .1, 1.06, z-.048, 1.9, 2.8 if z < 1 else 2.43, z+.048, "strap")
    plate("cot", .09, 1.05, .12, 1.91, 1.67, d-.12, "frame_iron")
    plate("mattress", .11, 1.54, .16, 1.89, 1.97, d-.16, "linen", .069)
    sheet("cover", lambda u, v: (.1+1.8*u, 1.98+.03*sin(31*u+4*v)*sin(pi*v)-.21*(2*u-1)**12,
          d-.17-(d-.37)*v), 38, 42, "canvas", 2, d, .025)
    rod("bolster", (.22, 2.47, .44), (1.78, 2.47, .44), .264, "canvas")
    for x in (.22, 1.78):
        ring("piping", (x, 2.47, .44), .25, .018, "linen", (0, pi/2, 0))


repeat(bed, 51, 3, 43, 5)
repeat(bed, 57, 3, 43, 3)
for i in range(5):
    x, z = 58.36+.28*(i%2), 1+i
    rod("upright", (x, 18, z), (x, 24, z), .044, "frame_iron")
    if i == 4:
        break
    dx = .28*(-1)**i
    sheet("screen", lambda u, v: (x+dx*u+.024*sin(pi*u)*sin(9*u+v), 18.94+5*v, z+u),
          18, 12, "canvas", 1, 2, .022)
    for y in (18.94, 21, 23.97):
        rod("stay", (x, y, z), (x+dx, y, z+1), .035, "frame_iron")
    for y in (19.34, 23.4):
        rod("hinge", (x, y, z), (x, y+.35, z), .064, "copper")

# 187. The glowing lid is sprite 329.
lathe("fire_bowl", (61, 2), smooth_profile([(0, 19.27), (.52, 19.5), (.82, 20.15), (.91, 20.9),
      (.855, 21), (.74, 20.4), (.44, 19.94), (0, 19.83)], 6), "frame_iron", 64)
for y, r, mat in ((19.27, .61, "steel"), (20.27, .83, "ember"), (20.94, .9, "steel")):
    ring("band", (61, y, 2), r, .051, mat)
for i in range(4):
    t = i*pi/2+pi/4
    foot = (61+.91*cos(t), 18.07, 2+.91*sin(t))
    rod("leg", foot, (61+.69*cos(t), 20.3, 2+.69*sin(t)), .045, "frame_iron")
    bead(foot, .074, "ember", .6)

bpy.context.view_layer.update()
key = light("SUN", "key", (24, 38, 27), "FFEFDF", 1.9, angle=pi/9)
aim(key, (12, 5, 21))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "68DFFF", 125*k, shadow_soft_size=size)
light("POINT", "coals", (61, 21.63, 2), "FF9947", 19, shadow_soft_size=.49)
fill("93B0BC", .65)


# Sprite windows include four extra pixels on every side. Work at the first instance.
def lift():
    plate("platform", 2.115, 5.86, 3.115, 4.885, 6, 5.885, "rim", .035)
    return (1792, 1536, 2304), (-95, -33, 47, 44)


def parcel():
    M.update(kraft=paint("kraft", "BB8D6F"), ink=paint("ink", "2A212B"), cross=paint("cross", "98180D"))
    with frame(5600/512, 4, 22064/512):
        plate("box", -.5, 0, -.5, .5, 2, .5, "kraft")
        plate("fold", -.5, 1.998, -.006, .5, 2.007, .006, "ink", 0)
        for w, d in ((.225, .063), (.063, .225)):
            plate("cross", -w, 2.008, -d, w, 2.017, d, "cross", 0)
        for i in range(3):
            x = -.45+i*.31
            plate("stamp", x, .09, .5, x+.25, .6, .506, "ink", 0)
            rod("mark", (x+.06, .22, .51), (x+.19, .22+i*.12, .51), .018, "kraft")
        for s in (-1, 1):
            rod("monogram", (.51, .38, .04*s), (.51, 1.7, .04*s), .021, "ink")
            for y in (.72, 1.36):
                hose([(.51, y+.32*cos(i*pi/16), s*(.04+.34*sin(i*pi/16))) for i in range(17)], .021, "ink")
    return (5600, 1024, 22064), (-800, 543, -743, 605)


def mushroom():
    M.update(cap=paint("cap", "67391C", .42, bump=.41), stem=paint("stem", "DBB887"))
    with frame(8352/512, 12, 17984/512):
        lathe("stem", (0, 0), [(.108, 0), (.073, .19), (.09, .64)], "stem", 24)
        lathe("cap", (0, 0), smooth_profile([(0, .51), (.23, .6), (.19, .8), (.11, .89), (0, .92)], 4), "cap", 32)
    return (8352, 3072, 17984), (-464, 419, -440, 444)


def lid():
    with frame(31264/512, 21, 2):
        lathe("cover", (0, 0), [(.855*cos(t), 1.69*sin(t)) for t in (i*pi/48 for i in range(25))], "ember", 64)
        ring("lip", (0, 0, 0), .86, .054, "frame_iron")
        for x in (-.38, .38):
            bead((x, 1.09, .53), .154, "steel")
            bead((x, 1.13, .64), .088, "rubber")
        hose([(-.38, 1.11, .62), (-.34, 1.55, .81), (-.12, 1.56, .84), (-.09, 1.13, .77)], .067, "strap")
        plate("vent", -.16, .1, .83, .16, .67, .865, "strap")
    return (31264, 5376, 1024), (1382, 407, 1453, 461)


def switch():
    with frame(20672/512, 20.25, 4):
        for r, z, mat in ((.342, -.13, "rubber"), (.315, -.047, "steel"), (.27, .034, "strap"), (.229, .09, "lens")):
            rod("button", (0, .74, z), (0, .74, z+.088), r, mat)
        hose([(.082, 1.09, .188), (-.12, .75, .188), (.073, .75, .188), (-.066, .41, .188)], .029, "caution")
    return (20672, 5184, 2048), (860, 203, 888, 232)


def door_leaf(n):
    at, window = {
        115: ((13568, 1024, 24064), (-546, 729, -487, 851)),
        114: ((13568, 1024, 25087), (-594, 753, -535, 875)),
        169: ((18720, 2048, 15872), (80, 571, 139, 720))
    }[n]
    prison = n == 169
    h, mat = (7.72, "web") if prison else (5.99, "enamel")
    with frame(at[0]/512, at[1]/256, at[2]/512):
        for z in (.016, 1.85):
            plate("stile", -.061, .016, z, .061, h, z+.134, mat, .022)
        for y in (.016, 4.05, h-.24):
            plate("rail", -.064, y, .09, .064, y+.24, 1.91, mat, .025)
        plate("leaf", -.047, .13, .08, .047, 4.18, 1.92, mat, .018)
        if prison:
            for i in range(1, 6):
                rod("bar", (0, 4.22, i/3), (0, h-.15, i/3), .043, "strap")
            plate("inset", .04, .54, .23, .102, 3.91, 1.77, "strap", .036)
            plate("field", .095, .65, .29, .137, 3.79, 1.71, "web", .025)
        else:
            # Diagonal lattice over pale glass, diamond tread kick plate.
            plate("pane", -.04, 4.22, .1, -.014, 5.81, 1.9, "inset")
            plate("kick", .047, .03, .025, .078, 1.24, 1.975, "frame_iron")
            for y, height, pitch, radius, mat in ((4.23, 1.55, .61, .047, "deck"), (.05, 1.16, .15, .012, "steel")):
                for s in (-1, 1):
                    for i in range(-6, 18):
                        u = i*pitch
                        lo, hi = max(0, -u), min(height/2, 1.84-u)
                        if hi-lo > .01:
                            rod("diagonal", *[(.081, y+2*t, 1+s*(u+t-.92)) for t in (lo, hi)], radius, mat)
            z = 1.59 if n == 115 else .41
            hose([(.05, 2.35, z), (.16, 2.38, z), (.21, 2.56, z), (.21, 3.04, z),
                  (.16, 3.22, z), (.05, 3.25, z)], .058, "strap")
            rod("lock", (.05, 1.94, z), (.09, 1.94, z), .088, "rubber")
    return at, window


def dish():
    with frame(29504/512+.5, 6, 29776/512-.5):
        lathe("dish", (0, 0), [(0, 0), (.18, .012), (.308, .14), (.31, .23), (.27, .23),
              (.18, .084), (0, .064)], "web", 48)
        ring("lip", (0, .22, 0), .296, .019, "steel")
    return (29504, 1536, 29776), (-3, 1286, 27, 1308)


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    door = a.sprite in (114, 115, 169)
    at, window = door_leaf(a.sprite) if door else {
        160: lift, 108: parcel, 179: mushroom, 329: lid, 132: switch, 412: dish
    }[a.sprite]()
    for o in room:
        o.visible_camera = False
        if (door or a.sprite == 132) and o.type != "LIGHT":
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. Markings, parcel stamps and switch symbol are geometry.
