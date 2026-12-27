"""Desert baths. Set LBA_ROOM=30 for the drained bath."""
import math
import os
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, lathe, paint, sheet, solid, woven
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import earth, tagine, turn

ROOM = int(os.environ.get("LBA_ROOM", 25))
WINDOW = (-296, -248, 328, 248)
a = options()


def finish(n, c, raised):
    """Wear and a glaze over a pattern whose tiles stand a little above the joints."""
    fleck = n.noise(n.uv(1, 1, "Object"), 24, 4, .64)
    c = n.mix(n.ramp(fleck, (.26, .25), (.72, 0.0)), c, "131C29")
    normal = n.bump(fleck, .16, .008, n.bump(raised, .5, .012))
    return n.done(n.surface(c, .4, normal, coat=.28, spec=.32))


def axes(n, su=1, sv=1):
    uv = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(su, sv), uv.inputs[0])
    return uv.outputs[0], uv.outputs[1]


def lattice(name):
    """38, 40, 41. Diagonal tiles, every other one black, the rest blue or ochre by rows, each row with its own joints."""
    n = Nodes(name)
    m = n.math
    u, v = axes(n)

    def diagonal(op):
        t = m("MULTIPLY", m(op, u, v), 3)
        i = m("FLOOR", m("ADD", t, .5))
        return i, m("ABSOLUTE", m("SUBTRACT", t, i))

    i, du = diagonal("ADD")
    j, dv = diagonal("SUBTRACT")
    row = m("GREATER_THAN", m("FRACT", m("MULTIPLY", i, .5)), .25)
    black = m("GREATER_THAN", m("FRACT", m("MULTIPLY", m("ADD", i, j), .5)), .25)
    face = n.ramp(m("MAXIMUM", du, dv), (.33, 1.), (.38, 0.))
    c = n.mix(black, n.mix(row, "2E6684", "84522F"), "0E0F14")
    return finish(n, n.mix(face, n.mix(row, "6A9096", "8E857A"), c), face)


def carpet(name, blue):
    """44, 45. Six by six studs in a brick: a border of one colour round a heart of the other."""
    n = Nodes(name)
    m = n.math
    cells, near = [], []
    for t in axes(n):
        t = m("MULTIPLY", m("FRACT", t), 6)
        i = m("FLOOR", t)
        cells.append(i)
        near.append(m("ABSOLUTE", m("SUBTRACT", m("SUBTRACT", t, i), .5)))
    ring = m("MAXIMUM", *[m("ABSOLUTE", m("SUBTRACT", i, 2.5)) for i in cells])
    outer, heart = m("GREATER_THAN", ring, 2), m("LESS_THAN", ring, 1)
    odd = m("GREATER_THAN", m("FRACT", m("MULTIPLY", m("ADD", *cells), .5)), .25)
    stud = n.ramp(m("MAXIMUM", *near), (.27, 1.), (.33, 0.))
    teal, clay = ("6D9197", "35627A"), ("9A8880", "745240")
    a, b = (teal, clay) if blue else (clay, teal)
    light = n.mix(outer, b[0], a[0])
    bright = n.mix(odd, "12151B", a[1])
    return finish(n, n.mix(stud, light, n.mix(heart, bright, b[1])), stud)


def spots(name):
    """48. Blue and red studs by rows on pale glaze, with small black ones between them."""
    n = Nodes(name)
    m = n.math
    u, v = axes(n, 3, 4.25)
    row = m("GREATER_THAN", m("FRACT", m("MULTIPLY", m("FLOOR", v), .5)), .25)

    def studs(shift, size):
        d = [m("SUBTRACT", m("FRACT", m("ADD", t, shift)), .5) for t in (u, v)]
        r = m("SQRT", m("ADD", *[m("MULTIPLY", t, t) for t in d]))
        return n.ramp(r, (size, 1.), (size+.05, 0.))

    big, small = studs(0, .24), studs(.5, .19)
    c = n.mix(big, "A3A79F", n.mix(row, "2D6A8A", "A6492F"))
    return finish(n, n.mix(small, c, "17171D"), m("MAXIMUM", big, small))


def water():
    """104. Keep a flat depth pass, with broken reflections in the glaze."""
    n = Nodes("bath")
    vec = n.uv(1, 1, "Object")
    swell = n.noise(vec, 2.8, 3, .56, .48)
    wave = n.noise(n.uv(1, 2.3, "Object"), 5, 3, .52, .45)
    c = n.ramp(swell, (.22, "153647"), (.5, "40788E"), (.73, "81AAA9"))
    c = n.mix(n.ramp(wave, (.53, 0.0), (.66, .52), (.76, .8)), c, "B4CDC3")
    normal = n.bump(wave, .34, .042, n.bump(swell, .45, .076))
    return n.done(n.surface(c, .2, normal, metal=.15, coat=.5))


