"""Library 4. Precast concrete, fittings and stores of the lunar base."""
import math
import random

import bmesh
from mathutils import Matrix

from house_kit import M, P, Nodes, add, box, frame, glow, lathe, paint, rod, solid
from house_parts import LAMPS, ring

tau = math.tau


def aggregate(name, dark, mid, light, rough, relief, close=.16):
    """Speckled concrete, dark wherever something stands close: ribs, joints and corners."""
    n = Nodes(name)
    v = n.uv(1, 1, "Object")
    grain = n.noise(v, 21, 4, .67)
    c = n.ramp(n.noise(v, 6, 5, .6), (.30, dark), (.50, mid), (.72, light))
    c = n.mix(n.ramp(grain, (.26, .55), (.49, 0.0)), c, dark)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=10)
    ao.inputs["Distance"].default_value = close
    c = n.mix(n.ramp(ao.outputs["AO"], (.45, 1.), (.85, 0.)), c, "1D191E")
    return n.done(n.surface(c, rough, n.bump(grain, relief, .024)))


M.update(
    cast=aggregate("cast", "5B515C", "736873", "82767C", .78, .3),
    coping=aggregate("coping", "5E5055", "7F747F", "93878E", .68, .45),
    paving=aggregate("paving", "7A6F7B", "877C88", "948993", .62, .12, .10),
    basalt=aggregate("basalt", "04131C", "075151", "5CA091", .37, .95),
    joint=paint("joint", "423B48", .85), inset=paint("inset", "22353B", .58, .25),
    alloy=paint("alloy", "9C9391", .42, .53, dirt=.4),
    blue_steel=paint("blue_steel", "779DA2", .34, .55, coat=.25),
    rail=paint("rail", "40717B", .42, .45), mesh=paint("mesh", "72D4D4", .34, .25, coat=.35),
    tyre=paint("tyre", "19171C", .38, bump=.12), amber=glow("amber", "FFB532", 2.7),
    ice=glow("ice", "81F5FF", 2.2), orange=paint("orange", "FF703C", .4, coat=.2),
    oxide=paint("oxide", "85472C", .85, bump=.7), black=paint("black", "25212A", .33, .65))


def plate(name, x, y, z, x1, y1, z1, mat, radius=.012):
    return box(name, x, y, z, x1, y1, z1, mat, radius, carve=False)


def bead(at, r, mat, flat=1):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
    bm.transform(Matrix.Translation(P(*at)) @ Matrix.Diagonal((1, 1, flat, 1)))
    return add("bead", bm, mat, smooth=True)


def tube(points, r, mat):
    """Bent tubing with a circular section, including the elbows."""
    for p, q in zip(points, points[1:]):
        rod("tube", p, q, r, mat)
    for p in points[1:-1]:
        bead(p, r, mat)


def wall(way, face, start, end, top, bottom=0):
    """The exposed plane faces +way. Each course has a recessed lower lip."""
    def section(s):
        def point(d, h):
            return (d, h, s) if way == "x" else (s, h, d)
        pts = [point(face - 1, bottom)]
        for i in range(round((top - bottom) * 2)):
            y = bottom + i * .5
            pts.extend(point(face - d, y + h) for d, h in
                       ((.13, 0), (.13, .07), (.02, .15), (0, .27), (.02, .42), (.13, .49)))
        return pts + [point(face - .06, top), point(face - 1, top)]
    solid("ribbed_wall", section(start), section(end), "cast", bevel=.009, carve=False)
    if bottom == 0:
        with frame(face - 1 if way == "x" else start, 0, start if way == "x" else face - 1,
                   int(way == "x"), end - start):
            plate("foot", 0, 0, .5, end - start, .83, 1.013, "joint", .025)


def cap(x, y, z, hollow=False):
    """Blocks 15 and 69. The drain trays have mitred corners and a stained bed."""
    if not hollow:
        box("coping", x+.008, y, z+.008, x+1.992, y+1, z+1.992, "coping", .028)
    else:
        plate("bed", x+.01, y, z+.01, x+1.99, y+.14, z+1.99, "joint")
        for i in range(4):
            with frame(x, y, z, i, 2, 2):
                edge = [(.01,.01), (1.99,.01), (1.89,.11), (.11,.11)]
                solid("lip", [(u,.1,v) for u,v in edge], [(u,1,v) for u,v in edge],
                      "coping", bevel=.013)
    rnd = random.Random(100*x + z)
    for side in (0, 1):
        with frame(x, y, z, side, 2, 2):
            for _ in range(rnd.randrange(1, 5)):
                u = rnd.uniform(.13, 1.87)
                edge = [(u-.045,.95), (u+.06,.95), (u+.02,rnd.uniform(.33,.86))]
                solid("rust_run", [(a,b,1.98) for a,b in edge], [(a,b,1.997) for a,b in edge],
                      "oxide", bevel=0)


