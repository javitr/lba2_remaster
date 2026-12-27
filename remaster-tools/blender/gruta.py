"""Room 19, Citadel sewers. Bake separately with --sprite 186 for both gates."""
import math
import random
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, frame, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import sendell
from sewer_parts import barrel, course, crystals, pillar_lamp, spikes, stone
from cave_parts import (barred_window, cluster, linked, railing, rock_arch, rock_wall,
                        slab, sweep, water, worn_floor)

WINDOW = (-392, 200, 1408, 1360)
a = options()
steps, proxy = [], []


def calcite():
    n = Nodes("banded calcite")
    v = n.uv(1, 1, "Object")
    grain = n.noise(v, 7, 4)
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "978D7F"), (.35, "736D62"), (.75, "49473F"), (1, "333631"))
    return n.done(n.surface(c, .66, n.bump(grain, .4, .024), spec=.25))


M.update(
    calcite=calcite(),
    cave=stone("grotto walls", "303833", "5E675F", "929C90", .14),
    coping=stone("grotto coping", "454F49", "788278", "A8B1A2", .042),
    bedrock=stone("grotto bedrock", "39423E", "657068", "969F90", .066),
    slate=stone("grotto flags", "38413B", "606960", "889286", .028),
    seal=paint("seal", "414047", .4, .55),
    return_green=paint("return_green", "167E83", .23, .42, coat=.56),
    honey=paint("honey", "DA9958", .46, bump=.17, coat=.18),
    fang=paint("fang", "EEEDE3", .38, .08),
    bronze=paint("bronze", "57474A", .35, .63, bump=.42))


def masonry(x, z, end_x, end_z, bottom=9, top=12):
    box("masonry", x,bottom,z, end_x,top,end_z, "cave", .018, carve=False)


# 1-4, 16-21, 55-58. High returns, dressed lower courses and barred bays.
masonry(39,6,64,7,13,21)
masonry(39,7,40,15,13,21)
masonry(39,15,40,18,10,21)
masonry(39,18,40,19,7,21)
masonry(39,19,40,31,13,21)
masonry(39,31,40,55,19,21)
for start, stop in ((31,38),(40,44),(46,50),(52,55)):
    masonry(39,start,40,stop,13,19)
for z in range(31,55):
    mid = 10 if z%2 else 11
    for low, high in ((5 if z == 54 else 9,mid),(mid,13)):
        box("ashlar", 39,low,z, 40,high,z+1, "bedrock", .025, carve=False)
for z in (38,44,50):
    course("z",39,z,13,[2])
    barred_window(39,14,z,2,5,z)
