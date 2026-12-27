"""The Weather Wizard's house, room 21. Run with the same options as den.py.
--sprite 124, 128 or 238 bakes the portcullis, globe or note separately.
"""
import random
import sys
from math import cos, sin, pi, tau, radians
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import (M, P, TEX, Nodes, add, box, cushion, glow, lathe, paint,
                       picture_material, rod, scene, sheet, smooth_profile, solid, wood)
from house_parts import LAMPS, aim, bake, bowl, fill, light, options, ring

a = options()
WINDOW = (-416, -272, 464, 464)
rng = random.Random(21)


def rock(name, dark, middle, pale, relief):
    """Weathered cleavage on the walls, ground finer on the walking surfaces."""
    n = Nodes(name)
    p = n.uv(1, 1, "Object")
    wall_face = name == "cliff"
    scale = n.new("ShaderNodeVectorMath", operation="MULTIPLY")
    n.put(p, scale.inputs[0])
    scale.inputs[1].default_value = (1, 1, .27) if wall_face else (1.5, 1.5, 1.5)
    streak = scale.outputs[0]
    bed = n.noise(p, 1.55, 6, .65, .34)
    c = n.ramp(bed, (.25, dark), (.51, middle), (.77, pale))
    stain = n.noise(streak, 2.35, 5, .61, .26)
    c = n.mix(n.ramp(stain, (.26, .36), (.445, 0)), c, "835741")
    c = n.mix(n.ramp(stain, (.57, 0), (.76, .31)), c, "626F50")
    chips = n.noise(streak, 6.4, 4, .61, .32)
    relief_map = n.ramp(chips, (.32, .03), (.44, .34), (.55, .81), (.7, .95))
    pits = n.ramp(n.noise(p, 16, 3, .64), (.31, 0), (.45, 1))
    c = n.mix(n.ramp(chips, (.29, .6), (.55, 0)), c, dark)
    c = n.mix(n.ramp(pits, (0, .63), (1, 0)), c, dark)
    normal = n.bump(relief_map, relief, .065, n.bump(bed, relief, .09))
    normal = n.bump(pits, relief, .026, normal)
    return n.done(n.surface(c, .83, n.bump(n.noise(p, 42, 3), .32, .009, normal), spec=.24))


def night_sky():
    n = Nodes("night_sky")
    mask = n.image("stars.png", n.uv(.5, .5))
    weave = n.noise(n.uv(), 85, 3)
    blue = n.ramp(weave, (.22, "17617F"), (.78, "2F8CAE"))
    return n.done(n.surface(n.mix(mask, blue, "FFF1A3"), .77,
                            n.bump(mask, .35, .009, n.bump(weave, .2, .005)), spec=.3))


def hide():
    n = Nodes("hide")
    p = n.uv(1, 1, "Object")
    v = n.new("ShaderNodeTexVoronoi")
    n.put(n.mix(.047, p, n.noise(p, 13, 3), "LINEAR_LIGHT"), v.inputs["Vector"])
    v.inputs["Scale"].default_value = 4.1
    d = n.math("ADD", v.outputs[0], n.math("MULTIPLY", .28, n.noise(p, 19, 3)))
    c = n.ramp(d, (.28, "804522"), (.36, "281911"), (.46, "362015"), (.54, "BD783D"), (.86, "D49957"))
    return n.done(n.surface(c, .9, n.bump(n.noise(p, 90), .4, .008), sheen=.18))


def artwork(name, colour):
    file = "mago_" + name + ".png"
    return picture_material(name, file, .82) if (TEX / file).is_file() else paint(name, colour, .82)


