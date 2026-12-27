"""Miss Bloop's museum, room 15. Run with Blender as for den.py."""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc
import house_kit
from house_kit import (M, P, TEX, Nodes, add, box, frame, glow, lathe, paint,
                       picture_material, rgb, rod, scene, sheet, smooth_profile, solid)
from house_parts import (LAMPS, aim, armchair, bake, bands, bowl, cabinet, candle, chair,
                         dress, fill, floor_lamp, grid, light, moulding, options, quarter,
                         ring, straight, tiles, wall)

WINDOW = (-824, 232, 400, 1544)
a = options()
tau = math.tau
rnd = random.Random(15)


def picture(name, colour):
    file = f"museo_{name}.png"
    return picture_material(name, file) if (TEX / file).is_file() else paint(name, colour)


def glass():
    # Keep the print readable through the lid, with stronger reflections at grazing angles.
    n = Nodes("glass")
    mix = n.new("ShaderNodeMixShader")
    n.put(n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"], (0, .09), (1, .41)), mix.inputs[0])
    n.put(n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    n.put(n.surface(rgb("8CAFB4"), .16, coat=.8), mix.inputs[2])
    return n.done(mix.outputs[0])


def blued_steel():
    n = Nodes("blued_steel")
    p = n.uv(1, 1, "Object")
    clouds = n.noise(p, 1.65, 3, .56, .32)
    colour = n.ramp(clouds, (.29, "14202B"), (.42, "25343F"), (.49, "416277"),
                    (.55, "217C9F"), (.66, "5EA7C1"))
    return n.done(n.surface(colour, .25, n.bump(n.noise(p, 38, 2), .12, .004), metal=.62, coat=.32))


M.update(hood=blued_steel(), glass=glass(), slate=paint("slate", "786861", .85, bump=.5),
         handle=paint("handle", "8FD0DC", .25, coat=.6),
         console=paint("console", "28A6B1", .35, .18, coat=.45),
         steel=paint("steel", "84959A", .34, .68), black=paint("black", "100F16", .68),
         copper=paint("copper", "B86434", .36, .72), wire=paint("wire", "AE2820", .36),
         buff=paint("buff", "D6AB73", .37, coat=.35), card=paint("card", "B08465", .86),
         led=glow("led", "81E7FF", 2), night=glow("night", "544B5D", .34),
         sitter=picture("sitter", "236568"), envoy=house_kit.picture_material("envoy", "museo_envoy.png", .85), monitor=picture("monitor", "38443D"),
         diploma=picture("diploma", "D8C6AC"), board=paint("board", "DAB699", .86, dirt=.09),
         ink=paint("ink", "201D29", .77), label=paint("label", "E4BC91", .81),
         panel=paint("panel", "B2C7CA", .37, .22), cord=paint("cord", "E0EBE8", .38))


def bead(x, y, z, r, mat="brass", flat=1):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    bm.transform(Matrix.Translation(P(x, y, z)) @ Matrix.Diagonal((1, 1, flat, 1)))
    return add("bead", bm, mat, smooth=True)


def trim(name, *coords, mat="brass", b=.009):
    return box(name, *coords, mat, b, carve=False)


# 1-28, 33-44, 60, 127, 172. Each run has its own mitres. A cut starts
# with a vertical return. The paper and the outside stone follow the same arc.
def crown(side, c, start, end, y, left=None, right=None):
    moulding(side, c - .5, straight(start, end, y), left, right)


def cutaway(side, c, lo, hi, y, down=True, up=False, left=None, right=None, head=None):
    path = quarter(lo, y + 4, y) if down else [(lo, y)]
    if up:
        path += [(hi - u, h) for u, h in reversed(quarter(0, y + 4, y))]
    else:
        path.append((hi, y))
    sweep = ([(lo, head or y + 5)] if down else []) + path + ([(hi, y + 5)] if up else [])
    moulding(side, c - .5, sweep, "cap" if down else left, "cap" if up else right)
    return path


def face(side, c, lo, hi, top, base=3, stone=False, holes=()):
    layers = dress("stone", base - 3, 19) if stone else bands(base)
    wall(side, c, lo, hi, layers, top, holes)
    # Back of the cut, facing away from camera.
    wall(side, c - .99, lo, hi, dress("grout", base - .3, 19), top, holes)


def high(side, c, lo, hi, base=3, holes=()):
    wall(side, c, lo, hi, bands(base), holes=holes)
    wall(side, c - .92, lo, hi, dress("grout", base - .25, base + 8), holes=holes)


# Upper study and the door over the first flight.
high("x", 20, 25, 34, 10)
high("z", 25, 20, 29, 10, [(24, 12.9, 26, 17.9)])
crown("x", 20, 24.5, 34.5, 18, 1, -1)
crown("z", 25, 19.5, 29.5, 18, 1, -1)
crown("x", 30, 24.5, 25, 18, -1, "cap")
crown("x", 30, 31, 35, 18, "cap", "cap")
crown("z", 35, 19.5, 20, 18, -1, "cap")
east = cutaway("x", 30, 25, 31, 13, up=True)
front = cutaway("z", 35, 20, 29, 13, up=True)
face("x", 30, 24, 31, [(24, 18), (24.999, 18), *east], 10, True)
face("z", 35, 19, 30, [(19, 18), (19.999, 18), *front, (29.001, 18), (30, 18)], 10, True)

# Stairwell, the gallery and the low return into the office.
for z in (32, 35):
    path = cutaway("z", z, 30, 38.5 if z == 32 else 33.5, 11, right=-1, head=18)
    if z == 32:
        face("z", z, 30, 38, path, 3)
        wall("z", z, 30, 32, dress("upper", 11.01, 15), path)
    else:
        face("z", z, 30, 34, path, 10, True)
    # Keep the timber core behind the continuous pebble face at z=35.
    trim("pier", 29.04, 9.91, z - .96, 29.97, 17.94, z - .04, mat="door")
    trim("spring", 29.96, 14.96, z - .99, 30.015, 17.94, z - .01, mat="wood")
crown("x", 39, 31.5, 37, 11, -1, "cap")
east = cutaway("x", 39, 37, 51.99, 6, right="cap")
face("x", 39, 31, 48, [(31, 11), (36.999, 11), *east], stone=True)
face("x", 39, 48, 52, straight(48, 52, 6))
wall("z", 52, 38, 39, bands(3), straight(38, 39, 6))
crown("x", 34, 34.5, 38.5, 11, -1, 1)
high("x", 34, 34, 39)
high("z", 39, 23, 34)
high("x", 23, 39, 55, holes=[(44.72, 6.1, 47.28, 10)])
crown("z", 39, 22.5, 33.5, 11, 1, 1)
crown("x", 23, 38.5, 55.5, 11, 1, -1)
crown("z", 56, 22.5, 23, 11, -1, "cap")
front = cutaway("z", 56, 23, 38.5, 6, right=-1)
face("z", 56, 22, 38, [(22, 11), (22.999, 11), *front], stone=True)
west = cutaway("x", 39, 55.5, 62, 6, False, True, -1)
face("x", 39, 55, 63, [*west, (62.001, 11), (63, 11)])
crown("x", 39, 62, 63.5, 11, "cap", -1)

# Reception, partition, and the two entrances at floor level.
back = cutaway("z", 49, 38.5, 43, 6, False, True)
face("z", 49, 39, 43, back)
high("z", 49, 43, 63)
crown("z", 49, 43, 63.5, 11, "cap", -1)
for lo, hi in ((50, 55), (57, 62)):
    face("x", 51, lo, hi, cutaway("x", 51, lo, hi, 6, up=True))
for lo, hi in ((49, 50), (62, 63)):
    high("x", 51, lo, hi)
crown("x", 51, 48.5, 50, 11, None, "cap")
crown("x", 51, 55, 57, 11, "cap", "cap")
crown("x", 51, 62, 63.5, 11, "cap", None)
for lo, hi in ((38.5, 39), (50, 51)):
    crown("z", 64, lo, hi, 11, -1 if lo == 38.5 else "cap", "cap")
first = cutaway("z", 64, 39, 50, 6, up=True)
last = cutaway("z", 64, 51, 63.5, 6, right=1)
face("z", 64, 38, 64, [(38, 11), (38.999, 11), *first, (50.001, 11), (50.999, 11), *last], stone=True)
crown("x", 64, 48.5, 49, 11, -1, "cap")
crown("x", 64, 56, 58, 11, "cap", "cap")
first = cutaway("x", 64, 49, 56, 6, up=True)
last = cutaway("x", 64, 58, 63.5, 6, right=1)
face("x", 64, 48, 64, [(48, 11), (48.999, 11), *first, (56.001, 11), (57.999, 11), *last],
     stone=True, holes=[(56, 2.95, 58, 11.1)])
for o in scene.objects:
    if o.name.startswith("wall_stone"):
        o["side"] = 0.0
        o["fade"] = (3.5 * gc.HEIGHT_STRETCH if min(v.co.z for v in o.data.vertices) > 3 else 0.0)

for x, z, y in ((29, 32, 10), (50, 55, 3), (63, 56, 3)):
    for d in (z, z + 2):
        box("jamb", x, y, d - .06, x + 1, y + 8, d + .06, "door", .016, 2)
        box("architrave", x + .96, y - .12, d - .08, x + 1.06, y + 8, d + .08, "wood", .02, 2)
    box("sill", x + .91, y - .26, z, x + 1.05, y + .02, z + 2, "wood")
    # One solid head under the swept crown, spanning both springing points.
    over = 1 if x == 29 else .08
    trim("lintel", x, y + 7.69, z - over, x + 1.035, y + 8.04, z + 2 + over, mat="wood", b=.018)
    trim("head_bead", x + 1.025, y + 7.72, z - over, x + 1.064, y + 7.84, z + 2 + over, mat="door")


# 31, 46, 81, 82. Grey tiles under the furniture, in the doorways and under the book.
def floor(y, rects, dark):
    cells = set()
    for x, z, xx, zz in rects:
        cells.update(grid(x, z, xx, zz))
        box("grout", x, y - .72, z, xx, y - .08, zz, "grout", 0)
    tiles(sorted(cells - dark), y)
    if dark:
        name = f"slate_tiles_{y}"
        tiles(sorted(dark), y, name)
        scene.objects[name].data.materials[0] = M["slate"]


floor(10, [(20, 25, 29, 34), (29, 32, 30, 34)],
      set(grid(20, 26, 21, 29) + [(21, 27)] + grid(20, 31, 21, 34) + grid(29, 32, 30, 34)))
floor(6, [(34, 32, 38, 35)], set())
floor(3, [(34, 38, 38, 39), (23, 39, 38, 55), (38, 52, 39, 55),
          (39, 49, 50, 63), (50, 55, 51, 57), (51, 49, 63, 63), (63, 56, 64, 58)],
      set(grid(23, 40, 24, 43) + grid(23, 50, 24, 53) + grid(29, 46, 32, 49) +
          grid(31, 39, 33, 40) + grid(42, 58, 46, 60) + grid(50, 55, 51, 57) +
          grid(52, 49, 54, 51) + grid(55, 49, 57, 50) + grid(60, 49, 62, 51) +
          grid(54, 53, 57, 56) + grid(63, 56, 64, 58) + [(23, 48), (55, 52), (59, 61)]))

# 97, 98. Two treads per slope brick, depth on the lowered ramp as in house.py.
steps, proxy = [], []
for x, y, z, run, width, turn in ((30, 10, 32, 4, 2, 1), (34, 6, 35, 3, 4, 0)):
    with frame(x, y, z, turn, width, run):
        for k in range(2 * run):
            h, d = -.25 - k * .5, k * .5
            steps.append(box("tread", .01, h - .28, d, width - .01, h, d + .54, "wood", .025, 0))
            steps.append(box("riser", .01, h - .62, d, width - .01, h - .25, d + .49, "door", 0, 0))
        slope = [(0, -.45), (run, -run - .45), (run, -run - 1), (0, -1)]
        proxy.append(solid("slope", [(0, h, d) for d, h in slope], [(width, h, d) for d, h in slope], "grout", bevel=0))

# 123, 88. Raised sash, and four dark panes behind the tied curtains.
for x in (24, 25.89):
    box("sash_stile", x, 12.88, 24.05, x + .11, 17.93, 25.04, "door")
for y in (12.9, 15.65, 17.74):
    box("sash_rail", 24, y, 24.12 if y < 14 else 24.82, 26, y + .17, 25.08, "wood")
box("sash", 24.08, 15.75, 24.88, 25.92, 17.81, 24.94, "sky", 0)
trim("catch", 24.91, 15.78, 25.05, 25.09, 15.9, 25.11)
box("night", 22.72, 6, 44.65, 22.74, 10.1, 47.35, "night", 0)
for z in (44.72, 46, 47.28):
    box("stile", 22.71, 6.05, z - .06, 23.06, 10.04, z + .06, "door")
for y in (6.1, 8, 9.94):
    box("rail", 22.71, y - .1, 44.66, 23.12, y + .1, 47.34, "door")
rod("curtain_rod", (23.19, 10.32, 44.38), (23.19, 10.32, 47.62), .028, "iron")
for s in (-1, 1):
    bead(23.19, 10.32, 46 + s * 1.64, .074, "iron")
    for k in range(6):
        ring("loop", (23.19, 10.32, 46 + s * (.12 + k * .255)), .064, .013, "iron", (math.pi / 2, 0, 0))

    def fold(u, v):
        t = min(1, v / .63) ** 1.35
        spread = max(0, (v - .63) / .37) ** .55
        d = .04 + 1.01 * t - .22 * spread + u * (1.42 - 1.04 * t + .28 * spread)
        wave = math.sin(6 * tau * u + .5 * v * s) + .23 * math.sin(13 * tau * u - 3 * v)
        return 23.2 + (.08 - .04 * t) * wave, 10.31 - 6.17 * v + .04 * wave, 46 + s * d

    sheet("curtain", fold, 105, 54, "curtain", 1.5, 3, .012)
    sheet("tie", lambda u, v: (23.26 + .08 * math.sin(math.pi * u), 6.51 - .25 * v - .11 * u,
                                46 + s * (.99 + .51 * u)), 20, 3, "teal", thick=.025)


# Pictures read from left to right in their own local frame.
def framed(x, y, z, w, h, mat, turn=0, finish="gold", balls=False):
    with frame(x, y, z, turn, w):
        wide = mat == "envoy"                   # a broad double moulding with the whole picture inside it
        rim = .105 if balls else .30 if wide else .18
        inner = rim - .03 if wide else .06
        box("back", 0, 0, 0, w, h, .065, "door", .01)
        sheet("canvas", lambda u, v: (inner + u * (w - 2 * inner), 2 * inner + v * (h - 4 * inner), .095),
              1, 1, mat, thick=0)
        for t, b, d in ((0, rim, .12), (.018, .035, .16), *(((.16, .03, .15),) if wide else ()), (rim - .035, .045, .15)):
            for p in (t, w - t - b):
                trim("stile", p, 2 * t, .062, p + b, h - 2 * t, d, mat=finish)
            for q in (2 * t, h - 2 * (t + b)):
                trim("rail", t + b, q, .062, w - t - b, q + 2 * b, d, mat=finish)
        if balls:
            for p in (.04, w - .04):
                for q in (.08, h - .08):
                    bead(p, q, .13, .15)


framed(23, 6.14, 40.69, 1.62, 3.78, "sitter", 1)             # 62
framed(31.19, 6.17, 39, 1.62, 3.57, "envoy")               # 101
framed(20, 13.93, 26.45, 2.1, 3.25, "monitor", 1, "console")  # 152
for x, z in ((34.27, 32), (55.27, 49)):                       # 132
    framed(x, 6.58, z, 1.46, 2.86, "diploma", finish="arm", balls=True)

# 30, 48, 56, 58, 59, 79, 80, 86, 87, 90, 92.
for x, z in ((23, 54), (58, 49), (57, 62)):
    floor_lamp(x, 3, z)
for x, z in ((51, 49), (39, 62), (51, 62)):
    c = x + .5, z + .5
    lathe("sconce", c, [(.295, 9.8), (.205, 11)], "shade", repeat=4)
    lathe("cup", c, smooth_profile([(0, 9.15), (.08, 9.2), (.05, 9.35), (.12, 9.76), (.31, 9.8), (.3, 9.85)]), "brass")
    for length, r in ((.52, .035), (.07, .17), (.12, .09)):
        rod("bracket", (x, 9.22, z + .5), (x + length, 9.22, z + .5), r, "brass")
    LAMPS.append(((x + .5, 10.4, z + .5), .45, .06))
for x, z in ((31, 39), (56, 49), (23, 40), (23, 42)):
    candle(x, 6, z)
for x, y, z in ((20, 10, 31), (23, 3, 40)):
    cabinet(x, y, z, 1, 3)
for x, z in ((31, 39), (55, 49)):
    cabinet(x, 3, z, 0, 2)
for x, y, z in ((20.5, 13, 31.5), (32.5, 6, 39.5), (56.5, 6, 55.5)):
    bowl(x, y, z, .34, .27)
chair(23, 3, 48, 1)
for x, z, turn in ((52, 49, 0), (60, 49, 0), (54, 61, 2), (59, 61, 2), (27, 27, 3)):
    armchair(x, 10 if x == 27 else 3, z, turn)
for x in (55.13, 55.87):
    for z in (52.13, 52.87):
        box("leg", x - .055, 3, z - .055, x + .055, 4.53, z + .055, "wood")
box("stool", 55.05, 4.26, 52.05, 55.95, 4.6, 52.95, "wood")
box("seat", 55.03, 4.56, 52.03, 55.97, 4.92, 52.97, "teal", .08, carve=False)


# 52. Splayed legs and four triangles of veneer with alternating grain.
for x, z in ((29, 46), (54, 53)):
    with frame(x, 3, z):
        corners = [(.1, .1), (2.9, .1), (2.9, 2.9), (.1, 2.9)]
        for k, (p, q) in enumerate(corners):
            def square(d, r, h):
                cx, cz = 1.5 + (p - 1.5) * d, 1.5 + (q - 1.5) * d
                return [(cx + i * r, h, cz + j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            solid("leg", square(.67, .1, 0), square(.8, .2, 2.49), "wood", 2)
            tri = [(p, q), corners[(k + 1) % 4], (1.5, 1.5)]
            solid("veneer", [(i, 2.84, j) for i, j in tri], [(i, 3, j) for i, j in tri],
                  "wood", 1 - k % 2, .006, carve=False)
        box("apron", .25, 2.13, .25, 2.75, 2.54, 2.75, "door")
        box("edge", .06, 2.49, .06, 2.94, 2.88, 2.94, "arm", .04)
        trim("inlay", .055, 2.67, .055, 2.945, 2.72, 2.945, mat="gold")

# 29. A footed blue bowl, arching leaves and tight spirals of overlapping petals.
lathe("vase", (30.5, 47.5), smooth_profile([(0, 6), (.32, 6.03), (.34, 6.12), (.14, 6.34),
      (.19, 6.52), (.48, 6.88), (.56, 7.24), (.52, 7.26), (.4, 6.98), (0, 6.8)]), "glaze")
ring("lip", (30.5, 7.24, 47.5), .54, .02, "steel")
for k in range(32):
    t = k * 2.4
    dx, dz = math.cos(t), math.sin(t)
    h = rnd.uniform(.44, 1.06)

    def leaf(u, v):
        w = (v - .5) * .27 * math.sin(math.pi * u)
        return (30.5 + dx * .7 * u - dz * w, 7 + h * u + .43 * math.sin(math.pi * u) - abs(w),
                47.5 + dz * .7 * u + dx * w)
    sheet("leaf", leaf, 10, 4, "leaves", thick=.006)
for k in range(11):
    t, r = k * 2.4, .55 * math.sqrt(k / 10)
    x, z = 30.5 + r * math.cos(t), 47.5 + r * math.sin(t)
    y = 8.27 - r * 1.15 + rnd.uniform(-.13, .13)
    rod("stem", (30.5, 6.86, 47.5), (x, y, z), .018, "leaves")
    bead(x, y, z, .068, "heart")
    for j in range(12):
        def petal(u, v):
            angle = j * 2.4 + (v - .5) * 2.25 + t + .3 * u
            d = .027 + (.044 + .011 * j) * u
            return (x + d * math.cos(angle), y - .11 + u * (.34 - .011 * j) + .05 * math.sin(math.pi * v)
                    - .11 * (v - .5) ** 2, z + d * math.sin(angle))
        sheet("rose", petal, 4, 8, "petal", thick=.005)


# 120, 128, 129. Sloping vitrines. Local +z is the low, labelled edge.
def showcase(x, z, turn, book=False):
    with frame(x, 3, z, turn, 3, 1):
        for p in (.065, 2.935):
            for d in (.06, .94):
                rod("leg", (p, 0, d), (p, 2.45, d), .038, "brass")
                rod("shoe", (p, 0, d), (p, .16, d), .052, "door")
                rod("corner", (p, 2.35, d), (p, 4 - d, d), .026, "brass")
            rod("end", (p, 3.94, .06), (p, 3.06, .94), .03, "brass")
            sheet("end_glass", lambda u, v: (p, 2.4 + v * (1.54 - .88 * u), .06 + .88 * u),
                  1, 1, "glass", thick=0)
        box("tray", .04, 2.15, .035, 2.96, 2.45, .965, "door", .018)
        for d in (.06, .94):
            for h in (2.39, 4 - d):
                rod("rail", (.04, h, d), (2.96, h, d), .031, "brass")
            sheet("pane", lambda u, v: (.06 + 2.88 * u, 2.4 + (1.6 - d) * v, d), 1, 1, "glass", thick=0)
        sheet("lid", lambda u, v: (.06 + 2.88 * u, 3.94 - .88 * v, .06 + .88 * v), 1, 1, "glass", thick=0)
        for p in (.37, 2.63):
            rod("hinge", (p - .1, 3.94, .06), (p + .1, 3.94, .06), .049, "copper")
        trim("label", 1.2, 2.35, .95, 1.8, 2.74, .99, mat="gold")
        for p in (1.25, 1.75):
            bead(p, 2.55, .996, .022, "iron")
        for k in range(7):
            trim("type", 1.32 + .05 * k, 2.5, .99, 1.344 + .05 * k, 2.59 + .03 * (k % 3), 1, mat="door", b=0)
        for h, mat in ((3.25, "door"), (3.3, "leather_blue" if book else "teal")):
            sheet("lining", lambda u, v: (.1 + 2.8 * u, h - .72 * v, .1 + .8 * v), 1, 1, mat, thick=.03)
        if book:
            for s in (-1, 1):
                def page(u, v):
                    return (1.5 + s * (.015 + .72 * u), 2.72 + .68 * v + .15 * math.sin(math.pi * u ** .6),
                            .87 - .74 * v)
                o = sheet("folio", page, 24, 4, "page", thick=.06)
                for loop in o.data.uv_layers.active.data:
                    loop.uv.x = .5 + s * loop.uv.x * .5
        else:
            for k, mat in enumerate(("leather_blue", "linen", "leather_tan")):
                sheet("mount", lambda u, v: (.22 + .88 * k + .72 * u, 3.25 - .52 * v, .19 + .58 * v),
                      1, 1, mat, thick=.018)


showcase(23, 50, 1, True)
for x in (26, 32):
    showcase(x, 54, 2)
for z in (43, 48):
    showcase(37, z, 3)

# 121, 122. The black wells face up. The space between them belongs to actor 10.
c = (28, 40)
lathe("base", c, [(.87, 3), (.97, 3.07), (.99, 3.2), (.99, 3.94), (.96, 4), (.9, 3.98), (.89, 3.8)], "steel")
lathe("well", c, [(.92, 3.95), (0, 3.95)], "black")
lathe("hood", c, [(0, 10), (.94, 10), (1, 10.1), (1, 10.48), (.95, 10.85), (.77, 11.32),
                   (.47, 11.74), (.39, 11.76)], "hood")
lathe("opening", c, [(.392, 11.76), (.365, 11.35), (0, 11.35)], "black")
for h, r in ((3.1, .99), (3.98, .97), (10.08, .998), (10.49, 1)):
    ring("hoop", (28, h, 40), r, .021, "copper")
trim("plaque", 27.72, 3.22, 40.955, 28.28, 3.84, 41.02, mat="gold")
for k in range(6):
    trim("stamp", 27.81 + k * .06, 3.45, 41.02, 27.84 + k * .06, 3.62 + .04 * (k % 2), 41.03, mat="door", b=0)


def cables(x, y, z, turn):
    with frame(x, y, z, turn):
        for h, mat in ((.24, "wire"), (.59, "cord")):
            for d in (0, 1):
                rod("socket", (.35, h, d - .055), (.35, h, d + .055), .093, "iron")
                end = .13 if d == 0 else .87
                rod("plug", (.35, h, d), (.35, h, end), .061, "cord" if d == 0 else "iron")
                rod("ferrule", (.35, h, end - .018), (.35, h, end + .018), .066, "brass")
            def cable(u, v):
                t = u * tau
                return (.35 + .31 * math.sin(math.pi * v) ** 2 + .042 * math.cos(t),
                        h + .084 * math.sin(t) - .14 * math.sin(math.pi * v) + .045 * math.sin(3 * tau * v), .13 + .74 * v)
            sheet("cable", cable, 12, 32, mat, thick=0)


trim("outlet", 20, 10.04, 29.82, 20.45, 10.81, 29.99, mat="iron")
cables(20, 10, 29, 0)    # 139
cables(29, 3, 39, 1)     # 140


# 137, 174. Two banks of louvres flank the paper feed.
box("machine", 20.05, 10, 26.03, 20.95, 11.93, 28.97, "console", .045)
trim("service_panel", 20.945, 10.17, 27.1, 20.98, 11.8, 27.9, mat="console")
for z in (27.17, 27.83):
    for y in (10.29, 11.68):
        bead(20.984, y, z, .028, "panel")
trim("handle", 20.98, 11.38, 27.34, 21.035, 11.48, 27.66, mat="steel")
for z in (26.08, 28.08):
    trim("grille", 20.943, 10.11, z, 20.98, 11.85, z + .84, mat="panel")
    for k in range(7):
        y = 10.55 + k * .18
        trim("vent", 20.976, y, z + .09, 20.997, y + .09, z + .75, mat="iron")
        trim("louvre", 20.99, y + .085, z + .075, 21.023, y + .12, z + .765, mat="panel")
box("feed", 20.04, 11.76, 27.01, 20.88, 12.97, 27.99, "console", .04)
for d in (0, .87):
    rod("roller", (20.1 + d, 13.77 - d, 27.04), (20.1 + d, 13.77 - d, 27.96), .087, "console")
sheet("board", lambda u, v: (20.08 + v, 13.68 - v, 27.03 + .94 * u), 1, 1, "console", thick=.08)
sheet("drawing", lambda u, v: (21.03 - .86 * v, 12.82 + .86 * v + .07 * math.sin(math.pi * v),
                                27.88 - .76 * u), 4, 20, "letter", thick=.008)


def swivel(x, y, z, turn):
    with frame(x, y, z, turn):
        lathe("column", (.5, .5), [(.14, .14), (.13, .32), (.065, .42), (.065, 1.43), (.18, 1.59)], "iron")
        for i in range(5):
            t = i * tau / 5
            p, q = .5 + .395 * math.cos(t), .5 + .395 * math.sin(t)
            rod("spoke", (.5, .38, .5), (p, .2, q), .046, "iron")
            bead(p, .13, q, .072, "iron")
        lathe("seat", (.5, .5), smooth_profile([(0, 1.47), (.35, 1.52), (.46, 1.71), (.42, 1.94),
                                              (.28, 2), (0, 1.94)]), "buff")
        ring("piping", (.5, 1.72, .5), .46, .014, "cream")
        rod("support", (.5, 1.56, .5), (.5, 1.6, .045), .055, "iron")
        rod("support", (.5, 1.6, .045), (.5, 2.92, .045), .054, "iron")
        box("backrest", .11, 2.41, .07, .89, 3.28, .34, "buff", .12, carve=False)
        bead(.5, 2.87, .04, .084, "iron")


swivel(21, 10, 27, 3)     # 138
swivel(43.5, 3, 59, 2)


def stack(x, y, z, turn, w):
    with frame(x, y, z, turn, w, .72):
        for k, mat in enumerate(("leather_black", "leather_red", "leather_black")):
            h, d = k * .49, .03 + rnd.random() * .05
            for b in (h, h + .42):
                trim("cover", 0, b, d, w, b + .06, d + .62, mat=mat)
            trim("paper", .025, h + .06, d + .03, w - .025, h + .42, d + .58, mat="cream")
            trim("spine", 0, h, d + .56, w, h + .48, d + .65, mat=mat, b=.025)
            for u in (.14, .8):
                trim("band", w * u, h, d + .61, w * u + .027, h + .48, d + .66, mat="gold")


stack(20.13, 13, 32.07, 0, .83)   # 69
stack(42.26, 6, 58.35, 1, .77)

# 113. Twin pedestals, inset drawers, drop handles, lamp and letter.
for x in (42.09, 44.91):
    box("pedestal", x, 3.1, 58.12, x + 1, 5.79, 59.86, "wood", .025, 2)
    box("plinth", x - .03, 3, 58.1, x + 1.03, 3.22, 59.92, "door")
    for k in range(3):
        h = 3.26 + k * .81
        box("drawer", x + .048, h, 59.83, x + .952, h + .76, 59.94, "wood", .018)
        trim("panel", x + .11, h + .09, 59.93, x + .89, h + .67, 59.963, mat="arm")
        for p in (x + .39, x + .61):
            bead(p, h + .48, 59.99, .038)
        ring("pull", (x + .5, h + .48, 60), .11, .018, "brass", (-math.pi / 2, 0, 0), .5)
box("modesty", 43, 3.71, 58.14, 45, 5.85, 58.23, "door")
box("desk", 42.015, 5.69, 58.015, 45.985, 6, 59.985, "wood", .056)
sheet("letter", lambda u, v: (43.22 + 1.48 * u - .07 * v, 6.025 + .024 * math.sin(7 * u),
                               59.64 - 1.17 * v - .05 * u), 20, 3, "letter", thick=.008)
lathe("lamp_base", (45.04, 58.61), smooth_profile([(0, 6), (.28, 6.02), (.25, 6.14), (.12, 6.26), (0, 6.28)]), "glaze")
for p, q in (((45.04, 6.2, 58.61), (45.14, 7.3, 58.33)), ((45.14, 7.3, 58.33), (44.24, 7.9, 58.44))):
    for d in (-.045, .045):
        rod("link", (p[0], p[1], p[2] + d), (q[0], q[1], q[2] + d), .018, "iron")
    bead(*q, .074, "iron")
lathe("shade", (44.24, 58.44), smooth_profile([(.33, 7.48), (.29, 7.62), (.14, 7.86), (0, 7.89)]), "glaze")
bead(44.24, 7.52, 58.44, .093, "flame")
LAMPS.append(((44.24, 7.31, 58.44), .19, .095))

# 112, 118, 124. Shipping stack, tube of rolled sheets and flat portfolios.
for x, y, z in ((42, 3, 49), (42, 5, 49), (43, 3, 49), (43, 5, 49), (43, 7, 49), (44, 3, 49), (39, 3, 57)):
    with frame(x, y, z):
        trim("carton", .023, 0, .025, .977, 1.91, .975, mat="card", b=.016)
        trim("fold", .031, 1.9, .032, .969, 1.95, .968, mat="door")
        for d in (.024, .517):
            trim("flap", .023, 1.94, d, .977, 1.996, d + .459, mat="card")
        trim("tape", .393, 1.996, .02, .557, 2.003, .98, mat="tape", b=0)
        trim("tape_end", .393, 1.71, .975, .557, 2.002, .981, mat="tape", b=0)
        # Reverse-printed handling symbols, repeated on the exposed end.
        for end in (False, True):
            def mark(points, offset, mat):
                def at(u, v, d):
                    p = offset + u
                    return (d, 1.04 + v, 1 - p) if end else (p, 1.04 + v, d)
                sheet_at = .984 if mat == "ink" else .988
                solid("stamp", [(at(u, v, sheet_at)) for u, v in points],
                      [at(u, v, sheet_at + .002) for u, v in points], mat, bevel=0)

            for i, symbol in enumerate((
                    [(.04, .47), (.12, .55), (.20, .47), (.20, .10), (.04, .10)],
                    [(.025, .30), (.12, .54), (.215, .30), (.15, .30), (.15, .09), (.09, .09), (.09, .30)],
                    [(.035, .51), (.205, .51), (.185, .3), (.14, .24), (.14, .13), (.19, .13),
                     (.19, .08), (.05, .08), (.05, .13), (.10, .13), (.10, .24), (.055, .3)])):
                offset = .088 + i * .279
                mark([(0, 0), (.248, 0), (.248, .62), (0, .62)], offset, "ink")
                mark(symbol, offset, "label")
lathe("tube", (39.5, 49.5), [(.33, 3), (.38, 3.16), (.42, 4.68), (.39, 4.7), (.32, 3.3)], "arm")
for h, r in ((3.14, .38), (4.65, .42)):
    ring("binding", (39.5, h, 49.5), r, .024, "brass")
for k in range(8):
    t, r = k * tau / 7, .27 if k < 7 else 0
    h = rnd.uniform(5.47, 6.92)

    def roll(u, v):
        d, w = r * (.6 + .83 * v), .067 + .036 * u
        return (39.5 + d * math.cos(t) + w * math.cos(u * tau * 2.3), 3.2 + v * (h - 3.2),
                49.5 + d * math.sin(t) + w * math.sin(u * tau * 2.3))
    sheet("roll", roll, 48, 2, "cream", thick=.008)


# 124. Flat boards, with the lettering in the very same inclined plane.
def portfolio(x, z, width, height, lean):
    def at(u, v, depth):
        return x - lean * v / height + depth, 3.02 + v, z + width - u

    def slab(name, points, depth, thickness, mat):
        solid(name, [at(u, v, depth) for u, v in points],
              [at(u, v, depth + thickness) for u, v in points], mat, bevel=0)

    slab("board", [(0, 0), (width, 0), (width, height), (0, height)], -.046, .046, "board")
    for v in (height - .3, height - .21):
        slab("rule", [(.04, v), (width - .04, v), (width - .04, v + .027), (.04, v + .027)],
             .001, .002, "leather_tan")

    for i, letter in enumerate("BLOOP"):
        def ink(points):
            slab("BLOOP", [(.115 + (i + u) * (width - .21) / 5, .12 + .59 * v)
                           for u, v in points], .003, .003, "ink")

        def stroke(u, v, r, h):
            ink([(u, v), (r, v), (r, h), (u, h)])

        if letter != "O":
            stroke(.08, 0, .32, 1)
        if letter == "L":
            stroke(.32, 0, .87, .18)
        if letter == "O":
            # Two half rings leave the counter open.
            for s in (-1, 1):
                ink([(.47 + s * r * math.cos(j * math.pi / 16),
                      .5 + h * math.sin(j * math.pi / 16))
                     for r, h, arc in ((.42, .5, range(-8, 9)), (.164, .333, range(8, -9, -1)))
                     for j in arc])
        if letter in "BP":
            for mid in ((.267, .733) if letter == "B" else (.702,)):
                ink([(.32 + r * math.cos(j * math.pi / 16), mid + h * math.sin(j * math.pi / 16))
                     for r, h, arc in ((.56, min(mid, 1 - mid), range(-8, 9)),
                                       (.295, .113, range(8, -9, -1))) for j in arc])


portfolio(39.58, 58.36, 1.6, 3.93, .53)
portfolio(39.94, 58.04, 1.57, 3.54, .62)

# 125, 130. Small freestanding arrow signs and recessed dial panel.
for x, z in ((39, 51), (51, 54)):
    for p in (x + .17, x + .83):
        lathe("foot", (p, z + .5), smooth_profile([(0, 3), (.18, 3.04), (.14, 3.15), (.035, 3.28), (.026, 5.21)]), "brass", 28)
        bead(p, 5.23, z + .5, .06)
    for h in (4.35, 5.14):
        rod("rail", (x + .17, h, z + .5), (x + .83, h, z + .5), .021, "brass")
    outline = [(.21, 4.76), (.42, 5.03), (.42, 4.86), (.76, 4.86), (.76, 4.67), (.42, 4.67), (.42, 4.51)]
    solid("arrow", [(x + p, h, z + .48) for p, h in outline], [(x + p, h, z + .53) for p, h in outline], "buff", bevel=.008)


def safe_shut():
    """130. The panel with its dial and keys."""
    box("control", 46.27, 6.1, 49, 47.74, 8.86, 49.08, "iron")
    trim("faceplate", 46.33, 6.22, 49.075, 47.68, 8.74, 49.1, mat="trim")
    rod("dial", (46.66, 7.99, 49.08), (46.66, 7.99, 49.16), .164, "steel")
    rod("lever", (46.66, 7.99, 49.18), (46.91, 6.85, 49.21), .053, "iron")
    for i in range(3):
        for j in range(4):
            x, y = 47.08 + .17 * i, 7.08 + .35 * j
            trim("keycap", x, y, 49.1, x + .113, y + .26, 49.14, mat="steel")
    for x in (47.16, 47.49):
        bead(x, 6.6, 49.15, .076, "led")


def safe_open():
    """131. The same safe with its door swung back on the wall: shelves, a blue folder, rolls of coins."""
    x0, x1, y0, y1 = 46.27, 47.62, 6.1, 8.86
    box("back", x0, y0, 49, x1, y1, 49.03, "iron", 0)
    for a0, b0, a1, b1 in ((x0, y0, x1, y0 + .16), (x0, y1 - .16, x1, y1), (x0, y0, x0 + .1, y1), (x1 - .1, y0, x1, y1)):
        box("frame", a0, b0, 49, a1, b1, 49.3, "steel", .012, carve=False)
    for y in (6.95, 7.75):
        box("shelf", x0 + .1, y, 49.02, x1 - .1, y + .07, 49.26, "steel", .006, carve=False)
    box("folder", 47.0, 7.02, 49.05, 47.5, 7.52, 49.2, "console", .01, carve=False)
    box("papers", 46.62, 7.82, 49.05, 47.3, 8.3, 49.16, "buff", .01, carve=False)
    box("ingot", 47.12, 7.82, 49.16, 47.34, 8.08, 49.25, "gold", .02, carve=False)
    for k in range(3):
        x = 46.5 + .34 * k
        rod("roll", (x, 6.48, 49.16), (x + .25, 6.48, 49.16), .105, "gold")
        rod("wrapper", (x + .25, 6.48, 49.16), (x + .33, 6.48, 49.16), .1, "iron")
    box("door", 47.66, y0, 49, 48.98, y1, 49.07, "steel", .012, carve=False)
    box("lining", 47.74, y0 + .14, 49.06, 48.9, y1 - .14, 49.095, "iron", .01, carve=False)
    for x in (47.78, 48.84):
        for y in (y0 + .2, y1 - .2):
            bead(x, y, 49.11, .042, "steel")
    for y in (6.5, 8.4):
        rod("hinge", (47.64, y - .14, 49.09), (47.64, y + .14, 49.09), .035, "steel")


safe_open() if a.grm == 0 else safe_shut()

# 134, 135. Ink pot and crank-operated counter.
lathe("ink", (56.5, 53.5), smooth_profile([(0, 6), (.17, 6.04), (.19, 6.23), (.11, 6.37),
      (.125, 6.53), (.09, 6.54), (.08, 6.39), (0, 6.38)]), "console", 36)
lathe("ink_surface", (56.5, 53.5), [(.095, 6.44), (0, 6.44)], "black", 24)
box("counter", 55.04, 6.04, 54.08, 55.96, 7.76, 54.92, "buff", .13, carve=False)
trim("base", 55.03, 6, 54.06, 55.97, 6.13, 54.94, mat="iron")
trim("badge", 55.48, 6.2, 54.918, 55.83, 6.57, 54.935, mat="console")
for k in range(3):
    x = 55.14 + k * .16
    rod("drum", (x, 7.5, 54.6), (x + .107, 7.5, 54.6), .193, "iron")
    for d in (-.08, 0, .08):
        trim("tick", x + .024, 7.86 - abs(d), 54.59 + d, x + .082, 7.9 - abs(d), 54.61 + d, mat="cream", b=0)
bead(55.76, 7.76, 54.53, .072, "wire")
rod("hub", (55.9, 7.27, 54.45), (56.07, 7.27, 54.45), .131, "iron")
rod("crank", (56.07, 7.27, 54.45), (56.07, 6.48, 54.16), .047, "brass")
rod("handle", (56.07, 6.48, 54.16), (56.32, 6.48, 54.16), .059, "iron")

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
for at, target in (((25, 15.6, 25.3), (25, 10, 29)), ((23.4, 8, 46), (27, 3, 46))):
    moon = light("AREA", "window_light", at, "8FC2E0", 14, size=2, size_y=1.6, shape="RECTANGLE")
    aim(moon, target)
    moon.visible_camera = False
study = light("AREA", "study_fill", (23.3, 16.8, 29.6), "D9F0FF", 62, size=3.8)
aim(study, (20.6, 11.6, 27.8))
study.visible_camera = False
fill("8AA2BC", .483)


def door_leaf():
    # Both openings share this leaf. Soften the shadow of the first lintel.
    key.data.angle = math.radians(65)
    M["frost"] = paint("frost", "B7D5DB", .29, coat=.35, dirt=.12)
    with frame(50.39, 3, 55):
        box("panel", 0, 0, 0, .11, 3.67, 2, "door", .012, 1)
        box("glass", .01, 3.6, .08, .08, 7.77, 1.92, "frost", .006, carve=False)
        for z in (0, 1.86):
            box("stile", 0, 0, z, .16, 7.86, z + .14, "wood", .012, 2)
        for y, h in ((0, .56), (3.4, .3), (7.66, .2)):
            box("rail", 0, y, .14, .16, y + h, 1.86, "wood", .012, 1)
        for z in (.17, 1.77):
            box("bead", .1, .61, z, .155, 3.35, z + .06, "arm", .014)
        for y in (.61, 3.23):
            box("bead", .1, y, .23, .155, y + .12, 1.77, "arm", .014)
        box("mullion", .06, 3.7, .97, .14, 7.66, 1.03, "door", .009)
        for y in (4.96, 6.28):
            box("bar", .06, y, .14, .135, y + .12, 1.86, "door", .009)
    return (25856, 768, 28160), (-163, 1098, -103, 1249)


def caretaker():
    M["caretaker"] = picture("caretaker", "54939C")
    # Stand clear of the hidden switchboard. The opening is 1.02 by 1.36 bricks.
    with frame(46.45, 6.7, 49.27):
        box("back", 0, 0, 0, 1.5, 3.44, .06, "door", .01)
        sheet("portrait", lambda u, v: (.24 + 1.02*u, .36 + 2.72*v, .095),
              1, 1, "caretaker", thick=0)
        for t, w, d in ((0, .24, .12), (.025, .04, .16), (.19, .05, .15)):
            for x in (t, 1.5 - t - w):
                trim("stile", x, 1.5*t, .055, x+w, 3.44-1.5*t, d, mat="gold")
            for y in (1.5*t, 3.44 - 1.5*(t+w)):
                trim("rail", t+w, y, .055, 1.5-t-w, y+1.5*w, d, mat="gold")
    return (23552, 1536, 25057), (-75, 992, -27, 1072)


def console_top(button, used=False):
    """A sunken tray that falls towards the louvres on the +x face. Used: the button down, the lever thrown."""
    with frame(20.04, 11.92, 28 if button else 26):
        def slope(x):
            return 1.4 - .72*x

        def end(z, floor):
            # The feed conceals the triangular side below the lever.
            low = 0 if button else 1.19
            return [(0, low, z), (.98, 0, z), (.98, slope(.98) - floor, z), (0, slope(0) - floor, z)]
        solid("tray", end(.02, .42), end(.98, .42), "console", bevel=.01, carve=False)
        for z in (.01, .9):
            solid("lip", end(z, 0), end(z+.09, 0), "console", bevel=.014, carve=False)
        box("back", 0, 1, .06, .09, slope(.045), .94, "console", .014, carve=False)
        box("front", .89, .1, .06, .98, slope(.935), .94, "console", .014, carve=False)
        trim("grille", .97, .04, .08, 1, .5, .92, mat="panel")
        trim("vent", .999, .18, .17, 1.01, .31, .83, mat="iron")

        def plate(u, v):
            x = .09 + .8*u
            return x, slope(x) - .4, .9 - .8*v
        sheet("plate", plate, 1, 1, "panel", thick=.012)
        if button:
            drop = .24 if used else 0
            lathe("socket", (.48, .5), smooth_profile([(.17, .6), (.17, .78), (.13, .84), (.13, 1.3-drop)]), "iron")
            lathe("button", (.48, .5), smooth_profile([(0, 1.24-drop), (.2, 1.24-drop), (.29, 1.33-drop), (.3, 1.45-drop),
                                                       (.22, 1.58-drop), (0, 1.62-drop)]), "wire")
        else:
            # A knife switch: a black yoke hinged in two slots, with one grip in the middle.
            for z in (.24, .76):
                rod("slot", (.2, slope(.2)-.385, z), (.8, slope(.8)-.385, z), .022, "black")
                box("hinge", .42, slope(.48)-.42, z-.04, .54, slope(.48)-.26, z+.04, "iron", .01, carve=False)
            pivot = (.48, slope(.48)-.32)
            reach = (.3, -.13) if used else (-.2, .36)
            bar = (pivot[0]+reach[0]*.72, pivot[1]+reach[1]*.72)
            tip = (pivot[0]+reach[0]*1.5, pivot[1]+reach[1]*1.5 + (.1 if used else .22))
            for z in (.24, .76):
                rod("arm", (*pivot, z), (*bar, z), .036, "black")
            rod("yoke", (*bar, .21), (*bar, .79), .036, "black")
            rod("shank", (*bar, .5), (*tip, .5), .05, "steel")
            middle = tuple((p+q)/2 for p, q in zip(bar, tip))
            rod("grip", (*middle, .5), (*tip, .5), .072, "handle")
            bead(*tip, .5, .1, "handle")
    if button:
        return (10726, 3343, 14817), (-219, 372, -163, 424)
    return (10496, 3215, 13537), (-171, 348, -115, 400)


def footage():
    """What the monitor of the study shows: the hall and the case with the tunic, through a camera under the ceiling."""
    M["tube"], M["tunic"] = glow("tube", "2FA7B5", .55), paint("tunic", "1E6FB8", .7)
    M["gold_mark"] = glow("gold_mark", "E8B040", .6)
    for k in range(24):
        t = k*tau/24
        rod("tube", (28+.86*math.cos(t), 4, 40+.86*math.sin(t)), (28+.86*math.cos(t), 10, 40+.86*math.sin(t)), .012, "tube")
    lathe("tunic", (28, 40), smooth_profile([(.5, 4.6), (.44, 6), (.36, 7.4), (.42, 8.3), (.2, 8.8), (.13, 8.9)]), "tunic", 32)
    for s in (-1, 1):
        rod("sleeve", (28+.3*s, 8.2, 40+.3*s*-1), (28+.52*s, 6.3, 40-.52*s), .12, "tunic")
    bead(28.3, 7.6, 40.3, .09, "gold_mark")
    lamp = bpy.data.objects.new("tube_light", bpy.data.lights.new("tube_light", "POINT"))
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 60, (.4, .9, 1), .3
    lamp.location = P(29.4, 8, 41.4)
    scene.collection.objects.link(lamp)
    eye, target = P(33.2, 12, 48.4), P(28.6, 4.5, 41.2)
    camera = bpy.data.objects.new("cctv", bpy.data.cameras.new("cctv"))
    camera.data.lens, camera.location = 30, eye
    camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    for o in proxy:
        o.hide_render = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    r, scene.camera = scene.render, camera
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 1200, 900, 100
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", a.samples, True
    scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 1.2
    r.image_settings.file_format, r.filepath = "PNG", str(a.out / "museo_monitor.png")
    bpy.ops.render.render(write_still=True)


if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
elif a.sprite == 152:     # not a sprite: the painting of block 152
    footage()
else:
    room = set(scene.objects)
    at, window = {120: door_leaf, 121: caretaker, 122: lambda: console_top(False),
                  123: lambda: console_top(False, True), 231: lambda: console_top(True),
                  232: lambda: console_top(True, True)}[a.sprite]()
    for o in room:
        o.visible_camera = False
        # The leaf serves two doorways: without the walls' shade its rim is not black.
        if a.sprite == 120 and o.type != "LIGHT":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, no frames or hardware.
# museo_sitter.png 4:5 (62) - Twinsen as the Mona Lisa: blue tunic, medallion, folded hands, dark green
# landscape and ochre sky.
# museo_caretaker.png 3:4 (sprite 121) - an armed Groboclone. museo_envoy.png 9:10 (101), Sendell: the same painting as in Twinsen's house (house.py, sprite 101).
# museo_monitor.png 4:3 (152) - not painted: this script's own view of the hall, with --sprite 152.
# museo_diploma.png 1:1 (132) - mottled ivory parchment, faint grey-brown engraved border,
# central circular seal among very fine scrolls and lines of faded writing.
