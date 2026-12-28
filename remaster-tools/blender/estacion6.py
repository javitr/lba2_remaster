"""Spaceport departure hall (86), library 7.

blender -b --factory-startup -P estacion6.py -- --out DIR [--sprite 181]
"""
import math
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, frame, glow, lathe, paint, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate, prism
from station_parts import barrel_cap, floor_plates, jamb, wall_bay, wired_glass

WINDOW = (-608, -280, 232, 456)
a = options()
BAYS = range(6, 24, 3)


# The other station scripts bake on import. Keep their vessel and pad finishes here.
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


def grating():
    # The staggered cups of estacion5, under the orange markings.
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


M.update(vessel=vessel("vessel", "5C95A0", "8CC3CD", "F4FBFF", "A5CCDC", "86BEC8", "588C97"),
         opal=opal(), grating=grating(), arrow=paint("arrow", "C75437", .57, dirt=.41),
         tile=paint("tile", "72A3AA", .32, .25, coat=.42), abyss=glow("abyss", "160F15", .42),
         smoked=wired_glass("smoked", "568C96", .3, 2), night=wired_glass("night", "180F16", .42),
         rib=wired_glass("rib", "B7AAA0", .33), tint=wired_glass("tint", "FB6132", .52, 2))


def deck():
    # 60, 61, 74, 119. A thin bright return under the two exposed edges.
    plate("return", 0, .79, 4, 13, .92, 25, "crown", .009)
    plate("threshold", .008, .91, 24, 12.992, 1, 24.992, "sill", .008)
    for x in (0, 11):
        plate("skirt", x + .008, .91, 4.01, x + 1.992, 1, 24, "sill", .008)
    # 7, 9, 10, 15, 32, 88, 89. Inset the substrate below the walking surface.
    for x in (2, 7):
        floor_plates(x, 4, 4, 2)
        for z in BAYS:
            plate("crossing", x, .91, z, x + 4, 1, z + 1, "worktop")
            if z == 6:
                plate("grate", x, .93, 7, x + 4, 1, 9, "grating", .006)
                for u in (x + 1, x + 3):
                    base, tip = (7.23, 8.04) if x == 2 else (8.77, 7.96)
                    prism("mark", [(u - .75, base), (u + .75, base), (u, tip)], 1, 1.009, "arrow")
            else:
                floor_plates(x, z + 1, 4, 2)
            for d in (z, z + 1):
                plate("trim", x, .96, d - .019, x + 4, 1.004, d + .019, "crown", .004)
    plate("spine", 6, .93, 4, 7, 1, 24, "worktop")
    for x in (6, 7):
        plate("trim", x - .02, .94, 4, x + .02, 1.005, 24, "crown", .004)


def railing():
    # 37, 39, 44. One continuous rail between the wall socket and the gate.
    rod("rail", (6.5, 3.56, 6), (6.5, 3.56, 24.05), .124, "inset")
    rod("ferrule", (6.5, 3.56, 5.99), (6.5, 3.56, 6.12), .218, "crown")
    for z in BAYS:
        c = 6.5, z + .5
        lathe("foot", c, [(.328, 1), (.32, 1.13), (.26, 1.18), (.21, 1.19)], "crown", 36)
        lathe("spindle", c, [(.257, 1.15), (.225, 1.25), (.11, 1.39),
                             (.083, 1.48), (.083, 3.53)], "inset", 32)
        bead((6.5, 3.56, z + .5), .18, "inset")


def port(x, z, near):
    # 92, 94. Map a square flange into the circular seal, leaving a single optical face.
    def face(u, v):
        t = -tau * u
        r = .87 + v * (1 / max(abs(cos(t)), abs(sin(t))) - .87)
        return x, 5 + 2*r*sin(t), z - r*cos(t)

    sheet("flange", face, 96, 2, "rib" if near else "crown", 6, .4, 0)
    sheet("glass", lambda u, v: (x - .018, 5 + 1.76*v*sin(tau*u), z + .88*v*cos(tau*u)),
          96, 1, "night" if near else "abyss", 5, 1, 0)
    for radius, tube, mat in ((.9, .046, "sill"), (.849, .061, "tangerine")):
        def rim(u, v):
            t, p = -tau*u, tau*v
            r = radius + tube*cos(p)
            return x + .04 + tube*sin(p), 5 + 2*r*sin(t), z + r*cos(t)
        sheet("lip", rim, 72, 12, "tint" if near else mat, thick=0)
    for y in (3.14, 6.86):
        rod("clamp", (x + .07, y, z - .15), (x + .07, y, z + .15), .057, "petrol")


