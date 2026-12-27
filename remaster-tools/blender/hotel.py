"""Desert Island hotel, room 24. Bake the counter flap separately with --sprite 141."""
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, box, glow, lathe, paint, rod, scene, sheet, smooth_profile, solid, wood, woven
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import band, candlestick, earth, floor, lattice, mosaic, rug, tagine, turn, urn
from bazaar_parts import column, horseshoe, palm

WINDOW = (-536, -176, 568, 552)
a = options()
M.update(
    adobe=earth("hotel_plaster", "AE815F", "F0CDA4"),
    lime=earth("lime", "898682", "DFDBD1", True),
    void=glow("void", "000000", 0),
    mesh=paint("mesh", "302C29", .48, .55),
    pane=glow("pane", "80C7D3", .84),
    walnut=wood("walnut", "140F15", "2A1D23", "4D3531"),
    damask=lattice("damask", "85523D", "70A7A7", .21),
    towel=woven("towel", "D6CFC8", "FFFCF5", 85),
    cup=paint("cup", "095457", .2, .38, coat=.6),
    silver=paint("silver", "C4AB9F", .3, .72, coat=.4),
    mat=paint("mat", "796C71", .88, bump=.65))


def repeat(build, places):
    """Build the first at its grid position. Share meshes and copy modifiers and parent."""
    first, *others = places
    before = set(scene.objects)
    build(*first)
    parts = set(scene.objects) - before
    for at in others:
        delta = P(*at) - P(*first)
        for obj in parts:
            copy = obj.copy()
            copy.location += delta
            scene.collection.objects.link(copy)


# 18, 21, 53. Two parallel lines turn into the recess outside the L-shaped bar.
floor(1, 1, 1, 21, 20)
floor(3, 1, 0, 2, 1)
box("flap_mat", 2, .98, 6, 4, 1.004, 7, "mat", .003, carve=False)


def border(path):
    def offset(d):
        for i, (x, z) in enumerate(path):
            u, v = path[i-1]
            r, s = path[(i+1) % len(path)]
            yield x+d*((v > s)-(v < s)), z+d*((r > u)-(r < u))

    for start in (.012, .72):
        for width, mat in ((.075, "ink"), (.125, "sea"), (.075, "ink")):
            outer, inner = list(offset(start)), list(offset(start+width))
            for i in range(len(path)):
                corners = outer[i-1], outer[i], inner[i], inner[i-1]
                solid("inlay", *[[(x, y, z) for x, z in corners] for y in (.96, 1.002)],
                      mat, bevel=.001, carve=False)
            start += width


border([(1, 1), (6, 1), (6, 6), (1, 6)])
border([(7, 1), (22, 1), (22, 21), (1, 21), (1, 7), (7, 7)])


# 1, 2, 10, 14. Tiled courses between braided bands. Keep the sill clear of the arch.
def dado(x, y, z, w, d, sides, h=2):
    box("setting", x, y, z, x+w, y+h, z+d, "ivory", .013, carve=False)
    for side, length, face in (
            ("S", w, lambda u, v, t: (x+u, y+2*v, z+d+t)),
            ("E", d, lambda u, v, t: (x+w+t, y+2*v, z+u)),
            ("N", w, lambda u, v, t: (x+u, y+2*v, z-t)),
            ("W", d, lambda u, v, t: (x-t, y+2*v, z+u))):
        if side in sides:
            mosaic(face, length, h/2, True)


def base(x, z, w, d, sides, sill=False):
    band(x, 1, z, w, d, ends=sides, tiled=False)
    dado(x, 2, z, w, d, sides)
    band(x, 4, z, w, d, True, sides, tiled=sill)


def post(x, y, z):
    for h in (y, y+3):
        dado(x, h, z, 1, 1, "ES")
        band(x, h+2, z, 1, 1, ends="ES", tiled=h > y)


base(0, 0, 1, 22, "ES", True)
for x, w in ((1, 2), (5, 11), (18, 5)):
    base(x, 0, w, 1, "ESW")
for x, w in ((2, 1), (5, 1), (7, 7), (20, 2)):
    box("render", x, 5, 0, x+w, 10, 1, "adobe", .018)
    band(x, 10, 0, w, 1, ends="S")
