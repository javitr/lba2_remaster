"""Spaceport stairwell and control tower (85). Bake with --out DIR [--sprite 150|155|185|219]."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_parts import bead, hose, plate
from house_kit import M, TEX, Nodes, frame, glow, lathe, paint, picture_material, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from station_parts import barrel_cap, button, dish, floor_plates, jamb, lintel, post, wall_bay

WINDOW = (-344, -336, 352, 1456)
a = options()
tau = math.tau


def grating():
    # 8. Two interleaved rows of hexagonal openings, with a bright rolled lip.
    n = Nodes("grating")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(3.5, 3.5 / math.sqrt(3), "Object"), xy.inputs[0])

    def cell(shift):
        x, z = [n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("ADD", p, shift)), .5))
                for p in (xy.outputs[0], xy.outputs[1])]
        return n.math("MAXIMUM", x, n.math("ADD", n.math("MULTIPLY", x, .5), n.math("MULTIPLY", z, 1.5)))

    r = n.math("MINIMUM", cell(0), cell(.5))
    relief = n.ramp(r, (.2, .0), (.29, .12), (.36, 1.), (.42, .72))
    c = n.ramp(r, (.18, "90B1B6"), (.25, "35434C"), (.3, "282527"), (.36, "93A0A3"), (.42, "474C52"))
    return n.done(n.surface(c, .45, n.bump(relief, .86, .04), metal=.33))


def glazing(near):
    # A single optical surface. Let the near panels transmit the view of the instruments.
    n = Nodes("clear" if near else "sky")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), xy.inputs[0])
    u, v = xy.outputs[0], xy.outputs[1]
    band = n.math("ADD", n.math("MULTIPLY", u, .52), n.math("MULTIPLY", v, .48))
    c = n.ramp(band, (0, "A5D3D8"), (.31, "86BCD0"), (.34, "D2EEF6"), (.36, "93C6D6"),
               (.65, "7FB2D6"), (1, "A9D8E2"))
    shader = n.surface(c, .24, coat=.3)
    if near:
        mix = n.new("ShaderNodeMixShader")
        n.put(.17, mix.inputs[0])
        n.put(n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
        n.put(shader, mix.inputs[2])
    else:
        mix = n.new("ShaderNodeAddShader")
        e = n.new("ShaderNodeEmission")
        n.put(c, e.inputs[0])
        n.put(.2, e.inputs[1])
        n.put(shader, mix.inputs[0])
        n.put(e.outputs[0], mix.inputs[1])
    return n.done(mix.outputs[0])


M.update(grating=grating(), clear=glazing(True), sky=glazing(False),
         duct=paint("duct", "72ABB6", .29, .45, bump=.16, coat=.38),
         leaf=paint("leaf", "D55933", .42, .16, coat=.22),
         forms=paint("forms", "DFD6BD", .8), signal=glow("signal", "55E5EF", .95),
         readout=glow("readout", "FF3420", .85), crt=paint("crt", "100D11", .18, .26, coat=.85),
         guide=(picture_material("guide", "estacion_guide.png", .66)
                if (TEX / "estacion_guide.png").is_file() else paint("guide", "948E80", .68)))


def channel(x, z, width, depth, bottom, top, edges):
    # Hollow cut faces, including the returns around the two square shafts.
    plate("web", x + .01, bottom, z + .01, x + width - .01, top - .8, z + depth - .01, "sill")
    for edge in edges:
        u = x + (width - .21 if edge == "r" else 0)
        v = z + (depth - .21 if edge == "f" else 0)
        plate("skin", u, bottom, v, u + (.21 if edge in "lr" else width), top,
              v + (.21 if edge in "bf" else depth), "casing", .017)


def curved_end(x, z, turn):
    # 71, 173. The open channel turns down the end of the tall wall.
    with frame(x, 0, z, turn):
        plate("end", .04, 1, 0, .96, 24.14, .8, "sill")
        for u in (0, .79):
            profile = [(1, 0), (25, 0)]
            profile += [(24 + math.cos(t), .5 + .5*math.sin(t)) for t in (tau*i/64 for i in range(17))]
            profile += [(1, 1)]
            solid("bend", [(u, h, d) for h, d in profile], [(u + .21, h, d) for h, d in profile],
                  "casing", bevel=.018, carve=False)


def coil(x, y, z):
    # 178. The hose turns back into the recess at both ends.
    plate("back", x, y, z, x + 2, y + 6, z + .48, "sill")
    for u in (x, x + 1.91):
        plate("rail", u, y, z + .47, u + .09, y + 6, z + 1, "crown")
    for h in (y, y + 5.86):
        plate("hood", x, h, z + .45, x + 2, h + .14, z + 1, "worktop")
    for i in range(7):
        hose([(x + 1 - .87*math.cos(t), y + .56 + .8*i - .09*math.sin(t), z + .46 + .42*math.sin(t))
              for t in (math.pi*k/28 for k in range(29))], .117, "alloy")


def flight(x, y, z, rise, across=False):
    # 78, 80-83, 152. Keep every rib crest on the collision plane.
    def cut(u):
        return [(x + d, y + rise*d - h, z + u) if across else (x + u, y + rise*d - h, z + d)
                for d, h in profile]

    profile = [(0, .43), (2, .43), (2, .055), (0, .055)]
    solid("stringer", cut(0), cut(2), "inset", bevel=.012, carve=False)
    for i in range(10):
        d = i / 5
        profile = [(d, .085), (d + .2, .085), (d + .2, .045), (d + .17, 0), (d + .02, 0)]
        solid("tread", cut(0), cut(2), "rail", bevel=.007, carve=False)


def stairs():
    floor_plates(5, 8, 6, 5)
    floor_plates(9, 5, 2, 3)
    for y in (1, 9, 17):
        floor_plates(9, 1, 2, 2, y + 2)
        flight(9, y + 2, 3, -1)
        if y != 1:
            floor_plates(9, 5, 2, 2, y)
        if y < 17:
            flight(7, y + 4, 1, -1, True)
            floor_plates(5, 1, 2, 2, y + 4)
            flight(5, y + 4, 3, 1)
            floor_plates(5, 5, 2, 2, y + 6)
            flight(7, y + 6, 5, 1, True)

    for z in (1, 3, 5):
        wall_bay(4, z, 1, top=24)
    for x in (5, 7):
        wall_bay(x, 0, top=24)
    wall_bay(9, 0, top=19)
    coil(9, 19, 0)
    channel(4, 0, 1, 1, 1, 25, "lrbf")
    channel(4, 1, 1, 6, 24, 25, "lr")
    channel(5, 0, 4, 1, 24, 25, "bf")
    curved_end(4, 7, 0)
    curved_end(11, 0, 1)
    channel(11, 1, 1, 12, 1, 3, "lr")
    channel(5, 13, 6, 1, 1, 3, "bf")
    channel(11, 13, 1, 1, 1, 3, "rf")
    plate("mitre", 11, 1, 13, 11.21, 3, 13.21, "casing")
    wall_bay(5, 7, top=8)
    wall_bay(7, 7, top=8)
    channel(5, 7, 4, 1, 8, 9, "bfr")
    plate("cheek", 8, 1, 5, 9, 7.98, 7, "casing")
    button(8.5, 4, 8)
    button(9, 4, 7.5, 1)
    plate("pillar", 7, 1, 3, 9, 24, 5, "casing", .025)
    channel(7, 3, 2, 2, 24, 25, "lrbf")
    plate("boss", 7.81, 24, 3.81, 8.19, 25, 4.19, "casing")
    for h in (9, 17):  # 153
        for i in range(3):
            for j in range(8):
                u, y = 7.24 + .5*i, h + .5 + .245*j
                plate("slot", u, y, 4.99, u + .416, y + .155, 5.015, "black", .004)
                plate("slat", u, y + .13, 5, u + .416, y + .18, 5.048, "alloy", .005)


def entrance():
    floor_plates(3, 10, 2, 2)
    floor_plates(4, 9, 1, 1)
    wall_bay(3, 9, width=1)
    wall_bay(4, 8, width=1)
    bead((5, 8.08, 8.5), .114, "crown")
    for z in (9, 12):
        jamb(4, z, 1)
    lintel(4, 10, 1)
    wall_bay(3, 13, width=1)
    channel(4, 13, 1, 1, 1, 9, "lrf")
    for z in (8, 13):
        barrel_cap(3, 9, z)
    barrel_cap(3, 9, 9, 4, bolts=False)
    for i in range(8):
        for j in range(8):
            def tile(u, v):
                t = math.pi * (j + .018 + .964*u) / 8
                r = 1.012 + .014 * math.sin(math.pi*u) * math.sin(math.pi*v)
                return 4 + r*math.cos(t), 9 + 2*r*math.sin(t), 9 + (i + .024 + .952*v)/2
            sheet("tile", tile, 5, 3, "duct", thick=.019)

    # 3, 11, 75. Same elbow as the main hall, nine courses lower.
    plate("apron", 3, .81, 14, 5, 1, 17, "worktop", .024)
    plate("shoe", 3, 1, 15, 5, 1.1, 17, "crown", .025)
    plate("flange", 3, 3, 14, 5, 7, 14.52, "crown", .031)
    rod("clamp", (3.84, 6.86, 14.59), (4.16, 6.86, 14.59), .058, "petrol")
    for d, mat in ((14.52, "tangerine"), (14.61, "inset")):
        rod("seal", (4, 5, d), (4, 5, d + .11), .93, mat)

    def skin(u, v):
        bend = math.pi / 2
        s = (1.4 + bend)*v - .42
        t = min(bend, max(0, s))
        r = .811 + .047*math.cos(tau*v*12)
        h = r*math.sin(tau*u)
        return (4 + r*math.cos(tau*u), 3 + 2*((1+h)*math.cos(t) - max(0, s-bend)),
                15 + (1+h)*math.sin(t) + min(0, s))
    sheet("bellows", skin, 64, 190, "duct", thick=0)
    lathe("foot", (4, 16), [(.88, 1.09), (.89, 1.17), (.81, 1.24)], "blue_steel")


def pane(start, side, near):
    # 157-160. The diagonal crosses the quarter circle in each four-brick bay.
    def p(u, h, d=0):
        face = (64 if near else 50) + d
        return (face, h, start + u) if side else (start + u, h, face)

    def bar(u, h, w, height):
        plate("sash", *p(u, h, -.11), *p(u + w, h + height), "worktop", .014)

    for h in (12, 19.55):
        bar(0, h, 4, .45)
        for k in range(5):
            bead(p(.8 + .6*k, h + .225, .002), .075, "black", .88)
    for u in (0, 3.74):
        bar(u, 12.45, .26, 7.1)
        for k in range(6):
            bead(p(u + .13, 13 + 1.2*k, .002), .073, "black")
    sheet("window", lambda u, v: p(.22 + 3.56*u, 12.4 + 7.2*v, -.068), 1, 1,
          "clear" if near else "sky", thick=0)
    flip = -1 if near else 1
    hose([p(2 + flip*(3.52*math.sin(t) - 1.76), 16 + flip*(7.16*math.cos(t) - 3.58), -.032)
          for t in (tau*k/160 for k in range(41))], .051, "crown")
    rod("brace", p(.24, 12.42, -.012), p(3.76, 19.58, -.012), .064, "alloy")


def tower():
    # 8, 119, 151. Leave the six-by-six opening in the middle.
    for x, z, w, d in ((51, 51, 12, 3), (51, 60, 12, 3), (51, 54, 3, 6), (60, 54, 3, 6)):
        plate("grate", x, 7.82, z, x + w, 8, z + d, "grating", .008)
    for x, z, w, d in ((54, 54, 6, 1), (54, 59, 6, 1), (54, 55, 1, 4), (59, 55, 1, 4)):
        plate("sole", x, 7.78, z, x + w, 8, z + d, "sill")
        channel(x, z, w, d, 8, 9, "bf" if w == 6 else "lr")
    for x in (54, 59):
        for z in (54, 59):
            plate("mitre", x, 8, z + .21, x + .21, 9, z + .79, "casing")
            plate("mitre", x + .79, 8, z + .21, x + 1, 9, z + .79, "casing")
    wall_bay(54, 55, 1, 2, 8)
    wall_bay(54, 57, 1, 5, 8, 1)
    wall_bay(55, 54, bottom=2, top=8, width=1)
    coil(56, 2, 54)
    wall_bay(58, 54, bottom=7, top=8, width=1)

    for x in (50, 63):
        for z in (50, 63):
            post(x, z, bottom=11 if x == z == 50 else 6, top=20)
            corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            solid("seat", [(x + .5 + i*.5, 20, z + .5 + j*.5) for i, j in corners],
                  [(x + .5 + i*.22, 20.48, z + .5 + j*.22) for i, j in corners],
                  "crown", bevel=.012, carve=False)
    for i in range(51, 63, 2):
        wall_bay(i, 63, bottom=7, top=11)
        wall_bay(63, i, 1, 7, 11)
    for y in (6, 11):
        plate("rail", 51, y, 63, 63, y + 1, 64, "casing")
        plate("rail", 63, y, 51, 64, y + 1, 63, "casing")
    for side in (False, True):
        for near in (False, True):
            for start in (51, 55, 59):
                pane(start, side, near)
    dish(50.57, 18.95, 51)


def console_top(x, z, levers=False):
    # 192 and sprites 150, 155. The rolled cheeks rise to meet the rear rail.
    with frame(x, 11, z, 0, 2):
        curve = [(0, 0), (0, .89)] + [(math.sin(t), .095 + .795*math.cos(t))
                                       for t in (tau*i/80 for i in range(1, 21))] + [(1, 0)]
        for u in (.025, 1.866):
            solid("cheek", [(u, y, d) for d, y in curve], [(u + .109, y, d) for d, y in curve],
                  "crown", bevel=.013, carve=False)
        plate("tray", .11, .012, .04, 1.89, .117, .997, "inset")
        plate("rail", .11, .09, 0, 1.89, .882, .088, "casing")
        if levers:
            for i, d in enumerate((.71, .4, .34, .64, .69, .28)):
                u = .31 + .275*i
                plate("slide", u - .078, .116, .17, u + .078, .146, .91, "alloy")
                plate("slot", u - .049, .144, .21, u + .049, .155, .87, "black")
                rod("lever", (u, .15, d), (u, .56, d), .034, "crown")
                bead((u, .59, d), .078, "tangerine")
        else:
            plate("reader", .36, .116, .24, 1.62, .157, .49, "crown")
            plate("slot", .43, .154, .317, 1.55, .17, .41, "black")
            for u in (.37, .7, 1.03):
                bead((u, .133, .78), .071, "crown", .48)
            plate("display", 1.18, .116, .58, 1.74, .153, .88, "signal")


def instrument(z, number):
    # 194-197. Convex instrument faces on the left return of the desk.
    with frame(50, 11, z, 1, 2):
        def height(d):
            return .13 + .88*math.sqrt(max(0, 1 - d*d))

        def face(u, d, extra=0):
            return u, height(d) + extra, d

        profile = [(0, 0), (1, 0)] + [(math.cos(t), .13 + .88*math.sin(t))
                                      for t in (tau*i/112 for i in range(29))]
        for u in (.012, 1.88):
            solid("cheek", [(u, h, d) for d, h in profile], [(u + .108, h, d) for d, h in profile],
                  "crown", bevel=.012, carve=False)
        mat = {194: "alloy", 195: "inset", 196: "black", 197: "rail"}[number]
        sheet("fascia", lambda u, v: face(.11 + 1.78*u, math.sin(v*tau/4)), 1, 32, mat, thick=-.033)
        if number == 196:
            def oval(u, v):
                r = .001 + .999*v
                return face(1 + .83*r*math.cos(tau*u), .49 + .438*r*math.sin(tau*u), .025 + .13*(1-r*r))
            sheet("scope", oval, 64, 12, "crt", thick=0)
            hose([oval(k/64, 1) for k in range(65)], .018, "sill")
        elif number == 197:
            sheet("panel", lambda u, v: face(.17 + 1.66*u, .06 + .69*v, .015), 1, 12, "black", thick=0)
            for i in range(2):
                u = .24 + i*.79
                for j in range(3):
                    d = .13 + .19*j
                    for k in range(5):
                        s = u + .128*k
                        sheet("readout", lambda a, b: face(s + .106*a, d + .113*b, .029), 1, 3,
                              "signal" if (k + 2*j + i) % 4 == 1 else "readout", thick=0)
                bead(face(u + .29, .86, .032), .088, "ruby", .65)
        elif number == 195:
            for i in range(3):
                rod("pencil", face(.21, .3 + .08*i, .05), face(.99, .32 + .08*i, .05), .022, "sill")
            sheet("memo", lambda u, v: face(.99 + .68*u, .15 + .54*v + .09*u, .046 + .03*u**6),
                  8, 10, "forms", thick=.006)
        else:
            for u in (.23, 1.27):
                for i in range(3):
                    d = .72 + .055*i
                    rod("vent", face(u, d, .012), face(u + .5, d, .012), .014, "inset")


def desk():
    # 64, 65, 73. Two strips below the consoles, another two along the glazing.
    plate("corner", 50, 7.85, 50, 52, 11, 52, "casing", .022)
    plate("top", 50, 10.91, 50, 52, 11.01, 52, "worktop")
    for x, z, turn in ((51, 50, 0), (50, 51, 1)):
        with frame(x, 0, z, turn, 12):
            plate("desk", 0, 7.84, 0, 12, 10.94, 1, "casing", .021)
            plate("top", 0, 10.93, 0, 12, 11, 1, "worktop")
            plate("back", 0, 11, -1, 12, 12, 0, "worktop")
            for y, d in ((8.5, 1), (11.5, 0)):
                plate("recess", .1, y - .235, d - .01, 11.9, y + .235, d + .018, "sill")
                plate("strip", .17, y - .145, d + .012, 11.83, y + .145, d + .05, "strip", .025)
    # The first moving reader sits exactly over the last fixed reader.
    for x in ((54, 58) if a.sprite == 150 else (54, 58, 60)):
        console_top(x, 50)
    for z, number in ((52, 195), (54, 196), (56, 197), (59, 194), (61, 194)):
        instrument(z, number)
    for k in range(2):  # 171
        sheet("form", lambda u, v: (50.035 + .75*u + .13*k, 11.013 + .019*k + .03*u**8,
                                    58.02 + .72*v + .17*k + (.1 - .18*k)*u), 8, 2, "forms", thick=.006)
    # 21. A glass cap over a ribbed pedestal and a polished reflector.
    c = (50.5, 51.5)
    lathe("foot", c, [(.41, 11), (.44, 11.13), (.42, 11.36), (.29, 11.42), (.26, 11.93)], "black")
    lathe("collar", c, [(.4, 11.31), (.42, 11.4), (.28, 11.51)], "blue_steel")
    lathe("shade", c, [(.26, 11.89), (.46, 11.98), (.47, 12.07), (.29, 12.42)], "rail")
    for y in (11.55, 11.68, 11.81):
        lathe("rib", c, [(.27, y), (.286, y + .04), (.27, y + .08)], "inset")
    bead((50.5, 12.36, 51.5), .255, "signal")
    lathe("dome", c, [(.296*math.cos(t), 12.36 + .592*math.sin(t))
                      for t in (tau*i/80 for i in range(21))], "clear")
    LAMPS.append(((50.9, 12.86, 51.86), .13, .32))
    with frame(51, 7, 50):
        rack(0, 0)


def rack(x, z):
    # 156. Two sloping pockets, two folded guides abreast in each.
    for u in (.075, .925):
        side = [(4, .04), (4, .96), (6.56, .12), (6.56, .04)]
        solid("cheek", [(x + u - .034, y, z + d) for y, d in side],
              [(x + u + .034, y, z + d) for y, d in side], "inset", bevel=.012, carve=False)
        rod("rim", (x + u, 4.05, z + .96), (x + u, 6.56, z + .12), .044, "black")
    for k in range(2):
        y, d = 4.08 + 1.22 * k, z + .93 - .407 * k
        sheet("pocket", lambda u, v: (x + .08 + .84 * u, y + 1.22 * v, d - .407 * v),
              1, 1, "rail", thick=.041)
        for offset in (.113, .511):
            sheet("guide", lambda u, v: (x + offset + .376 * u, y + 1.04 * v,
                                         d + .054 - .341 * v + .013 * math.sin(math.pi * u)),
                  6, 2, "guide", thick=.022)
        rod("retainer", (x + .06, y + .17, d + .051), (x + .94, y + .17, d + .051), .05, "black")


def door_leaf():
    with frame(4.58, 1, 10, 1, 2):
        high = 6.87
        centre, radius = 4.87, .596
        for u in (.067, 1.933):
            plate("stile", u - .087, 0, -.117, u + .087, high, .117, "turquoise", .027)
            plate("seal", u - .025, .02, .112, u + .025, high - .02, .127, "petrol", .006)
        plate("header", .13, high - .12, -.101, 1.87, high, .101, "petrol")
        plate("kick", .14, .03, -.073, 1.86, 1.9, .073, "crown", .018)
        for i in range(5):
            bead((.265 + .368 * i, 1.58, .08), .066, "crown")
        # Split the flutes at the porthole. Trace each cut under the rolled rim.
        for i in range(7):
            u = .14 + i * 1.72 / 7
            width = 1.72 / 7
            for sign, edge in ((-1, 1.89), (1, high - .11)):
                def flute(s, v):
                    x = u + width * s
                    cut = centre + sign * 2 * math.sqrt(max(0, radius**2 - (x - 1)**2))
                    return x, edge + (cut - edge) * v, .041 + .024 * min(1, 12 * s, 12 * (1 - s))

                sheet("flute", flute, 24, 1, "leaf", thick=.098 if sign < 0 else -.098)
                end = centre + sign * 2 * math.sqrt(max(0, .62**2 - (u - 1)**2))
                rod("seam", (u, edge, .051), (u, end, .051), .012, "sill")
        def rim(u, v):
            t, p = math.tau * u, math.tau * v
            r = radius + .063 * math.cos(p)
            return 1 + r * math.cos(t), centre + 2 * r * math.sin(t), .039 + .113 * math.sin(p)
        sheet("porthole", rim, 80, 16, "turquoise", thick=0)
    return (2288, 256, 5120), (-186, 52, -124, 189)


def plunger():
    # 219. The drawing is offset down the jamb from the actor's pivot.
    for start, end, r, mat in ((4.955, 5.035, .318, "blue_steel"), (5.03, 5.12, .264, "black"),
                               (5.11, 5.5, .08, "tangerine"), (5.49, 5.59, .23, "tangerine"),
                               (5.59, 5.63, .102, "turquoise")):
        rod("plunger", (start, 5.01, 12.36), (end, 5.01, 12.36), r, mat)
    return (2608, 1024, 6192), (-189, 118, -154, 153)


def panel_sprite(levers):
    if levers:
        console_top(56.03, 50, True)
        return (29152, 2816, 25824), (119, 1089, 194, 1146)
    console_top(60, 50)
    return (31232, 2816, 25856), (215, 1139, 290, 1195)


stairs()
entrance()
tower()
desk()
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
    at, window = {150: lambda: panel_sprite(False), 155: lambda: panel_sprite(True),
                  185: door_leaf, 219: plunger}[a.sprite]()
    for o in room:
        o.visible_camera = False
        # Keep the jamb from shading the leaf and the plunger socket.
        if o.type == "MESH" and (a.sprite == 185 or (a.sprite == 219 and o.name.startswith("jamb"))):
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, without the rack or its retaining bars.
# estacion5_guide.png 3:5 (156) - folded spaceport timetable on warm grey paper.
# Wide ivory margins, pale masthead, charcoal columns, a faded petrol-blue photo
# of a shuttle and a cream route diagram. Four copies in two sloping pockets.
