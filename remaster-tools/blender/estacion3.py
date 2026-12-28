"""Spaceport gallery, room 84. Bake the room or one of its six moving fittings.

blender -b --factory-startup -P estacion3.py -- --out DIR [--grm 0] [--sprite 188|189|194|196|198|205]
"""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, frame, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from station_parts import barrel_cap, button, console, dish, floor_plates, screen, wall_bay

WINDOW = (-968, -352, 1144, 688)
a = options()
OPEN = a.grm == 0
pi = math.pi


def grating():
    """Block 8. Silver punched rims catching the light above blue wells."""
    n = Nodes("grating")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(3, 3, "Object"), xy.inputs[0])
    x, z = [n.math("SUBTRACT", n.math("FRACT", xy.outputs[i]), .5) for i in range(2)]
    r = n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", z, z))
    c = n.ramp(r, (0, "6E98A2"), (.046, "86AAB2"), (.066, "252B31"),
               (.094, "BEB7AB"), (.135, "7C8285"), (.2, "4E5559"))
    lip = n.ramp(r, (.05, 0.), (.09, 1.), (.16, .63))
    return n.done(n.surface(c, .47, n.bump(lip, .9, .044), metal=.33))


M.update(grating=grating(), tile=paint("tile", "85B8BE", .28, .23, coat=.48),
         skylight=paint("skylight", "B4E6E9", .2, .14, coat=.6),
         void=paint("void", "130E16", .52), forms=paint("forms", "DFD6BD", .8),
         flag=paint("flag", "65645A", .6), flag2=paint("flag2", "57564E", .6),
         quilt=paint("quilt", "699AA5", .49, .19, coat=.28),
         leaf=paint("leaf", "D55933", .42, .16, coat=.22))
M["guide"] = (picture_material("guide", "estacion_guide.png", .66)
              if (TEX / "estacion_guide.png").is_file() else paint("guide", "948E80", .68))


def paving(x, z, w, d, y, trim=()):
    # 8-11, 15, 119. Cut the plain border and doglegs out of the perforated field.
    plain = {(i, j) for u, v, b, h in trim for i in range(u, u + b) for j in range(v, v + h)}
    plate("bed", x, y - .18, z, x + w, y - .06, z + d, "alloy", .008)
    for j in range(z, z + d):
        i = x
        while i < x + w:
            border = (i, j) in plain
            end = i + 1
            while end < x + w and ((end, j) in plain) == border:
                end += 1
            plate("walk", i, y - .09, j, end, y, j + 1,
                  "worktop" if border else "grating", .008 if border else .002)
            i = end


def slope(x, y, z, length, width, along_x):
    # 77-82. The ridges are flush with the collision plane at both landings.
    def p(t, s, h):
        return (x + t, y - t + h, z + s) if along_x else (x + s, y - t + h, z + t)

    def extrusion(name, a, b, section, mat):
        solid(name, [p(t, a, h) for t, h in section], [p(t, b, h) for t, h in section],
              mat, bevel=.009, carve=False)

    extrusion("stringer", 0, width, [(0, -.34), (length, -.34), (length, -.06), (0, -.06)], "inset")
    extrusion("edge", width - .09, width, [(0, -.39), (length, -.39), (length, 0), (0, 0)], "rail")
    for k in range(3 * length):
        t, e = k / 3, (k + 1) / 3
        extrusion("tread", 0, width - .09, [(t, -.09), (e, -.09), (e - .018, 0), (t + .018, 0)], "rail")


