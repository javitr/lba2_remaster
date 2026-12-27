"""Dressed stone interiors. All lengths are in grid units, including vertical layers."""
import math
import random

import bmesh

from house_kit import M, Nodes, P, add, box, frame, glow, lathe, paint, rod, sheet, smooth_profile, solid
from house_parts import LAMPS

pi, sin, cos = math.pi, math.sin, math.cos


def _limestone():
    n = Nodes("limestone")
    v = n.uv(1, 1, "Object")
    tone = n.new("ShaderNodeObjectInfo").outputs["Random"]
    c = n.ramp(tone, (0, "A39CAA"), (.08, "B0A9B2"), (.1, "9A9590"),
               (.52, "ADA7A0"), (.93, "C2BCB4"), (.96, "A7ABA3"), (1, "9DA29B"))
    cloud = n.noise(v, 4, 6, .69)
    grit = n.noise(v, 24, 4, .72)
    pores = n.ramp(grit, (.31, 0), (.42, 1))
    c = n.mix(n.ramp(cloud, (.29, .38), (.63, 0)), c, "77716E")
    c = n.mix(pores, "56504E", c)
    c = n.mix(n.ramp(grit, (.58, 0), (.74, .46)), c, "E6E0D6")
    cap = n.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="coping")
    c = n.mix(cap.outputs[2], c, n.ramp(grit, (.35, "8E8882"), (.64, "F8F5ED")))
    pos = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Position"], pos.inputs[0])
    c = n.mix(n.math("DIVIDE", pos.outputs[2], 1.65), "000000", c)
    relief = n.bump(cloud, .55, .045)
    relief = n.bump(pores, .75, .022, relief)
    return n.done(n.surface(c, .88, n.bump(n.noise(v, 68, 3), .52, .009, relief), spec=.14))


def _glass():
    """Keep the original canister material entry point for the other rooms."""
    return paint("aqua", "589B9D", .24, .45, coat=.68, dirt=.11)


def _counter_metal():
    """A narrow vertical reflection in the polished, curved fascia."""
    n = Nodes("counter_metal")
    normal = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs[0])
    facing = n.math("ADD", n.math("MULTIPLY", .64, normal.outputs[0]),
                    n.math("MULTIPLY", -.768, normal.outputs[1]))
    colour = n.ramp(facing, (0, "483E50"), (.78, "756C82"), (.94, "827889"),
                    (.986, "A89CA9"), (.998, "F2E6DF"))
    return n.done(n.surface(colour, .24, metal=.48, coat=.5))


M.update(limestone=_limestone(), mortar=paint("mortar", "302D33", .96, bump=.7),
         reveal=paint("reveal", "57525B", .9, bump=.66),
         tile_joint=paint("tile_joint", "50494B", .93, bump=.55),
         chalk=paint("chalk", "92877E", .68, dirt=.22), jet=paint("jet", "373139", .53),
         violet=paint("violet", "756778", .32, .32, coat=.35), nickel=paint("nickel", "C5BABB", .28, .65),
         counter_metal=_counter_metal(), worktop=paint("worktop", "C9BDBD", .38, coat=.32, dirt=.12),
         opal=glow("opal", "F9FBFF", 1.65), petrol=paint("petrol", "24424A", .28, .57),
         foliage=paint("foliage", "086070", .39, coat=.25), jade=paint("jade", "18828A", .37, coat=.26),
         vein=paint("vein", "459C97", .48), pollen=paint("pollen", "421725", .6),
         berry=paint("berry", "BD201B", .23, coat=.65, dirt=.12),
         scarlet=paint("scarlet", "E13223", .36, coat=.29),
         aqua=_glass(),
         band=paint("band", "83BBBC", .19, .62, coat=.63),
         rim=paint("rim", "286376", .18, .38, coat=.7))


def _sweep(name, rings, mat="limestone", bevel=.013):
    """Closed sections along a bend, including both end faces."""
    bm = bmesh.new()
    rows = [[bm.verts.new(P(*p)) for p in row] for row in rings]
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i-1], a[i], b[i], b[i-1]))
    o = add(name, bm, mat, bevel, carve=False)
    if mat == "limestone":
        o["coping"] = .16
    return o


def _point(side, c, u, y, d):
    return (c + d, y, u) if side == "x" else (u, y, c + d)