repeat(post, [(0, 5, z) for z in (0, 1, 6, 11, 16, 21)] +
       [(x, 5, 0) for x in (1, 6, 14, 19, 22)] +
       [(22, 5, 13), (22, 5, 18), (14, 5, 21), (19, 5, 21)])


# 4-9, 22, 32. Four blind windows and three open passages.
def arch(x, y, z, facing):
    horseshoe(x, y, z, facing)
    w, d = (1, 4) if facing else (4, 1)
    band(x, y+5, z, w, d, ends="EW" if facing else "NS")


def window(x, y, z):
    arch(x, y, z, 1)
    box("night", x-.02, y, z, x-.005, y+5, z+4, "void", 0)


repeat(window, [(0, 5, z) for z in (2, 7, 12, 17)])
for x, z, facing in ((15, 0, 0), (15, 21, 0), (22, 14, 1)):
    arch(x, 5, z, facing)
    w, d = (1, 4) if facing else (4, 1)
    band(x, 0, z, w, d, ends="EW" if facing else "NS")
    if z:
        for i in (0, 3):
            u, v = x+i*(1-facing), z+i*facing
            sides = ("EWS" if not i else "EWN") if facing else ("NSE" if not i else "NSW")
            dado(u, 1, v, 1, 1, sides, 3)
            band(u, 4, v, 1, 1, ends=sides, tiled=False)


# 23, 30, 31. Cool lime outside, ochre inside.
for x, z, w, d, sides in ((1, 21, 14, 1, "NS"), (19, 21, 4, 1, "NSE"),
                           (22, 1, 1, 13, "EW"), (22, 18, 1, 3, "EW")):
    band(x, 0, z, w, d, ends=sides, tiled=False)
    box("lime", x, 1, z, x+w, 4, z+d, "lime", .022)
    box("lining", x-.005, 1, z-.005, x+(w if d == 1 else .04), 4,
        z+(d if w == 1 else .04), "adobe", .008, carve=False)
    band(x, 4, z, w, d, True, sides)


# 35, 36. A square net interrupted by a tightly woven diamond. One mesh per bay.
def screen(x, y, z, across, width=2):
    bm = bmesh.new()

    def bar(u, v, s, t, depth=0, radius=.013):
        def point(i, j):
            return P(x+i if across else x+depth, y+2*j, z+depth if across else z+i)
        p, q = point(u, v), point(s, t)
        rot = (q-p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius, radius2=radius,
                              depth=(q-p).length, matrix=Matrix.Translation((p+q)/2) @ rot)

    for h in (0, .54, 2.46, 3):
        bar(0, h, width, h, 0, .033)
    for i in range(width*5+1):
        u = i/5
        cut = max(0, .92*(1-abs(u-1)/.64)) if width == 2 else 0
        bar(u, 0, u, 1.5-cut)
        bar(u, 1.5+cut, u, 3)
    for j in range(1, 16):
        v = j*3/16
        cut = max(0, .64*(1-abs(v-1.5)/.92)) if width == 2 else 0
        bar(0, v, width/2-cut, v, .016)
        bar(width/2+cut, v, width, v, .016)
    if width == 2:
        for sign in (-1, 1):
            for i in range(-8, 9):
                f = i/8
                bar(1+.32*(f-1), 1.5+sign*.46*(f+1), 1+.32*(f+1), 1.5+sign*.46*(f-1),
                    .01*sign, .027 if abs(i) == 8 else .012)
    add("grille", bm, "mesh", smooth=True)


repeat(lambda *p: screen(*p, True), [(x, 5, 21.035) for x in (1, 3, 5, 7, 9, 11, 20)])
screen(13, 5, 21.035, True, 1)
repeat(lambda *p: screen(*p, False), [(22.035, 5, z) for z in (1, 3, 5, 7, 9, 11, 19)])


# 11. Only the corner column has a tiled cap. The other two end in brass.
def shaft(x, y, z):
    lathe("shaft", (x, z), [(.29, y+.36), (.29, y+4.38)], "faience", 64, 7*.32)
    for h, sign in ((y, 1), (y+4.75, -1)):
        profile = [(0, 0), (.42, 0), (.46, .1), (.45, .23), (.32, .39), (.29, .5), (0, .5)]
        if sign < 0:
            profile = [(r, -v) for r, v in reversed(profile)]
        turn("capital", x, h, z, profile, "bronze")
        for v, r in ((.14, .46), (.38, .33)):
            ring("beading", (x, h+sign*v, z), r, .018, "gold")


