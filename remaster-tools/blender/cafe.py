"""Desert Island cafe, room 39. blender -b --factory-startup -P cafe.py -- --out DIR"""
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, P, box, frame, glow, lathe, paint, rgb, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import (band, bottle, candlestick, cushion, earth, floor, jar, lattice, mosaic,
                          rug, skirting, tagine, turn, urn)
from bazaar_parts import column, horseshoe, palm, register, shelves

WINDOW = (-584, -168, 400, 504)
a = options()
M.update(
    lime=earth("lime", "898682", "DFDBD1", True),
    plaster_cafe=earth("plaster_cafe", "AA795A", "EBC49C"),
    wire=paint("wire", "392F29", .48, .54, bump=.36),
    pane=glow("pane", "80C7D3", .84),
    hide=paint("hide", "995B39", .44, bump=.52, coat=.18, dirt=.35),
    brocade=lattice("brocade", "765449", "60989C", .19),
    wine=paint("wine", "10494E", .18, .24, coat=.7),
    flask=paint("flask", "65929B", .21, .22, coat=.65),
    fruit=paint("fruit", "C32818", .32, bump=.14, coat=.45),
)


def repeat(build, places):
    """Translate linked copies in GameWorld space. Builders take a foot point."""
    first, *rest = places
    before = set(scene.objects)
    build(*first)
    parts = set(scene.objects) - before
    for at in rest:
        delta = P(*at) - P(*first)
        for obj in parts:
            copy = obj.copy()
            copy.location += delta
            scene.collection.objects.link(copy)


# 10, 18, 21, 25. The two dark edges of the runner turn around each partition.
floor(1, 1, 2, 15, 21)
floor(8, 1, 1, 8, 1)
mosaic(lambda u, v, h: (8+u, 1+h, 2+v), 8, 2, True)


def stripe(path, inset):
    def offset(d):
        points = []
        for i, (x, z) in enumerate(path):
            px, pz = path[i-1]
            nx, nz = path[(i+1) % len(path)]
            points.append((x-d*((nz > pz)-(nz < pz)), z+d*((nx > px)-(nx < px))))
        return points

    for width, mat in ((.074, "ink"), (.073, "sea"), (.064, "ink"), (.025, "pewter")):
        outer, inner = offset(inset), offset(inset+width)
        for i in range(len(path)):
            corners = outer[i-1], outer[i], inner[i], inner[i-1]
            solid("inlay", *[[(x, y, z) for x, z in corners] for y in (.976, 1.002)],
                  mat, bevel=0, carve=False)
        inset += width


runner = [(1, 2), (6, 2), (6, 6), (7, 6), (7, 5), (16, 5), (16, 23),
          (1, 23), (1, 18), (7, 18), (7, 17), (1, 17), (1, 11), (7, 11), (7, 10), (1, 10)]
for gap in (.006, .75):
    stripe(runner, gap)
for x, z, w in ((2, 3, 3), (9, 7, 5), (3, 12, 5), (3, 19, 5)):
    rug(x, 1, z, w, 4)


# 1, 2, 10, 14. Tiled dado below the plaster, repeated above it on the piers.
def dado(x, z, length, facing, both=False):
    with frame(x, 0, z, facing, length):
        box("dado", 0, 1, 0, length, 4, 1, "ivory", .014, carve=False)
        mosaic(lambda u, v, h: (u, 1+2*v, 1+h), length, 1.5, True)
        if both:
            mosaic(lambda u, v, h: (u, 1+2*v, -h), length, 1.5, True)
            mosaic(lambda u, v, h: (length+h, 1+2*v, u), 1, 1.5, True)
            mosaic(lambda u, v, h: (-h, 1+2*v, u), 1, 1.5, True)
        band(0, 4, 0, length, 1, True, "NESW" if both else "S", tiled=both)


def pier(x, y, z):
    for level in (y, y+3):
        box("pier", x, level, z, x+1, level+2, z+1, "ivory", .013, carve=False)
        for side in (lambda u, v, h: (x+u, level+2*v, z+1+h),
                     lambda u, v, h: (x+1+h, level+2*v, z+u),
                     lambda u, v, h: (x-h, level+2*v, z+u),
                     lambda u, v, h: (x+u, level+2*v, z-h)):
            mosaic(side, 1, 1, True)
        band(x, level+2, z, 1, 1, tiled=level > y)


