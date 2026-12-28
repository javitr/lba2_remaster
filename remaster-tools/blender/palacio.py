"""Room 80, the emperor's gallery. Bake as for den.py, or pass --sprite 394."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, felt, frame, lathe, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from palace_parts import (TAU, bead, bench, candlestick, column, fireplace, leaf,
                          materials, slab, wall_panel, window)

WINDOW = (-1136, -200, 472, 824)
a = options()
materials()


# ----------------------------------------------------------- woven ornament
class Embroidery:
    """Group flat stitches by yarn. Coordinates in the fabric's own plane."""
    def __init__(self, point):
        self.point = point
        self.meshes = {}

    def patch(self, colour, layer, points):
        if colour not in self.meshes:
            self.meshes[colour] = bmesh.new()
        bm = self.meshes[colour]
        bm.faces.new([bm.verts.new(P(*self.point(x, z, layer*.0015))) for x, z in points])

    def stripe(self, x, z, X, Z, width=.042, colour="salmon", layer=1):
        dx, dz = X-x, Z-z
        f = width*.5 / math.hypot(dx, dz)
        u, v = -dz*f, dx*f
        self.patch(colour, layer, [(x-u, z-v), (X-u, Z-v), (X+u, Z+v), (x+u, z+v)])

    def border(self, x, z, w, h, width=.04, colour="salmon", layer=1):
        for u in (x, x+w):
            self.stripe(u, z, u, z+h, width, colour, layer)
        for v in (z, z+h):
            self.stripe(x, v, x+w, v, width, colour, layer)

    def petal(self, x, z, t, length, breadth, colour="olive", layer=3):
        c, s = math.cos(t), math.sin(t)
        def p(u, v):
            return x+length*u*c-breadth*v*s, z+length*u*s+breadth*v*c
        shape = [(0, 0), (.36, -.66), (.72, -1), (.92, -.52), (1, 0),
                 (.92, .52), (.72, 1), (.36, .66)]
        self.patch("wine", layer, [p(u, v) for u, v in shape])
        self.patch(colour, layer+1, [p(.065+.87*u, .83*v) for u, v in shape])
        self.stripe(*p(.05, 0), *p(.82, 0), breadth*.128, "wine", layer+2)
        for side in (-1, 1):
            for i in (.3, .52):
                self.stripe(*p(i, 0), *p(i+.18, side*.61), breadth*.09, "wine", layer+2)

    def spray(self, x, z, t, r):
        for i in range(-2, 3):
            self.petal(x, z, t+i*.61, r*(1-.12*abs(i)), r*.19)
        for i in range(-3, 4):
            q = t+i*.44
            u, v = x+r*.95*math.cos(q), z+r*.95*math.sin(q)
            self.petal(u, v, q, r*.4, r*.18, "rose", 7)
            self.stripe(u, v, u+.21*r*math.cos(q), v+.21*r*math.sin(q), .04, "salmon", 10)

    def medallion(self, z):
        self.border(8.13, z-2.87, 5.74, 5.74, .068, "brick")
        self.border(8.44, z-2.56, 5.12, 5.12)
        for i in range(8):
            t = i*TAU/8
            self.petal(11, z, t, 1.34 if i%2 else 1.12, .304, "ochre")
            c, s = math.cos(t), math.sin(t)
            if i%2:
                for k in range(5):
                    self.petal(11+c*2.15, z+s*2.15, t+k*TAU/5, .34, .114)
                for k in range(4):
                    self.petal(11+c*3.13, z+s*3.13, t+k*TAU/4, .24, .085, "salmon")
            else:
                for side in (-1, 1):
                    self.spray(11+2.29*c-side*.06*s, z+2.29*s+side*.06*c, t+side*2.2, .74)

    def finish(self):
        for mat, bm in self.meshes.items():
            add("silk " + mat, bm, mat, smooth=True)