M.update(field=lattice("field"), blue=carpet("blue", True), ochre=carpet("ochre", False),
         spindle=spots("spindle"), bath=water(),
         plaster=earth("bath_plaster", "5E452F", "986D4A"),
         shaft_stone=earth("shaft_stone", "493A42", "896C65"),
         celadon=paint("celadon", "517C7D", .38, coat=.32),
         pool_edge=paint("pool_edge", "1A3540", .33, coat=.35),
         terry=woven("terry", "BDB9B0", "FFF8E9", 39),
         hem=woven("hem", "ADA89C", "E2DACB", 48))


def tile(x, y, z, h, mat):
    """Map all six faces independently so the dado turns the corner upright."""
    o = box("tile", x, y, z, x+1, y+h, z+1, mat, .014, carve=False)
    mesh = o.data
    if mat == "field":
        mesh.materials.append(M["blue" if (x+z) % 2 else "ochre"])
    uv = mesh.uv_layers.active.data
    for face in mesh.polygons:
        side = abs(face.normal.z) < .5
        if mat == "field" and side:
            face.material_index = 1
        for k in face.loop_indices:
            p = mesh.vertices[mesh.loops[k].vertex_index].co
            u, v = p.x-x, -p.y-z
            if side:
                u, v = (v if abs(face.normal.x) > .5 else u), p.z-y/2
            elif mat == "field":
                u, v = p.x, -p.y
            uv[k].uv = (u, v)


def panel(x, y, z, blue, h=2):
    tile(x, y, z, h, "blue" if blue else "ochre")


# 38, 40, 41. Continuous field around the pool, under the threshold and over
# the high walls. The two rear capitals are part of the same tiled crown.
for x in range(13):
    for z in range(12):
        if z == 11 or x == 12 or (3 <= x and 2 <= z and not (5 <= x < 9 and 4 <= z < 8)):
            tile(x, 4, z, 1, "field")
        if x == 0 or z == 0 or (z == 1 and x in (1, 11, 12)):
            tile(x, 15, z, 1, "field")

# 44, 45, 96. Two deep along the left wall, returning beside the entrance.
for z in range(2, 11):
    panel(1, 6, z, z % 2 == 0, 1)
    panel(2, 5, z, z % 2 == 1)
for x in (3, 4):
    panel(x, 5, 10, x == 3)
for x in range(2, 12):
    panel(x, 6 if x == 2 else 5, 1, x % 2 == 0, 1 if x == 2 else 2)
for x in (1, 11):
    tile(x, 7, 1, 1, "field")
tile(1, 7, 0, 1, "field")


def towel(u, v):
    """96. One length of linen turning over the front of the tiled seat."""
    x = 6.09+1.75*u
    fold = .012*math.sin(31*u+2*v)+.008*math.sin(49*u-4*v)
    if v < .5:
        return x, 7.044+fold, 1.045+1.89*v
    if v < .55:
        t = (v-.5)*10*math.pi
        return x, 6.954+.09*math.cos(t)+fold, 1.99+.045*math.sin(t)
    s = (v-.55)/.45
    return x+.012*s*math.sin(13*u), 6.954-1.11*s+fold+.032*s*math.sin(15*u), 2.035+fold*s


# 37. The second dry-room dish rests on the short return beside the post.
if ROOM == 25:
    sheet("bath_towel", lambda u, v: towel(u, 1-v), 64, 60, "terry", 1.75, 1.6, .014)
    for at in (.934, .965):
        def edging(u, v):
            x, y, z = towel(u, at-.012*v)
            return x, y, z+.004
        sheet("hem", edging, 64, 2, "hem", 1.75, .02, .003)
    tagine(8.5, 7, 1.5, .47, 1.91)
    tagine(4.5, 5, 5.5, .47, 1.91)
else:
    tagine(3.5, 7, 1.5, .47, 1.91)
    tagine(4.5, 7, 10.5, .47, 1.91)


# 42, 43. The off-centre steps in the plaster follow the ends of the dado.
def plaster(x, y, z, w, h, d):
    box("plaster", x, y, z, x+w, y+h, z+d, "plaster", .017, carve=False)


for z in range(1, 11):
    panel(0, 7, z, z % 2 == 1)
    if z in (1, 2, 10):
        panel(0, 9, z, z != 1)
for y in (11, 13):
    panel(0, y, 1, y == 11)
    panel(1, y, 0, y == 11)
panel(1, 8, 0, True, 1)
panel(1, 9, 0, False)
for x in range(2, 12):
    panel(x, 7, 0, x % 2 == 1)