def decks():
    trim = [(1, 1, 35, 1), (1, 2, 1, 25), (2, 26, 4, 1), (6, 2, 4, 1)]
    for x in (13, 19, 25):
        trim.extend([(x, 2, 1, 2), (x, 3, 4, 1), (x + 3, 4, 1, 2)])
    for z in (16, 21):
        trim.extend([(2, z, 2, 1), (3, z, 1, 4), (4, z + 3, 2, 1)])
    if OPEN:
        paving(1, 1, 20, 5, 12, trim + [(20, 1, 1, 5)])
        paving(21, 1, 9, 1, 12, trim)
        paving(30, 1, 6, 5, 12, trim)
    else:
        paving(1, 1, 35, 5, 12, trim)
    paving(1, 6, 5, 21, 12, trim)
    paving(8, 12, 13, 9, 4, [(11, 12, 2, 1), (8, 16, 1, 5)])
    paving(8, 21, 6, 15, 4, [(8, 21, 1, 7)])
    for z, n in ((12, 6), (21, 2), (26, 10)):
        paving(7, z, 1, n, 4, [(7, z, 1, min(n, 6))])
    paving(21, 12, 13, 1, 4)
    paving(12, 8, 22, 4, 4, [(12, 8, 22, 1), (12, 9, 1, 3)])
    for x, n in ((12, 3), (18, 3), (24, 3), (30, 4)):
        paving(x, 7, n, 1, 4, [(x, 7, n, 1)])
    # 7, 32. The darker punched deck continues beneath the ramps.
    for args in ((35, 2, 11, 11, 4), (2, 32, 5, 4, 4), (42, 2, 4, 3, 7), (2, 31, 4, 5, 8)):
        floor_plates(*args)
    slope(37, 12, 2, 5, 3, True)
    slope(42, 7, 5, 3, 4, False)
    slope(2, 12, 27, 4, 4, False)
    slope(6, 8, 32, 4, 4, True)
    plate("landing", 0, 3.8, 37, 2, 4, 40, "worktop")
    for x, z, w, d in ((0, 36, 15, 1), (14, 21, 1, 15), (15, 21, 7, 1),
                        (21, 13, 1, 8), (22, 13, 25, 1), (46, 0, 1, 13)):
        plate("sole", x, 3.84, z, x + w, 4, z + d, "sill", .009)
        plate("lip", x, 3.8, z, x + w, 3.86, z + d, "alloy", .006)


def beacon(x, z, top):
    # 21. Black ceramic socket, chromium waist and a blue glass cap.
    c = x + .5, z + .5
    with frame(x, top, z):
        lathe("socket", (.5, .5), [(.43, 0), (.44, .25), (.35, .39), (.29, .75), (.39, 1.04)], "black")
        for h, r in ((.35, .39), (1, .46)):
            lathe("collar", (.5, .5), [(r - .05, h - .09), (r, h), (r - .04, h + .11)], "blue_steel")
        lathe("cap", (.5, .5), [(.4, 1), (.37, 1.25), (.28, 1.49), (.16, 1.64), (0, 1.69)], "turquoise")
        bead((.5, 1.58, .5), .176, "neon", .64)
    LAMPS.append(((c[0], top + 2, c[1]), .034, .33))


def outer_wall():
    # 90, 91, 94, 136. Leave the three-brick exit clear.
    for x, z, n, turn in ((2, 36, 12, 0), (14, 22, 14, 1), (15, 21, 2, 0),
                          (21, 14, 7, 1), (22, 13, 12, 0), (35, 13, 11, 0), (46, 2, 11, 1)):
        screen(x, z, n, turn, 4, 12, striped=False)
        if turn or z == 36:
            with frame(x, 4, z, turn, n):
                for i in range(n):
                    if i % 3 == 2:
                        for h in (.48, 7.52):
                            bead((i + .5, h, 1), .083, "crown")
                    elif z == 36 or x == 21:
                        for h in range(8):
                            sheet("tint", lambda u, v: (i + u, h + v, 1.006), 1, 1, "aqua", 1, .5, 0)
                            rod("wire", (i, h, 1.01), (i + 1, h, 1.01), .009, "rail")
                        rod("wire", (i + .5, 0, 1.01), (i + .5, 8, 1.01), .009, "rail")
    for x, z in ((14, 36), (14, 21), (17, 21), (21, 21), (21, 13), (34, 13), (46, 13)):
        wall_bay(x, z, bottom=4, top=12, width=1)
        beacon(x, z, 12)
    beacon(21, 17, 12)
    for y in (6, 8, 10):
        button(18, y, 21.5, 1, True)


def glazing(width, low, high, depth):
    # 6. Half-brick glass squares with raised edges.
    plate("glass", 0, low, depth - .18, width, high, depth - .02, "inset")
    for i in range(2 * width):
        for j in range(low, high):
            plate("vitrolite", i / 2 + .006, j + .015, depth - .05, i / 2 + .494, j + .985, depth, "tile", .014)


