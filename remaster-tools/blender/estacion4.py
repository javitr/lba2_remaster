"""Spaceport landing dock (78), library 7.
blender -b --factory-startup -P estacion4.py -- --out DIR [--sprite 181|334|187]
"""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, frame, glow, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate, prism
from station_parts import barrel_cap, button, dish, floor_plates, wall_bay, wired_glass

WINDOW = (-552, 256, 808, 1288)
a = options()
pi = math.pi


def stamped():
    """8. Four small pale blue studs per brick in each direction."""
    n = Nodes("stamped")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(4, 4, "Object"), xy.inputs[0])
    x, z = [n.math("SUBTRACT", n.math("FRACT", xy.outputs[i]), .5) for i in range(2)]
    r = n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", z, z))
    relief = n.ramp(r, (.04, 1.), (.115, 0.), (.17, .42))
    c = n.ramp(r, (.027, "A5C9CB"), (.077, "628792"), (.114, "332F31"), (.17, "80756E"))
    return n.done(n.surface(c, .47, n.bump(relief, .8, .03), metal=.34))


def vessel(name, *colours):
    """A docking barrel, by the way it faces, with one standing highlight."""
    n = Nodes(name)
    g = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
    turn = n.math("MULTIPLY", n.math("SUBTRACT", g.outputs[0], n.math("MULTIPLY", g.outputs[1], -1)), .7071)
    c = n.ramp(n.math("ADD", n.math("MULTIPLY", turn, .5), .5),
               *zip((0, .22, .36, .45, .7, 1), colours))
    both = n.new("ShaderNodeAddShader")
    e = n.new("ShaderNodeEmission")
    n.put(c, e.inputs[0])
    e.inputs[1].default_value = .16
    n.put(e.outputs[0], both.inputs[0])
    n.put(n.surface(c, .24, coat=.6), both.inputs[1])
    return n.done(both.outputs[0])


def opal():
    n = Nodes("opal")
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "A9DDE2"), (.53, "7DB9C3"), (1, "42707C"))
    both = n.new("ShaderNodeAddShader")
    e = n.new("ShaderNodeEmission")
    n.put(c, e.inputs[0])
    e.inputs[1].default_value = .2
    n.put(e.outputs[0], both.inputs[0])
    n.put(n.surface(c, .24, coat=.6), both.inputs[1])
    return n.done(both.outputs[0])


M.update(stem=paint("stem", "A9BDC0", .4, .2, bump=.1), pod=paint("pod", "9CC4D2", .3, .3, bump=.12, coat=.4),
         husk=paint("husk", "C2AEA0", .34, .3, bump=.12, coat=.3), vessel=vessel("vessel", "5C95A0", "8CC3CD", "F4FBFF", "A5CCDC", "86BEC8", "588C97"),
         throat=vessel("throat", "43424C", "7D7F8C", "D8D9DC", "A9ACB6", "6E7280", "383A44"), stamped=stamped(), opal=opal(), smoked=wired_glass("smoked", "568C96", .22, 2),
         tile=paint("tile", "72A3AA", .32, .25, coat=.42),
         arrow=paint("arrow", "C75437", .57, dirt=.41), paper=paint("paper", "DED6C5", .8),
         case=paint("case", "B98460", .67), bag=paint("bag", "124035", .53),
         unlit=paint("unlit", "438151", .26, coat=.6), pane=glow("pane", "2FA9B8", .62), lit=glow("lit", "C5FFD8", 1.2))
for name, colour in (("schedule", "231F20"), ("guide", "888882")):
    file = "estacion_guide.png" if name == "guide" else "estacion4_" + name + ".png"
    M[name] = picture_material(name, file, .68) if (TEX / file).is_file() else paint(name, colour, .68)


def tread(x, z, w, d, y):
    plate("tread", x, y - .11, z, x + w, y, z + d, "stamped", .006)
    for i in (0, w):
        plate("trim", x + i - .022, y - .05, z, x + i + .022, y + .008, z + d, "crown", .005)
    for j in (0, d):
        plate("trim", x, y - .05, z + j - .022, x + w, y + .008, z + j + .022, "crown", .005)