def stone_wall(side, c, start, end, bottom, top, cap=True, seed=0):
    """One brick thick, centred on x or z = c. Run along the other axis.
    top excludes the half-round coping. Split runs at corners and openings.
    """
    rng = random.Random(seed + int(c * 100 + start * 11))
    def slab(a, b, low, high, depth, mat):
        p = lambda u, y, d: _point(side, c, u, y, d)
        if mat == "mortar":
            box("bed", *p(a, low, -depth), *p(b, high, depth), mat, 0)
            return
        # Clip a different arris on each face, then let the kit distress the cut.
        def face(d):
            l, r = a + .028, b - .028
            h, k = low + .048, high - .048
            s, t = (rng.uniform(.032, .139) for _ in range(2))
            return [p(l, h + 2*s, d), p(l+s, h, d), p(r, h, d),
                    p(r, k - 2*t, d), p(r-t, k, d), p(l, k, d)]
        solid("ashlar", face(-depth), face(depth), mat, bevel=.021)
    slab(start, end, bottom, top, .455, "mortar")
    for y in range(bottom, top):
        u = start
        while u < end:
            v = min(end, u + (1 if u == start and y % 2 else 2))
            slab(u, v, y, y+1, rng.uniform(.487, .502), "limestone")
            u = v
    if cap:
        def crown(u, r):
            return [_point(side, c, u, top + 2*r*sin(pi*k/20), r*cos(pi*k/20)) for k in range(21)]
        _sweep("coping_bed", [crown(u,.472) for u in (start+.05,end-.05)], "mortar", 0)
        for i in range(start, end):
            _sweep("coping", [crown(u,.5) for u in (i+.029,i+.971)])


def stone_corner(x, z, sx, sz, bottom, top):
    """Rounded outside quarter at an inner corner (x,z), extending towards signs sx,sz."""
    def arc(y, r):
        return [(x+sx*r*cos(i*pi/40), y, z+sz*r*sin(i*pi/40)) for i in range(21)]
    solid("corner_bed", *[[(x,h,z)] + arc(h,.964) for h in (bottom,top)], "mortar", bevel=0)
    for y in range(bottom, top):
        solid("quoin", *[[(x, h, z)] + arc(h, 1) for h in (y+.045, y+.955)], "limestone", bevel=.018, carve=False)
    _sweep("corner_cap", [[(x+sx*r*cos(t), top+sin(pi*k/20), z+sz*r*sin(t))
                           for k in range(21) for r in [.501+.499*cos(pi*k/20)]]
                          for t in (i*pi/40 for i in range(21))])


def post(side, c, u, bottom, top, dome=True, backing=0):
    """Round termination of a cut wall, at u. backing = +/-1 joins the wall in that direction."""
    x, _, z = _point(side, c, u, 0, 0)
    lathe("post_bed", (x,z), [(.462,bottom),(.462,top)], "mortar", 48)
    for y in range(bottom, top, 2):
        h = min(y+2, top)
        lathe("drum", (x,z), [(0,y+.045), (.46,y+.045), (.495,y+.10), (.5,h-.12), (.47,h-.05), (0,h-.05)], "limestone", 48)
    if dome:
        lathe("finial", (x,z), [(.5*cos(i*pi/32), top+sin(i*pi/32)) for i in range(17)], "limestone", 48)
    if backing:
        a, b = sorted((u, u+.5*backing))
        p = lambda v,h,d: _point(side, c, v, h, d)
        for y in range(bottom, top):
            box("return", *p(a,y,-.495), *p(b,y+1,.495), "limestone", .014, carve=False)
        if dome:
            _sweep("stop", [[p(v,top+.998*sin(pi*k/20),.499*cos(pi*k/20))
                             for k in range(21)] for v in (a,b)])


