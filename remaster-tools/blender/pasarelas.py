"""Room 104, the throne above the suspended village.

blender -b --factory-startup -P pasarelas.py -- --out DIR [--samples N]
    [--crop X0 Y0 X1 Y1] [--light] [--sprite 263|264]
"""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, box, felt, paint, rod, scene, sheet, woven
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import bead, hose
from pasarela_parts import (basket, bridge, cluster, deck, lamp_frame, lantern, log,
                            pavilion, planks, spindle, spire, trumpet)

WINDOW = (-1088, 16, 272, 1048)
a = options()
sin, cos, pi = math.sin, math.cos, math.pi
M.update(
    velvet=felt("crimson velvet", "65040A", "B51113", .22),
    runner=woven("madder", "4E0306", "700806", 39),
    piping=paint("piping", "471412", .58, bump=.43),
    braid_red=paint("red silk", "B82114", .51, bump=.37),
    nickel=paint("black nickel", "615854", .28, .71, .15, .19))


# -------------------------------------------------------------- the village
# 3-7, 9-13, 32, 34, 62-65, 68, 77, 79, 107. A cell names the top
# of the entire trestle, including any short extensions underneath.
for z, row in (
        (24, ((15, 12), (19, 12), (23, 12))),
        (28, ((15, 12), (19, 11), (23, 12))),
        (32, ((11, 8), (15, 10), (19, 10), (23, 10), (27, 10), (35, 10), (39, 10))),
        (36, ((11, 6), (19, 10))),
        (40, ((11, 4), (19, 10), (27, 10), (31, 8))),
        (44, ((11, 2), (19, 2), (23, 4), (27, 6), (31, 8))),
        (52, ((19, 2),)), (56, ((19, 2),)), (60, ((19, 2),))):
    for x, y in row:
        slope = x == 19 and z in (28, 32)
        deck(x, y, z, ladder=(x, z) == (19, 40), surface=not slope)
        if slope:
            # 67 fills only the middle two bricks. Leave a step on each side.
            for edge in (19, 22):
                planks(edge, y, z, 1, 4)
            planks(20, y+1, z, 2, 1, -1)
            planks(20, y, z+1, 2, 3)

# 1, 2. The fifth bridge belongs to actor 17.
for x, y, z in ((28, 10, 36), (20, 2, 48)):
    bridge(x, y, z)
for x, y, z in ((23, 10, 41), (15, 2, 45)):
    bridge(x, y, z, True)

# 14-19. The two outer rails on the right share their middle hook.
for x, y, z in ((10.5, 8, 32), (10.5, 4, 40), (18.5, 10, 40), (18.5, 2, 52)):
    lamp_frame(x, y, z, 0, 1, reverse=True)
lamp_frame(31, 8, 39.5, 1, 0)
lamp_frame(35.5, 8, 41, 0, 1, length=7, middle=(3.5,))
for args in ((10.5, 12, 34.5, 14), (18.5, 14, 42.5, 14), (35.5, 12, 43.5, 14),
             (33.5, 12, 39.5, 15), (10.5, 8, 42.5, 15),
             (35.5, 12, 46.5, 16), (18.5, 6, 54.5, 16)):
    lantern(*args)

# 21, 33, 71, 72.
for x, y, z in ((33, 8, 40), (34, 8, 40), (34, 8, 41),
                (11, 2, 46), (12, 2, 46), (12, 2, 47)):
    cluster(x, y, z)
for x in (17, 25):
    basket(x, 10, 38, 0)
for z in (26, 30):
    basket(13, 12, z, 1)
    basket(29, 12, z, -1)

pavilion(21, 2, 61)                # 41-44
pavilion(40, 10, 34, True)         # 45, 46, 50, 51

# 29-31. Only the visible banks. Two isolated clipped cells of 30 are black.
for x, y, z in ((6, 12, 20), (25, 11, 21)):
    spire(x, y, z, 4, 8, True)
    spire(x+4, y, z, 2, 10, True)
