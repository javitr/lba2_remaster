"""Marble, gilt work and furniture for the imperial palace (library 9).

Wall fittings face local +z. Use the house frame with turn=1 for the long wall.
"""
import math
import random

import bmesh

from house_kit import (M, P, Nodes, TEX, add, box, felt, glow, lathe, paint,
                       picture_material, rod, sheet, smooth_profile, solid)

TAU = math.tau


def marble(name, dark, light, vein, rough=.4):
    n = Nodes(name)
    v = n.uv(1, .73, "Object")
    clouds = n.noise(v, 1.65, 6, .63, .34)
    base = n.ramp(clouds, (.29, dark), (.71, light))
    seams = n.noise(v, .84, 5, .52, .78)
    edge = n.math("ABSOLUTE", n.math("SUBTRACT", seams, .51))
    colour = n.mix(n.ramp(edge, (.0, .52), (.009, .18), (.033, .0)), base, vein)
    grain = n.noise(v, 38, 4)
    return n.done(n.surface(colour, rough, n.bump(grain, .17, .009), coat=.21))


def picture(name):
    file = name + ".png"
    return picture_material(name, file) if (TEX / file).is_file() else paint(name, "72979F")


def materials():
    M.update(
        verde=marble("verde", "4A6640", "7F9A6B", "A5B58A", .52),
        serpentine=marble("serpentine", "1D3029", "536450", "A8A091"),
        porphyry=marble("porphyry", "6D241F", "D25D44", "471A20", .29),
        carrara=marble("carrara", "B0C7CA", "FFFBEF", "7B919E", .31),
        pale=marble("pale", "6F8C58", "A6BD88", "BFCB9C"),
        forest=marble("forest", "27442F", "456448", "6A7F55"),
        ormolu=paint("ormolu", "EDB952", .34, .55, .11, .26, .14),
        bronze=paint("bronze", "815629", .44, .6),
        pewter=paint("pewter", "8A7B74", .28, .81, .1, .3),
        soot=paint("soot", "241C1A", .87), firebrick=paint("firebrick", "69452D", .85, bump=.6),
        garnet=felt("garnet", "76170F", "C14932", .1), fringe=felt("fringe", "A7281C", "FF9260"),
        opal=glow("opal", "CCFFCA", 2.2), jade=paint("jade", "72BD88", .23, coat=.6),
        coral=paint("coral", "F58662", .25, coat=.6), plum=paint("plum", "55465F", .54),
        violet=paint("violet", "392F49", .54), hide=paint("hide", "776880", .55, bump=.45),
        palacio_portrait=picture("palacio_portrait"))
    n = Nodes("night")
    v = n.uv(1, 1, "Object")
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.put(v, xyz.inputs[0])
    slope = n.math("SUBTRACT", xyz.outputs[0], xyz.outputs[1])
    t = n.math("ADD", slope, n.math("MULTIPLY", xyz.outputs[2], 1.18))
    t = n.math("ADD", t, n.math("MULTIPLY", n.noise(v, 2, 4), .38))
    streaks = n.math("SINE", n.math("MULTIPLY", t, 3.4))
    c = n.ramp(n.math("ABSOLUTE", streaks),
               (0, "283746"), (.64, "405965"), (1, "655B70"))
    M["night"] = n.done(n.surface(c, .23, n.bump(n.noise(v, 4), .22, .02), coat=.5))


def slab(name, x, y, z, X, Y, Z, mat="verde", b=.012):
    return box(name, x, y, z, X, Y, Z, mat, b, carve=False)


def bead(x, y, z, r, mat="ormolu", flat=1):
    lathe("bead", (x, z), [(r * math.sin(i * math.pi / 10), y - 2 * r * flat * math.cos(i * math.pi / 10))
                           for i in range(11)], mat, 14)