def platform():
    # 7-11, 15, 32, 88, 89, 119, 150. Two deck levels, 6 and 8.
    for x, z, w, d in ((33, 34, 19, 15), (38, 49, 4, 8), (43, 49, 4, 8)):
        plate("edge", x, 5.79, z, x + w, 5.93, z + d, "crown", .02)
        plate("deck", x, 5.9, z, x + w, 5.985, z + d, "worktop", .012)
    for x in (39, 44):
        floor_plates(x, 49, 2, 8, 6)
    for x in (34, 47):
        tread(x, 34, 4, 3, 6)
    tread(34, 37, 17, 5, 6)
    for x in (34, 43):
        tread(x, 43, 8, 5, 6)
    for x in (39, 43):
        plate("marking", x, 5.98, 42, x + 3, 6, 43, "stamped", 0)
        points = [(.24, 42.15), (2.76, 42.15), (1.5, 43.78)]
        if x == 43:
            points = [(u, 86-z) for u, z in points]
        prism("chevron", [(x+u, z) for u, z in points], 6, 6.022, "arrow")
    plate("median", 37, 5.998, 45, 48, 6.035, 46, "worktop", .009)
    plate("foundation", 33, 5.91, 33, 52, 7.98, 34, "casing", .026)
    plate("skirt", 51, 5.91, 19, 52, 7.98, 33, "casing", .022)
    plate("concourse", 34, 7.73, 21, 52, 7.985, 34, "worktop", .008)
    plate("threshold", 41, 7.81, 19, 44, 8, 21, "sill")
    for x in range(35, 39):
        for z in range(21, 25):
            plate("mat", x + .008, 7.98, z + .008, x + .992, 8, z + .992, "sill", .004)
    for z in (22, 26, 30):
        tread(41, z, 3, 3, 8)
        floor_plates(45, z, 5, 3, 8)
        if z != 22:
            floor_plates(35, z, 5, 3, 8)
        for x in (40.5, 44.5):
            lathe("marker", (x, z + 1.5), [(.26, 7.98), (.235, 8.1), (.18, 8.14)], "crown", 32)
            bead((x, 8.12, z + 1.5), .178, "ice", .53)
    # 45, 48, 52, 54, 55. Each nosing retreats half a brick on three sides.
    for i in range(5):
        h = 6 + .5 * i
        plate("step", 38 + i * .5, h - (.5 if i else .14), 34,
              47 - i * .5, h, 37 - i * .5, "worktop", .016)
        if i:
            plate("nosing", 38 + i * .5, h - .49, 36.97 - i * .5,
                  47 - i * .5, h - .035, 37.005 - i * .5, "crown", .009)
    # 17, 19, 187. Three resilient rings on each telescoping leg.
    for x, z in ((51, 33), (33, 48), (38, 48), (41, 48), (46, 48), (51, 48), (41, 56), (46, 56)):
        c = x + .5, z + .5
        lathe("pier", c, [(0, 0), (.35, .02), (.49, .24), (.5, 1.6), (.42, 2.4),
                           (.33, 3.66), (.33, 5.16), (.47, 5.65), (.48, 5.84)], "alloy")
        for i in range(3):
            y, r = 1.66 + .81 * i, .64 - .059 * i
            lathe("rib", c, [(r - .21, y), (r - .04, y), (r, y + .06), (r, y + .31),
                              (r - .04, y + .37), (r - .21, y + .37)], "black", 48)


def railings():
    # 37-39, 41-44, 121, 123-129. End sockets look along the pipe.
    feet = set()

    def run(x, z, end, along_x, supports, y=6, ends=""):
        def p(t):
            return (t, y + 2.5, z) if along_x else (x, y + 2.5, t)
        start = x if along_x else z
        rod("handrail", p(start), p(end), .116, "inset")
        for t in supports:
            u, _, v = p(t)
            if (u, v) in feet:
                continue
            feet.add((u, v))
            lathe("shoe", (u, v), [(.31, y), (.3, y + .13), (.23, y + .18)], "crown", 32)
            lathe("upright", (u, v), [(.24, y + .13), (.22, y + .24), (.087, y + .53),
                                        (.077, y + 2.43)], "inset", 24)
            bead(p(t), .16, "inset")
        for t, s, flag in ((start, 1, "a"), (end, -1, "b")):
            if flag in ends:
                rod("ferrule", p(t), p(t + .112 * s), .215, "crown")
                rod("plug", p(t - .012 * s), p(t + .01 * s), .154, "inset")
    for x in (33.5, 51.5):
        run(x, 34, 48.5, False, (34.5, 38.5, 42.5, 45.5, 48.5), ends="a")
    run(33.5, 42.5, 38, True, (37.5,), ends="b")
    run(47, 42.5, 51.5, True, (47.5,), ends="a")
    run(37, 45.5, 48, True, (37.5, 42.5, 47.5), ends="ab")
    run(42.5, 43, 48.5, False, (43.5, 48.5), ends="a")
    for x, end in ((33.5, 38.5), (41.5, 43.5), (46.5, 51.5)):
        run(x, 48.5, end, True, ())
    for x in (38.5, 41.5, 43.5, 46.5):
        run(x, 48.5, 57, False, (48.5, 52.5, 56.5), ends="b")
    for x in (35, 44):
        run(x, 33.5, x + 6, True, (x + .5, x + 5.5), 8, "ab")


