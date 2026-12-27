"""Room 2, Citadel sewers. Bake gates 124/183, switch 127 and rocks 248/249 separately."""
import math
import random
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, frame, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from stone_parts import sendell
from sewer_parts import barrel, course, crystals, low_wall, pillar_lamp, spikes, stone, wall
import cave_parts
from cave_parts import (cluster, crag_material, linked, railing, rock_arch, rock_wall,
                        slab, sweep, water, worn_floor)

cave_parts.FOLD[0] = cave_parts.soft_fold
WINDOW = (-1344, -32, 1264, 1408)
a = options()
steps, proxy = [], []


def calcite():
    n = Nodes("banded calcite")
    v = n.uv(1, 1, "Object")
    grain = n.noise(v, 7, 4)
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "C0A692"), (.35, "857164"), (.75, "49473F"), (1, "333631"))
    return n.done(n.surface(c, .66, n.bump(grain, .4, .024), spec=.25))


M.update(
    crag=crag_material(("282A2B", "505251", "70726F", "8D8F8B"), "1C1C1B"),
    stave=stone("stave", "3A2618", "6A4A32", "8A664A", .01),
    calcite=calcite(),
    cave=stone("grotto walls", "2D2D2E", "5E5B5A", "8F8D8B", .14),
    coping=stone("grotto coping", "444344", "757271", "A4A2A0", .042),
    bedrock=stone("grotto bedrock", "373637", "64615F", "93918F", .066),
    slate=stone("grotto flags", "383935", "5B5B56", "83837C", .028),
    seal=paint("seal", "414047", .4, .55),
    switch=paint("switch", "286E73", .26, .38, coat=.48),
    pottery=paint("pottery", "E4AF7B", .32, bump=.13, coat=.4),
    bottle=paint("bottle", "5E898D", .21, bump=.12, coat=.6),
    honey=paint("honey", "DA9958", .46, bump=.17, coat=.18),
    fang=paint("fang", "EEEDE3", .38, .08),
    bronze=paint("bronze", "57474A", .35, .63, bump=.42))


M.update(worn=stone("grotto floor", "3F4240", "686B66", "8A8C86", .032),
         damp=stone("grotto damp", "28474F", "4C7680", "8FAAAF", .022))
for i, tone in enumerate(("5F5854", "625C59", "57524F", "68625E")):
    M["sett%d" % i] = stone("grotto sett%d" % i, "3B3432", tone, "7F7B75", .026)


def masonry(x, z, end_x, end_z, bottom, top):
    box("masonry", x,bottom,z, end_x,top,end_z, "cave", .018, carve=False)


# 5, 14 and broken edges 61-66. Each terrace has its own brick runs.
# Rows give z, then the start and end of each patch in x.
def terrace(y, rectangles, rows):
    for x,z,w,d in rectangles:
        worn_floor(x,y,z,w,d,rows,113*x+z)


terrace(7, [(1,19,5,2),(10,19,12,2),(1,21,21,19),(1,40,21,2),
            (1,42,4,1),(11,42,11,1),(14,43,8,1)], {
    20:(10,13), 21:(7.5,12.5), 22:(4,12.5), 23:(4.5,16),
    24:(4,15.5), 25:(7.5,15.5), 26:(4.5,15.5), 27:(4.5,5,6,14.5),
    28:(8.5,14.5), 29:(8.5,18), 30:(8.5,9,10.5,15.5,17,17.5),
    31:(10.5,15.5), 32:(10.5,15.5)})
box("seep",16,6.99,19,17,7.004,20,"damp",0)  # 82

terrace(2, [(1,44,13,1),(1,45,20,6),(1,51,13,1),(2,52,12,4)], {})
terrace(6, [(49,16,10,5),(49,21,3,20)], {z:(49,59 if z < 21 else 52) for z in range(16,41)})
terrace(6, [(30,40,9,1),(30,41,22,2),(27,43,25,1),(26,44,26,2),
            (26,46,10,5),(30,51,6,1)], {
    41:(38.5,52), 42:(31.5,52), 43:(31.5,52), 44:(32.5,52),
    45:(28.5,52), 46:(28.5,36), 47:(28.5,36), 48:(29,36),
    49:(31.5,36), 50:(31.5,36), 51:(30,36)})