M.update(cliff=rock("cliff", "322F31", "696869", "948E82", .7),
         cap=rock("cap", "48464A", "797777", "A29D92", .34),
         slate=rock("slate", "5B5956", "85847F", "A9A69C", .16),
         inset=rock("inset", "302B2C", "514D49", "6E6760", .22),
         night_sky=night_sky(), fired=paint("fired", "895035", .58), hide=hide(), parchment=artwork("parchment", "D6C5AE"), note=artwork("note", "E3D8BD"),
         oak=wood("oak", "422718", "754727", "A9703D"),
         steel=paint("steel", "393643", .35, .63, bump=.43),
         pewter=paint("pewter", "AFBEC3", .32, .69),
         clay=paint("clay", "DCA16E", .39, coat=.25),
         cobalt=paint("cobalt", "477F91", .19, coat=.85, dirt=.08),
         pot=paint("pot", "17414A", .34, .58, coat=.36),
         brew=glow("brew", "13A67E", .68), foam=glow("foam", "70FFBA", .94),
         honey=paint("honey", "E9A35C", .54), soot=paint("soot", "17141A", .84),
         mirror=paint("mirror", "203949", .18, .72, coat=.8),
         ice=paint("ice", "6DE1ED", .26, .25, coat=.5),
         bronze=paint("bronze", "756170", .32, .6), chart=paint("chart", "296F70", .43))