def leaf(x, y, z, size, face="front", mat="ormolu"):
    """Seven folded leaflets sharing a short stalk. Size is the longest blade."""
    def point(u, v, h):
        if face == "top":
            return x + u, y + 2 * h, z - v
        if face == "side":
            return x + h, y + 2 * v, z - u
        return x + u, y + 2 * v, z + h

    bm = bmesh.new()
    for k in range(-3, 4):
        t = k * .665
        length = size * (1 - .146 * abs(k))
        def blade(s, w, h):
            u, v = s * length, w * length
            return bm.verts.new(P(*point(u * math.sin(t) + v * math.cos(t),
                                         u * math.cos(t) - v * math.sin(t), h * size)))
        start, tip = blade(0, 0, 0), blade(1, 0, .025)
        rib = blade(.62, 0, .13)
        for side in (-1, 1):
            a, b = blade(.43, .16 * side, .013), blade(.72, .205 * side, .026)
            bm.faces.new((start, a, rib))
            bm.faces.new((a, b, rib))
            bm.faces.new((b, tip, rib))
    o = add("chestnut", bm, mat)
    o.modifiers.new("gilt edge", "SOLIDIFY").thickness = size * .022
    rod("petiole", point(.055 * size, -.46 * size, 0), point(0, .04 * size, .025 * size), .036 * size, mat)


def wall_panel(x, y, w, h, z=0, b=.085, mat="ormolu"):
    """Mitred raised moulding. Height in layers, bead width in bricks."""
    def ring(inset, depth):
        return [(x + u, y + v, z + depth) for u, v in
                ((inset, 2 * inset), (w - inset, 2 * inset),
                 (w - inset, h - 2 * inset), (inset, h - 2 * inset))]
    bm = bmesh.new()
    last = None
    for s, d in ((0, -.01), (0, .018), (.22, .039), (.68, .046), (1, .02), (1, -.01)):
        row = [bm.verts.new(P(*p)) for p in ring(b * s, d * b / .085)]
        if last:
            for i in range(4):
                bm.faces.new((last[i-1], last[i], row[i], row[i-1]))
        last = row
    add("raised fillet", bm, mat)


def window():
    # 57, 58. The transoms carry four lights each, the centre only two.
    slab("glass", .47, 3.7, -.03, 3.53, 12.22, .018, "night")
    wall_panel(.30, 3.36, 3.4, 9.16, b=.12, mat="bronze")
    wall_panel(.35, 3.46, 3.3, 8.96, .025, .105)
    wall_panel(.49, 3.74, 3.02, 8.4, .024, .106)
    for y in (5.17, 10.71):
        slab("transom", .53, y-.11, .016, 3.47, y+.11, .09, "ormolu")
    slab("mullion", 1.88, 3.84, .016, 2.12, 12, .114, "ormolu")
    for x in (1.24, 2.76):
        for lo, hi in ((3.87, 5.14), (10.77, 12.01)):
            slab("bar", x-.058, lo, .018, x+.058, hi, .08, "ormolu")
        leaf(x, 5.96, .057, .54)


def column(x, z, bottom=3, top=11):
    for y in (bottom, top-.34):
        slab("abacus", x-.5, y, z-.5, x+.5, y+.34, z+.5, "ormolu", .024)
    for s, y in ((1, bottom), (-1, top)):
        profile = [(.42, .3), (.49, .4), (.49, .49), (.395, .59), (.424, .68), (.39, .75)]
        lathe("torus", (x, z), [(r, y+s*h) for r, h in profile[::s]], "ormolu", 48)
    lathe("shaft", (x, z), [(.391, bottom+.65), (.407, bottom+1.1), (.41, bottom+2.6),
                             (.392, top-1), (.39, top-.66)], "porphyry", 64)


def candlestick(x, y, z, triple=False):
    """The flames are actors. The three wicks are spaced like actors 7 to 12."""
    def turn(cx, profile, mat="pewter"):
        lathe("sconce", (cx, z), smooth_profile([(r, y+h) for r, h in profile], 3), mat, 28)
    turn(x, [(.35, 0), (.36, .09), (.32, .16), (.21, .19), (.15, .26), (.09, .4),
             (.06, .69), (.11, .79), (.07, .91), (.054, 1.25), (.08, 1.35)])
    dy = 1.03 if triple else 0
    if triple:
        rod("stem", (x, y+1.24, z), (x, y+2.4, z), .045, "pewter")
        for s in (-1, 1):
            pts = [(x+s*.57*u, y+1.21+.89*u+.18*math.sin(TAU*u), z) for u in (i/12 for i in range(13))]
            for p, q in zip(pts, pts[1:]):
                rod("arm", p, q, .039, "pewter")
    for dx in ((-.57, 0, .57) if triple else (0,)):
        turn(x+dx, [(r, h+dy) for r, h in ((.05, 1.06), (.11, 1.22), (.1, 1.38), (.21, 1.46),
                                            (.21, 1.55), (.14, 1.61), (.14, 1.76), (.09, 1.79))])
        turn(x+dx, [(.094, 1.72+dy), (.098, 3.14+dy), (.08, 3.2+dy), (.012, 3.17+dy)], "wax")
        rod("wick", (x+dx, y+3.16+dy, z), (x+dx+.01, y+3.37+dy, z), .012, "soot")