def floor():
    # 49, 50 and their cut halves 81, 83, 84. The carpet replaces the stone
    # at y=1. Use continuous outlines for its stepped border (18..23).
    for name, dark, pale in (("wine", "430D12", "671511"), ("red", "721612", "A23321"),
                             ("brick", "94311F", "BE5036"), ("salmon", "C9583F", "EB9471"),
                             ("olive", "665128", "AB9043"), ("ochre", "986A2E", "D6AB50"),
                             ("rose", "C54E36", "FF9265")):
        M[name] = felt(name, dark, pale, .06)
    slab("bedding", 3, 0, 1, 18, .86, 48, "grout", 0)
    rug = Embroidery(lambda x, z, h: (x, 1+h, z))
    cells = set()
    def strip(x, z, X, Z):
        cells.update((i, j) for i in range(x, X) for j in range(z, Z))
    strip(3, 1, 4, 48)
    strip(3, 1, 7, 2)
    strip(15, 1, 18, 2)
    for x in (6, 15):
        strip(x, 1, x+1, 6)
    strip(6, 5, 16, 6)
    strip(9, 3, 13, 49)
    for z in (15, 35):
        strip(3, z-4, 5, z+4)
        strip(5, z-3, 6, z+3)
        strip(8, z-3, 14, z+3)
        rug.medallion(z)
    for x, z in sorted(cells):
        rug.patch("red", 0, [(x, z), (x, z+1), (x+1, z+1), (x+1, z)])
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x+dx, z+dz) in cells:
                continue
            for d, w, mat in ((.46, .08, "wine"), (.395, .037, "salmon")):
                u, v = x+.5+d*dx, z+.5+d*dz
                rug.stripe(u-.5*dz, v-.5*dx, u+.5*dz, v+.5*dx, w, mat)
    for x in range(4, 18, 2):
        for z in range(2, 48, 2):
            mat = "pale" if (x+z)%4 == 0 else "forest"
            free = [(u, v) for u in (x, x+1) for v in (z, z+1) if (u, v) not in cells]
            if not free:
                continue
            # Merge the halves wherever they belong to the same slab.
            u, v = min(p[0] for p in free), min(p[1] for p in free)
            U, V = max(p[0] for p in free)+1, max(p[1] for p in free)+1
            rects = [(u, v, U, V)] if (U-u)*(V-v) == len(free) else [(i,j,i+1,j+1) for i,j in free]
            for i, j, I, J in rects:
                slab("inlay", i+.007, .85, j+.007, I-.007, 1, J-.007, mat, .007)
    slab("dais bed", 7, .85, 1, 15, 1, 2, "forest", 0)
    for lo, hi in ((5, 12), (18, 32), (38, 48)):
        for x in (9.1, 9.91, 10.04, 11.96, 12.09, 12.9):
            rug.stripe(x, lo, x, hi, .085, "wine")
            rug.stripe(x, lo, x, hi, .028, "salmon", 2)
        for z in range(lo, hi, 3):
            rug.spray(11, z+.12, math.pi/2, .73)
            if z+3 <= hi:
                for i in range(8):
                    rug.petal(11, z+1.91, i*TAU/8, .83, .206)
                for s in (-1, 1):
                    rug.petal(11, z+2.22, math.pi/2+s*.91, .86, .18)
            elif z+2 == hi:
                for i in range(6):
                    rug.petal(11, z+1.49, i*TAU/6, .49, .136)
    rug.border(9.3, 3.28, 3.4, 1.44)
    rug.border(9.65, 3.62, 2.7, .76, .07, "brick")
    for x in (9.65, 12.35):
        for i in range(6):
            rug.petal(x, 4, TAU*i/6, .32, .105, "salmon")
    rug.patch("wine", 1, [(9, 48), (9, 49), (13, 49), (13, 48)])
    rug.finish()


