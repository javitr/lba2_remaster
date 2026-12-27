"""Room 35, Desert Island. Run with Blender -b --factory-startup -P alcoba.py -- --out DIR."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, Nodes, add, box, paint, rod, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from desert_parts import (bottle, candlestick, corner, cushion, doorway, floor, jar, low_wall,
                          pier, rug, shoulder, tagine, turn, urn, wall)

WINDOW = (-272, -144, 304, 288)
a = options()
M.update(copper=paint("copper", "A26444", .41, .18, bump=.36, coat=.22),
         silver=paint("silver", "D6EFEB", .26, .65, bump=.1),
         aqua=paint("aqua", "59D6D1", .23, .36, bump=.12, coat=.55),
         night=paint("night", "103F54", .24, .52, coat=.48),
         fur=paint("fur", "F0E7D8", .8, bump=.4),
         cauldron=paint("cauldron", "172932", .28, .65, coat=.28))

# 1, 2, 10, 42, 43. The back walls have their foot band above the paving.
floor(1, 1, 1, 10, 9)                       # 21, 53 (the darker areas are cast shadows)
wall(0, 0, 1, 10, base=1, ends="E")
wall(1, 0, 10, 1, base=1, ends="S")
corner(0, 10, ends="ESW")
corner(11, 0, ends="NES")
shoulder(1, 10)
shoulder(11, 1)
low_wall(2, 10, 4, 1, ends="NS")
doorway(7, 10)
low_wall(10, 10, 1, 1, ends="NS")
corner(11, 10, 4)
low_wall(11, 2, 1, 8, ends="EW")
for x, z in ((1.5, 10.5), (11.5, 1.5)):
    tagine(x, 6, z)                        # 37
rug(5, 1, 4, 4, 4)                         # 25
urn(8.5, 1, 1.5)                           # 16
for z in (2.5, 7.5):
    candlestick(1.5, 1, z)                 # 52


# 50, 59. Stitched copper satin over a low carved wooden frame.
def quilt(u, v):
    s, t = u*3, v*6
    p, q = math.sin(math.pi*s), math.sin(math.pi*t)
    loft = abs(p*q)**.56
    pinch = math.exp(-7*(p*p+q*q))
    ripple = .014*math.cos(63*u+7*v)*math.sin(48*v)*abs(2*u-1)**3
    return 1.02+1.96*u, 1.93+.126*loft-.095*pinch+ripple, 6.98-3.96*v


box("divan", 1.06, 1, 3.06, 2.94, 1.68, 6.94, "bed_wood", .055)
for y, mat in ((1.11, "door"), (1.55, "copper")):
    box("rail", 1.04, y, 3.04, 2.96, y+.085, 6.96, mat, .018, carve=False)
box("mattress", 1.01, 1.57, 3.01, 2.99, 1.82, 6.99, "copper", .075, carve=False)
sheet("quilt", quilt, 90, 180, "copper", 2, 4, .055)
for i in range(1, 3):
    for j in range(1, 6):
        x, y, z = quilt(i/3, j/6)
        turn("tuft", x, y+.025, z, [(.043, 0), (.04, .045), (0, .057)], "bronze")
for j in range(4):
    cushion(1, 1.97, 3+j, rise=(1.08, .98, 1.02, 1.12)[j])


def shield(z, y):
    """61. Raised ten-point star, alternating polished and enamelled facets."""
    def at(t, r, depth):
        return 1+depth, y+1.92*r*math.cos(t), z+.96*r*math.sin(t)

    count = 80
    def circle(r, d):
        return [at(math.tau*k/count, r, d) for k in range(count)]
    solid("buckler", circle(1, 0), circle(.98, .075), "night", bevel=.018, carve=False)
    ring("rim", (1.076, y, z), .93, .021, "pewter", (0, math.pi/2, 0))
    ring("inlay", (1.081, y, z), .83, .009, "aqua", (0, math.pi/2, 0))
    for k in range(10):
        t = math.tau*k/10
        for sign, mat in ((-1, "silver"), (1, "aqua")):
            bm = bmesh.new()
            pts = [at(0, 0, .19), at(t, .81, .087), at(t+sign*math.pi/10, .45, .087)]
            if sign < 0:
                pts.reverse()
            bm.faces.new([bm.verts.new(P(*p)) for p in pts])
            add("star", bm, mat, smooth=True)


shield(5.08, 5.84)


def oval(name, x, y, z, rx, ry, rz, mat, lean=0):
    """Small sculpted details. All three radii in bricks."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
    bm.transform(Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(lean, 4, "Y") @
                 Matrix.Diagonal((rx, rz, ry, 1)))
    add(name, bm, mat, smooth=True)


