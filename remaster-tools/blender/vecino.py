"""The neighbour's house, room 9. Run in Blender as for den.py."""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, glow, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import (LAMPS, aim, armchair, bake, bands, cabinet, candle, chair, dress,
                         fill, floor_lamp, grid, light, moulding, options, quarter, ring, straight, tiles, wall)

WINDOW = (-392, -184, 352, 368)
a = options()
HIGH, LOW, FLOOR = 11, 6, 3
tau = math.tau

# 1-13, 21-24, 33-46, 60. The two sides of the entrance curl up to the lintel.
down = quarter(1, HIGH, LOW)
up = [(16 - u, y) for u, y in reversed(quarter(8, HIGH, LOW))]
after = quarter(10, HIGH, LOW)
moulding("x", .5, straight(.5, 15.5, HIGH), 1, -1)
moulding("z", .5, straight(.5, 13.5, HIGH), 1, -1)
moulding("z", 15.5, straight(.5, 1, HIGH), -1, "cap")
moulding("z", 15.5, down + [(13.5, LOW)], "cap", 1)
moulding("x", 13.5, straight(.5, 1, HIGH), -1, "cap")
moulding("x", 13.5, down + up[:-4], "cap")
moulding("x", 13.5, straight(8, 10, HIGH), "cap", "cap")
moulding("x", 13.5, after + [(15.5, LOW)], "cap", 1)

opening = (10.84, 6.2, 13.16, 10)
wall("x", 1, 1, 15, bands(FLOOR), holes=[opening])
wall("z", 1, 1, 13, bands(FLOOR))
stone = dress("stone", -1, HIGH + .1)
wall("z", 16, 0, 14, stone, [(0, HIGH), *down, (14, LOW)])
wall("x", 14, 0, 16, stone, [(0, HIGH), *down, *up, *after, (16, LOW)],
     holes=[(8, FLOOR, 10, HIGH + .2)])
for o in scene.objects:
    if o.name.startswith("wall_stone"):
        o["fade"], o["side"] = 0.0, 0.0
for x, z, xx, zz, h in ((.1, .1, .74, 10.83, HIGH), (.1, 13.17, .74, 15.9, HIGH),
                        (.7, .1, 13.9, .8, HIGH), (.72, 15.1, 13.9, 15.9, LOW),
                        (13.1, .8, 13.9, 7.98, LOW), (13.1, 10.02, 13.9, 15.1, LOW)):
    box("core", x, 1, z, xx, h, zz, "grout", 0)
for z in (8, 10):
    box("jamb", 13, FLOOR - .1, z - .05, 14.02, HIGH, z + .05, "door", .014, 2)
    box("casing", 13.97, 2.7, z - .07, 14.07, HIGH, z + .07, "wood", .015, 2)
box("lintel", 13, 10.82, 8, 14, 11.02, 10, "wood")
box("threshold", 13.91, 2.68, 7.94, 14.08, 3.02, 10.06, "wood")

# 31, 81, 82 and 46. The dark tiles are the original's painted shadows.
tiles(grid(1, 1, 13, 15) + [(13, 8), (13, 9)], FLOOR)
box("grout", .95, 2.2, .95, 13.1, 2.93, 15.1, "grout", 0)
box("grout", 13.1, 2.2, 8, 14, 2.93, 10, "grout", 0)

# 88. The pole and pleats follow the projection rays out from the window.
z0, y0, z1, y1 = opening
box("sky", .47, 6, 10.5, .5, 10.2, 13.5, "sky", 0)
box("sill", .6, 6.08, z0 - .14, 1.16, 6.36, z1 + .14, "wood")
for z in (z0 + .08, 12, z1 - .08):
    box("stile", .62, y0, z - .08, 1.04, y1, z + .08, "wood")
for y in (6.5, 8.15, 9.88):
    box("rail", .62, y - .12, z0, 1.05, y + .12, z1, "wood")
box("catch", 1.04, 7.95, 11.96, 1.12, 8.4, 12.04, "iron", .012, carve=False)


def out(z, y, d=.17):
    return 1 + d, y + 1.6 * d, z + d