for x, z, length, facing in ((0, 3, 20, 1), (2, 1, 5, 0)):
    dado(x, z, length, facing)
    with frame(x, 0, z, facing, length):
        box("plaster", 0, 5, 0, length, 10, 1, "plaster_cafe", .024)
        band(0, 10, 0, length, 1, ends="S")
box("corner", 0, 1, 1, 1, 10, 2, "plaster_cafe")
band(0, 10, 1, 1, 1, ends="")
for x, z in ((1, 1), (0, 2), (7, 1)):
    dado(x, z, 1, int(x == 0))
for x in (8, 12):
    box("recess", x, 4, 1, x+3, 10, 1.045, "plaster_cafe", .008, carve=False)
    box("head", x, 10, 1, x+3, 11, 1.045, "umber", .006, carve=False)
    skirting(x, 10, 1.045, 1, 0, 3)
for x in (11, 15):
    band(x, 4, 1, 1, 1, ends="ESW", tiled=False)


# 23, 30, 31. Rounded edges of the low lime walls and their light mosaic beds.
for x, z, length, facing in ((0, 23, 17, 0), (16, 1, 9, 1), (16, 14, 9, 1)):
    with frame(x, 0, z, facing, length):
        band(0, 0, 0, length, 1, ends="NESW", tiled=False)
        box("lime", 0, 1, 0, length, 4, 1, "lime", .024)
        box("inside", .02, 1, -.004, length-.02, 4, .04, "plaster_cafe", .008, carve=False)
        band(0, 4, 0, length, 1, True)
for x, z in ((1, 23), (16, 2)):
    column(x, z, "NESW", base=5, height=5)

# 5, 6, 32. The two-brick opening continues through the sill at floor level.
band(16, 0, 10, 1, 4, ends="EW")
for z in (10, 13):
    box("jamb", 16, 1, z, 17, 4, z+1, "ivory", .016, carve=False)
    mosaic(lambda u, v, h: (17+h, 1+2*v, z+u), 1, 1.5, True)
    mosaic(lambda u, v, h: (16+u, 1+2*v, 11+h if z == 10 else 13-h), 1, 1.5, True)
    band(16, 4, z, 1, 1, ends="ESW" if z == 10 else "ENW", tiled=False)
horseshoe(16, 5, 10, facing=1)


# 35, 36. A woven square grid interrupted by a diamond of diagonal wires.
def panel(x, y, z, facing=0):
    with frame(x, y, z, facing, 2):
        def wire(u, v, s, t, depth=.5, r=.014):
            rod("wire", (1+u, 3+2*v, depth), (1+s, 3+2*t, depth), r, "wire")

        for i in range(-6, 7):
            u = i/6
            gap = max(0, .92*(1-abs(u)/.64))
            for sign in (-1, 1):
                wire(u, sign*gap, u, sign*1.5)
        for i in range(-9, 10):
            v = i/6
            gap = max(0, .64*(1-abs(v)/.92))
            for sign in (-1, 1):
                wire(sign*gap, v, sign, v, .52, .026 if abs(i) == 9 else .014)
        for sign in (-1, 1):
            for side in (-1, 1):
                wire(.64*sign, 0, 0, .92*side, .513, .024)
            for i in range(1, 12):
                t = i/6-1
                wire(.32*(t-1), sign*.46*(t+1), .32*(t+1), sign*.46*(t-1), .51, .01)


for z in (10, 17):
    dado(1, z, 6, 0, True)
dado(6, 2, 4, 1, True)
repeat(pier, [(x, 5, z) for x, z in ((1, 1), (0, 2), (0, 23), (7, 1), (11, 1), (15, 1),
                                     (16, 1), (6, 2), (6, 5), (1, 10), (6, 10), (1, 17), (6, 17))])
repeat(panel, [(x, 5, z) for z in (10, 17) for x in (2, 4)])
panel(6, 5, 3, 1)


