"""Desert Island, room 38. blender -b --factory-startup -P observatorio.py -- --out DIR"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import (M, P, TEX, Nodes, add, box, frame, glow, lathe, paint, picture_material,
                       rod, sheet, smooth_profile, solid, wood)
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import band, bottle, cushion, earth, floor, mosaic, pier, skirting, tagine, turn, urn, wall

WINDOW = (-296, -248, 400, 392)
a = options()
tau = math.tau


def painting(name, colour):
    if name == "chalkboard" and a.grm == 0:     # block 82, from the third chapter on
        name = "chalkboard_2"
    file = "observatorio_" + name + ".png"
    return picture_material(name, file, .82) if (TEX / file).is_file() else paint(name, colour, .82)


def diamonds():
    """White slip trailed over blue tiles before the last firing."""
    n = Nodes("faience")
    uv = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), uv.inputs[0])
    m = n.math

    def stripe(op):
        t = m(op, uv.outputs[0], uv.outputs[1])
        return m("ABSOLUTE", m("SINE", m("MULTIPLY", t, math.pi / .32)))

    p, q = stripe("ADD"), stripe("SUBTRACT")
    seam = m("MINIMUM", p, q)
    c = n.ramp(seam, (0, "546D70"), (.06, "D4ECE3"), (.18, "B6D7CF"),
               (.22, "377F89"), (.85, "61A7AB"), (.97, "ACD3CA"))
    grain = n.noise(n.uv(), 38, 4)
    return n.done(n.surface(c, .29, n.bump(grain, .18, .008, n.bump(seam, .3, .012)), coat=.48))


M.update(
    lowwall=earth("lowwall", "A87F60", "EBC59B"),
    faience=diamonds(), lime=earth("lime", "97918C", "DDD9CB"),
    ink=paint("ink", "19353F", .42, coat=.25), chalkboard=painting("chalkboard", "151416"),
    chart=painting("chart", "D6C9B9"), copper=paint("copper", "A26444", .41, .18, bump=.36, coat=.22),
    barrel=paint("barrel", "526D79", .29, .55, coat=.38), rim=paint("rim", "263740", .34, .6),
    lens=paint("lens", "102138", .11, .38, coat=.85), chest=paint("chest", "385F67", .44, coat=.3),
    ash=wood("ash", "AF785E", "D69976", "F1C8A1"), rope=paint("rope", "AE7852", .85, bump=.68),
    walnut=wood("walnut", "532F20", "77472E", "A27044"), indicator=glow("indicator", "F7FFBF", 1.8),
    engine=paint("engine", "86BAC2", .38, .25, bump=.25, coat=.3, dirt=.3), engine_dark=paint("engine_dark", "2B4A52", .45, .4, bump=.2, dirt=.4),
    blade=paint("blade", "D8D0BC", .4, .2, bump=.15), fan_back=paint("fan_back", "20301F", .7), rubber=paint("rubber", "17181C", .6, bump=.15),
    bulb=glow("bulb", "7FE3FF", 2.4), button=glow("button", "FF3A24", 1.6),
)
n = Nodes("sea_glass")
glass = n.new("ShaderNodeBsdfPrincipled")
glass.inputs["Transmission Weight"].default_value = .78
glass.inputs["Roughness"].default_value = .15
glass.inputs["Base Color"].default_value = (.46, .74, .74, 1)
M["sea_glass"] = n.done(glass.outputs[0])


# Horizontal turnings and irregular spheres from den.py, which bakes on import.
def axes(way):
    """Out of a wall that looks to way, and the two directions in it, up last. Blender's."""
    return (Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))) if way == "z" else (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))