repeat(shaft, [(1.5, 5, 6.5), (6.5, 5, 1.5)])
column(22, 21, "ES", base=5, height=5)
band(0, 0, 21, 1, 1, ends="ES", tiled=False)
band(22, 0, 0, 1, 1, ends="ES", tiled=False)


# 39. The rails curl back over the lip of a recessed panel.
box("recess", 3, 1, 0, 5, 10.96, .18, "adobe", .018)
band(3, 1, 0, 2, .18, ends="S", tiled=False)
band(3, 10, 0, 2, .18, ends="S", tiled=False)
for x in (3.38, 4.62):
    box("socket", x-.16, 1, .58, x+.16, 1.12, .98, "bronze", .02, carve=False)
    rod("rail", (x, 1.1, .8), (x, 9.65, .8), .085, "bronze")
    for h in (1.17, 4.37, 9.58):
        ring("ferrule", (x, h, .8), .086, .022, "gold")
    arc = [(x, 9.65+.98*sin(i*pi/32), .18+.62*cos(i*pi/32)) for i in range(17)]
    for p, q in zip(arc, arc[1:]):
        rod("hook", p, q, .085, "bronze")
    rod("boss", (x, 10.63, .16), (x, 10.63, .24), .14, "gold")
for i in range(13):
    h = 1.55+i*.66
    rod("rung", (3.38, h, .8), (4.62, h, .8), .048, "bronze")


# 27. Wall lanterns on swan-neck brackets.
def lantern(x, y, z):
    rod("rose", (x-.52, y+4.46, z), (x-.4, y+4.46, z), .145, "bronze")
    curve = smooth_profile([(-.42, 4.46), (-.18, 4.34), (-.03, 3.99), (0, 3.5), (0, 2.45)], 5)
    for (d, h), (e, k) in zip(curve, curve[1:]):
        rod("crook", (x+d, y+h, z), (x+e, y+k, z), .024, "bronze")
    turn("finial", x, y+1.94, z, [(0, 0), (.14, .04), (.105, .21), (.055, .25),
         (.086, .33), (.035, .51), (0, .54)], "gold")
    lathe("hood", (x, z), [(.45, y+1.39), (.45, y+1.48), (.29, y+1.72),
                             (.13, y+1.98), (0, y+2)], "bronze", 8)
    lathe("lantern", (x, z), [(.252, y+.32), (.427, y+1.42)], "pane", 8)
    turn("shoe", x, y+.12, z, [(0, 0), (.15, .06), (.28, .17), (.27, .24), (0, .24)], "bronze")
    for i in range(8):
        def point(r, h):
            return x+r*cos(i*pi/4), y+h, z+r*sin(i*pi/4)
        rod("lead", point(.255, .3), point(.435, 1.45), .024, "bronze")
        rod("spike", point(.433, 1.43), point(.44, 1.74), .016, "gold")
        rod("rib", point(.44, 1.46), point(.105, 1.97), .014, "gold")


repeat(lantern, [(1.5, 6, z) for z in (11.5, 16.5)])
for z in (11.5, 16.5):
    LAMPS.append(((2, 6.65, z), .42, .24))


# 16, 17, 26, 37. The hotel's standards are taller than the shop's.
urn(1.5, 1, 7.5)
tagine(7.5, 1, 1.5)
repeat(palm, [(14.5, 1, 2.5), (20.5, 1, 2.5)])


def standard(x, y, z):
    before = set(scene.objects)
    candlestick(x, y, z)
    LAMPS.pop()
    foot = P(x, y, z)
    stretch = Matrix.Translation(foot) @ Matrix.Diagonal((1, 1, 1.12, 1)) @ Matrix.Translation(-foot)
    for obj in set(scene.objects) - before:
        obj.data.transform(stretch)


standards = [(10.5, 1, 5.5), (7.5, 1, 13.5), (1.5, 1, 20.5)]
repeat(standard, standards)
for x, y, z in standards:
    LAMPS.append(((x, y+5.94, z), .2, .24))