def windows():
    # 43, 44, 64, 65, 208, 209. The guards stand clear of the panes.
    for turn, starts, width in ((0, (14, 20, 26, 32), 5), (1, (2, 7, 12, 17, 22), 4)):
        for start in starts:
            x, z = (0, start) if turn else (start, 0)
            with frame(x, 0, z, turn, width):
                glazing(width, 12, 20, 1)
                plate("head", 0, 20, 0, width, 21, 1, "casing", .022)
                plate("strip", .14, 20.25, 1, width - .14, 20.54, 1.055, "strip", .027)
                for h in (12.52, 13.52, 18.52, 19.52):
                    plate("guard", 0, h - .14, 1.43, width, h + .14, 1.63, "inset", .033)
                    rod("glint", (0, h + .09, 1.62), (width, h + .09, 1.62), .021, "rail")
    for x, z in ([(i, 1) for i in (13, 19, 25, 31)] + [(1, i) for i in (6, 11, 16, 21)]):
        wall_bay(x, z, bottom=12, top=20, width=1)
        beacon(x, z, 20)
        u, v = (0, z) if x == 1 else (x, 0)
        plate("header", u, 12, v, u + 1, 21, v + 1, "casing")
        if x in (13, 19, 25) or z in (16, 21):
            with frame(x, 15, z, int(x == 1)):
                rod("mount", (.5, 0, .98), (.5, 0, 1.06), .247, "tyre")
                bead((.5, 0, 1.06), .198, "alloy")


def end_wall(x, z, turn, width, top, ports):
    # 26, 27, 92, 93, 247, 248. The tiled skin rolls over the crown.
    with frame(x, 0, z, turn, width):
        for i in range(0, width, 2):
            plate("skirt", i, 4, 1, min(i + 2, width), top - 8, 2, "casing", .022)
        glazing(width, top - 8, top, 2)
        for i in range(2 * width):
            def roof(u, v):
                t = pi * (.003 + .994 * v)
                return (i + .014 + .972 * u) / 2, top + 2 * math.sin(t), 1 + math.cos(t)
            sheet("vault_tile", roof, 1, 36, "tile", thick=.035)
        for j in range(1, 10):
            t = pi * j / 10
            rod("joint", (0, top + 2 * math.sin(t), 1 + math.cos(t)),
                (width, top + 2 * math.sin(t), 1 + math.cos(t)), .014, "inset")
        for i in ports:
            plate("escutcheon", i - .99, top - 5.98, 1.98, i + .99, top - 2.02, 2.036, "crown", .025)
            rod("space", (i, top - 4, 2.033), (i, top - 4, 2.06), .88, "void")
            hose([(i + .883 * math.cos(k * pi / 40), top - 4 + 1.766 * math.sin(k * pi / 40), 2.072)
                  for k in range(81)], .059, "leaf")
            for h in (top - 5.89, top - 2.11):
                bead((i, h, 2.078), .106, "turquoise", .53)


def shell():
    windows()
    end_wall(38, 0, 0, 8, 21, (2, 4, 6))
    for z in (27, 32):
        end_wall(0, z, 1, 4, 20, (2,))
    for x in (37, 46):
        plate("pier", x, 4, 0, x + 1, 21, 2, "casing", .023)
        barrel_cap(x, 21, 0, turn=1)
        bead((x + .5, 20, 2), .11, "crown")
    for z in (26, 31, 36):
        plate("pier", 0, 4 if z == 36 else 8 if z == 31 else 12, z, 2, 20, z + 1, "casing", .023)
        barrel_cap(0, 20, z)
        bead((2, 19, z + .5), .11, "crown")
    button(37.5, 15, 2)
    # 58, 76, 98, 101. Cross vault and orange marker over reception.
    plate("tower", 1, 12, 0, 3, 21.5, 2, "casing", .028)
    for turn in (0, 1):
        barrel_cap(1, 21.5, 0, 2, turn, False)
    bead((2, 23.55, 1), .49, "tangerine")
    lathe("spike", (2, 1), [(.42, 24.14), (.43, 24.26), (0, 25.02)], "crown")
    for x in (3, 6, 9, 12):
        wall_bay(x, 0, bottom=12, top=21, width=1)
        if x < 12:
            wall_bay(x + 1, 0, bottom=12, top=20)
            plate("head", x + 1, 20, 0, x + 3, 21, 1, "casing")
            plate("strip", x + 1.19, 20.25, 1, x + 2.81, 20.54, 1.04, "strip")
    button(5.5, 15, 1)

