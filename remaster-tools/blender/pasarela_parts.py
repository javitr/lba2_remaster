"""Library 12. The suspended village, in grid bricks. No ground plane."""
import math
import random

import bmesh
from mathutils import Vector

from house_kit import M, Nodes, P, add, glow, lathe, paint, rod, sheet, wood, woven
from house_parts import LAMPS, ring
from base_parts import bead, hose
from desert_parts import turn
from mine_parts import repeat

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau


def basalt():
    # Keep even the glints very low against the black void.
    n = Nodes("wet basalt")
    p = n.uv(1, 1, "Object")
    v = n.noise(p, 3.8, 5, .62)
    c = n.ramp(v, (.32, "010207"), (.55, "060F19"), (.73, "2A4452"))
    return n.done(n.surface(c, .36, n.bump(v, .46, .06), spec=0))


M.update(
    split=wood("split cane", "643C2B", "A2705A", "D4AC94"),
    reed=wood("peeled cane", "8A5A42", "C4977C", "E4CAB2"),
    scuff=wood("chafed edges", "AC8A78", "CDB4A4", "E2D3C6"),
    spar=wood("spar", "392116", "75482B", "AE794B"),
    pole=wood("roundwood", "5C3E26", "936C48", "C49A6C"),
    cord=paint("hemp", "BAA48F", .89, bump=.78),
    knot=paint("tarred hemp", "665149", .86, bump=.65),
    shell=woven("shell", "DACDBE", "FFF8E9", 42),
    roof=woven("roof", "817773", "B1A89D", 42),
    pipe=paint("burnished horn", "736962", .31, .76, .12, .17),
    bell=paint("bell interior", "2C2628", .45, .55),
    lacquer=paint("oxblood", "780505", .5, coat=.15),
    moon=glow("silk light", "FFF0D8", 1.65),
    floss=paint("silk strand", "EFE9DD", .57, bump=.6, dirt=.12),
    fruit=paint("purple husk", "584960", .49, bump=.55, coat=.19),
    celadon=paint("celadon", "C0D58B", .33, bump=.52, coat=.26),
    pool=paint("still water", "A6DDE6", .13, .22, .04, .64, .02),
    basalt=basalt())


def spindle(name, a, b, profile, mat, sides=20):
    """Turn (fraction along axis, radius) around any pair of grid points."""
    p, q = P(*a), P(*b)
    axis = q - p
    u = axis.orthogonal().normalized()
    v = axis.normalized().cross(u)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    last = None
    for t, r in profile:
        row = [bm.verts.new(p + axis*t + r*(cos(k*tau/sides)*u + sin(k*tau/sides)*v))
               for k in range(sides)]
        if last is not None:
            for k in range(sides):
                j = (k+1) % sides
                face = bm.faces.new((last[k], last[j], row[j], row[k]))
                for loop, s, h in zip(face.loops, (k, k+1, k+1, k), (prev, prev, t, t)):
                    loop[uv].uv = (h*axis.length, s/sides)
        last, prev = row, t
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.00001)
    return add(name, bm, mat, smooth=True)


def pole(a, b, r=.12, mat="pole"):
    spindle("cane", a, b, [(0, 0), (0, .86*r), (.012, r), (.33, .97*r),
                            (.74, 1.02*r), (.99, r), (1, .84*r), (1, 0)], mat, 14)


def binding(a, b, r=.12, turns=5):
    """Wind a continuous cord, with a darker half hitch at each end."""
    p, q = Vector(a), Vector(b)
    d = q-p
    d.y *= .5
    u = d.orthogonal().normalized()
    v = d.normalized().cross(u)
    width = min(.035, d.length*.54/turns)
    pts = []
    for i in range(turns*12+1):
        angle = i*pi/6
        offset = (u*cos(angle)+v*sin(angle))*(r+width*.62)
        offset.y *= 2
        pts.append(tuple(p.lerp(q, i/(turns*12))+offset))
    rod("wrap", a, b, r+.004, "knot")
    hose(pts, width, "cord", 6)