rod("pole", out(10.38, 10.12), out(13.62, 10.12), .028, "iron")
for side in (-1, 1):
    z = 12 + side * 1.62
    lathe("finial", (1.17, z + .17), [(0, 10.24), (.085, 10.39), (0, 10.54)], "iron", 24)
    for k in range(5):
        ring("loop", out(12 + side * (.18 + .29 * k), 10.12), .058, .014, "iron", (math.pi / 2, 0, 0))

    def pleat(u, v):
        y = 10.18 - 6.0 * v
        t = min(1, (10.18 - y) / 3.83) ** 1.35
        tail = max(0, (6.35 - y) / 2.17) ** .65
        inner = .04 + .98 * t - .27 * tail
        z = inner + (1.46 - .04 * t - inner) * u
        phase = tau * 6 * u + .56 * v * side
        wave = math.sin(phase) + .24 * math.sin(2.2 * phase + v * 3)
        return out(12 + side * z, y + .06 * math.cos(phase) * v ** 9, .17 + (.067 - .03 * t + .02 * tail) * wave)

    sheet("curtain", pleat, 128, 80, "curtain", 1.5, 3, .012)
    sheet("tie", lambda u, v: out(12 + side * (.96 + .52 * u), 6.48 - .21 * v - .11 * math.sin(math.pi * u),
                                  .16 + .14 * math.sin(math.pi * u)), 24, 4, "teal", 1, .2, .03)


# 53 and 101. Local +x reads left to right on either wall.
def portrait(name, colour):
    file = "vecino_" + name + ".png"
    M[name] = picture_material(name, file, .55) if (TEX / file).is_file() else paint(name, colour)
    box("back", -.8, 6.32, 0, .8, 9.68, .07, "door")
    for r, h, w, depth, mat in ((.8, 1.68, .09, .16, "gold"), (.72, 1.52, .12, .12, "brass"),
                                (.61, 1.3, .055, .15, "gold"), (.56, 1.2, .035, .11, "door")):
        for s in (-1, 1):
            x = s * (r - w / 2)
            y = 8 + s * (h - w)
            box("stile", x - w / 2, 8 - h, .065, x + w / 2, 8 + h, depth, mat, .009, carve=False)
            box("rail", -r + w, y - w, .065, r - w, y + w, depth, mat, .009, carve=False)
    sheet(name, lambda u, v: (1.06 * (u - .5), 6.86 + 2.28 * v, .082), 1, 1, name, thick=0)


with frame(1, 0, 3.5, 1, 0):
    portrait("profile", "BCA59B")
with frame(11, 0, 1):
    portrait("blue", "84B6C5")

