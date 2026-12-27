"""Room 41, the cutaway saucer. Run as den.py, or add --grm 0 (in flight) or --sprite 149/156/199/201/209."""
import sys
from math import atan2, cos, sin, pi, tau, sqrt
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, Nodes, add, box, glow, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import hose

WINDOW = (-392, -248, 440, 440)
a = options()
FLYING = a.grm == 0      # the hatch shut, the legs and the stair drawn in
steps, proxy = [], []

for name, colour, rough, metal in (
        ("wine", "7C0407", .33, .12), ("cherry", "B41A1B", .3, .08),
        ("honey", "EDB452", .32, .19), ("butter", "FFC860", .5, .04),
        ("navy", "174D74", .27, .32), ("lip", "549BC1", .24, .45),
        ("glass", "2F5C68", .1, .3), ("seal", "101822", .54, .08),
        ("petrol", "123436", .32, .52), ("alloy", "638792", .34, .58),
        ("chrome", "8E9092", .3, .6), ("ivory", "DFDBCE", .35, .29),
        ("lead", "837A74", .55, .2), ("plate", "B9B4B1", .5, .15),
        ("hatch", "6E6C60", .42, .3), ("stripe", "EDB449", .45, .22),
        ("hide", "840A0E", .42, .02), ("welt", "75131B", .42, .02),
        ("tank", "416069", .38, .44), ("belt", "383343", .41, .32)):
    M[name] = paint(name, colour, rough, metal, bump=.13 if name == "hide" else .055,
                    coat=.55 if rough < .33 else .18, dirt=.12)
def banded():
    """The hull's gold, painted with the soft lighter stripe that runs along its shoulder."""
    n = Nodes("honey")
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(1, 1, "Object"), xyz.inputs[0])
    h = n.math("SUBTRACT", xyz.outputs[2], 5.7)
    c = n.ramp(n.math("DIVIDE", h, 1.35), (0, "D8A246"), (.3, "B28740"), (.52, "C09345"), (.57, "EBB758"), (.68, "EBB758"),
               (.73, "C09345"), (.97, "98743A"))
    return n.done(n.surface(c, .4, coat=.3))


M["honey"] = banded()
M["pale"] = paint("pale", "9CCBD4", .4, .2, dirt=.1)
M["cyan"] = glow("cyan", "87F6FF", 1.15)
M["pilot"] = glow("pilot", "FF5825", 1.65)


def slab(name, x, y, z, X, Y, Z, mat, bevel=.016):
    return box(name, x, y, z, X, Y, Z, mat, bevel, carve=False)


def beads(name, points, r, mat, flat=1):
    """Batch the many small fasteners in one mesh per run. (One bmesh.ops call each took ten minutes.)"""
    ball = [(r*sin(pi*k/8)*cos(tau*i/12), r*sin(pi*k/8)*sin(tau*i/12), r*flat*cos(pi*k/8)) for k in range(9) for i in range(12)]
    bm = bmesh.new()
    for p in points:
        c = P(*p)
        v = [bm.verts.new((c.x+x, c.y+y, c.z+z)) for x, y, z in ball]
        for k in range(8):
            for i in range(12):
                n = (i+1) % 12
                if k == 0:
                    bm.faces.new((v[i], v[12+i], v[12+n]))
                elif k == 7:
                    bm.faces.new((v[84+i], v[96+i], v[84+n]))
                else:
                    bm.faces.new((v[12*k+i], v[12*k+12+i], v[12*k+12+n], v[12*k+n]))
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    return add(name, bm, mat, smooth=True)


def sweep(name, rows, mat, closed=False, ends=False):
    bm = bmesh.new()
    rings = [[bm.verts.new(P(*p)) for p in row] for row in rows]
    for b, c in zip(rings, rings[1:]):
        for i in range(0 if closed else 1, len(b)):
            bm.faces.new((b[i-1], b[i], c[i], c[i-1]))
    if ends:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    o = add(name, bm, mat, smooth=True)
    o.data.set_sharp_from_angle(angle=.64)
    return o


