"""Library 3. The mines below the temples. All dimensions in grid bricks."""
import math
import random

import bmesh
from mathutils import Matrix

from house_kit import M, P, add, frame, glow, lathe, paint, rod, smooth_profile, solid, wood
from house_parts import LAMPS
from sewer_parts import stone
from cave_parts import FOLD, crag_material, grooved, linked, rock_wall, soft_fold, sweep
from base_parts import bead, hose, plate

sin, cos, pi = math.sin, math.cos, math.pi
FOLD[0] = soft_fold
M.update(
    crag=crag_material(("10141C", "19242E", "34414B", "53636A"), "090D14"),
    shale=stone("shale", "121924", "293640", "504757", .045),
    porphyry=stone("porphyry", "372331", "664A49", "926C5D", .035),
    worn=stone("worn", "1D3039", "43353D", "845E50", .05),
    carving=stone("carving", "152330", "38505B", "738184", .055),
    edge=stone("edge", "2A3741", "60666A", "A39384", .024),
    idol=stone("idol", "263441", "52656A", "938582", .085),
    pit=paint("pit", "10141C", .84), rust=paint("rust", "443539", .56, .49, .6, dirt=.55),
    strap=paint("strap", "302831", .47, .55), copper=paint("copper", "AB7052", .46, .42),
    web=paint("web", "485360", .45, .55), steel=grooved("steel", "9C9EAC"),
    sleeper=wood("sleeper", "23160E", "472B15", "694323"),
    pearl=glow("pearl", "CBF6FF", 2.3), spark=glow("spark", "FFF2D3", 5),
    chalk=stone("chalk", "725F62", "B7A49C", "D6C7BC", .016))


def repeat(fn, x, y, z, *args):
    def make():
        with frame(x, y, z):
            fn(*args)
    linked((fn, args), x, y, z, make)


def bank(x, y, z, w, h, d):
    """31-36, 77-81. Keep the rounded ends within the footprint."""
    axis = "x" if w >= d else "z"
    rock_wall(axis, x + (.27 if axis == "x" else 0), y, z + (.27 if axis == "z" else 0),
              max(w, d)-.54, h, 0, min(w, d), fine=10)


def course(x, y, z, w, h, d, counts):
    """Little dressed stones in the dark bedding, one mesh per run."""
    plate("bed", x+.02, y+.01, z+.02, x+w-.02, y+h-.01, z+d-.02, "pit", 0)
    bm = bmesh.new()
    dx, dy, dz = w/counts[0], h/counts[1], d/counts[2]
    sideways = abs((P(1, 0, 0)-P(0, 0, 0)).y) > .5
    sx, sy = (dz, dx) if sideways else (dx, dz)
    rng = random.Random(11)
    for i in range(counts[0]):
        for j in range(counts[1]):
            for k in range(counts[2]):
                c = P(x+(i+.5)*dx, y+(j+.5)*dy, z+(k+.5)*dz)
                scale = Matrix.Diagonal((sx-.012, sy-.012, dy*.5-rng.uniform(.004, .013), 1))
                bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ scale)
    add("dressed_stone", bm, "edge", .008, carve=False, segments=2)


def trim(w, h, d):
    plate("coping", 0, 0, 0, w, h, d, "carving", .025)
    for y in ((.08, h-.39) if h > .9 else (.12,)):
        course(0, y, d-.09, w, .29, .12, (round(w*6), 1, 1))
        course(w-.09, y, 0, .12, .29, d, (1, 1, round(d*6)))


def panel(w, h, turn, border=True):
    """Face in +z or +x. Vertical strips frame the plain red panels."""
    with frame(*_origin(), turn, w):
        plate("panel", 0, 0, .015, w, h, .98, "porphyry", .025)
        for y in (0, h-.68):
            plate("fillet", 0, y, 0, w, y+.68, 1, "carving")
            course(0, y+.15, .95, w, .37, .08, (round(6*w), 1, 1))
        if border:
            for x in (0, w-.24):
                course(x, .68, .94, .24, h-1.36, .1, (2, round(2.8*(h-1.36)), 1))


def _origin():
    p = P(0, 0, 0)
    return p.x, 2*p.z, -p.y