def arch(side, c, centre, floor=4, spring=11, rise=2):
    """Four-brick portal, two clear. c is wall centre, centre is along the wall.
    Include the jambs and level sill. Leave the moving door to the engine.
    """
    p = lambda u, y, d: _point(side, c, centre+u, y, d)
    box("threshold", *p(-1, floor-1, -.5), *p(1, floor, .5), "mortar", .012, carve=False)
    for sign in (-1, 1):
        post(side, c, centre+sign*1.5, floor, spring, False)
        for y in range(floor, min(floor+2, spring)):
            a, b = sorted((sign*1.5, sign*2))
            box("jamb_base", *p(a,y,-.49), *p(b,y+1,.495), "limestone", .012, carve=False)
        # A flat inner return spans the wall thickness. Keep two full cells clear.
        lo, hi = sorted((sign, sign*1.5))
        box("jamb_bed", *p(lo+.02,floor,-.46), *p(hi-.02,spring,.46), "mortar", 0)
        for y in range(floor, spring, 2):
            h = min(y+2,spring)
            box("return", *p(lo+.03,y+.045,-.49), *p(hi-.03,h-.045,.49), "limestone", .016, carve=False)
            a, b = sorted((sign,sign*1.045))
            box("reveal", *p(a,y+.045,-.492), *p(b,h-.045,.492), "reveal", .009, carve=False)
    # D-section voussoirs. The flat intrados follows the opening.
    def section(t, scale=1):
        return [p((1.5+r*scale)*cos(t), spring+(rise+2*r*scale)*sin(t), d*scale)
                for r,d in [(-.5,-.49), (.0,-.49)] +
                [(.5*sin(k*pi/20), -.5*cos(k*pi/20)) for k in range(1,21)] + [(-.5,.49)]]
    _sweep("arch_bed", [section(pi*j/54,.94) for j in range(55)], "mortar", 0)
    section_size = len(section(0))
    for i in range(9):
        wedge = _sweep("voussoir", [section(pi*(i+.055+.89*j/6)/9) for j in range(7)])
        # The closing edge of each section spans the underside of the arch.
        wedge.data.materials.append(M["reveal"])
        for face in wedge.data.polygons:
            if face.index >= 2 and (face.index-2) % section_size == 0:
                face.material_index = 1
    # Recessed stone infill over the straight head of the door sprite.
    def fan(d):
        return [p(cos(t), spring-.06+(rise-.92)*sin(t), d) for t in (pi*k/24 for k in range(25))]
    solid("head", fan(-.44), fan(.12), "reveal", bevel=.018, carve=False)


def checked_floor(x0, z0, x1, z1, y=4, dark=None):
    """Half-brick tiles in [x0,x1) by [z0,z1). dark(i,j) overrides alternating checks,
    using zero-based tile indices from the low corner.
    """
    box("bedding", x0, y-.5, z0, x1, y-.035, z1, "tile_joint", 0)
    dark = dark or (lambda i,j: (i+j)%2 == 0)
    for i in range(2*(x1-x0)):
        for j in range(2*(z1-z0)):
            x, z = x0+i*.5, z0+j*.5
            box("check", x+.018, y-.14, z+.018, x+.482, y, z+.482,
                "jet" if dark(i,j) else "chalk", .009, carve=False)


def _slab(name, outline, y, h, mat, bevel=.014):
    solid(name, *[[(x,k,z) for x,z in outline] for k in (y,y+h)], mat, bevel=bevel, carve=False)


def _arc(x, z, r, a, b, steps=24):
    return [(x+r*cos(a+(b-a)*i/steps), z+r*sin(a+(b-a)*i/steps)) for i in range(steps+1)]


def counter(x, y, z, width, turn=0, return_length=0):
    """Round ends two bricks deep, top at y+3. Optional return extends towards
    local -z at the right end. (x,z) is the low corner of the entire footprint.
    """
    d = return_length
    with frame(x, y, z, turn, width, 2+d):
        def path(r):
            left = _arc(1, d+1, r, pi/2, 1.5*pi)
            if not d:
                return left + _arc(width-1, 1, r, -pi/2, pi/2)
            return (left + [(width-1-r, d+1-r)] + _arc(width-1, 1, r, pi, 2*pi)
                    + _arc(width-1, d+1, r, 0, pi/2))
        for r, h, t, mat in ((.983,0,.22,"iron"), (.952,.21,2.46,"counter_metal"), (.964,2.65,.07,"nickel"),
                             (1,2.71,.12,"iron"), (.998,2.82,.18,"worktop")):
            _slab("counter", path(r), h, t, mat)


def globe_lamp(x, y, z, height=7):
    """Standing opal lamp in a single cell, specified by its lowest corner."""
    c = (x+.5, z+.5)
    h = y+height-1.42
    lathe("standard", c, smooth_profile([(0,y),(.36,y+.04),(.37,y+.16),(.16,y+.35),(.085,y+.58),
                                         (.068,h-1.1),(.12,h-.96),(.12,h-.72)], 4), "petrol", 40)
    globe = lathe("opal", c, [(.455*cos(t), h+.94*sin(t)) for t in (pi*(i/32-.5) for i in range(33))], "opal", 48)
    globe.visible_shadow = False
    lathe("belt", c, [(.42,h-.3),(.48,h-.21),(.49,h+.07),(.44,h+.14)], "petrol", 48)
    lathe("bead", c, [(.485,h-.18),(.49,h-.13)], "nickel", 48)
    for i in range(8):
        t = i*pi/4
        def rib(v):
            return c[0]+.457*cos(t)*cos(v), h+.945*sin(v), c[1]+.457*sin(t)*cos(v)
        for j in range(6):
            rod("rib", rib(j*pi/12), rib((j+1)*pi/12), .008, "nickel")
    LAMPS.append(((c[0], h, c[1]), .36, .55))