for x, y, z in ((6, 11, 22), (8, 10, 35), (5, 3, 37), (5, 0, 41)):
    spire(x, y, z, 4, 10)


# --------------------------------------------------------------- 67-70
def carpet(x, path):
    """Pairs of height and depth along the nap, from the near hem to the back."""
    def sample(u, v):
        f = v*(len(path)-1)
        i = min(int(f), len(path)-2)
        h, z = path[i]
        dh, dz = path[i+1][0]-h, path[i+1][1]-z
        return (x+2*u, h+(f-i)*dh+.008*sin(u*39)*sin(v*21), z+(f-i)*dz)
    sheet("carpet", sample, 34, len(path)-1, "runner", 2, len(path)*.15, .026)
    for edge in (0, 1):
        for inset, r, mat in ((.015, .024, "piping"), (.084, .017, "nickel"), (.14, .011, "braid_red")):
            hose([sample(abs(edge-inset*.5), k/(len(path)-1)) for k in range(len(path))], r, mat, 8)
    for h, z in (path[0], path[1]):
        rod("end braid", (x+.04, h, z), (x+1.96, h, z), .019, "nickel")


def hem(z, y):
    return [(y-.94, z+.026), (y-.8, z+.026), (y-.11, z+.026),
            (y+.034, z-.012), (y+.065, z-.09)]


def flight(z, y):
    return [(y+.065+i/12, z+1-i/12) for i in range(13)]


carpet(20, hem(44, 10)+flight(32, 10)+flight(28, 11)+[(12.065, 26.88)])


def banner(x):
    carpet(x, hem(32, 12)+flight(24, 12))

    def cloth(u, v):
        sag = sin(pi*u)**.64
        h = 13.065+v*(10.55-1.82*sag)
        fold = .105*sin(27*v+3*sag)*v**5*sag+.021*sin(19*u)*v
        return x+2*u, h, 24+fold

    sheet("standard", cloth, 48, 96, "velvet", 2, 5, .033)
    for i in (0, 1):
        rod("staff", (x+2*i, 13, 23.965), (x+2*i, 23.63, 23.965), .057, "piping")
        bead((x+2*i, 23.64, 23.965), .209, "nickel")
        for u, r, mat in ((.045, .016, "nickel"), (.075, .013, "braid_red")):
            hose([cloth(abs(i-u), k/64) for k in range(60)], r, mat, 8)
    hose([cloth(k/48, 1) for k in range(49)], .032, "braid_red")
    # Raised five-horn badge, the same device as on the canvas shelters.
    p = (x+1, 18.06, 24.095)
    for dx, dh in ((-.54, .38), (-.43, 1.02), (0, 1.33), (.43, 1.02), (.54, .38)):
        trumpet(p, (x+1+dx, 18.06+dh, 24.11), .131)
    bead(p, .169, "soot", 1.2)


for x in (16, 24):
    banner(x)


# ------------------------------------------------------------ 52-56, 61
def bolster(p, q, radius, bands):
    spindle("roll", p, q, [(0, 0), (0, .7*radius), (.026, .95*radius), (.08, radius),
            (.5, radius*1.03), (.92, radius), (.974, .95*radius), (1, .7*radius), (1, 0)], "velvet", 36)
    for t in bands:
        spindle("clasp", p, q, [(t-.024, radius*.95), (t-.019, radius*1.05),
                (t+.019, radius*1.05), (t+.024, radius*.95)], "nickel", 32)