def ornament(turn, spiral):
    """Double chevron or a coiled volute in low relief, two bricks across."""
    with frame(*_origin(), turn, 2):
        path = [(0, 4.31), (1, 3.07), (2, 4.31)]
        if spiral:
            path = [(1 + (.94-.86*i/84)*cos(t), 2.48 + 1.94*(.94-.86*i/84)*sin(t))
                      for i in range(85) for t in [pi/2+i*pi/18]]
        else:
            solid("spandrel", [(u, v, .97) for u, v in path], [(u, v, 1.015) for u, v in path],
                  "shale", bevel=.01, carve=False)
        for dy, depth, r, mat in ((0, 1.03, .082, "carving"), (-.16, 1.048, .025, "edge"),
                                  (-.34, 1.02, .055, "carving")):
            hose([(u, v+dy, depth) for u, v in path], r, mat, 10)


def frieze(x, y, z, length, turn, curls):
    repeat(panel, x, y, z, length, 5, turn, False)
    i = 0
    while i+2 <= length:
        if i+1 in curls:
            i += 1
            continue
        repeat(ornament, x if turn else x+i, y, z+i if turn else z, turn, i in curls)
        i += 2


def dais(w, h, d, inset=True):
    if h > 1:
        plate("core", .02, 0, .02, w-.02, h-.5, d-.02, "porphyry")
        trim(w, .7, d)
        for x in (0, w-.24):
            for z in (0, d-.24):
                course(x, .7, z, .24, h-1.5, .24, (1, round((h-1.5)*3), 1))
    x, y, z = _origin()
    with frame(x, y+h-1, z):
        trim(w, 1, d)
        if inset:
            for s, m in ((.17, "edge"), (.22, "shale"), (.34, "porphyry")):
                plate("inlay", s, .96, s, w-s, .99+s*.09, d-s, m, .007)


def post():
    lathe("urn", (.5, .5), smooth_profile([(.42, 0), (.39, .7), (.52, 1.5), (.56, 3.4),
          (.45, 5.2), (.4, 6.6)], 5), "porphyry", 40)
    for y in (0, 6.22):
        lathe("capital", (.5, .5), [(.48, y), (.5, y+.15), (.41, y+.26), (.41, y+.58),
              (.48, y+.61), (.48, y+.78)], "carving", 40, cap=True)
        for i in range(24):
            t = i*pi/12
            rod("flute", (.5+.41*cos(t), y+.24, .5+.41*sin(t)), (.5+.41*cos(t), y+.57, .5+.41*sin(t)), .037, "edge")
    for dy in (0, .42):
        hose([(.5+.466*cos(t), 4.6+dy+abs(sin(t*2)), .5+.466*sin(t)) for t in
              [i*pi/32 for i in range(65)]], .046, "carving")
    for dx, dz in ((1, 0), (0, 1)):
        hose([(.5+dx*.53+dz*r*cos(t), 3.91+2*r*sin(t), .5+dz*.53+dx*r*cos(t))
              for i in range(40) for t, r in [(i*.32, .3-i*.006)]], .04, "carving")


def idol():
    """68. Kneeling guardian with a long mask and curled ears."""
    lathe("body", (.83, 1), smooth_profile([(.49, 0), (.56, .38), (.43, 2.5), (.56, 3.45), (.38, 4)], 4), "idol", 32)
    bead((.96, 4.14, 1), .59, "idol", 1.18)
    for s in (-1, 1):
        z = 1+.64*s
        bead((.85, 1.67, z), .25, "idol", 3.25)
        bead((1.36, .36, z), .33, "idol", .64)
        bead((1.35, 1.04, z), .265, "idol", 1.72)
        bead((.91, 4, 1+.55*s), .255, "carving")
        bead((1.42, 4.29, 1+.25*s), .094, "pit", .69)
        rod("brow", (1.42, 4.44, 1+.32*s), (1.55, 4.32, 1+.05*s), .067, "idol")
    bead((1.51, 3.96, 1), .19, "idol", 1.56)
    bead((1.53, 3.55, 1), .29, "pit", 1.19)
    hose([(1.63, 3.55+.72*cos(i*pi/20), 1+.31*sin(i*pi/20)) for i in range(41)], .071, "idol")