def dock(x):
    # 112-118, 120. An annular flange with a rounded square outside edge.
    c = x, 59
    for y in ((6,) if a.sprite == 181 else (6, 13.23)):
        def at(u, v):
            t = u * math.tau
            dx, dz = math.cos(t), math.sin(t)
            r = 2 / max(abs(dx), abs(dz))
            if min(abs(dx), abs(dz)) * r > 1.21:
                b = 1.21 * (abs(dx) + abs(dz))
                r = b + math.sqrt(max(0, b*b - 2*1.21**2 + .79**2))
            r = 1.39 + (r - 1.39) * v
            return x + dx * r, y, 59 + dz * r
        sheet("flange", at, 160, 2, "casing", thick=.082)
        lathe("rolled_edge", c, [(1.4, y - .18), (1.365, y - .11), (1.39, y + .006),
                                  (1.43, y + .012)], "crown", 96)

    lathe("chamber", c, [(0, 0), (1.12, 0), (1.32, .23), (1.41, .83), (1.41, 5.91)], "vessel", 112)
    lathe("liner", c, [(1.37, 5.93), (1.37, .68), (0, .68)], "throat", 112)
    lathe("heel", c, [(0, -.01), (1.21, 0), (1.38, .32), (1.424, .76), (1.412, 1.04)], "inset", 96)
    if a.sprite == 181:  # Let daylight reach the moving pad under the upper flange.
        return
    bead((x, 13.185, 59), 1.406, "opal", .62)
    for u in (-1.38, 1.38):
        for v in (-1.38, 1.38):
            p = x + u, 59 + v
            lathe("socket", p, [(.326, 13.23), (.307, 13.36), (.22, 13.39)], "sill", 32)
            lathe("cone", p, [(.297, 13.31), (.296, 13.48), (.034, 15.55), (0, 15.63)], "tangerine", 40)


def tower(x, top):
    # 97, 98, 101. Crossing barrel vaults and warning beacon.
    plate("tower", x, 6, 19, x + 2, top, 21, "casing", .026)
    for turn in (0, 1):
        barrel_cap(x, top, 19, 2, turn, False)
    c = x + 1, 20
    lathe("seat", c, [(.52, top + 1.61), (.5, top + 1.92), (.43, top + 2.02)], "sill")
    bead((x + 1, top + 1.98, 20), .49, "tangerine")
    lathe("tip", c, [(.42, top + 2.62), (.428, top + 2.71), (0, top + 3.5)], "crown")


def vault(start, length, side, glass=False):
    # 26, 27, 94. Half-round tiled inserts between cast ribs.
    y = 19 if side == 34 else 16

    def point(t, d, r=1):
        u, h = side + r * math.cos(t), y + 2 * r * math.sin(t)
        return (d, h, u) if side == 20 else (u, h, d)
    if not glass:
        arc = [point(pi * k / 48, start, .984) for k in range(49)]
        far = [point(pi * k / 48, start + length, .984) for k in range(49)]
        solid("vault", arc, far, "inset", bevel=0)
    for j in range(2 * length):
        d = start + j / 2
        if glass:
            sheet("awning", lambda u, v: point(pi * u, d + v / 2), 36, 1, "smoked", 3, .5, 0)
            hose([point(pi * k / 32, d) for k in range(33)], .021, "rail")
        else:
            for k in range(6):
                sheet("ceramic", lambda u, v: point(pi * (k + .023 + .954 * u) / 6,
                                                   d + .01 + .48 * v, 1.004 + .009 * math.sin(pi*u)),
                      6, 1, "tile", thick=0)