# 54. The same bed as in room 0, eight bricks left and five courses lower.
with frame(-8, -5, 0):
    L, R, Z0, Z1 = 9.2, 11.64, 1.5, 4.55
    for x in (L, R - .02):
        pr = [(Z0 + .19, 8), (Z0, 8), (Z0, 9.7), (Z0 - .1, 10.4), (Z0 - .4, 11.95), (Z0 - .2, 12.0), (Z0 + .09, 10.45), (Z0 + .19, 9.7)]
        solid("bed_head_post", [(x, y, z) for z, y in pr], [(x + .2, y, z) for z, y in pr], "bed_wood", 2, .022)
        box("bed_foot_post", x, 8, Z1, x + .2, 11.0, Z1 + .2, "bed_wood", .025)
    for y0, y1 in ((11.2, 11.76), (10.5, 10.9)):
        z = lambda y: Z0 + .02 - (y - 10.4) * .193
        solid("bed_head_rail", [(L + .1, y0, z(y0) - .05), (L + .1, y0, z(y0) + .06), (L + .1, y1, z(y1) + .06), (L + .1, y1, z(y1) - .05)],
              [(R + .08, y0, z(y0) - .05), (R + .08, y0, z(y0) + .06), (R + .08, y1, z(y1) + .06), (R + .08, y1, z(y1) - .05)], "bed_wood", 0, .018)
    box("bed_head_panel", L + .1, 8.3, Z0 + .03, R + .08, 9.9, Z0 + .12, "bed_wood")
    for y0, y1 in ((8.18, 8.98), (9.42, 9.84), (10.26, 10.74)):
        box("bed_foot_rail", L + .1, y0, Z1 + .05, R + .08, y1, Z1 + .15, "bed_wood", .018)
    for x in (L + .03, R + .03):
        box("bed_side", x, 8.3, Z0 + .1, x + .11, 9.05, Z1 + .1, "bed_wood")


    def spread(u, v):
        """Blanket: flat on top, rolling over both long edges."""
        s = u * 2 - 1
        reach = (R - L) / 2 - .06
        k = min(1, abs(s) / .8)
        over = max(0, (abs(s) - .8) / .2)
        x = (L + R) / 2 + .09 + math.copysign(reach * (.93 * k + .07 * math.sin(over * math.pi / 2)), s)
        y = 9.83 - 1.1 * over ** 1.5 - .06 * k ** 6
        z = Z0 + .15 + v * (Z1 - Z0 - .12)
        fold = .045 * math.sin(z * 2.7 + x * 1.3) * math.sin(x * 3.1 - z * .8) + .018 * math.sin(z * 9 + x * 5)
        crease = .05 * math.sin(z * 11 + 2 * math.sin(z * 3)) * over
        return x + crease * .3 * math.copysign(1, s), y + fold * (1 - over) * 1.6, z


    box("mattress", L + .12, 8.4, Z0 + .12, R, 9.6, Z1 + .02, "bed_teal", .05, carve=False)
    sheet("blanket", spread, 90, 110, "blanket", 2.4, 3, .03)
    for cx, turn in ((9.98, .06), (11.02, -.05)):
        for top in (1, -.35):
            def pillow(u, v):
                p, q = u * 2 - 1, v * 2 - 1
                e = (max(0, 1 - abs(p) ** 3.2) * max(0, 1 - abs(q) ** 3.2)) ** .55
                pinch = 1 - .1 * (1 - abs(p * q)) * (abs(p) ** 4 + abs(q) ** 4) / 2
                X, Z = p * .5 * pinch, q * .42 * pinch
                wr = .035 * math.sin(p * 7 + q * 4) * math.sin(q * 6 - p * 3) * e
                return cx + X * math.cos(turn) - Z * math.sin(turn), 10.12 - q * .26 + top * (.42 * e + wr), 2.02 + Z * math.cos(turn) + X * math.sin(turn)
            sheet("pillow", pillow, 40, 36, "linen", 1, 1, 0)


# 49, 50, 52, 87. Four matching leaves of veneer, grain changing at the diagonals.
chair(9, FLOOR, 9, 0)
chair(9, FLOOR, 13, 2)
armchair(4, FLOOR, 13, 2)   # 58
armchair(11, FLOOR, 3, 3)   # 59
with frame(9.5, 0, 11.5):
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, (sx, sz) in enumerate(corners):
        def square(d, r, y):
            return [(sx * d + p * r, y, sz * d + q * r) for p, q in corners]

        solid("leg", square(1.04, .1, FLOOR), square(1.15, .19, 5.06), "wood", 2, .02)
        solid("collar", square(1.13, .19, 4.54), square(1.14, .2, 4.64), "arm", 2, .01)
        tx, tz = corners[(i + 1) % 4]

        def wedge(y):
            return [(1.4 * sx, y, 1.4 * sz), (1.4 * tx, y, 1.4 * tz), (0, y, 0)]

        solid("veneer", wedge(5.34), wedge(5.51), "wood", 1 - i % 2, .006, carve=False)
    box("apron", -1.25, 4.61, -1.25, 1.25, 5.06, 1.25, "wood")
    box("edge", -1.45, 5.01, -1.45, 1.45, 5.39, 1.45, "arm", .035)
# The candle stands a little behind centre, on the same projection ray as (9.5, 6, 11.5).
candle(8.7, 5.51, 10.7)


# Dark bindings and dust-darkened page edges on the two library shelves.
M.update(oxblood=paint("oxblood", "481219", .51, bump=.35),
         calf=paint("calf", "442B21", .54, bump=.35),
         old_paper=paint("old_paper", "937C66", .82, bump=.27),
         smoked=paint("smoked", "554B44", .85, bump=.3))