def pipe(name, points, r, mat):
    if len(points) > 6:
        return hose(points, r, mat)
    for p, q in zip(points, points[1:]):
        rod(name, p, q, r, mat)
    beads(name, points, r, mat)


# 1, 2, 58-60, 62, 63. Sweep the same section round all three corners.
# Each station gives the root and outward normal of a rib.
def bend(x, z, start, end, n=32):
    return [(x, z, cos(t), sin(t)) for t in (start+(end-start)*i/n for i in range(n+1))]


left = [(8, 15, 0, 1), *bend(4, 15, pi/2, pi)]
right = [(12, 15, 0, 1), *bend(16, 15, pi/2, 0), *bend(16, 3, 0, -pi/2)]
gold = smooth_profile([(.01, 14), (.36, 13.95), (1.12, 13.38), (1.65, 12.52), (2.02, 11.46)])
red = smooth_profile([(2.02, 11.46), (2.34, 10.1), (2.42, 8.6), (2.19, 7.24),
                      (1.55, 6.46), (.8, 6.05), (.01, 5.94)])


def rib(station, r, y):
    x, z, nx, nz = station
    return x + nx*r, y, z + nz*r


for path in (left, right) + (([(12, 15, 0, 1), (8, 15, 0, 1)],) if FLYING else ()):
    for profile, mat in ((gold, "honey"), (red, "wine")):
        sweep("hull", [[rib(s, r, y) for r, y in profile] for s in path], mat)
    sweep("liner", [[rib(s, .01, 5.94), rib(s, .01, 14)] for s in path], "hatch")
    if path in (left, right):
        sweep("end", [[rib(s, r, y) for r, y in gold + red[1:]] for s in
                      (path[-1], (*path[-1][:2], 0, 0))], "honey")
    bolts = []
    for p, q in zip(path, path[1:]):
        length = sqrt((p[0]-q[0])**2 + (p[1]-q[1])**2)
        if length:
            for i in range(round(length/.8)):
                bolts.append(rib(tuple(u+(v-u)*(i+.5)/round(length/.8) for u, v in zip(p, q)), 2.18, 10.86))
    corners = ((4, 15, pi/2),) if path is left else ((16, 15, 0), (16, 3, -pi/2)) if path is right else ()
    for x, z, t in corners:
        bolts.extend(rib(s, 2.18, 10.86) for s in bend(x, z, t+.14, t+pi/2-.14, 4))
    beads("rivet", bolts, .078, "chrome")