def damask(z):
    # 33, 34, 29. Staggered fans of brocade under the gilt lamp bracket.
    with frame(3, 0, z, 1, 3):
        slab("brocade", .35, 3.9, 0, 2.65, 10.19, .017, "red", 0)
        cloth = Embroidery(lambda x, y, d: (x, 3.9+2*y, .018+d))
        for i in range(6):
            for j in range(3 if i%2 == 0 else 2):
                x = .75+.75*j+.375*(i%2)
                y = .11+i*.515
                for k in range(-2, 3):
                    cloth.petal(x, y, math.pi/2+k*.64, .37-.047*abs(k), .072)
                cloth.stripe(x, y, x, y-.1, .018, "ochre")
        cloth.finish()
        wall_panel(.30, 3.81, 2.4, 6.46, .023)
        for x in (.47, 2.53):
            leaf(x, 10, .086, .51)
        leaf(1.5, 9.01, .088, .61)
        path = [(1.5, 9.06+.39*math.sin(math.pi*i/14), .08+.52*i/14) for i in range(15)]
        for p, q in zip(path, path[1:]):
            rod("crook", p, q, .033, "ormolu")
        lathe("opal", (1.5, .6), smooth_profile([(.01, 7.99), (.24, 8.08), (.39, 8.29),
              (.32, 8.55), (.14, 8.79), (.07, 8.84)], 4), "opal", 40)
        lathe("shade rim", (1.5, .6), [(.36, 8.23), (.421, 8.26), (.414, 8.34), (.36, 8.36)], "gold", 48)
        bead(1.5, 8.91, .6, .113)
    LAMPS.append(((3.68, 8.02, z+1.5), .55, .28))

# --------------------------------------------------------------- masonry
def parapet(x, z, X, Z, height, cap="ormolu", base=0):
    slab("marble", x, base, z, X, height-.2, Z)
    slab("cove", x, height-.34, z, X, height-.15, Z, "bronze", .014)
    slab("gilt lip", x-.01, height-.24, z-.01, X+.01, height-.075, Z+.01, "ormolu", .024)
    slab("coping", x, height-.11, z, X, height, Z, cap, .017)


def pilaster(x, z, turn, top=10.5):
    with frame(x, 0, z, turn):
        wall_panel(.30, 3.46, .4, top-3.46)
        for y in (1.72, 11.59):
            wall_panel(.30, y, .4, .82)


def badge():
    # 101. Leaded quatrefoil in three reliefs, with a square diamond at the centre.
    wall_panel(9.32, 3.48, 3.36, 6.96, 2)
    wall_panel(9.32, 11.57, 3.36, .86, 2)
    for x in (9.5, 12.5):
        leaf(x, 10.1, 2.084, .49)
    def contour(r, d):
        pts = []
        for i in range(96):
            t = i*TAU/96
            q = r*(1-.14*abs(math.sin(2*t))**4)
            pts.append((11+q*math.cos(t), 7+2*q*math.sin(t), d))
        return pts
    for radius, d, mat in ((1.47, 2.014, "iron"), (1.398, 2.06, "coral"),
                            (1.017, 2.11, "iron"), (.943, 2.155, "jade")):
        solid("enamel", contour(radius, d-.026), contour(radius-.01, d+.036), mat, bevel=.009, carve=False)
    for i in range(8):
        t = i*TAU/8
        r = .94 if i%2 == 0 else .8
        rod("leading", (11, 7, 2.20), (11+r*math.cos(t), 7+2*r*math.sin(t), 2.20), .032, "iron")
    for r, d, mat in ((.64, 2.237, "iron"), (.552, 2.286, "cream"), (.32, 2.33, "bronze"), (.243, 2.37, "jade")):
        shape = [(11+r, 7), (11, 7+2*r), (11-r, 7), (11, 7-2*r)]
        solid("lozenge", *[[(x, y, w) for x, y in shape] for w in (d-.05, d+.015)], mat, bevel=.012, carve=False)


