"""Room 8, the ticket office. Run in Blender with -- --out DIR [--samples N] [--light]."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, lathe, paint, picture_material, rod, scene, sheet, smooth_profile
from house_parts import LAMPS, aim, bake, book, fill, light, options, ring
from stone_parts import (arch, checked_floor, counter, globe_lamp, post, potted_plant,
                         register, shelf, stone_corner, stone_wall)

WINDOW = (-288, -224, 312, 304)
a = options()
FLOOR = 4


def print_stock(name, colour):
    file = "taquilla_" + name + ".png"
    return picture_material(name, file, .74) if (TEX / file).is_file() else paint(name, colour, .74)


M.update(ferry=print_stock("ferry", "498BA1"), routes=print_stock("routes", "384754"),
         shipping=print_stock("shipping", "AA7957"), monogram=print_stock("monogram", "946D56"),
         kraft=paint("kraft", "AE815F", .86, bump=.45), gum=paint("gum", "938C6D", .46),
         seat=paint("seat", "98231F", .32, bump=.22, coat=.48),
         blind=paint("blind", "AB1917", .72, bump=.38), binding=paint("binding", "9E1915", .42, coat=.24))

# 3,32. Light diamonds on the centre line. The sill (153) belongs to the arch.
checked_floor(1, 1, 12, 11, FLOOR, lambda i, j: (i + j) % 2 == 1)

# 1,2,4,5,28,33,34,38,39,40-43,57,59. Split the rear wall at the two recesses.
stone_wall("x", .5, 1, 11, 3, 14)
stone_wall("z", .5, 1, 12, 3, 6, False)
for start, end in ((1, 2), (4, 9), (11, 12)):
    stone_wall("z", .5, start, end, 6, 10, False)
stone_wall("z", .5, 1, 12, 10, 14)
for side, c in (("x", 12.5), ("z", 11.5)):
    stone_wall(side, c, 1, 2, 0, 6, False)
    post(side, c, 1.5, 6, 14, backing=-1)
for x, z, sx, sz, h in ((1, 1, -1, -1, 14), (12, 1, 1, -1, 14),
                        (1, 11, -1, 1, 14), (12, 11, 1, 1, 6)):
    stone_corner(x, z, sx, sz, 0, h)
stone_wall("x", 12.5, 2, 11, 0, 6)
stone_wall("z", 11.5, 2, 4, 0, 6)
stone_wall("z", 11.5, 8, 12, 0, 6)
stone_wall("z", 11.5, 4, 8, 0, 3, False)
for x in (4, 7):
    stone_wall("z", 11.5, x, x + 1, 3, 4, False)
# 10-12,15-20,23,25. Two clear cells, x=5..7.
arch("z", 11.5, 6)


def window(x):
    """72. A half-drawn roller blind, weighted hem and ring pull."""
    with frame(x, 6, 0):
        box("glass", 0, 0, .45, 2, 4, .49, "sky", 0)
        box("sill", 0, -.04, .42, 2, .09, 1.02, "worktop", .015, carve=False)
        for u in (0, 1.91):
            box("sash", u, .06, .46, u + .09, 4, .59, "violet", .012, carve=False)
            box("bracket", u, 3.52, .51, u + .09, 4, .86, "iron", .012, carve=False)
        box("rail", .08, .08, .48, 1.92, .19, .58, "nickel", .01, carve=False)
        rod("roller", (.04, 3.79, .71), (1.96, 3.79, .71), .105, "leather_red")
        sheet("blind", lambda u, v: (.06 + 1.88*u, 2.26 + 1.54*v,
                                      .606 + .009*sin(23*u + v)*((1-v)**2)), 36, 10, "blind", thick=.016)
        rod("hem", (.05, 2.26, .62), (1.95, 2.26, .62), .034, "leather_red")
        rod("pull", (1.08, 2.25, .63), (1.08, 1.28, .63), .014, "iron")
    ring("pull_ring", (x + 1.08, 7.18, .63), .068, .014, "nickel", (pi/2, 0, 0))


for x in (2, 9):
    window(x)


def poster(x, y, z, turn, w, h, mat):
    with frame(x, y, z, turn, w):
        box("backing", 0, 0, 0, w, h, .055, "reveal", .012, carve=False)
        for u in (0, w - .045):
            box("trim", u, 0, .05, u + .045, h, .084, "paste", .006, carve=False)
        for v in (0, h - .09):
            box("trim", .045, v, .05, w - .045, v + .09, .084, "paste", .006, carve=False)
        sheet(mat, lambda u, v: (.04 + (w-.08)*u, .08 + (h-.16)*v, .061), 1, 1, mat, thick=0)


poster(5.58, 8.86, 1, 0, 2.04, 2.74, "ferry")  # 155
poster(1, 6.72, 7.05, 1, 1.92, 4.64, "routes")  # 156

# 89. A half globe of light on the left wall, facing +x, ribbed as the standing lamps.
def wall_globe():
    z, y, x = 5.5, 11.08, 1.2
    rod("case", (1, y, z), (x, y, z), .51, "petrol")
    rod("bead", (x, y, z), (x + .04, y, z), .495, "nickel")

    def dome(u, v, r=.455):
        """u round the wall's normal, v from the wall to the front."""
        return x + .04 + r*sin(v), y + 2*r*cos(v)*cos(u), z - r*cos(v)*sin(u)

    glass = sheet("opal", lambda u, v: dome(2*pi*u, pi/2*v), 48, 16, "opal", thick=0)
    glass.visible_shadow = False
    for k in range(8):
        for i in range(8):
            rod("rib", dome(k*pi/4, i*pi/16, .458), dome(k*pi/4, (i+1)*pi/16, .458), .008, "nickel")
    LAMPS.append(((x + .75, y, z), .3, .3))