if not FLYING:
    # 8-10. Paired links between the ball joints, with a telescoping lower shank.
    for x, z, u, v in ((2.56, 16.44, 3.5, 15.5), (17.44, 1.56, 16.5, 2.5), (17.44, 16.44, 17, 16)):
        lathe("suction", (x, z), smooth_profile([(.02, .04), (1.23, .04), (1.38, .35), (1.27, .84),
              (.94, 1.26), (.66, 1.37), (.71, 1.64), (.44, 2.12), (.19, 2.86), (.14, 3.1)], 5), "cherry")
        front = x > 10 and z > 10
        lo, hi = (x, 3.56, z), (u, 5.5 if front else 4.65, v)
        rod("ram", (x, 2.8, z), lo, .16, "chrome")
        rod("socket", hi, (u, 7.8, v), .31, "chrome")
        beads("joint", [hi], .49, "chrome")
        beads("ankle", [lo], .31, "chrome")
        for d in (-.14, .14):
            dz = -d if front else d
            rod("link", (x+d, lo[1], z+dz), (u+d, hi[1], v+dz), .077, "chrome")
        if front:
            rod("pin", (x-.29, lo[1], z+.29), (x+.29, lo[1], z-.29), .2, "chrome")

    # 7, 25, 67. The stripes run across the landing, parallel to the screen.
    slab("threshold", 8, 6.42, 15, 12, 6.98, 17, "seal")
    for i in range(5):
        lo, hi = 22.72+i*1.52, 23.48+i*1.52
        edge = [(x, z) for x, z in ((8, 15), (12, 15), (12, 17), (8, 17)) if lo <= x+z <= hi]
        for s in (lo, hi):
            if 23 < s < 29:
                edge.append((max(8, s-17), min(17, s-8)))
                edge.append((min(12, s-15), max(15, s-12)))
        edge = list(dict.fromkeys(edge))
        if len(edge) >= 3:
            cx, cz = (sum(q)/len(edge) for q in zip(*edge))
            edge.sort(key=lambda p: atan2(p[1]-cz, p[0]-cx))
            solid("warning", *[[(x, y, z) for x, z in edge] for y in (6.97, 7)], "stripe", bevel=0)
    sheet("ramp", lambda u, v: (8+4*u, 6+v, 14+v), 1, 1, "petrol", thick=.08)

    # 3-6. Seven visible treads and the lip of the landing.
    for i in range(7):
        z, y = 17+i*.5, 6.5-i*.5
        steps.append(slab("tread", 8, y-.16, z, 12, y, z+.51, "plate"))
        steps.append(slab("riser", 8, y-.51, z+.45, 12, y-.14, z+.5, "petrol"))
        for j in range(6):
            x = 8+j*2/3
            steps.append(slab("vent", x+.04, y-.45, z+.49, x+.62, y-.2, z+.52, "pale", .01))
        for j in range(4):
            steps.append(rod("grate", (8.02, y, z+.07+j*.11), (11.98, y, z+.07+j*.11), .009, "lead"))
    proxy.append(solid("slope", *[[(x, 6.55, 17), (x, 2.55, 21), (x, 2, 21), (x, 6, 17)]
                                  for x in (8, 12)], "lead", bevel=0))

    # Rib cut through the left cheek and the exposed circular return below the stair.
    outline = [(15+r, y) for r, y in gold + red[1:] if y >= 7]
    solid("bulkhead", *[[(x, y, z) for z, y in outline + [(15, 7)]] for x in (7.94, 8)], "seal", bevel=0)
    for z in (15.08, 16.35):
        rod("rib", (8.04, 7, z), (8.04, 13.9 if z < 16 else 13, z), .055, "petrol")
    for y, z in ((7, 17.22), (10.4, 17.29)):
        rod("rib", (8.04, y, 15), (8.04, y, z), .055, "petrol")
    return_arc = smooth_profile([(17.06, 6.8), (17.24, 5.24), (18.05, 3.34), (19.3, 2.4), (20.4, 2.46)])
    for x, points in ((8.06, outline), (12.04, return_arc)):
        pipe("flange", [(x, y, z) for z, y in points], .12, "petrol")
        beads("stud", [(x+.115, y, z) for z, y in points[2::5]], .057, "chrome")
    for i, mat in enumerate(("wine", "honey")):
        sweep("stair_pan", [[(8, y, z), (12, y, z)] for z, y in return_arc[i*16:i*16+17]], mat)


# 28, 44, 46-48, 53, 57. Lower cabin, checker plate and circular inspection covers.
slab("underfloor", 4, 5.62, 3, 16, 5.94, 15, "seal")
for x, X in ((4, 7), (7, 10), (10, 13), (13, 16)):
    for z in range(3, 15, 3):
        slab("tile", x+.012, 5.9, z+.012, X-.012, 6, z+2.988, "plate" if x >= 10 and z >= 6 else "lead", .008)
        for j in range(1, 24):
            d = j/4
            rod("knurl", (x+max(.02, d-2.98), 6, z+min(2.98, d-.02)),
                (x+min(2.98, d-.02), 6, z+max(.02, d-2.98)), .006, "hatch")
