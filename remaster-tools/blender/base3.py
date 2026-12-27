"""Room 23. The two levels of the lunar base. Blender -- --out DIR [--sprite N]."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, Nodes, frame, glow, lathe, paint, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import (CORNERS, arris, bead, bend, bulkhead, cap, crate, drum, hose, plate,
                        post, prism, railing, tau, tile, tube, wall, window)

a = options()
WINDOW = (-656, 88, 1528, 1456)
M.update(vinyl=paint("vinyl", "36A88D", .34, bump=.13, coat=.5),
         welt=paint("welt", "136958", .36), enamel=paint("enamel", "88B6B7", .34, .18, coat=.34),
         yellow=paint("yellow", "FFC45E", .36, .2, coat=.3),
         warning=paint("warning", "C39040", .74, bump=.5, dirt=.68),
         beacon=paint("beacon", "7E1C18", .3, .1, coat=.4),
         red=paint("red", "CE241B", .29, .15, coat=.45),
         pearl=paint("pearl", "CDC9B7", .24, .45), reflector=glow("reflector", "FFF5EB", 1.65),
         port=glow("port", "8BFBFF", 1.1), cut=paint("cut", "286484", .55),
         cabinet=paint("cabinet", "34313A", .35, .39, coat=.4),
         ivory=paint("ivory", "D6C9BC", .39, .16, coat=.26),
         phosphor=paint("phosphor", "279F84", .18, .24, coat=.72))


# 53, 60, 90, 135. Carry the bond through the furniture. Leave the stairwell open.
grates = {(51,22),(55,22),(37,26),(43,26),(51,26),(55,26),(41,32)}
for z in range(20,62,2):
    left, right = (33,61) if z < 32 else (39,55)
    for x in range(left,right,2):
        if z < 24 and x in (39,41):
            continue
        plate("bed",x,1,z,x+2,1.91,z+2,"joint",0)
        if (x,z) == (47,36):
            for i in (47,48):
                plate("threshold",i,1,z,i+1,2,z+2,"cast",.014)
        else:
            tile(x,z,(x,z) in grates)
for z in range(5,19,2):
    for x in range(32,61,2):
        if z >= 13 and 38 <= x < 44:
            continue
        end = min(x+2,61)
        plate("bed",x,10,z,end,10.91,z+2,"joint",0)
        plate("tile",x+.032,10.45,z+.032,end-.032,11,z+1.968,"paving",.016)
for x in (52,54,59):
    with frame(x,9,3):
        tile(0,0)
plate("bed",52,10,3,56,10.91,5,"joint",0)
plate("bed",59,10,3,61,10.91,5,"joint",0)
plate("bed",58,10,2,61,10.91,3,"joint",0)
plate("store_floor",58,10,2,61,11,3,"paving",.01)
plate("store_floor",58,10,3,59,11,5,"paving",.01)


# 8, 11, 151, 158. Clip diagonal enamel strips to the plate before extrusion.
def stripes(w, h, pitch, slope, point):
    for k in range(-10,11,2):
        pts = [(0,0),(w,0),(w,h),(0,h)]
        for sign,edge in ((1,k*pitch),(-1,(k+1)*pitch)):
            cut = []
            for p,q in zip(pts,pts[1:]+pts[:1]):
                b,c = [sign*(v+slope*u-edge) for u,v in (p,q)]
                if b >= 0:
                    cut.append(p)
                if b*c < 0:
                    cut.append(tuple(i+(j-i)*b/(b-c) for i,j in zip(p,q)))
            pts = cut
        if len(pts) >= 3:
            solid("stripe",[point(u,v,0) for u,v in pts],[point(u,v,.005) for u,v in pts],
                  "warning",bevel=0,carve=False)


for x,y,z,w in ((38,11,13,6),(39,2,23,4)):
    plate("landing",x,y-1,z,x+w,y,z+1,"tyre",0)
    stripes(w,1,1,1,lambda u,v,d:(x+u,y+d,z+v))

# 78. Two treads per collision slope. Depth uses the continuous slope as in house.py.
steps, proxy = [], []
for j in range(18):
    y,z = 10.75-j*.5,14+j*.5
    steps.append(plate("step",39,y-.6,z,43,y,z+.5,"louvre",.012))
    steps.append(plate("nosing",39,y-.14,z+.45,43,y,z+.51,"alloy",.008))
proxy.append(solid("slope",[(x,10.55,14) for x in (39,43)]+[(x,1.55,23) for x in (43,39)],
                   [(x,10,14) for x in (39,43)]+[(x,1,23) for x in (43,39)],"cast",bevel=0))

# 1-5, 15, 17-19, 79-83, 87-89, 91-92. Walls are drawn from their visible face.
corners = [(32,32,10,19),(50,5,11,19),(39,20,2,10),(63,34,0,10),
           (57,64,0,7),(45,64,2,10),(39,46,2,10)]
for x,z,lo,hi in corners:
    CORNERS.add((x,z))
    arris(x,z,lo,hi)
for face,start,end,lo,hi in (
        (32,4,32,11,19),(50,3,5,11,19),(63,0,21,0,10),(63,1,20,11,13),
        (33,19,23,2,10),(33,26,32,2,10),(39,14,20,2,10),(44,14,19,2,10),
        (39,20,24,2,4),(44,20,24,2,4),(63,24,26,0,10),(63,26,32,0,4),
        (63,32,34,0,10),(39,34,38,2,4),(39,38,46,2,10),(39,46,62,2,4),
        (57,34,64,0,4),(49,20,35,2,5),(49,39,42,2,5),(47,42,44,2,5),
        (45,62,64,2,10)):
    wall("x",face,start,end,hi,lo)
for face,start,end,lo,hi in (
        (32,30,32,10,19),(5,32,50,11,19),(2,57,62,11,19),
        (20,33,39,2,10),(20,43,62,2,10),(24,38,39,2,4),(24,43,44,2,4),
        (34,31,37,1,4),(34,57,62,0,4),(42,47,49,2,5),(44,39,47,2,5),
        (46,37,39,2,4),(64,37,43,0,4),(64,43,45,0,10),(64,45,49,0,1),
        (64,49,51,0,10),(64,51,57,0,4)):
    wall("z",face,start,end,hi,lo)
for x in range(30,50,2):
    cap(x,19,3)
for z in range(6,32,2):
    cap(30,19,z)
for x in (57,59):
    cap(x,19,0)
for z in (0,6,12,18):
    post(61,z,19,13)
    if z < 18:
        with frame(62,14,z+2,1,4):
            railing(4,5.5)
            for u in (0,3.89):
                plate("stile",u,0,-.065,u+.11,6,.065,"alloy")
            for y,h in ((0,.45),(5,6)):
                plate("rim",0,y,-.072,4,h,.072,"coping")
        for offset in (2,4):
            cap(61,13,z+offset)
for x,z in ((31,32),(37,32),(55,32),(37,50),(37,56)):
    post(x,z)
for z in (38,44,50,56):
    wall("x",57,z,z+1.45,7,4)
    wall("z",z+2,55,56.45,7,4)
    arris(57,z+2,4,7)
    cap(55,7,z,True)
cap(55,7,62,True)
for x,z in ((33,32),(35,32),(57,32),(59,32),(37,34),(37,36),
            (37,46),(37,48),(37,52),(37,54),(37,58),(37,60)):
    cap(x,4,z)
for x,z in ((31,24),(31,26),(31,28),(31,30),(37,38),(37,40),(37,42),(37,44),
            (61,32),(37,62),(43,62),(45,62),(47,62),(49,62)):
    cap(x,10,z)
for z in (20,22,24,26,28,30):
    cap(61,10 if z < 26 else 4,z,True)
for z in range(34,62,2):
    if z not in (38,44,50,56):
        cap(55,4,z,True)
for x in (39,41,51,53):
    cap(x,4,62,True)
for x in range(39,51,2):
    at_door = 45 <= x < 49  # elsewhere the ribbed wall stands in front
    plate("sill",x,1,62,x+2,2,64 if at_door else 62.9,"coping" if at_door else "paving")
for x in range(33,63,2):
    if x not in (39,41):
        plate("coping",x+.01,10,19,x+1.99,11,20,"coping",.02)
plate("coping",30,19,5,32,20,6,"coping",.02)
for x,start,end,y in ((38,14,19,10),(43,14,19,10),(38,20,24,4),(43,20,24,4),
                      (62,0,19,10),(32,20,24,10),(48,35,39,10)):
    for z in range(start,end,2):
        plate("coping",x,y,z+.01,x+1,y+1,min(z+2,end)-.01,"coping",.02)

# Backing below projecting trays. Leave the openings clear all the way through.
for x,z,u,v,y in ((61,2,62,20,13),(61,20,62,21,10),(61,25,62,26,10),
                  (61,26,62,32,4),(55,34,56,62,4),(39,62,43,63,4),(51,62,56,63,4),
                  (33,32,37,33,4),(57,32,61,33,4),(37,34,38,38,4),(37,46,38,62,4),
                  (31,27,32,32,10),(37,38,38,44,10),(37,62,38,64,10),
                  (43,62,44,63,10),(49,62,50,63,10),(61,32,62,33,10)):
    plate("backing",x,1,z,u,y,v,"cast",.01)
wall("z",64,37,39,10,4)
wall("z",64,55,56.45,7,4)
wall("x",57,62,63.45,7,4)
wall("z",34,61,62,10,4)
wall("z",46,37,38.45,10,4)
wall("x",39,62,64,10,4)
wall("x",51,62,64,10,4)
plate("return",31,1,32,33,4,33,"cast")
plate("return",37,2,32,39,4,34,"cast")
plate("return",55,1,32,57,4,34,"cast")
plate("back",31,10,19,32,11,32,"cast")
plate("corner",55,4,62,56.3,7,63.3,"cast")
plate("pier",32,10,19,33,11,20,"coping")
plate("lintel",31,10,23,32,11,24,"coping")
plate("slot",31.05,10.15,23.98,31.95,10.62,24.01,"ice")
for x in (38,43):
    plate("cheek",x,2,14,x+.86,10,19,"cast",0)

# 93, 94, 101, 112, 115, 126. The grilles are open between wires.
for z in (34,46,52,58):
    window(38,z,4,1)
for z,w in ((20,5),(25,5),(30,5),(39,3)):
    window(49,z,w,1)
window(47,42,2,1)
window(47,42,2)
window(39,44,8)
for x in (33,57):
    window(x,33)

# 70, 71. Blind panels on the ends of the high walls.
def panel(x,z,turn=0,width=2):
    with frame(x,5,z,turn,width):
        plate("flange",0,0,-.12,width,5,.02,"alloy")
        plate("seal",.11,.53,.02,width-.11,4.52,.055,"iron")
        plate("blank",.18,.64,.055,width-.18,4.4,.077,"inset")
        for u in (.1,width-.1):
            for h in (.22,4.78):
                bead((u,h,.042),.061,"blue_steel")


panel(39,62,1)
panel(51,62,1)
panel(61,26)

# 80, 81, 85. Recessed sliding tracks, fluted jamb and curved outer return.
for x,z in ((31,24),(61,22)):
    plate("sill",x,0,z-1,x+2,2,z+3,"cast")
    for j in range(4):
        u = x+.64+j*.23
        plate("track",u,2,z,u+.115,2.025,z+2,"joint",.004)
        plate("guide",u,2,z-.04,u+.115,10,z+.02,"joint",.006)
    prism("jamb",[(x,z),(x,z-1),(x+2,z-1)]+bend(x+1.45,z-.55,.55,0,1),2,10,"cast")
    plate("jamb",x+.98,2,z+2,x+1.99,10,z+2.09,"alloy")
for z in (35,38):
    plate("gate",48,2,z,49,10,z+1,"tyre")
    stripes(1,8,1.35,1.65,lambda u,v,d:(49+d,2+v,z+u))
stripes(1,8,1.35,1.65,lambda u,v,d:(49-u,2+v,36+d))
rod("guide",(48.47,2,36),(48.47,10,36),.065,"alloy")

# 151. Rounded corner valve stand below the removable wheel.
edge = [(47,42),(49,42)]+bend(48.54,43.54,.46,0,1)+[(47,44)]
prism("plinth",edge,2,4.22,"tyre",.018)
prism("rim",edge,4.2,4.34,"enamel",.025)
plate("valve_seat",47.27,4.32,42.27,48.73,4.54,43.73,"enamel",.035)
stripes(1.54,2.2,1.35,1.5,lambda u,v,d:(49+d,2+v,42+u))
stripes(1.54,2.2,1.35,1.5,lambda u,v,d:(47+u,2+v,44+d))

# 54, 58, 59. Wet folds and flecks of foam, with separate, nearly level backwater.
def slime(falling):
    n = Nodes("cascade" if falling else "pool")
    vec = n.uv(1,1,"Object")
    m = n.new("ShaderNodeMapping")
    n.put(vec,m.inputs[0])
    m.inputs["Scale"].default_value = (1,1,.42 if falling else 1)
    grain = n.noise(m.outputs[0],13,5,.7,.65)
    c = n.ramp(grain,(.26,"021D22"),(.47,"05564E"),(.6,"12927F"),(.73,"51CDB0"))
    if falling:
        c = n.mix(n.ramp(n.noise(m.outputs[0],6,5,.72,1.2),(.56,0.),(.64,.86)),c,"A19AAA")
    else:
        c = n.mix(.64,c,"012927")
    return n.done(n.surface(c,.29,n.bump(grain,.48,.034),coat=.38))


M.update(cascade=slime(True),pool=slime(False))
for x,z,w,d in ((50,3,2,2),(52,2,4,1),(56,2,2,3)):
    plate("pool",x,10,z,x+w,10.97,z+d,"pool",0)


def fall(u,v):
    x,h = 50.16+7.61*u,10.9+9.74*v
    ripple = noise.noise(Vector((x*3,h*.74,3.7)))
    fine = noise.noise(Vector((x*11,h*3.2,1.3)))
    z = 2.74+1.14*max(0,1-(x-50.16)/1.01)**2+.21*ripple+.105*fine+.21*(1-v)**6
    return x,h+v**6*(.45*ripple+.18*fine-.6*math.sin(math.pi*u)),z


sheet("fall",fall,230,136,"cascade",thick=.52)
for side in (0,1):
    def lip(u,v):
        x,h,z = fall(side,v)
        return x+(.24 if side else -.15)*math.sin(math.pi*u)+.07*math.sin(13*v+5*u),h,z-u*.85
    sheet("lip",lip,24,112,"cascade",thick=.09)

# 127, 134, 141. Pressed vinyl benches and enamel mess tables.
def seat(x,y,z,turn):
    width = 4
    with frame(x,y,z,turn,width,1):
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


seat(39,2,34,1)
for x in (46,54):
    seat(x,11,14,1)
    seat(x+3,11,14,3)
    with frame(x+1,11,14):
        plate("edge",.01,2.74,.01,1.99,2.94,3.99,"rail",.024)
        plate("table",0,2.9,0,2,3,4,"enamel",.019)
        for u in (.1,1.9):
            for v in (.11,3.89):
                plate("leg",u-.065,0,v-.065,u+.065,2.8,v+.065,"alloy")
                plate("shoe",u-.07,0,v-.07,u+.07,.11,v+.07,"tyre")

# 136, 139, 152, 153. Add rivets and a tread plate to the flat trucks.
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
        if not rack:
            for j in range(16):
                v = .22+j*.17
                rod("tread",(.15,h+.044,v),(1.85,h+.044,v),.018,"black")
            for u in (.4,.8,1.2,1.6):
                for v in (.08,2.92):
                    bead((u,h,v),.04,"blue_steel",.55)
        if rack:
            for y,v in ((4.85,.14),(3.36,.51)):
                tube([(.1,h,v),(.1,y-.2,v),(.19,y,v),(w-.19,y,v),(w-.1,y-.2,v),(w-.1,h,v)],.045,"rail")
                for u in (1,2):
                    rod("upright",(u,h,v),(u,y,v),.036,"rail")
            for u in (.11,.98,2.02,2.89):
                tube([(u,3.33,.51),(u,h+.2,1.83),(u,h+.12,1.86),(u,h+.12,.2)],.043,"rail")


for x,z in ((44,20),(52,20),(39,44)):
    trolley(x,z,True)
for x,z in ((39,49),(49,51)):
    trolley(x,z,False)
solid("ramp",[(49,4,54),(51,4,54),(51,2,56),(49,2,56)],
      [(49,3.85,54),(51,3.85,54),(51,1.85,56),(49,1.85,56)],"tyre",bevel=.012)
for x in (49,50.9):
    profile = [(4.1,54),(2.07,56),(2,56),(2,54.95),(2.42,54.75),(2.48,54.49),(2,54.28),(2,54)]
    solid("side",[(x,y,z) for y,z in profile],[(x+.1,y,z) for y,z in profile],"rail",bevel=.014)
for i in range(12):
    for j in range(8):
        x,z = 49.18+.21*j+.08*(i%2),54.09+.165*i
        bead((x,58-z,z),.032,"blue_steel",.65)

# 137, 142, 143, 156. Stores and the loaded trolley.
for x,y,z in ((59,11,2),(59,15,2),(58,11,4),(40,11,5),(32,11,10),(34,11,11),
              (46,2,22),(49,2,22),(35,2,29),(33,2,30),(42,2,44),
              (39,2,60),(42,2,60),(53,2,60)):
    crate(x,y,z)
crate(39,4,50,2)
crate(39,2,58,6)
crate(51,2,60,5)
for x,y,z in ((36,11,11),(32,11,12),(49,2,21),(44,2,44),(40,4,49),(39,2,54),(41,2,58),(54,2,59)):
    drum(x+.5,y,z+.5)
for x,y,z in ((39.9,3.04,56.45),(39.9,3.04,57.55),(39.3,4.95,57)):
    drum(x,y,z,True,(2,.52))


def reel(x,y,z):
    with frame(x,y-2,z):
        spool(0,0)


def spool(x,z):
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


reel(33,11,6)
reel(41,2,54)

# 22-24, 30, 32-40, 95. Round each corner in physical space. Straight runs
# and quarter circles share their tangent and their entire cross section.
def pipe(path, radius=.41, elbow=.49, mat="black"):
    pts = [Vector((x,y/2,z)) for x,y,z in path]
    curve = [pts[0]]
    for p,q,r in zip(pts,pts[1:],pts[2:]):
        back,ahead = (p-q).normalized(),(r-q).normalized()
        centre = q+elbow*(back+ahead)
        for k in range(17):
            t = k*tau/64
            v = centre-elbow*(back*math.sin(t)+ahead*math.cos(t))
            if (v-curve[-1]).length > .0001:
                curve.append(v)
    curve.append(pts[-1])
    hose([(p.x,2*p.y,p.z) for p in curve],radius,mat,32)


def foot(x,y,z):
    plate("flange",x-.475,y,z-.475,x+.475,y+.13,z+.475,"black")
    for u in (-.38,.38):
        for v in (-.38,.38):
            bead((x+u,y+.14,z+v),.064,"blue_steel",.74)


def socket(x,y,z,turn):
    with frame(x,y,z,turn,0):
        plate("flange",-.48,-.91,-.045,.48,.91,.065,"black")
        for u in (-.39,.39):
            for h in (-.74,.74):
                bead((u,h,.073),.056,"alloy")


for x in (36.5,37.5,38.5,39.5,48.5):
    foot(x,11,5.5)
for x,h in ((34.5,18),(39.5,15)):
    socket(x,h,5,0)
pipe([(34.5,18,4.92),(34.5,18,5.5),(34.5,14,5.5),(36.5,14,5.5),(36.5,11.1,5.5)])
pipe([(39.5,15,4.92),(39.5,15,5.5),(39.5,11.1,5.5)])
for x in (37.5,48.5):
    pipe([(x,11.1,5.5),(x,23,5.5),(x,23,2.5),(x,20,2.5)])
pipe([(38.5,11.1,5.5),(38.5,18,5.5),(41.5,18,5.5),(41.5,22,5.5),(41.5,22,2.5),(41.5,19,2.5)])

# The three missing sections are actors 224 and 223.
for x,y,z in ((32.5,11,15.5),(33.5,2,22.5),(33.5,2,27.5)):
    foot(x,y,z)
    low = 12 if y == 11 else 4
    rod("tail",(x,y+.1,z),(x,low,z),.41,"black")
    rod("cut",(x,low-.01,z),(x,low+.002,z),.405,"cut")
    socket(x-.5,y+6,z,1)
    pipe([(x,low+3,z),(x,y+6,z),(x-.58,y+6,z)])

# 40, 46, 68, 108-110. The two hairpins are posts for both levels.
def stanchion(x,y,z):
    foot(x,y,z)
    rod("post",(x,y+.1,z),(x,y+3.26,z),.41,"black")
    lathe("finial",(x,z),[(.38,y+3.1),(.48,y+3.18),(.5,y+3.32),(.45,y+3.49),
                           (.26,y+3.69),(.18,y+3.7),(.14,y+3.91),(0,y+3.96)],"cabinet")


def rail(p,q):
    rod("rail",p,q,.094,"black")
    for start,end in ((p,q),(q,p)):
        d = (Vector(end)-Vector(start)).normalized()
        rod("union",start,tuple(Vector(start)+.63*d),.171,"black")


for x in (38.5,43.5):
    foot(x,11,19.5)
    foot(x,5,20.5)
    pipe([(x,11.1,19.5),(x,16,19.5),(x,16,20.5),(x,5.1,20.5)])
    stanchion(x,11,14.5)
    stanchion(x,5,23.5)
    rail((x,13,14.5),(x,13,19.5))
    rail((x,7,20.5),(x,7,23.5))
for x in (32.5,47.5,52.5,57.5):
    stanchion(x,11,19.5)
for x,u in ((32.5,38.5),(43.5,47.5),(47.5,52.5),(52.5,57.5),(57.5,61.1)):
    rail((x,13,19.5),(u,13,19.5))

# 10, 20, 21, 76, 145, 146. Emergency beacons, lamps and pressure bottle.
for x,z in ((55,32),(37,44)):
    for u in (.54,1.46):
        bead((x+u,11.12,z+1),.42,"beacon",.81)
    for i in range(4):
        b = .22+i*.52
        for turn in (0,1):
            with frame(x,11,z,turn,2,2):
                tube([(b,0,.05),(b,.52,.16),(b,.83,.44),(b,.83,1.56),(b,.52,1.84),(b,0,1.95)],.049,"black")
                for v in (.05,1.95):
                    bead((b,.03,v),.083,"alloy",.55)

bulkhead(32,8.5,15.85)
bulkhead(33,29.5)
bulkhead(39,41.5)
for x in (50.5,57.5):
    with frame(x,0,20,3,1,0):
        bulkhead(0,0)
    LAMPS[-1] = ((x,6.85,21),.1,.3)

with frame(50,13,4,1,1):
    lathe("cylinder",(.5,.4),[(0,0),(.25,0),(.32,.09),(.32,2.49),(.29,2.7),(.2,2.87),
                             (.1,2.94),(.1,3.21),(0,3.21)],"yellow")
    for h in (.18,1.96):
        ring("strap",(.5,h,.4),.324,.035,"black")
        plate("clip",.22,h-.07,0,.78,h+.07,.25,"alloy")
    rod("valve",(.5,3,.4),(.5,3.42,.4),.115,"alloy")
    rod("lever",(.31,3.42,.46),(.73,3.6,.11),.063,"black")
    hose([(.38,3.28,.4),(.15,3.1,.42),(.1,1,.46),(.18,.53,.53)],.036,"tyre")


plate("switch",35.13,4.35,20,35.87,5.65,20.065,"alloy")
ring("bezel",(35.5,5,20.09),.244,.053,"pearl",(tau/4,0,0))
bead((35.5,5,20.075),.218,"inset")

# White horn, flared bell and blue driver.
plate("mount",33.41,9,20,34.54,10.94,20.11,"black")
rod("neck",(34,10,20.1),(34,9.54,20.67),.17,"alloy")
bead((34,9.65,20.59),.34,"pearl")
pivot = P(34,9.3,20.95)
for mat,profile in (("pearl",[(.12,.42),(.51,.32),(.86,.06),(.96,-.17),(.94,-.22)]),
                    ("reflector",[(.94,-.22),(.77,-.06),(.48,.16),(0,.2)])):
    shade = lathe("shade",(0,0),[(r,2*h) for r,h in profile],mat)
    shade.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(.45,4,"Z") @ Matrix.Rotation(-1.32,4,"X"))
bead((34.03,9.25,21.02),.22,"blue_steel")

# 120. Radar receiver. The green convex tube is removable. Leave a dark
# socket behind it so switching the display off does not open a hole.
plate("desk",42.03,11,5.08,46.94,13.89,7.96,"cabinet",.15)
plate("enamel",42.28,11.29,7.89,46.71,13.45,7.99,"ivory",.047)
plate("worktop",42.28,13.86,5.3,46.71,13.94,7.73,"ivory",.04)
for x in (42.54,46.48):
    for j in range(6):
        bead((x,11.51+.33*j,8),.052,"black")
ring("vent",(43.17,12.34,8),.37,.05,"alloy",(tau/4,0,0))
rod("fan",(43.17,12.34,7.98),(43.17,12.34,8.01),.365,"beacon")
for j in range(3):
    t = j*tau/6
    rod("guard",(43.17+.36*math.cos(t),12.34+.72*math.sin(t),8.04),
        (43.17-.36*math.cos(t),12.34-.72*math.sin(t),8.04),.026,"black")
rod("motor",(46.91,12.36,5.54),(46.91,12.36,7.29),.57,"rail")
bead((46.91,12.36,7.27),.55,"blue_steel")
bead((46.91,12.36,7.81),.14,"beacon")
for z in (5.62,7.19):
    ring("band",(46.91,12.36,z),.573,.044,"alloy",(tau/4,0,0))
for i in range(7):
    t = i*tau/12
    x,h = 46.91+.56*math.sin(t),12.36+1.12*math.cos(t)
    rod("rib",(x,h,5.62),(x,h,7.19),.022,"inset")
plate("receiver",42.84,13.93,5.38,46.22,17.92,6.91,"cabinet",.17)
rod("socket",(44.5,15.94,6.87),(44.5,15.94,6.93),.89,"inset")
for x in (43.13,45.87):
    lathe("tower",(x,6.99),[(0,13.94),(.31,13.94),(.31,14.56),(.23,14.83),
                            (.23,16.59),(.14,17.31),(.14,17.48),(0,17.48)],"black")
    rod("tube",(x,14.96,6.99),(x,16.53,6.99),.229,"ice")
    for j in range(9):
        ring("screen",(x,15+j*.19,6.99),.231,.024,"black")
    for j in range(8):
        t = j*tau/8
        u,v = x+.23*math.cos(t),6.99+.23*math.sin(t)
        rod("guard",(u,14.82,v),(u,16.63,v),.02,"black")
    bead((x,17.91,6.99),.186,"reflector",1.43)
    for u,v in ((-.12,0),(.12,0),(0,-.17)):
        bead((x+u,14.09,7.49+v),.112,"beacon")
for x,s in ((43.6,-1),(45.4,1)):
    lathe("socket",(x,7.47),[(.14,13.93),(.145,14.01),(.068,14.17),(.06,14.3)],"alloy")
    hose([(x,14.27,7.47),(x,14.56,7.44),(x+.11*s,14.69,7.4),(x+.41*s,14.28,7.36)],.031,"black")
rod("contact",(46.34,15.17,6.26),(46.34,16.43,6.26),.125,"blue_steel")
hose([(46.33,15.74,6.28),(46.66,15.1,6.23),(47.02,14.81,6.05),(47.37,15.05,5.94)],.039,"beacon")
bead((47.37,15.05,5.94),.17,"alloy")
for z,y in ((6.19,17.89),(5.4,18.19)):
    hose([(44.5+.54*math.cos(t),y+.52*math.sin(t),z) for t in (tau*i/32 for i in range(17))],.11,"rail")
for x in (44.16,44.5,44.84):
    hose([(x,18.06,6.27),(x,18.47,6.15),(x,18.7,5.78),(x,18.56,5.42)],.047,"beacon")


# Sprite actors. Boxes are in camera pixels, four extra pixels on every side.
def door_leaf():
    with frame(62.43,2,22,1,2):
        for lo,hi in ((0,4.74),(7.52,7.76)):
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
    return (32000,512,11775),(919,863,978,1013)


def freight_leaf():
    with frame(48.42,2,36,1,2):
        plate("leaf",0,.05,0,2,7.73,.14,"cabinet",.028)
        for u in (.04,1.88):
            plate("trim",u,.14,.14,u+.08,7.68,.18,"warning")
        for h in (.12,7.52):
            plate("trim",.08,h,.14,1.92,h+.16,.18,"warning")
        for side in (-1,1):
            def brace(d):
                return [(1+side*s+u,h,d) for s,h,u in
                        ((-.69,.26,-.17),(-.69,.26,.17),(.69,7.64,.17),(.69,7.64,-.17))]
            solid("brace",brace(.14),brace(.2),"warning",bevel=.012,carve=False)
            for i in range(7):
                if i != 3 or side == 1:
                    bead((1+side*(i-3)*.19,3.95+(i-3)*1.02,.216),.079,"alloy")
    return (24832,512,18943),(247,864,306,1012)


def sleeve(valve=False):
    x,y,z = (32.5,12,15.5) if valve else (33.5,4,22.5)

    def skin(u,v):
        # Only the camera-facing half, between the two exposed cuts.
        t = math.pi*(.75-u)
        return x+.41*math.cos(t),y+3*v,z+.41*math.sin(t)

    sheet("pipe",skin,48,3,"black",thick=.018)
    if valve:
        rod("valve",(x+.28,y+2,z),(x+.79,y+2,z),.207,"red")
        rod("cap",(x+.79,y+2,z),(x+.83,y+2,z),.134,"black")
        rod("handle",(x+.62,y+2,z),(x+.62,y+.73,z),.058,"beacon")
        bead((x+.62,y+.73,z),.118,"red")
        return (16656,3072,7952),(391,348,433,407)
    for h in (.8,1.5,2.2):
        ring("collar",(x,y+h,z),.403,.077,"red")
    return (17168,1024,11536),(244,564,285,623)


def wheel():
    x,z = 48,43
    prism("foot",[(47.26,42.26),(48.74,42.26),(48.74,43.74),(47.26,43.74)],4.54,4.6,"enamel")
    lathe("boss",(x,z),[(0,4.6),(.82,4.6),(.75,4.67),(.47,4.73),(.23,4.89),
                        (.22,5.25),(.13,5.38),(0,5.38)],"blue_steel")
    ring("wheel",(x,5.19,z),1.01,.077,"black")
    for j in range(6):
        t = tau*j/6+.22
        p = x+math.cos(t),5.19,z+math.sin(t)
        rod("spoke",(x,5.12,z),p,.061,"black")
        bead(p,.105,"alloy")
    bead((x,5.19,z),.27,"cabinet",.78)
    return (24672,1136,22112),(79,991,162,1045)


def radar():
    x,y,z = 44.5,15.94,6.94
    ring("rim",(x,y,z),.813,.087,"blue_steel",(tau/4,0,0))

    def face(u,v):
        return x+u,y+2*v,z+.23*math.sqrt(max(0,1-(u*u+v*v)/.77**2))

    sheet("glass",lambda u,v:face(.77*v*math.cos(tau*u),-.77*v*math.sin(tau*u)),64,20,
          "phosphor",thick=0)
    for j in range(-6,7):
        u = j*.113
        length = math.sqrt(.755**2-u*u)
        for flip in (False,True):
            line = []
            for i in range(25):
                v = length*(i/12-1)
                line.append(face(v,u) if flip else face(u,v))
            hose(line,.009,"inset",6)
    return (23152,3872,3904),(876,346,929,411)


bpy.context.view_layer.update()
key = light("SUN","key",(52,38,38),"FBF1F4",1.75,angle=math.radians(21))
aim(key,(45,13,24))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFAD53",125*k,shadow_soft_size=size)
light("POINT","reflector",(34,8.3,21.58),"E6F8FF",64,shadow_soft_size=.56)
fill("9FA2AE",.42)
if a.sprite is None:
    bake(a,WINDOW,steps,proxy)
else:
    room = set(scene.objects)
    at,bounds = {210:door_leaf,211:wheel,223:sleeve,224:lambda:sleeve(True),
                 228:radar,236:freight_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (210,236) and o.type != "LIGHT":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a,bounds,at=at)

# Painter's list: none. Safety bands, grilles and radar graticule are geometry.
