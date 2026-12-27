"""Desert Island interiors (library 5). Heights are half-bricks, radii are bricks."""
import math
import random

import bmesh

from house_kit import M, P, Nodes, add, box, lathe, paint, rod, sheet, smooth_profile
from house_parts import LAMPS, ring


def earth(name, dark, light, paving=False):
    """Burnished lime and sand with broad trowel strokes or fine mineral chips."""
    n = Nodes(name)
    v = n.uv(1, 1, "Object")
    strokes = n.new("ShaderNodeVectorMath", operation="MULTIPLY")
    n.put(v, strokes.inputs[0])
    strokes.inputs[1].default_value = (1, 1, 3.8)
    base = n.noise(strokes.outputs[0], 1.65, 5, .61, .38)
    grain = n.noise(v, 29, 3, .65)
    c = n.ramp(base, (.23, dark), (.76, light))
    c = n.mix(n.ramp(grain, (.26, .48 if paving else .22), (.39, 0.0)), c, "593E36")
    c = n.mix(n.ramp(grain, (.62, 0.0), (.74, .55 if paving else .18)), c, "EAD1AD")
    normal = n.bump(grain, .24, .012, n.bump(base, .26, .018 if paving else .05))
    return n.done(n.surface(c, .83, normal, spec=.24))


def lattice(name, ground, thread, pitch, border=False):
    """Two diagonal warps with contrasting knots and a bound selvedge. UV in bricks."""
    n = Nodes(name)
    uv = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), uv.inputs[0])
    u, v = uv.outputs[0], uv.outputs[1]
    m = n.math

    def stripe(a):
        return m("ABSOLUTE", m("SINE", m("MULTIPLY", a, math.pi / pitch)))

    a, b = stripe(m("ADD", u, v)), stripe(m("SUBTRACT", u, v))
    line = n.ramp(m("MINIMUM", a, b), (.08, 1.0), (.21, .0))
    c = n.mix(line, ground, thread)
    c = n.mix(n.ramp(m("ADD", a, b), (.23, 1.0), (.44, .0)), c, "E6C6A0")
    if border:
        # Generated coordinates span the entire rug, independent of the weave.
        g = n.new("ShaderNodeSeparateXYZ")
        n.put(n.uv(1, 1, "Generated"), g.inputs[0])
        edge = m("MINIMUM", *[m("MINIMUM", q, m("SUBTRACT", 1, q)) for q in (g.outputs[0], g.outputs[1])])
        trim = n.ramp(edge, (0, "143442"), (.012, "548F91"), (.021, "102837"),
                      (.036, "8AB3A8"), (.045, "143748"), (.08, "24506A"), (.092, "4F8A98"))
        c = n.mix(m("LESS_THAN", edge, .092), c, trim)
    fuzz = n.noise(n.uv(), 85, 2)
    return n.done(n.surface(n.mix(fuzz, c, "97938A", "MULTIPLY"), .84,
                            n.bump(fuzz, .4, .009, n.bump(line, .35, .009)), sheen=.2))


M.update(adobe=earth("adobe", "704C32", "A07650"),
         sand=earth("sand", "C48E71", "E2B397", True),
         braid=paint("braid", "BD653F", .54), ivory=paint("ivory", "EDD2A2", .52),
         clay=paint("clay", "AA6442", .52, coat=.18), slip=paint("slip", "E3A77D", .38, coat=.32),
         bronze=paint("bronze", "BF994F", .29, .72, bump=.14, dirt=.22),
         pewter=paint("pewter", "799EA2", .24, .45, coat=.38),
         soot=paint("soot", "A69A8E", .58), pitch=paint("pitch", "291D1B", .8),
         kilim=lattice("kilim", "5F9AA2", "A9D6D4", .37, True),
         silk=lattice("silk", "4D9098", "B0DBD7", .29))
