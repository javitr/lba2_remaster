"""Library 8. Stonework and furniture of the Grand Hotel, Otringal."""
from math import ceil, cos, hypot, pi, sin
import random

import bmesh
from mathutils import Vector

from house_kit import M, Nodes, P, add, box, felt, frame, glow, lathe, paint, rod, smooth_profile, solid, varnished
from house_parts import LAMPS, ring, wall


def mineral(name, colours, scale, warp):
    n = Nodes(name)
    p = n.uv(1, 1, "Object")
    bed = n.noise(p, scale, 6, .56, warp)
    grain = n.noise(p, 31, 4)
    colour = n.ramp(bed, *zip((.28, .46, .51, .53, .72), colours))
    return n.done(n.surface(colour, .54, n.bump(grain, .24, .012, n.bump(bed, .48, .035))))


def materials():
    M.update(
        basalt=mineral("basalt", ("16170F", "292A22", "3A3B31", "1D1E18", "4B4C40"), 4.7, 1.8),
        marble=mineral("marble", ("56777F", "66878D", "6B8C92", "7A979A", "5D7E86"), 1.35, 2.4),
        slate=paint("slate", "1A272C", .6), dado=paint("dado", "4A7075", .55, .15, bump=.3, dirt=.3), cut=paint("cut", "DFD7C6", .52, dirt=.22),
        fret=paint("fret", "1D2A2B", .43, .23, bump=.46), band=paint("band", "314749", .38, .32),
        pile=felt("pile", "79503C", "B67F60"), sill=felt("sill", "583721", "855735"),
        ebony=varnished("ebony", "151216", "30282A", "524448"),
        jet=paint("jet", "393439", .26, .36, bump=.1, coat=.5),
        pewter=paint("pewter", "797872", .28, .7),
        opal=glow("opal", "FFF7E9", 2.1), bone=paint("bone", "FAF7EB", .36, coat=.25, dirt=.07),
        suede=felt("suede", "806C65", "B7A598"), hide=paint("hide", "EBC29A", .49, bump=.22, dirt=.12),
        welt=paint("welt", "B58261", .55), urn=paint("urn", "A08543", .29, .72, bump=.42, coat=.4),
        twig=paint("twig", "756044", .65), pearl=paint("pearl", "F5F1D9", .55, dirt=.09),
        silver=paint("silver", "C4C8BF", .63, dirt=.16))


def carpet(x, y, z, w, d, mat="pile"):
    box("carpet", x, y-.16, z, x+w, y, z+d, mat, .004, carve=False)


def stone(side, c, lo, hi, bottom, top, mat="basalt"):
    """One brick thick, c is the greater coordinate across the wall."""
    with frame(c-1, 0, lo, 1, hi-lo) if side == "x" else frame(lo, 0, c-1):
        box("stone", 0, bottom, 0, hi-lo, top, 1, mat, .009, carve=False)


def crest(side, c, level, profile, inward):
    """Thin chipped parapet. Each pair is distance along the wall and rise above the cut."""
    def at(u, h, d):
        v = c + d*inward
        return (v, level+h, u) if side == "x" else (u, level+h, v)

    for mat, path, width in (
            ("basalt", [(profile[0][0], -.04), *profile, (profile[-1][0], -.04)], .105),
            ("cut", profile + [(u, h-.084) for u, h in reversed(profile)], .116)):
        solid("broken_edge", *[[at(u, h, d) for u, h in path] for d in (0 if mat == "basalt" else -.006, width)],
              mat, bevel=.006, carve=False)


def return_edge(side, c, u, low, high, sign):
    """The cut turns down the end of the wall. Two light lips enclose a dark reveal."""
    def point(a, y, depth):
        b = u + sign*a
        return (depth, y, b) if side == "x" else (b, y, depth)

    profile = [(0, low), (.28, low+.22), (.09, low+.87), (.34, low+1.18),
               (.12, low+1.94), (.23, low+2.25), (.08, low+2.9),
               (.37, low+3.32), (.18, low+3.96), (.29, low+4.4),
               (.11, low+5), (.31, low+5.25), (.06, low+5.93),
               (.24, low+6.32), (.12, low+7.13), (.33, low+7.44)]
    profile = [(a, y) for a, y in profile if y < high-.15] + [(.24, high)]
    for face, direction in ((c, -1), (c-1, 1)):
        for path, mat, width in (([(-.02, low), *profile, (-.02, high)], "basalt", .1),
                                 (profile + [(a-.045, y) for a, y in reversed(profile)], "cut", .11)):
            solid("broken_return", *[[point(a, y, face+direction*d) for a, y in path]
                                    for d in (-.005 if mat == "cut" else 0, width)], mat, bevel=.004, carve=False)