def railing():
    # 37, 39-41, 43, 44, 127, 128. No upright in the span above a door.
    points = [(6.5, 14.85, 32), (6.5, 14.85, 6.5), (36.5, 14.85, 6.5), (36.5, 14.85, 5)]
    for p, q in zip(points, points[1:]):
        if OPEN and p == points[1]:
            rod("rail", p, (21, 14.85, 6.5), .106, "inset")
            p = (31, 14.85, 6.5)
        rod("rail", p, q, .106, "inset")
    for x, z in ([(i, 6) for i in range(6, 37) if i not in (15, 16, 17, 21, 22, 23, 27, 28, 29)]
                 + [(6, i) for i in range(7, 32) if i not in (18, 19, 20, 23, 24, 25)] + [(36, 5)]):
        if OPEN and z == 6 and 21 <= x <= 30:
            continue
        c = x + .5, z + .5
        lathe("foot", c, [(.29, 12), (.297, 12.12), (.24, 12.22)], "crown", 32)
        lathe("upright", c, [(.24, 12.2), (.19, 12.34), (.069, 12.52), (.069, 14.81)], "inset", 32)
        bead((c[0], 14.85, c[1]), .148, "inset")
    for x, y, z in (points[0], points[-1]):
        s = 1 if z == 32 else -1
        rod("ferrule", (x, y, z - s * .06), (x, y, z), .204, "crown")
        rod("plug", (x, y, z), (x, y, z + s * .01), .145, "inset")


def arch():
    # 185, 186. Local doorway x=0..3, z=0..1.
    edge = [(0, 12), (3, 12)] + [(1.5 + 1.5 * math.cos(t), 11 + .73 * math.sin(t))
                                  for t in (pi * i / 32 for i in range(33))]
    solid("arch", [(x, y, 0) for x, y in edge], [(x, y, 1) for x, y in edge],
          "casing", bevel=.015, carve=False)
    plate("bridge", 0, 11.93, 0, 3, 12, 1, "worktop")


def cell(x, z, turn):
    # 20, 22, 24, 25, 139, 140, 150, 151, 188, 189. Recessed padded cells.
    exposed = OPEN and not turn and x in (21, 27)
    divider = exposed and x == 27
    end = 4 if exposed and x == 21 else 3
    with frame(x, 0, z, turn, 3):
        if not exposed:
            arch()
        for i in range(0 if turn else -1, end):
            for j in range(-5 if not turn else -2, 0):
                plate("flag", i, 1.77, j, i + 1, 2, j + 1, "flag" if (i + j) % 2 else "flag2")
        # Shapes 2 and 3 rise one layer per brick, from the cell to the concourse.
        section = [(1.74, 0), (3.74, 2), (4, 2), (2, 0)]
        solid("threshold", [(0, h, d) for h, d in section], [(3, h, d) for h, d in section],
              "worktop", bevel=.009, carve=False)
        # The cheek of the slope, seen under the pier beside it.
        plate("cheek", *((3, 1.77, 0, 4) if turn else (-1, 1.77, 0, 0)), 3.99, 2, "casing")
        for k in range(8):
            d = (k + .5) / 4
            rod("nosing", (0, 2 + d, d), (3, 2 + d, d), .014, "sill")
        # A quarter turn reverses the order of the openings.
        u, s = (3, -1) if turn else (0, 1)
        for k in range(5):
            y = 4.5 + .98 * k
            rod("socket", (u, y, .61), (u + s * .054, y, .61), .171, "rail")
            rod("bore", (u + s * .05, y, .61), (u + s * .061, y, .61), .113, "inset")
        depth = 2 if turn else 5
        side = 3 if turn else -1
        lo, hi = sorted((side, side - .18 * s))
        plate("lining", lo, 2, -depth, hi, 5 if divider else 11.9, 0, "casing")
        plate("lining", 0 if turn else -1, 2, -depth - .16, end, 11.9, -depth, "casing")
        if exposed:
            plate("skirting", -1, 2, -depth, end, 3, -depth + .09, "crown")
            plate("skirting", -1, 2, -depth, -.91, 3, 0, "crown")
        if not turn and x in (21, 27):
            vent(2, 7, -depth + (.12 if exposed else 0), 1.86, 3.85)
        # Diamond quilting pinched down at each intersection.
        height = 2 if divider else 9 if exposed else 8

        def padded(u, v, back=False):
            d = u * (end + 1 if back else depth)
            h = 3 + v * (9 if back else height)
            f = 2 * d + (h - 3)
            g = 2 * d - (h - 3)
            puff = abs(math.sin(pi * f) * math.sin(pi * g)) ** .52
            if back:
                return d - 1, h, -depth + .014 + .089 * puff
            return side + s * (.014 + .089 * puff), h, -d
        if exposed:
            sheet("quilt", lambda u, v: padded(u, v, True), 20 * (end + 1), 90, "tile", thick=.012)
        sheet("quilt", padded, 20 * depth, 10 * height,
              "violet" if exposed else "tile" if turn else "quilt", thick=.012)
        for j in range(depth):
            for k in range(2 if divider else 7):
                bead((side + s * .032, 3.5 + k, -j - .25), .036, "inset")
        if not turn and x in (15, 21):  # 211, folding bunks
            plate("bunk", -.94, 3.13, -4.95, .96, 3.44, -2.04, "tangerine", .08)
            for d in (-4.89, -2.11):
                rod("stay", (.06, 6.77, d), (.95, 3.28, d), .085 if exposed else .052, "lid")
                bead((.96, 3.28, d), .102, "turquoise")
            rod("roll", (.92, 3.34, -4.96), (.92, 3.34, -2.04), .142, "leaf")
            if exposed:
                plate("brace", -.025, 6.5, -4.89, .145, 7.04, -2.11, "lid")
                plate("frame", -.94, 2.85, -4.95, .96, 3.15, -2.04, "lid")