# 24, 25, 29. Buttoned drum poufs and scalloped walnut stands on three kilims.
def pouf(x, y, z):
    profile = [(0, 0), (.39, 0), (.47, .08), (.49, .24), (.49, .63), (.46, .78),
               (.4, .87), (.26, .95), (.12, .94), (.05, .86), (0, .85)]
    lathe("pouf", (x, z), [(r, y+h) for r, h in smooth_profile(profile, 4)], "damask", 64, 3.15)
    for h, r in ((.12, .48), (.72, .478), (.83, .44)):
        ring("piping", (x, y+h, z), r, .013, "braid" if h == .72 else "silk")
    for i in range(8):
        t = i*pi/4
        sheet("dart", lambda u, v: (x+(.07+.37*u)*cos(t+.035*v),
              y+.88+.075*sin(pi*u)-.06*u**4, z+(.07+.37*u)*sin(t+.035*v)), 12, 1, "silk", thick=.006)
    lathe("button", (x, z), [(.064, y+.86), (.058, y+.92), (0, y+.935)], "bronze", 16)


def table(x, y, z):
    for i in range(8):
        t = tau*i/8+.12
        u, v = x+.59*cos(t), z+.59*sin(t)
        lathe("leg", (u, v), [(0, y), (.085, y), (.1, y+.1), (.082, y+.24),
              (.08, y+.91), (.12, y+1.13), (.1, y+1.27), (.12, y+1.59)], "walnut", 16)
        ring("shoe", (u, y+.12, v), .095, .012, "bronze")
        def apron(a, b):
            angle = t+a*pi/4
            bottom = 1.03+.36*sin(pi*a)**.62
            return x+.589*cos(angle), y+bottom+(1.65-bottom)*b, z+.589*sin(angle)
        sheet("apron", apron, 16, 2, "walnut", thick=.065)
    lathe("seat", (x, z), [(0, y+1.54), (.66, y+1.54), (.68, y+1.65), (0, y+1.66)], "walnut", 64)
    lathe("salver", (x, z), [(0, y+1.66), (.72, y+1.66), (.8, y+1.7), (.92, y+1.92),
          (.94, y+1.99), (.9, y+2), (.77, y+1.79), (.71, y+1.76), (0, y+1.76)], "bronze", 96)
    for r, h in ((.92, 1.99), (.73, 1.77), (.67, 1.765), (.4, 1.765)):
        ring("chasing", (x, y+h, z), r, .012, "gold")
    for i in range(32):
        t = i*tau/32
        rod("flute", (x+.8*cos(t), y+1.845, z+.8*sin(t)),
            (x+.89*cos(t), y+1.993, z+.89*sin(t)), .014, "gold")


repeat(lambda x, y, z: rug(x, y, z, 5, 4), [(9, 1, 4), (10, 1, 10), (3, 1, 13)])
repeat(table, [(12, 1.025, 6), (12, 1.025, 12), (5, 1.025, 15)])
repeat(pouf, [(x+.5, 1.025, z+.5) for x, z in ((11, 4), (11, 7), (1, 11), (13, 11), (5, 13),
                                               (11, 13), (13, 13), (3, 15), (6, 15), (1, 16))])

# 49. Five piles on a single shelf. A rolled return and a tucked edge on each fold.
box("shelf", 1, 3.08, 1, 2, 3.36, 6, "bronze", .026, carve=False)
rod("shelf_lip", (1.98, 3.25, 1), (1.98, 3.25, 6), .038, "gold")
for z in (1.27, 5.73):
    rod("brace", (1, 2.44, z), (1.82, 3.12, z), .045, "bronze")
    rod("plate", (1.01, 2.38, z), (1.01, 3.16, z), .067, "bronze")


def towel(x, y, z):
    box("fold", x-.37, y, z-.374, x+.37, y+.265, z+.374, "towel", .045, carve=False, segments=5)
    rod("rolled_fold", (x-.32, y+.133, z+.33), (x+.32, y+.133, z+.33), .067, "towel")
    sheet("hem", lambda u, v: (x+.369+.005*sin(13*u), y+.11+.052*v+.014*sin(7*u),
          z-.31+.62*u), 20, 2, "linen", thick=.006)


repeat(towel, [(1.52+.023*sin(j+3*i), 3.36+.263*j, 1.99+.84*i+.021*cos(5*j+i))
               for i, count in enumerate((6, 3, 4, 3, 2)) for j in range(count)])