slab("inner", 3.78, 6, 2.8, 4, 14, 15, "hatch")
slab("inner", 4, 6, 2.8, 16, 14, 3, "lead")
for x, z in ((11, 4), (4, 10), (5, 12)):
    slab("machinery", x, 6, z, x+2, 10, z+2, "hatch", .085)
    for dx, dy, dz in ((1, 0, 0), (0, 2, 0), (0, 0, 1)):
        def face(d):
            return x+1+dx*d, 8+dy*d, z+1+dz*d
        for d, e, r, mat in ((.987, 1.025, .9, "seal"), (1.022, 1.065, .855, "chrome"),
                              (1.063, 1.076, .812, "hatch")):
            rod("inspection", face(d), face(e), r, mat)

# 33, 43, 66. The front sector slides across as sprite 209.
lathe("well", (6, 4.5), [(1.52, 5.95), (1.55, 6.05), (1.5, 6.13), (.001, 6.13)], "alloy")
angle = pi*.277
for lo, hi, mat in ((pi-angle, 1.5*pi, "cyan"), (1.5*pi, tau+angle, "tank")):
    for y, h in ((6.1, 9.2), (9.2, 10.1), (10.1, 13)):
        sheet("well_wall", lambda u, v: (6+1.55*cos(lo+(hi-lo)*u), y+(h-y)*v,
                                          4.5+1.55*sin(lo+(hi-lo)*u)), 56, 1,
              "belt" if mat == "tank" and y == 9.2 else mat, thick=.08)
for t in (angle, pi-angle):
    x, z = 6+1.55*cos(t), 4.5+1.55*sin(t)
    lathe("jamb", (x, z), [(.24, 6), (.24, 13)], "tank", cap=True)
    lathe("band", (x, z), [(.246, 9.2), (.246, 10.1)], "belt")
light("POINT", "well_light", (5.66, 9, 4.7), "77EDFF", 28, shadow_soft_size=.8)

# 12, 31, 45. Continuous L with a punched edge and staggered rows of raised studs.
slab("deck", 4, 13, 3, 16, 14, 7, "lead")
slab("deck", 4, 13, 7, 8, 14, 15, "lead")
studs = []
for i in range(48):
    for j in range(48):
        x, z = 4.125+i/4, 3.125+j/4
        if (x < 8 or z < 7) and all(max(abs(x-u), abs(z-v)) > .53 for u, v in ((7.5, 14.5), (7.5, 9.5), (10.5, 6.5), (13.5, 6.5))):
            studs.append((x, 14, z))
beads("collars", studs, .113, "petrol", .24)
beads("studs", [(x, y+.038, z) for x, y, z in studs], .083, "chrome", .41)
for x, z, dx, dz in ((8, 7, 8, 0), (8, 7, 0, 8)):
    for off, inset, y, h, mat in ((.03, 0, 13, 14, "petrol"), (.043, .08, 13.12, 13.88, "ivory"),
                                   (.056, .14, 13.23, 13.77, "petrol")):
        slab("fascia", x+(inset if dx else -.05), y, z+(inset if dz else -.05),
             x+(dx-inset if dx else off), h, z+(dz-inset if dz else off), mat, .006)

# 13. Four tie rods in each open column, between two hollow sockets.
for x, z in ((7.5, 14.5), (7.5, 9.5), (10.5, 6.5), (13.5, 6.5)):
    for y in (6, 12):
        slab("shoe", x-.51, y, z-.51, x+.51, y+2.02, z+.51, "petrol", .035)
        for dx, dz in ((1, 0), (0, 1)):
            for offset, r, mat in ((.515, .432, "ivory"), (.535, .374, "petrol")):
                slab("inset", x+dx*.49-dz*r, y+1-2*r, z+dz*.49-dx*r,
                     x+dx*offset+dz*r, y+1+2*r, z+dz*offset+dx*r, mat, .007)
            if y == 6:
                for d, r, mat in ((.56, .21, "chrome"), (.58, .157, "seal")):
                    rod("nut", (x+.53*dx, 7, z+.53*dz), (x+d*dx, 7, z+d*dz), r, mat)
    for dx in (-.36, .36):
        for dz in (-.36, .36):
            lathe("tie", (x+dx, z+dz), [(.13, 8), (.13, 8.18), (.085, 8.24), (.085, 11.76),
                                        (.13, 11.82), (.13, 12)], "alloy", 24)
    lathe("socket", (x, z), [(.46, 14.0), (.46, 14.12), (.43, 14.17), (.38, 14.17), (.36, 14.1), (.34, 14.03)], "chrome")
    rod("recess", (x, 14.02, z), (x, 14.05, z), .37, "seal")