def fireplace():
    """68, 102, 105. Local x=0..4, chimneypiece out to z=1."""
    slab("fireback", 0, 1, 0, 4, 5.9, .18, "soot")
    for i in range(7):
        for j in range(6):
            x = .37 + .56*j + .28*(i%2)
            slab("fireclay", x, 1+i*.52, .17, x+.548, 1.505+i*.52, .24, "firebrick")
    for x, u in ((0, .38), (3.62, 3.16)):
        slab("breast", x, 1, 0, x+.38, 5.8, 1)
        slab("jamb", u, 1, .17, u+.46, 4.65, 1.023, "carrara", .025)
        wall_panel(u+.075, 1.24, .31, 3.19, 1.023, .044, "carrara")
        bead(u+.23, 4.04, 1.057, .083, "pewter")
    slab("lintel", .38, 4.58, 0, 3.62, 5.44, 1.025, "carrara", .024)
    slab("frieze", 0, 5.41, 0, 4, 5.86, 1)
    slab("shelf lip", 0, 5.68, 0, 4, 5.83, 1.018, "bronze")
    slab("mantel", 0, 5.81, 0, 4, 6, 1.035, "ormolu")
    slab("hearth", .83, 1, .18, 3.17, 1.12, 1.01, "soot")
    # Arched iron hood, with a round-ended grate below.
    for sign in (-1, 1):
        curve = [(2 + sign*1.16*i/20, 3.02+1.44*math.sqrt(1-(i/20)**2)) for i in range(21)]
        outline = curve + [(2+sign*1.16, 4.61), (2, 4.61)]
        solid("hood", *[[(x, y, z) for x, y in outline] for z in (.7, .97)], "iron", bevel=.008, carve=False)
        bead(2+sign*1.015, 4.11, .99, .083, "brass")
    for i in range(-7, 8):
        x = 2+.15*i
        end = 1-.22*(i/7)**4
        rod("grate", (x, 1.39, .24), (x, 1.39, end), .041, "iron")
        rod("tooth", (x, 1.38, end), (x, 1.68, end), .037, "iron")
    for z in (.34, .74):
        rod("tie", (.84, 1.31, z), (3.16, 1.31, z), .066, "iron")
    for x in (.5, 3.5):
        candlestick(x, 6, .5)
    slab("picture back", .48, 6.62, 0, 3.52, 12.82, .125, "door")
    wall_panel(.48, 6.62, 3.04, 6.2, .125, .13)
    wall_panel(.61, 6.88, 2.78, 5.68, .12, .112, "bronze")
    wall_panel(.72, 7.1, 2.56, 5.24, .125, .08)
    sheet("canvas", lambda u, v: (.79+2.42*u, 7.25+4.84*v, .134), 1, 1, "palacio_portrait", thick=0)


def bench(x, z):
    rnd = random.Random(62)
    slab("apron", x-.66, 2.01, z-1.78, x+.66, 2.42, z+1.78, "door", .034)
    for u in (-.58, .58):
        for v in (-1.68, 1.68):
            lathe("bun foot", (x+u, z+v), smooth_profile([(.087, 1), (.106, 1.11), (.077, 1.43),
                  (.145, 1.69), (.138, 1.85), (.09, 1.93), (.13, 2.2)], 4), "door", 24)
            bead(x+u, 1.85, z+v, .14, "gold", .48)
    slab("seat", x-.74, 2.27, z-1.87, x+.74, 2.94, z+1.87, "garnet", .08)
    for s in (-1, 1):
        for n, u, v, du, dv in ((16, .661*s, -1.5, 0, .2), (5, -.4, 1.78*s, .2, 0)):
            rod("cord", (x+u-du, 2.29, z+v-dv), (x+u+n*du, 2.29, z+v+n*dv), .03, "fringe")
            for i in range(n):
                cx, cz = x+u+i*du, z+v+i*dv
                bead(cx, 2.08, cz, .079)
                lathe("tassel", (cx, cz), [(.09, rnd.uniform(1.11, 1.23)), (.077, 1.48),
                      (.042, 1.66), (.078, 1.82), (.046, 1.98)], "fringe", 12)