def lift():
    # 62, 145, 186. Open entry with the perforated cabin floor behind the sill.
    floor_plates(7, 7, 4, 4, 4)
    plate("sill", 8, 3.84, 11, 11, 4, 12, "sill")
    with frame(8, 0, 11, 0, 3):
        arch()
    wall_bay(7, 11, bottom=4, top=12, width=1)
    for h in (6, 8, 10):
        button(8, h, 11.5, 1, True)
    for z in (7, 9):
        wall_bay(11, z, 1, 4, 12)
    wall_bay(11, 11, bottom=4, top=12, width=1)
    plate("well", 7, 11.92, 7, 11, 12.13, 11, "worktop")
    plate("opal", 7.12, 12.12, 7.12, 10.88, 12.19, 10.88, "tile")
    # The curved divider is a quarter ellipse centred at the front corner.
    def glass(u, v):
        t = pi * u / 2
        return 10.85 - 3.7 * v * math.cos(t), 12.22, 10.85 - 3.7 * v * math.sin(t)
    sheet("glass", glass, 64, 1, "skylight", thick=0)
    hose([glass(i / 64, 1) for i in range(65)], .063, "crown")
    rod("spine", (7, 12.29, 7), (11, 12.29, 11), .069, "alloy")
    for i in range(6):
        d = 7.5 + .59 * i
        for x, z in ((d, 10.94), (10.94, d)):
            bead((x, 12.17, z), .078, "sill", .45)


def gallery():
    for start, end in ((6, 15), (18, 21), (24, 27), (30, 37)):
        if OPEN and start == 24:
            # 206. The cut pier retains its two front panels and socket jamb.
            wall_bay(24, 6, 0, 2, 8.6, 2)
            wall_bay(26, 6, 0, 2, 8.6, 1)
            plate("well", 24.12, 8.6, 6.12, 26.88, 8.64, 6.88, "void")
            for z in (6, 6.87):
                plate("rim", 24, 8.6, z, 27, 9, z + .13, "casing")
            for x in (24, 26.87):
                plate("rim", x, 8.6, 6.13, x + .13, 9, 6.87, "casing")
            continue
        for i in range(start, end, 2):
            wall_bay(i, 6, 0, 4, 12, min(2, end - i))
    for start, end in ((7, 18), (21, 23), (26, 32)):
        for i in range(start, end, 2):
            wall_bay(6, i, 1, 4, 12, min(2, end - i))
    if OPEN:
        M["violet"] = paint("violet", "7E7A90", .49, .19, coat=.28)
        # 184, 22. Only the foot of the partition survives the cut.
        plate("post", 25, 2, .84, 25.52, 11.9, 1.13, "lid")
        plate("lining", 25.52, 2, .84, 26, 11.9, 1, "casing")
        plate("partition", 25, 2, 1, 26, 4.65, 6, "casing")
        plate("sill", 25, 4.65, 1, 26, 5, 6, "lid")
    for x in (15, 21, 27):
        cell(x, 6, 0)
    for z in (18, 23):
        cell(6, z, 1)
    button(7, 7, 15.5, 1)
    plate("return", 36, 4, 1, 37, 12, 6, "casing")
    railing()
    lift()