wall_globe()
potted_plant(1, FLOOR, 1, 2)  # 73
for x in (1, 11):
    globe_lamp(x, FLOOR, 10)  # 145


def stool(x, z, turn=None):
    """46-49. The pharmacy seat, turned to put the back against each wall."""
    with frame(x, FLOOR, z, turn or 0):
        for i in range(3):
            t = i*2*pi/3 + .28
            u, v = .5 + .39*cos(t), .5 + .39*sin(t)
            rod("leg", (u, .05, v), (.5 + .32*cos(t), 1.58, .5 + .32*sin(t)), .077, "nickel")
            rod("shoe", (u, 0, v), (u, .12, v), .08, "iron")
        lathe("seat", (.5, .5), smooth_profile([(0, 1.39), (.41, 1.4), (.48, 1.53),
              (.47, 1.87), (.37, 1.97), (0, 2)], 4), "seat", 48)
        lathe("piping", (.5, .5), [(.48, 1.61), (.49, 1.66), (.48, 1.7)], "leather_red", 48)
        if turn is not None:
            for s in (-1, 1):
                rod("stay", (.5+s*.31, 1.43, .74), (.5+s*.36, 2.63, .86), .039, "nickel")

            def pad(u, v):
                t = (u-.5)*2.34
                return .5+.49*sin(t), 2.36+.57*v+.07*cos(t), .75+.14*cos(t)

            sheet("back", pad, 24, 6, "seat", thick=.12)
            for i in range(16):
                rod("welt", pad(i/16, 1), pad((i+1)/16, 1), .024, "leather_red")


stool(1, 3, 3)
stool(4, 1)
for z in (7, 9):
    stool(11, z, 1)
for x in (2, 8, 10):
    stool(x, 10, 0)


def straight_counter(left, right):
    """65,68,100. Keep the pharmacy's five layers, shortening the end radii
    to tuck them against the walls and halving the depth about z=5.5.
    """
    before = set(scene.objects)
    counter(left, FLOOR, 4.5, 4)
    for obj in set(scene.objects) - before:
        for vertex in obj.data.vertices:
            p = vertex.co
            if p.x < left + 2:
                p.x = left + .06 + .06*(p.x - left - 1)
            else:
                p.x = right - .06 + .06*(p.x - left - 3)
            p.y = -5.5 + .5*(p.y + 5.5)
        obj.data.update()


