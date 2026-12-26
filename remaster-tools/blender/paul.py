"""Mr Paul's house, room 7. Run with Blender -b --factory-startup -P paul.py -- --out DIR."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, TEX, Nodes, add, box, frame, glow, lathe, paint, picture_material, rgb, rod, scene, sheet, smooth_profile, solid
from house_parts import (LAMPS, aim, armchair, bake, bands, cabinet, candle, chair, dress, fill, floor_lamp, grid,
                         light, moulding, options, quarter, ring, straight, tiles, wall)

WINDOW = (-392, -184, 352, 368)
a = options()
tau = math.tau
FLOOR, LOW, HIGH = 3, 6, 11

# 1-8, 12-13, 21-23, 33-41, 60. The two rising ends meet the lintel at x=9 and 11.
drop = quarter(1, HIGH, LOW)
rise = [(10 - u, y) for u, y in reversed(drop)]
right = quarter(11, HIGH, LOW)
moulding("x", .5, straight(.5, 15.5, HIGH), 1, -1)
moulding("z", .5, straight(.5, 13.5, HIGH), 1, -1)
# A short mitred return at the two high corners, before the vertical cut.
for side, c in (("x", 13.5), ("z", 15.5)):
    moulding(side, c, straight(.5, 1, HIGH), -1, "cap")
moulding("x", 13.5, drop + [(15.5, LOW)], "cap", 1)
moulding("z", 15.5, drop + rise[:-3], "cap")
moulding("z", 15.5, straight(9, 11, HIGH), "cap", "cap")
moulding("z", 15.5, right + [(13.5, LOW)], "cap", 1)

opening = (3.87, 6.25, 6.21, 10.02)
wall("x", 1, 1, 15, bands(FLOOR), holes=[opening])
wall("z", 1, 1, 13, bands(FLOOR))
stone = dress("stone", -1, HIGH + .1)
wall("x", 14, 0, 16, stone, [(0, HIGH), *drop, (16, LOW)])
wall("z", 16, 0, 14, stone, [(0, HIGH), *drop, *rise, *right, (14, LOW)], holes=[(9, 2.9, 11, HIGH)])
for o in scene.objects:
    if o.name.startswith("wall_stone"):
        o["fade"], o["side"] = 0.0, 0.0
for x0, z0, x1, z1, bottom, top in (
        (.1, .1, 13.9, .8, 2, HIGH), (.1, .8, .8, 3.87, 2, HIGH), (.1, 6.21, .8, 15.9, 2, HIGH),
        (13.1, .8, 13.9, 15.9, 0, LOW), (.1, 15.1, 8.96, 15.9, 0, LOW),
        (11.04, 15.1, 13.1, 15.9, 0, LOW)):
    box("core", x0, bottom, z0, x1, top, z1, "grout", 0)

# 31, 46, 81, 82. The dark patches under furniture are cast shadows.
tiles(grid(1, 1, 13, 15) + [(9, 15), (10, 15)], FLOOR)
box("grout", 1, 2, 1, 13.15, 2.93, 15.12, "grout", 0)
box("grout", 9, 2, 15, 11, 2.93, 16, "grout", 0)
for x in (8.95, 11.05):
    box("jamb", x - .075, 2.9, 15, x + .075, HIGH, 16.02, "door", .014)
    box("frame", x - .09, 2.72, 15.97, x + .09, HIGH, 16.075, "wood", .018)
box("sill", 8.86, 2.64, 15.9, 11.14, 3.02, 16.09, "wood")
box("lintel", 8.98, 10.82, 15, 11.02, HIGH, 16, "door")

# 88. Four panes of dusk, with a brass catch and pleats gathered just above the dado.
M["dusk"] = glow("dusk", "807887", .62)
z0, y0, z1, y1 = opening
box("panes", .73, y0 - .1, z0 - .1, .78, y1 + .1, z1 + .1, "dusk", 0)
box("sill", .76, 6.1, z0 - .14, 1.18, 6.39, z1 + .14, "wood")
for z in (z0 + .07, 5.04, z1 - .07):
    box("stile", .77, y0, z - .07, 1.045, y1, z + .07, "wood", .013)
for y in (6.48, 8.18, 9.91):
    box("rail", .79, y - .1, z0, 1.035, y + .1, z1, "wood", .012)
box("catch", 1.04, 7.94, 5, 1.12, 8.31, 5.08, "brass", .01, carve=False)
rod("rod", (1.17, 10.23, 3.49), (1.17, 10.23, 6.76), .028, "iron")
for z in (3.49, 6.76):
    lathe("finial", (1.17, z), [(0, 10.06), (.066, 10.12), (.085, 10.23), (.066, 10.34), (0, 10.4)], "iron", 24)
    rod("bracket", (1, 10.23, z), (1.17, 10.23, z), .026, "iron")


def curtain(sign):
    def fold(u, v):
        y = 10.24 - 5.96 * v
        t = min(1, v / .65)
        width = 1.42 - .99 * t ** 1.35 + .26 * min(1, max(0, v - .65) * 5) ** .65
        wave = tau * 5 * u + sign * .38 * math.sin(v * 7)
        x = 1.22 + (.034 + .04 * width) * (math.sin(wave) + .21 * math.sin(2.2 * wave + v))
        return x, y + .055 * math.cos(wave) * v ** 9, 5.12 + sign * (1.47 - u * width)
    sheet("curtain", fold, 110, 72, "curtain", 1.5, 3, .012)
    for k in range(5):
        z = fold((k + .5) / 5, 0)[2]
        ring("loop", (1.17, 10.23, z), .072, .014, "iron", (math.pi / 2, 0, 0))
    sheet("tie", lambda u, v: (1.21 + .12 * math.sin(math.pi * u), 6.5 - .17 * u - .2 * v,
                                5.12 + sign * (1.53 - .55 * u)), 24, 4, "teal", 1, .2, .024)


curtain(-1)
curtain(1)

# 119. On this wall increasing screen X runs towards decreasing z.
M["seascape"] = (picture_material("seascape", "paul_seascape.png", .65) if (TEX / "paul_seascape.png").is_file()
                 else paint("seascape", "475169", .65))
sheet("seascape", lambda u, v: (1.09, 6.64 + 3.38 * v, 9.84 - 2.61 * u), 1, 1, "seascape", thick=.01)
for y in (6.53, 10.13):
    box("rail", 1.01, y - .13, 7.06, 1.16, y + .13, 10.01, "door", .018)
    rod("bead", (1.155, y, 7.1), (1.155, y, 9.97), .014, "arm")
for z in (7.145, 9.925):
    box("stile", 1.01, 6.65, z - .09, 1.16, 10.01, z + .09, "door", .017)

# 30, 90, 91. The sconces share the standard lamp's pierced parchment.
floor_lamp(1, FLOOR, 1)
for x, z, dx, dz in ((1.5, 11.5, 1, 0), (1.5, 14.5, 1, 0), (12.5, 1.5, 0, 1)):
    lathe("shade", (x, z), [(.295, 9.8), (.205, 11)], "shade", repeat=4)
    for y, r in ((9.8, .297), (11, .206)):
        ring("rim", (x, y, z), r, .014, "brass")
    lathe("cup", (x, z), smooth_profile([(0, 9.15), (.07, 9.2), (.05, 9.35), (.1, 9.6), (.12, 9.8)]), "brass")
    for d, length, r in ((0, .07, .17), (.06, .06, .1), (.1, .4, .035)):
        rod("support", (x - dx * (.5 - d), 9.2, z - dz * (.5 - d)),
            (x - dx * (.5 - d - length), 9.2 + .2 * length, z - dz * (.5 - d - length)), r, "brass")
    LAMPS.append(((x, 10.4, z), .45, .06))

# 49, 50, 56, 79, 80, 87. The two overlapping runs of 80 make four doors.
armchair(3, FLOOR, 1, 0)
chair(8, FLOOR, 5, 0)
chair(8, FLOOR, 9, 2)
for x, z, turn, width in ((1, 7, 1, 3), (7, 1, 0, 4)):
    cabinet(x, FLOOR, z, turn, width)
    with frame(x, FLOOR, z, turn, width):
        pitch = (width - .28) / width
        for i in range(width):
            pin = .14 + pitch * (i + (.93 if i % 2 else .07))
            for h in (.73, 1.81):
                rod("hinge", (pin, h - .11, .845), (pin, h + .11, .845), .019, "brass")
for x in (7, 10):
    candle(x, 6, 1)

# 86. Thick turquoise glass with a rolled lip.
glass = Nodes("glass")
surface = glass.new("ShaderNodeBsdfPrincipled")
surface.inputs["Base Color"].default_value = rgb("68C4D2")
surface.inputs["Transmission Weight"].default_value = .58
surface.inputs["Roughness"].default_value = .12
M["glass"] = glass.done(surface.outputs[0])
lathe("glass_bowl", (1.5, 7.5), smooth_profile([(0, 6), (.15, 6), (.27, 6.15), (.32, 6.34),
                                               (.29, 6.36), (.22, 6.19), (0, 6.1)], 5), "glass")
ring("lip", (1.5, 6.35, 7.5), .31, .018, "glass")

# 77. A clinker-built sailing dinghy. Each strake follows the sheer and flares out
# from the keel. The stern is broad, the bow comes to a point under the jib.
M["sail"] = paint("sail", "F2EEE3", .87, bump=.32, dirt=.06)
M["rope"] = paint("rope", "806445", .85, bump=.3)


def hull(u, v, side):
    beam = (.23 + .18 * math.sin(math.pi * u)) * (1 - u ** 4)
    return (9 + (u - .5) * (1.42 + .54 * v), 6.09 + .65 * v + .29 * (2 * u - 1) ** 2,
            1.49 + side * beam * (.08 + .92 * v ** .65))


for side in (-1, 1):
    for k in range(4):
        sheet("strake", lambda u, v: hull(u, (k + .01 + .99 * v) / 4, side), 40, 5,
              ("door", "wood", "bed_wood", "arm")[k], 2, .14, .022)
    sheet("gunwale", lambda u, v: hull(u, .94 + .09 * v, side), 48, 2, "door", 2, .08, .036)
    for u in (.16, .43, .69):
        sheet("rib", lambda s, v: hull(u + .024 * s, .05 + .9 * v, side), 2, 12, "arm", thick=.035)


def transom(u, v):
    x, y, z = hull(0, v, 2 * u - 1)
    return x, y, z


sheet("transom", transom, 10, 12, "wood", thick=.03)
for u in (.2, .48, .75):
    x, y, z = hull(u, .75, 1)
    box("thwart", x - .067, y - .06, 2.98 - z, x + .067, y, z, "wood", .009, carve=False)
box("keel", 8.53, 6, 1.45, 9.5, 6.2, 1.53, "door", .01, carve=False)
rod("mast", (9.34, 6.21, 1.49), (9.34, 10.49, 1.49), .035, "arm")
rod("boom", (8.07, 7.31, 1.39), (9.36, 7.02, 1.49), .025, "door")
for point in ((8.04, 7.03, 1.49), (9.98, 7.03, 1.49), hull(.59, 1, -1), hull(.59, 1, 1)):
    rod("stay", (9.34, 10.28, 1.49), point, .008, "rope")
for y in (7.12, 8.05, 9.02, 9.98, 10.36):
    ring("mast_band", (9.34, y, 1.49), .041, .009, "brass")


def sail(tack, clew, head, belly):
    """Broad foot, narrow head. A little draft between stitched panels."""
    def cloth(u, v):
        bottom = Vector(tack).lerp(Vector(clew), u)
        p = bottom.lerp(Vector(head), .995 * v)
        p.z += belly * math.sin(math.pi * u) * (1 - v) ** .68 * (.45 + .55 * math.sin(math.pi * v))
        p.y -= .09 * math.sin(math.pi * u) * (1 - v)
        return tuple(p)
    sheet("sail", cloth, 32, 36, "sail", thick=.009)
    for u in (0, .33, .66, .986):
        sheet("seam", lambda s, v: cloth(u + .014 * s, v), 1, 26, "linen", thick=.014)
    for i in range(10):
        rod("bolt_rope", cloth(i / 10, 0), cloth((i + 1) / 10, 0), .009, "cream")


sail((9.29, 7.1, 1.51), (8.12, 7.38, 1.39), (9.23, 10.28, 1.62), .17)
sail((9.39, 7.22, 1.49), (9.97, 7.1, 1.49), (9.39, 9.74, 1.49), .09)
sheet("pennant", lambda u, v: (9.34 + .29 * u, 10.4 - .27 * v * (1 - .99 * u) - .18 * u,
                               1.49 + .045 * math.sin(7 * u)), 20, 3, "petal", thick=.008)

# 55. The headboard leans towards the paper. Local z runs down the bed.
def quilt_material():
    n = Nodes("quilt")
    split = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), split.inputs[0])
    x, z = split.outputs[0], split.outputs[1]
    # Two crossing lines of stitching enclose each small lozenge.
    def stitch(op):
        phase = n.math("MULTIPLY", n.math(op, x, z), 8 * tau)
        return n.ramp(n.math("COSINE", phase), (.79, 0.), (.96, 1.))
    seam = n.math("MAXIMUM", stitch("ADD"), stitch("SUBTRACT"))
    dye = n.ramp(n.noise(n.uv(), 18, 4), (.25, "1B3940"), (.78, "355D63"))
    return n.done(n.surface(n.mix(seam, dye, "497177"), .85, n.bump(seam, .3, .006), sheen=.35))


M["quilt"] = quilt_material()


def spread(u, v):
    s = 2 * u - 1
    t = max(0, (abs(s) - .81) / .19)
    x = 1.5 + math.copysign(1.13 * min(1, abs(s) / .81) + .11 * math.sin(math.pi * t / 2), s)
    z = .59 + 3.09 * v
    wave = .04 * math.sin(5 * z + 2 * x) * math.cos(8 * x - z) + .014 * math.sin(17 * z + x)
    return x + .023 * t * math.sin(13 * z), 4.85 - 1.05 * t ** 1.5 + wave, z


def pillow(u, v):
    p, q = 2 * u - 1, 2 * v - 1
    loft = ((1 - abs(p) ** 3) * (1 - abs(q) ** 3)) ** .54
    x, z = .53 * p * (1 - .06 * q ** 4), .45 * q * (1 - .06 * p ** 4)
    y = 5.12 - .27 * q + face * loft * (.44 + .037 * math.sin(8 * p + 4 * q) * math.sin(6 * q))
    return cx + x * math.cos(turn) - z * math.sin(turn), y, 1.01 + z * math.cos(turn) + x * math.sin(turn)


with frame(1, 0, 11, 1, 3, 4):
    for x in (.18, 2.58):
        profile = [(.44, 3), (.64, 3), (.64, 4.85), (.48, 5.64), (.24, 6.94), (.04, 6.88), (.32, 5.54), (.44, 4.78)]
        solid("head_post", [(x, y, z) for z, y in profile], [(x + .2, y, z) for z, y in profile], "bed_wood", 2, .023)
        box("foot_post", x, 3, 3.62, x + .2, 5.98, 3.82, "bed_wood", .025)
        box("side", x + .04, 3.23, .55, x + .16, 4.06, 3.74, "bed_wood")
    for h, d in ((5.42, .42), (6.33, .26)):
        profile = [(h, d), (h, d + .12), (h + .48, d + .03), (h + .48, d - .09)]
        solid("head_rail", [(.28, y, z) for y, z in profile], [(2.72, y, z) for y, z in profile], "bed_wood", 0, .017)
    box("head_panel", .27, 3.23, .48, 2.73, 4.94, .59, "bed_wood")
    for y, h in ((3.18, .8), (4.38, .44), (5.27, .46)):
        box("foot_rail", .28, y, 3.67, 2.72, y + h, 3.77, "bed_wood", .017)
    box("mattress", .29, 3.44, .56, 2.71, 4.71, 3.67, "bed_teal", .08, carve=False)
    sheet("spread", spread, 100, 92, "quilt", 2.8, 3.1, .025)
    for u in (.086, .91):
        sheet("selvedge", lambda s, v: spread(u + .006 * s, v), 2, 92, "teal", thick=.034)
    for cx, turn in ((.955, .06), (2.045, -.05)):
        for face in (1, -.55):
            sheet("pillow", pillow, 40, 36, "linen", thick=0)

# 52. The top's near corner projects to (24, 145). Alternate the grain at each mitre.
TOP = 5.47
for dx in (-1, 1):
    for dz in (-1, 1):
        def square(reach, r, y):
            return [(8.5 + reach * dx + s * r, y, 7.5 + reach * dz + t * r)
                    for s, t in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        solid("leg", square(1.22, .116, FLOOR), square(1.12, .195, 5.13), "wood", 2, .019)
box("apron", 7.24, 4.77, 6.24, 9.76, 5.11, 8.76, "wood")
box("edge", 7.07, 5.05, 6.07, 9.93, 5.37, 8.93, "arm", .034, 0)
corners = [(7.11, 6.11), (9.89, 6.11), (9.89, 8.89), (7.11, 8.89)]
for i, p in enumerate(corners):
    panel = [p, corners[(i + 1) % 4], (8.5, 7.5)]
    solid("table_top", [(x, 5.31, z) for x, z in panel], [(x, TOP, z) for x, z in panel], "wood", 1 - i % 2, .006, carve=False)

# 29. The sprite's anchor (9.5, 7, 8.5) projects to (24, 111), the centre
# of the tabletop. Place its foot there in 3D so it actually rests on the wood.
lathe("vase", (8.5, 7.5), smooth_profile([(.28, TOP), (.31, 5.56), (.13, 5.78), (.12, 5.91),
                                         (.31, 6.14), (.46, 6.48), (.51, 6.79), (.46, 6.8),
                                         (.36, 6.48), (0, 6.26)], 6), "glaze")
ring("lip", (8.5, 6.8, 7.5), .49, .022, "glass")
rnd = random.Random(7)


def rose(t, r, y):
    x, z = 8.5 + r * math.cos(t), 7.5 + r * math.sin(t)
    rod("stem", (8.5, 6.32, 7.5), (x, y, z), .018, "leaves")
    for k in range(4):
        angle = t + k * 1.6
        length = rnd.uniform(.24, .38)
        def leaf(u, v):
            w = .105 * (2 * v - 1) * math.sin(math.pi * u)
            d = length * u
            return (x + d * math.cos(angle) - w * math.sin(angle),
                    y - .18 + .32 * math.sin(3.6 * u) - .8 * abs(w),
                    z + d * math.sin(angle) + w * math.cos(angle))
        sheet("leaf", leaf, 10, 4, "leaves", thick=.006)
    centre = P(x, y, z)
    tilt = Vector((x - 8.5, 7.5 - z, .43)).to_track_quat("Z", "Y").to_matrix()
    size = rnd.uniform(.148, .186)
    bm = bmesh.new()
    for layer, count in enumerate((8, 6, 4, 3)):
        for k in range(count):
            angle = tau * k / count + .55 * layer + rnd.uniform(-.12, .12)
            c, s = math.cos(angle), math.sin(angle)
            rows = []
            for i in range(7):
                u = i / 6
                row = []
                for j in range(5):
                    v = j / 2 - 1
                    w = size * (.51 - .066 * layer) * v * math.sin(.32 + 2.3 * u)
                    d = size * (.98 - .228 * layer) * (u - .14 * v * v)
                    h = size * (.18 * layer + (.36 + .12 * layer) * u + .19 * v * v - .2 * u ** 5)
                    row.append(bm.verts.new(centre + tilt @ Vector((d * c - w * s, d * s + w * c, h))))
                if rows:
                    for j in range(4):
                        bm.faces.new((rows[-1][j], row[j], row[j + 1], rows[-1][j + 1]))
                rows.append(row)
    add("rose", bm, "petal", smooth=True)


rose(0, 0, 8.01)
for count, r, y in ((5, .302, 7.83), (8, .526, 7.23)):
    for i in range(count):
        rose(tau * i / count + r, r, y + rnd.uniform(-.09, .09))

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
moon = light("AREA", "window_light", (1.55, 8.2, 5), "8FC2E0", 14, size=2, size_y=1.6, shape="RECTANGLE")
aim(moon, (5, 3, 5.4))
moon.visible_camera = False
fill("8AA2BC", .42)
bake(a, WINDOW)

# Painting brief, without frame or perspective:
# paul_seascape.png, 8:5 landscape. A dark red-brown boat heels in the left
# foreground, its pale outer gunwale curled up through white spray. A long
# silver-white diagonal sweeps up to the right above navy and petrol-blue waves.
# Low ochre cliffs on the left horizon under a stormy mauve-grey sky. Broad
# broken strokes, deep shadows, a few cold highlights. No text or border.
