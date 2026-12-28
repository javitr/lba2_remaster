"""The furnished cave on Zeelich, room 101. All heights are grid layers."""
import random
import sys
from math import cos, sin, pi, tau, sqrt, copysign
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import (M, P, TEX, Nodes, add, box, felt, frame, glow, lathe,
                       paint, picture_material, rod, sheet, smooth_profile, solid, wood, woven)
from house_parts import LAMPS, aim, bake, book, bowl, fill, light, options, ring
from cave_parts import FOLD, crag_material, linked, rock_wall, soft_fold, sweep
from sewer_parts import stone

WINDOW = (-560, -136, 560, 472)
a = options()
rng = random.Random(101)


def soil():
    n = Nodes("trodden earth")
    v = n.uv(1, 1.65, "Object")
    clay = n.noise(v, 2.8, 6, .69, .35)
    sand = n.noise(v, 21, 4, .67)
    c = n.ramp(clay, (.28, "100F16"), (.48, "282125"), (.59, "41322A"), (.74, "71523A"))
    c = n.mix(n.ramp(sand, (.59, 0.), (.73, .42)), c, "88715B")
    return n.done(n.surface(c, .91, n.bump(sand, .48, .016, n.bump(clay, .68, .06)), spec=.15))


FOLD[0] = soft_fold
M.update(
    crag=crag_material(("120E0F", "2C2422", "554739", "D6D4AC"), "0C090D"),
    root=stone("flowstone", "2A2022", "6B5443", "C9B78A", .029),
    vein=paint("pale mineral", "AA986F", .46, bump=.5, dirt=.55),
    soil=soil(), basalt=stone("scoria", "2C2526", "6E5B55", "B79A88", .06),
    jade=wood("green heartwood", "728056", "ADBB85", "D6DCA6"),
    shell=paint("polished shell", "BBC991", .4, bump=.14, coat=.26, dirt=.17),
    lip=paint("cut edge", "D4DFAC", .36, coat=.27),
    moss=paint("inlay", "617052", .49), peach=felt("apricot", "C27853", "FFDA9D", .22),
    quilt=woven("quilt", "948879", "F1E7C7", 44), cloak=felt("blue wrap", "186080", "67C5D5", .23),
    clay=paint("fired clay", "CE8966", .39, bump=.42, coat=.27),
    glaze=paint("earthenware", "CE906B", .35, bump=.24, coat=.3),
    scarlet=paint("red bindings", "A43223", .54, bump=.29),
    pewter=paint("pewter", "88847A", .34, .58), bronze=paint("patina", "645845", .38, .68),
    obsidian=paint("smoked glass", "304954", .16, .24, .025, .7),
    socket=paint("lamp cup", "20332C", .34, .48), drop=glow("drop", "B7FFAF", 1.9),
    coal=glow("hot coals", "F14216", .93), ash=paint("cinders", "78241B", .88),
    pollen=paint("pollen", "FFEA97", .63, dirt=.08))
M["silhouette"] = (picture_material("silhouette", "guarida_silhouette.png", .72)
                   if (TEX / "guarida_silhouette.png").is_file()
                   else paint("silhouette", "494842", .8))


def turn(name, x, z, profile, mat, steps=40):
    lathe(name, (x, z), smooth_profile(profile, 4), mat, steps)