def drum(x, z):
    # 164. Crimped lid, two swages and a threaded bung.
    lathe("drum", (x, z), [(.51, 4), (.53, 4.12), (.53, 7.91), (.5, 7.98), (0, 7.98)], "blue_steel")
    for y in (4.06, 5.31, 6.56, 7.93):
        lathe("hoop", (x, z), [(.52, y - .07), (.566, y - .03), (.57, y + .05), (.526, y + .11)], "inset")
    for y in (4.29, 6.81):
        for k in range(6):
            h = y + .14 * k
            lathe("rib", (x, z), [(.528, h), (.539, h + .038), (.528, h + .078)], "blue_steel", 40)
    bead((x - .21, 8.03, z + .12), .139, "rail", .51)
    bead((x - .21, 8.13, z + .12), .093, "blue_steel", .39)


def duct(x, z, y, turn):
    # 1-3, 75, 179. Sweep a corrugated skin from the wall round a 90 degree bend.
    with frame(x, 0, z, turn, 2):
        plate("flange", .03, y - 1.98, 0, 1.97, y + 1.98, 1, "casing", .036)
        for d, r, mat in ((1, .9, "leaf"), (1.09, .837, "inset")):
            rod("seal", (1, y, d), (1, y, d + .09), r, mat)
        bead((1, y + 1.8, 1.05), .112, "turquoise", .5)
        length = pi / 2 + (y - 6) / 2
        def skin(u, v):
            d = length * v
            t = min(pi / 2, d)
            r = .827 - .064 * math.cos(round(length * 5) * math.tau * v)
            q = 1 + r * math.sin(math.tau * u)
            return (1 + r * math.cos(math.tau * u), y - 2 + 2 * q * math.cos(t) - 2 * (d - t),
                    1 + q * math.sin(t))
        sheet("bellows", skin, 64, 48 * round(length), "blue_steel", thick=.022)
        lathe("boot", (1, 2), [(.89, 4), (.894, 4.12), (.81, 4.25)], "alloy")


def vent(x, y, z, width, height):
    plate("vent", x - width / 2, y - height / 2, z, x + width / 2, y + height / 2, z + .045, "casing")
    for i in range(3):
        u = x + (i - 1) * width * .26
        for j in range(10):
            h = y + (j - 4.5) * height * .077
            plate("slot", u - width * .111, h - .059, z + .043, u + width * .111, h + .059, z + .066, "black", .006)
    for s in (-1, 1):
        for t in (-1, 1):
            bead((x + s * width * .445, y + t * height * .437, z + .052), .038, "alloy")


def waiting():
    duct(0, 37, 14, 0)
    duct(7, 29, 8, 1)
    vent(1, 8.5, 37, 1.79, 2.71)
    vent(35.62, 6.57, 7, 1.02, 2.67)
    dish(1, 18.52, 37)
    dish(35.58, 10.54, 7)
    for x, z in ((13.5, 7.5), (12.5, 8.5), (7.5, 12.5)):
        drum(x, z)
    # 65, 138. Venetian blind with vertical tapes and two illuminated pelmets.
    plate("blind_base", 34, 3.84, 7, 35, 5, 13, "casing")
    for z in (7, 10):
        plate("pelmet", 34, 11, z, 35, 12, z + 3, "casing")
        plate("strip", 35, 11.33, z + .18, 35.05, 11.61, z + 2.82, "strip")
    for i in range(6):
        rod("tape", (34.68, 5, 7.5 + i), (34.68, 11, 7.5 + i), .027, "black")
    for i in range(10):
        h = 5.26 + .57 * i
        sheet("blind", lambda u, v: (34.55 + .31 * v, h - .18 * v, 7 + u * 6), 1, 1, "petrol", thick=.047)
    # 137. Rolled orange bench seats.
    for z in (8, 12):
        for x in (35.32, 37.68):
            for d in (-.43, .43):
                rod("leg", (x, 4, z + d), (x, 4.85, z + d * .8), .086, "sill")
        sheet("seat", lambda u, v: (35 + u * 3, 4.79 + .18 * math.cos(v * math.tau), z - .48 + v * .96),
              3, 24, "leaf", thick=.102)
        for d in (-.49, .49):
            rod("roll", (35, 4.89, z + d), (38, 4.89, z + d), .159, "orange")
            for x in (35, 38):
                bead((x, 4.89, z + d), .116, "turquoise")