def dish(x, y, z, r, h, mat="slip"):
    turn("bowl", x, y, z, [(0, 0), (.45, 0), (.56, .13), (.59, .24), (.98, .84), (.97, 1),
         (.86, .96), (.71, .59), (.44, .31), (0, .27)], mat, r, h)


def rabbit():
    """60. Tiny white head peering over the lip of the pedestal cup."""
    turn("pedestal", 3.5, 6, 1.5, [(0, 0), (.23, 0), (.24, .09), (.16, .24), (.23, .35)], "slip")
    dish(3.5, 6.24, 1.5, .36, .51)
    oval("head", 3.49, 6.88, 1.58, .12, .17, .135, "fur")
    for s in (-1, 1):
        oval("ear", 3.49+s*.064, 7.26, 1.56, .045, .16, .042, "fur", s*.18)
        oval("ear_lining", 3.49+s*.064, 7.27, 1.592, .023, .105, .014, "slip", s*.18)
        oval("eye", 3.49+s*.083, 6.94, 1.676, .02, .023, .017, "pitch")
        oval("cheek", 3.49+s*.04, 6.8, 1.7, .049, .045, .041, "fur")
    oval("nose", 3.49, 6.84, 1.74, .022, .017, .015, "clay")


def retort():
    """57. Pale green liquid under the smoky glass of a spherical flask."""
    turn("stand", 7.5, 6, 1.5, [(0, 0), (.29, 0), (.28, .12), (.21, .22),
         (.29, .45), (.3, .56), (.23, .57)], "cauldron")
    n = Nodes("sea_glass")
    glass = n.new("ShaderNodeBsdfPrincipled")
    glass.inputs["Transmission Weight"].default_value = .78
    glass.inputs["Roughness"].default_value = .15
    glass.inputs["Base Color"].default_value = (.46, .74, .74, 1)
    M["sea_glass"] = n.done(glass.outputs[0])
    bottle(7.5, 6.39, 1.5, .41, 1.92, "sea_glass", True)
    turn("elixir", 7.5, 6.41, 1.5, [(0, 0), (.15, 0), (.337, .26), (.388, .59),
         (.39, .74), (.33, .72), (0, .72)], "petal_green")


M["petal_green"] = paint("petal_green", "C4E59D", .22, coat=.45, dirt=.04)
for x in (3, 7):
    pier(x, 1, 1)
rabbit()
retort()

# 58. Three brass trays socketed into the piers.
bottom, middle, top = 2, 4, 6
for y in (bottom, middle, top):
    box("shelf", 4, y-.145, 1.01, 7, y, 1.99, "bronze", .028, carve=False)
    rod("rolled_nose", (4, y-.067, 1.98), (7, y-.067, 1.98), .042, "gold")

bottle(4.56, top, 1.5, .264, 2.29)
turn("cork", 4.56, top+2.25, 1.5, [(.072, 0), (.085, .19), (0, .2)], "stoneware")
sheet("label", lambda u, v: (4.56+.266*math.sin(2*u-1), top+.42+.61*v,
                             1.5+.266*math.cos(2*u-1)), 24, 2, "paste", thick=.003)
jar(6.56, top, 1.5, .39, 1.48)

turn("mortar", 4.52, middle, 1.5, [(0, 0), (.19, 0), (.2, .1), (.12, .32), (.18, .52),
     (.32, .83), (.31, .99), (.26, 1), (.19, .74), (0, .61)], "slip")
rod("pestle", (4.48, middle+.73, 1.5), (4.76, middle+1.34, 1.48), .066, "wood")
oval("pestle_end", 4.76, middle+1.34, 1.48, .078, .08, .078, "wood")
turn("funnel", 5.72, middle, 1.5, [(.36, 0), (.37, .08), (.11, .77), (.075, .84),
     (.074, 1.26), (.045, 1.27), (.042, 1.08)], "pewter")
bottle(6.41, middle, 1.55, .28, 1.27, round_body=True)

dish(4.57, bottom, 1.5, .43, .22, "pewter")
for k in range(3):
    dish(4.57, bottom+.13+k*.125, 1.5, .32-.014*k, .24)
turn("cauldron", 5.52, bottom, 1.5, [(0, 0), (.26, 0), (.43, .32), (.415, .68),
     (.31, .95), (.365, 1.02), (.32, 1.08), (.28, .97), (.34, .52), (0, .21)], "cauldron")
ring("pot_rim", (5.52, bottom+1.04, 1.5), .34, .025, "iron")
for x in (5.1, 5.94):
    ring("handle", (x, bottom+.73, 1.5), .092, .021, "iron", (math.pi/2, 0, 0))
dish(6.52, bottom, 1.5, .46, .41)

bpy.context.view_layer.update()
key = light("SUN", "key", (9, 23, 16), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (5, 3, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
bake(a, WINDOW)

# No painted panels. The star, tesserae, plait and woven patterns are modelled or procedural.