for axis, start, end, piers in (("x",40,64,(44,50,56,62)), ("z",6,55,(10,18,24,30,36,42,48,54))):
    for stop in (*piers,end):
        x,z = (start,6) if axis == "x" else (39,start)
        if stop > start:
            course(axis,x,z,21,[2]*((stop-start)//2)+[1]*((stop-start)%2))
        if stop < end:
            u,v = (stop,6) if axis == "x" else (39,stop)
            box("pier", u,21,v, u+1,22.94,v+1, "bedrock", .024)
            box("pier cap", u,22.91,v, u+1,23,v+1, "slate", .012, carve=False)
        start = stop+1


# 5, 14, 61-66. Broken margins leave islands of exposed grey stone.
rows = {
    12:(48,50.5), 13:(48,50.5), 14:(48,50.5), 15:(47,50),
    16:(47,50,51,54), 17:(47,51,53,53.5), 18:(47,51,53,53.5),
    19:(47,54), 20:(45,48), 27:(44,44.5), 28:(44,44.5), 29:(44,47),
    30:(44,46), 31:(44,46.5), 32:(44,46.5), 33:(44,46,47,51),
    34:(44,53), 35:(40,53), 36:(40,56), 37:(40,43,45,55),
    38:(40,43,45,55), 39:(40,46.5,50,55), 40:(40,46.5,52,55), 41:(40,46.5),
    45:(40.5,46), 46:(41,46), 47:(41.5,46), 48:(41.5,46), 49:(41.5,46), 50:(41,46)}
for z in (42,43,44,51,52,53):
    rows[z] = (40,46)
for x,z,w,d in ((48,12,15,3),(47,15,16,5),(44,20,19,15),(40,35,23,9),(40,44,6,10)):
    worn_floor(x,9,z,w,d,rows,19+z)

# 92. Large flags, isolated jumping platforms, bridge and outer landing.
for x,z,w,d in ((40,7,24,4),(40,11,4,4),(40,19,4,12),(55,39,4,4),(55,54,4,4)):
    for b in range(z,z+d,4):
        for u in range(x,x+w,4):
            slab(u,13,b,4,4,u+b)
for x,z in ((50,25),(54,25),(57,25),(57,28),(57,33)):
    masonry(x,z,x+3,z+3)
    slab(x,13,z,3,3,x+z)
slab(56,13,45,2,9,92,.13)
for x in (55,58):
    slab(x,13,43,1,2,x,.1)
slab(56,13,43,2,2,43,.13)
for x in (53,54,59):
    course("x",x,44,12,[1])

masonry(63,6,64,12,5,12)
masonry(44,11,63,12)
masonry(40,14,48,15,7,12)
masonry(43,19,44,35,7,12)
masonry(44,25,50,26)
masonry(55,39,59,44)
masonry(56,44,58,45,6,12)  # 114, bridge abutment
masonry(55,44,56,45,7,12)
masonry(58,44,59,45,7,12)
course("x",44,11,12,[2]*10)
course("x",44,14,12,[2,2])
course("x",44,25,12,[2,2,1,1])
course("z",43,31,12,[2,2])


# 73, 74, 137. Half-height treads, continuous depth under the actor.
def flight(x,y,z,run,width,turn):
    with frame(x,y,z,turn,width,run):
        for i in range(2*run):
            h, b = -.5*(i+1), i*.5
            steps.append(box("step", 0,h-.68,b, width,h,b+.5, "coping", .019, carve=False))
            steps.append(box("riser", .015,h-.64,b, width-.015,h-.08,b+.47, "slate", 0))
        profile = [(0,0),(run,-run),(run,-run-1),(0,-1)]
        proxy.append(solid("ramp", [(0,h,b) for b,h in profile],
                           [(width,h,b) for b,h in profile], "joint", bevel=0))


flight(40,13,31,4,3,0)
flight(44,13,12,4,2,1)
flight(44,9,15,2,4,3)
# 125, 131, 132, 134. Shallow wet stone under the first drain.
box("wash", 40,6,15, 43,7,19, "shallows", .01, carve=False)
for z in (15,17):
    box("drain lip", 43,6,z, 44,7,z+2, "bedrock", .012, carve=False)
for x in (44,45):
    box("kerb", x,7,19, x+1,9,20, "bedrock", .017)
course("z",46,15,8,[2,1,2])
masonry(40,19,43,20,7,12)
masonry(40,11,44,14,7,12)
masonry(40,7,63,11,9,12)
masonry(40,20,43,31,9,12)
masonry(55,54,59,58,10,12)


# 11, 15, 31-35, 47-49, 52-54, 172. Water extends under the bridge.
water(46,7,44,17,10,19)
for axis,x,y,z,length,top in (
        ("z",63,5,12,28,10), ("z",63,5,40,1,11), ("z",63,5,41,14,13),
        ("x",40,5,54,15,13), ("x",59,5,54,5,13),
        ("x",55,10,58,4,13), ("z",59,10,55,4,13),
        ("x",47,7,44,9,13), ("x",59,7,44,4,13),
        ("z",46,7,44,1,13), ("z",46,10,45,7,13), ("z",46,7,52,2,13)):
    rock_wall(axis,x,y,z,length,top-y,x*71+z)
rock_arch(55,13,54,4,9,72)


def drain(x,z):
    # 60. Rusted bars descend into a dark culvert between the rock piers.
    box("culvert", x,7,z, x+.08,10,z+3, "weed", 0)
    box("lintel", x+.04,10,z, x+.86,10.43,z+3, "cave", .018, carve=False)
    for i in range(9):
        b = z+(i+.5)/3
        rod("grating", (x+.8,6.95,b), (x+.8,10.36,b), .036, "forged")


for x,z in ((39,15),(46,45),(46,49)):
    drain(x,z)
masonry(46,48,47,49,7,11)
masonry(46,52,47,54,7,10)
box("wet sill", 39,6.5,15, 40,7,18, "damp", 0)

# 25, 27, 29, 30. The two gaps are deliberately left open for sprite 186.
for x,z in ((61,11),(53,44),(59,44)):
    linked("fence",x,13,z,lambda: railing(x,13,z,2,4.55,25))
for x in (55,58):
    linked("return fence",x,13,55,lambda: railing(x,13,55,2,4.55,30,turn=1))


def gate():
    railing(56,13,43.88,2,5.15,186,locked=True)
    return (28672,3328,22784), (272,929,333,1037)


# Variants of the hall fittings in escaleras.py, which bakes on import.
# 9, 22, 23. The two capitals meet under the cross-shaped coping.
def column(x, y, z):
    c = x+.5, z+.5
    lathe("drum", c, [(.49, y), (.5, y+.09), (.48, y+.22), (.474, y+5.8),
                      (.49, y+5.96), (.49, y+6)], "cave", 48)
    lathe("neck", c, [(.476, y+5.79), (.51, y+5.86), (.52, y+5.99),
                      (.475, y+6.08), (0, y+6.08)], "forged", 48)
    lathe("bell", c, [(.47, y+6), (.54, y+6.12), (.65, y+7.13),
                      (.69, y+7.95), (.724, y+8.54), (.73, y+8.72)], "bedrock", 48)
    # Both arms of the broken vault end in one level, chipped cross.
    outline = []
    rng = random.Random(x*31+z)
    for k in range(4):
        for u, v in ((.53, -.53), (.98, -.44), (1.5, -.5), (1.44, -.13),
                     (1.47, .09), (1.5, .5), (1.08, .45)):
            for _ in range(k):
                u, v = -v, u
            outline.append((c[0]+u*rng.uniform(.964, 1), c[1]+v*rng.uniform(.964, 1)))
    underside = [(u, y+8.64+rng.uniform(-.08, .04), v) for u, v in outline]
    solid("flare", [(c[0]+.43*(u-c[0]), y+7.64, c[1]+.43*(v-c[1])) for u, v in outline],
          underside, "bedrock", bevel=0)
    solid("abacus", underside, [(u, y+9, v) for u, v in outline], "bedrock", bevel=.013, carve=False)



# 95. Twisted iron candle standards.
def standard(x, y, z):
    c = x+.5, z+.5
    def turn(name, profile, mat):
        lathe(name, c, [(r, y+h) for r, h in profile], mat, 40)
    turn("socket", [(0,.79),(.28,.86),(.31,.98),(.29,1.08),(.14,1.19),
                    (.125,4.27),(.21,4.34),(.21,4.46)], "iron")
    for k in range(4):
        t = k*math.pi/2+.17
        def scroll(u, v):
            b = u*math.tau*1.15
            r = .31+(.245-.153*u)*math.sin(b)
            h = .40+(1.12-.71*u)*math.cos(b)/2
            return c[0]+r*math.cos(t)-.09*(v-.5)*math.sin(t), y+h, c[1]+r*math.sin(t)+.09*(v-.5)*math.cos(t)
        sheet("foot", scroll, 40, 3, "iron", thick=.047)
        def twist(u, v):
            b = t+u*math.tau*1.3+.46*v
            return c[0]+.136*math.cos(b), y+1.16+3.16*u, c[1]+.136*math.sin(b)
        sheet("twist", twist, 60, 3, "seal", thick=.023)
    turn("saucer", [(0,4.27),(.19,4.29),(.34,4.43),(.465,4.51),(.46,4.62),
                    (.39,4.59),(.29,4.49),(0,4.48)], "blued")
    turn("stub", [(0,4.48),(.26,4.49),(.22,4.61),(.21,5.51),(.225,5.61),
                  (.19,5.68),(.11,5.61),(0,5.58)], "honey")
    for t, h in ((.1, 4.83), (1.35, 4.65), (2, 5.19)):
        lathe("drip", (c[0]+.21*math.cos(t), c[1]+.21*math.sin(t)),
              [(0,y+h),(.035,y+h+.08),(.025,y+5.57),(0,y+5.62)], "honey", 14)
    rod("wick", (c[0], y+5.56, c[1]), (c[0]+.043, y+5.79, c[1]), .018, "iron")
    LAMPS.append(((c[0], y+5.91, c[1]), .066, .15))


# 77-84. Pearly, spiralling mineral growths in the damp patches.
GROWTHS = {
    77: [(57,9,31), (58,9,36), (54,9,37), (56,9,37), (55,9,38), (53,9,39), (53,9,41),
         (53,9,42), (53,9,43), (40,9,48), (46,13,54), (59,13,54), (61,13,54)],
    78: [(59,9,17), (53,9,25), (53,9,26), (53,9,27), (59,9,31), (58,9,32), (56,9,36),
         (57,9,36), (58,9,37), (54,9,38), (54,9,40), (59,9,41), (40,9,46)],
    79: [(51,9,24), (53,9,28), (50,9,33), (57,9,38), (40,9,49), (63,13,54)],
    80: [(60,9,24), (59,9,37), (58,9,38), (40,9,47)],
    81: [(59,13,55)],
    83: [(40,18,7), (44,9,26), (47,12,53), (63,13,53), (60,12,55)],
    84: [(63,10,12), (54,13,54)],
}


def spire(x,y,z,height,radius,lean,seed,root):
    rng = random.Random(seed)
    phase = rng.uniform(0, math.tau)
    rings = []
    for i in range(33):
        t = i/32
        a = phase+t*math.tau*4.4
        r = radius*(1-t)**1.11
        # Bend the root into the bank or wall on hanging clusters.
        bend = max(0, 1-3*t)**2
        cx = x+.15*r*math.cos(a)+lean*t*t+root[0]*bend
        cz = z+.15*r*math.sin(a)-abs(lean)*.44*t*t+root[1]*bend
        ring = []
        for j in range(12):
            b = j*math.tau/12
            q = .003+r*(.79+.18*math.sin(a-b)+.09*math.sin(1.7*a))
            ring.append((cx+q*math.cos(b), y+height*t-root[2]*bend, cz+q*math.sin(b)))
        rings.append(ring)
    sweep("spire", rings, "calcite")


def growth(kind,x,y,z,variant):
    rng = random.Random(kind*31+variant)
    if kind == 77:
        points = [(.24+.49*i,.27+.45*j,4,.238) for i in range(4) for j in range(2)]
    elif kind in (78,79):
        points = [(.28,.29,4,.255),(.71,.55,4,.25),(.34,.74,3.55,.235)]
        if kind == 79:
            points = [(.29,.48,5,.29),(.71,.56,4.52,.265)]
    elif kind in (83,84):
        points = [(.29,.36,3,.215),(.64,.42,2.7,.206),(.42,.74,2.36,.202)]
    else:
        points = [(.5,.5,4 if kind == 80 else 3,.3)]
    for i,(u,v,h,r) in enumerate(points):
        lean = {83:.31,84:-.32}.get(kind, rng.uniform(-.055,.055))
        if (x,z) == (40,7):
            root = (-u,0,0)
        elif (x,z) in ((47,53),(60,55)):
            root = (0, (1.36 if z == 53 else -.52)-v, 0)
        else:
            root = (0,0,.62 if y >= 10 else .04)
        spire(x+u,y,z+v,h*rng.uniform(.91,1.015),r,lean,variant*9+i,root)


for kind, places in GROWTHS.items():
    for i,(x,y,z) in enumerate(places):
        variant = i if kind in (83,84) else i%3
        linked(("spire",kind,variant),x,y,z,lambda: growth(kind,x,y,z,variant))
for x,z in ((59,17),(60,24),(53,27),(58,31),(59,31),(58,32),(59,32),
            (57,36),(58,36),(59,36),(57,37),(58,37),(59,37),(57,38),(58,38)):
    def stain():
        def rim(h,r):
            return [(x+.5+r*math.cos(t),h,z+.5+r*math.sin(t))
                    for t in (math.tau*j/10 for j in range(10))]
        solid("seep",rim(8.99,.48),rim(9.004,.45),"damp",bevel=0)
    linked("stain",x,9,z,stain)

# 86, 88, 90, 91. Blue mineral pockets.
cluster(54,9,12,3,1,3.15,86)
crystals(44,9,20,seed=88)
crystals(52,9,28,seed=90)
cluster(49,9,31,3,2,1.51,91)


def gargoyle(x,y,z):
    """144. Horned bronze head and the toothed grin of the drain post."""
    c = x+.5,z+.5
    lathe("post", c, [(.47,y),(.48,y+.08),(.44,y+.19),(.43,y+2.04),
                      (.48,y+2.12),(.47,y+2.24),(0,y+2.24)], "cave", 36)
    lathe("collar", c, [(.45,y+1.93),(.49,y+2),(.48,y+2.19),(.42,y+2.28)], "forged", 36)
    def at(u,h,d):
        return c[0]+.93*u+.367*d, y+h, c[1]-.367*u+.93*d

    def oval(name,u,h,d,w,b,r,mat):
        rings = []
        for i in range(13):
            t = (i-6)*1.565/6
            rings.append([at(u+w*math.cos(t)*math.cos(a), h+b*math.sin(t),
                             d+r*math.cos(t)*math.sin(a))
                          for a in (math.tau*j/20 for j in range(20))])
        sweep(name,rings,mat)
    oval("head",0,3.03,0,.59,1.04,.46,"bronze")
    oval("mouth",0,2.77,.354,.47,.439,.163,"iron")
    for s in (-1,1):
        rings = []
        for h,u,d,r in ((3.14,.42,0,.19),(3.63,.49,-.02,.16),
                        (4.11,.55,-.08,.109),(4.95,.62,-.18,.006)):
            rings.append([at(s*u+r*math.cos(t),h,d+r*math.sin(t))
                          for t in (j*math.tau/12 for j in range(12))])
        sweep("horn",rings,"bronze")
        oval("brow",s*.23,3.57,.32,.205,.29,.145,"forged")
        oval("eye",s*.23,3.57,.435,.115,.151,.078,"fang")
        oval("pupil",s*.23,3.57,.507,.036,.087,.034,"iron")
    oval("nose",0,3.22,.48,.12,.143,.092,"bronze")
    for i in range(5):
        u = (i-2)*.154
        h = 3.08-.12*abs(i-2)
        d = .514-.64*u*u
        tri = [(u-.071,h),(u+.071,h),(u+.02,h-.45)]
        solid("tooth",[at(a,b,d-.04) for a,b in tri],
              [at(a,b,d+.016) for a,b in tri],"fang",bevel=.006,carve=False)


gargoyle(47,7,48)
sendell(45,15,7)  # 7
for x,z in ((40,7),(54,10)):
    linked("barrel",x,13,z,lambda: barrel(x,13,z))
for x in (55,58):
    column(x,13,44)
    course("x",x-1,44,22,[1,1,1])
    for z in (43,45):
        course("z",x,z,22,[1])
    spikes(x,23,44)
spikes(47,13,25)
for x,z in ((47,14),(43,34)):
    standard(x,13,z)
warm = len(LAMPS)
for x,z in ((63,7),(63,11),(55,57),(58,57)):
    count = len(LAMPS)
    linked("globe",x,13,z,lambda: pillar_lamp(x,13,z))
    if len(LAMPS) == count:
        LAMPS.append(((x+.5,19.22,z+.5), .32, .39))
bpy.context.view_layer.update()

key = light("SUN", "key", (13,30,17), "FFE9D2", 2.0, angle=math.radians(20))
aim(key, (8,9,4))
for i,(at,k,size) in enumerate(LAMPS):
    light("POINT", "lamp", at, "FFB060" if i < warm else "76E5F4", 125*k, shadow_soft_size=size)
fill("9CAAB8", .68)
if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {186: gate}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o.name.startswith(("drum", "neck", "bell", "flare", "abacus")):
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)