def turned(name, at, way, profile, mat, steps=64, arc=(0, tau), repeat=5):
    """Turn (radius, height) pairs around an axis out of the wall. arc leaves a sector."""
    out, side, up = axes(way)
    c, bm = P(*at), bmesh.new()
    uv = bm.loops.layers.uv.verify()
    ts = [arc[0] + (arc[1] - arc[0]) * k / steps for k in range(steps + 1)]
    V = [[bm.verts.new(c + out * h + (side * math.cos(t) + up * math.sin(t)) * r) for t in ts] for r, h in profile]
    for i in range(len(V) - 1):
        for k in range(steps):
            f = bm.faces.new((V[i][k], V[i][k + 1], V[i + 1][k + 1], V[i + 1][k]))
            for l, (u, v) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (u / steps * repeat, v / max(1, len(V) - 1))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = add(name, bm, mat, smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def ball(name, at, r, mat, flat=1.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1)
    bm.transform(Matrix.Translation(P(*at)) @ Matrix.Diagonal((r, r, r*flat, 1)))
    return add(name, bm, mat, smooth=True)


# 11. Salon columns stretched between the lower cap and the gallery soffit.
def column(x, z):
    # 11. Seven repeats close the glaze pattern at the back of the shaft.
    x, z = x+.5, z+.5
    lathe("shaft", (x, z), [(.297, 5.36), (.29, 9.64)], "faience", 96, 7*.32)
    for y, sign in ((5, 1), (10, -1)):
        profile = [(0, 0), (.44, 0), (.48, .09), (.475, .23), (.42, .32),
                   (.35, .37), (.32, .48), (.29, .5), (0, .5)]
        if sign < 0:
            profile = [(r, -h) for r, h in reversed(profile)]
        turn("capital", x, y, z, profile, "bronze")
        for h, r in ((.14, .475), (.38, .346), (.47, .307)):
            ring("beading", (x, y+sign*h, z), r, .016, "gold")


# 1, 2, 39, 53. The ladder well continues below the back wall.
floor(5, 1, 5, 11, 9)
floor(7, 1, 4, 2, 1)
for x, z, w, d in ((4, 5, 1, 9), (5, 4, 2, 1), (9, 4, 7, 1), (7, 3, 2, 1)):
    box("plaster", x, 1, z, x+w, 10, z+d, "lowwall", .018)
    if w == 1:
        mosaic(lambda u, v, h: (5+h, 2+2*v, 5+u), d, 1, True)
        for y in (1, 4):
            skirting(5, y, 14, 0, -1, d)
    else:
        mosaic(lambda u, v, h: (x+u, 2+2*v, z+d+h), w, 1, True)
        for y in (1, 4):
            skirting(x, y, z+d, 1, 0, w)
for x in (7, 8.86):
    box("well_return", x, 1, 4, x+.14, 10, 5, "lowwall")
for x in (7.4, 8.6):
    turn("shoe", x, 1, 4.77, [(0, 0), (.22, 0), (.21, .12), (.13, .2), (.09, .3)], "bronze")
    rod("upright", (x, 1.15, 4.77), (x, 10.04, 4.77), .092, "bronze")
    sheet("crook", lambda u, v: (x+.092*math.cos(v*tau),
          10.04+2*(.48+.092*math.sin(v*tau))*math.sin(u*tau/4),
          4.29+(.48+.092*math.sin(v*tau))*math.cos(u*tau/4)), 24, 24, "bronze", thick=0)
    rod("socket", (x, 11, 4.29), (x, 11, 4.03), .098, "bronze")
for j in range(13):
    y = 1.56+j*.73
    rod("rung", (7.4, y, 4.77), (8.6, y, 4.77), .041, "bronze")
    for x in (7.51, 8.49):
        rod("ferrule", (x-.04, y, 4.77), (x+.04, y, 4.77), .062, "gold")

# 10, 16, 23, 30, 31. Cut faces are limewashed, with warm reveals.
for x, z, w, d, sides in ((3, 14, 9, 1, "NSW"), (16, 1, 1, 14, "EWNS")):
    band(x, 0, z, w, d, ends=sides, tiled=False)
    box("limewash", x, 1, z, x+w, 4, z+d, "lime", .018)
    band(x, 4, z, w, d, True, ends=sides)
band(13, 0, 14, 2, 1, ends="NS")
for x in (12, 15):
    pier(x, 0, 14)
    urn(x+.5, 5, 14.5)
for x, z, w, d in ((3, 14, 2, 1), (16, 1, 1, 4)):
    box("high_lime", x, 5, z, x+w, 10, z+d, "lime", .02)
    if w == 1:
        box("return", x, 5, z+d-.06, x+w, 10, z+d+.005, "lowwall", .012)
    else:
        box("return", x+w-.06, 5, z, x+w+.005, 10, z+d, "lowwall", .012)
for i in (5, 6):
    column(i, 14)
    column(16, i)

# 18-21. Continuous gallery, with a two by two opening and mitred double inlay.
for x, z, w, d in ((4, 2, 13, 2), (4, 4, 3, 2), (9, 4, 8, 2), (4, 6, 13, 1),
                   (4, 7, 5, 4), (4, 11, 3, 4), (3, 14, 1, 1), (16, 1, 1, 1)):
    floor(x, 11, z, w, d)
for x, z, dx, dz, length in ((3, 15, 1, 0, 4), (7, 15, 0, -1, 4), (7, 11, 1, 0, 2),
                              (9, 11, 0, -1, 4), (9, 7, 1, 0, 8), (17, 7, 0, -1, 6),
                              (7, 4, 1, 0, 2), (7, 6, 0, -1, 2)):
    skirting(x, 10, z, dx, dz, length)


def inlay(path, y):
    for offset, width, mat in ((0, .1, "ink"), (.1, .18, "sea"), (.28, .1, "ink")):
        inner, outer = (path(.025+offset+t) for t in (0, width))
        for i in range(1, len(inner)):
            pts = [inner[i-1], inner[i], outer[i], outer[i-1]]
            solid("inlay", [(x, y-.025, z) for x, z in pts], [(x, y+.003, z) for x, z in pts],
                  mat, bevel=.001, carve=False)


inlay(lambda s: [(4+s, 2+s), (17-s, 2+s), (17-s, 7-s), (9-s, 7-s),
                 (9-s, 11-s), (7-s, 11-s), (7-s, 15-s), (4+s, 15-s), (4+s, 2+s)], 11)
inlay(lambda s: [(4, 14+s), (6+s, 14+s), (6+s, 10+s), (8+s, 10+s), (8+s, 6+s),
                 (7-s, 6+s), (7-s, 4-s), (9+s, 4-s), (9+s, 6+s), (16+s, 6+s), (16+s, 2)], 11)
inlay(lambda s: [(5+s, 14), (5+s, 5+s), (7, 5+s)], 1)
inlay(lambda s: [(9, 5+s), (16, 5+s)], 1)

# 42, 43, 63. Full-height breaks on either side of the telescope.
wall(3, 1, 1, 5, 19, 11, "ES")
wall(4, 1, 13, 1, 19, 11, "ES")
wall(3, 9, 1, 6, 19, 11, "ENS")
band(3, 11, 6, 1, 3, ends="E", tiled=False)
box("sill", 3, 12, 6, 4, 12.93, 9, "walnut", .04)
box("sill_lip", 3, 12.87, 6, 4.01, 13, 9, "bronze", .02)

# 72, 73, 76-81. Two ropes through each turned stanchion.
posts = [(4.5, 14.5), (6.5, 14.5), (6.5, 12.5), (6.5, 10.5), (8.5, 10.5),
         (8.5, 8.5), (8.5, 6.5), (10.5, 6.5), (12.5, 6.5), (14.5, 6.5),
         (16.5, 6.5), (16.5, 4.5), (16.5, 2.5)]
for x, z in posts:
    turn("stanchion", x, 11, z, [(0, 0), (.14, 0), (.125, .13), (.083, .21), (.076, 2.6),
         (.125, 2.68), (.124, 2.81), (0, 2.88)], "iron")
    for y in (12.31, 13.67):
        ring("binding", (x, y, z), .092, .021, "brass")
for (x, z), (xx, zz) in zip(posts, posts[1:]):
    for y in (12.31, 13.67):
        def cord(u, v):
            r = .039+.003*math.sin(3*tau*v+u*24*tau)
            return (x+(xx-x)*u+(zz-z)*.5*r*math.cos(v*tau),
                    y-.26*u*(1-u)+2*r*math.sin(v*tau),
                    z+(zz-z)*u-(xx-x)*.5*r*math.cos(v*tau))
        sheet("cord", cord, 96, 16, "rope", thick=0)


# 75. At z=7.5 the large cell and ocular project to (-132,-151) and (-41,-58).
# The pivot is fixed to the reveals. Heights below are in half-bricks.
def telescope():
    slope = .42
    norm = math.hypot(1, slope)

    def point(x, side=0, up=0):
        return x+slope*up/norm, 16.46-2*slope*(x-3.5)+2*up/norm, 7.5+side

    def tube(name, profile, mat):
        def surface(u, v):
            x, r = profile[round(v*(len(profile)-1))]
            return point(x, r*math.cos(u*tau), -r*math.sin(u*tau))
        obj = sheet(name, surface, 80, len(profile)-1, mat, thick=0)
        obj.data.set_sharp_from_angle(angle=math.radians(35))

    tube("objective", [(1.95, .001), (1.95, 1.24), (2, 1.32), (2.43, 1.32),
                       (2.49, 1.27), (2.61, .83)], "barrel")
    tube("glass", [(1.92, .001), (1.95, 1.21)], "lens")
    tube("main_tube", [(2.48, .82), (3.77, .82), (3.84, .8), (4.03, .52),
                       (4.84, .52), (4.99, .32), (5.76, .32)], "barrel")
    for x, r, w in ((2, 1.32, .085), (2.38, 1.32, .08), (2.63, .82, .045),
                    (3.73, .82, .075), (4.04, .52, .035), (4.79, .52, .08),
                    (5.05, .32, .05), (5.6, .32, .045)):
        tube("binding", [(x, r-.02), (x, r+.023), (x+w, r+.023), (x+w, r-.02)], "rim")
    for i in range(12):
        t = i*tau/12
        ball("rivet", point(2.485, 1.24*math.cos(t), 1.24*math.sin(t)), .033, "iron")
    tube("eyecup", [(5.66, .32), (5.76, .41), (5.83, .4), (5.84, .29), (5.78, .27)], "iron")
    tube("eyepiece", [(5.79, .27), (5.81, .001)], "lens")
    for s in (-1, 1):
        for start, end, r, mat in ((.65, 1.5, .21, "barrel"), (1.36, 1.5, .39, "rim"),
                                   (1.3, 1.4, .31, "barrel"), (.8, .91, .27, "rim")):
            rod("bearing", point(3.5, s*start), point(3.5, s*end), r, mat)
        rod("focus", point(5.56, s*.24), point(5.56, s*.82), .045, "iron")
        ball("grip", point(5.56, s*.84), .13, "pewter")


telescope()

# 69, 70. Open shelves under a beaten metal top. Local front is +z.
def shelves(x, y, z, side=0):
    with frame(x, y, z, side, 2):
        box("back", .02, 0, .02, 1.98, 2.85, .12, "door")
        for u in (.015, 1.87):
            box("cheek", u, 0, .025, u+.115, 2.86, .98, "walnut", .017, 2)
        for h in (.06, .98, 1.89):
            box("shelf", .1, h, .09, 1.9, h+.13, .97, "wood", .018)
            box("lip", .11, h, .94, 1.89, h+.16, .99, "walnut", .012, carve=False)
        box("cornice", .01, 2.71, .015, 1.99, 2.94, .995, "walnut", .025)
        box("top", 0, 2.87, 0, 2, 3, 1, "bronze", .02, carve=False)
        rod("nose", (.03, 2.92, .99), (1.97, 2.92, .99), .032, "gold")


for z in (3, 11):
    shelves(4, 11, z, 1)
for x in (11, 13):
    shelves(x, 1, 6)
for x in range(11, 15):
    box("counter", x+.01, 1, 5, x+.99, 3.9, 6, "walnut", .024)
    box("top", x, 3.87, 5, x+1, 4, 6, "bronze", .02, carve=False)

# 56, 57. Saucer and patterned cup, luminous globe in a fluted base.
turn("saucer", 4.5, 14, 11.5, [(0, 0), (.24, 0), (.49, .15), (.48, .2), (.3, .11), (0, .1)], "ivory")
turn("cup", 4.5, 14.11, 11.5, [(0, 0), (.16, 0), (.2, .38), (.17, .4), (.14, .12), (0, .1)], "faience")
ring("cup_rim", (4.5, 14.5, 11.5), .19, .015, "gold")
ring("handle", (4.71, 14.33, 11.5), .084, .019, "bronze", (tau/4, 0, 0))
turn("stand", 4.5, 14, 4.5, [(0, 0), (.29, 0), (.28, .12), (.21, .22),
     (.29, .45), (.3, .56), (.23, .57)], "ink")
bottle(4.5, 14.53, 4.5, .41, 1.92, "sea_glass", True)
ball("pale_core", (4.5, 15.23, 4.5), .255, "indicator", .8)
ring("collar", (4.5, 14.56, 4.5), .286, .025, "bronze")
LAMPS.append(((4.91, 15.13, 4.8), .24, .24))

# 87. The outer leaf of each roll curls back around its hollow centre.
def scrolls(x, y, z):
    turn("basket", x, y, z, [(0, 0), (.36, 0), (.39, .13), (.42, 1.52),
         (.43, 1.62), (.38, 1.66), (.34, .18), (0, .18)], "walnut")
    for h, r in ((.13, .387), (1.55, .42)):
        ring("hoop", (x, y+h, z), r, .022, "bronze")
    for i, h in enumerate((3.37, 2.86, 3.18, 3.55, 3.94, 3.26, 3.74)):
        t = tau*i/6+.12
        def paper(u, v):
            r = (.055+.046*u)
            d = (.16+.215*v) if i < 6 else 0
            return (x+d*math.cos(t)+r*math.cos(u*tau*1.65), y+.35+(h-.35)*v+.03*u,
                    z+d*math.sin(t)-r*math.sin(u*tau*1.65))
        sheet("roll", paper, 36, 4, ("cream", "ivory", "slip")[i%3], thick=.009)


scrolls(4.5, 11, 10.5)
scrolls(10.5, 11, 2.5)
scrolls(10.5, 1, 6.5)

# 92. Slate set into the plaster, with a wooden chalk tray.
box("slate", 5.39, 13.47, 2, 8.92, 17.87, 2.04, "coal", .014, carve=False)
sheet("diagram", lambda u, v: (5.42+3.47*u, 13.51+4.32*v, 2.045), 1, 1, "chalkboard", thick=0)
box("tray", 5.35, 13.36, 2, 8.95, 13.51, 2.22, "door", .018)
rod("chalk", (7.31, 13.57, 2.14), (7.79, 13.57, 2.16), .029, "paste")


# 86. A rounded writing table with two banks of drawers and a recessed knee space.
def desk():
    outline = [(11.55, 4), (11.55, 2.53)]
    for x, start in ((12.06, math.pi), (14.47, 1.5*math.pi)):
        for i in range(1 if start == math.pi else 0, 13):
            t = start+i*tau/48
            outline.append((x+.51*math.cos(t), 2.53+.51*math.sin(t)))
    outline += [(14.98, 4), (14.05, 4), (14.05, 3.74)]
    for i in range(1, 25):
        t = i*tau/48
        outline.append((13.26+.79*math.cos(t), 3.74-.25*math.sin(t)))
    outline.append((12.47, 4))
    for y, h, mat in ((13.65, .21, "door"), (13.86, .36, "walnut")):
        solid("writing_top", [(x, y, z) for x, z in outline], [(x, y+h, z) for x, z in outline],
              mat, 0, .029, carve=False)
    box("modesty", 12.32, 11.84, 2.23, 14.23, 13.7, 2.34, "walnut", .018)
    for x in (11.6, 14.08):
        for u in (x+.12, x+.72):
            for z in (2.56, 3.82):
                turn("bun", u, 11, z, [(0, 0), (.09, 0), (.112, .14), (.075, .23), (.11, .33)], "door")
        box("pedestal", x, 11.25, 2.41, x+.84, 13.69, 3.94, "walnut", .027, 2)
        box("plinth", x-.025, 11.21, 2.39, x+.865, 11.4, 3.975, "door", .018)
        for z in (2.49, 3.83):
            box("stile", x+.825, 11.42, z, x+.875, 13.66, z+.09, "door", .012)
        for j in range(3):
            y = 11.45+.73*j
            box("drawer", x+.045, y, 3.9, x+.795, y+.68, 3.995, "walnut", .016, carve=False)
            box("panel", x+.094, y+.09, 3.99, x+.746, y+.59, 4.009, "wood", .018, carve=False)
            for u in (x+.31, x+.53):
                rod("escutcheon", (u, y+.4, 4), (u, y+.4, 4.04), .043, "brass")
            sheet("pull", lambda u, v: (x+.42+(.11+.016*math.cos(v*tau))*math.cos(u*math.pi),
                  y+.4-(.18+.032*math.cos(v*tau))*math.sin(u*math.pi),
                  4.04+.016*math.sin(v*tau)+.04*math.sin(u*math.pi)), 20, 8, "gold", thick=0)

    # Swivel chair. Only its back and the tips of the feet clear the desk.
    x, z = 13.25, 3.69
    for i in range(5):
        t = i*tau/5+.33
        foot = (x+.46*math.cos(t), 11.17, z+.31*math.sin(t))
        rod("spoke", (x, 11.34, z), foot, .052, "iron")
        ball("caster", foot, .088, "rubber")
    turn("spindle", x, 11.18, z, [(.12, 0), (.13, .32), (.073, .42), (.07, 1), (.31, 1.15)], "iron")
    turn("seat", x, 12.27, z, [(0, 0), (.37, 0), (.45, .2), (.42, .34), (0, .4)], "cream")
    rod("back_stay", (x, 12.31, 3.97), (x, 13.35, 3.98), .055, "iron")

    def backrest(u, v):
        a = math.sin(v*math.pi)*math.cos(u*tau)
        return (x+.47*a, 13.3-.46*math.cos(v*math.pi),
                3.87-.116*math.sin(v*math.pi)*math.sin(u*tau)-.11*a*a)

    sheet("backrest", backrest, 40, 16, "cream", thick=0)
    rod("back_button", (x, 13.31, 3.96), (x, 13.31, 4.01), .071, "iron")

    for i, mat in enumerate(("leather_black", "leather_red")):
        x, y, z = 11.78+.035*i, 14.22+.27*i, 2.34+.055*i
        for h in (0, .22):
            box("cover", x, y+h, z, x+.56, y+h+.05, z+.71, mat, .008, carve=False)
        box("pages", x+.027, y+.04, z+.03, x+.54, y+.23, z+.69, "cream", .006, carve=False)
        box("spine", x+.49, y+.015, z, x+.57, y+.255, z+.71, mat, .016, carve=False)
        for b in (.12, .57):
            box("gilt", x+.49, y+.018, z+b, x+.58, y+.26, z+b+.03, "brass", .004, carve=False)
    sheet("chart", lambda u, v: (12.47+1.42*u-.11*v, 14.236+.024*math.sin(5*u+v)**6,
          3.46-.95*v-.11*u), 28, 20, "chart", thick=.006)
    turn("lamp_foot", 13.96, 14.22, 2.37, [(0, 0), (.285, 0), (.26, .12), (.13, .22), (0, .23)], "glaze")
    pivots = [(13.96, 14.39, 2.37), (14.3, 15.43, 2.22), (13.6, 16.03, 2.22), (13.36, 16.03, 2.38)]
    for p, q in zip(pivots, pivots[1:]):
        for d in (-.033, .033):
            rod("arm", (p[0], p[1], p[2]+d), (q[0], q[1], q[2]+d), .018, "iron")
        ball("joint", p, .072, "iron")
    turn("reflector", 13.36, 15.59, 2.38, [(.34, 0), (.35, .04), (.16, .36), (.08, .42), (0, .45)], "glaze")
    ball("lamp", (13.36, 15.63, 2.38), .127, "indicator")
    LAMPS.append(((13.36, 15.39, 2.38), .32, .21))


desk()

# 51. A barrel lid hooped in pale bent ash, with a hinged hasp.
def chest():
    box("trunk", 5.34, 1, 5.39, 6.78, 2.13, 6.64, "chest", .034)
    def end(x, r):
        return [(x, 2.16+1.05*math.sin(i*tau/64)*r, 6.015+.625*math.cos(i*tau/64)*r) for i in range(33)]
    solid("lid", end(5.34, 1), end(6.78, 1), "chest", 0, .012, carve=False)
    for x in (5.33, 6.67):
        solid("hoop", end(x, 1.045)+end(x, .925)[::-1],
              end(x+.125, 1.045)+end(x+.125, .925)[::-1], "ash", 1, .009, carve=False)
        for z in (5.36, 6.59):
            box("strap", x, 1, z, x+.125, 2.18, z+.085, "ash", .014)
            for y in (1.14, 2.04):
                ball("nail", (x+.06, y, z+.08), .023, "brass")
        box("foot", x, 1, 5.38, x+.13, 1.14, 6.65, "ash", .013)
    box("lid_edge", 5.36, 2.1, 5.38, 6.8, 2.19, 6.65, "ash", .012)
    box("hasp", 5.96, 1.79, 6.64, 6.17, 2.24, 6.68, "bronze", .02, carve=False)
    rod("hinge", (5.94, 2.21, 6.69), (6.19, 2.21, 6.69), .032, "gold")
    rod("keyhole", (6.065, 1.98, 6.68), (6.065, 1.98, 6.70), .043, "iron")


chest()
tagine(5.5, 1, 8.5)  # 37

# 50, 59. Stitched copper satin over a low carved wooden frame.
def quilt(u, v):
    s, t = u*3, v*6
    p, q = math.sin(math.pi*s), math.sin(math.pi*t)
    loft = abs(p*q)**.56
    pinch = math.exp(-7*(p*p+q*q))
    ripple = .014*math.cos(63*u+7*v)*math.sin(48*v)*abs(2*u-1)**3
    return 1.02+1.96*u, 1.93+.126*loft-.095*pinch+ripple, 6.98-3.96*v

with frame(4, 0, 6):
    box("divan", 1.06, 1, 3.06, 2.94, 1.68, 6.94, "bed_wood", .055)
    for y, mat in ((1.11, "door"), (1.55, "copper")):
        box("rail", 1.04, y, 3.04, 2.96, y+.085, 6.96, mat, .018, carve=False)
    box("mattress", 1.01, 1.57, 3.01, 2.99, 1.82, 6.99, "copper", .075, carve=False)
    sheet("quilt", quilt, 90, 180, "copper", 2, 4, .055)
    for i in range(1, 3):
        for j in range(1, 6):
            x, y, z = quilt(i/3, j/6)
            turn("tuft", x, y+.025, z, [(.043, 0), (.04, .045), (0, .057)], "bronze")
    for j in range(4):
        cushion(1, 1.97, 3+j, rise=(1.08, .98, 1.02, 1.12)[j])

# 83. The same instrument as in the den, here with the short case, bare
# switch bank and a taller stack. Keep the bench coordinates local.
with frame(6.4, -3.03, 4):
    X0, X1, Y0, Y1, Z0, Z1 = 5.25, 7.31, 7.42, 9.95, 1.2, 2.55
    box("engine", X0, Y0, Z0, X1, Y1, Z1, "engine", .05)
    box("engine_seam", X0 - .012, 9.42, Z0 - .012, X1 + .012, 9.5, Z1 + .012, "engine_dark", .01, carve=False)
    for x in (X0 + .15, X1 - .15):                         # sucker feet
        for z in (Z0 + .12, Z1 - .08):
            lathe("foot", (x, z), smooth_profile([(.2, 7.03), (.19, 7.1), (.08, 7.2), (.06, 7.3), (.07, 7.45)], 5), "rubber", 32)
    fan = (5.96, 8.91, Z1)
    turned("fan_rim", fan, "z", smooth_profile([(.60, 0), (.62, .06), (.59, .13), (.54, .12), (.53, .03)], 5), "engine_dark", 72)
    turned("fan_back", fan, "z", [(.55, .025), (1e-4, .025)], "fan_back", 48)
    for k in range(3):
        t = k / 3 * tau + .5
        turned("fan_blade", fan, "z", [(.10, .05), (.3, .095), (.5, .06)], "blade", 18, (t, t + tau / 6.4))
    turned("fan_hub", fan, "z", smooth_profile([(.12, .05), (.12, .12), (.07, .16), (1e-4, .165)], 4), "brass", 32)
    for y in (9.12, 8.66, 8.2):                            # three taps
        turned("tap", (7.07, y, Z1), "z", smooth_profile([(.1, .02), (.1, .07), (.055, .08), (.05, .14), (1e-4, .145)], 3), "rubber", 24)
        box("tap_lever", 7.04, y - .2, Z1 + .1, 7.1, y + .2, Z1 + .15, "iron", .01, carve=False)
    for k in range(4):
        ball("bulb", (6.47 + k * .22, 7.72, Z1 + .02), .055, "bulb", 1)
    lathe("stack", (5.48, 1.72), smooth_profile([(.26, 9.93), (.27, 10.0), (.21, 10.1), (.2, 10.75), (.24, 10.8), (.24, 10.88), (.17, 10.95), (.06, 11.94), (.0, 12.2)], 6), "engine_dark", 48)
    for x, z in ((6.32, 2.2), (6.68, 2.2)):
        lathe("socket", (x, z), smooth_profile([(.1, 9.93), (.1, 10.05), (.06, 10.1), (.055, 10.3)], 4), "iron", 24)
        ball("bulb", (x, 10.48, z), .115, "bulb", 1.1)
    rod("mast", (7.1, 9.9, 1.75), (7.1, 11.1, 1.75), .022, "iron")
    rod("boom", (6.35, 11.0, 1.75), (7.55, 11.0, 1.75), .018, "iron")
    for k in range(6):
        x = 6.4 + k * .22
        rod("dipole", (x, 11.0, 1.75 - .42 + k * .03), (x, 11.0, 1.75 + .42 - k * .03), .014, "iron")
    box("engine_side", X1 - .01, 7.6, Z0 + .15, X1 + .05, 9.3, Z1 - .15, "engine_dark", .015)
    for k in range(3):                                     # exhausts, swept back
        y = 9.1 - k * .32
        pts = [(X1 + .02, y - .2, Z1 - .3), (X1 + .15, y - .22, Z1 - .33), (X1 + .22, y - .1, Z1 - .55), (X1 + .24, y + .05, Z1 - .85), (X1 + .22, y + .3, Z1 - 1.05)]
        for p, q in zip(pts, pts[1:]):
            rod("pipe", p, q, .045, "engine")
            ball("pipe_joint", q, .045, "engine")
    turned("button_plate", (X1 + .05, 7.86, 2.15), "x", [(.14, 0), (.13, .03), (1e-4, .03)], "rubber", 32)
    ball("button", (X1 + .1, 7.86, 2.15), .075, "button", 1)

    for x, z in ((6.32, 2.2), (6.68, 2.2)):
        ball("valve_glass", (x, 10.48, z), .138, "sea_glass", 1.18)
    for x in (5.37, 7.19):
        for y in (7.57, 9.71):
            turned("screw", (x, y, Z1), "z", [(.039, 0), (.04, .018), (.001, .026)], "iron", 16)

bpy.context.view_layer.update()
key = light("SUN", "key", (9, 23, 16), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (5, 3, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
# Daylight thrown back from the open floor, under the gallery.
bounce = light("AREA", "bounce", (12, 9, 12), "FFE3C4", 55, size=4)
aim(bounce, (8, 4, 6))
bounce.visible_camera = False
bake(a, WINDOW)

# Paintings in look-textures, without cast shadows, frames or perspective:
# observatorio_chalkboard.png, 1.61:1. Nearly black rubbed slate. Two pale,
# broken chalk elevations of a tall observatory with a domed slit and broad
# curved foot. The larger one on the left has a second arch behind it. Fine
# dotted sight lines, a few faint stars and short hatch marks between them.
# observatorio_chart.png, 1.48:1. Warm off-white paper with a generous blank
# margin. Fine faded grey celestial grid, tiny groups of stars, graphite
# arcs and scattered rust-red annotations. The lamp is beyond the top edge.