def tiles(side, start, length, low, high):
    with frame(34, 0, start, 1, length) if side else frame(start, 0, 20):
        plate("bed", 0, low, 0, length, high, .944, "inset")
        for i in range(length * 2):
            for h in range(low, high):
                plate("tile", i / 2 + .008, h + .015, .937, i / 2 + .492, h + .985, 1, "tile", .009)


def indicator(x, y, width):
    plate("lintel", x, y, 20, x + width, y + 1, 21, "casing", .017)
    plate("channel", x + .13, y + .24, 21, x + width - .13, y + .75, 21.035, "sill")
    plate("stripe", x + .22, y + .35, 21.033, x + width - .22, y + .64, 21.06, "strip", .019)


def shell():
    tower(33, 21.5)
    tower(50, 18.5)
    # 6, 57, 58, 76, 87, 247, 248. The left wall is three layers taller.
    plate("plinth", 34, 8, 21, 35, 11, 33, "casing")
    plate("back", 34, 11, 22, 35, 16, 25, "casing")
    button(35, 12.1, 24.5, 1)
    for z in (21, 25, 29, 33):
        plate("pier", 33 if z == 33 else 34, 8 if z == 33 else 11, z, 35, 19, z + 1, "casing", .021)
        barrel_cap(33, 19, z)
        bead((35, 18.06, z + .5), .117, "crown")
        if z < 33:
            vault(z + 1, 3, 34)
            tiles(True, z + 1, 3, 16 if z == 21 else 11, 18)
            plate("beam", 34, 18, z + 1, 35, 19, z + 4, "casing")
    dish(33.55, 17.73, 34)
    wall_bay(35, 20, bottom=8, top=16, width=5)
    for x in (35, 40, 44, 49):
        barrel_cap(x, 16, 19, turn=1)
    for x, length in ((36, 4), (41, 3), (45, 4)):
        vault(x, length, 20)
    # 64, 67, 93, 153. Twin runners and a circular inspection port.
    for x in (40, 44):
        for z in (20, 20.555):
            plate("cheek", x, 8, z, x+1, 16, z+.445, "casing", .018)
        plate("runner", x+.08, 8, 20.44, x+.92, 16, 20.56, "sill")
        bead((x+.5, 15.07, 21), .114, "crown")
    indicator(41, 15, 3)
    wall_bay(49, 20, bottom=8, top=16, width=1)
    bead((49.5, 15.07, 21), .115, "crown")
    for h in (8, 15):
        indicator(45, h, 4)
    tiles(False, 45, 4, 9, 15)
    plate("port", 46, 10, 20.99, 48, 14, 21.04, "crown")
    rod("recess", (47, 12, 21.04), (47, 12, 21.08), .85, "tyre")
    hose([(47 + .85 * math.cos(t), 12 + 1.7 * math.sin(t), 21.09)
          for t in (math.tau * k / 72 for k in range(73))], .062, "tangerine")
    for h in (10.26, 13.74):
        rod("clamp", (46.85, h, 21.135), (47.15, h, 21.135), .055, "petrol")
    for x in (50.07, 50.72, 51.37):
        for i in range(7):
            h = 9.5 + .31 * i
            plate("vent", x, h, 21, x + .55, h + .136, 21.025, "black", .004)
    # 28, 94. Only the last pier is opaque.
    plate("end", 50, 8, 33, 52, 16, 34, "casing", .022)
    barrel_cap(50, 16, 33)
    bead((52, 15.1, 33.5), .112, "crown")
    for z in (21, 25, 29):
        sheet("arch", lambda u, v: (51 + math.cos(pi*u), 16 + 2*math.sin(pi*u), z + v),
              36, 1, "pane", 3, 1, 0)
        sheet("pier", lambda u, v: (52, 8 + 8*v, z + u), 1, 1, "pane", 1, 4, 0)
        for h in (8.55, 15.14):
            bead((52, h, z + .5), .09, "alloy")
        vault(z + 1, 3, 51, True)
        sheet("screen", lambda u, v: (52, 8 + 8*v, z + 1 + 3*u), 6, 8, "smoked", 3, 4, 0)
        for d in range(z + 1, z + 4):
            rod("mullion", (52, 8, d), (52, 16, d), .016, "rail")


