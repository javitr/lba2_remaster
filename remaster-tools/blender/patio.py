"""Desert Island courtyard, room 29. Blender -b --factory-startup -P patio.py -- --out DIR."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, Nodes, box, glow, lathe, paint, rod, scene, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import band, earth, floor, mosaic, pier, skirting, tagine, turn
from bazaar_parts import column, horseshoe, palm

WINDOW = (-488, -208, 568, 496)
a = options()


def water():
    """Broken sky reflections over the blue lining. Keep the depth pass at the waterline."""
    n = Nodes("pool")
    v = n.uv(1, 1, "Object")
    swell = n.noise(v, 3.2, 3, .52, .48)
    ripple = n.noise(v, 10, 3, .54, .32)
    c = n.ramp(swell, (.22, "16394A"), (.5, "396E80"), (.7, "6E9B9D"), (.83, "B6C7BB"))
    normal = n.bump(ripple, .26, .024, n.bump(swell, .42, .084))
    return n.done(n.surface(c, .19, normal, metal=.16, coat=.48))


M.update(stucco=earth("stucco", "C58F6D", "F1CDA2"),
         lime=earth("lime", "898682", "DFDBD1", True),
         pool=water(), pane=glow("pane", "80C7D3", .84),
         turquoise=paint("turquoise", "538E92", .36, coat=.34),
         well=paint("well", "24424A", .21, .35, coat=.48))


def repeat(build, places):
    """Build the first piece in game coordinates. Share its meshes and copy its modifiers."""
    first, *rest = places
    before = set(scene.objects)
    build(*first)
    originals = set(scene.objects) - before
    for at in rest:
        delta = P(*at) - P(*first)
        for obj in originals:
            copy = obj.copy()
            copy.location += delta
            scene.collection.objects.link(copy)


# 18-21. The blue edging steps around each pilaster. Mitre all three stripes together.
def border(path):
    corners = []
    for i, (x, z) in enumerate(path):
        x0, z0 = path[i-1]
        x1, z1 = path[(i+1) % len(path)]
        corners.append((x, z, -math.copysign(1, z1-z0), math.copysign(1, x1-x0)))
    for lo, hi, mat in ((-.17, -.09, "ink"), (-.09, .09, "turquoise"), (.09, .17, "ink")):
        for i, end in enumerate(corners):
            start = corners[i-1]
            def strip(y):
                return [(x+dx*s, y, z+dz*s) for (x, z, dx, dz), s in
                        ((start, lo), (end, lo), (end, hi), (start, hi))]
            solid("inlay", strip(2.97), strip(3.005), mat, bevel=.002, carve=False)


def square(x, z, r):
    return [(x-r, z-r), (x+r, z-r), (x+r, z+r), (x-r, z+r)]


def medallion(x, y, z):
    border(square(x, z, .65))
    mosaic(lambda u, v, h: (x-.5+u, y+h, z-.5+v), 1, 1, True)


for x, z, w, d in ((1, 1, 21, 6), (1, 7, 8, 5), (14, 7, 8, 5), (1, 12, 21, 7)):
    floor(x, 3, z, w, d)
posts = (4, 9, 13, 18)
for inset in (.18, .76):
    near, far = 1+inset, 2+inset
    edge = [(near, near)]
    for x in posts:
        edge.extend([(x-inset, near), (x-inset, far), (x+near, far), (x+near, near)])
    border(edge + [(22-inset, near), (22-inset, 19-inset), (near, 19-inset)])
border(square(11.5, 9.5, 3.74))
repeat(medallion, [(x, 3, 4.5+3*k) for x, count in ((4.5, 5), (18.5, 4)) for k in range(count)])


# 1, 2, 10, 23. Tiled dado on the inside, continuous lime render on the east elevation.
def dado(x, z, length, east=False):
    w, d = (1, length) if east else (length, 1)
    box("dado", x, 3, z, x+w, 6, z+d, "ivory", .015, carve=False)
    if east:
        mosaic(lambda u, v, h: (x+1+h, 3+2*v, z+u), length, 1.5, True)
    else:
        mosaic(lambda u, v, h: (x+u, 3+2*v, z+1+h), length, 1.5, True)
    band(x, 6, z, w, d, True, "E" if east else "S")


band(0, 2, 0, 23, 1, ends="E", tiled=False)
band(0, 2, 1, 1, 18, ends="E", tiled=False)
band(22, 2, 1, 1, 18, ends="E", tiled=False)
band(0, 2, 19, 23, 1, ends="ES", tiled=False)
for x, w in ((0, 6), (8, 7), (17, 6)):
    dado(x, 0, w)
for x, w in ((0, 5), (9, 5), (18, 5)):
    box("plaster", x, 7, 0, min(x+w, 22.95), 12, 1, "stucco", .021)
band(0, 12, 0, 23, 1, ends="ES")
for x in (6, 15):
    mosaic(lambda u, v, h: (x+u, 3+h, v), 2, 1)
    for side in (x, x+2):
        mosaic(lambda u, v, h: (side+(h if side == x else -h), 3+2*v, u), 1, 1.5, True)
        skirting(side, 6, 1 if side == x else 0, 0, -1 if side == x else 1, 1)
repeat(pier, [(x, 2, 1) for x in posts])
dado(0, 1, 18, True)
box("east_wall", 22, 3, 1, 23, 6, 19, "lime", .022)
band(22, 6, 1, 1, 18, True, "EW")
box("east_end", 22.92, 3, 0, 23.004, 12, 1, "lime", .008, carve=False)
for x, w in ((1, 15), (18, 4)):
    box("front_wall", x, 3, 19, x+w, 6, 20, "stucco", .023)
    band(x, 6, 19, w, 1, True, "NS"+("E" if x == 1 else "W"))
mosaic(lambda u, v, h: (16+u, 3+h, 19+v), 2, 1)
for x in (0, 22):
    box("return", x, 3, 19, min(x+1, 22.95), 12, 20, "stucco", .024)
    band(x, 12, 19, 1, 1, ends="ESW")
box("east_end", 22.92, 3, 19, 23.004, 12, 20, "lime", .008, carve=False)

# 7-9, 22. Two openings under the long beam and one with an exposed tiled crown.
repeat(horseshoe, [(5, 7, 0), (14, 7, 0), (15, 7, 19)])

# 11. Leave off the end braid where two capitals share a beam.
def shaft(x, y, z):
    column(x, z, "EW", base=y, height=5)


repeat(shaft, [(x, 7, z) for x in (0, 22) for z in (1, 6, 7, 12, 13, 18)] +
       [(x, 7, 1) for x in posts])
for x in (0, 22):
    for z in (6, 12, 18):
        skirting(x+1, 12, z, -1, 0, 1)
    for z in (2, 8, 14):
        skirting(x, 12, z, 1, 0, 1)
for x in posts:
    skirting(x, 12, 2, 1, 0, 1)
repeat(palm, [(x, 3, z) for x in (2.5, 20.5) for z in (2.5, 17.5)])


# 10, 14, 37, 104. Square basin, pale revetment inside and braid on the two near faces.
def corner_pot(x, y, z):
    box("plinth", x, y, z, x+1, y+2, z+1, "ivory", .018, carve=False)
    mosaic(lambda u, v, h: (x+u, y+2+h, z+v), 1, 1, True)
    for sign in (-1, 1):
        mosaic(lambda u, v, h: (x+.5+sign*(.5+h), y+2*v, z+u), 1, 1, True)
        mosaic(lambda u, v, h: (x+u, y+2*v, z+.5+sign*(.5+h)), 1, 1, True)
    tagine(x+.5, y+2, z+.5, .47, 1.96)


repeat(corner_pot, [(x, 3, z) for x in (8, 14) for z in (6, 12)])
for x, z, w, d, ends in ((9, 6, 5, 1, ""), (8, 7, 1, 5, ""),
                          (9, 12, 5, 1, "S"), (14, 7, 1, 5, "E")):
    band(x, 3, z, w, d, True, ends)
for sign in (-1, 1):
    mosaic(lambda u, v, h: (9+u, 3+2*v, 9.5+sign*(2.5-h)), 5, .5, True)
    mosaic(lambda u, v, h: (11.5+sign*(2.5-h), 3+2*v, 7+u), 5, .5, True)
box("water", 9, 2, 7, 14, 3, 12, "pool", 0)


# 12. Rolled brass foot, dark well, three diminishing lobes and four satellite finials.
def finial(x, y, z):
    turn("bud", x, y, z, [(0, 0), (.21, 0), (.236, .12), (.204, .32), (.113, .45),
         (.158, .57), (.149, .7), (.077, .82), (.109, .95), (.084, 1.11), (0, 1.26)], "bronze")
    for h, r in ((.09, .23), (.44, .12), (.81, .082)):
        ring("lip", (x, y+h, z), r, .012, "gold")


repeat(finial, [(x, 3, z) for x in (10.5, 12.5) for z in (8.5, 10.5)])
turn("basin", 11.5, 3, 9.5, [(0, 0), (1.04, 0), (1.08, .11), (1.04, .34),
     (.94, .58), (.92, .74), (.86, .86), (.87, 1.03), (.8, 1.14), (.73, 1.09),
     (.71, .91), (.64, .77), (0, .74)], "bronze")
lathe("well", (11.5, 9.5), [(.738, 4.04), (.69, 4.01), (0, 4.01)], "well", 80)
turn("ewer", 11.5, 4, 9.5, [(0, 0), (.44, 0), (.56, .19), (.59, .48), (.53, .78),
     (.35, 1.13), (.26, 1.25), (.29, 1.43), (.4, 1.58), (.43, 1.86), (.37, 2.12),
     (.2, 2.34), (.19, 2.47), (.28, 2.62), (.31, 2.88), (.27, 3.13), (.13, 3.38),
     (.09, 3.57), (0, 3.67)], "bronze")
for y, r, wire in ((3.14, 1.074, .024), (3.4, 1.02, .021), (3.67, .93, .032),
                   (4.04, .855, .025), (5.28, .27, .036), (5.4, .28, .022),
                   (6.42, .2, .024), (7.36, .14, .017)):
    ring("chased_edge", (11.5, y, 9.5), r, wire, "gold")

# 17. The tall socket beside the palm is empty, with no wax or flame.
turn("standard", 4.5, 3, 2.5, [(0, 0), (.46, 0), (.53, .14), (.51, .28), (.41, .38),
     (.22, .45), (.16, .6), (.13, 1.94), (.2, 2.1), (.14, 2.24), (.11, 2.61),
     (.23, 2.97), (.21, 3.2), (.14, 3.51), (.24, 3.68), (.15, 3.88), (.15, 5.57),
     (.24, 5.73), (.21, 5.85), (.135, 5.8), (.116, 5.48), (0, 5.4)], "bronze")
for h, r in ((.2, .52), (.48, .21), (2.1, .2), (3.68, .24), (5.74, .235)):
    ring("fillet", (4.5, 3+h, 2.5), r, .019, "gold")

# 28. Octagonal blue lantern hung from a bent arm on the centre of the long beam.
rod("rose", (11.5, 12.38, .99), (11.5, 12.38, 1.09), .16, "bronze")
rod("boss", (11.5, 12.38, 1.07), (11.5, 12.38, 1.16), .103, "gold")
curve = smooth_profile([(1.12, 12.38), (1.32, 12.3), (1.5, 11.94),
                        (1.56, 11.45), (1.56, 10.37)], 5)
for (z, y), (v, h) in zip(curve, curve[1:]):
    rod("crook", (11.5, y, z), (11.5, h, v), .022, "bronze")
turn("knop", 11.5, 9.91, 1.56, [(0, 0), (.14, .04), (.105, .21), (.055, .25),
     (.086, .33), (.035, .51), (0, .54)], "gold")
lathe("hood", (11.5, 1.56), [(.45, 9.39), (.45, 9.48), (.29, 9.72), (.13, 9.98), (0, 10)], "bronze", 8)
lathe("glass", (11.5, 1.56), [(.252, 8.32), (.427, 9.42)], "pane", 8)
turn("shoe", 11.5, 8.12, 1.56, [(0, 0), (.15, .06), (.28, .17), (.27, .24), (0, .24)], "bronze")
for i in range(8):
    def point(r, y):
        return 11.5+r*math.cos(i*math.pi/4), y, 1.56+r*math.sin(i*math.pi/4)
    rod("lead", point(.255, 8.3), point(.435, 9.45), .024, "bronze")
    rod("spike", point(.433, 9.43), point(.44, 9.74), .016, "gold")
    rod("rib", point(.44, 9.46), point(.105, 9.97), .014, "gold")
LAMPS.append(((11.5, 8.52, 2.06), .42, .24))

bpy.context.view_layer.update()
key = light("SUN", "key", (15.5, 23, 21.5), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (11.5, 3, 9.5))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .42)
bake(a, WINDOW)

# No painted panels. The borders, mosaics and glazed diamonds are geometry or shaders.