# 27, 29, 32. The grab rails curl under at the ends.
for run in ([(8, 10), (8, 14)], [(14, 7), (16, 7)],
            [(8, 9), (8, 7.72), *[(8.72-.72*cos(i*pi/24), 7.72-.72*sin(i*pi/24))
                                    for i in range(1, 13)], (10, 7)]):
    ends = []
    for p, q in ((run[0], run[1]), (run[-1], run[-2])):
        x, z = p
        d = sqrt((q[0]-x)**2+(q[1]-z)**2)
        dx, dz = (q[0]-x)/d, (q[1]-z)/d
        u, v = x+.41*dx, z+.41*dz
        ends.append((u, v))
        rod("upright", (u, 13.55, v), (u, 16.63, v), .088, "alloy")
        pipe("return", [(x+dx*.26*(1-sin(t)), 16.1+.53*cos(t), z+dz*.26*(1-sin(t)))
                        for t in (i*pi/12 for i in range(13))], .095, "navy")
    for h in (15.09, 15.58, 16.63):
        path = [ends[0], *run[1:-1], ends[1]]
        if h == 16.63:
            path = [(x+(p-x)*.15/.41, z+(q-z)*.15/.41) for (x, z), (p, q) in
                    zip(ends, (run[0], run[-1]))]
            path = [path[0], *run[1:-1], path[1]]
        pipe("rail", [(x, h, z) for x, z in path], .095 if h > 16 else .042, "navy" if h > 16 else "alloy")

# 30. Ladder to the machinery deck.
for x in (11.26, 12.74):
    lathe("boot", (x, 6.46), [(.29, 6), (.28, 6.15), (.095, 6.58)], "cherry")
    pipe("stringer", [(x, 6.37, 6.46), (x, 13.15, 6.46)] +
         [(x, 13.15+.85*sin(i*pi/24), 6.035+.425*cos(i*pi/24)) for i in range(1, 13)], .078, "alloy")
for i in range(8):
    y = 6.93+i*.8
    slab("rung", 11.22, y-.18, 6.34, 12.78, y, 6.62, "alloy", .038)
    rod("nose", (11.27, y-.08, 6.61), (12.73, y-.08, 6.61), .027, "chrome")


# 15-19, 22-23, 35, 39. A wraparound aperture and two smaller racetrack windows.
# s is distance along the two walls from their common corner.
def wall_point(s, y, d):
    t = abs(s)
    if t < 1:
        phi = (1-t)*pi/4
        u, v = 1-(1-d)*sin(phi), 1-(1-d)*cos(phi)
    else:
        u, v = t, d
    if s < 0:
        u, v = v, u
    return 4+u, y, 3+v


def panel(start, stop, lower, upper):
    rows = []
    n = max(12, round((stop-start)*32))
    for k in range(n+1):
        s = start+(stop-start)*k/n
        b, h = lower(s), upper(s)
        rows.append([wall_point(s, y, d) for y, d in
                     ((b, -.17), (b, -.025), (b+.05, 0), (h-.07, 0), (h, -.04), (h, -.17))])
    sweep("canopy", rows, "butter", True, True)


def crown(s):
    return 21.23 + .42*max(0, 1-abs(s))**2 - 5.94*(1-sqrt(max(0, 1-(max(0, abs(s)-10.85)/1.15)**2)))


def sill(s):
    return 13.95


for start, stop in ((-12, -9), (-6, -5), (5, 6), (9, 12)):
    panel(start, stop, sill, crown)