def schedule():
    # 155. Suspended from two bent brackets on the high wall.
    for z in (28, 31):
        rod("boss", (35, 18.48, z), (35.09, 18.48, z), .133, "rail")
        hose([(x, h, z) for x, h in smooth_profile([(35.06, 18.48), (35.59, 18.48),
                                                    (35.72, 18.27), (35.72, 17.6)], 5)], .058, "blue_steel")
    plate("board", 35.5, 12.17, 27.05, 35.96, 17.72, 31.95, "tangerine", .136)
    plate("recess", 35.95, 12.39, 27.26, 35.99, 17.35, 31.74, "sill", .01)
    sheet("schedule", lambda u, v: (36, 12.48 + 4.78*v, 31.68 - 4.36*u), 1, 1, "schedule", thick=0)
    for h in (13.67, 14.87, 16.07):
        plate("divider", 36, h, 27.32, 36.008, h + .034, 31.68, "worktop", .002)
    for z in (27.8, 28.5, 31.12):
        plate("divider", 36, 12.48, z, 36.008, 17.26, z + .018, "worktop", .002)


def lettering(turn):
    # 105, 106. Deep petrol castings with polished faces.
    paths = [
        [(0, 0), (.47, 0), (.04, 1), (.48, 1)],
        [(.51, .12), (.28, .12), (.19, .29), (.19, .76), (.28, .94), (.51, .94)],
        [(.19, .5), (.55, .5)],
        [(.04, 0), (.28, .16), (.47, .5), (.28, .84), (.04, 1)],
        [(.02, .5), (.61, .5)],
        [(.26 + .24*math.cos(t), .5 + .48*math.sin(t)) for t in (math.tau*i/28 for i in range(29))],
        [(.48, 0), (.04, .23), (.04, .77), (.48, 1)],
        [(.04, .5), (.46, .5)]]
    with frame(39, 15, 21, 1, 4) if turn else frame(35, 15, 25):
        for path, dx in zip(paths, (0, .62, .62, 1.53, 1.53, 2.34, 3.14, 3.14)):
            for d, r, mat in ((.42, .166, "inset"), (.56, .088, "crown")):
                hose([(.12 + dx + u, .25 + 2.1*v, d)
                      for u, v in path], r, mat)


def booth():
    # 73, 74, 107. Continuous counter around the operator's seat.
    for x, z, w, d in ((35, 25, 5, 1), (39, 21, 1, 4)):
        plate("counter", x, 8, z, x+w, 10.96, z+d, "casing", .026)
        plate("band", x-.01, 9.91, z-.01, x+w+.01, 10.04, z+d+.01, "alloy", .014)
        plate("top", x, 10.87, z, x+w, 11, z+d, "worktop", .023)
    lathe("foot", (39.5, 25.5), [(.32, 11), (.29, 11.14), (.12, 11.28), (.075, 11.46)], "crown")
    rod("mast", (39.5, 11.32, 25.5), (39.5, 16.53, 25.5), .068, "inset")
    bead((39.5, 16.48, 25.5), .228, "crown")
    # 62. Pale roof with a curved glazing bar spanning the exposed tips.
    plate("skylight", 35, 15.94, 21, 39, 16.04, 25, "opal", .02)
    for p, q in (((35, 21), (39.5, 25.5)), ((35, 25), (39.5, 25)), ((39, 21), (39, 25.5))):
        rod("roof_bar", (p[0], 16.1, p[1]), (q[0], 16.1, q[1]), .066, "alloy")
    hose([(39 - 4*math.cos(t), 16.11, 25 - 4*math.sin(t))
          for t in (pi*k/80 for k in range(41))], .051, "crown")
    lettering(False)
    lettering(True)
    # 149. Tulip chair.
    lathe("stool", (37.5, 24.5), [(.38, 8), (.36, 8.18), (.13, 8.32), (.13, 9.6), (.37, 9.81)], "inset")
    bead((37.5, 9.97, 24.5), .46, "tangerine", .41)
    rod("stay", (37.5, 9.7, 24.11), (37.5, 10.89, 24.07), .07, "alloy")
    for d, mat in ((24.04, "petrol"), (24.13, "tangerine")):
        o = bead((37.5, 10.86, d), .42, mat, 1.1)
        for v in o.data.vertices:
            v.co.y = -d + (v.co.y + d)*.3
    # 171, 172. Loose forms and gooseneck microphone.
    for k in (0, 1):
        sheet("forms", lambda u, v: (36.03 + .71*u + .19*k, 11.012 + .02*k + .03*u**8,
                                    25.04 + .71*v + .14*k + (.09 - .17*k)*u), 8, 2, "paper", thick=.006)
    lathe("microphone", (37.5, 25.5), [(.39, 11), (.4, 11.15), (.34, 11.27), (0, 11.32)], "blue_steel")
    bead((37.5, 11.32, 25.5), .21, "inset", .33)
    hose([(x, h, 25.5 - .31*max(0, (h-12)/.35)**2)
          for x, h in smooth_profile([(37.49, 11.36), (37.38, 11.85), (37.46, 12.2), (37.53, 12.35)], 6)],
         .032, "alloy")
    rod("pickup", (37.53, 12.35, 25.25), (37.53, 12.42, 25.04), .092, "inset")
    # 156. Two sloping pockets of folded timetables.
    for x in (39.075, 39.925):
        side = [(11, 21.04), (11, 21.96), (13.56, 21.12), (13.56, 21.04)]
        solid("rack", [(x-.034, y, z) for y, z in side], [(x+.034, y, z) for y, z in side],
              "inset", bevel=.012, carve=False)
        rod("rim", (x, 11.05, 21.96), (x, 13.56, 21.12), .044, "black")
    for k in range(2):
        y, z = 11.08 + 1.22*k, 21.93 - .407*k
        sheet("pocket", lambda u, v: (39.08 + .84*u, y + 1.22*v, z - .407*v), 1, 1, "rail", thick=.041)
        for x in (39.113, 39.511):
            sheet("guide", lambda u, v: (x + .376*u, y + 1.04*v, z + .054 - .341*v + .013*math.sin(pi*u)),
                  6, 2, "guide", thick=.022)
        rod("retainer", (39.06, y+.17, z+.051), (39.94, y+.17, z+.051), .05, "black")