def gallery():
    # 37..44. The chimney breasts step out a full brick at the cornice.
    for lo, hi in ((0, 12), (18, 32), (38, 49)):
        parapet(2, lo, 3, hi, 14, "serpentine")
    for z in (12, 32):
        parapet(2, z, 3, z+6, 14, "serpentine")
        parapet(3, z+1, 4, z+5, 14, "serpentine")
        for j in (z, z+5):
            parapet(3, j, 4, j+1, 3)
            column(3.5, j+.5)
            parapet(3, j, 4, j+1, 14, "serpentine", 11)
            for x, w, turn in ((4, j, 1), (3, j+1, 0)):
                with frame(x, 0, w, turn):
                    wall_panel(.3, 11.58, .4, .84)
            with frame(4, 0, j, 1):
                wall_panel(.065, 1.16, .87, 1.45, b=.062)
        with frame(4, 0, z+1, 1, 4):
            fireplace()
    for z in (1, 6, 11, 18, 22, 27, 31, 38, 43, 48):
        pilaster(3, z, 1)
    for z in (2, 7, 23, 39, 44):
        with frame(3, 0, z, 1, 4):
            window()
            wall_panel(.32, 1.64, 3.36, .84)
    for z in (19, 28):
        with frame(3, 0, z, 1, 3):
            for y in (1.62, 11.57):
                wall_panel(.31, y, 2.38, .86)
        damask(z)

    # Recessed windows either side of the imperial seal.
    for lo, hi in ((3, 9), (13, 19)):
        parapet(lo, 0, hi, 1, 14, "serpentine")
    parapet(8, 1, 14, 2, 14, "serpentine")
    for x in (4, 14):
        with frame(x, 0, 1):
            window()
            wall_panel(.28, 1.64, 3.44, .84)
    for x in (3, 8, 13, 18):
        pilaster(x, 2 if x in (8, 13) else 1, 0)
    badge()
    parapet(9, 2, 13, 3, 3)
    for x in (7, 13):
        parapet(x, 2, x+2, 4, 3)
        parapet(x, 4, x+2, 5, 2)
        candlestick(x+1.14, 2, 4.5, True)
    for x in (7, 14):
        parapet(x, 1, x+1, 2, 3)
        column(x+.5, 2.5, 3, 14)


def entrance():
    # 45, 46, 48, 65, 67. The cut wall has a gold foot even below the opening.
    slab("threshold", 9, 0, 48, 13, .998, 49, "verde")
    slab("foot", 2, 0, 48.97, 19, .23, 49.015, "ormolu")
    slab("foot", 18.97, 0, 0, 19.015, .23, 49, "ormolu")
    for x, X in ((3, 8), (14, 19)):
        parapet(x, 48, X, 49, 2.64)
    for x in (7.5, 14.5):
        column(x, 48.5, 2.64, 11)
    for x in (8, 13):
        slab("gatepost", x, 0, 48, x+1, 10.82, 49)
        wall_panel(x+.3, 1.68, .4, .83, 49)
        wall_panel(x+.3, 3.32, .4, 6.99, 49)
    slab("lintel", 9, 8, 48, 13, 10.84, 49)
    slab("lintel bead", 9, 8, 48.97, 13, 8.15, 49.035, "ormolu")
    slab("entablature", 8, 10.74, 48, 14, 11, 49, "ormolu")
    for x in (9.3, 11.3):
        wall_panel(x, 8.8, 1.4, 1.48, 49)
    wall_panel(2.31, 1.66, .4, .82, 49)
    wall_panel(2.31, 11.6, .4, .82, 49)
    pilaster(19, 0, 1)
    for z in (5, 10, 17, 22, 27, 32, 39, 44):
        parapet(18, z, 19, z+1, 3.69)
        with frame(19, 0, z, 1):
            wall_panel(.30, 1.66, .4, .82)
    parapet(18, 1, 19, 5, 3.69)
    for z, Z in ((6, 10), (18, 22), (28, 32), (40, 44)):
        parapet(18, z, 19, Z, 2.64, "serpentine")
    for z, Z in ((11, 17), (23, 27), (33, 39), (45, 48)):
        parapet(18, z, 19, Z, 2.64)


def plant(x):
    parapet(x-1, 42, x+1, 44, 1.65, base=1)
    lathe("urn", (x, 43), smooth_profile([(.24, 1.65), (.34, 1.71), (.32, 1.86), (.53, 2.25),
          (.574, 2.82), (.47, 3.32), (.59, 3.43), (.56, 3.57), (.44, 3.6), (.41, 3.37)], 5), "ormolu", 48)
    lathe("soil", (x, 43), [(.435, 3.33), (.01, 3.37)], "soot", 32, cap=True)
    for i in range(16):
        t = TAU*i/16
        sheet("flute", lambda u, v: (x+(.52+.06*math.sin(v*math.pi))*math.cos(t+.075*u),
              2.24+.88*v, 43+(.52+.06*math.sin(v*math.pi))*math.sin(t+.075*u)), 3, 9, "gold", thick=.009)
    rnd = random.Random(51)
    for i in range(18):
        t = i*2.4
        r = .13+.62*(i%6)/5
        h = 5.84-1.6*r+rnd.uniform(-.45, .32)
        cx, cz = x+r*math.cos(t), 43+r*math.sin(t)
        rod("twig", (x, 3.34, 43), (cx, h, cz), .018, "door")
        for j in range(5):
            q, length = t+(j-2)*1.21, rnd.uniform(.265, .451)
            def blade(u, v):
                w = .112*(2*v-1)*math.sin(math.pi*u)**.67
                return (cx+length*u*math.cos(q)-w*math.sin(q),
                        h+.126*math.sin(u*math.pi)-.28*u*u-abs(w),
                        cz+length*u*math.sin(q)+w*math.cos(q))
            sheet("purple foliage", blade, 8, 4, rnd.choice(("plum", "violet")), thick=.006)