for start, stop in ((-9, -6), (-5, 5), (6, 9)):
    def half(s):
        return 1.17*sqrt(max(0, 1-(max(0, 1-min(s-start, stop-s)/.61))**2))

    for sign in (-1, 1):
        def edge(s):
            return 19.55+sign*half(s)
        panel(start, stop, sill if sign < 0 else edge, edge if sign < 0 else crown)
        sheet("reveal", lambda u, v: wall_point(start+(stop-start)*u, edge(start+(stop-start)*u),
                                               -.18+.15*v), 128, 1, "chrome", thick=.012)
for sign in (-1, 1):
    pipe("rolled_edge", [wall_point(sign*i/10, crown(i/10), -.11) for i in range(121)], .061, "honey")

# 34, 36-38, 40-42. The wave ends at the two cut faces of the hatch.
for start, stop, side in ((4, 16, False), (3, 15, True)) if FLYING else ((4, 8, False), (12, 16, False), (3, 15, True)):
    rows = []
    for i in range((stop-start)*24+1):
        s = start+i/24
        h = 15.32-.55*cos(pi*(s-start))
        rows.append([(16+d, y, s) if side else (s, y, 15+d) for d, y in
                     ((-.04, 13.91), (.21, 13.91), (.21, h-.14), (.185, h-.04),
                      (.135, h), (.04, h), (-.02, h-.06), (-.04, h-.17))])
    sweep("scallop", rows, "butter", True, True)
for x, z in ((4, 15), (16, 15), (16, 3)):
    lathe("corner", (x, z), [(.21, 13.91), (.21, 14.66), (.16, 14.79), (.001, 14.79)], "butter")
for y in () if FLYING else (14.2, 14.57):
    beads("cut_bolts", [(8.01, y, 15.09)], .041, "chrome")

# 14, 20, 21, 26. Channel-stitched vinyl on one bent plinth.
def couch(t, r, h):
    if t < 0:
        return 4+r, h, 5-t
    if t > pi:
        return 6+t-pi, h, 3+r
    return 6-(2-r)*cos(t/2), h, 5-(2-r)*sin(t/2)


for start, stop in ((-3, -.75), (-.75, pi+.75), (pi+.75, pi+3)):
    def seat(u, r, h, gap=.02):
        return couch(start+gap+(stop-start-2*gap)*u, r, h)
    sweep("plinth", [[seat(i/32, r, h) for r, h in ((.02, 14), (1.99, 14), (1.99, 14.68),
          (1.91, 14.8), (.91, 14.8), (.11, 16.77), (.02, 16.76))] for i in range(33)], "navy", True, True)
    channels = round((stop-start)*2.5)
    for back in (False, True):
        section = ([(.05, 16.5), (.08, 16.85), (.24, 16.99), (.49, 16.85), (.82, 16.22),
                    (1.04, 15.39), (.93, 14.94), (.56, 15.06)] if back else
                   [(.72, 14.68), (.74, 15.14), (1.12, 15.39), (1.69, 15.36), (1.94, 15.14),
                    (1.99, 14.78), (1.87, 14.67)])
        rows = []
        for i in range(channels*16+1):
            u = i/(channels*16)
            pinch = .055*cos(pi*u*channels)**12 + .085*abs(2*u-1)**14
            rows.append([seat(u, r-pinch if back else r, h-pinch*1.6, .13 if back else .07) for r, h in smooth_profile(section, 4)])
        sweep("bolster", rows, "hide", True, True)
    beads("buttons", [seat((k+.5)/channels, .85, 16.19) for k in range(channels)], .048, "welt")
    pipe("piping", [seat(i/32, 1.982, 14.78) for i in range(33)], .022, "welt")


# 64, 65, 68, 69. The two movable lids meet their drums along the
# V-shaped matte in the original. Convert that screen line back to layers.
def join(x, z, dx, dz, bottom):
    return (12*(x+dx+z+dz)-bottom+12*abs(dx-dz))/15