def stalactites():
    for z, lean in ((.47, 0), (1.45, -.46)):
        sweep("calcite", [[(.5+lean*(1-y/5)+r*cos(t), y, z+r*sin(t)) for t in [i*pi/14 for i in range(28)]]
              for r, y in ((.01, 0), (.24, 1.18), (.46, 2.56), (.4, 3.03), (.14, 3.51), (.12, 4.42),
                           (.45, 4.73), (.48, 4.94))], "chalk")


def spike(x, y, z, h, r=.075, mat="strap"):
    lathe("point", (x, z), [(r, y), (r*.76, y+h*.41), (.003, y+h)], mat, 12)


def grate(turn, length, sharp=False):
    with frame(*_origin(), turn, length):
        if sharp:
            points = [(i*.5, .15, .16 if i%2 else .84) for i in range(2*length+1)]
            for p, q in zip(points, points[1:]):
                rod("zigzag", p, q, .046, "strap")
            for x, y, z in points:
                spike(x, y, z, 1.91, .095)
            return
        for y in (1.42, 3.06, 4.7):
            rod("bar", (0, y, .5), (length, y, .5), .049, "rust")
        for i in range(length):
            rod("picket", (i+.5, 0, .5), (i+.5, 6, .5), .047, "rust")
            for y in (1.42, 3.06, 4.7):
                bead((i+.5, y, .5), .085, "strap")


def fan(turn, reverse):
    with frame(*_origin(), turn, 3):
        def at(r, t):
            u = r*cos(t)
            return (3-u if reverse else u, 2*r*sin(t), .5)
        for r in (1.55, 2.45):
            hose([at(r, pi*i/48) for i in range(25)], .047, "rust")
        for i in range(6):
            rod("spoke", at(0, 0), at(2.98, pi*i/10), .042, "rust")
        bead(at(0, 0), .18, "strap")


def guard(turn, length, support=True):
    with frame(*_origin(), -turn, length, 0):
        for y in ((1.34, 2.78) if length else ()):
            rod("handrail", (0, y, 0), (length, y, 0), .046, "copper")
        if not support:
            return
        plate("sole", -.39, 0, -.39, .39, .066, .39, "strap")
        rod("support", (0, 0, 0), (0, 2.9, 0), .079, "strap")
        for y in (1.34, 2.78):
            bead((0, y, 0), .12, "copper", .56)


def stanchion(height):
    for x in (0, .87):
        plate("flange", x, 0, .03, x+.13, height, .97, "rust", .026)
    plate("beam", .1, 0, .42, .9, height, .58, "strap")
    for j in range(height):
        for x in (.23, .77):
            bead((x, j+.5, .58), .046, "rust")


def trestle(h):
    for z in (.1, 2.9):
        plate("upright", .38, 0, z-.09, .62, h, z+.09, "strap")
    for j in range(h):
        plate("brace", .43, j+.26, .12, .57, j+.69, 2.88, "rust")
        for z in (.21, 2.79):
            bead((.57, j+.47, z), .062, "web")
        sweep("rivet", [[(.5+r*cos(i*pi/6), j+.46+2*r*sin(i*pi/6), z) for i in range(12)]
                        for z, r in ((2.96, .086), (3.17, .004))], "steel")


def piston():
    lathe("plunger", (.5, .5), [(.48, 0), (.49, .19), (.37, .25), (.37, 3.25),
          (.49, 3.29), (.46, 3.5), (.31, 3.73), (.07, 3.84), (.07, 5.85)], "steel", 40)
    plate("handle", .04, 5.84, .43, .96, 5.99, .57, "strap")
    plate("handle", .43, 5.84, .04, .57, 5.99, .96, "strap")
    for y in (.16, 3.28):
        lathe("collar", (.5, .5), [(.46, y-.07), (.51, y), (.5, y+.08), (.39, y+.1)], "strap", 40)


def opal(turn):
    with frame(*_origin(), turn, 2):
        for r, h, mat in ((.97, .35, "carving"), (.88, .43, "pearl")):
            sweep("half_moon", [[(1+r*q*cos(i*pi/40), h+y, r*q*sin(i*pi/40)) for i in range(41)]
                  for q, y in ((.9, -.32), (1, -.13), (.98, 0), (.77, .09), (.08, .16))], mat)