def oval(name, x, y, z, rx, ry, rz, mat):
    """Radii in grid units, including half-height layers."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1)
    bm.transform(Matrix.Translation(P(x, y, z)) @ Matrix.Diagonal(Vector((rx, rz, ry / 2, 1))))
    return add(name, bm, mat, smooth=True)


def taper(name, start, end, r, tip, mat):
    p, q = P(*start), P(*end)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=16, cap_ends=True, radius1=r, radius2=tip, depth=(q - p).length)
    bm.transform(Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return add(name, bm, mat, smooth=True)


def curve(name, points, radius, mat):
    """Round wire swept through a sampled path in brick coordinates."""
    path = [P(*p) for p in points]
    bm = bmesh.new()
    axis = Vector((0, 0, 1))
    previous = None
    for i, p in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if abs(axis.dot(tangent)) > .999:
            axis = tangent.orthogonal()
        across = tangent.cross(axis).normalized()
        axis = across.cross(tangent).normalized()
        row = [bm.verts.new(p + radius * (axis * cos(t) + across * sin(t))) for t in (tau * j / 10 for j in range(10))]
        if previous:
            for j in range(10):
                bm.faces.new((previous[j-1], previous[j], row[j], row[j-1]))
        else:
            bm.faces.new(reversed(row))
        previous = row
    bm.faces.new(previous)
    add(name, bm, mat, smooth=True)


def turn(name, x, y, z, profile, mat):
    lathe(name, (x, z), smooth_profile([(r, y + h) for r, h in profile], 4), mat, 40)


# ------------------------------------------------- bedrock and dressed caps
def coping(x, z, w, d, y):
    count = max(1, round(max(w, d) / 2))
    dx, dz = (w / count, 0) if w > d else (0, d / count)
    for i in range(count):
        box("coping", x + i*dx, y, z + i*dz, x + w - (count-1-i)*dx, y+1,
            z + d - (count-1-i)*dz, "cap", .038)


def wall(x, z, w, d, y, bottom=4):
    box("rock", x, bottom, z, x+w, y-.065, z+d, "cliff", .025)
    box("bed_joint", x-.004, y-.087, z-.004, x+w+.004, y+.012, z+d+.004, "soot", .005, carve=False)
    coping(x, z, w, d, y)


# 5, 111, 201. Continuous rock, including the floor beneath the furniture.
box("slate", 2, 3, 1, 17, 4, 16, "slate", 0)
box("passage", 11, 3, 16, 15, 4, 17, "slate", 0)
box("threshold", 0, 3, 9, 2, 4, 11, "inset", .012)
box("recess", 0, 4, 8, 1, 10, 9, "cliff")
wall(1, 3, 1, 6, 12)
wall(1, 11, 1, 6, 12)
wall(1, 9, 1, 2, 12, 8)
wall(4, 0, 14, 1, 12)
wall(2, 16, 8, 1, 6)
wall(16, 16, 1, 1, 6)
wall(17, 1, 1, 16, 6)
for x in (10, 15):
    box("gateway", x, 4, 16, x+1, 11.935, 17, "cliff", .04)
    wall(x, 26, 1, 1, 13, 5)
    for k in range(3):
        wall(x, 17+3*k, 1, 3, 6+k)
    box("bed_joint", x-.004, 11.913, 15.996, x+1.004, 12.012, 17.004, "soot", .005, carve=False)
coping(10, 16, 6, 1, 12)
coping(10, 26, 6, 1, 4)


def tread(z, y, length):
    box("worn_centre", 11.15, 3.92, z+.12, 14.85, y, z+length-.12, "inset", .008, carve=False)
    for x in (11, 14.85):
        box("kerb", x, 3.92, z, x+.15, y, z+length, "cap", .008, carve=False)
    for s in (z, z+length-.12):
        box("nosing", 11.15, 3.92, s, 14.85, y, s+.12, "cap", .008, carve=False)


# 92 and 136. Two sloping strips connect three landings.
for k in range(3):
    z, y = 17 + 3*k, 4+k
    tread(z, y, 3 if k == 2 else 2)
    if k < 2:
        section = [(y-.08, z+2), (y, z+2), (y+1, z+3), (y-.08, z+3)]
        solid("rise", [(11, h, s) for h, s in section], [(15, h, s) for h, s in section], "cap", 0, .009, carve=False)


def ledge(start, length, corner=False):
    """Sweep one closed run of pleated rock. At the corner the shared section
    lies on the mitre, from the foot of the wall to the outermost ridge."""
    bm = bmesh.new()
    last = None
    for i in range(length * 4 + 1):
        ridge = (.06, .84, 1, .54)[i % 4]
        ridge = min(1, max(0, ridge + rng.uniform(-.17, .14)))
        if corner and i == 8:
            ridge = 1
        foot = 2.45 - .48*ridge + rng.uniform(-.19, .12)
        reach = .53 + .46*ridge
        lean = rng.uniform(-.11, .11)
        # Shared vertices across the grooves keep the bottom silhouette solid.
        section = ((-.025, 2.47), (-.025, 4.65), (.28, 4.79+.18*ridge),
                   (.72*reach, 4.48+.38*ridge), (reach, 3.94+rng.uniform(-.21, .22)),
                   (.94*reach, 3.34+rng.uniform(-.25, .16)), (.86*reach, foot), (.32, foot+.14))
        row = []
        for d, h in section:
            s = i/4
            if i not in (0, length*4) and not (corner and i == 8):
                s += lean*(h-3.5)*.57 + rng.uniform(-.027, .027)
            if not corner or i < 8:
                x, z = start+s, 17+d
            elif i == 8:
                x, z = 18+d, 17+d
            else:
                x, z = 18+d, 19-s
            row.append(bm.verts.new(P(x, h, z)))
        if last:
            for j in range(len(row)):
                bm.faces.new((last[j-1], last[j], row[j], row[j-1]))
        else:
            bm.faces.new(row)
        last = row
    bm.faces.new(last)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    add("outcrop", bm, "cap")


ledge(1, 9)
ledge(16, 19, True)


# 8, 99, 122. The cut wall is crowned with pierced iron circlets.
def crown(x, z, tall=False):
    y = 11 if tall else 7
    if tall:
        turn("tower", x, 7, z, [(.46, 0), (.49, .14), (.44, .35), (.43, 3.74), (.47, 4)], "cliff")
    turn("crown", x, y, z, [(.44, 0), (.46, .06), (.455, .26), (.43, .29), (.41, .25), (.41, .02)], "steel")
    ring("lip", (x, y+.05, z), .435, .026, "iron")
    for j in range(6):
        u, v = cos(j*tau/6), sin(j*tau/6)
        taper("prong", (x+.43*u, y+.2, z+.43*v), (x+.47*u, y+.94, z+.47*v), .086, .006, "steel")
        oval("stud", x+.455*u, y+.16, z+.455*v, .035, .064, .035, "pewter")


for i in range(2, 17):
    crown(17.5, i+.5)
for i in range(2, 9):
    crown(i+.5, 16.5)
for x, z in ((9.5, 16.5), (16.5, 16.5), (17.5, 1.5)):
    crown(x, z, True)


def gargoyle(x):
    oval("head", x, 7.84, 17.45, .49, .84, .43, "steel")
    oval("jaw", x, 7.38, 17.67, .42, .37, .31, "steel")
    oval("maw", x, 7.58, 17.86, .38, .32, .114, "soot")
    oval("snout", x, 7.94, 17.81, .4, .26, .21, "steel")
    for s in (-1, 1):
        q = x+s*.3
        taper("ear", (q, 8.08, 17.42), (x+s*.43, 9.91, 17.05), .17, .009, "steel")
        oval("eye", x+s*.205, 8.34, 17.76, .12, .21, .085, "pewter")
        oval("pupil", x+s*.205, 8.34, 17.835, .028, .14, .02, "iron")
        rod("brow", (x+s*.06, 8.48, 17.78), (x+s*.36, 8.65, 17.61), .057, "steel")
        oval("nostril", x+s*.13, 8.02, 17.992, .055, .061, .031, "soot")
        for d in (.1, .265):
            taper("fang", (x+s*d, 7.81, 17.948), (x+s*d*.82, 7.48 if d < .2 else 7.29, 17.963), .073, .006, "pewter")


for x in (10.5, 15.5):
    gargoyle(x)

# 197. A narrow parting between the two lengths of nursery cloth.
rod("pole", (10.94, 12.96, 26.48), (15.06, 12.96, 26.48), .04, "iron")
for start in (11.28, 13.28):
    def drape(u, v):
        return (start + 1.68*u + .04*sin(v*4), 5.13 + 7.75*v + .046*cos(8*pi*u),
                26.5 + .086*sin(8*pi*u+.24*v) + .038*sin(16*pi*u))
    sheet("curtain", drape, 72, 32, "night_sky", 1.08, 2.45, .018)
    for i in range(6):
        ring("loop", (start+1.68*i/5, 12.93, 26.49), .087, .016, "brass", (0, pi/2, 0))


# ------------------------------------------------------- fireplace, 112-115
box("hearth", 2, 4, 1, 5, 5, 4, "cap", .033)
box("ash", 2.12, 4.97, 1.12, 4.88, 5.01, 3.88, "inset", .009, carve=False)
for x0, z0, x1, z1 in ((2, 4, 5, 4.5), (5, 1, 5.5, 4), (5, 4, 5.5, 4.5)):
    box("hearth_step", x0, 4, z0, x1, 4.53, z1, "cap", .024)
box("fireback", 1, 4, 0, 5, 10, 1, "cliff", .025)
box("fireback", 1, 4, 1, 2, 10, 4, "cliff", .025)
coping(1, 3, 4, 1, 10)
coping(4, 0, 1, 3, 10)
box("hood", 1, 10, 0, 4, 11, 3, "inset")
wall(1, 2, 3, 1, 19, 11)
wall(3, 0, 1, 2, 19, 11)
for k in range(3):
    t = k*pi/3+.12
    dx, dz = 1.36*cos(t), 1.36*sin(t)
    h = 5.18+.075*k
    rod("log", (3.5-dx, h, 2.5-dz), (3.5+dx, h, 2.5+dz), .115, "oak")
    for s in (-1, 1):
        rod("endgrain", (3.5+s*dx, h, 2.5+s*dz), (3.5+s*dx*1.012, h, 2.5+s*dz*1.012), .098, "arm")
        taper("foot", (3.5+s*.65*cos(t), 5, 2.5+s*.65*sin(t)),
              (3.5+s*.52*cos(t), 5.91, 2.5+s*.52*sin(t)), .033, .069, "pot")
turn("kettle", 3.5, 5, 2.5, [(0, .52), (.46, .59), (.74, .94), (.81, 1.45), (.65, 2.04),
                             (.74, 2.22), (.7, 2.32), (.61, 2.28), (.585, 1.94)], "pot")
for s in (-1, 1):
    ring("lug", (3.5+s*.785, 6.61, 2.5), .139, .04, "pot")
oval("potion", 3.5, 7.07, 2.5, .61, .043, .61, "brew")
for k in range(13):
    t, r = rng.random()*tau, rng.uniform(.07, .5)
    b = rng.uniform(.023, .074)
    oval("bubble", 3.5+r*cos(t), 7.096, 2.5+r*sin(t), b, b*1.4, b, "foam")
for s in (-1, 1):
    curve("vapour", [(3.5+s*(.22+.07*sin(i*.36)), 7.16+i*.032, 2.5+.05*cos(i*.34)) for i in range(28)], .009, "brew")


# ---------------------------------------------------------- wall ornaments
# 98. A hammered ten-point compass rose on a convex shield.
oval("shield", 2.055, 7.51, 6.5, .135, 2.51, 1.22, "pot")
ring("rim", (2.083, 7.51, 6.5), 1.2, .041, "pewter", (0, pi/2, 0))
for i in range(20):
    def point(j):
        t = j*tau/20
        r = .43 if j % 2 else (1.11 if j % 4 == 0 else .92)
        return 2.2, 7.51+2*r*cos(t), 6.5+r*sin(t)
    face = [(2.36, 7.51, 6.5), point(i), point(i+1)]
    solid("ray", face, [(x-.05, y, z) for x, y, z in face], "ice" if i % 2 else "pewter", 0, .004, carve=False)
oval("boss", 2.35, 7.51, 6.5, .069, .26, .13, "ice")


def scroll(u, v):
    return (6.14+1.69*u+.035*sin(8*v), 6.29+4.22*v+.042*sin(7*u)-.48*(u > .74)*v**18,
            1.061+.028*cos(11*u)+.067*(1-v)**8+.047*sin(4*v+3*u))


sheet("decree", scroll, 48, 54, "parchment", thick=.009)
for u, v in ((.05, .96), (.08, .1), (.92, .12)):
    x, y, z = scroll(u, v)
    oval("pin", x, y, z+.01, .066, .13, .046, "iron")

# 7. The silver S crossing the dark glass is raised above the rim.
oval("glass", 12, 9, 1.04, .81, 1.76, .083, "mirror")
ring("mirror_frame", (12, 9, 1.08), .833, .054, "steel", (pi/2, 0, 0))
ring("silvering", (12, 9, 1.117), .735, .014, "pewter", (pi/2, 0, 0))
curve("glint", [(12+.62*cos(t), 9+1.24*sin(t), 1.115) for t in (.26+i*.048 for i in range(19))], .022, "ice")
curve("ribbon", [(12-.74*sin(t), 9+2.01*t/pi, 1.166) for t in (-pi+i*tau/64 for i in range(65))], .065, "cap")
coping(10, 1, 4, 1, 6)
for x in (10.5, 13.5):
    turn("support", x, 4, 1.5, [(.45, 0), (.47, .12), (.42, .3), (.4, 1.74), (.46, 1.9), (.46, 2)], "cliff")

# 24. Bone brow, hollow sockets and a row of little teeth.
oval("skull", 12.5, 7.56, 1.48, .265, .452, .273, "cream")
oval("jaw", 12.5, 7.23, 1.57, .197, .2, .216, "cream")
for s in (-1, 1):
    oval("socket", 12.5+s*.112, 7.59, 1.71, .085, .139, .053, "soot")
taper("nose", (12.5, 7.32, 1.769), (12.5, 7.49, 1.77), .044, .008, "soot")
for k in range(-2, 3):
    oval("tooth", 12.5+k*.058, 7.183, 1.78-.013*k*k, .025, .078, .025, "wax")


# -------------------------------------------------------- three standards, 95
def standard(x, z):
    for k in range(3):
        t = k*tau/3+.21
        def radial(r, h):
            return x+r*cos(t), h, z+r*sin(t)
        scrollwork = [radial(.31+.118*cos(q), 4.29+.235*sin(q)) for q in (pi+i*1.48*pi/24 for i in range(25))]
        curve("scroll_foot", scrollwork + [radial(.29, 4.87), radial(.17, 5.09), radial(.03, 5.14)], .042, "iron")
        curve("twist", [(x+.089*cos(t+i*.34), 5.08+i*.054, z+.089*sin(t+i*.34)) for i in range(61)], .048, "steel")
    for h in (5.11, 8.23):
        turn("collar", x, h, z, [(.12, -.16), (.185, -.1), (.176, 0), (.19, .08), (.12, .14)], "steel")
    turn("drip_pan", x, 8.25, z, [(.09, 0), (.28, .12), (.45, .29), (.46, .35), (.42, .37), (.31, .29), (0, .28)], "iron")
    turn("beeswax", x, 8.52, z, [(.23, 0), (.248, .12), (.24, 1.01), (.22, 1.13), (.08, 1.04), (0, 1.02)], "honey")
    for j in range(6):
        t = j*tau/6
        h = rng.uniform(.11, .38)
        oval("wax_run", x+.233*cos(t), 9.59-h, z+.233*sin(t), .027, h, .027, "honey")
    rod("wick", (x, 9.55, z), (x+.016, 9.74, z), .018, "soot")
    turn("light", x, 9.66, z, [(0, 0), (.064, .12), (.05, .24), (0, .47)], "flame")
    LAMPS.append(((x, 10.09, z), .36, .14))


for x, z in ((9.5, 1.5), (14.5, 1.5), (2.5, 8.5)):
    standard(x, z)


# ------------------------------------------------------------ bed, 117/121
for z in (13.05, 14.95):
    box("bedrail", 2, 4.44, z-.05, 5, 4.77, z+.05, "bed_wood", .025)
for x, high in ((2.08, 6.72), (4.92, 5.76)):
    for z in (13.09, 14.91):
        box("post", x-.08, 4, z-.08, x+.08, high+.09, z+.08, "oak", .021)
    for k in range(2):
        h = (high-4.45)/2
        box("endboard", x-.056, 4.45+k*h, 13.13, x+.056, 4.45+(k+1)*h, 14.87, "oak", .018)
    box("cornice", x-.075, high-.1, 13.05, x+.075, high+.04, 14.95, "oak", .019)
box("slats", 2.12, 4.48, 13.1, 4.88, 4.71, 14.9, "door")
pad = cushion(3.5, 4.98, 14, 2.72, 1.88, .33)
for s in (-1, 1):
    sheet("ticking", lambda u, v: pad(u, v, s), 42, 32, "bed_teal", 2.7, 1.9, .015)


def pelt(u, v):
    p = .5+(u-.5)*(.66+.065*sin(v*9))+.136*(v-.5)+.013*sin(v*24+u)
    q = .025+.95*v+.014*sin(19*u+v)
    x, y, z = pad(p, q)
    return x, y+.1+.082*sin(12*u+4*v)**2+.07*cos(9*v+u), z


sheet("leopard", pelt, 52, 42, "hide", thick=.05)

# ----------------------------------------------------------- table and seats
def trestles(x, width, length, top, count):
    for k in range(count):
        left = x + k*width/count
        box("board", left+.004, top-.24, 5, left+width/count-.004, top, 5+length, "oak", .035, 1)
    for side in (x+.18, x+width-.18):
        for z in (5.32, 5+length-.32):
            box("leg", side-.069, 4, z-.187, side+.069, top-.21, z+.187, "oak", .018, 2)
            for h in (4.36, top-.46):
                oval("peg", side+.07, h, z, .022, .077, .042, "arm")
        box("brace", side-.05, 4.23, 5.32, side+.05, 4.49, 5+length-.32, "door", .014)
    for z in (5.32, 5+length-.32):
        box("apron", x+.12, top-.55, z-.05, x+width-.12, top-.21, z+.05, "oak", .018)


for x in (8, 10, 12):
    trestles(x, 2, 4, 7, 5)
trestles(14, 1, 3, 6, 3)
trestles(8.47, 1, 3, 6, 3)  # second seat tucked into the first table bay


# ------------------------------------------------------------ vessels
def bottle(x, y, z, kind):
    profiles = {
        105: [(.21, 0), (.25, .09), (.25, 1.09), (.22, 1.27), (.09, 1.45), (.09, 1.83)],
        106: [(.31, 0), (.35, .08), (.31, .25), (.104, .86), (.104, 1.15)],
        107: [(.13, 0), (.243, .17), (.264, .49), (.203, .76), (.086, .91), (.086, 1.23)]}
    profile = profiles[kind]
    r, h = profile[-1]
    turn("flask", x, y, z, profile + [(r+.051, h+.036), (r+.047, h+.125), (r-.015, h+.14), (r-.018, h)], "cobalt")
    taper("cork", (x, y+h, z), (x, y+h+.16, z), r-.017, r-.008, "leather_tan")
    if kind == 105:
        def label(u, v):
            t = -.54+1.67*u
            return x+.256*sin(t), y+.35+.48*v+.024*u, z+.256*cos(t)
        sheet("label", label, 22, 3, "cream", thick=.005)


def brushes(x, y, z):
    turn("pitcher", x, y, z, [(.28, 0), (.385, .19), (.322, .69), (.235, 1.16), (.32, 1.54),
                              (.377, 1.64), (.31, 1.69), (.2, 1.18), (.245, .53), (0, .22)], "clay")
    for dx, dz, h in ((-.28, .07, 2.42), (.13, -.15, 2.91), (.26, .07, 2.31)):
        p = x+dx, y+h, z+dz
        rod("handle", (x, y+.49, z), p, .029, "door")
        taper("bristles", p, (x+dx*1.13, y+h+.23, z+dz*1.13), .044, .017, "iron")
        rod("binding", (x+dx*.94, y+h-.12, z+dz*.94), p, .037, "brass")


def dish(x, y, z, r=.414):
    # Roll the lip back into a steep, darker fired interior.
    h = r*1.14
    profile = [(0, 0), (.4, 0), (.49, .1), (.84, .57), (.99, .94),
               (.95, 1), (.84, .93), (.69, .54), (.42, .26), (0, .22)]
    shell = lathe("bowl", (x, z), smooth_profile([(r*u, y+h*v) for u, v in profile], 4), "clay", 48)
    shell.data.materials.append(M["fired"])
    for face in shell.data.polygons:
        if face.index >= 6*4*48:
            face.material_index = 1


for x, y, z, kind in ((4.5, 11, 1.5, 106), (4.5, 11, 2.32, 105), (10.5, 7, 1.5, 105),
                      (13.5, 7, 1.5, 106), (9.5, 7, 8.5, 106), (10.5, 7, 7.5, 107), (12.5, 7, 8.5, 105)):
    bottle(x, y, z, kind)
brushes(2.5, 11, 3.5)
brushes(12.5, 7, 6.5)
dish(3.5, 11, 3.5)
taper("charcoal", (3.5, 11.12, 3.5), (3.48, 11.63, 3.5), .21, .018, "steel")
dish(11.5, 7, 1.5)
dish(9.5, 7, 5.5)
bowl(11.5, 7, 6.5, .47, .21)
for k in range(2):
    dish(11.5, 7.17+k*.14, 6.5, .35-k*.04)
bowl(10.5, 7, 8.5, .48, .24)
turn("ochre", 10.5, 7.13, 8.5, [(.29, 0), (.235, .2), (.09, .47), (0, .53)], "petal")
turn("mortar", 11.5, 7, 8.5, [(.21, 0), (.16, .1), (.135, .37), (.31, .78), (.29, .84), (.2, .61), (0, .48)], "clay")
taper("pestle", (11.48, 7.55, 8.5), (11.74, 8.31, 8.35), .094, .066, "oak")
dish(13.45, 7, 7.03, .31)
taper("powder", (13.45, 7.14, 7.03), (13.46, 7.59, 7.03), .232, .012, "cobalt")
dish(13.03, 7, 7.56, .31)
for i in range(4):
    oval("berry", 13.03+.111*cos(i*1.7), 7.29, 7.56+.106*sin(i*1.7), .061, .12, .063, "mirror")
turn("ink", 13.62, 7, 7.71, [(.13, 0), (.17, .08), (.102, .31), (.12, .36), (.065, .38), (.055, .29)], "steel")

# 110. A tarnished globe on a little wooden stove, with a projecting handle.
turn("burner", 9.5, 7, 7.5, [(.26, 0), (.3, .11), (.257, .65), (.2, .85), (.24, 1.07)], "door")
for h in (7.12, 7.7, 8.05):
    ring("band", (9.5, h, 7.5), .265, .034, "brass")
rod("stem", (9.5, 7.56, 7.75), (9.5, 7.59, 8.22), .04, "iron")
oval("grip", 9.5, 7.59, 8.18, .074, .131, .17, "leather_red")
turn("retort", 9.5, 8, 7.5, [(.19, 0), (.35, .21), (.43, .69), (.35, 1.11), (.13, 1.37),
                            (.12, 1.61), (.19, 1.72), (.17, 1.8), (.09, 1.79), (.09, 1.56)], "bronze")


# ------------------------------------------------------------------- light
bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.85, angle=radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*k, shadow_soft_size=size)
light("POINT", "potion_light", (3.5, 7.61, 2.5), "55FFB6", 9, shadow_soft_size=.29)
fill("A3A8A6", .58)
for at, target in (((20, 13, 10), (17, 7, 10)), ((7, 13, 20), (7, 7, 16))):
    rim = light("AREA", "cool_edge", at, "CBD9E4", 60, shape="DISK", size=9)
    aim(rim, target)
    rim.visible_camera = False


# ---------------------------------------------------------- separate actors
def portcullis():
    for k in range(5):
        z = 9.18+.413*k
        rod("bar", (1.5, 4.07, z), (1.5, 9.31, z), .055, "steel")
        for y in (5.66, 7.96):
            box("strap", 1.415, y-.158, z-.084, 1.64, y+.158, z+.084, "iron", .012, carve=False)
            oval("bolt", 1.645, y, z, .028, .077, .04, "pewter")
    for y in (5.66, 7.96):
        box("crossbar", 1.47, y-.118, 8.97, 1.61, y+.118, 11.09, "iron", .017, carve=False)
    return (768, 1024, 4608), (-236, -17, -174, 91)


def globe():
    x, z = 1392/512, 12.5
    turn("foot", x, 4, z, [(.321, 0), (.361, .11), (.342, .41), (.27, .54), (0, .56)], "iron")
    oval("orb", x, 5.51, z, .49, .98, .49, "chart")
    # Tilt the meridian and axle together in the plane of the picture.
    centre = P(x, 5.51, z)
    up = Vector((.34, .34, .877)).normalized()
    side = Vector((1, -1, 0)).normalized()
    def local(h, d):
        p = centre + h*up + d*side
        return p.x, 2*p.z, -p.y
    curve("meridian", [local(.503*cos(i*tau/64), .503*sin(i*tau/64)) for i in range(65)], .037, "steel")
    rod("axis", local(.48, 0), local(.88, 0), .039, "brass")
    rod("key_handle", local(.88, -.208), local(.88, .208), .045, "oak")
    return (1392, 1024, 6400), (-256, 68, -210, 132)


def note():
    sheet("note", lambda u, v: (13.14+.68*u, 7.034+.013*sin(6*u+v), 6.27-.91*v),
          16, 16, "note", thick=.006)
    return (6656, 1792, 3232), (161, 113, 208, 141)


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {124: portcullis, 128: globe, 238: note}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite == 124 and o.type == "MESH":
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, no hardware or cast shadows.
# mago_parchment.png 4:5 (97) - aged pale buff vellum, generous blank margins,
# fine faded brown double rule, flourished corners, a dense rectangular field of
# tiny sepia script with a large curling initial and a little diagram at centre.
# mago_note.png 3:4 (sprite 238) - ivory scrap with three bold dark angular
# handwritten runes across the middle and a small grey circular seal at upper right.