terrace(1, [(53,22,10,16),(53,38,5,5),(56,43,4,1),(54,44,9,3),
            (43,47,20,4),(43,51,15,2),(43,53,14,1),(43,54,11,3),(43,57,9,1)], {
    22:(53,55.5), 23:(53,55.5), 24:(53,56.5), 25:(53,56.5),
    26:(53,56.5), 27:(53,55.5), 28:(53,55.5), 29:(53,55.5),
    30:(53,55), 31:(53,55)})
terrace(1, [(36,57,2,1),(31,58,20,4),(31,62,19,1)],
        {57:(36,37),58:(31,37.5),59:(31,37.5),60:(31,37.5),61:(31,37),62:(31,37)})

# 31-54, 164-166, 192. Banks described by their two ends and cut heights.
# The long east lip ends at 9. Block 214 above it is invisible.
for axis,x,z,length,base,top in (
        ("z",0,19,22,7,13), ("z",0,41,2,7,14), ("x",1,41,2,7,13),
        ("x",1,18,1,7,14), ("x",2,18,4,7,18), ("x",10,18,5,7,18),
        ("z",14,17,1,7,18), ("x",15,18,7,7,13), ("x",21,19,2,7,12),
        ("z",22,18,2,6,12), ("z",22,20,19,6,9), ("z",22,39,2,6,13),
        ("x",17,40,5,6,13), ("x",16,41,2,6,13), ("x",14,42,2,6,13),
        ("x",0,43,5,2,8), ("x",10,43,4,2,8), ("x",14,43,2,2,13),
        ("z",0,43,10,2,8), ("z",1,52,5,2,8), ("x",2,56,12,0,5),
        ("z",14,51,6,0,8), ("z",15,52,5,0,4),
        ("x",14,44,12,2,8), ("x",15,51,11,0,8), ("x",16,52,4,1,4),
        ("x",26,51,4,0,10), ("x",26,43,2,2,13), ("z",26,44,1,2,12),
        ("x",27,42,3,6,13), ("z",29,40,2,6,13), ("x",30,39,9,6,12),
        ("x",30,63,12,0,6), ("z",42,58,6,0,6), ("x",42,63,9,0,3),
        ("x",37,57,6,1,7), ("z",42,47,10,1,7), ("x",43,46,10,1,7),
        ("x",52,45,2,1,7), ("z",53,44,1,1,8), ("x",54,43,1,1,8),
        ("x",59,43,5,1,7), ("z",63,43,2,0,6), ("z",63,45,3,0,3),
        ("z",63,48,4,0,1), ("z",63,52,1,0,6), ("x",59,52,4,0,3),
        ("z",58,52,4,0,3), ("x",54,55,4,0,3), ("z",55,56,4,0,3),
        ("x",53,58,4,0,3), ("x",52,59,3,0,3), ("z",51,58,6,0,7),
        ("x",50,63,1,0,7), ("z",52,57,2,1,7), ("x",53,56,2,1,7),
        ("z",54,55,1,1,8), ("x",55,54,2,1,7), ("z",57,52,2,1,7),
        ("x",58,51,5,1,7), ("z",63,22,17,1,4), ("x",58,38,5,1,4),
        ("z",58,39,4,1,4)):
    rock_wall(axis,x,base,z,length,top-base,x*71+z)
for x,y,z in ((16,7,41),(28,6,41),(52,1,45),(41,1,56),(56,1,53),(53,1,56)):
    rock_wall("x",x,y,z,2,6,x+z,width=2)

# 38-41, 164-166. Dark pockets in the folds, some with a blue inclusion.
def pocket(x,y,z,r,blue):
    rings = []
    for depth,scale in ((-.23,.74),(-.07,1),(.012,.83),(.035,.65)):
        rings.append([(x+depth,y+2*r*scale*math.sin(t),z+r*scale*math.cos(t))
                      for t in (math.tau*i/16 for i in range(16))])
    sweep("socket",rings,"cleft")
    if blue:
        rod("fleck",(x,y,z),(x+.052,y,z),r*.32,"lapis")


for x,y,z in ((1,11,22),(1,11,28.5),(1,6,46.6),(2,6,52.5),(43,5,52.5)):
    linked("inclusion",x,y,z,lambda: pocket(x,y,z,.16,True))
for x,y,z in ((3,11,42),(27,9,44.5),(3,5,56.5),(1,6,53),(15,5,56)):
    linked("socket",x,y,z,lambda: pocket(x,y,z,.23,False))
for x,y,z in ((12,9,19),(16,4,45),(50,3,47),(45,3,47)):
    rock_wall("x",x+.12,y,z-.43,1.76,2.52,x,width=.49)