def lamp(x, y, z, turn):
    repeat(opal, x, y, z, turn)
    LAMPS.append(((x+(.68 if turn else 1), y+1, z+(1 if turn else .68)), .14, .52))


def brazier():
    lathe("cup", (.5, .5), smooth_profile([(.42, .41), (.21, .71), (.1, 1.11), (.13, 1.65),
          (.38, 2.14), (.48, 2.82), (.42, 2.88), (.32, 2.5), (.01, 2.46)], 4), "carving", 32)
    for i in range(6):
        t = i*pi/3
        rod("claw", (.5+.42*cos(t), .04, .5+.42*sin(t)), (.5, .95, .5), .07, "carving")
    bead((.5, 2.66, .5), .382, "pearl", .19)
    rng = random.Random(23)
    for i in range(33):
        bead((rng.uniform(.32, .68), 3+i*.085, rng.uniform(.32, .68)), .049-i*.001, "spark")


# Railway. A waypoint on a right angle stands for the intersection of the
# tangents. Trim both by one radius. Slopes start and end on brick boundaries.
def sleeper(dx, dz, grade, variant, bend):
    def point(u, v, y):
        if bend:
            u *= .53*(1-v*bend/1.5)
        return u*dx-v*dz, y+grade*u, u*dz+v*dx

    def face(y):
        return [point(u, v*(1-.009*variant), y) for u, v in ((-.205, -1.46), (.205, -1.46), (.205, 1.46), (-.205, 1.46))]
    solid("tie", face(0), face(.15), "sleeper", int(abs(dx) > .7), .014, carve=False)
    for s in (-1, 1):
        bead(point(0, .89*s, .16), .061, "strap", .64)


def railway(points, skip=()):
    """50-67. Continuous I sections. Omit ties where another route owns the turnout."""
    path = []

    def segment(fn, length, grade=0, bend=False):
        if length < 1e-5:
            return
        n = 32 if bend else 1
        path.extend(fn(i/n) for i in range(0 if not path else 1, n+1))
        count = 8 if bend else round(length*2)
        for j in range(count):
            x, y, z, dx, dz = fn((j+.5)/count)
            if any(a <= x < b and c <= z < d for a, b, c, d in skip):
                continue
            repeat(sleeper, x, y, z, round(dx, 6), round(dz, 6), grade, j%3, turn if bend else 0)

    x, y, z = points[0]
    for i, (u, v, w) in enumerate(points[1:], 1):
        length = math.hypot(u-x, w-z)
        if length < 1e-6:  # last tangent point already reached by the arc
            continue
        dx, dz = (u-x)/length, (w-z)/length
        turn = 0
        if i+1 < len(points):
            a, _, b = points[i+1]
            cross = dx*(b-w)-dz*(a-u)
            turn = (cross > 0)-(cross < 0)
        run = length - (1.5 if turn else 0)
        if run < -1e-6 or (turn and v != y):
            raise ValueError(f"Invalid bend at {points[i]}")
        segment(lambda t: (x+t*dx*run, y+t*(v-y), z+t*dz*run, dx, dz), run, (v-y)/length)
        x, y, z = u, v, w
        if turn:
            def arc(t):
                s, c = sin(t*pi/2), cos(t*pi/2)
                return (u+1.5*(dx*(s-1)-turn*dz*(1-c)), v, w+1.5*(dz*(s-1)+turn*dx*(1-c)),
                        dx*c-turn*dz*s, dz*c+turn*dx*s)
            segment(arc, .75*pi, bend=True)
            x, y, z = arc(1)[:3]
    for s in (-.7, .7):
        for mat, section in (("web", [(.137, .14), (.137, .23), (.046, .31), (.046, .62)]),
                             ("steel", [(.078, .59), (.099, .64), (.099, .8), (.076, .85)])):
            profile = section + [(-r, h) for r, h in reversed(section)]
            sweep("rail", [[(x-(s+r)*dz, y+h, z+(s+r)*dx) for r, h in profile]
                           for x, y, z, dx, dz in path], mat)
