"""Room 22, the pharmacy. Run in Blender with -- --out DIR [--samples N] [--light]."""
import math
import sys
from pathlib import Path

import bpy
import bmesh

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, box, frame, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import (arch, checked_floor, counter, display, globe_lamp, potted_plant,
                         post, register, shelf, stone_corner, stone_wall)

WINDOW = (-336, -192, 336, 336)
a = options()
FLOOR = 4
pi, sin, cos = math.pi, math.sin, math.cos
M.update(ceramic=paint("ceramic", "146DA9", .2, coat=.72, dirt=.22),
         celadon=paint("celadon", "51B8D7", .22, coat=.64),
         gunmetal=paint("gunmetal", "55747A", .28, .58, coat=.32),
         tonic=paint("tonic", "43934F", .16, coat=.8),
         pewter=paint("pewter", "8A9198", .29, .45),
         seat=paint("seat", "98231F", .32, bump=.22, coat=.48))


# The old 4x4 floor sprites carry little pairs of black tiles, some reversed.
inlays = {(18,2), (19,3), (6,5), (7,4), (4,14), (5,15), (10,17), (11,16),
          (16,14), (17,15), (8,20), (9,21)}
checked_floor(1, 1, 13, 13, FLOOR, lambda i,j: i in (0,23) or j in (0,23) or (i,j) in inlays)

# 1,2,57,58 and 33,34. The high returns finish in round posts above the low runs.
for side in ("x", "z"):
    stone_wall(side, .5, 1, 13, 3, 12)
    stone_wall(side, 13.5, 1, 2, 0, 6, False)
    post(side, 13.5, 1.5, 6, 12, backing=-1)
stone_wall("z", 13.5, 2, 13, 0, 6)
stone_wall("x", 13.5, 2, 6, 0, 6)
stone_wall("x", 13.5, 10, 13, 0, 6)
stone_wall("x", 13.5, 6, 10, 0, 3, False)
for u in (6,9):
    stone_wall("x", 13.5, u, u+1, 3, 4, False)
for x,z,sx,sz,h in ((1,1,-1,-1,12), (13,1,1,-1,12), (1,13,-1,1,12), (13,13,1,1,6)):
    stone_corner(x,z,sx,sz,0,h)
arch("x", 13.5, 8)


def rack(x, z, turn):
    """129/130. Single round bars between two steel straps bent back at the head."""
    with frame(x, FLOOR, z, turn, 2, 1):
        for u in (.23,1.77):
            bow = [(.15+.5*cos(i*pi/24),6.02+.95*sin(i*pi/24)) for i in range(13)]
            inner = [(.15+.36*cos(i*pi/24),6.02+.67*sin(i*pi/24)) for i in range(12,-1,-1)]
            profile = [(.65,0)] + bow + inner + [(.51,0)]
            solid("cheek", *[[(p,h,v) for v,h in profile] for p in (u-.068,u+.068)],
                  "violet", bevel=.013, carve=False)
            for h in (.26, 6.81):
                rod("mount", (u,h,0), (u,h,.57 if h < 1 else .2), .069, "iron")
        for i in range(11):
            h = .35+i*.603
            v = .58 if h <= 6.02 else .54
            rod("bar", (.22,h,v), (1.78,h,v), .061, "gunmetal")
            for u in (.23,1.77):
                rod("fastener", (u,h,v), (u,h,v+.086), .042, "petrol")


rack(7,1,0)
rack(1,7,1)
for start in (4,9):
    for top in (7,10):
        shelf(start, top, 1)
        shelf(1, top, start, turn=1)
for x,z in ((1,12),(12,1)):
    globe_lamp(x,FLOOR,z)
for i in (2,12):
    potted_plant(i-1,FLOOR,i-1,i)


def vase(x,z):
    """173. Hollow turquoise ware, a raised fern on the belly and a rolled mouth."""
    c = x,z
    profile = [(0,4),(.34,4),(.4,4.12),(.47,4.75),(.46,5.48),(.39,6.23),
               (.4,6.41),(.49,6.55),(.49,6.73),(.42,6.84),(.36,6.73),(.33,6.34),
               (.39,5.31),(.36,4.35),(0,4.3)]
    curve = smooth_profile(profile, 5)
    urn = lathe("urn", c, curve, "ceramic")
    outer = curve[:31]
    rim = lathe("rim", c, [(.493,6.58),(.502,6.66),(.493,6.71)], "celadon")
    for t in (pi/4, pi*1.25):
        def point(s,h,relief=.012):
            (r0,h0),(r1,h1) = next((a,b) for a,b in zip(outer,outer[1:]) if a[1] <= h < b[1])
            r = r0+(r1-r0)*(h-h0)/(h1-h0)+relief
            return x+r*cos(t+s), h, z+r*sin(t+s)
        for k in range(7):
            h = 4.52+k*.22
            rod("stem", point(0,h), point(0,h+.22), .03, "celadon")
            for sign in (-1,1):
                def frond(u,v):
                    w = sin(pi*u)
                    return point(sign*u*(.83-.04*k), h+.31*u+.135*w*(2*v-1), .006+.04*w*sin(pi*v))
                sheet("fern", frond, 12, 6, "celadon", thick=.022)
    return urn, rim