def bench(x, z, reverse):
    # 133, 134. Rolled lips, sagging sling, transverse rails.
    curve = smooth_profile([(.31, 2.78), (.39, 2.46), (.54, 1.67), (.74, 1.17),
                            (1.03, 1.01), (1.38, 1.04), (1.59, 1.18), (1.7, 1.24)], 6)
    with frame(x, 8, z, 2 if reverse else 0, 2, 3):
        def skin(u, v):
            s, h = curve[round(u * (len(curve)-1))]
            return s, h - .035*math.sin(pi*v), 3*v
        sheet("sling", skin, len(curve)-1, 24, "tangerine", thick=.071)
        for s, h in (curve[0], curve[-1]):
            rod("roll", (s, h, 0), (s, h, 3), .139, "tangerine")
            for d in (0, 3):
                bead((s, h, d), .093, "petrol")
                bead((s, h, d + (.036 if d else -.036)), .077, "turquoise")
        for d in (.19, 2.81):
            for s, sign in ((.38, 1), (1.62, -1)):
                rod("leg", (s, .04, d), (s + .14*sign, 1.14, d), .096, "lid")
                bead((s, .075, d), .11, "tyre", .35)
            rod("brace", (.47, .87, d), (1.58, .87, d), .067, "alloy")


def waste_bin(x, y, z, turn):
    # 146, 147. Pedal base with a pivoting flap under the hood.
    with frame(x, y, z, turn, 0, 0):
        lathe("pedal", (0, 0), [(0, 0), (.39, .02), (.4, .11), (.32, .22),
                                (.116, .33), (.09, .85)], "inset")
        lathe("bin", (0, 0), smooth_profile([(0, .8), (.36, .81), (.393, .93), (.39, 2.2),
                                              (.337, 2.56), (.2, 2.84), (0, 2.96)], 5), "tangerine")
        bead((0, 2.96, 0), .085, "inset", .6)
        for start, end, r, mat in ((.285, .396, .29, "sill"), (.394, .407, .238, "black"),
                                   (.406, .418, .198, "arrow")):
            rod("flap", (start, 2.09, 0), (end, 2.09, 0), r, mat)
        rod("hinge", (.42, 2.43, -.163), (.42, 2.43, .163), .028, "black")


def gate_strip(x, on):
    # 130 and sprite 334 share the same socket, including the dark gasket.
    plate("gasket", x, 6.12, 42.07, x+.11, 13.95, 42.93, "black", .023)
    for z in (42.18, 42.8):
        rod("moulding", (x+.11, 6.33, z), (x+.11, 13.76, z), .079, "alloy")
    plate("signal", x+.1, 6.32, 42.25, x+.17, 13.77, 42.74, "lit" if on else "unlit", .02)


