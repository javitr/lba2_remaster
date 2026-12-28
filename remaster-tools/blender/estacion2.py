"""Spaceport main hall (82). Bake the room or the moving lift cover with --sprite 181."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, frame, glow, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from station_parts import barrel_cap, button, dish, floor_plates, post, wall_bay

WINDOW = (-672, -248, 880, 784)
a = options()
steps, proxy = [], []
tau = math.tau


def grating():
    """Bright cups in the second, finer pattern of deck plate (8)."""
    n = Nodes("grating")
    p = n.uv(4, 4, "Object")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(p, xy.inputs[0])
    x, z = [n.math("SUBTRACT", n.math("FRACT", xy.outputs[i]), .5) for i in range(2)]
    rr = n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", z, z))
    relief = n.ramp(rr, (.036, .0), (.073, .12), (.104, 1.), (.14, .72))
    c = n.ramp(rr, (.025, "90B1B6"), (.062, "35434C"), (.086, "282527"),
               (.107, "93A0A3"), (.14, "474C52"))
    return n.done(n.surface(c, .45, n.bump(relief, .86, .04), metal=.33))


M.update(grating=grating(), abyss=glow("abyss", "160F15", .42),
         duct=paint("duct", "72ABB6", .29, .45, bump=.16, coat=.38),
         stem=paint("stem", "A9BDC0", .4, .2, bump=.1), pod=paint("pod", "9CC4D2", .3, .3, bump=.12, coat=.4),
         husk=paint("husk", "C2AEA0", .34, .3, bump=.12, coat=.3),
         tile=paint("tile", "9ACAD0", .34, .18, bump=.09, coat=.36),
         shutter=paint("shutter", "958B98", .36, .55, bump=.11),
         pad=paint("pad", "B7ADBA", .45, .27), signal=glow("signal", "4FD9E6", .6),
         opal=paint("opal", "A6DDE1", .22, .17, coat=.65))


def deck():
    # 7, 8, 9-11, 15, 16, 32. The plain strips are the margins of the grates.
    def field(x, z, w, d, y, mat="worktop"):
        plate(mat, x, y - .18, z, x + w, y, z + d, mat, .011)

    for x in (5, 30):
        field(x, 4, 7, 7, 10)
        field(x + 1, 5, 6, 2, 10.001, "grating")
        floor_plates(x + 1, 8, 6, 2, 10.002)
    field(5, 11, 32, 3, 10)
    field(10, 14, 22, 4, 10)
    for x, u in ((5, 11), (30, 26)):
        field(x, 11, 7, 2, 10.002, "grating")
        field(u, 12, 4, 6, 10.004, "grating")
    for x in (16, 21):
        floor_plates(x, 13, 4, 5, 10.002)
    floor_plates(13, 2, 16, 8, 8)
    for i in range(12):  # 83, a fluted incline up to the gates
        z = 9 + i / 6
        y = z - 1
        section = [(y - .25, z), (y, z), (y + 1/6, z + 1/6), (y - .25, z + 1/6)]
        solid("groove", [(17, h, v) for h, v in section], [(24, h, v) for h, v in section],
              "inset", bevel=.011, carve=False)

    for x in (5, 31):
        floor_plates(x, 19, 6, 2, 5)
        plate("landing", x, 2, 21, x + 6, 5, 22, "casing")
        field(x, 21, 6, 1, 5.005)
    floor_plates(5, 22, 32, 6, 2)
    floor_plates(15, 28, 11, 5, 2)
    field(11, 19, 4, 3, 2)
    field(27, 19, 4, 3, 2)
    field(15, 19, 12, 6, 2.003)
    field(19, 25, 4, 8, 2.003)
    field(20, 23, 2, 10, 2.006, "grating")
    floor_plates(20, 20, 2, 2, 2.006)
    for x in (16, 23):
        field(x, 20, 3, 2, 2.006, "grating")
        floor_plates(x, 23, 3, 1, 2.006)
    for x, z, y in ([(i, 7, 8) for i in (15, 19, 23, 27)] +
                    [(i, 26, 2) for i in (8, 14, 28, 33)] + [(17, 29, 2), (24, 29, 2)]):
        plate("light", x, y + .002, z, x + 1, y + .018, z + 1, "diffuser")
        plate("centre", x + .27, y + .018, z + .27, x + .73, y + .025, z + .73, "diffuser")
    for x, z, y in ([(i, 15.5, 10) for i in (15.5, 20.5, 25.5)] +
                    [(i, j, 2) for i in (17.5, 24.5) for j in (19.5, 22.5, 24.5)]):
        lathe("socket", (x, z), [(.3, y), (.31, y + .06), (.28, y + .13), (.23, y + .14)], "crown")
        bead((x, y + .12, z), .245, "signal", .48)


def stairs():
    # 45-47. The depth pass follows the collision slopes, as in house.py.
    for x in (5, 32):
        plate("edge", x, 9.6, 13.9, x + 5, 9.995, 14.01, "crown")
        for i in range(10):
            z, y = 14 + i / 2, 9.75 - i / 2
            steps.append(plate("riser", x, 4.93, z, x + 5, y - .065, z + .5, "casing"))
            steps.append(plate("tread", x, y - .09, z, x + 5, y, z + .51, "crown"))
        proxy.append(sheet("slope", lambda u, v: (x + 5*u, 9.55 - 5*v, 14 + 5*v),
                           1, 1, "casing", thick=0))
    # 48, 50, 52, 54, 55. Each flight wraps two corners of a narrow landing.
    for x in (11, 30):
        for i in range(6):
            d, y = 2.75 - i / 2, 2.25 + i / 2
            left, right, front = x - d, x + 1 + d, 22 + d
            steps.append(plate("fan", left, 2, 22, right, y - .06, front, "casing", .023))
            steps.append(plate("tread", left, y - .08, 22, right, y, front, "crown"))
            lo, hi = (12, right) if x == 11 else (left, 30)
            steps.append(plate("return", lo, 2, 19, hi, y - .06, 22, "casing", .023))
            steps.append(plate("tread", lo, y - .08, 19, hi, y, 22, "crown"))
        plate("landing", x, 2, 19, x + 1, 5, 22, "worktop")
        for sign, start, back in ((-1, x, 22 if x == 11 else 19), (1, x + 1, 19 if x == 11 else 22)):
            proxy.append(sheet("side", lambda u, v: (start + sign*3*v, 4.55 - 3*v,
                               back + (22 + 3*v - back)*u), 1, 1, "casing", thick=0))
        proxy.append(sheet("front", lambda u, v: (x - 3*v + (1 + 6*v)*u, 4.55 - 3*v, 22 + 3*v),
                           1, 1, "casing", thick=0))


def roof(x, z, length, turn):
    # 26, 27. Ceramic sleeves over a continuous barrel, divided into small curved tiles.
    barrel_cap(x, 17, z, length, turn, False)
    with frame(x, 17, z, turn, 2, length):
        for i in range(length * 2):
            for j in range(8):
                def tile(u, v):
                    t = math.pi * (j + .018 + .964*u) / 8
                    r = 1.012 + .014 * math.sin(math.pi*u) * math.sin(math.pi*v)
                    return 1 + r*math.cos(t), 2*r*math.sin(t), (i + .024 + .952*v)/2
                sheet("ceramic", tile, 5, 3, "blue_steel", thick=.019)


def stripe(x, y, z, width, turn=0):
    with frame(x, y, z, turn, width):
        plate("channel", 0, 0, .94, width, .99, 1, "casing")
        plate("recess", .13, .25, .996, width - .13, .74, 1.016, "sill")
        plate("strip", .21, .35, 1.01, width - .21, .64, 1.045, "strip", .026)


def port(z):
    # 92. Rubber seal, orange rolled lip and two blue retaining clips.
    plate("flange", 4.85, 12, z - 1, 5, 16, z + 1, "crown", .034)
    rod("glass", (4.99, 14, z), (5.02, 14, z), .86, "abyss")
    for radius, tube, mat in ((.89, .052, "sill"), (.84, .061, "tangerine")):
        def rim(u, v):
            t, p = tau*u, tau*v
            r = radius + tube*math.cos(p)
            return 5.04 + tube*math.sin(p), 14 + 2*r*math.sin(t), z + r*math.cos(t)
        sheet("lip", rim, 72, 12, mat, thick=0)
    for y in (12.14, 15.86):
        rod("clamp", (5.07, y, z - .15), (5.07, y, z + .15), .057, "petrol")


def walls():
    # 58, 87, 97, 98, 101, 248. Crossed vault and its beacon.
    plate("corner", 3, 2, 2, 5, 17, 4, "casing")
    for turn in (0, 1):
        barrel_cap(3, 17, 2, 2, turn, False)
    bead((4, 19.42, 3), .49, "tangerine")
    lathe("tip", (4, 3), [(.42, 20.09), (.43, 20.2), (.04, 21.02), (0, 21.05)], "crown")
    for z in range(4, 29, 3):
        plate("rib", 3, 2, z, 5, 17, z + 1, "casing", .026)
        barrel_cap(3, 17, z)
        if z == 28:
            break
        bead((5, 16.08, z + .5), .114, "crown")
        roof(3, z + 1, 2, 0)
        plate("bay", 3, 2, z + 1, 4.93, 17, z + 3, "worktop")
        for y in range(16, 2, -3):
            if y == 13 and z % 6 == 4:
                port(z + 2)
            elif y >= 10 or (y == 7 and z >= 16) or (y == 4 and z >= 22):
                stripe(4, y, z + 1, 2, 1)
    dish(3.55, 15.95, 29)
    for x in (5, 29):
        barrel_cap(x, 17, 2, turn=1)
        roof(x + 1, 2, 6 if x == 5 else 7, 1)
        barrel_cap(x + (7 if x == 5 else 8), 17, 2, turn=1)
        plate("back", x, 2, 2, x + (8 if x == 5 else 9), 17, 3, "worktop")
    for x in (5, 7, 9, 11, 12, 29, 30, 31, 33, 35, 37):
        wall_bay(x, 3, bottom=2, top=17, width=1 if x in (11, 12, 29, 30, 37) else 2)
    for x in (5, 9, 31, 35):  # 153
        for i in range(3):
            for j in range(7):
                u, y = x + .21 + .51*i, 12.22 + .232*j
                plate("slot", u, y, 4, u + .43, y + .14, 4.015, "black", .004)
                plate("slat", u, y + .13, 4, u + .43, y + .17, 4.04, "alloy", .004)
    for x, y, z in ((11.5, 13, 4), (30.5, 13, 4), (11.5, 7, 19)):
        button(x, y, z)


def elbow(x, z, run, turn):
    # 1, 3, 4, 75. Sweep a corrugated skin along the tangent, bend and downpipe.
    plate("shoe", x - 1, 10, z - 1, x + 1, 10.1, z + 1, "crown", .025)
    with frame(x, 0, z, turn, 0, 0):
        if turn == 0:
            plate("flange", -1, 12, -2, 1, 16, -1.48, "crown", .031)
            rod("clamp", (-.16, 15.86, -1.41), (.16, 15.86, -1.41), .058, "petrol")
            for d, mat in ((-1.48, "tangerine"), (-1.39, "inset")):
                rod("seal", (0, 14, d), (0, 14, d + .11), .93, mat)
        bend = math.pi / 2
        def skin(u, v):
            s = (run + bend + .98)*v
            t = min(bend, max(0, s - run))
            r = .811 + .047*math.cos(tau*v*(19 if turn else 12))
            h = r*math.sin(tau*u)
            return (r*math.cos(tau*u), 12 + 2*((1+h)*math.cos(t) - max(0, s-run-bend)),
                    -1 + (1+h)*math.sin(t) + min(0, s-run))
        sheet("bellows", skin, 64, 190, "duct", thick=0)
        lathe("foot", (0, 0), [(.88, 10.09), (.89, 10.17), (.81, 10.24)], "blue_steel")


def parapet(x, z, end, bottom, top, along_z=False):
    # 73, 74, 174, 177, 181-184, 190, 203, 204. A deep channel between two thin skins.
    length = end - (z if along_z else x)
    with frame(x, 0, z, int(along_z), length):
        plate("channel", .01, bottom + .01, .02, length - .01, top - 1, .98, "sill")
        for d in (0, .78):
            plate("skin", 0, bottom, d, length, top, d + .22, "casing", .017)


def perimeter():
    for z, end, y in ((4, 13, 12), (13, 16, 10), (16, 19, 8), (19, 22, 6), (22, 28, 4)):
        parapet(37, z, end, 2, y, True)
    for x, z, end in ((5, 28, 14), (27, 28, 37), (15, 33, 17), (24, 33, 26)):
        parapet(x, z, end, 2, 4)
    for x in (14, 26):
        parapet(x, 29, 33, 2, 4, True)
    for x, z, edges in ((14, 28, "bn"), (26, 28, "bw"), (37, 28, "nf"),
                        (14, 33, "wf"), (26, 33, "nf"), (12, 10, "wf"), (29, 10, "nf")):
        y = 12 if z == 10 else 4
        plate("turn", x + .02, y - 1.99, z + .02, x + .98, y - 1, z + .98, "sill")
        for edge in edges:
            x0, z0 = x + .78*(edge == "n"), z + .78*(edge == "f")
            plate("return", x0, y - 2, z0, x0 + (.22 if edge in "wn" else 1),
                  y, z0 + (.22 if edge in "bf" else 1), "casing")
        u, v = x + (.78 if "w" in edges else 0), z + (.78 if "b" in edges else 0)
        plate("mitre", u, y - 1, v, u + .22, y, v + .22, "casing")
    for x in (12, 29):
        parapet(x, 4, 10, 8, 12, True)
    parapet(13, 10, 17, 8, 12)
    parapet(24, 10, 29, 8, 12)
    # 28, 58, 64, 67, 119, 183. The doorway itself is empty.
    for x in (17, 22):
        plate("pier", x, 2, 33, x + 1, 10, 34, "casing", .023)
        with frame(x + 1, 1, 33):
            # Two leaves of the jamb with a dark track down the middle.
            for d in (0, .55):
                plate("jamb", 0, 1, d, 1, 9, d + .45, "casing", .022)
            plate("track", .055, 1, .44, .945, 9, .56, "sill")
        barrel_cap(x, 10, 33)
    plate("head", 19, 9, 33, 22, 10, 33.96, "worktop")
    stripe(19, 9, 33, 3)
    for x in range(19, 22):
        plate("threshold", x, 1, 33, x + 1, 2, 34, "casing")


def lift(x):
    # 198-202. A concave roller shutter behind each pad, open towards +z.
    def arc(t, r, y):
        return x + r*math.cos(t), y, 4 - r*math.sin(t)

    def shutter(u, v):
        return arc(math.pi*u, 1.878 + .045*math.cos(tau*20*v), 9 + 8*v)

    sheet("shutter", shutter, 72, 160, "shutter", thick=.045)
    hose([arc(math.pi*i/64, 1.88, 17) for i in range(65)], .079, "turquoise")
    for s in (-1, 1):
        u = x + s*1.88
        rod("guide", (u, 9, 4), (u, 17, 4), .095, "turquoise")
        bead((u, 17, 4), .113, "orange")
    # Fill the spandrel behind the curve, including its exposed top.
    outline = [(x - 2, 2), (x + 2, 2), (x + 2, 4)]
    outline += [(x + 1.92*math.cos(t), 4 - 1.92*math.sin(t))
                for t in (math.pi*i/64 for i in range(65))]
    outline.append((x - 2, 4))
    solid("housing", [(u, 8, v) for u, v in outline], [(u, 16.97, v) for u, v in outline],
          "worktop", bevel=.009, carve=False)
    def platform(y, r):
        return [(x + s + r*math.cos(t), y, 4 + d + r*math.sin(t))
                for i, (s, d) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
                for t in ((i + j/12)*tau/4 for j in range(13))]
    solid("pad", platform(8, .91), platform(9, .99), "pad", bevel=.085, carve=False)
    # Block 201 centres its well at X = 24*(x-4). The moving lid is offset by
    # four pixels to the right in actor 7's rectangle.
    c = (x - .16, 3.84)
    lathe("rim", c, [(1.31, 8.98), (1.29, 9.1), (1.23, 9.16), (1, 9.17),
                     (.93, 9.12), (.91, 9.02)], "crown", 96)
    lathe("shaft", c, [(0, 9.025), (.93, 9.025)], "abyss", 96)


def cover():
    # 181. The first actor's centre in the image is (460, 183).
    c = (23, 3.84)
    lathe("cover", c, [(0, 9.13), (.92, 9.13), (.985, 9.19), (.994, 9.41),
                       (.953, 9.49), (.77, 9.5), (.713, 9.42), (.70, 9.33)], "crown", 96)
    lathe("gasket", c, [(.72, 9.33), (.716, 9.42), (.68, 9.43)], "inset")
    lathe("opal", c, [(.7, 9.38), (.66, 9.43), (.52, 9.46), (0, 9.48)], "opal", 96)
    return (11680, 2304, 1872), (422, 159, 498, 207)


def railing(x, y, z, end, supports, side=False):
    # 37, 38, 42-44, 126, 127. Turned feet, three-way sockets and bright ferrules.
    def at(u, h):
        return (x, y + h, u) if side else (u, y + h, z)
    rod("rail", at(z if side else x, 2.56), at(end, 2.56), .124, "inset")
    for u in supports:
        a0, _, b0 = at(u, 0)
        lathe("foot", (a0, b0), [(.328, y), (.32, y + .13), (.26, y + .18),
                                   (.21, y + .19)], "crown", 36)
        lathe("spindle", (a0, b0), [(.257, y + .15), (.225, y + .25), (.11, y + .39),
                                     (.083, y + .48), (.083, y + 2.53)], "inset", 32)
        bead(at(u, 2.56), .19, "inset")
        if not side and u in (10.5, 31.5) and y == 10:
            continue
        sign = -1 if side or u < (x + end)/2 else 1
        for p, q, r, mat in ((.05, .34, .18, "inset"), (.30, .423, .208, "crown"),
                              (.42, .437, .13, "lid")):
            rod("union", at(u + sign*p, 2.56), at(u + sign*q, 2.56), r, mat)


def gallery():
    # 6, 58, 64, 76, 98. Read the courses from the bottom up.
    plate("gallery", 10, 2, 14, 32, 9.91, 18, "casing", .017)
    plate("apron", 10, 2, 18, 32, 10, 18.94, "casing")
    for x in (10, 30):
        plate("end", x, 2, 18.9, x + 2, 10, 19, "casing")
    plate("ledge", 10, 1.8, 18.9, 32, 1.994, 19.05, "worktop")
    rows = (" TTTTTTTTTTTTTTTT ", "T      OOOO      T", "T  OO TTTTTT OO  T",
            "T  TT  TTTT  TT  T", "T OOOOOOTTOOOOOO T", "T TT TTTTTTTT TT T",
            "OOO  OOO  OOO  OOO")
    for y, row in enumerate(rows, 3):
        for i, cell in enumerate(row):
            x = i + 12
            if cell == "T":
                for u in (x, x + .5):
                    plate("tile", u + .006, y + .015, 18.93, u + .494, y + .985, 19, "tile", .016)
            elif cell == "O" and (not i or row[i - 1] != "O"):
                width = len(row[i:].split("T")[0].split(" ")[0])
                stripe(x, y, 18, width)
    supports = [x + i for x in (12, 17, 22, 27) for i in (.5, 1.5, 2.5)]
    railing(10.5, 10, 18.5, 31.5, [10.5, *supports, 31.5])
    for x in (10.5, 31.5):
        railing(x, 10, 14.08, 18.5, (14.5, 15.5), True)
    for x in (5, 31):
        railing(x + .07, 5, 21.5, x + 5.93, [x + d for d in (.5, 1.5, 4.5, 5.5)])


def bench():
    # 133, as in the guard room. The roll at the front curls up over the legs.
    curve = smooth_profile([(5.31, 4.78), (5.39, 4.46), (5.54, 3.67), (5.74, 3.17),
                            (6.03, 3.01), (6.38, 3.04), (6.59, 3.18), (6.7, 3.24)], 6)
    def sling(u, v):
        x, y = curve[round(u*(len(curve) - 1))]
        return x, y - .035*math.sin(math.pi*v), 23 + 3*v
    sheet("sling", sling, len(curve) - 1, 24, "tangerine", thick=.071)
    for x, y in (curve[0], curve[-1]):
        rod("roll", (x, y, 23), (x, y, 26), .139, "tangerine")
        for z in (23, 26):
            bead((x, y, z), .093, "petrol")
            bead((x, y, z + (.036 if z == 26 else -.036)), .077, "turquoise")
    for z in (23.19, 25.81):
        for x, s in ((5.38, 1), (6.62, -1)):
            rod("leg", (x, 2.04, z), (x + .14*s, 3.14, z), .096, "lid")
            bead((x, 2.075, z), .11, "tyre", .35)
        rod("brace", (5.47, 2.87, z), (6.58, 2.87, z), .067, "alloy")


def waste_bin(x, y, z, turn):
    # 146, 147. The opening faces the aisle.
    with frame(x, y, z, turn, 0, 0):
        lathe("pedal", (0, 0), [(0, 0), (.39, .02), (.4, .11), (.32, .22),
                                 (.116, .33), (.09, .85)], "inset")
        lathe("bin", (0, 0), smooth_profile([(0, .8), (.36, .81), (.393, .93),
                                             (.39, 2.2), (.337, 2.56), (.2, 2.84), (0, 2.96)], 5), "tangerine")
        bead((0, 2.96, 0), .085, "inset", .6)
        for start, end, r, mat in ((.285, .396, .29, "sill"), (.394, .407, .238, "black"),
                                   (.406, .418, .198, "orange")):
            rod("flap", (start, 2.09, 0), (end, 2.09, 0), r, mat)
        rod("hinge", (.42, 2.43, -.163), (.42, 2.43, .163), .028, "black")


def fountain(x, y, z):
    # 135. A metal plant with narrow, arching stems and heavy folded leaves.
    with frame(x, y, z):
        def square(r, h):
            return [(s*r, h, t*r) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        solid("planter", square(.89, 0), square(.64, 1.49), "tile", bevel=.041, carve=False)
        plate("band", -.66, 1.38, -.66, .66, 1.48, .66, "tangerine")
        plate("rim", -.637, 1.48, -.637, .637, 1.58, .637, "rail")
        plate("bed", -.528, 1.58, -.528, .528, 1.6, .528, "black")
        for u in (-.81, .81):
            for v in (-.81, .81):
                bead((u, .18, v), .197, "orange", .91)
        # Horizontal offsets measured along and across the camera diagonal.
        for i, (side, depth, high, drop, width) in enumerate((
                (-1.47, .12, 8.3, 2.45, .211), (-.68, -.42, 8.52, 1.91, .126),
                (.72, -.55, 9.91, -1.02, .189), (.49, .24, 8.45, 3.37, .168),
                (1.45, 0, 6.05, 1.89, .14), (-.91, .26, 5.57, 2.72, .123),
                (-.24, .45, 6.03, 1.13, .14))):
            def point(t, across=0, bulge=0):
                s = .42*math.sin(3*i)*(1-t) + side*t*t
                d = depth + .36*math.cos(4*i)*(1-t) + bulge
                h = 1.57 + (high - 1.57)*(1 - (1-t)**3) - drop*t**4
                return (s + d)*.5 + across, h, (d - s)*.5 - across
            hose([point(k/40) for k in range(31)], .05 if i != 2 else .062, "stem")
            def blade(u, v):
                r = 1.45*width*(.025 + math.sin(math.pi*v)**.68)
                t = tau*u + .76*v
                return point(.723 + .277*v, .71*r*math.cos(t), .96*r*math.sin(t))
            sheet("leaf", blade, 22, 24, "pod" if i % 2 == 0 else "husk", thick=0)


deck()
stairs()
walls()
perimeter()
gallery()
elbow(8, 6, 2, 1)
elbow(34, 6, .42, 0)
for x in (15, 19, 23, 27):
    lift(x)
for x in (16, 20, 24):  # 57, 99, 132, 145
    post(x, 11, bottom=10, top=18, switches=x != 24)
bench()
waste_bin(15.5, 2, 28.5, 0)
for x in (15.5, 25.5):
    waste_bin(x, 10, 11.5, 3)
for p in ((7, 10, 9), (21, 2, 21), (36, 2, 23)):
    fountain(*p)

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFDDB0", 95 * k, shadow_soft_size=size)
fill("A6B0B8", .8)
if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {181: cover}[a.sprite]()
    for o in room:
        o.visible_camera = False
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. The deck, shutter flutes and glazed tiles are procedural.