def panel(side, c, lo, hi, base):
    """Three-brick dado blocks. Crossed splines inside lozenges and a short pierced frieze."""
    layers = [(0, .22, "band", .055), (.22, 4.35, "dado", 0), (4.35, 4.48, "fret", .05),
              (4.48, 5.57, "dado", 0), (5.57, 5.7, "band", .045), (5.7, 5.92, "dado", .09),
              (5.92, 6, "fret", .044), (6, 9, "marble", 0)]
    wall(side, c, lo, hi, [(base+a, base+b, m, d) for a, b, m, d in layers])
    bm = bmesh.new()

    def bar(a, b, width, depth):
        # A partial last block ends flush against the perpendicular return.
        if a[0] > b[0]:
            a, b = b, a
        if a[0] >= hi:
            return
        if b[0] > hi:
            b = hi, a[1]+(b[1]-a[1])*(hi-a[0])/(b[0]-a[0])
        dx, dy = b[0]-a[0], (b[1]-a[1])/2
        k = width/hypot(dx, dy)
        ends = []
        for u, h in (a, b):
            row = []
            for t, d in ((-1, 0), (0, .75), (1, 0), (0, -.75)):
                s, y, f = u-t*dy*k, base+h+2*t*dx*k, c+depth+d*width
                row.append(bm.verts.new(P(f, y, s) if side == "x" else P(s, y, f)))
            ends.append(row)
        p, q = ends
        for i in range(4):
            bm.faces.new((p[i-1], p[i], q[i], q[i-1]))
        bm.faces.new(p)
        bm.faces.new(q)

    for step, mid, height, count, weight in ((1.5, 2.28, 1.98, 9, .044), (.75, 5.02, .49, 2, .029)):
        for i in range(ceil((hi-lo)/step)):
            x = lo+(i+.5)*step

            def pos(s, t):
                return x+.475*step*(s-t), mid+height*(s+t-1)
            for j in range(count+1):
                f = j/count
                border = j in (0, count)
                w = weight if border else .016
                bar(pos(f, 0), pos(f, 1), w, .054 if border else .032)
                bar(pos(0, f), pos(1, f), w, .054 if border else .022)
            if count > 2:
                for s in (-1, 1):
                    for t in (-1, 1):
                        corner = (x+s*.73, mid+t*1.93)
                        bar(corner, (x+s*.36, mid+t*1.03), .037, .04)
                        bar((x+s*.73, mid+t*.66), (x+s*.27, mid+t*1.94), .024, .031)
    add("lattice", bm, "fret")


def spindle(x, y, z, height, beads, scale=1):
    """Turned posts common to bed, wardrobe and chairs. Heights relative to the foot."""
    def turn(name, path):
        lathe(name, (x, z), [(scale*r, y+h) for r, h in smooth_profile(path, 4)], "jet", 32)
    turn("bell_foot", [(0, 0), (.35, .01*scale), (.38, .1*scale), (.31, .19*scale),
                       (.18, .27*scale), (.16, .43*scale), (.095, .55*scale)])
    rod("shaft", (x, y+.38*scale, z), (x, y+height-.37*scale, z), .092*scale, "jet")
    for h in beads:
        turn("bead", [(.09, h-.46*scale), (.14, h-.36*scale), (.13, h-.3*scale),
                      (.205, h-.18*scale), (.225, h), (.2, h+.2*scale),
                      (.125, h+.32*scale), (.14, h+.38*scale), (.09, h+.43*scale)])
    turn("finial", [(r, height-h*scale) for r, h in
                    ((.09, .83), (.15, .73), (.29, .58), (.28, .45), (.13, .32), (.105, .13), (0, 0))])


def standard(x, y, z):
    c = x, z
    def shape(name, p, mat):
        lathe(name, c, [(r, y+h) for r, h in smooth_profile(p, 4)], mat, 56)
    shape("lamp_base", [(0, 0), (.49, .02), (.54, .12), (.48, .28), (.24, .38),
                        (.17, .55), (.09, .62), (.075, 1), (.072, 4.84), (.16, 5.08)], "jet")
    for h, r in ((.22, .49), (.58, .12), (4.83, .103), (5.03, .17)):
        ring("lamp_fillet", (x, y+h, z), r, .017, "pewter")
    shape("opal_globe", [(0, 4.95), (.21, 5.03), (.28, 5.32), (.22, 5.76), (.18, 6.84), (0, 7)], "opal")
    for h, r in ((5.76, .49), (6.28, .38), (6.79, .265)):
        shape("milk_glass", [(.15, h-.24), (r*.89, h-.13), (r, h), (.82*r, h+.23),
                             (.52*r, h+.32), (0, h+.35)], "bone")
        ring("lit_rim", (x, y+h-.07, z), r*.98, .026, "opal")
    LAMPS.append(((x+.32, y+5.52, z+.26), .85, .36))