for name, colour in zip(("coal", "milk", "sea", "rust", "umber", "stoneware"),
                        ("211D22", "EAD8BC", "408989", "B46547", "51372C", "907767")):
    M[name] = paint(name, colour, .37, bump=.12, coat=.44, dirt=.18)


def mosaic(at, width, depth, pale=False):
    """Set cut lozenges and quartered rosettes in a plane mapped by at(u, v, relief)."""
    rng = random.Random(35)
    meshes = {}
    white, black = ("milk", "coal") if pale else ("stoneware", "coal")
    for j in range(round(depth * 8)):
        for i in range(round(width * 8)):
            a, b = i % 4, j % 4
            centre = a in (1, 2) and b in (1, 2)
            gem = ("sea" if (i // 4 + j // 4) % 2 else "rust") if centre else black
            field = white if centre or pale else "umber"
            u, v = (i + .5) / 8, (j + .5) / 8
            du, dv = (.059 if a < 2 else -.059), (.059 if b < 2 else -.059)
            # Split the square along its diagonal. The points face the rosette centre.
            for mat, sign in ((gem, 1), (field, -1)):
                if mat not in meshes:
                    meshes[mat] = bmesh.new()
                bm = meshes[mat]
                h = rng.uniform(.009, .016)
                path = [(sign * du, sign * dv), (-sign * du, sign * dv), (sign * du, -sign * dv)]
                rings = [[bm.verts.new(P(*at(u + x + sign * du * .023, v + z + sign * dv * .023, y)))
                          for x, z in path] for y in (-.003, h)]
                p, q = rings
                bm.faces.new(p)
                bm.faces.new(q[::-1])
                for k in range(3):
                    bm.faces.new((p[k-1], q[k-1], q[k], p[k]))
    for mat, bm in meshes.items():
        add("tesserae", bm, mat, .0016, carve=False, segments=1)


def skirting(x, y, z, dx, dz, length):
    """One layer of interlaced ribbons along a face, looking right of (dx, dz) in plan."""
    def at(u, h, out):
        return x + dx * u - dz * out, y + h, z + dz * u + dx * out

    for h, r, mat in ((.07, .027, "ivory"), (.16, .022, "braid"), (.84, .022, "braid"), (.93, .027, "ivory")):
        rod("fillet", at(0, h, .008), at(length, h, .008), r, mat)
    for sign, mat in ((1, "ivory"), (-1, "braid")):
        def strap(u, v, lift=0):
            t = math.tau * u * length
            return at(u * length, .5 + sign * .235 * math.sin(t) + (v - .5) * .17,
                      lift + .038 + sign * .016 * math.cos(t) + .008 * math.sin(math.pi * v))
        sheet("plait", strap, round(40 * length), 5, mat, thick=.012)
        for v in (.12, .88):
            sheet("stitch", lambda u, w: strap(u, v + .075 * w, .002), round(40 * length), 1,
                  "clay" if sign > 0 else "ivory", thick=0)


def band(x, y, z, w, d, pale=False, ends="NESW", tiled=True):
    """Mosaic cap with a braided fascia on exposed edges (north is -z)."""
    box("bed_joint", x, y, z, x+w, y+1, z+d, "umber", .025, carve=False)
    if tiled:
        mosaic(lambda u, v, h: (x+u, y+1+h, z+v), w, d, pale)
    for side, args in zip("NESW", ((x+w, z, -1, 0, w), (x+w, z+d, 0, -1, d),
                                   (x, z+d, 1, 0, w), (x, z, 0, 1, d))):
        if side in ends:
            sx, sz, dx, dz, length = args
            skirting(sx, y, sz, dx, dz, length)


def wall(x, z, w, d, top=9, base=0, ends="NESW", pale=False):
    """Plastered run with a foot course and a tiled crown, top inclusive of the cap."""
    band(x, base, z, w, d, pale, ends, tiled=False)
    box("earth_wall", x, base+1, z, x+w, top-1, z+d, "adobe", .034)
    band(x, top-1, z, w, d, pale, ends)


def corner(x, z, top=9, ends="ES"):
    """Single return at a junction of two runs."""
    wall(x, z, 1, 1, top, ends=ends, pale=top == 4)


def low_wall(x, z, w, d, top=4, ends="ES"):
    """Cut-away foreground run, with light tiles on its exposed bed."""
    wall(x, z, w, d, top, ends=ends, pale=True)


def shoulder(x, z, top=6, ends="ES"):
    """One-brick shelf at the step between the high and low walls."""
    wall(x, z, 1, 1, top, ends=ends)


def doorway(x, z, width=2, top=9):
    """Open passage along a z-facing wall, including the two jambs and level sill."""
    for u in (x-1, x+width):
        wall(u, z, 1, 1, top, ends="NS")
    skirting(x+width+1, top-1, z+1, 0, -1, 1)
    skirting(x-1, top-1, z, 0, 1, 1)
    band(x, 0, z, width, 1, ends="NS")
    band(x, top-1, z, width, 1, ends="NS")


def pier(x, y, z, height=5):
    """Square tiled pier with two courses of braid at its head and foot."""
    band(x, y, z, 1, 1, True, tiled=False)
    band(x, y+height-1, z, 1, 1)
    box("pier", x, y+1, z, x+1, y+height-1, z+1, "ivory", .018, carve=False)
    for side in (lambda u, v, h: (x+u, y+1+2*v, z+1+h),
                 lambda u, v, h: (x+1+h, y+1+2*v, z+u),
                 lambda u, v, h: (x-h, y+1+2*v, z+u)):
        mosaic(side, 1, (height-2)/2, True)
    for h in (y+1.24, y+height-1.24):
        for k in range(3):
            box("pier_string", x-.023, h+k*.13-.15, z, x+1.023, h+k*.13-.04, z+1.023,
                ("clay", "ivory", "umber")[k], .009, carve=False)


def floor(x, y, z, w, d):
    """Continuous pale terrazzo, walking surface exactly at y."""
    box("paving", x, y-1, z, x+w, y, z+d, "sand", 0)


def rug(x, y, z, w, d):
    """Thin bound carpet with a little waviness along the edges."""
    def at(u, v):
        return x+w*u, y+.024+.008*math.sin(33*u)*math.sin(28*v), z+d*(1-v)
    sheet("rug", at, 64, 64, "kilim", w, d, .008)


def cushion(x, y, z, w=1, d=1, rise=1):
    """Plump square silk bolster with pulled corners, sloping down towards +x."""
    def face(u, v, sign):
        s, t = 2*u-1, 2*v-1
        puff = max(0, (1-s*s)*(1-t*t)) ** .48
        crease = .024*math.cos(27*v+3*u)*abs(s)**5 + .018*math.sin(32*u)*abs(t)**6
        return (x+w*(.5+.49*s*(1-.055*t*t)), y+rise*(.42-.27*s+sign*(.39*puff+crease*puff)),
                z+d*(.5+.49*t*(1-.055*s*s)))
    for sign in (-1, 1):
        sheet("pillow", lambda u, v: face(u, v if sign < 0 else 1-v, sign), 36, 36, "silk", w, d, 0)
    for edge in (lambda t: (t, 0), lambda t: (t, 1), lambda t: (0, t), lambda t: (1, t)):

        def seam(u, v):
            a, b, c = face(*edge(u), 1)
            return a, b+.045*(v-.5), c
        sheet("piping", seam, 16, 1, "glaze", thick=.012)


def turn(name, x, y, z, profile, mat, r=1, h=1):
    """Turn a scaled profile from a local baseline."""
    lathe(name, (x, z), [(max(0, a)*r, y+b*h) for a, b in smooth_profile(profile, 5)], mat, 48)


def candlestick(x, y, z, power=.2):
    """Heavy brass standard and a spent grey candle. The engine supplies the flame."""
    turn("standard", x, y, z, [(0, 0), (.44, 0), (.52, .09), (.53, .2), (.48, .29), (.26, .36),
         (.18, .46), (.14, .65), (.12, 1.49), (.17, 1.59), (.13, 1.72), (.107, 2.08),
         (.22, 2.36), (.206, 2.59), (.125, 2.87), (.23, 2.98), (.24, 3.08), (0, 3.09)], "bronze", h=1.21)
    for h, r in ((.21, .5), (.44, .21), (.56, .16), (1.51, .17), (1.67, .16),
                 (2.03, .14), (2.81, .15), (3.05, .24)):
        ring("bead", (x, y+1.21*h, z), r, .023, "gold")
    y += .65
    turn("grey_wax", x, y, z, [(.18, 3.07), (.19, 3.14), (.17, 4.12), (.185, 4.25),
         (.145, 4.31), (.09, 4.24), (0, 4.22)], "soot")
    for t, drop in ((.4, .45), (1.3, .65), (2, .22)):
        a, b = x+.17*math.cos(t), z+.17*math.sin(t)
        turn("drip", a, y+4.25-drop, b, [(0, 0), (.027, .07), (.018, .6), (.027, 1)], "soot", h=drop)
    rod("wick", (x, y+4.2, z), (x+.012, y+4.37, z), .017, "pitch")
    LAMPS.append(((x, y+4.65, z), power, .24))


def tagine(x, y, z, r=.47, h=1.77):
    """Shallow earthen dish with a separate conical lid and hollow knob."""
    turn("dish", x, y, z, [(0, 0), (.57, 0), (.68, .07), (.93, .26), (1, .39), (.89, .41)], "clay", r, h)
    ring("lip", (x, y+.39*h, z), r*.95, .024, "pitch")
    turn("lid", x, y, z, [(.94, .4), (.98, .46), (.9, .53), (.56, .68), (.23, .86),
         (.16, .92), (.2, .98), (.15, 1), (.09, .96), (0, .95)], "clay", r, h)
    ring("slip", (x, y+.23*h, z), r*.91, .016, "bronze")


def urn(x, y, z, r=.48, h=2.18):
    """Hammered brass water jar with a rolled mouth and dark interior."""
    turn("water_urn", x, y, z, [(0, 0), (.38, 0), (.58, .12), (.96, .44), (1, .65),
         (.87, .84), (.72, .89), (.82, .97), (.76, 1), (.67, .95), (.68, .87), (.85, .65), (0, .35)], "bronze", r, h)
    for k, s in ((.07, .53), (.86, .81), (.97, .81)):
        ring("rolled_edge", (x, y+h*k, z), r*s, .019, "gold")


def jar(x, y, z, r, h, mat="clay"):
    """Belly jar sealed with a recessed stoneware stopper."""
    turn("jar", x, y, z, [(0, 0), (.58, 0), (.98, .19), (.93, .42), (.61, .65),
         (.56, .74), (.79, .84), (.75, .91), (.54, .9), (0, .85)], mat, r, h)
    turn("bung", x, y+.86*h, z, [(.55, 0), (.59, .08), (.48, .13), (0, .14)], "stoneware", r, h)
    ring("binding", (x, y+.7*h, z), r*.6, .022, "pewter")


def bottle(x, y, z, r, h, mat="pewter", round_body=False):
    """Long-necked cylindrical or bulbous flask with a flared lip."""
    body = [(.42, 0), (.88, .14), (1, .37), (.87, .56), (.32, .73)] if round_body else [
        (.73, 0), (.97, .07), (.98, .53), (.84, .64), (.34, .71)]
    turn("flask", x, y, z, [(0, 0), *body, (.31, .87), (.54, .92), (.54, .98),
         (.36, 1), (.22, .97), (.22, .9), (0, .87)], mat, r, h)