# ------------------------------------------------------------ sprite actor
def chest():
    # 394. Projected lid corners at (110,120), (157,96), (229,132), (182,156).
    x, z = 5664/512, 4
    with frame(x-1.5, 1, z-1):
        slab("coffer", .055, 0, .055, 2.945, 1.99, 1.945, "hide", .038)
        slab("lid seam", .02, 1.94, .02, 2.98, 2.24, 1.98, "bronze", .021)
        slab("padded lid", 0, 2.22, 0, 3, 2.65, 2, "hide", .065)
        for y in (.16, 1.8, 2.43):
            for i in range(19):
                bead(.14+i*2.72/18, y, 1.986 if y>2 else 1.95, .034, "brass")
            for i in range(12):
                bead(2.99 if y>2 else 2.95, y, .15+i*1.7/11, .034, "brass")
        for i in range(1, 6):
            for u in (.14, 2.86):
                bead(u, .16+i*.274, 1.95, .034, "brass")
            for v in (.15, 1.85):
                bead(2.95, .16+i*.274, v, .034, "brass")
        for u, size in ((.57, .29), (1.5, .54), (2.43, .29)):
            leaf(u, 2.66, 1.04, size, "top")
            leaf(u, .64, 1.96, size*.84)
        leaf(2.96, .7, 1, .54, "side")
        for u in (.47, 2.53):
            rod("hinge", (u-.17, 2.11, .02), (u+.17, 2.11, .02), .052, "brass")
        slab("escutcheon", 1.36, 1.28, 1.956, 1.64, 2.07, 2.016, "ormolu", .035)
        bead(1.5, 1.83, 2.027, .077, "iron")
        slab("keyway", 1.457, 1.46, 2.012, 1.543, 1.8, 2.05, "iron", .009)
    return (5664, 256, 2048), (106, 92, 234, 198)


floor()
gallery()
entrance()
for x in (4, 17):
    plant(x)
for x, z in ((3.8, 25), (17, 14), (17, 25), (17, 36)):
    bench(x, z)

key = light("SUN", "key", (13, 30, 17), "FFF1E2", 1.5, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFDCA8", 75*power, shadow_soft_size=size)
for x, z, dx, dz in ((3.22, 4, 1, 0), (3.22, 9, 1, 0), (3.22, 25, 1, 0),
                     (3.22, 41, 1, 0), (3.22, 46, 1, 0), (6, 1.22, 0, 1), (16, 1.22, 0, 1)):
    moon = light("AREA", "window_light", (x, 8, z), "8FC2E0", 18, size=2.8, size_y=4, shape="RECTANGLE")
    aim(moon, (x+5*dx, 3, z+5*dz))
    moon.visible_camera = False
fill("A6B4B8", .55)
bpy.context.view_layer.update()
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window_box = {394: chest}[a.sprite]()
    for obj in room:
        obj.visible_camera = False
    bake(a, window_box, at=at)

# Painter's list, upright, width:height, without the frame.
# palacio_portrait.png 1:1 (105, both mantels) - bust of a long, pale, narrow-faced
# officer turned slightly to the viewer's right. A sweeping black bicorne with a tiny
# gold badge hides his eyes. Thin dark moustache, high black collar, charcoal uniform,
# two brass buttons and a small gold decoration against a dusty blue-grey ground.