def drum(x, z, bottom=None):
    lathe("plinth", (x, z), [(.89, 14), (.926, 14.14), (.89, 14.29), (.77, 14.38)], "navy")
    lathe("beading", (x, z), [(.92, 14.095), (.927, 14.16), (.92, 14.19)], "lip")
    def shell(u, v):
        dx, dz = .79*cos(tau*u), .79*sin(tau*u)
        h = join(x, z, dx, dz, bottom) if bottom is not None else 15.91
        return x+dx, 14.22+(h-14.22)*v, z+dz
    sheet("drum", shell, 96, 1, "navy", thick=0)
    if bottom is not None:
        sheet("blank", lambda u, v: (x+.79*v*cos(tau*u), join(x, z, .79*v*cos(tau*u),
              .79*v*sin(tau*u), bottom), z+.79*v*sin(tau*u)), 96, 4, "navy", thick=0)
    t = .92 if x > 10 else .72
    beads("screws", [(x+.792*cos(t), 14.5+i*.31, z+.792*sin(t)) for i in range(5)], .026, "chrome")
    if x < 10:
        sheet("badge", lambda u, v: (x+.8*cos(.16+.51*u), 14.55+.47*v, z+.8*sin(.16+.51*u)),
              12, 1, "ivory", thick=.012)


def lid(x, z, h, bottom=None, opened=False):
    right_side = x > 10
    def point(t, r, high, slope=1):
        dx, dz = r*cos(t), r*sin(t)
        tilt = .62 if bottom is not None and not opened else 1
        return x+dx, high-tilt*slope*(dz if right_side else dx), z+dz
    rows = []
    for i in range(97):
        t = i*tau/96
        dx, dz = .79*cos(t), .79*sin(t)
        foot = join(x, z, dx, dz, bottom)-.045 if bottom is not None else 15.87
        rows.append([(x+dx, foot, z+dz), point(t, .79, h-.23), point(t, .766, h-.06),
                     point(t, .72, h), point(t, .671, h-.06), point(t, .65, h-.2),
                     (x+.65*cos(t), foot+.09, z+.65*sin(t))])
    sweep("cowl", rows, "navy", True)
    sweep("gasket", [[point(i*tau/96, r, h+d) for r, d in
                      ((.735, -.045), (.716, .035), (.677, .033), (.66, -.057))] for i in range(97)], "lip")
    if opened:
        # The dark inner lining and the slotted brass seat are opaque.
        sweep("lining", [[point(i*tau/96, .66, h-.14), point(i*tau/96, .64, h-.8, .42),
                          point(i*tau/96, .001, h-.8, .42)] for i in range(97)], "navy")
        sheet("seat", lambda u, v: point(u*tau, .61*v, h-.77, .42), 64, 6, "stripe", thick=.018)
        rod("slot", (x-.52, h-.71, z), (x+.52, h-.71, z), .062, "seal")
        beads("catch", [(x+.13, h-.66, z)], .083, "chrome")
    else:
        sheet("lens", lambda u, v: point(tau*u, .69*cos(v*pi/2), h+.66*sin(v*pi/2)),
              72, 20, "glass" if bottom is None else "seal", thick=0)
    t = 1.57 if not right_side else .02
    def switch(r):
        return x+r*cos(t), h-.87, z+r*sin(t)
    rod("bezel", switch(.745), switch(.86), .182, "stripe")
    beads("push", [switch(.86)], .146, "cherry")


for x, z in ((5, 11), (15.1, 4)):
    drum(x, z)
    lid(x, z, 17.22)
    LAMPS.append(((x+(.98 if x > 10 else 0), 16.35, z+(.98 if x < 10 else 0)), .009, .12))
drum(5, 14, -4)
drum(12.1, 4, -40)


def capsule(opened):
    if opened:
        lid(12.1, 4, 17.6, -40, True)
        return (6368, 4336, 2224), (163, -97, 226, -36)
    lid(5, 14, 17.34, -4)
    return (2752, 4352, 7376), (-248, -55, -185, 0)


