"""Room 20, Citadel sewer gallery. Bake --sprite 125 and --sprite 127 separately."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, lathe, paint, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import sendell
from sewer_parts import barrel, course, crystals, pillar_lamp, spikes, wall
from cave_parts import barred_window, cluster, linked, railing, rock_wall, slab, sweep, water, worn_floor

WINDOW = (-512, 192, 1552, 1520)
a = options()


def cap(axis, x, y, z, length):
    """16-19, 21. Keep the two-brick coping stones linked across runs."""
    for i in range(0, length, 2):
        u, v = (x+i, z) if axis == "x" else (x, z+i)
        n = min(2, length-i)
        linked(("coping",axis,n), u,y,v, lambda: course(axis,u,v,y,[n]))


def blocks(axis, x, y, z, length):
    for i in range(length):
        u, v = (x+i, z) if axis == "x" else (x, z+i)
        linked("ashlar", u,y,v, lambda: box("ashlar", u,y,v, u+1,y+2,v+1, "bedrock", .024, carve=False))


def bed(x, z, right, end, y=6):
    box("floor", x,y-1,z, right,y,end, "worn", 0)


def masonry(x, z, right, end, low, high):
    box("wall", x,low,z, right,high,end, "cave", .016, carve=False)


# 5, 14, 61-64, 201. Three dry levels. The middle walk passes under the
# paved landing and comes out between the two barred drains and the rock.
worn_floor(46,16,2,5,7,{z:(46,51) for z in range(2,9)},20)
worn_floor(46,16,9,3,9,{z:(46,49 if z < 17 else 48.5) for z in range(9,18)},21)
for rect in ((46,18,49,28),(45,28,49,30),(45,30,50,34),(44,34,48,42),(42,42,48,47)):
    bed(*rect,16)
bed(46,10,49,14,11)
bed(49,10,51,18,11)
bed(50,18,51,19,11)
cap("z",51,10,9,10)
for rect in ((55,0,63,2),(52,2,63,19),(50,19,63,23),
             (50,29,63,31),(50,31,53,32),(57,31,63,36),
             (50,32,52,35),(50,35,53,36),(50,36,63,38),
             (50,44,63,48),(49,48,53,50),(56,48,63,51)):
    bed(*rect)

# 92. Leave holes for the inset flags, including those crossing the paving.
flags = ((53,48),(55,51),(58,51),(55,54),(58,54),(52,55),(49,56),(55,57),(55,60))
for x,z in flags:
    slab(x,6,z,3,3,92)
rows = {48:(44,48), 49:(44,48), 50:(44,48.5), 51:(44,49,52.5,55),
        52:(44.5,49,52,55), 53:(46,48.5,52,55), 54:(52.5,55)}
for z in range(48,63):
    start = 44
    ends = [49] if z < 50 else sorted(x for x,b in flags if b <= z < b+3) + [63]
    for end in ends:
        if start < end:
            spans = rows.get(z, ())
            clipped = tuple(t for l,r in zip(spans[::2],spans[1::2])
                            if l < end and r > start for t in (max(l,start),min(r,end)))
            if clipped:
                worn_floor(start,6,z,end-start,1,{z:clipped},z)
            else:
                bed(start,z,end,z+1)
        start = end+3


# 1-4, 7, 29. Window recesses have solid lintels and individual sills.
def bays(x, start, end, base, sill, head, top, openings):
    cursor = start
    for z in openings:
        masonry(x,cursor,x+1,z,base,top-1)
        cap("z",x,sill-1,z,2)
        linked(("bars",head-sill),x,sill,z,lambda: barred_window(x,sill,z,2,head-sill,z))
        masonry(x,z,x+1,z+2,head,top-1)
        cursor = z+2
    masonry(x,cursor,x+1,end,base,top-1)
    cap("z",x,top-1,start,end-start)


wall("x",45,1,16,23,[1,1,1,2,2])
sendell(47,17,2)
cap("z",45,15,0,7)
bays(45,7,19,16,17,21,23,(8,12,16))
wall("x",48,18,16,23,[1])
masonry(51,1,52,9,10,15)
cap("z",51,15,1,8)
blocks("z",43,6,48,16)
bays(43,48,64,8,9,14,16,(51,57))


# 60. The thin drain bars are set well back from the lip.
def drain(x,y,z,height):
    box("tunnel",x,y,z, x+.06,y+height,z+3,"weed",0)
    water(x,y,z,1,3,z)
    for i in range(9):
        b = z+(i+.5)/3
        rod("grate",(x+.61,y,b),(x+.61,y+height,b),.031,"forged")
        for h in (y+.06,y+height-.06):
            rod("socket",(x+.61,h-.055,b),(x+.61,h+.055,b),.05,"edge")


cap("z",49,11,10,8)
for z in (10,14):
    drain(49,12,z,2)
    masonry(49,z+3,50,z+4,12,14)
masonry(49,10,50,18,14,15)
cap("z",49,15,10,8)
for x,z,n in ((49,9,3),(50,18,3),(50,30,4),(48,34,3)):
    axis = "z" if z == 30 else "x"
    for h in (11,13):
        blocks(axis,x,h,z,n)
    cap(axis,x,15,z,n)
masonry(49,18,50,19,11,15)
cap("x",49,15,18,1)
masonry(49,20,50,28,6,10)
cap("z",49,10,20,9)

# 11, 12, 16-18, 55-58, 99, 125, 127-130. Twin cuts through the floor.
for z in (24,39):
    for b in (z-1,z+4):
        masonry(50,b,63,b+1,3,5)
        cap("x",50,5,b,13)
    drain(49,3,z,3)
    masonry(49,z+3,50,z+4,3,6)
    masonry(49,z-1,50,z,3,6)
    box("wash",50,2,z,63,3,z+4,"shallows",0)
    for b in range(z,z+4):
        linked("teeth",63,3,b,lambda: spikes(63,3,b))

# 12, 16-18. The pit is open right down to the roots of the spires.
box("pit",53,.5,32,56,1,35,"joint",0)
for axis,x,z,n in (("x",53,31,4),("x",53,35,4),("z",52,32,3),("z",56,32,3)):
    for h in (1,3):
        blocks(axis,x,h,z,n)
    cap(axis,x,5,z,n)

# The outer courses start at layer 2, interrupted by the low outfall.
cap("z",63,2,0,60)
drain(63,2,60,3)
for z,n in ((0,24),(28,11),(43,17)):
    blocks("z",63,3,z,n)
    cap("z",63,5,z,n)
cap("z",63,5,60,3)
cap("x",43,2,63,21)
blocks("x",43,3,63,21)
cap("x",43,5,63,21)
for axis,x,z,n in (("x",44,63,11),("x",59,63,5),("z",63,59,4)):
    blocks(axis,x,6,z,n)
    cap(axis,x,8,z,n)
# 139. Half-step at the end of the parapet.
blocks("z",63,6,58,1)
box("step",63,8,58.5,64,9,59,"coping",.02)


# 31-38, 41-46, 48-49, 51-54, 71-72, 164-166, 172. Each dogleg is
# a separate sweep. The lower bank steps out from under the upper one.
banks = (
    ("z",52,6,3,15,12), ("x",53,6,2,2,13), ("z",54,6,1,2,12,2),
    ("x",55,6,0,6,12), ("x",61,6,0,2,9),
    ("x",48,6,19,4,12), ("z",52,6,18,2,12,2),
    ("z",45,16,19,9,22), ("z",46,16,27,5,22),
    ("x",44,16,31,2,22), ("z",44,16,32,2,22,2),
    ("z",44,16,34,9,22), ("x",42,16,42,2,23), ("z",42,16,43,6,22),
    ("z",49,11,19,11,17), ("z",48,11,35,14,17),
    ("z",50,6,28,2,12), ("z",51,6,30,4,12), ("x",46,6,33,4,12),
    ("z",50,6,34,2,12,2), ("z",49,6,35,4,12), ("z",49,5,39,4,7),
    ("z",49,6,40,4,12), ("z",49,6,44,4,12), ("z",48,6,48,2,12,2),
    ("z",49,12,49,1,19))
faces = {
    (54,1): [(1.85,9,33),(2,11,37)],
    (55,0): [(56.7,9,32),(59,9.5,38),(60.5,9,51)],
    (61,0): [(62,7.5,72)],
    (48,19): [(50,9,32)],
    (52,18): [(19,9,164)],
    (45,19): [(27.5,19,166)],
    (46,27): [(29,19.5,165),(31.5,19.5,51)],
    (44,32): [(33,19,33)],
    (44,34): [(34.5,19.5,53),(42.5,19,51)],
    (48,35): [(46,15.4,41),(48.5,14,71)],
    (50,28): [(28.5,7.6,53)],
    (51,30): [(32,9,165)],
    (46,33): [(48,9,32)],
    (50,34): [(35,9,164)],
    (49,44): [(46,9.5,165)],
    (48,48): [(48.5,9,51),(49.5,9.5,36)],
    (49,49): [(49.5,16,51)],
}
for i,(axis,x,y,z,n,top,*width) in enumerate(banks):
    rock_wall(axis,x,y,z,n,top-y,200+i,*width,faces=faces.get((x,z), ()))
masonry(48,35,49,48,6,11)
masonry(49,28,50,30,6,11)
masonry(48,30,51,35,6,11)
bed(49,43,50,44)

# 93. The missing section leaves a stub on the right, and one low rung.
blocks("x",44,6,47,4)
masonry(44,47,48,48,8,15)
cap("x",43,15,47,5)
for x in (44.82,46.13):
    for lo,hi in ((7.72,9.12),(11.74 if x < 45 else 11.14,16)):
        box("stile",x-.052,lo,48.09,x+.052,hi,48.31,"blued",.016,carve=False)
    for h in (8.12,12,15.46):
        rod("anchor",(x,h,47.96),(x,h,48.35),.068,"forged")
        rod("bolt",(x,h,48.33),(x,h,48.39),.045,"edge")
for h in (8.16,12.77,14.06,15.35):
    rod("rung",(44.78,h,48.21),(46.17,h,48.21),.056,"blued")
rod("broken rung",(45.68,11.44,48.23),(46.16,11.48,48.21),.055,"blued")


# 9, 22-23. Transition from a round neck to a long rectangular impost.
def arcade(x,z,base,across=False):
    c = x+.5,z+.5
    lathe("drum",c,[(.45,base),(.468,base+.09),(.44,base+.24),
                     (.428,11.62),(.46,11.87),(.46,12)],"cave",36)
    lathe("collar",c,[(.45,11.72),(.48,11.81),(.48,12.01),(.444,12.1)],"forged",36)
    rings = []
    for h,w,d,p in ((12,.45,.45,1),(12.3,.52,.47,.89),(13,.66,.48,.72),
                    (13.8,.82,.49,.53),(14.36,1.04,.49,.36),(14.78,1.32,.49,.21),
                    (14.98,1.496,.496,.11),(15.06,1.496,.496,.11)):
        row = []
        for i in range(32):
            t = math.tau*(i+.5)/32
            u,v = math.cos(t),math.sin(t)
            u,v = math.copysign(abs(u)**p*w,u),math.copysign(abs(v)**p*d,v)
            if across:
                u,v = v,u
            row.append((c[0]+u,h,c[1]+v))
        rings.append(row)
    sweep("bell",rings,"limestone")


for x in range(46,62,3):
    base = 6 if x in (55,58) else 9
    linked(("arcade",base),x,base,63,lambda: arcade(x,63,base))
arcade(63,61,9,True)
# Last bay dies into the solid wall at x=44.
for h,w in ((12,.35),(13,.49),(14,.69)):
    solid("spring",[(44,h,63),(44+w,h,63),(44+w,h,64),(44,h,64)],
          [(44,h+1,63),(44+w+.26,h+1,63),(44+w+.26,h+1,64),(44,h+1,64)],
          "limestone",bevel=.014,carve=False)
cap("x",44,15,63,19)
cap("z",63,15,60,4)

# 26-30. Pairs of rolled flats carry five pickets per module.
for x,y,z,n,turn in ((49,16,18,4,0),(51,16,3,6,1),(63,6,1,22,1),
                     (43,16,49,6,1),(43,16,57,6,1)):
    for i in range(0,n,2):
        u,v = (x,z+i) if turn else (x+i,z)
        linked(("rail",turn),u,y,v,lambda: railing(u,y,v,2,4.62,28,turn))


# 8, 122. Six truncated lamp shafts carry toothed sockets instead of glass.
def socket(x,y,z):
    c = x+.5,z+.5
    lathe("shaft",c,[(.46,y),(.47,y+.08),(.44,y+.25),(.415,y+4.42),
                     (.44,y+4.89),(0,y+4.89)],"cave",36)
    lathe("shoe",c,[(.46,y),(.47,y+.08),(.458,y+.16)],"forged",36)
    lathe("cup",c,[(.41,y+4.4),(.45,y+4.47),(.45,y+4.87),
                   (.38,y+4.95),(0,y+4.95)],"forged",36)
    spikes(x,y+4.62,z)


for x,z in ((51,2),(51,9),(43,48),(43,55),(43,56),(43,63)):
    linked("socket",x,16,z,lambda: socket(x,16,z))
for x,y,z in ((45,16,2),(45,16,6),(63,6,0),(63,6,23),(63,6,28),(63,6,38),(63,6,43)):
    count = len(LAMPS)
    linked("lamp",x,y,z,lambda: pillar_lamp(x,y,z))
    if len(LAMPS) == count:
        LAMPS.append(((x+.5,y+6.22,z+.5),.32,.39))

# 10. Coopered barrels.
for x,y,z in ((59,6,1),(49,16,8),(50,11,16),(61,6,19),(44,6,56),(44,6,58),(44,6,60)):
    linked("barrel",x,y,z,lambda: barrel(x,y,z))


GROWTHS = {
    77: [(60,6,3), (59,6,5), (53,6,6), (54,2,32), (54,2,33), (53,2,34)],
    78: [(57,6,2), (61,6,2), (55,6,7), (57,6,7), (61,6,8), (62,6,12),
         (53,2,33), (55,2,34), (50,6,36), (49,6,50)],
    79: [(61,6,1), (53,6,3), (61,6,7), (56,6,8), (61,6,11), (57,6,12),
         (50,12,19), (53,1,32), (43,16,47), (47,16,47), (48,6,50)],
    80: [(62,6,2), (60,6,4), (56,6,7), (55,6,10)],
    81: [(58,6,5), (56,6,6), (56,6,10), (61,6,12)],
    83: [(61,9,0), (52,12,9), (53,12,18), (50,12,29), (49,12,35), (49,12,41),
         (49,12,48)],
    84: [(62,6,1)],
}

MINERALS = {
    85: [(50,6,20), (46,16,25), (45,16,34), (63,9,62)],
    86: [(50,3,39)],
    87: [(54,6,10), (61,3,24)],
    88: [(55,6,11), (50,3,24), (53,3,24), (51,6,28), (48,16,34), (63,9,59),
         (62,9,63)],
    89: [(51,6,29), (49,16,30)],
    90: [(51,3,24), (55,3,39), (61,3,39), (63,9,60)],
    91: [(53,6,14), (56,3,25), (51,6,52), (60,6,57)],
}


# 77-84. Corkscrew ribs in the same banded calcite as room 19.
def calcite():
    n = Nodes("banded calcite")
    grain = n.noise(n.uv(1,1,"Object"),7,4)
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0,"CDB198"),(.35,"8E7767"),(.75,"423838"),(1,"14292D"))
    return n.done(n.surface(c,.33,n.bump(grain,.4,.024),coat=.32))


M["calcite"] = calcite()


def growth(kind,x,y,z):
    if kind == 77:
        points = [(.24+.49*i,.27+.45*j,4,.238) for i in range(4) for j in range(2)]
    elif kind == 78:
        points = [(.28,.29,4,.255),(.71,.55,4,.25),(.34,.74,3.55,.235)]
    elif kind == 79:
        points = [(.29,.48,5,.29),(.71,.56,4.52,.265)]
    elif kind in (83,84):
        points = [(.29,.36,3,.215),(.64,.42,2.7,.206),(.42,.74,2.36,.202)]
    else:
        points = [(.5,.5,4 if kind == 80 else 3,.3)]
    for k,(u,v,h,r) in enumerate(points):
        lean = {83:.31,84:-.32}.get(kind,.043*math.sin(k+kind))
        rings = []
        for i in range(33):
            t = i/32
            phase = k*2.39+t*math.tau*4.4
            radius = r*(1-t)**.81
            cx = x+u+.15*radius*math.cos(phase)+lean*t*t
            cz = z+v+.15*radius*math.sin(phase)-abs(lean)*.44*t*t
            cy = y+h*t-(.75 if kind == 83 or y == 12 else .04)*max(0,1-3*t)**2
            row = []
            for j in range(12):
                b = math.tau*j/12
                q = .003+radius*(.79+.18*math.sin(phase-b)+.09*math.sin(1.7*phase))
                row.append((cx+q*math.cos(b),cy,cz+q*math.sin(b)))
            rings.append(row)
        sweep("spire",rings,"calcite")


for kind,places in GROWTHS.items():
    for x,y,z in places:
        linked(("spire",kind,y == 12),x,y,z,lambda: growth(kind,x,y,z))


def mineral(kind,x,y,z):
    if kind in (85,88,90):
        crystals(x,y,z,kind == 85,kind)
    elif kind in (86,91):
        cluster(x,y,z,3,1 if kind == 86 else 2,3 if kind == 86 else 1.36,kind)
    else:
        h = 2 if kind == 87 else 1
        lathe("nodule",(x+.5,z+.5),[(.35,y),(.44,y+.14*h),(.46,y+.42*h),
              (.41,y+.74*h),(.26,y+.93*h),(0,y+h)],"lapis",16)


for kind,places in MINERALS.items():
    for x,y,z in places:
        linked(("mineral",kind),x,y,z,lambda: mineral(kind,x,y,z))


# Separate actor windows are in grid pixels, with four pixels of clear margin.
def gate():
    railing(46.09,16,17.90,2,5.36,125)
    return (23568,4096,9472),(657,452,718,560)


def vessel():
    """127. Round patinated body, dark foot and an oblique, open brass neck."""
    M.update(patina=paint("patina","347C78",.37,.46,bump=.45,coat=.28),
             copper=paint("copper","AB613E",.39,.51,bump=.35))
    c = 51.5,10.5
    lathe("foot",c,[(0,11),(.33,11),(.36,11.06),(.35,11.59),
                    (.32,11.65),(0,11.65)],"blued",36)
    lathe("rim",c,[(.35,11.05),(.365,11.09),(.36,11.14),(.35,11.16)],"forged",36)
    # A copper cheek and a green cheek meet under a dark meridian band.
    for lo,hi,mat,r in ((-.86,.68,"copper",.465),(.68,math.tau-.86,"patina",.465),
                        (.61,.75,"forged",.473)):
        def surface(u,v):
            t,b = lo+(hi-lo)*u,math.pi*v
            return (c[0]+r*math.cos(t)*math.sin(b),12.36+2*r*math.cos(b),
                    c[1]+r*math.sin(t)*math.sin(b))
        sheet("globe",surface,32,28,mat,thick=0)

    def neck(s):
        return (51.5+.075*s,12.36+1.38*s,10.5+.615*s)
    rod("neck",neck(.43),neck(.96),.145,"copper")
    rod("lip",neck(.94),neck(1),.23,"edge")
    rod("mouth",neck(1),neck(1.006),.205,"weed")
    return (26368,2816,5376),(960,533,1006,588)


bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFE9D2",2.0,angle=math.radians(20))
aim(key,(8,9,4))
for at,power,size in LAMPS:
    light("POINT","lamp",at,"76E5F4",125*power,shadow_soft_size=size)
fill("9CAAB8",.68)
if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,window = {125:gate,127:vessel}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite == 125 and o.type == "MESH":
            o.hide_render = True
    bake(a,window,at=at)

# Painter's list: none. Block 7 uses the shared Sendell relief.