straight_counter(1, 3)
straight_counter(5, 12)
register(7, 7, 5)  # 91
# 158. Hinged leaf over the staff passage, with a narrow joint at each end.
box("leaf", 3.02, 6.71, 5, 4.98, 6.98, 6, "violet", .018, carve=False)
box("laminate", 3.02, 6.89, 5, 4.98, 7, 6, "worktop", .012, carve=False)
for z in (5.14, 5.72):
    rod("hinge", (3, 7, z), (3, 7, z+.14), .024, "nickel")
    for x in (2.91, 3.02):
        box("strap", x, 6.99, z, x+.07, 7.01, z+.14, "nickel", .003, carve=False)

# 54. The short desk shares the counter edge, with legs at the window end.
box("desk_edge", 10, 6.71, 3, 12, 6.84, 5, "violet", .019, carve=False)
box("desk", 10, 6.82, 3, 12, 7, 5, "worktop", .02, carve=False)
for x in (10.16, 11.84):
    lathe("desk_leg", (x, 3.16), [(.12, 4), (.12, 4.12), (.09, 4.18), (.085, 6.52),
                                   (.14, 6.59), (.14, 6.72)], "nickel", 32)
    rod("foot", (x, 4, 3.16), (x, 4.08, 3.16), .122, "iron")

# 146. A small open ledger with the crease running towards the clerk.
box("cover", 11.01, 7, 4.13, 11.97, 7.055, 4.91, "petrol", .009, carve=False)
for side in (-1, 1):
    def leaf(u, v):
        return 11.49 + side*(.008 + .445*u), 7.13 + .148*sin(pi*u)**.8, 4.16 + .72*v

    lo, hi = sorted((11.49, 11.49 + side*.445))
    box("pages", lo, 7.05, 4.16, hi, 7.13, 4.88, "cream", .006, carve=False)
    page = sheet("leaf", leaf, 24, 3, "page", thick=.006)
    for loop in page.data.uv_layers.active.data:
        u, v = loop.uv
        loop.uv = (.5 - side*.5*u, v)

# 88,99. The shared book's local back edge is at z=13.08.
shelf(5, 6, 1, jars=False)
with frame(5, 6, 1.16 - 13.08):
    for x in (1.26, 1.425, 1.59):
        book(x, 0, .15, 1.45, .66, "binding")
    for x, angle in ((.04, 1), (.49, .68), (.87, .34)):
        book(x, 0, .15, 1.36, .66, "binding", angle)
        book(3-x-.15*cos(angle), 0, .15, 1.36, .66, "binding", -angle)
with frame(1, 7, 5.16 - 13.08):
    for x in (.47, .675, .88):
        book(x, 0, .14, 1.36, .66, "binding", -.74)

# 157. Two taped parcels, their side stamps facing the doorway.
for y, shift in ((4, .012), (6, .035)):
    with frame(1 + shift, y, 6.01):
        box("parcel", 0, 0, 0, .95, 1.99, .97, "kraft", .014, carve=False)
        box("fold", .01, 1.984, .477, .94, 1.997, .493, "reveal", 0, carve=False)
        sheet("seal", lambda u, v: (.41 + .13*u, 2, .01 + .95*v), 2, 4, "gum", thick=.004)
        sheet("shipping", lambda u, v: (.04 + .87*u, .14 + .53*v, .974), 1, 1, "shipping", thick=0)
        sheet("monogram", lambda u, v: (.954, .35 + 1.38*v, .89 - .81*u), 1, 1, "monogram", thick=0)

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFF4E8", 1.5, angle=radians(15))
aim(key, (10, 9, 3))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD3A2", 92*k, shadow_soft_size=size)
fill("A9ABB2", .5)
bake(a, WINDOW)

# Artwork, unprojected width:height, excluding the physical white trim.
# taquilla_ferry.png (3:2) -- bright cyan sky and sea, white passenger ferry at
# lower left with a black hull, rusty ochre quay at right, dark "10 K$" at upper right.
# taquilla_routes.png (4:5) -- dusky blue-green travel poster. A receding row of
# pale teal and mauve sails above two short white wakes. Large pale "BU" low down.
# taquilla_shipping.png (3.3:1) -- three black boxed handling glyphs in a row,
# upright arrows, fragile glass and keep dry, printed on warm ochre kraft.
# taquilla_monogram.png (7:6) -- almost black interlocked, mirrored B shapes with
# a common vertical stroke, nearly filling the muted brown cardboard side.