# 67-72. Two arches facing each way, plus broken crowns in the upper bank.
rock_arch(6,13,18,4,9,72)
rock_arch(55,1,43,4,9,43)
for x,y,z in ((14,2,45),(63,1,48)):
    with frame(x,y,z,1,4,1):
        rock_arch(0,0,0,4,9,z)
for x,y,z in ((0,12,17),(15,13,18)):
    # Only the left half survives, embedded in the bank.
    for i in range(6):
        t = i/5
        rock_wall("x",x+.27*i,y,z,.42,1.1+1.9*(1-t*t)**.5,i,width=1.1,fine=9)


# 7, 25-30, 92. Raised landing and its two pairs of iron wings.
masonry(6,18,10,21,7,12)
for z,d in ((16,2),(18,1),(19,2)):
    for x in (6,8):
        slab(x,13,z,2,d,z)
sendell(7,8,21)
for x in (6,9):
    for z in (16,19):
        linked("landing bars",x,13,z,lambda: railing(x,13,z,2,4.75,28,turn=1))

# 13, 16, 22, 73, 140. The two short steps either side of the deep sill.
masonry(5,42,10,43,2,6)
for x in (4,9):
    course("x",x,42,6,[2])
course("x",5,43,2,[1,2,2])
for x in range(5,10):
    box("sill",x,3,43,x+1,4,44,"slate",.018)
for x in (4,9):
    box("cheek",x,2,44,x+1,3,44.48,"bedrock",.016)
for x,length in ((3,2),(10,4)):
    railing(x,7,42,length,4.8,26)
railing(14,2,49,2,4.72,29,turn=1)


def flight(x,y,z,run,width,turn):
    with frame(x,y,z,turn,width,run):
        for i in range(2*run):
            h, b = -.5*(i+1), i*.5
            steps.append(box("step", 0,h-.68,b, width,h,b+.5, "coping", .019, carve=False))
            steps.append(box("riser", .015,h-.64,b, width-.015,h-.08,b+.47, "slate", 0))
        profile = [(0,0),(run,-run),(run,-run-1),(0,-1)]
        proxy.append(solid("ramp", [(0,h,b) for b,h in profile],
                           [(width,h,b) for b,h in profile], "joint", bevel=0))


flight(6,7,42,1,3,0)
flight(5,3,44,1,4,0)
flight(21,6,45,4,6,3)  # 137
flight(31,6,53,5,5,0)
course("z",25,45,5,[2,2,2])
wall("z",30,52,1,10,[1,2,2,2,2,2])
course("x",31,52,5,[2,2,1])
# 135, 167. The parapet between stair and pool.
masonry(36,47,37,56,3,5)
masonry(36,56,37,57,1,5)
course("z",36,47,5,[2,2,1,1,2,2])
for z in range(47,57,2):
    linked("stair fence",36,6,z,lambda: railing(36,6,z,2,2.85,167,turn=1))


def drain(x,y,z,height,turn):
    # 59-60. Recessed culvert, behind nine round bars.
    with frame(x,y,z,turn,3,1):
        box("culvert",0,0,0,3,height,.09,"weed",0)
        box("wash",0,-.18,.08,3,0,1,"backwater",0)
        for i in range(9):
            b = (i+.5)/3
            rod("grating",(b,-.04,.76),(b,height+.06,.76),.036,"forged")


water(37,3,47,5,10,15)
drain(37,3,46,2,0)
course("x",36,46,5,[2,2,1,2])
masonry(40,46,43,47,3,5)
water(60,1,13,3,8,128)
drain(60,1,12,3,0)
drain(59,1,17,3,1)
box("wash",60,0,21,63,1,22,"shallows",0)
course("z",63,13,1,[2]*4)
course("x",60,21,1,[2,2])
course("x",62,20,1,[1])
for z in range(13,21):
    linked("spikes",63,2,z,lambda: spikes(63,2,z))

# 1-4, 12, 16-20, 55-58. Channel head, retaining walls and embankment.
masonry(59,12,60,16,1,14)
masonry(60,12,64,13,5,14)
masonry(63,12,64,13,1,4)
course("x",60,12,4,[2,2])
course("x",60,12,14,[2,2])
course("z",59,12,14,[2,2])
sendell(61,8,13)
for z,end in ((16,17),(20,22)):
    masonry(59,z,60,end,1,5)