def throne():
    for x in (19.42, 22.58):
        rod("support", (x, 12, 24.41), (x, 22.72, 24.41), .182, "nickel")
        for lo, hi, r0, r1 in ((12, 16.33, .39, .24), (16.46, 18.1, .26, .21),
                               (18.14, 22.42, .37, .23)):
            def fold(u, v):
                t = 2*pi*u
                r = r0+(r1-r0)*v+.043*cos(8*t+.44*v)+.048*sin(pi*v)
                return x+r*cos(t), lo+(hi-lo)*v+.063*sin(5*t)*(1-v), 24.41+r*sin(t)
            sheet("gather", fold, 64, 18, "velvet", 2, 2, .024)
            for h in (hi-.07, hi+.06):
                ring("tie", (x, h, 24.41), r1+.022, .044, "nickel")
        side = 19 if x < 21 else 22
        box("arm", side+.07, 12, 25.04, side+.93, 14.24, 26.97, "velvet", .068, carve=False)
        bolster((side+.5, 14.16, 25), (side+.5, 14.16, 27), .437, (.105, .895))
        for z in (25.21, 26.79):
            for edge in (.068, .932):
                rod("arm trim", (side+edge, 12, z), (side+edge, 14.2, z), .035, "nickel")
    box("seat", 20, 12, 25, 22, 12.85, 26.67, "velvet", .095, carve=False)
    bolster((20, 12.48, 26.61), (22, 12.48, 26.61), .262, (.074, .926))

    def seat(u, v):
        return 20+2*u, 13-.11*sin(pi*u)*sin(pi*v)+.014*cos(40*v), 26.62-1.6*v
    sheet("pad", seat, 30, 40, "velvet", 2, 1.6, .077)
    for x in (20.15, 21.85):
        rod("seat trim", (x, 13, 26.61), (x, 13, 25), .035, "nickel")

    def crown(u, v):
        s, t = 2*u-1, 2*v-1
        h = 22.62+1.12*(1-s*s)*(1-t*t)
        h += .045*sin(22*s)*cos(19*t)*(s*s+t*t)
        return 21+1.59*s, h, 26-1.59*t
    sheet("baldachin", crown, 64, 64, "velvet", 3, 3, .11)
    for i in (0, 1):
        bolster(crown(i, 0), crown(i, 1), .26, (.3, .54, .82))
        bolster(crown(0, i), crown(1, i), .26, (.3, .54, .82))
        for j in (0, 1):
            bead(crown(i, j), .31, "nickel")
        hose([crown(k/64, abs(i-k/64)) for k in range(65)], .052, "nickel")
    bead(crown(.5, .5), .295, "nickel")


throne()
bpy.context.view_layer.update()
key = light("SUN", "key", (26, 30, 49), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (21, 9, 36))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*k, shadow_soft_size=size)
fill("8AA2BC", .40)


def extended():
    bridge(31, 10, 33, True)
    return (15871, 2314, 17919), (-100, 615, 50, 699)


def folded():
    # The loose logs twist as the bridge folds. The silhouette fixes both ends
    # in game pixels. Keep the far edge of each log in the actor's z interval.
    for i, (left, top, right, bottom) in enumerate((
            (101, 484, 145, 463), (108, 491, 152, 469), (114, 501, 158, 480),
            (118, 513, 157, 509), (121, 529, 159, 530), (118, 557, 159, 538),
            (118, 570, 160, 556), (121, 579, 161, 583))):
        x = 29.61+min(i, 3)*.255
        def end(u, v):
            z = x-u/24
            return x, (12*(x+z)-v)/15, z
        log(end(left, top), end(right, bottom))
    return (15104, 2816, 13056), (92, 454, 171, 593)


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {263: extended, 264: folded}[a.sprite]()
    # Both bridges are unmodified meshes in GameWorld coordinates.
    x0, y0, x1, y1 = window
    for o in set(scene.objects)-room:
        for vertex in o.data.vertices:
            x, nz, h = vertex.co
            u, v = 24*(x+nz), 12*(x-nz)-30*h
            if not (x0+1 < u < x1-1 and y0+1 < v < y1-1):
                raise ValueError(f"Sprite {a.sprite} touches border at {u}, {v}")
    for o in room:
        o.visible_camera = False
    bake(a, window, at=at)

# Painter's list: none. The standards use sculpted metal badges.