def gates():
    # 57, 99, 130, 132. Only the first two have a recessed strip.
    for x in (38, 42, 46):
        plate("gate", x, 6, 42, x+1, 14, 43, "casing", .026)
        if x != 46:
            gate_strip(x+1, False)
        def square(s, y):
            return [(x+.5+i*s, y, 42.5+j*s) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
        solid("hood", square(.5, 14), square(.18, 14.54), "crown", bevel=.012, carve=False)
        c = x+.5, 42.5
        lathe("collar", c, [(.35, 14.46), (.32, 14.61), (.29, 14.64)], "sill", 36)
        lathe("cone", c, [(.315, 14.57), (.314, 14.73), (.048, 16.83)], "tangerine", 48)
        bead((x+.5, 17.03, 42.5), .19, "turquoise")


def planter(x):
    # 135. Tapered tub on orange ball feet, with wire stems and folded metallic leaves.
    def corners(s, y):
        return [(x+i*s, y, 36+j*s) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
    solid("tub", corners(.82, 6.07), corners(.61, 7.54), "tile", bevel=.028, carve=False)
    for p in corners(.81, 6.3):
        bead(p, .18, "arrow")
    for s, h, mat in ((.63, 7.48, "tangerine"), (.64, 7.57, "rail"), (.52, 7.65, "inset")):
        plate("lip", x-s, h, 36-s, x+s, h+.1, 36+s, mat, .016)
    for k, (dx, dz, h, length) in enumerate(((.48,-.18,17.1,2.4), (-.94,.57,13.85,1.76),
                                             (-.77,-.08,14.18,1.48), (.93,.26,13.23,2.04),
                                             (.48,-.84,12.25,1.27), (-.32,.68,11.31,1.7),
                                             (.17,.41,12.03,1.28))):
        t = 2.4*k
        u, v = .34*math.cos(t), .34*math.sin(t)
        path = smooth_profile([(u, 7.64), (u*.91, 9.5), (-.22*u, h-2.1),
                               (.46*dx, h + (.7 if k else -1.3)), (.79*dx, h)], 7)
        hose([(x+s, y, 36 + v + (dz*.79-v)*(j/(len(path)-1))**2)
              for j, (s, y) in enumerate(path)], .05, "stem")

        def leaf(s, q):
            r = (.2 if k else .27) * math.sin(pi*q)**.62
            angle = math.tau*s + .6*q
            f = .79 + .38*q if k else .79 - .82*q
            return (x + dx*f + r*math.cos(angle), h - length*q,
                    36 + dz*f + .62*r*math.sin(angle) + .09*math.sin(pi*q))
        sheet("leaf", leaf, 18, 20, "pod" if k % 2 else "husk", thick=0)


def drums():
    # 165. Two triangular stacks, with rolled steel hoops and off-centre plugs.
    for z in (38, 40):
        for d, y in ((z+.5, 7), (z+1.5, 7), (z+1, 8.73)):
            for start, end, r, mat in ((34.13, 36.87, .497, "blue_steel"), (34.13, 34.2, .52, "rail"),
                                       (34.96, 35.05, .521, "alloy"), (35.89, 35.98, .521, "alloy"),
                                       (36.8, 36.9, .522, "inset"), (36.9, 36.93, .437, "lid")):
                rod("drum", (start, y, d), (end, y, d), r, mat)
            bead((36.95, y + (.46 if y == 7 else -.42), d-.08), .107, "tile")


def truck():
    # 167, 168. Forks, load rollers, hydraulic yoke and paired steering wheels.
    for z in (31.22, 32.78):
        plate("fork", 35.04, 8.32, z-.2, 39.02, 8.72, z+.2, "tangerine", .047)
        rod("roller", (35.68, 8.29, z-.16), (35.68, 8.29, z+.16), .151, "tyre")
        plate("wear", 35.48, 8.71, z-.13, 35.86, 8.75, z+.13, "alloy", .006)
        rod("strut", (38.66, 8.62, z), (39.14, 11.1, 32), .136, "tangerine")
    plate("yoke", 38.84, 8.54, 31.38, 39.38, 9.31, 32.62, "black", .07)
    for z in (31.76, 32.24):
        rod("wheel", (39.51, 8.85, z-.13), (39.51, 8.85, z+.13), .422, "crown")
        rod("hub", (39.51, 8.85, z-.15), (39.51, 8.85, z+.15), .329, "lid")
        rod("axle", (39.51, 8.85, z-.17), (39.51, 8.85, z+.17), .092, "black")
    rod("pump", (39.39, 8.92, 32), (39.42, 10.77, 32), .13, "black")
    rod("tiller", (39.42, 10.61, 32), (39.65, 11.44, 32), .066, "alloy")
    hose([(39.65, h, z) for z, h in smooth_profile([(32, 11.23), (31.68, 11.85), (31.73, 12),
                                                    (32.27, 12), (32.32, 11.85), (32, 11.23)], 5)], .058, "black")
    # 141. Duffel, two nested cases, latches, folding handles and a label.
    rod("duffel", (36.36, 9.46, 31.12), (36.36, 9.46, 32.86), .371, "bag")
    for z in (31.4, 32.54):
        rod("strap", (36.36, 9.46, z), (36.36, 9.46, z+.084), .38, "black")
    for x, y, w, d, h, mat in ((36.73, 8.72, 1.94, .94, 1.49, "case"), (37.13, 10.21, 1.05, .74, .83, "worktop")):
        plate("case", x, y, 32-d, x+w, y+h, 32+d, mat, .042)
        plate("seam", x-.01, y+h*.64, 31.99-d, x+w+.01, y+h*.64+.055, 32.01+d, "sill", .009)
        for s in (-1, 1):
            z = 32 + s*d*.72
            plate("latch", x+w, y+.35*h, z-.072, x+w+.05, y+.77*h, z+.072, "lid")
        hose([(x+w+s, y+.51*h, 32+v) for s, v in ((0,-.24), (.14,-.2), (.14,.2), (0,.24))], .037, "black")
    plate("tag", 37.52, 11.04, 31.56, 37.88, 11.06, 31.94, "blue_steel", .004)


def pad():
    c = 39.97, 58.91
    lathe("rim", c, [(0, 5.59), (.88, 5.59), (.985, 5.69), (.993, 6.05), (.943, 6.17),
                     (.78, 6.17), (.706, 6.06), (.707, 5.91)], "crown", 96)
    lathe("seal", c, [(.74, 5.88), (.738, 6.01), (.67, 6.01), (0, 5.99)], "inset")
    bead((c[0], 5.98, c[1]), .69, "opal", .124)
    return (20464, 1512, 30160), (-492, 1074, -416, 1122)


def signal():
    gate_strip(43, True)
    return (22016, 1552, 21984), (-2, 806, 30, 945)


def door_leaf():
    with frame(41.03, 8, 20.48):
        for x in (.035, 1.475):
            plate("stile", x-.092, 0, -.107, x+.092, 6.92, .107, "petrol", .024)
            plate("edge", x-.064, .02, .087, x+.064, 6.88, .128, "turquoise", .016)
        plate("header", .06, 6.79, -.09, 1.45, 6.92, .09, "petrol")
        plate("glass", .108, 1.72, -.058, 1.404, 6.81, .058, "pane", .008)
        plate("kick", .11, .01, -.073, 1.4, 1.86, .073, "crown", .016)
        for x in (.28, .755, 1.23):
            bead((x, 1.56, .08), .072, "crown")
    return (21391, 2048, 10496), (486, 510, 537, 643)


platform()
railings()
for centre in (40, 45):
    dock(centre)
shell()
schedule()
booth()
for row in (21, 25, 29):
    if row < 29:
        bench(44, row, False)
    bench(49, row, True)
waste_bin(35.5, 8, 26.5, 0)
waste_bin(40.5, 8, 21.5, 3)
for x in (38.5, 46.5):
    waste_bin(x, 6, 41.5, 3)
gates()
for x in (36, 49):
    planter(x)
drums()
truck()
bpy.context.view_layer.update()
key = light("SUN", "key", (47, 30, 47), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (42, 9, 34))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFDDB0", 95 * k, shadow_soft_size=size)
fill("A6B0B8", .65)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {181: pad, 334: signal, 187: door_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        # The runner and the unlit socket would shade the edges of their inserts.
        if o.type != "LIGHT" and a.sprite in (187, 334):
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, no hardware.
# estacion4_schedule.png 1.82:1 (155) - almost black departure board, four equal rows
# of tiny warm-grey alien lettering. Column boundaries at 13%, 73%, 89%. Short flight
# numbers, broad destinations, times and small gate symbols. Dividers are geometry.
# estacion4_guide.png 3:5 (156) - folded grey timetable with a pale masthead, dark
# petrol shuttle photograph, thin cream route map and several columns of fine print.