def oval(name, x, y, z, rx, ry, rz, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
    for v in bm.verts:
        u, d, h = v.co
        v.co = P(x + u*rx, y + h*ry, z - d*rz)
    return add(name, bm, mat, smooth=True)


def tube(name, points, radius, mat, sides=10):
    """Transport a round section along the curve, in unstretched space."""
    path = [P(*p) for p in points]
    bm = bmesh.new()
    across = (path[1]-path[0]).orthogonal().normalized()
    last = None
    for i, p in enumerate(path):
        tangent = (path[min(i+1, len(path)-1)]-path[max(0, i-1)]).normalized()
        up = tangent.cross(across).normalized()
        across = up.cross(tangent)
        r = radius(i/(len(path)-1)) if callable(radius) else radius
        row = [bm.verts.new(p + r*(cos(t)*across + sin(t)*up))
               for t in (tau*j/sides for j in range(sides))]
        if last is None:
            bm.faces.new(row[::-1])
        else:
            for j in range(sides):
                bm.faces.new((last[j-1], last[j], row[j], row[j-1]))
        last = row
    bm.faces.new(last)
    add(name, bm, mat, smooth=True)


# 12. Merge the clipped patches into spans. The passage through the arch
# includes the strip x=0..2. The near right corner steps in twice.
for x, z, end, stop in ((16,2,23,3), (12,3,23,4), (8,4,23,5), (6,5,23,8),
                        (5,8,23,11), (1,10,4,11), (0,11,23,15),
                        (0,15,19,16), (2,16,19,17), (2,17,17,23)):
    box("earth", x,3,z, end,4,stop, "soil", 0)


def bank(axis, x, z, length, top, base=4):
    # Bury the kit's end overlap at the joints. The cut side has an
    # uneven lower edge and a low, rolled crest.
    o = rock_wall(axis, x, base, z, length, top-base, x*71+z+int(top))
    for v in o.data.vertices:
        p = v.co
        u = p.x if axis == "x" else -p.y
        t = (2*p.z-base)/(top-base)
        p.z += t*(.12*sin(2.2*u+x)+.06*cos(5.3*u+z))
        if base == 3:
            p.z += (1-t)**3*(.09*sin(8*u)+.05*cos(17*u))
    o.data.update()


def rib(axis, x, z, top, bend, width, seed):
    """Twisted buttress with a flared foot and fine streaks on its outer fold."""
    def point(t, b):
        swell = 1 + .51*(1-t)**8 + .26*sin(8*t+seed)
        r = width*swell*(1+.12*cos(5*b+8*t)+.06*sin(9*b-11*t))
        u = bend*(t-.5) + .105*sin(6*t+seed) + r*cos(b)
        d = .76 + .08*cos(8*t+seed) + .21*swell*sin(b)
        h = 4+(top-4)*t
        return (x+u,h,z+d) if axis == "x" else (x+d,h,z+u)
    sweep("buttress", [[point(i/40, tau*j/32) for j in range(32)] for i in range(41)], "root")
    for j in range(3):
        tube("calcite", [point(.01+.37*i/20, 1.25+.21*j+.24*sin(i/6+seed))
                         for i in range(21)], lambda t: .003+.011*sin(pi*t), "vein", 6)


# 1-6, 27-28, 56-57. Short diagonal returns join the three banks.
for axis, x, z, length, top in (
        ("x",0,9,5,12.6), ("z",0,9,4,12.1), ("z",4,9,2,11.8),
        ("x",4,10,2,11.6), ("z",5,4,7,12.65), ("x",4,4,8,12.7),
        ("x",11,3,5,12.6), ("x",15,2,2,11.8), ("x",16,1,8,11.7),
        ("z",1,16,8,12.55)):
    bank(axis,x,z,length,top)
for axis,x,z,top,bend,w in (
        ("x",2.5,9,12,1.3,.51), ("z",4,10.45,11.1,-.28,.27),
        ("z",5,6.43,12,-1.25,.48), ("z",5,8.8,12.2,-1.46,.56),
        ("x",6.5,4,12.1,-1.3,.49), ("x",9.6,4,12.2,-1.35,.55),
        ("x",13.6,3,12.1,-1.25,.57), ("x",17.9,1,11.2,-1.24,.57),
        ("x",21.7,1,11.1,1.29,.62), ("z",1,18.5,12,-1.25,.5),
        ("z",1,21.5,12,-1.4,.53)):
    rib(axis,x,z,top,bend,w,x+z)

# 118-120. No faces or door leaf in this opening. Bow the soffit up
# between the tall jambs and close it underneath.
bank("x",0,16,3,14.7)
bank("x",1,12,2,14.65)
rib("x",1.58,12,14.2,.7,.32,4)
rib("x",2.42,16,14.3,-.56,.41,8)
arch = rock_wall("z",1,11,13,3,4.55,120)
for v in arch.data.vertices:
    p = v.co
    p.z += .45*(1-((-p.y-14.5)/1.8)**2) - .29
arch.data.update()
sheet("soffit", lambda u,v: (1+u, 10.42+.9*(1-(2*v-1)**2)+.12*sin(17*v)*sin(pi*u),
                              12.7+3.6*v), 16,56,"root",thick=.09)

# 9, 24-26. Low lip with short pale strands embedded in its outside face.
for axis,x,z,length in (("x",2,23,16), ("z",17,15,9), ("x",17,15,6),
                        ("z",22,13,3), ("x",22,13,2), ("z",23,2,12)):
    bank(axis,x,z,length,5.63,3)
    for k in range(length*3):
        start = (k+.5)/3
        phase = rng.uniform(0,tau)
        def strand(t):
            u = start+.06*sin(phase+5*t)+.08*t
            h = 5.38-1.42*t+.07*sin(phase)
            d = .57+.34*sin(t*pi*.65)
            return (x+u,h,z+d) if axis == "x" else (x+d,h,z+u)
        tube("rootlet", [strand(i/12) for i in range(13)], lambda t: .004+.014*(1-t), "vein", 6)

# 8. Three pale chips below the frame.
for x,z,r in ((12.21,4.72,.22),(12.62,4.27,.31),(12.81,4.81,.12)):
    oval("chip",x,4.1,z,r*.78,r*1.35,r,"lip")


# 29-32. One continuous shell rolls over the arms and rises at the back.
def power(x, exponent):
    return copysign(abs(x)**exponent, x)


def seat(x,z,quarter):
    with frame(x,4,z,quarter,2,2):
        turn("pedestal",1,1,[(0,0),(.66,0),(.75,.13),(.67,.31),(.36,.42),
                             (.3,.65),(.44,.9),(0,.94)],"jade")
        ring("fillet",(1,.4,1),.385,.029,"lip")
        def section(t):
            u,v = power(cos(t),.67), power(sin(t),.67)
            back = max(0,-v)**4
            arm = max(0,abs(u))**6
            h = 1.54+2.55*back+.96*arm*(1-.38*v)+.14*sin(6*v)*arm
            return u,v,h
        def shell(t):
            u,v,h = section(t)
            return smooth_profile([(.02,.77),(.5,.8),(.74,1),(.89,1.35),
                                   (.97,1.4+.62*(h-1.4)),(.96,h-.1),(.86,h),
                                   (.77,h-.12),(.69,1.44+.36*(h-1.44)),
                                   (.54,1.48),(.02,1.42)],5)
        angles = [tau*i/80 for i in range(80)]
        rows = []
        for t in angles:
            u,v,h = section(t)
            rows.append([(1+r*u,y,1+r*v) for r,y in shell(t)])
        sweep("carved shell",list(zip(*rows)),"shell")
        tube("rolled edge",[(1+.86*u,h,1+.86*v)
                            for u,v,h in map(section,angles+[tau])],.025,"lip")
        for s in (-1,1):
            tube("carved leaf",[(1+s*.44*i/20,3.54+.19*(i/20)**2+.07*s*sin(pi*i/20),
                                 .255-.018*i/20) for i in range(21)],
                 lambda t: .006+.028*sin(pi*t),"moss")
        if quarter in (0,3):
            oval("seat pad",1,1.66,1.22,.62,.32,.61,"peach")
            ring("piping",(1,1.66,1.22),.61,.015,"cream")


for q,(x,z) in enumerate(((9,5),(6,9),(10,12),(13,9))):
    seat(x,z,q)

# 33, 41, 42. Low table, thrown cup and shallow matching saucer.
for x in (9.42,11.58):
    for z in (8.42,10.58):
        turn("table foot",x,z,[(.29,4),(.34,4.12),(.32,4.31),(.26,4.72),
                               (.33,5.08),(.32,5.48)],"bronze")
box("apron",9.15,5.12,8.15,11.85,5.55,10.85,"moss",.078,carve=False)
box("table",9.03,5.3,8.03,11.97,6,10.97,"jade",.095,0,carve=False)
turn("cup",10.5,9.5,[(0,6),(.2,6),(.22,6.1),(.17,6.19),(.33,6.4),(.41,6.9),
                     (.39,7),(.35,6.95),(.28,6.47),(.14,6.32),(0,6.3)],"clay")
ring("cup rim",(10.5,6.95,9.5),.38,.017,"peach")
bowl(11.5,6,10.5,.42,.23)
ring("saucer rim",(11.5,6.21,10.5),.4,.022,"clay")

# 35. Four shelves, red books and stacks of round red-rimmed dishes.
with frame(6,4,5,1,3,1):
    box("back",.08,.38,.04,2.92,5.72,.14,"moss")
    for x in (.12,2.88):
        box("end",x-.08,.15,.08,x+.08,5.84,.93,"jade",.035,2)
        for z in (.19,.83):
            turn("bun",x,z,[(.095,0),(.13,.12),(.085,.29),(.1,.49)],"shell",24)
            rod("bead",(x,.38,z),(x,5.78,z),.052,"lip")
    for h in (.56,2.32,4.08,5.84):
        box("shelf",.015,h-.23,.02,2.985,h,.99,"jade",.033,0)
        rod("bullnose",(.08,h-.1,.95),(2.92,h-.1,.95),.051,"lip")
    for x,h in ((2.34,4.08),(.95,2.32)):
        for i in range(3):
            y = h+.3*i
            turn("dish",x,.54,[(.18,y),(.28,y+.08),(.36,y+.31),(.35,y+.38),
                               (.3,y+.34),(.21,y+.14),(0,y+.12)],"scarlet",32)
            ring("stripe",(x,y+.24,.54),.335,.033,"cream")
    for x in (.31,2.69):
        turn("bookend",x,.53,[(.16,5.84),(.17,5.94),(.07,6.08),
                              (.09,6.64),(.14,6.79),(0,6.98)],"brass",24)
        oval("finial",x,7,.53,.077,.15,.077,"gold")
# book() has a built-in offset of 13.08 along local z.
with frame(6.21-13.08,4,5,1,3,1):
    for h,start,count,w in ((.56,1.52,5,.24),(2.32,.22,1,.25),(2.32,1.46,5,.25),
                            (4.08,.24,4,.265),(5.84,.46,6,.346)):
        for i in range(count):
            book(start+w*i,h,w-.012,rng.uniform(1.09,1.45),rng.uniform(.54,.65),
                 "scarlet" if i%3 != 1 else "leather_red")

# 36. End handle, two hasps and a hinged, overhanging lid.
box("chest",2.19,4,19.02,3.78,5.77,20.98,"jade",.032,1)
box("lid shadow",2.21,5.76,19.04,3.77,5.85,20.96,"moss",.01)
box("lid",2.15,5.83,19,3.83,6.35,21,"jade",.046,1)
for z in (19.39,20.61):
    rod("hinge",(2.17,5.79,z-.15),(2.17,5.79,z+.15),.066,"bronze")
    box("clasp",3.77,5.22,z-.09,3.84,6.13,z+.09,"bronze",.019,carve=False)
    ring("hasp",(3.87,5.48,z),.112,.028,"bronze",(0,pi/2,0))
    oval("pin",3.86,5.96,z,.045,.09,.045,"pewter")
for x in (2.76,3.22):
    rod("lug",(x,5.35,20.96),(x,5.35,21.08),.068,"bronze")
tube("bail",[(2.99+.23*cos(i*pi/20),5.35-.39*sin(i*pi/20),21.08)
             for i in range(21)],.041,"bronze")

# 37, 62. The high headboard occupies the extra row behind the mattress.
for z,h in ((2.38,8.02),(5.86,6.44)):
    for x in (18.16,20.84):
        turn("bedpost",x,z,[(.13,4),(.16,4.16),(.11,4.52),(.116,h-.34),
                            (.17,h-.19),(.14,h)],"jade")
        oval("knob",x,h+.29,z,.213,.43,.213,"shell")
    box("end board",18.14,4.53,z-.103,20.86,h,z+.103,"jade",.047,0)
    rod("crest",(18.16,h,z),(20.84,h,z),.086,"shell")
    rod("rail",(18.16,4.7,z+.09),(20.84,4.7,z+.09),.047,"lip")
for x in (18.12,20.88):
    box("bed side",x-.1,4.46,2.4,x+.1,5.22,5.85,"jade",.05,1)
box("mattress",18.18,4.9,2.48,20.82,5.65,5.77,"linen",.1,carve=False)


def spread(u,v):
    s = 2*u-1
    edge = max(0,(abs(s)-.81)/.19)
    z = 5.79-3.31*v
    x = 19.5+copysign(1.23*min(1,abs(s)/.81)+.145*sin(pi*edge/2),s)
    tuft = sin(4*pi*(x+z))**2*sin(4*pi*(x-z))**2
    h = 5.84+.092*tuft+.043*sin(7*z+3*x)+.025*cos(16*x-6*z)
    return x+.025*edge*sin(16*z), h-.81*edge**1.8,z


sheet("quilt",spread,144,156,"quilt",2.7,3.3,.035)
for u in (.04,.96):
    tube("hem",[spread(u,i/70) for i in range(71)],.023,"cream")
for side in (1,-1):
    def pillow(u,v):
        p,q = 2*u-1,2*v-1
        e = ((1-abs(p)**3.6)*(1-abs(q)**3.6))**.56
        return (19.5+.68*p*(1-.07*(1-q*q)),6.31-.33*q+side*e*(.44+.035*sin(11*p+6*q)),
                3.04+.48*q*(1-.06*(1-p*p))+.048*p)
    sheet("pillow",pillow,48,36,"peach",thick=0)
    if side == 1:
        for i in (0,1):
            tube("welt",[pillow(i,j/32) for j in range(33)],.014,"cream")
            tube("welt",[pillow(j/32,i) for j in range(33)],.014,"cream")

# 38. The block starts three layers above the floor.
box("picture back",13.28,7.12,3.83,14.74,10.69,4.21,"moss",.022)
for x in (13.31,14.69):
    box("stile",x-.1,7.09,4.15,x+.1,10.71,4.35,"jade",.033,2)
    rod("inner bead",(14+(x-14)*.82,7.34,4.32),(14+(x-14)*.82,10.45,4.32),.025,"lip")
for y in (7.26,10.54):
    box("frame",13.21,y-.18,4.13,14.79,y+.18,4.36,"jade",.037,0)
sheet("silhouette",lambda u,v:(13.4+1.2*u,7.42+3*v,4.26),2,2,"silhouette",thick=0)


# 23, 39, 46, 47. Hollow, bark-textured stoves. A grate under the
# little lidded pot, and a circular black plate over the one by the bed.
def stove(x,z,r,h,kind):
    rows = []
    for scale,y in smooth_profile([(.98,4),(.99,4.14),(.95,h-.96),(.91,h-.34),
                                   (1,h-.14),(.98,h),(.72,h),(.68,h-.32),(.6,h-.65)],5):
        row = []
        for j in range(64):
            t = j*tau/64
            d = r*scale*(1+.024*sin(9*t+y)+.018*cos(18*t+sin(5*y)))
            row.append((x+d*cos(t),y,z+d*sin(t)))
        rows.append(row)
    sweep("hearth",rows,"basalt")
    ring("charred rim",(x,h,z),r*.84,r*.115,"bronze")
    oval("fire",x,h-.28,z,r*.73,.18,r*.73,"coal")
    for i in range(24):
        t = i*2.4
        d = .59*r*sqrt(i/24)
        oval("ember",x+d*cos(t),h-.23+rng.uniform(0,.1),z+d*sin(t),
             r*.137,.102,r*.14,"ash" if i%3 else "coal")
    if kind == 46:
        turn("hotplate",x,z,[(0,h+.04),(.58,h+.04),(.68,h+.14),(.64,h+.27),
                              (.55,h+.32),(.29,h+.37),(0,h+.38)],"bronze")
        for d in (.31,.53,.62):
            ring("scoring",(x,h+.35-.13*d,z),d,.012,"iron")
    if kind == 47:
        for i in range(4):
            t = i*pi/4
            dx,dz = .45*cos(t),.45*sin(t)
            rod("grate",(x-dx,h+.08,z-dz),(x+dx,h+.08,z+dz),.029,"socket")


stove(11.5,20.5,.51,6.45,23)
stove(11,19,.88,7.08,39)
stove(18,9,.91,7.36,46)
stove(12.5,17.5,.5,6.58,47)
# 49
turn("casserole",12.5,17.5,[(0,6.71),(.28,6.71),(.4,6.97),(.42,7.3),(.39,7.4)],"clay")
turn("pot lid",12.5,17.5,[(.42,7.35),(.44,7.44),(.34,7.55),(.09,7.64),
                         (.06,7.74),(.085,7.82),(0,7.89)],"glaze")
for s in (-1,1):
    ring("ear",(12.5+s*.39,7.25,17.5),.107,.026,"clay",(pi/2,0,0))
ring("lid trim",(12.5,7.39,17.5),.42,.016,"cream")

# 43. Empty wire cage, with a tiny feeding dish.
turn("tray",19.5,12.5,[(0,4),(.5,4),(.55,4.13),(.52,4.32),(.48,4.32),
                       (.47,4.18),(0,4.18)],"bronze")
for y in (4.28,4.42,5.51,5.65):
    ring("band",(19.5,y,12.5),.51,.023,"bronze")
for j in range(12):
    t = j*tau/12
    profile = [(.51,4.22),(.51,5.58)]+[(.51*cos(i*pi/32),5.58+1.02*sin(i*pi/32))
                                       for i in range(1,17)]
    tube("wire",[(19.5+r*cos(t),y,12.5+r*sin(t)) for r,y in profile],.017,"pewter")
turn("cap",19.5,12.5,[(.21,6.51),(.19,6.6),(.07,6.68),(.08,6.78),(0,6.92)],"bronze")
ring("loop",(19.5,6.95,12.5),.076,.016,"pewter",(pi/2,0,-pi/4))
bowl(19.31,4.18,12.76,.155,.16)

# 45. Pick and spade resting against the wall.
rod("haft",(1.62,4.19,10.66),(1.15,8.56,10.43),.064,"leather_tan")
rod("shaft",(1.31,4.85,10.44),(1.14,7.45,10.6),.055,"leather_tan")
tube("pick",[(1.62+.54*t,4.14+.43*t*t,10.66-.38*t)
             for t in (i/16 for i in range(-16,17))],
     lambda t:.008+.074*sin(pi*t),"pewter")
blade = [(-.32,5.38),(.32,5.38),(.29,4.6),(.17,4.38),(0,4.29),(-.21,4.43),(-.31,4.68)]
solid("spade",*([(1.31+t*.77+d,y,10.43-t*.64+d) for t,y in blade]
                 for d in (-.023,.023)),"pewter",bevel=.012,carve=False)

# 50. Fluted stand and a blue wrap falling in loose flared pleats.
turn("stand",7.5,21.5,[(0,4),(.45,4.04),(.44,4.21),(.28,4.36),(.11,4.5),
                       (.062,4.9),(.062,8.28),(.11,8.4),(0,8.54)],"jade")
for j in range(4):
    t = pi/4+j*pi/2
    pts = [(7.5+.345*cos(t)*sin(u),8.35+.83*(1-cos(u)),21.5+.345*sin(t)*sin(u))
           for u in (i*pi/32 for i in range(17))]
    tube("hook",pts,.035,"shell")
    oval("tip",*pts[-1],.066,.13,.066,"lip")


def wrap(u,v):
    t = tau*u
    fold = cos(7*t+.57*v)
    r = (.035+.29*v**.63)*(1+.18*fold+.055*sin(11*t))
    return (7.255+r*cos(t),8.89-4.02*v+.25*v**5*sin(5*t)+.06*fold,
            21.745+r*sin(t))


sheet("wrap",wrap,112,54,"cloak",thick=.018)
tube("binding",[wrap(i/112,1) for i in range(113)],.013,"teal")

# 52. Four open yellow flowers in a green footed bowl.
turn("planter",15,5.5,[(0,4),(.46,4.04),(.42,4.27),(.2,4.47),(.23,4.64),
                       (.54,4.99),(.7,5.54),(.68,5.64),(.59,5.59),(.47,5.14),(0,5)],"jade")
oval("compost",15,5.35,5.5,.59,.19,.59,"soil")
for j,(x,z,y) in enumerate(((14.56,5.7,6.42),(14.89,5.18,6.67),(15.46,5.28,6.3),(15.27,5.97,6.08))):
    rod("stem",(15,5.24,5.5),(x,y,z),.039,"moss")
    def bloom():
        for i in range(6):
            t = tau*i/6
            def petal(u,v):
                d = .08+.31*u
                w = .136*sin(pi*u)**.52*(2*v-1)
                return (x+d*cos(t)-w*sin(t), y+.18*u+.072*(2*v-1)**2,
                        z+d*sin(t)+w*cos(t))
            sheet("petal",petal,14,10,"petal",thick=.018)
        oval("heart",x,y+.17,z,.245,.15,.245,"pollen")
    linked("yellow flowers",x,y,z,bloom)

# 10, 11. The cone leans away from two metal wall stays.
def sconce(x,y,z,dx,dz):
    for h in (.48,1.48):
        rod("stay",(x-.78*dx,y+h,z-.78*dz),(x,y+h-.21,z),.038,"pewter")
        oval("boss",x-.6*dx,y+h,z-.6*dz,.106,.23,.106,"pewter")
    rows = []
    for r,h in ((.015,0),(.14,.43),(.23,.71),(.31,1.61),(.29,1.72)):
        d = .22*(1-h/1.72)
        rows.append([(x-d*dx+r*cos(t),y+h,z-d*dz+r*sin(t))
                     for t in (tau*i/36 for i in range(36))])
    sweep("cup",rows,"socket")
    for h,r in ((.65,.226),(1.68,.301)):
        d = .22*(1-h/1.72)
        ring("silver",(x-d*dx,y+h,z-d*dz),r,.022,"pewter")
    turn("drop",x,z,[(0,y+1.65),(.27,y+1.72),(.307,y+2.03),(.24,y+2.57),
                     (.1,y+3.01),(0,y+3.13)],"drop")
    LAMPS.append(((x+.39*dx,y+2.2,z+.39*dz),.39,.31))


sconce(6.46,10.36,8.33,1,0)
for x,y,z in ((10.39,9.93,5.68),(17.28,7.08,2.58),(21.28,7.08,2.58)):
    sconce(x,y,z,0,1)

# 53. Two dark glass globes with stepped brass caps.
for z in (11.5,19.5):
    rod("flex",(2.5,14.74,z),(2.5,19.3,z),.023,"iron")
    oval("globe",2.5,12.88,z,.47,.95,.47,"obsidian")
    turn("socket",2.5,z,[(.38,13.43),(.45,13.59),(.39,13.83),(.29,13.94),
                         (.3,14.09),(.18,14.27),(.18,14.62),(.07,14.73),(0,14.74)],"brass")
    for r,h in ((.41,13.63),(.28,14.02),(.17,14.48)):
        ring("cap bead",(2.5,h,z),r,.028,"gold")
    LAMPS.append(((2.5,11.79,z),.24,.42))

bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFE9D2",1.43,angle=pi/9)
aim(key,(8,9,4))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFB060",125*k,shadow_soft_size=size)
fill("9CA6AE",.62)
bake(a,WINDOW)

# Painter's list
# guarida_silhouette.png, 4:5 portrait, block 38. Muted grey-green print on
# weathered warm grey paper. A nearly black, rounded, hunched silhouette
# fills the lower right, with a slim crooked neck curling up to the left
# and a light notch under the head. Broken pale strokes across the ground,
# cloudy grey upper corners. No lettering or border. The jade frame is 3D.
