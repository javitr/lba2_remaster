"""Spaceport guard room (83). Bake the empty room or one of its three sprite actors.

blender -b --factory-startup -P estacion.py -- --out DIR [--sprite 184|185|217]
"""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, frame, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from station_parts import barrel_cap, button, console, dish, floor_plates, jamb, lintel, post, screen, wall_bay

WINDOW = (-296, -216, 304, 288)
a = options()
M["leaf"] = paint("leaf", "D55933", .42, .16, coat=.22)
M["forms"] = paint("forms", "DFD6BD", .8)
M["guide"] = (picture_material("guide", "estacion_guide.png", .66)
              if (TEX / "estacion_guide.png").is_file() else paint("guide", "948E80", .68))


def corner():
    # 58, 76, 101. The two barrel roofs cross on the diagonals.
    plate("tower", 0, 1, 0, 2, 11.6, 2, "casing", .026)
    for turn in (0, 1):
        barrel_cap(0, 11.6, 0, 2, turn, False)
    lathe("seat", (1, 1), [(.52, 13.21), (.5, 13.52), (.43, 13.62)], "sill")
    bead((1, 13.58, 1), .49, "tangerine")
    lathe("tip", (1, 1), [(.42, 14.22), (.428, 14.31), (.038, 15.07), (0, 15.1)], "crown")
    button(1.5, 4.02, 2)
    button(2, 4.02, 1.5, 1)
    dish(1.58, 10.85, 2)


def shell():
    # 7, 32, 119. Openings have the same perforated threshold as the deck.
    floor_plates(1, 1, 10, 10)
    floor_plates(3, 0, 2, 1)
    floor_plates(0, 3, 1, 2)
    for x, z, w, d in ((0, 11, 12, 1), (11, 0, 1, 11)):
        plate("sole", x, .87, z, x + w, 1, z + d, "sill", .009)
        plate("lip", x, .825, z, x + w, .89, z + d, "alloy", .006)
    corner()
    # 28, 30, 57, 64-67, 97, 98, 247, 248.
    for i in range(2, 12, 2):
        barrel_cap(i, 9, 0)
        barrel_cap(0, 9, i, turn=1)
        if i >= 6:
            wall_bay(i, 0)
            wall_bay(0, i, 1)
    for i in (2, 5):
        jamb(i, 0)
        jamb(0, i, 1)
    lintel(3, 0)
    lintel(0, 3, 1)
    for p in ((12, 8.08, .5), (.5, 8.08, 12)):
        bead(p, .112, "crown")

    # 90, 91, 94, 136. Only the ten bays at x=11 belong to this room.
    screen(1, 11, 6)
    screen(11, 1, 10, 1, striped=True)
    post(7, 11, switches=True)
    post(11, 11)
    # 186. Flat on top, a shallow arch cut from below.
    outline = [(8, 9), (11, 9)] + [(9.5 + 1.5 * math.cos(t), 8 + .73 * math.sin(t))
                                    for t in (math.pi * k / 32 for k in range(33))]
    solid("arch", [(x, y, 11) for x, y in outline], [(x, y, 12) for x, y in outline],
          "casing", bevel=.016, carve=False)
    plate("bridge", 8, 8.91, 11, 11, 9, 12, "worktop")


def bench():
    # 133. One continuous moulding, with rolled edges over the transverse rails.
    curve = smooth_profile([(1.31, 3.78), (1.39, 3.46), (1.54, 2.67), (1.74, 2.17),
                            (2.03, 2.01), (2.38, 2.04), (2.59, 2.18), (2.7, 2.24)], 6)
    def skin(u, v):
        x, y = curve[round(u * (len(curve) - 1))]
        return x, y - .035 * math.sin(math.pi * v), 7 + 3 * v

    sheet("sling", skin, len(curve) - 1, 24, "tangerine", thick=.071)
    for x, y in (curve[0], curve[-1]):
        rod("roll", (x, y, 7), (x, y, 10), .139, "tangerine")
        for z in (7, 10):
            bead((x, y, z), .093, "petrol")
            bead((x, y, z + (.036 if z == 10 else -.036)), .077, "turquoise")
    for z in (7.19, 9.81):
        for x, s in ((1.38, 1), (2.62, -1)):
            rod("leg", (x, 1.04, z), (x + .14 * s, 2.14, z), .096, "lid")
            bead((x, 1.075, z), .11, "tyre", .35)
        rod("brace", (1.47, 1.87, z), (2.58, 1.87, z), .067, "alloy")