def volume(x, y, w, h, d, mat, lean, pages):
    """Spine to +z; lean turns it in the shelf's plane, foot kept on the board."""
    def at(p, q, r):
        s, t = math.sin(lean), math.cos(lean)
        return x + p * t + q / 2 * s, y + (q / 2 * t - p * s) * 2 + (w * s * 2 if lean > 0 else 0), .08 + r

    def block(p0, q0, r0, p1, q1, r1, m, bevel):
        solid("book", [at(p0, q0, r0), at(p1, q0, r0), at(p1, q0, r1), at(p0, q0, r1)], [at(p0, q1, r0), at(p1, q1, r0), at(p1, q1, r1), at(p0, q1, r1)], m, 2, bevel, carve=False)
    block(0, 0, 0, w, h, d, mat, .012)
    block(w * .12, h - .03, .02, w * .88, h + .012, d - .05, pages, 0)
    for k in (.16, .3, .72, .86):
        block(-.004, h * k - .025, .1, w + .004, h * k + .025, d + .016, "gold" if k in (.3, .72) else mat, .006)
    if w > .17:
        block(w * .12, h * .44, .1, w * .88, h * .6, d + .01, "old_paper", .004)


def folio(x, y, z, mat):
    """A book lying flat, page edges towards the reader."""
    for h in (0, .35):
        box("cover", x, y + h, z, x + .64, y + h + .055, z + .78, mat, .009, carve=False)
    box("pages", x + .03, y + .05, z + .03, x + .6, y + .36, z + .75, "old_paper", .006, carve=False)
    box("spine", x + .57, y, z, x + .66, y + .405, z + .78, mat, .022, carve=False)
    for t in (.15, .61):
        box("band", x + .57, y - .005, z + t, x + .67, y + .41, z + t + .025, "gold", .005, carve=False)


# 79, 106, 68, 66, 70.
cabinet(1, FLOOR, 6, 1, 3)
box("shelf", 1, 8.73, 6.01, 1.91, 9, 8.99, "wood", .025, 1)
box("lip", 1.88, 8.72, 6.01, 1.96, 9.01, 8.99, "arm", .015, 1)
for z in (6.25, 8.75):
    rod("stay", (1.04, 8.17, z), (1.65, 8.75, z), .035, "brass")
rnd = random.Random(9)
bindings = ("leather_black", "oxblood", "calf", "leather_black", "oxblood")
with frame(1, 0, 6, 1, 3):
    for y, count, span in ((6, 17, 2.85), (9, 13, 2.13)):
        x = .045
        widths = [rnd.uniform(.135, .215) for _ in range(count)]
        scale = (span - .012 * count) / sum(widths)
        for i, width in enumerate(widths):
            w = width * scale
            lean = .004 * (i % 3) + (.046 if i == count - 1 else 0)
            pages = "old_paper" if i % 4 == 1 else "smoked"
            volume(x, y, w, rnd.uniform(1.82, 2.05), rnd.uniform(.68, .8), rnd.choice(bindings), lean, pages)
            x += w + .012
    for i, mat in enumerate(("calf", "oxblood", "leather_black")):
        folio(2.26 + .02 * (i % 2), 9 + .41 * i, .06, mat)


# 113. The school desk, with the neighbour's third book on top.
M.update(seat=paint("seat", "EDC38D", .56, bump=.36), seam=paint("seam", "B67A51"),
         bulb=glow("bulb", "FFDA98", 3.5))


def pedestal(x, z, r, top):
    """Four splayed cast feet, each with a small round shoe."""
    lathe("socket", (x, z), [(.14, 2.08), (.14, 2.22), (.085, 2.3), (.068, top - .09),
                              (.14, top - .05), (.15, top)], "iron", 32)
    for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r)):
        rod("foot", (x, 2.2, z), (x + dx, 2.09, z + dz), .045, "iron")
        lathe("shoe", (x + dx, z + dz), [(.083, 2), (.09, 2.08), (.066, 2.14), (0, 2.15)], "iron", 20)


def seat(x, z, y, r):
    lathe("seat", (x, z), smooth_profile([(0, y - .48), (.77 * r, y - .48), (.96 * r, y - .37),
                                           (r, y - .2), (.89 * r, y - .07), (.5 * r, y), (0, y)], 5), "seat", 48)
    lathe("welt", (x, z), [(r * .97, y - .32), (r, y - .29), (r, y - .255)], "seam", 48)


# Move the school's (2, 2, 7) corner to (6, 3, 1).
if a.sprite == 145:
    before_desk = set(scene.objects)
