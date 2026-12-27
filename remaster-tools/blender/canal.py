"""Room 17, the Citadel canal. Use --sprite N for the moving pieces below."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, glow, lathe, paint, picture_material, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from sewer_parts import barrel, course, crystals, floor, low_wall, pillar_lamp, spikes, wall
from cave_parts import barred_window, linked, railing, slab, sweep, water

WINDOW = (-1376, 72, 928, 1392)
a = options()
steps, proxy = [], []
tau = math.tau


def picture(name, colour):
    file = "canal_" + name + ".png"
    return picture_material(name, file, .55) if (TEX / file).is_file() else paint(name, colour)


M.update(plate=picture("plate", "204969"), parcel=picture_material("parcel", "carton_mark.png", .8),
         seal=picture("seal", "273039"), enamel=paint("enamel", "08637A", .23, .36, coat=.5),
         tin=paint("tin", "A8A2AE", .31, .75, bump=.45, dirt=.45),
         ruby=paint("ruby", "B91916", .18, .24, coat=.8), bronze=paint("bronze", "4C3839", .36, .65),
         bone=paint("bone", "D8CDAE", .65), cap=paint("cap", "834321", .46, bump=.38),
         card=paint("card", "B88B6A", .83), copper=paint("copper", "A05431", .4, .58),
         luminous=glow("luminous", "A2F4FF", 1.3))


def block(name, x, y, z, w, h, d, mat="bedrock", bevel=.018):
    return box(name, x, y, z, x+w, y+h, z+d, mat, bevel, carve=False)


def oval(name, x, y, z, w, h, d, mat):
    sweep(name, [[(x+w*math.cos(t)*math.cos(u), y+h*math.sin(t), z+d*math.cos(t)*math.sin(u))
                  for u in (tau*j/20 for j in range(20))]
                 for t in ((i-6)*1.565/6 for i in range(13))], mat)


def flight(x, y, z, run, width, turn=0, base=None):
    """High lip at y. Turn 0 descends south, 1 east, 2 north, 3 west."""
    with frame(x, y, z, turn, width, run):
        for i in range(2*run):
            h, b = -.5*(i+1), i*.5
            bottom = h-.82 if base is None else base-y
            steps.append(block("riser", .012, bottom, b, width-.024, h-bottom-.09, .488, "bedrock"))
            steps.append(block("tread", 0, h-.19, b, width, .19, .5, "coping"))
        profile = [(0,0), (run,-run), (run,-run-1), (0,-1)]
        proxy.append(solid("ramp", [(0,h,b) for b,h in profile],
                           [(width,h,b) for b,h in profile], "joint", bevel=0))


def ashlar(x, z, w, d, top):
    """55-58, 134-135, 199-200, 207. Only the exposed edges need individual stones."""
    block("core", x+.04, 0, z+.04, w-.08, top-.05, d-.08, "joint", 0)
    for i in range(w):
        for j in range(d):
            if i not in (0,w-1) and j not in (0,d-1):
                continue
            for y in range(0, top, 2):
                h = min(2, top-y)
                linked(("stone", h, (x+i+z+j+y)%4), x+i, y, z+j,
                       lambda: block("foot", x+i, y, z+j, 1, h, 1, "bedrock", .025))


# 11, 15, 146. A continuous opaque sheet also runs under both bridges.
water(9, 1, 17, 44, 43, 17)
water(8, 1, 30, 1, 3, 17)
water(8, 1, 41, 1, 3, 17)

# 1-4, 16-19, 114-116. Leave the two hatch wells, doors and three drains clear.
for axis,x,z,n,base in (
        ("x",7,16,2,0), ("x",9,15,2,5), ("x",11,16,7,0), ("x",18,16,3,4),
        ("x",21,16,13,0), ("x",34,16,3,4), ("x",37,16,11,0), ("x",47,15,4,0),
        ("x",50,16,4,0), ("z",7,17,16,0), ("x",7,33,2,0), ("z",8,34,3,0),
        ("z",8,37,2,9), ("z",8,39,2,0), ("z",8,41,3,4), ("z",8,44,4,0),
        ("x",5,48,4,0), ("z",5,49,8,0), ("z",5,57,2,8), ("x",4,59,2,0)):
    wall(axis, x, z, base, 13, [2]*(n//2)+[1]*(n%2))
for x,z,y in ((9,16,6),(48,16,2)):
    course("x", x, z, y-1, [2])
for x,y,z in ((7,2,37),(4,4,57)):
    block("threshold", x,y-1,z, 2,1,2,"slate")
    block("recess", x,y,z, .055,6 if y == 4 else 7,2,"joint")
    block("return", x,y,z-1, 1,7 if y == 2 else 4,1,"cave")
    for j in (z,z+1):
        block("sill", x+.06,y-.09,j, 1.92,.09,1,"slate",.008)
course("z",9,36,1,[2,2])
for x in (18,34):
    block("drain",x,1,16,3,3,.08,"weed",0)
    railing(x,1,16.35,3,3,x)
barred_window(8,1,41,3,3,17)

# 141-142. The face is slightly proud of its cast iron backing.
for x,y,z,turn in ((7,8,20,1),(5,7,54,1),(51,6,16,0)):
    with frame(x,y,z,turn,2,1):
        block("plaque", .12,.22,.986, 1.76,2.56,.075,"blued",.026)
        sheet("plate", lambda u,v: (.17+1.66*u,.3+2.4*v,1.065), 1,1,"plate",thick=0)
        for u in (.19,1.81):
            for h in (.34,2.66):
                rod("stud",(u,h,1.06),(u,h,1.085),.027,"edge")

# 99. Gaps in the two spike runs are intentional.
low_wall("x",4,60,0,[1]+[2]*24+[1])
low_wall("z",53,17,0,[2]*21+[1])
for z in (17,19,20,21,22,26,27,28,31,32,35,38,39,40,41,44,45,46,48,49,52,54,55,59):
    linked("teeth",53,3,z,lambda: spikes(53,3,z))
for x in (7,8,9,10,11,13,14,17,19,21,22,23,25,26,27,28,29,30,34,35,38,39,41,42,43,44,45,46,47,49,50,51,53):
    linked("teeth",x,3,60,lambda: spikes(x,3,60))
for x,z in ((22,17),(25,19)):
    linked("teeth",x,2,z,lambda: spikes(x,2,z))

# 92 and 112. Each group is x, top, z, width, depth, repeats along x and z.
for x,y,z,w,d,n,m in (
        (8,6,17,3,3,3,1),(8,6,20,3,3,1,1),(8,2,27,3,3,1,1),
        (21,10,17,3,3,2,1),(22,2,17,4,3,1,1),(31,6,17,3,3,1,1),
        (38,6,17,3,3,2,1),(44,2,17,3,3,3,1),(47,2,20,3,3,2,2),
        (47,2,26,3,3,1,3),(47,2,43,3,3,1,1),(47,2,50,3,3,1,2),
        (6,8,49,3,2,1,1),(11,10,49,4,2,1,1),(6,4,55,3,2,1,1),
        (6,4,57,3,3,1,1),(11,2,57,3,3,3,1),(24,2,57,3,3,2,1),
        (30,2,57,2,3,1,1),(36,2,57,2,3,1,1),(17,8,39,3,3,2,1),
        (23,8,39,2,3,1,1),(17,8,42,2,3,1,1),(17,8,45,2,1,1,1),
        (17,8,46,2,3,1,1),(17,8,49,3,2,2,1),(23,5,49,2,2,1,1),(25,5,49,3,2,2,1)):
    for i in range(n):
        for j in range(m):
            slab(x+i*w,y,z+j*d,w,d,x+z+i+j)
for rect in ((8,17,3,6,5),(11,17,6,3,5),(31,17,3,3,5),(38,17,6,3,5),
             (6,49,3,2,7),(6,55,3,5,3),(17,39,8,3,7),(17,42,2,7,7),
             (17,49,6,2,7),(23,49,8,2,4),(32,45,4,4,5),(31,43,5,2,5),(31,32,5,11,7)):
    ashlar(*rect)

# 73-74, 136-137, 143, 196, 203-206, 209. Bridges are open below their runs.
for flight_data in (
        (8,6,23,4,3,0,1),(8,2,30,1,3),(17,10,17,4,3,3),(27,10,17,4,3,1),
        (22,2,20,1,4),(10,2,36,1,4,1),(6,8,51,4,3,0,1),(9,4,57,2,3,1,1),
        (9,10,49,2,2,3),(15,10,49,2,2,1),(20,2,57,1,3,1),
        (47,2,35,1,3),(47,2,42,1,3,2),(47,2,46,1,3),(47,2,49,1,3,2),(47,2,56,1,3),
        (26,10,39,2,3,0,7),(32,8,43,2,3,0,5),(30,6,45,2,4,3,3),(27,5,48,1,3,2,3)):
    flight(*flight_data)

# 9, 23, 147, 205. Rounded springers under the northern bridge.
def pier(x,y,z,top):
    r = .43
    lathe("pier",(x+.5,z+.5),[(.47,y),(.48,y+.17),(r,y+.32),(r,top-.35),
                               (.47,top-.24),(.48,top),(0,top)],"limestone",32)
    for h in (y+.13,top-.25):
        lathe("cramp",(x+.5,z+.5),[(.46,h),(.48,h+.03),(.48,h+.12),(.45,h+.15)],"forged",32)


for x in (21,26):
    pier(x,1,18,6.2)
    lathe("springer",(x+.5,18.55),[(.42,6),(.48,6.25),(.5,7.4),(.56,8.05),
                                    (.75,8.7),(.82,9),(0,9)],"bedrock",36)
for x in (19,28):
    pier(x,1,19,7.72)
for x in (10,15):
    for z in (49,50):
        pier(x,1,z,8.72)


# 124, 144. Cast drain masks, with jutting jaws, hooked ears and inset teeth.
def mask(x,y,z):
    with frame(x+.5,y,z+.5):
        lathe("socket",(0,0),[(.46,0),(.49,.08),(.48,.22),(.41,.3),(0,.3)],"forged",32)
        oval("skull",0,1.08,0,.57,1.03,.47,"bronze")
        oval("jaw",0,.75,.35,.48,.48,.205,"iron")
        for s in (-1,1):
            sweep("ear", [[(s*u+r*math.cos(t),h,b+r*math.sin(t))
                           for t in (tau*k/12 for k in range(12))]
                          for u,h,b,r in ((.41,1.16,0,.19),(.5,1.72,-.03,.15),
                                          (.56,2.13,-.09,.1),(.62,2.94,-.19,.006))],"bronze")
            oval("brow",s*.235,1.61,.32,.205,.29,.16,"forged")
            oval("eye",s*.235,1.58,.45,.112,.156,.072,"bone")
            oval("pupil",s*.235,1.57,.514,.035,.086,.029,"iron")
        oval("snout",0,1.2,.475,.13,.15,.11,"bronze")
        for i in range(-2,3):
            u,h,b = i*.157,1.08-.1*abs(i),.55-.6*(i*.157)**2
            tri = [(u-.071,h),(u+.071,h),(u+.016,h-.45)]
            solid("fang",[(p,q,b-.06) for p,q in tri],[(p,q,b+.01) for p,q in tri],
                  "bone",bevel=.005,carve=False)


for x,y,z,top in ((8,6,17,12),(47,2,17,9),(50,2,17,9),(4,3,60,9),(5,3,60,9),
                  (21,1,19,3),(26,1,19,3)):
    pier(x,y,z,top)
    linked("mask",x,top,z,lambda: mask(x,top,z))

# 24, 85, 86, 90.
oval("cranium",22.42,2.59,19.5,.25,.44,.255,"bone")
block("jaw",22.28,2,19.57,.32,.34,.19,"bone",.04)
for x in (22.34,22.53):
    oval("socket",x,2.57,19.73,.074,.12,.046,"iron")
for i in range(4):
    block("tooth",22.31+i*.068,2.03,19.74,.06,.12,.045,"cream",.005)
crystals(33,1,28,True,17)
crystals(46,1,32,seed=90)
with frame(15,1,20,1,1,3):
    crystals(0,0,.36,True,86)
    crystals(0,0,1.85,seed=87)

# Tunnel. The south and east faces meet at the open mouth for sprite 168.
block("tunnel",19,8,48,4,3,1,"cave")
block("tunnel",23,4,48,3,7,1,"cave")
block("tunnel",25,8,42,1,3,3,"cave")
block("tunnel",23,4,45,3,6,1,"cave")
block("lintel",25,10,45,1,1,3,"cave")
block("tunnel floor",24,3,46,2,1,2,"slate")
for z in (46,47):
    block("passage",23.94,4,z,.06,6,1,"joint",0)
for z in (42,48):
    course("x",19,z,11,[1,2,2,2])
for x in (19,25):
    course("z",x,43,11,[2,2,1])

# 13, 139, 140, 216. Mitred corners of the square stair round the shaft.
for i in (0,1):
    lo, hi, h = 19+i,26-i,12+i
    for j in (0,1):
        inset = j*.5
        p,q = lo+inset,hi-inset
        for turn in range(4):
            with frame(p,h,42+i+inset,turn,q-p,q-p):
                outline = [(0,0),(q-p,0),(q-p-.5,.5),(.5,.5)]
                solid("mitre",[(u,-i,v) for u,v in outline],[(u,.5+j*.5,v) for u,v in outline],
                      "coping",bevel=.018,carve=False)

# 5, 14, 61-65, 201, 213. Staggered setts with worn margins.
block("island",25,1,32,6,6,13,"cave")
block("terrace",25,7,32,6,2,7,"cave")
block("cheek",25,7,39,1,2,3,"bedrock")
block("quay",26,1,45,5,2,4,"cave")
block("landing",26,3,45,4,1,3,"worn")
block("corner",30,3,48,1,2,1,"coping")
block("lamp foot",26,3,48,1,1,1,"bedrock")
block("stair cheek",31,5,43,1,2,2,"cave")
block("stair cheek",35,5,43,1,2,2,"cave")
floor(26,10,33,4,5,[(26,33,30,33.5),(26,33.5,26.5,37.5),
                    (29.5,33.5,30,37.5),(26,37.5,30,38)])
floor(31,8,33,4,9,[(31,33,35,33.5),(34.5,33.5,35,41.5),(31,41.5,35,42)])
floor(29,8,39,2,5,[(29,39,29.5,41),(29,43.5,31,44)])
floor(26,8,41,3,3,[(26,41,29,41.5),(26,41.5,26.5,43.5),(26,43.5,29,44)])
floor(32,6,45,3,3,[(32,45,35,46),(32,46,33,48),(34.5,46,35,48),(33,47.5,34.5,48)])
for axis,x,y,z,lengths in (
        ("x",25,9,32,[2,2,2]),("z",25,9,33,[2,2,2,2,1]),("z",30,9,33,[2,1,2]),
        ("x",26,9,38,[1,2,2]),("x",31,7,32,[2,2,1]),("z",35,7,33,[2,2,2,2,1]),
        ("x",31,7,42,[1,2,2]),("z",31,7,43,[1]),("z",35,7,43,[1,1]),
        ("x",26,7,44,[2,2,1]),("z",35,5,45,[2,2]),("x",32,5,48,[1,1,1])):
    course(axis,x,z,y,lengths)
for x,z in ((27,32),(33,32)):
    y = 10.003 if x == 27 else 8.003
    for p,q in (((.78,0),(1.05,.42)),((1.05,.42),(.91,.67)),((.91,.67),(1.19,1)),((1.05,.42),(1.42,.3))):
        rod("crack",(x+p[0],y,z+p[1]),(x+q[0],y,z+q[1]),.011,"joint")

# 8, 10, 25, 27-30, 122.
for x,y,z in ((25,10,32),(30,10,32),(25,10,41),(26,4,45),(26,4,48)):
    count = len(LAMPS)
    linked("lamp",x,y,z,lambda: pillar_lamp(x,y,z))
    if len(LAMPS) == count:
        LAMPS.append(((x+.5,y+6.22,z+.5),.32,.39))
for z in (32,44):
    pier(35,8,z,13)
    linked("teeth",35,13,z,lambda: spikes(35,13,z))
for x,y,z in ((44,2,17),(26,8,43)):
    linked("barrel",x,y,z,lambda: barrel(x,y,z))
railing(26,10,32,4,5,25)
railing(25,10,33,8,5,28,turn=1)
railing(22,8,49,2,5,29,turn=1)

# 195, 210. Broken pale stones around the wet cross, with spilled red beads.
block("well",28,10,33,2,.87,2,"slate")
block("water",28.04,10.85,33.04,1.92,.08,1.92,"shallows")
for i in range(2):
    for j in range(2):
        with frame(28,10,33,2*i+j,2,2):
            outline = [(0,0),(.99,0),(.975,.67),(.84,.72),(.69,.96),(0,.99)]
            solid("kerb",[(u,0,v) for u,v in outline],[(u,1,v) for u,v in outline],
                  "worn",bevel=.021,carve=False)
for x,y,z,r in ((28.39,11,34.54,.135),(29.74,11,33.65,.158),(28.7,10,35.6,.139),(29.38,10,35.46,.079)):
    oval("bead",x,y+r,z,r,1.36*r,r,"ruby")
sweep("shard",[[(x+r*math.cos(t),y+2*r*math.sin(t),z) for t in (k*tau/12 for k in range(12))]
               for x,y,z,r in ((28.63,11.06,34.89,.018),(28.74,11.22,34.63,.105),
                               (28.72,11.25,34.47,.125),(28.56,11.13,34.38,.06))],"tin")

# 211. Rolled rims and recessed end of a fallen drum.
for x,r,w,mat in ((29.22,.47,1.56,"tin"),(29.21,.49,.07,"edge"),(30.72,.49,.07,"edge"),
                  (30.78,.42,.015,"blued")):
    rod("drum",(x,8.98,39.5),(x+w,8.98,39.5),r,mat)
# 212. Only the socket remains when the plunger moves.
block("socket",31,7,44,1,.65,1,"coping")
lathe("switch",(31.5,44.5),[(.4,7.63),(.41,7.84),(.36,7.92),(0,7.92)],"paste",32)
block("switch",31.04,7.9,44.04,.92,.1,.92,"enamel")
lathe("button",(31.5,44.5),[(.29,8),(.28,8.035),(0,8.035)],"brass",32)

# Sprite actors. Coordinates are those of the first occurrence, in world units.
def grate():
    for i in range(11):
        u = -.95+i*.19
        block("flat",10+u-.038,6,15.92,.076,.24,1.98,"forged",.008)
        block("crossbar",9.01,6.11,16.91+u-.038,1.98,.19,.076,"blued",.008)
    for x in (9.04,10.96):
        for z in (15.95,17.87):
            lathe("bolt",(x,z),[(.045,6.29),(.043,6.33),(0,6.35)],"edge",8)
    return (5104,1536,8656), (-217,200,-113,260)


def mushrooms(number):
    at,window,group = {
        179: ((12618,512,8992),(158,458,182,483),[(0,0,1)]),
        177: ((19312,512,30320),(-531,1114,-501,1142),[(.02,-.1,1),(-.07,.2,.7)]),
        178: ((24704,512,27904),(-169,1178,-137,1218),
              [(-.22,-.31,1),(.04,.04,.96),(.08,.47,.68)])}[number]
    for dx,dz,s in group:
        c = at[0]/512+dx,at[2]/512+dz
        for mat,profile in (("bone",[(.102,0),(.11,.08),(.072,.24),(.078,.48),(.18,.58)]),
                            ("cap",[(0,.48),(.18,.5),(.23,.57),(.214,.69),(.157,.84),(.08,.91),(0,.93)])):
            lathe("mushroom",c,[(r*s,2+h*s) for r,h in profile],mat,24)
    return at,window


def sliding_stone():
    block("shutter",25.76,4,45.94,.166,6.69,1.98,"cave",.026)
    return (13266,1008,24480), (-535,696,-475,832)


def plunger():
    block("base",31.05,8,44.05,.9,.09,.9,"enamel",.012)
    lathe("seat",(31.5,44.5),[(.33,8.08),(.35,8.22),(.29,8.35),(0,8.35)],"paste",32)
    lathe("tip",(31.5,44.5),[(.28,8.35),(.26,8.45),(0,9.12)],"gold",32)
    for i in range(4):
        with frame(31,8,44,i):
            block("lug",.39,.09,.12,.22,.33,.15,"tin",.015)
    return (16128,2048,22784), (-338,771,-286,807)


def door():
    with frame(8.66,2.035,37.18,1,1.46,.13):
        block("leaf",0,0,0,1.46,7.92,.105,"door")
        for i in range(5):
            block("oak",.292*i+.004,.018,.1,.284,7.88,.035,"stave",.006)
        for h in (.28,1.9,3.55,5.2,6.85,7.67):
            block("strap",.012,h-.089,.13,1.436,.178,.043,"forged",.009)
            for i in range(7):
                u = .09+.213*i
                rod("rivet",(u,h,.171),(u,h,.192),.028,"edge")
        block("lock",.89,3.89,.14,.42,1.13,.052,"iron")
        rod("hub",(1.1,4.7,.18),(1.1,4.7,.28),.083,"tin")
        rod("lever",(1.1,4.7,.28),(.86,4.53,.28),.036,"edge")
        rod("keyhole",(1.1,4.22,.19),(1.1,4.22,.21),.056,"brass")
    return (4448,512,19008), (-723,397,-677,541)


def gate():
    railing(4.94,4,57.095,1.88,5.21,124,turn=1)
    return (2816,1024,29216), (-1294,608,-1232,716)


def buoy():
    c = 31.42,59.42
    lathe("pedestal",c,[(.34,2),(.35,2.1),(.33,2.54),(.29,2.61),(0,2.61)],"blued",36)
    oval("float",c[0],3.54,c[1],.51,1.02,.51,"copper")
    # Patinated hemisphere and the dark strap around the float.
    for start,end,r,mat in ((.25,math.pi+.25,.514,"damp"),(.13,.38,.525,"iron"),
                            (math.pi+.13,math.pi+.38,.525,"iron")):
        def skin(u,v):
            t,h = start+u*(end-start),(v-.5)*3.13
            return c[0]+r*math.cos(h)*math.cos(t),3.54+2*r*math.sin(h),c[1]+r*math.cos(h)*math.sin(t)
        sheet("skin",skin,24,24,mat,thick=0)
    rod("stem",(31.42,4.46,59.42),(31.6,5.21,59.29),.055,"blued")
    rod("grip",(31.34,5.21,59.29),(31.86,5.21,59.29),.054,"copper")
    return (16064,512,30448), (-695,1005,-649,1069)


def carton():
    with frame(22.8,2,18):
        block("carton",0,0,0,1,1.98,1,"card",.009)
        block("tape",.443,1.98,0,.114,.012,1,"cream",.002)
        for w,d in ((.54,.15),(.15,.54)):
            block("cross",.43-w/2,1.994,.55-d/2,w,.01,d,"ruby",.002)
        sheet("mark",lambda u,v:(1.004,.07+1.85*v,.97-.94*u),1,1,"parcel",thick=0)
        for i in range(3):
            u = .055+i*.228
            block("label",u,.08,1,.195,.38,.008,"iron",.002)
            for j in range(2):
                block("ink",u+.046+j*.075,.15,1.009,.025,.22,.005,"cream",0)
    return (11920,512,9472), (87,426,144,488)


def seal():
    block("pad",21.01,13.55,44.01,2.98,.46,2.98,"forged",.027)
    block("inlay",21.07,14.0,44.07,2.86,.06,2.86,"edge",.01)
    sheet("seal",lambda u,v:(21.12+2.76*u,14.065,46.88-2.76*v),1,1,"seal",thick=0)
    if not (TEX / "canal_seal.png").is_file():
        for s in (-1,1):
            def scroll(u,v):
                t = u*math.pi*1.52
                r = 1.25-.77*u-.24*v
                return 22.5+s*r*math.cos(t),14.07,45.5+s*r*math.sin(t)
            sheet("scroll",scroll,56,2,"luminous",thick=0)
    return (11548,3471,23288), (-626,566,-474,654)


bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFE9D2",2.0,angle=math.radians(20))
aim(key,(8,9,4))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"76E5F4",125*k,shadow_soft_size=size)
fill("9CAAB8",.68)
if a.sprite is None:
    bake(a,WINDOW,steps,proxy)
else:
    room = set(scene.objects)
    at,window = {108: carton, 124: gate, 128: buoy, 129: grate, 162: plunger, 168: sliding_stone,
                 177: lambda: mushrooms(177), 178: lambda: mushrooms(178), 179: lambda: mushrooms(179),
                 190: seal, 415: door}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (124,129,168,415) and o.type == "MESH":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a,window,at=at)

# canal_plate.png and canal_seal.png come from pictures.py.