def post(x, z, top=10, bottom=4):
    """Fluted outside arris of a two-brick pier under a square cap."""
    wall("x", x+2, z, z+1.45, top, bottom)
    wall("z", z+2, x, x+1.45, top, bottom)
    plate("pier", x+.08, bottom, z+.08, x+1.68, top, z+1.68, "cast", .045)
    plate("corner", x+1.03, bottom, z+1.03, x+2, top, z+2, "cast", .17)
    for i in range(7):
        a = i*tau/24
        u, v = x+1.735+.265*math.cos(a), z+1.735+.265*math.sin(a)
        rod("flute", (u,bottom,v), (u,top,v), .026, "coping")
    cap(x, top, z)


def railing(width, height, mat="mesh"):
    for i in range(1, round(width*3)):
        u = width*i/round(width*3)
        plate("wire", u-.026, 0, -.026, u+.026, height, .026, mat, .006)
    for i in range(1, round(height*2)):
        h = height*i/round(height*2)
        plate("wire", 0, h-.05, -.018, width, h+.05, .035, mat, .006)


def window(x, z, width=4, turn=0):
    with frame(x, 5, z, turn, width):
        railing(width, 5.5)
        for u in (0, width-.11):
            plate("stile", u, 0, -.065, u+.11, 6, .065, "alloy")
        for h, end in ((0,.45), (5,6)):
            box("rail", 0,h,-.072,width,end,.072,"coping",.013)


def tile(x, z, grate=False):
    plate("tile", x+.026, 1.45, z+.026, x+1.974, 2, z+1.974, "paving" if not grate else "alloy", .016)
    if grate:
        plate("well", x+.18, 2, z+.16, x+1.82, 2.004, z+1.84, "iron", 0)
        for i in range(8):
            v = z+.23+i*.22
            plate("slat", x+.17, 2.005, v, x+1.83, 2.035, v+.082, "alloy", .005)
        for u in (.11,1.89):
            for v in (.11,1.89):
                bead((x+u,2,z+v), .04, "black", .36)


def bulkhead(x, z, y=6.85):
    """Amber oval behind two transverse hoops and a longitudinal guard."""
    plate("socket", x-.08, y-.95, z-.62, x+.09, y+.95, z+.62, "iron", .065)
    rod("glass", (x+.12,y,z-.29), (x+.12,y,z+.29), .42, "amber")
    for s in (-1,1):
        bead((x+.12,y,z+s*.29), .42, "amber")
        ring("guard", (x+.1,y,z+s*.32), .49, .054, "iron", (math.pi/2,0,0))
    tube([(x+.1+.49*math.sin(t),y,z+.31*math.copysign(1,math.cos(t))+.49*math.cos(t))
          for t in (i*math.pi/15 for i in range(16))], .045, "iron")
    LAMPS.append(((x+.84,y,z), .24, .32))


def crate(x, y, z, h=4, depth=2):
    """Pressed louvres on a welded angle frame."""
    w, d = 1.48, min(1.48, depth-.06)
    x, z = x+.26, z+(depth-d)/2
    plate("case", x,y,z,x+w,y+h,z+d,"tyre",.04)
    for u in (x,x+w):
        for v in (z,z+d):
            plate("angle", u-.059,y,v-.059,u+.059,y+h,v+.059,"alloy")
            for b in (y+.15,y+h-.15):
                bead((u+.05,b,v+.05), .036, "black")
    for i in range(round(h*2.5)+1):
        b = y+.07+(h-.14)*i/round(h*2.5)
        plate("louvre", x,b-.069,z+d,x+w,b+.069,z+d+.072,"alloy")
        plate("louvre", x+w,b-.069,z,x+w+.072,b+.069,z+d,"alloy")
    for i in range(8):
        u = x+w*i/7
        plate("strap", u-.047,y+h-.04,z,u+.047,y+h+.036,z+d,"alloy")


def drum(x, y, z, lying=False):
    """Rolled seams, two reinforcing beads and a recessed head with a bung."""
    def axis(t, offset=0):
        return (x+t,y+.28,z+offset) if lying else (x+offset,y+2*t,z)
    r = .61 if lying else .57
    rod("tank", axis(0), axis(1.96), r, "blue_steel")
    for t in (.04,.63,1.32,1.94):
        ring("chime", axis(t), r, .044, "alloy", (0,math.pi/2,0) if lying else (0,0,0))
    for t in (.12,.18,.24,1.74,1.8,1.86):
        ring("pressing", axis(t), r, .013, "blue_steel", (0,math.pi/2,0) if lying else (0,0,0))
    rod("lid", axis(1.95), axis(1.97), r-.045, "alloy")
    rod("bung", axis(1.97,-.31), axis(2.025,-.31), .135, "rail")
    bead(axis(2.02,-.31), .097, "mesh", .55)