def console(opened):
    # Local u runs along the wall, v projects out into the cabin.
    def p(u, y, v):
        return (8.1+u, y, 2.06+v) if opened else (3.06+v, y, 10.9-u)
    def prism(u, w, profile, mat):
        solid("desk", *[[p(k, y, v) for v, y in profile] for k in (u, w)], mat, bevel=.015, carve=False)
    curve = [(0, 16), (0, 17.04), (.15, 17.04)] + [
        (.15+.79*sin(i*pi/32), 16.17+.87*cos(i*pi/32)) for i in range(1, 17)] + [(.94, 16)]
    for u in (0, 1.72):
        prism(u, u+.08, curve, "ivory")
    prism(.07, 1.73, [(0, 16), (0, 17.03), (.14, 17.03), (.14, 16.18), (.94, 16.18), (.94, 16)], "chrome")
    if opened:
        prism(.1, 1.7, [(.17, 16.19), (.17, 16.23), (.87, 16.23), (.87, 16.19)], "petrol")
        for i, lean in enumerate((-.15, .12, -.04, -.11, .13)):
            u = .31+i*.296
            for d, r, mat in ((0, .058, "seal"), (-.076, .012, "chrome"), (.076, .012, "chrome")):
                rod("track", p(u+d, 16.24, .24), p(u+d, 16.24, .8), r, mat)
            tip = p(u, 16.76, .52+lean)
            rod("stick", p(u, 16.24, .52), tip, .028, "chrome")
            beads("pilot", [tip], .079, "pilot")
    else:
        prism(.07, 1.73, curve, "chrome")
        rod("handle", p(.28, 16.41, .947), p(1.52, 16.41, .947), .042, "petrol")
    if opened:
        return (4608, 4096, 1280), (119, -137, 194, -80)
    return (1792, 4096, 5119), (-193, -112, -118, -56)


def door_leaf():
    # Build the annulus directly, leaving a true hole in the depth pass.
    def point(u, y, d):
        return 6+u, 9.5+y, 5.985-.34*u*u+d
    rows = []
    for i in range(129):
        t = tau*i/128
        u, y = cos(t), sin(t)
        k = 1/max(abs(u), abs(y))
        rows.append([point(u*r, y*h, d) for r, h, d in
                     ((k, 3.42*k, -.12), (k, 3.42*k, .04), (.77, 2.54, .04),
                      (.745, 2.49, .01), (.745, 2.49, -.12))])
    sweep("door", rows, "tank", True)
    sweep("porthole", [[point(r*cos(t), h*sin(t), d) for r, h, d in
                         ((.796, 2.61, .043), (.77, 2.55, .077), (.741, 2.49, .035), (.741, 2.49, -.12))]
                        for t in (tau*i/96 for i in range(97))], "alloy")
    for s in (-1, 1):
        sheet("band", lambda u, v: point(s*(.8+.2*u), -.3+.9*v, .05), 8, 1, "belt", thick=.01)
    return (3024, 1536, 2896), (-25, -70, 38, 66)


bpy.context.view_layer.update()
key = light("SUN", "key", (15, 31, 18), "FFE9D2", 1.5, angle=pi/9)
aim(key, (9, 10, 7))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*k, shadow_soft_size=size)
soft = light("AREA", "skylight", (9, 25, 10), "F4F4F2", 135, size=6)
aim(soft, (10, 9, 10))
soft.visible_camera = False
light("POINT", "cabin", (10.5, 11.5, 10.5), "FFF4E6", 95, shadow_soft_size=1)
light("POINT", "cabin", (6.2, 11, 12.5), "FFF4E6", 40, shadow_soft_size=.6)
fill("A9ABAA", .38)
if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {149: lambda: console(False), 156: lambda: console(True), 199: lambda: capsule(False),
                  201: lambda: capsule(True), 209: door_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o in proxy or (a.sprite in (149, 156, 209) and o.type != "LIGHT"):
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. The chevrons, labels, inset lights and glazing are geometry.