masonry(59,17,60,20,4,5)
course("z",59,16,5,[1,1,1,2,1])
masonry(63,21,64,22,2,5)
course("x",63,21,5,[1])
wall("x",53,21,1,6,[1,2,1,1,1])
wall("z",52,21,1,6,[2]*12+[1])
railing(53,6,21,6,4.8,25)
railing(59,6,17,4,4.8,28,turn=1)

# Guard room. Unlike cave_parts.barred_window these six bays are open
# all the way through, with the dining room visible behind the grille.
wall("z",39,21,6,15,[2,2,1])
wall("z",39,27,6,15,[1,2,2])
wall("z",39,33,6,15,[1,2,2,2])
wall("x",40,21,6,15,[2,1])
wall("x",44,21,6,15,[2,2])
wall("z",48,16,6,15,[1,2,2,1])
for x,z in ((39,26),(39,32),(43,21),(39,40),(48,40)):
    masonry(x,z,x+1,z+1,6,14)
    box("pier",x,14,z,x+1,16,z+1,"bedrock",.023)
    course("z",x,z,16,[1])
for x in range(40,48,2):
    for z in range(22,40,2):
        slab(x,6,z,2,2,x+z,.09)
for axis,x,z,length in (("x",40,40,8),("z",48,26,7),("z",48,37,3)):
    dx,dz = (1,0) if axis == "x" else (0,1)
    masonry(x,z,x+dx*length+dz,z+dz*length+dx,13,14)
    for h in (6,14):
        course(axis,x,z,h,[2]*(length//2)+[1]*(length%2))
for x in (42,45):
    masonry(x,40,x+1,41,7,13)
for z in (26,29,32,37):
    masonry(48,z,49,z+1,7,13)
for x,z,turn in ((40,40,0),(43,40,0),(46,40,0),(48,27,1),(48,30,1),(48,38,1)):
    linked(("grille",turn),x,7,z,lambda: railing(x,7,z,2,6,26,turn=turn))

# 9, 22-23. Round columns with a vault springing along a single axis.
def column(x, y, z, axis, raised):
    c = x+.5, z+.5
    bottom = y+3 if raised else y
    lathe("drum", c, [(.49, bottom), (.5, bottom+.09), (.48, bottom+.22), (.474, y+5.8),
                      (.49, y+5.96), (.49, y+6)], "cave", 48)
    lathe("neck", c, [(.476, y+5.79), (.51, y+5.86), (.52, y+5.99),
                      (.475, y+6.08), (0, y+6.08)], "forged", 48)
    lathe("bell", c, [(.47, y+6), (.54, y+6.12), (.52, y+7.13),
                      (.53, y+7.95), (0, y+8)], "bedrock", 48)
    def section(h,r):
        w,d = (r,.5) if axis == "x" else (.5,r)
        return [(c[0]+i*w,y+h,c[1]+j*d) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for h,r,H,R in ((6.1,.42,7.3,.57),(7.3,.57,8.15,.82),(8.15,.82,8.8,1.18),(8.8,1.18,9,1.5)):
        solid("spring",section(h,r),section(H,R),"bedrock",bevel=.012,carve=False)


for x in (49,52,55,58):
    linked(("arcade",x in (49,58)),x,6,15,lambda: column(x,6,15,"x",x in (49,58)))
for x in (49,56):
    low_wall("x",x,15,6,[1,2])
for x in (48,59):
    box("end pier",x,15,15,x+1,17,16,"slate",.018)
masonry(48,15,49,16,6,15)
course("x",49,15,15,[2,2,2,2,1,1])
for z in (22,33):
    for b in (z,z+3):
        linked("door column",48,6,b,lambda: column(48,6,b,"z",False))
    course("z",48,z,15,[2,2])
    for b in range(z,z+4):
        box("threshold",48,4,b,49,6,b+1,"slate",.018)


# 100-101. Pegged trestles, a four-board table and a narrow matching bench.
def trestles(x,z,w,d,top,count):
    for i in range(count):
        u = x+i*w/count
        box("plank",u+.009,top-.24,z+.02,u+w/count-.009,top,z+d-.02,"stave",.028,1)
    for v in (z+.39,z+d-.39):
        box("cleat",x+.05,top-.44,v-.11,x+w-.05,top-.22,v+.11,"door",.018)
        for u in (x+.18,x+w-.18):
            box("leg",u-.085,6,v-.105,u+.085,top-.36,v+.105,"stave",.016,2)
            for h in (6.28,top-.54):
                rod("pin",(u-.1,h,v),(u+.1,h,v),.036,"brass")
        box("brace",x+.18,6.21,v-.055,x+w-.18,6.46,v+.055,"door",.017)
        for u in (x+.2,x+w-.2):
            rod("peg",(u,top-.04,v),(u,top+.011,v),.031,"door")
    box("stretcher",x+w/2-.06,6.27,z+.21,x+w/2+.06,6.52,z+d-.21,"stave",.017)


trestles(40,22,2,4,9,4)
trestles(42.08,22,.84,3,7.77,3)
# 106-109. Glazed bottles with rolled lips and honey-coloured dishes.
for x,r,h in ((40.51,.35,.13),(41.43,.255,.5)):
    lathe("flask",(x,24.46),smooth_profile([
        (0,9),(.8*r,9.01),(r,9+h),(r*.87,9+h+.15),(.104,9.81),
        (.094,10.06),(.151,10.12),(.153,10.22),(.08,10.23),(.07,10.04)],4),"bottle",40)
    lathe("cork",(x,24.46),[(.077,10.08),(.092,10.29),(0,10.3)],"stave",24)
for z,r in ((23.31,.41),(25.43,.49)):
    lathe("dish",(41.46,z),smooth_profile([
        (0,9),(.46*r,9.003),(.8*r,9.12),(r,9.21),(.98*r,9.26),
        (.78*r,9.22),(.55*r,9.11),(0,9.09)],4),"pottery",48)
    ring("lip",(41.46,9.24,z),.94*r,.012,"honey")
for x,z in ((49,28),(51,29),(49,30),(40,31)):
    linked("barrel",x,6,z,lambda: barrel(x,6,z))  # 10


# 75. Alternating iron links, wall eyes, a loose end and a large shackle.
def chain(x,y,z):
    for u in (.36,2.52):
        rod("anchor",(x+u,y+2.7,z-.26),(x+u,y+2.7,z+.19),.064,"forged")
        ring("eye",(x+u,y+2.7,z+.19),.112,.033,"iron",(math.pi/2,0,0))
    for i in range(15):
        t = i/14
        ring("link",(x+.36+2.16*t,y+2.68-.45*math.sin(math.pi*t),z+.23),
             .101,.026,"forged",(math.pi/2 if i%2 else .2,0,0))
    for i in range(8):
        ring("drop",(x+2.52+.13*(i/7)**3,y+2.46-.31*i,z+.23),
             .104,.027,"bronze",(math.pi/2,0,i%2*math.pi/2))
    ring("shackle",(x+.36,y+1.79,z+.23),.375,.043,"forged",(math.pi/2,0,.12))
    ring("clasp",(x+2.68,y+.02,z+.23),.15,.039,"iron",(math.pi/2,0,.52))


for x,y,z in ((3,15,19),(11,15,19),(48,3,47)):
    linked("chain",x,y,z,lambda: chain(x,y,z))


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
    77: [(57,1,22), (53,1,24), (59,1,31), (30,6,40), (1,2,44), (48,1,47)],
    78: [(58,1,32), (49,1,51), (42,7,54), (43,1,54), (38,7,57)],
    79: [(53,1,22), (41,7,57)],
    80: [(54,1,22), (53,1,26), (39,7,57), (42,7,57)],
    81: [(53,1,23), (54,1,23), (53,1,25), (40,7,57)],
    83: [(59,7,43), (1,2,51)],
    84: [(10,7,19), (27,6,43), (14,8,44), (52,7,46), (58,3,52)],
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
        root = (0,0,.54 if y == 7 and z >= 43 else .04)
        if (x,z) == (1,51):
            root = (-u,0,0)
        elif (x,z) in ((10,19),(27,43),(48,47)):
            root = (0,-v,0)
        spire(x+u,y,z+v,h*rng.uniform(.91,1.015),r,lean,variant*9+i,root)


for kind, places in GROWTHS.items():
    for i,(x,y,z) in enumerate(places):
        variant = i if kind in (83,84) else i%3
        linked(("spire",kind,variant,y == 7),x,y,z,lambda: growth(kind,x,y,z,variant))

# 85-91. Lapis nodules, including the two outcrops above the arcade.
for x,y,z in ((59,15,13),(1,7,19),(61,1,35),(43,1,52)):
    linked("lapis",x,y,z,lambda: crystals(x,y,z,large=True,seed=85))
cluster(56,16,15,3,1,3.14,86)
for x,y,z in ((59,17,15),(59,1,32),(18,7,41),(16,7,19)):
    linked("geode",x,y,z,lambda: crystals(x,y,z,seed=88))
for x,y,z in ((60,1,14),(15,7,19),(58,1,31)):
    linked("pebble",x,y,z,lambda: cluster(x,y,z,1,1,1.04,89))
for x,y,z in ((50,6,24),(38,3,49)):
    linked("pocket",x,y,z,lambda: cluster(x,y,z,3,2,1.52,91))


def gargoyle(x,y,z,post=True):
    """144. Horned bronze head and the toothed grin of the drain post."""
    c = x+.5,z+.5
    if post:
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


for x in (5,9):
    linked("gargoyle",x,7,42,lambda: gargoyle(x,7,42))
gargoyle(59,-1,22,False)  # 124, head alone

for x,z in ((47,22),(40,28)):
    standard(x,6,z)
warm = len(LAMPS)
for x,y,z in ((59,6,16),(52,6,21),(59,6,21),(63,6,21),
              (52,6,45),(36,6,46),(30,6,51),(36,1,57)):
    count = len(LAMPS)
    linked("globe",x,y,z,lambda: pillar_lamp(x,y,z))
    if len(LAMPS) == count:
        LAMPS.append(((x+.5,y+6.22,z+.5),.32,.39))


# Sprite actors. Keep the two open portals clear in the room pass.
def gate(locked):
    if locked:
        railing(13.96,2,46,2,5.19,183,turn=1,locked=True)
        return (7424,512,23552), (-812,613,-750,721)
    railing(47.96,6,23,2,5.19,124,turn=1)
    return (24832,1536,11776), (556,685,618,793)


def switch():
    c = 49.5,16.5
    lathe("foot",c,[(.29,6),(.33,6.08),(.33,6.37),(.29,6.49),(0,6.5)],"iron",40)
    lathe("switch",c,[(.45*math.sin(t),7.23-.9*math.cos(t))
                      for t in (math.pi*i/32 for i in range(33))],"switch",48)
    ring("strap",(49.5,7.23,16.5),.444,.046,"bronze",(math.pi/2,0,-.21))
    rod("lever",(49.5,7.77,16.65),(49.25,8.35,16.76),.066,"brass")
    rod("knob",(49.19,8.32,16.71),(49.32,8.32,16.85),.19,"blued")
    return (25344,1536,8448), (768,656,814,711)


def outcrop(side):
    # The two silhouettes have different tall stones. Centres below are
    # projected feet in game pixels; undo the isometric projection at y=7.
    if side:
        at,window = (1952,1792,18208), (-791,316,-717,396)
        stones = [(-760,380,.41,3.98),(-744,375,.38,2.4),(-732,372,.29,1.44),
                  (-751,387,.42,1.88),(-773,387,.38,2.3),(-775,391,.22,.84)]
    else:
        at,window = (2304,1792,12032), (-480,184,-410,267)
        stones = [(-454,249,.4,4.02),(-438,247,.37,3.05),(-464,244,.32,2.31),
                  (-454,254,.43,1.62),(-430,255,.42,2.26),(-428,262,.32,1.45)]
    rng = random.Random(248 if side else 249)
    for X,Y,r,h in stones:
        x,z = (Y+105)/24+X/48,(Y+105)/24-X/48
        rings = []
        for i in range(17):
            t = math.pi*i/16
            rho = r*(.025+.96*math.sin(t))*(1+.12*math.cos(t))
            row = []
            for j in range(18):
                b = math.tau*j/18
                q = rho*rng.uniform(.91,1.06)
                row.append((x+q*math.cos(b),7+h*(.48-.51*math.cos(t)),z+q*math.sin(b)))
            rings.append(row)
        sweep("nodule",rings,"lapis")
    return at,window


bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFE9D2",2,angle=math.radians(20))
aim(key,(8,9,4))
for i,(at,k,size) in enumerate(LAMPS):
    light("POINT","lamp",at,"FFB060" if i < warm else "76E5F4",125*k,shadow_soft_size=size)
fill("9CAAB8",.68)
if a.sprite is None:
    bake(a,WINDOW,steps,proxy)
else:
    room = set(scene.objects)
    at,window = {124: lambda: gate(False), 127: switch, 183: lambda: gate(True),
                 248: lambda: outcrop(True), 249: lambda: outcrop(False)}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (124,183) and o.type == "MESH":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a,window,at=at)

# Painter's list: none. Both copies of block 7 use stone_parts.sendell.