def stool(x,z):
    """48. Three tubular legs, piped red seat and padded back along the near wall."""
    c = x,z
    for i in range(3):
        t = i*2*pi/3+.28
        foot = (x+.39*cos(t),4.05,z+.39*sin(t))
        rod("leg", foot, (x+.32*cos(t),5.58,z+.32*sin(t)), .077, "nickel")
        rod("shoe", (foot[0],4,foot[2]), (foot[0],4.12,foot[2]), .08, "iron")
    lathe("seat", c, smooth_profile([(0,5.39),(.41,5.4),(.48,5.53),(.47,5.87),(.37,5.97),(0,6)],4), "seat", 48)
    lathe("piping", c, [(.48,5.61),(.49,5.66),(.48,5.7)], "leather_red", 48)
    for s in (-1,1):
        rod("stay", (x+s*.31,5.43,z+.24), (x+s*.36,6.63,z+.36), .039, "nickel")
    def pad(u,v):
        t = (u-.5)*2.34
        return x+.49*sin(t),6.36+.57*v+.07*cos(t),z+.25+.14*cos(t)
    sheet("back", pad, 24, 6, "seat", thick=.12)
    for i in range(16):
        rod("welt", pad(i/16,1), pad((i+1)/16,1), .024, "leather_red")


for z in (6.5,9.5):
    pot = vase(12.5,z)
for x in (5.5,8.5):
    stool(x,12.5)

# 60-65,68. The trays are baked in the scenery. The loose pickups are actors.
counter(3, FLOOR, 6, 7)
display(4.5,7,7.5)
display(9.5,7,7.5,red=True)
register(7,7,7)


def medicine(x,z,r,h,mat,neck):
    """92. Stoppered flasks, squat at the left and long-necked on the right."""
    profile = [(0,0),(.72,0),(1,.19),(.95,.65*neck),(.62,.86*neck),
               (.23,neck),(.22,.91),(.31,.94),(.28,.97),(.12,.97)]
    lathe("flask", (x,z), smooth_profile([(r*s,7+h*v) for s,v in profile],4), mat, 32)
    lathe("bung", (x,z), [(.24*r,7+.94*h),(.36*r,7+h),(0,7+h)], "rim", 24)


for args in ((5.29,7.38,.21,1.68,"pewter",.77), (5.36,7.81,.19,1.43,"pewter",.78),
             (5.84,7.38,.16,1.46,"tonic",.47), (5.86,7.78,.17,1.29,"tonic",.51),
             (6.21,7.48,.21,1.57,"tonic",.44), (6.69,7.43,.22,.85,"violet",.76)):
    medicine(*args)

bpy.context.view_layer.update()
key = light("SUN", "key", (13,30,17), "FFF4E8", 1.5, angle=math.radians(15))
aim(key, (10,9,3))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD3A2", 92*k, shadow_soft_size=size)
fill("A9ABB2", .5)


def umbrella():
    # Keep the second vase's mouth, clipped on the same three edges as the sprite.
    for o in pot:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for point, normal in (((56/24,0,0), (-1,-1,0)), ((84/24,0,0), (1,1,0)),
                              ((0,0,-168/30), (12,-12,-30))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=point, plane_no=normal, clear_outer=True)
        bm.to_mesh(o.data)
        bm.free()
        o.visible_camera = True

    # Tied folds and a crook bent in the plane facing the camera.
    def folds(u,v):
        t = 2*pi*u
        r = (.11+.10*v+.014*cos(9*t)) * (1-.18*sin(pi*v)**6)
        return 12.46-.11*v+r*cos(t), 6.62+.88*v+.046*cos(9*t), 9.54+r*sin(t)
    sheet("umbrella", folds, 72, 12, "leather_tan", thick=.009)
    lathe("strap", (12.4,9.54), [(.15,7.02),(.155,7.12)], "arm")
    hook = [(12.46,6.7,9.54)]
    for i in range(21):
        t = pi*i/20
        hook.append((12.1+.095*cos(t), 8.5+.28*sin(t), 9.55-.095*cos(t)))
    hook.append((12.005,8.24,9.645))
    for p,q in zip(hook,hook[1:]):
        rod("crook", p, q, .033, "arm")
    for x,z,dx,h,mat in ((12.33,9.61,-.14,7.86,"linen"), (12.57,9.43,.08,7.99,"cream"),
                         (12.62,9.57,.14,7.62,"linen")):
        def roll(u,v):
            t = 3.8*pi*u
            r = .044+.041*u
            return x+dx*v+r*cos(t), 6.62+(h-6.62)*v, z+r*sin(t)
        sheet("roll", roll, 48, 3, mat, thick=.008)
    return (6574, 1792, 5089), (52, 123, 88, 172)


if a.sprite is None:
    bake(a, WINDOW)
else:
    for o in set(scene.objects):
        o.visible_camera = False
    at, window = {130: umbrella}[a.sprite]()
    bake(a, window, at=at)

# No separate paintings in room 22. The jar labels are plain ruled white paper.