# 50, 59. One leather square per seat, seamed over a shared deep mattress.
def seat(x, y, z):
    def cover(u, v):
        s, t = 2*u-1, 2*v-1
        puff = max(0, (1-s*s)*(1-t*t))**.45
        folds = (.026*sin(35*u+3*t)*t**6 + .019*sin(23*v)*s**6)*puff
        dip = .07*sum(max(0, 1-28*((s-k)**2+t*t))**2 for k in (-.43, .43))
        return x+.012+1.976*u, y+.73+.27*puff+folds-dip, z+.99-.98*v

    sheet("hide", cover, 40, 24, "hide", 2, 1, .06)
    for k in (.285, .715):
        u, h, v = cover(k, .5)
        lathe("button", (u, v), [(.034, h-.02), (.031, h+.014), (0, h+.022)], "arm", 12)
    rod("welt", (x+1.985, y+.72, z+.01), (x+1.985, y+.72, z+.99), .019, "leather_tan")


for start, end in ((2, 10), (11, 17), (18, 23)):
    box("mattress", 1.01, 1, start+.012, 2.992, 1.74, end-.012, "hide", .071, carve=False)
    rod("welt", (2.985, 1.19, start+.05), (2.985, 1.19, end-.05), .017, "leather_tan")
repeat(seat, [(1, 1, z) for z in range(2, 23) if z not in (10, 17)])
repeat(cushion, [(1, 1.97, z) for z in range(2, 22) if z not in (10, 17)])


# 24, 29. Stitched drum seats and eight scalloped arches below a chased brass tray.
def pouf(x, y, z):
    lathe("pouf", (x, z), smooth_profile([(0, y), (.37, y), (.46, y+.12), (.48, y+.6),
          (.44, y+.79), (.28, y+.87), (.08, y+.8), (0, y+.76)], 4), "brocade", 40, 2.9)
    for h in (.13, .72):
        ring("cord", (x, y+h, z), .462, .014, "leather_tan")
    for i in range(10):
        t = i*tau/10
        sheet("seam", lambda u, v: (x+(.465-.42*u)*cos(t+.035*v),
              y+.72+.15*sin(pi*u)+.06*u, z+(.465-.42*u)*sin(t+.035*v)),
              10, 1, "hide", thick=.006)


def table(x, y, z):
    for i in range(8):
        t = tau*i/8
        u, v = x+.614*cos(t), z+.614*sin(t)
        lathe("leg", (u, v), [(0, y), (.082, y), (.078, y+.18), (.055, y+.27),
              (.06, y+1.08), (.095, y+1.2), (.09, y+1.72)], "iron", 12)
        ring("ferrule", (u, y+.21, v), .074, .013, "bronze")
        t += pi/8
        outline = [(-.238, 1.74), (.238, 1.74), (.238, 1.01)]
        outline += [(.184*cos(j*pi/16), 1.01+.42*sin(j*pi/16)) for j in range(17)]
        outline.append((-.238, 1.01))
        solid("apron", *[[(x+r*cos(t)-p*sin(t), y+h, z+r*sin(t)+p*cos(t))
                          for p, h in outline] for r in (.53, .61)], "iron", bevel=.009, carve=False)
    turn("tray", x, y, z, [(0, 1.72), (.59, 1.72), (.78, 1.79), (.908, 1.94),
         (.903, 2), (.86, 2), (.77, 1.92), (.68, 1.9), (0, 1.9)], "bronze")
    for r, h in ((.41, 1.907), (.67, 1.908), (.88, 2)):
        ring("chasing", (x, y+h, z), r, .011, "gold")
    for sign in (-1, 1):
        def chase(u, v):
            t = tau*u
            r = .54+sign*.094*sin(16*t)+.014*v
            return x+r*cos(t), y+1.914, z+r*sin(t)
        sheet("chasing", chase, 192, 1, "gold", thick=.004)


repeat(pouf, [(5.5, 1, 5.5), (4.5, 1, 11.5), (5.5, 1, 20.5)])
repeat(table, [(4, 1, z) for z in (4, 14, 20)])
tagine(4.4, 2.91, 20.37, .45, 1.75)
# 101. Two green stem glasses flank the stoppered decanter.
for x, z in ((3.83, 4.52), (4.2, 3.48)):
    turn("goblet", x, 2.91, z, [(0, 0), (.137, .02), (.12, .07), (.033, .16),
         (.022, .64), (.115, .88), (.165, 1.21), (.15, 1.24), (.106, .98), (0, .86)], "wine")
    ring("gilt", (x, 4.14, z), .159, .009, "gold")