def _mat(w, d, rise, variant):
    """One mesh for both courses. Hard, pale arrises catch the light."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rng = random.Random(331+variant)
    for layer, count in enumerate((w*3, d*2)):
        length, pitch = (d, w/count) if not layer else (w, d/count)
        for k in range(count):
            start = k*pitch + rng.uniform(.042, .064)
            end = (k+1)*pitch - rng.uniform(.042, .064)
            if layer:
                end -= .17
            lo, hi = rng.uniform(.001, .037), length-rng.uniform(.001, .037)
            offset = rng.uniform(0, 40)
            verts = []
            for h in (-.11, 0):
                for s, t in ((lo, start), (hi, start), (hi, end), (lo, end)):
                    x, z = (s, t) if layer else (t, s)
                    verts.append(bm.verts.new(P(x, rise*z/d+h-.106*(1-layer), z)))
            for ids in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                        (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                f = bm.faces.new([verts[j] for j in ids])
                f.material_index = layer
                for loop in f.loops:
                    p = loop.vert.co
                    loop[uv].uv = (offset+p[1-layer], p[layer]+p.z*.4)
    o = add("woven deck", bm, "split", .011, carve=False, segments=2)
    o.data.materials.append(M["reed"])
    o.data.materials.append(M["scuff"])
    o.modifiers["bevel"].material = 2


def planks(x, y, z, w=4, d=4, rise=0):
    repeat(_mat, x, y, z, w, d, rise, (x+2*z) % 3)


def _post(height, dark):
    mat = "door" if dark else "spar"
    for i in range(0, height, 2):
        top = min(i+2, height)
        pole((0, i, 0), (0, top, 0), .192, mat)
        if i:
            ring("node", (0, i, 0), .182, .015, "knot")


def _rail(dx, dz, dark):
    pole((0, 0, 0), (dx, 0, dz), .108, "door" if dark else "pole")
    for t in (.064, .832):
        binding((dx*t, 0, dz*t), (dx*(t+.104), 0, dz*(t+.104)), .108, 6)


def deck(x, y, z, ladder=False, surface=True):
    """Four by four trestle. An exposed front ladder replaces its usual braces."""
    if surface:
        planks(x, y, z)
    for i in (.5, 3.5):
        for j in (.5, 3.5):
            repeat(_post, x+i, 0, z+j, y, i+j < 4)
    for h in range(y-1, 0, -4):
        for t in (.5, 3.5):
            repeat(_rail, x+t, h, z+.5, 0, 3, t < 1)
            if not ladder or t < 1:
                repeat(_rail, x+.5, h, z+t, 3, 0, t < 1)
    if ladder:
        for h in range(1, y):
            repeat(_rail, x+.5, h, z+3.5, 3, 0, False)


def log(a, b):
    pole(a, b, .143)
    p, q = Vector(a), Vector(b)
    for t in (.054, .796):
        binding(tuple(p.lerp(q, t)), tuple(p.lerp(q, t+.15)), .143, 5)


def bridge(x, y, z, along_x=False, rise=0):
    """Twelve lashed logs between two landings, two bricks wide."""
    def at(t, s):
        h = y+rise*t-.08-.64*sin(pi*t)
        return (x+4*t, h, z+s) if along_x else (x+s, h, z+4*t)
    for i in range(12):
        t = (i+.5)/12
        log(at(t, .022), at(t, 1.978))
    for s in (.27, 1.73):
        hose([at(i/24, s) for i in range(25)], .062, "knot")


def lamp_frame(x, y, z, dx, dz, length=4, reverse=False, middle=()):
    """A pair of bent uprights fixed to the deck and two parallel spars."""
    sign = -1 if reverse else 1

    def at(t, h, out=0):
        return x+t*dx+sign*out*dz, y+h, z+t*dz-sign*out*dx
    for s in (-.29, .29):
        pole(at(0, 4.86, s), at(length, 4.86, s), .105)
    for t in (.5, *middle, length-.5):
        points = [at(t, -.16, -.55)]
        for i in range(9):
            a = i*pi/16
            points.append(at(t, .69-.85*cos(a), -.425+.425*sin(a)))
        hose(points+[at(t, 4.84)], .107, "pole")
        pole(at(t, 4.84, -.48), at(t, 4.84, .48), .116)
        for s in (-.29, .29):
            binding(at(t-.12, 4.86, s), at(t+.12, 4.86, s), .128, 4)


def lantern(x, top, z, kind):
    """Hollow spun silk with four suspension threads and a luminous lining."""
    r, height = {14: (.45, 3.9), 15: (.51, 3.45), 16: (.49, 3.05)}[kind]
    y = top-2.1
    for i in range(4):
        a = i*pi/2+pi/4
        rod("thread", (x+.4*cos(a), top+.8, z+.4*sin(a)),
            (x+.26*cos(a), y, z+.26*sin(a)), .014, "cord")
    ring("mouth", (x, y, z), .27, .036, "floss")
    def radius(t):
        return r*max(0, 1-(1.83*t-.83)**2)**.52
    lining = lathe("light", (x, z), [(radius(i/40), y-height*i/40) for i in range(40, -1, -1)], "moon", 40)
    lining.visible_shadow = False
    lathe("opening", (x, z), [(0, y-.26), (.27, y-.25), (.27, y)], "knot", 32)
    for s in (-1, 1):
        pts = []
        for i in range(481):
            t, a = i/486, s*i*tau/24
            q = radius(t)+.008
            pts.append((x+q*cos(a), y-height*t+.039*sin(3*a+9*t), z+q*sin(a)))
        hose(pts, .024, "floss", 6)
    LAMPS.append(((x, y-height*.47, z), .27, .44))


def basket(x, y, z, direction):
    """Railed cradles. The little green jars face -z, the silver dishes face either x direction."""
    jar = direction == 0
    for side in (-.81, .81):
        def at(t):
            return (x+side, y-.53, z+t) if jar else (x+t*direction, y-.53, z+side)
        pole(at(-1.04), at(2.04), .092)
        binding(at(-.96), at(-.68), .093)
    def cross(s):
        return (x+s, y-.51, z+.81) if jar else (x-direction*.81, y-.51, z+s)
    pole(cross(-1.02), cross(1.02), .1)
    for s in (-.82, .82):
        binding(cross(s-.13), cross(s+.13), .112)
    if jar:
        turn("jar", x, y, z, [(0, -3.84), (.4, -3.57), (.78, -2.54), (.87, -1.32),
             (.76, -.72), (.91, -.13), (.92, -.02), (.86, .02), (.7, -.42),
             (.61, -.69), (0, -.75)], "celadon")
        lathe("well", (x, z), [(0, y-.61), (.66, y-.61)], "fruit", 40)
        for i in range(16):
            a = i*tau/16
            hose([(x+r*cos(a), y+h, z+r*sin(a)) for r, h in
                  ((.38, -3.58), (.65, -3), (.8, -2.42), (.87, -1.43), (.76, -.74))],
                 .018, "celadon", 6)
    else:
        turn("silver dish", x, y, z, [(0, -3.77), (.21, -3.61), (.32, -3.12),
             (.48, -2.96), (.61, -2.28), (.8, -1.94), (.94, -.88), (.88, -.32),
             (.935, -.11), (.86, .02), (.74, -.12), (.65, -.55), (0, -.68)], "pipe")
        for r, h in ((.24, -3.47), (.46, -2.96), (.65, -2.26), (.88, -.12)):
            ring("lip", (x, y+h, z), r, .047, "soot")
        lathe("water", (x, z), [(.733, y-.19), (.66, y-.22), (0, y-.22)], "pool", 56)


def cluster(x, y, z):
    """Block 21. Three dimpled purple pods in a pyramid."""
    for dx, dy, dz in ((.28, .44, .7), (.72, .44, .3), (.5, 1.07, .5)):
        p = x+dx, y+dy, z+dz
        bead(p, .254, "fruit", .94)
        spindle("navel", p, (p[0]+.13, p[1]+.07, p[2]+.22),
                [(.86, .088), (1, .073), (.94, .036), (.92, 0)], "bell", 12)


def trumpet(p, q, r):
    """Flared metal trumpet with a rolled edge and a deep, dark throat."""
    spindle("trumpet", p, q, [(0, .057), (.42, .049), (.59, .065), (.74, r*.34),
            (.83, r*.46), (.91, r*.69), (.97, r*.97), (.995, r), (1, r*.92)], "pipe", 32)
    spindle("throat", p, q, [(1, r*.92), (.93, r*.64), (.84, r*.38),
            (.68, .046), (.41, .032), (.4, 0)], "bell", 32)


def pavilion(x, y, z, across=False):
    """An open-ended hexagonal canvas tube, on four splayed feet."""
    def at(s, h, t):
        return (x+t, y+h, z+s) if across else (x+s, y+h, z+t)
    outline = [(-1, .84), (1, .84), (1.99, 4), (1, 7), (-1, 7), (-1.99, 4)]
    for i, (s, h) in enumerate(outline):
        b, k = outline[(i+1) % 6]

        def cloth(u, v):
            slack = sin(pi*u)*sin(pi*v)
            return at(s+(b-s)*u+.018*slack*sin(v*19), h+(k-h)*u-.065*slack, 2*v-1)
        sheet("hide", cloth, 16, 20, "roof" if i in (0, 3) else "shell", 2, 2, .035)
        pole(at(s, h, -1), at(s, h, 1), .047)
        for t in (-1, 1):
            pole(at(s, h, t), at(b, k, t), .042, "spar")
            for j in range(6):
                a = (j+.5)/6
                rod("stitch", at(s+(b-s)*(a-.038), h+(k-h)*(a-.038), t),
                    at(s+(b-s)*(a+.038), h+(k-h)*(a+.038), t), .052, "floss")
    for s in (-1, 1):
        for t in (-.61, .61):
            foot = at(s*1.68, .04, t)
            pole(foot, at(s*1.35, 2.03, t), .194)
            ring("shoe", foot, .21, .03, "cord")
    turn("siren", x, y+7, z, [(0, 0), (.34, .03), (.31, .49), (.19, .97), (0, 1.06)], "lacquer")
    ring("foot", (x, y+7.08, z), .34, .038, "pipe")
    for s, h, t, r in ((0, 2.94, 0, .385), (-.94, 2.06, .12, .31),
                       (.94, 1.68, -.1, .26), (.13, 1.84, -.83, .276), (0, 1.45, .96, .25)):
        trumpet(at(0, 7.64, 0), at(s, 7+h, t), r)


def spire(x, y, z, width, height, along_x=False):
    """Tapered patches of dark, blistered rock behind the platforms."""
    rng = random.Random(127*x+z)
    bm = bmesh.new()
    for j in range(height//2):
        for i in range(width):
            u = i+.5+.15*(-1)**j
            h = 1+2*j
            if (not along_x and u > width*.55 and j >= height//2-1) or (
                    along_x and width == 4 and j == height//2-1 and i in (1, 2)):
                continue
            c = P(x+u, y+h, z+.52) if along_x else P(x+.52, y+h, z+u)
            verts = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)["verts"]
            phase = rng.random()*tau
            for vert in verts:
                a, b, d = vert.co
                q = .95+.065*sin(a*4+phase)*cos(b*3+d*4)
                lateral = q*(.63*(a if along_x else b)+.13*d)
                depth = q*.46*(b if along_x else a)
                vert.co = c+Vector((lateral, depth, d*q*1.21) if along_x else (depth, lateral, d*q*1.21))
    add("basalt", bm, "basalt", smooth=True)