def rack(x, y, z):
    # 156. Local variant of the two-pocket timetable stand in room 83.
    with frame(x, y, z):
        for u in (.075, .925):
            side = [(0, .04), (0, .96), (2.56, .12), (2.56, .04)]
            solid("cheek", [(u - .034, h, d) for h, d in side],
                  [(u + .034, h, d) for h, d in side], "inset", bevel=.012, carve=False)
            rod("rim", (u, .05, .96), (u, 2.56, .12), .044, "black")
        for k in range(2):
            h, d = .08 + 1.22 * k, .93 - .407 * k
            sheet("pocket", lambda u, v: (.08 + .84 * u, h + 1.22 * v, d - .407 * v),
                  1, 1, "rail", thick=.041)
            for offset in (.113, .511):
                sheet("guide", lambda u, v: (offset + .376 * u, h + 1.04 * v,
                                             d + .054 - .341 * v + .013 * math.sin(pi * u)),
                      6, 2, "guide", thick=.022)
            rod("retainer", (.06, h + .17, d + .051), (.94, h + .17, d + .051), .05, "black")


def reception():
    # 33, 36, 73, 74, 171. Two counters, the second tucked under the ramp.
    console(6, 2, 4, 1, 12, 15, ((.5, .5), (3.5, .5)))
    console(9, 1, 1, 1, 12, 15)
    console(37, 4, 5, 1, 4, 7, ((4.5, .5),))
    console(37, 5, 1, 1, 4, 7, ((.5, .5),))
    rack(9, 15, 1)
    rack(37, 7, 5)
    for x, y, z in ((8, 15, 2), (38, 7, 4)):
        for k in range(2):
            sheet("form", lambda u, v: (x + .04 + .76 * u + .13 * k, y + .013 + .019 * k + .03 * u**8,
                                        z + .02 + .72 * v + .19 * k + (.1 - .18 * k) * u),
                  8, 2, "forms", thick=.006)
    # 172. Desk microphone with a bent gooseneck.
    lathe("base", (7.5, 2.5), [(.38, 15), (.4, 15.15), (.34, 15.27), (.25, 15.31), (0, 15.32)], "blue_steel")
    bead((7.5, 15.32, 2.5), .211, "inset", .33)
    hose([(7.49 - .13 * math.sin(pi * t), 15.34 + math.sin(1.59 * t), 2.5 - .32 * t**3)
          for t in (i / 24 for i in range(25))], .032, "alloy")
    rod("pickup", (7.49, 16.34, 2.25), (7.49, 16.42, 2.04), .092, "inset")
    for k in range(3):
        rod("grille", (7.44 + k * .05, 16.5, 2.21), (7.44 + k * .05, 16.56, 2.065), .009, "alloy")
    # 146, 149. Swing bin and the attendant's stool.
    with frame(3.5, 12, 1.5):
        lathe("pedal", (0, 0), [(.39, 0), (.4, .11), (.32, .22), (.116, .33), (.09, .85)], "inset")
        lathe("bin", (0, 0), smooth_profile([(0, .8), (.36, .81), (.393, .93), (.39, 2.2),
                                              (.337, 2.56), (.2, 2.84), (0, 2.96)], 5), "tangerine")
        bead((0, 2.96, 0), .085, "inset", .6)
        rod("opening", (.27, 2.09, 0), (.397, 2.09, 0), .281, "black")
        rod("flap", (.396, 2.09, 0), (.414, 2.09, 0), .204, "leaf")
        rod("hinge", (.42, 2.43, -.163), (.42, 2.43, .163), .028, "black")
    lathe("column", (7.5, 1.5), [(.38, 12), (.39, 12.12), (.18, 12.28), (.132, 13.61), (.34, 13.78)], "inset")
    bead((7.5, 14.19, 1.5), .464, "tangerine", .4)
    rod("stay", (7.5, 13.67, 1.12), (7.5, 14.92, 1.1), .079, "alloy")
    for z, r, mat in ((1.06, .433, "petrol"), (1.11, .404, "tangerine")):
        o = bead((7.5, 14.9, z), r, mat, 1.16)
        for v in o.data.vertices:
            v.co.y = -z + (v.co.y + z) * .32


