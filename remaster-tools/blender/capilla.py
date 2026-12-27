"""Room 34, Sendell's chapel. Bake with Blender as for den.py."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, box, lathe, paint, rod, scene, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import sendell
from sewer_parts import course, spikes, stone
from cave_parts import slab, sweep

WINDOW = (-440, -176, 496, 448)
a = options()
M.update(
    paving=stone("paving", "494748", "777570", "A29F98", .033),
    bead=stone("bead", "716461", "ADA099", "D6C9BB", .019),
    relief=stone("relief", "19151A", "342C30", "534949", .012),
    wax_green=paint("wax_green", "CADD94", .42, bump=.12, coat=.24, dirt=.08),
    wax_pool=paint("wax_pool", "9C965D", .26, coat=.48))

# 1-4, 18-19. The tall walls end abruptly over the low returns.
box("back", 0, 1, 0, 20, 10, 1, "cave", .022)
box("return", 0, 1, 1, 1, 10, 17, "cave", .022)
box("end", 0, 4, 17, 1, 10, 18, "cave", .022)
course("x", 0, 0, 10, [2, 1] + [2]*8 + [1])
course("z", 0, 1, 10, [2]*8 + [1])
box("corner springer", 1, 10, 1, 2, 11, 2, "slate", .02)

# 55-58, 16-17. Individual blocks below the longer coping stones.
for x in range(19):
    box("ashlar", x, 1, 17, x+1, 3, 18, "bedrock", .023)
for z in (*range(1, 9), *range(11, 18)):
    box("ashlar", 19, 1, z, 20, 3, z+1, "bedrock", .023)
course("x", 0, 17, 3, [1] + [2]*7 + [1, 2, 1])
course("z", 19, 1, 3, [2, 2, 1, 1, 2])
course("z", 19, 11, 3, [2, 1, 2, 2])
for x, z in ((1, 17), (19, 1), (19, 17)):
    spikes(x, 4, z)  # 99

# 5, 92, 149. Open threshold with a high and a low inset cap at each side.
box("floor", 1, .05, 1, 19, 1, 17, "paving", 0)
slab(19, 1, 9, 2, 2, 92)
for z in (8, 11):
    course("x", 20, z, 0, [1])
    slab(20, 2, z, 1, 1, 149)
    slab(19, 5, z, 1, 1, 149)


def springer(x, z, along_x):
    """9, 22-23. A round drum flares into two quarter arches and a flat soffit lip."""
    c = x+.5, z+.5
    lathe("drum", c, [(.49, 2.98), (.5, 3.09), (.49, 3.27), (.475, 7.68),
                       (.49, 7.86), (.49, 8.03)], "bedrock", 48)
    lathe("neck", c, [(.48, 7.8), (.506, 7.88), (.51, 8.04), (.48, 8.13),
                       (0, 8.13)], "forged", 48)
    rings = []
    for i in range(19):
        t = i*math.pi/36
        h, span = 8.06+2.68*math.sin(t), 1.5-1.025*math.cos(t)
        ring = []
        for j in range(48):
            u, v = math.cos(j*math.tau/48), math.sin(j*math.tau/48)
            # Ease the circular neck out to the corners of the abacus.
            scale = 1+(1/max(abs(u), abs(v))-1)*math.sin(t)**2
            u, v = u*span*scale, v*(.475+.025*math.sin(t))*scale
            if not along_x:
                u, v = -v, u
            ring.append((c[0]+u, h, c[1]+v))
        rings.append(ring)
    sweep("vault", rings, "bedrock")
    w, d = (1.5, .5) if along_x else (.5, 1.5)
    box("abacus", c[0]-w, 10.71, c[1]-d, c[0]+w, 11, c[1]+d, "slate", .019)


for u in (3, 7, 11, 15):
    springer(u, 1, True)
    springer(1, u, False)


# Floor courses read from x=1, z=1. Arrows point downhill (151, 153, 179,
# 180). A/B are 161/162 and C through H are 181-186. '=' is a level stone
# (5, 112 or the bedding under the next course). The central void takes 215.
LOW = (
    "================>.",
    "================>.",
    "===BvF=BvF=BvF=BA.",
    "==BA.DvA.DvA.DvA..",
    "==>...............",
    "==EC..............",
    "===>..G^^^C.......",
    "==BA..<...>.......",
    "==>...<...>.......",
    "==EC..<...>.......",
    "===>..DvvvA.......",
    "==BA..............",
    "==>...............",
    "==EC.G^C.G^C.G^C..",
    "===E^H=E^H=E^H=EC.",
    "================..",
)
HIGH = (
    "===BvF=BvF=BvF=>..",
    "=BvA.DvA.DvA.DvA..",
    "=>................",
    "BA................",
    ">.................",
    "EC................",
    "=>................",
    "BA................",
    ">.................",
    "EC................",
    "=>................",
    "BA................",
    ">.................",
    "EC................",
    "=>................",
    "=E^C.G^C.G^C.G^C..",
)


def section(kind, t):
    """Ends and mitre of a contour at distance t from the high edge."""
    s = 1-t
    return {
        "v": ((0, t), (1, t)), ">": ((t, 0), (t, 1)),
        "^": ((0, s), (1, s)), "<": ((s, 0), (s, 1)),
        "A": ((0, t), (t, t), (t, 0)), "B": ((1, t), (t, t), (t, 1)),
        "C": ((0, s), (t, s), (t, 1)), "D": ((1, t), (s, t), (s, 0)),
        "E": ((1, s), (t, s), (t, 0)), "F": ((0, t), (s, t), (s, 1)),
        "G": ((1, s), (s, s), (s, 1)), "H": ((0, s), (s, s), (s, 0)),
    }[kind]


def profile(t):
    return 1-t+.085*math.sin(6*math.pi*t)*min(1, 6*t, 6*(1-t))


def mouldings(rows, y):
    # Three rounded rolls cut into a one-brick slope. Weld the courses at
    # every turn, including the collapsed end of each triangular mitre.
    bm = bmesh.new()
    for z, row in enumerate(rows, 1):
        for x, kind in enumerate(row, 1):
            if kind == ".":
                continue
            if kind == "=":
                box("landing", x, y, z, x+1, y+1, z+1, "slate", .009, carve=False)
                continue
            last = None
            for i in range(37):
                t = i/36
                h = y+profile(t)
                edge = [bm.verts.new(P(x+u, h, z+v)) for u, v in section(kind, t)]
                if last:
                    for j in range(1, len(edge)):
                        bm.faces.new((last[j-1], last[j], edge[j], edge[j-1]))
                last = edge
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0001)
    bm.normal_update()
    for face in bm.faces:
        if face.normal.z < 0:
            face.normal_flip()
    obj = add("moulding", bm, "bead", smooth=True)
    obj.data.set_sharp_from_angle(angle=math.radians(38))


mouldings(LOW, 1)
mouldings(HIGH, 2)
# The last mitre stops one cell short of the wall. Close its exposed end
# and the return beside it without filling the empty paving at (17, 16).
end = [(17, 1)] + [(17+i/36, 1+profile(i/36)) for i in range(37)]
solid("end face", [(x, h, 15.99) for x, h in end], [(x, h, 16) for x, h in end],
      "slate", bevel=0)


def seal():
    """215. Lay the shared wall carving face up, in dark stone on a square flag."""
    box("tablet", 8, 1, 8, 11, 1.97, 11, "slate", .016, carve=False)
    box("field", 8.09, 1.96, 8.09, 10.91, 1.98, 10.91, "relief", .01, carve=False)
    before = set(scene.objects)
    sendell(8, 2, 8)
    transform = (Matrix.Translation(P(9.5, 1.98, 9.5)) @ Matrix.Rotation(math.pi/4, 4, "Z")
                 @ Matrix.Diagonal((1.55, 1.49, .24, 1)) @ Matrix.Rotation(-math.pi/2, 4, "X")
                 @ Matrix.Translation(-P(9.03, 4.03, 8)))
    for o in set(scene.objects)-before:
        o.matrix_basis = transform
        # The floor relief has neither the green glow nor the polished silver of block 7.
        mat = o.data.materials[0]
        o.data.materials[0] = M["slate" if mat in (M["sign_black"], M["sign_line"]) else "relief"]


seal()


def votive(x, z):
    """123. Blued drip pan, rolled lip, green wax and charred wick. Flames are actors."""
    c = x+.5, z+.5
    lathe("saucer", c, smooth_profile([(0, 2), (.14, 2), (.21, 2.09), (.44, 2.33),
                                        (.48, 2.43), (.47, 2.49), (.43, 2.47),
                                        (.39, 2.39), (.21, 2.25), (0, 2.24)], 4), "blued", 48)
    lathe("candle", c, [(.18, 2.23), (.17, 2.36), (.15, 2.46), (.155, 4.28),
                        (.165, 4.38), (.143, 4.44), (.09, 4.37), (0, 4.34)], "wax_green", 40)
    lathe("pool", c, [(.099, 4.37), (0, 4.36)], "wax_pool", 32)
    for k in range(3):
        t = 2.1*k+.37*x+z
        h = 4.06+.21*math.cos(t*3.4)
        lathe("drip", (c[0]+.15*math.cos(t), c[1]+.15*math.sin(t)),
              [(0, h), (.023, h+.05), (.015, h+.13), (.019, 4.36), (0, 4.4)], "wax_green", 12)
    rod("wick", (c[0], 4.35, c[1]), (c[0]+.027, 4.58, c[1]), .014, "forged")
    LAMPS.append(((c[0], 4.77, c[1]), .066, .15))


for u in (3, 7, 11, 15):
    votive(u, 3)
    votive(u, 15)
for z in (7, 11):
    votive(3, z)

bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .42)
bake(a, WINDOW)
