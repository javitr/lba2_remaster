"""Library 4. Precast concrete, fittings and stores of the lunar base."""
import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

from house_kit import M, P, Nodes, add, box, frame, glow, lathe, paint, rod, solid, wood
from house_parts import LAMPS, ring

tau = math.tau


def aggregate(name, dark, mid, light, rough, relief, close=.16, rust=0):
    """Speckled concrete, dark wherever something stands close (ribs, joints, corners) and towards
    the foot of the building. Rust: brown patches, and runs down the sides."""
    n = Nodes(name)
    v = n.uv(1, 1, "Object")
    grain = n.noise(v, 34, 4, .7)
    c = n.ramp(n.noise(v, 5, 6, .68), (.26, dark), (.50, mid), (.76, light))
    c = n.mix(n.ramp(grain, (.30, .5), (.47, 0.0)), c, dark)
    c = n.mix(n.ramp(grain, (.56, 0.0), (.72, .45)), c, light)
    if rust:
        patch = n.math("MULTIPLY", n.ramp(n.noise(v, 1.9, 5, .6, .3), (.47, 0.0), (.62, 1.0)),
                       n.ramp(n.noise(v, 11, 4, .7), (.32, .45), (.56, 1.0)))
        m = n.new("ShaderNodeMapping")
        n.put(n.new("ShaderNodeTexCoord").outputs["Object"], m.inputs[0])
        m.inputs["Scale"].default_value = (8, 8, .5)
        runs = n.ramp(n.noise(m.outputs[0], 1, 3, .6), (.56, 0.0), (.68, .7))
        c = n.mix(n.math("MULTIPLY", n.math("MAXIMUM", patch, runs), rust), c, "5C4731")
    ao = n.new("ShaderNodeAmbientOcclusion", samples=10)
    ao.inputs["Distance"].default_value = close
    c = n.mix(n.ramp(ao.outputs["AO"], (.45, 1.), (.85, 0.)), c, "1D191E")
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.put(v, xyz.inputs[0])
    c = n.mix(n.ramp(xyz.outputs[2], (.0, .93), (.85, 0.)), c, "141116")
    return n.done(n.surface(c, rough, n.bump(grain, relief, .024)))


def ore(name):
    """The moon's green rock: fine upright splinters and pale lilac flecks."""
    n = Nodes(name)
    m = n.new("ShaderNodeMapping")
    n.put(n.new("ShaderNodeTexCoord").outputs["Object"], m.inputs[0])
    m.inputs["Rotation"].default_value = (.35, .2, 0)
    m.inputs["Scale"].default_value = (1, 1, .3)
    fine = n.noise(m.outputs[0], 17, 5, .72, .6)
    c = n.ramp(fine, (.30, "033331"), (.46, "0A6760"), (.58, "1B9682"), (.70, "55BFAA"))
    c = n.mix(n.ramp(n.noise(n.uv(1, 1, "Object"), 4, 3), (.35, .55), (.6, 0.0)), c, "02211F")
    c = n.mix(n.ramp(n.noise(m.outputs[0], 11, 6, .8, 1.2), (.53, 0.0), (.58, .8)), c, "8E879C")
    return n.done(n.surface(c, .6, n.bump(fine, .9, .05), spec=.35))


M.update(
    cast=aggregate("cast", "504A57", "686072", "7C7487", .8, .3),
    coping=aggregate("coping", "6B636C", "8A8092", "9D94A5", .72, .4, rust=.95),
    paving=aggregate("paving", "787084", "8D839A", "9F96AC", .7, .12, .10),
    basalt=ore("basalt"),
    joint=paint("joint", "423B48", .85), inset=paint("inset", "2C474D", .7, .1),
    alloy=paint("alloy", "9C9391", .42, .53, dirt=.4),
    blue_steel=paint("blue_steel", "779DA2", .34, .55, coat=.25),
    rail=paint("rail", "40717B", .42, .45), mesh=paint("mesh", "72D4D4", .34, .25, coat=.35),
    lid=paint("lid", "62585F", .5, .3), tyre=paint("tyre", "19171C", .38, bump=.12), amber=glow("amber", "FFB138", .95),
    neon=glow("neon", "B4FDFF", 1.15), ice=glow("ice", "3FDDEB", .9), orange=paint("orange", "F27C54", .45, coat=.2),
    louvre=paint("louvre", "A3948F", .55, .15, dirt=.35), reel=wood("reel", "33261F", "574437", "715C4B"),
    black=paint("black", "25212A", .33, .65))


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