with frame(4, 1, -6):
    TOP = 4.83
    for x in (2.24, 4.77):
        box("pedestal", x, 2.09, 7.12, x + .96, TOP - .19, 8.86, "wood", .025, 2)
        box("plinth", x + .035, 2, 7.16, x + .925, 2.2, 8.84, "door", .018)
        box("recess", x + .04, 2.18, 8.85, x + .92, 4.4, 8.89, "door", .008)
        for k in range(3):
            y = 2.2 + k * .735
            box("drawer", x + .055, y, 8.85, x + .905, y + .705, 8.93, "wood", .018, 0)
            box("field", x + .12, y + .09, 8.92, x + .84, y + .615, 8.95, "wood", .012, 0)
            for p in (x + .38, x + .58):
                rod("mount", (p, y + .4, 8.94), (p, y + .4, 8.993), .025, "brass")
            rod("pull", (x + .38, y + .4, 8.993), (x + .58, y + .4, 8.993), .021, "gold")
    box("apron", 3.15, 3.48, 7.15, 4.82, 4.43, 7.27, "door", .018)
    outline = [(2.23, 9), (2.04, 7.08), (2.09, 7)]
    for i in range(13):
        t = (i - 12) * math.pi / 24
        outline.append((5.19 + .65 * math.cos(t), 7.65 + .65 * math.sin(t)))
    outline += [(5.84, 9), (4.72, 9), (4.68, 8.51), (3.28, 8.51), (3.24, 9)]
    solid("desktop", [(x, TOP - .24, z) for x, z in outline], [(x, TOP, z) for x, z in outline], "wood", 0, .027)
    pedestal(4, 8.46, .42, 3.32)
    seat(4, 8.46, 3.78, .44)
    rod("stay", (4, 3.25, 8.5), (4.13, 3.29, 8.83), .043, "iron")
    rod("stay", (4.13, 3.29, 8.83), (4.13, 4.61, 8.83), .045, "iron")
    box("backrest", 3.7, 4.1, 8.56, 4.56, 4.98, 8.8, "seat", .075, carve=False, segments=6)
    rod("bolt", (4.13, 4.53, 8.79), (4.13, 4.53, 8.9), .068, "iron")

    for i, mat in enumerate(("leather_black", "leather_red", "leather_black")):
        x, z, y = 2.44 + i * .04, 7.49 - i * .032, TOP + .32 * i
        for level in (y, y + .269):
            box("cover", x, level, z, x + .54, level + .05, z + .72, mat, .007, carve=False)
        box("leaves", x + .018, y + .05, z + .024, x + .51, y + .27, z + .69, "cream", .006, carve=False)
        box("spine", x + .49, y, z, x + .555, y + .32, z + .72, mat, .018, carve=False)
        for p in (.13, .57):
            box("band", x + .48, y, z + p, x + .561, y + .325, z + p + .025, "gold", .005, carve=False)

    for i in range(4):
        def page(u, v):
            return (3.36 + 1.4 * u + (.035 * i - .06) * v, TOP + .018 + .015 * i + .055 * u**8 * v**5,
                    8.47 - 1.01 * v + (.022 * i - .04) * u)
        sheet("papers", page, 18, 12, "page" if i == 3 else "paste", thick=.005)

    # Enamel reading lamp. The warm point sits just below the rolled rim.
    lathe("base", (4.7, 7.34), smooth_profile([(0, TOP), (.24, TOP), (.26, 4.91), (.23, 4.99),
                                               (.13, 5.07), (.074, 5.14), (0, 5.15)], 4), "glaze", 40)
    joints = [(4.7, 5.12, 7.34), (5.07, 6.19, 7.19), (4.05, 6.97, 7.28)]
    for p, q in zip(joints, joints[1:]):
        for d in (-.032, .032):
            rod("arm", (p[0], p[1], p[2] + d), (q[0], q[1], q[2] + d), .016, "iron")
    for x, y, z in joints:
        rod("pivot", (x, y, z - .065), (x, y, z + .065), .054, "iron")
        rod("screw", (x, y, z + .065), (x, y, z + .079), .029, "brass")
    lathe("shade", (4.05, 7.28), smooth_profile([(.32, 6.42), (.305, 6.51), (.21, 6.68),
                                                 (.098, 6.81), (.072, 6.96), (0, 6.96)], 5), "glaze", 48)
    lathe("reflector", (4.05, 7.28), [(.317, 6.425), (.285, 6.48), (.15, 6.65), (0, 6.69)], "paste", 48)
    lathe("bulb", (4.05, 7.28), smooth_profile([(0, 6.33), (.09, 6.42), (.083, 6.61), (0, 6.69)], 4), "bulb", 32)