sheet("turned_corner", lambda u, v: (1.17+.69*u, 4.18+.16*u*v+.02*sin(6*u),
      2.5+.66*v*(1-.83*u)), 18, 12, "mat", thick=.025)


# 55, 95, 102, 103. The moving leaf bridges x=2..4 at the same height as the brass.
TOP = 4.32
base(1, 6, 1, 1, "ES", True)
base(6, 1, 1, 1, "ESW", True)


def worktop(x, z, w, d):
    box("brass_top", x, 4.07, z, x+w, TOP, z+d, "bronze", .022, carve=False)
    rod("front_roll", (x, 4.19, z+d-.026), (x+w, 4.19, z+d-.026), .051, "gold")
    rod("side_roll", (x+w-.026, 4.19, z), (x+w-.026, 4.19, z+d), .051, "gold")


for x, z, w, d, sides in ((4, 6, 3, 1, "ESNW"), (6, 2, 1, 4, "EW")):
    band(x, 1, z, w, d, ends=sides, tiled=False)
    dado(x, 2, z, w, d, sides, 1.25)
    band(x, 3.25, z, w, d, ends=sides, tiled=False)
    worktop(x, z, w, d)


def drape(u, v):
    # Follow the rounded lip before dropping vertically, with a loose lower hem.
    ripple = .017*sin(17*v+2*u)+.009*cos(29*v)
    if u < .6:
        x, h = 5.91+1.05*u/.6, TOP+.062
    elif u < .7:
        t = (u-.6)*5*pi
        x, h = 6.96+.12*sin(t), TOP+.062-.24*(1-cos(t))
    else:
        f = (u-.7)/.3
        x, h = 7.08+.035*f, TOP-.178-.99*f+.046*f*sin(7*v)
    return x+ripple*u, h+ripple*(1-u)*2, 4.61+.77*v+.04*sin(4*u)


sheet("bar_towel", drape, 60, 30, "towel", thick=.022)
for v in (.04, .94):
    sheet("selvedge", lambda u, t: drape(u, v+.018*t), 60, 2, "linen", thick=.027)


def goblet(x, y, z):
    profile = [(0, 0), (.092, 0), (.103, .045), (.04, .12), (.023, .2),
               (.023, .6), (.053, .68), (.144, .85), (.17, 1.08), (.157, 1.16),
               (.138, 1.15), (.143, 1.02), (.11, .88), (0, .78)]
    lathe("goblet", (x, z), [(r, y+h) for r, h in smooth_profile(profile, 3)], "cup", 28)
    for h, r in ((.04, .099), (.64, .04), (1.15, .154)):
        ring("gilt", (x, y+h, z), r, .008, "gold")


glasses = [(4.25, 6.61), (4.67, 6.38), (5.18, 6.5), (5.37, 6.21), (5.71, 6.39),
           (6.28, 3.58), (6.65, 3.39), (6.33, 2.78), (6.32, 2.31), (6.73, 2.55)]
repeat(goblet, [(x, TOP, z) for x, z in glasses] + [(11.99, 2.785, 6.35), (12.22, 2.785, 5.43)])

# 101. A silver flask with a separate stopper between the two stemmed bowls.
turn("carafe", 12.22, 2.785, 5.95, [(0, 0), (.2, .02), (.29, .21), (.29, .49),
     (.23, .74), (.072, 1), (.05, 1.21), (.086, 1.27), (0, 1.29)], "silver")
turn("stopper", 12.22, 4.04, 5.95, [(0, 0), (.13, .1), (.12, .29), (0, .4)], "gold")


def flap():
    worktop(2.03, 6.015, 1.97, .97)
    for z in (6.19, 6.81):
        rod("hinge", (3.973, 4.29, z-.09), (3.973, 4.29, z+.09), .039, "brass")
        box("strap", 3.83, 4.31, z-.057, 3.97, 4.334, z+.057, "brass", .004, carve=False)
    return (1551, 1043, 3328), (-122, 29, -44, 75)


bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.3, angle=pi/9)
aim(key, (8, 9, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {141: flap}[a.sprite]()
    for obj in room:
        obj.visible_camera = False
    bake(a, window, at=at)

# Painter's list: none. The woven diamonds, tilework and floor inlays are procedural.
