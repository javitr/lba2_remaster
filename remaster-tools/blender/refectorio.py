"""Room 27, the refectory. Bake the room and sprites 133-137 and 183 separately."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, glow, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from stone_parts import sendell
from sewer_parts import barrel, course, pillar_lamp, spikes, stone
import cave_parts
from cave_parts import crag_material, linked, railing, rock_wall, slab, sweep, worn_floor

cave_parts.FOLD[0] = cave_parts.soft_fold
WINDOW = (-32, -64, 1504, 1280)
a = options()
steps, proxy = [], []
M.update(
    cave=stone("grotto walls", "2F2F2C", "605E58", "908D84", .14),
    coping=stone("grotto coping", "444344", "757271", "A4A2A0", .042),
    bedrock=stone("grotto bedrock", "373637", "64615F", "93918F", .066),
    slate=stone("grotto flags", "383935", "5B5B56", "83837C", .028),
    flag_light=stone("light flags", "52504A", "807F77", "999B91", .024),
    flag_dark=stone("dark flags", "383631", "595952", "797970", .024),
    seal=paint("seal", "414047", .4, .55),
    honey=paint("honey", "DA9958", .46, bump=.17, coat=.18),
    fang=paint("fang", "EEEDE3", .38, .08),
    bronze=paint("bronze", "57474A", .35, .63, bump=.42),
    cherry=wood("cherry", "250E0C", "65201A", "983B23"),
    oak=wood("refectory oak", "2A1A0E", "4E3119", "70492A"),
    linen=paint("linen", "870609", .82, bump=.48),
    pottery=paint("pottery", "E7B181", .31, coat=.4),
    bottle=paint("bottle", "588993", .21, coat=.7),
    mint=paint("mint", "D4DB91", .46, coat=.15),
    glass=glow("glass", "1FB083", .85),
    jade_glass=glow("jade glass", "187A62", .7),
    felt=paint("felt", "0C2A2C", .62, bump=.2),
    fur=paint("fur", "EFEAE4", .8, bump=.3),
    garnet=paint("garnet", "3A0A10", .2, .1, coat=.6),
    boss=paint("boss", "2A6F8E", .3, .35, coat=.55),
    crag=crag_material(("282A2B", "505251", "70726F", "8D8F8B"), "1C1C1B"),
    stave=stone("stave", "3A2618", "6A4A32", "8A664A", .01),
    damp=stone("grotto damp", "28474F", "4C7680", "8FAAAF", .022),
    worn=stone("grotto floor", "3F4240", "686B66", "8A8C86", .032),
    lead=paint("lead", "211F28", .38, .56),
    midnight=paint("midnight", "082E31", .32, .19, coat=.55),
    lining=paint("lining", "37454A", .73, bump=.45),
    gilt=paint("gilt", "FFCF78", .29, .52, bump=.14, coat=.25),
    silver=paint("silver", "DCF3EE", .27, .57, bump=.13),
    sea=paint("sea", "6CCFD8", .24, .38, coat=.5),
    pewter=paint("pewter", "77716F", .37, .62))
M["lesson"] = (picture_material("lesson", "refectorio_lesson.png", .86)
               if (TEX / "refectorio_lesson.png").is_file() else paint("lesson", "181417", .86))


def masonry(x, y, z, end, top, far, mat="cave"):
    box("masonry", x,y,z, end,top,far, mat, .018, carve=False)


# 1-4, 18, 19, 114, 116. Two open doors with dark stone thresholds.
masonry(21,9,2,22,21,9)
masonry(21,9,12,22,21,19)
masonry(21,20,9,22,21,12)
masonry(63,1,2,64,5,43)
course("z",63,3,5,[2]*20)
for x in (56,60):
    masonry(x,2,42,x+1,10,43)
course("x",56,42,10,[1,2,2])
for x in range(56,61):
    masonry(x,0,42,x+1,2,43,"bedrock")
for z in range(9,12):
    masonry(21,10,z,22,12,z+1,"bedrock")
    masonry(21,11.91,z,22,12.01,z+1,"joint")
for x in range(57,60):
    masonry(x,1.91,42,x+1,2.01,43,"joint")

# 9, 23, 92, 149. Bell capitals and the heavy, projecting tiled cornice.
for z in (8,12):
    c = 22.5,z+.5
    lathe("shaft",c,[(.49,12),(.5,12.12),(.47,12.26),(.477,17.92),(.5,18)],"cave",48)
    lathe("collar",c,[(.48,17.84),(.52,17.94),(.51,18.08),(.47,18.13)],"forged",48)
    lathe("bell",c,smooth_profile([(.47,18),(.56,18.34),(.68,19.5),(.74,20.05)],4),"bedrock",48)
    solid("capital",[(22,19.7,z),(23,19.7,z),(23,19.7,z+1),(22,19.7,z+1)],
          [(22,21,z-1),(23,21,z-1),(23,21,z+2),(22,21,z+2)],"bedrock",bevel=.035)
for z in (3,7,11,15):
    slab(20,22,z,3 if z in (7,11) else 2,3,z)
for z in (2,6,10,14,18):
    for x in range(21 if z in (2,18) else 20,23 if z == 10 else 22):
        slab(x,22,z,1,1,z,.19)


# 173. Deep reveals cut around pointed heads. Small roundels form dark
# rosettes between the larger, translucent-looking discs of bottle glass.
def lancet(x):
    def arch(t):
        return x+1+.99*math.sin(t), 17.68+2.25*math.cos(t)-.27*abs(math.sin(2*t))
    curve = [arch(math.pi*(i/32-.5)) for i in range(33)]
    for p,q in zip(curve,curve[1:]):
        cap = [p,q,(q[0],20),(p[0],20)]
        solid("arch",[(u,h,2) for u,h in cap],[(u,h,3) for u,h in cap],"cave",bevel=0)
        rod("leading",(*p,2.81),(*q,2.81),.027,"lead")
    box("glass bed",x,11,2.70,x+2,20,2.77,"lead",0)
    box("sill",x,10,2,x+2,11,3.015,"coping",.025,carve=False)
    # Flowers of dark red glass stand in columns; green discs fill the gaps.
    def disc(name,u,h,r,mat,deep=2.808):
        if abs(u-x-1)+r < .97 and 11+2*r < h < 19.9-2*r-1.9*abs(u-x-1)**2.2:
            rod(name,(u,h,2.77),(u,h,deep),r,mat)
    for i in range(-1,3):
        for j in range(-1,10):
            u,h = x+.52+.9*i,11.5+2.08*j+1.04*(i%2)
            disc("bullseye",u+.6,h,.235,"glass")
            disc("bullseye",u+.3,h+1.04,.235,"jade_glass" if j%2 else "glass")
            disc("eye",u,h,.10,"garnet")
            for k in range(6):
                t = k*math.pi/3+math.pi/6
                disc("petal",u+.215*math.cos(t),h+.43*math.sin(t),.094,"garnet")
                t += math.pi/6
                disc("bead",u+.165*math.cos(t),h+.33*math.sin(t),.032,"glass",2.8)
                disc("bead",u+.29*math.cos(t),h+.58*math.sin(t),.036,"jade_glass",2.8)
    lamp = light("AREA","window_light",(x+1,15.3,3.12),"68DFC8",19,
                 size=1.8,size_y=4.1,shape="RECTANGLE")
    aim(lamp,(x+1,10,8))
    lamp.visible_camera = False


masonry(22,9,2,46,10,3)
masonry(46,5,2,64,10,3)
for start,end in ((22,29),(31,34),(36,39),(41,44),(46,49),(51,54),(56,59),(61,64)):
    masonry(start,10,2,end,20,3)
for x in range(29,60,5):
    lancet(x)
course("x",22,2,20,[1,2,2,2,1]+[2,2,1]*6+[2,2])
for x in (49,59):
    sendell(x,6,3)

# 175. The tray and chalk are separate from the painted writing.
box("slate frame",23.25,13.38,3,26.77,18.16,3.11,"iron",.026)
sheet("lesson",lambda u,v:(23.31+3.4*u,13.48+4.58*v,3.118),1,1,"lesson",thick=0)
box("tray",23.21,13.28,3,26.8,13.45,3.32,"oak",.022)
for x,w in ((25,.22),(25.41,.34)):
    rod("chalk",(x,13.51,3.19),(x+w,13.51,3.21),.032,"cream")


# 5, 6, 16, 17, 92, 111, 112. Platforms, alternating flags and bare rock.
masonry(22,9,3,28,11,18)
masonry(28,10,6,31,11,15)
for x in (22,25,28):
    for z in range(3 if x<28 else 6,18 if x<28 else 15,3):
        slab(x,12,z,3,3,x+z)
slab(28,13,9,3,3,27)
ring("roundel",(23.5,12.01,10.5),1.25,.022,"joint")
points = [(23.5+r*math.sin(i*math.pi/5),12.015,10.5-r*math.cos(i*math.pi/5))
          for i in range(10) for r in [.86 if i%2 == 0 else .38]]
for p,q in zip(points,points[1:]+points[:1]):
    rod("inlay",p,q,.023,"joint")
for x,z in ((28,5),(28,15),(31,8),(31,12)):
    slab(x,11,z,1,1,x,.18)
masonry(28,9,3,46,9.91,7)
masonry(28,9,7,41,9.91,8)
masonry(39,6,7,41,9,8)      # under the landing, behind the steps
masonry(45,9,7,46,10,8)
masonry(28,9,8,39,9.91,18)
masonry(39,9,13,41,9.91,18)
for z in range(3,18):
    for x in range(28,46 if z < 8 else 39 if z < 13 else 42):
        if (x<31 and 6<=z<15) or (31<=x<34 and 9<=z<12) or (z==7 and x>=41) or (z>=13 and x==41):
            continue
        box("checker",x,9.9,z,x+1,10,z+1,"flag_dark" if (x+z)%2 else "flag_light",.008,carve=False)
for x in range(41,45):
    slab(x,10,7,1,1,x)
for z in range(13,18):
    slab(41,10,z,1,1,z)
    masonry(41,7,z,42,9,z+1,"bedrock")
for x in range(41,45):
    masonry(x,7,7,x+1,9,8,"bedrock")

for x,z,end,far in ((47,11,50,16),(60,11,63,16),(47,16,63,35),
                    (52,35,63,39),(47,39,63,42)):
    masonry(x,1,z,end,2,far,"worn")
masonry(50,1,11,60,1.98,16,"worn")
masonry(47,1,35,52,1.98,39,"worn")
masonry(47,2,3,63,4,10)
for x in range(47,63):
    masonry(x,2,10,x+1,4,11,"bedrock")
for x in range(47,63,2):
    for z in range(3,11,2):
        if not (53<=x<57 and z<7):
            slab(x,5,z,2,2,x+z)
masonry(53,4,3,57,5,6)
masonry(53,4,6,57,4.98,7)
slab(53,6,3,4,3,53)
for x in (53,55):
    slab(x,5,11,2,2,x)
masonry(53,2,11,57,4,13)


# 13, 73, 74, 137, 139, 140. Each half tread has a matching continuous
# slope for the depth pass. The side flights meet the front along mitres.
def flight(x,y,z,width,run,turn=0,returns=False,inset=0):
    with frame(x,y,z,turn,width,run):
        def edge(d):
            return (-d,width+d) if returns else (0,width)
        for i in range(2*run):
            b = i*.5
            l,r = edge(b+.5)
            h = -b-.5
            bottom = -run-.12
            back = b
            if inset:       # 13, 139: every other tread stops short of both ends
                l,r,back = (l+inset,r-inset,b) if i%2 == 0 else (l,r,b-.5)
            steps.append(box("tread",l,bottom,back,r,h,b+.5,"coping",.018,carve=False))
            if returns:
                for u in (l,r-.5):
                    steps.append(box("return",u,bottom,-2,u+.5,h,b,"coping",.018,carve=False))
        def ramp(vertices):
            proxy.append(solid("slope",vertices,[(u,h-1,v) for u,h,v in vertices],"joint",bevel=0))
        left,right = edge(run)
        ramp([(0,0,0),(width,0,0),(right,-run,run),(left,-run,run)])
        if returns:
            for u,v in ((0,left),(width,right)):
                ramp([(u,0,-2),(u,0,0),(v,-run,run),(v,-run,-2)])


flight(39,10,8,5,3,1)
flight(47,7,35,4,5,1)
flight(31,13,9,3,3,1,inset=.5)
flight(27,13,9,3,1,3)
flight(53,5,13,4,3,returns=True)
flight(53,6,6,4,1)
masonry(39,6,8,42,6.98,13)

# 14, 61-63, 65-66. Broken brick path on the gallery.
rows = {8:(43,46), **{z:(43,46) for z in range(9,18)},
        18:(44,46),19:(44,46),20:(43.5,46),21:(44,46),22:(44,46),
        23:(44,45),24:(43,46),25:(43,46),26:(43.5,46),27:(44,46),
        28:(44,46),29:(43.5,44.5),30:(43,46)}
worn_floor(42,7,8,4,33,rows,27)
masonry(46,2,3,47,6,41)
course("z",46,3,6,[2]*19)
for x in range(41,47):
    for y in (2,4):
        masonry(x,y,41,x+1,y+2,42,"bedrock")
course("x",41,41,6,[2,2,2])

# 33, 39, 42-44, 47, 51, 53-54, 164-165, 172. Folded rubble banks.
for axis,x,y,z,n,h,w in (
        ("x",22,9,18,6,3,1), ("x",28,9,18,14,1.3,1),
        ("x",46,0,42,10,3,1), ("x",61,0,42,2,3,1),
        ("z",42,7,18,22,6,1), ("x",41,7,40,2,6,1),
        ("z",46,7,3,7,6,1), ("x",45,7,7,1,6,1),
        ("z",47,5,3,2,6,2), ("z",47,5,8,2,6,2),
        ("z",47,5,7,1,6,2), ("z",47,2,39,2,6,2),
        ("z",48,2,40,2,6,2), ("x",47,2,41,1,6,1)):
    rock_wall(axis,x,y,z,n,h,27*x+z,width=w)

# 26, 27, 29, 99, 122, 167, 168. The locked span at z=36 is an actor.
for x in (42,43,44):
    spikes(x,10,7)
for z in range(14,18):
    spikes(41,10,z)
for z,n in ((10,10),(21,14),(39,2)):
    railing(46,7,z,n,4.7 if z==39 else 2.95,z,turn=1)
railing(42,7,41,4,4.86,26)
railing(61,3,42,2,4.85,27)
railing(46,3,42,10,2.95,168)
for x,z in ((46,20),(41,41),(46,41)):
    top = 12 if z==20 else 13
    lathe("post",(x+.5,z+.5),[(.46,7),(.48,7.14),(.455,7.26),(.46,top-.22),
                              (.49,top-.12),(.48,top),(0,top)],"cave",40)
spikes(46,12,20)
barrel(43,10,3)


# Variants of gruta.py's iron standards and drain heads. Room scripts bake
# on import, so the two tall gate posts use just the heads here.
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


def gargoyle(x,y,z):
    """124. Horned bronze head with the toothed grin of the drain post."""
    c = x+.5,z+.5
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


for x in (41,46):
    gargoyle(x,10.82,41)
for x,y,z in ((51,5,5),(58,5,5),(41,10,7),(41,10,13)):
    standard(x,y,z)


# 94, 101. Through-tenons, pegged trestles, rounded seat rails.
def bench(x,y,z):
    for i in range(3):
        u = x+.1+.27*i
        box("seat",u,y+1.53,z+.005,u+.263,y+1.94,z+2.995,"oak",.075,1,carve=False)
    for v in (z+.42,z+2.58):
        box("cleat",x+.09,y+1.31,v-.12,x+.93,y+1.6,v+.12,"oak",.032)
        for u in (x+.22,x+.78):
            box("leg",u-.07,y,v-.19,u+.07,y+1.41,v+.19,"oak",.018,2)
            rod("peg",(u-.09,y+.97,v),(u+.09,y+.97,v),.048,"stave")


for x in (22,34,36,38):
    for z in (4,14):
        y = 12 if x==22 else 10
        linked("bench",x,y,z,lambda: bench(x,y,z))


def table(x,z,n):
    for i in range(4):
        v = z+.018+i*.49
        box("board",x+.012,4.76,v,x+n-.012,5,v+.478,"oak",.025,0)
    for j in range(1,n,2):
        u = x+j
        box("batten",u-.13,4.54,z+.15,u+.13,4.79,z+1.85,"oak",.022)
        box("stretcher",u-.065,2.84,z+.32,u+.065,3.05,z+1.68,"door",.016)
        for v in (z+.31,z+1.69):
            box("leg",u-.17,2,v-.084,u+.17,4.66,v+.084,"oak",.022,2)
            for h in (2.94,4.39):
                rod("peg",(u,h,v-.098),(u,h,v+.098),.039,"stave")
            for s in (-1,1):
                rod("brace",(u,3.99,v),(u+s*.45,4.77,v),.058,"oak")


for z in (19,23,27,31):
    outer = z in (19,31)
    table(47,z,4 if outer else 8)
    table(53 if outer else 57,z,10 if outer else 6)


# 102-110, 118-119, 123, 169. The alchemists' place settings.
def setting(kind,x,z):
    c = x+.5,z+.5
    def turn(name,profile,mat,dx=0,dz=0):
        lathe(name,(c[0]+dx,c[1]+dz),[(r,5+h) for r,h in smooth_profile(profile,3)],mat,32)

    def dish(r,h=0,mat="pottery",dx=0,dz=0):
        turn("dish",[(0,h),(.49*r,h),(.53*r,h+.05),(.95*r,h+.22),(r,h+.28),
                     (.93*r,h+.31),(.59*r,h+.145),(0,h+.1)],mat,dx,dz)

    if kind in (108,109,118,119):
        if kind == 118:
            dish(.52,mat="bottle")
            dish(.42,.14)
            dish(.36,.3)
        else:
            dish(.52 if kind==109 else .42)
            if kind==119:
                turn("powder",[(0,.11),(.32,.18),(.22,.38),(.08,.58),(0,.62)],"blued")
    elif kind in (105,106,107):
        body = {105:[(.235,0),(.25,.13),(.25,1.22),(.19,1.35),(.088,1.43)],
                106:[(.34,0),(.35,.09),(.22,.56),(.11,.87),(.096,1.02)],
                107:[(.16,0),(.27,.22),(.26,.65),(.11,.84),(.09,.95)]}[kind]
        h = body[-1][1]
        turn("flask",[(0,0)]+body+[(.095,h+.23),(.14,h+.27),(.14,h+.36),
                                  (.078,h+.38),(.06,h+.24),(0,h+.19)],"bottle")
        turn("cork",[(.064,h+.29),(.076,h+.47),(0,h+.48)],"stave")
        if kind==105:
            sheet("label",lambda u,v:(c[0]+.255*math.sin(1.95*u-.79),5.31+.55*v,
                                       c[1]+.255*math.cos(1.95*u-.79)),14,2,"cream",thick=.004)
    elif kind==104:
        turn("mortar",[(0,0),(.21,.02),(.15,.16),(.15,.35),(.31,.67),(.34,.84),
                       (.27,.86),(.2,.6),(0,.51)],"pottery")
        rod("pestle",(x+.49,5.55,z+.5),(x+.84,6.29,z+.39),.082,"oak")
    elif kind==103:
        turn("beaker",[(0,0),(.29,.01),(.32,.23),(.22,.88),(.27,1.23),
                       (.32,1.31),(.26,1.36),(.18,1.1),(0,.84)],"pottery")
        for i in (-1,0,1):
            rod("tool",(x+.5,5.88,z+.5),(x+.5+.22*i,7.54-.37*abs(i),z+.42-.08*i),.032,"iron")
    elif kind==110:
        turn("mill",[(0,0),(.31,.02),(.28,.2),(.26,.94),(.3,1.05),(.18,1.16)],"oak")
        for h in (.18,.83,1.05):
            ring("band",(c[0],5+h,c[1]),.283,.029,"brass")
        turn("hopper",[(0,1.08),(.24,1.25),(.42,1.63),(.41,2.01),(.18,2.34),
                       (.15,2.49),(.24,2.6),(.2,2.67),(0,2.66)],"pewter")
        rod("handle",(x+.5,5.38,z+.7),(x+.34,5.37,z+1.09),.056,"door")
    elif kind==102:
        turn("balance",[(0,0),(.2,.03),(.08,.19),(.04,.63),(0,.68)],"iron")
        rod("beam",(x+.37,5.5,z+.84),(x+.63,5.67,z+.16),.026,"brass")
        for s in (-1,1):
            dish(.32,.38-.085*s,"pottery",-.13*s,.34*s)
        turn("powder",[(0,.59),(.26,.67),(0,1.05)],"bottle",.13,-.34)
        for u in (-.11,0,.11):
            turn("weight",[(.055,.44),(.064,.56),(0,.61)],"pewter",-.13+u,.34)
    else:
        dish(.49,mat="midnight")
        h = 2.12 if kind==123 else 1.08
        turn("wax",[(0,.1),(.2,.12),(.16,.27),(.15,h-.12),(.175,h),(.1,h+.015),(0,h-.06)],"mint")
        rod("wick",(c[0],5+h-.07,c[1]),(c[0]+.016,5+h+.14,c[1]),.016,"iron")
        LAMPS.append(((c[0],5+h+.23,c[1]),.045,.09))


for kind,places in {
        102: [(52,28)],
        103: [(61,20), (54,24)],
        104: [(57,20), (49,24), (48,28), (58,32)],
        105: [(53,24), (56,32)],
        106: [(49,20), (50,28), (48,32)],
        107: [(49,32), (60,32)],
        108: [(58,28), (50,32)],
        109: [(59,28)],
        110: [(61,24), (54,28)],
        118: [(48,20), (50,24), (60,24)],
        119: [(56,20), (52,24), (60,28)],
        123: [(54,20)],
        169: [(61,28), (54,32)],
}.items():
    for x,z in places:
        setting(kind,x,z)


# 176. A scarlet cloth with folded corners, ink pot, saucer and quill.
for x in (29.32,30.68):
    for z in (7.32,8.68):
        lathe("foot",(x,z),[(0,12),(.115,12),(.146,12.14),(.091,12.31),
                             (.104,13.95),(.155,14.08),(.15,14.25)],"oak",24)
with frame(0,.4,0):
    for z in (7.32,8.68):
        box("apron",29.31,13.04,z-.07,30.69,13.72,z+.07,"oak",.025)
    box("desk",29.16,13.58,7.16,30.84,13.96,8.84,"oak",.035)
    box("cloth",29.15,13.93,7.15,30.85,14.01,8.85,"linen",.022,carve=False)
    for side in range(4):
        def skirt(u,v):
            b = 2*u-1
            fold = b**8
            dx = b*(.85+.049*v*fold)
            dz = .85+v*(.018+.056*fold*math.sin(48*u)+.009*math.sin(19*u))
            for _ in range(side):
                dx,dz = -dz,dx
            return 30+dx,14-v*(.88+.32*fold+.028*math.sin(11*u)),8+dz
        sheet("hem",skirt,64,8,"linen",thick=.018)
    # The conjuror's hat stands on its crown, and a white rabbit looks out of it.
    hx,hz = 29.93,8.05
    lathe("hat",(hx,hz),[(0,14.01),(.205,14.02),(.215,14.1),(.235,14.72),(.255,14.86),(.36,14.86),
                         (.425,14.95),(.42,14.99),(.35,14.92),(.24,14.92),(.215,14.8),(.19,14.3),(0,14.3)],"felt",48)
    ring("hatband",(hx,14.76,hz),.24,.018,"midnight")
    def lump(name,x,y,z,r,h,mat="fur"):
        lathe(name,(x,z),[(r*math.sin(math.pi*k/14),y-h*math.cos(math.pi*k/14)) for k in range(15)],mat,24)
    lump("rabbit",hx,14.82,hz,.17,.3)
    lump("head",hx-.02,15.12,hz+.04,.115,.25)
    lump("muzzle",hx-.05,15.03,hz+.14,.07,.13)
    for d in (-1,1):
        x,z = hx-.02+.05*d,hz-.05*d
        lump("cheek",x-.03,15.02,z+.14,.045,.09)
        lump("eye",x+.035*d-.035,15.2,z-.03*d+.1,.018,.036,"iron")
        rings = []
        for h,w in ((15.26,.028),(15.4,.045),(15.6,.05),(15.76,.036),(15.85,.008)):
            lean = .12*(h-15.26)
            rings.append([(x+lean*d+w*math.cos(t),h,z-lean*d+.55*w*math.sin(t)) for t in (math.tau*k/10 for k in range(10))])
        sweep("ear",rings,"fur")
        lump("paw",hx-.1+.13*d,14.94,hz+.2-.05*d,.04,.09)


# The treasure chamber (cofre.py) uses the same fittings at a different origin.
def star(at, r, points=5, mat="gilt", inner=.42, phase=0):
    """Repousse star. at(u,v,depth) maps its plane onto the mounting surface."""
    def outline(scale, depth):
        pts = []
        for i in range(2*points):
            t = math.pi*i/points+phase
            q = scale*r*(inner if i%2 else 1)
            pts.append(at(q*math.sin(t), q*math.cos(t), depth))
        return pts
    solid("star", outline(1, -.005), outline(.91, .024), mat, bevel=0)


def shield(z):
    """98. A convex sea-green boss with a folded twelve-ray star."""
    def at(u, v, d):
        return 22+d, 16.57+2*v, z-u
    def disc(r, depth):
        return [at(r*math.cos(k*math.tau/64), r*math.sin(k*math.tau/64), depth) for k in range(64)]
    solid("rim", disc(.98, -.015), disc(.977, .092), "forged", bevel=.018, carve=False)
    solid("bezel", disc(.946, .09), disc(.918, .13), "pewter", bevel=.009, carve=False)
    solid("shield", disc(.902, .12), disc(.83, .175), "boss", bevel=.012, carve=False)
    for k in range(24):
        def ray(i, d):
            t = i*math.pi/12+.08
            r = .34 if i%2 else (.81 if i%4 == 0 else .7)
            return at(r*math.sin(t), r*math.cos(t), d)
        solid("ray", [at(0,0,.166),ray(k,.166),ray(k+1,.166)],
              [at(0,0,.316),ray(k,.195),ray(k+1,.195)], "sea" if k%2 else "silver", bevel=0)


# The box and the actor share the spring line of the lid.
X0, X1, Z0, Z1, RIM = 4.18, 5.87, 1.21, 2.85, 4.69


def casket():
    """174. Open down to its lining, with gilt shoes, hinge barrels and escutcheon."""
    box("bottom", X0,3,Z0, X1,3.18,Z1, "midnight", .018)
    box("lining", X0+.05,3.16,Z0+.05, X1-.05,3.23,Z1-.05, "lining", .014)
    for x in (X0,X1-.086):
        box("end", x,3.09,Z0, x+.086,RIM,Z1, "midnight", .011, carve=False)
        box("shoe", x-.01,3,Z0, x+.096,3.15,Z1, "gilt", .01, carve=False)
        for z in (Z0,Z1-.07):
            box("post", x-.02,3,z-.02, x+.106,RIM,z+.09, "gilt", .011, carve=False)
    for z in (Z0,Z1-.086):
        box("panel", X0+.08,3.09,z, X1-.08,RIM,z+.086, "midnight", .012, carve=False)
    for x in (4.49,5.55):
        rod("hinge", (x-.12,RIM-.04,Z0), (x+.12,RIM-.04,Z0), .043, "brass")
    for x, y, r in ((4.57,3.94,.235),(5.46,3.92,.26),(5.02,3.57,.14)):
        star(lambda u,v,d: (x+u,y+2*v,Z1+d), r)
    for z,r in ((1.73,.26),(2.44,.175)):
        star(lambda u,v,d: (X1+d,3.93+2*v,z-u), r)
    box("lock", 4.88,4.16,Z1, 5.16,RIM,Z1+.05, "gilt", .018, carve=False)
    rod("keyhole", (5.02,4.48,Z1+.046), (5.02,4.48,Z1+.064), .036, "iron")
    box("slot", 5.003,4.33,Z1+.05, 5.037,4.45,Z1+.063, "iron", 0)


def lid():
    """137. Elliptical vault, with stars following the curve of the leather."""
    cz, radius = (Z0+Z1)/2, (Z1-Z0)/2
    def arch(x, t, d=0):
        return x, RIM+(1.065+2*d)*math.sin(t), cz+(radius+d)*math.cos(t)
    def vault(left, right, d, mat):
        def end(x):
            return [arch(x, math.pi*i/48, d) for i in range(49)]
        solid("vault", end(left), end(right), mat, bevel=.006, carve=False)
    vault(X0,X1,0,"midnight")
    for x in (X0,X1-.16):
        sheet("strap", lambda u,v: arch(x+.16*u,math.pi*v,.027), 3, 48, "gilt", thick=.033)
    for z in (1.8,2.36):
        star(lambda u,v,d: (X1+d,RIM+.42+2*v,z-u), .164)
    for x,t,r in ((4.58,.69,.22),(5.39,1.31,.21),(5.46,.38,.14),(4.52,1.92,.16)):
        star(lambda u,v,d: arch(x+u,t+v/.71,d+.009), r)
    return (28671,2016,2479), (1181,558,1270,617)


for z in (5.68,15.68):
    shield(z)
with frame(50.05,3,2):
    casket()


def gate():
    railing(45.98,7,35.99,2,5.13,183,turn=1,locked=True)
    return (23872,1792,18448), (198,804,260,912)


# The strapped leaves of escaleras.py, with the upper pair facing +x.
def door_leaf(number):
    at,window = {
        133: ((29184,512,21760), (344,1042,390,1186)),
        134: ((29952,512,21760), (380,1060,426,1204)),
        135: ((11008,3072,4608), (259,64,305,207)),
        136: ((11008,3072,5328), (226,81,272,225)),
    }[number]
    turn = int(number>=135)
    right = number in (134,135)
    x,y,z = at[0]/512,at[1]/256,at[2]/512
    with frame(x-.5*turn,y,z-.5*(1-turn),turn,1.5,1):
        box("back", 0, 0, .431, 1.5, 7.87, .495, "cherry", .006, 2, carve=False)
        for i in range(5):
            box("oak", .3*i+.003, 0, .49, .3*i+.297, 7.87, .537, "cherry", .007, 2, carve=False)
        for i in range(9):
            h = .24+.92*i
            length = 1.48 if i%2 == 0 else .44
            u = 1.49-length if right else .01
            box("strap", u, h-.073, .534, u+length, h+.073, .563, "iron", .007, carve=False)
            for j in range(10 if i%2 == 0 else 3):
                p = u+.068+.148*j
                rod("stud", (p, h, .56), (p, h, .587), .029, "edge")
        p = .35 if right else 1.15
        rod("plate", (p, 5.15, .535), (p, 5.15, .596), .139, "iron")
        rod("lug", (p, 5.15, .59), (p, 5.15, .687), .066, "edge")
        ring("pull", (p, 4.73, .66), .218, .038, "blued", (math.pi/2, 0, turn*math.pi/2))
    return at,window


warm = len(LAMPS)
for z in (35,38):
    pillar_lamp(46,7,z)
bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFE9D2",1.85,angle=math.radians(20))
aim(key,(8,9,4))
for i,(at,k,size) in enumerate(LAMPS):
    light("POINT","lamp",at,"FFB060" if i<warm else "76E5F4",125*k,shadow_soft_size=size)
fill("95A7BA",.58)
if a.sprite is None:
    bake(a,WINDOW,steps,proxy)
else:
    room = set(scene.objects)
    if a.sprite == 137:
        with frame(50.05,3,2):
            at,window = lid()
    elif a.sprite == 183:
        at,window = gate()
    else:
        at,window = door_leaf(a.sprite)
    for o in room:
        o.visible_camera = False
        if a.sprite in (133,134,135,136) and o.type == "MESH":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a,window,at=at)

# Painter's list, upright and full bleed.
# refectorio_lesson.png (175), 8:5. Near-black, slightly warm slate with faint
# erased chalk dust. One short line of angular ivory Twinsun script in the
# upper third, a small annotation below the centre and two fine horizontal
# chalk strokes below it, the lower one longer. No frame, tray or chalk sticks.
