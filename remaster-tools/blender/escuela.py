"""School, room 37. Run in Blender as for den.py, with the shared look textures."""
import math
import random
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, box, frame, glow, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, LEATHER, aim, bake, book, bowl, cabinet, dress, fill, light, moulding, options, quarter, straight, wall

WINDOW = (-272, -168, 376, 320)
FLOOR, LOW, HIGH = 2, 3, 10
a = options()


def paving():
    """Blue flagstones with worn grey centres and deep petrol-blue joints."""
    n = Nodes("slate")
    uv = n.uv(1, 1, "Object")
    warp = n.new("ShaderNodeTexNoise")
    n.put(uv, warp.inputs["Vector"])
    warp.inputs["Scale"].default_value = 3.2
    pos = n.mix(.075, uv, warp.outputs[1], "LINEAR_LIGHT")
    edge = n.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D")
    cell = n.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D")
    for node in (edge, cell):
        n.put(pos, node.inputs["Vector"])
        node.inputs["Scale"].default_value = 1.94
    tone = n.new("ShaderNodeSeparateColor")
    n.put(cell.outputs["Color"], tone.inputs[0])
    base = n.ramp(tone.outputs[0], (0, "354C55"), (.4, "516369"), (.8, "626E70"), (1, "485963"))
    grain = n.noise(uv, 10, 5, .68)
    worn = n.mix(n.ramp(grain, (.3, .6), (.68, 0.0)), base, "293E49")
    joint = n.ramp(edge.outputs[0], (.013, 0.0), (.065, .82), (.19, 1.0))
    c = n.mix(joint, "162E38", worn)
    return n.done(n.surface(c, .67, n.bump(grain, .4, .017, n.bump(joint, .6, .035)), spec=.23))


M.update(slate=paving(), desk_blue=paint("desk_blue", "557C80", .42, coat=.28),
         piping=paint("piping", "9CC2BE", .45), seat=paint("seat", "EDC38D", .56, bump=.36),
         seam=paint("seam", "B67A51"), red=paint("red", "BD201B", .26, coat=.55),
         bulb=glow("bulb", "FFDA98", 3.5), sill=paint("sill", "665954", .8, bump=.55))
for name, colour in (("chalkboard", "171619"), ("planet", "142338"), ("panorama", "508884")):
    file = f"escuela_{name}.png"
    M[name] = picture_material(name, file, .82) if (TEX / file).is_file() else paint(name, colour, .85)

# 1, 2, 143, 144. The skirting is one layer high on both walls.
inside = [(1.94, 2.92, "trim", .036), (2.92, 3, "tape", .05), (3, 10.02, "plaster", 0)]
wall("x", 1, 1, 10, inside)
wall("z", 1, 1, 14, inside)
# 142, 167, 168 and 170 are cuts of the same continuous paving.
box("paving", .98, 1.2, .98, 14.03, FLOOR, 10.03, "slate", 0)

# 4-8, 12, 13, 19-23, 37, 38, 40, 41. The two sides of the doorway
# rise vertically for three layers above the tangent of the quarter circle.
fall = [(1, HIGH), *quarter(1, 7, LOW)]
rise = [(10 - u, y) for u, y in reversed(quarter(0, 7, LOW))] + [(10, HIGH)]
right = [(12, HIGH), *quarter(12, 7, LOW)]
moulding("x", .5, straight(.5, 10.5, HIGH), 1, -1)
moulding("z", .5, straight(.5, 14.5, HIGH), 1, -1)
moulding("x", 14.5, straight(.5, 1, HIGH), -1, "cap")
moulding("x", 14.5, fall + [(10.5, LOW)], "cap", 1)
moulding("z", 10.5, straight(.5, 1, HIGH), -1, "cap")
moulding("z", 10.5, fall + rise, "cap", "cap")
moulding("z", 10.5, straight(10, 12, HIGH), "cap", "cap")
moulding("z", 10.5, right + [(14.5, LOW)], "cap", 1)

# 33, 34, 36, 60. Split at the jambs so each vertical return has its full height.
outside = dress("stone", -1, HIGH)
wall("x", 15, 0, 11, outside, [(0, HIGH), *fall, (11, LOW)])
wall("z", 11, 0, 10, outside, [(0, HIGH), *fall, *rise])
wall("z", 11, 12, 15, outside, [*right, (15, LOW)])
wall("z", 11, 10, 12, dress("stone", -1, 1.92))
for o in scene.objects:
    if o.name.startswith("wall_stone"):
        o["fade"], o["side"] = -.42, 0.0