# Light positions are read after the local frame has been popped.
if a.sprite == 145:
    desk = set(scene.objects) - before_desk
LAMPS.append(((8.05, 7.17, 1.35), .19, .23))

# 118. Rolled plans in a tapered wooden holder. The cut ends show the winding.
lathe("holder", (10.5, 1.5), [(0, 3), (.39, 3), (.42, 3.12), (.45, 4.65), (.41, 4.68),
                              (.39, 4.56), (.34, 3.16), (0, 3.16)], "arm")
for y, r in ((3.14, .42), (4.62, .45)):
    ring("hoop", (10.5, y, 1.5), r, .024, "brass")
for i, h in enumerate((6.82, 6.05, 6.38, 5.86, 6.47, 6.1, 6.25)):
    t = i * tau / 6 + .3
    dx, dz = (math.cos(t), math.sin(t)) if i else (0, 0)

    def roll(u, v):
        angle = u * tau * 1.85 + t
        r = .056 + .05 * u
        return (10.5 + (.18 + .21 * v) * dx + r * math.cos(angle),
                3.17 + (h - 3.17) * v - .11 * r * math.cos(angle - t),
                1.5 + (.18 + .21 * v) * dz + r * math.sin(angle))

    sheet("plan", roll, 52, 4, "cream" if i % 2 == 0 else "linen", 1, 2, .009)

# 30 and 91. The smaller shade matches the standing lamp.
floor_lamp(1, FLOOR, 14)
c = (3.5, 1.5)
rod("plate", (3.5, 9.2, 1), (3.5, 9.2, 1.08), .17, "brass")
rod("arm", (3.5, 9.2, 1.07), (3.5, 9.3, 1.5), .035, "brass")
lathe("cup", c, smooth_profile([(0, 9.15), (.07, 9.2), (.05, 9.35), (.12, 9.75)], 5), "brass")
lathe("sconce", c, [(.295, 9.8), (.205, 11)], "shade", repeat=4)
for y, r in ((9.8, .295), (11, .205)):
    ring("rim", (3.5, y, 1.5), r, .015, "brass")
LAMPS.append(((3.5, 10.4, 1.5), .45, .06))

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
moon = light("AREA", "window_light", (1.6, 8.2, 12), "8FC2E0", 14, size=2, size_y=1.6, shape="RECTANGLE")
aim(moon, (5, 3, 12.45))
moon.visible_camera = False
fill("8AA2BC", .42)


def desktop():
    # Cut the finished meshes after bevel and displacement, keeping their original UVs.
    # In local Blender coordinates the window axes are 24(X+Y), 12(X-Y)-30Z.
    graph = bpy.context.evaluated_depsgraph_get()
    for o in desk:
        bm = bmesh.new()
        bm.from_object(o, graph)
        # Half planes a*u + b*v <= c around the old drawing and chair back.
        for p, q, c in ((-1, 0, -121), (1, 0, 193), (-.5, -1, -73),
                        (.5, -1, 71), (-.5, 1, -19), (.5, 1, 151)):
            if not bm.faces:
                break
            normal = (24*p + 12*q, 24*p - 12*q, -30*q)
            point = (c/(24*p), 0, 0) if not q else (0, 0, -c/(30*q))
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=point, plane_no=normal, clear_outer=True)
        o.modifiers.clear()
        bm.to_mesh(o.data)
        bm.free()
    return (4337, 1393, 978), (117, -3, 197, 70)


if a.sprite is None:
    bake(a, WINDOW)
else:
    at, window = {145: desktop}[a.sprite]()
    for o in set(scene.objects) - desk:
        o.visible_camera = False
    bake(a, window, at=at)

# Paintings, both 1.06 by 1.14 (53:57), upright, full bleed, without the gilt frame.
# vecino_profile.png (53): warm tan face in right profile, high dark brown ponytail
# trailing left, prominent nose, turquoise shoulders, pale lilac-grey background.
# vecino_blue.png (101): blue-grey round head in three-quarter view looking left,
# cyan light on the brow, two dark eyes, narrow teal neck, ivory background.