def potted_plant(x, y, z, seed=0):
    """Two by two silver planter with three whorls of folded leaves and a red crown."""
    rng = random.Random(seed)
    x, z = x+1, z+1
    lathe("foot", (x,z), smooth_profile([(0,y),(.42,y),(.46,y+.19),(.36,y+.48),(.54,y+.59)], 4), "nickel")
    lathe("planter", (x,z), smooth_profile([(.34,y+.42),(.7,y+.81),(.84,y+1.35),(.86,y+1.49),
                                            (.79,y+1.54),(.75,y+1.4)], 4), "violet")
    lathe("earth", (x,z), [(.78,y+1.41),(0,y+1.51)], "grout")
    rod("stem", (x,y+1.4,z), (x,y+4.08,z), .072, "trim")
    for layer in range(3):
        for i in range(6):
            t = (i+.48*layer)*pi/3 + rng.uniform(-.11,.11)
            length = min(rng.uniform(1.18,1.31)-.09*layer, .998/max(abs(cos(t)),abs(sin(t))))
            base = y+1.82+.67*layer
            def leaf(u,v):
                s = 2*v-1
                w = sin(pi*u)**.65
                a, b = length*u, (.47-.035*layer)*w*s
                h = base+1.01*sin(pi*u)-.24*u-.31*w*abs(s)+.07*s*sin(8*u)
                return x+a*cos(t)-b*sin(t), h, z+a*sin(t)+b*cos(t)
            sheet("leaf", leaf, 20, 10, "jade" if (i+layer)%3 == 0 else "foliage", thick=.016)
            for k in range(9):
                rod("midrib", leaf(k/10,.5), leaf((k+1)/10,.5), .019-.001*k, "vein")
    # Three tilted, open corollas. Work in a local tangent plane for each flower.
    for i in range(3):
        t = i*2*pi/3+.26
        cx, cz = x+.255*cos(t), z+.255*sin(t)
        h = y+4.24+.17*i
        rod("stalk", (x,y+3.68,z), (cx,h,cz), .042, "trim")
        def flower(a,b,lift):
            r = .8*a+.6*lift
            return cx+r*cos(t)-b*sin(t), h+2*(.8*lift-.6*a), cz+r*sin(t)+b*cos(t)
        for k in range(6):
            angle = pi*k/3+t
            def petal(u,v):
                s = 2*v-1
                along = .03+.26*u
                across = .132*s*sin(pi*u)**.55
                lift = .115*sin(2.35*u)+.033*s*s-.052*u
                return flower(along*cos(angle)-across*sin(angle), along*sin(angle)+across*cos(angle), lift)
            sheet("petal", petal, 12, 6, "scarlet" if k%2 else "berry", thick=.014)
        rod("centre", flower(0,0,.01), flower(0,0,.10), .082, "pollen")


def jar(x, y, z, radius, height, facing=0):
    """Lidded blue apothecary jar centred at (x,z). Label angle from +z towards +x."""
    def turn(name, pts, mat):
        lathe(name, (x,z), [(r*radius,y+h*height) for r,h in pts], mat, 40)
    turn("jar", [(0,0),(.86,0),(.97,.04),(.98,.1),(.98,.63),(.91,.69),(.84,.72)], "aqua")
    for h in (.12,.6):
        turn("hoop", [(.97,h-.045),(1,h-.03),(1.025,h),(1,h+.03),(.97,h+.045)], "band")
    turn("lip", [(.87,.67),(1,.68),(1,.72),(.91,.74)], "rim")
    turn("cover", [(1,.72),(1,.75),(.96,.78),(.82,.82),(.61,.85),(.36,.87),(0,.88)], "aqua")
    turn("knob", [(.13,.86),(.14,.89),(.245,.93),(.225,.97),(.14,.995),(0,1)], "band")
    def label(u,v):
        t = facing+(u-.5)*1.12
        return x+radius*.995*sin(t), y+height*(.255+.213*v), z+radius*.995*cos(t)
    sheet("label", label, 14, 2, "paste", thick=.004)
    for v in (.075,.92):
        sheet("rule", lambda u,w: label(.03+.94*u, v+.026*w), 12, 1, "rim", thick=.002).modifiers[-1].offset = 1