def bin(x, z):
    # 146. A pivoting flap under the rolled hood.
    lathe("pedal", (x, z), [(0, 1), (.39, 1.02), (.4, 1.11), (.32, 1.22),
                             (.116, 1.33), (.09, 1.85)], "inset")
    lathe("bin", (x, z), smooth_profile([(0, 1.8), (.36, 1.81), (.393, 1.93),
                                         (.39, 3.2), (.337, 3.56), (.2, 3.84), (0, 3.96)], 5), "tangerine")
    bead((x, 3.96, z), .085, "inset", .6)
    for start, end, r, mat in ((.285, .396, .29, "sill"), (.394, .407, .238, "black"),
                               (.406, .418, .198, "leaf")):
        rod("flap", (x + start, 3.09, z), (x + end, 3.09, z), r, mat)
    rod("hinge", (x + .42, 3.43, z - .163), (x + .42, 3.43, z + .163), .028, "black")


def stool(x, z):
    # 149. Tulip base, round cushion and oval back towards -z.
    lathe("column", (x, z), [(0, 1), (.38, 1.02), (.39, 1.12), (.18, 1.28),
                              (.132, 1.37), (.132, 2.61), (.34, 2.78)], "inset")
    bead((x, 2.96, z), .467, "petrol", .32)
    bead((x, 3.19, z), .464, "tangerine", .4)
    rod("stay", (x, 2.67, z - .38), (x, 3.92, z - .4), .079, "alloy")
    for d, r, mat in ((-.44, .433, "petrol"), (-.39, .404, "tangerine")):
        o = bead((x, 3.9, z + d), r, mat, 1.16)
        for v in o.data.vertices:
            v.co.y = -(z + d) + (v.co.y + z + d) * .32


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


def counter():
    # 33, 36, 73, 74. The front run covers both corner feet.
    console(5, 3, 6, 1, feet=((.5, .5), (5.5, .5)))
    for x in (5, 10):
        console(x, 1, 1, 2, feet=((.5, .5),))
    stool(7.5, 2.5)
    rack(10, 1)
    for x in (6, 9):  # 171
        for k in range(2):
            sheet("form", lambda u, v: (x + .04 + .76 * u + .13 * k, 4.013 + .019 * k + .03 * u**8,
                                        3.02 + .72 * v + .19 * k + (.1 - .18 * k) * u),
                  8, 2, "forms", thick=.006)
    # 172. Desk microphone with a bent gooseneck and a perforated grille.
    lathe("microphone", (7.5, 3.5), [(0, 4), (.387, 4), (.4, 4.15), (.34, 4.27),
                                     (.25, 4.31), (0, 4.32)], "blue_steel")
    bead((7.5, 4.32, 3.5), .211, "inset", .33)
    neck = smooth_profile([(7.49, 4.36), (7.38, 4.85), (7.46, 5.2), (7.53, 5.35)], 6)
    hose([(x, h, 3.5 - .31 * max(0, (h - 5) / .35) ** 2) for x, h in neck], .032, "alloy")
    rod("pickup", (7.53, 5.35, 3.25), (7.53, 5.42, 3.04), .092, "inset")
    for k in range(3):
        rod("grille", (7.48 + k * .05, 5.5, 3.21), (7.48 + k * .05, 5.56, 3.065), .009, "alloy")


def door_leaf(number):
    # The two leaves have slightly different registration in their source rectangles.
    left = number == 185
    with frame(.58, 1, 3, 1, 2) if left else frame(3, 1, .455, 0, 2):
        high = 6.87 if left else 6.96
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
    if left:
        return (256, 256, 1536), (-113, -80, -51, 57)
    return (1536, 256, 256), (54, -82, 116, 55)


def plunger():
    for start, end, r, mat in ((.964, 1.044, .318, "blue_steel"), (1.04, 1.13, .264, "black"),
                               (1.12, 1.51, .08, "tangerine"), (1.5, 1.6, .23, "tangerine"),
                               (1.6, 1.64, .102, "turquoise")):
        rod("plunger", (8.64, 6.14, start), (8.64, 6.14, end), r, mat)
    return (4160, 1280, 512), (158, 7, 194, 42)


shell()
bench()
bin(1.5, 5.5)
counter()
bpy.context.view_layer.update()
key = light("SUN", "key", (10, 30, 16), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (5, 9, 3))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFDDB0", 95 * k, shadow_soft_size=size)
fill("A6B0B8", .65)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {184: lambda: door_leaf(184), 185: lambda: door_leaf(185), 217: plunger}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o.type != "LIGHT" and (a.sprite != 217 or o.name.startswith("wall")):
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, without the rack or its retaining bars.
# estacion_guide.png 3:5 (156) - folded spaceport timetable, warm grey stock, pale
# masthead, charcoal columns, a faded petrol-blue photo of a shuttle and a cream
# route diagram. Keep the low contrast and broad light border of the little leaflets.