def plant():
    # 135. Wheeled jardiniere with drooping, two-tone metal leaves.
    def square(r, y):
        return [(12 + i * r, y, 2 + j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    solid("tub", square(.84, 12.18), square(.66, 13.89), "blue_steel", bevel=.032, carve=False)
    plate("lip", 11.32, 13.79, 1.32, 12.68, 13.93, 2.68, "leaf")
    plate("soil", 11.4, 13.93, 1.4, 12.6, 13.98, 2.6, "inset")
    for i in (-1, 1):
        for j in (-1, 1):
            bead((12 + .8 * i, 12.32, 2 + .8 * j), .198, "leaf")
    for i, (dx, dz, h) in enumerate(((-.93, .61, 19.7), (.63, -.38, 21.64), (-.68, -.15, 20.1),
                                     (.76, .12, 18.51), (.14, .87, 17.12), (.9, -.53, 16.9), (-.56, .49, 16.1))):
        def stem(t):
            return (12 + dx * (.19 + .81 * t**3), 13.94 + (h - 13.94) * (2.5 * t - 1.5 * t*t),
                    2 + dz * (.21 + .79 * t**3))
        hose([stem(j / 32) for j in range(33)], .031, "blue_steel")
        def leaf(u, v):
            x, y, z = stem(1)
            w = .197 * math.sin(pi * v) ** .68
            return (x + .32 * dx * math.sin(v * 2) + w * math.cos(u * math.tau),
                    y - (1.7 + .28 * (i % 3)) * v, z + .35 * dz * v + w * .63 * math.sin(u * math.tau))
        sheet("leaf", leaf, 24, 24, "blue_steel" if i % 2 else "alloy", thick=0)


# Sprite actors. The origin belongs to the first occurrence of each number.
def gates(left):
    for k in range(5):
        h = 4.5 + .98 * k
        if left:
            p, q = (6.69, h, 23.01), (6.69, h, 25.96)
        else:
            p, q = (21.01, h, 6.56), (23.96, h, 6.56)
        rod("bar", p, q, .069, "black")
        bead(q, .074, "inset")
    if left:
        return (3424, 824, 12528), (-468, 223, -385, 330)
    return (11520, 792, 3360), (341, 200, 424, 306)


def sensor(left):
    with frame(2.07, 15.4, 21.5, 1, 0) if left else frame(13.58, 15.4, 2.07):
        rod("boss", (0, 0, -.076), (0, 0, .117), .201, "black")
        bead((0, 0, .104), .214, "alloy")
        rod("eye", (0, .07, .16), (0, .24, .317), .091, "blue_steel")
        bead((0, .24, .317), .079, "ice")
    if left:
        return (1280, 3712, 11168), (-476, 41, -452, 65)
    return (6959, 3616, 1120), (262, -56, 287, -32)


def grille():
    vent(22.98, 6.87, .88, 1.62, 3.08)
    return (11744, 1392, 464), (505, 146, 554, 220)


def lever():
    with frame(12, 7.63, 9.55, 1, 0):
        plate("back", -.244, -1.32, 0, .244, 1.32, .05, "alloy")
        plate("slot", -.146, -1.03, .04, .146, 1.09, .117, "sill")
        profile = [(0, .96), (.2, .98), (.2, -.13), (.277, -.99), (.119, -1.05), (.02, -.23)]
        solid("lever", [(-.113, y, d) for d, y in profile], [(.113, y, d) for d, y in profile],
              "ruby", bevel=.023, carve=False)
    return (6143, 1536, 4864), (48, 116, 72, 172)


decks()
shell()
outer_wall()
gallery()
waiting()
reception()
plant()
bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFDDB0", 95 * k, shadow_soft_size=size)
fill("A6B0B8", .8)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {188: lambda: gates(False), 189: lambda: gates(True), 194: lambda: sensor(True),
                  196: lambda: sensor(False), 198: grille, 205: lever}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o.type == "MESH" and a.sprite in (188, 189, 198):
            o.visible_shadow = False
    bake(a, window, at=at)

# Painter's list, upright, width:height.
# estacion_guide.png 3:5 (156) - one folded timetable for both racks. Warm grey
# paper, cream border, a pale masthead above a desaturated petrol shuttle photo,
# charcoal columns and a tiny route diagram. Omit the rack and retaining rods.