for x, z, w, d, h in ((.04, .04, .88, 10.9, HIGH), (.92, .04, 14, .88, HIGH),
                      (14.04, .92, .9, 10, LOW), (.92, 10.04, 9.05, .9, LOW), (12.03, 10.04, 2.01, .9, LOW)):
    box("core", x, 0, z, x + w, h, z + d, "grout", 0)

# 46. Two separate flush threshold stones, lined opening, no door leaf.
for x in (10, 11):
    box("threshold", x + .008, 1.6, 10, x + .992, FLOOR, 11, "sill", .009, carve=False)
for x in (9.94, 12.06):
    box("lining", x - .065, 1.75, 10, x + .065, HIGH, 11, "door", .014, 2)
    box("architrave", x - .085, 1.72, 10.96, x + .085, HIGH, 11.045, "wood", .015, 2)
box("sill", 9.86, 1.7, 10.95, 12.14, 1.99, 11.05, "wood", .015)
box("head", 9.97, 9.9, 10, 12.03, 10.01, 11, "door", .012)


def picture(name, width, bottom, top, border):
    """Local +z is into the room. Keep the printed side facing the camera."""
    box("backing", 0, bottom, 0, width, top, .035, "paste" if border else "door", .008, carve=False)
    sheet(name, lambda u, v: (border + (width - 2 * border) * u,
                              bottom + 2 * border + (top - bottom - 4 * border) * v, .042),
          1, 1, name, thick=0)


# 145, 149, 175. The borders belong to the mounts, not the artwork.
with frame(1, 0, 5.37, 1, 3.27):
    picture("chalkboard", 3.27, 4.98, 9.30, 0)
    box("chalk_tray", -.01, 4.87, 0, 3.28, 5.01, .23, "wood", .018)
    box("tray_lip", 0, 4.99, .2, 3.27, 5.06, .235, "arm", .006, carve=False)
    for x, length in ((1.86, .17), (2.21, .29)):
        rod("chalk", (x, 5.065, .11), (x + length, 5.065, .14), .026, "paste")
with frame(1, 0, 1.2, 1, 2.57):
    picture("planet", 2.57, 4.42, 7.72, .085)
with frame(3.03, 0, 1):
    picture("panorama", 5.94, 4.23, 8.01, .06)


def low_cabinet(x, z, turn):
    """79 and 80 use the house doors, including the arch, at two-thirds height."""
    before = set(scene.objects)
    cabinet(x, FLOOR, z, turn, 3)
    for obj in set(scene.objects) - before:
        for v in obj.data.vertices:
            v.co.z = FLOOR / 2 + (v.co.z - FLOOR / 2) * (2 / 3)
    with frame(x, FLOOR, z, turn, 3):
        for i in range(3):
            p = .27 + i * (2.72 / 3) + (.68 if i % 2 else 0)
            for y in (.49, 1.05):
                rod("hinge", (p, y, .86), (p, y + .16, .86), .019, "brass")


low_cabinet(1, 1, 1)
low_cabinet(11, 1, 0)
# 75. book() measures depth from the house library's z = 13.08.
rnd = random.Random(37)
with frame(11.13, 4, 1.12 - 13.08):
    for i in range(12):
        book(i * .228, 0, .219, rnd.uniform(1.63, 2.0), rnd.uniform(.61, .73), LEATHER[i % 7])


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


# 147 and 148. Their steel crosses point along the grid, not the picture axes.
for x, z in ((4, 1), (3, 2), (6, 2), (5, 4), (10, 3), (12, 4), (9, 5), (11, 6)):
    pedestal(x + .5, z + .5, .325, 2.57)
    seat(x + .5, z + .5, 3.04, .36)
TABLE = 3.65
for x, z in ((5, 3), (11, 5)):
    pedestal(x, z, .68, TABLE - .21)
    lathe("table", (x, z), [(0, TABLE - .24), (.86, TABLE - .24), (.925, TABLE - .19),
                             (.944, TABLE - .12), (.944, TABLE - .05), (.92, TABLE), (0, TABLE)], "desk_blue", 96)
    lathe("edge", (x, z), [(.941, TABLE - .17), (.951, TABLE - .14), (.95, TABLE - .105),
                            (.941, TABLE - .09)], "piping", 96)