bottle(4.02, 2.91, 4, .31, 1.73, "stoneware", True)
turn("stopper", 4.02, 4.58, 4, [(.075, 0), (.126, .12), (.08, .24), (0, .26)], "slip")


# 16, 17, 26. The standards beside the screens have hollow brass sockets.
def standard(x, y, z):
    turn("standard", x, y, z, [(0, 0), (.49, .02), (.536, .15), (.48, .34),
         (.23, .42), (.15, .55), (.125, 1.99), (.188, 2.1), (.12, 2.32),
         (.12, 2.71), (.215, 3.02), (.13, 3.49), (.206, 3.66), (.16, 3.8),
         (.15, 5.27), (.23, 5.41), (.19, 5.52), (.13, 5.45), (.11, 5.14), (0, 5.1)], "bronze")
    for h, r in ((.21, .517), (.48, .197), (2.1, .185), (3.66, .21), (5.43, .221)):
        ring("bead", (x, y+h, z), r, .019, "gold")


urn(7.5, 1, 5.5)
repeat(standard, [(6.5, 1, z) for z in (11.5, 16.5, 18.5)])
repeat(palm, [(8.5, 1, 10.5), (8.5, 1, 17.5), (14.5, 1, 21.5)])


# 27, 28. Octagonal glazed lamps, suspended from a hooked wall bracket.
def lantern(x, y, z, facing=0):
    with frame(x, y, z, facing):
        rod("rose", (.5, 4.35, -.01), (.5, 4.35, .065), .16, "bronze")
        rod("boss", (.5, 4.35, .05), (.5, 4.35, .13), .096, "gold")
        curve = smooth_profile([(.1, 4.35), (.27, 4.29), (.46, 3.96), (.53, 3.45), (.53, 2.37)], 5)
        for (d, h), (e, k) in zip(curve, curve[1:]):
            rod("crook", (.5, h, d), (.5, k, e), .022, "bronze")
        turn("finial", .5, 1.91, .53, [(0, 0), (.14, .04), (.105, .21), (.055, .25),
             (.086, .33), (.035, .51), (0, .54)], "gold")
        lathe("hood", (.5, .53), [(.45, 1.39), (.45, 1.48), (.29, 1.72), (.13, 1.98), (0, 2)], "bronze", 8)
        lathe("pane", (.5, .53), [(.252, .32), (.427, 1.42)], "pane", 8)
        turn("shoe", .5, .12, .53, [(0, 0), (.15, .06), (.28, .17), (.27, .24), (0, .24)], "bronze")
        for i in range(8):
            def point(r, h):
                return .5+r*cos(i*pi/4), h, .53+r*sin(i*pi/4)
            rod("lead", point(.255, .3), point(.435, 1.45), .024, "bronze")
            rod("spike", point(.433, 1.43), point(.44, 1.74), .016, "gold")
            rod("rib", point(.44, 1.46), point(.105, 1.97), .014, "gold")


repeat(lantern, [(1, 6, z) for z in (2, 11, 18)])
repeat(lambda x, y, z: lantern(x, y, z, 2), [(1, 6, z) for z in (9, 16)])
for z, sign in ((2, 1), (9, -1), (11, 1), (16, -1), (18, 1)):
    LAMPS.append(((1.54, 6.56, z+.5+.53*sign), .42, .24))
lantern(7, 6, 5, 1)
LAMPS.append(((8.03, 6.56, 5.5), .42, .24))


# 62, 63, 69, 70, 71. A low closed bar in front of the taller open cabinets.
repeat(shelves, [(x, 1, 1) for x in (8, 10, 12, 14)])
shelves(7, 1, 2, facing=1)
box("carcass", 7.02, 1, 4.015, 15.98, 2.85, 4.96, "door", .018)
for left, right in ((7, 9), (9, 10), (10, 12), (12, 14), (14, 16)):
    box("panel", left+.055, 1.11, 4.945, right-.055, 2.73, 4.993, "wood", .014, 0)
    for x in (left+.032, right-.032):
        box("stile", x-.028, 1, 4.94, x+.028, 2.85, 5, "arm", .009, 2, carve=False)
        for h in (1.17, 2.67):
            rod("pin", (x, h, 4.995), (x, h, 5.006), .015, "bronze")