def vault(x, z, near):
    # 26, 94. The visible arc ends at the camera tangent on the near wall.
    stop = pi/2 + math.atan(.8) if near else pi

    def point(t, d, r=1):
        return x + r*cos(t), 9 + 2*r*sin(t), d

    if near:
        sheet("rib", lambda u, v: point(stop*u, z + v),
              36, 1, "rib", 2.25, 1, 0)
        for t in (.4, 1.63):
            bead(point(t, z + .5), .108, "crown")
    else:
        barrel_cap(0, 9, z)
        arc = [point(pi*k/48, z + 1, .987) for k in range(49)]
        solid("bed", arc, [(u, h, z + 2.996) for u, h, _ in arc], "inset", bevel=0)

    for i in range(4):
        for j in range(6):
            start = pi * (j + .018) / 6
            end = min(stop, pi * (j + .982) / 6)
            if start >= end:
                break

            def tile(u, v):
                t = start + (end - start)*u
                r = 1.002 + .013*sin(pi*u)*sin(pi*v)
                return point(t, z + 1 + (i + .024 + .952*v)/2, r)
            sheet("ceramic", tile, 8, 4, "smoked" if near else "tile", .52, .5, 0 if near else .017)


def hall(near):
    x = 13 if near else 2
    for z in BAYS:
        vault(x - 1, z, near)
        if near:
            sheet("pier", lambda u, v: (x, 1 + 8*v, z + 1 - u), 1, 1, "rib", 1, 4, 0)
            bead((x, 1.84, z + .5), .105, "crown")
        else:
            wall_bay(0, z)
            plate("back", .02, 1, z + 1, 1.91, 9, z + 3, "inset")
        bead((x, 8.08, z + .5), .111, "crown")  # 248
        port(x, z + 2, near)
        for h in (2, 7):  # 6
            for i in range(4):
                d = z + 1 + i/2
                if near:
                    sheet("tile", lambda u, v: (x, h + v, d + .5 - .5*u), 1, 1, "smoked", .5, .5, 0)
                else:
                    plate("tile", 1.9, h + .015, d + .008, 2, h + .985, d + .492, "tile", .012)
        for h in (1, 8):  # 65
            if near:
                sheet("band", lambda u, v: (x, h + v, z + 3 - 2*u), 1, 1, "rib", 2, .5, 0)
                sheet("light", lambda u, v: (x + .015, h + .35 + .29*v, z + 2.8 - 1.6*u),
                      1, 1, "tint", 1.6, .15, 0)
            else:
                with frame(1, h, z + 1, 1, 2):
                    plate("band", 0, 0, .89, 2, 1, 1, "casing")
                    plate("recess", .13, .25, .996, 1.87, .74, 1.016, "sill")
                    plate("strip", .21, .35, 1.01, 1.79, .64, 1.045, "strip", .026)
                LAMPS.append(((2.24, h + .5, z + 2), .045, .44))


def lettering(x):
    # 105. Deep petrol castings with polished faces.
    paths = [
        [(.47, 0), (0, 0), (.48, 1), (.04, 1)],
        [(.51, .12), (.28, .12), (.19, .29), (.19, .76), (.28, .94), (.51, .94)],
        [(.19, .5), (.55, .5)],
        [(.04, 0), (.28, .16), (.47, .5), (.28, .84), (.04, 1)],
        [(.02, .5), (.61, .5)],
        [(.26 + .24*math.cos(t), .5 + .48*math.sin(t)) for t in (math.tau*i/28 for i in range(29))],
        [(.48, 0), (.04, .23), (.04, .77), (.48, 1)],
        [(.04, .5), (.46, .5)]]
    with frame(x, 9, 24.13):
        for path, dx in zip(paths, (0, .62, .62, 1.53, 1.53, 2.34, 3.14, 3.14)):
            for d, r, mat in ((.42, .166, "inset"), (.56, .088, "crown")):
                hose([(.12 + dx + u, .25 + 2.1*v, d)
                      for u, v in path], r, mat)


