"""Desert Island, room 40. Bake with blender -b --factory-startup -P salon.py -- --out DIR."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, paint, picture_material, rod, sheet
from house_parts import LAMPS, aim, bake, fill, light, options
from desert_parts import band, candlestick, corner, floor, low_wall, mosaic, pier, urn, wall
from bazaar_parts import column, horseshoe, palm, register, shelves

WINDOW = (-320, -112, 328, 320)
a = options()


# 19, 20, 53. Leave a square socket for the rosette under the brass planter.
floor(1, 1, 4, 11, 2)
floor(1, 1, 7, 11, 5)
floor(1, 1, 6, 3, 1)
floor(5, 1, 6, 7, 1)
floor(8, 1, 1, 4, 3)
box("setting", 4, 0, 6, 5, .985, 7, "umber", 0)
mosaic(lambda u, v, h: (4+u, .985+h, 6+v), 1, 1, True)


def border(x, z, w, d):
    for inset, width, mat in ((0, .065, "ink"), (.065, .072, "sea"),
                              (.137, .048, "ink"), (.185, .025, "pewter")):
        x0, x1, z0, z1 = x+inset, x+w-inset, z+inset, z+d-inset
        for s in (z0, z1-width):
            box("inlay", x0, .96, s, x1, 1.002, s+width, mat, .002, carve=False)
        for s in (x0, x1-width):
            box("inlay", s, .96, z0+width, s+width, 1.002, z1-width, mat, .002, carve=False)


border(1, 4, 11, 8)
border(3.68, 5.68, 1.64, 1.64)

# 1, 2, 3, 10, 14, 42, 43. The returns at the back meet on a white tiled corner.
wall(0, 3, 1, 1, base=1, ends="")
for x, z in ((1, 3), (0, 4)):
    pier(x, 1, z, 8)
wall(0, 5, 1, 7, base=1, ends="E")
wall(2, 3, 5, 1, base=1, ends="S")
corner(0, 12, ends="ESW")
low_wall(1, 12, 8, 1, ends="NSE")
low_wall(11, 12, 2, 1, ends="ESW")
low_wall(12, 4, 1, 8, ends="EW")
wall(12, 0, 1, 3, ends="NES")
band(9, 0, 12, 2, 1, ends="NS")
# The canopy spans the full depth of the recess, including the back cupboards.
band(7, 8, 0, 5, 3, ends="SW")
box("back_plaster", 7, 1, 0, 8, 8, 1, "adobe", .025)
for y0, y1 in ((1, 2), (5, 8)):
    box("back_plaster", 8, y0, 0, 10, y1, 1, "adobe", .025)
    box("return", 7, y0, 1, 8, y1, 3, "adobe", .025)
box("plinth", 7, 1, 3, 8, 3, 4, "ivory", .015, carve=False)
mosaic(lambda u, v, h: (7+u, 1+2*v, 4+h), 1, 1, True)
mosaic(lambda u, v, h: (8+h, 1+2*v, 3+u), 1, 1, True)
band(7, 3, 3, 1, 1, True, ends="ESW")
low_wall(12, 3, 1, 1, ends="EW")


for x, z, ends in ((1, 12, "NES"), (7, 12, "NSW"), (12, 12, "NES"),
                   (7, 3, "ES"), (12, 3, "ESW")):
    column(x, z, ends)
for x, y, z in ((7.5, 9, 3.5), (12.5, 9, 3.5), (7.5, 1, 4.5)):
    urn(x, y, z)
candlestick(1.5, 1, 10.5)  # 52


horseshoe(8, 4, 12)


# 89 and 90. Local +x is always the reader's right.
def poster(name, colour, w, h):
    file = "salon_" + name + ".png"
    M[name] = picture_material(name, file, .7) if (TEX / file).is_file() else paint(name, colour, .7)
    box("mount", 0, 0, -.015, w, h, .042, "paste", .009, carve=False)
    sheet(name, lambda u, v: (.055+(w-.11)*u, .11+(h-.22)*v, .048),
          1, 1, name, thick=0)


with frame(4, 4.12, 4):
    poster("ferry", "498BA8", 2, 2.82)
with frame(1, 2.74, 8.13, 1, 1.8):
    poster("bu", "40485C", 1.8, 4.55)


# The pot sits on 19, one brick towards the viewer from the canopy centre.
palm(4.5, 1, 6.5)


shelves(7, 2, 1, 2.99, facing=1)
shelves(8, 2, 0, 3)
shelves(10, 5, 0, 2.97)
# 44, 93. Stepped tiled support under the high shelves.
box("support", 11, 1, 0, 12, 5, 1, "stoneware", .026)
box("support", 10, 3, 0, 11, 5, 1, "stoneware", .026)
box("step", 10, 2, 0, 11, 3, 1, "stoneware", .018)
mosaic(lambda u, v, h: (10+u, 5+h, v), 2, 1)
mosaic(lambda u, v, h: (10+u, 2+2*v, 1+h), 1, .5)

# 62. A flush wooden counter with a rolled brass working surface.
box("counter", 8, 1, 3, 12, 2.85, 3.95, "door", .018)
for x in (8, 10):
    box("panel", x+.05, 1.12, 3.94, x+1.95, 2.76, 3.985, "wood", .014, 0)
    for s in (x+.025, x+1.975):
        box("stile", s-.025, 1, 3.93, s+.025, 2.85, 4, "arm", .008, 2, carve=False)
for y in (1.06, 2.79):
    box("rail", 8, y-.065, 3.92, 12, y+.065, 4, "arm", .014)
box("worktop", 8, 2.84, 3, 12, 3, 4, "bronze", .025, carve=False)
rod("bullnose", (8, 2.92, 3.98), (12, 2.92, 3.98), .042, "gold")


register(9, 3, 3)

bpy.context.view_layer.update()
key = light("SUN", "key", (9, 23, 16), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (5, 3, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
bake(a, WINDOW)