def hose(points, r, mat, sides=14):
    """One smooth skin along a curve."""
    way = [P(*p) for p in points]
    bm = bmesh.new()
    rows, up = [], Vector((.3, .2, 1))
    for i, p in enumerate(way):
        t = (way[min(i + 1, len(way) - 1)] - way[max(i - 1, 0)]).normalized()
        up = (up - up.dot(t) * t).normalized()
        side = t.cross(up)
        rows.append([bm.verts.new(p + r * (math.cos(k * tau / sides) * up + math.sin(k * tau / sides) * side))
                     for k in range(sides)])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add("hose", bm, mat, smooth=True)


ROUND = .55     # radius of the fluted corners
CORNERS = set()  # (x, z) of the building's outer corners: walls stop short of them


def bend(x, z, r, start, turn, flutes=9, deep=.016):
    """Points of an arc about (x, z), in quarters from +x towards +z, with fine upright flutes."""
    n = max(1, round(flutes * 6 * abs(turn))) if flutes else round(16 * abs(turn))
    out = []
    for i in range(n + 1):
        t = (start + turn * i / n) * tau / 4
        q = r - (deep * (1 - abs(math.sin(math.pi * i / 6))) if flutes else 0)
        out.append((x + q * math.cos(t), z + q * math.sin(t)))
    return out


def prism(name, points, y, y1, mat, bevel=0):
    return solid(name, [(u, y, v) for u, v in points], [(u, y1, v) for u, v in points], mat, bevel=bevel, carve=False)


def arris(x, z, y, y1):
    """The rounded, finely fluted corner where a wall facing +x meets one facing +z."""
    r = ROUND
    prism("arris", [(x-.9, z-.9), (x-.15, z-.9), (x-.15, z-r)] + bend(x-r, z-r, r, 0, 1) +
          [(x-r, z-.15), (x-.9, z-.15)], y, y1, "cast")


def wall(way, face, start, end, top, bottom=0, thick=1):
    """The exposed plane faces +way. Each course is a rounded board over a dark groove."""
    if ((face, end) if way == "x" else (end, face)) in CORNERS:
        end -= ROUND
    def section(s):
        def point(d, h):
            return (d, h, s) if way == "x" else (s, h, d)
        pts = [point(face - thick, bottom)]
        for i in range(round((top - bottom) * 2)):
            y = bottom + i * .5
            pts.extend(point(face - d, y + h) for d, h in
                       ((.08, 0), (.08, .12), (.035, .17), (.008, .23), (0, .31), (.008, .39), (.035, .45), (.08, .49)))
        return pts + [point(face - .06, top), point(face - thick, top)]
    solid("ribbed_wall", section(start), section(end), "cast", bevel=.006, carve=False)


def cap(x, y, z, hollow=False):
    """Blocks 15 and 69. The drain trays have mitred corners and a stained bed."""
    if not hollow:
        box("coping", x+.008, y, z+.008, x+1.992, y+1, z+1.992, "coping", .028)
    else:
        plate("bed", x+.01, y, z+.01, x+1.99, y+.3, z+1.99, "cast")
        for i in range(4):
            with frame(x, y, z, i, 2, 2):
                edge = [(.01,.01), (1.99,.01), (1.89,.11), (.11,.11)]
                solid("lip", [(u,.1,v) for u,v in edge], [(u,1,v) for u,v in edge],
                      "coping", bevel=.013)


def post(x, z, top=10, bottom=4):
    """Fluted outside arris of a two-brick pier under a square cap."""
    wall("x", x+2, z, z+1.45, top, bottom)
    wall("z", z+2, x, x+1.45, top, bottom)
    plate("pier", x+.08, bottom, z+.08, x+1.2, top, z+1.2, "cast", .045)
    arris(x+2, z+2, bottom, top)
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
    plate("tile", x+.032, 1.45, z+.032, x+1.968, 2, z+1.968, "paving" if not grate else "coping", .016)
    if grate:
        plate("well", x+.18, 2, z+.16, x+1.82, 2.004, z+1.84, "black", 0)
        for i in range(8):
            v = z+.23+i*.22
            plate("slat", x+.17, 2.005, v, x+1.83, 2.035, v+.1, "cast", .005)
        for u in (.11,1.89):
            for v in (.11,1.89):
                bead((x+u,2,z+v), .04, "black", .36)


