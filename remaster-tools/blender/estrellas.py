"""Room 26. The paths over the stars and the three guiding lights.

blender -b --factory-startup -P estrellas.py -- --out DIR [--paths | --sprite 422|423|424]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, box, glow, lathe, paint, rod, scene, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from cave_parts import grooved, linked, sweep

WINDOW = (-848, -96, 1552, 1472)
a = options(room_paths=True)
sin, cos, tau = math.sin, math.cos, math.tau

M.update(
    night=glow("night", "000000", 0),
    seam=glow("slate edge", "302B2C", .54),
    glint=glow("polished edge", "403C3C", .56),
    pearl=grooved("pearl moulding", "BBB7B4"),
    lead=paint("blackened silver", "484145", .34, .74, bump=.26),
    silver=paint("worn silver", "9C9A94", .32, .65, bump=.21),
    basalt=paint("polished basalt", "080709", .38, .82, bump=.09))


# 150 and 152. As in templo.py, but the columns have five different spans.
# Only the straight part of the flutes changes length.
def slab(x, y, z):
    box("square lip", x-1,y-.43,z-1, x+1,y-.004,z+1, "silver", .03, carve=False)
    box("cut", x-.955,y-.07,z-.955, x+.955,y,z+.955, "night", .012, carve=False)


def column(x, base, z, top):
    c = x,z
    slab(x, base, z)
    slab(x, top, z)

    def turn(name, y, profile, mat):
        lathe(name, c, [(r,y+h) for r,h in profile], mat)

    def radial(t, r, h):
        return x+r*cos(t), h, z+r*sin(t)

    turn("foot", base, [(0,0),(.72,0),(.76,.07),(.745,.21),(.65,.28),
                        (.59,.3),(.64,.39),(.64,.49),(.57,.57),(.5,.64)], "silver")
    turn("fillet", base, [(.54,.55),(.57,.61),(.56,.7),(.49,.75)], "lead")
    neck = top-3.88
    rings = []
    for h,depth in ((base+.61,0),(base+.75,.02),(base+.93,.06),
                    (neck-.27,.06),(neck-.08,.02),(neck,0)):
        rings.append([radial(t,.523-depth*abs(sin(6*t))**.64,h)
                      for t in (tau*j/144 for j in range(144))])
    sweep("fluted shaft", rings, "basalt")
    for j in range(12):
        t = tau*j/12
        rod("fillet", radial(t,.521,base+.71), radial(t,.521,neck-.1), .014, "silver")

    y = top-11
    turn("astragal", y, [(.49,6.94),(.535,6.98),(.56,7.1),(.55,7.23),
                         (.51,7.28),(.54,7.36)], "silver")
    turn("calyx", y, [(.51,7.2),(.54,7.65),(.62,8.52),(.75,9.43),
                      (.88,10.18),(.99,10.62)], "lead")
    for h,r in ((7.43,.55),(8.44,.63),(9.46,.77),(10.39,.96)):
        turn("cord", y, [(r-.04,h-.07),(r+.02,h-.04),(r+.03,h+.04),(r-.02,h+.09)], "silver")
    for tier in range(2):
        for j in range(12):
            t = (j+.5*tier)*tau/12
            rings = []
            for u,w,lift in ((0,.045,0),(.28,.14,.02),(.6,.21,.046),
                             (.78,.18,.085),(.91,.132,.115),(1,.015,.065)):
                h = 7.32+tier*1.25+u*1.72
                r = .535+.062*(h-7.2)+.019*(h-7.2)**2+lift
                rings.append([radial(t+w*b,r+q,y+h) for b,q in
                              ((-1,-.04),(-1,.005),(-.58,.03),(-.25,.014),
                               (0,.056),(.25,.014),(.58,.03),(1,.005),(1,-.04))])
            sweep("acanthus", rings, "silver")
    turn("echinus", y, [(.81,10.15),(.95,10.25),(.99,10.4),(.98,10.59)], "silver")


for z, middle, bridge in ((1,33,12),(43,43,14)):
    slab(middle, bridge, z)
    for x in (25,53,middle-2,middle+2):
        levels = (2,25) if x in (25,53) else (2,bridge-1,bridge,25)
        for base,top in zip(levels[::2], levels[1::2]):
            linked(("column",top-base), x,base,z, lambda: column(x,base,z,top))


# 151,153,161,162,179-186. Follow the outside edge clockwise.
# Offset both legs of every mitre by the same amount, even in a recess.
def border():
    def path(d):
        d = min(d, .999)  # Keep a hairline at the two narrowest returns.
        return [(24+d,2+d),(26+d,2+d),(26+d,d),(30-d,d),(30-d,2+d),
                (32+d,2+d),(32+d,d),(34-d,d),(34-d,2+d),(36+d,2+d),
                (36+d,d),(52-d,d),(52-d,2+d),(54-d,2+d),(54-d,42-d),
                (52-d,42-d),(52-d,44-d),(46+d,44-d),(46+d,42-d),
                (44-d,42-d),(44-d,44-d),(42+d,44-d),(42+d,42-d),
                (40-d,42-d),(40-d,44-d),(26+d,44-d),(26+d,42-d),(24+d,42-d)]

    beads = [(0,1.78)]
    for k in range(4):
        top = 2-.25*k
        beads += [(.25*k+.125-.095*cos(t),top-.19+.19*sin(t))
                  for t in (math.pi*m/8 for m in range(9))]
        beads.append((.25*k+.245,max(1,top-.42)))
    beads.append((1,1))
    roll = [(0,1.5),(.02,1.78),(.07,1.93),(.13,1.97),(.19,1.93),(.23,1.79),(.27,1.77),
            (.31,1.86),(.37,1.88),(.43,1.8),(.47,1.62),(.55,1.59),(.61,1.66),(.68,1.6),
            (.74,1.42),(.82,1.4),(.88,1.34),(.94,1.19),(1,1)]
    for i in range(len(path(0))):
        section = roll if i in (3,7,11,13,14,15,16,18,19,20,22,23,24,26) else beads

        def end(k):
            return [(path(d)[k][0],h,path(d)[k][1]) for d,h in
                    [(0,1.49), *(q for q in section if q[1] >= 1.5 or q[0] > .02), (1,.96)]]

        solid("moulding", end(i), end((i+1) % len(path(0))), "pearl", bevel=.008, carve=False)


border()


# 154,155. The two opposite edges that catch the light alternate.
# These flags have no visible risers. The black faces mask the sky below.
FLAGS = (
    (32,12,2), (42,14,4), (48,12,4), (28,12,6), (32,12,6), (36,12,6), (48,12,6),
    (26,14,8), (38,6,8), (42,8,8), (50,10,8), (28,12,10), (32,12,10), (36,12,10),
    (26,6,12), (38,6,12), (24,16,14), (26,6,16), (46,2,16), (50,2,16), (48,2,18),
    (26,6,20), (50,16,20), (36,4,22), (40,2,22), (44,2,22), (48,2,22), (26,4,24),
    (50,16,24), (24,4,26), (24,20,26), (28,4,26), (32,4,26), (36,4,26), (40,2,26),
    (48,2,26), (26,20,28), (42,16,28), (46,16,28), (50,16,28), (24,4,30), (28,4,30),
    (40,2,30), (44,2,30), (48,2,30), (26,4,32), (42,16,32), (42,16,36))
REVERSED = (
    (32,12,4), (44,14,4), (30,12,6), (34,12,6), (24,14,8), (28,12,8), (32,12,8),
    (36,12,8), (44,8,8), (48,10,8), (30,12,10), (34,12,10), (38,6,10), (50,10,10),
    (24,6,12), (24,16,12), (32,12,12), (36,6,12), (26,6,14), (50,12,14), (24,16,16),
    (32,10,16), (36,8,16), (40,6,16), (44,2,16), (48,2,16), (26,6,18), (24,18,20),
    (48,2,20), (42,2,22), (46,2,22), (50,16,22), (24,20,24), (36,4,24), (40,2,24),
    (48,2,24), (26,4,26), (30,4,26), (34,4,26), (50,16,26), (24,4,28), (24,20,28),
    (28,4,28), (40,2,28), (44,16,28), (48,2,28), (48,16,28), (42,2,30), (42,16,30),
    (46,2,30), (24,4,32), (28,4,32), (42,16,34), (42,16,38))

# Pairs of half ramps form a two-brick run. Store the height at the
# starting edge, including where another block cut off the underside.
RAMPS = {
    156: (
          (44,8,10), (44,6,12), (32,12,14), (44,4,14), (36,8,18),
          (40,6,18), (36,6,20), (40,4,20), (26,6,22), (42,16,40)),
    157: (
          (46,14,4), (34,10,16), (38,8,16), (38,4,26)),
    159: (
          (24,14,10), (50,10,12), (36,6,14), (50,12,16), (24,16,18),
          (50,14,18), (24,18,22)),
    160: (
          (40,6,8), (46,8,8), (28,6,16), (30,8,16)),
}


def paths():
    bm = bmesh.new()

    def face(points, index=0):
        f = bm.faces.new([bm.verts.new(P(*p)) for p in points])
        f.material_index = index

    for flags, side in ((FLAGS,0),(REVERSED,1)):
        for x,y,z in flags:
            def ring(d):
                return [(x+u,y,z+v) for u,v in ((d,d),(2-d,d),(2-d,2-d),(d,2-d))]
            outer, inner = ring(0), ring(.061)
            face(inner)
            for i in range(4):
                face((outer[i-1],outer[i],inner[i],inner[i-1]), 1+((i+side)%2))

    for block, runs in RAMPS.items():
        for x,y,z in runs:
            def point(u,v):
                dx,dz = (u,v) if block in (156,159) else (v,u)
                return x+dx, y+(-v if block in (156,157) else v), z+dz

            # Broken hairlines along both shoulders, inset into the slope.
            for left,right in ((0,.05),(.05,1.95),(1.95,2)):
                for start,end in ((0,.09),(.09,.85),(.85,1.22),(1.22,1.93),(1.93,2)):
                    ink = 0 if left == .05 else 2 if start in (.09,1.22) else 1
                    face((point(left,start),point(right,start),point(right,end),point(left,end)), ink)
    o = add("floating paths", bm, "night")
    for mat in ("seam","glint"):
        o.data.materials.append(M[mat])
    return o


# 218 (star field) and 219 (its black continuation). The floor itself
# supplies the entire depth pass. No glossy component, even at grazing angles.
for x,z,end,back in ((24,0,52,1),(53,0,64,1),(24,1,64,40),
                     (25,40,64,43),(24,43,64,59)):
    box("sky floor", x,0,z, end,1,back, "night", 0)

# Positions within the 152 by 86 pixel constellation, measured from its
# cropped top left corner. Only the seven larger stars have diffraction spikes.
POINTS = (
    (70,0,0), (68,6,0), (88,8,0), (64,10,0), (59,12,0), (102,12,0), (43,13,0), (62,13,1), (73,13,0),
    (76,14,0), (52,17,0), (59,18,0), (113,18,0), (114,18,0), (40,19,0), (82,19,0), (50,20,0), (32,21,0),
    (33,21,0), (101,22,0), (22,23,0), (27,23,0), (28,23,0), (89,23,0), (65,24,0), (48,25,0), (100,25,0),
    (34,26,0), (61,26,0), (28,27,0), (35,27,0), (44,27,0), (69,28,0), (93,28,0), (53,29,0), (28,30,0),
    (37,30,0), (115,30,0), (25,31,0), (72,31,0), (73,32,0), (116,32,0), (53,33,0), (56,33,0), (85,33,0),
    (35,34,0), (112,34,0), (15,35,0), (27,35,0), (28,35,0), (104,35,0), (12,36,0), (128,36,0), (77,37,0),
    (0,38,0), (7,38,0), (41,38,0), (62,38,0), (81,38,0), (68,39,0), (90,39,0), (136,40,0), (151,40,0),
    (69,41,0), (70,42,0), (48,43,0), (56,43,1), (60,44,0), (52,45,0), (60,45,0), (109,45,0), (36,47,0),
    (52,47,0), (52,48,0), (87,48,0), (5,49,0), (37,49,0), (42,49,0), (85,49,0), (90,49,0), (133,49,0),
    (62,50,0), (82,50,0), (16,51,0), (124,51,0), (130,51,0), (18,53,0), (63,53,0), (70,54,0), (21,55,0),
    (23,55,0), (71,55,0), (124,55,0), (125,55,0), (14,56,0), (115,56,0), (22,57,0), (30,58,0), (79,59,0),
    (100,60,0), (73,61,0), (76,61,0), (31,63,0), (46,63,0), (128,63,0), (131,63,0), (43,64,0), (78,65,0),
    (89,66,0), (56,67,0), (118,68,0), (58,69,0), (59,69,0), (117,69,0), (59,70,0), (115,70,0), (51,71,0),
    (108,72,0), (103,73,0), (72,74,0), (57,75,0), (83,77,0), (51,79,0), (63,79,0), (94,79,0), (57,80,0),
    (62,80,0), (68,80,0), (89,83,0),
    (73,11,1), (129,25,1), (54,49,2), (28,52,3), (103,52,2), (81,68,2), (71,83,4))

# Many 4 by 4 repeats were cut by neighbouring blocks. Each hex digit
# selects the surviving x cells of one row, low bit at (x,z), stride four.
PATCHES = (
    (30,0,0x0080), (31,0,0x0080), (32,0,0x0100), (36,0,0x0982), (40,0,0x0ff0), (44,0,0xcff2),
    (48,0,0x1192), (35,1,0x0ccc), (49,1,0xff33), (26,2,0x0006), (29,2,0xccc0), (33,3,0x33ff),
    (40,3,0x00c3), (49,3,0xcf00), (28,4,0x0800), (32,4,0x6100), (36,4,0xee60), (44,4,0x00c8),
    (48,4,0x0011), (27,5,0xefff), (41,5,0x0266), (43,6,0xecc8), (47,6,0x0fff), (49,6,0x0cc0),
    (29,7,0xefcc), (28,8,0x0010), (32,8,0xc806), (36,8,0x101e), (44,8,0x6600), (24,9,0xc222),
    (37,9,0xffff), (47,9,0x0003), (49,9,0xcccf), (26,10,0xfc08), (41,10,0x0088), (47,10,0xffff),
    (26,11,0xf000), (30,11,0x3302), (49,11,0xcc00), (24,12,0x6220), (32,12,0x0c00), (36,12,0x0041),
    (43,12,0x8cce), (39,13,0x2b11), (49,13,0xcc00), (47,14,0x008f), (27,15,0x008f), (31,15,0x2233),
    (33,15,0x1cce), (37,15,0x1910), (40,15,0xcc80), (24,16,0x0022), (26,16,0x003f), (44,16,0x8e70),
    (28,17,0x66ef), (49,17,0xffff), (25,18,0xefff), (35,18,0xee02), (31,19,0x1133), (42,19,0x0111),
    (43,19,0x0bff), (24,20,0x0c00), (28,20,0x0100), (40,20,0x6000), (43,20,0xe000), (29,21,0x0733),
    (32,21,0x0111), (35,21,0x00e0), (43,21,0xf000), (49,21,0x000f), (49,22,0x000f), (25,23,0x900e),
    (36,23,0x0007), (44,23,0xff80), (49,23,0xefff), (29,24,0x4702), (36,24,0x0006), (41,24,0x0003),
    (41,25,0x0f77), (49,25,0xff00), (32,26,0x0111), (33,26,0xceee), (44,27,0x00e6), (49,27,0xef00),
    (24,28,0x0020), (35,28,0xce40), (38,28,0x6028), (41,28,0x000e), (28,29,0x0007), (29,29,0x8800),
    (41,29,0xce02), (28,30,0x00de), (33,31,0x0ddc), (45,31,0x1fff), (49,31,0x0fff), (24,32,0xeffe),
    (28,32,0x3333), (35,32,0x08cc), (39,32,0xfff7), (30,33,0x3331), (32,33,0x1001), (41,33,0xfc40),
    (46,34,0x4677), (49,34,0x11ff), (39,35,0x1620), (24,36,0x0fee), (28,36,0x3333), (36,36,0x0070),
    (48,36,0x0200), (50,36,0x7777), (30,37,0x1111), (31,37,0xffff), (42,37,0x2333), (44,37,0xfff7),
    (35,38,0x00bd), (25,39,0xccf7), (29,39,0xff10), (33,39,0x3300), (38,39,0x00e6), (45,39,0xcc88),
    (49,39,0x37d0), (35,40,0x0ff7))


def sky():
    meshes = [bmesh.new() for _ in range(5)]
    for x,z,mask in PATCHES:
        for u,v,kind in POINTS:
            # Invert the isometric projection on y=1 at the pixel centre.
            dx = (v+3.5)/24 + (u-74.5)/48
            dz = (v+3.5)/24 - (u-74.5)/48
            if not mask & (1 << (int(dx)+4*int(dz))):
                continue
            bm = meshes[kind]
            rim = []
            for j in range(16):
                t = tau*j/16
                radius = (.54,.69,.79,.91,1.18)[kind]
                if kind >= 2 and j%4 == 0:
                    radius *= 1.7
                du,dv = radius*cos(t)/48,radius*sin(t)/24
                rim.append(bm.verts.new(P(x+dx+dv+du,1.004,z+dz+dv-du)))
            bm.faces.new(rim)

    stars = []
    for bm,tone in zip(meshes, ("49493D","747466","8C8C7E","A4A494","D6D6CA")):
        M[tone] = glow("fixed stars", tone, .72)
        stars.append(add("constellation", bm, tone))
    return stars


stars = sky()


# The sprites are ten-pointed blue stars. Split each ray along its ridge
# and graduate the facets out to the dark tips without any alpha falloff.
def guide(at, bounds):
    x0,y0,x1,y1 = bounds
    cx,cy = (x0+x1)/2,(y0+y1)/2
    r = (y1-y0)/2
    width = (x1-x0)/(.91*2*sin(tau/5))
    x,z = at[0]/512,at[2]/512
    bm = bmesh.new()

    def vertex(u,v):
        offset = (cx+u-24*(x-z))/48
        return bm.verts.new(P(x+offset,(12*(x+z)-cy-v)/15,z-offset))

    hub = vertex(0,0)
    previous = None
    for scale,colour in ((.09,0),(.18,1),(.34,2),(.56,3),(.79,4),(1,5)):
        ring = []
        for i in range(20):
            t = i*tau/20
            if i%2:
                length = .225*scale**.45
            else:
                length = scale*(1 if i%10 == 0 else .78 if i%10 in (2,8) else .91)
            ring.append(vertex(width*length*sin(t),-r*length*cos(t)))
        for i in range(20):
            edge = [ring[i-1],ring[i]]
            verts = [hub] + edge if previous is None else [previous[i-1],*edge,previous[i]]
            bm.faces.new(verts).material_index = colour
        previous = ring
    tones = ("E3FFFF","A0F5FF","5EC9FF","3886B9","205377","102437")
    for i,tone in enumerate(tones):
        M[tone] = glow("starlight", tone, 2.4 if i == 0 else 1.1)
    o = add("guiding star", bm, tones[0])
    for tone in tones[1:]:
        o.data.materials.append(M[tone])
    return at, (x0-4,y0-4,x1+4,y1+4)


bpy.context.view_layer.update()
key = light("SUN", "key", (-3,30,24), "FFF9F2", 1.9, angle=math.radians(20))
aim(key, (8,9,4))
for at,k,size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*k, shadow_soft_size=size)
# The characters stand over a black void that returns no light: theirs is stronger than the room's.
fill("B4B4AE", 1.1 if a.light else .3)
if a.paths:
    for o in scene.objects:
        o.visible_camera = False
    paths()
    bake(a, WINDOW)
elif a.sprite is None:
    bake(a, WINDOW, stars)
else:
    room = set(scene.objects)
    at,window = guide(*{
        422: ((13824,1024,13824), (-14,560,15,595)),
        423: ((26048,512,8704), (802,761,825,790)),
        424: ((22272,3584,2304), (927,348,946,371)),
    }[a.sprite])
    for o in room:
        o.visible_camera = False
    bake(a, window, at=at)

# Painter's list: none.