def gates():
    # 28, 58, 64, 67, 98, 99. Two clear four-brick openings.
    for x in (0, 11):
        wall_bay(x, 24)
        barrel_cap(x, 9, 24)
    jamb(6, 24)
    c = 6.5, 24.5
    prism("plinth", [(6, 24), (7, 24), (7, 25), (6, 25)], 8.98, 9.08, "crown", .01)
    solid("pedestal", [(6, 9.08, 24), (7, 9.08, 24), (7, 9.08, 25), (6, 9.08, 25)],
          [(6.27, 9.5, 24.27), (6.73, 9.5, 24.27), (6.73, 9.5, 24.73), (6.27, 9.5, 24.73)],
          "casing", bevel=.012, carve=False)
    lathe("finial", c, [(.27, 9.45), (.32, 9.54), (.31, 9.7), (.055, 11.73)], "tangerine")
    bead((6.5, 11.94, 24.5), .197, "turquoise")
    for x in (2, 7):
        plate("head", x, 8, 24.012, x + 4, 9, 24.985, "casing", .022)
        plate("recess", x + .12, 8.24, 24.98, x + 3.88, 8.75, 25.007, "sill")
        plate("indicator", x + .23, 8.35, 25, x + 3.77, 8.64, 25.04, "strip", .026)
        LAMPS.append(((x + 2, 8.45, 25.23), .08, .58))
        lettering(x)


def launch_tube(x):
    # 110, 111. The rounded-square socket of estacion4, closed under the cut barrel.
    def flange(u, v):
        dx, dz = cos(tau*u), sin(tau*u)
        r = 2 / max(abs(dx), abs(dz))
        if min(abs(dx), abs(dz)) * r > 1.21:
            b = 1.21 * (abs(dx) + abs(dz))
            r = b + math.sqrt(max(0, b*b - 2*1.21**2 + .79**2))
        return x + dx*r*v, 11.12, 5 + dz*r*v

    sheet("socket", flange, 160, 2, "casing", thick=.082)
    lathe("seal", (x, 5), [(1.394, 11.1), (1.439, 11.15), (1.431, 11.21),
                            (1.402, 11.24)], "sill", 96)

    def cut(u, v):
        # Only the camera-facing semicircle survives the cut. In projection
        # its endpoints are 48 pixels either side of centre, 24 above the lip.
        t = 3*pi/4 - pi*u
        wave = .18*sin(4*pi*u)**2 - .09*sin(pi*u)**16
        return x + 1.412*cos(t), 11.13 + (13.87 + wave)*v, 5 + 1.412*sin(t)

    sheet("launch_tube", cut, 128, 1, "vessel", thick=0)


def terminal():
    # 57, 87, 97, 98, 101. The crossing caps meet just below the beacon.
    plate("bulkhead", 1.98, 1, 3, 11.02, 11, 4, "casing", .024)
    for x in (0, 11):
        plate("tower", x, 1, 4.008, x + 2, 11.6, 5.992, "casing", .026)
        for turn in (0, 1):
            barrel_cap(x, 11.6, 4, 2, turn, False)
        lathe("seat", (x + 1, 5), [(.52, 13.21), (.5, 13.52), (.43, 13.62)], "sill")
        bead((x + 1, 13.58, 5), .49, "tangerine")
        lathe("tip", (x + 1, 5), [(.42, 14.22), (.428, 14.31), (.038, 15.07), (0, 15.1)], "crown")
        LAMPS.append(((x + 1, 14, 5.62), .14, .35))
    plate("divider", 6, 1, 3.98, 7, 11.02, 6, "casing", .022)
    barrel_cap(6, 11.02, 4, turn=1)  # 30
    for x in (2, 7):  # 140. Recessed dark sockets with rolled blue rims.
        for i in range(6):
            y = 2.3 + i*.98
            rod("rung", (x - .018, y, 5.62), (x + .026, y, 5.62), .166, "inset")
            hose([(x + .031, y + .349*sin(tau*k/32), 5.62 + .174*cos(tau*k/32))
                  for k in range(33)], .031, "rail")
        launch_tube(x + 2)


def pad():
    # Both actors use 181. Keep the first actor's fractional grid position.
    at = (1712, 256, 2528)
    c = at[0]/512, at[2]/512
    lathe("rim", c, [(0, .72), (.88, .72), (.985, .82), (.993, 1.14), (.943, 1.25),
                     (.78, 1.25), (.706, 1.14), (.707, .99)], "crown", 96)
    lathe("seal", c, [(.74, .96), (.738, 1.09), (.67, 1.09), (0, 1.07)], "inset")
    bead((c[0], 1.06, c[1]), .69, "opal", .124)
    return at, (-76, 60, 0, 108)


deck()
railing()
hall(False)
hall(True)
gates()
terminal()
bpy.context.view_layer.update()
key = light("SUN", "key", (11, 30, 20), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (6, 9, 7))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFDDB0", 95 * k, shadow_soft_size=size)
fill("A6B0B8", .65)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {181: pad}[a.sprite]()
    for o in room:
        o.visible_camera = False
        # Let the key reach the pad underneath the launch socket.
        if o.name.startswith(("socket", "launch_tube", "seal")):
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. Both gate signs are cast letters and the deck marks are geometry.