for y in (1.06, 2.79):
    box("rail", 7, y-.06, 4.935, 16, y+.06, 5, "arm", .013)
box("worktop", 7, 2.84, 4, 16, 3, 5, "bronze", .025, carve=False)
rod("bullnose", (7, 2.92, 4.98), (16, 2.92, 4.98), .042, "gold")
register(9, 3, 4)
for x in (7.5, 15.5):
    candlestick(x, 3, 4.5)


# 33, 37, 56, 58, 60, 65, 66, 68. Brass shelves set into the tiled supports.
for x, y in ((8, 6), (8, 8), (12, 8)):
    box("shelf", x, y-.13, 1.04, x+3, y, 2, "bronze", .019, carve=False)
    rod("lip", (x, y-.067, 1.983), (x+3, y-.067, 1.983), .034, "gold")
    for p in (x+.09, x+2.91):
        rod("stay", (p, y-.64, 1.05), (p, y-.13, 1.75), .033, "bronze")


def dish(x, y, z, r=.45, mat="slip"):
    turn("dish", x, y, z, [(0, 0), (.46, .01), (.51, .06), (.78, .14), (.98, .28),
         (.97, .32), (.83, .28), (.58, .12), (0, .1)], mat, r)
    ring("edge", (x, y+.3, z), r*.974, .009, "bronze")


def stack(x, y, z):
    for i, (r, mat) in enumerate(((.45, "ink"), (.375, "slip"), (.306, "clay"), (.27, "slip"))):
        dish(x, y+.115*i, z, r, mat)


def labelled(x, y, z):
    bottle(x, y, z, .268, 2.02, "flask")
    sheet("label", lambda u, v: (x+.268*sin(1.95*u-.69), y+.33+.51*v,
          z+.268*cos(1.95*u-.69)), 24, 2, "paste", thick=.004)
    rod("cork", (x, y+1.94, z), (x, y+2.09, z), .08, "arm")


def conical(x, y, z):
    turn("carafe", x, y, z, [(0, 0), (.35, .02), (.37, .1), (.31, .33), (.098, 1.02),
         (.085, 1.21), (.15, 1.29), (.135, 1.38), (.081, 1.38), (.06, 1.21), (0, 1.12)], "flask")


repeat(labelled, [(8.5, 8, 1.5), (12.5, 3, 4.5)])
repeat(stack, [(8.49, 4.02, 1.5), (14.47, 3, 4.5)])
repeat(conical, [(9.62, 6, 1.45), (13.19, 3, 4.36)])
repeat(lambda x, y, z: bottle(x, y, z, .251, 1.32, "flask", True),
       [(10.38, 6, 1.55), (13.75, 3, 4.63)])
jar(10.47, 8, 1.5, .436, 1.49)
dish(10.49, 4.02, 1.5, .47)
turn("tureen", 9.5, 4.02, 1.5, [(0, 0), (.31, .08), (.46, .34), (.42, .62),
     (.34, .7), (.38, .79), (.3, .81), (.28, .63), (0, .32)], "ink")
dish(9.5, 4.59, 1.5, .325, "pewter")
turn("compote", 8.53, 6, 1.49, [(0, 0), (.26, .03), (.12, .23), (.14, .43),
     (.32, .62), (.36, .86), (.28, .85), (.18, .64), (0, .59)], "slip")
rod("pestle", (8.47, 6.62, 1.54), (8.71, 7.17, 1.4), .064, "wood")
dish(7.5, 4.02, 3.5, .47)
turn("cup", 7.5, 4.13, 3.5, [(0, 0), (.16, .01), (.192, .52), (.16, .54),
     (.145, .48), (.13, .09), (0, .06)], "stoneware")
ring("handle", (7.31, 4.43, 3.5), .093, .022, "bronze", (pi/2, 0, 0))
ring("rim", (7.5, 4.65, 3.5), .18, .012, "gold")
turn("pot", 12.52, 4.02, 1.5, [(0, 0), (.23, 0), (.25, .48), (.36, .61),
     (.33, .71), (.27, .61), (.19, .41), (0, .27)], "slip")