for x in (2, 11):
    panel(x, 9, 0, True)
for y in range(5, 15, 2):
    panel(0, y, 11, y % 4 == 3)
    panel(12, y, 0, y % 4 == 1)
for x in (4, 7, 12):
    panel(x, 5, 11, True)
    panel(x, 7, 11, False)

plaster(0, 9, 3, 1, 6, 7)
for z in (2, 10):
    plaster(0, 11, z, 1, 4, 1)
plaster(12, 9, 1, 1, 6, 1)
plaster(2, 11, 0, 1, 4, 1)
plaster(3, 9, 0, 1, 6, 1)
plaster(6, 9, 0, 2, 6, 1)
plaster(10, 9, 0, 1, 6, 1)
plaster(11, 11, 0, 1, 4, 1)

# 46 and 47. Low returns, with a two-brick opening between the posts.
plaster(12, 5, 1, 1, 3, 10)
for z in range(1, 11):
    panel(12, 8, z, z % 2 == 0, 1)
for x, w in ((1, 3), (8, 4)):
    plaster(x, 5, 11, w, 3, 1)
    for i in range(x, x+w):
        panel(i, 8, 11, i % 2 == 1, 1)


def pointed(cx):
    """88. Deep reveals with a short vertical spring and two curved haunches."""
    for sign in (-1, 1):
        path = [(cx+sign, 9), (cx+sign*.88, 9), (cx+sign*.88, 11.48)]
        for k in range(1, 25):
            t = k/24
            path.append((cx+sign*.88*(1-3*t*t+2*t**3), 11.48+2.13*t))
        path.extend([(cx, 15), (cx+sign, 15)])
        solid("reveal", [(x, y, 0) for x, y in path], [(x, y, 1) for x, y in path],
              "plaster", bevel=.012, carve=False)


pointed(5)
pointed(9)


def column(x, y, z):
    """48. Square spreading foot and abacus, turned collars and a tiled drum."""
    cx, cz = x+.5, z+.5
    shaft = lathe("shaft", (cx, cz), [(.324, y+.91), (.317, y+6.09)], "spindle", 96, 8/3)
    for loop in shaft.data.uv_layers.active.data:
        loop.uv.y *= 10/3
    for level, sign in ((y, 1), (y+7, -1)):
        def square(r, h):
            return [(cx+r*i, level+sign*h, cz+r*j) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
        solid("splay", square(.5, 0), square(.345, .61), "celadon", bevel=.018, carve=False)
        profile = [(0, .48), (.33, .48), (.41, .56), (.47, .65), (.478, .78),
                   (.45, .88), (.36, .93), (.34, 1.04), (.31, 1.08), (0, 1.08)]
        if sign < 0:
            profile = [(r, -h) for r, h in reversed(profile)]
        turn("collar", cx, level, cz, profile, "celadon")
        for h, r in ((.63, .465), (.88, .445), (1.02, .341)):
            ring("bead", (cx, level+sign*h, cz), r, .014, "celadon")


for x in (1, 11):
    column(x, 8, 1)
for x in (4, 7):
    column(x, 9, 11)
    tile(x, 16, 11, 1, "field")

# 104 or 93/94. Both surfaces are at y=4, one course below the walk.
if ROOM == 25:
    box("water", 5, 3, 4, 9, 4, 8, "bath", 0)
else:
    for x in range(5, 9):
        for z in range(4, 8):
            if x in (5, 8) or z in (4, 7):
                box("lining", x, 0, z, x+1, 3.64, z+1, "shaft_stone", .008, carve=False)
                panel(x, 3.64, z, (x+z) % 2 == 0, .36)
    for x, z, w, d in ((6, 4.985, 2, .03), (5.985, 5, .03, 2),
                       (6, 6.985, 2, .03), (7.985, 5, .03, 2)):
        box("coping", x, 3.55, z, x+w, 3.66, z+d, "pool_edge", .008, carve=False)

bpy.context.view_layer.update()
key = light("SUN", "key", (10, 29, 18), "FFE9D2", 1.35, angle=math.radians(20))
aim(key, (6, 7, 5))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .42)
if a.sprite is None:
    bake(a, WINDOW)
else:                       # 142, room 30: the tiled lid that the jet lifts out of the well
    for o in set(bpy.context.scene.objects):
        if o.type == "MESH":
            o.hide_render = True
    key.data.energy *= .7            # as dim as the bottom of the pool around it
    for x in (6, 7):
        for z in (5, 6):
            panel(x, 2, z, (x+z) % 2 == 0, .12)
    bpy.context.view_layer.update()
    bake(a, (-32, 90, 82, 160), at=(3583, 512, 3071))

# No painted panels or fixed lamps in either bath.