def shelf(x, top, z, width=3, turn=0, jars=True):
    """Capsule shelf one brick deep. turn=0 faces +z, turn=1 faces +x.
    Optional graduated jars run from large to small along local x.
    """
    with frame(x, top, z, turn, width, 1):
        for r, h, thick, mat in ((.47,-.32,.23,"violet"), (.495,-.1,.1,"worktop")):
            _slab("shelf", _arc(.5,.5,r,pi/2,1.5*pi)+_arc(width-.5,.5,r,-pi/2,pi/2), h, thick, mat)
        for u in (.5,width-.5):
            lathe("corbel", (u,.47), smooth_profile([(0,-.8),(.21,-.74),(.31,-.53),(.34,-.3)],4), "nickel", 32)
        if jars:
            for u, r, h in ((.49,.345,2.25),(1.2,.3,1.96),(1.83,.254,1.67),(2.34,.207,1.48),(2.77,.165,1.25)):
                along = 3-u if turn % 2 else u
                jar(along*width/3, 0, .51, r*width/3, h+.23, .16 if not turn else -.16)


def heart(x, y, z, turn, w=.31, h=.58, d=.1):
    """A plump heart standing on its point at y, its face turned to (cos, sin) of turn. h in layers."""
    outline = [(sin(t)**3, (13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t)+17)/29) for t in (2*pi*i/36 for i in range(36))]
    bm = bmesh.new()
    rows = []
    for k in range(1, 8):
        f = pi*k/8
        r = sin(f)**.62
        rows.append([bm.verts.new(P(x + d*cos(f)*cos(turn) - w/2*r*u*sin(turn),
                                    y + h*(.56 + r*(v-.56)),
                                    z + d*cos(f)*sin(turn) + w/2*r*u*cos(turn))) for u, v in outline])
    ends = [bm.verts.new(P(x + s*d*cos(turn), y + h*.56, z + s*d*sin(turn))) for s in (1, -1)]
    for i in range(36):
        j = (i+1) % 36
        for p, q in zip(rows, rows[1:]):
            bm.faces.new((p[i], p[j], q[j], q[i]))
        bm.faces.new((ends[0], rows[0][j], rows[0][i]))
        bm.faces.new((ends[1], rows[-1][i], rows[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add("heart", bm, "berry", smooth=True)


def sendell(x, y, z):
    """Sendell's sign, block 7 of every stone room: always this one. A wall along x at z; (x, y) is the low corner
    of its 2 by 4 cell. The path is read off the 1997 drawing: a grey stone S that hugs a black oval,
    broad across the middle, thin where it runs out along the rim, with a green light in its upper bowl."""
    M.setdefault("sign_stone", paint("sign_stone", "7F7B75", .74, bump=.35, dirt=.2))
    M.setdefault("sign_black", paint("sign_black", "15121A", .3, .1, coat=.35))
    M.setdefault("sign_line", paint("sign_line", "7FA6AD", .34, .65))
    M.setdefault("sign_light", glow("sign_light", "24B49C", .8))

    def at(u, v, d):
        return x+1.03+u, y+2.03+2*v, z+d

    def oval(a, b, d):
        return [at(a*cos(k*pi/36), b*sin(k*pi/36), d) for k in range(72)]
    solid("sign", oval(.79, .93, 0), oval(.77, .91, .06), "sign_black", bevel=.014, carve=False)
    solid("sign", oval(.74, .88, .06), oval(.72, .86, .085), "sign_black", bevel=.008, carve=False)

    def ribbon(name, points, width, rise, low, mat, steps=9):
        path = smooth_profile(points, steps)
        n = len(path)-1

        def skin(u, v):
            i = round(u*n)
            p, q = path[max(0, i-1)], path[min(n, i+1)]
            t = math.atan2(q[1]-p[1], q[0]-p[0])
            w = width(i/n)*(2*v-1)
            return at(path[i][0]-w*sin(t), path[i][1]+w*cos(t), low+rise*max(.25, width(i/n)/width(.5))*sin(pi*v))
        sheet(name, skin, n, 10, mat, thick=.02)
    half = [(0, 0), (-.27, .13), (-.47, .28), (-.62, .47), (-.62, .63), (-.46, .77), (-.2, .85),
            (.08, .84), (.33, .75), (.53, .57), (.67, .32)]
    whole = [(-u, -v) for u, v in reversed(half[1:])] + half
    ribbon("sign", whole, lambda t: .016+.1*sin(pi*t)**1.5, .1, .09, "sign_stone")
    for s in (-1, 1):
        line = [(s*u, s*v) for u, v in ((-.4, .6), (-.16, .69), (.1, .66), (.32, .54), (.48, .35), (.57, .13))]
        ribbon("sign_line", line, lambda t: .011, .012, .09, "sign_line")

    def light(u, v):
        t, r = 2*pi*u, v
        a, b = .3*r*cos(t), .085*r*sin(t)
        return at(.24+a*.72+b*.69, .2-a*.69+b*.72, .1+.025*(1-r*r))
    sheet("sign_light", light, 36, 6, "sign_light", thick=0)


def display(x, y, z, red=False):
    """One-cell three-tier display of heart-shaped red or pointed blue vials."""
    tip = y + (3 if red else 2.64)
    rod("spindle", (x,y,z), (x,tip-.06,z), .045, "iron")
    lathe("button", (x,z), [(.05,tip-.12),(.095,tip-.05),(.08,tip),(0,tip)], "iron", 24)
    for j, count in enumerate((8,6,4) if red else (9,7,4)):
        h, r = y+.12+.82*j, .47-.113*j
        lathe("tray", (x,z), [(0,h-.12),(r,h-.06),(r,h),(0,h)], "violet", 48)
        for i in range(count):
            t = i*2*pi/count + .24*j
            cx, cz = x+(r-.056)*cos(t), z+(r-.056)*sin(t)
            lathe("socket", (cx,cz), [(.06,h),(.086,h+.09),(.06,h+.16)], "nickel", 16)
            if red:
                heart(cx, h+.13, cz, t)
            else:
                lathe("phial", (cx,cz), smooth_profile([(.035,h+.12),(.119,h+.26),(.112,h+.39),
                                                        (.04,h+.57),(.049,h+.66),(0,h+.68)], 3), "rim", 20)


def register(x, y, z):
    """Turquoise mechanical till on one cell, keys towards -z and paper towards +z."""
    with frame(x, y, z):
        box("base", 0,0,0,1,.16,1,"iron",.023,carve=False)
        profile = [(.01,.14),(.01,.69),(.43,1.06),(.49,1.66),(.58,1.86),
                   (.79,1.92),(.96,1.73),(.99,1.42),(.99,.14)]
        solid("till", *[[(u,h,v) for v,h in profile] for u in (.01,.95)], "jade", bevel=.026, carve=False)
        rod("roller", (.025,1.68,.78), (.975,1.68,.78), .174, "petrol")
        for i in range(5):
            u = .07+.118*i
            rod("wheel", (u,1.68,.78), (u+.085,1.68,.78), .199, "iron")
            box("digit", u,1.79,.968,u+.052,1.88,.979,"cream",.002,carve=False)
        for i in range(3):
            for j in range(6):
                u, v, h = .11+.14*j, .08+.135*i, .76+.12*i
                rod("key_stem", (u,h-.11,v), (u,h+.13,v), .023, "nickel")
                rod("keycap", (u,h+.13,v), (u,h+.21,v), .06, "berry" if j==5 else "iron")
                rod("legend", (u,h+.21,v), (u,h+.22,v), .028, "cream")
        box("plaque", .56,.28,.988,.91,.94,1,"nickel",.005,carve=False)
        for u in (.61,.86):
            rod("rivet", (u,.8,1), (u,.8,1.01), .02, "iron")
        def paper(u,v):
            return .09+.45*u, 1.87+.57*v, .71-.14*v*v
        sheet("receipt", paper, 4, 12, "paste", thick=.008)
        for i in range(4):
            for start, end in ((.09,.52),(.7,.91)):
                def ink(u,v):
                    p,h,d = paper(start+(end-start)*u,.23+.17*i+.04*v)
                    return p,h,d+.006
                sheet("print", ink, 3, 1, "iron", thick=0)
        rod("hub", (.94,1.18,.53), (.99,1.18,.53), .092, "nickel")
        rod("crank", (.98,1.18,.53), (.98,1.52,.23), .038, "nickel")
        rod("grip", (.98,1.52,.23), (.98,1.52,.06), .071, "iron")