def bulkhead(x, z, y=6.85):
    """A round amber glass on an oval socket, under one upright and one level hoop."""
    ring("socket", (x+.03,y,z), .47, .07, "iron", (0,math.pi/2,0))
    bead((x+.1,y,z), .40, "amber")
    hoop = [i*math.pi/16 for i in range(17)]
    hose([(x+.06+.47*math.sin(t),y+.96*math.cos(t),z) for t in hoop], .036, "iron")
    for h in (-.14,.36):
        hose([(x+.06+.46*math.sin(t),y+h,z+.47*math.cos(t)) for t in hoop], .032, "iron")
    LAMPS.append(((x+1.0,y,z), .1, .3))


def crate(x, y, z, h=4, depth=2):
    """Pressed louvres on a welded angle frame."""
    w, d = 1.48, min(1.48, depth-.06)
    x, z = x+.26, z+(depth-d)/2
    plate("case", x,y,z,x+w,y+h,z+d,"tyre",.04)
    for u in (x,x+w):
        for v in (z,z+d):
            plate("angle", u-.059,y,v-.059,u+.075,y+h,v+.075,"louvre")
            for b in (y+.15,y+h-.15):
                bead((u+.05,b,v+.05), .036, "black")
    for i in range(round(h*2.5)+1):
        b = y+.07+(h-.14)*i/round(h*2.5)
        plate("slat", x,b-.069,z+d,x+w,b+.069,z+d+.072,"louvre")
        plate("slat", x+w,b-.069,z,x+w+.072,b+.069,z+d,"louvre")
    for i in range(8):
        u = x+w*i/7
        plate("strap", u-.047,y+h-.04,z,u+.047,y+h+.036,z+d,"louvre")


def drum(x, y, z, lying=False, size=None):
    """Rolled seams, reinforcing beads and a recessed head with a bung. Lying ones are the big kind:
    x, y, z is the centre of the far end, and they reach three bricks towards +x; size is (length, radius)."""
    long, r = size or (2.35, .82) if lying else (1.96, .57)
    turn = (0,math.pi/2,0) if lying else (0,0,0)
    def axis(t, offset=0):
        return (x+t,y-abs(offset)*1.2,z+offset) if lying else (x+offset,y+2*t,z)
    rod("tank", axis(0), axis(long), r, "blue_steel")
    for t in (.04,long*.34,long*.67,long-.02):
        ring("chime", axis(t), r, .04, "blue_steel" if lying else "alloy", turn)
    for t in () if lying else (.12,.18,.24,1.74,1.8,1.86):
        ring("pressing", axis(t), r, .013, "blue_steel", turn)
    rod("lid", axis(long-.01), axis(long+.01), r-.045, "lid")
    k = -.55 if lying else -.31
    rod("bung", axis(long+.01,k), axis(long+.065,k), .135, "rail")
    bead(axis(long+.06,k), .097, "mesh", .55)


def outcrop(x, z, length, bottom, top, seed, out=.66):
    """A face of splintered rock looking to +x, from (x, z) along z. Finer than the eye, ragged at the top."""
    fine, tall = 16, round((top - bottom) * 8)
    bm = bmesh.new()
    rows = []
    for j in range(tall + 1):
        row = []
        for i in range(length * fine + 1):
            t, s = j / tall, i / fine
            h = bottom + t * (top - bottom)
            big = noise.noise(Vector((s * .9 + seed, h * .4, seed * 3.7)))
            mid = noise.noise(Vector((s * 3.1 + h * .5, h * .9, seed * 1.9)))
            edge = noise.noise(Vector((s * 9 + h * 1.7, h * 2.1, seed * 5.1)))
            u = x + out + .24 * big + .2 * mid + .17 * edge + .25 * (1 - t) ** 4
            lift = t ** 6 * (.5 * noise.noise(Vector((s * 1.7, seed, 0))) + .45 * noise.noise(Vector((s * 7, seed, 4))))
            row.append(bm.verts.new(P(u, h + lift, z + s + .1 * edge * (0 < i < length * fine))))
        rows.append(row)
    for r, q in zip(rows, rows[1:]):
        for i in range(len(r) - 1):
            bm.faces.new((r[i], q[i], q[i+1], r[i+1]))
    o = add("ore_face", bm, "basalt")
    o.modifiers.new("rock", "SOLIDIFY").thickness = .55