for k in (-1, 1):
    rod("spoon", (12.52, 4.37, 1.51), (12.52+.103*k, 5.2, 1.57), .024, "pewter")
    lathe("spoon_bowl", (12.52+.103*k, 1.57), [(0, 5.1), (.052, 5.24), (0, 5.38)], "pewter", 12)
dish(14.5, 4.02, 1.51, .43, "glaze")
for dx, dz, h in ((-.17, .08, .31), (.16, .11, .33), (.02, -.18, .32), (-.03, .01, .59)):
    x, z = 14.5+dx, 1.51+dz
    lathe("tomato", (x, z), [(.173*sin(pi*i/12), 4+h-.28*cos(pi*i/12)) for i in range(13)], "fruit", 20)
    rod("stem", (x, 4.25+h, z), (x+.026, 4.35+h, z), .018, "frond")

# Wicker sleeve around the turquoise demijohn, a covered dish and a red-edged box.
turn("demijohn", 12.5, 8, 1.5, [(0, 0), (.31, .05), (.41, .98), (.39, 1.28),
     (.12, 1.73), (.081, 2.39), (.11, 2.52), (.068, 2.59), (0, 2.54)], "glaze")
for i in range(11):
    ring("wicker", (12.5, 8.11+.111*i, 1.5), .333+.009*i, .03, "trim" if i%2 else "leather_blue")
for i in range(18):
    t = i*tau/18
    rod("reed", (12.5+.35*cos(t), 8.1, 1.5+.35*sin(t)),
        (12.5+.44*cos(t+.28), 9.26, 1.5+.44*sin(t+.28)), .012, "leather_blue")
tagine(13.5, 8, 1.5)
box("box", 14.17, 8, 1.09, 14.82, 8.67, 1.92, "leather_red", .027, carve=False)
for h in (8, 8.64):
    box("binding", 14.13, h, 1.065, 14.86, h+.073, 1.95, "stoneware", .01, carve=False)
box("spine", 14.14, 8, 1.9, 14.85, 8.7, 1.95, "stoneware", .01, carve=False)


# 57. Frosted glass at grazing angles, clear enough to see the snow through it.
def glass():
    n = Nodes("globe")
    clear = n.new("ShaderNodeBsdfTransparent")
    fresnel = n.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.48
    mix = n.new("ShaderNodeMixShader")
    n.put(n.math("ADD", .13, fresnel.outputs[0]), mix.inputs[0])
    n.put(clear.outputs[0], mix.inputs[1])
    n.put(n.surface(rgb("88BDCD"), .13, coat=.8), mix.inputs[2])
    return n.done(mix.outputs[0])


M["globe"] = glass()
turn("stand", 11.5, 3, 4.5, [(0, 0), (.275, 0), (.301, .1), (.24, .21),
     (.235, .38), (.302, .48), (.295, .56), (0, .56)], "wine")
for h in (3.12, 3.49):
    ring("trim", (11.5, h, 4.5), .292, .012, "bronze")
turn("snow", 11.5, 3.54, 4.5, [(0, 0), (.28, .04), (.27, .16), (.14, .24), (0, .26)], "paste")
repeat(lambda x, y, z: lathe("flake", (x, z), [(0, y-.025), (.013, y), (0, y+.025)], "milk", 6),
       [(11.5+.28*sin(i*3.1)*cos(i*2.4), 3.8+.84*((i*7)%24)/24,
         4.5+.28*sin(i*3.1)*sin(i*2.4)) for i in range(24)])
lathe("globe", (11.5, 4.5), [(.396*sin(pi*i/36), 4.11-.792*cos(pi*i/36)) for i in range(37)], "globe", 56)
turn("stopper", 11.5, 4.86, 4.5, [(0, 0), (.118, 0), (.095, .11), (.055, .15),
     (.076, .22), (0, .27)], "pewter")

bpy.context.view_layer.update()
key = light("SUN", "key", (9, 23, 16), "FFE9D2", 1.3, angle=pi/9)
aim(key, (5, 3, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
bake(a, WINDOW)

# No paintings required. The screens, trim, labels and textile patterns are built here.