def pencils(x, y, z):
    lathe("pot", (x, z), [(0, y), (.145, y), (.16, y + .05), (.17, y + .81), (.178, y + .86),
                           (.15, y + .88), (.14, y + .8), (.13, y + .12), (0, y + .1)], "glaze", 40)
    for i, mat in enumerate(("arm", "leather_blue", "petal", "wood", "leather_red")):
        t = i * math.tau / 5
        dx, dz = math.cos(t), math.sin(t)
        h = y + (1.24, 1.1, 1.34, 1.15, 1.22)[i]
        rod("pencil", (x + .035 * dx, y + .17, z + .035 * dz), (x + .19 * dx, h, z + .19 * dz), .024, mat)
        rod("tip", (x + .19 * dx, h, z + .19 * dz), (x + .2 * dx, h + .07, z + .2 * dz), .018, "cream")


# 166 and 32. The same dish of tomatoes as in the den.
pencils(1.43, 4, 2.59)
pencils(11.24, TABLE, 5.4)
bowl(5.28, TABLE, 3.3, .405, .31)
for i in range(7):
    t = i * math.tau / 6
    r = .235 if i < 6 else 0
    x, z = 5.28 + r * math.cos(t), 3.3 + r * math.sin(t)
    y = TABLE + (.16 if i < 6 else .39)
    lathe("tomato", (x, z), smooth_profile([(0, y), (.109, y + .05), (.144, y + .16),
                                            (.108, y + .25), (.06, y + .267), (0, y + .24)], 4), "red", 32)
    for j in range(4):
        s = j * math.pi / 2 + t
        rod("calyx", (x, y + .25, z), (x + .06 * math.cos(s), y + .27, z + .06 * math.sin(s)), .009, "leaves")

# 118. Tall, open map bin with rolled sheets at different heights.
lathe("bin", (13.5, 9.5), [(.36, 2), (.39, 2.1), (.43, 3.52), (.44, 3.62), (.4, 3.64),
                            (.38, 3.51), (.34, 2.12), (0, 2.12)], "wood", 56)
for y, r in ((2.1, .392), (3.53, .438)):
    lathe("hoop", (13.5, 9.5), [(r, y), (r + .008, y + .045), (r, y + .09)], "brass", 56)
for i, h in enumerate((5.15, 4.77, 5.76, 5.33, 4.86, 5.62, 6)):
    t = i * math.tau / 6 + .24
    dx, dz = (math.cos(t), math.sin(t)) if i < 6 else (0, 0)
    # A spiral section leaves the dark hollow and the rolled edge visible from above.
    def scroll(u, v):
        angle = u * math.tau * 1.6 + t
        r = .083 + .023 * u
        return (13.5 + (.19 + .2 * v) * dx + r * math.cos(angle), 2.13 + (h - 2.13) * v,
                9.5 + (.19 + .2 * v) * dz - r * math.sin(angle))
    sheet("scroll", scroll, 48, 3, "cream" if i % 3 else "seat", thick=.009)


# 113 includes the swivel chair, lamp, documents and two bound volumes.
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

for i, mat in enumerate(("leather_black", "leather_red")):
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
LAMPS.append(((4.05, 6.17, 7.35), .19, .23))

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
fill("8AA2BC", .42)
bake(a, WINDOW)

# Optional paintings in remaster-work/art/look-textures, upright, without frames:
# escuela_chalkboard.png (3:2) Almost black, faint wiped chalk haze. Lower middle,
# small looping cursive "lba" on the left and a child's stick figure on the right,
# round smiling head with short rays and dots around it. Leave the top half empty.
# escuela_planet.png (8:5) Near-black space, blue planet just right of centre,
# turquoise crescent along its upper right, small ochre land masses. Warm yellow
# suns cropped at upper right and lower left, with soft peach halos.
# escuela_panorama.png (16:5) A close orbital view, deep navy space above a bowed
# green and turquoise horizon. Bright blue-green land at left, a dark central sea,
# broad streaks of white cloud and pale pink highlights sweeping down to the right.