def stool(x, y, z, turn):
    with frame(x, y, z, turn):
        for a in (.21, .79):
            for b in (.21, .79):
                spindle(a, 0, b, 3.94 if b < .5 else 1.42, (1.26, 2.49, 3.36) if b < .5 else (), .51)
        for h in (2.49, 3.36):
            rod("rung", (.21, h, .21), (.79, h, .21), .044, "jet")
        lathe("seat", (.5, .5), [(0, .98), (.4, 1.01), (.48, 1.13), (.48, 1.25), (.39, 1.3)], "jet")
        lathe("pad", (.5, .5), smooth_profile([(.4, 1.24), (.41, 1.3), (.36, 1.38), (.15, 1.41), (0, 1.39)]), "suede")
        ring("seat_rim", (.5, 1.29, .5), .433, .016, "pewter")


def armchair(x, y, z, turn):
    with frame(x, y, z, turn, 2, 2):
        for a in (.22, 1.78):
            for b in (.23, 1.77):
                spindle(a, 0, b, .71, (), .49)
        box("apron", .1, .34, .1, 1.9, .92, 1.9, "ebony", .055)
        box("seat_pad", .28, .81, .27, 1.72, 1.46, 1.96, "hide", .102, carve=False)
        for a in (.24, 1.76):
            box("rolled_arm", a-.23, .36, .34, a+.23, 2.7, 1.99, "hide", .146, carve=False, segments=8)
            for s in (-1, 1):
                rod("arm_seam", (a+s*.229, .81, .58), (a+s*.229, .81, 1.75), .012, "welt")
        back = box("padded_back", .23, .57, .025, 1.77, 3.94, .64, "hide", .19, carve=False, segments=9)
        for v in back.data.vertices:
            h = 2*v.co.z-y
            v.co += (P(0, 0, 1)-P(0, 0, 0))*(3.94-h)*.084
        for a in (.38, 1.62):
            rod("back_seam", (a, 1.35, .855), (a, 3.52, .66), .012, "welt")


def tree(x, y, z, seed=79):
    """Gilt pot and a spray of weeping silver branches. One mesh for all folded leaves."""
    rng = random.Random(seed)
    lathe("urn", (x, z), [(r, y+h) for r, h in smooth_profile([
        (0, 0), (.23, .01), (.27, .14), (.39, .74), (.4, 1.37), (.31, 1.94),
        (.39, 2.09), (.39, 2.22), (.32, 2.28), (.28, 2.15), (0, 2.05)], 6)], "urn")
    for h, r in ((.13, .27), (1.83, .34), (2.18, .39)):
        ring("gilt_band", (x, y+h, z), r, .022, "gold")
    lathe("soil", (x, z), [(.29, y+2.14), (0, y+2.17)], "grout")
    bm = bmesh.new()

    def leaf(at, t):
        p = P(*at)
        a = Vector((cos(t), sin(t), rng.uniform(-1.6, .62))).normalized()*rng.uniform(.13, .295)
        w = Vector((-sin(t), cos(t), rng.uniform(-.6, .6)))*rng.uniform(.026, .063)
        base, tip = bm.verts.new(p), bm.verts.new(p+a)
        mid = p+.46*a
        fold = bm.verts.new(mid+Vector((0, 0, .028)))
        for s in (-1, 1):
            edge = bm.verts.new(mid+s*w)
            f = bm.faces.new((base, edge, tip, fold) if s > 0 else (base, fold, tip, edge))
            f.material_index = rng.randrange(3)

    for i in range(20):
        t = i*2.4
        reach = rng.uniform(.72, 1.18) if i < 15 else rng.uniform(.24, .65)
        high = rng.uniform(5.5, 7.24) if i < 15 else rng.uniform(7, 8.42)
        fall = rng.uniform(.8, 3.64)
        last = (x, y+2.1, z)
        for j in range(1, 14):
            f = j/13
            d = reach*(.09+.91*sin(f*pi*.58)**2)
            h = 2.1+(high-2.1)*sin(f*pi*.68)-fall*max(0, (f-.69)/.31)**1.6
            q = (x+d*cos(t)+.046*sin(j), y+h, z+d*sin(t)+.04*cos(j))
            rod("branch", last, q, .026-.019*f, "twig")
            if j >= 5:
                for k in range(5):
                    leaf(tuple(a+(b-a)*k/5 for a, b in zip(last, q)), t+k*2.4+rng.random())
            last = q
    obj = add("silver_leaves", bm, "pearl")
    for mat in ("silver", "bone"):
        obj.data.materials.append(M[mat])
