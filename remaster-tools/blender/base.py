"""Room 31, the lunar base hall. Run in Blender with -- --out DIR [--sprite N]."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, TEX, add, frame, glow, lathe, paint, picture_material, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import (CORNERS, ROUND, arris, bead, bend, bulkhead, cap, crate, drum, hose, outcrop, plate, post, prism, tau, tile,
                        tube, wall, window)

a = options()
WINDOW = (-824, -128, 928, 752)
M.update(vinyl=paint("vinyl", "3FAE90", .32, bump=.13, coat=.55),
         welt=paint("welt", "136958", .36), yellow=paint("yellow", "FFC45E", .36, .2, coat=.3),
         warning=paint("warning", "A87A30", .8, bump=.5, dirt=.75),
         beacon=paint("beacon", "7E1C18", .3, .1, coat=.4), red=paint("red", "CE241B", .29, .15, coat=.45), rim=paint("rim", "8E8E84", .55), pearl=paint("pearl", "CDC9B7", .24, .45),
         reflector=glow("reflector", "FFF5EB", 1.65), port=glow("port", "8BFBFF", 1.1),
         screen=picture_material("screen", "base_screen.png", .21) if (TEX / "base_screen.png").is_file()
         else paint("screen", "23444D", .17, coat=.65))


# 53, 60, 90, 135. Keep the two-brick bond under the seats and the cargo.
for z, left, right in ((2,8,18), (4,8,18), (6,8,18), (8,8,38), (10,6,38),
                       (12,4,38), (14,4,38), (16,4,38), (18,4,38),
                       (20,4,18), (22,4,18), (24,2,18), (26,2,18), (28,2,18)):
    plate("bedding", left,1,z,right,1.91,z+2,"joint",0)
    for x in range(left,right,2):
        if x == 24 or (x >= 34 and 8 <= z < 14):
            continue
        tile(x,z,(x,z) in ((10,4),(14,10),(6,12),(6,22)))
for z in (4,6):
    plate("bedding", 30,1,z,38,1.91,z+2,"joint",0)
    for x in range(30,38,2):
        tile(x,z)
for x,z,u,v in ((6,2,8,10),(4,8,6,12),(3,9,4,12),(3,12,4,24),(1,24,2,30)):
    plate("ore", x,1,z,u,2,v,"basalt",0)
plate("strip", 3,1,12,4,2,19,"paving",0)
plate("landing",25,1,4,29,2,7,"blue_steel",0)
plate("landing_edge",25,1,6,26,2.01,7,"coping")
for x,z,u,v in ((24,9,26,13),(38,8,40,14)):
    plate("threshold",x,0,z,u,2,v,"cast")
    for j in range(4):
        b = x+.63+j*.23
        plate("runner",b,2,z,b+.115,2.025,v,"joint",.004)

# 11, 12. Clip diagonal paint bands to the four sides of the safety zone.
for x,z,w,d in ((34,8,4,1),(34,13,4,1),(34,9,1,4),(37,9,1,4)):
    plate("apron",x,1.92,z,x+w,2,z+d,"tyre",0)
    for k in range(42,53,2):
        pts = [(x,z),(x+w,z),(x+w,z+d),(x,z+d)]
        for sign,edge in ((1,k),(-1,k+1)):
            cut = []
            for p,q in zip(pts,pts[1:]+pts[:1]):
                b,c = sign*(sum(p)-edge),sign*(sum(q)-edge)
                if b >= 0:
                    cut.append(p)
                if b*c < 0:
                    cut.append(tuple(i+(j-i)*b/(b-c) for i,j in zip(p,q)))
            pts = cut
        if len(pts) >= 3:
            solid("stripe",[(u,2,v) for u,v in pts],[(u,2.003,v) for u,v in pts],"warning",bevel=0)
for z in (9,11):
    tile(35,z,True)


# 55-59, 64, 74-77. A splintered vein, with a ledge at its foot.
for place in ((3,8,4,2,12,3),(0,24,7,2,10.7,7),(0,32,2,1,10.6,8),(6,2,1,2,10,9,.2)):
    outcrop(*place)


# 1-9, 17-20, 61-62, 79-83, 91-92. The high partition bridges the inner door.
CORNERS.update(((6,8),(3,24),(20,32),(40,22),(30,8),(26,10)))
for x,z,h in ((6,8,10),(3,24,10),(20,32,4),(40,22,4),(30,8,10),(26,10,10)):
    arris(x,z,0,h)
for face,start,end,top in ((3,10,24,10),(6,2,8,10),(20,2,8,4),(20,22,32,4),
                           (26,7,10,10),(26,12,14,10),(26,14,20,4),
                           (30,4,8,10),(40,3,8,4),(40,14,22,4)):
    wall("x",face,start,end,top)
for face,start,end,top in ((2,5,6,10),(2,6,8,4),(2,8,20,4),(8,4,6,10),(8,19,25,4),
                           (24,2,3,10),(8,29,30,10),(4,25,40,10),(22,18,40,4),(32,0,20,4)):
    wall("z",face,start,end,top)
wall("x",26,4,7,10,9)
for x,z,u,v in ((18,6,19,8),(18,20,19,31),(1,30,18,31),(19,20,39,21),
                (24,8,25,20),(38,4,39,20),(29,7,30,8)):
    plate("wall_base",x,1,z,u,1.98,v,"joint",0)
for x,z in ((29,7),(25,9)):
    plate("under_arris",x,1,z,x+1,1.985,z+1,"paving",0)
plate("rear_pier",19,0,1,20,4,2,"cast",.08)
plate("inner_pier",24,2,13,25,10,14,"cast",.06)
plate("corner_return",25,2,20,26,5,21,"cast",.045)
plate("airlock_back",26,2,4,29,10,4.04,"port",0)
for x,z in ((6,0),(12,0),(18,0),(18,6),(18,20),(24,20),(0,30),(6,30),(12,30),(18,30)):
    post(x,z)
post(32,20,6)
for x in range(24,40,2):
    cap(x,10,2)
for z in (0,2,4,6):
    cap(4,10,z)
for z in (4,6):
    for x in (24,26,28):
        cap(x,10,z)
for z in (8,10,12):
    cap(24,10,z)
for z in range(10,24,2):
    cap(1,10,z,True)
for x,z in ((8,0),(10,0),(14,0),(16,0),(20,6),(22,6),(20,20),(22,20),
            (2,30),(4,30),(8,30),(10,30),(14,30),(16,30)):
    cap(x,4,z)
for z in (2,4,22,24,26,28):
    cap(18,4,z)
for x,zs in ((24,(14,16,18)),(38,(4,6,14,16,18,20))):
    for z in zs:
        cap(x,4,z,True)
for x in (26,28,30,34,36):
    cap(x,4,20,True)
for x,z in ((8,1),(14,1),(20,7),(20,21),(2,31),(8,31),(14,31)):
    window(x,z)
window(19,2,4,1)
window(19,22,8,1)
bulkhead(3,21.5)
bulkhead(30,5.5)


def panel(x,z,turn=0,width=2):
    with frame(x,5,z,turn,width):
        plate("flange",0,0,-.12,width,5,.02,"alloy")
        plate("seal",.11,.53,.02,width-.11,4.52,.055,"iron")
        plate("blank",.18,.64,.055,width-.18,4.4,.077,"inset")
        for u in (.1,width-.1):
            for h in (.22,4.78):
                bead((u,h,.042),.061,"blue_steel")


panel(24,14)
panel(38,4)
panel(26,20,1)
panel(38,14,0,1.45)
for z in (8,13):
    def outline(grow,flutes=0):
        return ([(38-grow,z+1+grow),(38-grow,z-grow)] + bend(39.5,z+.5,.5+grow,-1,2,flutes))
    prism("gate_pier",outline(-.02,18),2,10,"cast")
    prism("gate_light",outline(-.03),10,10.62,"ice",.01)
    prism("hood",outline(.03),10.6,11,"coping",.03)
for x,z in ((24,9),(24,12),(38,8),(38,13)):
    side = z+1 if z in (8,9) else z
    if x == 24:
        plate("guide",x+1.05,2,z,x+1.5,10,z+.985,"cast",.03)
    for j in range(3):
        b,w = (x+1.1+j*.12,.05) if x == 24 else (x+.42+j*.27,.1)
        plate("channel",b,2,side-.035,b+w,10,side+.035,"joint")

# 7, 9, 13, 16, 147. Pale curved screen behind the airlock.
sheet("airlock",lambda u,v:(25.97-.85*math.sin(math.pi*u),2+7*v,4+3*u),40,2,"port",thick=.05)
for z in (4.1,6.9):
    rod("roller",(25.9,2,z),(25.9,9,z),.14,"rail")
for x in (27,29):
    plate("reveal",x-.1,2,7,x+.1,10,8,"blue_steel")
    plate("strip_light",x-.115,2.5,7.3,x+.115,10,7.8,"neon",.05)
for lo,hi,mat in ((7,7.33,"blue_steel"),(7.33,7.72,"neon"),(7.72,8,"blue_steel")):
    solid("sill",[(27,2,lo),(27,2.95-.85*(lo-7),lo),(27,2.95-.85*(hi-7),hi),(27,2,hi)],
          [(29,2,lo),(29,2.95-.85*(lo-7),lo),(29,2.95-.85*(hi-7),hi),(29,2,hi)],mat,bevel=.012)


# 128-133. One pressed shell for each end chair and one long centre seat.
def seat(x,z,width,reverse=False):
    with frame(x,2,z,2 if reverse else 0,width,1):
        for u in (.09,width-.09):
            for v in (.11,.89):
                plate("leg",u-.052,0,v-.052,u+.052,1.9,v+.052,"alloy")
                plate("shoe",u-.06,0,v-.06,u+.06,.12,v+.06,"tyre")
            plate("bearer",u-.05,1.6,.06,u+.05,1.86,.94,"black")
        plate("pan",.01,1.73,.02,width-.01,2.06,.99,"vinyl",.09)
        plate("back",.012,1.95,.01,width-.012,3.98,.24,"vinyl",.074)
        sheet("upholstery",lambda u,v:(.02+(width-.04)*u,2.05+.08*math.sin(v*math.pi)
              -.07*math.sin(u*math.pi)**2,.18+.78*v),24,12,"vinyl",thick=.03)
        rod("seam",(.08,2.11,.25),(width-.08,2.11,.25),.016,"welt")
        for u in (.1,width-.1):
            bead((u,1.86,.98),.035,"blue_steel")


for x in (8,10,12):
    seat(x,2,1)
for z in (19,20,23,24,27):
    for x,w in ((10,1),(11,4),(15,1)):
        seat(x,z,w,z%2==1)


# 136, 139. Two different trolleys, one with an inclined luggage rack.
def trolley(x,z,rack):
    w,d,h = (3,2,1.17) if rack else (2,3,1.95)
    with frame(x,2,z):
        plate("deck",.02,h-.23,.02,w-.02,h,d-.02,"rail",.035)
        plate("liner",.15,h,.16,w-.15,h+.04,d-.16,"tyre")
        for u in (.27,w-.27):
            for v in (.28,d-.28):
                rod("fork",(u,.53,v),(u,h-.2,v),.071,"alloy")
                rod("wheel",(u-.09,.52,v),(u+.09,.52,v),.26,"tyre")
                rod("hub",(u-.1,.52,v),(u+.1,.52,v),.134,"alloy")
                bead((u,h+.045,v),.043,"blue_steel")
        if rack:
            for y,v in ((4.85,.14),(3.36,.51)):
                tube([(.1,h,v),(.1,y-.2,v),(.19,y,v),(w-.19,y,v),(w-.1,y-.2,v),(w-.1,h,v)],.045,"rail")
                for u in (1,2):
                    rod("upright",(u,h,v),(u,y,v),.036,"rail")
            for u in (.11,.98,2.02,2.89):
                tube([(u,3.33,.51),(u,h+.2,1.83),(u,h+.12,1.86),(u,h+.12,.2)],.043,"rail")


trolley(14,2,True)
trolley(16,5,False)
for args in ((16,4,6),(26,2,16),(26,2,18,3),(26,5,18,3),(22,2,19,4,1),
             (5,2,26),(4,2,28),(6,2,28)):
    crate(*args)
for x,z in ((22,8),(26,15),(28,18),(3,24),(4,26),(4,27)):
    drum(x+.5,2,z+.5)
for y,z in ((3.65,26),(3.65,29),(6.75,28)):
    drum(1.55,y,z,True)


def reel(x,z):
    for y in (2,3.84):
        lathe("flange",(x,z),[(0,y),(.93,y),(.96,y+.05),(.96,y+.13),(.91,y+.17),(0,y+.17)],"reel")
        for i in range(-2,3):
            u = .32*i
            d = math.sqrt(.89**2-u*u)
            rod("joint",(x+u,y+.171,z-d),(x+u,y+.171,z+d),.011,"joint")
    for j in range(5):
        ring("cable",(x,2.33+j*.33,z),.71,.086,"tyre")
    lathe("spindle",(x,z),[(.58,2.12),(.58,3.88),(.19,4.03),(.13,4.03),(.13,3.84),(0,3.84)],"black")
    for j in range(6):
        t = tau*j/6
        bead((x+.73*math.cos(t),4,z+.73*math.sin(t)),.035,"alloy")


reel(31,5)
reel(4,23)
rod("hook",(2.5,8,24),(2.5,8,24.8),.07,"alloy")
for k in range(3):
    def loop(t):
        return 2.5+.48*math.sin(t),5.87+2.25*math.cos(t),24.27+.14*k+.09*math.sin(2*t)
    hose([loop(i*tau/32) for i in range(33)],.057,"tyre")
for s in (-1,1):
    tube([(2.5,8.1,24.52),(2.5+.42*s,7.8,24.54),(2.5+.64*s,6.83,24.54)],.06,"tyre")
    rod("ferrule",(2.5+.64*s,6.83,24.54),(2.5+.7*s,6.23,24.54),.047,"brass")

# 76. Wall-mounted pressure bottles, clips, valve and lever.
for x,y in ((5,5),(26,4)):
    with frame(x,y,8):
        lathe("cylinder",(.5,.4),[(0,0),(.25,0),(.32,.09),(.32,2.49),(.29,2.7),(.2,2.87),
                                 (.1,2.94),(.1,3.21),(0,3.21)],"yellow")
        for h in (.18,1.96):
            ring("strap",(.5,h,.4),.324,.035,"black")
            plate("clip",.22,h-.07,0,.78,h+.07,.25,"alloy")
        rod("valve",(.5,3,.4),(.5,3.42,.4),.115,"alloy")
        rod("lever",(.31,3.42,.46),(.73,3.6,.11),.063,"black")
        hose([(.38,3.28,.4),(.15,3.1,.42),(.1,1,.46),(.18,.53,.53)],.036,"tyre")

# 10. A low cage over the red warning beacon.
for x in (18.54,19.46):
    bead((x,11.12,7),.42,"beacon",.81)
for i in range(4):
    b = .22+i*.52
    for turn in (0,1):
        with frame(18,11,6,turn,2,2):
            tube([(b,0,.05),(b,.52,.16),(b,.83,.44),(b,.83,1.56),(b,.52,1.84),(b,0,1.95)],.049,"black")
            for v in (.05,1.95):
                bead((b,.03,v),.083,"alloy",.55)

# 144. The glass, grille and pilot light sit on the sloping front.
solid("receiver",[(6,3,v) for v in (4,7)]+[(7,3,v) for v in (7,4)],
      [(6,10,v) for v in (4,7)]+[(6.13,10,v) for v in (7,4)],"cast",bevel=.035)
def front(h):
    return 7-(h-3)*.87/7


sheet("screen",lambda u,v:(front(5+4.4*v)+.016,5+4.4*v,6.75-2.5*u),12,12,"screen",thick=.012)
for i in range(6):
    h = 3.32+i*.245
    rod("vent",(front(h)+.02,h,4.18),(front(h)+.02,h,5.83),.043,"iron")
bead((front(4),4,6.46),.29,"rail")
bead((front(4)+.09,4,6.46),.237,"ice")

# 145. Reflector axis points down and out from its wall socket.
plate("mount",12.41,9,2,13.54,10.94,2.11,"black")
rod("neck",(13,10,2.1),(13,9.54,2.67),.17,"alloy")
bead((13,9.65,2.59),.34,"pearl")
pivot = P(13,9.3,2.95)
for mat,profile in (("pearl",[(.12,.42),(.51,.32),(.86,.06),(.96,-.17),(.94,-.22)]),
                    ("reflector",[(.94,-.22),(.77,-.06),(.48,.16),(0,.2)])):
    shade = lathe("shade",(0,0),[(r,2*h) for r,h in profile],mat)
    shade.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(.45,4,"Z") @ Matrix.Rotation(-1.32,4,"X"))
bead((13.03,9.25,3.02),.22,"port")


# 100 and 148-150. Raised enamel signs, with the wall ribs visible through them.
def sign(kind):
    n = (48,3,4,4)[kind]
    angle = math.pi/4 if kind==2 else 0
    def point(i,r,d):
        t = i*tau/n+angle
        return d,2+2*r*math.cos(t),1+r*math.sin(t)
    for i in range(n):
        def edge(d):
            r = (.52,.66,.68,.88)[kind]
            return [point(i,r,d),point(i+1,r,d),point(i+1,r*.63,d),point(i,r*.63,d)]
        solid("badge",edge(0),edge(.084),"orange",bevel=.004,carve=False)


for kind,z in enumerate((18,15,12)):
    # An open shell: two thin ribbed walls, the round corner and a pale rim that narrows to the back.
    CORNERS.add((5,z+2))
    wall("x",5,z,z+2,6,2,.3)
    wall("z",z+2,3,5,6,2,.3)
    prism("arris",bend(5-ROUND,z+2-ROUND,ROUND,0,1)+bend(5-ROUND,z+2-ROUND,ROUND-.3,1,-1,0),2,6,"cast")
    inner = [(4.62,z),(4.6,z+.75),(4.45,z+1.2),(4.05,z+1.55),(3.5,z+1.78),(3,z+1.94)]
    prism("rim",[(3,z+2.03)]+bend(5.03-ROUND,z+2.03-ROUND,ROUND,1,-1,0)+[(5.03,z)]+inner,5.98,6.16,"rim",.02)
    with frame(5,2,z):
        sign(kind)
with frame(33,4,4,3,1,2):
    sign(3)

# 37, 38 and 40. Leave the three moving collars out of the pipe.
plate("flange",26.05,2,13.04,26.95,2.13,13.96,"black")
for x in (26.14,26.86):
    for z in (13.13,13.87):
        bead((x,2.14,z),.065,"blue_steel")
for y,h in ((2.13,4),(7,8)):
    rod("pipe",(26.5,y,13.5),(26.5,h,13.5),.41,"black")
plate("flange",26,8.35,13.05,26.09,9.92,13.95,"black")
hose([(26+.5*math.sin(t),8+1.18*math.cos(t),13.5) for t in (tau*i/40 for i in range(11))],.409,"black")


def console_top():
    # Rounded rear corners rise towards the wall. Keep the nose flush with the desk.
    edge = []
    for i,(u,v) in enumerate(((4.72,19.5),(3.3,19.5),(3.3,18.5),(4.72,18.5))):
        for j in range(7):
            t = (i+j/6)*tau/4
            edge.append((u+.22*math.cos(t),v+.22*math.sin(t)))
    solid("lid",[(u,5.99,v) for u,v in edge],
          [(u,6.12+.39*(4.94-u),v) for u,v in edge],"pearl",bevel=.023,carve=False)
    x,z = 4.12,19
    lathe("bezel",(x,z),[(.74,6.12),(.72,6.61),(.63,6.68),(.57,6.62)],"black")
    bead((x,6.61,z),.63,"pearl",.93)
    # Tilt the red half of the rocker away from the viewer.
    def rocker(u,v):
        t,b = tau*u,1.52*v
        return (x+.642*math.cos(b)*math.cos(t),6.61+1.204*math.sin(b),
                z+.642*math.cos(b)*math.sin(t))
    hood = sheet("rocker",rocker,48,16,"red",thick=.017)
    c = P(x,6.61,z)
    hood.data.transform(Matrix.Translation(c) @ Matrix.Rotation(-.6,4,"X") @ Matrix.Translation(-c))
    return (2304,1536,9984),(-404,150,-316,215)


def collar():
    # The visible semicircle only. The far lip is cropped in the original sprite.
    def arc(u,v):
        t = math.pi*(.75-u)
        return 26.5+.41*math.cos(t),4+v,13.5+.41*math.sin(t)
    sheet("collar",arc,40,2,"black",thick=.045)
    rod("plug",(26.87,4.5,13.5),(26.99,4.5,13.5),.155,"alloy")
    bead((26.99,4.5,13.5),.106,"joint")
    return (13597,1024,6928),(296,401,334,430)


def outer_leaf():
    plate("leaf",39.22,2,9.12,39.32,10,10.48,"inset",.02)
    for i in range(9):
        z = 9.18+.154*i
        plate("rib",39.32,2.07,z,39.34,9.93,z+.054,"joint",.005)
    for z in (9.13,10.44):
        plate("rim",39.31,2,z,39.36,10,z+.04,"black")
    rod("glass",(39.33,8,9.82),(39.38,8,9.82),.476,"blue_steel")
    ring("seal",(39.39,8,9.82),.49,.045,"black",(0,math.pi/2,0))
    return (20096,512,4624),(685,425,730,571)


def door_leaf():
    with frame(24.99,2,9.99,1,2):
        for lo,hi in ((0,4.74),(7.52,7.92)):
            plate("leaf",0,lo,0,2,hi,.108,"alloy")
        for u in (0,1.74):
            plate("stile",u,4.74,0,u+.26,7.52,.108,"alloy")
        for h in (4.72,7.46):
            plate("seal",.21,h,.08,1.79,h+.094,.147,"black")
        for u in (.21,1.71):
            plate("seal",u,4.72,.08,u+.08,7.54,.147,"black")
        for i in range(1,4):
            u,h = .26+.37*i,4.76+.68*i
            plate("wire",u-.027,4.76,.04,u+.027,7.5,.1,"mesh")
            plate("wire",.26,h-.05,.04,1.74,h+.05,.1,"mesh")
        for h in (1.42,5.53):
            rod("hinge",(.034,h,.109),(.034,h+.88,.109),.066,"black")
        plate("seam",.04,2,.108,1.96,2.047,.12,"inset",0)
        bead((1.62,2.07,.15),.17,"black")
        plate("arrow",1.24,3.37,.11,1.88,3.56,.14,"black")
        solid("arrow",[(1.03,3.46,.11),(1.32,3.16,.11),(1.32,3.76,.11)],
              [(1.03,3.46,.14),(1.32,3.16,.14),(1.32,3.76,.14)],"black",bevel=.005)
    return (12816,512,5596),(309,269,368,419)


bpy.context.view_layer.update()
key = light("SUN","key",(17,34,22),"FBF1F4",1.75,angle=math.radians(21))
aim(key,(10,9,8))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFAD53",125*k,shadow_soft_size=size)
light("POINT","surgery",(13,8.3,3.58),"E6F8FF",64,shadow_soft_size=.56)
light("POINT","lock",(28,5.5,7.28),"89F5FF",9,shadow_soft_size=.76)
fill("9FA2AE",.42)
if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,window_box = {159:outer_leaf,210:door_leaf,214:console_top,226:collar}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (159,210) and o.type != "LIGHT":
            o.hide_render = True
    bake(a,window_box,at=at)

# Painter's list. base_screen.png, 25:22, upright, no surround. Block 144, dormant CRT.
# Deep petrol green glass, nearly black along the bottom. A hazy ivory glint upper left,
# two broad oblique blue-grey reflections climbing to the right, fine silver scratches
# on the right and a few tarnished yellow flecks low on the left. No text or display.
